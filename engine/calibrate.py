"""Screen hypothetical plots against a local Skyrim survey. No parcel or road approvals."""

import json
import math
import sys

import numpy as np
from scipy.ndimage import (
    map_coordinates,
    minimum_filter,
    maximum_filter,
    distance_transform_edt,
    binary_propagation,
    binary_erosion,
)
from scipy.spatial import ConvexHull

from engine.adapters.skyrim import ROOT, validate_base
from engine.schema import load_yaml


def xy(ref):
    return np.array(ref["game_xyz"][:2])


def box(ref):
    # Skyrim exterior yaw is clockwise. Use only near-horizontal buildings.
    rx, ry, rz = ref["rot_rad"]
    if max(abs(rx), abs(ry)) > 0.01:
        raise ValueError(f"Tilted premise {ref['form_id']}")
    lo, hi = np.reshape(ref["bounds_gu"], (2, 3))[:, :2] * ref["scale"]
    c, s = np.cos(rz), np.sin(rz)
    return np.array([lo, [lo[0], hi[1]], hi, [hi[0], lo[1]]]) @ [[c, -s], [s, c]]


def inside(points, polygon, buffer=0):
    result = np.ones(points.shape[:2], bool)
    for a, b, c in ConvexHull(polygon).equations:
        result &= a * points[:, :, 0] + b * points[:, :, 1] + c <= buffer + 1e-8
    return result


def pack(mask, terrain_m, street_distance, cfg):
    # The grid is one metre. A w by h plot needs (w+1) by (h+1) samples.
    # Try both orientations and four sweeps. These are independent witnesses,
    # never added together. A one-metre gap separates accepted rectangles.
    best = []
    for flip in [1, -1]:
        width, height = cfg["plot_m"][::flip]
        pad_w, pad_h = cfg["cottage_pad_m"][::flip]
        if not (0 < pad_w <= width and 0 < pad_h <= height):
            raise ValueError("Cottage does not fit inside plot")
        # Round the centred pad outward to the one-metre lattice.
        pad = (2 * math.ceil(pad_h / 2) + 1, 2 * math.ceil(pad_w / 2) + 1)
        relief = maximum_filter(terrain_m, size=pad) - minimum_filter(
            terrain_m, size=pad
        )
        size = (height + 1, width + 1)
        fits = minimum_filter(mask.astype(np.uint8), size=size, mode="constant", cval=0)
        rows, cols = np.nonzero(
            fits
            & (relief <= cfg["max_pad_relief_m"])
            & (street_distance <= cfg["max_plot_centre_to_street_m"])
        )
        rows -= height // 2
        cols -= width // 2
        for order in [np.lexsort((cols, rows)), np.lexsort((rows, cols))]:
            for indices in (order, order[::-1]):
                taken = np.zeros_like(mask)
                sites = []
                for i in indices:
                    y, x = rows[i], cols[i]
                    region = taken[y : y + height + 1, x : x + width + 1]
                    if not region.any():
                        mid = y + height // 2, x + width // 2
                        sites.append(
                            [
                                int(x),
                                int(y),
                                width,
                                height,
                                float(relief[mid]),
                                float(street_distance[mid]),
                            ]
                        )
                        region[:] = True
                if (len(sites), -sum(s[4] for s in sites)) > (
                    len(best),
                    -sum(s[4] for s in best),
                ):
                    best = sites
    return best


def connected_sites(sites, free, street):
    """Keep a route from every plot edge to the street on a 1 m sample grid."""
    result = []
    vacant = free.copy()
    for site in sites:
        x, y, w, h = site[:4]
        trial = vacant.copy()
        trial[y : y + h + 1, x : x + w + 1] = False
        # Allow a grid step on both sides of each candidate path centre.
        centres = binary_erosion(trial, structure=np.ones((3, 3)))
        reached = binary_propagation(street & centres, mask=centres)

        def access(site):
            x, y, w, h = site[:4]
            return (
                reached[max(0, y - 2) : y + h + 3, x : x + w + 1].any()
                or reached[y : y + h + 1, max(0, x - 2) : x + w + 3].any()
            )

        if access(site) and all(access(other) for other in result):
            result.append(site)
            vacant = trial
    return result


