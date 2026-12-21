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
    elif abs(hh * pph - pop) > pph:
        issues.append(f"Enlargement: households*pph ({hh}*{pph}={hh*pph}) != target_population ({pop})")

    caps = enl.get("human_scale_caps_m", {})
    if caps.get("door_height_m", 0) > 2.6:
        issues.append(f"Anti-Ant-Man violation: door_height_m={caps['door_height_m']} > 2.6 m")
    if caps.get("bridge_deck_width_m", 0) > 6.5:
        issues.append(f"Anti-Ant-Man violation: bridge_deck_width_m={caps['bridge_deck_width_m']} > 6.5 m")
    return issues


def check_infrastructure(spec: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    enl = spec.get("enlargement", {})
    infra = spec.get("infrastructure", {})
    pop = enl.get("target_population", 0)

    # Water supply vs demand across all 4 seasons
    water = infra.get("water", {})
    l_per_person = water.get("demand_l_per_person_day", 50.0)
    demand_lps = (pop * l_per_person) / 86400.0
    for season, source_lps in water.get("seasonal_source_lps", {}).items():
        if source_lps < demand_lps:
            issues.append(
                f"Water deficit in {season}: source {source_lps:.2f} L/s < demand {demand_lps:.2f} L/s"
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
    if freight.get("turning_radius_m", 0) < 5.5:
        issues.append(
            f"Freight: turning_radius_m={freight['turning_radius_m']} m too tight for loaded wagon"
        )

    # Fuel / firewood budget (cold climate sanity)
    fuel = infra.get("fuel", {})
    hh = enl.get("target_households", 0)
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
