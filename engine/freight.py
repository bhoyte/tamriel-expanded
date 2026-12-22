"""Screen a wagon corridor on extracted terrain. No road or site is approved by this model."""

import json
import sys

import numpy as np
from scipy import sparse
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.optimize import linprog, minimize
from scipy.spatial import cKDTree

from engine import food, woodland
from engine.adapters import skyrim as sk
from engine.hydrology import Survey, bridge, mill
from engine.schema import load_yaml
from engine.seasonal import regional_grid


def norm(a):
    return np.linalg.norm(a, axis=-1)


def chain(p):
    return np.r_[0, norm(np.diff(p, axis=0)).cumsum()]


def sample(img, origin, step, p):
    x, y = ((p - origin) / [step, -step]).T
    j = x.astype(int)
    i = y.astype(int)
    if np.any((x < 0) | (y < 0) | (x >= img.shape[1] - 1) | (y >= img.shape[0] - 1)):
        raise ValueError("Outside survey")
    u = x - j
    v = y - i
    a = img[i, j]
    b = img[i, j + 1] - a
    c = img[i + 1, j] - a
    d = img[i + 1, j + 1] - a - b - c
    return a + u * b + v * c + u * v * d, np.column_stack(
        (b + v * d, -c - u * d)
    ) / step


def fit(seed, terrain, obstacle, origin, step, start_z, end_z, cfg, tangent):
    """Fit a horizontal curve to a trial corridor. Heights here are only guides for the final profile."""
    spacing = cfg["node_m"]
    length = chain(seed)
    n = round(length[-1] / spacing) + 1
    initial = np.column_stack(
        [np.interp(np.linspace(0, length[-1], n), length, c) for c in seed.T]
    )
    initial[1] = initial[0] + tangent * spacing
    stop = np.arange(n - 1) % round(cfg["rest_interval_m"] / spacing) < round(
        cfg["rest_length_m"] / spacing
    )
    stop[-2:] = True
    level = sample(terrain, origin, step, initial)[0]
    level[0] = start_z
    level[-1] = end_z
    state = np.column_stack((initial, level))

    def loss(x, f):
        A = x.reshape(-1, 3)
        P = A[:, :2]
        H = A[:, 2]
        gr = np.zeros_like(A)
        z, g = sample(terrain, origin, step, P)
        dz = H - z
        cost = np.dot(dz, dz)
        gr[:, 2] += dz
        gr[:, :2] -= dz[:, None] * g
        off = P - initial
        cost += 0.0008 * (off**2).sum()
        gr[:, :2] += 0.0008 * off
        # Negative distances mark the interior of a setback.
        sep, g = sample(obstacle, origin, step, P)
        close = np.minimum(0, sep)
        cost += 4 * close @ close
        gr[:, :2] += (4 * close)[:, None] * g
        # Keep parallel legs apart without repelling immediate neighbours.
        pairs = cKDTree(P).query_pairs(14, output_type="ndarray")
        i, j = pairs[np.diff(pairs, axis=1).ravel() > 3].T
        if len(i):
            diff = P[i] - P[j]
            separation = norm(diff)
            gap = separation - 14
            cost += 6 * gap @ gap
            push = 6 * diff * (gap / np.maximum(separation, 1e-9))[:, None]
            np.add.at(gr[:, :2], i, push)
            np.add.at(gr[:, :2], j, -push)
        # Penalise steps that drift from the nominal spacing and turns that are too sharp.
        d = np.diff(P, axis=0)
        L = np.maximum(0.01, norm(d))
        unit = d / L[:, None]
        acc = np.diff(unit, axis=0)
        curve = norm(acc)
        excess = np.maximum(0, curve - cfg["fit_turn_chord"])
        cost += 30 * (acc**2).sum() + f * 12 * excess @ excess
        du = acc * (30 + f * 12 * excess / np.maximum(curve, 0.001))[:, None]
        uu = np.zeros_like(d)
        uu[:-1] -= du
        uu[1:] += du
        grad = (uu - (uu * unit).sum(axis=1)[:, None] * unit) / L[:, None]
        dl = L - spacing
        cost += 2 * dl @ dl
        grad += 2 * dl[:, None] * unit
        slope = np.where(stop, cfg["rest_grade_pct"] / 100, cfg["fit_grade"])
        rise = np.diff(H)
        dev = np.maximum(0, abs(rise) - slope * L)
        cost += f * dev @ dev
        grad -= unit * (f * dev * slope)[:, None]
        gr[:-1, :2] -= grad
        gr[1:, :2] += grad
        gr[:-1, 2] -= f * dev * np.sign(rise)
        gr[1:, 2] += f * dev * np.sign(rise)
        gr[0] = 0
        gr[1, :2] = 0
        gr[-1] = 0
        return cost * 0.5, gr.ravel()

    for f in [20, 200, 2000, 7500]:
        result = minimize(
            loss,
            state.ravel(),
            args=(f,),
            jac=True,
            method="L-BFGS-B",
            options=dict(maxiter=700, maxcor=6, ftol=1e-9),
        )
        state = result.x.reshape(-1, 3)
    return state[:, :2]


