"""Build Riverwood Atlas Sheet S12 (The buildings, drawn) as one offline HTML drafting plate.

Reads dynamically at build time from:
  - cities/riverwood/atlas/buildings.yaml
  - pipeline/cities/riverwood/atlas/data/grading.json (S6 plinth height & steps)
  - pipeline/cities/riverwood/atlas/data/rooms.json (optional, attached if present)

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S12.html
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    sheet_nav_html,
)

OUT_HTML = SHEETS_DIR / "S12.html"


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "historical review", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "building data", s, flags=re.I)
    return s


def _expand_item(it: dict, kinds: dict) -> list[dict]:
    kname = it["k"]
    kd = kinds[kname]
    kw, kdep, kh = [float(v) for v in kd["size"]]
    turned = bool(it.get("turn"))
    w, d = (kdep, kw) if turned else (kw, kdep)
    nx, ny = it.get("n", [1, 1])
    gap = float(it.get("gap", 0.0))
    ax, ay = float(it["at"][0]), float(it["at"][1])
    out = []
    for ix in range(int(nx)):
        for iy in range(int(ny)):
            out.append({
                "k": kname,
                "x": round(ax + ix * (w + gap), 3),
                "y": round(ay + iy * (d + gap), 3),
                "w": round(w, 3),
                "d": round(d, 3),
                "h": round(kh, 3),
                "turn": turned,
                "sleeps": int(kd.get("sleeps", 0)),
                "fire": kd.get("fire"),
                "note": _clean_prose(it.get("note", "")),
                "to": it.get("to"),
                "spare": bool(it.get("spare")),
            })
    return out


def _expand_building(bid: str, raw: dict, raw_all: dict, new_home: dict, kinds: dict, plinth_by: dict) -> dict:
    if "same_as" in raw:
        b = copy.deepcopy(raw_all[raw["same_as"]])
        same_as = raw["same_as"]
    else:
        same_as = None
        if raw.get("base") == "new_home":
            b = copy.deepcopy(new_home)
            # Overlay NH-* metadata
            for mk in ("people", "work", "trade", "walls", "steep", "flip", "stock", "bulk", "faces", "game", "ours"):
                if mk in raw:
                    b[mk] = copy.deepcopy(raw[mk])
            if "walls" in raw:
                for sh in b.get("shells", []):
                    if sh.get("id") == "body":
                        sh["walls"] = raw["walls"]
            if "trade" in raw:
                for rm in b.get("rooms", []):
                    if rm.get("id") == "trade":
                        rm["name"] = raw["trade"]
            if raw.get("steep"):
                for sh in b.get("shells", []):
                    if sh.get("id") == "body":
                        sh["ridge"] = round(float(sh["ridge"]) + 0.35, 2)
            # Drop specified openings
            drops = raw.get("drop", [])
            if drops:
                kept = []
                for op in b.get("openings", []):
                    skip = any(op["wall"] == dw and abs(float(op["at"]) - float(da)) < 0.08 for dw, da in drops)
                    if not skip:
                        kept.append(op)
                b["openings"] = kept
            # Add extra openings
            for op in raw.get("more_openings", []):
                b.setdefault("openings", []).append(copy.deepcopy(op))
            # Add room furniture
            for r_id, items in (raw.get("add") or {}).items():
                for rm in b.get("rooms", []):
                    if rm["id"] == r_id:
                        rm.setdefault("items", []).extend(copy.deepcopy(items))
        else:
            b = copy.deepcopy(raw)

    size_x, size_y = float(b["size"][0]), float(b["size"][1])
    flipped = bool(b.get("flip"))

    # Expand items
    rooms_out = []
    for rm in b.get("rooms", []):
        rx0, rx1 = float(rm["x"][0]), float(rm["x"][1])
        ry0, ry1 = float(rm["y"][0]), float(rm["y"][1])
        items_exp = []
        for it in rm.get("items", []):
            items_exp.extend(_expand_item(it, kinds))
        if flipped:
            rx0, rx1 = round(size_x - rx1, 3), round(size_x - rx0, 3)
            for it in items_exp:
                it["x"] = round(size_x - (it["x"] + it["w"]), 3)
        rooms_out.append({
            "id": rm["id"],
            "name": rm["name"],
            "x": [round(rx0, 3), round(rx1, 3)],
            "y": [round(ry0, 3), round(ry1, 3)],
            "z": float(rm.get("z", 0.0)),
            "open_to_roof": bool(rm.get("open_to_roof")),
            "outside": bool(rm.get("outside")),
            "area_m2": round((rx1 - rx0) * (ry1 - ry0), 1),
            "items": items_exp,
        })

    shells_out = []
    for sh in b.get("shells", []):
        sx0, sx1 = float(sh["x"][0]), float(sh["x"][1])
        if flipped:
            sx0, sx1 = round(size_x - sx1, 3), round(size_x - sx0, 3)
        srow = dict(sh)
        srow["x"] = [round(sx0, 3), round(sx1, 3)]
        srow["y"] = [round(float(sh["y"][0]), 3), round(float(sh["y"][1]), 3)]
        shells_out.append(srow)

    decks_out = []
    for dk in b.get("decks", []):
        dx0, dx1 = float(dk["x"][0]), float(dk["x"][1])
        if flipped:
            dx0, dx1 = round(size_x - dx1, 3), round(size_x - dx0, 3)
        decks_out.append({
            "x": [round(dx0, 3), round(dx1, 3)],
            "y": [round(float(dk["y"][0]), 3), round(float(dk["y"][1]), 3)],
            "z": float(dk.get("z", 0.0)),
            "rail": bool(dk.get("rail")),
        })

    doors_out = []
    for dr in b.get("doors", []):
        dx, dy = float(dr["at"][0]), float(dr["at"][1])
        if flipped:
            dx = round(size_x - dx, 3)
        doors_out.append({"between": dr["between"], "at": [round(dx, 3), round(dy, 3)], "w": float(dr.get("w", 0.8))})

    ops_out = []
    for op in b.get("openings", []):
        wname = op["wall"]
        oat = float(op["at"])
        if flipped:
            if wname in ("front", "back"):
                oat = round(size_x - oat, 3)
            elif wname == "left":
                wname = "right"
            elif wname == "right":
                wname = "left"
        ops_out.append({
            "wall": wname,
            "on": op.get("on"),
            "at": round(oat, 3),
            "w": float(op.get("w", 0.8)),
            "z": [float(op["z"][0]), float(op["z"][1])],
            "kind": op.get("kind", "window"),
        })

    smoke_out = None
    if b.get("smoke"):
        sm = dict(b["smoke"])
        sm["x"] = round(size_x - float(sm["x"]), 3) if flipped else float(sm["x"])
        sm["how"] = _clean_prose(sm.get("how"))
        smoke_out = sm

    ext_stair = None
    if b.get("outside_stair"):
        st = copy.deepcopy(b["outside_stair"])
        if flipped:
            st["x"] = [round(size_x - float(st["x"][1]), 3), round(size_x - float(st["x"][0]), 3)]
        ext_stair = st

    lv = plinth_by.get(bid, {})
    cover_set = sorted({sh.get("cover", "shingle") for sh in shells_out if sh.get("cover")})
    wall_set = sorted({sh.get("walls", "plank") for sh in shells_out if sh.get("walls") and sh.get("walls") != "none"})
    all_items = [it for rm in rooms_out for it in rm["items"]]
    sleeps = sum(it["sleeps"] for it in all_items)
    hearths = sum(1 for it in all_items if it.get("fire"))
    has_cask = any(it["k"] == "cask200" for it in all_items)

    # Category grouping
    if bid.startswith("NH-"):
        grp = "new_home"
    elif b.get("people") and bid != "Sawmill":
        grp = "known_home"
    else:
        grp = "work_store"

    # Extract NH alteration summary
    nh_notes = []
    if raw.get("base") == "new_home":
        if flipped:
            nh_notes.append("mirrored left-to-right")
        if raw.get("steep"):
            nh_notes.append("steeper gable (+0.35 m)")
        if raw.get("walls"):
            nh_notes.append(f"walls: {raw['walls']}")
        if raw.get("drop"):
            nh_notes.append(f"dropped {len(raw['drop'])} opening(s)")
        if raw.get("more_openings"):
            nh_notes.append(f"added {len(raw['more_openings'])} opening(s)")

    return {
        "id": bid,
        "group": grp,
        "same_as": same_as,
        "flipped": flipped,
        "steep": bool(raw.get("steep")),
        "nh_notes": nh_notes,
        "size": [round(size_x, 2), round(size_y, 2)],
        "people": b.get("people", 0),
        "guests": b.get("guests", 0),
        "work": _clean_prose(b.get("work", "")),
        "trade": _clean_prose(b.get("trade", "")),
        "cover": ", ".join(cover_set) or "none",
        "walls": ", ".join(wall_set) or "open",
        "plinth_m": round(float(lv.get("base_most_m", 0.35)), 2),
        "steps": int(lv.get("steps", 0)),
        "shells": shells_out,
        "decks": decks_out,
        "outside_stair": ext_stair,
        "smoke": smoke_out,
        "rooms": rooms_out,
        "doors": doors_out,
        "openings": ops_out,
        "stock": b.get("stock") or [],
        "bulk": b.get("bulk") or [],
        "game": b.get("game") or {},
        "ours": [_clean_prose(x) for x in (b.get("ours") or [])],
        "stats": {
            "rooms": len(rooms_out),
            "items": len(all_items),
            "sleeps": sleeps,
            "hearths": hearths,
            "has_cask": has_cask,
            "area_m2": round(sum(r["area_m2"] for r in rooms_out if r["z"] == 0), 1),
        },
    }


def build() -> None:
    by = yaml.safe_load((ATLAS_DIR / "buildings.yaml").read_text(encoding="utf-8"))
    gr = json.loads((DATA_DIR / "grading.json").read_text(encoding="utf-8"))
    plinth_by = {r["id"]: r for r in gr.get("levels", [])}

    rooms_path = DATA_DIR / "rooms.json"
    rooms_meta = json.loads(rooms_path.read_text(encoding="utf-8")) if rooms_path.exists() else None
    rooms_by_id = {rb["id"]: rb for rb in rooms_meta.get("buildings", [])} if rooms_meta else {}

    kinds = by["kinds"]
    new_home = by["new_home"]
    raw_all = by["buildings"]

    bldgs = [
        _expand_building(bid, raw, raw_all, new_home, kinds, plinth_by)
        for bid, raw in raw_all.items()
    ]
    for bd in bldgs:
        rm = rooms_by_id.get(bd["id"])
        if rm:
            bd["logs_m3"] = rm.get("logs_m3")
            bd["holds"] = rm.get("holds") or []
            bd["window_m2"] = rm.get("window_m2")
            bd["floor_m2_calc"] = rm.get("floor_m2")
            bd["rooms_above_water_m"] = rm.get("rooms_above_water_m") or {}
            bd["floods"] = rm.get("floods") or []
            bd["door_rise_m"] = rm.get("door_rise_m")
            bd["problems"] = rm.get("problems") or []

    tot_rooms = sum(b["stats"]["rooms"] for b in bldgs)
    tot_items = sum(b["stats"]["items"] for b in bldgs)
    tot_sleeps = sum(b["stats"]["sleeps"] for b in bldgs)

    payload = {
        "sheet": {
            "id": "S12",
            "title": "The buildings, drawn",
            "status": "drafted",
            "question": "What does every Riverwood building look like in plan, cross-section and from all four sides — and what sits in every room?",
            "note": _clean_prose(by.get("note", "")),
        },
        "rules": by["rules"],
        "kinds": {k: v for k, v in kinds.items()},
        "buildings": bldgs,
        "summary": {
            "buildings": len(bldgs),
            "homes": sum(1 for b in bldgs if b["group"] in ("known_home", "new_home")),
            "rooms": tot_rooms,
            "items": tot_items,
            "sleeps": tot_sleeps,
            "has_rooms_check": bool(rooms_meta),
            "rooms_totals": rooms_meta.get("totals") if rooms_meta else None,
            "problems_count": sum(len(b.get("problems") or []) for b in bldgs),
        },
        "limits": [
            "Sizes, doors, beds, hearths and named furniture of the 7 known buildings come from the game; interior walls and placements are ours.",
            "Every NH-1..NH-6 shares Sven's 12.6 × 9.3 m frame with mirror flips, roof pitch, wall finish and trade-room variations.",
            "Plinth heights come straight from S6 terrain grading (0.20–1.66 m); ground-line slopes are schematic per facade.",
            "No characters appear on screen — rooms read through beds, hearths, casks, tools, sacks and workbenches.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S12"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB) — {len(bldgs)} buildings, {tot_rooms} rooms, {tot_items} fixtures")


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
.svg-bg{background:#0a131c}
.mapwrap{background:#0a131c}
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
<header>
  <div class="brand">
    <div class="sbadge">SHEET S12</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; The Buildings, Drawn <span class="status-pill">Drafted</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="modeSeg">
      <button data-m="plate" class="active">Full Plate</button>
      <button data-m="plan">Floor Plans</button>
      <button data-m="elev">Section &amp; 4 Sides</button>
    </div>
    <div class="seg" id="quickSeg">
      <button data-b="Sleeping Giant Inn">Inn</button>
      <button data-b="Riverwood Trader">Trader</button>
      <button data-b="Alvor's house and forge">Alvor</button>
      <button data-b="Gerdur's house">Gerdur</button>
      <button data-b="Sven's house">Sven</button>
      <button data-b="NH-1">NH-1</button>
      <button data-b="NH-2">NH-2</button>
      <button data-b="Sawmill">Sawmill</button>
    </div>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div class="card">
      <div class="sect-title">22 Buildings Summary</div>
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
        <div id="hoverCoords" style="font-family:Consolas,monospace;color:#b8d4e3">Metric plate</div>
      </div>
      <div class="hud-br">
        <button class="zbtn" id="btnZoomIn" title="Zoom in">+</button>
        <button class="zbtn" id="btnZoomOut" title="Zoom out">&minus;</button>
        <button class="zbtn" id="btnReset" title="Fit drawing">&#x27F3;</button>
      </div>
    </div>

    <div class="bottom tall" id="bottomDeck">
      <div class="btabs">
        <div class="grp">
          <button class="btab active" data-btab="rooms">1 &middot; Room &amp; Item List</button>
          <button class="btab" data-btab="all22">2 &middot; All 22 Buildings</button>
          <button class="btab" data-btab="nh">3 &middot; NH-1 to NH-6 Matrix</button>
          <button class="btab" data-btab="stock">4 &middot; Beds &amp; Stock Fit</button>
          <button class="btab" data-btab="kinds">5 &middot; Rules &amp; 53 Kinds</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-rooms"></div>
        <div id="btab-all22" class="hidden"></div>
        <div id="btab-nh" class="hidden"></div>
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
const SVG_NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('mapSvg');
const S = 18; // px per metre in drafting plate coordinates
let curBId = 'Sleeping Giant Inn';
let curMode = 'plate';
let selRoomId = null;

const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (n, d=1) => Number(n??0).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const curB = () => D.buildings.find(b => b.id === curBId) || D.buildings[0];

const COVER_COL = { thatch: '#9a7a42', shingle: '#4f6478', turf: '#4a6b48', none: '#334155' };
const ROOM_FILL = rm => {
  if (rm.outside) return '#16212c';
  const nm = (rm.name + ' ' + rm.id).toLowerCase();
  if (nm.includes('hall') || nm.includes('kitchen') || nm.includes('hearth')) return '#2b241d';
  if (nm.includes('sleep') || nm.includes('bed') || nm.includes('loft') || nm.includes('delphine') || nm.includes('guest') || nm.includes('frodnar')) return '#1c2838';
  if (nm.includes('forge') || nm.includes('saw') || nm.includes('work') || nm.includes('hewing') || nm.includes('harness') || nm.includes('linen') || nm.includes('basket') || nm.includes('drying') || nm.includes('sorting') || nm.includes('shop') || nm.includes('counter')) return '#1b2b27';
  if (nm.includes('stall') || nm.includes('pit') || nm.includes('privy')) return '#292218';
  return '#26231c';
};

let view = { x: 0, y: 0, w: 900, h: 600 };
let plateW = 900, plateH = 600;
function fitPlate(){
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  let vw = plateW, vh = plateW / ar;
  if (vh < plateH) { vh = plateH; vw = plateH * ar; }
  view = { x: (plateW - vw) / 2, y: (plateH - vh) / 2, w: vw, h: vh };
  applyView();
}
function applyView(){
  svg.setAttribute('viewBox', `${view.x.toFixed(2)} ${view.y.toFixed(2)} ${view.w.toFixed(2)} ${view.h.toFixed(2)}`);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const pxPerM = rect.width ? (rect.width * S) / view.w : 18;
  const nice = [1, 2, 5, 10].find(m => m * pxPerM >= 55) || 10;
  document.getElementById('scaleBar').style.width = `${Math.round(nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
}

// Draw architectural fixture symbol inside a floor plan
function drawItem(parent, it, ox, oy){
  const x = ox + it.x * S, y = oy + it.y * S, w = it.w * S, d = it.d * S;
  const g = el('g', {}, parent);
  el('title', {}, g).textContent = `${it.k} (${fmt(it.w,2)}×${fmt(it.d,2)} m)${it.note ? ' — ' + it.note : ''}`;
  const k = it.k;
  if (['bed1','bed2','boxbed','cot','pallet'].includes(k)){
    el('rect', { x, y, width: w, height: d, rx: 1.5, fill: '#355070', stroke: '#93c5fd', 'stroke-width': 0.9 }, g);
    // Pillow strip
    if (w >= d) el('rect', { x: x+1.5, y: y+1.5, width: Math.min(w*0.24, 6.5), height: d-3, rx: 0.8, fill: '#dbeafe', 'fill-opacity': 0.85 }, g);
    else el('rect', { x: x+1.5, y: y+1.5, width: w-3, height: Math.min(d*0.24, 6.5), rx: 0.8, fill: '#dbeafe', 'fill-opacity': 0.85 }, g);
  } else if (['hearth','firepit','hoodhearth','forgehearth'].includes(k)){
    el('rect', { x, y, width: w, height: d, rx: 2, fill: '#473d38', stroke: '#cbd5e1', 'stroke-width': 1.1 }, g);
    el('rect', { x: x+w*0.18, y: y+d*0.2, width: w*0.64, height: d*0.6, rx: 2, fill: '#ea580c', stroke: '#fde047', 'stroke-width': 0.8 }, g);
  } else if (k === 'flue'){
    el('rect', { x, y, width: w, height: d, fill: '#475569', stroke: '#94a3b8', 'stroke-width': 0.9 }, g);
    el('line', { x1: x, y1: y, x2: x+w, y2: y+d, stroke: '#94a3b8', 'stroke-width': 0.6 }, g);
    el('line', { x1: x+w, y1: y, x2: x, y2: y+d, stroke: '#94a3b8', 'stroke-width': 0.6 }, g);
  } else if (['cask200','barrel','alecask','vat','tub'].includes(k)){
    const r = Math.min(w, d) / 2;
    const fill = k==='cask200' ? '#1d4e66' : (k==='alecask'||k==='vat' ? '#6b4726' : '#574637');
    const st = k==='cask200' ? '#5cc8d7' : '#e29a4b';
    el('circle', { cx: x+w/2, cy: y+d/2, r: Math.max(2.2, r-0.5), fill, stroke: st, 'stroke-width': 0.95 }, g);
  } else if (['tableset','table','roundtable','workbench','counter'].includes(k)){
    if (k === 'roundtable'){
      el('circle', { cx: x+w/2, cy: y+d/2, r: Math.min(w,d)/2-0.5, fill: '#6e4e2a', stroke: '#d6a46d', 'stroke-width': 0.9 }, g);
    } else if (k === 'tableset'){
      el('rect', { x, y: y+d*0.26, width: w, height: d*0.48, fill: '#6e4e2a', stroke: '#d6a46d', 'stroke-width': 0.9 }, g);
      el('rect', { x: x+2, y, width: w-4, height: d*0.18, fill: '#4e371f', stroke: '#a17a4d', 'stroke-width': 0.6 }, g);
      el('rect', { x: x+2, y: y+d*0.82, width: w-4, height: d*0.18, fill: '#4e371f', stroke: '#a17a4d', 'stroke-width': 0.6 }, g);
    } else {
      el('rect', { x, y, width: w, height: d, fill: k==='counter'?'#5c4328':'#6e4e2a', stroke: '#d6a46d', 'stroke-width': 0.85 }, g);
    }
  } else if (['ladder','stair'].includes(k)){
    el('rect', { x, y, width: w, height: d, fill: 'none', stroke: '#e8c468', 'stroke-width': 0.9 }, g);
    const steps = k==='stair' ? 8 : 5;
    for (let i=1; i<steps; i++){
      if (d >= w) { const yy = y + (d*i)/steps; el('line', { x1: x, y1: yy, x2: x+w, y2: yy, stroke: '#e8c468', 'stroke-width': 0.7 }, g); }
      else { const xx = x + (w*i)/steps; el('line', { x1: xx, y1: y, x2: xx, y2: y+d, stroke: '#e8c468', 'stroke-width': 0.7 }, g); }
    }
  } else if (['wheatstack','peastack','cratestack','boardpile','shinglepile','coalbins','oatchest'].includes(k)){
    el('rect', { x, y, width: w, height: d, fill: k==='coalbins'?'#27272a':'#5b4628', stroke: '#e29a4b', 'stroke-width': 0.75 }, g);
    el('line', { x1: x, y1: y+d/2, x2: x+w, y2: y+d/2, stroke: 'rgba(255,255,255,.22)', 'stroke-width': 0.5 }, g);
  } else if (k === 'stall'){
    el('rect', { x, y, width: w, height: d, fill: 'rgba(139,94,52,.22)', stroke: '#c2925b', 'stroke-width': 0.9, 'stroke-dasharray': '3,2' }, g);
  } else if (k === 'ashbox'){
    el('rect', { x, y, width: w, height: d, fill: '#475569', stroke: '#cbd5e1', 'stroke-width': 0.8 }, g);
  } else if (k === 'anvil'){
    el('rect', { x, y, width: w, height: d, rx: 1.5, fill: '#1f2937', stroke: '#94a3b8', 'stroke-width': 1.0 }, g);
  } else {
    el('rect', { x, y, width: w, height: d, fill: '#334155', stroke: '#94a3b8', 'stroke-width': 0.7 }, g);
  }
}

// Draw a single floor level plan (zVal)
function drawFloorPlan(parent, b, zVal, ox, oy, label){
  const [bw, bd] = b.size;
  const grp = el('g', {}, parent);
  const t = el('text', { x: ox, y: oy - 12, fill: '#e8c468', 'font-size': 11, 'font-weight': 800, 'letter-spacing': '0.06em' }, grp);
  t.textContent = label;
  // Subtle blueprint grid
  el('rect', { x: ox, y: oy, width: bw*S, height: bd*S, fill: '#0d1924', stroke: '#2c4154', 'stroke-width': 1 }, grp);
  for (let gx = 0; gx <= bw; gx += 2){
    el('line', { x1: ox+gx*S, y1: oy, x2: ox+gx*S, y2: oy+bd*S, stroke: 'rgba(92,200,215,.08)', 'stroke-width': 0.6 }, grp);
  }
  for (let gy = 0; gy <= bd; gy += 2){
    el('line', { x1: ox, y1: oy+gy*S, x2: ox+bw*S, y2: oy+gy*S, stroke: 'rgba(92,200,215,.08)', 'stroke-width': 0.6 }, grp);
  }
  // Decks on this level
  b.decks.filter(d => Math.abs(d.z - zVal) < 0.25).forEach(dk => {
    const dx = ox + dk.x[0]*S, dy = oy + dk.y[0]*S, dw = (dk.x[1]-dk.x[0])*S, dd = (dk.y[1]-dk.y[0])*S;
    el('rect', { x: dx, y: dy, width: dw, height: dd, fill: '#26201a', stroke: dk.rail?'#a17a4d':'#524435', 'stroke-width': dk.rail?1.8:0.9, 'stroke-dasharray': dk.rail?'none':'3,2' }, grp);
  });
  // Outside stair on main level
  if (b.outside_stair && zVal === 0){
    const st = b.outside_stair;
    const sx = ox + st.x[0]*S, sy = oy + st.y[0]*S, sw = (st.x[1]-st.x[0])*S, sd = (st.y[1]-st.y[0])*S;
    el('rect', { x: sx, y: sy, width: sw, height: sd, fill: '#2b241d', stroke: '#e8c468', 'stroke-width': 1.1 }, grp);
    for (let i=1; i<9; i++){ el('line', { x1: sx, y1: sy+sd*i/9, x2: sx+sw, y2: sy+sd*i/9, stroke: '#e8c468', 'stroke-width': 0.65 }, grp); }
  }
  // Rooms on this level
  b.rooms.filter(r => Math.abs(r.z - zVal) < 0.25).forEach(rm => {
    const rx = ox + rm.x[0]*S, ry = oy + rm.y[0]*S, rw = (rm.x[1]-rm.x[0])*S, rd = (rm.y[1]-rm.y[0])*S;
    const isSel = selRoomId === rm.id;
    const box = el('rect', {
      x: rx, y: ry, width: rw, height: rd,
      fill: ROOM_FILL(rm), stroke: isSel ? '#e8c468' : '#b8cbd9',
      'stroke-width': isSel ? 2.4 : (rm.outside ? 1.1 : 2.6),
      'stroke-dasharray': rm.outside ? '4,3' : 'none',
      style: 'cursor:pointer'
    }, grp);
    box.onclick = () => selectRoom(rm.id);
    // Items
    rm.items.forEach(it => drawItem(grp, it, ox, oy));
    // Room label
    const lb = el('text', { x: rx+rw/2, y: ry+11, 'text-anchor': 'middle', fill: '#f8fafc', 'font-size': Math.min(9.5, Math.max(6.8, rw/14)), 'font-weight': 700, stroke: '#0a131c', 'stroke-width': 2.2, 'paint-order': 'stroke', 'pointer-events': 'none' }, grp);
    lb.textContent = `${rm.name} (${rm.area_m2} m²)`;
  });
  // Interior doors on z=0
  if (zVal === 0){
    b.doors.forEach(dr => {
      const dx = ox + dr.at[0]*S, dy = oy + dr.at[1]*S, dw = dr.w*S;
      el('circle', { cx: dx, cy: dy, r: dw*0.42, fill: '#0d1924', stroke: '#e8c468', 'stroke-width': 1.2 }, grp);
    });
  }
  // Exterior openings matching this floor height
  b.openings.forEach(op => {
    const z0 = op.z[0], z1 = op.z[1];
    const match = (zVal < 0 && false) || (zVal === 0 && z0 < 2.1) || (zVal > 0 && z0 >= 2.0);
    if (!match) return;
    const col = op.kind === 'door' ? '#e8c468' : (op.kind === 'window' ? '#5cc8d7' : '#94a3b8');
    const ow = op.w * S;
    if (op.wall === 'front' || op.wall === 'back'){
      const wallY = op.wall === 'front' ? (b.shells[0]?.y[0] ?? 0) : (b.shells[0]?.y[1] ?? bd);
      const px = ox + op.at * S - ow/2, py = oy + wallY * S - 3;
      el('rect', { x: px, y: py, width: ow, height: 6, fill: col, stroke: '#0a131c', 'stroke-width': 0.8 }, grp);
    } else {
      const wallX = op.wall === 'left' ? (b.shells[0]?.x[0] ?? 0) : (b.shells[0]?.x[1] ?? bw);
      const px = ox + wallX * S - 3, py = oy + op.at * S - ow/2;
      el('rect', { x: px, y: py, width: 6, height: ow, fill: col, stroke: '#0a131c', 'stroke-width': 0.8 }, grp);
    }
  });
  // Smoke louvre mark
  if (b.smoke && zVal === 0){
    const sx = ox + b.smoke.x * S;
    const sy = oy + ((b.shells[0]?.y[0] ?? 0) + (b.shells[0]?.y[1] ?? bd)) / 2 * S;
    el('circle', { cx: sx, cy: sy, r: 5.5, fill: 'none', stroke: '#f97316', 'stroke-width': 1.1, 'stroke-dasharray': '2,1.5', 'pointer-events': 'none' }, grp);
  }
  // Dimension line (width)
  const dyDim = oy + bd*S + 14;
  el('line', { x1: ox, y1: dyDim, x2: ox+bw*S, y2: dyDim, stroke: '#64748b', 'stroke-width': 0.9 }, grp);
  const dt = el('text', { x: ox+bw*S/2, y: dyDim+10, 'text-anchor': 'middle', fill: '#94a3b8', 'font-size': 8.5 }, grp);
  dt.textContent = `${fmt(bw,1)} m × ${fmt(bd,1)} m (front ↑ y=0)`;
}

// Draw Cross-Section (front-to-back Y-Z cut)
function drawSection(parent, b, ox, oy){
  const bd = b.size[1], pl = b.plinth_m || 0.35;
  const maxR = Math.max(...b.shells.map(s => Number(s.ridge || s.top || 3)), 3.5);
  const hasCellar = b.rooms.some(r => r.z < -0.5);
  const zLow = hasCellar ? -3.0 : -0.6;
  const hTot = maxR + pl - zLow + 1.5;
  const groundY = oy + (maxR + pl + 0.6) * S;
  const flY = groundY - pl * S;

  const lbl = el('text', { x: ox, y: oy - 8, fill: '#e8c468', 'font-size': 10, 'font-weight': 800, 'letter-spacing': '0.05em' }, parent);
  lbl.textContent = `SECTION · plinth ${fmt(pl,2)} m`;
  // Ground line
  el('line', { x1: ox-12, y1: groundY, x2: ox+bd*S+12, y2: groundY, stroke: '#56c48a', 'stroke-width': 1.4, 'stroke-dasharray': '5,3' }, parent);
  // Stone plinth
  el('rect', { x: ox, y: flY, width: bd*S, height: pl*S, fill: '#4b5563', stroke: '#94a3b8', 'stroke-width': 0.8 }, parent);
  // Cellar cut if present
  if (hasCellar){
    b.rooms.filter(r => r.z < -0.5).forEach(rm => {
      const cy = flY - rm.z*S, ch = Math.abs(rm.z)*S;
      el('rect', { x: ox+rm.y[0]*S, y: flY, width: (rm.y[1]-rm.y[0])*S, height: ch, fill: '#18222d', stroke: '#94a3b8', 'stroke-width': 1.2 }, parent);
    });
  }
  // Shells in section
  b.shells.forEach(sh => {
    const y0 = ox + sh.y[0]*S, y1 = ox + sh.y[1]*S, ym = (y0+y1)/2;
    const topY = flY - (Number(sh.top||3))*S;
    const rdgY = flY - (Number(sh.ridge||sh.top||3))*S;
    const col = COVER_COL[sh.cover] || '#4f6478';
    if (sh.walls && sh.walls !== 'none'){
      el('rect', { x: y0, y: topY, width: y1-y0, height: flY-topY, fill: '#1c2834', stroke: '#cbd5e1', 'stroke-width': 1.2 }, parent);
    }
    if (sh.ridge_dir === 'x'){
      el('polygon', { points: `${y0-6},${topY+2} ${ym},${rdgY} ${y1+6},${topY+2}`, fill: col, 'fill-opacity': 0.45, stroke: '#e2e8f0', 'stroke-width': 1.6 }, parent);
    } else if (sh.lean){
      const lY = flY - Number(sh.low||2.3)*S;
      const pts = sh.lean === 'front' ? `${y0-4},${lY} ${y1},${topY}` : `${y0},${topY} ${y1+4},${lY}`;
      el('polyline', { points: pts, fill: 'none', stroke: col, 'stroke-width': 3.2 }, parent);
    } else {
      el('rect', { x: y0-3, y: rdgY, width: y1-y0+6, height: topY-rdgY, fill: col, 'fill-opacity': 0.35, stroke: '#e2e8f0', 'stroke-width': 1.4 }, parent);
    }
  });
  // Smoke louvre
  if (b.smoke){
    const r0 = b.shells[0]; const ry = flY - Number(r0.ridge||6)*S;
    el('rect', { x: ox+(r0.y[0]+r0.y[1])/2*S - 7, y: ry - 6, width: 14, height: 6, fill: '#475569', stroke: '#f97316', 'stroke-width': 1 }, parent);
  }
  // 1.75 m walk-headroom line
  el('line', { x1: ox, y1: flY-1.75*S, x2: ox+bd*S, y2: flY-1.75*S, stroke: '#5cc8d7', 'stroke-width': 0.75, 'stroke-dasharray': '3,3' }, parent);
  const ht = el('text', { x: ox+bd*S+4, y: flY-1.75*S+3, fill: '#5cc8d7', 'font-size': 7.5 }, parent);
  ht.textContent = '1.75 m';
  return hTot * S;
}

// Draw one orthographic facade elevation
function drawElevation(parent, b, side, ox, oy){
  const isFB = side === 'front' || side === 'back';
  const span = isFB ? b.size[0] : b.size[1];
  const pl = b.plinth_m || 0.35;
  const maxR = Math.max(...b.shells.map(s => Number(s.ridge || s.top || 3)), 3.5);
  const flY = oy + (maxR + 0.8) * S;
  const grY = flY + pl * S;

  const lbl = el('text', { x: ox, y: oy - 3, fill: '#93c5fd', 'font-size': 9.5, 'font-weight': 800, 'letter-spacing': '0.05em' }, parent);
  lbl.textContent = side.toUpperCase() + ` (${fmt(span,1)} m)`;
  // Ground + plinth
  el('line', { x1: ox-6, y1: grY, x2: ox+span*S+6, y2: grY, stroke: '#56c48a', 'stroke-width': 1.1 }, parent);
  el('rect', { x: ox, y: flY, width: span*S, height: pl*S, fill: '#4b5563', stroke: '#94a3b8', 'stroke-width': 0.7 }, parent);

  // Shells projected onto this side
  b.shells.forEach(sh => {
    const u0 = isFB ? sh.x[0] : sh.y[0];
    const u1 = isFB ? sh.x[1] : sh.y[1];
    const px = ox + u0*S, pw = (u1-u0)*S;
    const topY = flY - Number(sh.top||3)*S;
    const rdgY = flY - Number(sh.ridge||sh.top||3)*S;
    const sag = Number(sh.sag||0)*S*0.55;
    const rCol = COVER_COL[sh.cover] || '#4f6478';
    const wCol = sh.walls==='stone'?'#64748b':(sh.walls==='tarred plank'?'#2c3035':(sh.walls==='log and plank'?'#5c4a38':'#453c34'));
    if (sh.walls && sh.walls !== 'none'){
      el('rect', { x: px, y: topY, width: pw, height: flY-topY, fill: wCol, stroke: '#cbd5e1', 'stroke-width': 0.8 }, parent);
    }
    const alongRidge = (isFB && sh.ridge_dir==='x') || (!isFB && sh.ridge_dir==='y');
    if (alongRidge){
      el('path', { d: `M${px-3},${topY+2} L${px-3},${rdgY} Q${px+pw/2},${rdgY+sag} ${px+pw+3},${rdgY} L${px+pw+3},${topY+2} Z`, fill: rCol, stroke: '#e2e8f0', 'stroke-width': 1.0 }, parent);
    } else if (sh.lean){
      const lY = flY - Number(sh.low||2.3)*S;
      el('rect', { x: px, y: topY, width: pw, height: lY-topY, fill: rCol, stroke: '#e2e8f0', 'stroke-width': 0.9 }, parent);
    } else {
      el('polygon', { points: `${px-3},${topY+1} ${px+pw/2},${rdgY} ${px+pw+3},${topY+1}`, fill: rCol, stroke: '#e2e8f0', 'stroke-width': 1.0 }, parent);
    }
  });
  // Openings on this side
  b.openings.filter(op => op.wall === side).forEach(op => {
    const px = ox + op.at*S - op.w*S/2, py = flY - op.z[1]*S, pw = op.w*S, ph = (op.z[1]-op.z[0])*S;
    const fill = op.kind==='door' ? '#2c1d12' : (op.kind==='window' ? '#fde68a' : '#1e293b');
    el('rect', { x: px, y: py, width: pw, height: ph, fill, 'fill-opacity': op.kind==='window'?0.55:0.95, stroke: op.kind==='door'?'#e8c468':'#cbd5e1', 'stroke-width': 0.8 }, parent);
  });
}

function renderDrawing(){
  const b = curB();
  svg.innerHTML = '';
  const root = el('g', {}, svg);
  const levels = [...new Set(b.rooms.map(r => r.z))].sort((a,c) => a - c);
  const [bw, bd] = b.size;
  const maxR = Math.max(...b.shells.map(s => Number(s.ridge || s.top || 3)), 3.5);
  const pad = 28;
  let curX = pad, curY = pad + 12;
  let maxX = 400, maxY = 260;

  if (curMode === 'plate' || curMode === 'plan'){
    levels.forEach(zv => {
      const lbl = zv < -0.5 ? `UNDER-FLOOR (z=${zv} m)` : (zv > 0.5 ? `LOFT / UPPER (z=+${zv} m)` : `MAIN PLAN (z=0 m) · ${b.id}`);
      drawFloorPlan(root, b, zv, curX, curY, lbl);
      curX += bw*S + 44;
      maxX = Math.max(maxX, curX);
      maxY = Math.max(maxY, curY + bd*S + 42);
    });
  }
  if (curMode === 'plate' || curMode === 'elev'){
    const secY = curMode === 'plate' ? maxY + 20 : pad + 16;
    const secH = drawSection(root, b, pad, secY);
    let ex = pad + bd*S + 82;
    const rowY = secY;
    ['front','back','left','right'].forEach((sd, idx) => {
      const span = (sd==='front'||sd==='back') ? bw : bd;
      drawElevation(root, b, sd, ex, rowY);
      ex += span*S + 34;
      maxX = Math.max(maxX, ex);
    });
    maxY = Math.max(maxY, secY + secH + 22, rowY + (maxR + (b.plinth_m||0.35) + 1.8)*S);
  }
  plateW = maxX + pad; plateH = maxY + pad;
  document.getElementById('hudStatus').innerHTML = `<b>${h(b.id)}</b> &middot; ${fmt(bw,1)}×${fmt(bd,1)} m &middot; ${h(b.cover)} roof &middot; ${h(b.walls)} walls${b.flipped?' &middot; <span style="color:#8cdcf0">flipped</span>':''}${b.steep?' &middot; <span style="color:#ffd089">steep pitch</span>':''}`;
  fitPlate();
}

function renderSidebar(){
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const s = D.summary;
  const rt = s.rooms_totals;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${s.buildings}</div><div class="k">Buildings · ${s.rooms} rooms</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">${rt ? rt.beds : s.sleeps}</div><div class="k">Bed spots · ${s.items} fixtures</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${rt ? rt.new_homes_logs_m3 + ' m³' : s.homes}</div><div class="k">${rt ? '6 new homes logs' : 'Occupied homes'}</div></div>
    <div class="kpi"><div class="v" style="color:var(--amber)">${rt ? rt.years_of_spare_wood + ' yr' : '0'}</div><div class="k">${rt ? 'Spare wood (' + rt.spare_logs_m3_year + ' m³/yr)' : 'Problems'}</div></div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
  renderBList();
}
function renderBList(){
  const groups = [['known_home','Known Homes (6)'],['new_home','New Homes (NH-1..NH-6)'],['work_store','Mill, Stores & Privies (10)']];
  document.getElementById('bList').innerHTML = groups.map(([gk, gl]) => {
    const rows = D.buildings.filter(b => b.group === gk);
    const chipCls = gk==='known_home'?'bg-known':(gk==='new_home'?'bg-new':'bg-work');
    return `<div class="bgrp">${gl}</div>` + rows.map(b => `<div class="brow ${b.id===curBId?'sel':''}" data-bid="${h(b.id)}"><span>${h(b.id)}</span><span class="bchip-g ${chipCls}">${fmt(b.size[0],0)}×${fmt(b.size[1],0)}</span></div>`).join('');
  }).join('');
  document.querySelectorAll('.brow').forEach(r => r.onclick = () => selectBuilding(r.dataset.bid));
}
function selectBuilding(id){
  curBId = id; selRoomId = null;
  document.querySelectorAll('#quickSeg button').forEach(x => x.classList.toggle('active', x.dataset.b === id));
  renderBList(); renderDrawing(); renderRightPanel(); renderRoomsTab();
}
function selectRoom(rid){ selRoomId = rid; renderDrawing(); renderRightPanel(); }

function renderRightPanel(){
  const b = curB();
  const gameHas = b.game?.has ? `<div style="font-size:8.6px;color:#8be3b5;margin-top:3px"><b>Game:</b> ${h(b.game.has)}</div>` : '';
  const oursHtml = b.ours?.length ? `<div style="font-size:8.6px;color:#d6b8ff;margin-top:2px"><b>Ours:</b> ${b.ours.map(h).join(' · ')}</div>` : '';
  const nhHtml = b.nh_notes?.length ? `<div style="font-size:8.4px;color:#8cdcf0;margin-top:2px">${h(b.nh_notes.join(' · '))}</div>` : '';
  const logsHtml = b.logs_m3 ? `<div style="font-size:8.4px;color:#f0c674;margin-top:2px"><b>Logs:</b> ${b.logs_m3.all} m³ (frame ${b.logs_m3.frame} · walls ${b.logs_m3.walls} · floors ${b.logs_m3.floors} · roof ${b.logs_m3.roof})</div>` : '';
  const winHtml = b.window_m2 !== undefined ? `<div style="font-size:8.3px;color:#cbd8e5;margin-top:1px"><b>Windows:</b> ${b.window_m2} m² · <b>Problems:</b> ${b.problems?.length || 0}</div>` : '';
  document.getElementById('bMetaCard').innerHTML = `
    <div style="font-size:12.6px;font-weight:800;color:#fff">${h(b.id)}</div>
    <div style="font-size:8.8px;color:var(--muted)">${fmt(b.size[0],1)}×${fmt(b.size[1],1)} m · Plinth ${fmt(b.plinth_m,2)} m (${b.steps} steps) · ${b.stats.sleeps} bed spot(s)${b.guests?' · '+b.guests+' guests':''}</div>
    ${b.smoke?`<div style="font-size:8.5px;color:#ffd089;margin-top:3px"><b>Smoke:</b> ${h(b.smoke.how)}</div>`:''}
    ${b.work?`<div style="font-size:8.5px;color:#cbd8e5;margin-top:2px"><b>Work:</b> ${h(b.work)}</div>`:''}
    ${logsHtml}${winHtml}${nhHtml}${gameHas}${oursHtml}`;
  document.getElementById('roomCount').textContent = `${b.rooms.length} rooms`;
  document.getElementById('roomList').innerHTML = b.rooms.map(rm => `<div class="irow ${rm.id===selRoomId?'sel':''}" data-rid="${h(rm.id)}"><span>${h(rm.name)} <span style="color:var(--muted);font-size:8.6px">(z=${rm.z})</span></span><span class="bchip-g bg-new">${rm.area_m2} m²</span></div>`).join('');
  document.querySelectorAll('#roomList .irow').forEach(r => r.onclick = () => selectRoom(r.dataset.rid));
  const rm = b.rooms.find(r => r.id === selRoomId) || b.rooms[0];
  if (rm){
    const grouped = {};
    rm.items.forEach(it => { const key = it.k + (it.note?' — '+it.note:''); grouped[key] = (grouped[key]||0) + 1; });
    document.getElementById('detailBox').innerHTML = `
      <div style="font-size:11.2px;font-weight:800;color:#fff">${h(rm.name)}</div>
      <div style="font-size:8.6px;color:var(--muted);margin-bottom:5px">${fmt(rm.x[1]-rm.x[0],1)}×${fmt(rm.y[1]-rm.y[0],1)} m · ${rm.area_m2} m² · z=${rm.z} m${rm.open_to_roof?' · open to roof':''}${rm.outside?' · open/outside':''}</div>
      <ul style="padding-left:15px;font-size:9px;line-height:1.45;color:#dbe8f5">${Object.entries(grouped).map(([k,c])=>`<li><b>${c>1?c+'× ':''}</b>${h(k)}</li>`).join('') || '<li>Open floor / bulk storage</li>'}</ul>`;
  }
}

function renderRoomsTab(){
  const b = curB();
  document.getElementById('btab-rooms').innerHTML = `<table><thead><tr><th>Room</th><th class="num-r">Level z</th><th class="num-r">Area m²</th><th>Open roof?</th><th>Fixtures &amp; notes</th></tr></thead><tbody>${b.rooms.map(rm=>`<tr style="cursor:pointer" onclick="selectRoom('${rm.id}')"><td><b>${h(rm.name)}</b></td><td class="num-r">${rm.z}</td><td class="num-r">${rm.area_m2}</td><td>${rm.open_to_roof?'Yes':'No'}</td><td style="font-size:8.5px;color:#cbd8e5">${rm.items.map(it=>h(it.k+(it.note?' ('+it.note+')':''))).join(', ')||'Open'}</td></tr>`).join('')}</tbody></table>`;
}
function renderStaticTabs(){
  document.getElementById('btab-all22').innerHTML = `<table><thead><tr><th>Building</th><th>Size m</th><th>Roof</th><th>Walls</th><th class="num-r">Plinth m</th><th class="num-r">Logs m³</th><th class="num-r">Rooms</th><th class="num-r">Beds</th><th class="num-r">Hearths</th><th>Cask</th></tr></thead><tbody>${D.buildings.map(b=>`<tr style="cursor:pointer" onclick="selectBuilding('${b.id.replace(/'/g,"\\'")}')"><td><b>${h(b.id)}</b></td><td>${fmt(b.size[0],1)}×${fmt(b.size[1],1)}</td><td>${h(b.cover)}</td><td>${h(b.walls)}</td><td class="num-r">${fmt(b.plinth_m,2)}</td><td class="num-r">${b.logs_m3?b.logs_m3.all:'—'}</td><td class="num-r">${b.stats.rooms}</td><td class="num-r">${b.stats.sleeps}</td><td class="num-r">${b.stats.hearths}</td><td>${b.stats.has_cask?'Yes':'—'}</td></tr>`).join('')}</tbody></table>`;
  const nhs = D.buildings.filter(b => b.group === 'new_home');
  document.getElementById('btab-nh').innerHTML = `<table><thead><tr><th>Home</th><th>Work &amp; Trade Room</th><th>Walls</th><th>Flipped?</th><th>Steep?</th><th>Variations</th><th class="num-r">Beds</th></tr></thead><tbody>${nhs.map(b=>`<tr style="cursor:pointer" onclick="selectBuilding('${b.id}')"><td><b>${h(b.id)}</b></td><td>${h(b.work)} · <i>${h(b.trade)}</i></td><td>${h(b.walls)}</td><td>${b.flipped?'Yes':'No'}</td><td>${b.steep?'Yes':'No'}</td><td style="font-size:8.4px">${h(b.nh_notes.join(' · '))}</td><td class="num-r">${b.stats.sleeps}</td></tr>`).join('')}</tbody></table>`;
  const stRows = D.buildings.filter(b => b.stock.length || b.bulk.length || (b.holds && b.holds.length));
  document.getElementById('btab-stock').innerHTML = `<table><thead><tr><th>Building</th><th>Verified holds / needs / peak</th></tr></thead><tbody>${stRows.map(b=>`<tr style="cursor:pointer" onclick="selectBuilding('${b.id.replace(/'/g,"\\'")}')"><td><b>${h(b.id)}</b></td><td style="font-size:8.6px">${(b.holds&&b.holds.length)?b.holds.map(x=>`<b>${h(x.goods.join('/'))}</b>: holds ${x.holds} / needs ${x.needs} (peak ${x.most})`).join(' · '):b.stock.map(s=>`${h(Array.isArray(s.goods)?s.goods.join('/'):s.goods)} (${h(s.k)}, ${s.each}/unit)`).concat(b.bulk.map(u=>`${h(u.goods)} in ${h(u.room)} (pack ${u.pack})`)).join(' · ')}</td></tr>`).join('')}</tbody></table>`;
  document.getElementById('btab-kinds').innerHTML = `<div class="meta-box"><b>Rules:</b> ${Object.entries(D.rules).map(([k,v])=>`<b>${h(k)}:</b> ${h(v)}`).join(' &middot; ')}</div><table><thead><tr><th>Kind</th><th class="num-r">X (m)</th><th class="num-r">Y (m)</th><th class="num-r">H (m)</th><th>Sleeps / Fire</th></tr></thead><tbody>${Object.entries(D.kinds).map(([k,v])=>`<tr><td><b>${h(k)}</b></td><td class="num-r">${v.size[0]}</td><td class="num-r">${v.size[1]}</td><td class="num-r">${v.size[2]}</td><td>${v.sleeps?`Sleeps ${v.sleeps}`:''}${v.fire?`Fire: ${h(v.fire)}`:''}</td></tr>`).join('')}</tbody></table>`;
}

function switchBTab(t){
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['rooms','all22','nh','stock','kinds'].forEach(k => document.getElementById('btab-'+k).classList.toggle('hidden', k !== t));
}

let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button === 0 && !e.target.closest('rect[style]')) drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }; });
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
  const nw = Math.min(plateW * 2.2, Math.max(90, view.w * (e.deltaY > 0 ? 1.18 : 1 / 1.18)));
  const sc = nw / view.w; view.w = nw; view.h *= sc;
  view.x = mx - (mx - view.x) * sc; view.y = my - (my - view.y) * sc; applyView();
}, { passive: false });

document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('#modeSeg button').forEach(b => b.onclick = () => { curMode = b.dataset.m; document.querySelectorAll('#modeSeg button').forEach(x=>x.classList.toggle('active',x===b)); renderDrawing(); });
document.querySelectorAll('#quickSeg button').forEach(b => b.onclick = () => selectBuilding(b.dataset.b));
document.getElementById('btnZoomIn').onclick = () => { const cx=view.x+view.w/2, cy=view.y+view.h/2; view.w*=0.72; view.h*=0.72; view.x=cx-view.w/2; view.y=cy-view.h/2; applyView(); };
document.getElementById('btnZoomOut').onclick = () => { const cx=view.x+view.w/2, cy=view.y+view.h/2; view.w=Math.min(plateW*2,view.w*1.38); view.h=Math.min(plateH*2,view.h*1.38); view.x=cx-view.w/2; view.y=cy-view.h/2; applyView(); };
document.getElementById('btnReset').onclick = fitPlate;
document.getElementById('btnExpand').onclick = () => { const d=document.getElementById('bottomDeck'); const e=d.classList.toggle('expanded'); document.getElementById('btnExpand').innerHTML=e?'&#x2923; Collapse':'&#x2922; Expand'; setTimeout(applyView,50); };
window.addEventListener('resize', applyView);

const qp = new URLSearchParams(location.search);
if (qp.get('b') && D.buildings.some(x => x.id === qp.get('b'))) curBId = qp.get('b');
if (qp.get('m') && ['plate','plan','elev'].includes(qp.get('m'))) curMode = qp.get('m');
renderSidebar();
renderStaticTabs();
selectBuilding(curBId);
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
