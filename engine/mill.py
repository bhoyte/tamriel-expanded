"""How the river turns Riverwood's mill wheel through real years of weather.

python -m engine.mill riverwood

Reads atlas/mill.yaml, S6's river and the daily flows from engine.hinterland. Writes atlas/data/mill.json (local only).
Exits 1 if the wheel can't do its work or a ledge doesn't hold the water back.
"""

import json
import sys

import numpy as np

from engine.ground import Grid
from engine.hinterland import crest_depth, frozen
from engine.schema import load_yaml

G = 9.81
MONTH_ENDS = np.cumsum([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])


def over(head, below, crest, wide, carry):
    """Water over a line of rough rock, less when the water below it stands high (Villemonte's rule)."""
    up, down = np.maximum(head - crest, 0), np.maximum(below - crest, 0)
    held = np.clip(1 - np.divide(down, up, out=np.ones_like(up), where=up > 0) ** 1.5, 0, 1) ** 0.385
    return carry * wide * up**1.5 * held


def through(head, below, gap, kept):
    """Speed and flow in the open gap beside the wheel."""
    drop = np.maximum(head - below, 0)
    speed = kept * np.sqrt(2 * G * drop)
    deep = np.maximum(np.maximum(below, gap["sill_m"] + (head - gap["sill_m"]) * 2 / 3) - gap["sill_m"], 0)
    return speed, speed * gap["wide_m"] * deep


def held_back(flow, below, crest, wide, c):
    """Level above the ledges that passes each day's flow."""
    low, high = np.array(below, float), np.array(below, float) + 6
    for _ in range(50):
        mid = (low + high) / 2
        more = over(mid, below, crest, wide, c["boulders"]["carry"]) + through(mid, below, c["gap"], c["speed_kept"])[1] > flow
        high, low = np.where(more, mid, high), np.where(more, low, mid)
    return (low + high) / 2


def power(speed, below, w):
    """Shaft power in kW from paddles standing in the fast water, by the free-stream rule in hydrology.md."""
    deep = np.clip(below - w["rim_low_m"], 0, w["across_m"] / 2)
    return 0.5 * w["wide_m"] * deep * speed**3 * w["capture"], deep


def across(g, ledges):
    """Ground every half metre along the ledges, the island between them and both banks beyond."""
    mill, far = ledges
    out = lambda a, b, m: b + (b - a) / np.hypot(*(b - a)) * m
    line = [out(far[0], far[1], 80), far[1], far[0], mill[0], mill[1], out(mill[0], mill[1], 90)]
    ground, rock = [], []
    for k, (a, b) in enumerate(zip(line, line[1:])):
        for q in a + (b - a) * np.arange(0, 1, 0.5 / np.hypot(*(b - a)))[:, None]:
            inside = g.x[0] < q[0] < g.x[-1] and g.y[-1] < q[1] < g.y[0]
            ground.append(g.z[g.at(q)] if inside else 99.0)
            rock.append(k in (1, 3))
    return np.array(ground), np.array(rock)


def storm_level(flow, below, crest, ground, rock, c):
    """Level above the ledges when a flood also spills over the island and banks."""
    top = np.where(rock, crest, np.maximum(ground, crest))
    low, high = below, below + 6
    for _ in range(50):
        mid = (low + high) / 2
        spill = over(np.full(len(top), mid), np.full(len(top), below), top, np.where(rock, 0.5, 0.5 / c["boulders"]["carry"]), c["boulders"]["carry"]).sum()
        gap = through(np.array([mid]), np.array([below]), c["gap"], c["speed_kept"])[1][0]
        low, high = (mid, high) if spill + gap < flow else (low, mid)
    return (low + high) / 2


