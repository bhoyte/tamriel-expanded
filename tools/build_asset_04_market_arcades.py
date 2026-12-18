"""Generate Asset #04 (WR_MKT_04_MarketArcades_WestEast) Registry Entry & Lightweight 2D Spec Sheet.

Fab-First Workflow: 100% kitbashed from user's owned 'Medieval Fantasy City Kit' (on disk 1.13 GB)
+ 'Sewers Modular Kit' (LAYA DESIGN).
Places the West & East Market-Edge Commercial Arcades framing #5 Grand Market Square:
  - Recognizable 3.0 m continuous covered timber-post colonnade porches w/ golden scalloped shingles,
    whitewashed triple-lancet friezes, dragon-knotwork brackets, stone steps & hammered-iron braziers.
  - Honest medieval social & business scaling (ZERO "magnate inflation"!):
      * #10 Belethor's General Goods (W-03): single-bay mid-tier pawn/general shop (12.0 x 10.6 m)
        w/ 4 dormers + cramped rear firewood chopping yard for Sigurd off MEWS-W.
      * #8 Arcadia's Cauldron (E-01): modest respectable single-bay master apothecary (12.0 x 9.6 m)
        w/ central cross-gable + walled rear medicinal herb drying garden & rainwater cistern off MEWS-E.
      * #6 The Bannered Mare (E-04 + E-04B): honest working coaching inn (22.8 x 14.4 m taproom/8-10 guest
        rooms + 16.8 x 14.4 m rear courtyard, brewhouse & 6-stall guest stable w/ SP-06E cistern off MEWS-E).
      * 9 ordinary unnamed burgage tradesmen sharing the exact same arcade rows (Master Baker & Communal
        Bread-Oven House w/ SP-06W fire cistern, Draper, Cordwainer, Chandler/Rope-Maker, Tinker/Pewterer,
        Guild Scribe/Moneychanger, Barber-Surgeon, Cooper/Cask-Maker & Cheesemonger/Salt-Store).
  - Surrounding Infrastructure:
      * 4.5 m paved Rear Service Mews (MEWS-W & MEWS-E) for cart deliveries, ash/waste & fire-break.
      * 0.8 m stone fire party-walls rising 0.6 m above timber roofs every 2-3 plots.
      * +2.2 m stepped East Market Stone Terrace (+80.6 m) w/ 3 dressed granite stair flights.
      * Tied directly into upgraded Layer 3 stepped benches & Layer 2 SEW-MKT-W/E + SP-06W/E!
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"

CX_SU, CY_SU = 477.2, 143.5
M_PER_SU = 1.20
Z_WEST_M = 78.4
Z_EAST_M = 80.6


def build_arcades_asset() -> dict:
    lib = json.loads(LIB_JSON.read_text(encoding="utf-8"))

    # Note: w_m = E-W dimension, d_m = N-S dimension (aligned cleanly to Market axes!)
    buildings = [
        # --- WEST MARKET ARCADE (Facing East onto #5 Cobbles, Z = +78.4 m, 3.0 m Covered Colonnade at x=446..448.5) ---
        {
            "id": "W-01", "side": "west", "named_poi": None,
            "name": "Cordwainer, Bootmaker & Harness Saddler",
            "social_tier": "Ordinary Guild Craftsman (1-Bay Burgage)",
            "world_su": [441.0, 117.0], "w_m": 12.0, "d_m": 9.6, "h_m": 8.4, "z_m": Z_WEST_M,
            "fill_hex": "#7f6348", "stroke_hex": "#e8d8b8", "roof_hex": "#a88d42",
            "yard_su": [432.5, 117.0], "yard_m": [6.5, 8.6], "yard_lbl": "Leather-curing shed",
            "role": "Repairs caravan harnesses, market pack-straps & winter boots right across from the Covered Winter Market Hall. Rear shed opens onto MEWS-W.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay timber burgage + golden shingle roof + 3 m front arcade module)",
        },
        {
            "id": "W-02", "side": "west", "named_poi": None,
            "name": "Draper, Tundra Wool-Clothier & Linen-Weaver",
            "social_tier": "Ordinary Guild Merchant (1-Bay Burgage)",
            "world_su": [441.0, 125.4], "w_m": 12.0, "d_m": 9.6, "h_m": 8.6, "z_m": Z_WEST_M,
            "fill_hex": "#855b4b", "stroke_hex": "#e8d8b8", "roof_hex": "#a88d42",
            "yard_su": [432.5, 125.4], "yard_m": [6.5, 8.6], "yard_lbl": "Wool drying frames",
            "role": "Sells heavy Whiterun tundra woolens, cloaks & stall sailcloth; shares a 0.8 m stone fire party-wall with Belethor's to the north.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay half-timbered shop + cloth bolt props + covered porch)",
        },
        {
            "id": "W-03", "side": "west", "named_poi": 10,
            "name": "#10 Belethor's General Goods (Pawn & General Trader)",
            "social_tier": "Mid-Tier Single-Merchant Trader (NOT a Magnate!)",
            "world_su": [441.0, 134.2], "w_m": 12.0, "d_m": 10.6, "h_m": 8.8, "z_m": Z_WEST_M,
            "fill_hex": "#a37b42", "stroke_hex": "#ffe89e", "roof_hex": "#cfa846",
            "yard_su": [432.5, 134.2], "yard_m": [6.5, 9.2], "yard_lbl": "Sigurd's firewood yard",
            "role": "Iconic 4-dormer golden-shingle facade, 3.0 m covered timber arcade w/ dragon-knotwork brackets, whitewashed triple-lancet frieze & iron street brazier. Scaled honestly to a 1-man + 1-assistant (Sigurd) pawn/general shop on the West Gate corner!",
            "fab_pack": "Medieval Fantasy City Kit (4-dormer hero burgage variant + wooden crates/barrels + chopping block yard)",
        },
        # --- 7.8 m OPEN WEST GATE AVENUE PORTAL (y = 138.6..145.1) ---
        {
            "id": "W-04", "side": "west", "named_poi": None,
            "name": "Master Baker & Communal Bread-Oven House",
            "social_tier": "Essential Civic Craft Utility (10k-City Anchor)",
            "world_su": [440.5, 150.4], "w_m": 13.2, "d_m": 11.5, "h_m": 9.4, "z_m": Z_WEST_M,
            "fill_hex": "#96583e", "stroke_hex": "#ffd4a8", "roof_hex": "#997d3b",
            "yard_su": [431.5, 150.4], "yard_m": [7.0, 10.0], "yard_lbl": "Cordwood & ash vault (SP-06W)",
            "role": "Thick stone masonry rear oven-bank & tall spark-arrester chimney baking ~1,200 loaves/day (plus communal dough-baking for households). Directly backed by Layer 2 SP-06W Baker's Fire Cistern on MEWS-W!",
            "fab_pack": "Medieval Fantasy City Kit (stone-base bakehouse + tall stone chimney stack) + Sewers Modular Kit (ash/drain pit)",
        },
        {
            "id": "W-05", "side": "west", "named_poi": None,
            "name": "Tallow-Chandler, Oil-Press & Rope-Maker",
            "social_tier": "Ordinary Guild Craftsman (1-Bay Burgage)",
            "world_su": [441.0, 159.8], "w_m": 12.0, "d_m": 9.6, "h_m": 8.4, "z_m": Z_WEST_M,
            "fill_hex": "#7c6b4d", "stroke_hex": "#e8d8b8", "roof_hex": "#a88d42",
            "yard_su": [432.5, 159.8], "yard_m": [6.5, 8.6], "yard_lbl": "Wax-dipping shed",
            "role": "Produces beeswax & tallow candles, lantern oil, and hemp cordage for market stalls and Dragonsreach/Skyforge cliff hoists.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay timber shop + covered arcade + rear lean-to)",
        },
        {
            "id": "W-06", "side": "west", "named_poi": None,
            "name": "Tinker, Pewterer & Brass Scale-Maker",
            "social_tier": "Ordinary Guild Craftsman (1-Bay Burgage)",
            "world_su": [441.0, 168.4], "w_m": 12.0, "d_m": 9.6, "h_m": 8.4, "z_m": Z_WEST_M,
            "fill_hex": "#6c727a", "stroke_hex": "#dce6ee", "roof_hex": "#9c8544",
            "yard_su": [432.5, 168.4], "yard_m": [6.5, 8.6], "yard_lbl": "Small charcoal brazing hearth",
            "role": "Maintains calibrated brass balance-weights for the Weigh-House, repairs copper kettles & sells hinges/lanterns right beside the NW RT-2 Cold-Cellars.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay timber burgage + metalware stall props)",
        },

        # --- EAST MARKET ARCADE & BANNERED MARE COURTYARD (Stepped +2.2 m Stone Terrace, Z = +80.6 m) ---
        {
            "id": "E-01", "side": "east", "named_poi": 8,
            "name": "#8 Arcadia's Cauldron (Master Apothecary & Herbalist)",
            "social_tier": "Respectable Self-Employed Master Specialist (Modest 1-Bay)",
            "world_su": [519.0, 117.5], "w_m": 12.0, "d_m": 9.6, "h_m": 8.6, "z_m": Z_EAST_M,
            "fill_hex": "#4e7c6d", "stroke_hex": "#a8f5d6", "roof_hex": "#cfa846",
            "yard_su": [529.0, 117.5], "yard_m": [9.5, 9.2], "yard_lbl": "Walled herb garden & rain cistern",
            "role": "Iconic central dragon-finial cross-gable, golden wood shingles, 3.0 m covered arcade & stone steps overlooking SE Market. Honest single-bay shop w/ walled rear drying-herb garden & rainwater barrel tied into SEW-MKT-E!",
            "fab_pack": "Medieval Fantasy City Kit (central cross-gable hero shop + stone garden wall + herb crates/vials)",
        },
        {
            "id": "E-02", "side": "east", "named_poi": None,
            "name": "Guild Scribe, Moneychanger & Wax-Sealer",
            "social_tier": "Literate Commercial Clerk (1-Bay Burgage)",
            "world_su": [519.0, 125.8], "w_m": 12.0, "d_m": 9.2, "h_m": 8.5, "z_m": Z_EAST_M,
            "fill_hex": "#6c647d", "stroke_hex": "#e4dcf5", "roof_hex": "#a88d42",
            "yard_su": [529.0, 125.8], "yard_m": [9.5, 8.6], "yard_lbl": "Secure archive courtyard",
            "role": "Directly opposite the Weigh-House & Well: notarizes grain/wool contracts, assays foreign Imperial/Nordic coin & stamps merchant tallies.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay timber burgage + barred shuttered counting window)",
        },
        {
            "id": "E-03", "side": "east", "named_poi": None,
            "name": "Barber-Surgeon & Warm-Water Bathhouse Annex",
            "social_tier": "Ordinary Urban Service Trade (1-Bay Burgage)",
            "world_su": [519.0, 134.2], "w_m": 12.0, "d_m": 9.6, "h_m": 8.5, "z_m": Z_EAST_M,
            "fill_hex": "#5c7482", "stroke_hex": "#d4ecf7", "roof_hex": "#a88d42",
            "yard_su": [529.0, 134.2], "yard_m": [9.5, 8.6], "yard_lbl": "Boiler & greywater trap",
            "role": "Natural neighbor to Arcadia's Cauldron: uses Whiterun's warm artesian supply for shaves, dentistry & wooden-tub washes draining directly to SEW-MKT-E.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay shop + chimney flue + water barrels)",
        },
        # --- 7.2 m OPEN EAST APPROACH & G3 LANE + 12-RISER GRANITE STAIR (y = 138.4..144.4) ---
        {
            "id": "E-04", "side": "east", "named_poi": 6,
            "name": "#6 The Bannered Mare (Working Market Coaching Inn & Taproom)",
            "social_tier": "Multi-Room Hospitality Anchor (Working Inn, NOT a Palace)",
            "world_su": [523.5, 152.5], "w_m": 22.8, "d_m": 14.4, "h_m": 10.6, "z_m": Z_EAST_M,
            "fill_hex": "#9c553b", "stroke_hex": "#ffd88a", "roof_hex": "#c49c3d",
            "yard_su": None, "yard_m": None, "yard_lbl": None,
            "role": "Hulda's flagship coaching & market inn overlooking #5 from the +2.2 m East Terrace: iconic central firepit taproom + 8-10 upstairs trader guest chambers sized for a 10,000-resident crossroads—large because it's an inn, not a palace!",
            "fab_pack": "Medieval Fantasy City Kit (2-story tavern hall + central ridge smoke-louvre + covered timber entry porch)",
        },
        {
            "id": "E-04B", "side": "east", "named_poi": 6,
            "name": "Bannered Mare Rear Coaching Courtyard, Brewhouse & 6-Stall Stable",
            "social_tier": "Inn Back-of-House Logistics Wing (Serviced off MEWS-E)",
            "world_su": [542.5, 152.5], "w_m": 16.8, "d_m": 14.4, "h_m": 6.4, "z_m": Z_EAST_M,
            "fill_hex": "#755a3e", "stroke_hex": "#e8cf9b", "roof_hex": "#8c743c",
            "yard_su": None, "yard_m": None, "yard_lbl": None,
            "role": "Cobbled enclosed rear inn yard w/ Layer 2 SP-06E Water Cistern, ale-brewing copper, kitchen scullery & 6 guest horse-stalls opening straight onto MEWS-E so keg wagons & horses never cross Market Square!",
            "fab_pack": "Medieval Fantasy City Kit (L-wing timber stable/brewhouse + stone courtyard gate + watering trough)",
        },
        {
            "id": "E-05", "side": "east", "named_poi": None,
            "name": "Cooper, Cask-Maker & Oak-Stave Workshop",
            "social_tier": "Ordinary Guild Craftsman (1-Bay Burgage)",
            "world_su": [520.0, 167.5], "w_m": 13.2, "d_m": 10.2, "h_m": 8.4, "z_m": Z_EAST_M,
            "fill_hex": "#7d6245", "stroke_hex": "#e8d8b8", "roof_hex": "#a88d42",
            "yard_su": None, "yard_m": None, "yard_lbl": None,
            "role": "Builds and hoops oak mead & ale barrels right between the Bannered Mare brewhouse and the NE RT-2 Wine Vaults.",
            "fab_pack": "Medieval Fantasy City Kit (workshop burgage + stacked oak barrel props)",
        },
        {
            "id": "E-06", "side": "east", "named_poi": None,
            "name": "Cheesemonger, Smoked-Fish Factor & Salt-Store",
            "social_tier": "Ordinary Provision Merchant (1-Bay Burgage)",
            "world_su": [535.0, 167.5], "w_m": 13.2, "d_m": 10.2, "h_m": 8.4, "z_m": Z_EAST_M,
            "fill_hex": "#827248", "stroke_hex": "#e8d8b8", "roof_hex": "#a88d42",
            "yard_su": None, "yard_m": None, "yard_lbl": None,
            "role": "Cures and stores hard tundra wheels, smoked slaughterfish & bulk salt right beside the Cooper and MEWS-E freight lane.",
            "fab_pack": "Medieval Fantasy City Kit (1-bay provision warehouse + cellar hatch + timber awning)",
        },
    ]

    for b in buildings:
        b["world_m"] = [round(b["world_su"][0] * M_PER_SU, 1), round(b["world_su"][1] * M_PER_SU, 1), b["z_m"]]
        b["ue5_cm"] = [round(b["world_su"][0] * M_PER_SU * 100), round(b["world_su"][1] * M_PER_SU * 100), round(b["z_m"] * 100)]

    # Surrounding Arcade Infrastructure & Amenities
    infra = {
        "west_arcade_porch_segments": [
            {"id": "ARC-W-S", "pts_su": [[446.0, 113.0], [448.5, 113.0], [448.5, 138.6], [446.0, 138.6]], "label": "3.0 m Covered West Arcade (South)"},
            {"id": "ARC-W-N", "pts_su": [[446.0, 145.6], [448.5, 145.6], [448.5, 172.4], [446.0, 172.4]], "label": "3.0 m Covered West Arcade (North)"},
        ],
        "east_arcade_porch_segments": [
            {"id": "ARC-E-S", "pts_su": [[511.5, 113.5], [514.0, 113.5], [514.0, 138.2], [511.5, 138.2]], "label": "3.0 m Covered East Arcade (South)"},
            {"id": "ARC-E-N", "pts_su": [[511.5, 146.5], [514.0, 146.5], [514.0, 171.8], [511.5, 171.8]], "label": "3.0 m Covered East Arcade (Bannered Mare Porch)"},
        ],
        "east_terrace_step_curb_su": [[509.5, 110.0], [509.5, 174.0]],
        "east_terrace_stairs_su": [
            {"id": "STAIR-E1", "xy": [509.5, 122.0], "w_m": 4.2, "note": "12 granite steps to Arcadia & Scribe"},
            {"id": "STAIR-E2", "xy": [509.5, 141.5], "w_m": 6.8, "note": "Main East Approach granite stair (+2.2 m)"},
            {"id": "STAIR-E3", "xy": [509.5, 155.0], "w_m": 4.8, "note": "Bannered Mare front porch steps"},
        ],
        "service_mews_su": [
            {"id": "MEWS-W", "name": "West Rear Service Mews (4.5 m Fire-Break & Delivery Lane)", "pts": [[425.0, 174.0], [425.0, 142.0], [425.0, 110.0], [448.0, 96.0], [463.0, 96.0]]},
            {"id": "MEWS-E", "name": "East Rear Service Mews (4.5 m Inn/Brewhouse/Herb Lane)", "pts": [[553.0, 173.0], [553.0, 142.0], [538.0, 110.0], [510.0, 96.0], [492.0, 96.0]]},
        ],
        "fire_party_walls_su": [
            [[435.8, 129.6], [446.2, 129.6]],  # Between W-02 Draper & W-03 Belethor
            [[434.8, 155.5], [446.2, 155.5]],  # North of W-04 Baker's Oven House!
            [[513.8, 121.8], [524.2, 121.8]],  # North of E-01 Arcadia's Cauldron!
            [[513.8, 161.0], [549.5, 161.0]],  # North of E-04 Bannered Mare & Brewhouse!
        ],
        "mews_cisterns": [
            {"id": "SP-06W", "xy": [424.0, 152.0], "z_m": 78.5, "label": "SP-06W Baker Fire Cistern"},
            {"id": "SP-06E", "xy": [544.0, 155.0], "z_m": 80.6, "label": "SP-06E Inn Yard Cistern"},
        ],
    }

    asset_spec = {
        "id": "WR_MKT_04_MarketArcades_WestEast",
        "name": "West & East Market-Edge Commercial Arcades (12 Burgage Plots, Bannered Mare & Service Mews)",
        "landmark_anchor": "#5 Market Flanks (Places #10 Belethor, #8 Arcadia & #6 Bannered Mare inside real burgage rows!)",
        "district": "D8",
        "status": "placed_on_layer4",
        "placed_on_layer4": True,
        "replaces_poi_nums": [10, 8, 6],
        "world_su": [CX_SU, CY_SU],
        "world_m": [round(CX_SU * M_PER_SU, 1), round(CY_SU * M_PER_SU, 1), Z_WEST_M],
        "ue5_cm": [round(CX_SU * M_PER_SU * 100), round(CY_SU * M_PER_SU * 100), round(Z_WEST_M * 100)],
        "rot_deg": 0.0,
        "footprint_m": {
            "shape": "west_east_commercial_arcades",
            "building_count": len(buildings),
            "arcade_porch_depth_m": 3.0,
            "service_mews_width_m": 4.5,
            "east_terrace_step_m": 2.2,
            "roof_catchment_m2": 1870,
            "layer2_upgrades": ["SP-06W", "SP-06E", "SEW-MKT-W", "SEW-MKT-E"],
            "layer3_upgrades": ["PAD-MKT-CORE (1.5% washdown bench)", "PAD-MKT-EAST (+80.6 m stepped terrace)"],
        },
        "fab_kitbash_recipe": {
            "primary_pack": "Medieval Fantasy City Kit (LAYA DESIGN · On disk 1.13 GB)",
            "secondary_pack": "Sewers Modular Kit (LAYA DESIGN · In library)",
            "kitbash_notes": "Assemble 12 burgage timber-framed shop modules & Bannered Mare hall/stable courtyard from Medieval Fantasy City Kit with golden scalloped shingle Material Instance, continuous 3.0 m timber arcade colonnade beams, 0.8 m stone fire party-walls, stone terrace steps & Sewers Modular Kit lateral drip-grates/cistern vaults.",
        },
        "preview_sheet": "pipeline/urban/asset-library/WR_MKT_04_MarketArcades_Spec.html",
        "buildings": buildings,
        "infra": infra,
    }

    lib["updated"] = "2026-12-16"
    lib["assets"] = [a for a in lib.get("assets", []) if a["id"] != asset_spec["id"]] + [asset_spec]
    LIB_JSON.write_text(json.dumps(lib, indent=2), encoding="utf-8")

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    stalls_asset = next((a for a in lib["assets"] if a["id"] == "WR_MKT_02_MarketStalls_Cluster"), {})
    amen_asset = next((a for a in lib["assets"] if a["id"] == "WR_MKT_03_MunicipalAmenities_Ring"), {})
    payload = {
        "spec": asset_spec,
        "stalls": stalls_asset.get("stalls", []),
        "amenities": amen_asset.get("structures", []),
    }
    out_html = LIB_DIR / "WR_MKT_04_MarketArcades_Spec.html"
    out_html.write_text(SPEC_HTML.replace("__SPEC_JSON__", json.dumps(payload, separators=(",", ":"))), encoding="utf-8")
    print(f"Updated {LIB_JSON} with {asset_spec['id']} ({len(buildings)} commercial buildings + 2 service mews)")
    print(f"Wrote {out_html}")
    return asset_spec


SPEC_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #04 Spec Sheet · WR_MKT_04_MarketArcades_WestEast</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 50px 1.24fr 0.96fr; grid-template-columns: 1.25fr 1fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 15.2px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #16261d; border: 1px solid var(--green); color: #8ef0b4; padding: 4px 10px; border-radius: 5px; font-size: 10.2px; font-weight: 700; }
  .card { background: var(--panel); border: 1px solid var(--border); border-radius: 7px; display: flex; flex-direction: column; overflow: hidden; }
  .chdr { background: #11181e; border-bottom: 1px solid var(--border); padding: 5.5px 12px; display: flex; justify-content: space-between; align-items: center; }
  .chdr .t { font-size: 10.1px; font-weight: 800; color: var(--cyan); letter-spacing: 0.09em; text-transform: uppercase; }
  .chdr .s { font-size: 9.4px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .pad { padding: 8px 12px; flex-direction: column; align-items: stretch; justify-content: flex-start; overflow-y: auto; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 9.1px; }
  .tbl th { text-align: left; padding: 3.5px 5px; background: #18232c; color: var(--accent); font-size: 8.3px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 3.2px 5px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.22; }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #04</span>
      <h1>WR_MKT_04_MarketArcades_WestEast — Complete #5 Market Vertical-Slice Precinct (12 Burgage Shops, Bannered Mare &amp; Mews)</h1>
    </div>
    <span class="badge">VERTICAL SLICE READY · L2 SEWERS + L3 STEPPED BENCH UPGRADED</span>
  </header>

  <!-- PANEL 1: COMPLETE VERTICAL-SLICE MARKET PRECINCT PLAN -->
  <section class="card">
    <div class="chdr">
      <span class="t">1 · Complete #5 Market Precinct Floorplan (165 m × 112 m Vertical Slice)</span>
      <span class="s">3.0 m Timber Arcades · #10 Belethor, #8 Arcadia &amp; #6 Bannered Mare Scaled Honestly · 4.5 m Rear Mews</span>
    </div>
    <div class="cbody">
      <svg id="planSvg" width="100%" height="100%" viewBox="-345 -182 690 420"></svg>
    </div>
  </section>

  <!-- PANEL 2: WEST-TO-EAST ARCHITECTURAL CROSS-SECTION (VERTICAL SLICE CUTAWAY!) -->
  <section class="card">
    <div class="chdr">
      <span class="t">2 · West → East Architectural Vertical-Slice Section (MEWS-W → #10 → Well → +2.2 m East Step → #6 / #8 → MEWS-E)</span>
      <span class="s">Shows L3 Graded Benches, 3.0 m Covered Arcades, L2 Lateral Sewers &amp; Zero Floating Foundations</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 680 410">
        <rect x="0" y="0" width="680" height="410" fill="#13191f"/>
        <text x="340" y="22" fill="#ffd875" font-size="10.4" font-weight="800" text-anchor="middle">W→E CROSS-SECTION: ZERO "MAGNATE INFLATION" &amp; TRUE +2.2 m EAST TERRACE STEP</text>

        <!-- L3 Graded Earth & Stepped Bench Profile -->
        <polygon points="14,340 14,234 416,234 446,204 666,204 666,340" fill="#2a3138" stroke="#8c8370" stroke-width="1.6"/>
        <!-- East Terrace 12-Riser Stone Steps -->
        <polyline points="416,234 422,234 422,226 428,226 428,218 434,218 434,210 440,210 440,204 446,204" fill="none" stroke="#e8dec8" stroke-width="2.2"/>
        <text x="431" y="250" fill="#ffe4a8" font-size="7.6" font-weight="800" text-anchor="middle">+2.2 m</text>
        <text x="431" y="260" fill="#c8d6de" font-size="7.0" text-anchor="middle">12 STEPS</text>

        <!-- MEWS-W (4.5 m Rear Service Lane) + SP-06W Cistern + Sigurd's Yard -->
        <rect x="24" y="226" width="44" height="8" fill="#8f8674" stroke="#1c1914"/>
        <text x="46" y="218" fill="#c9d49c" font-size="7.8" font-weight="800" text-anchor="middle">MEWS-W</text>
        <text x="46" y="248" fill="#98a8b2" font-size="7.0" text-anchor="middle">4.5 m Carts</text>
        <rect x="74" y="206" width="38" height="28" fill="#463b2d" stroke="#b8a582" stroke-dasharray="3 2"/>
        <text x="93" y="223" fill="#e6d6b5" font-size="6.8" font-weight="700" text-anchor="middle">WOOD YARD</text>

        <!-- West Arcade Shop (#10 Belethor — 4-Dormer Golden Shingle + 3.0 m Timber Porch) -->
        <rect x="114" y="166" width="76" height="68" fill="#8f6c42" stroke="#ffe4a8" stroke-width="1.5"/>
        <polygon points="108,166 152,118 196,166" fill="#cfa846" stroke="#fff2cf" stroke-width="1.5"/>
        <!-- Whitewashed clerestory frieze -->
        <rect x="118" y="156" width="68" height="10" fill="#d9d6cc" stroke="#302b24"/>
        <!-- 3.0 m Covered Timber Arcade Porch -->
        <polygon points="190,178 214,186 214,193 190,193" fill="#cfa846" stroke="#ffe4a8" stroke-width="1.2"/>
        <line x1="210" y1="193" x2="210" y2="234" stroke="#7c5630" stroke-width="4"/>
        <text x="152" y="109" fill="#ffe89e" font-size="8.2" font-weight="800" text-anchor="middle">#10 BELETHOR / WEST ARCADE</text>
        <text x="152" y="198" fill="#fff7e6" font-size="7.6" font-weight="700" text-anchor="middle">1-BAY SHOP (12×10.6 m)</text>
        <text x="206" y="172" fill="#9df0be" font-size="7.0" font-weight="800" text-anchor="middle">3m ARCADE</text>

        <!-- Central #5 Market Cobbles + Stalls + Great Conduit-Well -->
        <rect x="242" y="208" width="32" height="26" fill="#4a7fa3" stroke="#e8dec8"/>
        <rect x="358" y="208" width="32" height="26" fill="#9e3d3d" stroke="#e8dec8"/>
        <rect x="294" y="206" width="44" height="28" fill="#a8a090" stroke="#fff"/>
        <rect x="298" y="182" width="36" height="6" fill="#7c522c" stroke="#f0cc8c"/>
        <text x="316" y="174" fill="#7ef4ff" font-size="8.0" font-weight="800" text-anchor="middle">#01 WELL (+78.4 m)</text>
        <text x="316" y="250" fill="#cfe0e8" font-size="7.4" font-weight="700" text-anchor="middle">17.6 m OPEN PROMENADE + STALLS</text>

        <!-- East Arcade (+2.2 m Stepped Stone Shelf, +80.6 m): 3.0 m Porch + #6 Bannered Mare / #8 Arcadia -->
        <polygon points="468,148 446,156 446,163 468,163" fill="#cfa846" stroke="#ffe4a8" stroke-width="1.2"/>
        <line x1="450" y1="163" x2="450" y2="204" stroke="#7c5630" stroke-width="4"/>
        <rect x="468" y="128" width="84" height="76" fill="#9c553b" stroke="#ffd88a" stroke-width="1.6"/>
        <polygon points="462,128 510,82 558,128" fill="#c49c3d" stroke="#fff2cf" stroke-width="1.5"/>
        <rect x="502" y="72" width="16" height="14" fill="#5e4934" stroke="#ffd88a"/>
        <text x="510" y="64" fill="#ffd88a" font-size="8.4" font-weight="800" text-anchor="middle">#6 BANNERED MARE / #8 ARCADIA (+80.6 m)</text>
        <text x="510" y="166" fill="#fff7e6" font-size="7.8" font-weight="700" text-anchor="middle">TAPROOM + 8-10 ROOMS</text>
        <!-- Rear Courtyard & Stable Wing + MEWS-E -->
        <rect x="554" y="166" width="58" height="38" fill="#755a3e" stroke="#e8cf9b" stroke-width="1.3"/>
        <text x="583" y="188" fill="#fff5de" font-size="7.0" font-weight="800" text-anchor="middle">COURTYARD</text>
        <text x="583" y="198" fill="#9ef4ff" font-size="6.8" text-anchor="middle">&amp; SP-06E</text>
        <rect x="618" y="196" width="40" height="8" fill="#8f8674" stroke="#1c1914"/>
        <text x="638" y="188" fill="#c9d49c" font-size="7.8" font-weight="800" text-anchor="middle">MEWS-E</text>

        <!-- Layer 2 Underground Sewers (SEW-MKT-W, SEW-C, SEW-MKT-E!) -->
        <circle cx="52" cy="286" r="13" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="52" y="289" fill="#7ef4ff" font-size="6.6" font-weight="800" text-anchor="middle">SEW-W</text>
        <circle cx="316" cy="296" r="16" fill="#14232c" stroke="#35d4e8" stroke-width="2.0"/>
        <text x="316" y="299" fill="#7ef4ff" font-size="7.0" font-weight="800" text-anchor="middle">SEW-C</text>
        <circle cx="628" cy="274" r="13" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="628" y="277" fill="#7ef4ff" font-size="6.6" font-weight="800" text-anchor="middle">SEW-E</text>
        <polyline points="65,286 300,296" fill="none" stroke="#35d4e8" stroke-width="2.4" stroke-dasharray="5 3"/>
        <polyline points="615,274 332,296" fill="none" stroke="#35d4e8" stroke-width="2.4" stroke-dasharray="5 3"/>
        <text x="184" y="282" fill="#7ef4ff" font-size="7.4" font-weight="700" text-anchor="middle">L2 ROOF SNOWMELT + BAKER DRAIN</text>
        <text x="488" y="278" fill="#7ef4ff" font-size="7.4" font-weight="700" text-anchor="middle">L2 BREWHOUSE + HERB + LATRINE DRAIN</text>

        <!-- Bottom note -->
        <rect x="18" y="352" width="644" height="46" rx="5" fill="#18242e" stroke="#2e485c"/>
        <text x="340" y="370" fill="#9df0be" font-size="9.2" font-weight="800" text-anchor="middle">FUNCTIONAL VERTICAL SLICE COMPLETE: 165 m × 112 m MARKET PRECINCT READY FOR UE5 / BLENDER!</text>
        <text x="340" y="386" fill="#d8e6ed" font-size="8.4" text-anchor="middle">L3 Graded Benches + L2 Potable/Sewers + #01 Well + #02 36 Stalls + #03 6 Civic Amenities + #04 12 Arcade Shops &amp; Bannered Mare.</text>
      </svg>
    </div>
  </section>

  <!-- PANEL 3: ALL 13 COMMERCIAL STRUCTURES & SOCIAL SCALING MANIFEST -->
  <section class="card" style="grid-column: 1 / 3">
    <div class="chdr">
      <span class="t">3 · West &amp; East Commercial Arcade Manifest (12 Burgage Shops + Bannered Mare Courtyard · UE5 cm Coordinates)</span>
      <span class="s">Saved in state/asset_library.json · 100% Owned Fab Kitbash (Medieval Fantasy City Kit + Sewers Modular Kit)</span>
    </div>
    <div class="cbody pad">
      <table class="tbl">
        <thead><tr><th style="width:7%">ID</th><th style="width:24%">Shop / Trade Building</th><th style="width:20%">Social &amp; Business Scale</th><th style="width:11%">Dims (m)</th><th style="width:13%">UE5 cm</th><th style="width:25%">Architectural &amp; Logistics Role</th></tr></thead>
        <tbody id="bBody"></tbody>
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

const S = 3.55;
const cxSu = 477.2, cySu = 143.5;
const mx = suX => (suX - cxSu) * 1.2 * S;
const my = suY => -(suY - cySu) * 1.2 * S;
const polyStr = pts => pts.map(p => `${mx(p[0]).toFixed(1)},${my(p[1]).toFixed(1)}`).join(' ');

el('rect', { x: -345, y: -182, width: 690, height: 420, fill: '#171f26' });

// Graded Benches: West/Central (+78.4 m) & East Stepped Stone Terrace (+80.6 m)
el('rect', { x: mx(419), y: my(178), width: (509.5 - 419) * 1.2 * S, height: (178 - 84) * 1.2 * S, rx: 6, fill: '#222b33', stroke: '#3b4a56', 'stroke-width': 1.2 });
el('rect', { x: mx(509.5), y: my(178), width: (560 - 509.5) * 1.2 * S, height: (178 - 106) * 1.2 * S, rx: 6, fill: '#2a343d', stroke: '#d8c9a8', 'stroke-width': 1.6 });

// Rear Service Mews (MEWS-W & MEWS-E)
A.infra.service_mews_su.forEach(m => {
  el('polyline', { points: polyStr(m.pts), fill: 'none', stroke: '#5c6652', 'stroke-width': 14, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', opacity: 0.72 });
  el('polyline', { points: polyStr(m.pts), fill: 'none', stroke: '#c9d49c', 'stroke-width': 1.5, 'stroke-dasharray': '5 3' });
});
el('text', { x: mx(425) - 6, y: 0, fill: '#c9d49c', 'font-size': 7.4, 'font-weight': 800, 'text-anchor': 'middle', transform: `rotate(-90 ${(mx(425)-6).toFixed(1)} 0)` }).textContent = 'MEWS-W (4.5 m SERVICE)';
el('text', { x: mx(553) + 12, y: 0, fill: '#c9d49c', 'font-size': 7.4, 'font-weight': 800, 'text-anchor': 'middle', transform: `rotate(90 ${(mx(553)+12).toFixed(1)} 0)` }).textContent = 'MEWS-E (4.5 m SERVICE)';

// Shifted Layer 3 RT-2 Scarp
const yRt2 = my(178.0);
el('line', { x1: -320, y1: yRt2, x2: -24, y2: yRt2, stroke: '#b8944a', 'stroke-width': 7 });
el('line', { x1: 24, y1: yRt2, x2: 320, y2: yRt2, stroke: '#b8944a', 'stroke-width': 7 });

// Context: #01 Well + #02 Stalls + #03 Municipal Amenities (subtle)
el('circle', { cx: 0, cy: 0, r: 4.2 * S, fill: '#dfd5bf', stroke: '#1b1812', 'stroke-width': 1.4 });
(P.stalls || []).forEach(st => {
  const x = st.dx_m * S, y = -st.dy_m * S, w = st.w_m * S, d = st.d_m * S;
  el('rect', { x: x - w/2, y: y - d/2, width: w, height: d, fill: st.awning_hex, stroke: '#1b1812', 'stroke-width': 0.6, opacity: 0.65 });
});
(P.amenities || []).forEach(am => {
  const x = mx(am.world_su[0]), y = my(am.world_su[1]), w = am.w_m * S, d = am.d_m * S;
  el('rect', { x: x - w/2, y: y - d/2, width: w, height: d, rx: 2, fill: am.fill_hex, stroke: am.stroke_hex, 'stroke-width': 1.1, opacity: 0.72 });
});

// 3.0 m Continuous Covered Timber Arcade Colonnades
[...A.infra.west_arcade_porch_segments, ...A.infra.east_arcade_porch_segments].forEach(arc => {
  el('polygon', { points: polyStr(arc.pts_su), fill: '#cfa846', 'fill-opacity': 0.82, stroke: '#fff2cf', 'stroke-width': 1.1 });
});

// East Terrace Granite Stairs
A.infra.east_terrace_stairs_su.forEach(s => {
  const sx = mx(s.xy[0]), sy = my(s.xy[1]), h = s.w_m * S;
  el('rect', { x: sx - 5, y: sy - h/2, width: 10, height: h, fill: '#dcd2be', stroke: '#1c1914', 'stroke-width': 1.0 });
});

// Draw all 13 Asset #04 Commercial Buildings + Rear Work Yards!
A.buildings.forEach(b => {
  if (b.yard_su) {
    const yx = mx(b.yard_su[0]), yy = my(b.yard_su[1]), yw = b.yard_m[0] * S, yd = b.yard_m[1] * S;
    el('rect', { x: yx - yw/2, y: yy - yd/2, width: yw, height: yd, rx: 2, fill: 'rgba(110,122,94,0.34)', stroke: '#a8b594', 'stroke-width': 0.9, 'stroke-dasharray': '3 2' });
  }
  const x = mx(b.world_su[0]), y = my(b.world_su[1]), w = b.w_m * S, d = b.d_m * S;
  const g = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)})` });
  el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 2, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 2.1 : 1.2 }, g);
  // Roof ridge line
  el('line', { x1: 0, y1: -d/2 + 3, x2: 0, y2: d/2 - 3, stroke: b.roof_hex, 'stroke-width': 2.2 }, g);
  const tag = b.named_poi ? `#${b.named_poi} ${b.id}` : b.id;
  el('text', { y: 3, fill: b.named_poi ? '#fff6cc' : '#f2f6f8', 'font-size': b.named_poi ? 7.8 : 6.8, 'font-weight': 800, 'text-anchor': 'middle', stroke: '#0c1116', 'stroke-width': 2.0, 'paint-order': 'stroke' }, g).textContent = tag;
});

// Stone Fire Party-Walls
A.infra.fire_party_walls_su.forEach(fw => {
  el('line', { x1: mx(fw[0][0]), y1: my(fw[0][1]), x2: mx(fw[1][0]), y2: my(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 2.4 });
});

// Mews Fire Cisterns (SP-06W & SP-06E)
A.infra.mews_cisterns.forEach(c => {
  el('circle', { cx: mx(c.xy[0]), cy: my(c.xy[1]), r: 5.5, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 1.4 });
});

document.getElementById('bBody').innerHTML = A.buildings.map(b => `
  <tr>
    <td><span style="display:inline-block;width:8px;height:8px;background:${b.fill_hex};border:1px solid ${b.stroke_hex};border-radius:2px;margin-right:3px"></span><b style="color:${b.named_poi ? '#ffd875' : '#7ef4ff'}">${b.id}</b></td>
    <td><b style="color:${b.named_poi ? '#fff6d6' : '#e6eff5'}">${b.name}</b></td>
    <td style="color:${b.named_poi ? '#9df0be' : '#b8c8d2'}">${b.social_tier}</td>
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
    build_arcades_asset()


if __name__ == "__main__":
    main()
