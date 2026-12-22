"""Local Riverwood-style hydraulic feasibility screens. No observed flows are inferred."""

from __future__ import annotations

from itertools import combinations
import json
import math
import sys

import numpy as np
from scipy.ndimage import (
    map_coordinates,
    label,
    binary_dilation,
    distance_transform_edt,
)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from engine.adapters.skyrim import CELL, ROOT, validate_base
from engine.calibrate import screen, xy, box, inside
from engine.schema import load_yaml
from engine.layers.checks import water_demand

G = 9.81


class Survey:
    def __init__(self, spec, base):
        self.meta = validate_base(base, spec)
        self.refs = {
            r["form_id"]: r
            for r in json.loads((base / "refs.json").read_text(encoding="utf-8"))
        }
        self.cells = {
            tuple(c["cell"]): c
            for c in json.loads((base / "cells.json").read_text(encoding="utf-8"))
        }
        self.spec = spec
        self.cfg = spec["hydrology"]
        self.cal = spec["calibration"]
        self.units = self.meta["game_units_per_m"]
        self.factor = self.meta["linear_scale_multiplier"] / self.units
        self.datum = self.water(self.point(self.cal["water_reference"]))
        self.raw = np.load(base / "height_gu.npy", allow_pickle=False)
        self.z = (self.raw - self.datum) * self.factor
        self.plot = {}
        self.stages = self.cfg["stages_m"]
        if self.water(self.point(self.cal["bridge"])) != self.datum:
            raise ValueError("Bridge and mill no longer share a local water datum")

    def point(self, key):
        return xy(self.refs[key])

    def water(self, point):
        level = self.cells[tuple(np.floor(np.array(point) / CELL).astype(int))][
            "xclw_raw_gu"
        ]
        if not self.meta["z_min_game_units"] <= level <= self.meta["z_max_game_units"]:
            raise ValueError("Missing or sentinel water level at control point")
        return level

    def grid_xy(self, points):
        return (np.asarray(points) - self.meta["origin_nw_game_xy"]) / self.meta[
            "pixel_step_game_xy"
        ]

    def ground(self, points):
        ij = self.grid_xy(points)
        z = map_coordinates(self.z, ij.reshape(-1, 2).T[::-1], order=1, cval=np.nan)
        if not np.isfinite(z).all():
            raise ValueError("Transect outside survey")
        return z.reshape(ij.shape[:-1])

    def trace(self, points):
        chain = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1) * self.factor)
        ]
        if np.any(np.diff(chain) <= 0):
            raise ValueError("Repeated route station")
        d = np.linspace(0, chain[-1], math.ceil(chain[-1]) + 1)
        return d, np.column_stack([np.interp(d, chain, v) for v in np.array(points).T])

    def section(self, point, axis, distances):
        return self.ground(point + distances[:, None] * axis / self.factor)


def axes(ref):
    yaw = ref["rot_rad"][2]
    return np.array([np.cos(yaw), -np.sin(yaw)]), np.array([np.sin(yaw), np.cos(yaw)])


def wetted(dist, z, stage, at=0):
    """Width and submerged area of the connected depression at a station."""
    i = np.argmin(abs(dist - at))
    if z[i] >= stage:
        return 0.0, 0.0
    banks = np.flatnonzero(z >= stage)
    if not len(banks) or banks[0] >= i or banks[-1] <= i:
        return None, None
    lo, hi = banks[banks < i][-1], banks[banks > i][0]

    def edge(j, k):
        return dist[j] + (stage - z[j]) * (dist[k] - dist[j]) / (z[k] - z[j])

    x = np.r_[edge(lo, lo + 1), dist[lo + 1 : hi], edge(hi, hi - 1)]
    depth = np.r_[0, stage - z[lo + 1 : hi], 0]
    return float(x[-1] - x[0]), float(np.sum(np.diff(x) * (depth[1:] + depth[:-1]) / 2))


def cascade(s):
    """Compare cell-only water with a local sloping transition at the falls."""
    rc = s.cfg["river"]
    cfg = rc["cascade"]
    a, b = np.array(cfg["start_xy_gu"]), np.array(cfg["end_xy_gu"])
    high, low = (np.array([s.water(a), s.water(b)]) - s.datum) * s.factor
    if high <= low or low != 0:
        raise ValueError("Cascade must end in the local pool")
    plane = np.full(s.z.shape, -np.inf)
    step = int(CELL / s.meta["pixel_step_game_xy"][0])
    for (i, j), cell in s.cells.items():
        raw = cell.get("xclw_raw_gu")
        if (
            raw is None
            or not s.meta["z_min_game_units"] <= raw <= s.meta["z_max_game_units"]
        ):
            continue
        x, y = s.grid_xy([i * CELL, (j + 1) * CELL]).astype(int)
        plane[y : y + step, x : x + step] = (raw - s.datum) * s.factor
    starts = [points[0] for points in s.cfg["mill"]["race"]["banks_xy_gu"].values()]
    indices = np.rint(
        s.grid_xy([*starts, rc["upstream_xy_gu"], s.point(s.cal["bridge"])])
    ).astype(int)[:, ::-1]

    def connected():
        ids = label(s.z < plane)[0][tuple(indices.T)]
        return bool(ids[0] and np.all(ids == ids[0]))

    before = connected()
    length = np.linalg.norm(b - a) * s.factor
    direction = (b - a) * s.factor / length

    def project(delta):
        return delta @ direction, delta @ np.array([-direction[1], direction[0]])

    y, x = np.indices(s.z.shape)
    delta = (
        (np.stack([x, y], axis=-1) - s.grid_xy(a))
        * s.meta["pixel_step_game_xy"]
        * s.factor
    )
    along, across = project(delta)

    def within(u, v):
        return (u >= 0) & (u <= length) & (abs(v) <= cfg["half_width_m"])

    for key in cfg["effects"]:
        if not within(*project((s.point(key) - a) * s.factor)):
            raise ValueError("Trial cascade misses a waterfall marker")
    band = within(along, across)
    plane[band] = high + (low - high) * along[band] / length
    s.plot["reach_water"] = plane
    return dict(
        raw_connected=before,
        trial_connected=connected(),
        fall_m=high - low,
        run_m=length,
    )