def screen(spec, refs, cells, grid, meta, scale, units, detail=False, plot=None):
    cfg = spec["calibration"]
    factor = scale / units
    a, b = cfg["road_chains"][0][0], cfg["road_chains"][0][-1]
    origin = xy(refs[a])
    direction = xy(refs[b]) - origin
    u, v = direction / np.linalg.norm(direction)
    basis = np.array([[u, -v], [v, u]])
    buildings = [refs[key] for key in cfg["premises"]]
    boundary = np.vstack(
        [[xy(refs[key]) for key in cfg["perimeter"]]]
        + [xy(r) + box(r) for r in buildings]
    )
    poly = (boundary - origin) @ basis * factor
    low = np.floor(poly.min(axis=0))
    high = np.ceil(poly.max(axis=0))
    gx, gy = np.meshgrid(*(np.arange(i, j + 1) for i, j in zip(low, high)))
    points = np.stack((gx, gy), axis=-1)
    gu = points @ basis.T / factor + origin
    pixels = (gu - meta["origin_nw_game_xy"]) / meta["pixel_step_game_xy"]

    def sample(array):
        return map_coordinates(
            array, pixels.transpose(2, 0, 1)[::-1], order=1, cval=np.nan
        )

    terrain = sample(grid)
    dzdy, dzdx = np.gradient(grid, *meta["pixel_step_game_xy"][::-1])
    slope = 100 * np.hypot(sample(dzdx), sample(dzdy))
    hull = inside(points, poly)
    if not np.isfinite(terrain[hull]).all():
        raise ValueError("Survey does not cover envelope")
    level = cells[tuple(refs[cfg["water_reference"]]["cell"])]["xclw_raw_gu"]
    if not grid.min() < level < grid.max():
        raise ValueError("Invalid local reference level")
    dry = (terrain - level) * factor >= cfg["min_height_over_water_m"]
    gentle = slope <= cfg["max_ground_grade_pct"]
    street = np.zeros_like(hull)
    width = spec["infrastructure"]["freight"]["road_width_primary_m"]
    for chain in cfg["road_chains"]:
        line = np.array([(xy(refs[key]) - origin) @ basis * factor for key in chain])
        for start, end in zip(line, line[1:]):
            delta = end - start
            t = np.clip((points - start) @ delta / (delta @ delta), 0, 1)
            street |= (
                np.linalg.norm(points - start - t[:, :, None] * delta, axis=2)
                <= width / 2 + cfg["road_shoulder_m"]
            )
    protected = np.zeros_like(hull)
    for r in buildings:
        # Move pivots with the terrain but leave buildings human-sized.
        polygon = ((xy(r) - origin) * factor + box(r) / units) @ basis
        protected |= inside(points, polygon, cfg["premises_buffer_m"])
    available = hull & dry & gentle & ~street & ~protected
    sites = pack(available, terrain * factor, distance_transform_edt(~street), cfg)
    budget = int(
        available.sum() * (1 - cfg["commons_fraction"]) / math.prod(cfg["plot_m"])
    )
    sites.sort(
        key=lambda s: (
            s[4] > spec["architecture"]["undercroft_flag_relief_m"],
            s[5],
            s[4],
        )
    )
    connected = connected_sites(
        sites, available | (street & hull & dry & ~protected), street
    )
    households = len(buildings) + min(budget, len(connected))
    bridge = refs[cfg["bridge"]]
    span = (
        np.ptp(np.reshape(bridge["bounds_gu"], (2, 3)), axis=0)[:2].max()
        * bridge["scale"]
    )
    result = dict(
        scale=scale,
        units_per_m=units,
        gate_distance_m=round(np.linalg.norm(direction) * factor, 1),
        bridge_bounds_long_axis_m=round(span * factor, 1),
        envelope_m2=round(ConvexHull(poly).volume),
        dry_gentle_m2=int((hull & dry & gentle).sum()),
        remaining_m2=int(available.sum()),
        area_slots=budget,
        packed_slots=len(sites),
        connected_slots=len(connected),
        screened_households=households,
    )
    if detail:
        result.update(
            sites=connected,
            local_grid_origin_m=low.tolist(),
            basis=basis.tolist(),
            pivot_gu=origin.tolist(),
        )
        result["site_columns"] = [
            "grid_x",
            "grid_y",
            "width_m",
            "depth_m",
            "pad_relief_m",
            "street_distance_m",
        ]
        result["dry_screen_pass"] = (
            households >= spec["enlargement"]["target_households"]
        )
        if plot is not None:
            plot.update(
                masks=[hull, available, street & hull, protected & hull],
                boundary=poly[ConvexHull(poly).vertices] - low,
                north=basis[1],
                gates=np.array(
                    [
                        ((xy(refs[key]) - origin) * factor) @ basis - low
                        for key in [a, b, cfg["road_chains"][1][-1]]
                    ]
                ),
            )
    return result


