"""Compare access alternatives and staged occupation. All results are trials."""

import json
import math
import sys
from copy import deepcopy

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from engine import food, freight as f, hydrology, livelihood as live, woodland


def audit_strip(strip, H, z, origin, step, tier):
    """Subdivide the designed station chords, without claiming extra terrain detail."""
    u = np.linspace(0, 1, 9, endpoint=False)
    points = (
        strip[:-1, None, :, :]
        + u[None, :, None, None] * np.diff(strip, axis=0)[:, None, :, :]
    )
    points = np.vstack([points.reshape(-1, strip.shape[1], 2), strip[-1:]])
    height = np.r_[(H[:-1, None] + u * np.diff(H)[:, None]).ravel(), H[-1]]
    dz = height[:, None] - f.sample(z, origin, step, points.reshape(-1, 2))[0].reshape(
        len(points), -1
    )
    i, j = np.unravel_index(abs(dz).argmax(), dz.shape)
    return dict(
        peak_m=float(abs(dz[i, j])),
        worst_xy_m=points[i, j].tolist(),
        tier_margin_m=float(tier - abs(dz[i, j])),
    )


def bound_hits(s, points, margin=0, *, prefixes=None):
    tree = cKDTree(points)
    hits = []
    for r in s.plot["regional_context"][0]:
        if (
            r["disabled"]
            or r["enable_parent"]
            or not r.get("bounds_gu")
            or not r["name"].startswith(
                prefixes
                or (
                    "Farm",
                    "WRHouse",
                    "WRStable",
                    "Cabin",
                    "WRFence",
                    "WRDragonDoor",
                    "WRInt",
                    "WRBuilding",
                )
            )
        ):
            continue
        lo, hi = np.reshape(r["bounds_gu"], (2, 3))[:, :2] * r["scale"] * s.factor
        pos = np.array(r["game_xyz"][:2]) * s.factor
        ix = tree.query_ball_point(pos, f.norm(np.maximum(abs(lo), abs(hi))) + margin)
        if not ix:
            continue
        rz = r["rot_rad"][2]
        c, t = np.cos(rz), np.sin(rz)
        local = (points[ix] - pos) @ [[c, t], [-t, c]]
        if (f.norm(np.clip(local, lo, hi) - local) <= margin + 1e-8).any():
            hits.append([r["name"], r["form_id"]])
    return hits


def yard(s, path, ids):
    c = s.spec["access_options"]["yard"]
    origin, z, step, obs, _, _, _ = s.plot["haul_surface"]
    cfg = s.spec["northern_freight"]
    scale = s.spec["enlargement"]["linear_scale_multiplier"] / cfg["seed_scale"]
    road = np.array(c["road_m"]) * scale
    delta = np.diff(path, axis=0)
    t = np.clip(((road - path[:-1]) * delta).sum(axis=1) / f.norm(delta) ** 2, 0, 1)
    d = f.norm(path[:-1] + delta * t[:, None] - road)
    k = int(d.argmin())
    if d[k] > cfg["pivot_tolerance_m"]:
        raise ValueError("Missing yard connection")
    w, h = c["size_m"]
    centre = road - [0, c["south_m"]]
    length = c["south_m"] - h / 2
    width = s.spec["infrastructure"]["freight"]["road_width_primary_m"]
    if length <= 0:
        raise ValueError("Yard overlaps the valley road")

    def grid(a, b):
        x, y = np.meshgrid(
            np.linspace(-a / 2, a / 2, math.ceil(a) + 1),
            np.linspace(-b / 2, b / 2, math.ceil(b) + 1),
        )
        return np.c_[x.ravel(), y.ravel()]

    pad = centre + grid(w, h)
    spur = road - [0, length / 2] + grid(width, length)
    ground = f.sample(z, origin, step, pad)[0]
    start = f.sample(z, origin, step, road[None, :])[0][0]
    rise = length * c["access_grade_pct"] / 100
    level = np.clip((ground.min() + ground.max()) / 2, start - rise, start + rise)
    depths = (
        start
        + (road[1] - spur[:, 1]) * (level - start) / length
        - f.sample(z, origin, step, spur)[0]
    )
    edge = centre - [w / 2, 0]
    return dict(
        bounds=bound_hits(s, np.vstack([pad, spur]), 0.75),
        pivot_ids=ids[k : k + 2],
        road_m=road.tolist(),
        centre_m=centre.tolist(),
        entry_m=edge.tolist(),
        level_m=float(level),
        spur_m=length,
        spur_max_m=float(abs(depths).max()),
        pad_max_m=float(abs(ground - level).max()),
        setback_margin_m=float(
            f.sample(obs, origin, step, np.vstack([pad, spur]))[0].min()
        ),
        area_m2=w * h + length * width,
    )