def river(s, centre, cross):
    # Restrict connectivity to the local reach, excluding neighbouring water planes.
    mask = np.zeros_like(s.z, dtype=bool)
    for (x, y), c in s.cells.items():
        if c.get("xclw_raw_gu") == s.datum:
            j, i = s.grid_xy([x * CELL, (y + 1) * CELL]).astype(int)
            w = int(CELL / s.meta["pixel_step_game_xy"][0])
            mask[i : i + w, j : j + w] = True
    rc = s.cfg["river"]
    nodes = [
        rc["upstream_xy_gu"],
        rc["downstream_xy_gu"],
        s.point(s.cal["bridge"]),
        centre,
        rc["bypass_xy_gu"],
    ]
    indices = np.rint(s.grid_xy(nodes)).astype(int)[:, ::-1]
    d = np.arange(-160, 90.1, 0.25)
    z = s.section(centre, cross, d)
    # The opposite channel lies on the far side of the island. Cut one branch
    # at a time across the full control section and check the other for continuity.
    yy, xx = np.indices(mask.shape)
    delta = (
        (np.stack([xx, yy], axis=-1) - s.grid_xy(centre))
        * s.meta["pixel_step_game_xy"]
        * s.factor
    )
    along = delta @ np.array([-cross[1], cross[0]])
    across = delta @ cross
    line = abs(along) <= abs(s.meta["pixel_step_game_xy"][0]) * s.factor

    def through(wet, side, control):
        comp = label(wet & ~(line & side))[0]
        ids = comp[tuple(indices[[0, 1, 2, control]].T)]
        return bool(ids[0] and np.all(ids == ids[0]))

    out = []
    for stage in s.stages:
        wet = (s.z < stage) & mask
        widths = [
            wetted(d, z, stage, station)
            for station in (0, rc["main_section_station_m"])
        ]
        out.append(
            dict(
                stage_m=stage,
                arm_width_m=widths[0][0],
                arm_area_m2=widths[0][1],
                main_width_m=widths[1][0],
                main_area_m2=widths[1][1],
                mill_path=through(wet, across < rc["island_section_station_m"], 3),
                main_path=through(wet, across >= rc["island_section_station_m"], 4),
                separate_at_section=bool(
                    z[(d > rc["main_section_station_m"]) & (d < 0)].max() >= stage
                ),
            )
        )
    s.plot.update(section=(d, z), water_mask=mask)
    return out


def intersects_box(points, lo, hi):
    for start, end in zip(points, points[1:]):
        enter, leave = 0.0, 1.0
        for x, delta, low, high in zip(start, end - start, lo, hi):
            if delta == 0:
                if not low <= x <= high:
                    leave = -1
                    break
                continue
            a, b = sorted(((low - x) / delta, (high - x) / delta))
            enter, leave = max(enter, a), min(leave, b)
        if enter <= leave:
            return True
    return False


def race(s, centre):
    cfg = s.cfg["mill"]["race"]
    w, h = cfg["width_m"], cfg["flow_depth_m"]
    result = {}
    s.plot["routes"] = {}
    for name, waypoints in cfg["banks_xy_gu"].items():
        d, path = s.trace([*waypoints, centre])
        z = s.ground(path)
        high = (s.water(path[0]) - s.datum) * s.factor
        start = high - cfg["intake_loss_m"]
        end = cfg["delivery_level_m"]
        if z[0] >= start - h or start <= end:
            raise ValueError("No submerged intake or insufficient gravity fall")
        slope = (start - end) / d[-1]
        flow = (
            w
            * h
            * (w * h / (w + 2 * h)) ** (2 / 3)
            * math.sqrt(slope)
            / cfg["manning_n"]
        )
        invert = np.linspace(start, end, len(d)) - h
        clearance = invert - z

        def length(mask):
            return float(np.diff(d)[mask[1:] & mask[:-1]].sum())

        water = np.array(
            [
                (s.water(q) - s.datum) * s.factor
                if abs(
                    s.cells[tuple(np.floor(q / CELL).astype(int))].get(
                        "xclw_raw_gu", 1e30
                    )
                )
                < 1e6
                else -np.inf
                for q in path
            ]
        )
        building = s.refs[s.cfg["mill"]["building"]]
        # Segment intersection with the oriented building box, expanded by
        # half the trough width. Test even between sampled terrain stations.
        local = (
            (np.vstack([waypoints, centre]) - s.plot["new_mill"])
            @ np.array(axes(building)).T
            * s.factor
        )
        bounds = (
            np.reshape(building["bounds_gu"], (2, 3))[:, :2]
            * building["scale"]
            / s.units
        )
        overlap = intersects_box(local, bounds[0] - w / 2, bounds[1] + w / 2)
        result[name] = dict(
            intersects_mill_bounds=overlap,
            length_m=d[-1],
            gross_head_m=high,
            fall_pct=100 * slope,
            uniform_capacity_m3s=flow,
            peak_cut_m=max(0, -clearance.min()),
            peak_support_m=max(0, clearance.max()),
            tall_length_m=length(clearance > cfg["tall_support_m"]),
            over_water_m=length(z < water),
            submerged_invert_m=length((invert < water) & (z < water)),
        )
        s.plot["routes"][name] = (path, d, z, invert)
    return result


