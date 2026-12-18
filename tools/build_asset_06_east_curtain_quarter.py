"""Generate Asset #06 (WR_MKT_06_EastCurtainQuarter_GuardBarracks) Registry Entry & 2D Spec Sheet.

Fab-First Workflow: 100% kitbashed from user's owned 'Medieval Fantasy City Kit' (on disk 1.13 GB)
+ 'Sewers Modular Kit' + 'Fantasy Forest Village Kit' (timber livery/ash-house accents, LAYA DESIGN).
Fills Block 2 of 4 in District D8 — the East Curtain Quarter between MEWS-E and the East Curtain Wall
(G3 East Postern up to #7 East Guard Barracks & G6):
  - EC-BARRACKS & EC-WATCHYARD (#7 POI placed!): Guardhouse, armory, 32-guard bunkhouse & muster yard at G6 (+84.5 m)
  - EC-LIVERY    : Overflow Caravan Livery Stable & Pack-Mule Yard off MEWS-E (supports #6 Bannered Mare)
  - EC-RES-N1/N2 : North-East Curtain & Cooper's Alley 3-story workers' courtyard tenements (34 HH · ~170 res)
  - EC-FURRIER   : Clean dry furrier/winter-cloak workshop + upstairs flats (10 HH · ~50 res)
  - EC-ALEHOUSE  : "The Rusty Tankard" working-class porters' alehouse & lodging loft (10 HH · ~50 res)
  - EC-RES-C1    : East Pomerium 3-story courtyard flats (24 HH · ~120 res)
  - EC-RES-S1/S2 : SP-07 Standpipe SE Plaza & Mews-South Porters' Rows (26 HH · ~130 res)
  - EC-ASH       : ASH-1 Covered Municipal Dry Ash-House & Potash Vault right inside G3 East Postern
  - Infrastructure: Unobstructed 6.0 m East Pomerium Military & G3 Arkay Funeral Lane, SP-07 Plaza (1.90 bar),
    stone fire party-walls & Layer 2 SEW-MKT-EC lateral drain.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"

CX_SU, CY_SU = 576.0, 140.0
M_PER_SU = 1.20
Z_EAST_M = 80.6
Z_BARRACKS_M = 84.5


def build_east_curtain_asset() -> dict:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))

    buildings = [
        {
            "id": "EC-BARRACKS", "side": "ne_military", "kind": "barracks", "named_poi": 7,
            "name": "#7 East Guard Barracks, Armory & Lockup (at Arch G6)",
            "social_tier": "Civic Military Garrison (32-Guard Market & East Wall Watch)",
            "households": 0, "residents": 0,
            "world_su": [594.0, 200.5], "w_m": 22.0, "d_m": 12.0, "h_m": 10.6, "z_m": Z_BARRACKS_M,
            "fill_hex": "#5f6c78", "stroke_hex": "#9ef4ff", "roof_hex": "#7f8f9c",
            "role": "Ground-floor dressed-stone guardroom, market-thief lockup cells & spear/bow armory beneath a 32-man bunkhouse guarding Arch G6, East Curtain Wall, and Market Square. Directly fronts the +84.5 m Muster Courtyard & RT-3 Fire-Walk!",
            "fab_pack": "Medieval Fantasy City Kit (stone-clad barracks hall + timber upper barracks + weapon racks)",
        },
        {
            "id": "EC-LIVERY", "side": "ne_trade", "kind": "livery", "named_poi": None,
            "name": "East Market Overflow Livery Stable & Pack-Mule Yard",
            "social_tier": "Working Caravan Support Depot (Off MEWS-E)",
            "households": 0, "residents": 0,
            "world_su": [568.5, 154.0], "w_m": 16.0, "d_m": 15.0, "h_m": 6.8, "z_m": Z_EAST_M,
            "fill_hex": "#735a3d", "stroke_hex": "#e8cfa0", "roof_hex": "#8c723e",
            "role": "Handles overflow caravan mounts & pack-mules beyond #6 Bannered Mare's 6-stall inn yard. Opens strictly onto MEWS-E so manure & draft animals stay off Market cobbles; manure swept daily to Layer 2 MID-1!",
            "fab_pack": "Medieval Fantasy City Kit + Fantasy Forest Village Kit (timber stalls, hayloft & hitching yard)",
        },
        {
            "id": "EC-RES-N1", "side": "ne_res", "kind": "courtyard_tenement", "named_poi": None,
            "name": "East Curtain Watch-Lane Tenements (5 × 3-Story Flats)",
            "social_tier": "Hostlers, Inn Staff, Watch Families & Porters (22 Households · ~110 Res)",
            "households": 22, "residents": 110,
            "world_su": [590.5, 162.0], "w_m": 14.5, "d_m": 30.0, "h_m": 10.6, "z_m": Z_EAST_M,
            "fill_hex": "#785e47", "stroke_hex": "#e8d6b6", "roof_hex": "#9c823e",
            "role": "Backs cleanly onto the 6.0 m East Pomerium military lane (keeping East Curtain 100% clear for defenders!), divided by 2 stone fire party-walls with shared inner laundry/cesspit courtyard.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story timber-over-stone tenements + stone fire party-walls)",
        },
        {
            "id": "EC-RES-N2", "side": "ne_res", "kind": "townhouse_row", "named_poi": None,
            "name": "Cooper's Alley North Burgage Block (3 × 3-Story Flats)",
            "social_tier": "Cooperage Journeymen & Market Stallhands (12 Households · ~60 Res)",
            "households": 12, "residents": 60,
            "world_su": [568.5, 169.5], "w_m": 16.0, "d_m": 12.0, "h_m": 10.4, "z_m": Z_EAST_M,
            "fill_hex": "#80644a", "stroke_hex": "#ecdab8", "roof_hex": "#a38840",
            "role": "Anchors the north end of MEWS-E right beside the East Cheek-Stair (STAIR-N2) up to the +84.5 m Guild Terrace & #7 Barracks.",
            "fab_pack": "Medieval Fantasy City Kit (3 joined 3-story burgage flats + timber eaves)",
        },
        {
            "id": "EC-FURRIER", "side": "ce_trade", "kind": "workshop_flats", "named_poi": None,
            "name": "Furrier, Pelt-Stretcher & Winter-Cloak Loft (+ 10 Flats)",
            "social_tier": "Clean Dry Fur/Leather Craft + Workers' Flats (10 Households · ~50 Res)",
            "households": 10, "residents": 50,
            "world_su": [565.5, 128.5], "w_m": 15.0, "d_m": 14.0, "h_m": 10.2, "z_m": Z_EAST_M,
            "fill_hex": "#7a5c52", "stroke_hex": "#e8d0c4", "roof_hex": "#9c8042",
            "role": "Finishes cured wolf/elk pelts into lined Nordic winter cloaks (wet odorous tanning stays strictly outside walls at Layer 2 SHAM-1!); two upper floors house seamstresses & craft families.",
            "fab_pack": "Medieval Fantasy City Kit (2.5-story craft hall + hanging pelt rack props)",
        },
        {
            "id": "EC-ALEHOUSE", "side": "ce_trade", "kind": "alehouse", "named_poi": None,
            "name": "The Rusty Tankard (Porters' Alehouse, Cookshop & Lodging)",
            "social_tier": "Working-Class Neighborhood Taproom (10 Lodging Households · ~50 Res)",
            "households": 10, "residents": 50,
            "world_su": [565.5, 113.0], "w_m": 15.0, "d_m": 14.0, "h_m": 9.8, "z_m": Z_EAST_M,
            "fill_hex": "#8c5742", "stroke_hex": "#ffd4ad", "roof_hex": "#a8823c",
            "role": "Modest blue-collar neighborhood alehouse & hot-pie cookshop (contrast to #6 Bannered Mare's traveler coaching inn!) serving cheap stew & small-beer to stallkeepers, porters & night-watchmen, w/ upstairs lodgings.",
            "fab_pack": "Medieval Fantasy City Kit (compact timber tavern + side alley bench & keg stack)",
        },
        {
            "id": "EC-RES-C1", "side": "ce_res", "kind": "courtyard_tenement", "named_poi": None,
            "name": "East Pomerium Workers' Courtyard Flats (6 × 3-Story Flats)",
            "social_tier": "Stallkeepers, Bakers' Hands & Laundry Families (24 Households · ~120 Res)",
            "households": 24, "residents": 120,
            "world_su": [584.0, 120.5], "w_m": 13.0, "d_m": 33.0, "h_m": 10.6, "z_m": Z_EAST_M,
            "fill_hex": "#755c47", "stroke_hex": "#e8d6b6", "roof_hex": "#99803c",
            "role": "Encloses an internal 7.5 m cobbled courtyard with EC-FURRIER & EC-ALEHOUSE (shared clotheslines, ash bin & stone cesspit) while preserving the clear 6.0 m Pomerium military lane along East Curtain.",
            "fab_pack": "Medieval Fantasy City Kit (6 modular 3-story courtyard flats + 2 stone fire party-walls)",
        },
        {
            "id": "EC-RES-S1", "side": "se_res", "kind": "townhouse_row", "named_poi": None,
            "name": "SP-07 Standpipe South-East Courtyard Row (5 × 3-Story Flats)",
            "social_tier": "South-Market Porters & Teamster Families (16 Households · ~80 Res)",
            "households": 16, "residents": 80,
            "world_su": [561.5, 92.5], "w_m": 26.0, "d_m": 12.5, "h_m": 10.4, "z_m": Z_EAST_M,
            "fill_hex": "#826549", "stroke_hex": "#ecdab8", "roof_hex": "#a38840",
            "role": "Faces the sunny SP-07 Neighborhood Standpipe Plaza (1.90 bar) just north of realigned RT-1, giving SE residents a <40 m walk for water and quick access to G3 & YD-MKT.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story burgage townhouses + front stone steps)",
        },
        {
            "id": "EC-RES-S2", "side": "se_res", "kind": "townhouse_row", "named_poi": None,
            "name": "Mews-South Porters' Burgage Row (3 × 3-Story Flats)",
            "social_tier": "Carters, Sweepers & Market Helpers (10 Households · ~50 Res)",
            "households": 10, "residents": 50,
            "world_su": [526.0, 91.5], "w_m": 18.0, "d_m": 12.0, "h_m": 10.2, "z_m": Z_EAST_M,
            "fill_hex": "#7a6048", "stroke_hex": "#e8d6b6", "roof_hex": "#9c823e",
            "role": "Cleanly bridges the gap between YD-MKT Service Yard (west), Arcadia's herb garden (north) and SP-07 Standpipe Plaza (east) above realigned RT-1.",
            "fab_pack": "Medieval Fantasy City Kit (3 joined 3-story timber townhouses + stone plinths)",
        },
        {
            "id": "EC-ASH", "side": "se_utility", "kind": "utility", "named_poi": None,
            "name": "ASH-1 · Covered Municipal Dry Ash-House & Potash Vault",
            "social_tier": "Layer 2 Circular-Waste Municipal Utility (W3 · 4.2 t/d Wood Ash)",
            "households": 0, "residents": 0,
            "world_su": [578.0, 91.5], "w_m": 8.5, "d_m": 7.5, "h_m": 4.5, "z_m": Z_EAST_M,
            "fill_hex": "#5c6366", "stroke_hex": "#d4dee3", "roof_hex": "#727b80",
            "role": "Fire-proof stone-roofed vault right inside G3 East Postern: morning sweepers store dry hearth ash strictly out of the rain for potash soap-boilers, wool fullers & winter cobble grit!",
            "fab_pack": "Sewers Modular Kit (stone vault shell & iron loading shutter) + Medieval Fantasy City Kit",
        },
    ]

    for b in buildings:
        b["world_m"] = [round(b["world_su"][0] * M_PER_SU, 1), round(b["world_su"][1] * M_PER_SU, 1), b["z_m"]]
        b["ue5_cm"] = [round(b["world_su"][0] * M_PER_SU * 100), round(b["world_su"][1] * M_PER_SU * 100), round(b["z_m"] * 100)]

    total_hh = sum(b["households"] for b in buildings)
    total_res = sum(b["residents"] for b in buildings)

    infra = {
        "pomerium_east_su": [[588.0, 88.0], [599.0, 125.0], [608.0, 160.0], [614.0, 188.0], [608.0, 208.0]],
        "g3_cross_lane_su": [[514.0, 141.5], [553.0, 141.5], [603.0, 141.5]],
        "watch_yard_su": [[584.0, 184.5], [606.0, 184.5], [606.0, 193.5], [584.0, 193.5]],
        "sp07_plaza_su": [545.0, 85.0],
        "courtyards_su": [
            [[575.5, 148.5], [583.5, 148.5], [583.5, 174.0], [575.5, 174.0]],
            [[572.5, 107.0], [578.0, 107.0], [578.0, 134.0], [572.5, 134.0]],
        ],
        "fire_party_walls_su": [
            [[584.2, 157.0], [596.8, 157.0]],
            [[584.2, 167.0], [596.8, 167.0]],
            [[578.4, 115.0], [589.6, 115.0]],
            [[578.4, 126.0], [589.6, 126.0]],
            [[561.5, 87.0], [561.5, 98.0]],
        ],
    }

    asset_spec = {
        "id": "WR_MKT_06_EastCurtainQuarter_GuardBarracks",
        "name": "East Curtain Quarter, G3 Pomerium & #7 Guard Barracks (10 Blocks · 104 Households · ~520 Res)",
        "landmark_anchor": "D8 East Wedge (MEWS-E → East Curtain Wall · Places #7 East Guard Barracks @ G6!)",
        "district": "D8",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "replaces_poi_nums": [7],
        "world_su": [CX_SU, CY_SU],
        "world_m": [round(CX_SU * M_PER_SU, 1), round(CY_SU * M_PER_SU, 1), Z_EAST_M],
        "ue5_cm": [round(CX_SU * M_PER_SU * 100), round(CY_SU * M_PER_SU * 100), round(Z_EAST_M * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "east_curtain_quarter",
            "building_count": len(buildings),
            "households_added": total_hh,
            "residents_added": total_res,
            "pomerium_width_m": 6.0,
            "layer2_upgrades": ["SP-07 upgraded to +80.6 m (1.90 bar)", "SEW-MKT-EC lateral drain"],
            "layer3_upgrades": ["PAD-MKT-EAST-QTR (+80.6 m continuous bench)", "PAD-MKT-NORTH extended to #7 @ G6 (+84.5 m)"],
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Sewers Modular Kit + Fantasy Forest Village Kit (LAYA DESIGN)",
            "kitbash_notes": "Kitbash #7 East Guard Barracks, 3-story workers' courtyard flats, Rusty Tankard alehouse & Furrier loft from Medieval Fantasy City Kit; add timber overflow livery stalls from Fantasy Forest Village Kit & stone ASH-1 Dry Ash-House vault from Sewers Modular Kit.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_MKT_06_EastCurtainQuarter_Spec.html",
        "buildings": buildings,
        "infra": infra,
    }

    lib["updated"] = "2026-12-16"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] != asset_spec["id"]] + [asset_spec]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    out_html = LIB_DIR / "WR_MKT_06_EastCurtainQuarter_Spec.html"
    out_html.write_text(SPEC_HTML.replace("__SPEC_JSON__", json.dumps(asset_spec, separators=(",", ":"))), encoding="utf-8")
    print(f"Updated {LIB_JSON} with {asset_spec['id']} ({len(buildings)} blocks, {total_hh} HH / {total_res} res)")
    print(f"Wrote {out_html}")
    return asset_spec


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #06 Spec Sheet · WR_MKT_06_EastCurtainQuarter_GuardBarracks</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 50px 1.24fr 0.96fr; grid-template-columns: 1.2fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 15.0px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #16261d; border: 1px solid var(--green); color: #8ef0b4; padding: 4px 10px; border-radius: 5px; font-size: 10.2px; font-weight: 700; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 7px; display: flex; flex-direction: column; overflow: hidden; }
  .chdr { background: #11181e; border-bottom: 1px solid var(--border); padding: 5.5px 12px; display: flex; justify-content: space-between; align-items: center; }
  .chdr .t { font-size: 10.1px; font-weight: 800; color: var(--cyan); letter-spacing: 0.09em; text-transform: uppercase; }
  .chdr .s { font-size: 9.4px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .pad { padding: 8px 12px; flex-direction: column; align-items: stretch; justify-content: flex-start; overflow-y: auto; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 9.0px; }
  .tbl th { text-align: left; padding: 3.2px 5px; background: #18232c; color: var(--accent); font-size: 8.2px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 3.0px 5px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.22; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #06</span>
      <h1>WR_MKT_06_EastCurtainQuarter_GuardBarracks — #7 Guard Barracks, 6 m Pomerium, ASH-1 &amp; 104 Households (~520 Res)</h1>
    </div>
    <span class="badge">D8 BLOCK 2 OF 4 · ~1,020 / 1,500 RES HOUSED (68%)</span>
  </header>

  <section class="card">
    <div class="chdr">
      <span class="t">1 · East Curtain Quarter Floorplan (MEWS-E → East Curtain Wall · G3 to #7 / G6)</span>
      <span class="s">6.0 m Clear Pomerium · #7 Barracks (+84.5 m) · Overflow Livery · Workers' Courtyards · SP-07 &amp; ASH-1</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-260 -235 520 470"></svg>
    </div>
  </section>

  <section class="card">
    <div class="chdr">
      <span class="t">2 · W → E Curtain Defense &amp; Workers' Courtyard Section (MEWS-E → Courtyards → 6 m Pomerium → Curtain)</span>
      <span class="s">Why Nothing Ever Touches the Curtain Wall: 6.0 m Military Lane, Fire-Breaks &amp; SEW-MKT-EC Drain</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 650 400">
        <rect x="0" y="0" width="650" height="400" fill="#13191f"/>
        <text x="325" y="22" fill="#ffd875" font-size="10.2" font-weight="800" text-anchor="middle">W→E SECTION: MEWS-E → WORKERS' COURTYARD → 6.0 m POMERIUM → EAST CURTAIN WALL</text>

        <!-- Terrain + East Escarpment Drop -->
        <polygon points="14,330 14,226 530,226 636,294 636,330" fill="#2a3138" stroke="#8c8370" stroke-width="1.6"/>
        <!-- MEWS-E -->
        <rect x="26" y="218" width="44" height="8" fill="#9aa688" stroke="#1b1812"/>
        <text x="48" y="210" fill="#c9d49c" font-size="8.0" font-weight="800" text-anchor="middle">MEWS-E</text>
        <!-- Furrier / Rusty Tankard Alehouse (2.5-3 story) -->
        <rect x="82" y="138" width="96" height="88" fill="#8c5742" stroke="#ffd4ad" stroke-width="1.5"/>
        <polygon points="76,138 130,98 184,138" fill="#a8823c" stroke="#fff2cf" stroke-width="1.4"/>
        <text x="130" y="176" fill="#fff7e6" font-size="7.8" font-weight="800" text-anchor="middle">ALEHOUSE /</text>
        <text x="130" y="188" fill="#ffd4ad" font-size="7.4" font-weight="800" text-anchor="middle">FURRIER + FLATS</text>
        <!-- Internal 7.5 m Workers' Courtyard -->
        <rect x="184" y="218" width="84" height="8" fill="#cfc5b0" stroke="#1b1812"/>
        <text x="226" y="206" fill="#e8dec8" font-size="7.6" font-weight="800" text-anchor="middle">7.5 m COURTYARD</text>
        <text x="226" y="216" fill="#98a8b2" font-size="6.8" text-anchor="middle">(Laundry · Cesspit)</text>
        <!-- East Pomerium 3-Story Courtyard Flats -->
        <rect x="274" y="132" width="88" height="94" fill="#755c47" stroke="#e8d6b6" stroke-width="1.5"/>
        <polygon points="268,132 318,94 368,132" fill="#99803c" stroke="#fff2cf" stroke-width="1.4"/>
        <text x="318" y="174" fill="#fff7e6" font-size="7.8" font-weight="800" text-anchor="middle">3-STORY</text>
        <text x="318" y="186" fill="#e8d6b6" font-size="7.4" font-weight="800" text-anchor="middle">WORKERS' FLATS</text>
        <!-- 6.0 m CLEAR POMERIUM MILITARY & G3 FUNERAL LANE -->
        <rect x="368" y="218" width="86" height="8" fill="#dcd2be" stroke="#ffd875" stroke-width="1.2"/>
        <text x="411" y="198" fill="#ffd875" font-size="8.0" font-weight="800" text-anchor="middle">6.0 m POMERIUM</text>
        <text x="411" y="210" fill="#cfe0e8" font-size="7.0" text-anchor="middle">(Troops · Fire · G3)</text>
        <!-- 9.5 m East Curtain Wall + Battlements -->
        <rect x="462" y="116" width="54" height="110" fill="#bfb5a2" stroke="#181c20" stroke-width="1.6"/>
        <rect x="498" y="102" width="18" height="16" fill="#bfb5a2" stroke="#181c20"/>
        <text x="489" y="92" fill="#7ef4ff" font-size="8.0" font-weight="800" text-anchor="middle">9.5 m EAST CURTAIN</text>
        <text x="489" y="170" fill="#1a1d20" font-size="7.4" font-weight="800" text-anchor="middle">WALL-WALK</text>

        <!-- Layer 2 Underground SEW-MKT-EC -->
        <circle cx="226" cy="276" r="14" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="226" y="279" fill="#7ef4ff" font-size="6.4" font-weight="800" text-anchor="middle">SEW-EC</text>
        <polyline points="240,276 410,286" fill="none" stroke="#e06cc2" stroke-width="2.8" stroke-dasharray="5 3"/>
        <text x="332" y="270" fill="#f5a6e0" font-size="7.4" font-weight="800" text-anchor="middle">L2 SEW-MKT-EC (2.4%) → SEW-E</text>

        <rect x="18" y="344" width="614" height="44" rx="5" fill="#18242e" stroke="#2e485c"/>
        <text x="325" y="362" fill="#9df0be" font-size="9.0" font-weight="800" text-anchor="middle">D8 HOUSING PROGRESS: +104 HOUSEHOLDS (+520 RES) → ~1,020 / 1,500 RES HOUSED (68%)!</text>
        <text x="325" y="378" fill="#d8e6ed" font-size="8.2" text-anchor="middle">Places #7 East Guard Barracks @ G6, ASH-1 Dry Ash-House @ G3, Overflow Livery &amp; Rusty Tankard Alehouse.</text>
      </svg>
    </div>
  </section>

  <section class="card" style="grid-column: 1 / 3">
    <div class="chdr">
      <span class="t">3 · East Curtain Quarter Manifest (10 Military, Trade, Utility &amp; Residential Blocks · 104 Households · UE5 cm)</span>
      <span class="s">Saved in state/asset_library.json · 100% Owned Fab Packs (Medieval Fantasy City Kit + Fantasy Forest Village + Sewers Kit)</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th style="width:11%">ID</th><th style="width:23%">Building / Block</th><th style="width:20%">Scale &amp; Residents</th><th style="width:11%">Dims (m)</th><th style="width:13%">UE5 cm</th><th style="width:22%">Role &amp; Infrastructure Link</th></tr></thead>
        <tbody id="bBody"></tbody>
      </table>
    </div>
  </section>
</div>

<script>
const A = __SPEC_JSON__;
const svg = document.getElementById('planSvg');
const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs = {}, p = svg) { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); p.appendChild(n); return n; }

const S = 2.65;
const cxSu = 574.0, cySu = 144.0;
const mx = suX => (suX - cxSu) * 1.2 * S;
const my = suY => -(suY - cySu) * 1.2 * S;
const polyStr = pts => pts.map(p => `${mx(p[0]).toFixed(1)},${my(p[1]).toFixed(1)}`).join(' ');

el('rect', { x: -260, y: -235, width: 520, height: 470, fill: '#171f26' });

// East Curtain Wall & RT-3 Divider Context
el('polyline', { points: polyStr([[540,217],[610,214],[627,191],[616,160],[595,86],[575,40]]), fill: 'none', stroke: '#d6ccb8', 'stroke-width': 9 });
// RT-2 & RT-1 context
el('line', { x1: mx(510), y1: my(178), x2: mx(612), y2: my(183), stroke: '#b8944a', 'stroke-width': 5 });
el('line', { x1: mx(505), y1: my(56), x2: mx(585), y2: my(76), stroke: '#b8944a', 'stroke-width': 5 });

// 6.0 m Pomerium & G3 Cross-Lane
el('polyline', { points: polyStr(A.infra.pomerium_east_su), fill: 'none', stroke: '#d8ceb8', 'stroke-width': 15, opacity: 0.42, 'stroke-linecap': 'round' });
el('polyline', { points: polyStr(A.infra.pomerium_east_su), fill: 'none', stroke: '#ffd875', 'stroke-width': 1.5, 'stroke-dasharray': '5 3' });
el('polyline', { points: polyStr(A.infra.g3_cross_lane_su), fill: 'none', stroke: '#b8c4a6', 'stroke-width': 13, opacity: 0.45 });

// Watch Yard & Workers Courtyards
el('polygon', { points: polyStr(A.infra.watch_yard_su), fill: 'rgba(126,244,255,0.16)', stroke: '#7ef4ff', 'stroke-width': 1.2, 'stroke-dasharray': '4 2' });
el('text', { x: mx(595), y: my(189)+3, fill: '#9ef4ff', 'font-size': 7.2, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'MUSTERYARD';
A.infra.courtyards_su.forEach(cy => el('polygon', { points: polyStr(cy), fill: 'rgba(214,204,184,0.22)', stroke: '#c9bfa6', 'stroke-dasharray': '3 2' }));

// SP-07 Standpipe Plaza
const sp7 = A.infra.sp07_plaza_su;
el('circle', { cx: mx(sp7[0]), cy: my(sp7[1]), r: 16, fill: 'rgba(53,212,232,0.18)', stroke: '#7ef4ff', 'stroke-width': 1.2, 'stroke-dasharray': '3 2' });
el('circle', { cx: mx(sp7[0]), cy: my(sp7[1]), r: 5.5, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 1.4 });
el('text', { x: mx(sp7[0]), y: my(sp7[1])+14, fill: '#7ef4ff', 'font-size': 7.5, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'SP-07 (1.9b)';

// Buildings
A.buildings.forEach(b => {
  const x = mx(b.world_su[0]), y = my(b.world_su[1]), w = b.w_m * S, d = b.d_m * S;
  const g = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 2.5, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 2.2 : 1.4 }, g);
  if (w >= d) el('line', { x1: -w/2 + 4, y1: 0, x2: w/2 - 4, y2: 0, stroke: b.roof_hex, 'stroke-width': 2.0 }, g);
  else el('line', { x1: 0, y1: -d/2 + 4, x2: 0, y2: d/2 - 4, stroke: b.roof_hex, 'stroke-width': 2.0 }, g);
  const tag = b.named_poi ? `#${b.named_poi} BARRACKS` : b.id.replace('EC-','');
  el('text', { y: 3, fill: '#fff8e6', 'font-size': 7.4, 'font-weight': 800, 'text-anchor': 'middle', stroke: '#0c1116', 'stroke-width': 2.0, 'paint-order': 'stroke' }, g).textContent = tag;
});

// Fire party walls
A.infra.fire_party_walls_su.forEach(fw => el('line', { x1: mx(fw[0][0]), y1: my(fw[0][1]), x2: mx(fw[1][0]), y2: my(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 2.2 }));

document.getElementById('bBody').innerHTML = A.buildings.map(b => `
  <tr>
    <td><span style="display:inline-block;width:8px;height:8px;background:${b.fill_hex};border:1px solid ${b.stroke_hex};border-radius:2px;margin-right:3px"></span><b style="color:${b.named_poi?'#7ef4ff':'#ffd875'}">${b.id}</b></td>
    <td><b>${b.name}</b></td>
    <td style="color:${b.residents?'#9df0be':'#7ef4ff'}">${b.social_tier}</td>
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
    build_east_curtain_asset()


if __name__ == "__main__":
    main()
