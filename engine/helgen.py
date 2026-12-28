"""The cart road from the Helgen crossroads down to Riverwood's south gate.

python -m engine.helgen riverwood

Reads atlas/helgen.yaml and the game's ground. Writes atlas/data/helgen.json (local only), which engine.grading lays into the
village ground. Exits 1 if a cart couldn't use the road.
"""

import json
import sys

import numpy as np
from scipy.spatial.distance import cdist

from engine import cliffs
from engine import freight as f
from engine import roads
from engine.landfacts import Land
from engine.schema import load_yaml


def crowded(xy, z, wide, along=10):
    """Metres of road where two legs of a switchback would touch, counting the wall between them."""
    gap, i = cdist(xy, xy), np.arange(len(xy))
    return int(((np.abs(i[:, None] - i[None]) > along) & (gap < wide + 1.8 + 0.3 * np.abs(z[:, None] - z[None]))).any(1).sum())


def bends(xy, n=3):
    """Radius of the circle through points a few metres apart, so a line folded back on itself shows up as no bend at all."""
    a, b, c = xy[: -2 * n], xy[n:-n], xy[2 * n :]
    ab, bc, ac = (np.hypot(*(p - q).T) for p, q in ((a, b), (b, c), (a, c)))
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
    return np.where((ac < ab) | (ac < bc), 0, ab * bc * ac / np.maximum(2 * area, 1e-9))


def payload(slope, horses, team, surface="ordinary"):
    """The heaviest load a team can drag up a slope with stops to breathe (Baker's pull rule in freight.py)."""
    keep = team["pair_efficiency"] ** (horses / 2)  # Each extra pair pulls a little less well
    roll = team["surface"][surface]
    gross = (team["short_effort"] * keep - slope) * horses * team["horse_kg"] / (roll + slope)
    return max(0.0, gross - team["tare_kg"][1] - team["driver_gear_kg"])


def walls(delta, step, over):
    """Dry stone along edges that stand higher than an earth bank should. A third as thick as it is high."""
    high = np.abs(delta[:-1, [0, -1]])
    tall = high > over
    return float((tall * step[:, None]).sum()), float((tall * step[:, None] * high**2 / 3).sum())


def rocks(city, file, box):
    """The game's real rock and cliff shapes over the route, on a half-metre grid. Reading them takes 25 s, so they are kept."""
    if not file.exists():
        s, _ = f.build(city)
        f.screen(s)
        r = cliffs.survey(s, box)
        np.savez_compressed(file, box=box, step=r["step"], rel=np.where(np.isfinite(r["rel"]), r["rel"], -99).astype("f4"), top=np.where(np.isfinite(r["rel"]), r["rel"] + r["ground"], -99).astype("f4"))
    kept = dict(np.load(file))
    if list(kept["box"]) != list(box):
        raise ValueError(f"{file.name} covers another area. Delete it and run again.")
    return kept


def boulders(stones, xy, z, wide):
    """Tallest rock standing above the finished road, station by station. Rock buried under the fill doesn't count."""
    v = np.gradient(xy, axis=0)
    side = v[:, ::-1] * [-1, 1] / f.norm(v)[:, None]
    strip = xy[:, None] + side[:, None] * np.linspace(-wide / 2, wide / 2, 13)[None, :, None]
    j, i = np.moveaxis(((strip - stones["box"][:2]) / stones["step"]).astype(int), -1, 0)
    above = np.where(stones["rel"][i, j] > 0.3, stones["top"][i, j] - z[:, None], 0)
    return np.maximum(above, 0).max(1)


