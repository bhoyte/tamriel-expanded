"""Reusable engineering & architectural placement checks driven solely by city.yaml."""
from __future__ import annotations

import math
from typing import Any


def check_enlargement(spec: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    enl = spec.get("enlargement", {})
    pop = enl.get("target_population", 0)
    hh = enl.get("target_households", 0)
    pph = enl.get("people_per_household", 5)
    if pop <= 0 or hh <= 0:
        issues.append("Enlargement: target_population and target_households must be > 0")
    elif "people_per_new_household" in enl:
        additional = sum(enl["new_home_roles"].values())
        existing = len(spec["calibration"]["premises"])
        expected = enl["vanilla_approx_residents"] + additional * enl["people_per_new_household"]
        if hh != existing + additional or pop != expected:
            issues.append("Enlargement: occupied premises or population disagree with the household scenario")
        span = enl.get("population_range")
        if span:
            fits = [enl["vanilla_approx_residents"] + (n - existing) * enl["people_per_new_household"] for n in span["homes"]]
            if fits != span["residents"] or fits[0] >= fits[1]:
                issues.append("Enlargement: population_range residents and homes disagree")
    elif abs(hh * pph - pop) > pph:
        issues.append(f"Enlargement: households*pph ({hh}*{pph}={hh*pph}) != target_population ({pop})")

    caps = enl.get("human_scale_caps_m", {})
    if caps.get("door_height_m", 0) > 2.6:
        issues.append(f"Anti-Ant-Man violation: door_height_m={caps['door_height_m']} > 2.6 m")
    if caps.get("bridge_deck_width_m", 0) > 6.5:
        issues.append(f"Anti-Ant-Man violation: bridge_deck_width_m={caps['bridge_deck_width_m']} > 6.5 m")
    return issues


def water_demand(spec):
    w = spec["infrastructure"]["water"]
    population = spec["enlargement"]["target_population"]
    litres = w["demand_l_per_person_day"]
    loss = w["losses_fraction"]
    if not 0 <= loss < 1:
        raise ValueError("Loss fraction must be in [0,1)")
    result = {}
    dist = w["distribution"]
    for name, cfg in w["provision"].items():
        counts = (cfg["guests"], cfg["horses"], cfg["litres_per_horse"], cfg["workshop_l_day"])
        if litres <= 0 or min(counts) < 0 or not all(math.isfinite(x) for x in counts):
            raise ValueError("Invalid provision quantities")
        people = (population + cfg["guests"]) * litres
        animals = cfg["horses"] * cfg["litres_per_horse"]
        delivered = people + animals + cfg["workshop_l_day"]
        gross = delivered / (1 - loss)
        threshold = gross / 86400
        result[name] = dict(
            domestic_l_day=population * litres,
            delivered_l_day=delivered,
            gross_l_day=gross,
            min_source_lps=threshold,
            storage_hours=24 * w["tank"]["usable_m3"] * 1000 / gross,
            outlet_hours=delivered / (3600 * dist["per_outlet_lps"] * dist["outlets"]),
            resident_capacity=[
                max(0, math.floor((q * 86400 * (1 - loss) - (delivered - population * litres)) / litres))
                for q in w["source_trials_lps"]
            ],
            balances_l_day=[q * 86400 - gross for q in w["source_trials_lps"]],
        )
    return result


def check_infrastructure(spec: dict[str, Any], access=None) -> list[str]:
    issues: list[str] = []
    enl = spec.get("enlargement", {})
    infra = spec.get("infrastructure", {})
    pop = enl.get("target_population", 0)

    # Keep unknown supply explicit until a resource check is requested.
    gate = spec.get("gates", {}).get("L2_water_and_resources", {})
    require_supply = gate.get("check_ok") or gate.get("status", "proposed") != "proposed"
    water = infra.get("water", {})
    l_per_person = water.get("demand_l_per_person_day", 50.0)
    if require_supply and "collection" in water and l_per_person >= 50:
        if access is None or not access["within_limit"] or not all(
            case["shared"]["collection_ok"] for case in access["collection"]["busy"].values()
        ):
            issues.append("Water collection: intermediate trial needs a passing walk and peak collection time in all seasons")
    demand_lps = (pop * l_per_person) / 86400.0
    if "provision" in water:
        try:
            demand_lps = max(x["min_source_lps"] for x in water_demand(spec).values())
            if not math.isfinite(demand_lps) or demand_lps <= 0:
                raise ValueError("Demand must be positive and finite")
        except (KeyError, ValueError, TypeError, ZeroDivisionError) as exc:
            issues.append(f"Invalid water demand scenario: {exc}")
    if require_supply and "hydrology" in spec:
        evidence = spec["hydrology"].get("evidence", {})
        for key in ("seasonal_flow_and_flood", "mill_drive_and_access", "crossing_scour_and_loads",
                    "safe_source_and_delivery", "drainage_and_waste"):
            if not isinstance(evidence.get(key), str) or not evidence[key].strip():
                issues.append(f"Hydrology review missing evidence for {key}")
    if require_supply and not {"spring", "summer", "autumn", "winter"}.issubset(water.get("seasonal_source_lps", {})):
        issues.append("Water supply needs four seasonal estimates before resource approval")
    for season, source_lps in water.get("seasonal_source_lps", {}).items():
        if source_lps is None:
            if require_supply:
                issues.append(f"Water supply unknown in {season}")
        elif not isinstance(source_lps, (int, float)) or not math.isfinite(source_lps):
            issues.append(f"Water supply invalid in {season}")
        elif source_lps < demand_lps:
            issues.append(
                f"Water deficit in {season}: source {source_lps:.5f} L/s < demand {demand_lps:.5f} L/s"
            )
    if water.get("max_static_pressure_bar", 0) > 4.0:
        issues.append(
            f"Water pressure warning: max_static_pressure_bar={water['max_static_pressure_bar']} > 4.0 bar"
        )

    # Drainage / sewer cover policy
    drain = infra.get("drainage", {})
    if drain.get("min_crown_cover_m", 0) < 1.0:
        issues.append("Drainage: min_crown_cover_m must be >= 1.0 m (frost/load safety)")

    # Freight grade limits
    freight = infra.get("freight", {})
    if freight.get("max_cart_grade_pct", 0) > 9.0:
        issues.append(
            f"Freight: max_cart_grade_pct={freight['max_cart_grade_pct']}% exceeds horse-cart safety (9%)"
        )
    if "turning_radius_m" not in freight:
        issues.append("Freight: missing turning_radius_m")
    elif freight["turning_radius_m"] < 5.5:
        issues.append(
            f"Freight: turning_radius_m={freight['turning_radius_m']} m too tight for loaded wagon"
        )

    # Fuel / firewood budget (cold climate sanity)
    fuel = infra.get("fuel", {})
    hh = enl.get("target_households", 0)
    if "comparison_solid_m3_per_household_year" in fuel:
        supply = fuel.get("annual_supply_solid_m3")
        demand = fuel.get("design_solid_m3_per_household_year")
        if require_supply and (supply is None or demand is None):
            issues.append("Fuel requires independent design demand and woodland supply before resource approval")
        if supply is not None and demand is not None and supply < hh * demand:
            issues.append("Fuel deficit in annual solid wood volume")
    cords_per_hh_yr = fuel.get("cords_per_household_year", 0)
    supply_cords_yr = fuel.get("annual_supply_cords", 0)
    if cords_per_hh_yr > 0 and supply_cords_yr < hh * cords_per_hh_yr:
        issues.append(
            f"Fuel deficit: {supply_cords_yr} cords/yr < {hh * cords_per_hh_yr} cords/yr needed"
        )
    return issues


def check_placements(
    lots: list[dict[str, Any]],
    spec: dict[str, Any],
) -> tuple[list[str], list[str]]:
    """Return (hard_issues, undercroft_review_flags) for a list of building lots."""
    issues: list[str] = []
    flags: list[str] = []
    arch = spec.get("architecture", {})
    max_flat_relief = arch.get("undercroft_flag_relief_m", 0.5)
    min_gap = arch.get("min_lot_gap_m", 0.15)

    for lot in lots:
        lid = lot.get("id", "unknown")
        sx, sy, sz = lot.get("scale", [1.0, 1.0, 1.0])
        if not arch.get("allow_non_uniform_mesh_stretch", False):
            if max(sx, sy, sz) - min(sx, sy, sz) > 0.01:
                issues.append(f"Non-uniform stretch on {lid}: scale={lot.get('scale')}")
        relief = lot.get("corner_relief_m", 0.0)
        if relief > max_flat_relief:
            flags.append(f"{lid}: corner relief {relief:.2f} m > {max_flat_relief:.2f} m (needs stepped plinth/undercroft)")

    # Pairwise 2D AABB overlap screen (center + dims)
    for i in range(len(lots)):
        a = lots[i]
        ax, ay = a["center_m"][0], a["center_m"][1]
        aw, ad = a["dims_m"][0], a["dims_m"][1]
        for j in range(i + 1, len(lots)):
            b = lots[j]
            bx, by = b["center_m"][0], b["center_m"][1]
            bw, bd = b["dims_m"][0], b["dims_m"][1]
            ox = (aw + bw) * 0.5 - abs(ax - bx)
            oy = (ad + bd) * 0.5 - abs(ay - by)
            if ox > min_gap and oy > min_gap:
                issues.append(
                    f"Overlap {a['id']} <-> {b['id']}: {ox:.2f} m x {oy:.2f} m"
                )
    return issues, flags


def polyline_cover_check(
    samples_ground_m: list[float],
    samples_invert_m: list[float],
    shell_height_m: float,
    min_cover_m: float,
) -> list[int]:
    """Return indices where a buried line breaks daylight or violates minimum cover."""
    bad: list[int] = []
    for i, (g, inv) in enumerate(zip(samples_ground_m, samples_invert_m)):
        if math.isfinite(g) and (g - (inv + shell_height_m)) < min_cover_m:
            bad.append(i)
    return bad