def routes(s, base):
    spec = s.spec
    opts = spec["access_options"]
    env = opts["envelope"]
    road = spec["infrastructure"]["freight"]
    origin, z, step, obs, tan, wet, buildings = s.plot["haul_surface"]
    original, path, *_ = s.plot["haul"]
    pad = yard(s, path, base["road_ids"])
    output = {}
    traces = {}
    tier = spec["enlargement"]["human_scale_caps_m"]["retaining_wall_tier_max_m"]
    for key, trial in opts["routes"].items():
        cfg = {**spec["northern_freight"], **trial}
        scale = spec["enlargement"]["linear_scale_multiplier"] / cfg["seed_scale"]
        transfer = "carrier" in trial
        if "line_m" in trial:
            seed = np.array(trial["line_m"]) * scale
        else:
            seed = np.vstack(
                [
                    np.array(cfg["controls_m"][: trial["keep"]]) * scale,
                    np.array(trial["bends_m"]) * scale,
                    [0, 0],
                ]
            )
        seed[0] = path[0]
        seed[-1] = pad["entry_m"] if transfer else path[-1]
        ends = (original[2][0], pad["level_m"] if transfer else original[2][-1])
        width = trial.get("width_m", road["road_width_primary_m"])
        cap = trial.get("grade_pct", road["max_cart_grade_pct"])
        # A finished line already clears the rock. Fitting would pull it back.
        p = (
            seed
            if "line_m" in trial
            else f.fit(
                seed, gaussian_filter(z, 0.7), obs, origin, step, *ends, cfg, tan
            )
        )
        row, trace = f.align(p, origin, z, step, width, ends, cap, cfg)
        if trace is None:
            raise ValueError(f"No vertical profile for {key}")
        D, xy, H, earth, strip, R = trace
        high = abs(H[:, None] - earth).max(axis=1) > tier
        tree = cKDTree(xy)
        pairs = tree.query_pairs(25, output_type="ndarray")
        i, j = pairs[np.diff(D[pairs]).ravel() > 26].T
        edges = strip[:, ::10, :].reshape(-1, 2)
        refs = [
            r
            for r in s.plot["regional_context"][0]
            if not r["disabled"]
            and not r["enable_parent"]
            and r["name"].startswith(
                ("Rock", "MountainTrim", "TreePineForest", "WRFence")
            )
        ]
        objects = np.array([r["game_xyz"][:2] for r in refs]) * s.factor
        clear = (
            env["pack_clear_m"]
            if key == "pack"
            else width + 2 * s.cal["road_shoulder_m"]
        )
        row.update(
            width_m=width,
            grade_cap_pct=cap,
            rise_m=float(H[0] - H[-1]),
            above_tier_m=float(np.diff(D) @ (high[1:] | high[:-1])),
            leg_separation_m=float(min(f.norm(xy[i] - xy[j]), default=25)),
            building_pivot_m=float(tree.query(buildings)[0].min()),
            water_edge_m=float(f.sample(wet, origin, step, edges)[0].min()),
            obstacle_pivots=int((tree.query(objects)[0] <= clear / 2).sum()),
            setback_margin_m=float(f.sample(obs, origin, step, xy)[0].min()),
            clearing_ha={
                k: float(
                    np.diff(D)
                    @ (f.sample(v.astype(float), origin, step, xy[:-1])[0] > 0.5)
                )
                * clear
                / 10000
                for k, v in s.plot["wood"][1].items()
            },
        )
        if transfer:
            row["entry_angle_deg"] = float(
                np.degrees(
                    np.arctan2(abs(xy[-1, 1] - xy[-2, 1]), xy[-1, 0] - xy[-2, 0])
                )
            )
        row["bounds"] = bound_hits(s, xy, clear / 2)
        row["audit"] = audit_strip(strip, H, z, origin, step, tier)
        if key == "pack":
            s.plot["pack_trace"] = trace
            cart_curve = {
                **cfg,
                "grade_change_pct_m": spec["northern_freight"]["grade_change_pct_m"],
            }
            _, smooth = f.align(p, origin, z, step, width, ends, cap, cart_curve)
            row["cart_transition_audit"] = (
                audit_strip(smooth[4], smooth[2], z, origin, step, tier)
                if smooth is not None
                else None
            )
            wider, _ = f.align(p, origin, z, step, clear, ends, cap, cfg)
            row["full_bench_min_peak_m"] = wider.get("min_worst_excavation_or_fill_m")
            gentle, _ = f.align(p, origin, z, step, width, ends, cfg["gentle_pct"], cfg)
            row["gentle_min_peak_m"] = gentle.get("min_worst_excavation_or_fill_m")
        else:
            team = cfg["team"]
            mass = (
                team["tare_kg"][0]
                + team["driver_gear_kg"]
                + (
                    trial["carrier"]["dense_kg"]
                    if transfer
                    else spec["provisioning"]["traffic"]["payload_kg"]
                )
            )
            row["effort_pct"] = {
                k: 100 * f.effort(cap / 100, v, team["horses"], mass, team)
                for k, v in team["surface"].items()
            }
            r = min(R)
            row["corner_margin_m"] = float(
                width / 2
                + r
                - np.hypot(r + env["vehicle_width_m"] / 2, env["vehicle_length_m"] / 2)
            )
        output[key] = row
        traces[key] = (xy, high)
    s.plot["trials"] = traces
    return pad, output


