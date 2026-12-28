"""Riverwood with the S4 buildings standing: do people still get through, and who loses the sun?

Run: python -m engine.infill riverwood        (about a minute, after engine.movement, engine.plots and a drafted S4)

Puts every drawn building on the ground, walks the S3 routes round them, adds the new homes' water and work, and
measures the same named places before and after. Sun is measured with and without the neighbours' walls.
Writes infill.json beside the atlas data. It tests the drawing. It does not move anything.
"""

import json
import math
import sys

import numpy as np
from scipy.spatial import cKDTree

from engine import movement as mv
from engine.landfacts import shade_season, sun_hours
from engine.plots import ring, under
from engine.schema import load_yaml


def stand(g, footprints):
    """Close the ground under each building. Decks stay open."""
    shut = np.zeros(g.z.shape, bool)
    for f in footprints:
        shut |= under(g, f)
    g.house |= shut
    g.free &= ~(shut & ~g.deck)
    g._g = None


def walls(rows):
    """Least distance between each pair of buildings, and how much would burn between them."""
    edge = {r["id"]: ring(np.array(r["footprint_m"], float)) for r in rows}
    out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1 :]:
            gap = float(cKDTree(edge[a["id"]]).query(edge[b["id"]])[0].min())
            out.append(dict(a=a["id"], b=b["id"], gap_m=round(gap, 1), both_burn=bool(a.get("burns_easily") and b.get("burns_easily"))))
    return sorted(out, key=lambda r: r["gap_m"])


def with_roofs(height, rows, high, skip):
    """Ground height with a block standing on every building but one."""
    shapes = [(mv.Shape(r["footprint_m"]), high["store" if r["kind"] == "store" or r["id"].startswith("WK") else "home"]) for r in rows if r["id"] != skip and r["kind"] != "yard"]

    def top(x, y):
        z, p = height(x, y), np.column_stack([np.ravel(x), np.ravel(y)])
        for s, h in shapes:
            z = z + h * s.contains_points(p).reshape(np.shape(x))
        return z

    return top


def run(city):
    s = mv.survey(city)
    out, drafts, cfg, land, spec, marks = (s[k] for k in ("out", "drafts", "cfg", "land", "spec", "marks"))
    fill = cfg["infill"]
    before = json.loads((out / "data/movement.json").read_text(encoding="utf-8"))
    rows = load_yaml(drafts / "draft/S4.yaml")["buildings"]
    by = {r["id"]: r for r in rows}
    people = json.loads((out / "data/people.json").read_text(encoding="utf-8"))
    people = people["stages"][people["now"]]
    water = spec["infrastructure"]["water"]["collection"]
    trips = 2 * people["people_per_new_home"] * water["basic_l_person_day"] / water["container_l"]
    homes = [r["id"] for r in rows if r["kind"] == "home" and not r.get("known")]
    place = {k: v["at_m"] for k, v in before["places"].items()} | {r["id"]: r["door_m"] for r in rows if not r.get("known")}
    place["Horse bank"] = next(r for r in before["routes"] if r["end"] == "Horse bank")["line_m"][-1][:2]
    plan = [{k: r[k] for k in ("id", "start", "end", "kind", "passes_a_day")} | dict(new=False) for r in before["routes"]]
    plan += [dict(id=f"{h} water", start=h, end="Bucket marker", kind="water for homes", passes_a_day=trips, new=True) for h in homes]
    plan += [dict(id=f"{a} to {b}", start=a, end=b, kind=kind, passes_a_day=n, new=True) for a, b, kind, n in fill["work"]]

    def walk(g):
        ends = {n: g.cell(p) for n, p in place.items()}
        names = sorted({r["start"] for r in plan})
        cost, back = g.reach([ends[n] for n in names], cfg["foot"])
        done = []
        for r in plan:
            i = names.index(r["start"])
            if np.isfinite(cost[i, ends[r["end"]]]):
                done.append(r | mv.describe(g, g.path(back[i], ends[r["end"]])))
        return done, {n: round(float(math.dist(g.xy.reshape(-1, 2)[k], place[n])), 1) for n, k in ends.items()}

    solid = [r["footprint_m"] for r in rows if not r.get("known") and r["id"] not in fill["walk_through"]]
    g = s["g"]
    empty, _ = walk(g)
    stand(g, solid)
    full, off = walk(g)
    was = {r["id"]: r for r in empty}
    ways = [{k: r[k] for k in ("id", "start", "end", "kind", "passes_a_day", "new", "length_m", "climb_m", "steepest_pct", "steepest_side_pct", "floods_at_m", "line_m")} | dict(longer_m=round(r["length_m"] - was[r["id"]]["length_m"])) for r in full]
    named = cfg["named"]
    tight = mv.tight_spots(g, full, cfg, named=named["tight"].values())
    meet = mv.pinches(g, full, cfg, named=list(named["meeting"].values()), edges=[place[k] for k in mv.MAP_EDGES])
    for letter, spots, old in (("P", meet, before["pinch_points"]), ("T", tight, before["tight_spots"])):
        for k, q in enumerate(spots, 1):
            then = next((o for o in old if o["id"] == f"{letter}{k}"), None)
            q |= dict(id=f"{letter}{k}", before=then and {n: then[n] for n in ("passes_a_day", "clear_width_m")}, **mv.nearest_mark(q["at_m"], {r["id"]: np.mean(r["footprint_m"], axis=0) for r in rows}))
    for r in full:
        next(w for w in ways if w["id"] == r["id"])["narrowest"] = r["narrowest"]

    sun = {}
    for r in rows:
        if r["kind"] == "home" or r["id"] in fill["sun"]:
            x, y = (np.array([v]) for v in np.mean(r["footprint_m"], axis=0))
            got = {}
            for label_, high in (("open_ground", land.height), ("with_buildings", with_roofs(land.height, rows, fill["roof_m"], r["id"]))):
                got[label_] = dict(midwinter_h=round(float(sun_hours(high, x, y, 45, -23.44)[0][0]), 1), days_without_sun=int(shade_season(high, x, y, 45)[0][0]))
            sun[r["id"]] = got
    pace, fill_s = water["speeds"]["clear"], water["river_service_s"]["clear"]
    data = dict(
        note="The S4 drawing tested with its buildings and fenced yards standing. Home wood racks and fences round houses are not drawn yet, so they are not counted. New homes' work trips are trials.",
        not_reached=[r["id"] for r in plan if r["id"] not in {f["id"] for f in full}],
        ways=ways, pinch_points=meet, tight_spots=tight, doors_off_open_ground_m={n: d for n, d in off.items() if d > 2},
        water_trip_min={r["start"]: round((r["length_m"] / pace[0] + r["length_m"] / pace[1] + fill_s) / 60, 1) for r in ways if r["kind"] == "water for homes"},
        wall_gaps=[w for w in walls(rows) if w["gap_m"] < fill["show_gaps_m"]], sun=sun,
    )
    (out / "data/infill.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


if __name__ == "__main__":
    d = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print("not reached", d["not_reached"], "| doors off", d["doors_off_open_ground_m"])
    for r in d["ways"]:
        print({k: v for k, v in r.items() if k != "line_m"})
    for k in ("pinch_points", "tight_spots", "wall_gaps"):
        print(k, *d[k], sep="\n  ")
    print(d["water_trip_min"])
    for k, v in d["sun"].items():
        print(k, v)
