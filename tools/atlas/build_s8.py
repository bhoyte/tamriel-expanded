"""Build Riverwood Atlas Sheet S8 (Everyday services) using the shared atlas layout.

Reads dynamically at build time from:
  - cities/riverwood/atlas/services.yaml
  - pipeline/cities/riverwood/atlas/data/services.json
  - cities/riverwood/atlas/draft/S3.yaml, S4.yaml, S5.yaml
  - pipeline/cities/riverwood/atlas/data/land.json, rasters (via common.py)
  - cities/riverwood/claims.jsonl (via common.collect_used_claims)

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S8.html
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
    collect_used_claims,
    load_base_atlas_data,
    sheet_nav_html,
)

OUT_HTML = SHEETS_DIR / "S8.html"


def _centroid(pts: list[list[float]]) -> list[float]:
    return [
        round(sum(float(p[0]) for p in pts) / len(pts), 1),
        round(sum(float(p[1]) for p in pts) / len(pts), 1),
    ]


def _downsample(pts: list[list[float]] | None, step: int = 3) -> list[list[float]]:
    if not pts:
        return []
    out = [[round(float(p[0]), 1), round(float(p[1]), 1)] for i, p in enumerate(pts) if i % step == 0]
    last = [round(float(pts[-1][0]), 1), round(float(pts[-1][1]), 1)]
    if not out or out[-1] != last:
        out.append(last)
    return out


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = s.replace("Waits for Codex's village practice.", "Waits for primary-source village-practice check.")
    s = s.replace("Waits for Codex's source.", "Waits for primary historical source.")
    s = s.replace("Waits for Codex.", "Waits for primary historical source.")
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "historical review", s, flags=re.I)
    s = re.sub(r"\bservices\.json\s*>\s*[\w.]+", "measured service routes", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "village data", s, flags=re.I)
    return s


def _resolve_service_pos(ans: dict, b_cent: dict[str, list[float]], svc: dict) -> tuple[list[float] | None, str]:
    w = ans.get("where")
    aid = ans.get("id", "")
    if isinstance(w, list) and len(w) == 2 and all(isinstance(v, (int, float)) for v in w):
        return [round(float(w[0]), 1), round(float(w[1]), 1)], f"{w[0]:.1f}, {w[1]:.1f} m"
    if isinstance(w, str):
        if w in b_cent:
            return b_cent[w], w
        if "flood_spot" in w:
            p1 = svc["water"]["flood_spot"]["+1 m"]["at_m"]
            return [round(float(p1[0]), 1), round(float(p1[1]), 1)], "Moves upstream with river rise (+1 m shown)"
        if "close_and_both_burn" in w:
            pair = svc["fire"]["close_and_both_burn"][0]
            pa, pb = b_cent.get(pair["a"]), b_cent.get(pair["b"])
            if pa and pb:
                return [round((pa[0] + pb[0]) / 2, 1), round((pa[1] + pb[1]) / 2, 1)], f"{pair['a']} ↔ {pair['b']} ({pair['gap_m']} m)"
            return None, "Closest burnable pairs"
        if "snow.cells_m" in w:
            return [732.0, -1492.0], "Daily trodden paths"
        if w == "each home":
            if aid == "SV-fire":
                return b_cent.get("Riverwood Trader"), "All 12 homes · ladders at Trader"
            if aid == "SV-slops":
                return b_cent.get("NH-2"), "Downhill side of all 12 homes"
            if aid == "SV-ash":
                return b_cent.get("Alvor's house and forge"), "Stone ash box by each back door"
            if aid == "SV-light":
                return b_cent.get("Sleeping Giant Inn"), "All 12 homes · 1 outdoor lantern at Inn"
            if aid == "SV-smoke":
                return b_cent.get("Sven's house"), "Ridge opening at all 12 homes"
            return b_cent.get("Sleeping Giant Inn"), "All 12 homes"
        if w == "open":
            return None, "Open — not yet placed"
    if isinstance(w, list) and w:
        if aid == "SV-privy":
            pts = [b_cent[x] for x in w if x in b_cent]
            if pts:
                return _centroid(pts), "WK-privies & WK-privies-south"
        if aid == "SV-food":
            return b_cent.get("Riverwood Trader"), "6 querns (Trader, Inn, NH-3) · Inn brew · cellar salt"
        return b_cent.get(w[0]), ", ".join(str(x) for x in w)
    return None, "Village-wide"


def _layer_for_service(aid: str) -> str:
    if aid in ("SV-drink", "SV-flood", "SV-ice", "SV-washing", "SV-slops"):
        return "water"
    if aid in ("SV-fire", "SV-near"):
        return "fire"
    if aid in ("SV-privy", "SV-dung", "SV-ash"):
        return "waste"
    if aid == "SV-snow":
        return "snow"
    return "daily"


def build() -> None:
    base = load_base_atlas_data()
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5_yaml = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))
    svc_yaml = yaml.safe_load((ATLAS_DIR / "services.yaml").read_text(encoding="utf-8"))
    svc_json = json.loads((DATA_DIR / "services.json").read_text(encoding="utf-8"))

    shapes = []
    b_cent: dict[str, list[float]] = {}
    for b in s4_yaml.get("buildings", []):
        fp = b.get("footprint_m") or []
        if fp:
            b_cent[b["id"]] = _centroid(fp)
        shapes.append({
            "id": b["id"],
            "label": b.get("label") or b["id"],
            "kind": b.get("kind", "building"),
            "known": bool(b.get("known")),
            "burns_easily": bool(b.get("burns_easily")),
            "footprint_m": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in fp],
            "door_m": [round(float(b["door_m"][0]), 1), round(float(b["door_m"][1]), 1)] if b.get("door_m") else None,
            "at_m": b_cent.get(b["id"]),
        })

    used_claims = collect_used_claims(svc_yaml.get("answers", []), base["claims_map"], base["old_claims"])

    # Compute dynamic non-Alvor fire-chain range directly from services.json
    home_ids = set(svc_json["lives"].keys())
    non_alv_chains = [
        fb["line_would_take"]
        for fb in svc_json["fire"]["buildings"]
        if fb["id"] in home_ids and fb["id"] != "Alvor's house and forge"
    ]
    alv_chain = next(
        (fb["line_would_take"] for fb in svc_json["fire"]["buildings"] if fb["id"] == "Alvor's house and forge"),
        0,
    )
    chain_min, chain_max = min(non_alv_chains), max(non_alv_chains)
    home_first_min = [
        fb["night"]["first_water_min"]
        for fb in svc_json["fire"]["buildings"]
        if fb["id"] in home_ids
    ]
    fw_min, fw_max = min(home_first_min), max(home_first_min)

    answers_out = []
    for ans in svc_yaml.get("answers", []):
        pos, where_label = _resolve_service_pos(ans, b_cent, svc_json)
        ans_text = _clean_prose(ans.get("answer"))
        # Replace stale range if present with dynamically computed range
        ans_text = re.sub(r"44 to 93 people", f"{chain_min} to {chain_max} people", ans_text)
        answers_out.append({
            "id": ans["id"],
            "need": ans["need"],
            "layer": _layer_for_service(ans["id"]),
            "at_m": pos,
            "where_label": _clean_prose(where_label),
            "answer": ans_text,
            "cost": _clean_prose(ans.get("cost")),
            "move": _clean_prose(ans.get("move")),
            "shows": _clean_prose(ans.get("shows")),
            "unsure": _clean_prose(ans.get("unsure")),
            "sources": ans.get("sources") or [],
            "is_open": str(ans.get("where", "")).strip().lower() == "open",
        })

    fire_bld = []
    for fb in svc_json["fire"]["buildings"]:
        tw = fb["to_water"]
        fire_bld.append({
            "id": fb["id"],
            "burns_easily": bool(fb["burns_easily"]),
            "length_m": tw["length_m"],
            "climb_m": tw["climb_m"],
            "steepest_pct": tw["steepest_pct"],
            "line_m": _downsample(tw.get("line_m"), step=3),
            "line_would_take": fb["line_would_take"],
            "night": fb["night"],
            "harvest_day": fb["harvest_day"],
        })

    privy_homes = {
        hid: {
            "block": ph["block"],
            "length_m": ph["length_m"],
            "climb_m": ph["climb_m"],
            "steepest_pct": ph["steepest_pct"],
            "line_m": _downsample(ph.get("line_m"), step=3),
        }
        for hid, ph in svc_json["privy"]["homes"].items()
    }

    snow_cells = [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in svc_json["snow"].get("cells_m", [])]
    outfalls = [
        {"name": k, "at_m": [round(float(v[0]), 1), round(float(v[1]), 1)]}
        for k, v in svc_json["water"]["drains_into_village_arm"].items()
    ]

    payload = {
        "sheet": {
            "id": "S8",
            "title": "Services",
            "status": "drafted",
            "question": "Where do water, waste, smoke, ash, light, fire casks and snow go every day — shown through physical things, never people?",
            "note": _clean_prose(svc_json.get("note", "")),
        },
        "window": base["window"],
        "rasters": {"hillshade": base["rasters"]["hillshade"]},
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": [c for c in base["contours_compact"] if c["z"] % 10 == 0 or c["major"]],
        "keep_clear": [{"id": k["id"], "path_m": k["path_m"]} for k in s3_yaml["keep_clear"]],
        "shapes": shapes,
        "s5_lines": [{"id": b["id"], "kind": b["kind"], "line_m": b["line_m"]} for b in s5_yaml.get("boundaries", [])],
        "lives": svc_json["lives"],
        "not_housed": svc_json["not_housed"],
        "answers": answers_out,
        "water": {
            "every_day": svc_json["water"]["every_day"],
            "flood_spot": svc_json["water"]["flood_spot"],
            "season_l_day": svc_json["water"]["season_l_day"],
            "drink_and_cook_l_day": svc_json["water"]["drink_and_cook_l_day"],
            "waste_water_l_day": svc_json["water"]["waste_water_l_day"],
            "outfalls": outfalls,
            "washing_at_m": [713.6, -1444.8],
        },
        "privy": {
            "homes": privy_homes,
            "blocks": svc_json["privy"]["blocks"],
            "pit_m": svc_yaml["privy"]["pit_m"],
            "stalls": svc_yaml["privy"]["blocks"],
        },
        "dung": svc_json["dung"],
        "ash": svc_json["ash"],
        "dung_at_m": b_cent.get("YD-manure"),
        "fire": {
            "helpers": svc_json["fire"]["helpers"],
            "casks": svc_json["fire"]["casks"],
            "close_and_both_burn": svc_json["fire"]["close_and_both_burn"],
            "buildings": fire_bld,
            "ladder_at_m": b_cent.get("Riverwood Trader"),
            "old_ladder_at_m": b_cent.get("ST-boards"),
            "chain_min": chain_min,
            "chain_max": chain_max,
            "alv_chain": alv_chain,
            "fw_min": fw_min,
            "fw_max": fw_max,
        },
        "snow": {
            "ways_m": svc_json["snow"]["ways_m"],
            "area_m2": svc_json["snow"]["area_m2"],
            "fresh_m3": svc_json["snow"]["fresh_m3"],
            "clearing_hours": svc_json["snow"]["clearing_hours"],
            "treading_hours": svc_json["snow"]["treading_hours"],
            "fresh_m": svc_yaml["snow"]["fresh_m"],
            "cells_m": snow_cells,
        },
        "rain": svc_json["rain"],
        "food_spots": [
            {"id": "Riverwood Trader", "note": "2 hand querns"},
            {"id": "Sleeping Giant Inn", "note": "2 hand querns · brewing"},
            {"id": "NH-3", "note": "2 hand querns"},
            {"id": "ST-cellar", "note": "Salting beside cool cellar"},
        ],
        "claims": used_claims,
        "limits": [
            "Every rate (dung, ash, slops, fire runs, snow) is a trial pending primary-source village-practice review.",
            "River water takes minutes to arrive: every home relies on its own 200 L cask first.",
            "No characters appear on screen — services read through casks, docks, heaps, privies and trodden paths.",
            "Sickness and birth care (SV-sick) relies on home nursing, NH-3's eldest, Trader potions and Whiterun; lamp fat and sick-day slack remain tight.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S8"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S8 — Everyday Services</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.l-chip{display:inline-block;padding:1.5px 5px;border-radius:3px;font-size:7.9px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.l-water{background:#122e3d;color:#78dcf2;border:1px solid #3088a8}
.l-fire{background:#381c18;color:#ff9e85;border:1px solid #b55440}
.l-waste{background:#2c2516;color:#f0c674;border:1px solid #9c7a33}
.l-snow{background:#1c2a3a;color:#d6e9ff;border:1px solid #6b91b8}
.l-daily{background:#1d2f24;color:#8be3b5;border:1px solid #3c8c67}
.l-open{background:#361c2e;color:#f7a7d5;border:1px solid #a84d82}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px}
.ccard{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--cyan);border-radius:6px;padding:7px 9px;font-size:9.6px;line-height:1.36;cursor:pointer}
.ccard.fire{border-left-color:var(--coral)}
.ccard.waste{border-left-color:var(--amber)}
.ccard.snow{border-left-color:#b8d7f5}
.ccard.daily{border-left-color:var(--green)}
.ccard.open{border-left-color:#e06da8}
.ccard h4{font-size:10.3px;color:#fff;margin-bottom:2px;display:flex;justify-content:space-between;gap:5px;flex-wrap:wrap}
.ccard .cm{font-size:8.4px;color:var(--muted);margin-bottom:3px}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.2px;line-height:1.35}
.big-bar{height:16px;background:#131e28;border:1px solid #283c4e;border-radius:4px;overflow:hidden;display:flex;margin:5px 0}
.big-seg{height:100%;display:flex;align-items:center;justify-content:center;font-size:8px;font-weight:800;color:#0b1117;white-space:nowrap;overflow:hidden}
.num-r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.hud-tl{max-width:calc(100% - 56px)}
.rise-btn.active{background:#4b231d!important;border-color:#eb7260!important;color:#fff!important}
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
  .mapwrap{order:1;flex:none;height:54vh;touch-action:none}
  aside.right{order:2;border-left:none;overflow:visible;display:flex;flex-direction:column}
  #detailBox{order:-1;flex:none!important;overflow:visible!important}
  .bottom{order:3}
  aside.left{order:4;border-right:none;overflow:visible}
  .bottom,.bottom.tall,.bottom.expanded{height:auto}
  .btabs,.btabs .grp{flex-wrap:wrap;height:auto}
  .bbody{max-height:60vh;overflow:auto}
  .two-col{grid-template-columns:1fr}
  .ilist{max-height:190px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S8</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Everyday Services <span class="status-pill">Drafted</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="riseSeg">
      <button data-r="normal" class="active">Normal river</button>
      <button data-r="+1 m" class="rise-btn">+1 m</button>
      <button data-r="+2 m" class="rise-btn">+2 m</button>
      <button data-r="+3 m" class="rise-btn">+3 m</button>
    </div>
    <button class="vpbtn" data-vp="village">Village</button>
    <button class="vpbtn" data-vp="water">Bucket Arm</button>
    <button class="vpbtn" data-vp="fire">Inn Gap</button>
    <button class="vpbtn" data-vp="dung">Dung &amp; Privies</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Service Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Daily Totals</div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div class="lim-box">
      <div class="sect-title" style="color:var(--amber);margin-bottom:2px">Sheet Limits</div>
      <ul id="limitsList"></ul>
    </div>
  </aside>

  <div class="center">
    <div class="mapwrap" id="mapWrap">
      <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg"></svg>
      <div class="hud-tl" id="hudStatus"></div>
      <div class="compass"><span>&uarr;</span><span>N</span></div>
      <div class="hud-bl">
        <div><div class="scale-bar" id="scaleBar"></div><div id="scaleLabel" style="margin-top:2px;color:#cfdce8">50 m</div></div>
        <div id="hoverCoords" style="font-family:Consolas,monospace;color:#b8d4e3">E — &middot; N —</div>
      </div>
      <div class="hud-br">
        <button class="zbtn" id="btnZoomIn" title="Zoom in">+</button>
        <button class="zbtn" id="btnZoomOut" title="Zoom out">&minus;</button>
        <button class="zbtn" id="btnReset" title="Village view">&#x27F3;</button>
      </div>
    </div>

    <div class="bottom tall" id="bottomDeck">
      <div class="btabs">
        <div class="grp">
          <button class="btab active" data-btab="services">1 &middot; All 15 Services</button>
          <button class="btab" data-btab="water">2 &middot; Water, Flood &amp; Rain</button>
          <button class="btab" data-btab="fire">3 &middot; Fire &amp; Bucket Runs</button>
          <button class="btab" data-btab="waste">4 &middot; Privies, Dung &amp; Ash</button>
          <button class="btab" data-btab="snow">5 &middot; Snow, Food &amp; Open</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-services"></div>
        <div id="btab-water" class="hidden"></div>
        <div id="btab-fire" class="hidden"></div>
        <div id="btab-waste" class="hidden"></div>
        <div id="btab-snow" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">Services &amp; Buildings <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="water">Water</button>
        <button class="fbtn" data-f="fire">Fire</button>
        <button class="fbtn" data-f="waste">Waste</button>
        <button class="fbtn" data-f="snow">Snow</button>
      </div>
    </div>
    <div class="ilist" id="itemList"></div>
    <div class="card" id="detailBox" style="flex:1;overflow-y:auto"></div>
  </aside>
</div>

<script>
const D = __PAYLOAD__;
const W = D.window;
const SVG_NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('mapSvg');
let curRise = 'normal';
let curFilter = 'all';
let selType = 'service';
let selId = 'SV-fire';

const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt0 = n => Math.round(Number(n ?? 0)).toLocaleString('en-US');
const toSvg = (wx, wy) => [wx - W.west, W.north - wy];
const ptsStr = pts => pts.map(p => { const [x,y] = toSvg(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' ');
const layerChip = (l, isOpen) => isOpen ? '<span class="l-chip l-open">Open</span>' : `<span class="l-chip l-${h(l)}">${h(l)}</span>`;

const MAP_W = W.east - W.west, MAP_H = W.north - W.south;
let view = { x: 0, y: 0, w: 300, h: 220 };
const PRESETS = {
  village: [575, 845, -1600, -1370],
  water: [565, 760, -1555, -1365],
  fire: [720, 825, -1520, -1425],
  dung: [635, 815, -1580, -1420],
};
function setPreset(name){
  const [x0, x1, y0, y1] = PRESETS[name] || PRESETS.village;
  const [scx, scy] = toSvg((x0+x1)/2, (y0+y1)/2);
  const pw = x1 - x0, ph = y1 - y0;
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  let vw = pw, vh = pw / ar;
  if (vh < ph) { vh = ph; vw = ph * ar; }
  view = { x: scx - vw/2, y: scy - vh/2, w: vw, h: vh };
  applyView();
}
function updateMapLabelSizes(){
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const pxPerM = rect.width ? rect.width / view.w : 2;
  const targetPx = (window.innerWidth && window.innerWidth <= 700) ? 13 : 11.5;
  const fs = Math.max(1.8, Math.min(18, targetPx / Math.max(pxPerM, 0.25)));
  const sw = fs * 0.28;
  svg.querySelectorAll('text').forEach(t => {
    t.setAttribute('font-size', fs.toFixed(2));
    if (t.getAttribute('stroke')) t.setAttribute('stroke-width', sw.toFixed(2));
  });
}
function applyView(){
  svg.setAttribute('viewBox', `${view.x.toFixed(2)} ${view.y.toFixed(2)} ${view.w.toFixed(2)} ${view.h.toFixed(2)}`);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const pxPerM = rect.width ? rect.width / view.w : 2;
  const nice = [5,10,20,25,50,100,200].find(m => m*pxPerM >= 55) || 200;
  document.getElementById('scaleBar').style.width = `${Math.round(nice*pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
  updateMapLabelSizes();
}

const LAYERS = [
  { id: 'water', label: 'Bucket dock, flood stakes & 9 outfalls', sw: '#5cc8d7', on: true },
  { id: 'fire', label: '12 oak casks, Trader ladders & fire gaps', sw: '#eb7260', on: true },
  { id: 'waste', label: 'Privies, walks & steaming dung heap', sw: '#e29a4b', on: true },
  { id: 'snow', label: 'Trodden snow corridors (1,624 m)', sw: '#cde3ff', on: true },
  { id: 'contours', label: '10 m contours & fences', sw: '#6b7d8e', on: true },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));

function renderSidebar(){
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const wrap = document.getElementById('layerControls');
  wrap.innerHTML = LAYERS.map(l => `<label class="lrow"><span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on?'checked':''}/><span class="sw" style="background:${l.sw}"></span>${h(l.label)}</span></label>`).join('');
  wrap.querySelectorAll('input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; renderDynamic(); });
  const w = D.water, dg = D.dung, f = D.fire, sn = D.snow;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v" style="color:var(--cyan)">${fmt0(w.season_l_day)} L/d</div><div class="k">${fmt0(w.drink_and_cook_l_day)} drink · ${fmt0(w.waste_water_l_day)} slops</div></div>
    <div class="kpi"><div class="v" style="color:var(--coral)">${f.chain_min}–${f.chain_max}</div><div class="k">People for chain (Alvor ${f.alv_chain})</div></div>
    <div class="kpi"><div class="v" style="color:var(--amber)">${dg.left_over_t} t</div><div class="k">Dung surplus / yr</div></div>
    <div class="kpi"><div class="v" style="color:#cde3ff">${sn.treading_hours} h</div><div class="k">Snow tread vs ${sn.clearing_hours} h clear</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">${fmt0(f.casks.litres)} L</div><div class="k">12 home fire casks</div></div>
    <div class="kpi"><div class="v">${D.rain.litres} L</div><div class="k">Shingle catch / ${D.rain.at_mm} mm</div></div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
}

let gCont, gSnow, gBldgs, gWaste, gWater, gFire, gRoute, gSel;
function buildStaticMap(){
  svg.innerHTML = '';
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, svg);
  const gW = el('g', {}, svg);
  D.water_bodies.forEach(wb => wb.rings.forEach(r => el('polygon', { points: ptsStr(r), fill: '#1c445c', 'fill-opacity': 0.78, stroke: '#5cc8d7', 'stroke-width': 0.6 }, gW)));
  gCont = el('g', { id: 'ly-contours' }, svg);
  D.contours.forEach(c => c.lines.forEach(ln => el('polyline', { points: ptsStr(ln), fill: 'none', stroke: c.major ? 'rgba(220,232,242,.34)' : 'rgba(180,200,218,.14)', 'stroke-width': c.major ? 0.7 : 0.35 }, gCont)));
  D.keep_clear.forEach(k => el('polyline', { points: ptsStr(k.path_m), fill: 'none', stroke: '#cbd5e1', 'stroke-width': 1.8, 'stroke-opacity': 0.25, 'stroke-linecap': 'round' }, gCont));
  D.s5_lines.forEach(b => el('polyline', { points: ptsStr(b.line_m), fill: 'none', stroke: b.kind==='gate'?'#f5c451':'#d97706', 'stroke-width': b.kind==='gate'?1.8:0.75, 'stroke-opacity': 0.65 }, gCont));
  gSnow = el('g', { id: 'ly-snow' }, svg);
  gBldgs = el('g', { id: 'ly-bldgs' }, svg);
  gWaste = el('g', { id: 'ly-waste' }, svg);
  gWater = el('g', { id: 'ly-water' }, svg);
  gFire = el('g', { id: 'ly-fire' }, svg);
  gRoute = el('g', { id: 'ly-route' }, svg);
  gSel = el('g', { id: 'ly-sel' }, svg);
  renderDynamic();
}

function drawCaskIcon(parent, x, y){
  const g = el('g', {}, parent);
  el('rect', { x: x-1.7, y: y-2.1, width: 3.4, height: 4.2, rx: 0.9, fill: '#9a6532', stroke: '#2c1c0f', 'stroke-width': 0.45 }, g);
  el('line', { x1: x-1.7, y1: y-0.9, x2: x+1.7, y2: y-0.9, stroke: '#1f2933', 'stroke-width': 0.45 }, g);
  el('line', { x1: x-1.7, y1: y+0.9, x2: x+1.7, y2: y+0.9, stroke: '#1f2933', 'stroke-width': 0.45 }, g);
}
function drawLadderIcon(parent, x, y){
  const g = el('g', {}, parent);
  el('rect', { x: x-3.8, y: y-3.8, width: 7.6, height: 7.6, rx: 1.5, fill: '#153124', stroke: '#56c48a', 'stroke-width': 0.7 }, g);
  el('line', { x1: x-1.4, y1: y-2.6, x2: x-1.4, y2: y+2.6, stroke: '#e8c468', 'stroke-width': 0.65 }, g);
  el('line', { x1: x+1.4, y1: y-2.6, x2: x+1.4, y2: y+2.6, stroke: '#e8c468', 'stroke-width': 0.65 }, g);
  [-1.8,-0.6,0.6,1.8].forEach(dy => el('line', { x1: x-1.4, y1: y+dy, x2: x+1.4, y2: y+dy, stroke: '#e8c468', 'stroke-width': 0.5 }, g));
}
function drawDungHeap(parent, x, y){
  const g = el('g', { style: 'cursor:pointer' }, parent);
  g.onclick = () => selectService('SV-dung');
  el('path', { d: `M${x-5.5},${y+2.8} Q${x},${y-5.8} ${x+5.5},${y+2.8} Z`, fill: '#6e4e2a', stroke: '#e29a4b', 'stroke-width': 0.7 }, g);
  el('path', { d: `M${x-2.2},${y-2.5} Q${x-3.2},${y-5.2} ${x-1.6},${y-7.0}`, fill: 'none', stroke: '#e9eff5', 'stroke-opacity': 0.65, 'stroke-width': 0.55 }, g);
  el('path', { d: `M${x+1.5},${y-2.8} Q${x+2.6},${y-5.6} ${x+1.2},${y-7.5}`, fill: 'none', stroke: '#e9eff5', 'stroke-opacity': 0.65, 'stroke-width': 0.55 }, g);
  const t = el('text', { x, y: y+6.2, 'text-anchor': 'middle', fill: '#f0c674', 'font-size': 2.7, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke' }, g);
  t.textContent = 'Dung heap';
}

function renderDynamic(){
  const flooded = curRise !== 'normal' ? (D.water.flood_spot[curRise]?.door_under_water || []) : [];
  const bMap = Object.fromEntries(D.shapes.map(s => [s.id, s]));
  gCont.style.display = layerState.contours ? '' : 'none';

  // Trodden snow corridors
  gSnow.innerHTML = '';
  if (layerState.snow){
    D.snow.cells_m.forEach(p => {
      const [x,y] = toSvg(p[0], p[1]);
      el('rect', { x: x-0.75, y: y-0.75, width: 1.5, height: 1.5, fill: '#d6e9ff', 'fill-opacity': 0.34 }, gSnow);
    });
  }

  // Buildings
  gBldgs.innerHTML = '';
  D.shapes.forEach(sh => {
    const isSel = selType === 'building' && selId === sh.id;
    const isFlood = flooded.includes(sh.id);
    const fill = isFlood ? '#6b1d24' : (sh.burns_easily && layerState.fire ? '#3c2520' : (sh.known ? '#334659' : '#1e2c3a'));
    const stroke = isFlood ? '#ff5c6c' : (isSel ? '#e8c468' : (sh.burns_easily && layerState.fire ? '#eb7260' : '#7f9ab3'));
    const poly = el('polygon', { points: ptsStr(sh.footprint_m), fill, 'fill-opacity': 0.9, stroke, 'stroke-width': (isFlood||isSel)?1.6:0.7, style: 'cursor:pointer' }, gBldgs);
    el('title', {}, poly).textContent = sh.label;
    poly.onclick = () => selectBuilding(sh.id);
  });

  // Waste & privies
  gWaste.innerHTML = '';
  if (layerState.waste){
    Object.entries(D.privy.homes).forEach(([hid, ph]) => {
      if (ph.line_m?.length){
        el('polyline', { points: ptsStr(ph.line_m), fill: 'none', stroke: '#e29a4b', 'stroke-width': 0.65, 'stroke-dasharray': '1.6,1.6', 'stroke-opacity': 0.36, 'pointer-events': 'none' }, gWaste);
      }
    });
    ['WK-privies','WK-privies-south'].forEach(pid => {
      const sh = bMap[pid]; if (!sh?.at_m) return;
      const [x,y] = toSvg(sh.at_m[0], sh.at_m[1]);
      el('rect', { x: x-3.8, y: y-2.4, width: 7.6, height: 4.8, rx: 0.8, fill: '#42331b', stroke: '#e29a4b', 'stroke-width': 0.8, style: 'cursor:pointer' }, gWaste).onclick = () => selectService('SV-privy');
      [-1.7,0,1.7].forEach(dx => el('line', { x1: x+dx, y1: y-2.4, x2: x+dx, y2: y+2.4, stroke: '#e29a4b', 'stroke-width': 0.45 }, gWaste));
      const t = el('text', { x, y: y+5.4, 'text-anchor': 'middle', fill: '#f0c674', 'font-size': 2.6, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke' }, gWaste);
      t.textContent = pid === 'WK-privies' ? 'Privies (E)' : 'Privies (S)';
    });
    if (D.dung_at_m){ const [dx,dy] = toSvg(D.dung_at_m[0], D.dung_at_m[1]); drawDungHeap(gWaste, dx, dy); }
  }

  // Water: dock + washing stone + 9 outfalls + flood stakes
  gWater.innerHTML = '';
  if (layerState.water){
    const [bx,by] = toSvg(D.water.every_day.at_m[0], D.water.every_day.at_m[1]);
    const cut = curRise !== 'normal';
    const gDock = el('g', { style: 'cursor:pointer' }, gWater);
    gDock.onclick = () => selectService(cut ? 'SV-flood' : 'SV-drink');
    el('rect', { x: bx-4.5, y: by-2.8, width: 9, height: 5.6, rx: 0.9, fill: cut?'#3a2022':'#133a4f', stroke: cut?'#ff6b6b':'#5cc8d7', 'stroke-width': 0.9 }, gDock);
    el('circle', { cx: bx, cy: by, r: 1.8, fill: 'none', stroke: cut?'#ff9a9a':'#a5f3fc', 'stroke-width': 0.7 }, gDock);
    if (cut){ el('line', { x1: bx-3.2, y1: by-2.2, x2: bx+3.2, y2: by+2.2, stroke: '#ff6b6b', 'stroke-width': 1.1 }, gDock); }
    const tb = el('text', { x: bx, y: by-4.2, 'text-anchor': 'middle', fill: cut?'#ff9a9a':'#8ef0ff', 'font-size': 2.8, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.85, 'paint-order': 'stroke' }, gDock);
    tb.textContent = cut ? 'Bucket dock (UNDER)' : 'Clean bucket dock';

    const [wx,wy] = toSvg(D.water.washing_at_m[0], D.water.washing_at_m[1]);
    el('ellipse', { cx: wx, cy: wy, rx: 3.4, ry: 2.2, fill: '#64748b', stroke: '#5cc8d7', 'stroke-width': 0.65, style: 'cursor:pointer' }, gWater).onclick = () => selectService('SV-washing');
    const tw = el('text', { x: wx, y: wy+5.1, 'text-anchor': 'middle', fill: '#a5f3fc', 'font-size': 2.4, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.75, 'paint-order': 'stroke' }, gWater);
    tw.textContent = 'Wash stone';

    D.water.outfalls.forEach(o => {
      const [ox,oy] = toSvg(o.at_m[0], o.at_m[1]);
      el('circle', { cx: ox, cy: oy, r: 3.1, fill: 'none', stroke: '#eb7260', 'stroke-width': 0.55, 'stroke-opacity': 0.7 }, gWater);
      el('circle', { cx: ox, cy: oy, r: 1.5, fill: '#eb7260', stroke: '#0b1116', 'stroke-width': 0.45 }, gWater);
    });

    if (curRise !== 'normal' && D.water.flood_spot[curRise]){
      const fp = D.water.flood_spot[curRise].at_m;
      const [fx,fy] = toSvg(fp[0], fp[1]);
      el('line', { x1: fx-2.4, y1: fy-4, x2: fx-2.4, y2: fy+2.4, stroke: '#e8c468', 'stroke-width': 1.1 }, gWater);
      el('line', { x1: fx+2.4, y1: fy-4, x2: fx+2.4, y2: fy+2.4, stroke: '#e8c468', 'stroke-width': 1.1 }, gWater);
      el('circle', { cx: fx, cy: fy, r: 2.3, fill: '#5cc8d7', stroke: '#e8c468', 'stroke-width': 0.8 }, gWater);
      const tf = el('text', { x: fx, y: fy+6.8, 'text-anchor': 'middle', fill: '#e8c468', 'font-size': 2.9, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.85, 'paint-order': 'stroke' }, gWater);
      tf.textContent = `Flood stakes (${curRise})`;
    }
  }

  // Fire: 12 home oak casks + Trader ladder/hook + close burnable arcs
  gFire.innerHTML = '';
  if (layerState.fire){
    Object.keys(D.lives).forEach(hid => {
      const sh = bMap[hid]; if (!sh?.at_m) return;
      const p = sh.door_m || sh.at_m;
      const [cx,cy] = toSvg(p[0], p[1]);
      drawCaskIcon(gFire, cx + 3.4, cy - 2.6);
    });
    D.fire.close_and_both_burn.forEach(pr => {
      const pa = bMap[pr.a]?.at_m, pb = bMap[pr.b]?.at_m; if (!pa || !pb) return;
      const [ax,ay] = toSvg(pa[0], pa[1]), [bx,by] = toSvg(pb[0], pb[1]);
      const tight = pr.gap_m <= 6.5;
      el('line', { x1: ax, y1: ay, x2: bx, y2: by, stroke: tight?'#ff4d4f':'#eb7260', 'stroke-width': tight?1.8:0.9, 'stroke-dasharray': '2.4,1.6' }, gFire);
      if (tight){
        const tg = el('text', { x: (ax+bx)/2, y: (ay+by)/2 - 2.8, 'text-anchor': 'middle', fill: '#ffb0a3', 'font-size': 3.0, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.85, 'paint-order': 'stroke' }, gFire);
        tg.textContent = `${pr.gap_m} m gap!`;
      }
    });
    if (D.fire.old_ladder_at_m && D.fire.ladder_at_m){
      const [ox,oy] = toSvg(D.fire.old_ladder_at_m[0], D.fire.old_ladder_at_m[1]);
      const [nx,ny] = toSvg(D.fire.ladder_at_m[0], D.fire.ladder_at_m[1]);
      el('line', { x1: ox, y1: oy, x2: nx, y2: ny, stroke: '#56c48a', 'stroke-width': 1.0, 'stroke-dasharray': '3,2' }, gFire);
      drawLadderIcon(gFire, nx - 5.2, ny - 5.8);
      const tl = el('text', { x: nx - 5.2, y: ny - 11.2, 'text-anchor': 'middle', fill: '#8be3b5', 'font-size': 2.6, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke' }, gFire);
      tl.textContent = 'Ladders & hooks';
    }
  }

  // Highlight selected building routes
  gRoute.innerHTML = '';
  gSel.innerHTML = '';
  if (selType === 'building'){
    const fb = D.fire.buildings.find(x => x.id === selId);
    if (fb?.line_m?.length) el('polyline', { points: ptsStr(fb.line_m), fill: 'none', stroke: '#ff7864', 'stroke-width': 2.0, 'stroke-linecap': 'round' }, gRoute);
    const ph = D.privy.homes[selId];
    if (ph?.line_m?.length) el('polyline', { points: ptsStr(ph.line_m), fill: 'none', stroke: '#e8c468', 'stroke-width': 1.7, 'stroke-dasharray': '2.5,2' }, gRoute);
  } else if (selType === 'service'){
    const a = D.answers.find(x => x.id === selId);
    if (a?.at_m){
      const [sx,sy] = toSvg(a.at_m[0], a.at_m[1]);
      el('circle', { cx: sx, cy: sy, r: 7.5, fill: 'none', stroke: '#fff', 'stroke-width': 1.2, 'stroke-dasharray': '2,1.5' }, gSel);
    }
  }

  const riseTxt = curRise === 'normal' ? 'Normal river' : `${curRise} flood${flooded.length ? ' · ' + flooded.join(', ') + ' door flooded!' : ''}`;
  document.getElementById('hudStatus').innerHTML = `<b>${h(riseTxt)}</b> &middot; Oak barrels = 200 L casks &middot; Red rings = 9 drains &middot; Cream dashed = privy walks`;
  updateMapLabelSizes();
}

function renderList(){
  const filt = D.answers.filter(a => curFilter === 'all' || a.layer === curFilter);
  document.getElementById('itemCount').textContent = `${filt.length} / ${D.answers.length}`;
  const list = document.getElementById('itemList');
  list.innerHTML = filt.map(a => `<div class="irow ${selType==='service'&&selId===a.id?'sel':''}" data-id="${h(a.id)}"><span>${h(a.need)}</span>${layerChip(a.layer, a.is_open)}</div>`).join('');
  list.querySelectorAll('.irow').forEach(r => r.onclick = () => selectService(r.dataset.id));
}
function selectService(id){ selType = 'service'; selId = id; renderList(); renderDynamic(); renderDetail(); }
function selectBuilding(id){ selType = 'building'; selId = id; renderList(); renderDynamic(); renderDetail(); }

function renderDetail(){
  const db = document.getElementById('detailBox');
  if (selType === 'service'){
    const a = D.answers.find(x => x.id === selId); if (!a) return;
    db.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:6px">
        <div style="font-size:12.2px;font-weight:800;color:#fff">${h(a.need)}</div>${layerChip(a.layer, a.is_open)}
      </div>
      <div style="font-size:8.8px;color:var(--muted);margin-top:2px">${h(a.id)} &middot; ${h(a.where_label)}</div>
      <div style="font-size:10px;line-height:1.4;margin-top:6px">${h(a.answer)}</div>
      ${a.cost ? `<div class="meta-box"><b>Cost:</b> ${h(a.cost)}</div>` : ''}
      ${a.move ? `<div class="meta-box" style="border-left:3px solid var(--green)"><b>Move:</b> ${h(a.move)}</div>` : ''}
      ${a.shows ? `<div class="meta-box" style="border-left:3px solid var(--cyan)"><b>Visible mark (no people):</b> ${h(a.shows)}</div>` : ''}
      ${a.unsure ? `<div class="meta-box" style="border-left:3px solid var(--amber)"><b>Unsure:</b> ${h(a.unsure)}</div>` : ''}`;
  } else {
    const sh = D.shapes.find(x => x.id === selId);
    const fb = D.fire.buildings.find(x => x.id === selId);
    const ph = D.privy.homes[selId];
    const wd = D.water.every_day.walk_m[selId];
    const wm = D.water.every_day.trip_min[selId];
    db.innerHTML = `
      <div style="font-size:12.2px;font-weight:800;color:#fff">${h(sh?.label || selId)}</div>
      <div style="font-size:8.8px;color:var(--muted);margin-top:2px">${sh?.burns_easily?'Burns easily':'Harder to ignite'} ${D.lives[selId]!==undefined?'· '+D.lives[selId]+' residents':''}</div>
      ${fb ? `<div class="meta-box" style="border-left:3px solid var(--coral)"><b>Fire run:</b> ${fb.length_m} m (${fb.climb_m} m climb, ${fb.steepest_pct}% steep) · chain takes <b>${fb.line_would_take} people</b> · ${fb.night.litres_a_minute} L/min night (${fb.night.first_water_min} min first water).</div>` : ''}
      ${ph ? `<div class="meta-box" style="border-left:3px solid var(--amber)"><b>Privy walk:</b> ${ph.block} · ${ph.length_m} m (${ph.steepest_pct}% steep).</div>` : ''}
      ${wd !== undefined ? `<div class="meta-box" style="border-left:3px solid var(--cyan)"><b>Water walk:</b> ${wd} m normal (${wm} min) · +1 m: ${D.water.flood_spot['+1 m'].walk_m[selId]} m · +2 m: ${D.water.flood_spot['+2 m'].walk_m[selId]} m · +3 m: ${D.water.flood_spot['+3 m'].walk_m[selId]} m.</div>` : ''}`;
  }
}

function renderTabs(){
  document.getElementById('btab-services').innerHTML = `<div class="cgrid">${D.answers.map(a => `<div class="ccard ${a.is_open?'open':a.layer}" onclick="selectService('${a.id}')"><h4><span>${h(a.id)} · ${h(a.need)}</span>${layerChip(a.layer,a.is_open)}</h4><div class="cm">${h(a.where_label)}</div><div>${h(a.answer)}</div>${a.shows?`<div class="meta-box"><b>Shows:</b> ${h(a.shows)}</div>`:''}</div>`).join('')}</div>`;
  const homes = Object.keys(D.water.every_day.walk_m);
  document.getElementById('btab-water').innerHTML = `<div class="meta-box"><b>9 drains into the village arm (none in the clean far arm):</b> ${D.water.outfalls.map(o=>h(o.name)).join(' · ')}. Roof catch: <b>${D.rain.litres} L</b> per ${D.rain.at_mm} mm shower (${D.rain.roof_plan_m2} m² shingles).</div><table><thead><tr><th>Home</th><th class="num-r">People</th><th class="num-r">Normal m</th><th class="num-r">Round min</th><th class="num-r">+1 m</th><th class="num-r">+2 m</th><th class="num-r">+3 m</th><th>Status</th></tr></thead><tbody>${homes.map(id => { const m=D.water.every_day.trip_min[id]; const fl=D.water.flood_spot['+3 m'].door_under_water.includes(id); return `<tr style="cursor:pointer" onclick="selectBuilding('${id.replace(/'/g,"\\'")}')"><td><b>${h(id)}</b></td><td class="num-r">${D.lives[id]}</td><td class="num-r">${D.water.every_day.walk_m[id]}</td><td class="num-r">${m}</td><td class="num-r">${D.water.flood_spot['+1 m'].walk_m[id]}</td><td class="num-r">${D.water.flood_spot['+2 m'].walk_m[id]}</td><td class="num-r" style="${fl?'color:#ff8080;font-weight:800':''}">${D.water.flood_spot['+3 m'].walk_m[id]}</td><td>${fl?'<span class="l-chip l-fire">Door +3 m</span>':(m<=5?'<span class="l-chip l-daily">&le;5 min</span>':'<span class="l-chip l-waste">&gt;5 min</span>')}</td></tr>`; }).join('')}</tbody></table>`;
  const f = D.fire;
  document.getElementById('btab-fire').innerHTML = `<div class="two-col" style="margin-bottom:8px"><div class="meta-box"><b>Closest burnable pairs:</b> ${f.close_and_both_burn.map(p=>`${h(p.a)} ↔ ${h(p.b)} (<b>${p.gap_m} m</b>)`).join(' · ')}</div><div class="meta-box" style="border-left:3px solid var(--green)"><b>Chain reality:</b> River water arrives in <b>${f.fw_min}–${f.fw_max} min</b>; chains need <b>${f.chain_min}–${f.chain_max} people</b> for every home except Alvor's (${f.alv_chain}). Ladders/hooks move from ST-boards to the <b>Trader's end wall</b>.</div></div><table><thead><tr><th>Building</th><th>Ignites</th><th class="num-r">River m</th><th class="num-r">Climb m</th><th class="num-r">Steep</th><th class="num-r">Chain</th><th class="num-r">Night L/min</th><th class="num-r">Harvest</th><th class="num-r">1st water</th></tr></thead><tbody>${f.buildings.map(b => `<tr style="cursor:pointer" onclick="selectBuilding('${b.id.replace(/'/g,"\\'")}')"><td><b>${h(b.id)}</b></td><td>${b.burns_easily?'<span class="l-chip l-fire">Easy</span>':'<span class="l-chip l-daily">Harder</span>'}</td><td class="num-r">${b.length_m}</td><td class="num-r">${b.climb_m}</td><td class="num-r">${b.steepest_pct}%</td><td class="num-r">${b.line_would_take}</td><td class="num-r">${b.night.litres_a_minute}</td><td class="num-r">${b.harvest_day.litres_a_minute}</td><td class="num-r">${b.night.first_water_min} min</td></tr>`).join('')}</tbody></table>`;
  const dg = D.dung, ash = D.ash, pb = D.privy.blocks;
  document.getElementById('btab-waste').innerHTML = `<div class="two-col" style="margin-bottom:8px"><div class="meta-box"><b>Dung (${dg.rotted_t} t rotted from ${dg.fresh_t} t fresh):</b><div class="big-bar"><div class="big-seg" style="width:${(dg.fenced_beds_take_t/dg.rotted_t*100).toFixed(1)}%;background:#56c48a">${dg.fenced_beds_take_t}t</div><div class="big-seg" style="width:${((dg.all_garden_would_take_t-dg.fenced_beds_take_t)/dg.rotted_t*100).toFixed(1)}%;background:#5cc8d7">Beds</div><div class="big-seg" style="width:${((dg.rotted_t-dg.all_garden_would_take_t)/dg.rotted_t*100).toFixed(1)}%;background:#e29a4b">${dg.left_over_t}t left</div></div>Clamp holds <b>${dg.clamp_holds_months} mo</b> · Pack string returns <b>${dg.pack_string_goes_home_empty_t} t empty</b>.</div><div class="meta-box"><b>Privies (${D.privy.pit_m.join('×')} m pits):</b> East fills in <b>${pb['WK-privies'].fills_in_years} yr</b> (${pb['WK-privies'].users_a_stall}/stall) · South in <b>${pb['WK-privies-south'].fills_in_years} yr</b> (${pb['WK-privies-south'].users_a_stall}/stall). Ash: <b>${ash.kg_year[0]}–${ash.kg_year[1]} kg/yr</b> (${ash.privy_cover_needs_m3} m³ cover needed).</div></div><table><thead><tr><th>Home</th><th>Privy block</th><th class="num-r">Walk m</th><th class="num-r">Climb m</th><th class="num-r">Steep</th></tr></thead><tbody>${Object.entries(D.privy.homes).map(([id,ph]) => `<tr style="cursor:pointer" onclick="selectBuilding('${id.replace(/'/g,"\\'")}')"><td><b>${h(id)}</b></td><td>${h(ph.block)}</td><td class="num-r">${ph.length_m}</td><td class="num-r">${ph.climb_m}</td><td class="num-r">${ph.steepest_pct}%</td></tr>`).join('')}</tbody></table>`;
  const sn = D.snow, opens = D.answers.filter(a => a.unsure || a.is_open);
  document.getElementById('btab-snow').innerHTML = `<div class="two-col"><div class="meta-box"><b>Snow (${sn.fresh_m*100} cm fall · ${fmt0(sn.ways_m)} m paths):</b><div class="big-bar"><div class="big-seg" style="width:${(sn.treading_hours/sn.clearing_hours*100).toFixed(1)}%;background:#56c48a"></div><div class="big-seg" style="width:${(100-sn.treading_hours/sn.clearing_hours*100).toFixed(1)}%;background:#26394c;color:#dbeafe">${sn.clearing_hours} h shovel vs ${sn.treading_hours} h tread</div></div><b>Food making:</b> ${D.food_spots.map(s=>`${h(s.id)} (${h(s.note)})`).join(' · ')} · Flat bread on every home hearth.</div><div class="meta-box" style="border-left:3px solid var(--amber)"><b>Open &amp; unsure (${opens.length} · plus ${D.not_housed} unhoused):</b><ul style="padding-left:14px;margin-top:4px">${opens.map(a=>`<li><b>${h(a.id)}:</b> ${h(a.unsure||a.answer)}</li>`).join('')}</ul></div></div>`;
}

function switchBTab(t){
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['services','water','fire','waste','snow'].forEach(k => document.getElementById('btab-'+k).classList.toggle('hidden', k !== t));
}

let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button === 0 && !e.target.closest('polygon,g[style]')) drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }; });
window.addEventListener('pointermove', e => {
  const rect = svg.getBoundingClientRect();
  if (rect.width && e.clientX>=rect.left && e.clientX<=rect.right && e.clientY>=rect.top && e.clientY<=rect.bottom){
    const wx = W.west + view.x + ((e.clientX-rect.left)/rect.width)*view.w;
    const wy = W.north - (view.y + ((e.clientY-rect.top)/rect.height)*view.h);
    document.getElementById('hoverCoords').textContent = `E ${wx.toFixed(1)} m · N ${wy.toFixed(1)} m`;
  }
  if (!drag) return;
  view.x = drag.vx - ((e.clientX-drag.sx)/rect.width)*view.w;
  view.y = drag.vy - ((e.clientY-drag.sy)/rect.height)*view.h;
  applyView();
});
window.addEventListener('pointerup', () => drag = null);
mapWrap.addEventListener('wheel', e => {
  e.preventDefault();
  const rect = svg.getBoundingClientRect();
  const mx = view.x + ((e.clientX-rect.left)/rect.width)*view.w;
  const my = view.y + ((e.clientY-rect.top)/rect.height)*view.h;
  const f = e.deltaY > 0 ? 1.18 : 1/1.18;
  const nw = Math.min(MAP_W*1.4, Math.max(45, view.w*f));
  const scale = nw / view.w;
  view.w = nw; view.h *= scale; view.x = mx - (mx-view.x)*scale; view.y = my - (my-view.y)*scale;
  applyView();
}, { passive: false });

document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('.vpbtn').forEach(b => b.onclick = () => setPreset(b.dataset.vp));
document.querySelectorAll('#riseSeg button').forEach(b => b.onclick = () => { curRise = b.dataset.r; document.querySelectorAll('#riseSeg button').forEach(x=>x.classList.toggle('active', x===b)); renderDynamic(); renderDetail(); });
document.querySelectorAll('#itemFilter .fbtn').forEach(b => b.onclick = () => { curFilter = b.dataset.f; document.querySelectorAll('#itemFilter .fbtn').forEach(x=>x.classList.toggle('active', x===b)); renderList(); });
document.getElementById('btnZoomIn').onclick = () => { const cx=view.x+view.w/2, cy=view.y+view.h/2; view.w*=0.72; view.h*=0.72; view.x=cx-view.w/2; view.y=cy-view.h/2; applyView(); };
document.getElementById('btnZoomOut').onclick = () => { const cx=view.x+view.w/2, cy=view.y+view.h/2; view.w=Math.min(MAP_W*1.4,view.w*1.38); view.h=Math.min(MAP_H*1.4,view.h*1.38); view.x=cx-view.w/2; view.y=cy-view.h/2; applyView(); };
document.getElementById('btnReset').onclick = () => setPreset('village');
document.getElementById('btnExpand').onclick = () => { const d=document.getElementById('bottomDeck'); const e=d.classList.toggle('expanded'); document.getElementById('btnExpand').innerHTML=e?'&#x2923; Collapse':'&#x2922; Expand'; setTimeout(applyView,50); };
window.addEventListener('resize', applyView);

renderSidebar();
buildStaticMap();
renderTabs();
renderList();
renderDetail();
setPreset('village');
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