def dispatch(kg, lower, upper, rounds, *, workdays=None):
    """Deliver equal portions of each cargo class, never forwarding unreceived goods."""
    mixed = sum(v for k, v in kg.items() if k != "hay")
    masses = (mixed, kg["hay"])
    n, m = [math.ceil(a / b) for a, b in zip(masses, lower, strict=True)]
    forage = np.diff(np.arange(n + m + 1) * m // (n + m))
    count = [math.ceil(a / b) for a, b in zip(masses, upper, strict=True)]
    ready = []
    for group, loads in enumerate(count):
        incoming = np.flatnonzero(forage == group)
        for i in range(1, loads + 1):
            index = math.ceil(i * len(incoming) / loads) - 1
            ready.append((int(incoming[index]) + 1, group))
    # Consecutive turns may share a day if both loads are available.
    dates = [[], []]
    active = set()
    peak = 0
    ready.sort()
    if workdays is not None and len(workdays) != math.ceil(len(ready) / rounds):
        raise ValueError("Wrong number of carrier days")
    for i in range(0, len(ready), rounds):
        batch = ready[i : i + rounds]
        date = max(batch[-1][0], max(active, default=0) + 1)
        if workdays is not None:
            if workdays[i // rounds] - 1 < date:
                raise ValueError("Carrier scheduled before freight is ready")
            date = workdays[i // rounds] - 1
        active.add(date)
        stock = sum(
            masses[j]
            * (
                np.sum(forage[: date + 1] == j) / np.sum(forage == j)
                - len(dates[j]) / count[j]
            )
            for j in (0, 1)
        )
        peak = max(peak, float(stock))
        for _, j in batch:
            dates[j].append(date)
    return dict(
        lower_loads=n + m,
        upper_loads=sum(count),
        active_days=len(active),
        last_day=max(active) + 1,
        dates=dates,
        peak_kg=peak,
    )


def carriage(spec, row, traffic, key, route, rounds=None, *, startup=False):
    opts = spec["access_options"]
    op = opts["operations"]
    cfg = opts["routes"][key]
    lot = row["initial_buffer" if startup else "lot"]
    team = spec["northern_freight"]["team"]
    cycle = (
        route["run_m"] * 0.06 * (1 / team["loaded_kmh"] + 1 / team["return_kmh"])
        + route["rest_count"] * team["pause_min"]
        + team["turnaround_min"]
    )
    per_day = min(
        rounds or op["max_rounds_day"],
        int(spec["provisioning"]["trade"]["hours_per_day"] * 60 / cycle),
    )
    if per_day < 1:
        raise ValueError("A round exceeds a shift")
    if "carrier" not in cfg:
        window = f.delivery_window(spec, row, traffic)
        return dict(
            lower_loads=lot["loads"],
            upper_loads=lot["loads"],
            active_days=lot["loads"],
            last_day=lot["loads"],
            cycle_min=cycle,
            extra_d=0,
            stock_ok=bool(window["food_pass"]),
            peak_kg=0,
        )
    c = cfg["carrier"]
    lower = traffic["payload_kg"], traffic["hay_payload_kg"]
    upper = c["dense_kg"], c["hay_kg"]
    turn = dispatch(
        lot["kg"],
        lower,
        upper,
        per_day,
        workdays=None if startup else cfg.get("workdays"),
    )
    if turn["lower_loads"] != lot["loads"]:
        raise ValueError("Lost a valley delivery")
    opened = 365 - traffic["bulk_closed_days"]
    dates = np.arange(traffic["lots"]) * opened // traffic["lots"]
    valid = turn["last_day"] <= np.diff(np.r_[dates, opened]).min()
    if valid and not startup:
        for name, value in row["kg"].items():
            slots = turn["dates"][int(name == "hay")]
            arrivals = np.zeros(365)
            np.add.at(
                arrivals, (dates[:, None] + slots).ravel(), lot["kg"][name] / len(slots)
            )
            buffer = row["initial_buffer"]["kg"][name]
            winter = buffer / traffic["buffer_days"]
            demand = np.where(
                np.arange(365) < opened,
                (value - winter * (365 - opened)) / opened,
                winter,
            )
            stock = buffer + np.cumsum(arrivals - demand)
            if not np.isclose(stock[-1], buffer):
                raise ValueError("Transfer changed annual supplies")
            valid = valid and stock.min() >= -1e-6
    prices = row["prices"]
    feed = sum(
        x * prices[k]
        for x, k in zip(traffic["visitor_oats_hay_kg"], ["oats", "hay"], strict=True)
    )
    days = turn["active_days"]
    hire = days * c["animals"] * c.get("hire_d", 0)
    extra = hire + days * (
        (c["handlers"] + op["loading_crew"]) * prices["farm"] + c["animals"] * feed
    )
    turn.update(
        cycle_min=cycle,
        turns_per_day=per_day,
        extra_d=extra,
        stock_ok=bool(valid),
        animal_days=days * c["animals"],
        hire_d=hire,
    )
    return turn


def stage(spec, mix):
    case = deepcopy(spec)
    e = case["enlargement"]
    previous = e["new_home_roles"]
    eq = case["livelihood"]["calendar"]["equivalents"]
    if any(v < 0 or v > n for v, n in zip(mix, previous.values(), strict=True)):
        raise ValueError("Invalid occupation mix")
    workers = eq[0] + round(
        sum(v * w / n for v, n, w in zip(mix, previous.values(), eq[1:], strict=True))
    )
    e["target_households"] += sum(mix) - sum(previous.values())
    e["target_population"] = (
        e["vanilla_approx_residents"] + sum(mix) * e["people_per_new_household"]
    )
    e["new_home_roles"] = dict(zip(previous, mix, strict=True))
    return case, workers


def study_cases(spec):
    """Build the range first, then the two historical comparisons, on private copies."""
    opts = spec["access_options"]
    limits = spec["enlargement"]["population_range"]
    main = dict(zip(limits["residents"], limits["homes"], strict=True))
    if (
        sum(spec["livelihood"]["calendar"]["equivalents"])
        != spec["provisioning"]["trade"]["labour_equivalents"]
    ):
        raise ValueError("Roster differs from food trial")
    trials = {}
    for mix in opts["stages"]:
        case, workers = stage(spec, mix)
        e = case["enlargement"]
        pop = e["target_population"]
        if pop in main and e["target_households"] != main[pop]:
            raise ValueError("Stage disagrees with population range")
        p = case["provisioning"]
        trade = p["trade"]
        # The preliminary annual food screen scales overhead with premises.
        # The monthly calendar replaces that estimate with individual tasks.
        trade["local_days"] = round(
            trade["local_days"]
            * e["target_households"]
            / spec["enlargement"]["target_households"]
        )
        trade.update(
            labour_equivalents=workers,
            trial_crew=workers // 2,
            timing=opts["mill_timing"],
            production="local",
        )
        # Only these staged accounts include hire. Fieldwork prices it separately.
        carrier = case["access_options"]["routes"]["pack"]["carrier"]
        carrier["hire_d"] = case["fieldwork"]["hire_d"]
        for test in p["tests"].values():
            if "crew" in test:
                test["crew"] = workers // 2
        case["livelihood"]["tests"]["fewer"]["workers"] = math.floor(
            workers * opts["operations"]["reduced_workers_share"]
        )
        trials[pop] = (case, workers)
    return {str(pop): trials[pop] for pop in [*main, *opts["comparison_residents"]]}


def forest_ha(spec, ha):
    """Hectares that give the measured yearly wood at the budget's own rate, so every budget uses the same trees."""
    f = spec["woodland"]["forest"]
    return f["measured_m3_year"] / (f["increment_m3sk_ha_year"] * f["delivered_share"] * f["wood_fraction"]) if f.get("measured_m3_year") else ha


def production(spec, wood, mech, ha):
    trade = spec["provisioning"]["trade"]
    gauge = wood["gauges"][trade["gauge"]][trade["timing"]]
    local = trade["production"] == "local"
    feed = spec["woodland"]["saw"]["feed_m_min" if local else "fast_feed_m_min"]
    b = woodland.budget(
        spec, mech, ha, gauge["mean"], feed=feed, hewn=True, local_only=local
    )
    years = woodland.annual_series(
        spec, mech, ha, gauge["shifts"], feed, hewn=True, local_only=local
    )
    build = woodland.annual_series(
        spec, mech, ha, gauge["shifts"], feed, build=True, hewn=True
    )
    return dict(
        saw=wood["saw"],
        scenarios={trade["production"]: b},
        shifts=woodland.scheduled_shifts(gauge["monthly_shifts"], years["start_empty"]),
        ledger=years["start_empty"],
        build_balance_m3=build["mean_balance_m3"],
        running_balance_m3=years["mean_balance_m3"],
    )


def balance(
    case,
    workers,
    production,
    land,
    garden,
    key,
    route,
    *,
    food_case="contract",
    seasonal=False,
    slow=False,
    dairy=False,
    care=False,
    high=False,
    intermediate=False,
    retained=False,
    lighter=False,
    craft=False,
    months=None,
):
    """One year of food, freight, work and money. `months` collects the monthly work if given a list."""
    spec = deepcopy(case)
    p = spec["provisioning"]
    cal = spec["livelihood"]["calendar"]
    op = spec["access_options"]["operations"]
    crew = workers // 2
    p["tests"]["contract"]["crew"] = crew
    if lighter:
        carrier = spec["access_options"]["routes"][key]["carrier"]
        carrier["hay_kg"] = carrier["animals"] * spec["fieldwork"]["lighter_hay_kg"]
    if craft:
        p["trade"]["external_craft_share"] = op["skilled_share"]
    if dairy:
        for k, v in spec["livelihood"]["produce"]["alternate_dairy_g"].items():
            p["diet"]["basket"][k][0] = v
    test = p["tests"][food_case]
    if high:
        test["stable"] = cal["high_stable_d"]
    traffic = {
        **p["traffic"],
        **test.get("road", {}),
        "minimum_farm_days_per_load": op["minimum_farm_days_per_load"],
    }
    if intermediate:
        traffic["guests"] = op["intermediate_guests"]
    row = food.year(spec, garden, **{**test, "road": traffic})
    ship = live.delivery(spec, row, traffic)
    turn = carriage(spec, row, traffic, key, route, 1 if slow else None)
    offsets = (
        np.sort(np.concatenate(turn["dates"]))
        if "dates" in turn
        else np.arange(turn["upper_loads"])
    )
    starts = (
        np.arange(traffic["lots"])
        * (365 - traffic["bulk_closed_days"])
        // traffic["lots"]
    )
    calendar = (live.day(cal["open_day"]) + starts[:, None] + offsets).ravel() % 365
    ship["monthly_arrivals"] = np.bincount(
        np.repeat(np.arange(12), live.MONTH)[calendar], minlength=12
    ).tolist()
    turn["monthly_arrivals"] = ship["monthly_arrivals"]
    turn["days_ok"] = (
        max(turn["active_days"], turn["lower_loads"]) <= op["working_days_per_order"]
    )
    extra = turn["extra_d"]
    if retained:
        extra *= turn["last_day"] / turn["active_days"]
    row["lot"]["loads"] = turn["upper_loads"]
    row["lot"]["bill_d"] += extra
    row["gap_d"] += extra * traffic["lots"]
    row["paid_days_needed"] = max(0, math.ceil(row["gap_d"] / row["net_day_d"]))
    # Charge a separate carrier for the one-time opening buffer too.
    seed = (
        carriage(spec, row, traffic, key, route, 1 if slow else None, startup=True)
        if key != "contour"
        else None
    )
    if seed:
        row["initial_buffer"]["bill_d"] += seed["extra_d"] * (
            seed["last_day"] / seed["active_days"] if retained else 1
        )
    years = []
    first = spec["woodland"]["gauges"][p["trade"]["gauge"]][1]
    for month, boards in zip(production["shifts"], production["ledger"], strict=True):
        lab = live.allocate(
            spec,
            row,
            production,
            ship,
            month,
            boards["produced"],
            workers=workers,
            extra=0 if seasonal else op["extra_hire_days"],
            home=cal["home_high_hours"] if care else None,
        )
        account = live.account(spec, row, ship, lab, test["tariff"], test["stable"])
        if months is not None:
            months.append(dict(lab, guests=list(ship["guests"]), arrivals=list(ship["monthly_arrivals"]), row=row))
        years.append(
            dict(
                year=first + len(years),
                local_days=lab["local_total"],
                net_d=account["net_d"],
                opening_d=account["opening_d"],
                paid=lab["total_paid"],
                local_deficit=sum(lab["local_shortfall"]),
                horse_deficit=sum(lab["horse_shortfall"]),
                harvest_m3=lab["harvest_m3"],
                wood_gap_m3=lab["wood_gap_m3"],
                missing_boards=boards["unfilled"],
            )
        )
    fee = test["stable"] - min(y["net_d"] for y in years) / (
        row["guest_days"] * traffic["visiting_horses_per_guest"]
    )
    return dict(
        workers=workers,
        crew=crew,
        turn=turn,
        inbound_t=row["inbound_t"],
        guest_days=row["guest_days"],
        wheat_t=row["wheat_equivalent_kg"] / 1000,
        winter_t=sum(row["winter_kg"].values()) / 1000,
        bill_d=row["total_d"] + extra * traffic["lots"],
        receipts_d=row["receipts_d"],
        wage_d=row["net_day_d"],
        outside_days_needed=row["paid_days_needed"],
        extra_d=extra * traffic["lots"],
        sources=live.sources(spec, row, land),
        years=years,
        break_even_stable_d=fee,
        min_net_d=min(y["net_d"] for y in years),
        max_net_d=max(y["net_d"] for y in years),
        min_paid=min(y["paid"] for y in years),
        max_local_deficit=max(y["local_deficit"] for y in years),
        peak_opening_d=max(y["opening_d"] for y in years),
    )


def compare(spec, wood, mech, land, garden, pad, roads):
    opts = spec["access_options"]
    stages = {}
    for pop, (case, workers) in study_cases(spec).items():
        e = case["enlargement"]
        info = dict(
            premises=e["target_households"],
            roles=e["new_home_roles"],
            workers=workers,
            main=int(pop) in e["population_range"]["residents"],
        )
        for key, route in roads.items():
            areas = {
                k: wood["land"]["screens"][k]["ha"]
                - v
                - (0 if key == "contour" else pad["area_m2"] / 10000)
                for k, v in route["clearing_ha"].items()
            }
            areas["working"] = forest_ha(spec, areas["working"])
            prod = production(case, wood, mech, areas["working"])
            bench = prod["scenarios"][case["provisioning"]["trade"]["production"]]
            entry = dict(
                working_cap_m3=areas["working"] * bench["delivered_m3_ha"],
                steady_ha=bench["area_required_ha"],
                working_ha=areas["working"],
                production=prod,
            )
            scenarios = dict(
                busy={},
                seasonal={"seasonal": True},
                quiet={"food_case": "contract_quiet"},
                lean={"food_case": "contract_lean"},
                dairy={"dairy": True},
                dairy_quiet={"dairy": True, "food_case": "contract_quiet"},
                care={"care": True},
                slow={"slow": True},
                reduced={},
                high={"high": True},
                middle={"high": True, "intermediate": True},
                high_seasonal={"high": True, "seasonal": True},
                high_retained={"high": True, "retained": True},
                one_less={},
                high_lean={"high": True, "food_case": "contract_lean"},
                high_quiet={"high": True, "food_case": "contract_quiet"},
                high_dairy={"high": True, "dairy": True},
                high_craft={"high": True, "craft": True},
                high_craft_lean={
                    "high": True,
                    "craft": True,
                    "food_case": "contract_lean",
                },
                high_dairy_lean={
                    "high": True,
                    "dairy": True,
                    "food_case": "contract_lean",
                },
                high_heavy={"high": True, "food_case": "contract_heavy"},
            )
            if key == "pack":
                scenarios["high_lighter"] = dict(high=True, lighter=True)
            for label, params in scenarios.items():
                pool = (
                    math.floor(workers * opts["operations"]["reduced_workers_share"])
                    if label == "reduced"
                    else workers
                )
                if label == "one_less":
                    pool -= 1
                entry[label] = balance(
                    case, pool, prod, land, garden, key, route, **params
                )
            info[key] = entry
        stages[str(e["target_population"])] = info
    return stages


def water_screen(case, folder):
    survey = hydrology.Survey(deepcopy(case), folder / "base")
    trial = hydrology.distribution(survey)
    counts = trial["collection"]
    water = survey.spec["infrastructure"]["water"]
    results = {}
    for guests in [
        0,
        *case["provisioning"]["tests"]["contract"]["road"]["guests"],
        water["provision"]["busy"]["guests"],
    ]:
        water["provision"]["busy"]["guests"] = guests
        queue = hydrology.collection(
            survey,
            np.array(trial["walks_m"]),
            np.array(counts["assigned"]),
            survey.plot["sites"],
        )["busy"]["ice"]
        results[str(guests)] = dict(
            minutes=queue["shared"]["worst_min"],
            first_passing_lps=queue["first_passing_rate_lps"],
        )
    return dict(longest_walk_m=max(trial["walks_m"]), ice_by_guest_count=results)


def run(city):
    s, folder = f.build(city)
    base = f.screen(s)
    pad, roads = routes(s, base)
    spec = s.spec
    district, wood, _ = woodland.run(city, region=spec["livelihood"]["region"])
    garden = food.farmland(district)["garden_ha"]
    land = live.network(district)
    stages = compare(spec, wood, woodland.mill(district), land, garden, pad, roads)
    for pop, (case, _) in study_cases(spec).items():
        stages[pop]["collection"] = water_screen(case, folder)
    data = dict(
        yard=pad,
        routes=roads,
        garden_ha=garden,
        field_screen_ha=land["ha"],
        stages=stages,
    )
    (folder / "options.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    for k, row in roads.items():
        print(
            k,
            round(row["run_m"]),
            round(row["audit"]["peak_m"], 3),
            row["bounds"],
        )
    for pop, stage_data in stages.items():
        print(
            pop,
            stage_data["workers"],
            [round(stage_data[k]["busy"]["min_net_d"]) for k in roads],
        )
        if stage_data["main"]:
            pack = stage_data["pack"]
            print(
                "  Working supply / local need (m3)",
                round(pack["working_cap_m3"], 2),
                round(pack["production"]["scenarios"]["local"]["local_wood_m3"], 2),
            )
            print(
                "  Pack case, imports t, bill d, paid days, days needed, opening d, net d"
            )
            for label in (
                "busy",
                "lean",
                "high",
                "high_quiet",
                "high_lean",
                "high_dairy",
                "high_dairy_lean",
                "high_craft",
                "high_craft_lean",
            ):
                row = pack[label]
                print(
                    " ",
                    label,
                    round(row["inbound_t"], 2),
                    round(row["bill_d"]),
                    row["min_paid"],
                    row["outside_days_needed"],
                    round(row["peak_opening_d"]),
                    round(row["min_net_d"]),
                )
    draw(s, data, folder)
    return data


def draw(s, data, folder):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource
    from matplotlib.collections import LineCollection

    ink = "#173936"
    muted = "#47615b"
    green = "#007365"
    red = "#b43e27"
    paper = "#fbfaf4"
    fig = plt.figure(figsize=(15, 9), facecolor=paper)

    def note(x, y, t, size=11, color=ink, bold=False):
        fig.text(
            x, y, t, fontsize=size, color=color, weight="bold" if bold else "normal"
        )

    note(
        0.045,
        0.94,
        f"{s.spec['meta']['display_name'].upper()}    /    NORTHERN ACCESS                                     DESIGN TRIAL     •     {s.spec['enlargement']['linear_scale_multiplier']:g}× TERRAIN",
        11,
        green,
        True,
    )
    note(
        0.045,
        0.877,
        "The pack trail needs the least excavation",
        24,
        ink,
        True,
    )
    note(
        0.045,
        0.834,
        "Red sections exceed the single 3.5 m retaining tier. Routes start at the far bank of the village bridge.",
        13,
        muted,
    )
    origin, z, step, *_ = s.plot["haul_surface"]
    path = s.plot["haul"][1]
    water = s.plot["wood"][0]
    lines = s.plot["trials"]
    all_xy = np.vstack([v[0] for v in lines.values()] + [path])
    left, bottom = all_xy.min(axis=0) - 40
    right, top = all_xy.max(axis=0) + 40
    x = origin[0] + np.arange(z.shape[1]) * step
    y = origin[1] - np.arange(z.shape[0]) * step
    j = np.flatnonzero((x >= left) & (x <= right))
    i = np.flatnonzero((y >= bottom) & (y <= top))
    bounds = np.ix_(i, j)
    elev = z[bounds]
    shade = LightSource(azdeg=310, altdeg=45).hillshade(elev, dx=step, dy=step)
    rgb = np.array([0.75, 0.8, 0.71]) + (0.22 * shade[:, :, None] - 0.08)
    rgb[water[bounds]] = [0.38, 0.66, 0.73]
    for n, (key, title) in enumerate(
        zip(lines, ["Wider road", "Light carts", "Pack trail"], strict=True)
    ):
        xx = 0.045 + n * 0.209
        ax = fig.add_axes([xx, 0.31, 0.195, 0.45])
        ax.imshow(
            rgb,
            extent=(
                x[j[0]] - step / 2,
                x[j[-1]] + step / 2,
                y[i[-1]] - step / 2,
                y[i[0]] + step / 2,
            ),
        )
        ax.contour(x[j], y[i], elev, levels=16, colors=ink, linewidths=0.35, alpha=0.3)
        ax.plot(*path.T, ls="--", lw=1.4, color="#65604d")
        xy, high = lines[key]
        ax.plot(*xy.T, lw=4.3, color=paper)
        ax.add_collection(
            LineCollection(
                np.stack([xy[:-1], xy[1:]], axis=1),
                colors=np.where(high[1:] | high[:-1], red, green),
                linewidths=2.3,
                capstyle="round",
            )
        )
        ax.scatter(*xy[0], s=45, color=ink, zorder=6)
        ax.scatter(*xy[-1], marker="s", s=55, color=ink, edgecolor=paper, zorder=6)
        ax.set_axis_off()
        ax.set_title(title, color=ink, weight="bold", fontsize=14, pad=9)
        row = data["routes"][key]
        note(
            xx,
            0.273,
            f"{row['run_m'] / 1000:.2f} km   /   {row['grade_cap_pct']:g}% limit",
            12,
            ink,
            True,
        )
        note(
            xx,
            0.24,
            f"{row['audit']['peak_m']:.2f} m peak cut or fill",
            12,
            red if high.any() else green,
            True,
        )
        note(xx, 0.207, f"{row['above_tier_m']:,.0f} m over tier", 11, muted)
    note(0.687, 0.766, "Can the inn cover the gap?", 15, ink, True)
    note(0.687, 0.724, "Worst annual balance with pack freight", 11, muted)
    note(0.687, 0.69, "Comparison pence, six flow years", 11, muted)
    for x0, label in zip([0.687, 0.781, 0.886], ["People", "2d fee", "4d fee"]):
        note(x0, 0.627, label, 12, ink, True)
    for n, (pop, d) in enumerate(data["stages"].items()):
        yy = 0.577 - 0.053 * n
        note(0.688, yy, pop, 13, ink if d["main"] else muted, d["main"])
        for x0, case in [(0.78, "busy"), (0.885, "high")]:
            val = d["pack"][case]["min_net_d"]
            note(x0, yy, f"{val:+,.0f}", 13, red if val < 0 else green, True)
    note(0.687, 0.269, "Fee per visiting horse-day. Both cases", 11, muted)
    note(0.687, 0.239, "assume a busy inn, six extra months", 11, muted)
    note(0.687, 0.209, "of hiring and no board income.", 11, muted)
    note(
        0.045,
        0.128,
        "Dashed line   /   existing road markers                Square   /   valley connection or proposed yard                North is up",
        11,
        muted,
    )
    note(
        0.045,
        0.065,
        "Test the narrow trail at full scale. Check drainage, passing space and the income needed to pay carriers.",
        14,
        ink,
        True,
    )
    fig.savefig(folder / "options.png", dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    run(sys.argv[1])