def run(city):
    g = Grid(city)
    data, src = g.land.data, g.land.drafts
    c, spec = load_yaml(src / "mill.yaml"), load_yaml(src.parent / "city.yaml")["hinterland"]
    river = json.loads((data / "grading.json").read_text(encoding="utf-8"))["river"]
    days = np.load(g.land.out.parent / "river_days.npz")
    flow, day = days["flow_m3s"].astype(float), days["day_of_year"]
    normal = float(crest_depth(flow.mean(), spec["village_sill_width_m"]))
    below = crest_depth(flow, spec["village_sill_width_m"]) - normal
    wide = [float(np.hypot(*(b - a))) for a, b in g.ledges]
    mean, zero = np.array([flow.mean()]), np.zeros(1)
    low, high = -1.0, river["raise_m"]
    for _ in range(50):  # The crest that holds the water back by just enough at average flow
        mid = (low + high) / 2
        low, high = (mid, high) if held_back(mean, zero, mid, sum(wide), c)[0] < river["raise_m"] else (low, mid)
    crest = (low + high) / 2
    head = held_back(flow, below, crest, sum(wide), c)
    speed, gap = through(head, below, c["gap"], c["speed_kept"])
    kw, deep = power(speed, below, c["wheel"])
    ice = frozen(day, spec["ice"])
    turns = ~ice & (deep >= c["wheel"]["dry_m"]) & (deep <= c["wheel"]["drowned_m"]) & (speed > 1)
    saws = turns & (kw >= c["wheel"]["needs_kw"])
    month = np.minimum(np.searchsorted(MONTH_ENDS, day), 11)
    v0, q0 = through(np.array([river["raise_m"]]), zero, c["gap"], c["speed_kept"])
    arms = sum(c["arms_m2"].values())
    problems = []
    if saws.mean() * 365 < 200:
        problems.append(f"The wheel can saw on only {saws.mean() * 365:.0f} days a year")
    for name, (a, b) in zip(("mill", "far"), g.ledges):
        for end in (a, b) if name == "far" else (b,):
            if g.z[g.at(end)] < river["raise_m"]:
                problems.append(f"The {name} ledge stops short of the bank at {end.tolist()}")
    if (g.level > 0).mean() > 0.9 or not (g.level > 0).any() or (g.level[g.at((700, -1430))] > 0):
        problems.append("The ledges don't part the water above from the water below")
    # The worst storm on S1, against every floor
    flood = json.loads((data / "facts.json").read_text(encoding="utf-8"))["flood"]
    basin = json.loads((g.land.out.parent / "hinterland.json").read_text(encoding="utf-8"))["needed_basin_km2"]
    worst = float(flow.max()) + 0.25 * flood["short_peak_m3s_per_km2"] * basin
    storm_below = float(crest_depth(worst, spec["village_sill_width_m"])) - normal
    storm_above = float(storm_level(worst, storm_below, crest, *across(g, g.ledges), c))
    floors = {r["id"]: r["floor_m"] for r in json.loads((data / "grading.json").read_text(encoding="utf-8"))["levels"] if r.get("floor_m") is not None}
    upper, lower = g.xy[g.level > 0], g.xy[g.wet & (g.level == 0)]
    spare = {}
    for b in load_yaml(src / "draft/S4.yaml")["buildings"]:
        if b["id"] in floors:
            at = np.array(b["footprint_m"], float).mean(0)
            reach = storm_above if np.hypot(*(upper - at).T).min() < np.hypot(*(lower - at).T).min() else storm_below
            spare[b["id"]] = round(floors[b["id"]] - reach, 2)
    least = min(spare, key=spare.get)
    if spare[least] < 0:
        problems.append(f"The worst storm puts {-spare[least]:.1f} m of water in {least}")
    keep = c["gap"]["timber_m3"] / c["gap"]["lasts_years"] + c["wheel"]["timber_m3"] / c["wheel"]["lasts_years"]
    result = dict(
        note="Quick sums on real daily flows from Maine, scaled to the river lore describes. No engineer has checked them.",
        river=dict(mean_m3s=round(flow.mean(), 1), low_m3s=round(float(np.percentile(flow, 5)), 1), spring_m3s=round(float(np.percentile(flow, 95))), most_m3s=round(flow.max()), speed_m_s=round(flow.mean() / arms, 2), spring_speed_m_s=round(float(np.percentile(flow, 95) / (arms + 67 * np.percentile(below, 95))), 2)),
        ledges=[dict(arm=n, line_m=l.round(1).tolist(), long_m=round(w, 1)) for n, l, w in zip(("mill", "far"), g.ledges, wide)],
        crest_m=round(crest, 2), raise_m=river["raise_m"], over_rocks_deep_m=round(river["raise_m"] - crest, 2),
        gap=dict(c["gap"], speed_m_s=round(float(v0[0]), 1), flow_m3s=round(float(q0[0]), 1), share_pct=round(100 * float(q0[0]) / flow.mean())),
        wheel=dict(at_m=river["wheel_m"], kw=round(float(power(v0, zero, c["wheel"])[0][0]), 1), needs_kw=c["wheel"]["needs_kw"], turns_days=round(turns.mean() * 365), can_saw_days=round(saws.mean() * 365), ice_days=spec["ice"]["usual_days"], hard_winter_ice_days=spec["ice"]["hard_winter_days"], hard_winter_saw_days=round((saws & ~frozen(day, spec["ice"], hard=True)).mean() * 365),
                   can_saw_by_month=[round(float(saws[month == m].mean() * np.diff([0, *MONTH_ENDS])[m])) for m in range(12)]),
        bank=dict(moves_m=river["bank_moves_m"], new_water_m2=river["new_water_m2"], lowered_m3=river["lowered_m3"]),
        storm=dict(flow_m3s=round(worst), below_m=round(storm_below, 2), above_m=round(storm_above, 2), lowest_floor=least, floor_above_water_m=spare[least]),
        timber_a_year_m3=round(keep, 2), ledge_days=c["ledge_days"], problems=problems,
    )
    (data / "mill.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    got = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print(json.dumps(got, indent=1))
    sys.exit(bool(got["problems"]))
