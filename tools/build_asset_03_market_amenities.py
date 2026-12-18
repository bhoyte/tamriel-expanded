"""Generate Asset #03 (WR_MKT_03_MunicipalAmenities_Ring) Registry Entry & Lightweight 2D Spec Sheet.

Fab-First Workflow: NO custom 3D .obj generation (100% kitbashed from user's owned
'Medieval Fantasy City Kit' + 'Sewers Modular Kit' by LAYA DESIGN).
Places the 6 essential municipal market infrastructure amenities around #5 Market Square BEFORE
any private businesses (#10 Belethor, #8 Arcadia, #6 Bannered Mare):
  1. MKT-WEIGH     : Municipal Weigh-House, Toll-Vault, Watch Booth & Fire-Bell (14 x 10 m) at South Portal
  2. MKT-HALL      : Covered Winter Market Hall / Shambles (26 x 13 m, 18-22 indoor winter stalls + awning loft)
  3. MKT-LATRINE   : Public Flushing Latrines / Necessarium (10 x 6 m, SE downwind, flushed by Well overflow -> L2 sewer)
  4. MKT-VAULTS-W/E: 6 Arched Cold-Cellars, Sawdust Ice-Vaults & Fire-Engine Bays carved into shifted RT-2 North Scarp
  5. MKT-SERVICE   : YD-MKT Handcart Park, Mule Hitching-Rail & Screened 03:00 Compost Compound (34 x 16 m)
  6. Crowned 1.5% south-sloping stone terrace floor & washdown storm gullies tied to Layer 2 & shifted Layer 3 RT-2.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"
L3_H16 = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"

CX_SU, CY_SU = 477.2, 143.5
Z_M = 78.5
M_PER_SU = 1.20


def build_amenities_asset() -> dict:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))

    # Exact true-scale architectural placements around #5 Market Square (1.20 m/su):
    # Stalls span x: [463.2 .. 491.2], y: [125.4 .. 161.6] (with Loredas sockets at y=126.3 / 160.7)
    # Shifted Layer 3 RT-2 North Scarp runs cleanly along y = 178.0!
    structures = [
        {
            "id": "MKT-WEIGH",
            "name": "Municipal Weigh-House, Toll-Vault, Watch Booth & Fire-Bell",
            "kind": "weigh_house",
            "world_su": [484.0, 114.5],
            "w_m": 14.0, "d_m": 10.0, "h_m": 9.5, "rot_deg": 0.0,
            "fill_hex": "#b88a4a", "stroke_hex": "#fff2cf",
            "fab_packs": "Medieval Fantasy City Kit (stone arch ground floor + timber upper ledger office + bell turret)",
            "role": "Flanks the 7.7 m South Supply Portal between YD-MKT and the 36 stalls so 100% of incoming handcarts pass calibrated Jarl's beam-scales & stallage tax booth. Roof turret carries Market Fire-Bell; ground flank holds 4-6 guard Watch Booth & pillory.",
        },
        {
            "id": "MKT-HALL",
            "name": "Covered Winter Market Hall / Shambles (18–22 Indoor Stalls + Awning Loft)",
            "kind": "winter_hall",
            "world_su": [461.0, 114.5],
            "w_m": 26.0, "d_m": 13.0, "h_m": 8.5, "rot_deg": 0.0,
            "fill_hex": "#8c6442", "stroke_hex": "#f2d8a8",
            "fab_packs": "Medieval Fantasy City Kit (open-arched timber market hall + pitched shingle roof + removable oak shutters)",
            "role": "Houses the 24 winter-displaced stallkeepers during Whiterun's 5-month -15C winter (18-22 indoor stalls w/ central charcoal braziers & stone washdown floor). Upper loft stores folded sailcloth awnings & trestle boards overnight!",
        },
        {
            "id": "MKT-LATRINE",
            "name": "Public Flushing Latrines (Necessarium · Well-Overflow Flushed)",
            "kind": "latrine",
            "world_su": [500.5, 115.5],
            "w_m": 10.0, "d_m": 6.0, "h_m": 4.2, "rot_deg": 0.0,
            "fill_hex": "#527a8a", "stroke_hex": "#9ef4ff",
            "fab_packs": "Medieval Fantasy City Kit (stone shell) + Sewers Modular Kit (vaulted flushing channel & iron grates)",
            "role": "Serves 2,000-5,000 daily/Market-Day visitors on the SE downwind edge (clear of #8 Arcadia's lot)—continuously flushed by the Great Conduit-Well's ~1.2 L/s overflow straight into Layer 2's vaulted storm/sewer trunk; gong-farmers service its vault at 03:00 AM.",
        },
        {
            "id": "MKT-VAULTS-W",
            "name": "RT-2 West Arched Cold-Cellars & Sawdust Ice-Vaults (3 Vault Bays)",
            "kind": "cold_vault",
            "world_su": [459.5, 174.5],
            "w_m": 21.0, "d_m": 7.5, "h_m": 4.8, "rot_deg": 0.0,
            "fill_hex": "#6a7582", "stroke_hex": "#d6e6f2",
            "fab_packs": "Sewers Modular Kit (stone barrel vaults & iron cellar gates) recessed into Layer 3 RT-2 battered ashlar scarp",
            "role": "Carved straight into shifted Layer 3 RT-2 north scarp: stores winter-cut White River ice blocks packed in Riverwood sawdust for summer meat/fish/cheese preservation + overnight locked merchant storage!",
        },
        {
            "id": "MKT-VAULTS-E",
            "name": "RT-2 East Arched Cold-Cellars & Municipal Fire-Engine Vault (3 Vault Bays)",
            "kind": "cold_vault",
            "world_su": [495.5, 174.5],
            "w_m": 21.0, "d_m": 7.5, "h_m": 4.8, "rot_deg": 0.0,
            "fill_hex": "#6a7582", "stroke_hex": "#d6e6f2",
            "fab_packs": "Sewers Modular Kit (stone barrel vaults & iron gates) recessed into Layer 3 RT-2 battered ashlar scarp",
            "role": "Balances the 12.8 m G5 Water-Stair opening on the east—houses 2 dry wine/spice vaults plus the Municipal Fire-Engine Vault (leather fire-buckets, thatch-hooks & oak ladders 25 m from the Well's 25,000 L fire-hatch!).",
        },
        {
            "id": "MKT-SERVICE",
            "name": "YD-MKT Handcart Park, Mule Hitching-Rail & 03:00 Compost Compound",
            "kind": "service_yard",
            "world_su": [477.2, 95.5],
            "w_m": 34.0, "d_m": 15.0, "h_m": 3.2, "rot_deg": 0.0,
            "fill_hex": "#5e634c", "stroke_hex": "#c9d49c",
            "fab_packs": "Medieval Fantasy City Kit (timber lean-to cart shed, hitching rails, wooden skips & stone trough)",
            "role": "Back-of-house logistics apron behind the Weigh-House & Winter Hall: parks 40-60 merchant pushcarts off the cobbles, keeps draft mules & manure strictly south of the food stalls, and stages wheeled organic waste skips for 03:00 AM haul out G2.",
        },
    ]

    h16 = np.array(Image.open(L3_H16), dtype=np.float32)
    z3_grid = -20.0 + (h16 / 65535.0) * 260.0
    def z3_at(x: float, y: float) -> float:
        ix = max(0, min(z3_grid.shape[1] - 1, int(round(x - (-240)))))
        iy = max(0, min(z3_grid.shape[0] - 1, int(round(860 - y))))
        return round(float(z3_grid[iy, ix]), 1)

    for s in structures:
        sz = z3_at(s["world_su"][0], s["world_su"][1])
        s["world_m"] = [round(s["world_su"][0] * M_PER_SU, 1), round(s["world_su"][1] * M_PER_SU, 1), sz]
        s["ue5_cm"] = [round(s["world_su"][0] * M_PER_SU * 100), round(s["world_su"][1] * M_PER_SU * 100), round(sz * 100)]

    # Keep Asset #01 Well Z synced with Layer 3 graded Market bench (+78.5 m) too!
    for a in lib.get("assets", []):
        if a["id"] == "WR_MKT_01_GreatConduitWell":
            wz = z3_at(a["world_su"][0], a["world_su"][1])
            a["world_m"][2] = wz
            a["ue5_cm"][2] = round(wz * 100)

    asset_spec = {
        "id": "WR_MKT_03_MunicipalAmenities_Ring",
        "name": "Grand Market Municipal Infrastructure Ring (6 Core City Amenities)",
        "landmark_anchor": "#5 · Grand Market Square (North & South Civic Edges)",
        "district": "D8",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "world_su": [CX_SU, CY_SU],
        "world_m": [round(CX_SU * M_PER_SU, 1), round(CY_SU * M_PER_SU, 1), Z_M],
        "ue5_cm": [round(CX_SU * M_PER_SU * 100), round(CY_SU * M_PER_SU * 100), round(Z_M * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "municipal_ring",
            "structure_count": len(structures),
            "indoor_winter_stalls": 20,
            "cold_cellar_vault_bays": 6,
            "terrace_washdown_slope_pct": 1.5,
            "layer3_rt2_shifted_north_m": 28.0,
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Sewers Modular Kit (LAYA DESIGN · In library)",
            "kitbash_notes": "Kitbash Weigh-House, Winter Market Hall, Latrine shell & YD-MKT lean-to sheds from Medieval Fantasy City Kit; recess 6 Sewers Modular Kit stone barrel vaults & iron gates into shifted Layer 3 RT-2 scarp + wire flushing drain channel from Well overflow to SE Latrines & L2 storm sewer.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_MKT_03_MunicipalAmenities_Spec.html",
        "structures": structures,
    }

    lib["updated"] = "2026-12-16"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] != asset_spec["id"]] + [asset_spec]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    # Include stalls from asset_library so the spec sheet shows the full unified municipal bones around the stalls!
    stalls_asset = next((a for a in lib["assets"] if a["id"] == "WR_MKT_02_MarketStalls_Cluster"), {})
    payload = {"spec": asset_spec, "stalls": stalls_asset.get("stalls", [])}
    out_html = LIB_DIR / "WR_MKT_03_MunicipalAmenities_Spec.html"
    out_html.write_text(SPEC_HTML.replace("__SPEC_JSON__", json.dumps(payload, separators=(",", ":"))), encoding="utf-8")
    print(f"Updated {LIB_JSON} with {asset_spec['id']} ({len(structures)} municipal structures)")
    print(f"Wrote {out_html}")
    return asset_spec


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #03 Spec Sheet · WR_MKT_03_MunicipalAmenities_Ring</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 52px 1.28fr 0.92fr; grid-template-columns: 1.15fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 15.6px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #16261d; border: 1px solid var(--green); color: #8ef0b4; padding: 4px 10px; border-radius: 5px; font-size: 10.5px; font-weight: 700; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 7px; display: flex; flex-direction: column; overflow: hidden; }
  .chdr { background: #11181e; border-bottom: 1px solid var(--border); padding: 6px 12px; display: flex; justify-content: space-between; align-items: center; }
  .chdr .t { font-size: 10.3px; font-weight: 800; color: var(--cyan); letter-spacing: 0.1em; text-transform: uppercase; }
  .chdr .s { font-size: 9.8px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .pad { padding: 10px 14px; flex-direction: column; align-items: stretch; justify-content: flex-start; gap: 6px; overflow-y: auto; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 9.9px; }
  .tbl th { text-align: left; padding: 4px 6px; background: #18232c; color: var(--accent); font-size: 8.8px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 4px 6px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.28; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #03</span>
      <h1>WR_MKT_03_MunicipalAmenities_Ring — Weigh-House, Winter Hall, Flushing Latrines, RT-2 Cold Vaults &amp; Service Yard</h1>
    </div>
    <span class="badge">PLACED ON LAYER 4 · LAYER 3 RT-2 SHIFTED NORTH +28 m</span>
  </header>

  <!-- PANEL 1: UNIFIED MUNICIPAL MARKET BONES PLAN -->
  <section class="card">
    <div class="chdr">
      <span class="t">1 · Complete Municipal Market Bones (Before Private Businesses #10 / #8 / #6!)</span>
      <span class="s">North RT-2 Cold-Cellar Scarp · 1.5% South Washdown Terrace · South Civic/Bulk Edge</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-310 -185 620 435"></svg>
    </div>
  </section>

  <!-- PANEL 2: SANITATION, ICE-VAULT & WASH-DOWN GRAVITY FLOW SECTION -->
  <section class="card">
    <div class="chdr">
      <span class="t">2 · N→S Market Infrastructure Cutaway (RT-2 Vaults → Well → Weigh-House → Latrines → L2 Sewer)</span>
      <span class="s">How 1.5% Terrace Slope &amp; Well Overflow Power Sanitation, Ice Preservation &amp; Winter Shelter</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 660 410">
        <rect x="0" y="0" width="660" height="410" fill="#13191f"/>
        <text x="330" y="24" fill="#ffd875" font-size="10.8" font-weight="800" text-anchor="middle">NORTH-TO-SOUTH SECTION: SHIFTED RT-2 VAULTS → 1.5% MARKET FLOOR → SOUTH CIVIC RING</text>
        <!-- Graded Terrain Profile sloping gently 1.5% N->S -->
        <polygon points="18,340 18,120 132,120 144,216 420,228 530,234 642,248 642,340" fill="#2a3138" stroke="#857c6a" stroke-width="1.6"/>
        <!-- RT-2 Shifted North Scarp + Arched Stone Cold-Cellar / Ice Vault -->
        <rect x="78" y="138" width="62" height="78" fill="#6a7582" stroke="#d6e6f2" stroke-width="1.6"/>
        <path d="M 88 216 L 88 168 A 21 21 0 0 1 130 168 L 130 216 Z" fill="#1b2a36" stroke="#9ef4ff" stroke-width="1.5"/>
        <text x="109" y="196" fill="#9ef4ff" font-size="8.2" font-weight="800" text-anchor="middle">ICE VAULT</text>
        <text x="109" y="207" fill="#cfe2ec" font-size="7.4" text-anchor="middle">&amp; FIRE BAY</text>
        <text x="76" y="110" fill="#ffd875" font-size="9" font-weight="800" text-anchor="middle">SHIFTED RT-2 SCARP (+80.5 m)</text>
        <!-- Central Great Conduit-Well & Stalls on 1.5% sloped terrace -->
        <rect x="242" y="194" width="44" height="24" fill="#9c968b" stroke="#fff"/>
        <rect x="246" y="166" width="36" height="8" fill="#7c522c" stroke="#f0cc8c"/>
        <rect x="228" y="226" width="72" height="34" fill="#1e6f91" stroke="#b8f4ff" stroke-width="1.3"/>
        <text x="264" y="246" fill="#fff" font-size="7.8" font-weight="800" text-anchor="middle">25k L VAULT</text>
        <text x="264" y="156" fill="#7ef4ff" font-size="8.6" font-weight="800" text-anchor="middle">WELL (SP-06)</text>
        <!-- Stalls silhouette -->
        <rect x="166" y="194" width="42" height="24" fill="#4a7fa3" stroke="#e8dec8"/>
        <rect x="314" y="200" width="42" height="24" fill="#b86b35" stroke="#e8dec8"/>
        <text x="187" y="186" fill="#98c9e8" font-size="7.8" font-weight="700" text-anchor="middle">NW STALLS</text>
        <text x="335" y="192" fill="#f2b179" font-size="7.8" font-weight="700" text-anchor="middle">SW STALLS</text>
        <!-- Weigh-House & Fire-Bell + Winter Hall -->
        <rect x="382" y="144" width="78" height="84" fill="#8c6442" stroke="#fff0c4" stroke-width="1.6"/>
        <polygon points="374,144 421,110 468,144" fill="#6b4422" stroke="#ffe4a8" stroke-width="1.5"/>
        <rect x="411" y="96" width="20" height="16" fill="#d99d43" stroke="#fff"/>
        <text x="421" y="88" fill="#ffd875" font-size="8.6" font-weight="800" text-anchor="middle">FIRE-BELL &amp; WEIGH-HOUSE</text>
        <text x="421" y="176" fill="#fff5de" font-size="8.4" font-weight="800" text-anchor="middle">AWNING LOFT</text>
        <text x="421" y="206" fill="#ffe099" font-size="8.0" font-weight="700" text-anchor="middle">SCALE ARCH &amp; WINTER HALL</text>
        <!-- Public Flushing Latrines (SE Downwind) -->
        <rect x="486" y="182" width="64" height="50" fill="#527a8a" stroke="#9ef4ff" stroke-width="1.6"/>
        <text x="518" y="173" fill="#7ef4ff" font-size="8.4" font-weight="800" text-anchor="middle">PUBLIC LATRINES</text>
        <text x="518" y="210" fill="#e8fbff" font-size="7.8" font-weight="700" text-anchor="middle">WELL-FLUSHED</text>
        <!-- Underground Well Overflow -> Latrine Flushing Channel -> L2 Vaulted Sewer -->
        <polyline points="264,260 264,290 518,290 518,232" fill="none" stroke="#35d4e8" stroke-width="4" stroke-dasharray="6 3"/>
        <polyline points="518,290 604,306" fill="none" stroke="#4cc47c" stroke-width="5"/>
        <path d="M 594 334 L 594 298 A 20 18 0 0 1 634 298 L 634 334 Z" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="614" y="320" fill="#7ef4ff" font-size="7.6" font-weight="800" text-anchor="middle">L2 SEWER</text>
        <text x="392" y="282" fill="#7ef4ff" font-size="8.4" font-weight="800" text-anchor="middle">1.2 L/s WELL OVERFLOW FLUSHES SE LATRINES → LAYER 2 VAULTED SEWER!</text>
        <!-- YD-MKT Service Yard -->
        <text x="594" y="232" fill="#c9d49c" font-size="8.4" font-weight="800" text-anchor="middle">YD-MKT CART &amp;</text>
        <text x="594" y="242" fill="#c9d49c" font-size="8.4" font-weight="800" text-anchor="middle">COMPOST YARD</text>

        <!-- Bottom note box -->
        <rect x="20" y="354" width="620" height="44" rx="5" fill="#18242e" stroke="#2e485c"/>
        <text x="330" y="372" fill="#9df0be" font-size="9.4" font-weight="800" text-anchor="middle">WHY THIS MATTERS: ZERO "MAIN CHARACTER" TOWN PLANNING!</text>
        <text x="330" y="388" fill="#d8e6ed" font-size="8.8" text-anchor="middle">Private businesses (#10 Belethor West, #8 Arcadia SE, #6 Bannered Mare East) now rent normal commercial lots around a working city machine.</text>
      </svg>
    </div>
  </section>

  <!-- PANEL 3: ALL 6 MUNICIPAL STRUCTURES & FAB RECIPES -->
  <section class="card" style="grid-column: 1 / 3">
    <div class="chdr">
      <span class="t">3 · Municipal Amenities Manifest, UE5 Centimeter Coordinates &amp; Owned Fab Kitbash Recipes</span>
      <span class="s">Saved in state/asset_library.json · 100% Owned Fab Packs (Medieval Fantasy City Kit + Sewers Modular Kit)</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th style="width:13%">ID</th><th style="width:23%">Municipal Structure</th><th style="width:12%">Dims (m)</th><th style="width:14%">UE5 cm</th><th style="width:38%">Role &amp; Owned Fab Kitbash Fit</th></tr></thead>
        <tbody id="strBody"></tbody>
      </table>
    </div>
  </section>
</div>

<script>
const P = __SPEC_JSON__;
const A = P.spec;
const svg = document.getElementById('planSvg');
const NS = 'http://www.w3.org/2000/svg';
function el(tag, attrs = {}, p = svg) { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); p.appendChild(n); return n; }

const S = 3.55; // px per meter
const cxSu = 477.2, cySu = 143.5;
const mx = suX => (suX - cxSu) * 1.2 * S;
const my = suY => -(suY - cySu) * 1.2 * S;

el('rect', { x: -310, y: -185, width: 620, height: 435, fill: '#171f26' });
// Continuous 1.5% sloped paved Market Precinct terrace
el('rect', { x: -245, y: -158, width: 490, height: 398, rx: 14, fill: '#222b33', stroke: '#3b4a56', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' });

// Shifted Layer 3 RT-2 North Retaining Scarp (y=178 su) with 12.8 m open G5 portal!
const yRt2 = my(178.0);
el('line', { x1: -280, y1: yRt2, x2: -24, y2: yRt2, stroke: '#b8944a', 'stroke-width': 8 });
el('line', { x1: 24, y1: yRt2, x2: 280, y2: yRt2, stroke: '#b8944a', 'stroke-width': 8 });
el('text', { x: 0, y: yRt2 - 11, fill: '#ffd875', 'font-size': 9.0, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = '↑ SHIFTED RT-2 NORTH SCARP (OPEN 12.8 m G5 WATER-STAIR PORTAL) ↑';

// Underground Well Overflow -> Latrine Flush line (drawn under stalls & structures!)
const lat = A.structures.find(s => s.id === 'MKT-LATRINE');
if (lat) {
  el('polyline', { points: `0,0 ${mx(lat.world_su[0]).toFixed(1)},${my(lat.world_su[1]).toFixed(1)}`, fill: 'none', stroke: '#35d4e8', 'stroke-width': 2.4, 'stroke-dasharray': '5 3' });
}

// Context: Asset #01 Well + Asset #02 36 Stalls
el('circle', { cx: 0, cy: 0, r: 4.2 * S, fill: '#dfd5bf', stroke: '#1b1812', 'stroke-width': 1.8 });
el('circle', { cx: 0, cy: 0, r: 1.6 * S, fill: '#a8a090', stroke: '#1b1812' });
el('text', { x: 0, y: -4.2 * S - 5, fill: '#7ef4ff', 'font-size': 7.4, 'font-weight': 800, 'text-anchor': 'middle' }).textContent = '#01 WELL';
(P.stalls || []).forEach(st => {
  const x = st.dx_m * S, y = -st.dy_m * S, w = st.w_m * S, d = st.d_m * S;
  el('rect', { x: x - w/2, y: y - d/2, width: w, height: d, fill: st.awning_hex, stroke: '#1b1812', 'stroke-width': 0.8, opacity: 0.82 });
});

// Draw all 6 Asset #03 Municipal Amenities (inside g transform!)
A.structures.forEach(st => {
  const x = mx(st.world_su[0]), y = my(st.world_su[1]), w = st.w_m * S, d = st.d_m * S;
  const g = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)}) rotate(${st.rot_deg})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 3, fill: st.fill_hex, stroke: st.stroke_hex, 'stroke-width': 1.8 }, g);
  if (st.kind === 'cold_vault') {
    for (let k = -1; k <= 1; k++) el('rect', { x: k * (w*0.30) - 6.5, y: -d/2 + 4, width: 13, height: d - 8, rx: 2.5, fill: '#1a2630', stroke: '#9ef4ff', 'stroke-width': 1.0 }, g);
  } else if (st.kind === 'winter_hall') {
    el('line', { x1: -w/2 + 4, y1: 0, x2: w/2 - 4, y2: 0, stroke: '#ffe9b8', 'stroke-width': 1.6 }, g);
  } else if (st.kind === 'weigh_house') {
    el('circle', { cx: 0, cy: 0, r: 5.5, fill: '#ffd875', stroke: '#1a1408', 'stroke-width': 1.2 }, g);
  } else if (st.kind === 'service_yard') {
    el('rect', { x: -w/2 + 4, y: -d/2 + 4, width: w*0.36, height: d - 8, rx: 2, fill: '#6c5a3f', stroke: '#d8c8a2', 'stroke-width': 1.0 }, g);
    el('rect', { x: w*0.14, y: -d/2 + 4, width: w*0.34, height: d - 8, rx: 2, fill: '#47543c', stroke: '#9fc47e', 'stroke-width': 1.0 }, g);
  }
  el('text', { y: st.kind === 'cold_vault' ? -d/2 - 5 : (st.kind === 'latrine' ? d/2 + 11 : 3), fill: '#fff', 'font-size': 7.8, 'font-weight': 800, 'text-anchor': 'middle', stroke: '#0c1116', 'stroke-width': 2.2, 'paint-order': 'stroke' }, g).textContent = st.id;
});

// Open Reserved West & East Private Commercial Edges (where #10, #8, #6 will slot naturally!)
el('rect', { x: -238, y: -90, width: 64, height: 175, rx: 4, fill: 'none', stroke: '#98a8b2', 'stroke-width': 1.3, 'stroke-dasharray': '4 3' });
el('text', { x: -206, y: -2, fill: '#b8c8d4', 'font-size': 7.8, 'font-weight': 700, 'text-anchor': 'middle' }).textContent = 'WEST PRIVATE LOTS';
el('text', { x: -206, y: 10, fill: '#98a8b2', 'font-size': 7.0, 'text-anchor': 'middle' }).textContent = '(Incl. #10 Belethor)';
el('rect', { x: 174, y: -90, width: 64, height: 175, rx: 4, fill: 'none', stroke: '#98a8b2', 'stroke-width': 1.3, 'stroke-dasharray': '4 3' });
el('text', { x: 206, y: -2, fill: '#b8c8d4', 'font-size': 7.8, 'font-weight': 700, 'text-anchor': 'middle' }).textContent = 'EAST PRIVATE LOTS';
el('text', { x: 206, y: 10, fill: '#98a8b2', 'font-size': 7.0, 'text-anchor': 'middle' }).textContent = '(Incl. #6 Inn & #8)';

document.getElementById('strBody').innerHTML = A.structures.map(st => `
  <tr>
    <td><span style="display:inline-block;width:9px;height:9px;background:${st.fill_hex};border:1px solid ${st.stroke_hex};border-radius:2px;margin-right:4px"></span><b style="color:#ffd875">${st.id}</b></td>
    <td><b>${st.name}</b></td>
    <td style="font-family:Consolas,monospace;color:#7ef4ff">${st.w_m}×${st.d_m}×${st.h_m}</td>
    <td style="font-family:Consolas,monospace;color:#9df0be">[${st.ue5_cm.join(', ')}]</td>
    <td>${st.role}</td>
  </tr>
`).join('');
</script>
</body>
</html>
"""


def main() -> None:
    build_amenities_asset()


if __name__ == "__main__":
    main()
