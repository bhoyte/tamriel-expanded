"""Build Riverwood Atlas Sheet S12 (The buildings, drawn) from rooms.json painter-order shapes + S13 palette.

Reads dynamically at build time from:
  - pipeline/cities/riverwood/atlas/data/rooms.json (plans, section, sides sorted far-to-near + checks)
  - cities/riverwood/atlas/draft/S13.yaml (exact weathered/new surface colour palette)
  - cities/riverwood/atlas/buildings.yaml (rules & 53 furniture kind sizes)

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S12.html
"""
from __future__ import annotations

import json
import re

import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    sheet_nav_html,
    sheet_status,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S12.html"

PLAIN_NAMES = {
    "bed1": "Single bed",
    "bed2": "Double bed",
    "boxbed": "Box bed",
    "cot": "Child's cot",
    "pallet": "Straw pallet",
    "chest": "Storage chest",
    "wardrobe": "Wardrobe",
    "cupboard": "Cupboard",
    "shelf": "Wall shelf",
    "table": "Table",
    "tableset": "Table & benches",
    "roundtable": "Round table",
    "bench": "Bench",
    "stool": "Stool",
    "counter": "Counter",
    "hearth": "Open hearth",
    "firepit": "Long fire pit",
    "hoodhearth": "Hooded hearth",
    "flue": "Clay smoke flue",
    "forgehearth": "Forge hearth & hood",
    "cask200": "Water cask (200 L)",
    "barrel": "Barrel",
    "alecask": "Ale cask",
    "pails": "Water pails",
    "ashbox": "Stone ash box",
    "ladder": "Loft ladder",
    "stair": "Stair",
    "workbench": "Workbench",
    "quern": "Hand quern",
    "vat": "Brewing vat",
    "bin": "Grain/coal bin",
    "rack": "Storage rack",
    "tub": "Wash tub",
    "crateshelf": "Crate shelves",
    "peastack": "Pea sacks (5×25 kg)",
    "wheatstack": "Wheat sacks (5×40 kg)",
    "saltkegs": "Salt kegs",
    "cratestack": "Vented root crates",
    "crockrack": "Butter crock rack",
    "cheeserack": "Cheese rack",
    "coalbins": "Charcoal bins",
    "boardpile": "Stickered board stack",
    "shinglepile": "Split shingle stack",
    "oatchest": "Oat feed chest",
    "stall": "Horse stall",
    "anvil": "Anvil",
    "bellows": "Forge bellows",
    "trough": "Quench trough",
    "grindstone": "Grindstone",
    "sawframe": "Saw frame",
    "carriage": "Log carriage",
    "seat": "Privy seat",
    "sled": "Winter sled",
}


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "review", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "building data", s, flags=re.I)
    return s


def _plain_kind(k: str | None) -> str:
    if not k:
        return ""
    return PLAIN_NAMES.get(k, k)


def _human_level_name(name: str, z: float) -> str:
    nm = (name or "").strip()
    if nm:
        return nm
    if z < -0.5:
        return "Under-floor cellar"
    if z > 0.5:
        return "Loft / upper floor"
    return "Main floor"