def island_access(s):
    """Trace the game's walkway pivots, then test a direct link across the island."""
    result = {}
    s.plot["access"] = {}
    for key, markers in s.cfg["mill"]["access"].items():
        d, path = s.trace([s.point(k) for k in markers])
        z = s.ground(path)
        length, link = s.trace([path[-1], s.plot["new_mill"]])
        ground = s.ground(link)
        s.plot["access"][key] = (path, link)
        result[key] = dict(
            length_m=d[-1],
            bank_levels_m=[z[0], z[-1]],
            island_link_m=length[-1],
            link_low_m=ground.min(),
            stages=[
                dict(
                    stage_m=level,
                    wet_length_m=wetted(d, z, level, d[z.argmin()])[0],
                    dry_link=bool(ground.min() > level),
                )
                for level in s.stages
            ],
        )
    return result


def mill(s):
    m = s.cfg["mill"]
    wheel = s.refs[m["wheel"]]
    pivot = xy(wheel)
    cross, _ = axes(wheel)
    offset = cross * np.mean(m["rim_x_gu"])
    centre = pivot + offset - cross * m["shift_toward_island_m"] / s.factor
    height = wheel["game_xyz"][2] - s.datum
    rim = np.array(m["rim_z_gu"])
    # The whole assembly keeps the original relative pivot offsets at human scale.
    naive = height * s.factor + rim / s.units
    reset = (height + rim) / s.units
    mill = s.point(m["building"])
    new_mill = centre + (mill - pivot - offset) / s.meta["linear_scale_multiplier"]
    radius = np.ptp(rim) / s.units / 2
    u = np.linspace(-radius, radius, 71)
    lower = reset.mean() - np.sqrt(np.maximum(0, radius**2 - u**2))
    edges = np.linspace(-0.5, 0.5, 9) * np.ptp(m["rim_x_gu"]) / s.units
    bottom = s.ground(
        centre + (edges[:, None, None] * cross + u[:, None] * axes(wheel)[1]) / s.factor
    )
    clearance = (lower - bottom).min()
    area = np.ptp(m["rim_x_gu"]) / s.units * max(0, -reset[0])
    target = m["comparison_shaft_kw"]
    kinetic = 0.5 * area * m["stream_cp"]
    head = min(reset[1], m["race"]["delivery_level_m"])
    if head <= 0 or kinetic <= 0:
        raise ValueError("Wheel geometry cannot engage the reference pool")
    shaft = [
        dict(
            efficiency=e,
            required_m3s=target / (G * head * e),
            outputs_kw=[G * head * e * q for q in m["wheel_flows_m3s"]],
        )
        for e in m["wheel_efficiencies"]
    ]
    s.plot.update(centre=centre, new_mill=new_mill)
    stages = river(s, centre, cross)
    for record in stages:
        immersion = np.clip(record["stage_m"] - reset[0], 0, 2 * radius)
        record["immersion_m"] = float(immersion)
        record["pivot_ground_exposed"] = bool(s.ground(new_mill) > record["stage_m"])
    return dict(
        naive_rim_m=naive.tolist(),
        naive_bed_m=float(s.ground(pivot + offset / s.meta["linear_scale_multiplier"])),
        paddle_centre_xy_gu=centre.tolist(),
        reset_rim_m=reset.tolist(),
        reset_bed_m=float(s.ground(centre)),
        mill_pivot_xy_gu=new_mill.tolist(),
        mill_ground_m=float(s.ground(new_mill)),
        mill_pivot_height_m=(s.refs[m["building"]]["game_xyz"][2] - s.datum) / s.units,
        min_bed_gap_m=clearance,
        swept_area_m2=area,
        required_current_m_s=(target / kinetic) ** (1 / 3),
        current_outputs_kw=[kinetic * v**3 for v in m["speeds_m_s"]],
        comparison_head_m=head,
        shaft_trials=shaft,
        stages=stages,
        races=race(s, centre),
        access=island_access(s),
    )


