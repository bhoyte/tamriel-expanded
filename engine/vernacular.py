"""How the game builds and places a village, measured from its own models.

python -m engine.vernacular riverwood

Writes atlas/data/buildings.json and buildings.png (local only, game shapes).
Sizes are real metres, using the project's door scale. Nothing is enlarged.
"""

from __future__ import annotations

import json
import sys

import numpy as np
from scipy.spatial import cKDTree

from engine import cliffs
from engine import hydrology as hy
from engine.adapters import skyrim as sk
from engine.atlas import outline, paths
from engine.schema import load_yaml


def roof(tri):
    """Median and quartile slope of the roof surfaces, by area."""
    c = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    size = np.linalg.norm(c, axis=1)
    slope = np.degrees(np.arccos(np.clip(c[:, 2] / np.maximum(size, 1e-9), -1, 1)))
    use = (slope > 25) & (slope < 70) & (tri[:, :, 2].mean(1) > 2.3)
    order = np.argsort(slope[use])
    total = np.cumsum(size[use][order])
    return [round(float(slope[use][order][np.searchsorted(total, total[-1] * q)])) for q in (0.25, 0.5, 0.75)]


def skyline(tri, across, step=0.25):
    """The outline against the sky, as (metres along, height) pairs. `across` is the axis seen side on."""
    a = tri.reshape(-1, 3)
    b = np.roll(tri, -1, 1).reshape(-1, 3)
    t = np.linspace(0, 1, 2 + int(np.linalg.norm(b - a, axis=1).max() / step * 2))[:, None, None]
    p = (a + (b - a) * t).reshape(-1, 3)
    k = np.round(p[:, across] / step).astype(int)
    top = np.full(np.ptp(k) + 1, -np.inf)
    np.maximum.at(top, k - k.min(), p[:, 2])
    return [[round(float((i + k.min()) * step), 2), round(float(z), 1)] for i, z in enumerate(top) if np.isfinite(z)]


def nearest(p, line):
    """Distance from a point to a line of stops, and the direction of the closest stretch."""
    a, b = line[:-1], line[1:]
    d = b - a
    t = np.clip(((p - a) * d).sum(1) / (d**2).sum(1), 0, 1)
    gap = np.linalg.norm(a + d * t[:, None] - p, axis=1)
    k = gap.argmin()
    return float(gap[k]), d[k] / np.linalg.norm(d[k])


def turned(a, b):
    """Angle between two directions, ignoring which way they point."""
    return round(float(np.degrees(np.arccos(min(1, abs(a @ b))))))


def measure(city):
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    s = hy.Survey(spec, sk.ROOT / "pipeline/cities" / city / "base")
    load, unit = cliffs.library(), spec["terrain"]["game_units_per_m"]
    place = lambda k: np.array(s.refs[k]["game_xyz"][:2]) / unit
    streets = [np.array([place(k) for k in c]) for c in spec["calibration"]["road_chains"]]
    rows, edge = [], {}
    for item in spec["atlas"]["landmarks"]:
        if not item.get("footprint"):
            continue
        ref = s.refs[item["id"]]
        tri = load(ref["model"]) / unit
        box = outline(ref["model"], ref, load, unit) + place(item["id"])
        sides = np.diff(box[:3], axis=0)
        size = np.linalg.norm(sides, axis=1)
        ridge = sides[size.argmax()] / size.max()
        gap, way = min((nearest(place(item.get("door") or item["id"]), c) for c in streets), key=lambda r: r[0])
        row = dict(id=item["id"], name=item["name"], walls_m=size.round(1).tolist(), ridge_above_origin_m=round(float(tri[:, :, 2].max()), 1), roof_deg=roof(tri), front_outline_m=skyline(tri, 0), end_outline_m=skyline(tri, 1), long_side_to_road_deg=turned(ridge, way))
        if item.get("door"):
            door = s.refs[item["door"]]
            ground = float(s.ground(np.array(door["game_xyz"][:2])))
            floor = (door["game_xyz"][2] - ref["game_xyz"][2]) / unit  # Four of the seven stand on a buried base 2.7 m tall
            row.update(floor_above_origin_m=round(floor, 2), ridge_above_floor_m=round(float(tri[:, :, 2].max()) - floor, 1))
            row.update(door_to_road_centre_m=round(gap, 1), door_above_ground_m=round((door["game_xyz"][2] - s.datum) / unit - ground / spec["enlargement"]["linear_scale_multiplier"], 1))
        rows.append(row)
        t = np.linspace(0, 1, 60)[:, None]
        edge[item["name"]] = np.concatenate([p + (q - p) * t for p, q in zip(box, np.roll(box, -1, 0))])
    for row in rows:
        gaps = {k: float(cKDTree(v).query(edge[row["name"]])[0].min()) for k, v in edge.items() if k != row["name"]}
        near = min(gaps, key=gaps.get)
        row["nearest"] = dict(name=near, gap_m=round(gaps[near], 1))
    return s, rows, load, unit


def draw(s, rows, load, unit, out):
    from matplotlib.collections import PolyCollection
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle

    fig = Figure(figsize=(4 * len(rows), 8), dpi=70, facecolor="#fbfaf4")
    axes = fig.subplots(2, len(rows), sharey=True)
    for j, row in enumerate(rows):
        t = load(s.refs[row["id"]]["model"]) / unit
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        c /= np.maximum(np.linalg.norm(c, axis=1), 1e-9)[:, None]
        for i, (h, d, side) in enumerate(((0, 1, 1), (1, 0, -1))):
            o = np.argsort(-side * t[:, :, d].mean(1))
            tone = 0.35 + 0.6 * np.clip(0.6 * c[o, 2] + 0.2 * abs(c[o, h]) + 0.2, 0, 1)
            ax = axes[i, j]
            ax.add_collection(PolyCollection(t[o][:, :, [h, 2]], facecolors=np.stack([tone, tone * 0.9, tone * 0.75], 1), edgecolors="none"))
            ax.add_patch(Rectangle((t[:, :, h].min() - 1.5, 0), 0.45, 1.8, color="#1c7c8c"))
            ax.autoscale()
            ax.set_aspect("equal")
            if i == 0:
                ax.set_title(row["name"], fontsize=11)
    fig.tight_layout()
    fig.savefig(out)


def main(city):
    s, rows, load, unit = measure(city)
    folder = paths(city)[0] / "data"
    folder.mkdir(parents=True, exist_ok=True)
    note = "Real metres at door scale, before any enlargement. Blue bar in the drawing is 1.8 m."
    (folder / "buildings.json").write_text(json.dumps(dict(note=note, buildings=rows), indent=1), encoding="utf-8")
    draw(s, rows, load, unit, folder / "buildings.png")
    for r in rows:
        print(json.dumps({k: v for k, v in r.items() if not k.endswith("outline_m")}))


if __name__ == "__main__":
    main(sys.argv[1])
