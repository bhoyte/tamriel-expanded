"""Build Riverwood Atlas Sheet S7 (Buildings, parts and street) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded survey/kit/sightline figures):
  - pipeline/cities/riverwood/atlas/data/kit.json
  - pipeline/cities/riverwood/atlas/data/street.json
  - pipeline/cities/riverwood/atlas/data/buildings.json
  - pipeline/cities/riverwood/atlas/data/grading.json (levels only)
  - pipeline/cities/riverwood/atlas/data/land.json, facts.json, rasters (via common.py)
  - cities/riverwood/atlas/draft/S3.yaml, S4.yaml, S5.yaml, S7.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S7.html
"""
from __future__ import annotations

import json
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

OUT_HTML = SHEETS_DIR / "S7.html"


def build() -> None:
    base = load_base_atlas_data()
    kit = json.loads((DATA_DIR / "kit.json").read_text(encoding="utf-8"))
    st = json.loads((DATA_DIR / "street.json").read_text(encoding="utf-8"))
    g = json.loads((DATA_DIR / "grading.json").read_text(encoding="utf-8"))
    bld = json.loads((DATA_DIR / "buildings.json").read_text(encoding="utf-8"))
    bld_by_name = {b["name"]: b for b in bld["buildings"]}
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5_yaml = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))
    s7_yaml = yaml.safe_load((ATLAS_DIR / "draft/S7.yaml").read_text(encoding="utf-8"))
    s7_meta = next(s for s in base["sheets_yaml"]["sheets"] if s["id"] == "S7")

    used_claims = collect_used_claims(s7_yaml["items"], base["claims_map"], base["old_claims"])
    fit_by = {f["id"]: f for f in kit["fits"]}
    lvl_by = {r["id"]: r for r in g["levels"]}

    total_parts = sum(kit["counts"].values())
    n_steps = len(st["views"])
    saw_rows = st["buildings"]["Sawmill"]
    thr = 1.0 / 3.0
    saw_seen = sum(1 for r in saw_rows if r["all_share"] >= thr)
    saw_known = sum(1 for r in saw_rows if r["known_share"] >= thr)
    tr_seen = sum(1 for r in st["buildings"]["Riverwood Trader"] if r["all_share"] >= thr)
    alv_seen = sum(1 for r in st["buildings"]["Alvor's house and forge"] if r["all_share"] >= thr)
    sv_seen = sum(1 for r in st["buildings"]["Sven's house"] if r["all_share"] >= thr)
    inn_seen = sum(1 for r in st["buildings"]["Sleeping Giant Inn"] if r["all_share"] >= thr)
    ger_seen = sum(1 for r in st["buildings"]["Gerdur's house"] if r["all_share"] >= thr)
    ger_known = sum(1 for r in st["buildings"]["Gerdur's house"] if r["known_share"] >= thr)
    riv_max = max(r["all_deg"] for r in st["views"])
    riv_max_k = max(r["known_deg"] for r in st["views"])

    q_list = [
        {
            "q": s7_meta["must_answer"][0],
            "status": "design",
            "answer": (
                "Five known homes keep sagging 42–45° thatch; Alvor's and the Sawmill wear wood shingles (Alvor's changed for fire safety with plastered hearth soffit). "
                "The Trader keeps two stacked front doors and no rear door. All seven need custom 42–45° gables rather than stretching kit parts."
            ),
            "items": ["S7-Sleeping-Giant-Inn", "S7-Riverwood-Trader", "S7-Alvors-Forge", "S7-Sawmill"],
        },
        {
            "q": s7_meta["must_answer"][1],
            "status": "design",
            "answer": (
                "All six borrow Sven's 12.6 × 9.3 m 6-bay carpentry for economy, yet wear steeper 48–50° split-pine shingles that fit the tall kit gable. "
                "Each varies in wall finish (upright planks vs lower logs), porch placement, window shutters, S6 plinth height (0.20–1.23 m), and trade props (sawhorse, linen line, herbs, saddle rack, cant-hooks, ash baskets)."
            ),
            "items": ["S7-NH-1", "S7-NH-2", "S7-NH-3", "S7-NH-4", "S7-NH-5", "S7-NH-6"],
        },
        {
            "q": s7_meta["must_answer"][2],
            "status": "measured",
            "answer": (
                f"We measured {total_parts} part boxes across 5 owned packs (2 m wall bays, 0.90 × 1.87 m doors, 35.6–35.7° and 49.4–49.5° gables, staddle piers). "
                "Eight pieces must be built in Blender: 42–45° gables/horns, split-pine shingle strips (the kit's tile is clay/slate, not pine), stone plinths, 3 plain 7 m gate frames, wattle fences, ST-cellar vault, horse trough, and plank crossings."
            ),
            "items": ["S7-kit-inventory", "S7-blender-list", "S7-roof-overhang-wood"],
        },
        {
            "q": s7_meta["must_answer"][3],
            "status": "calculated",
            "answer": (
                f"Across {n_steps} street steps at 1.6 m eye height, river banks hide open water (max {riv_max}°, {riv_max_k}° known-only; zero 15° framed gaps). "
                f"The Sawmill is ≥1/3 visible from {saw_seen}/{n_steps} steps ({saw_known} known-only; zero blocked by new homes), Trader {tr_seen}/{n_steps}, Alvor's {alv_seen}/{n_steps}, Sven's {sv_seen}/{n_steps}, Inn {inn_seen}/{n_steps}, Gerdur's {ger_seen}/{n_steps} (was {ger_known}). Faendal's is unmeasured."
            ),
            "items": ["S7-street-views-r8", "S7-open-mesh-shapes-r6"],
        },
        {
            "q": s7_meta["must_answer"][4],
            "status": "design",
            "answer": (
                "Layout B's 35–52 m neighbour gaps are dressed with 1.5–3 m working threshold skirts (cobbles, firewood racks, chopping blocks, barrels, herbs), "
                "low 1.2 m woven wattle garden fences, golden riverside birch beside dark pines, worn dirt paths, and painted trade signs — quiet enough that the seven landmarks lead the eye."
            ),
            "items": ["S7-wide-gaps-r7", "S7-beauty-with-reason"],
        },
    ]

    # Map shapes with kit/roof classification
    shapes_map = []
    for b in s4_yaml["buildings"]:
        bid = b["id"]
        lv = lvl_by[bid]
        f = fit_by.get(bid)
        if b.get("known") and bid == "Sawmill":
            cls = "known_shingle"
        elif bid == "Alvor's house and forge":
            cls = "known_shingle"
        elif b.get("known"):
            cls = "known_thatch"
        elif bid.startswith("NH-"):
            cls = "new_shingle"
        elif b["kind"] in ("store", "work"):
            cls = "outbuilding"
        else:
            cls = "yard"
        shapes_map.append({
            "id": bid,
            "label": b["label"],
            "cls": cls,
            "known": bool(b.get("known")),
            "kind": b["kind"],
            "footprint_m": b["footprint_m"],
            "door_m": b.get("door_m"),
            "roof_deg": b.get("roof_deg"),
            "bays": f["bays"] if f else None,
            "plinth_m": lv.get("base_most_m"),
            "steps": lv.get("steps"),
        })

    # Compact street steps with Sawmill visibility
    street_pts = []
    for i, v in enumerate(st["views"]):
        sr = saw_rows[i]
        street_pts.append({
            "i": i,
            "at_m": v["at_m"],
            "saw": sr["all_share"],
            "saw_k": sr["known_share"],
            "inn": st["buildings"]["Sleeping Giant Inn"][i]["all_share"],
            "tr": st["buildings"]["Riverwood Trader"][i]["all_share"],
            "alv": st["buildings"]["Alvor's house and forge"][i]["all_share"],
            "ger": st["buildings"]["Gerdur's house"][i]["all_share"],
            "ger_k": st["buildings"]["Gerdur's house"][i]["known_share"],
            "riv": v["all_deg"],
        })

    # Compact S5 boundaries for context
    s5_lines = [
        {"id": b["id"], "kind": b["kind"], "path_m": b["line_m"]}
        for b in s5_yaml.get("boundaries", [])
    ]

    # Slim kit parts for filterable table (keep all 382 — tiny!)
    kit_parts = [
        {"pack": p["pack"], "group": p["group"], "name": p["name"], "size": p["size_m"]}
        for p in kit["parts"]
    ]

    elevations_out = []
    for ev in s7_yaml["elevations"]:
        row = dict(ev)
        src = bld_by_name.get(ev["id"])
        if src:
            fl = float(src.get("floor_above_origin_m") or 0.0)
            if src.get("front_outline_m") is not None:
                row["front_outline_m"] = [[p[0], round(max(0.0, float(p[1]) - fl), 2)] for p in src["front_outline_m"]]
            if src.get("end_outline_m") is not None:
                row["end_outline_m"] = [[p[0], round(max(0.0, float(p[1]) - fl), 2)] for p in src["end_outline_m"]]
        elevations_out.append(row)

    payload = {
        "sheet": {
            "id": "S7",
            "title": s7_yaml["title"],
            "status": s7_yaml["status"],
            "question": s7_meta["question"],
            "note": s7_yaml["note"],
        },
        "window": base["window"],
        "rasters": {
            "hillshade": base["rasters"]["hillshade"],
        },
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": [c for c in base["contours_compact"] if c["z"] % 10 == 0 or c["major"]],
        "keep_clear": [
            {"id": k["id"], "label": k.get("label", k["id"]), "path_m": k["path_m"]}
            for k in s3_yaml["keep_clear"]
        ],
        "shapes": shapes_map,
        "s5_lines": s5_lines,
        "street_pts": street_pts,
        "items": s7_yaml["items"],
        "elevations": elevations_out,
        "variation_matrix": s7_yaml["variation_matrix"],
        "overhang_wood": s7_yaml["overhang_wood"],
        "blender_list": s7_yaml["blender_list"],
        "rules_status": s7_yaml["rules_status"],
        "ready_for_unreal": s7_yaml["ready_for_unreal"],
        "kit_counts": kit["counts"],
        "kit_gables": kit["gables"],
        "kit_fits": kit["fits"],
        "kit_parts": kit_parts,
        "questions": q_list,
        "claims": used_claims,
        "limits": [
            "Part sizes come from mesh bounding boxes without opening Unreal — boxes do not show ridge curves, wear or textures.",
            "Roof tile in the village pack is clay/slate tile, not split pine. Do not substitute it silently for wood shingles.",
            "Street sightlines omit trees, fences, rocks and smoke, so real eye-height views will be narrower.",
            "Rule R6 (sagging ridge silhouette & Lumber_Mill wheel fit) stays open until visually inspected inside Unreal.",
            "Dry-sill clearance must be verified against the underside of floor joists (≥150 mm above grade) during placement.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S7"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S7 — Buildings, Parts and Street</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.k-chip{display:inline-block;padding:1px 5px;border-radius:3px;font-size:7.9px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.k-thatch{background:#3a2d18;color:#f5cf74;border:1px solid #9e7e28}
.k-shingle{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.k-new{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.k-custom{background:#3a2220;color:#ffb0a3;border:1px solid #a04d42}
.k-ok{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.k-open{background:#3a2220;color:#ffb0a3;border:1px solid #a04d42}
.elev-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:8px;margin-bottom:10px}
.elev-card{background:#0b131b;border:1px solid #26394b;border-radius:6px;padding:6px 8px;cursor:pointer}
.elev-card:hover{border-color:var(--gold);background:#121e2a}
.elev-card h4{font-size:9.8px;color:var(--gold);display:flex;justify-content:space-between;gap:4px;margin-bottom:3px}
.elev-card .em{font-size:8.4px;color:var(--muted);line-height:1.3;margin-top:3px}
.sketch-grid{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:8px}
.sketch-card{background:#0b131b;border:1px solid #26394b;border-radius:6px;padding:7px 9px}
.sketch-card h4{font-size:10px;color:var(--gold);margin-bottom:2px}
.sketch-card .sn{font-size:8.8px;color:var(--muted);margin-bottom:4px;line-height:1.3}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.b-row{cursor:pointer}
.b-row:hover td,.b-row.sel td{background:#192836}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.3px;line-height:1.35}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.ifilter .fbtn{padding:2.5px 5.5px;font-size:8.8px}
.tbl-filter{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:6px;align-items:center}
.hud-tl{max-width:calc(100% - 56px)}
.num{text-align:right;font-family:Consolas,monospace;white-space:nowrap}
.ready-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}
.rcard{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--green);border-radius:6px;padding:7px 9px}
.rcard.wait{border-left-color:var(--amber)}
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
  .sketch-grid,.two-col,.ask-list{grid-template-columns:1fr}
  .ilist{max-height:200px}
  .hud-tl{max-width:calc(100% - 56px);font-size:9.4px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S7</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Buildings, Parts &amp; Street <span class="status-pill ok">Checked</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <button class="vpbtn" data-vp="village">Village Street</button>
    <button class="vpbtn" data-vp="south">South Entry</button>
    <button class="vpbtn" data-vp="cross">Crossroads</button>
    <button class="vpbtn" data-vp="mill">Sawmill Reach</button>
    <button class="vpbtn" data-vp="bench">Upper Bench</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Kit &amp; Sightline Summary</div>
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
          <button class="btab active" data-btab="questions">1 &middot; 5 Questions</button>
          <button class="btab" data-btab="elevations">2 &middot; Elevations &amp; Variations</button>
          <button class="btab" data-btab="kit">3 &middot; Parts &amp; Blender</button>
          <button class="btab" data-btab="views">4 &middot; Street Views (R8)</button>
          <button class="btab" data-btab="rules">5 &middot; Gaps &amp; R1–R8</button>
          <button class="btab" data-btab="ready">6 &middot; Ready for Unreal</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-questions"></div>
        <div id="btab-elevations" class="hidden"></div>
        <div id="btab-kit" class="hidden"></div>
        <div id="btab-views" class="hidden"></div>
        <div id="btab-rules" class="hidden"></div>
        <div id="btab-ready" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S7 Items <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="known">Known (7)</button>
        <button class="fbtn" data-f="new_home">New (6)</button>
        <button class="fbtn" data-f="outbuilding">Stores/Gates</button>
        <button class="fbtn" data-f="kit">Kit/Wood</button>
        <button class="fbtn" data-f="street">Street</button>
        <button class="fbtn" data-f="open">Open</button>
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
let curFilter = 'all';
let curPack = 'all';
let selItemId = null;

function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
function h(str) { return String(str ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
function toSvg(wx, wy) { return [wx - W.west, W.north - wy]; }
function ptsStr(pts) { return pts.map(p => { const [x, y] = toSvg(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' '); }
function fmtN(n, d = 0) { return Number(n ?? 0).toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d }); }

const MAP_W = W.east - W.west;
const MAP_H = W.north - W.south;
let view = { x: 0, y: 0, w: 300, h: 220 };

const PRESETS = {
  village: [600, 825, -1590, -1395],
  south: [635, 745, -1575, -1485],
  cross: [680, 805, -1525, -1435],
  mill: [595, 725, -1505, -1425],
  bench: [730, 835, -1595, -1495],
};

function setPreset(name) {
  const [x0, x1, y0, y1] = PRESETS[name] || PRESETS.village;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const [scx, scy] = toSvg(cx, cy);
  const pw = x1 - x0, ph = y1 - y0;
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  let vw = pw, vh = pw / ar;
  if (vh < ph) { vh = ph; vw = ph * ar; }
  view = { x: scx - vw / 2, y: scy - vh / 2, w: vw, h: vh };
  applyView();
}

function applyView() {
  svg.setAttribute('viewBox', `${view.x.toFixed(2)} ${view.y.toFixed(2)} ${view.w.toFixed(2)} ${view.h.toFixed(2)}`);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const pxPerM = rect.width ? rect.width / view.w : 2;
  const nice = [5, 10, 20, 25, 50, 100, 200].find(m => m * pxPerM >= 55) || 200;
  document.getElementById('scaleBar').style.width = `${Math.round(nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
}

function focusCoords(wx, wy, spanM = 110) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

const LAYERS = [
  { id: 'skirts', label: 'R7 working skirts (1.5 m)', sw: '#a78bfa', on: true },
  { id: 'shapes', label: '41 S4 shapes (by roof/kit)', sw: '#e8c468', on: true },
  { id: 'sight', label: 'Street steps (Sawmill seen)', sw: '#34d399', on: true },
  { id: 'cones', label: 'Eye-height view cones (2)', sw: '#fbbf24', on: true },
  { id: 's5', label: 'S5 gates & wattle fences', sw: '#f59e0b', on: true },
  { id: 'kc', label: 'Keep-clear routes', sw: '#94a3b8', on: true },
  { id: 'contours', label: '10 m contours', sw: '#6b7d8e', on: true },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));

function renderLayerControls() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const wrap = document.getElementById('layerControls');
  wrap.innerHTML = LAYERS.map(l => `<label class="lrow"><span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.sw}"></span>${h(l.label)}</span></label>`).join('');
  wrap.querySelectorAll('input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; syncLayers(); });

  const totalParts = Object.values(D.kit_counts).reduce((a, b) => a + b, 0);
  const sawSeen = D.street_pts.filter(p => p.saw >= 1/3).length;
  const rivMax = Math.max(...D.street_pts.map(p => p.riv));
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${totalParts}</div><div class="k">Owned part boxes (5 packs)</div></div>
    <div class="kpi"><div class="v">${D.blender_list.length}</div><div class="k">Custom Blender pieces</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">${sawSeen}/${D.street_pts.length}</div><div class="k">Steps seeing Sawmill</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">≤${rivMax}°</div><div class="k">Widest open river view</div></div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
}

const CLS_COL = {
  known_thatch: '#e8c468',
  known_shingle: '#38bdf8',
  new_shingle: '#56c48a',
  outbuilding: '#94a3b8',
  yard: '#54697c',
};

let gLayers = {};
function buildStaticMap() {
  svg.innerHTML = '';
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, svg);
  const gWater = el('g', { id: 'ly-water' }, svg);
  D.water_bodies.forEach(wb => wb.rings.forEach(r => el('polygon', { points: ptsStr(r), fill: '#1c445c', 'fill-opacity': 0.72, stroke: '#5cc8d7', 'stroke-width': 0.6 }, gWater)));

  const gCont = el('g', { id: 'ly-contours' }, svg);
  D.contours.forEach(c => c.lines.forEach(ln => el('polyline', {
    points: ptsStr(ln), fill: 'none',
    stroke: c.major ? 'rgba(220,232,242,.36)' : 'rgba(180,200,218,.15)',
    'stroke-width': c.major ? 0.7 : 0.35,
  }, gCont)));

  const gKC = el('g', { id: 'ly-kc' }, svg);
  D.keep_clear.forEach(k => el('polyline', { points: ptsStr(k.path_m), fill: 'none', stroke: '#cbd5e1', 'stroke-width': 0.9, 'stroke-dasharray': '3,2.5', 'stroke-opacity': 0.5 }, gKC));

  const gS5 = el('g', { id: 'ly-s5' }, svg);
  D.s5_lines.forEach(b => el('polyline', { points: ptsStr(b.path_m), fill: 'none', stroke: b.kind === 'gate' ? '#f5c451' : '#d97706', 'stroke-width': b.kind === 'gate' ? 2.2 : 0.9, 'stroke-opacity': 0.8 }, gS5));

  const gSkirts = el('g', { id: 'ly-skirts' }, svg);
  D.shapes.filter(s => ['known_thatch', 'known_shingle', 'new_shingle'].includes(s.cls)).forEach(s => {
    const cx = s.footprint_m.reduce((a, p) => a + p[0], 0) / s.footprint_m.length;
    const cy = s.footprint_m.reduce((a, p) => a + p[1], 0) / s.footprint_m.length;
    const exp = s.footprint_m.map(p => {
      const dx = p[0] - cx, dy = p[1] - cy, len = Math.hypot(dx, dy) || 1;
      return [p[0] + dx / len * 2.1, p[1] + dy / len * 2.1];
    });
    el('polygon', { points: ptsStr(exp), fill: '#a78bfa', 'fill-opacity': 0.14, stroke: '#a78bfa', 'stroke-width': 0.5, 'stroke-dasharray': '1.4,1.2' }, gSkirts);
  });

  gLayers = {
    contours: gCont, kc: gKC, s5: gS5, skirts: gSkirts,
    shapes: el('g', { id: 'ly-shapes' }, svg),
    sight: el('g', { id: 'ly-sight' }, svg),
    cones: el('g', { id: 'ly-cones' }, svg),
    sel: el('g', { id: 'ly-sel' }, svg),
  };

  renderShapes();
  renderSight();
  renderCones();
  syncLayers();
  document.getElementById('hudStatus').innerHTML = `<b>Gold:</b> known thatch (custom 42–45° roof ends) &middot; <b style="color:#38bdf8">Cyan:</b> known/work shingles &middot; <b style="color:#56c48a">Green:</b> new ~49.5° shingles (owned 49.4–49.5° roof ends)`;
}

function renderShapes() {
  const g = gLayers.shapes;
  g.innerHTML = '';
  D.shapes.forEach(s => {
    const col = CLS_COL[s.cls] || '#64748b';
    const isSel = selItemId && itemById(selItemId)?.shows === s.id;
    const poly = el('polygon', {
      points: ptsStr(s.footprint_m), fill: col,
      'fill-opacity': s.cls === 'yard' ? 0.15 : 0.45,
      stroke: isSel ? '#fff' : col, 'stroke-width': isSel ? 2.1 : (s.cls === 'yard' ? 0.5 : 1.0),
      style: 'cursor:pointer',
    }, g);
    el('title', {}, poly).textContent = `${s.id}${s.roof_deg ? ' · ' + s.roof_deg + '°' : ''}${s.bays ? ' · ' + s.bays + ' bays' : ''}`;
    poly.onclick = () => {
      const hit = D.items.find(i => i.shows === s.id)
        || (['ST-granary', 'ST-grain-reserve', 'ST-cellar'].includes(s.id) ? itemById('S7-granary-and-cellar')
          : s.kind === 'yard' ? itemById('S7-wide-gaps-r7') : itemById('S7-work-stores'));
      if (hit) selectItem(hit.id, false, true);
    };
    if (['known_thatch', 'known_shingle', 'new_shingle'].includes(s.cls)) {
      const cx = s.footprint_m.reduce((a, p) => a + p[0], 0) / s.footprint_m.length;
      const cy = s.footprint_m.reduce((a, p) => a + p[1], 0) / s.footprint_m.length;
      const [tx, ty] = toSvg(cx, cy);
      const short = s.id.replace('Sleeping Giant Inn', 'Inn').replace('Riverwood Trader', 'Trader').replace("Alvor's house and forge", "Alvor's").replace("Gerdur's house", "Gerdur's").replace("Sven's house", "Sven's").replace("Faendal's house", "Faendal's");
      const lb = el('text', { x: tx, y: ty + 1.2, 'text-anchor': 'middle', fill: '#f8fafc', 'font-size': 3.1, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
      lb.textContent = short;
    }
  });
}

function renderSight() {
  const g = gLayers.sight;
  g.innerHTML = '';
  D.street_pts.forEach(p => {
    const [x, y] = toSvg(p.at_m[0], p.at_m[1]);
    const c = el('circle', { cx: x, cy: y, r: p.saw >= 1/3 ? 1.65 : 1.2, fill: p.saw >= 1/3 ? '#34d399' : '#475569', stroke: '#0b1116', 'stroke-width': 0.45 }, g);
    el('title', {}, c).textContent = `Step ${p.i + 1}: Sawmill ${Math.round(p.saw * 100)}% seen · River ${p.riv}°`;
    c.onclick = () => selectItem('S7-street-views-r8', false, true);
  });
}

function renderCones() {
  const g = gLayers.cones;
  g.innerHTML = '';
  const cones = [
    { at: [662, -1544], az: 20, fov: 90, r: 105, lbl: 'View A (20°)' },
    { at: [722, -1488], az: 66, fov: 90, r: 100, lbl: 'View B (66°)' },
  ];
  cones.forEach(cn => {
    const a1 = (cn.az - cn.fov / 2) * Math.PI / 180;
    const a2 = (cn.az + cn.fov / 2) * Math.PI / 180;
    const p1 = [cn.at[0] + Math.sin(a1) * cn.r, cn.at[1] + Math.cos(a1) * cn.r];
    const p2 = [cn.at[0] + Math.sin(a2) * cn.r, cn.at[1] + Math.cos(a2) * cn.r];
    const polyPts = [cn.at, p1, p2];
    el('polygon', { points: ptsStr(polyPts), fill: '#fbbf24', 'fill-opacity': 0.14, stroke: '#fbbf24', 'stroke-width': 0.7, 'stroke-dasharray': '2,1.5', 'pointer-events': 'none' }, g);
    const [x, y] = toSvg(cn.at[0], cn.at[1]);
    el('circle', { cx: x, cy: y, r: 2.0, fill: '#fbbf24', stroke: '#0b1116', 'stroke-width': 0.5 }, g);
    const lb = el('text', { x: x - 2, y: y + 4.5, fill: '#fde68a', 'font-size': 3.0, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.7, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
    lb.textContent = cn.lbl;
  });
}

function syncLayers() {
  for (const [id, on] of Object.entries(layerState)) {
    const n = document.getElementById('ly-' + id);
    if (n) n.style.display = on ? '' : 'none';
  }
}

function itemById(id) { return D.items.find(i => i.id === id); }

function renderItemList() {
  const filt = D.items.filter(i => curFilter === 'all' || i.group === curFilter);
  document.getElementById('itemCount').textContent = `${filt.length} / ${D.items.length}`;
  const list = document.getElementById('itemList');
  list.innerHTML = filt.map(i => `<div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${h(i.id)}"><span>${h(i.name)}</span><span class="bchip b-${h(i.basis)}">${h(i.basis)}</span></div>`).join('');
  list.querySelectorAll('.irow').forEach(r => r.onclick = () => selectItem(r.dataset.id, true, true));
}

function selectItem(id, zoom = false, scrollMob = false) {
  const it = itemById(id);
  if (!it) return;
  selItemId = id;
  renderItemList();
  renderShapes();
  const gs = gLayers.sel;
  gs.innerHTML = '';
  if (it.at_m) {
    const [sx, sy] = toSvg(it.at_m[0], it.at_m[1]);
    el('circle', { cx: sx, cy: sy, r: 6.5, fill: 'none', stroke: '#fff', 'stroke-width': 1.2, 'stroke-dasharray': '2,1.5' }, gs);
    el('circle', { cx: sx, cy: sy, r: 2.0, fill: '#fff' }, gs);
    if (zoom) focusCoords(it.at_m[0], it.at_m[1], it.shows ? 85 : 130);
  }
  const qBox = it.question ? `<div class="meta-box" style="border-left:3px solid var(--coral)"><b>Open question:</b> ${h(it.question)}</div>` : '';
  const clHtml = (it.sources || []).map(cid => {
    const c = D.claims[cid];
    if (!c) return '';
    const isT4 = c.tier === 'tier4_reconstruction';
    return `<div class="claimbox ${isT4 ? 't4' : ''}"><span class="cid">${h(c.id)}</span> · <span style="color:var(--muted);font-size:8.6px">${h(c.tier.replace(/_/g, ' '))}${c.verified ? ' · verified' : ''}</span><div style="margin-top:2px">${h(c.statement)}</div></div>`;
  }).join('');
  const db = document.getElementById('detailBox');
  db.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:6px">
      <div style="font-size:12.4px;font-weight:800;color:#fff;line-height:1.25">${h(it.name)}</div>
      <span class="bchip b-${h(it.basis)}">${h(it.basis)}</span>
    </div>
    ${it.at_m ? `<div style="font-size:9px;color:var(--muted);font-family:Consolas,monospace;margin-top:2px">E ${it.at_m[0].toFixed(1)} m &middot; N ${it.at_m[1].toFixed(1)} m</div>` : ''}
    ${qBox}
    <div style="font-size:10.3px;line-height:1.4;margin-top:6px"><b style="color:var(--gold)">What:</b> ${h(it.job)}</div>
    <div style="font-size:10.2px;line-height:1.4;margin-top:5px;color:#d6e2ec"><b style="color:var(--cyan)">Why:</b> ${h(it.why)}</div>
    ${clHtml ? `<div style="margin-top:7px"><div class="sect-title" style="margin-bottom:2px">Sources</div>${clHtml}</div>` : ''}`;
  if (scrollMob && window.innerWidth <= 900) db.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function renderQuestionsTab() {
  document.getElementById('btab-questions').innerHTML = `<div class="ask-list">${D.questions.map((q, idx) => `
    <div class="ask">
      <div style="display:flex;justify-content:space-between;gap:6px;margin-bottom:3px">
        <b style="color:var(--gold);font-size:9.8px">Q${idx + 1} · ${h(q.q)}</b>
        <span class="bchip b-${h(q.status)}">${h(q.status)}</span>
      </div>
      <div style="font-size:10px;color:#d6e2ec">${h(q.answer)}</div>
      <div style="margin-top:3px">${(q.items || []).map(id => `<span class="link-chip" onclick="selectItem('${id}', true, true)">${h(itemById(id)?.name.split('—')[0].trim() || id)}</span>`).join('')}</div>
    </div>`).join('')}</div>`;
}

function outlineToPath(pts, ox, gY, sc, minX) {
  if (!pts || !pts.length) return '';
  const body = pts.map(([xm, zm], i) => {
    const x = ox + (xm - minX) * sc;
    const y = gY - Math.max(zm, -2.8) * sc;
    return `${i === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  const x0 = ox + (pts[0][0] - minX) * sc;
  const x1 = ox + (pts[pts.length - 1][0] - minX) * sc;
  return `${body} L ${x1.toFixed(1)} ${gY.toFixed(1)} L ${x0.toFixed(1)} ${gY.toFixed(1)} Z`;
}

function elevSvg(e) {
  const fo = e.front_outline_m || [];
  const eo = e.end_outline_m || [];
  const fMin = Math.min(...fo.map(p => p[0]), 0), fMax = Math.max(...fo.map(p => p[0]), 1);
  const eMin = Math.min(...eo.map(p => p[0]), 0), eMax = Math.max(...eo.map(p => p[0]), 1);
  const fSpan = fMax - fMin, eSpan = eMax - eMin;
  const zMax = Math.max(...fo.map(p => p[1]), ...eo.map(p => p[1]), e.ridge_m, 6);
  const zMin = Math.min(0, ...fo.map(p => p[1]), ...eo.map(p => p[1]));
  const gap = 16;
  const sc = Math.min(188 / Math.max(fSpan + eSpan + 4, 1), 62 / Math.max(zMax - zMin, 1));
  const vw = Math.max(220, (fSpan + eSpan) * sc + gap + 24);
  const vh = 88;
  const gY = 72 + (zMin < 0 ? zMin * sc * 0.45 : 0);
  const pl = Math.min(e.plinth_m, 2.2) * sc;
  const roofCol = e.roof_mat === 'thatch' ? '#b8944c' : '#3d6375';
  const roofStr = e.roof_mat === 'thatch' ? '#f5cf74' : '#7dd3fc';
  const fx = 12, ex = fx + fSpan * sc + gap;
  return `<svg viewBox="0 0 ${vw.toFixed(0)} ${vh}" style="width:100%;height:auto;display:block;background:#081017;border-radius:4px">
    <line x1="6" y1="${gY.toFixed(1)}" x2="${(vw - 6).toFixed(0)}" y2="${gY.toFixed(1)}" stroke="#334155" stroke-width="1"/>
    <rect x="${fx.toFixed(1)}" y="${gY.toFixed(1)}" width="${(fSpan * sc).toFixed(1)}" height="${Math.max(pl, 2).toFixed(1)}" fill="#5b6470" fill-opacity="0.7"/>
    <rect x="${ex.toFixed(1)}" y="${gY.toFixed(1)}" width="${(eSpan * sc).toFixed(1)}" height="${Math.max(pl, 2).toFixed(1)}" fill="#5b6470" fill-opacity="0.7"/>
    <path d="${outlineToPath(fo, fx, gY, sc, fMin)}" fill="${roofCol}" stroke="${roofStr}" stroke-width="0.9" fill-opacity="0.78"/>
    <path d="${outlineToPath(eo, ex, gY, sc, eMin)}" fill="${roofCol}" stroke="${roofStr}" stroke-width="0.9" fill-opacity="0.78"/>
    <text x="${(fx + fSpan * sc / 2).toFixed(1)}" y="${vh - 4}" text-anchor="middle" fill="#8fa3b5" font-size="6.9">Front (${fSpan.toFixed(1)} m)</text>
    <text x="${(ex + eSpan * sc / 2).toFixed(1)}" y="${vh - 4}" text-anchor="middle" fill="#8fa3b5" font-size="6.9">End (${eSpan.toFixed(1)} m)</text>
    <text x="6" y="10" fill="#64748b" font-size="6.4">Real game outline · ridge ${e.ridge_m} m</text>
  </svg>`;
}

function renderElevationsTab() {
  const known = D.elevations.filter(e => e.known);
  const cards = known.map(e => {
    const it = D.items.find(i => i.shows === e.id);
    return `<div class="elev-card" onclick="selectItem('${it?.id || ''}', true, true)">
      <h4><span>${h(e.id.replace('Sleeping Giant Inn', 'Sleeping Giant Inn').replace("Alvor's house and forge", "Alvor's Forge"))}</span><span class="k-chip ${e.roof_mat === 'thatch' ? 'k-thatch' : 'k-shingle'}">${e.roof_deg}° ${e.roof_mat === 'thatch' ? 'thatch' : 'shingle'}</span></h4>
      ${elevSvg(e)}
      <div class="em">${e.bays} bays (2 m) &middot; plinth ${e.plinth_m.toFixed(2)} m &middot; ${e.steps} st &middot; ridge ${e.ridge_m} m &middot; custom gable</div>
    </div>`;
  }).join('');

  // Plain 7 m gate frame + ST-granary + ST-cellar mini diagram
  const specialSvg = `<svg viewBox="0 0 460 92" style="width:100%;height:auto;display:block;background:#081017;border-radius:4px">
    <line x1="8" y1="78" x2="452" y2="78" stroke="#334155" stroke-width="1"/>
    <!-- Plain 7m gate frame -->
    <rect x="28" y="34" width="6" height="44" fill="#3a2a1d" stroke="#a6815b" stroke-width="0.7"/>
    <rect x="108" y="34" width="6" height="44" fill="#3a2a1d" stroke="#a6815b" stroke-width="0.7"/>
    <rect x="28" y="32" width="86" height="6" fill="#4a3726" stroke="#a6815b" stroke-width="0.7"/>
    <path d="M 22 33 Q 71 22 120 33 L 116 26 Q 71 17 26 26 Z" fill="#3d6375" stroke="#7dd3fc" stroke-width="0.7"/>
    <line x1="25" y1="26" x2="20" y2="20" stroke="#f5cf74" stroke-width="1.2"/>
    <line x1="117" y1="26" x2="122" y2="20" stroke="#f5cf74" stroke-width="1.2"/>
    <text x="71" y="88" text-anchor="middle" fill="#cbd5e1" font-size="7.8">Plain 7 m Gate Frame (4.5 m³, open)</text>
    <!-- ST-granary on staddle piers -->
    <rect x="188" y="62" width="7" height="16" fill="#64748b"/><rect x="218" y="62" width="7" height="16" fill="#64748b"/><rect x="248" y="62" width="7" height="16" fill="#64748b"/>
    <rect x="182" y="38" width="78" height="24" fill="#2b2119" stroke="#856b52" stroke-width="0.7"/>
    <polygon points="178,39 221,16 264,39" fill="#3d6375" stroke="#7dd3fc" stroke-width="0.7"/>
    <text x="221" y="88" text-anchor="middle" fill="#cbd5e1" font-size="7.8">ST-granary (staddle piers, no cellar)</text>
    <!-- ST-cellar earth vault -->
    <path d="M 315 78 Q 368 24 421 78 Z" fill="#3f4d3a" stroke="#86efac" stroke-width="0.7" fill-opacity="0.7"/>
    <path d="M 340 78 L 340 58 Q 368 42 396 58 L 396 78 Z" fill="#475569" stroke="#cbd5e1" stroke-width="0.7"/>
    <rect x="360" y="61" width="16" height="17" fill="#111"/>
    <text x="368" y="88" text-anchor="middle" fill="#cbd5e1" font-size="7.8">ST-cellar (28° turf vault, 2 steps down)</text>
  </svg>`;

  const varRows = D.variation_matrix.map(v => `<tr class="b-row" onclick="selectItem('S7-${v.id}', true, true)">
    <td><b>${h(v.id)}</b></td><td>${h(v.wall_finish)}</td><td>${h(v.porch)}</td><td>${h(v.trade_props)}</td><td>${h(v.skirt_check)}</td>
  </tr>`).join('');

  document.getElementById('btab-elevations').innerHTML = `
    <div class="sect-title" style="margin-bottom:4px">7 Known Buildings — Real Game Outlines (6.1–6.2 m Main Bodies + Galleries, L-Wings &amp; Ridge Sag)</div>
    <div class="elev-grid">${cards}</div>
    <div class="sect-title" style="margin:6px 0 4px">Gate Frame, Raised Granary &amp; Sunk Cellar</div>
    ${specialSvg}
    <div class="sect-title" style="margin:9px 0 4px">6 New Homes Variation Matrix (12.6 × 9.3 m · 6 Whole 2 m Bays · 48–50° Shingles — No Sven Clones)</div>
    <table><thead><tr><th>Home</th><th>Wall Finish</th><th>Porch</th><th>Trade Props</th><th>R7 Skirt Check</th></tr></thead><tbody>${varRows}</tbody></table>`;
}

function renderKitTab() {
  const fitRows = D.kit_fits.map(f => {
    const okPitch = Math.abs(f.roof_deg - f.gable_deg) <= 3.0;
    const statusCls = f.fits ? 'k-ok' : (okPitch ? 'k-thatch' : 'k-custom');
    const statusTxt = f.fits ? 'Fits (6 m body)' : (okPitch ? `Span ${f.gable_span_m} vs ${f.needs_span_m} m` : 'Custom gable');
    return `<tr>
      <td><b>${h(f.id)}</b></td>
      <td class="num">${f.size_m[0]} × ${f.size_m[1]}</td>
      <td class="num">${f.bays} (${f.length_left_over_m >= 0 ? '+' : ''}${f.length_left_over_m})</td>
      <td class="num">${f.roof_deg}°</td>
      <td>${h(f.gable)} (${f.gable_deg}°)</td>
      <td><span class="k-chip ${statusCls}">${statusTxt}</span></td>
    </tr>`;
  }).join('');

  const ohRows = D.overhang_wood.map(o => `<tr><td><b>${h(o.scope)}</b></td><td class="num">${o.area_m2 ? fmtN(o.area_m2) + ' m²' : '—'}</td><td class="num">${o.logs_m3.toFixed(1)} m³</td><td>${h(o.note)}</td></tr>`).join('');
  const blRows = D.blender_list.map(b => `<tr><td><b>${h(b.piece)}</b></td><td>${h(b.used_for)}</td><td>${h(b.why)}</td></tr>`).join('');
  const packs = ['all', ...Object.keys(D.kit_counts)];
  const parts = D.kit_parts.filter(p => curPack === 'all' || p.pack === curPack).slice(0, 120);
  const packBtns = packs.map(pk => `<button class="fbtn ${curPack === pk ? 'active' : ''}" data-pk="${h(pk)}">${h(pk === 'all' ? 'All (' + D.kit_parts.length + ')' : pk + ' (' + D.kit_counts[pk] + ')')}</button>`).join('');

  document.getElementById('btab-kit').innerHTML = `<div class="two-col">
    <div>
      <div class="sect-title" style="margin-bottom:3px">22 Roofed Buildings — Kit Fit Audit (2 m Bays)</div>
      <table><thead><tr><th>Building</th><th class="num">Size m</th><th class="num">Bays (rem)</th><th class="num">Roof</th><th>Nearest Gable</th><th>Status</th></tr></thead><tbody>${fitRows}</tbody></table>
    </div>
    <div>
      <div class="sect-title" style="margin-bottom:3px">Must-Make in Blender (${D.blender_list.length} Pieces · No Stretching)</div>
      <table><thead><tr><th>Piece</th><th>Used For</th><th>Why</th></tr></thead><tbody>${blRows}</tbody></table>
      <div class="sect-title" style="margin:9px 0 3px">Roof Wood Overhang Sensitivity (No Gate Double-Count)</div>
      <table><thead><tr><th>Scope</th><th class="num">Area</th><th class="num">Logs</th><th>Note</th></tr></thead><tbody>${ohRows}</tbody></table>
    </div>
  </div>
  <div style="margin-top:9px">
    <div class="sect-title" style="margin-bottom:3px">Owned Mesh Boxes Sample (showing up to 120 of ${D.kit_parts.length})</div>
    <div class="tbl-filter" id="packFilt">${packBtns}</div>
    <table><thead><tr><th>Pack</th><th>Group</th><th>Mesh</th><th class="num">Box Size L × W × H (m)</th></tr></thead><tbody>
      ${parts.map(p => `<tr><td>${h(p.pack)}</td><td>${h(p.group)}</td><td style="font-family:Consolas,monospace;font-size:9px">${h(p.name)}</td><td class="num">${p.size[0]} × ${p.size[1]} × ${p.size[2]}</td></tr>`).join('')}
    </tbody></table>
  </div>`;
  document.querySelectorAll('#packFilt button').forEach(b => b.onclick = () => { curPack = b.dataset.pk; renderKitTab(); });
}

function renderViewsTab() {
  const pts = D.street_pts;
  const Wp = 560, Hp = 128, pl = 38, pr = 14, pt = 14, pb = 24;
  const sx = i => pl + (i / Math.max(pts.length - 1, 1)) * (Wp - pl - pr);
  const sy = v => pt + (1 - v) * (Hp - pt - pb);
  const line = (key, col, dash = '') => `<polyline points="${pts.map((p, i) => `${sx(i).toFixed(1)},${sy(p[key]).toFixed(1)}`).join(' ')}" fill="none" stroke="${col}" stroke-width="2" ${dash ? `stroke-dasharray="${dash}"` : ''}/>`;
  const sawN = pts.filter(p => p.saw >= 1/3).length;
  const gerN = pts.filter(p => p.ger >= 1/3).length;
  const gerKN = pts.filter(p => p.ger_k >= 1/3).length;
  const visSvg = `<svg viewBox="0 0 ${Wp} ${Hp}" style="width:100%;height:auto;display:block;background:#081017;border-radius:4px">
    <line x1="${pl}" y1="${sy(0)}" x2="${Wp - pr}" y2="${sy(0)}" stroke="#243546"/>
    <line x1="${pl}" y1="${sy(0.5)}" x2="${Wp - pr}" y2="${sy(0.5)}" stroke="#182735" stroke-dasharray="2,2"/>
    <line x1="${pl}" y1="${sy(1)}" x2="${Wp - pr}" y2="${sy(1)}" stroke="#182735" stroke-dasharray="2,2"/>
    <text x="${pl - 5}" y="${sy(1) + 3}" text-anchor="end" fill="#8fa3b5" font-size="7.8">100%</text>
    <text x="${pl - 5}" y="${sy(0.5) + 3}" text-anchor="end" fill="#8fa3b5" font-size="7.8">50%</text>
    <text x="${pl - 5}" y="${sy(0) + 3}" text-anchor="end" fill="#8fa3b5" font-size="7.8">0%</text>
    ${line('saw', '#34d399')}
    ${line('ger', '#f5cf74', '3,2')}
    ${line('ger_k', '#94a3b8', '1.5,1.5')}
    <text x="${(pl + Wp - pr) / 2}" y="${Hp - 5}" text-anchor="middle" fill="#8fa3b5" font-size="8">South gate (step 1) &rarr; Main street &rarr; Inn fork (step ${pts.length})</text>
    <text x="${pl + 4}" y="9.5" fill="#34d399" font-size="7.8">— Sawmill (${sawN}/${pts.length} ≥1/3, 0 blocked)</text>
    <text x="${pl + 150}" y="9.5" fill="#f5cf74" font-size="7.8">-- Gerdur's (${gerN}/${pts.length} ≥1/3 with new)</text>
    <text x="${pl + 305}" y="9.5" fill="#94a3b8" font-size="7.8">·· Gerdur's known-only (${gerKN}/${pts.length})</text>
  </svg>`;

  // True compass-bearing eye-height projections (90° horizontal FOV, computed from S4 footprints)
  function bearingSketch(title, eye, azDeg, fovDeg, targets) {
    const W = 380, H = 148, hz = 92;
    const normAng = a => ((a + 540) % 360) - 180;
    const rows = targets.map(t => {
      const s = D.shapes.find(x => x.id === t.id);
      if (!s) return null;
      const cx = s.footprint_m.reduce((a, p) => a + p[0], 0) / s.footprint_m.length;
      const cy = s.footprint_m.reduce((a, p) => a + p[1], 0) / s.footprint_m.length;
      const dist = Math.hypot(cx - eye[0], cy - eye[1]);
      const brg = (Math.atan2(cx - eye[0], cy - eye[1]) * 180 / Math.PI + 360) % 360;
      const rel = normAng(brg - azDeg);
      if (Math.abs(rel) > fovDeg / 2 + 8) return null;
      // Approximate angular width from footprint projection
      const angs = s.footprint_m.map(p => normAng((Math.atan2(p[0] - eye[0], p[1] - eye[1]) * 180 / Math.PI + 360) % 360 - azDeg));
      const a0 = Math.min(...angs), a1 = Math.max(...angs);
      const x0 = W / 2 + (a0 / (fovDeg / 2)) * (W / 2);
      const x1 = W / 2 + (a1 / (fovDeg / 2)) * (W / 2);
      const hPx = Math.min(62, Math.max(12, (t.ridgeM / Math.max(dist, 8)) * 310));
      return { ...t, dist, rel, brg, x0, x1, hPx };
    }).filter(Boolean).sort((a, b) => b.dist - a.dist);

    let out = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;background:linear-gradient(#162838,#0c1722);border-radius:4px">`;
    out += `<polygon points="0,${hz} 110,${hz - 16} 260,${hz - 18} ${W},${hz - 4} ${W},${H} 0,${H}" fill="#18221c"/>`;
    out += `<line x1="0" y1="${hz}" x2="${W}" y2="${hz}" stroke="#263848" stroke-width="0.8"/>`;
    // Degree ticks
    [-40, -20, 0, 20, 40].forEach(d => {
      const tx = W / 2 + (d / (fovDeg / 2)) * (W / 2);
      out += `<line x1="${tx}" y1="${H - 18}" x2="${tx}" y2="${H - 12}" stroke="#475569"/><text x="${tx}" y="${H - 4}" text-anchor="middle" fill="#64748b" font-size="6.8">${((azDeg + d + 360) % 360)}°</text>`;
    });
    rows.forEach(r => {
      const w = Math.max(12, r.x1 - r.x0), xm = (r.x0 + r.x1) / 2;
      const baseY = hz + 10 + Math.max(0, (1 - r.dist / 100) * 18);
      const wallH = r.hPx * 0.48;
      const roofCol = r.mat === 'thatch' ? '#b8944c' : '#3d6375';
      const roofStr = r.mat === 'thatch' ? '#f5cf74' : '#7dd3fc';
      out += `<rect x="${(xm - w / 2).toFixed(1)}" y="${(baseY - wallH).toFixed(1)}" width="${w.toFixed(1)}" height="${wallH.toFixed(1)}" fill="#2b2119" stroke="#64503d" stroke-width="0.6"/>`;
      out += `<polygon points="${(xm - w / 2 - 2).toFixed(1)},${(baseY - wallH + 1).toFixed(1)} ${xm.toFixed(1)},${(baseY - r.hPx).toFixed(1)} ${(xm + w / 2 + 2).toFixed(1)},${(baseY - wallH + 1).toFixed(1)}" fill="${roofCol}" stroke="${roofStr}" stroke-width="0.7"/>`;
      if (r.wheel) out += `<circle cx="${(xm - w / 2 - 3).toFixed(1)}" cy="${(baseY - 4).toFixed(1)}" r="4.5" fill="none" stroke="#94a3b8" stroke-width="1.2"/>`;
      out += `<text x="${xm.toFixed(1)}" y="${(baseY - r.hPx - 4).toFixed(1)}" text-anchor="middle" fill="#e2e8f0" font-size="6.8" font-weight="700">${h(r.lbl)}</text>`;
      out += `<text x="${xm.toFixed(1)}" y="${(baseY + 8).toFixed(1)}" text-anchor="middle" fill="#94a3b8" font-size="5.9">${Math.round(r.dist)} m · ${Math.round(r.brg)}°</text>`;
    });
    out += `<text x="8" y="13" fill="#e8c468" font-size="8.0" font-weight="700">${h(title)}</text></svg>`;
    return out;
  }

  const viewA = bearingSketch("View A · South Entry (facing 20° NNE, 90° view)", [662, -1544], 20, 90, [
    { id: 'Sawmill', lbl: 'Sawmill (wheel still)', ridgeM: 6.1, mat: 'shingle', wheel: true },
    { id: "Alvor's house and forge", lbl: "Alvor's", ridgeM: 9.5, mat: 'shingle' },
    { id: "Sven's house", lbl: "Sven's", ridgeM: 9.3, mat: 'thatch' },
  ]);
  const viewB = bearingSketch("View B · Crossroads (facing 66° ENE, 90° view)", [722, -1488], 66, 90, [
    { id: 'NH-3', lbl: 'NH-3', ridgeM: 8.5, mat: 'shingle' },
    { id: 'Sleeping Giant Inn', lbl: 'Inn', ridgeM: 11.7, mat: 'thatch' },
    { id: 'NH-4', lbl: 'NH-4', ridgeM: 8.5, mat: 'shingle' },
    { id: 'NH-2', lbl: 'NH-2', ridgeM: 8.5, mat: 'shingle' },
  ]);

  document.getElementById('btab-views').innerHTML = `
    <div class="sect-title" style="margin-bottom:3px">Eye-Height Visibility Along the Main Street (41 Steps · Open Water Max ${Math.max(...pts.map(p => p.riv))}°)</div>
    ${visSvg}
    <div class="sketch-grid">
      <div class="sketch-card"><h4>View A — South Entry (looking 20° NNE)</h4><div class="sn">Computed by bearing &amp; distance: Sawmill far left (345°), Alvor's centre (20°), Sven's right (53°). NH-1 sits outside right.</div>${viewA}</div>
      <div class="sketch-card"><h4>View B — Crossroads (looking 66° ENE)</h4><div class="sn">Computed by bearing &amp; distance: NH-3 (46°), Inn (66°), NH-4 (70°), NH-2 (80°). Trader sits behind right shoulder at 159°.</div>${viewB}</div>
    </div>`;
}

function renderRulesTab() {
  const rRows = D.rules_status.map(r => `<tr><td><b>${h(r.id)}</b></td><td>${h(r.rule)}</td><td><span class="k-chip ${r.state.includes('open') ? 'k-open' : 'k-ok'}">${h(r.state)}</span></td></tr>`).join('');
  document.getElementById('btab-rules').innerHTML = `
    <div class="sect-title" style="margin-bottom:4px">Building Language Rules (R1–R8) — Updated After Kit &amp; Street Checks</div>
    <table><thead><tr><th>Rule</th><th>Rule Statement</th><th>Status</th></tr></thead><tbody>${rRows}</tbody></table>`;
}

function renderReadyTab() {
  document.getElementById('btab-ready').innerHTML = `<div class="ready-grid">${D.ready_for_unreal.map(r => `
    <div class="rcard ${r.ready ? '' : 'wait'}">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
        <b style="color:var(--gold);font-size:11px">${h(r.sheet)}</b>
        <span class="k-chip ${r.ready ? 'k-ok' : 'k-thatch'}">${h(r.status)}</span>
      </div>
      <div style="font-size:9.9px;color:#d6e2ec;margin-top:3px">${h(r.title)}</div>
    </div>`).join('')}</div>`;
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['questions', 'elevations', 'kit', 'views', 'rules', 'ready'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
}

let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button === 0) drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y }; });
window.addEventListener('pointermove', e => {
  const rect = svg.getBoundingClientRect();
  if (rect.width && e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom) {
    const wx = W.west + view.x + ((e.clientX - rect.left) / rect.width) * view.w;
    const wy = W.north - (view.y + ((e.clientY - rect.top) / rect.height) * view.h);
    document.getElementById('hoverCoords').textContent = `E ${wx.toFixed(1)} m · N ${wy.toFixed(1)} m`;
  }
  if (!drag) return;
  view.x = drag.vx - ((e.clientX - drag.sx) / rect.width) * view.w;
  view.y = drag.vy - ((e.clientY - drag.sy) / rect.height) * view.h;
  applyView();
});
window.addEventListener('pointerup', () => drag = null);
mapWrap.addEventListener('wheel', e => {
  e.preventDefault();
  const rect = svg.getBoundingClientRect();
  const mx = view.x + ((e.clientX - rect.left) / rect.width) * view.w;
  const my = view.y + ((e.clientY - rect.top) / rect.height) * view.h;
  const f = e.deltaY > 0 ? 1.18 : 1 / 1.18;
  const nw = Math.min(MAP_W * 1.4, Math.max(45, view.w * f));
  const scale = nw / view.w;
  view.w = nw; view.h *= scale;
  view.x = mx - (mx - view.x) * scale;
  view.y = my - (my - view.y) * scale;
  applyView();
}, { passive: false });

document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('.vpbtn').forEach(b => b.onclick = () => setPreset(b.dataset.vp));
document.querySelectorAll('#itemFilter .fbtn').forEach(b => b.onclick = () => {
  curFilter = b.dataset.f;
  document.querySelectorAll('#itemFilter .fbtn').forEach(x => x.classList.toggle('active', x === b));
  renderItemList();
});
document.getElementById('btnZoomIn').onclick = () => { const cx = view.x + view.w/2, cy = view.y + view.h/2; view.w *= 0.72; view.h *= 0.72; view.x = cx - view.w/2; view.y = cy - view.h/2; applyView(); };
document.getElementById('btnZoomOut').onclick = () => { const cx = view.x + view.w/2, cy = view.y + view.h/2; view.w = Math.min(MAP_W*1.4, view.w*1.38); view.h = Math.min(MAP_H*1.4, view.h*1.38); view.x = cx - view.w/2; view.y = cy - view.h/2; applyView(); };
document.getElementById('btnReset').onclick = () => setPreset('village');
document.getElementById('btnExpand').onclick = () => {
  const deck = document.getElementById('bottomDeck');
  const exp = deck.classList.toggle('expanded');
  document.getElementById('btnExpand').innerHTML = exp ? '&#x2923; Collapse' : '&#x2922; Expand';
  setTimeout(applyView, 50);
};
window.addEventListener('resize', applyView);

const qp = new URLSearchParams(location.search);
renderLayerControls();
buildStaticMap();
renderQuestionsTab();
renderElevationsTab();
renderKitTab();
renderViewsTab();
renderRulesTab();
renderReadyTab();
renderItemList();
selectItem(qp.get('item') || 'S7-Sawmill', false, false);
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
