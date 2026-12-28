"""Which village sizes pay their way? Every mix of new trades, in ordinary years and bad ones.

python -m engine.sizes riverwood        About a minute. Writes atlas/data/sizes.json (local only)

Nobody is building: this is settled life, on the same budget as engine.growth. The forest is the one measured at Lowman (atlas/next.yaml and
forest.md), and a quarter less or more to see how much it matters.
"""

import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy

from engine import atlas
from engine.growth import books, year
from engine.schema import load_yaml

TESTS = dict(ordinary={}, cheap_boards=dict(price=3), dear_grain=dict(gap=1.2), more_sickness=dict(sick=15), poor_harvest=dict(gap=1.9))
FORESTS = (0.75, 1, 1.25)
SAW_GRADE = 0.3  # Share of the wood good enough to saw, as in cities/<city>/woodland.md


def every_mix(caps):
    return [tuple(v) for v in itertools.product(*[range(k + 1) for k in caps])]


def chain(mix, caps):
    """One order of building that starts with nobody new, passes through this mix and ends with everybody."""
    down = [list(mix)]
    while sum(down[0]):
        w = down[0][:]
        w[next(i for i, n in enumerate(w) if n)] -= 1
        down.insert(0, w)
    while down[-1] != list(caps):
        w = down[-1][:]
        w[next(i for i, n in enumerate(w) if n < caps[i])] += 1
        down.append(w)
    return down


def price(job):
    return books(*job)


def run(city):
    out, src = atlas.paths(city)
    c, goods = load_yaml(src / "growth.yaml"), load_yaml(src / "goods.yaml")
    spec, log = load_yaml(src.parent / "city.yaml"), load_yaml(src / "founding.yaml")["constants"]["spare_log"]
    near, up = goods["wood"]["cap_m3"], goods["upkeep"]["additional_wood_m3"]
    locked = load_yaml(src / "next.yaml")["forest"]["usable_m3_year"]
    mends = {j["name"]: j["additional_m3"] for j in goods["upkeep"]["jobs"]}
    saw = sum(mends[n] for n in c["sawn_repairs"])
    caps, priced = c["roles"][-1], {}
    todo, chains = sorted(every_mix(caps), key=sum), []
    while todo:  # The fewest chains that between them pass through every mix
        chains.append(chain(todo[0], caps))
        todo = [m for m in todo if list(m) not in chains[-1]]
    with ProcessPoolExecutor(4) as pool:
        for rows, got in zip(chains, pool.map(price, [(city, dict(deepcopy(c), roles=rows), spec) for rows in chains])):
            for m, r in zip(rows, got):
                priced.setdefault(tuple(m), r)
    full = max(r["homes"] for r in priced.values())

    def passes(r, wood, sled, price=c["board_price_d"], gap=1, sick=0):
        b = dict(r["guests"][c["full_guests"][0]])
        b["loss_d"], b["paid"] = b["loss_d"] * gap, max(0, b["paid"] - sick * r["workers"])
        more = locked * wood - near  # The budgets were priced on the older forest
        r = dict(r, spare_m3=r["spare_m3"] + more, good_logs=r["good_logs"] + more * SAW_GRADE / r["log_m3"])
        k = dict(c, board_price_d=price, sled=dict(c["sled"], logs=c["sled"]["logs"] * sled))
        return year(r, b, k, log, up * r["homes"] / full, 0, 0, full, 0, saw * r["homes"] / full)["ok"]

    table = []
    for sled in (0, 1):
        for wood in FORESTS:
            for people in sorted({r["people"] for r in priced.values()}):
                rows = [r for r in priced.values() if r["people"] == people]
                got = [[passes(r, wood, sled, **t) for t in TESTS.values()] for r in rows]
                table.append(dict(sled=bool(sled), forest=wood, people=people, mixes=len(rows), ordinary=sum(g[0] for g in got), all_tests=sum(map(all, got)), by_test=dict(zip(TESTS, map(sum, zip(*got))))))
    (out / "data/sizes.json").write_text(json.dumps(table, indent=1), encoding="utf-8")
    return table


if __name__ == "__main__":
    for row in run(sys.argv[1] if len(sys.argv) > 1 else "riverwood"):
        if row["people"] == 14:
            print(f"\n{'With' if row['sled'] else 'Without'} winter sleds, forest x{row['forest']}. Trade mixes that pass an ordinary year, then every test")
        print(f"  {row['people']} people: {row['ordinary']}, {row['all_tests']} of {row['mixes']}")