def crossing(refs, cells, grid, meta, cfg):
    bridge = refs[cfg["bridge"]]
    theta = bridge["rot_rad"][2]
    # Sample the long local Y axis through the pivot. Interpolation cannot add detail.
    if abs(bridge["rot_rad"][0]) + abs(bridge["rot_rad"][1]) > 0.01:
        raise ValueError("Bridge transect requires a horizontal reference")
    d = np.arange(-4096, 4097)
    gu = xy(bridge) + d[:, None] * np.array([np.sin(theta), np.cos(theta)])
    ij = (gu - meta["origin_nw_game_xy"]) / meta["pixel_step_game_xy"]
    profile = map_coordinates(grid, ij.T[::-1], order=1, cval=np.nan)
    level = cells[tuple(bridge["cell"])]["xclw_raw_gu"]
    mid = len(d) // 2
    if not profile[mid] < level:
        raise ValueError("Check bridge axis and water datum")
    banks = np.flatnonzero(profile >= level)
    start, end = banks[banks < mid][-1], banks[banks > mid][0]
    return round(
        (end - start) * meta["linear_scale_multiplier"] / meta["game_units_per_m"], 1
    )


def run(slug):
    folder = ROOT / "pipeline" / "cities" / slug
    base = folder / "base"
    spec = load_yaml(ROOT / "cities" / slug / "city.yaml")
    meta = validate_base(base, spec)
    cfg = spec["calibration"]
    refs = {
        r["form_id"]: r
        for r in json.loads((base / "refs.json").read_text(encoding="utf-8"))
    }
    cells = {
        tuple(r["cell"]): r
        for r in json.loads((base / "cells.json").read_text(encoding="utf-8"))
    }
    grid = np.load(base / "height_gu.npy", allow_pickle=False)
    doors = [refs[k] for k in cfg["doors"]]
    if any(r["name"] != cfg["door_base"] for r in doors):
        raise ValueError("Door proxy changed")
    heights = [(r["bounds_gu"][5] - r["bounds_gu"][2]) * r["scale"] for r in doors]
    door_units = (
        float(np.median(heights))
        / spec["enlargement"]["human_scale_caps_m"]["door_height_m"]
    )
    args = (spec, refs, cells, grid, meta)
    trials = [screen(*args, m, door_units) for m in cfg["scales"]]
    if not math.isclose(door_units, meta["game_units_per_m"]):
        raise ValueError("Survey scale no longer agrees with the door proxy")
    old = cfg["former_case"]
    former = screen(*args, old["scale"], old["units"])
    plot = {}
    current = screen(
        *args, meta["linear_scale_multiplier"], meta["game_units_per_m"], True, plot
    )
    sensitivity = {}
    for key, changes in cfg["sensitivity"].items():
        trial_spec = spec | {"calibration": cfg | changes}
        sensitivity[key] = {
            str(m): screen(trial_spec, *args[1:], m, door_units)["connected_slots"]
            for m in cfg["scales"]
            if abs(m - current["scale"]) <= 0.5
        }
    stones = {k: refs[k]["name"] for k in cfg["approach_stones"]}
    data = dict(
        door_heights_gu=heights,
        trials=trials,
        current=current,
        former=former,
        sensitivity=sensitivity,
        approach_stones=stones,
        water_crossing_m=crossing(refs, cells, grid, meta, cfg),
    )
    print(
        "scale  gates  bridge  envelope  dry/gentle  remaining  area  packed  connected  premises"
    )
    for row in trials + [former]:
        print(*(v for k, v in row.items() if k != "units_per_m"))
    print(sensitivity, data["water_crossing_m"], stones)
    (folder / "calibration.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    if not current["dry_screen_pass"]:
        raise ValueError("The chosen number of homes does not pass the terrain screen")
    return spec, data, plot, folder


def draw(spec, data, plot, folder):
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle
    from matplotlib.colors import ListedColormap

    ink, paper, green, ochre = "#173b3b", "#f7f4eb", "#076e68", "#e6a43d"
    colors = [paper, "#dbd4c0", "#d1e4d8", "#a59984", ink]
    fig = Figure(figsize=(15, 9), facecolor=paper)
    current = data["current"]
    enl = spec["enlargement"]
    count = enl["target_households"] - len(spec["calibration"]["premises"])

    def note(x, y, label, size=11, bold=False, color=ink):
        fig.text(
            x, y, label, size=size, color=color, weight="bold" if bold else "normal"
        )

    note(
        0.04,
        0.94,
        "TAMRIEL EXPANDED     /     SETTLEMENT STUDY                                          SCALE AND OCCUPANCY",
        11,
        True,
    )
    note(
        0.04,
        0.866,
        f"{spec['meta']['display_name']}    /    {enl['target_population']} residents, {enl['target_households']} occupied premises",
        24,
        True,
    )
    note(
        0.04,
        0.815,
        f"Trial layout at {current['scale']}× door-calibrated scale     •     {current['gate_distance_m']:g} m between gates     •     {current['envelope_m2'] / 10000:.2f} ha in the study boundary",
    )
    ax = fig.add_axes([0.035, 0.195, 0.58, 0.58])
    surface = np.zeros_like(plot["masks"][0], dtype=int)
    for i, mask in enumerate(plot["masks"], 1):
        surface[mask] = i
    ax.imshow(
        surface, cmap=ListedColormap(colors), origin="lower", interpolation="nearest"
    )
    ax.fill(*plot["boundary"].T, facecolor="none", edgecolor=ink, lw=1)
    for x, y, w, h, *_ in current["sites"][:count]:
        ax.add_patch(Rectangle((x, y), w, h, fc=ochre, ec="#855324", lw=0.8))
    for (x, y), name, offset in zip(
        plot["gates"],
        ["South gate", "North gate", "East gate"],
        [(0, 13), (-2, 13), (0, -17)],
    ):
        ax.scatter(x, y, s=43, c="white", edgecolors=ink)
        ax.annotate(
            name,
            (x, y),
            xytext=offset,
            textcoords="offset points",
            ha="center",
            weight="bold",
            color=ink,
            bbox=dict(fc=paper, ec="none", pad=1),
        )
    ax.plot([0, 25], [1, 1], color=ink, lw=3)
    ax.text(12.5, 4, "25 m", ha="center", color=ink)
    nx, ny = plot["north"]
    ax.annotate(
        "N",
        (-0.08 + 0.085 * nx, 0.74 + 0.13 * ny),
        xytext=(-0.08, 0.74),
        annotation_clip=False,
        xycoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.6),
        color=ink,
        weight="bold",
    )
    ax.set_axis_off()
    for i, (col, title) in enumerate(
        [
            (ink, "Existing sites + buffers"),
            (ochre, "Possible new plots"),
            (colors[3], "Road reserves"),
            (colors[2], "Other screened land"),
        ]
    ):
        note(0.04 + i * 0.149, 0.131, "■", 14, True, col)
        note(0.055 + i * 0.149, 0.133, title, 9)
    note(0.645, 0.724, "Additional plots found", 16, True)
    note(0.645, 0.678, "Each trial keeps the same six existing sites.", 10)
    for index, (m, tight) in enumerate(data["sensitivity"]["cautious"].items()):
        n = next(r["connected_slots"] for r in data["trials"] if r["scale"] == float(m))
        y = 0.60 - index * 0.085
        note(0.645, y, f"{float(m):g}×", 12, True)
        for k, (val, col) in enumerate([(n, "#98bcb1"), (tight, green)]):
            pos = y + 0.011 - k * 0.026
            length = (
                0.22
                * val
                / max(
                    1,
                    max(
                        r["connected_slots"]
                        for r in data["trials"]
                        if str(r["scale"]) in data["sensitivity"]["cautious"]
                    ),
                )
            )
            fig.add_artist(
                Rectangle(
                    (0.70, pos), length, 0.018, color=col, transform=fig.transFigure
                )
            )
            note(0.706 + length, pos - 0.001, str(val), 10, True)
    note(0.645, 0.248, "■   Base case", 11, True, "#52847c")
    note(0.645, 0.208, "■   Tighter slope and access limits", 11, True, green)
    note(0.645, 0.145, f"Design allowance     /     {count} new plots", 12, True)
    note(
        0.04,
        0.054,
        "Source   /   Local Skyrim.esm survey. Coloured plots test space only. Access, grading, fire separation and utility routes still need design.",
        10,
    )
    fig.savefig(folder / "calibration.png", dpi=125)


if __name__ == "__main__":
    draw(*run(sys.argv[1]))
