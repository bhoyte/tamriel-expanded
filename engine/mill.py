"""A mill fitted to the river: weirs at the island, and real days of flow through both arms.

python -m engine.mill riverwood

Reads atlas/next.yaml, atlas/mill.yaml, S6's river and the daily flows from engine.hinterland. Writes atlas/data/mill.json (local only).
Exits 1 if the wheel can't do its work, a weir doesn't hold the water back or the worst flood gets into a home.
"""

import json
import sys

import numpy as np

from engine.ground import Grid
from engine.hinterland import frozen
from engine.schema import load_yaml

G = 9.81
MONTH_ENDS = np.cumsum([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])


def depth(flow, width, r):
    """Depth of a wide stony river running evenly downhill (Manning)."""
    return (flow * r["roughness"] / (width * r["slope"] ** 0.5)) ** 0.6


def held(up, down):
    """Share of a weir's flow left when the water below it stands high (Villemonte)."""
    return np.clip(1 - np.clip(down / np.maximum(up, 1e-6), 0, 1) ** 1.5, 0, 1) ** 0.385


def over(level, tail, crest, wide):
    up = np.clip(level - crest, 0, None)
    return 1.7 * wide * up**1.5 * held(up, np.clip(tail - crest, 0, None))


def halve(low, high, too_low, times=45):
    for _ in range(times):
        mid = (low + high) / 2
        up = too_low(mid)
        low, high = np.where(up, mid, low), np.where(up, high, mid)
    return (low + high) / 2


def far_level(flow, r, m):
    """Level at the island's head, set by the far arm and its low weir."""
    wide, w = m["arms_m"]["far"], m["far_weir"]
    tail = depth(flow, wide, r)
    if not w["high_m"]:
        return tail
    passes = lambda level: over(level, tail, 0, w["open_m"]) + over(level, tail, w["high_m"], wide - w["open_m"])
    return halve(tail, tail + 3, lambda level: passes(level) < flow, 40)


def mill(flow, r, m):
    """Fall at the wheel, speed of the water and shaft power for each flow."""
    wheel, wide = m["wheel"], m["arms_m"]["mill"]
    gate = wheel["wide_m"] + 0.3

    def state(q):
        level = far_level(flow - q, r, m) + r["slope"] * m["below_head_m"] - 0.03
        # The joined river backs up into the foot of the arm
        tail = np.maximum(depth(q, wide, r), depth(flow, r["width_m"], r) - r["slope"] * (m["island_m"] - m["below_head_m"]) / 2)
        # A sheet of water runs under a gate onto the paddles. What it keeps as depth it can't also spend on speed.
        # A sheet 0.4 of the head thick carries the most force. High water below, or the paddles' reach, sets it otherwise
        sheet = np.minimum(np.maximum(tail, 0.4 * level), wheel["paddle_m"])
        drop = np.clip(level - np.maximum(tail, sheet), 0, None)
        speed = 0.9 * np.sqrt(2 * G * drop)
        return level, drop, speed, sheet, tail, speed * gate * sheet + over(level, tail, m["mill_weir_m"], wide - gate)

    arm = halve(np.zeros_like(flow), flow * 0.98, lambda q: state(q)[5] > q)
    level, drop, speed, sheet, tail, _ = state(arm)
    kw = G * speed * wheel["wide_m"] * sheet * drop * wheel["efficiency"]
    return dict(arm=arm, level=level, drop=drop, speed=speed, sheet=sheet, tail=tail, kw=kw)


def by_year(ok, day):
    """Good days in each whole calendar year of the flow record."""
    cut = [0, *(np.flatnonzero(np.diff(day.astype(int)) < 0) + 1), len(day)]
    return [int(ok[a:b].sum()) for a, b in zip(cut, cut[1:]) if b - a >= 365]


def section(g, through, along, reach_m):
    """Bed or ground height every half metre straight across the valley, with the river at its usual depth."""
    side = np.array([along[1], -along[0]]) / np.hypot(*along)
    q = np.array(through, float) + np.arange(-reach_m, reach_m, 0.5)[:, None] * side
    q = q[(q[:, 0] > g.x[0]) & (q[:, 0] < g.x[-1]) & (q[:, 1] > g.y[-1]) & (q[:, 1] < g.y[0])]
    cells = [g.at(p) for p in q]
    return np.array([g.z[c] for c in cells]), np.array([g.wet[c] for c in cells])


