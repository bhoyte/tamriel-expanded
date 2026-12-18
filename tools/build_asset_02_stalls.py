"""Generate Asset #02 (WR_MKT_02_MarketStalls_Cluster) Registry Entry & Lightweight 2D Architectural Spec Sheet.

Fab-First Workflow: NO custom 3D .obj generation (100% kitbashed from user's on-disk
'Medieval Fantasy City Kit' by LAYA DESIGN). Generates exact UE5 cm placement instances for
36 permanent daily stalls (4 guild quadrants x 9 stalls) + 12 Loredas Market-Day overflow pitch sockets
around WR_MKT_01_GreatConduitWell on #5 Grand Market Square, updates state/asset_library.json,
and outputs a crisp 2D architectural spec sheet HTML.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"

CX_SU, CY_SU = 477.2, 143.5
Z_M = 76.5
M_PER_SU = 1.20


def build_stalls_asset() -> dict:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))

    quadrants = [
        {
            "id": "Q-NW", "name": "NW · Produce, Bread & Herbs (Carlotta's Row)",
            "sx": -1, "sy": 1, "awning_hex": "#4a7fa3", "stripe_hex": "#e8dec8",
            "fab_tint": "MI_StallAwning_WhiterunBlue",
            "logic": "Wind-sheltered leeward of #10 Belethor's Arcade, sunlit SSE face, steps from West/G4 approach.",
        },
        {
            "id": "Q-NE", "name": "NE · Fine Wool, Jewelry & Imports (Fralia's Row)",
            "sx": 1, "sy": 1, "awning_hex": "#9c4242", "stripe_hex": "#eadcc4",
            "fab_tint": "MI_StallAwning_BurgundyCream",
            "logic": "Greets Wind District nobles stepping down G5 Water Stair & guests exiting #6 Bannered Mare.",
        },
        {
            "id": "Q-SW", "name": "SW · Dressed Meats, Venison, Fish & Cheese (Anoriath's Row)",
            "sx": -1, "sy": -1, "awning_hex": "#b86b35", "stripe_hex": "#e3cfa8",
            "fab_tint": "MI_StallAwning_OchreRust",
            "logic": "Closest to YD-MKT unloading bay & storm-drain washdown slope; downwind of cloth & inn benches.",
        },
        {
            "id": "Q-SE", "name": "SE · Pottery, Leather, Baskets & Ironware",
            "sx": 1, "sy": -1, "awning_hex": "#547858", "stripe_hex": "#dfd5be",
            "fab_tint": "MI_StallAwning_ForestLinen",
            "logic": "Downwind durable household-goods quadrant linking #8 Arcadia's Corner to #6 Bannered Mare.",
        },
    ]

    x_cols_m = [8.0, 11.6, 15.2]   # 3 shoulder-to-shoulder stalls (3.2 m W + 0.4 m post clearance)
    y_rows_m = [6.6, 10.4, 16.2]   # Row 1 (Winter Core) + 1.6 m alley + Row 2 + 3.6 m customer aisle + Row 3
    y_overflow_m = 20.6            # Loredas Market-Day pop-up cobble post-sockets (3 per quadrant = 12)

    stalls: list[dict] = []
    overflow_sockets: list[dict] = []

    for q in quadrants:
        for r_idx, ym in enumerate(y_rows_m):
            for c_idx, xm in enumerate(x_cols_m):
                dx_m = q["sx"] * xm
                dy_m = q["sy"] * ym
                wx_su = round(CX_SU + dx_m / M_PER_SU, 2)
                wy_su = round(CY_SU + dy_m / M_PER_SU, 2)
                # Row 1 faces Well/E-W axis; Row 2 faces outward into 3.6 m aisle; Row 3 faces inward into 3.6 m aisle
                face_north = (q["sy"] == 1 and r_idx == 1) or (q["sy"] == -1 and r_idx in (0, 2))
                rot_deg = 0.0 if face_north else 180.0
                stalls.append({
                    "id": f"{q['id']}-R{r_idx+1}C{c_idx+1}",
                    "quadrant": q["id"],
                    "winter_active": (r_idx == 0),  # 12 innermost stalls hugging the steaming Well stay open at -15C!
                    "w_m": 3.2, "d_m": 2.2, "h_m": 2.7,
                    "dx_m": dx_m, "dy_m": dy_m,
                    "world_su": [wx_su, wy_su],
                    "ue5_cm": [round(wx_su * M_PER_SU * 100), round(wy_su * M_PER_SU * 100), round(Z_M * 100)],
                    "rot_deg": rot_deg,
                    "awning_hex": q["awning_hex"],
                    "stripe_hex": q["stripe_hex"],
                    "fab_tint": q["fab_tint"],
                })
        for c_idx, xm in enumerate(x_cols_m):
            dx_m = q["sx"] * xm
            dy_m = q["sy"] * y_overflow_m
            wx_su = round(CX_SU + dx_m / M_PER_SU, 2)
            wy_su = round(CY_SU + dy_m / M_PER_SU, 2)
            overflow_sockets.append({
                "id": f"{q['id']}-OVF{c_idx+1}",
                "quadrant": q["id"],
                "w_m": 3.2, "d_m": 2.2,
                "dx_m": dx_m, "dy_m": dy_m,
                "world_su": [wx_su, wy_su],
                "ue5_cm": [round(wx_su * M_PER_SU * 100), round(wy_su * M_PER_SU * 100), round(Z_M * 100)],
            })

    asset_spec = {
        "id": "WR_MKT_02_MarketStalls_Cluster",
        "name": "Grand Market Open-Air Stalls (36 Daily + 12 Loredas Pitches)",
        "landmark_anchor": "#5 · Grand Market Square (4 Guild Quadrants)",
        "district": "D8",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "world_su": [CX_SU, CY_SU],
        "world_m": [round(CX_SU * M_PER_SU, 1), round(CY_SU * M_PER_SU, 1), Z_M],
        "ue5_cm": [round(CX_SU * M_PER_SU * 100), round(CY_SU * M_PER_SU * 100), round(Z_M * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "quadrant_cluster",
            "daily_stall_count": len(stalls),
            "loredas_overflow_sockets": len(overflow_sockets),
            "winter_heated_core_count": sum(1 for s in stalls if s["winter_active"]),
            "single_stall_m": [3.2, 2.2, 2.7],
            "outer_daily_span_m": [33.6, 34.6],
            "outer_peak_span_m": [33.6, 43.4],
            "well_clear_apron_dia_m": 18.0,
            "north_sightline_corridor_m": 12.8,
            "east_west_corridor_m": 11.0,
            "customer_aisle_m": 3.6,
            "rear_service_alley_m": 1.6,
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "None (100% covered by owned Fab pack!)",
            "kitbash_notes": "Spawn 2-3 wooden market stall prefabs from Medieval Fantasy City Kit (3.2 x 2.2 x 2.7 m) with barrels, crates, grain sacks & wicker baskets; apply 4 cloth awning Material Instances (Whiterun Blue NW, Burgundy NE, Ochre SW, Forest Linen SE); recess 12 outer square stone post-sockets in the cobbles for Loredas farm overflow.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_MKT_02_MarketStalls_Spec.html",
        "quadrants": quadrants,
        "stalls": stalls,
        "overflow_sockets": overflow_sockets,
    }

    # Upsert into state/asset_library.json cleanly
    lib["updated"] = "2026-12-16"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] != asset_spec["id"]] + [asset_spec]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    # Write lightweight 2D Architectural Spec Sheet HTML (zero custom 3D mesh generation!)
    LIB_DIR.mkdir(parents=True, exist_ok=True)
    spec_html = SPEC_HTML.replace("__SPEC_JSON__", json.dumps(asset_spec, separators=(",", ":")))
    out_html = LIB_DIR / "WR_MKT_02_MarketStalls_Spec.html"
    out_html.write_text(spec_html, encoding="utf-8")
    print(f"Updated {LIB_JSON} with {asset_spec['id']} ({len(stalls)} daily stalls + {len(overflow_sockets)} Loredas sockets)")
    print(f"Wrote {out_html}")
    return asset_spec


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #02 Spec Sheet · WR_MKT_02_MarketStalls_Cluster</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 52px 1.25fr 0.95fr; grid-template-columns: 1.15fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 15.8px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #16261d; border: 1px solid var(--green); color: #8ef0b4; padding: 4px 10px; border-radius: 5px; font-size: 10.5px; font-weight: 700; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 7px; display: flex; flex-direction: column; overflow: hidden; }
  .chdr { background: #11181e; border-bottom: 1px solid var(--border); padding: 6px 12px; display: flex; justify-content: space-between; align-items: center; }
  .chdr .t { font-size: 10.4px; font-weight: 800; color: var(--cyan); letter-spacing: 0.1em; text-transform: uppercase; }
  .chdr .s { font-size: 9.8px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .pad { padding: 10px 14px; flex-direction: column; align-items: stretch; justify-content: flex-start; gap: 7px; overflow-y: auto; }
  .kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
  .kpi { background: var(--panel2); border: 1px solid var(--border); border-radius: 5px; padding: 6px 8px; }
  .kpi .v { font-size: 13.5px; font-weight: 800; color: #fff5dd; }
  .kpi .l { font-size: 9.1px; color: var(--muted); margin-top: 1px; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 10.2px; }
  .tbl th { text-align: left; padding: 4.5px 7px; background: #18232c; color: var(--accent); font-size: 9.0px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 4.5px 7px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.3; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #02</span>
      <h1>WR_MKT_02_MarketStalls_Cluster — 36 Daily Stalls + 12 Loredas Pitches (4 Guild Quadrants)</h1>
    </div>
    <span class="badge">PLACED ON LAYER 4 · 100% FAB KITBASH (MEDIEVAL FANTASY CITY KIT)</span>
  </header>

  <!-- PANEL 1: TRUE-SCALE OVERHEAD MARKET PLANIMETRY -->
  <section class="card">
    <div class="chdr">
      <span class="t">1 · Overhead Planimetry (4 Guild Quadrants Around Great Conduit-Well)</span>
      <span class="s">33.6 × 34.6 m Daily Core · 33.6 × 43.4 m Market-Day Peak · 4 Open Cardinal Axes</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-290 -215 580 430"></svg>
    </div>
  </section>

  <!-- PANEL 2: SINGLE STALL ANATOMY & SEASONAL CONTRACTION -->
  <section class="card">
    <div class="chdr">
      <span class="t">2 · Standard Timber Stall Section (3.2 × 2.2 × 2.7 m) &amp; Winter Contraction</span>
      <span class="s">1.75 m Human Scale · Cobble Wind-Sockets · 3.6 m Customer Aisle · 1.6 m Service Alley</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 660 410">
        <rect x="0" y="0" width="660" height="410" fill="#13191f"/>
        <!-- TOP HALF: Back-to-Back Stall Row + 1.6 m Rear Service Alley + 3.6 m Customer Aisle -->
        <text x="330" y="24" fill="#ffd875" font-size="11" font-weight="800" text-anchor="middle">CROSS-SECTION: SERVICE ALLEY (1.6 m) · BACK-TO-BACK STALLS · SHOPPER AISLE (3.6 m)</text>
        <rect x="20" y="182" width="620" height="16" fill="#2c333b" stroke="#6d7882"/>
        <!-- Left Stall (Row 1) -->
        <rect x="78" y="138" width="96" height="44" fill="#7c542e" stroke="#e6c48a" stroke-width="1.4"/>
        <polygon points="66,94 184,112 184,118 66,100" fill="#4a7fa3" stroke="#e8dec8" stroke-width="1.4"/>
        <line x1="82" y1="98" x2="82" y2="182" stroke="#5e3e1e" stroke-width="5"/>
        <line x1="170" y1="112" x2="170" y2="182" stroke="#5e3e1e" stroke-width="5"/>
        <rect x="76" y="182" width="12" height="10" fill="#98a2ab"/>
        <rect x="164" y="182" width="12" height="10" fill="#98a2ab"/>
        <text x="126" y="164" fill="#fff5de" font-size="9" font-weight="800" text-anchor="middle">ROW 1 (WINTER CORE)</text>
        <!-- Rear Merchant Service Alley (1.6 m) with crates & compost basket -->
        <rect x="194" y="156" width="24" height="26" fill="#9c7244" stroke="#e6c48a"/>
        <rect x="224" y="164" width="20" height="18" fill="#58b882" stroke="#c8f7d9"/>
        <text x="218" y="142" fill="#9df0be" font-size="8.6" font-weight="800" text-anchor="middle">1.6 m SERVICE ALLEY</text>
        <text x="218" y="152" fill="#b8d0dc" font-size="7.8" text-anchor="middle">Crates + 03:00 Compost</text>
        <!-- Middle Stall (Row 2) -->
        <rect x="262" y="138" width="96" height="44" fill="#7c542e" stroke="#e6c48a" stroke-width="1.4"/>
        <polygon points="254,112 372,94 372,100 254,118" fill="#4a7fa3" stroke="#e8dec8" stroke-width="1.4"/>
        <line x1="266" y1="112" x2="266" y2="182" stroke="#5e3e1e" stroke-width="5"/>
        <line x1="354" y1="98" x2="354" y2="182" stroke="#5e3e1e" stroke-width="5"/>
        <text x="310" y="164" fill="#fff5de" font-size="9" font-weight="800" text-anchor="middle">ROW 2 (2.2 m D)</text>
        <!-- 3.6 m Customer Aisle w/ 1.75 m Human + 1.2 m Handcart -->
        <g fill="#f0b84a">
          <circle cx="408" cy="116" r="6.5"/>
          <path d="M 401 124 L 415 124 L 417 154 L 412 154 L 412 182 L 407 182 L 407 156 L 403 182 L 398 182 L 400 154 Z"/>
        </g>
        <rect x="444" y="148" width="52" height="22" rx="2" fill="#8a6238" stroke="#ffd875" stroke-width="1.3"/>
        <circle cx="468" cy="174" r="9" fill="none" stroke="#ffd875" stroke-width="2"/>
        <text x="454" y="96" fill="#7ef4ff" font-size="9.2" font-weight="800" text-anchor="middle">3.6 m CUSTOMER &amp; FIRE-BUCKET AISLE</text>
        <text x="454" y="108" fill="#cfe0e8" font-size="8.2" text-anchor="middle">Fits 2 passing handcarts + 1.75 m Nord shoppers</text>
        <!-- Right Stall (Row 3) -->
        <rect x="530" y="138" width="96" height="44" fill="#7c542e" stroke="#e6c48a" stroke-width="1.4"/>
        <polygon points="518,94 636,112 636,118 518,100" fill="#4a7fa3" stroke="#e8dec8" stroke-width="1.4"/>
        <line x1="534" y1="98" x2="534" y2="182" stroke="#5e3e1e" stroke-width="5"/>
        <line x1="622" y1="112" x2="622" y2="182" stroke="#5e3e1e" stroke-width="5"/>
        <text x="578" y="164" fill="#fff5de" font-size="9" font-weight="800" text-anchor="middle">ROW 3 (2.7 m H)</text>
        <text x="126" y="210" fill="#98a8b2" font-size="8.2" text-anchor="middle">Recessed stone wind-anchor sockets in cobbles</text>

        <!-- BOTTOM HALF: 3-SEASON CAPACITY PULSE -->
        <line x1="20" y1="226" x2="640" y2="226" stroke="#2c3a46"/>
        <text x="330" y="248" fill="#7ef4ff" font-size="10.8" font-weight="800" text-anchor="middle">SEASONAL &amp; WEEKLY MARKET PULSE (10,000 RESIDENTS · 60°N CLIMATE)</text>
        <rect x="26" y="264" width="192" height="124" rx="6" fill="#18242e" stroke="#4a7fa3" stroke-width="1.5"/>
        <text x="122" y="286" fill="#7ef4ff" font-size="11" font-weight="800" text-anchor="middle">DEEP WINTER (−15°C)</text>
        <text x="122" y="310" fill="#fff5de" font-size="18" font-weight="800" text-anchor="middle">12 Inner Stalls</text>
        <text x="122" y="330" fill="#cfe0e8" font-size="9" text-anchor="middle">Row 1 hugs the steaming +6–8°C Well</text>
        <text x="122" y="344" fill="#cfe0e8" font-size="9" text-anchor="middle">with wool wind-curtains &amp; foot-braziers;</text>
        <text x="122" y="358" fill="#9df0be" font-size="9" text-anchor="middle">other 24 shift into Winter Hall &amp; Arcade.</text>

        <rect x="234" y="264" width="192" height="124" rx="6" fill="#1c261f" stroke="#58b882" stroke-width="1.5"/>
        <text x="330" y="286" fill="#7de0a5" font-size="11" font-weight="800" text-anchor="middle">WEEKDAY (SPRING–FALL)</text>
        <text x="330" y="310" fill="#fff5de" font-size="18" font-weight="800" text-anchor="middle">36 Daily Stalls</text>
        <text x="330" y="330" fill="#cfe0e8" font-size="9" text-anchor="middle">4 Guild Quadrants × 9 stalls (~115 m</text>
        <text x="330" y="344" fill="#cfe0e8" font-size="9" text-anchor="middle">counter frontage) handling ~700 daily</text>
        <text x="330" y="358" fill="#ffd875" font-size="9" text-anchor="middle">open-air trips (+30 shops/indoor hall).</text>

        <rect x="442" y="264" width="192" height="124" rx="6" fill="#292116" stroke="#f0b84a" stroke-width="1.5"/>
        <text x="538" y="286" fill="#ffd875" font-size="11" font-weight="800" text-anchor="middle">LOREDAS MARKET DAY</text>
        <text x="538" y="310" fill="#fff5de" font-size="18" font-weight="800" text-anchor="middle">48 Peak Stalls</text>
        <text x="538" y="330" fill="#cfe0e8" font-size="9" text-anchor="middle">+12 outer cobble sockets fill with tundra</text>
        <text x="538" y="344" fill="#cfe0e8" font-size="9" text-anchor="middle">farm trestles (~2,000 peak open-air trips;</text>
        <text x="538" y="358" fill="#ffaa6e" font-size="9" text-anchor="middle">~78 total inner retail points!).</text>
      </svg>
    </div>
  </section>

  <!-- PANEL 3: 4 GUILD QUADRANTS BREAKDOWN -->
  <section class="card">
    <div class="chdr">
      <span class="t">3 · Four Guild Quadrants &amp; Environmental / Lore Justification</span>
      <span class="s">Sun, WNW Wind, Nightly Washdown &amp; Canonical Merchants</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th>Quadrant</th><th>Count</th><th>Fab Awning Material Instance</th><th>Why It Sits Here (Layers 1–4)</th></tr></thead>
        <tbody id="quadBody"></tbody>
      </table>
    </div>
  </section>

  <!-- PANEL 4: FAB-FIRST KITBASH SPEC & UE5 MANIFEST -->
  <section class="card">
    <div class="chdr">
      <span class="t">4 · Fab-First Kitbash Recipe (Zero Custom 3D Generation Needed!)</span>
      <span class="s">Uses Owned 'Medieval Fantasy City Kit' Already On Disk (1.13 GB)</span>
    </div>
    <div class="cbody pad">
      <div class="kpi-row">
        <div class="kpi"><div class="v" style="color:#ffd875">36 + 12</div><div class="l">Daily + Loredas Stalls</div></div>
        <div class="kpi"><div class="v" style="color:#7ef4ff">12 Winter</div><div class="l">Heated Inner Core</div></div>
        <div class="kpi"><div class="v" style="color:#58b882">115.2 m</div><div class="l">Daily Counter Length</div></div>
        <div class="kpi"><div class="v" style="color:#ffaa6e">0 Custom</div><div class="l">100% Owned Fab Kit</div></div>
      </div>
      <div style="background:#18242e;border:1px solid #2e485c;border-radius:6px;padding:9px 11px;font-size:10.4px;color:#d8e9f2;line-height:1.45">
        <b style="color:#7ef4ff">Primary Owned Pack:</b> <b>Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)</b><br/>
        • Reuse the pack's striped timber stall meshes (<code>3.2 × 2.2 × 2.7 m</code>) + barrels, grain sacks, clay pots &amp; crates.<br/>
        • Create 4 simple tint Material Instances (<code>Whiterun Blue</code>, <code>Burgundy</code>, <code>Ochre</code>, <code>Forest Linen</code>) for the 4 quadrants.<br/>
        • Exact centimeter transforms for all <b>36 stalls + 12 outer cobble sockets</b> are saved in <code>state/asset_library.json</code>!
      </div>
    </div>
  </section>
</div>

<script>
const A = __SPEC_JSON__;
const svg = document.getElementById('planSvg');
const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs = {}, p = svg) { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); p.appendChild(n); return n; }

const S = 7.8; // 7.8 px per meter (43.4 m -> 338 px tall)
el('rect', { x: -290, y: -215, width: 580, height: 430, fill: '#171f26' });
// Outer 72 m dia. PLZ-MKT flagstone plaza reference ring
el('circle', { cx: 0, cy: 0, r: 36 * S, fill: '#222b33', stroke: '#3c4a56', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' });
// Clear 4 cardinal axes shading
el('rect', { x: -6.4 * S, y: -200, width: 12.8 * S, height: 400, fill: 'rgba(240,184,74,0.06)' });
el('rect', { x: -250, y: -5.5 * S, width: 500, height: 11.0 * S, fill: 'rgba(240,184,74,0.06)' });
// 18 m dia. Open Well Apron ring
el('circle', { cx: 0, cy: 0, r: 9.0 * S, fill: 'rgba(53,212,232,0.07)', stroke: '#35d4e8', 'stroke-width': 1.2, 'stroke-dasharray': '5 3' });
// Placed Asset #01 Great Conduit-Well (8.4 m dia.)
el('circle', { cx: 0, cy: 0, r: 4.2 * S, fill: '#dfd5bf', stroke: '#1b1812', 'stroke-width': 2 });
el('circle', { cx: 0, cy: 0, r: 3.4 * S, fill: 'none', stroke: '#4c5761', 'stroke-width': 2.2, 'stroke-dasharray': '3 2.5' });
el('circle', { cx: 0, cy: 0, r: 1.6 * S, fill: '#a8a090', stroke: '#1b1812', 'stroke-width': 1.4 });
el('circle', { cx: 0, cy: 0, r: 1.05 * S, fill: '#1f5a78', stroke: '#8c9aa6', 'stroke-width': 1.2 });
el('line', { x1: 0, y1: -1.7 * S, x2: 0, y2: 1.7 * S, stroke: '#7c522c', 'stroke-width': 3.5 });

// 12 Loredas Overflow Cobble Sockets
A.overflow_sockets.forEach(o => {
  const x = o.dx_m * S, y = -o.dy_m * S, w = o.w_m * S, d = o.d_m * S;
  el('rect', { x: x - w/2, y: y - d/2, width: w, height: d, rx: 1.5, fill: 'rgba(216,204,176,0.12)', stroke: '#a89f8c', 'stroke-width': 1.2, 'stroke-dasharray': '3 2.5' });
});

// 36 Permanent Daily Timber Stalls (4 Guild Quadrants)
A.stalls.forEach(st => {
  const x = st.dx_m * S, y = -st.dy_m * S, w = st.w_m * S, d = st.d_m * S;
  const g = el('g', { transform: `translate(${x},${y})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 1.5, fill: st.awning_hex, stroke: st.winter_active ? '#7ef4ff' : '#1b1812', 'stroke-width': st.winter_active ? 1.8 : 1.3 });
  // Striped canvas awning ticks!
  for (let sx = -w/2 + 4; sx < w/2 - 2; sx += 5.5) el('line', { x1: sx, y1: -d/2 + 1, x2: sx, y2: d/2 - 1, stroke: st.stripe_hex, 'stroke-width': 1.8, opacity: 0.78 }, g);
});

// Directional Axis & Sightline Callouts
const lbls = [
  { x: 0, y: -195, txt: '↑ OPEN 12.8 m CEREMONIAL AXIS TO G5 WATER STAIR & DRAGONSREACH ↑', col: '#ffd875' },
  { x: 0, y: 204, txt: '↓ OPEN SUPPLY LANE FROM YD-MKT (SOUTH GATE G2 HANDCARTS) ↓', col: '#ffaa6e' },
  { x: -206, y: 3, txt: '← #10 BELETHOR', col: '#d8e6ed' },
  { x: 208, y: 3, txt: '#6 BANNERED MARE →', col: '#d8e6ed' },
  { x: -162, y: -182, txt: 'NW: PRODUCE (CARLOTTA)', col: '#8ac8f0' },
  { x: 162, y: -182, txt: 'NE: WOOL & JEWELRY (FRALIA)', col: '#f29999' },
  { x: -162, y: 184, txt: 'SW: MEATS & CHEESE (ANORIATH)', col: '#f2b179' },
  { x: 162, y: 184, txt: 'SE: HOUSEWARES & POTTERY', col: '#95dba0' },
];
lbls.forEach(l => el('text', { x: l.x, y: l.y, fill: l.col, 'font-size': 9.2, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = l.txt);
el('text', { x: 0, y: -182, fill: '#7ef4ff', 'font-size': 8.2, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = 'CYAN BORDER = 12 WINTER-ACTIVE STALLS (18 m Ø WELL APRON)';

document.getElementById('quadBody').innerHTML = A.quadrants.map(q => `
  <tr>
    <td><span style="display:inline-block;width:10px;height:10px;background:${q.awning_hex};border:1px solid ${q.stripe_hex};border-radius:2px;margin-right:5px;vertical-align:middle"></span><b>${q.name}</b></td>
    <td style="font-weight:700;color:#ffd875">9 + 3</td>
    <td><code style="color:#9df0be">${q.fab_tint}</code></td>
    <td>${q.logic}</td>
  </tr>
`).join('');
</script>
</body>
</html>
"""


def main() -> None:
    build_stalls_asset()


if __name__ == "__main__":
    main()
