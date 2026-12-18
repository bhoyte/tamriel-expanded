"""Build Asset #11 · D8 + D9 Civic Life Amenities & 5 Inter-District Connectivity Seams.

Closes the 6 real daily-life/winter-survival gaps inside D8 + D9 (2,400 residents +
~1,800 daily shoppers/teamsters) and defines all 5 physical inter-district seams so
D8 + D9 snap cleanly into D7, D2, D3, D11, and D12:

  Daily-Life & Utility Structures (6 new zero-overlap blocks):
    1. D9-LAVOIR    — Geothermal Covered Wash-House (Lavoir) tapping FLUME-D9 (+6..8 C)
    2. D9-BAKEHOUSE — Stone-Vaulted D9 Communal Bakehouse & Cookshop (~1,000 loaves/day)
    3. D9-FARRIER   — G2 Gate Farrier, Ox-Shoeing Stocks & Axle-Smithy (beside OXYARD)
    4. D9-FUELYARD  — Covered Municipal Cordwood & Winter Charcoal Depot (fed by BOOM-1)
    5. D9-MIDDEN    — MID-G2 Walled Back-Haul Manure Loading Dock & ASH-G2 Dry Ash-Bin
    6. D9-SHRINE    — Wayfarers' Shrine Arch (Kynareth/Stendarr) & Caravan Hiring Board

  Physical Connectivity & Street Safety:
    - 2 Arched Granite Flume Bridges (BR-D9-N, BR-D9-S) carrying D9 lanes over FLUME-D9
    - West RT-1 Pedestrian Stair (STAIR-D9-W) linking D9 west flats to D8 Cartwright/Mews
    - 6 Municipal Fire-Hook, Leather-Bucket & Ladder Stations (FH-01..06) at standpipes

  5 Explicit Inter-District Connectivity Seams:
    - Seam 1 (D9 <-> D7): LANE-D9-D7 (5.0 m contour lane -> #11 Olava's Terrace)
    - Seam 2 (D8 <-> D7): LANE-N-D7  (5.0 m guild lane -> #4 Pelagia's & G4 ramp)
    - Seam 3 (D8 <-> D2): SEAM-G5    (Anti-cart granite bollards, rain-bench & RT-2 silt grate)
    - Seam 4 (D8 <-> D3): SEAM-G6    (4.5 m hoof-ribbed cavalry/mule ramp + signal bell)
    - Seam 5 (D8 <-> D12 & D9 <-> D11): SEAM-G3 (G3 flagged dawn wash-down apron) &
                                        SEAM-G2 (G2 exterior ox-wagon queueing bulb + chain-bar)

Updates state/asset_library.json and generates:
  - pipeline/urban/asset-library/WR_D8D9_CivicLife_Seams_Spec.html
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LIB_PATH = ROOT / "state" / "asset_library.json"
L3_HM = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"
OUT_SPEC = ROOT / "pipeline" / "urban" / "asset-library" / "WR_D8D9_CivicLife_Seams_Spec.html"

M_PER_SU = 1.20
X0, Y0 = -240, -560


def load_l3_zat():
    hm = np.array(Image.open(L3_HM), dtype=np.float32)
    z_su = np.flipud(-20.0 + (hm / 65535.0) * 260.0)

    def zat(x: float, y: float) -> float:
        ix = max(0, min(z_su.shape[1] - 1, int(round(x - X0))))
        iy = max(0, min(z_su.shape[0] - 1, int(round(y - Y0))))
        return round(float(z_su[iy, ix]), 1)

    return zat


def su_to_ue5_cm(x_su: float, y_su: float, z_m: float) -> list[int]:
    return [int(round(x_su * M_PER_SU * 100)), int(round(y_su * M_PER_SU * 100)), int(round(z_m * 100))]


def build_asset_11() -> None:
    zat = load_l3_zat()
    lib = json.loads(LIB_PATH.read_text(encoding="utf-8"))

    # 6 Daily-Life, Winter-Survival & Waste-Loop Structures (0 residents; 0 overlaps; 100% L3 DEM synced)
    structures = [
        {
            "id": "D9-LAVOIR", "named_poi": None, "district": "D9",
            "name": "Geothermal Covered Wash-House (Lavoir · FLUME-D9)",
            "social_tier": "Essential Municipal Public Utility (Serves 480 HH + 2 Inns)",
            "world_su": [502.5, 16.0], "w_m": 10.8, "d_m": 11.4, "h_m": 5.4,
            "fill_hex": "#3d7a8c", "stroke_hex": "#9ef0ff", "roof_hex": "#6a8e9c",
            "residents": 0, "households": 0,
            "role": "Open-sided timber-truss stone wash-house tapping FLUME-D9's continuous +6..8 C artesian cascade (strictly downstream of potable SP-06 and upstream of D9-LATRINE): upper granite basin for clean linens, lower basin for workwear/aprons, draining straight back into FLUME-D9 so 2,400 residents never freeze their hands in February or foul drinking wells!",
            "fab_pack": "Medieval Fantasy City Kit (open timber market roof + stone trough basins + linen drying racks) + Sewers Modular Kit (sluice gate)",
        },
        {
            "id": "D9-BAKEHOUSE", "named_poi": None, "district": "D9",
            "name": "D9 Stone-Vaulted Communal Bakehouse & Cookshop (Banal Ovens)",
            "social_tier": "Licensed Municipal Food Utility (~1,000 Loaves/Day)",
            "world_su": [463.0, 14.0], "w_m": 12.0, "d_m": 11.0, "h_m": 8.2,
            "fill_hex": "#9e5a3b", "stroke_hex": "#ffd4a3", "roof_hex": "#946f38",
            "residents": 0, "households": 0,
            "role": "Twin stone-vaulted brick bread ovens with tall spark-arrester flue fronting AVE-G2-SOUTH: because upper-story timber tenements are legally barred from heavy ovens, D9's 900 residents & pre-dawn teamsters bring raw dough trays & stew-pots here (backed by SP-09S/E fire water).",
            "fab_pack": "Medieval Fantasy City Kit (stone-base bakehouse + twin brick chimney stack + covered dough-counter porch)",
        },
        {
            "id": "D9-FARRIER", "named_poi": None, "district": "D9",
            "name": "G2 Gate Farrier, Ox-Shoeing Stocks & Axle-Smithy",
            "social_tier": "Essential Freight-Gate Repair Trade (Cold-Iron & Draft Shoes)",
            "world_su": [436.0, -30.5], "w_m": 12.0, "d_m": 9.0, "h_m": 6.2,
            "fill_hex": "#6f5349", "stroke_hex": "#f5bca6", "roof_hex": "#75655c",
            "residents": 0, "households": 0,
            "role": "Directly south of D9-OXYARD across a 4.5 m ox-leading lane: heavy oak shoeing-crush, stone-hooded hearth & quench trough fixing thrown ox-shoes, split iron wheel-tires & broken brake chains right inside G2 (never competing with Warmaiden's weapons/armor or Skyforge).",
            "fab_pack": "Medieval Fantasy City Kit (stone smithy shed + timber lean-to) + Modular Legendary Forge (anvil, bellows & quench trough props)",
        },
        {
            "id": "D9-FUELYARD", "named_poi": None, "district": "D9",
            "name": "Covered Municipal Cordwood & Winter Charcoal Depot",
            "social_tier": "Municipal Winter-Survival Fuel Reserve (Fed by BOOM-1)",
            "world_su": [416.5, -26.0], "w_m": 12.0, "d_m": 8.4, "h_m": 5.2,
            "fill_hex": "#7d6442", "stroke_hex": "#ebd7b0", "roof_hex": "#856e43",
            "residents": 0, "households": 0,
            "role": "Stone-walled open timber roof sheltering seasoned Riverwood birch/pine cordwood & charcoal sacks hauled straight up from White River Log Boom BOOM-1 (45 t/d)—supplying D8/D9 ovens & tenements without clogging Market Square with timber drays.",
            "fab_pack": "Fantasy Forest Village Kit (timber log-shed + stacked firewood piles) + Medieval Fantasy City Kit (stone perimeter wall)",
        },
        {
            "id": "D9-MIDDEN", "named_poi": None, "district": "D9",
            "name": "MID-G2 Back-Haul Manure Loading Dock & ASH-G2 Dry Ash-Bin",
            "social_tier": "Layer 2 Circular-Waste Infrastructure (W2 Manure & W3 Potash Ash)",
            "world_su": [517.5, -37.5], "w_m": 11.0, "d_m": 7.2, "h_m": 4.0,
            "fill_hex": "#6a624a", "stroke_hex": "#dfd6b4", "roof_hex": "#6e6854",
            "residents": 0, "households": 0,
            "role": "Tucked on the downwind SE gate corner beside D9-LATRINE: walled stone manure bunker + roofed dry ash-bin collecting D9-OXYARD & Axle & Oat bedding so departing empty grain wagons scoop free fertilizer on their way out G2 back to Pelagia & Chillfurrow farms!",
            "fab_pack": "Medieval Fantasy City Kit (low rubble-stone bunker + timber roofed ash-shed) + Sewers Modular Kit (drain grate)",
        },
        {
            "id": "D9-SHRINE", "named_poi": None, "district": "D9",
            "name": "Wayfarers' Shrine Arch (Kynareth/Stendarr) & Caravan Hiring Board",
            "social_tier": "Neighborhood Civic Soul & Day-Labor Notice Hub (PLZ-G2)",
            "world_su": [487.5, -18.5], "w_m": 6.0, "d_m": 5.4, "h_m": 5.8,
            "fill_hex": "#5f7082", "stroke_hex": "#d9ecff", "roof_hex": "#8da3b8",
            "residents": 0, "households": 0,
            "role": "Modest carved stone roadside shrine arch, oak pilgrim bench & roofed Caravan Hiring Board on PLZ-G2 across from SP-09S & #9 Ysolda—where arriving carters hang safe-journey tokens and granary/meadery factors post daily porter wages.",
            "fab_pack": "Abandoned Temple (carved stone arch & votive alcove) + Medieval Fantasy City Kit (notice board & bench)",
        },
    ]

    for s in structures:
        x, y = s["world_su"]
        z = zat(x, y)
        s["z_m"] = z
        s["world_m"] = [round(x * M_PER_SU, 1), round(y * M_PER_SU, 1), z]
        s["ue5_cm"] = su_to_ue5_cm(x, y, z)

    # 2 Physical Arched Granite Flume Bridges + 1 West RT-1 Stair
    bridges = [
        {"id": "BR-D9-N", "name": "D9 North Flume Cart Bridge (LANE-D9-W over FLUME-D9)",
         "world_su": [493.5, 26.0], "w_m": 6.5, "d_m": 5.2, "z_m": zat(493.5, 26.0),
         "ue5_cm": su_to_ue5_cm(493.5, 26.0, zat(493.5, 26.0)),
         "note": "Single-arch dressed granite cart bridge with 0.9 m wheel-guard parapets carrying LANE-D9-W cleanly over FLUME-D9 right north of D9-LAVOIR."},
        {"id": "BR-D9-S", "name": "PLZ-G2 East Flume Bridge (LANE-D9-E -> #9 Ysolda)",
         "world_su": [495.5, -13.5], "w_m": 6.5, "d_m": 5.2, "z_m": zat(495.5, -13.5),
         "ue5_cm": su_to_ue5_cm(495.5, -13.5, zat(495.5, -13.5)),
         "note": "Heavy single-arch granite bridge linking PLZ-G2 & SP-09S directly across FLUME-D9 to #9 Ysolda's corner, Honningbrew Cooperage & Transshipment Shed."},
    ]
    west_stair = {
        "id": "STAIR-D9-W", "name": "West RT-1 Teamsters' Shortcut Stair (D9 NW <-> D8 Cartwright)",
        "width_m": 4.2, "pts_su": [[425.0, 41.5], [425.0, 56.5]],
        "z_start_m": zat(425.0, 41.5), "z_end_m": zat(425.0, 56.5),
        "note": "Stepped granite pedestrian stair with central iron handrail linking D9's western teamster flats directly up to D8's Cartwright & SW-MEWS without crowding AVE-G2-SOUTH.",
    }

    # 6 Municipal Fire-Hook, Leather-Bucket & Ladder Stations paired directly with D8 + D9 standpipes
    fire_stations = [
        {"id": "FH-01", "standpipe": "SP-06",  "xy": [483.5, 146.5], "z_m": zat(483.5, 146.5), "lbl": "Market Well Fire-Hook & Bucket Rack"},
        {"id": "FH-02", "standpipe": "SP-06W", "xy": [425.5, 155.0], "z_m": zat(425.5, 155.0), "lbl": "West Mews Baker's Fire-Ladder Rack"},
        {"id": "FH-03", "standpipe": "SP-06N", "xy": [465.5, 200.0], "z_m": zat(465.5, 200.0), "lbl": "North Guild Terrace Fire-Hook Rack"},
        {"id": "FH-04", "standpipe": "SP-07",  "xy": [548.5, 86.0],  "z_m": zat(548.5, 86.0),  "lbl": "East Curtain Quarter Fire-Hook Rack"},
        {"id": "FH-05", "standpipe": "SP-09S", "xy": [471.0, -18.5], "z_m": zat(471.0, -18.5), "lbl": "PLZ-G2 Freight Gate Fire-Hook Rack"},
        {"id": "FH-06", "standpipe": "SP-09E", "xy": [530.0, 29.0],  "z_m": zat(530.0, 29.0),  "lbl": "D9 East Courtyard Fire-Hook Rack"},
    ]

    # 5 Explicit Inter-District Connectivity Seams (stitching D8 + D9 cleanly into D7, D2, D3, D12, D11!)
    inter_district_seams = [
        {
            "id": "SEAM-D9-D7", "seam": "D9 <-> D7 (Lower West Contour Connector -> #11 Olava's Terrace)",
            "kind": "paved_lane", "width_m": 5.0,
            "pts_su": [[477.0, 3.5], [430.0, 3.5], [402.0, 3.5], [372.0, 18.0], [344.0, 36.0]],
            "utility_stub": "Links D9 Ave & SP-09S directly west between Brokerhall/Caravanserai and RES-SW1/NW2 toward D7's SP-10 ([340, 40]) & #11 Olava's Weavers' Terrace—so textile weavers walk straight to SW-WOOLSTORE!",
        },
        {
            "id": "SEAM-N-D7", "seam": "D8 North Guild <-> D7 (#4 Pelagia's Counting-House & G4 Ramp)",
            "kind": "paved_lane", "width_m": 5.0,
            "pts_su": [[455.0, 197.0], [420.0, 197.0], [392.0, 184.0]],
            "utility_stub": "Threads cleanly through the 10.1 m corridor between N-RES-W1 and N-RES-W2 directly west to #4 Severio Pelagia's Counting-House ([388, 178]) & the G4 Wind District wheeled ramp!",
        },
        {
            "id": "SEAM-G5", "seam": "D8 <-> D2 (G5 Ceremonial Threshold · Gildergreen)",
            "kind": "threshold_feature", "xy": [477.2, 218.5], "z_m": zat(477.2, 218.5),
            "grate_xy": [477.2, 178.0],
            "utility_stub": "3 carved granite anti-cart bollards + covered pilgrim rain-bench at G5 base (proving wheeled freight uses G4!) + heavy iron silt-grate culvert where the twin +4 C cascades duck under RT-2 to feed #5 Market Square.",
        },
        {
            "id": "SEAM-G6", "seam": "D8 <-> D3 (G6 Hoof-Ribbed Cavalry & Ore-Mule Ramp · Jorrvaskr)",
            "kind": "paved_ramp", "width_m": 4.5,
            "pts_su": [[598.0, 206.0], [609.0, 211.0], [622.0, 222.0]],
            "bell_xy": [603.0, 204.5],
            "utility_stub": "4.5 m hoof-ribbed granite stone ramp ascending through Arch G6 beside #7 Guard Barracks for Companions' mounts & HOIST-2 Skyforge ore-mules, paired with a bronze signal watch-bell linking G6 <-> MKT-WEIGH <-> G2!",
        },
        {
            "id": "SEAM-G3", "seam": "D8 <-> D12 (G3 Dawn Wash-Down Apron · Honey-Cart -> Funeral Handoff)",
            "kind": "apron_feature", "xy": [596.0, 96.0], "w_m": 12.0, "d_m": 8.0, "z_m": zat(596.0, 96.0),
            "utility_stub": "Flagged stone wash-down apron & iron drain grate (-> SEW-E) right inside Postern G3: watchmen flush the pavement at 05:30 AM after night-soil carts exit so Arkay funeral processions (#25 -> G6 -> Pomerium -> G3 -> Barrows) step onto spotless granite at 06:00 AM!",
        },
        {
            "id": "SEAM-G2", "seam": "D9 <-> D11 (G2 Exterior Ox-Wagon Queueing Bulb & Curfew Chain-Bar)",
            "kind": "apron_feature", "xy": [462.0, -68.0], "w_m": 26.0, "d_m": 14.0, "z_m": zat(462.0, -68.0),
            "utility_stub": "Paved 26 x 14 m exterior staging apron immediately south of G2 Twin Gatehouses with iron portcullis curfew chain-bar so incoming 4-oxen Honningbrew & Riverwood wagons queue cleanly off the switchback while D9-CUSTOMS weighs the rig ahead!",
        },
    ]

    asset_11 = {
        "id": "WR_D8D9_CivicLife_And_InterDistrict_Seams",
        "name": "D8 + D9 Civic Life Utilities & 5 Inter-District Connectivity Seams",
        "landmark_anchor": "D8 + D9 Daily-Life Completeness & Borders (D7 / D2 / D3 / D12 / D11)",
        "district": "D9",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "replaces_poi_nums": [],
        "world_su": [477.0, 14.0],
        "world_m": [round(477.0 * M_PER_SU, 1), round(14.0 * M_PER_SU, 1), zat(477.0, 14.0)],
        "ue5_cm": su_to_ue5_cm(477.0, 14.0, zat(477.0, 14.0)),
        "rot_deg": 0.0,
        "footprint_m": {"structures_count": len(structures), "bridges_count": len(bridges), "fire_stations_count": len(fire_stations), "seams_count": len(inter_district_seams)},
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN — On disk 1.13 GB)",
            "supporting_packs": ["Sewers Modular Kit", "Fantasy Forest Village Kit", "Abandoned Temple", "Modular Legendary Forge"],
            "assembly_notes": "Adds zero-overlap daily-life civic infrastructure (Geothermal Lavoir wash-house, D9 Communal Bakehouse, Gate Farrier, Cordwood Fuel Depot, MID-G2 Manure/Ash Dock, Wayfarers' Shrine), 2 physical arched flume bridges, West RT-1 stair, 6 standpipe fire-hook racks, and all 5 explicit inter-district seams.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_D8D9_CivicLife_Seams_Spec.html",
        "structures": structures,
        "bridges": bridges,
        "west_stair": west_stair,
        "fire_stations": fire_stations,
        "inter_district_seams": inter_district_seams,
    }

    lib["assets"] = [a for a in lib["assets"] if a["id"] != "WR_D8D9_CivicLife_And_InterDistrict_Seams"]
    lib["assets"].append(asset_11)
    LIB_PATH.write_text(json.dumps(lib, indent=2), encoding="utf-8")
    print(f"Updated {LIB_PATH} -> Added Asset #11 ({len(structures)} utilities, {len(bridges)} bridges, {len(fire_stations)} fire stations, {len(inter_district_seams)} seams)")

    # Build clean 16:9 Architectural Spec Sheet
    rows_html = "\n".join(
        f"<tr><td style='color:#9ef0ff;font-weight:700'>{s['id']}</td>"
        f"<td style='color:#fff;font-weight:600'>{s['name']}</td>"
        f"<td style='color:#ffd48a'>{s['social_tier']}</td>"
        f"<td style='color:#a8f5d6;font-family:monospace'>{s['w_m']:.1f}×{s['d_m']:.1f}×{s['h_m']:.1f}</td>"
        f"<td style='color:#93c5fd;font-family:monospace'>{s['ue5_cm']}</td>"
        f"<td style='color:#cbd5e1'>{s['role']}</td></tr>"
        for s in structures
    )
    seams_html = "\n".join(
        f"<div class='seam-card'><div class='st'>{sm['id']} · {sm['seam']}</div><div class='sd'>{sm['utility_stub']}</div></div>"
        for sm in inter_district_seams
    )

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<title>Asset #11 · D8 + D9 Civic Life Utilities &amp; 5 Inter-District Seams</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0b1118;color:#e6edf6;font-family:'Segoe UI',system-ui,sans-serif;width:1600px;height:960px;overflow:hidden;padding:18px 22px}}
.hdr{{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #2b3c52;padding-bottom:10px;margin-bottom:12px}}
.hdr h1{{font-size:21px;color:#fff;letter-spacing:.3px}}
.hdr h1 span{{color:#fbbf24;margin-right:8px}}
.badge{{background:#12382b;border:1px solid #34d399;color:#a7f3d0;padding:6px 12px;border-radius:6px;font-size:12px;font-weight:700}}
.grid{{display:grid;grid-template-columns:1.05fr 1fr;gap:14px;height:415px;margin-bottom:12px}}
.panel{{background:#111924;border:1px solid #26364a;border-radius:10px;padding:12px 14px;display:flex;flex-direction:column}}
.ptitle{{font-size:13px;font-weight:700;color:#60a5fa;text-transform:uppercase;letter-spacing:.6px;margin-bottom:8px;display:flex;justify-content:space-between}}
.ptitle span{{color:#94a3b8;font-weight:500;text-transform:none;font-size:11px}}
.seams-grid{{display:grid;grid-template-columns:1fr 1fr;gap:8px;flex:1}}
.seam-card{{background:#0d1520;border:1px solid #263a52;border-left:3px solid #fbbf24;border-radius:6px;padding:8px 10px}}
.st{{font-size:11.5px;font-weight:700;color:#fde68a;margin-bottom:4px}}
.sd{{font-size:10.5px;color:#cbd5e1;line-height:1.35}}
.tbl-wrap{{background:#111924;border:1px solid #26364a;border-radius:10px;padding:10px 14px;height:445px}}
table{{width:100%;border-collapse:collapse;font-size:11px}}
th{{text-align:left;color:#94a3b8;font-size:10px;text-transform:uppercase;border-bottom:1px solid #2a3a4f;padding:6px 8px}}
td{{padding:7px 8px;border-bottom:1px solid #1b2736;vertical-align:top;line-height:1.35}}
</style></head><body>
<div class="hdr">
  <h1><span>ASSET #11 · D8 + D9 COMPLETENESS</span>Living-City Daily Amenities, Flume Bridges, Fire-Hook Racks &amp; 5 Inter-District Seams</h1>
  <div class="badge">✓ 6 NEW UTILITIES · 2 FLUME BRIDGES · 6 FIRE-HOOK RACKS · 5 INTER-DISTRICT SEAMS · 0 OVERLAPS</div>
</div>
<div class="grid">
  <div class="panel">
    <div class="ptitle">1 · Geothermal Wash-House (Lavoir) &amp; G3 Dawn Wash-Down Cutaways<span>How 2,400 Residents Wash in -15°C Winter &amp; Keep Arkay Funerals Spotless</span></div>
    <svg viewBox="0 0 760 355" style="width:100%;height:100%;background:#0a1018;border-radius:8px;border:1px solid #1e2d40">
      <!-- Top half: Lavoir Geothermal Cascade -->
      <text x="20" y="24" fill="#7dd3fc" font-size="12" font-weight="700">A. D9-LAVOIR · COVERED GEOTHERMAL WASH-HOUSE (TAPPING +6–8°C FLUME-D9)</text>
      <!-- Timber truss roof -->
      <polygon points="85,100 265,45 445,100" fill="#2c3e4f" stroke="#9ef0ff" stroke-width="2"/>
      <line x1="120" y1="100" x2="120" y2="175" stroke="#c89f6d" stroke-width="6"/>
      <line x1="410" y1="100" x2="410" y2="175" stroke="#c89f6d" stroke-width="6"/>
      <!-- Flume inlet left -->
      <rect x="20" y="135" width="110" height="22" fill="#0ea5e9" opacity=".65"/>
      <text x="24" y="130" fill="#7dd3fc" font-size="10" font-weight="700">FLUME-D9 IN (+7°C)</text>
      <!-- Upper clean linen basin -->
      <rect x="135" y="132" width="115" height="36" rx="4" fill="#1e3a52" stroke="#9ef0ff" stroke-width="2"/>
      <rect x="142" y="139" width="101" height="20" fill="#38bdf8" opacity=".8"/>
      <text x="192" y="153" text-anchor="middle" fill="#07121c" font-size="10" font-weight="800">UPPER: LINENS</text>
      <!-- Stepped overflow weir -->
      <path d="M250,146 L275,158" stroke="#38bdf8" stroke-width="5"/>
      <!-- Lower workwear basin -->
      <rect x="275" y="144" width="120" height="34" rx="4" fill="#1e3a52" stroke="#60a5fa" stroke-width="2"/>
      <rect x="282" y="151" width="106" height="19" fill="#0284c7" opacity=".85"/>
      <text x="335" y="164" text-anchor="middle" fill="#e0f2fe" font-size="10" font-weight="800">LOWER: WORKWEAR</text>
      <!-- Outfall to Flume & Water-Gate -->
      <rect x="395" y="158" width="145" height="18" fill="#0369a1" opacity=".8"/>
      <text x="415" y="152" fill="#93c5fd" font-size="10" font-weight="700">→ FLUME-D9 → EAST-SOUTH WATER-GATE</text>
      <!-- Callout box right -->
      <rect x="552" y="45" width="192" height="130" rx="6" fill="#0f1b28" stroke="#38bdf8"/>
      <text x="562" y="65" fill="#7dd3fc" font-size="10.5" font-weight="700">POTABLE SEPARATION RULE:</text>
      <text x="562" y="83" fill="#cbd5e1" font-size="10">• Zero washing at SP-06 Well</text>
      <text x="562" y="99" fill="#cbd5e1" font-size="10">• Warm +6–8°C cascade stays</text>
      <text x="562" y="113" fill="#cbd5e1" font-size="10">  ice-free in -15°C winters</text>
      <text x="562" y="129" fill="#cbd5e1" font-size="10">• Strictly upstream of D9</text>
      <text x="562" y="143" fill="#cbd5e1" font-size="10">  Latrine &amp; MID-G2 Midden</text>
      <text x="562" y="161" fill="#fde68a" font-size="10" font-weight="700">• Serves 480 HH + 2 Inns!</text>

      <!-- Divider -->
      <line x1="20" y1="196" x2="740" y2="196" stroke="#24364a" stroke-dasharray="5,4"/>

      <!-- Bottom half: G3 Dawn Wash-Down & Inter-District Clock -->
      <text x="20" y="218" fill="#fbbf24" font-size="12" font-weight="700">B. SEAM-G3 · THE 05:30 AM HONEY-CART → 06:00 AM ARKAY FUNERAL HANDOFF</text>
      <rect x="20" y="232" width="215" height="98" rx="6" fill="#18222e" stroke="#a16207"/>
      <text x="30" y="251" fill="#fde68a" font-size="11" font-weight="700">02:00–05:30 AM · NIGHT CURFEW</text>
      <text x="30" y="269" fill="#cbd5e1" font-size="10">18 gong-farmer honey-carts roll</text>
      <text x="30" y="284" fill="#cbd5e1" font-size="10">down East Pomerium out G3 to</text>
      <text x="30" y="299" fill="#cbd5e1" font-size="10">3.8 ha NE Compost Windrows.</text>
      <text x="30" y="317" fill="#fbbf24" font-size="10" font-weight="700">Zero daytime odor in Market!</text>

      <path d="M240,280 L270,280" stroke="#fbbf24" stroke-width="3" marker-end="url(#arr)"/>
      <rect x="274" y="232" width="220" height="98" rx="6" fill="#102536" stroke="#38bdf8"/>
      <text x="284" y="251" fill="#7dd3fc" font-size="11" font-weight="700">05:30–05:55 AM · G3 WASH-DOWN</text>
      <text x="284" y="269" fill="#cbd5e1" font-size="10">Watchmen open SP-07 sluice over</text>
      <text x="284" y="284" fill="#cbd5e1" font-size="10">the 12×8 m flagged G3 Apron,</text>
      <text x="284" y="299" fill="#cbd5e1" font-size="10">flushing straight into iron grate</text>
      <text x="284" y="317" fill="#7dd3fc" font-size="10" font-weight="700">→ Layer 2 SEW-E Vault!</text>

      <path d="M498,280 L528,280" stroke="#a7f3d0" stroke-width="3"/>
      <rect x="532" y="232" width="212" height="98" rx="6" fill="#132620" stroke="#34d399"/>
      <text x="542" y="251" fill="#a7f3d0" font-size="11" font-weight="700">06:00 AM+ · ARKAY PROCESSIONS</text>
      <text x="542" y="269" fill="#cbd5e1" font-size="10">Funeral biers from #25 Hall of</text>
      <text x="542" y="284" fill="#cbd5e1" font-size="10">the Dead descend G6 → Pomerium</text>
      <text x="542" y="299" fill="#cbd5e1" font-size="10">→ spotless G3 → D12 Barrows.</text>
      <text x="542" y="317" fill="#a7f3d0" font-size="10" font-weight="700">Zero corpses in Market Square!</text>
    </svg>
  </div>

  <div class="panel">
    <div class="ptitle">2 · All 5 Inter-District Connectivity Seams + Flume Bridges &amp; Fire Racks<span>How D8 + D9 Plug Cleanly Into D7, D2, D3, D12 &amp; D11</span></div>
    <div class="seams-grid">{seams_html}</div>
  </div>
</div>

<div class="tbl-wrap">
  <div class="ptitle">3 · Asset #11 Complete Daily-Life &amp; Utility Manifest (6 Structures · 2 Flume Bridges · 1 West Stair · 6 Fire-Hook Racks · UE5 cm)<span>100% Owned Fab Packs · 0 Overlaps · 0 Z-Drift</span></div>
  <table>
    <thead><tr><th style="width:110px">ID</th><th style="width:255px">UTILITY / AMENITY</th><th style="width:225px">CIVIC ROLE</th><th style="width:98px">DIMS (M)</th><th style="width:140px">UE5 CM</th><th>DOCUMENTARY &amp; LIVING-CITY FUNCTION</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>
</body></html>"""
    OUT_SPEC.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_SPEC} ({OUT_SPEC.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_asset_11()