def bridge(s):
    cfg = s.cfg["bridge"]
    ref = s.refs[s.cal["bridge"]]
    _, axis = axes(ref)
    centre = xy(ref)
    half = cfg["opening_m"] / 2
    deck = cfg["deck_level_m"]
    soffit = deck - cfg["structural_depth_m"]
    d = np.arange(-150.0, 150.01, 0.1)
    z = s.section(centre, axis, d)
    piers = np.linspace(-half, half, cfg["spans"] + 1)[1:-1]
    clear = (abs(d) < half) & ~np.any(
        abs(d[:, None] - piers) < cfg["pier_width_m"] / 2, axis=1
    )
    rows = []
    for stage in s.stages:
        width, area = wetted(d, z, stage)
        depth = np.maximum(0, np.minimum(soffit, stage) - z)
        opening = float(depth[clear].sum() * (d[1] - d[0]))
        rows.append(
            dict(
                stage_m=stage,
                width_m=width,
                unobstructed_m2=area,
                open_m2=opening,
                effective_m2=[opening * (1 - b) for b in cfg["blockage_fractions"]],
                freeboard_m=soffit - stage,
                margin_ok=bool(soffit - stage >= cfg["trial_clearance_m"]),
            )
        )
    approaches = {}
    s.plot["approaches"] = {}
    for name, sign in [("village", 1), ("far", -1)]:
        turn = cfg["approaches"][name]
        a = centre + sign * axis * half / s.factor
        keys = turn["markers"]
        _, direct = s.trace([a] + [s.point(k) for k in keys])
        b = s.point(keys[-1])
        tangent = np.array(turn["tangent_xy"])
        tangent = tangent / np.linalg.norm(tangent)
        left, right = turn["handles_m"]
        u = np.linspace(0, 1, 201)[:, None]
        path = (
            (1 - u) ** 3 * a
            + 3 * u * (1 - u) ** 2 * (a + sign * axis * left / s.factor)
            + 3 * u * u * (1 - u) * (b - tangent * right / s.factor)
            + u**3 * b
        )
        delta = np.gradient(path * s.factor, axis=0)
        accel = np.gradient(delta, axis=0)
        speed = np.linalg.norm(delta, axis=1)
        radius = speed**3 / np.maximum(
            abs(delta[:, 0] * accel[:, 1] - delta[:, 1] * accel[:, 0]), 1e-10
        )
        chain = np.r_[
            0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1) * s.factor)
        ]
        freight = s.spec["infrastructure"]["freight"]
        span = np.linspace(-0.5, 0.5, 11) * freight["road_width_primary_m"]
        normal = delta[:, ::-1] * [-1, 1] / speed[:, None]
        ground = s.ground(
            path[:, None, :] + normal[:, None, :] * span[:, None] / s.factor
        )
        station = chain / chain[-1]
        road = (
            deck
            + (ground[-1, 5] - deck) * station
            - turn["dip_m"] * np.sin(np.pi * station) ** 2
        )
        grade = 100 * abs(np.gradient(road, chain)).max()
        approaches[name] = dict(
            length_m=chain[-1],
            tie_in_m=ground[-1, 5],
            minimum_natural_m=ground.min(),
            direct_marker_min_m=s.ground(direct).min(),
            min_radius_m=radius.min(),
            trial_grade_pct=grade,
            grade_ok=bool(grade <= freight["max_cart_grade_pct"]),
            radius_ok=bool(radius.min() >= freight["turning_radius_m"]),
            max_fill_m=max(0, (road[:, None] - ground).max()),
            max_cut_m=max(0, (ground - road[:, None]).max()),
            min_grade_line_m=road.min(),
        )
        s.plot["approaches"][name] = (chain, path, ground, road)
    s.plot.update(bridge=(d, z, piers))
    return dict(
        span_pitch_m=2 * half / cfg["spans"],
        soffit_m=soffit,
        stages=rows,
        approaches=approaches,
    )


def street_graph(free):
    index = np.arange(free.size).reshape(free.shape)
    rows = []
    cols = []
    weights = []
    for dy, dx in [(0, 1), (1, 0), (1, 1), (1, -1)]:
        y, x = np.nonzero(free)
        ok = (y + dy < free.shape[0]) & (x + dx < free.shape[1]) & (x + dx >= 0)
        y, x = y[ok], x[ok]
        # Forbid corner cutting when the adjacent orthogonal step is blocked.
        ok = free[y + dy, x + dx] & free[y + dy, x] & free[y, x + dx]
        y, x = y[ok], x[ok]
        rows.extend(index[y, x])
        cols.extend(index[y + dy, x + dx])
        weights.extend([math.hypot(dy, dx)] * len(y))
    return coo_matrix((weights, (rows, cols)), shape=(free.size, free.size)).tocsr()


def peak_queue(walks, assigned, people, litres, seconds, speeds, config):
    """Worst last arrival, evenly spaced in a peak window at each outlet."""
    count = np.bincount(assigned, weights=people)
    arrivals = np.ceil(count * litres * config["peak_share"] / config["container_l"])
    spacing = config["peak_hours"] * 3600 / np.maximum(1, arrivals)
    waits = np.maximum(0, (arrivals - 1) * (seconds - spacing))
    minutes = (
        np.array(walks) * sum(1 / v for v in speeds) + seconds + waits[assigned]
    ) / 60
    fails = np.flatnonzero(minutes > config["max_collection_min"])
    return dict(
        peak_trips=arrivals.astype(int).tolist(),
        max_queue_s=waits.tolist(),
        minutes=minutes.tolist(),
        worst_min=float(max(minutes)),
        collection_ok=not len(fails),
        failed_indices=fails.tolist(),
    )


