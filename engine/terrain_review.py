"""Draw a local survey sheet from the validated Skyrim exterior grid and references."""

from __future__ import annotations

import json
import sys

import numpy as np
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from engine.adapters.skyrim import CELL, QUADS, ROOT, STEP, validate_base
from engine.schema import load_yaml

INK = "#172e30"
PAPER = "#f5f3e9"


def _labels(ax, points, box, overview):
    left, bottom, width, height = box
    for right in (False, True):
        group = sorted(
            (y, x, label) for x, y, label in points if (x > left + width / 2) == right
        )
        # Spread leader ends vertically in map order so adjacent pivots stay legible.
        gap = 0.062
        prev = 0
        # Keep text off approach roads that run close to the left map edge.
        inset = (
            overview
            and group
            and not right
            and min(x for _, x, _ in group) < left + width * 0.2
        )
        for i, (y, x, label) in enumerate(group):
            line_y = min(
                1 - gap * (len(group) - i), max(prev + gap, (y - bottom) / height)
            )
            prev = line_y
            ax.annotate(
                label,
                (x, y),
                xytext=(0.98 if right else 0.54 if inset else 0.02, line_y),
                textcoords="axes fraction",
                ha="right" if right else "left",
                va="center",
                fontsize=9,
                color="white",
                weight="bold",
                bbox=dict(boxstyle="round,pad=0.32", fc=INK, ec="none"),
                arrowprops=dict(arrowstyle="-", lw=1.25, color="white", shrinkB=2),
                zorder=5,
            )
            ax.scatter(
                x, y, s=55, c="#e25427", edgecolors="white", linewidths=1.35, zorder=6
            )


def draw(city):
    spec = load_yaml(ROOT / "cities" / city / "city.yaml")
    terrain = spec["terrain"]
    folder = ROOT / "pipeline" / "cities" / city / "base"
    meta = validate_base(folder, spec)
    z = np.load(folder / "height_gu.npy", allow_pickle=False)
    refs = json.loads((folder / "refs.json").read_text(encoding="utf-8"))
    cells = json.loads((folder / "cells.json").read_text(encoding="utf-8"))
    west, north = np.array(meta["origin_nw_game_xy"]) / CELL
    h, w = (np.array(z.shape) - 1) / QUADS
    full = (west, north - h, w, h)
    cx, cy = terrain.get("review_detail_xy", [west + w / 2, north - h / 2])
    size = terrain.get("review_detail_width", min(w, h) / 2)
    detail = (cx - size / 2, cy - size / 2, size, size)
    marks = [
        (a["game_xyz"][0] / CELL, a["game_xyz"][1] / CELL, a["label"])
        for a in meta["landmarks"].values()
    ]
    roads = [
        r["game_xyz"][:2]
        for r in refs
        if not r["disabled"]
        and r["name"].startswith(
            ("RoadCurve", "RoadChunk", "RoadStraight", "RoadSCurve", "Road3way")
        )
    ]
    cmap = LinearSegmentedColormap.from_list(
        "relief", ["#758978", "#afbd94", "#c1b591", "#bcac92", "#e2dbce"]
    )
    rgb = LightSource(azdeg=315, altdeg=45).shade(
        z,
        cmap=cmap,
        dx=STEP,
        dy=STEP,
        vmin=np.percentile(z, 5),
        vmax=np.percentile(z, 98),
        blend_mode="soft",
    )
    # Highlight only samples below the local cell value. Do not infer water
    # across missing cells, sentinel values, waterfalls or stream meshes.
    for cell in cells:
        level = cell.get("xclw_raw_gu")
        if level is None or not z.min() <= level <= z.max():
            continue
        x, y = cell["cell"]
        i, j = int(north - y - 1) * QUADS, int(x - west) * QUADS
        cut = np.s_[i : i + QUADS, j : j + QUADS]
        rgb[cut][z[cut] < level, :3] = [0.17, 0.45, 0.52]
    fig = Figure(figsize=(16, 10), facecolor=PAPER)
    title = spec["meta"]["display_name"]
    fig.text(
        0.044, 0.935, f"{title}  /  Terrain survey", size=24, weight="bold", color=INK
    )
    fig.text(
        0.956,
        0.94,
        f"{meta['tiles_extracted']} tiles     /     {meta['shared_edges_checked']} shared edges     /     {len(marks)} landmarks",
        ha="right",
        size=13,
        color=INK,
    )
    fig.text(
        0.045,
        0.892,
        "SKYRIM SE     /     TAMRIEL EXPANDED     •     NORTH UP     •     CELL COORDINATES",
        size=10,
        color="#516969",
        weight="bold",
    )
    pad = 0.5 / QUADS
    for n, (box, heading) in enumerate(
        ((full, "01   Survey limits"), (detail, "02   Settlement detail"))
    ):
        x, y, width, height = box
        ax = fig.add_axes([0.045 + n * 0.482, 0.168, 0.428, 0.685])
        ax.set_title(heading, loc="left", fontsize=13, color=INK, weight="bold", pad=9)
        ax.imshow(
            rgb,
            extent=[west - pad, west + w + pad, north - h - pad, north + pad],
            origin="upper",
            interpolation="bilinear",
        )
        ax.set(
            xlim=(x, x + width),
            ylim=(y, y + height),
            xticks=np.arange(np.ceil(x), x + width, 1),
            yticks=np.arange(np.ceil(y), y + height, 1),
        )
        ax.tick_params(labelsize=9, colors=INK, length=3)
        ax.grid(color="white", alpha=0.34, lw=0.7)
        if roads:
            ax.scatter(
                *(np.array(roads) / CELL).T,
                s=12 if n else 5,
                c="#ffdb82",
                edgecolors="#64462a",
                linewidths=0.4,
                zorder=3,
            )
        if not n:
            ax.add_patch(
                Rectangle(detail[:2], size, size, fill=False, ec="white", lw=1.7)
            )
        selected = [
            p
            for p in marks
            if (abs(p[0] - cx) <= size / 2 and abs(p[1] - cy) <= size / 2) == bool(n)
        ]
        _labels(ax, selected, box, overview=not n)
    for x, color, label in [
        (0.045, "#e25427", "Required reference"),
        (0.259, "#bf8b35", "Road piece origin"),
        (0.47, "#2b7385", "Terrain below cell water level"),
        (0.763, INK, "White box   /   detail area"),
    ]:
        fig.text(x, 0.092, "●", size=13, color=color)
        fig.text(x + 0.019, 0.092, label, size=11, color=INK)
    fig.text(
        0.045,
        0.048,
        "Source   /   Local Skyrim.esm     •     Ground heights exclude bridges and buildings. Water shading is approximate. Road points show object positions only.",
        size=10,
        color="#425c59",
    )
    target = folder.parent / "terrain_review.png"
    fig.savefig(target, dpi=130)
    return target


if __name__ == "__main__":
    print(draw(sys.argv[1]))
