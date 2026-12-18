"""Generate Asset #05 (WR_MKT_05_NorthGuildTerrace_WaterStair) Registry Entry & 2D Spec Sheet.

Fab-First Workflow: 100% kitbashed from user's owned 'Medieval Fantasy City Kit' (on disk 1.13 GB)
+ 'Sewers Modular Kit' + 'Abandoned Temple' (stone shrine & guildhall stonework, LAYA DESIGN).
Fills the northern +84.5 m Upper-Market Guild Terrace of District D8 (between shifted RT-2 at y=178
and the RT-3 Wind District Divider Wall / G5 at y=215..232):
  - WS-01       : 12.8 m Monumental Central Water-Stair & Twin +4C Geothermal Cascades (#5 -> G5)
  - N-GUILD     : Whiterun Merchants' Guildhall & Assize Chamber (20 x 14 m, modest civic scale)
  - N-ZENITHAR  : Wayside Shrine Alcove to Zenithar & Layer 2 SP-06N Fountain (1.52 bar)
  - N-RES-W1/W2 : West Upper-Market 3-Story Burgage Townhouses & Shared Guild Courtyard (~150 residents)
  - N-RES-E1..E3: East Stair-Side Arcade Row, Factor Row & Divider-Wall Courtyard Flats (~240 residents)
  - Infrastructure: 4.0 m RT-2 Balustrade Overlook Walk, West/East Stone Cheek-Stairs to MEWS-W/E,
    4.5 m RT-3 Military Fire-Break Walk linking east to #7 Barracks, stone fire party-walls & Layer 2 SEW-MKT-N.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"

CX_SU, CY_SU = 481.0, 198.0
M_PER_SU = 1.20
Z_SHELF_M = 84.5


def build_north_terrace_asset() -> dict:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))

    buildings = [
        {
            "id": "N-GUILD", "side": "west_civic", "kind": "guildhall",
            "name": "Whiterun Merchants' Guildhall & Assize Chamber",
            "social_tier": "Civic Guild Seat (Modest Timber-Over-Stone Hall — NOT a Palace)",
            "households": 0, "residents": 0,
            "world_su": [454.0, 206.0], "w_m": 20.0, "d_m": 14.0, "h_m": 11.4, "z_m": Z_SHELF_M,
            "fill_hex": "#7f6c52", "stroke_hex": "#ffe8a3", "roof_hex": "#c49c3d",
            "role": "Stone ground-floor arcaded loggia for market charters, brass weight standards & stall-lease ledgers; upper timber assembly hall where wool, grain & caravan guilds settle trade disputes overlooking the Water-Stair.",
            "fab_pack": "Medieval Fantasy City Kit (civic stone-base timber hall + pitched shingle roof) + Abandoned Temple (carved stone entry columns)",
        },
        {
            "id": "N-ZENITHAR", "side": "center_civic", "kind": "shrine",
            "name": "Shrine Alcove to Zenithar & SP-06N Trade Fountain",
            "social_tier": "Public Wayside Trade Shrine + Layer 2 Neighborhood Fountain (1.52 bar)",
            "households": 0, "residents": 0,
            "world_su": [468.5, 199.0], "w_m": 7.5, "d_m": 7.5, "h_m": 5.4, "z_m": Z_SHELF_M,
            "fill_hex": "#5c7a82", "stroke_hex": "#9ef4ff", "roof_hex": "#8a99a4",
            "role": "Open-fronted carved granite anvil-shrine to Zenithar (patron of honest labor & commerce) paired with Layer 2 SP-06N standpipe right beside the mid-terrace Water-Stair landing.",
            "fab_pack": "Abandoned Temple (carved stone niche/arch) + Medieval Fantasy City Kit (stone fountain basin & lanterns)",
        },
        {
            "id": "N-RES-W1", "side": "west_res", "kind": "townhouse_row",
            "name": "Upper-Market South-Overlook Burgage Row (4 × 3-Story Townhouses)",
            "social_tier": "Established Merchant & Master-Craftsman Dwellings (16 Households · ~80 Res)",
            "households": 16, "residents": 80,
            "world_su": [442.0, 188.0], "w_m": 36.0, "d_m": 11.5, "h_m": 10.6, "z_m": Z_SHELF_M,
            "fill_hex": "#82644a", "stroke_hex": "#ecdab8", "roof_hex": "#a88d42",
            "role": "Perches cleanly atop shifted RT-2's stone balustrade overlooking #5 Market Square: ground-floor dry-goods counting-rooms & workshops under 2 stories of sunlit south-facing timber flats, divided by 2 stone fire party-walls.",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story burgage townhouses + stone fire party-walls + dormer windows)",
        },
        {
            "id": "N-RES-W2", "side": "west_res", "kind": "courtyard_tenement",
            "name": "West Guild-Court Tenement & Neighborhood Oven Block (3 × 3-Story Flats)",
            "social_tier": "Guild Clerks, Porters & Apprentice Families (14 Households · ~70 Res)",
            "households": 14, "residents": 70,
            "world_su": [427.5, 209.5], "w_m": 16.0, "d_m": 20.0, "h_m": 10.6, "z_m": Z_SHELF_M,
            "fill_hex": "#755d47", "stroke_hex": "#e2d0b0", "roof_hex": "#99803c",
            "role": "Frames the west side of the Merchants' Guildhall forecourt; shares an internal cobbled courtyard with a small communal oven, laundry lines & stone-lined cesspit serviced off West Cheek-Stair.",
            "fab_pack": "Medieval Fantasy City Kit (L-plan 3-story timber tenement + stone chimney & courtyard wall)",
        },
        {
            "id": "N-RES-E1", "side": "east_res", "kind": "townhouse_row",
            "name": "Water-Stair East Arcade Row (4 × 3-Story Burgage Townhouses)",
            "social_tier": "Upper-Market Shopkeepers & Caravan Factors (16 Households · ~80 Res)",
            "households": 16, "residents": 80,
            "world_su": [513.5, 189.0], "w_m": 34.0, "d_m": 11.5, "h_m": 10.6, "z_m": Z_SHELF_M,
            "fill_hex": "#876749", "stroke_hex": "#ecdab8", "roof_hex": "#a88d42",
            "role": "Flanks the east edge of the Central Water-Stair above RT-2's Fire & Wine Vaults with a 2.5 m timber gallery overlooking the Bannered Mare roofscape; ground-floor spice/wine counters below 2 residential floors.",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story burgage modules + overhanging timber gallery)",
        },
        {
            "id": "N-RES-E2", "side": "east_res", "kind": "townhouse_row",
            "name": "East Factor & Furrier Burgage Row (4 × 3-Story Townhouses)",
            "social_tier": "Cloth Factors, Furriers & Inn Suppliers (14 Households · ~70 Res)",
            "households": 14, "residents": 70,
            "world_su": [552.0, 189.5], "w_m": 32.0, "d_m": 11.5, "h_m": 10.4, "z_m": Z_SHELF_M,
            "fill_hex": "#7d6148", "stroke_hex": "#e8d6b6", "roof_hex": "#a38840",
            "role": "Separated from N-RES-E1 by a 4.0 m stepped pedestrian fire-vennel descending to the Bannered Mare & Cooperage; connects straight east into the East Curtain Quarter.",
            "fab_pack": "Medieval Fantasy City Kit (4 joined 3-story timber burgage modules + stone plinths)",
        },
        {
            "id": "N-RES-E3", "side": "east_res", "kind": "courtyard_tenement",
            "name": "Divider-Wall North Courtyard Flats (5 × 3-Story Mixed Tenements)",
            "social_tier": "Stallkeepers, Guardsmen's Families & Tradesmen (18 Households · ~90 Res)",
            "households": 18, "residents": 90,
            "world_su": [532.0, 206.5], "w_m": 54.0, "d_m": 10.8, "h_m": 10.6, "z_m": Z_SHELF_M,
            "fill_hex": "#735c49", "stroke_hex": "#e2d0b0", "roof_hex": "#967e3d",
            "role": "Backs onto the mandatory 4.5 m RT-3 Divider-Wall military fire-walk, enclosing a sunny 8.5 m cobbled East Guild Courtyard (with shared cistern, dry-ash bin & cesspit access) between N-RES-E1/E2 and N-RES-E3.",
            "fab_pack": "Medieval Fantasy City Kit (5 modular 3-story flats + 2 stone fire party-walls + courtyard paving)",
        },
    ]

    for b in buildings:
        b["world_m"] = [round(b["world_su"][0] * M_PER_SU, 1), round(b["world_su"][1] * M_PER_SU, 1), b["z_m"]]
        b["ue5_cm"] = [round(b["world_su"][0] * M_PER_SU * 100), round(b["world_su"][1] * M_PER_SU * 100), round(b["z_m"] * 100)]

    total_hh = sum(b["households"] for b in buildings)
    total_res = sum(b["residents"] for b in buildings)

    infra = {
        "water_stair": {
            "id": "WS-01",
            "name": "Central Monumental Water-Stair & Twin +4°C Geothermal Cascades",
            "width_m": 12.8,
            "tread_width_m": 7.6,
            "cascade_flume_m": 1.4,
            "pts_su": [[477.5, 173.5], [481.0, 198.0], [484.4, 220.0]],
            "note": "7.6 m wide dressed granite ceremonial stair flanked by twin 1.4 m stepped +4°C geothermal cascade flumes (14 L/s snowmelt!) climbing from #5 Market (+78.5 m) across the +84.5 m Guild Terrace landing directly through Arch G5 toward #14 Gildergreen.",
        },
        "balustrade_walks_su": [
            {"id": "WALK-RT2-W", "pts": [[424.0, 180.8], [472.5, 180.8]], "name": "West RT-2 Parapet Overlook Walk (4.0 m)"},
            {"id": "WALK-RT2-E", "pts": [[487.5, 180.8], [566.0, 182.2]], "name": "East RT-2 Parapet Overlook Walk (4.0 m)"},
        ],
        "divider_firewalk_su": [
            {"id": "WALK-RT3-W", "pts": [[418.0, 226.5], [476.0, 217.0]], "name": "West RT-3 Military Fire-Walk (4.5 m)"},
            {"id": "WALK-RT3-E", "pts": [[492.0, 215.5], [588.0, 211.5]], "name": "East RT-3 Military Fire-Walk to #7 Barracks (4.5 m)"},
        ],
        "cheek_stairs_su": [
            {"id": "STAIR-N1", "xy": [424.5, 178.5], "w_m": 4.2, "note": "West stone cheek-stair (+6.0 m) linking MEWS-W to +84.5 m Guild Terrace"},
            {"id": "STAIR-N2", "xy": [566.0, 181.5], "w_m": 4.2, "note": "East stone cheek-stair (+4.0 m) linking MEWS-E to +84.5 m Guild Terrace"},
            {"id": "VENNEL-NE", "xy": [533.0, 189.2], "w_m": 4.0, "note": "4.0 m stepped pedestrian fire-vennel between N-RES-E1 & N-RES-E2"},
        ],
        "fire_party_walls_su": [
            [[435.0, 183.0], [435.0, 193.0]],
            [[449.0, 183.0], [449.0, 193.0]],
            [[513.5, 184.0], [513.5, 194.0]],
            [[552.0, 184.5], [552.0, 194.5]],
            [[523.0, 201.8], [523.0, 211.2]],
            [[541.0, 201.8], [541.0, 211.2]],
        ],
        "east_courtyard_su": [[498.0, 195.0], [565.0, 195.0], [565.0, 201.2], [498.0, 201.2]],
        "sp_06n": {"id": "SP-06N", "xy": [462.0, 200.0], "z_m": Z_SHELF_M, "pressure_bar": 1.52},
    }

    asset_spec = {
        "id": "WR_MKT_05_NorthGuildTerrace_WaterStair",
        "name": "North Upper-Market Guild Terrace & Central Water-Stair (Guildhall, Zenithar Shrine & 78 Households)",
        "landmark_anchor": "D8 North Shelf (+84.5 m atop shifted RT-2 → Arch G5 Water-Stair)",
        "district": "D8",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "world_su": [CX_SU, CY_SU],
        "world_m": [round(CX_SU * M_PER_SU, 1), round(CY_SU * M_PER_SU, 1), Z_SHELF_M],
        "ue5_cm": [round(CX_SU * M_PER_SU * 100), round(CY_SU * M_PER_SU * 100), round(Z_SHELF_M * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "north_guild_terrace",
            "building_count": len(buildings),
            "households_added": total_hh,
            "residents_added": total_res,
            "water_stair_width_m": 12.8,
            "terrace_z_m": Z_SHELF_M,
            "layer2_upgrades": ["SP-06N (1.52 bar)", "SEW-MKT-N"],
            "layer3_upgrades": ["PAD-MKT-NORTH (+84.5 m shelf)", "RT-1 east tail realigned along D8/D9"],
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Abandoned Temple + Sewers Modular Kit (LAYA DESIGN)",
            "kitbash_notes": "Kitbash 3-story timber-over-stone burgage townhouse rows & Merchants' Guildhall from Medieval Fantasy City Kit; use Abandoned Temple stone arches/steps for Zenithar Shrine & 12.8 m Water-Stair cascade parapets; tie drainage into Sewers Modular Kit SEW-MKT-N.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_MKT_05_NorthGuildTerrace_Spec.html",
        "buildings": buildings,
        "infra": infra,
    }

    lib["updated"] = "2026-12-16"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] != asset_spec["id"]] + [asset_spec]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    out_html = LIB_DIR / "WR_MKT_05_NorthGuildTerrace_Spec.html"
    out_html.write_text(SPEC_HTML.replace("__SPEC_JSON__", json.dumps(asset_spec, separators=(",", ":"))), encoding="utf-8")
    print(f"Updated {LIB_JSON} with {asset_spec['id']} ({len(buildings)} blocks, {total_hh} HH / {total_res} res)")
    print(f"Wrote {out_html}")
    return asset_spec


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #05 Spec Sheet · WR_MKT_05_NorthGuildTerrace_WaterStair</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 50px 1.22fr 0.98fr; grid-template-columns: 1.28fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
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
  .tbl { width: 100%; border-collapse: collapse; font-size: 9.3px; }
  .tbl th { text-align: left; padding: 3.5px 6px; background: #18232c; color: var(--accent); font-size: 8.4px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 3.6px 6px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.24; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #05</span>
      <h1>WR_MKT_05_NorthGuildTerrace_WaterStair — +84.5 m Upper-Market Guild Shelf, 12.8 m Water-Stair &amp; 78 Households (~390 Res)</h1>
    </div>
    <span class="badge">D8 BLOCK 1 OF 4 · L3 +84.5 m SHELF &amp; L2 SEW-MKT-N UPGRADED</span>
  </header>

  <!-- PANEL 1: +84.5 m NORTH UPPER-MARKET SHELF PLAN -->
  <section class="card">
    <div class="chdr">
      <span class="t">1 · +84.5 m Upper-Market Guild Terrace Floorplan (Between RT-2 Cold-Cellars &amp; RT-3 Wind Wall / G5)</span>
      <span class="s">Merchants' Guildhall · Zenithar Shrine &amp; SP-06N · 12.8 m Water-Stair · 3-Story Burgage Rows &amp; Courtyards</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-365 -165 730 330"></svg>
    </div>
  </section>

  <!-- PANEL 2: SOUTH -> NORTH STEPPED PROFILE (#5 MARKET -> RT-2 VAULTS -> +84.5 m GUILD SHELF -> G5 -> WIND) -->
  <section class="card">
    <div class="chdr">
      <span class="t">2 · S → N Stepped Elevation Cutaway (#5 Market +78.5 m → RT-2 Vaults → +84.5 m Guild Shelf → G5 → Wind +102 m)</span>
      <span class="s">How RT-2's 6.0 m Scarp &amp; Twin +4°C Geothermal Water-Stair Flumes Bridge Plains to Wind District</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 660 390">
        <rect x="0" y="0" width="660" height="390" fill="#13191f"/>
        <text x="330" y="22" fill="#ffd875" font-size="10.2" font-weight="800" text-anchor="middle">SOUTH-TO-NORTH SECTION: RT-2 COLD-CELLAR SCARP → +84.5 m GUILD TERRACE → G5</text>

        <!-- Stepped Terrain Profile -->
        <polygon points="16,320 16,256 176,256 184,186 446,186 558,108 644,108 644,320" fill="#2a3138" stroke="#8c8370" stroke-width="1.6"/>
        <!-- RT-2 Cold-Cellar Masonry Face -->
        <rect x="132" y="186" width="52" height="70" fill="#6a7582" stroke="#d6e6f2" stroke-width="1.5"/>
        <path d="M 142 256 L 142 214 A 16 16 0 0 1 174 214 L 174 256 Z" fill="#192630" stroke="#9ef4ff" stroke-width="1.4"/>
        <text x="158" y="242" fill="#9ef4ff" font-size="7.2" font-weight="800" text-anchor="middle">RT-2 VAULT</text>
        <text x="90" y="248" fill="#cfe0e8" font-size="7.8" font-weight="800" text-anchor="middle">#5 MARKET (+78.5 m)</text>

        <!-- 4.0 m Balustrade Overlook + 3-Story Burgage Row -->
        <rect x="184" y="175" width="6" height="11" fill="#dcd2be"/>
        <rect x="210" y="114" width="68" height="72" fill="#82644a" stroke="#ecdab8" stroke-width="1.4"/>
        <polygon points="204,114 244,82 284,114" fill="#a88d42" stroke="#fff2cf" stroke-width="1.4"/>
        <text x="244" y="148" fill="#fff7e6" font-size="7.4" font-weight="800" text-anchor="middle">3-STORY</text>
        <text x="244" y="159" fill="#ffe4a8" font-size="7.0" text-anchor="middle">BURGAGE ROW</text>

        <!-- Merchants' Guildhall / Courtyard Flats -->
        <rect x="308" y="106" width="84" height="80" fill="#7f6c52" stroke="#ffe8a3" stroke-width="1.5"/>
        <polygon points="300,106 350,70 400,106" fill="#c49c3d" stroke="#fff2cf" stroke-width="1.5"/>
        <text x="350" y="144" fill="#fff7e6" font-size="7.8" font-weight="800" text-anchor="middle">MERCHANTS'</text>
        <text x="350" y="156" fill="#ffe8a3" font-size="7.6" font-weight="800" text-anchor="middle">GUILDHALL</text>
        <text x="310" y="204" fill="#9df0be" font-size="8.0" font-weight="800" text-anchor="middle">+84.5 m UPPER GUILD SHELF (+6.0 m ABOVE MARKET)</text>

        <!-- 4.5 m RT-3 Military Fire-Walk & Arch G5 Water-Stair -->
        <rect x="444" y="76" width="38" height="110" fill="#bfb5a2" stroke="#181c20" stroke-width="1.6"/>
        <path d="M 452 186 L 452 146 A 11 11 0 0 1 474 146 L 474 186 Z" fill="#16222b" stroke="#ffd875"/>
        <text x="463" y="68" fill="#ffd875" font-size="8.2" font-weight="800" text-anchor="middle">ARCH G5</text>
        <text x="419" y="178" fill="#c9d49c" font-size="6.8" font-weight="800" text-anchor="middle">4.5m WALK</text>

        <!-- Twin +4C Geothermal Water-Stair Cascade -->
        <polyline points="635,104 558,104 456,182 184,182 128,252" fill="none" stroke="#35d4e8" stroke-width="3.6" stroke-dasharray="6 3"/>
        <text x="580" y="96" fill="#7ef4ff" font-size="8.0" font-weight="800" text-anchor="middle">WIND DISTRICT (+102 m)</text>
        <text x="560" y="152" fill="#7ef4ff" font-size="7.6" font-weight="800" text-anchor="middle">TWIN +4°C</text>
        <text x="560" y="162" fill="#7ef4ff" font-size="7.6" font-weight="800" text-anchor="middle">CASCADES</text>

        <!-- Underground Layer 2 SEW-MKT-N -->
        <polyline points="350,186 350,224 220,224 198,274 90,284" fill="none" stroke="#e06cc2" stroke-width="2.8" stroke-dasharray="5 3"/>
        <circle cx="90" cy="284" r="14" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="90" y="287" fill="#7ef4ff" font-size="6.8" font-weight="800" text-anchor="middle">SEW-C</text>
        <text x="290" y="242" fill="#f5a6e0" font-size="7.4" font-weight="800" text-anchor="middle">L2 SEW-MKT-N LATERAL VAULT (2.6%)</text>

        <rect x="18" y="334" width="624" height="44" rx="5" fill="#18242e" stroke="#2e485c"/>
        <text x="330" y="352" fill="#9df0be" font-size="9.0" font-weight="800" text-anchor="middle">D8 HOUSING PROGRESS: 78 HOUSEHOLDS (+390 RES) ADDED ON BLOCK 1 → ~500 / 1,500 RES HOUSED!</text>
        <text x="330" y="368" fill="#d8e6ed" font-size="8.2" text-anchor="middle">Zero mansions: honest 3-story timber-over-stone burgage rows + Guildhall + Zenithar Shrine + 4.5 m RT-3 fire-walk.</text>
      </svg>
    </div>
  </section>

  <!-- PANEL 3: ASSET #05 MANIFEST TABLE -->
  <section class="card" style="grid-column: 1 / 3">
    <div class="chdr">
      <span class="t">3 · North Guild Terrace Manifest (7 Civic &amp; Residential Blocks · 78 Households · UE5 cm Coordinates)</span>
      <span class="s">Saved in state/asset_library.json · 100% Owned Fab Packs (Medieval Fantasy City Kit + Abandoned Temple + Sewers Kit)</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th style="width:10%">ID</th><th style="width:24%">Structure / Block</th><th style="width:18%">Scale &amp; Residents</th><th style="width:11%">Dims (m)</th><th style="width:13%">UE5 cm</th><th style="width:24%">Role &amp; Infrastructure Link</th></tr></thead>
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

const S = 3.35;
const cxSu = 492.0, cySu = 200.0;
const mx = suX => (suX - cxSu) * 1.2 * S;
const my = suY => -(suY - cySu) * 1.2 * S;
const polyStr = pts => pts.map(p => `${mx(p[0]).toFixed(1)},${my(p[1]).toFixed(1)}`).join(' ');

el('rect', { x: -365, y: -165, width: 730, height: 330, fill: '#171f26' });

// +84.5 m Graded Shelf Polygon
el('polygon', { points: polyStr([[414,179],[586,182],[596,214],[484,220],[414,232]]), fill: '#242e37', stroke: '#4c5e6c', 'stroke-width': 1.4 });

// RT-3 North Divider Wall + G5 Gate
el('polyline', { points: polyStr([[410,233],[484,220],[598,214]]), fill: 'none', stroke: '#d6ccb8', 'stroke-width': 8 });
el('rect', { x: mx(484.4)-26, y: my(220)-10, width: 52, height: 20, rx: 3, fill: '#bfb5a2', stroke: '#fff', 'stroke-width': 1.5 });
el('text', { x: mx(484.4), y: my(220)+3, fill: '#111', 'font-size': 8.5, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'ARCH G5';

// RT-2 South Cold-Cellar Scarp Wall
el('line', { x1: mx(412), y1: my(178), x2: mx(468), y2: my(178), stroke: '#b8944a', 'stroke-width': 7 });
el('line', { x1: mx(487), y1: my(178), x2: mx(590), y2: my(182), stroke: '#b8944a', 'stroke-width': 7 });

// Walks & East Courtyard
[...A.infra.balustrade_walks_su, ...A.infra.divider_firewalk_su].forEach(w => {
  el('polyline', { points: polyStr(w.pts), fill: 'none', stroke: '#8c997d', 'stroke-width': 10, 'stroke-linecap': 'round', opacity: 0.55 });
  el('polyline', { points: polyStr(w.pts), fill: 'none', stroke: '#d4e2ba', 'stroke-width': 1.3, 'stroke-dasharray': '4 3' });
});
el('polygon', { points: polyStr(A.infra.east_courtyard_su), fill: 'rgba(210,200,175,0.22)', stroke: '#c4ba9e', 'stroke-dasharray': '4 2' });
el('text', { x: mx(532), y: my(198)+3, fill: '#d8cfb8', 'font-size': 7.5, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'EAST GUILD COURTYARD (SHARED CISTERN & ASH BIN)';

// 12.8 m Central Water-Stair & Twin +4C Cascades
const ws = A.infra.water_stair;
const wsW = ws.width_m * S;
el('polyline', { points: polyStr(ws.pts_su), fill: 'none', stroke: '#22201a', 'stroke-width': wsW + 4 });
el('polyline', { points: polyStr(ws.pts_su), fill: 'none', stroke: '#e2d8c3', 'stroke-width': wsW });
// Twin cyan geothermal cascade flumes along edges
[-wsW*0.38, wsW*0.38].forEach(off => {
  const shifted = ws.pts_su.map(p => `${(mx(p[0])+off).toFixed(1)},${my(p[1]).toFixed(1)}`).join(' ');
  el('polyline', { points: shifted, fill: 'none', stroke: '#35d4e8', 'stroke-width': 4.5 });
});
el('text', { x: mx(481), y: my(198)+3, fill: '#0b1820', 'font-size': 7.6, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = '12.8m WATER-STAIR';

// Buildings
A.buildings.forEach(b => {
  const x = mx(b.world_su[0]), y = my(b.world_su[1]), w = b.w_m * S, d = b.d_m * S;
  const g = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 3, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': 1.8 }, g);
  el('line', { x1: -w/2 + 5, y1: 0, x2: w/2 - 5, y2: 0, stroke: b.roof_hex, 'stroke-width': 2.2 }, g);
  el('text', { y: 3, fill: '#fff8e6', 'font-size': 7.8, 'font-weight': 800, 'text-anchor': 'middle', stroke: '#0c1116', 'stroke-width': 2.0, 'paint-order': 'stroke' }, g).textContent = b.id;
});

// Fire party walls + SP-06N
A.infra.fire_party_walls_su.forEach(fw => el('line', { x1: mx(fw[0][0]), y1: my(fw[0][1]), x2: mx(fw[1][0]), y2: my(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 2.4 }));
el('circle', { cx: mx(A.infra.sp_06n.xy[0]), cy: my(A.infra.sp_06n.xy[1]), r: 6, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 1.5 });
el('text', { x: mx(A.infra.sp_06n.xy[0]), y: my(A.infra.sp_06n.xy[1]) - 9, fill: '#7ef4ff', 'font-size': 7.2, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'SP-06N';

document.getElementById('bBody').innerHTML = A.buildings.map(b => `
  <tr>
    <td><span style="display:inline-block;width:8px;height:8px;background:${b.fill_hex};border:1px solid ${b.stroke_hex};border-radius:2px;margin-right:4px"></span><b style="color:${b.kind==='guildhall'?'#ffd875':'#7ef4ff'}">${b.id}</b></td>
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
    build_north_terrace_asset()


if __name__ == "__main__":
    main()