def collection(s, walks, assigned, sites):
    w = s.spec["infrastructure"]["water"]
    c = w["collection"]
    e = s.spec["enlargement"]
    rate = w["distribution"]["per_outlet_lps"]
    litres = w["demand_l_per_person_day"]
    existing = c["existing_loads"]
    loads = np.array(
        existing + [e["people_per_new_household"]] * (len(sites) - len(existing))
    )
    if loads.sum() != e["target_population"]:
        raise ValueError("Water collection loads disagree with population")
    marker = s.point(c["fill_marker"])
    river = np.array(
        [np.linalg.norm(pts - marker, axis=1).min() * s.factor for pts in sites]
    )
    out = dict(
        assigned=assigned.tolist(),
        river_lower_bound_m=river.tolist(),
        marker_height_m=(s.refs[c["fill_marker"]]["game_xyz"][2] - s.datum) * s.factor,
    )
    for case, visitors in [
        ("residents", 0),
        ("busy", w["provision"]["busy"]["guests"]),
    ]:
        people = loads.copy()
        people[c["guest_index"]] += visitors
        out[case] = {}
        for season, speed in c["speeds"].items():

            def taps(q):
                return peak_queue(
                    walks, assigned, people, litres, c["container_l"] / q, speed, c
                )

            current = taps(rate)
            out[case][season] = dict(
                shared=current,
                basic_shared=peak_queue(
                    walks,
                    assigned,
                    people,
                    c["basic_l_person_day"],
                    c["container_l"] / rate,
                    speed,
                    c,
                ),
                rate_minutes={
                    str(q): taps(q)["worst_min"] for q in c["trial_rates_lps"]
                },
                first_passing_rate_lps=next(
                    (
                        q
                        for q in [rate, *c["trial_rates_lps"]]
                        if taps(q)["collection_ok"]
                    ),
                    None,
                ),
                river=peak_queue(
                    river,
                    np.zeros_like(assigned),
                    people,
                    c["basic_l_person_day"],
                    c["river_service_s"][season],
                    speed,
                    c,
                ),
            )
    return out