def run(city):
    land = Land(city)
    c, spec = load_yaml(land.drafts / "helgen.yaml"), load_yaml(land.drafts.parent / "city.yaml")
    ground = lambda p: land.height(p[..., 0].ravel(), p[..., 1].ravel()).reshape(p.shape[:-1])
    rules = {**spec["northern_freight"], "rest_interval_m": 5000}
    path = np.array(c["line_m"], float)
    street = np.array(next(k for k in load_yaml(land.drafts / "draft/S3.yaml")["keep_clear"] if k["id"] == "KC-5")["path_m"], float)
    if np.hypot(*(street[0] - c["gate_m"])) < np.hypot(*(street[-1] - c["gate_m"])):
        street = street[::-1]
    street = street[(street[:, 0] > path[-1, 0] + 6) & (street[:, 0] < c["gate_m"][0] - 4)]
    line = roads.rounded(np.vstack([path, street, [c["gate_m"]]]), c["smooth_m"])  # One line, so the joins get checked too
    stones = rocks(city, land.data / "rock_helgen.npz", c["rock"]["box_m"])
    parts, problems = {}, []
    for name, xy in (("road", line),):
        ends = (float(ground(xy[:1])[0]), float(ground(xy[-1:])[0]))
        d, z, delta, step = roads.level(ground, xy, c["wide_m"], ends, c["steepest_pct"], 2, rules)
        wall_m, stone = walls(delta, step, c["wall_over_m"])
        r = roads.summary(name, xy, d, z, delta, step, spec["enlargement"]["human_scale_caps_m"]["retaining_wall_tier_max_m"])
        r |= dict(drop_m=round(ends[0] - ends[1], 1), mean_pct=round(100 * abs(ends[0] - ends[1]) / d[-1], 1), cut_m3=round(float((np.maximum(-delta, 0).mean(1) * c["wide_m"]).sum())), fill_m3=round(float((np.maximum(delta, 0).mean(1) * c["wide_m"]).sum())), wall_m=round(wall_m), wall_stone_m3=round(stone), legs_touch_m=crowded(xy, z, c["wide_m"]))
        parts[name] = dict(xy=xy, z=z, d=d, delta=delta, report={k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()})
        if r["over_limit_m"]:
            problems.append(f"{name}: {r['over_limit_m']:.0f} m needs more than one wall")
        bend = bends(xy)
        parts[name]["report"]["min_radius_m"] = r["min_radius_m"] = round(float(bend.min()), 2)
        if r["min_radius_m"] < c["tightest_bend_m"]:
            problems.append(f"{name}: a bend of {r['min_radius_m']:.1f} m is too tight at {np.round(xy[3 + bend.argmin()], 1).tolist()}")
        if r["legs_touch_m"]:
            problems.append(f"{name}: legs touch for {r['legs_touch_m']} m")
        tall = boulders(stones, xy, z, c["wide_m"])
        parts[name]["report"] |= dict(boulders_m=int((tall > 0.3).sum()), tallest_rock_m=round(float(tall.max()), 2))
        if tall.max() > c["rock"]["clear_m"]:
            problems.append(f"{name}: {int((tall > c['rock']['clear_m']).sum())} m runs into cliff, at {xy[tall.argmax()].round(1).tolist()}")
        i, j = (v.round().astype(int) for v in land.cell(*xy.T))
        if land.wet[i, j].any():
            problems.append(f"{name}: {int(land.wet[i, j].sum())} m runs in the river")
    # Wide spots where the ground asks for the least digging
    p, spots = c["passing"], []
    for name, r in parts.items():
        xy, z = r["xy"], r["z"]
        v = np.gradient(xy, axis=0)
        side = v[:, ::-1] * [-1, 1] / f.norm(v)[:, None]
        span = np.linspace(-0.5, 0.5, 9) * p["wide_m"]
        cost = np.abs(z[:, None] - ground(xy[:, None] + side[:, None] * span[None, :, None])).max(1)
        bend = np.pad(bends(xy), 3, mode="edge") < 15
        for start in range(p["every_m"] // 2, len(xy) - 20, p["every_m"]):
            window = np.arange(start, min(start + 90, len(xy) - 10))
            k = window[np.argmin(cost[window] + 5 * bend[window])]
            spots.append(dict(part=name, at_m=xy[k].round(1).tolist(), dig_m=round(float(cost[k]), 1)))
    team, slope = spec["northern_freight"]["team"], c["steepest_pct"] / 100
    whole = sum(float(r["d"][-1]) for r in parts.values())
    result = dict(
        note="A road line worked out on the game's ground, enlarged. It keeps clear of the game's cliffs. Nobody has looked at the soil, and no engineer has checked it.",
        wide_m=c["wide_m"], steepest_pct=c["steepest_pct"], length_m=round(whole), climb_m=round(float(np.ptp(parts["road"]["z"])), 1),
        parts={n: r["report"] for n, r in parts.items()},
        line_m=[np.round(np.column_stack([r["xy"], r["z"]])[np.r_[0 : len(r["xy"]) - 1 : 4, len(r["xy"]) - 1]], 2).tolist() for r in parts.values()],
        level_m=[np.round(np.column_stack([r["xy"], r["z"]]), 2).tolist() for r in parts.values()],
        passing=spots, drains=round(whole / c["drain_every_m"]), closed=c["ice_closed"],
        uphill_kg={str(n): round(payload(slope, n, team)) for n in (2, 4)},
        cart_up_min=round(whole * 0.06 / team["loaded_kmh"]), cart_down_min=round(whole * 0.06 / team["return_kmh"]),
        problems=problems,
    )
    (land.data / "helgen.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    got = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print(json.dumps({k: v for k, v in got.items() if k not in ("line_m", "level_m")}, indent=1))
    sys.exit(bool(got["problems"]))
