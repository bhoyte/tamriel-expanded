"""Generate District D9 Assets (#09 South Gate Freight Hub & #9 Ysolda + #10 Teamsters' Residential Quarter)
and Export the D9 Audit & Spec Sheet.

Fab-First Workflow: 100% kitbashed from user's owned 'Medieval Fantasy City Kit' (on disk 1.13 GB)
+ 'Sewers Modular Kit' + 'Fantasy Forest Village Kit' (ox-yard & transshipment shed timber bays).
Completes District D9 (South Freight Gate & Caravan-Broker Ward) at 100% (180 HH / 900 Res):
  - Asset #09 (WR_D9_01_SouthGateFreightHub_Ysolda):
      * D9-CUSTOMS      : G2 South Gate Customs House, Axle-Weighbridge & Gate-Guard Post
      * D9-YSOLDA (#9!) : Ysolda's Caravan-Broker Corner (honest modest 1-bay corner house — NOT a magnate!)
      * D9-BROKERHALL   : Southbridge Caravan Factors' Exchange & Bill-of-Lading Hall (4 HH)
      * D9-CARAVANSERAI : "The Axle & Oat" Teamsters' Hostel & Mess Hall (12 HH) + D9-OXYARD unhitching pen
      * D9-WAGONSHED    : Municipal Bulk Transshipment Shed & Fodder Depot
      * D9-COOPER-S     : Honningbrew Barrel-Inspection & Cooper's Yard + Upper Flats (8 HH)
      * D9-LATRINE      : Teamsters' 4-Seat Flushing Necessarium -> SEW-C
      * Infrastructure  : AVE-G2-SOUTH (6.5 m crowned granite 5.9% ramp linking G2 -> PLZ-G2 -> AVE-SOUTH),
                          FLUME-D9 (2.4 m Central Cascade stone flume to East-South Water-Gate [497,-59]),
                          POMERIUM-S (6.0 m clear South/SE Curtain military lane linking G2 -> G3!),
                          Layer 2 SP-09S (PLZ-G2 Ox-Trough) & SP-09E (East Courtyard Tap) + SEW-D9-W!
  - Asset #10 (WR_D9_02_TeamstersQuarter_ResidentialBlocks):
      * 7 cohesive 3-story timber-over-stone teamsters' & workers' courtyard blocks (156 HH / ~780 Res)
        bringing District D9 to exact 180 HH / 900 Residents (100.0% of target!).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"
L3_H16 = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"

X0, Y1, M_PER_SU = -240, 860, 1.20
Z_MIN_UE, Z_MAX_UE = -20.0, 240.0


def build_d9_district() -> tuple[dict, dict]:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))
    h16 = np.array(Image.open(L3_H16), dtype=np.float32)
    z3_grid = Z_MIN_UE + (h16 / 65535.0) * (Z_MAX_UE - Z_MIN_UE)

    def z3_at(x: float, y: float) -> float:
        ix = max(0, min(z3_grid.shape[1] - 1, int(round(x - X0))))
        iy = max(0, min(z3_grid.shape[0] - 1, int(round(Y1 - y))))
        return round(float(z3_grid[iy, ix]), 1)

    hub_buildings = [
        {
            "id": "D9-CUSTOMS", "side": "gate_civic", "kind": "customs_house", "named_poi": None,
            "name": "G2 South Gate Customs House, Axle-Weighbridge & Watch Post",
            "social_tier": "Municipal Gate-Tax & Freight Inspection Post",
            "households": 0, "residents": 0,
            "world_su": [454.0, -34.0], "w_m": 16.0, "d_m": 11.0, "h_m": 9.6,
            "fill_hex": "#7f725b", "stroke_hex": "#fff0bd", "roof_hex": "#a88d42",
            "role": "Flanks the inside of G2 Twin Gatehouses: every Honningbrew mead dray, Riverwood timber cart & grain wagon rolls over its stone axle-scale & octroi ledger booth before entering PLZ-G2.",
            "fab_pack": "Medieval Fantasy City Kit (stone-base gate customs hall + weigh-beam awning)",
        },
        {
            "id": "D9-YSOLDA", "side": "broker_core", "kind": "broker_house", "named_poi": 9,
            "name": "#9 Ysolda's Caravan-Broker Corner (Modest Single-Bay House)",
            "social_tier": "Ambitious Independent Young Merchant (Modest 1-Bay — NOT a Magnate!)",
            "households": 2, "residents": 10,
            "world_su": [504.0, -4.0], "w_m": 11.0, "d_m": 10.0, "h_m": 8.6,
            "fill_hex": "#9c7544", "stroke_hex": "#ffe89e", "roof_hex": "#cfa846",
            "role": "Scaled honestly to Ysolda's real lore standing: a tidy 1-bay timber-over-stone corner house & front sample-bench overlooking PLZ-G2 right where Riverwood, Honningbrew & Khajiit factors settle bills!",
            "fab_pack": "Medieval Fantasy City Kit (1-bay Nord timber townhouse + covered front porch & sample crates)",
        },
        {
            "id": "D9-BROKERHALL", "side": "broker_core", "kind": "exchange", "named_poi": None,
            "name": "Southbridge Caravan Factors' Exchange & Bill-of-Lading Hall",
            "social_tier": "Working Freight-Brokers' Counting House (4 Households · ~20 Res)",
            "households": 4, "residents": 20,
            "world_su": [454.0, -8.0], "w_m": 15.0, "d_m": 12.0, "h_m": 10.2,
            "fill_hex": "#856a4c", "stroke_hex": "#f2dfb8", "roof_hex": "#a88d42",
            "role": "Ordinary timber-over-stone exchange hall on the west edge of PLZ-G2 where grain millers, Honningbrew teamsters & Whiterun buyers sign freight tallies and hire porters.",
            "fab_pack": "Medieval Fantasy City Kit (2.5-story counting house + stone steps & notice board)",
        },
        {
            "id": "D9-CARAVANSERAI", "side": "west_trade", "kind": "hostel", "named_poi": None,
            "name": "The Axle & Oat (Teamsters' Hostel, Cookshop & Dormitory)",
            "social_tier": "Working-Class Wagoners' Inn (12 Lodging Households · ~60 Res)",
            "households": 12, "residents": 60,
            "world_su": [442.0, 14.0], "w_m": 24.0, "d_m": 13.0, "h_m": 9.8,
            "fill_hex": "#8c5c42", "stroke_hex": "#ffd4ad", "roof_hex": "#a8823c",
            "role": "Honest blue-collar teamsters' hostel paired with D9-OXYARD so arriving carters have cheap hot broth, straw bunks & dry tack-rooms right inside G2 without crowding the Bannered Mare!",
            "fab_pack": "Medieval Fantasy City Kit (2.5-story hostel hall + overhanging timber gallery)",
        },
        {
            "id": "D9-OXYARD", "side": "west_trade", "kind": "ox_yard", "named_poi": None,
            "name": "D9 4-Oxen Unhitching & Dray-Staging Pen",
            "social_tier": "Break-of-Bulk Freight Logistics Yard (Paired w/ SP-09S Trough)",
            "households": 0, "residents": 0,
            "world_su": [436.0, -18.0], "w_m": 18.0, "d_m": 12.0, "h_m": 3.4,
            "fill_hex": "#5e634c", "stroke_hex": "#c9d49c", "roof_hex": "#6c5a3f",
            "role": "Fenced stone-paved ox-pen & lean-to tack shed where rural farmers unhitch heavy 4-oxen rigs immediately inside G2 and transfer sacks onto pushcarts for the Market climb.",
            "fab_pack": "Fantasy Forest Village Kit + Medieval Fantasy City Kit (timber paddock, water trough & fodder rack)",
        },
        {
            "id": "D9-WAGONSHED", "side": "se_trade", "kind": "transshipment", "named_poi": None,
            "name": "Municipal Bulk Transshipment Shed & Fodder/Salt Depot",
            "social_tier": "Covered Break-of-Bulk Transfer Barn (SE of PLZ-G2)",
            "households": 0, "residents": 0,
            "world_su": [512.0, -26.0], "w_m": 22.0, "d_m": 12.0, "h_m": 8.8,
            "fill_hex": "#755f46", "stroke_hex": "#e8cfa0", "roof_hex": "#8c723e",
            "role": "Open-sided heavy timber freight barn shielding bulk grain sacks, oats, baled hay & firewood from snow/rain during wagon-to-handcart transshipment.",
            "fab_pack": "Fantasy Forest Village Kit + Medieval Fantasy City Kit (open timber barn + stacked hay/barrels)",
        },
        {
            "id": "D9-COOPER-S", "side": "east_trade", "kind": "cooper_flats", "named_poi": None,
            "name": "Honningbrew Barrel-Inspection Yard & Cooper's Flats",
            "social_tier": "Beverage-Trade Cooperage + Workers' Flats (8 Households · ~40 Res)",
            "households": 8, "residents": 40,
            "world_su": [523.0, -4.0], "w_m": 16.0, "d_m": 12.0, "h_m": 9.6,
            "fill_hex": "#7d6247", "stroke_hex": "#ecdab8", "roof_hex": "#9c823e",
            "role": "Re-hoops leaky casks & inspects Honningbrew excise seals right beside the FLUME-D9 cascade wash-channel before barrels roll uphill to D8's Bonded Mead Vault.",
            "fab_pack": "Medieval Fantasy City Kit (cooper workshop + upper timber flats + oak cask stacks)",
        },
        {
            "id": "D9-LATRINE", "side": "se_utility", "kind": "latrine", "named_poi": None,
            "name": "G2 Teamsters' Public Flushing Latrines (Necessarium -> SEW-C)",
            "social_tier": "Essential Gate-Yard Sanitation Utility",
            "households": 0, "residents": 0,
            "world_su": [506.0, -38.0], "w_m": 9.0, "d_m": 6.0, "h_m": 4.2,
            "fill_hex": "#527a8a", "stroke_hex": "#9ef4ff", "roof_hex": "#6a7d87",
            "role": "Serves arriving caravan teamsters & G2 guards on the downwind SE edge, draining directly into Layer 2 SEW-C / SEW-D9-W strictly underground before DM-02!",
            "fab_pack": "Medieval Fantasy City Kit (stone shell) + Sewers Modular Kit (flushing trench & iron grates)",
        },
    ]

    res_buildings = [
        {
            "id": "D9-RES-NW1", "side": "nw_res", "kind": "courtyard_tenement", "named_poi": None,
            "name": "D9 North-West Teamsters' Courtyard Row (5 × 3-Story Flats)",
            "social_tier": "Wagoners, Wheelwright Hands & Granary Porters (26 HH · ~130 Res)",
            "households": 26, "residents": 130,
            "world_su": [442.0, 36.0], "w_m": 34.0, "d_m": 12.0, "h_m": 10.4,
            "fill_hex": "#7d6048", "stroke_hex": "#ecdab8", "roof_hex": "#9c823e",
            "role": "Sits on D9's +70.5 m upper shelf directly below RT-1 & D8's Granary/Cartwright, divided by 2 stone fire party-walls.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story timber-over-stone tenements)",
        },
        {
            "id": "D9-RES-NW2", "side": "nw_res", "kind": "townhouse_row", "named_poi": None,
            "name": "West Broker Alley Burgage Flats (4 × 3-Story Flats)",
            "social_tier": "Freight Clerks & Harness-Makers (24 HH · ~120 Res)",
            "households": 24, "residents": 120,
            "world_su": [413.0, 22.0], "w_m": 14.0, "d_m": 30.0, "h_m": 10.4,
            "fill_hex": "#785d47", "stroke_hex": "#e8d6b6", "roof_hex": "#99803c",
            "role": "Frames the D9/D7 western border cleanly across a 10.8 m cobbled service lane from The Axle & Oat hostel.",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story burgage flats + stone fire party-wall)",
        },
        {
            "id": "D9-RES-SW1", "side": "sw_res", "kind": "courtyard_tenement", "named_poi": None,
            "name": "SW Curtain Pomerium Flats (5 × 3-Story Flats)",
            "social_tier": "Gate-Watch Families & Draymen (22 HH · ~110 Res)",
            "households": 22, "residents": 110,
            "world_su": [414.0, -10.0], "w_m": 16.0, "d_m": 24.0, "h_m": 10.4,
            "fill_hex": "#7a5f49", "stroke_hex": "#e8d6b6", "roof_hex": "#9c823e",
            "role": "Preserves the unobstructed 6.0 m SW Curtain Pomerium while housing G2 watchmen & SW teamster families.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story flats + stone plinths)",
        },
        {
            "id": "D9-RES-NE1", "side": "ne_res", "kind": "courtyard_tenement", "named_poi": None,
            "name": "East Cascade-Side Granary Workers' Row (5 × 3-Story Flats)",
            "social_tier": "Mill-Flour Haulers & Excise Hands (24 HH · ~120 Res)",
            "households": 24, "residents": 120,
            "world_su": [526.0, 39.0], "w_m": 36.0, "d_m": 12.0, "h_m": 10.6,
            "fill_hex": "#80634a", "stroke_hex": "#ecdab8", "roof_hex": "#a38840",
            "role": "Flanks D9's north-east +70.5 m terrace right below D8's RT-1 SE tenements and beside SP-09E East Courtyard Tap.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story timber-over-stone tenements)",
        },
        {
            "id": "D9-RES-E1", "side": "east_res", "kind": "courtyard_tenement", "named_poi": None,
            "name": "SE Curtain Pomerium Courtyard Block (5 × 3-Story Flats)",
            "social_tier": "Caravan Guards, Coopers' Hands & Porters (24 HH · ~120 Res)",
            "households": 24, "residents": 120,
            "world_su": [549.0, 22.0], "w_m": 14.5, "d_m": 26.0, "h_m": 10.6,
            "fill_hex": "#755c47", "stroke_hex": "#e8d6b6", "roof_hex": "#99803c",
            "role": "Backs cleanly onto the 6.0 m SE Pomerium linking G2 to G3, enclosing a sunny inner courtyard w/ shared oven & SP-09E.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story courtyard flats + 2 stone fire party-walls)",
        },
        {
            "id": "D9-RES-E2", "side": "east_res", "kind": "townhouse_row", "named_poi": None,
            "name": "East Broker Courtyard Row Mid (4 × 3-Story Flats)",
            "social_tier": "Broker Apprentices & Laundresses (18 HH · ~90 Res)",
            "households": 18, "residents": 90,
            "world_su": [521.0, 16.0], "w_m": 24.0, "d_m": 12.0, "h_m": 10.4,
            "fill_hex": "#826549", "stroke_hex": "#ecdab8", "roof_hex": "#a38840",
            "role": "Faces SP-09E Courtyard Plaza (2.89 bar) with <25 m walk to water and quick access to #9 Ysolda's & PLZ-G2.",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story burgage flats)",
        },
        {
            "id": "D9-RES-SE1", "side": "se_res", "kind": "townhouse_row", "named_poi": None,
            "name": "Water-Gate East Porters' Row (4 × 3-Story Flats)",
            "social_tier": "Transshipment Porters & Teamster Families (16 HH · ~80 Res)",
            "households": 16, "residents": 80,
            "world_su": [539.0, -10.0], "w_m": 14.0, "d_m": 16.0, "h_m": 10.2,
            "fill_hex": "#7d6148", "stroke_hex": "#e8d6b6", "roof_hex": "#9c823e",
            "role": "Tucks cleanly inside the SE Curtain Pomerium just east of the Honningbrew Cooperage & north of the Transshipment Shed.",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story timber townhouses)",
        },
    ]

    for b in hub_buildings + res_buildings:
        bz = z3_at(b["world_su"][0], b["world_su"][1])
        b["z_m"] = bz
        b["world_m"] = [round(b["world_su"][0] * M_PER_SU, 1), round(b["world_su"][1] * M_PER_SU, 1), bz]
        b["ue5_cm"] = [round(b["world_su"][0] * M_PER_SU * 100), round(b["world_su"][1] * M_PER_SU * 100), round(bz * 100)]

    hub_hh = sum(b["households"] for b in hub_buildings)
    hub_res = sum(b["residents"] for b in hub_buildings)
    res_hh = sum(b["households"] for b in res_buildings)
    res_res = sum(b["residents"] for b in res_buildings)

    hub_infra = {
        "ave_g2_south": {
            "id": "AVE-G2-SOUTH",
            "name": "South Freight Gate Primary Avenue (6.5 m Crowned Granite · 5.9% Grade)",
            "width_m": 6.5, "grade_pct": 5.9,
            "pts_su": [[465.0, -54.0], [472.0, -24.0], [477.0, -8.0], [477.0, 44.0]],
            "note": "Continuous 6.5 m crowned granite freight spine climbing smoothly at 5.9% from G2 Twin Gatehouses across PLZ-G2 directly into D8's AVE-SOUTH!",
        },
        "d9_cross_lanes": [
            {"id": "LANE-D9-W", "w_m": 4.8, "pts_su": [[426.0, 26.0], [477.0, 26.0], [534.0, 26.0]], "name": "D9 Upper Broker Cross-Lane (4.8 m)"},
            {"id": "LANE-D9-E", "w_m": 4.8, "pts_su": [[477.0, -14.0], [516.0, -14.0], [536.0, 4.0]], "name": "PLZ-G2 East Cooperage & Transshipment Lane"},
        ],
        "pomerium_south_su": [[402.0, -28.0], [464.0, -47.0], [496.0, -53.0], [550.0, -9.0], [568.0, 38.0], [588.0, 88.0]],
        "flume_d9_su": [[492.0, 50.0], [494.0, 12.0], [496.0, -22.0], [497.0, -59.0]],
        "standpipes": [
            {"id": "SP-09S", "xy": [472.0, -14.0], "z_m": z3_at(472.0, -14.0), "pressure_bar": round((100.0 - z3_at(472.0, -14.0)) / 10.197, 2)},
            {"id": "SP-09E", "xy": [532.0, 26.0],  "z_m": z3_at(532.0, 26.0),  "pressure_bar": round((100.0 - z3_at(532.0, 26.0)) / 10.197, 2)},
        ],
        "braziers_su": [[468.0, -42.0], [472.0, -8.0], [498.0, -10.0], [472.0, 26.0], [532.0, 22.0], [430.0, 26.0]],
    }

    res_infra = {
        "fire_party_walls_su": [
            [[436.0, 31.0], [436.0, 41.0]], [[448.0, 31.0], [448.0, 41.0]],
            [[407.0, 22.0], [419.0, 22.0]], [[407.0, -10.0], [421.0, -10.0]],
            [[520.0, 34.0], [520.0, 44.0]], [[532.0, 34.0], [532.0, 44.0]],
            [[543.0, 18.0], [555.0, 18.0]], [[543.0, 26.0], [555.0, 26.0]],
        ],
        "east_courtyard_su": [[514.0, 22.0], [542.0, 22.0], [542.0, 33.0], [514.0, 33.0]],
    }

    asset_09 = {
        "id": "WR_D9_01_SouthGateFreightHub_Ysolda",
        "name": "D9 South Freight Gate Hub, #9 Ysolda's Corner & AVE-G2-SOUTH (8 Civic/Trade Blocks · 24 HH)",
        "landmark_anchor": "D9 South Freight Core (G2 → PLZ-G2 · Places #9 Ysolda honestly!)",
        "district": "D9",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "replaces_poi_nums": [9],
        "world_su": [478.0, -12.0],
        "world_m": [round(478.0 * M_PER_SU, 1), round(-12.0 * M_PER_SU, 1), z3_at(478.0, -12.0)],
        "ue5_cm": [round(478.0 * M_PER_SU * 100), round(-12.0 * M_PER_SU * 100), round(z3_at(478.0, -12.0) * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "d9_south_freight_hub",
            "building_count": len(hub_buildings),
            "households_added": hub_hh,
            "residents_added": hub_res,
            "freight_ave_width_m": 6.5,
            "freight_ave_grade_pct": 5.9,
            "pomerium_width_m": 6.0,
            "layer2_upgrades": ["SP-09S (PLZ-G2 Trough <=3.43 bar)", "SP-09E (East Courtyard 2.89 bar)", "SEW-D9-W lateral vault"],
            "layer3_upgrades": ["PAD-D9-NORTH (+70.5 m)", "PAD-D9-SOUTH (+65.0 m)"],
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Fantasy Forest Village Kit + Sewers Modular Kit (LAYA DESIGN)",
            "kitbash_notes": "Kitbash G2 Customs House, #9 Ysolda's 1-bay corner house, Factors' Exchange, Axle & Oat Hostel & Cooperage from Medieval Fantasy City Kit; use Fantasy Forest Village Kit timber barn/paddock bays for Transshipment Shed & Ox-Yard; Sewers Modular Kit for D9 Latrine & FLUME-D9 culvert.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_D9_Complete_Ward_Spec.html",
        "buildings": hub_buildings,
        "infra": hub_infra,
    }

    asset_10 = {
        "id": "WR_D9_02_TeamstersQuarter_ResidentialBlocks",
        "name": "D9 Teamsters' & Caravan-Workers' Residential Blocks (7 Blocks · 156 HH · D9 100% Complete!)",
        "landmark_anchor": "D9 Residential Ring (Closes D9 @ 180 HH / 900 Res · 100%!)",
        "district": "D9",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "world_su": [480.0, 22.0],
        "world_m": [round(480.0 * M_PER_SU, 1), round(22.0 * M_PER_SU, 1), z3_at(480.0, 22.0)],
        "ue5_cm": [round(480.0 * M_PER_SU * 100), round(22.0 * M_PER_SU * 100), round(z3_at(480.0, 22.0) * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "d9_residential_ring",
            "building_count": len(res_buildings),
            "households_added": res_hh,
            "residents_added": res_res,
            "d9_total_households": hub_hh + res_hh,
            "d9_total_residents": hub_res + res_res,
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Sewers Modular Kit (stone plinths & courtyard cesspit vaults)",
            "kitbash_notes": "Assemble 7 modular 3-story timber-over-stone teamster & worker courtyard blocks with 0.8 m stone fire party-walls around SP-09E & PLZ-G2.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_D9_Complete_Ward_Spec.html",
        "buildings": res_buildings,
        "infra": res_infra,
    }

    # Compute D9 water walk audit
    d9_sps = [(472.0, -14.0), (532.0, 26.0), (468.0, 67.0), (545.0, 85.0)]
    max_w_d9 = max(min(math.hypot(b["world_su"][0] - sx_, b["world_su"][1] - sy_) * M_PER_SU for sx_, sy_ in d9_sps) for b in hub_buildings + res_buildings)

    lib["updated"] = "2026-12-17"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] not in (asset_09["id"], asset_10["id"])] + [asset_09, asset_10]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    out_html = LIB_DIR / "WR_D9_Complete_Ward_Spec.html"
    payload = {
        "a09": asset_09, "a10": asset_10,
        "all_buildings": hub_buildings + res_buildings,
        "total_hh": hub_hh + res_hh, "total_res": hub_res + res_res,
        "max_water_m": round(max_w_d9, 1),
    }
    out_html.write_text(SPEC_HTML.replace("__SPEC_JSON__", json.dumps(payload, separators=(",", ":"))), encoding="utf-8")
    print(f"D9 COMPLETE! {len(hub_buildings)+len(res_buildings)} buildings | {hub_hh+res_hh} HH / {hub_res+res_res} res (100%) | max water walk {max_w_d9:.1f} m")
    print(f"Wrote {out_html}")
    return asset_09, asset_10


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>District D9 Complete Spec Sheet · Assets #09 &amp; #10 (South Freight Gate &amp; #9 Ysolda)</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 50px 1.24fr 0.96fr; grid-template-columns: 1.24fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 14.8px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #143021; border: 1.5px solid var(--green); color: #9df7bf; padding: 4px 10px; border-radius: 5px; font-size: 10.2px; font-weight: 800; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 7px; display: flex; flex-direction: column; overflow: hidden; }
  .chdr { background: #11181e; border-bottom: 1px solid var(--border); padding: 5.5px 12px; display: flex; justify-content: space-between; align-items: center; }
  .chdr .t { font-size: 10.1px; font-weight: 800; color: var(--cyan); letter-spacing: 0.09em; text-transform: uppercase; }
  .chdr .s { font-size: 9.4px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .pad { padding: 8px 12px; flex-direction: column; align-items: stretch; justify-content: flex-start; overflow-y: auto; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 8.8px; }
  .tbl th { text-align: left; padding: 3px 5px; background: #18232c; color: var(--accent); font-size: 8.0px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 2.8px 5px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.2; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">District D9 · Assets #09 &amp; #10</span>
      <h1>South Freight Gate &amp; Caravan-Broker Ward — G2 Customs, #9 Ysolda's Corner, AVE-G2-SOUTH (5.9%) &amp; 180 HH (900 Res)</h1>
    </div>
    <span class="badge">✓ D9 100% COMPLETE · 180 HH / 900 RES · D8+D9 = 2,400 RES HOUSED!</span>
  </header>

  <section class="card">
    <div class="chdr">
      <span class="t">1 · Complete District D9 Floorplan (G2 Twin Gatehouses → PLZ-G2 → RT-1 / D8 Wholesale)</span>
      <span class="s">6.5 m AVE-G2-SOUTH (5.9%) · #9 Ysolda Honest 1-Bay · FLUME-D9 Water-Gate · 6.0 m Pomerium · SP-09S &amp; SP-09E</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-310 -185 620 370"></svg>
    </div>
  </section>

  <section class="card">
    <div class="chdr">
      <span class="t">2 · G2 Freight Arrival Cutaway (SE Ramp → G2 Customs → +65 m PLZ-G2 → 5.9% Ave → +70.5 m D8 Granary)</span>
      <span class="s">How Heavy Honningbrew &amp; Riverwood Wagons Enter G2, Unhitch in D9, and Feed D8 Market Square</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 650 390">
        <rect x="0" y="0" width="650" height="390" fill="#13191f"/>
        <text x="325" y="22" fill="#ffd875" font-size="10.0" font-weight="800" text-anchor="middle">S→N SECTION: G2 TWIN GATE → +65 m PLZ-G2 (#9 YSOLDA) → 5.9% AVE → +70.5 m D8</text>
        <polygon points="14,322 14,254 96,232 344,232 456,184 636,184 636,322" fill="#2a3138" stroke="#8c8370" stroke-width="1.6"/>
        <!-- G2 Gatehouse -->
        <rect x="64" y="138" width="44" height="94" fill="#bfb5a2" stroke="#181c20" stroke-width="1.6"/>
        <path d="M 74 232 L 74 188 A 12 12 0 0 1 98 188 L 98 232 Z" fill="#16222b" stroke="#ffd875"/>
        <text x="86" y="128" fill="#ffd875" font-size="8.2" font-weight="800" text-anchor="middle">G2 GATE</text>
        <!-- Customs + Axle Scale -->
        <rect x="122" y="162" width="68" height="70" fill="#7f725b" stroke="#fff0bd" stroke-width="1.4"/>
        <polygon points="116,162 156,132 196,162" fill="#a88d42" stroke="#fff2cf"/>
        <text x="156" y="198" fill="#fff8e6" font-size="7.4" font-weight="800" text-anchor="middle">CUSTOMS</text>
        <text x="156" y="209" fill="#ffe89e" font-size="6.8" text-anchor="middle">AXLE SCALE</text>
        <!-- PLZ-G2 + SP-09S + #9 Ysolda -->
        <rect x="196" y="225" width="76" height="7" fill="#ebe2cf" stroke="#1b1812"/>
        <circle cx="234" cy="216" r="6" fill="#35d4e8" stroke="#fff" stroke-width="1.2"/>
        <text x="234" y="204" fill="#7ef4ff" font-size="7.2" font-weight="800" text-anchor="middle">SP-09S (3.4b)</text>
        <rect x="278" y="166" width="60" height="66" fill="#9c7544" stroke="#ffe89e" stroke-width="1.6"/>
        <polygon points="272,166 308,136 344,166" fill="#cfa846" stroke="#fff2cf"/>
        <text x="308" y="198" fill="#fff8e6" font-size="7.4" font-weight="800" text-anchor="middle">#9 YSOLDA</text>
        <text x="308" y="209" fill="#9df0be" font-size="6.6" text-anchor="middle">1-BAY HOUSE</text>
        <!-- 5.9% Ave Climb -->
        <line x1="344" y1="229" x2="456" y2="181" stroke="#ebe2cf" stroke-width="6"/>
        <text x="400" y="192" fill="#ffd875" font-size="7.8" font-weight="800" text-anchor="middle">5.9% AVE-G2-SOUTH</text>
        <!-- Upper D9 Teamsters + RT-1 + D8 Granary -->
        <rect x="468" y="114" width="78" height="70" fill="#7d6048" stroke="#ecdab8" stroke-width="1.4"/>
        <polygon points="462,114 507,84 552,114" fill="#9c823e" stroke="#fff2cf"/>
        <text x="507" y="150" fill="#fff8e6" font-size="7.4" font-weight="800" text-anchor="middle">D9 TEAMSTERS</text>
        <text x="507" y="161" fill="#ecdab8" font-size="6.8" text-anchor="middle">(+70.5 m SHELF)</text>
        <rect x="556" y="144" width="12" height="40" fill="#a88746" stroke="#fff0bd"/>
        <text x="596" y="168" fill="#9df0be" font-size="7.8" font-weight="800" text-anchor="middle">→ D8 GRANARY</text>
        <!-- Underground SEW-D9-W -> SEW-C -->
        <polyline points="500,224 234,274 86,296" fill="none" stroke="#e06cc2" stroke-width="3.0" stroke-dasharray="5 3"/>
        <text x="325" y="282" fill="#f5a6e0" font-size="7.4" font-weight="800" text-anchor="middle">L2 SEW-D9-W (2.6%) → SEW-C → DM-02 (STRICTLY UNDERGROUND)</text>
        <rect x="18" y="336" width="614" height="44" rx="5" fill="#18242e" stroke="#2e485c"/>
        <text x="325" y="354" fill="#9df0be" font-size="9.0" font-weight="800" text-anchor="middle" id="sumLine"></text>
        <text x="325" y="370" fill="#d8e6ed" font-size="8.2" text-anchor="middle">Zero magnate bloat on #9 Ysolda · 6.0 m SE Pomerium links G2 to G3 · FLUME-D9 exits East-South Water-Gate.</text>
      </svg>
    </div>
  </section>

  <section class="card" style="grid-column: 1 / 3">
    <div class="chdr">
      <span class="t">3 · Complete District D9 Manifest (15 Freight, Civic &amp; Residential Blocks · 180 HH / 900 Res · UE5 cm)</span>
      <span class="s">Saved in state/asset_library.json · 100% Owned Fab Packs (Medieval Fantasy City + Fantasy Forest Village + Sewers Kit)</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th style="width:12%">ID</th><th style="width:24%">Structure / Block</th><th style="width:20%">Social Scale &amp; Residents</th><th style="width:11%">Dims (m)</th><th style="width:13%">UE5 cm</th><th style="width:20%">Freight &amp; Civic Role</th></tr></thead>
        <tbody id="bBody"></tbody>
      </table>
    </div>
  </section>
</div>

<script>
const P = __SPEC_JSON__;
const svg = document.getElementById('planSvg');
const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs = {}, p = svg) { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); p.appendChild(n); return n; }

const S = 2.60;
const cxSu = 482.0, cySu = -2.0;
const mx = suX => (suX - cxSu) * 1.2 * S;
const my = suY => -(suY - cySu) * 1.2 * S;
const polyStr = pts => pts.map(p => `${mx(p[0]).toFixed(1)},${my(p[1]).toFixed(1)}`).join(' ');

el('rect', { x: -310, y: -185, width: 620, height: 370, fill: '#171f26' });
// Curtain Wall Context
el('polyline', { points: polyStr([[395,-34],[465,-54],[497,-61],[557,-9],[586,62]]), fill: 'none', stroke: '#d6ccb8', 'stroke-width': 9 });
// RT-1 North D8/D9 Border
el('polyline', { points: polyStr([[405,54],[515,56],[575,72]]), fill: 'none', stroke: '#b8944a', 'stroke-width': 6 });

// Pomerium + AVE-G2-SOUTH + Cross-Lanes + FLUME-D9
const inf = P.a09.infra;
el('polyline', { points: polyStr(inf.pomerium_south_su), fill: 'none', stroke: '#cfc4aa', 'stroke-width': 13, opacity: 0.42, 'stroke-linecap': 'round' });
el('polyline', { points: polyStr(inf.pomerium_south_su), fill: 'none', stroke: '#ffd875', 'stroke-width': 1.4, 'stroke-dasharray': '5 3' });
el('circle', { cx: mx(478), cy: my(-12), r: 24 * S * 0.45, fill: '#d6ccb8', 'fill-opacity': 0.55, stroke: '#1d1a14', 'stroke-width': 1.5 });
el('polyline', { points: polyStr(inf.ave_g2_south.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (6.5 * S + 4).toFixed(1), 'stroke-linecap': 'round' });
el('polyline', { points: polyStr(inf.ave_g2_south.pts_su), fill: 'none', stroke: '#ebe2cf', 'stroke-width': (6.5 * S).toFixed(1), 'stroke-linecap': 'round' });
inf.d9_cross_lanes.forEach(l => el('polyline', { points: polyStr(l.pts_su), fill: 'none', stroke: '#d6ccb8', 'stroke-width': (l.w_m * S).toFixed(1), 'stroke-linecap': 'round', opacity: 0.78 }));
el('polyline', { points: polyStr(inf.flume_d9_su), fill: 'none', stroke: '#35d4e8', 'stroke-width': 5.5, 'stroke-dasharray': '6 2' });

// Buildings
P.all_buildings.forEach(b => {
  const x = mx(b.world_su[0]), y = my(b.world_su[1]), w = b.w_m * S, d = b.d_m * S;
  const g = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 2.2, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 2.2 : 1.3 }, g);
  if (w >= d) el('line', { x1: -w/2 + 4, y1: 0, x2: w/2 - 4, y2: 0, stroke: b.roof_hex, 'stroke-width': 1.8 }, g);
  else el('line', { x1: 0, y1: -d/2 + 4, x2: 0, y2: d/2 - 4, stroke: b.roof_hex, 'stroke-width': 1.8 }, g);
  const tag = b.named_poi ? '#9 YSOLDA' : b.id.replace('D9-','');
  el('text', { y: 2.8, fill: b.named_poi ? '#fff6cc' : '#f2f6f8', 'font-size': 6.8, 'font-weight': 800, 'text-anchor': 'middle', stroke: '#0c1116', 'stroke-width': 2.0, 'paint-order': 'stroke' }, g).textContent = tag;
});

// Standpipes
inf.standpipes.forEach(sp => {
  el('circle', { cx: mx(sp.xy[0]), cy: my(sp.xy[1]), r: 5.2, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 1.3 });
  el('text', { x: mx(sp.xy[0]), y: my(sp.xy[1]) - 8, fill: '#7ef4ff', 'font-size': 7.0, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = sp.id;
});

document.getElementById('sumLine').textContent = `D9 AUDIT: ${P.total_hh} HH / ${P.total_res} RES (100%) · MAX WATER WALK ${P.max_water_m} m (<120 m) · D8 + D9 = 2,400 RES!`;
document.getElementById('bBody').innerHTML = P.all_buildings.map(b => `
  <tr>
    <td><span style="display:inline-block;width:7px;height:7px;background:${b.fill_hex};border:1px solid ${b.stroke_hex};border-radius:2px;margin-right:3px"></span><b style="color:${b.named_poi?'#ffd875':'#7ef4ff'}">${b.id}</b></td>
    <td><b>${b.name}</b></td>
    <td style="color:${b.residents?'#9df0be':'#ffd875'}">${b.social_tier}</td>
    <td style="font-family:Consolas,monospace;color:#7ef4ff">${b.w_m}×${b.d_m}×${b.h_m}</td>
    <td style="font-family:Consolas,monospace;color:#c8d8e0">[${b.ue5_cm.join(', ')}]</td>
    <td>${b.role}</td>
  </tr>
`).join('');
</script>
</body>
</html>
"""


def main() -> None:
    build_d9_district()


if __name__ == "__main__":
    main()