def distribution(s, *, trial_sites=None, exclusions=None):
    spec = s.spec
    w = spec["infrastructure"]["water"]
    cfg = w["distribution"]
    plan = {}
    layout = screen(
        spec,
        s.refs,
        s.cells,
        s.raw,
        s.meta,
        s.meta["linear_scale_multiplier"],
        s.units,
        True,
        plan,
    )
    if not layout["dry_screen_pass"]:
        raise ValueError("Unable to reproduce occupied sites")
    hull, available, street, protected = plan["masks"]
    if trial_sites is not None:
        layout["sites"] = trial_sites
    if exclusions is not None:
        protected = protected | exclusions
    y, x = np.indices(hull.shape)
    xy_grid = np.stack([x, y], axis=2)
    basis = np.asarray(layout["basis"])
    origin = np.asarray(layout["pivot_gu"])
    low = np.asarray(layout["local_grid_origin_m"])
    gu = (xy_grid + low) @ basis.T / s.factor + origin
    ground = s.ground(gu)
    free = (
        (available | street) & ~protected & (ground >= s.cal["min_height_over_water_m"])
    )
    sites = []
    footprints = []
    for key in s.cal["premises"]:
        ref = s.refs[key]
        polygon = ((xy(ref) - origin) * s.factor + box(ref) / s.units) @ basis - low
        footprints.append(inside(xy_grid, polygon))
        sites.append(inside(xy_grid, polygon, s.cal["premises_buffer_m"]))
    for xx, yy, width, height, *_ in layout["sites"][
        : spec["enlargement"]["target_households"] - len(sites)
    ]:
        lot = (x >= xx) & (x <= xx + width) & (y >= yy) & (y <= yy + height)
        sites.append(lot)
        footprints.append(lot)
        free &= ~lot
    # Space draw points along road margins. Distances start at an accessible
    # property boundary, not an assumed doorway in an unbuilt home.
    candidates = []
    dist = distance_transform_edt(~street)
    near, far = cfg["off_street_band_m"]
    for point in np.argwhere(
        free
        & (ground >= cfg["trial_tap_min_elevation_m"])
        & ((street & binary_dilation(~street)) | ((dist >= near) & (dist <= far)))
    ):
        if all(
            np.linalg.norm(point - q) >= cfg["candidate_spacing_m"] for q in candidates
        ):
            candidates.append(point)
    idx = np.array(candidates)
    graph = street_graph(free)
    if len(idx) < cfg["outlets"]:
        raise ValueError("Insufficient draw point candidates")
    street_only = dijkstra(
        graph, directed=False, indices=np.flatnonzero(street & free), min_only=True
    )
    lower_bound = max(
        street_only[(binary_dilation(site) & free).ravel()].min() + 1 for site in sites
    )
    distances = dijkstra(
        graph, directed=False, indices=np.ravel_multi_index(idx.T, free.shape)
    )
    table = np.array(
        [
            distances[:, (binary_dilation(site) & free).ravel()].min(axis=1) + 1
            for site in sites
        ]
    )

    def best(n):
        tuples = np.array(list(combinations(range(len(idx)), n)))
        walks = table[:, tuples].min(axis=2)
        score = walks.max(axis=0)
        k = np.lexsort((walks.sum(axis=0), score))[0]
        return tuples[k], walks[:, k]

    limits = []
    for n in range(1, cfg["outlets"] + 1):
        chosen, walks = best(n)
        limits.append(float(walks.max()))
    if not np.isfinite(walks).all():
        raise ValueError("One or more premises cannot reach a street outlet")
    taps = gu[tuple(idx[chosen].T)]
    tank = w["tank"]
    tank_site = np.array(tank["site_xy_gu"])
    tank_ground = float(s.ground(tank_site))
    direct = np.linalg.norm(taps - tank_site, axis=1) * s.factor
    outlet = s.ground(taps) + cfg["outlet_height_m"]
    bore = cfg["pipe_bore_mm"] / 1000
    v = (cfg["per_outlet_lps"] * len(taps) / 1000) / (math.pi * bore**2 / 4)
    hf = (
        cfg["friction_factor"] * cfg["allowance_length_m"] / bore * v * v / (2 * G)
        + cfg["minor_loss_m"]
    )
    residual = tank["min_level_m"] - outlet - hf
    static = (tank["max_level_m"] - outlet) * G / 100
    source_head = tank["max_level_m"]
    # Tentative separate feeds on the same grid, outside protected lots. Extend
    # uphill to the tank through dry ground and check the entire hydraulic line.
    pad = 100
    py, px = np.indices(np.array(hull.shape) + 2 * pad)
    pipe_gu = (np.stack([px, py], axis=2) - pad + low) @ basis.T / s.factor + origin
    pipe_z = s.ground(pipe_gu)
    allowed = (pipe_z >= s.cal["min_height_over_water_m"]) & (
        pipe_z <= tank["min_level_m"]
    )
    allowed &= ~np.pad(np.logical_or.reduce(sites), pad)
    if exclusions is not None:
        allowed &= ~np.pad(exclusions, pad)
    start = (
        np.rint((tank_site - origin) @ basis * s.factor - low).astype(int)[::-1] + pad
    )
    src = np.ravel_multi_index(tuple(start), allowed.shape)
    path_dist, prev = dijkstra(
        street_graph(allowed), directed=False, indices=src, return_predecessors=True
    )
    feeds = []
    for tap in idx[chosen] + pad:
        node = np.ravel_multi_index(tuple(tap), allowed.shape)
        if not math.isfinite(path_dist[node]):
            raise ValueError("No ground route from tank to outlet")
        trace = [node]
        while trace[-1] != src:
            trace.append(prev[trace[-1]])
        trace = np.array(trace[::-1])
        own_loss = (
            cfg["friction_factor"]
            * path_dist[node]
            / bore
            * (v / len(taps)) ** 2
            / (2 * G)
            + cfg["minor_loss_m"]
        )
        grade = tank["min_level_m"] - path_dist[trace] / path_dist[node] * own_loss
        trial_heads = {}
        for q in w["collection"]["trial_rates_lps"]:
            dynamic = (own_loss - cfg["minor_loss_m"]) * (
                q / cfg["per_outlet_lps"]
            ) ** 2
            trial_heads[str(q)] = (
                tank["min_level_m"] - outlet[len(feeds)] - cfg["minor_loss_m"] - dynamic
            )
        feeds.append(
            dict(
                length_m=path_dist[node],
                routed_loss_m=own_loss,
                residual_by_rate_m=trial_heads,
                routed_residual_head_m=tank["min_level_m"]
                - outlet[len(feeds)]
                - own_loss,
                min_head_over_ground_m=(grade - pipe_z.ravel()[trace]).min(),
                peak_static_bar=(source_head - pipe_z.ravel()[trace].min()) * G / 100,
            )
        )
        s.plot.setdefault("feeds", []).append(pipe_gu.reshape(-1, 2)[trace])

    s.plot.update(taps=taps, tank=tank_site, sites=[gu[site] for site in sites])
    # Any height below stage is a warning, not proof of connected inundation.
    flags = []
    for stage in s.stages:
        wet = s.z < stage
        cid = label(wet)[0]
        link = cid[
            tuple(np.rint(s.grid_xy(s.point(s.cal["bridge"]))).astype(int)[::-1])
        ]
        inundated = (
            map_coordinates(
                ((cid == link) & wet).astype(float),
                s.grid_xy(gu).reshape(-1, 2).T[::-1],
                order=0,
            ).reshape(ground.shape)
            > 0
        )
        exposed = [i for i, site in enumerate(footprints) if ground[site].min() < stage]
        connected = [
            i for i in exposed if (footprints[i] & inundated & (ground < stage)).any()
        ]
        flags.append(
            dict(
                stage_m=stage,
                below_stage=exposed,
                connected_flags=connected,
                taps=int((s.ground(taps) < stage).sum()),
            )
        )
    return dict(
        collection=collection(
            s, walks, np.argmin(table[:, chosen], axis=1), s.plot["sites"]
        ),
        feeds=feeds,
        street_only_lower_bound_m=lower_bound,
        max_walk_by_outlet_count_m=limits,
        walks_m=walks.tolist(),
        within_limit=bool(max(walks) <= w["max_walk_to_water_m"]),
        taps_xy_gu=taps.tolist(),
        outlet_ground_m=s.ground(taps).tolist(),
        tank_ground_m=tank_ground,
        longest_straight_feed_m=direct.max(),
        trial_loss_m=hf,
        min_residual_head_m=residual.min(),
        max_static_bar=static.max(),
        source_head_before_losses_m=source_head,
        elevation_flags=flags,
    )