def profile(distance, edge_step, ground, ends, cap, cfg, *, peak_only=False, crossfall=None, tie_grades=None):
    """Minimize absolute earthwork and worst departure with hard grade and rest limits."""
    n = len(distance)
    # Equal rest spacing includes the first and last pulls.
    centers = np.linspace(
        0, distance[-1], int(np.ceil(distance[-1] / cfg["rest_interval_m"])) + 1
    )[1:-1]
    mid = (distance[1:] + distance[:-1]) / 2
    rest = (
        np.min(abs(mid[:, None] - centers), axis=1)
        <= cfg["rest_length_m"] / 2 + cfg["station_m"] / 2
        if len(centers)
        else np.zeros(n - 1, bool)
    )
    step = np.diff(distance)
    limits = np.where(rest, cfg["rest_grade_pct"], cap) / 100
    bound = limits * edge_step
    if crossfall is not None:
        ground = ground - crossfall
    if bound.sum() + 1e-8 < abs(ends[1] - ends[0]):
        return None, centers, float(bound.sum())
    # Unknowns are station elevations, centreline absolute errors, maximum edge error.
    diff = sparse.diags(
        [-np.ones(n - 1), np.ones(n - 1)], [0, 1], shape=(n - 1, n), format="csr"
    )
    change = diff[:-1, :-1] @ sparse.diags(1 / step) @ diff
    eye = sparse.eye(n)
    rhs = []
    rows = []

    def add(m, r, errors=None, peak=0):
        rows.append(
            sparse.hstack(
                [
                    m,
                    errors
                    if errors is not None
                    else sparse.csr_matrix((m.shape[0], n)),
                    sparse.csr_matrix(np.full((m.shape[0], 1), peak)),
                ]
            )
        )
        rhs.extend(r)

    for sign in (-1, 1):
        if crossfall is None:
            add(sign * diff, bound)
        else:
            # The rest limit controls the centreline. Keep both edges under the travel cap.
            allowance = cap/100 * edge_step - (sign*np.diff(crossfall,axis=0)).max(axis=1)
            add(sign * diff, np.minimum(allowance, bound))
        add(sign * change, np.diff(mid) * cfg["grade_change_pct_m"] / 100)
        add(sign * eye, sign * ground[:, ground.shape[1] // 2], -eye)
        add(sign * eye, (sign * ground).min(axis=1), peak=-1)
    bounds = (
        [(ends[0], ends[0])]
        + [(None, None)] * (n - 2)
        + [(ends[1], ends[1])]
        + [(0, None)] * (n + 1)
    )
    if tie_grades is not None:
        a = ends[0] + step[0]*tie_grades[0]
        b = ends[1] - step[-1]*tie_grades[1]
        bounds[1],bounds[n-2]=(a,a),(b,b)
    res = linprog(
        np.r_[np.zeros(n), np.full(n, 0 if peak_only else 1), n * 0.5],
        A_ub=sparse.vstack(rows),
        b_ub=rhs,
        bounds=bounds,
        method="highs",
    )
    if not res.success:
        raise ValueError(res.message)
    return res.x[:n], centers, float(bound.sum())


def align(p, origin, z, step, width, ends, cap, cfg):
    knots = chain(p)
    # Clamp the entrance bearing to the far approach, using the first control segment.
    spline = CubicSpline(knots, p, bc_type=((1, (p[1] - p[0]) / knots[1]), "natural"))
    t = np.linspace(0, knots[-1], int(np.ceil(knots[-1] / cfg["station_m"])) + 1)
    xy = spline(t)
    vel = spline(t, 1)
    accel = spline(t, 2)
    radius = norm(vel) ** 3 / np.maximum(
        abs(vel[:, 0] * accel[:, 1] - vel[:, 1] * accel[:, 0]), 1e-10
    )
    normal = vel[:, ::-1] * [-1, 1] / norm(vel)[:, None]
    span = np.linspace(-width / 2, width / 2, 11)
    strip = xy[:, None, :] + normal[:, None, :] * span[None, :, None]
    edge_step = norm(np.diff(strip, axis=0)).min(axis=1)
    D = chain(xy)
    earth = sample(z, origin, step, strip.reshape(-1, 2))[0].reshape(len(xy), -1)
    H, stops, rise = profile(D, edge_step, earth, ends, cap, cfg)
    result = dict(
        run_m=float(D[-1]),
        min_radius_m=float(radius.min()),
        max_possible_drop_m=rise,
        rest_count=len(stops),
        feasible_profile=H is not None,
    )
    if H is None:
        return result, None
    best, _, _ = profile(D, edge_step, earth, ends, cap, cfg, peak_only=True)
    result["min_worst_excavation_or_fill_m"] = float(abs(best[:, None] - earth).max())
    delta = H[:, None] - earth

    def volume(d):
        areas = (np.maximum(d, 0) @ np.r_[0.5, np.ones(9), 0.5]) * width / 10
        return float(((areas[:-1] + areas[1:]) * 0.5) @ np.diff(D))

    result.update(
        edge_grade_pct=float((abs(np.diff(H)) / edge_step).max() * 100),
        center_grade_pct=float((abs(np.diff(H)) / np.diff(D)).max() * 100),
        cut_m=float(-delta.min()),
        fill_m=float(delta.max()),
        cut_m3=volume(-delta),
        fill_m3=volume(delta),
        stops_m=stops.tolist(),
        max_spacing_m=float(np.diff(np.r_[0, stops, D[-1]]).max()),
    )
    return result, (D, xy, H, earth, strip, radius)


def build(city):
    folder = sk.ROOT / "pipeline/cities" / city
    spec = load_yaml(sk.ROOT / "cities" / city / "city.yaml")
    s = Survey(spec, folder / "base")
    regional_grid(s, sk.DEFAULT_ESM, woodland=spec["woodland"]["region"])
    woodland.forest_map(s)
    mill(s)
    bridge(s)
    return s, folder


def screen(s):
    cfg = s.spec["northern_freight"]
    f = s.spec["infrastructure"]["freight"]
    z, o, _, patch = s.plot["region"]
    origin = o * s.factor
    step = sk.STEP * s.factor
    refs = [
        r
        for r in s.plot["regional_context"][0]
        if not r["disabled"] and not r["enable_parent"]
    ]
    water, wood, _ = s.plot["wood"]
    wet = distance_transform_edt(~water) * step
    factor = s.spec["enlargement"]["linear_scale_multiplier"] / cfg["seed_scale"]

    def objects(prefix):
        return [r for r in refs if r["name"].startswith(prefix)]

    def pos(rs):
        return np.array([r["game_xyz"][:2] for r in rs]) * s.factor

    markers = objects(
        ("RoadStraight", "RoadCurve", "RoadSCurve", "Road3way", "Road4way", "Bridge01")
    )
    points = pos(markers)
    locator = cKDTree(points)

    def snap(key):
        d, i = locator.query(np.array(cfg[key]) * factor)
        if max(d) > cfg["pivot_tolerance_m"] or len(set(i)) != len(i):
            raise ValueError("Missing or duplicated road marker")
        return points[i], [markers[j]["form_id"] for j in i]

    path, ids = snap("road_pivots_m")
    branch, bridge_ids = snap("river_link_m")
    north, _ = snap("north_link_m")
    _, far, _, deck = s.plot["approaches"]["far"]
    if not np.allclose(path[0], far[-1] * s.factor):
        raise ValueError("Disconnected road")
    nodes = {}
    for name in cfg["feeders"]:
        _, fid = s.spec["livelihood"]["suppliers"][name]
        (match,) = [r for r in refs if r["form_id"] == fid]
        nodes[name] = pos([match])[0]
    west, east, northeast = nodes.values()
    (fork,) = [
        i for i, key in enumerate(ids) if sname(refs, key).startswith("Road3way")
    ]
    # Replace submerged LAND at the crossing with a level trial deck.
    b = next(r for r in markers if r["form_id"] == bridge_ids[0])
    a = b["rot_rad"][2]
    axis = -np.array([np.sin(a), np.cos(a)])
    if np.dot(axis, branch[1] - path[fork]) < 0:
        axis *= -1
    half = (b["bounds_gu"][4] - b["bounds_gu"][1]) * b["scale"] * s.factor / 2
    banks = branch[0] + np.array([-half, half])[:, None] * axis
    cap = f["max_cart_grade_pct"]
    slack = norm(banks - np.array([path[fork], branch[1]])) * cap / 100
    heights = sample(z, origin, step, np.array([path[fork], branch[1]]))[0]
    low, high_stage = max(heights - slack), min(heights + slack)
    deck_trial = (low + high_stage) / 2
    link = np.vstack([path[: fork - 1 : -1], banks, branch[1]])
    east_bridge = dict(
        span_trial_m=float(2 * half),
        deck_low_m=float(low),
        deck_high_m=float(high_stage),
        trial_m=float(deck_trial),
        end_adjustment_m=(deck_trial - sample(z, origin, step, banks)[0]).tolist(),
    )
    feeds = [
        np.vstack([path[-1], west]),
        np.vstack([link, east]),
        np.vstack([link, north, northeast]),
    ]

    def chord(p):
        height, _ = sample(z, origin, step, p)
        if len(p) > 2 and np.allclose(p[0], path[-1]):
            height[len(link) - 3 : len(link) - 1] = deck_trial
        length = chain(p)
        grade = np.abs(np.diff(height) / np.diff(length)) * 100
        j = int(np.argmax(grade))
        return dict(
            distance_m=float(length[-1]),
            rise_m=float(height[0] - height[-1]),
            peak_chord_pct=float(max(grade)),
            worst_start=p[j].tolist(),
            worst_end=p[j + 1].tolist(),
            worst_run_m=float(np.diff(length)[j]),
            worst_drop_m=float(abs(np.diff(height)[j])),
            over_limit=int((grade > f["max_cart_grade_pct"]).sum()),
        )

    controls = np.array(cfg["controls_m"]) * factor
    controls[[0, -1]] = path[[0, -1]]
    ends = (deck[-1], sample(z, origin, step, path[-1:])[0][0])
    tangent = np.asarray(s.cfg["bridge"]["approaches"]["far"]["tangent_xy"])
    buildings = pos(
        objects(("Farmhouse", "WRStable", "WRHouse", "Cabin", "FarmLumbermill"))
    )
    mask = np.ones_like(z, bool)
    x, y = np.rint((buildings - origin) / [step, -step]).astype(int).T
    mask[y, x] = False
    obstacle = np.minimum(
        wet - cfg["water_offset_m"],
        distance_transform_edt(mask) * step - cfg["building_offset_m"],
    )
    s.plot["haul_surface"] = (
        origin,
        z,
        step,
        obstacle,
        tangent / norm(tangent),
        wet,
        buildings,
    )
    p = fit(
        controls,
        gaussian_filter(z, 0.7),
        obstacle,
        origin,
        step,
        *ends,
        cfg,
        tangent / norm(tangent),
    )
    width = f["road_width_primary_m"]
    info, trace = align(p, origin, z, step, width, ends, cap, cfg)
    gentle, _ = align(p, origin, z, step, width, ends, cfg["gentler_pct"], cfg)
    if trace is None:
        raise ValueError("Insufficient distance for designated climb")
    D, xy, H, ground, strip, radius = trace
    tier = s.spec["enlargement"]["human_scale_caps_m"]["retaining_wall_tier_max_m"]
    high = np.max(abs(H[:, None] - ground), axis=1) > tier
    tree = cKDTree(xy)
    pairs = tree.query_pairs(25, output_type="ndarray")
    i, j = pairs[np.diff(D[pairs]).ravel() > 26].T
    clearance = float(min(norm(xy[i] - xy[j]), default=25))
    nearest = tree.query(buildings)[0].min()
    hits = {}
    for key, prefix in {
        "rocks": ("Rock", "MountainTrim"),
        "pine": ("TreePineForest",),
        "fence": ("WRFence",),
        "road": ("RoadStraight", "RoadCurve", "RoadSCurve", "Road3way"),
    }.items():
        hits[key] = int(
            (
                tree.query(pos(objects(prefix)))[0]
                <= width / 2 + s.cal["road_shoulder_m"]
            ).sum()
        )
    edge = strip[:, ::10, :].reshape(-1, 2)
    water_distance = float(min(sample(wet, origin, step, edge)[0]))
    info.update(
        single_tier_exceeded_m=float((np.diff(D) * (high[:-1] | high[1:])).sum()),
        nearest_building_pivot_m=float(nearest),
        min_center_separation_m=clearance,
        water_edge_distance_m=water_distance,
        within_strip_and_shoulder=hits,
        turn_pass=bool(radius.min() >= f["turning_radius_m"]),
        rise_m=float(H[0] - H[-1]),
    )
    stop_radii = [
        float(radius[np.abs(D - stop) <= cfg["rest_length_m"] / 2].min())
        for stop in info["stops_m"]
    ]
    info["min_rest_radius_m"] = min(stop_radii)
    info["woodland_crossing_m"] = {
        k: float(np.diff(D) @ (sample(v.astype(float), origin, step, xy[:-1])[0] > 0.5))
        for k, v in wood.items()
    }
    s.plot["haul"] = (trace, path, feeds, ground, high)
    return dict(
        east_bridge=east_bridge,
        game_trace=chord(path),
        road_ids=ids,
        tributary_bridge_id=bridge_ids[0],
        feeds={n: chord(a) for n, a in zip(nodes, feeds)},
        trial=info,
        gentle=gentle,
    )


def sname(refs, key):
    return next(r["name"] for r in refs if r["form_id"] == key)


def effort(grade, rolling, horses, mass, team):
    # Baker eq. 3, using the pairing loss on total effort, a conservative convention.
    efficiency = team["pair_efficiency"] if horses == 2 else 1
    return (grade + (rolling + grade) * mass / (horses * team["horse_kg"])) / efficiency


def traction(spec, trial):
    cfg = spec["northern_freight"]
    t = cfg["team"]
    traffic = spec["provisioning"]["traffic"]
    peak = spec["infrastructure"]["freight"]["max_cart_grade_pct"] / 100
    rows = []
    for horses in (1, t["horses"]):
        for tare in t["tare_kg"]:
            for payload in sorted(
                {
                    traffic["payload_kg"],
                    traffic["hay_payload_kg"],
                    spec["provisioning"]["tests"]["bad_road"]["road"]["payload_kg"],
                }
            ):
                gross = payload + tare + t["driver_gear_kg"]
                for name, roll in t["surface"].items():
                    start = effort(
                        cfg["rest_grade_pct"] / 100,
                        roll * t["start_multiplier"],
                        horses,
                        gross,
                        t,
                    )
                    pull = effort(peak, roll, horses, gross, t)
                    rows.append(
                        dict(
                            team=horses,
                            tare_kg=tare,
                            payload_kg=payload,
                            surface=name,
                            gross_kg=gross,
                            peak_effort=pull,
                            sustained_ok=pull <= t["sustained_effort"],
                            short_ok=pull <= t["short_effort"],
                            gentle_effort=effort(
                                cfg["gentler_pct"] / 100, roll, horses, gross, t
                            ),
                            restart_stress=start,
                            loaded_brake_N=max(0, (peak - roll) * gross * 9.81),
                            empty_brake_N=max(
                                0, (peak - roll) * (gross - payload) * 9.81
                            ),
                        )
                    )
    climb = trial["run_m"] * 0.06 / t["loaded_kmh"]
    downhill = trial["run_m"] * 0.06 / t["return_kmh"]
    dwell = trial["rest_count"] * t["pause_min"]
    return dict(
        results=rows,
        moving_up_min=climb,
        return_min=downhill,
        stopped_min=dwell,
        cycle_min=climb + downhill + dwell + t["turnaround_min"],
    )


def delivery_window(spec, annual, traffic):
    """Test a single inbound carrier on successive open days, alternating hay and mixed cargo."""
    n = traffic["lots"]
    opened = 365 - traffic["bulk_closed_days"]
    when = np.arange(n) * opened // n
    cargo = annual["lot"]["kg"]
    dense = int(
        np.ceil(sum(v for k, v in cargo.items() if k != "hay") / traffic["payload_kg"])
    )
    hay = int(np.ceil(cargo["hay"] / traffic["hay_payload_kg"]))
    count = dense + hay
    if count != annual["lot"]["loads"]:
        raise ValueError("Cart totals disagree")
    # Spread the hay slots over the train of deliveries. The first cart brings grain.
    forage = np.diff(np.arange(count + 1) * hay // count).astype(bool)
    results = {}
    for name, value in annual["kg"].items():
        slots = np.flatnonzero(forage if name == "hay" else ~forage)
        winter = annual["initial_buffer"]["kg"][name] / traffic["buffer_days"]
        summer = (value - winter * (365 - opened)) / opened
        demand = np.where(np.arange(365) < opened, summer, winter)
        days = (when[:, None] + slots).ravel()
        if days.max() >= opened or len(set(days)) != len(days):
            raise ValueError("Orders exceed delivery window")
        shipments = np.zeros(365)
        shipments[days] = cargo[name] / len(slots)
        stock = winter * traffic["buffer_days"] + np.cumsum(shipments - demand)
        if not np.isclose(stock[-1], winter * traffic["buffer_days"]):
            raise ValueError("Inventory drift")
        results[name] = float(stock.min())
    return dict(
        mixed=dense,
        hay=hay,
        free_slots=int(np.diff(np.r_[when, opened]).min() - count),
        min_stock_kg=results,
        food_pass=min(results.values()) >= 0,
    )


def economics(s, haul):
    p = s.spec["provisioning"]
    team = s.spec["northern_freight"]["team"]
    gardens = food.farmland(s)
    case = p["tests"]["contract"]
    result = {}
    trials = {
        str(fee): {"minimum_farm_days_per_load": fee} for fee in team["charge_days"]
    }
    trials["bad_road"] = p["tests"]["bad_road"]["road"]
    for name, road in trials.items():
        trial = {**case, "road": {**case["road"], **road}}
        r = food.year(s.spec, gardens["garden_ha"], **trial)
        trips = int(p["trade"]["hours_per_day"] * 60 / haul["cycle_min"])
        result[name] = dict(
            schedule=delivery_window(s.spec, r, {**p["traffic"], **trial["road"]}),
            loads=r["loads"],
            per_order=r["lot"]["loads"],
            cycles_per_shift=trips,
            carrier_days_per_order=int(np.ceil(r["lot"]["loads"] / trips))
            if trips
            else None,
            freight_d=r["freight_d"],
            break_even_days=r["paid_days_needed"],
            gap_d=r["gap_d"],
            paid_day_d=r["net_day_d"],
        )
    return result


def run(city):
    s, folder = build(city)
    data = screen(s)
    data["haul"] = traction(s.spec, data["trial"])
    data["economics"] = economics(s, data["haul"])
    D, xy, H, earth, _, radius = s.plot["haul"][0]
    np.savetxt(
        folder / "freight_profile.csv",
        np.column_stack(
            [D, xy, H, earth[:, 5], earth.min(axis=1), earth.max(axis=1), radius]
        ),
        header="from_approach_m,east_m,north_m,road_m,ground_m,low_ground_m,high_ground_m,radius_m",
        comments="",
        delimiter=",",
        fmt="%.5f",
    )
    (folder / "freight.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    draw(s, data, folder)
    print(data["trial"], data["economics"])


def draw(s, data, folder):
    from matplotlib import patheffects
    from matplotlib.collections import LineCollection
    from matplotlib.colors import LightSource
    from matplotlib.figure import Figure

    paper, ink, red, green, blue = "#faf8ef", "#203235", "#b34929", "#006857", "#235977"
    fig = Figure(figsize=(13, 9), dpi=128, facecolor=paper)

    def note(x, y, msg, size=11, col=ink, bold=False):
        fig.text(x, y, msg, color=col, size=size, weight="bold" if bold else "normal")

    z, o, *_ = s.plot["region"]
    water = s.plot["wood"][0]
    step = sk.STEP * s.factor
    x, y = o * s.factor
    trace, path, feeds, _, high = s.plot["haul"]
    D, xy, H, earth, _, _ = trace
    t = data["trial"]
    note(
        0.045,
        0.931,
        s.spec["meta"]["display_name"] + "    /    The grain climb",
        24,
        bold=True,
    )
    note(
        0.045,
        0.888,
        f"{t['rise_m']:.0f} m uphill from the farm road to the north approach    /    A trial alignment with {t['rest_count']} rest sections",
        12,
    )
    left = fig.add_axes([0.03, 0.12, 0.51, 0.72])
    rgb = np.full((*z.shape, 3), [0.94, 0.91, 0.83])
    rgb *= (0.61 + 0.53 * LightSource(315, 40).hillshade(z, dx=step, dy=step))[
        ..., None
    ]
    rgb[water] = [0.37, 0.61, 0.72]
    left.imshow(
        np.clip(rgb, 0, 1),
        extent=(
            x - step / 2,
            x + (z.shape[1] - 0.5) * step,
            y - (z.shape[0] - 0.5) * step,
            y + step / 2,
        ),
    )
    left.plot(*path.T, "--", color=ink, lw=1.3, marker=".", ms=4)
    for name, feed in zip(s.spec["northern_freight"]["feeders"], feeds):
        left.plot(*feed.T, ":", color=blue, lw=1.7)
        left.scatter(*feed[-1], marker="^", s=45, c=ink)
        a = left.annotate(
            name,
            feed[-1],
            xytext=(-20, 8),
            textcoords="offset points",
            weight="bold",
            fontsize=9,
            color=ink,
        )
        a.set_path_effects([patheffects.withStroke(linewidth=2.4, foreground=paper)])
    left.add_collection(
        LineCollection(
            np.stack([xy[:-1], xy[1:]], axis=1),
            colors=np.where(high[:-1] | high[1:], red, green),
            lw=2.6,
        )
    )
    stops = np.array(t["stops_m"])
    left.scatter(
        *(np.interp(stops, D, c) for c in xy.T),
        s=18,
        c=paper,
        edgecolors=ink,
        lw=0.8,
        zorder=5,
    )
    left.scatter(*xy[0], s=30, c=ink)
    left.text(
        xy[0, 0] + 18,
        xy[0, 1] - 10,
        "North approach",
        size=10,
        weight="bold",
        color=ink,
    )
    left.plot([280, 480], [-1225, -1225], color=ink, lw=3)
    left.text(280, -1190, "200 m", color=ink)
    left.text(280, -230, "N ↑", weight="bold")
    left.set(xlim=(220, 1350), ylim=(-1300, -150))
    left.axis("off")
    note(
        0.05,
        0.077,
        "Dashed line   /   road pivots        Dots   /   farm links        Rings   /   rests",
        10,
    )
    note(
        0.05,
        0.042,
        "Red segments exceed the single retaining tier somewhere across the road.",
        10,
        red,
    )
    note(0.56, 0.797, "Trial road profile", 15, bold=True)
    note(0.56, 0.754, "From Riverwood down to the farm road, in metres", 10)
    ax = fig.add_axes([0.604, 0.523, 0.34, 0.195], facecolor=paper)
    ax.fill_between(D, earth.min(axis=1), earth.max(axis=1), color="#bca785", alpha=0.9)
    ax.plot(D, H, color=green, lw=1.4)
    ax.scatter(
        stops, np.interp(stops, D, H), s=13, c=paper, edgecolors=ink, lw=0.8, zorder=4
    )
    ax.spines[:].set_visible(False)
    ax.grid(alpha=0.2)
    ax.tick_params(length=0, colors=ink, labelsize=9)
    note(0.56, 0.447, "Earthworks at the road surface", 14, bold=True)
    for i, (v, name) in enumerate(
        [
            (f"{t['run_m'] / 1000:.2f} km", "road with rest sections"),
            (f"{t['single_tier_exceeded_m']:.0f} m", "beyond one tier of retaining"),
            (f"{t['cut_m3']:,.0f} m³", "material cut from the slope"),
            (f"{t['fill_m3']:,.0f} m³", "fill under the carriageway"),
        ]
    ):
        yy = 0.383 - i * 0.065
        note(0.56, yy, v, 14, red if i == 1 else green, True)
        note(0.699, yy, name, 10.5)
    note(
        0.56,
        0.107,
        "The grade fits. The terrain work remains unresolved.",
        11,
        red,
        True,
    )
    note(
        0.56,
        0.069,
        "Volumes exclude side slopes, drains and retaining structures.",
        9.5,
    )
    note(
        0.56,
        0.04,
        "Proposed corridor only. No loaded crossing or winter approval.",
        9.5,
    )
    fig.savefig(folder / "freight.png")


if __name__ == "__main__":
    run(sys.argv[1])