def flood_rise(flow, z, wet, usual_m, r, rough_bank):
    """How far a flood stands above the usual level, when it also runs over the island and banks (Manning, cell by cell)."""
    def carries(rise):
        deep = np.where(wet, usual_m + rise, np.maximum(rise - z, 0))
        return (0.5 * deep ** (5 / 3) * r["slope"] ** 0.5 / np.where(wet, r["roughness"], rough_bank)).sum()

    return float(halve(0.0, 9.0, lambda rise: carries(rise) < flow))


def run(city):
    g = Grid(city)
    data, src = g.land.data, g.land.drafts
    n, c, spec = load_yaml(src / "next.yaml"), load_yaml(src / "mill.yaml"), load_yaml(src.parent / "city.yaml")["hinterland"]
    river_cfg = load_yaml(src / "grading.yaml")["river"]
    river, ice = json.loads((data / "grading.json").read_text(encoding="utf-8"))["river"], spec["ice"]
    d = np.load(g.land.out.parent / "river_days.npz")
    flow, day, r, m = d["flow_m3s"].astype(float), d["day_of_year"], n["river"], n["mill"]
    x, w = mill(flow, r, m), m["wheel"]
    turning = (x["speed"] > 1) & (x["tail"] < m["drowned_m"])
    fit = (x["kw"] >= m["saw"]["needs_kw"]) & (x["tail"] < m["drowned_m"])
    still, hard = frozen(day, ice), frozen(day, ice, hard=True)
    month = np.minimum(np.searchsorted(MONTH_ENDS, day), 11)
    year = lambda ok: round(float(ok.mean()) * 365)
    mean, q = flow.mean(), lambda a: [round(float(v), 2) for v in np.percentile(a, [5, 50, 95])]
    deep = lambda f: float(depth(f, r["width_m"], r))
    fall, speed, kw = (float(np.median(x[k])) for k in ("drop", "speed", "kw"))
    turns = speed * w["rim_share"] / (np.pi * w["across_m"]) * 60

    problems = []
    if year(fit & ~still) < 200:
        problems.append(f"The wheel can saw on only {year(fit & ~still)} days a year")
    if abs(fall - river["raise_m"]) > 0.15:
        problems.append(f"The drawing holds the water {river['raise_m']} m up, but the weirs give {fall:.2f} m")
    for name, (a, b) in zip(("mill", "far"), g.ledges):
        for end in (a, b) if name == "far" else (b,):
            if g.z[g.at(end)] < river["raise_m"]:
                problems.append(f"The {name} weir stops short of the bank at {end.tolist()}")
    if (g.level > 0).mean() > 0.9 or not (g.level > 0).any() or g.level[g.at(c["below_m"])] > 0:
        problems.append("The weirs don't part the water above from the water below")
    # The worst flood, against every floor. The weirs drown and add a little above them
    floors = {b["id"]: b["floor_m"] for b in json.loads((data / "grading.json").read_text(encoding="utf-8"))["levels"] if b.get("floor_m") is not None}
    most = r["worst_flood_m3s"]
    below = flood_rise(most, *section(g, c["flood_section"]["through_m"], c["flood_section"]["along"], c["flood_section"]["reach_m"]), deep(mean), r, c["flood_section"]["rough_bank"])
    held_up = lambda f: far_level(np.array([f]), r, m)[0] - depth(f, m["arms_m"]["far"], r)
    above = below + float(max(held_up(most / 2), 0))
    upper, lower = g.xy[g.level > 0], g.xy[g.wet & (g.level == 0)]
    spare = {}
    for b in load_yaml(src / "draft/S4.yaml")["buildings"]:
        if b["id"] in floors:
            at = np.array(b["footprint_m"], float).mean(0)
            spare[b["id"]] = round(floors[b["id"]] - (above if np.hypot(*(upper - at).T).min() < np.hypot(*(lower - at).T).min() else below), 2)
    least = min(spare, key=spare.get)
    if spare[least] < 0:
        problems.append(f"The worst flood puts {-spare[least]:.1f} m of water in {least}")
    drawn = load_yaml(src / "views.yaml")["wheel"]
    if any(drawn[k] != w[k] for k in ("across_m", "wide_m")) or not -float(np.median(x["tail"])) < drawn["rim_low_m"] < 0:
        problems.append("The drawn wheel isn't the one worked out here, or it touches the floor under it")
    keep = c["weirs"]["timber_m3"] / c["weirs"]["lasts_years"] + c["wheel"]["timber_m3"] / c["wheel"]["lasts_years"]
    wide = [round(float(np.hypot(*(b - a))), 1) for a, b in g.ledges]
    result = dict(
        note="Quick sums on real daily flows from Maine, scaled to the river lore describes. No engineer has checked them. Spreads are a low day, the middle day and a high day.",
        river=dict(width_m=r["width_m"], depth_m=round(deep(mean), 2), mean_m3s=round(mean, 1), low_m3s=round(float(np.percentile(flow, 5)), 1), spring_m3s=round(float(np.percentile(flow, 95))), most_m3s=round(flow.max()),
                   speed_m_s=round(mean / r["width_m"] / deep(mean), 2), spring_speed_m_s=round(float((f := np.percentile(flow, 95)) / r["width_m"] / deep(f)), 2)),
        weirs=[dict(arm=k, beside_wheel_m=round(river_cfg["bank"]["inside_m"] + 1.0, 1) if k == "mill" else 0, line_m=l.round(1).tolist(), long_m=v, high_m=h, open_m=o) for k, l, v, h, o in zip(("mill", "far"), g.ledges, wide, (m["mill_weir_m"], m["far_weir"]["high_m"]), (round(w["wide_m"] + 0.3, 1), m["far_weir"]["open_m"]))],
        gate=dict(floor_m=round(-float(np.median(x["tail"])), 2), water_above_floor_m=q(x["level"]), sheet_m=q(x["sheet"]), opening_m=round(w["wide_m"] + 0.3, 1)),
        raise_m=river["raise_m"], fall_m=q(x["drop"]), arm_takes_m3s=q(x["arm"]),
        wheel=dict(at_m=(np.array(river_cfg["wheel_m"]) + ((w["wide_m"] + 0.3) / 2 - river_cfg["bank"]["inside_m"]) * np.array([river_cfg["along"][1], -river_cfg["along"][0]])).round(2).tolist(), across_m=w["across_m"], wide_m=w["wide_m"], speed_m_s=round(speed, 1), turns_a_minute=round(turns, 1), gearing=round(m["saw"]["strokes_a_minute"] / turns), kw=round(kw, 1), needs_kw=m["saw"]["needs_kw"],
                   turns_days=year(turning & ~still), can_saw_days=year(fit & ~still), ice_days=ice["usual_days"], hard_winter_ice_days=ice["hard_winter_days"], hard_winter_saw_days=year(fit & ~hard),
                   can_saw_by_month=[round(float((fit & ~still)[month == k].mean() * np.diff([0, *MONTH_ENDS])[k])) for k in range(12)],
                   can_saw_by_year=dict(march_to_november=by_year(fit & ~still & (month > 1) & (month < 11), day), whole_year=by_year(fit & ~still, day), with_hard_winter=by_year(fit & ~hard, day))),
        bank=dict(moves_m=river["bank_moves_m"], new_water_m2=river["new_water_m2"], lowered_m3=river["lowered_m3"]),
        storm=dict(flow_m3s=most, below_m=round(below, 2), above_m=round(above, 2), lowest_floor=least, floor_above_water_m=spare[least], floors_above_water_m=spare),
        timber_a_year_m3=round(keep, 2), weir_days=c["weirs"]["days_a_year"], problems=problems,
    )
    (data / "mill.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    got = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print(json.dumps(got, indent=1))
    sys.exit(bool(got["problems"]))