def recovery(supply_trials, budgets):
    """Net daily storage changes. Cycle balance assumes uninterrupted production."""
    normal = budgets["normal"]["gross_l_day"]
    busy = budgets["busy"]["gross_l_day"]
    result = []
    for q in supply_trials:
        surplus = q * 86400 - normal
        short = max(0, busy - q * 86400)
        result.append(
            dict(
                source_lps=q,
                normal_days_to_refill_after_busy_day=(
                    0 if not short else short / surplus if surplus > 0 else None
                ),
                one_busy_six_normal_balance_l=7 * q * 86400 - busy - 6 * normal,
                two_busy_five_normal_balance_l=7 * q * 86400 - 2 * busy - 5 * normal,
            )
        )
    return result


def run(city):
    folder = ROOT / "pipeline" / "cities" / city
    spec = load_yaml(ROOT / "cities" / city / "city.yaml")
    s = Survey(spec, folder / "base")
    levels = [
        (s.cells[tuple(c)]["xclw_raw_gu"] - s.datum) * s.factor
        for c in s.cfg["river"]["reference_cells"]
    ]
    data = dict(
        reach_levels_m=levels,
        datum_gu=s.datum,
        population=spec["enlargement"]["target_population"],
        cascade=cascade(s),
        mill=mill(s),
        bridge=bridge(s),
        demand=water_demand(spec),
        distribution=distribution(s),
    )
    data["supply_cycles"] = recovery(
        spec["infrastructure"]["water"]["source_trials_lps"], data["demand"]
    )
    data["seasonal_supply"] = {
        season: spec["infrastructure"]["water"]["seasonal_source_lps"].get(season)
        for season in ("spring", "summer", "autumn", "winter")
    }
    return s, data, folder