def build() -> None:
    rj = json.loads((DATA_DIR / "rooms.json").read_text(encoding="utf-8"))
    hot = {}  # Walls a burning neighbour would light
    for x in json.loads((DATA_DIR / "firegap.json").read_text(encoding="utf-8"))["pairs"]:
        if x["walls_that_would_light"]:
            hot.setdefault(x["next_to_it"], set()).update(x["walls_that_would_light"])
    by = yaml.safe_load((ATLAS_DIR / "buildings.yaml").read_text(encoding="utf-8"))
    s13 = yaml.safe_load((ATLAS_DIR / "draft/S13.yaml").read_text(encoding="utf-8"))

    # Pull exact S13 weathered swatches
    surf_map = {sf["id"]: sf for sf in s13.get("surfaces", [])}
    palette = {
        "stone": surf_map.get("fieldstone_plinth", {}).get("weathered_hex", "#5f635c"),
        "plank": surf_map.get("horizontal_log", {}).get("weathered_hex", "#483b2e"),
        "tarred_plank": surf_map.get("tarred_plank", {}).get("weathered_hex", "#322820"),
        "log_and_plank": "#564433",
        "slats": surf_map.get("wattle_fence", {}).get("weathered_hex", "#6b5944"),
        "thatch": surf_map.get("reed_thatch", {}).get("weathered_hex", "#6e5f42"),
        "shingle": surf_map.get("pine_shingle", {}).get("weathered_hex", "#4b433b"),
        "turf": "#4a6643",
        "timber": surf_map.get("cut_lumber", {}).get("weathered_hex", "#887354"),
        "earth": surf_map.get("packed_earth", {}).get("weathered_hex", "#58493a"),
        "iron": surf_map.get("wrought_iron", {}).get("weathered_hex", "#4a382e"),
        "plaster": surf_map.get("lime_plaster", {}).get("weathered_hex", "#9c9384"),
    }

    raw_all = by.get("buildings", {})
    nh_open_map = {rm["id"]: bool(rm.get("open_to_roof")) for rm in by.get("new_home", {}).get("rooms", [])}
    bldgs_out = []
    for rb in rj["buildings"]:
        bid = rb["id"]
        raw = raw_all.get(bid, {})
        ref = raw_all.get(raw["same_as"], {}) if "same_as" in raw else raw
        if ref.get("base") == "new_home":
            open_map = dict(nh_open_map)
            outside_map = {}
        else:
            open_map = {rm["id"]: bool(rm.get("open_to_roof")) for rm in ref.get("rooms", [])}
            outside_map = {rm["id"]: bool(rm.get("outside")) for rm in ref.get("rooms", [])}
        if bid.startswith("NH-"):
            grp = "new_home"
        elif rb.get("people") and bid != "Sawmill":
            grp = "known_home"
        else:
            grp = "work_store"

        # Clean plans with human-readable level names
        plans_clean = []
        for pl in rb.get("plans", []):
            plans_clean.append({
                "z": float(pl.get("z", 0.0)),
                "name": _human_level_name(pl.get("name", ""), float(pl.get("z", 0.0))),
                "shapes": pl.get("shapes", []),
            })

        # Clean rooms list with plain names for items
        rooms_clean = []
        for rm in rb.get("rooms", []):
            items_list = []
            for it in rm.get("items", []):
                if isinstance(it, dict):
                    k = it.get("k") or it.get("kind") or ""
                    items_list.append({
                        "label": _plain_kind(k),
                        "k": k,
                        "note": _clean_prose(it.get("note", "")),
                    })
                else:
                    items_list.append({"label": _plain_kind(str(it)), "k": str(it), "note": ""})
            rooms_clean.append({
                "id": rm.get("id", rm.get("name", "")),
                "name": rm.get("name", rm.get("id", "")),
                "level": _human_level_name(rm.get("level", ""), float(rm.get("z", 0.0))),
                "z": float(rm.get("z", 0.0)),
                "area_m2": rm.get("m2", rm.get("area_m2", 0)),
                "open_to_roof": bool(rm.get("open_to_roof") or open_map.get(rm.get("id", ""), False)),
                "outside": bool(rm.get("outside") or outside_map.get(rm.get("id", ""), False)),
                "items": items_list,
            })

        bldgs_out.append({
            "id": bid,
            "group": grp,
            "known": bool(rb.get("known")),
            "size_m": rb.get("size_m", [10, 8]),
            "floor_m": rb.get("floor_m", 0),
            "ridge_m": rb.get("ridge_m", 6),
            "wall_top_m": rb.get("wall_top_m", 3),
            "cover": rb.get("cover", ""),
            "walls": rb.get("walls", ""),
            "people": rb.get("people", 0),
            "guests": rb.get("guests", 0),
            "work": _clean_prose(rb.get("work", "")),
            "game": rb.get("game") or {},
            "ours": [_clean_prose(x) for x in (rb.get("ours") or [])],
            "smoke": rb.get("smoke"),
            "logs_m3": rb.get("logs_m3") or {},
            "sleeps": rb.get("sleeps", 0),
            "holds": rb.get("holds") or [],
            "floor_m2": rb.get("floor_m2", 0),
            "window_m2": rb.get("window_m2", 0),
            "rooms_above_water_m": rb.get("rooms_above_water_m") or {},
            "floods": rb.get("floods") or [],
            "base_m": rb.get("base_m") or {},
            "steps": rb.get("steps", 0),
            "door_rise_m": rb.get("door_rise_m", 0),
            "plans": plans_clean,
            "section": rb.get("section") or {},
            "sides": rb.get("sides") or {},
            "rooms": rooms_clean,
            "problems": rb.get("problems") or [],
            "flipped": bool(raw.get("flip")),
            "steep": bool(raw.get("steep")),
            "trade": _clean_prose(raw.get("trade", "")),
        })

    kinds_out = [
        {
            "key": k,
            "label": _plain_kind(k),
            "size": v["size"],
            "sleeps": v.get("sleeps", 0),
            "fire": v.get("fire"),
        }
        for k, v in by.get("kinds", {}).items()
    ]

    payload = {
        "sheet": {
            "id": "S12",
            "title": "The buildings, drawn",
            "status": sheet_status("S12"),
            "question": "What does every Riverwood building look like in plan, cross-section and from all four sides — at true scale, in S13's weathered colours?",
            "note": _clean_prose(rj.get("note", "")),
        },
        "palette": palette,
        "totals": rj.get("totals", {}),
        "rules": by.get("rules", {}),
        "kinds": kinds_out,
        "plain_names": PLAIN_NAMES,
        "buildings": bldgs_out,
        "limits": [
            "Every plate draws measured posts, decks, rails, steps, crossed horns and sloping ground far-to-near.",
            f"Clay and limewash plaster covers {sum(map(len, hot.values()))} walls on {len(hot)} buildings, where a burning neighbour would set bare wood alight. Colours match S13's weathered palette.",
            "Known building shells come from the game; interior room layouts are ours.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S12"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S12"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB) — {len(bldgs_out)} buildings")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S12 — The Buildings, Drawn</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:8.8px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.blist{display:flex;flex-direction:column;gap:3px;max-height:360px;overflow-y:auto;padding-right:2px}
.bgrp{font-size:8px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:6px 0 2px}
.brow{background:#131d27;border:1px solid #1f2e3d;border-radius:5px;padding:4px 7px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:5px;font-size:9.8px}
.brow:hover,.brow.sel{border-color:var(--gold);background:#1b2936}
.bchip-g{font-size:7.6px;font-weight:800;padding:1px 4.5px;border-radius:3px;text-transform:uppercase;white-space:nowrap}
.bg-known{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.bg-new{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.bg-work{background:#2c2516;color:#f0c674;border:1px solid #9c7a33}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.1px;line-height:1.36}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.num-r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.hud-tl{max-width:calc(100% - 56px)}
.mapwrap{background:#0e1720}
.phone-plates{display:none}
@media (max-width:700px){
  .mapwrap{display:none!important}
  .phone-plates{display:flex!important;flex-direction:column;gap:12px;padding:10px;background:#070c10;order:1;width:100%}
  .pplate{background:#0b1116;border:1px solid var(--border);border-radius:8px;overflow:hidden;width:100%}
  .pplate-head{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 10px;background:#0f1821;border-bottom:1px solid #1e2d3b;font-size:14px!important;font-weight:700;color:var(--gold);flex-wrap:wrap}
  .pplate svg{width:100%;height:auto;display:block;background:#0e1720}
  .pplate-scale{display:flex;align-items:center;gap:8px;padding:6px 10px;background:#0b131b;border-top:1px solid #1c2a38;font-size:13px!important;color:var(--muted)}
  .pplate-sbar{height:6px;border:1.5px solid #e9eff5;border-top:none}
}
@media (max-width:900px){
  html,body{height:auto;overflow:auto;max-width:100vw;overflow-x:hidden}
  body{display:block}
  header{padding:8px 10px;gap:8px;max-width:100vw}
  .brand{flex-wrap:wrap;width:100%;max-width:100%}
  .brand > div{min-width:0;max-width:100%}
  h1{white-space:normal;font-size:16px;line-height:1.2}
  .sub{white-space:normal;line-height:1.3}
  .snav-wrap{flex-wrap:wrap;max-width:100%;border-radius:6px}
  .snav{padding:4px 7px;font-size:9.5px}
  .hcontrols{width:100%;flex-wrap:wrap;gap:5px}
  .workspace{display:flex;flex-direction:column;overflow:visible}
  .center{display:contents}
  .mapwrap{order:1;flex:none;height:56vh;touch-action:none}
  aside.right{order:2;border-left:none;overflow:visible;display:flex;flex-direction:column}
  #detailBox{order:-1;flex:none!important;overflow:visible!important}
  .bottom{order:3}
  aside.left{order:4;border-right:none;overflow:visible}
  .bottom,.bottom.tall,.bottom.expanded{height:auto}
  .btabs,.btabs .grp{flex-wrap:wrap;height:auto}
  .bbody{max-height:60vh;overflow:auto}
  .blist,.ilist{max-height:200px}
}
</style>
</head>
<body>
<svg id="sharedDefsSvg" aria-hidden="true" style="position:absolute;width:0;height:0;overflow:hidden" xmlns="http://www.w3.org/2000/svg"></svg>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S12</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; The Buildings, Drawn <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="modeSeg">
      <button data-m="main" class="active">Front &amp; Plan</button>
      <button data-m="elev">4 Sides &amp; Section</button>
      <button data-m="fronts">All 22 Fronts</button>
    </div>
    <div class="seg" id="quickSeg">
      <button data-b="Sleeping Giant Inn">Inn</button>
      <button data-b="Riverwood Trader">Trader</button>
      <button data-b="Alvor's house and forge">Alvor</button>
      <button data-b="Gerdur's house">Gerdur</button>
      <button data-b="NH-4">NH-4</button>
      <button data-b="Sawmill">Sawmill</button>
    </div>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div class="card">
      <div class="sect-title">Village Build Check</div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div>
      <div class="sect-title">Select Building (22)</div>
      <div class="blist" id="bList"></div>
    </div>
    <div class="lim-box">
      <div class="sect-title" style="color:var(--amber);margin-bottom:2px">Drawing Rules</div>
      <ul id="limitsList"></ul>
    </div>
  </aside>

  <div class="center">
    <div class="mapwrap" id="mapWrap">
      <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg"></svg>
      <div class="hud-tl" id="hudStatus"></div>
      <div class="hud-bl">
        <div><div class="scale-bar" id="scaleBar"></div><div id="scaleLabel" style="margin-top:2px;color:#cfdce8">2 m</div></div>
        <div id="hoverCoords" style="font-family:Consolas,monospace;color:#b8d4e3">Same scale &middot; S13 colours</div>
      </div>
      <div class="hud-br">
        <button class="zbtn" id="btnZoomIn" title="Zoom in">+</button>
        <button class="zbtn" id="btnZoomOut" title="Zoom out">&minus;</button>
        <button class="zbtn" id="btnReset" title="Fit drawing">&#x27F3;</button>
      </div>
    </div>
    <div id="phonePlates" class="phone-plates"></div>

    <div class="bottom tall" id="bottomDeck">
      <div class="btabs">
        <div class="grp">
          <button class="btab active" data-btab="rooms">1 &middot; Room &amp; Item List</button>
          <button class="btab" data-btab="fronts">2 &middot; All 22 Fronts Strip</button>
          <button class="btab" data-btab="all22">3 &middot; All 22 Buildings</button>
          <button class="btab" data-btab="stock">4 &middot; Beds &amp; Stock Fit</button>
          <button class="btab" data-btab="kinds">5 &middot; Rules &amp; Furniture Key</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-rooms"></div>
        <div id="btab-fronts" class="hidden"></div>
        <div id="btab-all22" class="hidden"></div>
        <div id="btab-stock" class="hidden"></div>
        <div id="btab-kinds" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div id="bMetaCard" class="card"></div>
    <div class="sect-title">Rooms <span id="roomCount" style="color:var(--muted)"></span></div>
    <div class="ilist" id="roomList"></div>
    <div class="card" id="detailBox" style="flex:1;overflow-y:auto"></div>
  </aside>
</div>

<script>
const D = __PAYLOAD__;
const P = D.palette;
const SVG_NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('mapSvg');
let curBId = 'Sleeping Giant Inn';
let curMode = 'main';
let selRoomId = null;

const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (n, d=1) => Number(n??0).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const curB = () => D.buildings.find(b => b.id === curBId) || D.buildings[0];
const plain = k => D.plain_names[k] || k;

// SVG <defs> subtle architectural surface patterns using S13 weathered palette
function addDefs(root){
  const defs = el('defs', {}, root);
  const mkPat = (id, w, hh, bg, draw) => {
    const pt = el('pattern', { id, width: w, height: hh, patternUnits: 'userSpaceOnUse' }, defs);
    el('rect', { width: w, height: hh, fill: bg }, pt);
    draw(pt);
  };
  mkPat('pat-stone', 12, 8, P.stone, p => {
    el('line', { x1:0, y1:4, x2:12, y2:4, stroke:'#3d413b', 'stroke-width':0.7 }, p);
    el('line', { x1:6, y1:0, x2:6, y2:4, stroke:'#3d413b', 'stroke-width':0.7 }, p);
    el('line', { x1:2, y1:4, x2:2, y2:8, stroke:'#3d413b', 'stroke-width':0.7 }, p);
    el('line', { x1:9, y1:4, x2:9, y2:8, stroke:'#3d413b', 'stroke-width':0.7 }, p);
  });
  mkPat('pat-plank', 6, 12, P.plank, p => {
    el('line', { x1:3, y1:0, x2:3, y2:12, stroke:'#30271e', 'stroke-width':0.6 }, p);
    el('line', { x1:6, y1:0, x2:6, y2:12, stroke:'#30271e', 'stroke-width':0.6 }, p);
  });
  mkPat('pat-tar', 6, 12, P.tarred_plank, p => {
    el('line', { x1:3, y1:0, x2:3, y2:12, stroke:'#1b1510', 'stroke-width':0.6 }, p);
  });
  mkPat('pat-log', 14, 7, P.log_and_plank, p => {
    el('line', { x1:0, y1:3.5, x2:14, y2:3.5, stroke:'#30251a', 'stroke-width':0.8 }, p);
    el('line', { x1:0, y1:7, x2:14, y2:7, stroke:'#30251a', 'stroke-width':0.8 }, p);
  });
  mkPat('pat-slats', 8, 5, P.slats, p => {
    el('line', { x1:0, y1:2.5, x2:8, y2:2.5, stroke:'#2e261c', 'stroke-width':0.9 }, p);
  });
  mkPat('pat-thatch', 10, 6, P.thatch, p => {
    el('line', { x1:2, y1:0, x2:0, y2:6, stroke:'#4d422c', 'stroke-width':0.7 }, p);
    el('line', { x1:7, y1:0, x2:5, y2:6, stroke:'#4d422c', 'stroke-width':0.7 }, p);
  });
  mkPat('pat-shingle', 8, 6, P.shingle, p => {
    el('line', { x1:0, y1:3, x2:8, y2:3, stroke:'#2b2621', 'stroke-width':0.7 }, p);
    el('line', { x1:4, y1:0, x2:4, y2:3, stroke:'#2b2621', 'stroke-width':0.6 }, p);
    el('line', { x1:1, y1:3, x2:1, y2:6, stroke:'#2b2621', 'stroke-width':0.6 }, p);
  });
  mkPat('pat-turf', 10, 6, P.turf, p => {
    el('line', { x1:2, y1:5, x2:3, y2:2, stroke:'#628258', 'stroke-width':0.8 }, p);
    el('line', { x1:7, y1:6, x2:8, y2:3, stroke:'#628258', 'stroke-width':0.8 }, p);
  });
  mkPat('pat-plaster', 12, 10, P.plaster || '#9c9384', p => {
    el('line', { x1:0, y1:3, x2:12, y2:4, stroke:'#857d70', 'stroke-width':0.55, 'stroke-opacity':0.6 }, p);
    el('line', { x1:2, y1:8, x2:10, y2:7, stroke:'#b0a798', 'stroke-width':0.55, 'stroke-opacity':0.6 }, p);
  });
}

function shapeStyle(m, sh){
  const map = {
    'stone':         { fill: 'url(#pat-stone)', stroke: '#3a3e38', sw: 0.7 },
    'plank':         { fill: 'url(#pat-plank)', stroke: '#292119', sw: 0.75 },
    'tarred plank':  { fill: 'url(#pat-tar)',   stroke: '#16110d', sw: 0.75 },
    'log and plank': { fill: 'url(#pat-log)',   stroke: '#2b2016', sw: 0.75 },
    'slats':         { fill: 'url(#pat-slats)', stroke: '#2b2218', sw: 0.7 },
    'thatch':        { fill: 'url(#pat-thatch)',stroke: '#3f3524', sw: 0.9 },
    'shingle':       { fill: 'url(#pat-shingle)',stroke:'#26211c', sw: 0.9 },
    'turf':          { fill: 'url(#pat-turf)',  stroke: '#34492f', sw: 0.9 },
    'plaster':       { fill: 'url(#pat-plaster)', stroke: '#6d665b', sw: 0.8 },
    'post':          { fill: '#5c4630', stroke: '#2b1e12', sw: 0.55 },
    'deck':          { fill: '#6d573d', stroke: '#342718', sw: 0.7 },
    'rail':          { fill: '#7c6447', stroke: '#2f2416', sw: 0.55 },
    'step':          { fill: '#766b5b', stroke: '#2e2a24', sw: 0.55 },
    'stair':         { fill: '#786144', stroke: '#2f2416', sw: 0.7 },
    'louvre':        { fill: '#3d342b', stroke: '#1f1914', sw: 0.7 },
    'horns':         { fill: 'none', stroke: '#8c6d45', sw: 1.5 },
    'door':          { fill: '#3c2a1c', stroke: '#9f8054', sw: 0.8 },
    'window':        { fill: '#c89b48', stroke: '#2a2219', sw: 0.75, op: 0.72 },
    'vent':          { fill: '#1a232b', stroke: '#4c5761', sw: 0.65 },
    'open':          { fill: '#141c24', stroke: '#4b5563', sw: 0.6 },
    'wall':          { fill: '#473d33', stroke: '#1f1914', sw: 0.7 },
    'floor':         { fill: '#6a553c', stroke: '#2d2318', sw: 0.65 },
    'beyond':        { fill: '#222b33', stroke: '#3b4652', sw: 0.55 },
    'room':          { fill: '#29241e', stroke: '#7c6b57', sw: 0.7 },
    'ground_floor':  { fill: '#222b34', stroke: '#556270', sw: 0.55, op: 0.6 },
    'doorway':       { fill: '#1b2630', stroke: '#e8c468', sw: 0.65 },
    'fire':          { fill: '#d95d1e', stroke: '#facc15', sw: 0.8 },
    'bed':           { fill: '#4e677d', stroke: '#a3bfd6', sw: 0.7 },
    'thing':         { fill: sh.k==='cask200'?'#28596e':(sh.k==='ashbox'?'#686e75':'#70563c'), stroke: sh.k==='cask200'?'#6ad0e0':'#2b2016', sw: 0.65 },
    'open_below':    { fill: 'none', stroke: '#64748b', sw: 0.65, dash: '3,2' },
    'roof_edge':     { fill: 'none', stroke: '#8c7a62', sw: 0.65, dash: '4,3' },
  };
  return map[m] || { fill: '#475569', stroke: '#1e293b', sw: 0.6 };
}

function pts(arr, ox, oy, sc, flipY){
  return arr.map(p => `${(ox + p[0]*sc).toFixed(2)},${(oy + (flipY ? -p[1]*sc : p[1]*sc)).toFixed(2)}`).join(' ');
}

function drawShapeList(parent, shapes, ox, oy, sc, flipY, interactive, minLabelFs = 7.2){
  const labels = [];
  shapes.forEach(sh => {
    const st = shapeStyle(sh.m, sh);
    const pArr = sh.p || [];
    if (!pArr.length) return;
    if (sh.line){
      el('polyline', { points: pts(pArr, ox, oy, sc, flipY), fill: 'none', stroke: st.stroke, 'stroke-width': Math.max(1.2, st.sw * sc / 16), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, parent);
      return;
    }
    const attrs = {
      points: pts(pArr, ox, oy, sc, flipY),
      fill: st.fill,
      stroke: st.stroke,
      'stroke-width': st.sw,
    };
    if (st.op !== undefined) attrs['fill-opacity'] = st.op;
    if (st.dash) attrs['stroke-dasharray'] = st.dash;
    if (sh.room && sh.room === selRoomId) { attrs.stroke = '#e8c468'; attrs['stroke-width'] = 2.1; }
    const poly = el('polygon', attrs, parent);
    if (sh.k || sh.t){
      const lbl = sh.k ? plain(sh.k) : sh.t;
      el('title', {}, poly).textContent = lbl;
    }
    if (interactive && sh.room){
      poly.style.cursor = 'pointer';
      poly.onclick = () => selectRoom(sh.room);
    }
    // Cross mullions on elevation windows
    if (flipY && sh.m === 'window' && pArr.length >= 4){
      const xs = pArr.map(q=>q[0]), ys = pArr.map(q=>q[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const xm = (x0+x1)/2, ym = (y0+y1)/2;
      el('line', { x1: ox+xm*sc, y1: oy-y0*sc, x2: ox+xm*sc, y2: oy-y1*sc, stroke: '#2c2218', 'stroke-width': 0.55 }, parent);
      el('line', { x1: ox+x0*sc, y1: oy-ym*sc, x2: ox+x1*sc, y2: oy-ym*sc, stroke: '#2c2218', 'stroke-width': 0.55 }, parent);
    }
    // Queue room labels to paint ON TOP of all beds/furniture
    if (!flipY && sh.m === 'room' && sh.t && pArr.length >= 4){
      const xs = pArr.map(q=>q[0]), ys = pArr.map(q=>q[1]);
      const cx = (Math.min(...xs)+Math.max(...xs))/2, cy = (Math.min(...ys)+Math.max(...ys))/2;
      const rw = (Math.max(...xs)-Math.min(...xs))*sc;
      labels.push({ x: ox+cx*sc, y: oy+cy*sc, text: sh.t, rw, fs: Math.max(minLabelFs, Math.min(14, rw/9)) });
    }
  });
  labels.forEach(lb => {
    const words = String(lb.text).split(/\s+/);
    const approxW = lb.text.length * lb.fs * 0.54;
    let lines = [lb.text];
    if (approxW > lb.rw * 0.92 && words.length >= 2){
      let best = 1, bestMax = Infinity;
      for (let i = 1; i < words.length; i++){
        const l1 = words.slice(0, i).join(' '), l2 = words.slice(i).join(' ');
        const mx = Math.max(l1.length, l2.length);
        if (mx < bestMax){ bestMax = mx; best = i; }
      }
      lines = [words.slice(0, best).join(' '), words.slice(best).join(' ')];
    }
    const t = el('text', { x: lb.x, y: lb.y, 'text-anchor': 'middle', fill: '#f8fafc', 'font-size': lb.fs, 'font-weight': 800, stroke: '#0b131b', 'stroke-width': lb.fs >= 11 ? 3.0 : 2.6, 'paint-order': 'stroke', 'pointer-events': 'none' }, parent);
    if (lines.length === 1){
      t.textContent = lines[0];
    } else {
      const startDy = -((lines.length - 1) * 0.55);
      lines.forEach((ln, li) => {
        const ts = el('tspan', { x: lb.x, dy: li === 0 ? `${startDy.toFixed(2)}em` : '1.1em' }, t);
        ts.textContent = ln;
      });
    }
  });
}

function drawGround(parent, grPts, ox, oy, sc, bottomZ){
  if (!grPts || !grPts.length) return;
  const xs = grPts.map(p=>p[0]);
  const x0 = xs[0], x1 = xs[xs.length-1];
  const polyPts = [...grPts, [x1, bottomZ], [x0, bottomZ]];
  el('polygon', { points: pts(polyPts, ox, oy, sc, true), fill: P.earth, 'fill-opacity': 0.85 }, parent);
  el('polyline', { points: pts(grPts, ox, oy, sc, true), fill: 'none', stroke: '#6c8a56', 'stroke-width': 1.8 }, parent);
}

function drawBar18(parent, x, baseY, sc, fs = 7.8){
  const h18 = 1.8 * sc;
  el('line', { x1: x, y1: baseY, x2: x, y2: baseY - h18, stroke: '#e8c468', 'stroke-width': 1.8 }, parent);
  el('line', { x1: x-4, y1: baseY, x2: x+4, y2: baseY, stroke: '#e8c468', 'stroke-width': 1.2 }, parent);
  el('line', { x1: x-4, y1: baseY-h18, x2: x+4, y2: baseY-h18, stroke: '#e8c468', 'stroke-width': 1.2 }, parent);
  const t = el('text', { x: x-5, y: baseY - h18/2 + fs*0.35, 'text-anchor': 'end', fill: '#e8c468', 'font-size': fs, 'font-weight': 700 }, parent);
  t.textContent = '1.8 m';
}

function sideBounds(sideObj){
  let minY = -0.6, maxY = 4.0, minX = -1.5, maxX = (sideObj.wide_m || 10) + 1.5;
  (sideObj.shapes || []).forEach(s => (s.p||[]).forEach(p => { if (p[1]<minY) minY=p[1]; if (p[1]>maxY) maxY=p[1]; if (p[0]<minX) minX=p[0]; if (p[0]>maxX) maxX=p[0]; }));
  (sideObj.ground || []).forEach(p => { if (p[1]<minY) minY=p[1]; if (p[0]<minX) minX=p[0]; if (p[0]>maxX) maxX=p[0]; });
  return { minX, maxX, minY, maxY };
}

function drawElevationBlock(parent, title, sideObj, ox, baseY, sc){
  const bd = sideBounds(sideObj);
  const t = el('text', { x: ox, y: baseY - bd.maxY*sc - 10, fill: '#e8c468', 'font-size': 10.5, 'font-weight': 800, 'letter-spacing': '0.05em' }, parent);
  t.textContent = title;
  drawGround(parent, sideObj.ground, ox, baseY, sc, bd.minY - 0.6);
  drawShapeList(parent, sideObj.shapes || [], ox, baseY, sc, true, false);
  drawBar18(parent, ox - 8, baseY, sc);
  return bd;
}

let view = { x: 0, y: 0, w: 900, h: 600 };
let plateW = 900, plateH = 600;
let curScale = 28;
function fitPlate(){
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  let vw = plateW, vh = plateW / ar;
  if (vh < plateH) { vh = plateH; vw = plateH * ar; }
  view = { x: (plateW - vw)/2, y: (plateH - vh)/2, w: vw, h: vh };
  applyView();
}
function applyView(){
  svg.setAttribute('viewBox', `${view.x.toFixed(2)} ${view.y.toFixed(2)} ${view.w.toFixed(2)} ${view.h.toFixed(2)}`);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const pxPerM = rect.width ? (rect.width * curScale) / view.w : curScale;
  const nice = [1, 2, 5, 10].find(m => m * pxPerM >= 55) || 10;
  document.getElementById('scaleBar').style.width = `${Math.round(nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
}

function renderPhonePlates(){
  const wrap = document.getElementById('phonePlates');
  if (!wrap) return;
  wrap.innerHTML = '';
  const targetW = 360;
  function makeCard(title, subtitle, sc, vh, drawFn){
    const card = document.createElement('div');
    card.className = 'pplate';
    card.innerHTML = `<div class="pplate-head"><span>${h(title)}</span><span style="color:#b8cbde;font-size:13px">${h(subtitle)}</span></div>`;
    const psvg = document.createElementNS(SVG_NS, 'svg');
    psvg.setAttribute('viewBox', `0 0 ${targetW} ${Math.max(120, Math.round(vh))}`);
    drawFn(psvg);
    card.appendChild(psvg);
    const nice = [1, 2, 5, 10].find(m => m * sc >= 48) || 10;
    const barW = Math.min(180, Math.round(nice * sc));
    const sdiv = document.createElement('div');
    sdiv.className = 'pplate-scale';
    sdiv.innerHTML = `<div class="pplate-sbar" style="width:${barW}px"></div><span>${nice} m</span><span style="margin-left:auto">Full width &middot; own scale</span>`;
    card.appendChild(sdiv);
    wrap.appendChild(card);
  }
  function addSideCard(title, sideObj, onClick){
    if (!sideObj || !(sideObj.shapes || []).length) return;
    const bd = sideBounds(sideObj);
    const spanX = Math.max(bd.maxX - bd.minX, sideObj.wide_m || 6);
    const sc = Math.min(34, (targetW - 62) / spanX);
    const ox = 46 - bd.minX * sc;
    const baseY = 18 + bd.maxY * sc;
    const vh = baseY + Math.abs(Math.min(bd.minY, -0.8)) * sc + 16;
    makeCard(title, `${sideObj.wide_m || '?'} m wide`, sc, vh, psvg => {
      drawGround(psvg, sideObj.ground, ox, baseY, sc, bd.minY - 0.6);
      drawShapeList(psvg, sideObj.shapes || [], ox, baseY, sc, true, false, 12);
      drawBar18(psvg, Math.max(38, ox - 6), baseY, sc, 11.5);
      if (onClick) { psvg.style.cursor = 'pointer'; psvg.onclick = onClick; }
    });
  }
  function addPlanCard(b, pl){
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    (pl.shapes || []).forEach(s => (s.p || []).forEach(p => {
      if (p[0] < minX) minX = p[0]; if (p[0] > maxX) maxX = p[0];
      if (p[1] < minY) minY = p[1]; if (p[1] > maxY) maxY = p[1];
    }));
    if (!isFinite(minX)) { minX = 0; maxX = b.size_m[0]; minY = 0; maxY = b.size_m[1]; }
    minX -= 0.6; maxX += 0.6; minY -= 0.6; maxY += 0.6;
    const spanX = Math.max(maxX - minX, 3);
    const spanY = Math.max(maxY - minY, 3);
    const sc = Math.min(34, (targetW - 24) / spanX);
    const ox = (targetW - spanX * sc) / 2 - minX * sc;
    const oy = 16 - minY * sc;
    const vh = 32 + spanY * sc;
    makeCard(`${pl.name}`, `${(maxX-minX-1.2).toFixed(1)} × ${(maxY-minY-1.2).toFixed(1)} m`, sc, vh, psvg => {
      drawShapeList(psvg, pl.shapes || [], ox, oy, sc, false, true, 12);
    });
  }
  if (curMode === 'fronts'){
    D.buildings.forEach(bd => {
      addSideCard(`${bd.id}`, bd.sides.front, () => { curMode = 'main'; syncModeBtns(); selectBuilding(bd.id); });
    });
    return;
  }
  const b = curB();
  const plansOrd = [...b.plans].sort((a,c) => (Math.abs(a.z)<0.1?-1:0) - (Math.abs(c.z)<0.1?-1:0) || a.z - c.z);
  addSideCard(`Front — ${b.id}`, b.sides.front);
  plansOrd.forEach(pl => addPlanCard(b, pl));
  addSideCard(`Section (front → back)`, b.section);
  ['back','left','right'].forEach(sd => {
    if (b.sides[sd]) addSideCard(`${sd[0].toUpperCase()+sd.slice(1)} side`, b.sides[sd]);
  });
}

function renderDrawing(){
  const b = curB();
  svg.innerHTML = '';
  const root = el('g', {}, svg);

  if (curMode === 'fronts'){
    // Same-scale skyline strip of all 22 building fronts across 3 neat rows
    const sc = 12; curScale = sc;
    const rows = [
      D.buildings.slice(0, 6),
      D.buildings.slice(6, 13),
      D.buildings.slice(13),
    ];
    let yOff = 152, maxX = 400;
    rows.forEach((grp, ri) => {
      let xOff = 48;
      drawBar18(root, xOff - 14, yOff, sc);
      const rLbl = el('text', { x: 16, y: yOff - 134, fill: '#94a3b8', 'font-size': 9.5, 'font-weight': 800, 'letter-spacing': '0.07em' }, root);
      rLbl.textContent = ri===0 ? 'KNOWN HOMES (6)' : (ri===1 ? 'NEW HOMES & SAWMILL (7)' : 'STORES, STABLES & PRIVIES (9)');
      grp.forEach(bd => {
        const fr = bd.sides.front;
        if (!fr) return;
        const g = el('g', { style: 'cursor:pointer' }, root);
        g.onclick = () => { curMode = 'main'; syncModeBtns(); selectBuilding(bd.id); };
        const bdBox = sideBounds(fr);
        drawGround(g, fr.ground, xOff, yOff, sc, -1.8);
        drawShapeList(g, fr.shapes || [], xOff, yOff, sc, true, false);
        const nt = el('text', { x: xOff + (fr.wide_m||8)*sc/2, y: yOff + 26, 'text-anchor': 'middle', fill: bd.id===curBId?'#e8c468':'#e2e8f0', 'font-size': 8.5, 'font-weight': 700 }, g);
        nt.textContent = `${bd.id} (${bd.ridge_m} m)`;
        xOff += Math.max(bdBox.maxX, fr.wide_m||8)*sc + 34;
        if (xOff > maxX) maxX = xOff;
      });
      yOff += 206;
    });
    plateW = maxX + 30; plateH = yOff - 150;
    document.getElementById('hudStatus').innerHTML = `<b>All 22 Fronts — same metre scale</b> &middot; Gold bar = 1.8 m &middot; Click any facade to open its full sheet`;
    fitPlate();
    renderPhonePlates();
    return;
  }

  if (curMode === 'main'){
    // BIG Front elevation + Main floor plan (tight packing so drawings dominate the plate!)
    const sc = 30; curScale = sc;
    const fr = b.sides.front;
    const fbd = sideBounds(fr);
    const fx = 42, fBaseY = 30 + fbd.maxY * sc;
    drawElevationBlock(root, `FRONT — ${b.id} (${b.size_m[0]} m wide · ridge ${b.ridge_m} m above floor)`, fr, fx, fBaseY, sc);

    const plansOrd = [...b.plans].sort((a,c) => (Math.abs(a.z)<0.1?-1:0) - (Math.abs(c.z)<0.1?-1:0) || a.z - c.z);
    const wideLayout = b.size_m[0] <= 13.5;
    let px = wideLayout ? fx + Math.max(fbd.maxX, b.size_m[0])*sc + 56 : 42;
    let py = wideLayout ? 34 : fBaseY + Math.abs(Math.min(fbd.minY, -1.0))*sc + 34;
    let maxX = Math.max(px, fx + Math.max(fbd.maxX, b.size_m[0])*sc + 28);
    let maxY = fBaseY + Math.abs(Math.min(fbd.minY, -1.0))*sc + 24;

    plansOrd.forEach((pl, i) => {
      const pt = el('text', { x: px, y: py - 8, fill: '#e8c468', 'font-size': 10.5, 'font-weight': 800, 'letter-spacing': '0.05em' }, root);
      pt.textContent = `${pl.name.toUpperCase()} · ${b.size_m[0]} × ${b.size_m[1]} m`;
      drawShapeList(root, pl.shapes || [], px, py, sc, false, true);
      maxX = Math.max(maxX, px + b.size_m[0]*sc + 24);
      maxY = Math.max(maxY, py + b.size_m[1]*sc + 24);
      if (i === 0 && plansOrd.length > 1) {
        if (wideLayout) { py += b.size_m[1]*sc + 32; }
        else { px += b.size_m[0]*sc + 32; }
      } else {
        px += b.size_m[0]*sc + 32;
      }
    });
    plateW = maxX + 16; plateH = maxY + 14;
    document.getElementById('hudStatus').innerHTML = `<b>${h(b.id)}</b> &middot; ${b.size_m[0]}×${b.size_m[1]} m &middot; ${h(b.cover)} roof &middot; ${h(b.walls)} walls${b.flipped?' · flipped':''} &middot; S13 weathered palette`;
    fitPlate();
    renderPhonePlates();
    return;
  }

  // 4 Sides & Cross-Section mode (all large!)
  const sc = 22; curScale = sc;
  const sec = b.section || {};
  const sbd = sideBounds(sec);
  const sBaseY = 44 + sbd.maxY * sc;
  drawElevationBlock(root, `SECTION (front → back) · ${b.id}`, sec, 52, sBaseY, sc);
  let rx = 52 + Math.max(sbd.maxX, b.size_m[1])*sc + 72;
  let maxX = rx, maxY = sBaseY + Math.abs(Math.min(sbd.minY, -1.2))*sc + 42;
  const fr = b.sides.front;
  if (fr){
    const fbd = sideBounds(fr);
    drawElevationBlock(root, `FRONT (${fr.wide_m} m)`, fr, rx, sBaseY, sc);
    maxX = Math.max(maxX, rx + Math.max(fbd.maxX, fr.wide_m)*sc + 40);
  }
  const row2Y = maxY + 14;
  let bx = 52;
  let row2Base = row2Y;
  ['back','left','right'].forEach(sd => {
    const so = b.sides[sd]; if (!so) return;
    const bd = sideBounds(so);
    row2Base = Math.max(row2Base, row2Y + bd.maxY * sc);
  });
  ['back','left','right'].forEach(sd => {
    const so = b.sides[sd]; if (!so) return;
    const bd = sideBounds(so);
    drawElevationBlock(root, `${sd.toUpperCase()} (${so.wide_m} m)`, so, bx, row2Base, sc);
    bx += Math.max(bd.maxX, so.wide_m)*sc + 68;
    maxX = Math.max(maxX, bx);
    maxY = Math.max(maxY, row2Base + Math.abs(Math.min(bd.minY, -1.2))*sc + 36);
  });
  plateW = maxX + 24; plateH = maxY + 20;
  document.getElementById('hudStatus').innerHTML = `<b>${h(b.id)} — Cross-Section &amp; All 4 Sides</b> &middot; Far-to-near order with posts, rails, steps, horns &amp; ground slope`;
  fitPlate();
  renderPhonePlates();
}

function renderSidebar(){
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const t = D.totals;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${D.buildings.length}</div><div class="k">Buildings · 0 problems</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">${t.beds ?? 54}</div><div class="k">Bed spots (44 + 10)</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${t.new_homes_logs_m3 ?? 0} m³</div><div class="k">6 new homes logs</div></div>
    <div class="kpi"><div class="v" style="color:var(--amber)">${t.years_of_spare_wood ?? 0} yr</div><div class="k">${t.spare_logs_m3_year ?? 0} m³/yr spare</div></div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
  renderBList();
}
function renderBList(){
  const groups = [['known_home','Known Homes (6)'],['new_home','New Homes'],['work_store','Mill, Stores & Privies (10)']];
  document.getElementById('bList').innerHTML = groups.map(([gk, gl]) => {
    const rows = D.buildings.filter(b => b.group === gk);
    const chipCls = gk==='known_home'?'bg-known':(gk==='new_home'?'bg-new':'bg-work');
    return `<div class="bgrp">${gl}</div>` + rows.map(b => `<div class="brow ${b.id===curBId?'sel':''}" data-bid="${h(b.id)}"><span>${h(b.id)}</span><span class="bchip-g ${chipCls}">${fmt(b.size_m[0],0)}×${fmt(b.size_m[1],0)}</span></div>`).join('');
  }).join('');
  document.querySelectorAll('.brow').forEach(r => r.onclick = () => selectBuilding(r.dataset.bid));
}
function syncModeBtns(){
  document.querySelectorAll('#modeSeg button').forEach(x => x.classList.toggle('active', x.dataset.m === curMode));
}
function selectBuilding(id){
  curBId = id; selRoomId = null;
  document.querySelectorAll('#quickSeg button').forEach(x => x.classList.toggle('active', x.dataset.b === id));
  renderBList(); renderDrawing(); renderRightPanel(); renderRoomsTab();
}
function selectRoom(rid){ selRoomId = rid; renderDrawing(); renderRightPanel(); }

function renderRightPanel(){
  const b = curB();
  const lg = b.logs_m3 || {};
  document.getElementById('bMetaCard').innerHTML = `
    <div style="font-size:12.6px;font-weight:800;color:#fff">${h(b.id)}</div>
    <div style="font-size:8.8px;color:var(--muted)">${b.size_m[0]}×${b.size_m[1]} m · Ridge ${b.ridge_m} m · ${b.steps} steps · ${b.sleeps} bed spot(s)${b.guests?' · '+b.guests+' guests':''}</div>
    ${lg.all?`<div style="font-size:8.4px;color:#f0c674;margin-top:2px"><b>Logs:</b> ${lg.all} m³ (frame ${lg.frame} · walls ${lg.walls} · floors ${lg.floors} · roof ${lg.roof})</div>`:''}
    ${b.smoke?`<div style="font-size:8.4px;color:#ffd089;margin-top:2px"><b>Smoke:</b> ${h(b.smoke.how)}</div>`:''}
    ${b.game?.has?`<div style="font-size:8.3px;color:#8be3b5;margin-top:2px"><b>Game:</b> ${h(b.game.has)}</div>`:''}
    ${b.ours?.length?`<div style="font-size:8.3px;color:#d6b8ff;margin-top:2px"><b>Ours:</b> ${b.ours.map(h).join(' · ')}</div>`:''}`;
  document.getElementById('roomCount').textContent = `${b.rooms.length} rooms`;
  document.getElementById('roomList').innerHTML = b.rooms.map(rm => `<div class="irow ${rm.id===selRoomId?'sel':''}" data-rid="${h(rm.id)}"><span>${h(rm.name)} <span style="color:var(--muted);font-size:8.4px">(${h(rm.level)})</span></span><span class="bchip-g bg-new">${rm.area_m2} m²</span></div>`).join('');
  document.querySelectorAll('#roomList .irow').forEach(r => r.onclick = () => selectRoom(r.dataset.rid));
  const rm = b.rooms.find(r => r.id === selRoomId) || b.rooms[0];
  if (rm){
    const grouped = {};
    rm.items.forEach(it => { const key = it.label + (it.note?' — '+it.note:''); grouped[key] = (grouped[key]||0) + 1; });
    document.getElementById('detailBox').innerHTML = `
      <div style="font-size:11.2px;font-weight:800;color:#fff">${h(rm.name)}</div>
      <div style="font-size:8.6px;color:var(--muted);margin-bottom:5px">${h(rm.level)} · ${rm.area_m2} m²${rm.open_to_roof?' · open to roof':''}${rm.outside?' · open/outside':''}</div>
      <ul style="padding-left:15px;font-size:9px;line-height:1.45;color:#dbe8f5">${Object.entries(grouped).map(([k,c])=>`<li><b>${c>1?c+'× ':''}</b>${h(k)}</li>`).join('') || '<li>Open floor / bulk storage</li>'}</ul>`;
  }
}

function renderRoomsTab(){
  const b = curB();
  document.getElementById('btab-rooms').innerHTML = `<table><thead><tr><th>Room</th><th>Level</th><th class="num-r">Area m²</th><th>Open roof?</th><th>Fixtures &amp; notes</th></tr></thead><tbody>${b.rooms.map(rm=>`<tr style="cursor:pointer" onclick="selectRoom('${rm.id}')"><td><b>${h(rm.name)}</b></td><td>${h(rm.level)}</td><td class="num-r">${rm.area_m2}</td><td>${rm.open_to_roof?'Yes':'No'}</td><td style="font-size:8.5px;color:#cbd8e5">${rm.items.map(it=>h(it.label+(it.note?' ('+it.note+')':''))).join(', ')||'Open floor'}</td></tr>`).join('')}</tbody></table>`;
}

function renderStaticTabs(){
  // Miniature SVG skyline strip inside bottom tab 2
  const sc = 8;
  let stripSvg = `<svg viewBox="0 0 ${D.buildings.length*115+40} 150" style="width:100%;min-width:1400px;height:165px;background:#0e1720;border:1px solid #243546;border-radius:6px"><defs>`;
  stripSvg += `<pattern id="ms-st" width="8" height="6" patternUnits="userSpaceOnUse"><rect width="8" height="6" fill="${P.stone}"/></pattern>`;
  stripSvg += `</defs>`;
  let x = 28;
  const baseY = 112;
  stripSvg += `<line x1="12" y1="${baseY}" x2="12" y2="${baseY-1.8*sc}" stroke="#e8c468" stroke-width="2"/><text x="14" y="${baseY-1.8*sc+4}" fill="#e8c468" font-size="8">1.8 m</text>`;
  D.buildings.forEach(bd => {
    const fr = bd.sides.front; if (!fr) return;
    const fCol = bd.cover.includes('thatch') ? P.thatch : (bd.cover.includes('turf') ? P.turf : P.shingle);
    const w = fr.wide_m || 6;
    stripSvg += `<g style="cursor:pointer" onclick="curMode='main';syncModeBtns();selectBuilding('${bd.id.replace(/'/g,"\\'")}')">`;
    (fr.shapes||[]).forEach(sh => {
      if (sh.line) { stripSvg += `<polyline points="${sh.p.map(p=>`${(x+p[0]*sc).toFixed(1)},${(baseY-p[1]*sc).toFixed(1)}`).join(' ')}" fill="none" stroke="${P.timber}" stroke-width="1"/>`; }
      else {
        const fc = sh.m==='thatch'?P.thatch:(sh.m==='shingle'?P.shingle:(sh.m==='turf'?P.turf:(sh.m==='stone'?P.stone:(sh.m==='window'?'#c89b48':(sh.m==='door'?'#3c2a1c':(sh.m==='plank'?P.plank:(sh.m==='tarred plank'?P.tarred_plank:(sh.m==='log and plank'?P.log_and_plank:P.timber))))))));
        stripSvg += `<polygon points="${sh.p.map(p=>`${(x+p[0]*sc).toFixed(1)},${(baseY-p[1]*sc).toFixed(1)}`).join(' ')}" fill="${fc}" stroke="#1c1916" stroke-width="0.35"/>`;
      }
    });
    stripSvg += `<text x="${x+w*sc/2}" y="${baseY+18}" text-anchor="middle" fill="#e2e8f0" font-size="7.5">${h(bd.id.replace(" house and forge","").replace("'s house",""))}</text>`;
    stripSvg += `<text x="${x+w*sc/2}" y="${baseY+28}" text-anchor="middle" fill="#94a3b8" font-size="6.8">${bd.ridge_m} m</text></g>`;
    x += w*sc + 18;
  });
  stripSvg += `</svg>`;
  document.getElementById('btab-fronts').innerHTML = `<div style="overflow-x:auto">${stripSvg}</div><div style="font-size:8.5px;color:var(--muted);margin-top:4px">Every front drawn at exact same metre scale (gold bar = 1.8 m). Click <b>All 22 Fronts</b> in the header for the full zoomable plate.</div>`;

  document.getElementById('btab-all22').innerHTML = `<table><thead><tr><th>Building</th><th>Size m</th><th>Roof</th><th>Walls</th><th class="num-r">Ridge m</th><th class="num-r">Logs m³</th><th class="num-r">Rooms</th><th class="num-r">Beds</th><th class="num-r">Win m²</th></tr></thead><tbody>${D.buildings.map(b=>`<tr style="cursor:pointer" onclick="selectBuilding('${b.id.replace(/'/g,"\\'")}')"><td><b>${h(b.id)}</b></td><td>${b.size_m[0]}×${b.size_m[1]}</td><td>${h(b.cover)}</td><td>${h(b.walls)}</td><td class="num-r">${b.ridge_m}</td><td class="num-r">${b.logs_m3?.all??'—'}</td><td class="num-r">${b.rooms.length}</td><td class="num-r">${b.sleeps}</td><td class="num-r">${b.window_m2}</td></tr>`).join('')}</tbody></table>`;

  const stRows = D.buildings.filter(b => b.holds && b.holds.length);
  document.getElementById('btab-stock').innerHTML = `<table><thead><tr><th>Building</th><th>Verified stock holds / needs / peak</th></tr></thead><tbody>${stRows.map(b=>`<tr style="cursor:pointer" onclick="selectBuilding('${b.id.replace(/'/g,"\\'")}')"><td><b>${h(b.id)}</b></td><td style="font-size:8.6px">${b.holds.map(x=>`<b>${h(x.goods.join('/'))}</b>: holds ${x.holds} / needs ${x.needs} (peak ${x.most})`).join(' · ')}</td></tr>`).join('')}</tbody></table>`;

  document.getElementById('btab-kinds').innerHTML = `<div class="meta-box"><b>Surface key (S13 weathered):</b> <span style="display:inline-block;width:11px;height:11px;background:${P.plaster||'#9c9384'};border:1px solid #6d665b;vertical-align:middle;margin:0 3px"></span><b>Clay &amp; limewash plaster</b> — four fire-shielded exterior walls (WK-stables front, NH-4 front, NH-2 back, ST-granary front; stops radiant heat from a burning Inn or Trader, not windborne sparks). &middot; <b>Clearance rules:</b> ${Object.entries(D.rules).map(([k,v])=>`<b>${h(k.replace(/_/g,' '))}:</b> ${h(v)}`).join(' &middot; ')}</div><table><thead><tr><th>Furniture / Fixture</th><th class="num-r">Width m</th><th class="num-r">Depth m</th><th class="num-r">Height m</th><th>Notes</th></tr></thead><tbody>${D.kinds.map(k=>`<tr><td><b>${h(k.label)}</b></td><td class="num-r">${k.size[0]}</td><td class="num-r">${k.size[1]}</td><td class="num-r">${k.size[2]}</td><td>${k.sleeps?`Sleeps ${k.sleeps}`:''}${k.fire?`Fire: ${h(k.fire)}`:''}</td></tr>`).join('')}</tbody></table>`;
}

function switchBTab(t){
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['rooms','fronts','all22','stock','kinds'].forEach(k => document.getElementById('btab-'+k).classList.toggle('hidden', k !== t));
}

let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button === 0 && !e.target.closest('polygon[style]')) drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }; });
window.addEventListener('pointermove', e => {
  if (!drag) return;
  const rect = svg.getBoundingClientRect();
  view.x = drag.vx - ((e.clientX - drag.sx) / rect.width) * view.w;
  view.y = drag.vy - ((e.clientY - drag.sy) / rect.height) * view.h;
  applyView();
});
window.addEventListener('pointerup', () => drag = null);
mapWrap.addEventListener('wheel', e => {
  e.preventDefault(); const rect = svg.getBoundingClientRect();
  const mx = view.x + ((e.clientX - rect.left) / rect.width) * view.w;
  const my = view.y + ((e.clientY - rect.top) / rect.height) * view.h;
  const nw = Math.min(plateW * 2.4, Math.max(80, view.w * (e.deltaY > 0 ? 1.18 : 1 / 1.18)));
  const sc = nw / view.w; view.w = nw; view.h *= sc;
  view.x = mx - (mx - view.x) * sc; view.y = my - (my - view.y) * sc; applyView();
}, { passive: false });

document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('#modeSeg button').forEach(b => b.onclick = () => { curMode = b.dataset.m; syncModeBtns(); renderDrawing(); });
document.querySelectorAll('#quickSeg button').forEach(b => b.onclick = () => selectBuilding(b.dataset.b));
document.getElementById('btnZoomIn').onclick = () => { const cx=view.x+view.w/2, cy=view.y+view.h/2; view.w*=0.72; view.h*=0.72; view.x=cx-view.w/2; view.y=cy-view.h/2; applyView(); };
document.getElementById('btnZoomOut').onclick = () => { const cx=view.x+view.w/2, cy=view.y+view.h/2; view.w=Math.min(plateW*2,view.w*1.38); view.h=Math.min(plateH*2,view.h*1.38); view.x=cx-view.w/2; view.y=cy-view.h/2; applyView(); };
document.getElementById('btnReset').onclick = fitPlate;
document.getElementById('btnExpand').onclick = () => { const d=document.getElementById('bottomDeck'); const e=d.classList.toggle('expanded'); document.getElementById('btnExpand').innerHTML=e?'&#x2923; Collapse':'&#x2922; Expand'; setTimeout(applyView,50); };
window.addEventListener('resize', applyView);

const qp = new URLSearchParams(location.search);
if (qp.get('b') && D.buildings.some(x => x.id === qp.get('b'))) curBId = qp.get('b');
if (qp.get('m') && ['main','elev','fronts'].includes(qp.get('m'))) curMode = qp.get('m');
addDefs(document.getElementById('sharedDefsSvg'));
syncModeBtns();
renderSidebar();
renderStaticTabs();
selectBuilding(curBId);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
