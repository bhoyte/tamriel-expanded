"""Generate Asset #07 (WR_MKT_07_SouthWholesale_FreightTerrace) Registry Entry & 2D Spec Sheet.

Fab-First Workflow: 100% kitbashed from user's owned 'Medieval Fantasy City Kit' (on disk 1.13 GB)
+ 'Sewers Modular Kit' (granite barrel-vault mead cellar & SEW-C inspection manhole, LAYA DESIGN).
Fills Block 3 of 4 in District D8 — the South Wholesale & Freight Terrace (+70.5 m) between YD-MKT
(+77.6 m) and realigned RT-1 (D8/D9 border toward #9 Ysolda's & G2 South Freight Gate):
  - SW-GRANARY    : Whiterun Municipal Bulk Grain & Flour Granary (receives 7-10 t/d White River mill-leat flour)
  - SW-MEADVAULT  : Bonded Mead, Ale & Cider Cellar-Warehouse (thick-walled +9C granite vault for Honningbrew casks)
  - SW-WOOLSTORE  : Tundra Wool-Staple & Bale-Warehouse + 10 upper clerks' flats (~50 res)
  - SW-CARTWRIGHT : Cartwright, Wheelwright & Standardized 0.9 m Handcart-Rental Depot on the freight ramp bend
  - SW-RES-W1/W2  : West Wholesale Teamsters' & SW Mews Corner 3-story over-storage flats (34 HH · ~170 res)
  - SW-RES-E1/E2  : SE & East RT-1 Overlook 3-story over-cellar flats (40 HH · ~200 res)
  - Infrastructure: First true paved 6.5 m Crowned Granite-Sett Freight Ramp Avenue (AVE-SOUTH, 6.4% grade
    climbing +7.0 m over 110 m from G2/D9 into YD-MKT!), 4.5 m STAIR-S1 Porter Stairway & Barrel-Slide,
    Layer 2 SP-06S Ox-Trough & Fire Cistern (2.89 bar), and SEW-C Flushing Inspection Manhole!
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"

CX_SU, CY_SU = 478.0, 69.0
M_PER_SU = 1.20
Z_WHOLESALE_M = 70.5
Z_SW_MEWS_M = 77.6


def build_south_wholesale_asset() -> dict:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))

    buildings = [
        {
            "id": "SW-GRANARY", "side": "west_wholesale", "kind": "granary",
            "name": "Whiterun Municipal Bulk Grain & Flour Granary",
            "social_tier": "Civic Food-Security Warehouse (Receives 7–10 t/d Mill-Leat Flour)",
            "households": 0, "residents": 0,
            "world_su": [444.0, 74.0], "w_m": 24.0, "d_m": 13.0, "h_m": 10.6, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#9c7e4c", "stroke_hex": "#fff0bd", "roof_hex": "#b89642",
            "role": "Elevated damp-proof stone piers with rat-baffle ledges holding bulk wheat, barley & milled flour hauled up from Layer 2's 49.1 kW White River Mill-Leat. Upper gable sack-hoist opens straight onto AVE-SOUTH to feed W-04 Master Baker & Market stalls!",
            "fab_pack": "Medieval Fantasy City Kit (2-story stone-pier warehouse + gable sack-hoist beam + grain sacks)",
        },
        {
            "id": "SW-MEADVAULT", "side": "east_wholesale", "kind": "cellar_warehouse",
            "name": "Bonded Mead, Ale & Cider Cellar-Warehouse",
            "social_tier": "Excise-Bonded Bulk Beverage Depot (Honningbrew & Riverwood Casks)",
            "households": 0, "residents": 0,
            "world_su": [495.5, 76.0], "w_m": 22.0, "d_m": 12.5, "h_m": 9.8, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#756558", "stroke_hex": "#e8d8c5", "roof_hex": "#967d46",
            "role": "Thick-walled granite vaulted ground floor (+9°C year-round!) receiving oak mead barrels hauled up through G2 from Honningbrew Meadery; includes a stone barrel-parbuckle ramp & excise-clerk's loft upstairs.",
            "fab_pack": "Sewers Modular Kit (granite barrel-vault cellar arches) + Medieval Fantasy City Kit (timber upper loft & casks)",
        },
        {
            "id": "SW-WOOLSTORE", "side": "east_wholesale", "kind": "warehouse_flats",
            "name": "Whiterun Tundra Wool-Staple & Bale-Warehouse (+ 10 Flats)",
            "social_tier": "Export Wool-Weighing Depot + Clerks' Flats (10 Households · ~50 Res)",
            "households": 10, "residents": 50,
            "world_su": [521.5, 76.8], "w_m": 21.0, "d_m": 12.0, "h_m": 10.6, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#7c6d56", "stroke_hex": "#ece0c8", "roof_hex": "#a38842",
            "role": "Grades, weighs & presses raw Whiterun Hold tundra fleece into export wool-packs bound for Solitude & Cyrodiil; 2 upper timber stories house staple-clerks & wool-sorters' families.",
            "fab_pack": "Medieval Fantasy City Kit (3-story warehouse-over-cellar + timber bale-crane dormer)",
        },
        {
            "id": "SW-CARTWRIGHT", "side": "west_wholesale", "kind": "cartwright",
            "name": "Cartwright, Wheelwright & Handcart-Rental Depot",
            "social_tier": "Essential Freight Logistics Workshop (On AVE-SOUTH Ramp Bend)",
            "households": 0, "residents": 0,
            "world_su": [422.5, 64.5], "w_m": 13.0, "d_m": 15.0, "h_m": 8.4, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#856242", "stroke_hex": "#ffd49e", "roof_hex": "#9c7c3e",
            "role": "Positioned directly on the 6.4% Freight Ramp bend: repairs iron-shod wagon wheels & broken axles after the G2 climb, and rents standardized 0.9 m two-wheeled pushcarts to farmers parking wagons in D9!",
            "fab_pack": "Medieval Fantasy City Kit (open-bay timber workshop + cart/wheel props & iron tire rack)",
        },
        {
            "id": "SW-RES-W1", "side": "west_res", "kind": "over_storage_row",
            "name": "West RT-1 Teamsters' & Mill-Factors' Row (5 × 3-Story Flats)",
            "social_tier": "Teamsters, Granary Porters & Factors (22 Households · ~110 Res)",
            "households": 22, "residents": 110,
            "world_su": [450.0, 59.5], "w_m": 36.0, "d_m": 11.5, "h_m": 10.6, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#7d6048", "stroke_hex": "#ecdab8", "roof_hex": "#9c823e",
            "role": "Perches cleanly atop realigned RT-1 overlooking D9 & the southern valley: ground-floor bulk fodder/sack lockups beneath 2 sunlit stories of timber flats, divided by 2 stone fire party-walls.",
            "fab_pack": "Medieval Fantasy City Kit (5 joined 3-story over-storage townhouses + stone fire party-walls)",
        },
        {
            "id": "SW-RES-W2", "side": "west_res", "kind": "townhouse_row",
            "name": "SW Mews-Corner Burgage Flats (3 × 3-Story Townhouses)",
            "social_tier": "West-Market Apprentices & Draymen (12 Households · ~60 Res)",
            "households": 12, "residents": 60,
            "world_su": [423.5, 86.5], "w_m": 15.0, "d_m": 12.0, "h_m": 10.4, "z_m": Z_SW_MEWS_M,
            "fill_hex": "#80634a", "stroke_hex": "#ecdab8", "roof_hex": "#a38840",
            "role": "Anchors the SW corner between MEWS-W, the top of AVE-SOUTH Freight Ramp & YD-MKT (+77.6 m), neatly closing the western transition toward D7 Breezehome Ward.",
            "fab_pack": "Medieval Fantasy City Kit (3 joined 3-story timber townhouses + stone plinths)",
        },
        {
            "id": "SW-RES-E1", "side": "east_res", "kind": "over_storage_row",
            "name": "SE RT-1 Overlook Over-Cellar Tenements (6 × 3-Story Flats)",
            "social_tier": "Cellarmen, Excise Clerks & Brewers' Haulers (24 Households · ~120 Res)",
            "households": 24, "residents": 120,
            "world_su": [502.5, 61.5], "w_m": 40.0, "d_m": 11.5, "h_m": 10.6, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#785d47", "stroke_hex": "#e8d6b6", "roof_hex": "#99803c",
            "role": "Faces the South Wholesale Freight Courtyard across from the Bonded Mead Vault & Wool-Staple, with 2 stone fire party-walls & south-facing balconies overlooking D9 (#9 Ysolda's Quarter).",
            "fab_pack": "Medieval Fantasy City Kit (6 joined 3-story over-cellar tenements + stone fire party-walls)",
        },
        {
            "id": "SW-RES-E2", "side": "east_res", "kind": "townhouse_row",
            "name": "East RT-1 Corner Burgage Flats (4 × 3-Story Flats)",
            "social_tier": "Wool-Packers, Coopers' Hands & SE Families (16 Households · ~80 Res)",
            "households": 16, "residents": 80,
            "world_su": [541.5, 66.0], "w_m": 18.0, "d_m": 11.5, "h_m": 10.4, "z_m": Z_WHOLESALE_M,
            "fill_hex": "#7f6249", "stroke_hex": "#ecdab8", "roof_hex": "#a38840",
            "role": "Tucks cleanly inside realigned RT-1's south-east turn just below SP-07 Standpipe Plaza, completing D8's southern residential rim!",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story timber flats + stepped stone base)",
        },
    ]

    for b in buildings:
        b["world_m"] = [round(b["world_su"][0] * M_PER_SU, 1), round(b["world_su"][1] * M_PER_SU, 1), b["z_m"]]
        b["ue5_cm"] = [round(b["world_su"][0] * M_PER_SU * 100), round(b["world_su"][1] * M_PER_SU * 100), round(b["z_m"] * 100)]

    total_hh = sum(b["households"] for b in buildings)
    total_res = sum(b["residents"] for b in buildings)

    infra = {
        "south_freight_ave": {
            "id": "AVE-SOUTH",
            "name": "South Market Paved Freight Ramp Avenue (6.5 m Crowned Granite Setts · 6.4% Grade)",
            "width_m": 6.5,
            "grade_pct": 6.4,
            "pts_su": [[477.0, 44.0], [477.0, 67.5], [456.0, 67.5], [434.0, 68.5], [431.0, 80.5], [446.0, 88.5], [477.0, 89.0]],
            "note": "First true physical heavy-wagon avenue emerging organically between real buildings! Climbs +7.0 m from the +70.5 m Wholesale Terrace up to +77.5 m YD-MKT over ~110 m (6.4% transversely ribbed granite setts) so 2-ton grain & Honningbrew mead drays never stall!",
        },
        "east_wholesale_yard_lane": {
            "id": "LANE-WHOL-E",
            "pts_su": [[477.0, 67.5], [526.0, 69.5], [534.0, 79.0]],
            "name": "East Wholesale Loading Courtyard (Mead Vault & Wool-Staple Apron)",
        },
        "south_porter_stair": {
            "id": "STAIR-S1",
            "name": "South Market 4.5 m Porter Stairway & Stone Barrel-Slide",
            "width_m": 4.5,
            "pts_su": [[477.2, 87.5], [477.2, 68.0]],
            "note": "Direct 20-second N-S pedestrian & porter stair shortcut dropping 7.0 m straight from YD-MKT down to the Wholesale Courtyard beside a recessed oak-lined stone barrel-slide!",
        },
        "sp_06s": {"id": "SP-06S", "xy": [468.0, 67.0], "z_m": Z_WHOLESALE_M, "pressure_bar": 2.89},
        "sewc_manhole": {"id": "MH-SEWC", "xy": [498.0, 68.0], "z_m": Z_WHOLESALE_M, "note": "SEW-C 1.4×1.8 m vaulted cloaca inspection & FL-01 scour-check manhole beneath East Wholesale Yard"},
        "fire_party_walls_su": [
            [[444.0, 54.5], [444.0, 64.5]],
            [[456.0, 54.5], [456.0, 64.5]],
            [[495.5, 56.5], [495.5, 66.5]],
            [[509.5, 56.5], [509.5, 66.5]],
            [[539.5, 62.3], [539.5, 72.7]],
        ],
    }

    asset_spec = {
        "id": "WR_MKT_07_SouthWholesale_FreightTerrace",
        "name": "South Wholesale Terrace, 6.4% Paved Freight Avenue & Granaries (8 Blocks · 84 HH · ~420 Res)",
        "landmark_anchor": "D8 South Wholesale Belt (+70.5 m between YD-MKT & realigned RT-1 → D9 / G2)",
        "district": "D8",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "world_su": [CX_SU, CY_SU],
        "world_m": [round(CX_SU * M_PER_SU, 1), round(CY_SU * M_PER_SU, 1), Z_WHOLESALE_M],
        "ue5_cm": [round(CX_SU * M_PER_SU * 100), round(CY_SU * M_PER_SU * 100), round(Z_WHOLESALE_M * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "south_wholesale_terrace",
            "building_count": len(buildings),
            "households_added": total_hh,
            "residents_added": total_res,
            "freight_ave_width_m": 6.5,
            "freight_ave_grade_pct": 6.4,
            "layer2_upgrades": ["SP-06S Ox-Trough & Fire Cistern (2.89 bar)", "MH-SEWC inspection vault"],
            "layer3_upgrades": ["PAD-MKT-SOUTH (+70.5 m Wholesale Terrace bench above RT-1)"],
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Sewers Modular Kit (LAYA DESIGN · stone barrel-vaults & manhole grates)",
            "kitbash_notes": "Kitbash Municipal Granary, Wool-Staple, Cartwright bay & 3-story over-storage RT-1 rows from Medieval Fantasy City Kit; use Sewers Modular Kit granite barrel vaults for the +9C Bonded Mead Cellar & SEW-C inspection shaft.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_MKT_07_SouthWholesale_Spec.html",
        "buildings": buildings,
        "infra": infra,
    }

    lib["updated"] = "2026-12-17"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] != asset_spec["id"]] + [asset_spec]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    out_html = LIB_DIR / "WR_MKT_07_SouthWholesale_Spec.html"
    out_html.write_text(SPEC_HTML.replace("__SPEC_JSON__", json.dumps(asset_spec, separators=(",", ":"))), encoding="utf-8")
    print(f"Updated {LIB_JSON} with {asset_spec['id']} ({len(buildings)} blocks, {total_hh} HH / {total_res} res)")
    print(f"Wrote {out_html}")
    return asset_spec


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #07 Spec Sheet · WR_MKT_07_SouthWholesale_FreightTerrace</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 50px 1.24fr 0.96fr; grid-template-columns: 1.26fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 14.8px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #16261d; border: 1px solid var(--green); color: #8ef0b4; padding: 4px 10px; border-radius: 5px; font-size: 10.2px; font-weight: 700; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 7px; display: flex; flex-direction: column; overflow: hidden; }
  .chdr { background: #11181e; border-bottom: 1px solid var(--border); padding: 5.5px 12px; display: flex; justify-content: space-between; align-items: center; }
  .chdr .t { font-size: 10.1px; font-weight: 800; color: var(--cyan); letter-spacing: 0.09em; text-transform: uppercase; }
  .chdr .s { font-size: 9.4px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .pad { padding: 8px 12px; flex-direction: column; align-items: stretch; justify-content: flex-start; overflow-y: auto; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 9.1px; }
  .tbl th { text-align: left; padding: 3.3px 5px; background: #18232c; color: var(--accent); font-size: 8.2px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 3.2px 5px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.22; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #07</span>
      <h1>WR_MKT_07_SouthWholesale_FreightTerrace — Granary, Mead Vault, Wool-Staple, 6.4% Paved Freight Ave &amp; 84 HH (~420 Res)</h1>
    </div>
    <span class="badge">D8 BLOCK 3 OF 4 · ~1,440 / 1,500 RES HOUSED (96%)</span>
  </header>

  <section class="card">
    <div class="chdr">
      <span class="t">1 · South Wholesale Terrace Floorplan (+70.5 m Between YD-MKT &amp; Realigned RT-1 → D9 / G2)</span>
      <span class="s">6.5 m AVE-SOUTH (6.4% Ramp) · 4.5 m STAIR-S1 · Granary, Mead Vault, Wool-Staple, Cartwright &amp; Over-Storage Rows</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-345 -150 690 300"></svg>
    </div>
  </section>

  <section class="card">
    <div class="chdr">
      <span class="t">2 · G2 Freight Logistics Cutaway (D9 +69 m → RT-1 → +70.5 m Wholesale → 6.4% Ramp → +77.6 m YD-MKT)</span>
      <span class="s">Why Heavy Ox-Wagons Use the 6.4% Diagonal Ramp While Porters &amp; Barrels Use STAIR-S1</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 650 390">
        <rect x="0" y="0" width="650" height="390" fill="#13191f"/>
        <text x="325" y="22" fill="#ffd875" font-size="10.0" font-weight="800" text-anchor="middle">S→N FREIGHT SECTION: D9 / G2 → RT-1 → +70.5 m WHOLESALE → 6.4% RAMP → YD-MKT</text>

        <!-- Stepped Terrain Profile -->
        <polygon points="14,322 14,256 122,256 130,214 432,214 504,146 636,146 636,322" fill="#2a3138" stroke="#8c8370" stroke-width="1.6"/>
        <text x="68" y="246" fill="#ffaa6e" font-size="7.6" font-weight="800" text-anchor="middle">D9 / #9 YSOLDA</text>
        <text x="68" y="272" fill="#98a8b2" font-size="7.0" text-anchor="middle">From G2 (+63–69m)</text>
        <!-- RT-1 Retaining Wall -->
        <rect x="118" y="214" width="14" height="42" fill="#a88746" stroke="#fff0bd"/>
        <text x="125" y="206" fill="#ffd875" font-size="7.2" font-weight="800" text-anchor="middle">RT-1</text>

        <!-- Over-Storage RT-1 Row -->
        <rect x="148" y="136" width="76" height="78" fill="#7d6048" stroke="#ecdab8" stroke-width="1.4"/>
        <polygon points="142,136 186,104 230,136" fill="#9c823e" stroke="#fff2cf" stroke-width="1.4"/>
        <text x="186" y="172" fill="#fff7e6" font-size="7.4" font-weight="800" text-anchor="middle">RT-1 FLATS</text>
        <text x="186" y="184" fill="#ecdab8" font-size="6.8" text-anchor="middle">(Over Storage)</text>

        <!-- Wholesale Courtyard + SP-06S Trough -->
        <rect x="230" y="207" width="72" height="7" fill="#e6dcc8" stroke="#1b1812"/>
        <circle cx="266" cy="200" r="6" fill="#35d4e8" stroke="#fff" stroke-width="1.2"/>
        <text x="266" y="188" fill="#7ef4ff" font-size="7.2" font-weight="800" text-anchor="middle">SP-06S (2.89b)</text>

        <!-- Municipal Granary / Bonded Mead Cellar -->
        <rect x="308" y="128" width="96" height="86" fill="#9c7e4c" stroke="#fff0bd" stroke-width="1.5"/>
        <polygon points="300,128 356,90 412,128" fill="#b89642" stroke="#fff2cf" stroke-width="1.4"/>
        <rect x="316" y="174" width="80" height="40" fill="#5e5750" stroke="#c8bfb0"/>
        <text x="356" y="156" fill="#fff8e6" font-size="7.6" font-weight="800" text-anchor="middle">GRANARY /</text>
        <text x="356" y="166" fill="#fff0bd" font-size="7.0" text-anchor="middle">WOOL LOFT</text>
        <text x="356" y="198" fill="#9ef4ff" font-size="7.0" font-weight="800" text-anchor="middle">+9°C MEAD VAULT</text>

        <!-- 6.4% Diagonal Freight Ramp & STAIR-S1 -->
        <line x1="432" y1="210" x2="504" y2="142" stroke="#ebe2cf" stroke-width="6"/>
        <line x1="432" y1="210" x2="504" y2="142" stroke="#f0b84a" stroke-width="1.6" stroke-dasharray="5 3"/>
        <text x="454" y="158" fill="#ffd875" font-size="7.8" font-weight="800" text-anchor="middle">6.4% RAMP</text>
        <text x="454" y="168" fill="#cfe0e8" font-size="6.8" text-anchor="middle">+ STAIR-S1</text>

        <!-- YD-MKT + Market Weigh-House Above -->
        <rect x="516" y="138" width="110" height="8" fill="#9aa688" stroke="#1b1812"/>
        <rect x="546" y="88" width="66" height="50" fill="#b88a4a" stroke="#fff2cf" stroke-width="1.4"/>
        <polygon points="540,88 579,60 618,88" fill="#7c522c" stroke="#ffe4a8"/>
        <text x="579" y="116" fill="#fff8e6" font-size="7.2" font-weight="800" text-anchor="middle">WEIGH-HOUSE</text>
        <text x="572" y="160" fill="#9df0be" font-size="7.6" font-weight="800" text-anchor="middle">YD-MKT (+77.6 m)</text>

        <!-- Underground SEW-C Cloaca & MH-SEWC -->
        <polyline points="560,224 266,266 68,292" fill="none" stroke="#e06cc2" stroke-width="3.2" stroke-dasharray="6 3"/>
        <circle cx="266" cy="266" r="13" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="266" y="269" fill="#7ef4ff" font-size="6.2" font-weight="800" text-anchor="middle">MH-C</text>
        <text x="412" y="266" fill="#f5a6e0" font-size="7.4" font-weight="800" text-anchor="middle">L2 SEW-C 1.4×1.8 m CLOACA (2×/DAY FLUSH)</text>

        <rect x="18" y="336" width="614" height="44" rx="5" fill="#18242e" stroke="#2e485c"/>
        <text x="325" y="354" fill="#9df0be" font-size="9.0" font-weight="800" text-anchor="middle">D8 HOUSING PROGRESS: +84 HOUSEHOLDS (+420 RES) → ~1,440 / 1,500 RES HOUSED (96%)!</text>
        <text x="325" y="370" fill="#d8e6ed" font-size="8.2" text-anchor="middle">First real paved primary avenue (AVE-SOUTH 6.5 m @ 6.4%) emerges cleanly between physical warehouses &amp; flats.</text>
      </svg>
    </div>
  </section>

  <section class="card" style="grid-column: 1 / 3">
    <div class="chdr">
      <span class="t">3 · South Wholesale Terrace Manifest (8 Warehouse, Workshop &amp; Residential Blocks · 84 Households · UE5 cm)</span>
      <span class="s">Saved in state/asset_library.json · 100% Owned Fab Packs (Medieval Fantasy City Kit + Sewers Modular Kit)</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th style="width:12%">ID</th><th style="width:23%">Building / Block</th><th style="width:19%">Scale &amp; Residents</th><th style="width:11%">Dims (m)</th><th style="width:13%">UE5 cm</th><th style="width:22%">Role &amp; Freight Link</th></tr></thead>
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

const S = 3.55;
const cxSu = 482.0, cySu = 70.0;
const mx = suX => (suX - cxSu) * 1.2 * S;
const my = suY => -(suY - cySu) * 1.2 * S;
const polyStr = pts => pts.map(p => `${mx(p[0]).toFixed(1)},${my(p[1]).toFixed(1)}`).join(' ');

el('rect', { x: -345, y: -150, width: 690, height: 300, fill: '#171f26' });

// +70.5 m Wholesale Bench
el('polygon', { points: polyStr([[414,54],[516,56],[562,70],[546,84],[414,84]]), fill: '#242d35', stroke: '#4c5e6c', 'stroke-width': 1.3 });
// RT-1 Retaining Wall along South Edge
el('polyline', { points: polyStr([[405,54],[515,56],[570,72]]), fill: 'none', stroke: '#b8944a', 'stroke-width': 7 });
el('text', { x: mx(478), y: my(51), fill: '#ffd875', 'font-size': 8.0, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = '↓ REALIGNED RT-1 SOUTH SCARP → D9 (#9 YSOLDA) & G2 SOUTH FREIGHT GATE ↓';

// Paved 6.5 m AVE-SOUTH Freight Ramp & East Yard Lane
const ave = A.infra.south_freight_ave;
el('polyline', { points: polyStr(ave.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (ave.width_m * S + 4).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
el('polyline', { points: polyStr(ave.pts_su), fill: 'none', stroke: '#ebe2cf', 'stroke-width': (ave.width_m * S).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
el('polyline', { points: polyStr(ave.pts_su), fill: 'none', stroke: '#a38d62', 'stroke-width': 1.5, 'stroke-dasharray': '7 4' });
el('polyline', { points: polyStr(A.infra.east_wholesale_yard_lane.pts_su), fill: 'none', stroke: '#dfd5c0', 'stroke-width': 18, 'stroke-linecap': 'round', opacity: 0.78 });

// STAIR-S1 Porter Stairway & Barrel-Slide
const st1 = A.infra.south_porter_stair;
el('polyline', { points: polyStr(st1.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (st1.width_m * S + 3).toFixed(1) });
el('polyline', { points: polyStr(st1.pts_su), fill: 'none', stroke: '#d6ccb8', 'stroke-width': (st1.width_m * S).toFixed(1) });
el('text', { x: mx(477.2), y: my(78), fill: '#111', 'font-size': 7.0, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'STAIR-S1';

// Buildings
A.buildings.forEach(b => {
  const x = mx(b.world_su[0]), y = my(b.world_su[1]), w = b.w_m * S, d = b.d_m * S;
  const g = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 2.5, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': 1.7 }, g);
  if (w >= d) el('line', { x1: -w/2 + 4, y1: 0, x2: w/2 - 4, y2: 0, stroke: b.roof_hex, 'stroke-width': 2.0 }, g);
  else el('line', { x1: 0, y1: -d/2 + 4, x2: 0, y2: d/2 - 4, stroke: b.roof_hex, 'stroke-width': 2.0 }, g);
  el('text', { y: 3, fill: '#fff8e6', 'font-size': 7.5, 'font-weight': 800, 'text-anchor': 'middle', stroke: '#0c1116', 'stroke-width': 2.0, 'paint-order': 'stroke' }, g).textContent = b.id.replace('SW-','');
});

// Fire party walls + SP-06S + MH-SEWC
A.infra.fire_party_walls_su.forEach(fw => el('line', { x1: mx(fw[0][0]), y1: my(fw[0][1]), x2: mx(fw[1][0]), y2: my(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 2.2 }));
el('circle', { cx: mx(A.infra.sp_06s.xy[0]), cy: my(A.infra.sp_06s.xy[1]), r: 5.5, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 1.4 });
el('text', { x: mx(A.infra.sp_06s.xy[0]), y: my(A.infra.sp_06s.xy[1]) - 9, fill: '#7ef4ff', 'font-size': 7.2, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'SP-06S';
el('circle', { cx: mx(A.infra.sewc_manhole.xy[0]), cy: my(A.infra.sewc_manhole.xy[1]), r: 5, fill: '#e06cc2', stroke: '#fff', 'stroke-width': 1.3 });
el('text', { x: mx(A.infra.sewc_manhole.xy[0]), y: my(A.infra.sewc_manhole.xy[1]) - 8, fill: '#f5a6e0', 'font-size': 7.0, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'MH-SEWC';

document.getElementById('bBody').innerHTML = A.buildings.map(b => `
  <tr>
    <td><span style="display:inline-block;width:8px;height:8px;background:${b.fill_hex};border:1px solid ${b.stroke_hex};border-radius:2px;margin-right:3px"></span><b style="color:${b.residents?'#7ef4ff':'#ffd875'}">${b.id}</b></td>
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
    build_south_wholesale_asset()


if __name__ == "__main__":
    main()
