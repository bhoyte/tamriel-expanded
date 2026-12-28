"""A mill fitted to the river: weirs at the island, and real days of flow through both arms.

python -m engine.arm_mill riverwood

Reads atlas/next.yaml and the daily flows from engine.hinterland. Writes atlas/data/arm_mill.json (local only).
"""

import json
import sys
from pathlib import Path

import numpy as np

from engine.hinterland import frozen
from engine.schema import load_yaml

G = 9.81
ROOT = Path(__file__).resolve().parents[1]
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
        drop = np.clip(level - tail, 0, None)
        speed = 0.9 * np.sqrt(2 * G * drop)
        deep = np.maximum(tail, level * 2 / 3)
        return drop, speed, deep, tail, speed * gate * np.minimum(deep, 1) + over(level, tail, m["mill_weir_m"], wide - gate)

    arm = halve(np.zeros_like(flow), flow * 0.98, lambda q: state(q)[4] > q)
    drop, speed, deep, tail, _ = state(arm)
    kw = G * speed * wheel["wide_m"] * np.minimum(deep, wheel["paddle_m"]) * drop * wheel["efficiency"]
    return dict(arm=arm, drop=drop, speed=speed, tail=tail, kw=kw)


def run(city):
    base = ROOT / "cities" / city
    n, ice = load_yaml(base / "atlas/next.yaml"), load_yaml(base / "city.yaml")["hinterland"]["ice"]
    out = ROOT / "pipeline/cities" / city
    d = np.load(out / "river_days.npz")
    flow, day, r, m = d["flow_m3s"].astype(float), d["day_of_year"], n["river"], n["mill"]
    x = mill(flow, r, m)
    fit = (x["kw"] >= m["saw"]["needs_kw"]) & (x["tail"] < m["drowned_m"])
    saws, hard = fit & ~frozen(day, ice), fit & ~frozen(day, ice, hard=True)
    month = np.minimum(np.searchsorted(MONTH_ENDS, day), 11)
    mean = np.array([flow.mean()])
    deep = depth(mean, r["width_m"], r)[0]
    turns = float(np.median(x["speed"])) * m["wheel"]["rim_share"] / (np.pi * m["wheel"]["across_m"]) * 60
    q = lambda a: [round(float(v), 2) for v in np.percentile(a, [5, 50, 95])]
    result = dict(
        note="Quick sums on real daily flows from Maine, scaled to the river lore describes. No engineer has checked them. Spreads are a low day, the middle day and a high day.",
        river=dict(width_m=r["width_m"], depth_m=round(deep, 2), speed_m_s=round(mean[0] / r["width_m"] / deep, 2), flow_m3s=round(mean[0], 1)),
        fall_m=q(x["drop"]), kw=q(x["kw"]), arm_takes_m3s=q(x["arm"]), can_saw_days=round(saws.mean() * 365), hard_winter_saw_days=round(hard.mean() * 365),
        can_saw_by_month=[round(float(saws[month == k].mean() * np.diff([0, *MONTH_ENDS])[k])) for k in range(12)],
        wheel_turns_a_minute=round(turns, 1), gearing=round(m["saw"]["strokes_a_minute"] / turns, 1),
    )
    (out / "atlas/data/arm_mill.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else "riverwood"), indent=1))