def draw(s, data, folder):
    from matplotlib.figure import Figure
    from matplotlib.colors import LightSource, LinearSegmentedColormap
    from matplotlib.patches import Rectangle
    from scipy.spatial import ConvexHull

    paper, ink, blue, amber, green = (
        "#f8f6ee",
        "#183936",
        "#2c7285",
        "#c4642e",
        "#007369",
    )
    fig = Figure(figsize=(16, 11), facecolor=paper)

    def note(x, y, msg, size=11, bold=False, color=ink):
        fig.text(x, y, msg, size=size, color=color, weight="bold" if bold else "normal")

    def tag(ax, x, y, name, ox, oy):
        ax.annotate(
            name,
            (x, y),
            xytext=(ox, oy),
            textcoords="offset points",
            ha="center",
            va="center",
            weight="bold",
            fontsize=9,
            color="white",
            bbox=dict(boxstyle="round,pad=.3", fc=ink, ec="none"),
            arrowprops=dict(arrowstyle="-", color=ink, lw=1.25),
        )

    name = s.spec["meta"]["display_name"]
    note(0.04, 0.945, f"{name}   /   Water, mill and crossing", 24, True)
    note(
        0.04,
        0.904,
        f"{data['population']} residents     •     Trial works on the game survey     •     Elevations relative to the river at the island     •     North up",
        12,
    )
    note(0.04, 0.845, "01   Two routes from the upper pool", 14, True)
    note(0.549, 0.845, "02   Gravity supply from a trial storage site", 14, True)
    left = fig.add_axes([0.04, 0.397, 0.465, 0.42])
    right = fig.add_axes([0.549, 0.397, 0.412, 0.42])
    dx, dy = s.meta["pixel_step_game_xy"]
    spacing = abs(dx) * s.factor
    rgb = LightSource(azdeg=310, altdeg=48).shade(
        s.z,
        dx=spacing,
        dy=abs(dy) * s.factor,
        cmap=LinearSegmentedColormap.from_list(
            "valley", ["#d5dfc3", "#a7b798", "#cfbf9e"]
        ),
        vmin=-3,
        vmax=50,
        blend_mode="soft",
    )
    rgb[s.z < s.plot["reach_water"], :3] = [0.20, 0.48, 0.56]
    xmin, ymax = s.meta["origin_nw_game_xy"]
    windows = s.cfg["review_windows_gu"]
    for ax, window, bar in [
        (left, windows["reach"], 100),
        (right, windows["supply"], 25),
    ]:
        x1, x2, y1, y2 = window
        ax.imshow(
            rgb,
            extent=[
                xmin - dx / 2,
                xmin + dx * (s.z.shape[1] - 0.5),
                ymax + dy * (s.z.shape[0] - 0.5),
                ymax - dy / 2,
            ],
            origin="upper",
        )
        ax.set(xlim=(x1, x2), ylim=(y1, y2))
        ax.set_axis_off()
        xb = x1 + 0.78 * (x2 - x1)
        yb = y1 + 0.045 * (y2 - y1)
        ax.plot([xb, xb + bar / s.factor], [yb, yb], lw=3, c=ink)
        ax.text(
            xb, yb + 0.025 * (y2 - y1), f"{bar} m", color=ink, size=10, weight="bold"
        )
    for key, (path, *_) in s.plot["routes"].items():
        left.plot(
            *path.T,
            color=amber if key == "north" else "#ffda83",
            lw=2.6,
            ls="-" if key == "north" else "--",
        )
    for path, link in s.plot["access"].values():
        left.plot(*path.T, color=ink, lw=1.4)
        left.plot(*link.T, color=ink, lw=1, ls=":")
    tag(left, *s.plot["centre"], "Wheel", -28, 45)
    tag(left, *s.plot["routes"]["north"][0][0], "Intakes", -10, 45)
    tag(left, *s.cfg["river"]["cascade"]["end_xy_gu"], "Trial falls", 51, -17)
    bc = s.point(s.cal["bridge"])
    ends = (
        bc
        + np.array([[-1], [1]])
        * axes(s.refs[s.cal["bridge"]])[1]
        * s.cfg["bridge"]["opening_m"]
        / 2
        / s.factor
    )
    left.plot(*ends.T, c=ink, lw=4)
    for _, path, *_ in s.plot["approaches"].values():
        left.plot(*path.T, c=ink, lw=1.6)
    tag(left, *bc, "Bridge", -58, -2)
    for i, site in enumerate(s.plot["sites"]):
        pts = site[ConvexHull(site).vertices]
        for ax in (right, left):
            ax.fill(
                *pts.T,
                fc=ink if i < len(s.cal["premises"]) else "#e5b367",
                ec=paper,
                lw=0.45,
            )
    for trace in s.plot["feeds"]:
        right.plot(*trace.T, c="white", lw=3.5)
        right.plot(*trace.T, c=green, lw=1.7)
    right.scatter(*s.plot["taps"].T, s=94, c=green, ec="white", lw=2, zorder=5)
    right.scatter(
        *s.plot["tank"], marker="s", s=110, c=amber, ec="white", lw=1.4, zorder=5
    )
    tag(right, *s.plot["tank"], "Tank", 68, -3)
    tag(right, *s.plot["sites"][0].mean(axis=0), "Forge", 53, -5)
    note(
        0.04,
        0.365,
        "Orange    North bank       Yellow    South bank       Dark    Crossings",
        10,
        True,
    )
    note(
        0.549,
        0.365,
        "Green    Trial feeds and taps         Gold    New plots",
        10,
        True,
    )
    note(0.04, 0.304, "03   Bridge section at the existing crossing", 14, True)
    ax = fig.add_axes([0.068, 0.094, 0.42, 0.18], facecolor=paper)
    d, z, piers = s.plot["bridge"]
    b = s.cfg["bridge"]
    low = data["bridge"]["soffit_m"]
    half = b["opening_m"] / 2
    ax.fill_between(d, -7, z, color="#c2b89b")
    ax.fill_between(d, z, 0, where=z < 0, color=blue)
    for x in piers:
        ax.add_patch(
            Rectangle(
                (x - b["pier_width_m"] / 2, -6), b["pier_width_m"], low + 6, fc=ink
            )
        )
    ax.add_patch(Rectangle((-half, low), 2 * half, b["structural_depth_m"], fc=ink))
    ax.axhline(2, color=amber, ls="--", lw=1.4)
    ax.set(
        xlim=(-49, 49),
        ylim=(-6, 5.5),
        ylabel="Elevation (m)",
        xlabel="Distance from bridge centre (m)",
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(
        0, 2.2, "+2 m water trial", color=amber, ha="center", fontsize=9, weight="bold"
    )
    note(0.549, 0.304, "04   Operating limits", 14, True)
    limits = [
        (
            "Supply",
            f"{math.ceil(1000 * data['demand']['busy']['min_source_lps']) / 1000:.3f} L/s continuous busy-day target (rounded up)",
        ),
        (
            "Access",
            f"{max(data['distribution']['walks_m']):.0f} m longest walk. Busy winter peak {data['distribution']['collection']['busy']['ice']['shared']['worst_min']:.1f} min.",
        ),
        (
            "Wheel",
            f"{data['mill']['required_current_m_s']:.2f} m/s current for the trial shaft output",
        ),
        ("Crossing", f"{low:.1f} m from reference water to the deck underside"),
    ]
    for i, (key, value) in enumerate(limits):
        note(0.549, 0.246 - 0.047 * i, key, 11, True)
        note(0.633, 0.246 - 0.047 * i, value, 10.6)
    note(
        0.04,
        0.024,
        f"Local Skyrim.esm survey    /    Terrain spacing {spacing:.1f} m. Water shading is approximate. Source yield, current and design flood remain unknown. Bridge section exaggerated vertically.",
        10,
    )
    fig.savefig(folder / "hydrology.png", dpi=125)


if __name__ == "__main__":
    survey, report, out = run(sys.argv[1])
    (out / "hydrology.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    draw(survey, report, out)
    print("Saved screening results in", out)
    print(
        "L2 proposed. Seasonal yield, water quality, flow, flood and structural checks outstanding."
    )
