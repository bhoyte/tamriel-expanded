"""Build Riverwood Atlas Sheet S14 (The whole ground) as one offline HTML page.

Reads dynamically at build time (stays local — game tree positions never enter tracked YAML):
  - pipeline/cities/riverwood/atlas/data/ground.json
  - pipeline/cities/riverwood/atlas/data/surface.png
  - cities/riverwood/atlas/draft/S3.yaml, S4.yaml, S5.yaml

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S14.html
"""
from __future__ import annotations

import json
import re

import numpy as np
import yaml
from PIL import Image

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    png_b64,
    sheet_nav_html,
    sheet_status,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S14.html"


def _hex_rgb(hx: str) -> tuple[int, int, int]:
    h = hx.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "review", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "village data", s, flags=re.I)
    return s


def _build_surface_png_b64(g: dict) -> str:
    codes = np.asarray(Image.open(DATA_DIR / g["frame"]["file"]), dtype=np.uint8)
    rgb = np.zeros((*codes.shape, 3), dtype=np.uint8)
    for sf in g["surfaces"]:
        rgb[codes == int(sf["code"])] = _hex_rgb(sf["colour"])
    return png_b64(rgb, mode="RGB")


def build() -> None:
    g = json.loads((DATA_DIR / "ground.json").read_text(encoding="utf-8"))
    flume_path = DATA_DIR / "flume.json"
    flume_out = None
    if flume_path.exists():
        fl = json.loads(flume_path.read_text(encoding="utf-8"))
        flume_out = {
            "line_m": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in fl.get("line_m", [])],
            "length_m": fl.get("length_m"),
            "highest_m": fl.get("highest_m"),
            "frames": fl.get("frames"),
            "dig_m3": fl.get("dig_m3"),
            "carries_l_s": fl.get("carries_l_s"),
            "needs_l_s": fl.get("needs_l_s"),
        }
    ground_yaml = yaml.safe_load((ATLAS_DIR / "ground.yaml").read_text(encoding="utf-8"))
    s4 = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5 = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))

    fr = g["frame"]
    pw, ph = int(fr["pixels"][0]), int(fr["pixels"][1])
    step = float(fr["step_m"])
    west = float(fr["west"])
    north = float(fr["north"])
    east = west + (pw - 1) * step
    south = north - (ph - 1) * step

    surf_b64 = _build_surface_png_b64(g)

    # Compact trees (game + ours kept separate for toggle)
    trees_out = [
        [round(float(t["at_m"][0]), 1), round(float(t["at_m"][1]), 1), round(float(t["height_m"]), 1), 1 if t["kind"] == "maple" else 0, 1 if t["origin"] == "game" else 0]
        for t in g.get("trees", [])
    ]
    felled_out = [
        [round(float(t["at_m"][0]), 1), round(float(t["at_m"][1]), 1), round(float(t["height_m"]), 1)]
        for t in g.get("felled", [])
    ]

    things_out = [
        {
            "id": th["id"],
            "name": th["name"],
            "at_m": [round(float(th["at_m"][0]), 1), round(float(th["at_m"][1]), 1)],
            "beside": th.get("beside", ""),
            "why": _clean_prose(th.get("why", "")),
        }
        for th in g.get("things", [])
    ]

    gardens_out = [
        {
            "id": gd["id"],
            "name": gd["name"],
            "grows": gd.get("grows", ""),
            "why": _clean_prose(gd.get("why", "")),
            "area_m2": gd["area_m2"],
            "fence_m": gd.get("fence_m", 0),
            "line_m": gd.get("line_m", []),
            "gate_m": gd.get("gate_m"),
            "sun": gd.get("sun", {}),
        }
        for gd in g.get("gardens", [])
    ]

    shapes = [
        {
            "id": b["id"],
            "label": b.get("label", b["id"]),
            "known": bool(b.get("known")),
            "footprint_m": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in (b.get("footprint_m") or [])],
        }
        for b in s4.get("buildings", [])
        if b.get("footprint_m")
    ]
    s5_lines = [
        {"id": b["id"], "kind": b["kind"], "line_m": b["line_m"]}
        for b in s5.get("boundaries", [])
    ]

    payload = {
        "sheet": {
            "id": "S14",
            "title": "The whole ground",
            "status": sheet_status("S14"),
            "question": "What covers every square metre — mud, chips, cobbles, beds, water, rock, trees, stacks and tools — and where do the missing gardens go?",
            "note": _clean_prose(g.get("note", "")),
        },
        "window": {"west": west, "east": east, "north": north, "south": south},
        "surface_png": surf_b64,
        "surfaces": g["surfaces"],
        "gardens": gardens_out,
        "old_gardens": g.get("old_gardens", {}),
        "clamps": g.get("clamps", []),
        "new_ways": g.get("new_ways", []),
        "trees": trees_out,
        "crown_m": ground_yaml["trees"]["crown_m"],
        "felled": felled_out,
        "things": things_out,
        "shapes": shapes,
        "s5_lines": s5_lines,
        "flume": flume_out,
        "totals": g.get("totals", {}),
        "problems": [_clean_prose(p) for p in (g.get("problems") or [])],
        "limits": [
            "Every 0.5 m pixel carries one of 21 real ground surfaces (zero empty grey background).",
            "Game tree locations stay strictly local in this offline HTML sheet — never committed to tracked YAML.",
            "Soil quality of the new gardens has not been tested; trees are toggleable so beds & paths show cleanly.",
            "No characters appear on screen — ground wear, chopping blocks, tubs, targets and clamps show the life.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S14"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S14"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB) — {len(g['surfaces'])} surfaces, {len(trees_out)} trees, {len(things_out)} things")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S14 — The Whole Ground</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:8.8px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.alert-box{background:#241918;border:1px solid #6b3b31;border-left:3px solid var(--coral);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.36;color:#f1d7d1}
.ok-box{background:#13211b;border:1px solid #2e5d48;border-left:3px solid var(--green);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.36;color:#d2f0e0}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.1px;line-height:1.36}
.srow{display:flex;align-items:center;gap:6px;padding:2.5px 4px;border-radius:4px;font-size:9.2px;cursor:pointer}
.srow:hover,.srow.sel{background:#1b2936}
.srow .sw{width:11px;height:11px;border-radius:2px;border:1px solid rgba(255,255,255,.18);flex-shrink:0}
.srow .area{margin-left:auto;font-size:8.2px;color:var(--muted);font-variant-numeric:tabular-nums}
.slist{max-height:260px;overflow-y:auto;display:flex;flex-direction:column;gap:1px}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.num-r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}
.gcard{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--green);border-radius:6px;padding:7px 9px;font-size:9.2px;line-height:1.36;cursor:pointer}
.gcard h4{font-size:10.2px;color:#fff;margin-bottom:2px;display:flex;justify-content:space-between;gap:5px}
.hud-tl{max-width:calc(100% - 56px)}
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
  .mapwrap{order:1;flex:none;height:55vh;touch-action:none}
  aside.right{order:2;border-left:none;overflow:visible;display:flex;flex-direction:column}
  #detailBox{order:-1;flex:none!important;overflow:visible!important}
  .bottom{order:3}
  aside.left{order:4;border-right:none;overflow:visible}
  .bottom,.bottom.tall,.bottom.expanded{height:auto}
  .btabs,.btabs .grp{flex-wrap:wrap;height:auto}
  .bbody{max-height:60vh;overflow:auto}
  .slist,.ilist{max-height:190px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S14</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; The Whole Ground <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <button class="vpbtn" data-vp="village">Village</button>
    <button class="vpbtn" data-vp="gardens">New Gardens</button>
    <button class="vpbtn" data-vp="east">Dung-Side</button>
    <button class="vpbtn" data-vp="south">South Bench</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Ground Totals</div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div id="problemBox"></div>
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
        <div id="hoverCoords" style="font-family:Consolas,monospace;color:#b8d4e3">0.5 m / pixel</div>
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
          <button class="btab active" data-btab="surfaces">1 &middot; 21 Ground Surfaces</button>
          <button class="btab" data-btab="gardens">2 &middot; Gardens &amp; Clamps</button>
          <button class="btab" data-btab="things" id="tabBtnThings">3 &middot; Outdoor Things</button>
          <button class="btab" data-btab="trees">4 &middot; Trees &amp; Felled</button>
          <button class="btab" data-btab="open">5 &middot; Gaps &amp; Problems</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-surfaces"></div>
        <div id="btab-gardens" class="hidden"></div>
        <div id="btab-things" class="hidden"></div>
        <div id="btab-trees" class="hidden"></div>
        <div id="btab-open" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div class="sect-title">21 Surfaces <span style="color:var(--muted)">click to read</span></div>
    <div class="slist" id="surfaceList"></div>
    <div class="card" id="detailBox" style="flex:1;overflow-y:auto"></div>
  </aside>
</div>

<script>
const D = __PAYLOAD__;
const W = D.window;
const SVG_NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('mapSvg');
const MAP_W = W.east - W.west, MAP_H = W.north - W.south;

const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt0 = n => Math.round(Number(n??0)).toLocaleString('en-US');
const toSvg = (wx, wy) => [wx - W.west, W.north - wy];
const ptsStr = pts => pts.map(p => { const [x,y] = toSvg(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' ');

let view = { x: 0, y: 0, w: 300, h: 220 };
const PRESETS = {
  village: [615, 865, -1615, -1385],
  gardens: [690, 865, -1620, -1495],
  east:    [785, 865, -1555, -1495],
  south:   [690, 765, -1625, -1555],
};
function setPreset(name){
  const [x0,x1,y0,y1] = PRESETS[name] || PRESETS.village;
  const [scx,scy] = toSvg((x0+x1)/2, (y0+y1)/2);
  const pw = x1-x0, ph = y1-y0;
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width/rect.height : 1.7;
  let vw = pw, vh = pw/ar; if (vh < ph) { vh = ph; vw = ph*ar; }
  view = { x: scx-vw/2, y: scy-vh/2, w: vw, h: vh }; applyView();
}
function applyView(){
  svg.setAttribute('viewBox', `${view.x.toFixed(2)} ${view.y.toFixed(2)} ${view.w.toFixed(2)} ${view.h.toFixed(2)}`);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const pxPerM = rect.width ? rect.width/view.w : 2;
  const nice = [5,10,20,25,50,100].find(m => m*pxPerM >= 55) || 100;
  document.getElementById('scaleBar').style.width = `${Math.round(nice*pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
}

const LAYERS = [
  { id: 'gardens', label: `${D.gardens.length} new gardens, clamps & ways`, sw: '#76c462', on: true },
  { id: 'things', label: `${D.things.length} outdoor things & tools`, sw: '#e8c468', on: true },
  { id: 'trees', label: `Tree canopies (${D.trees.length})`, sw: '#2f5a32', on: true },
  { id: 'felled', label: `Felled trees (${D.felled.length})`, sw: '#a17a4d', on: true },
  { id: 'bldgs', label: 'Building outlines', sw: '#94a3b8', on: true },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));

function renderSidebar(){
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const thBtn = document.getElementById('tabBtnThings');
  if (thBtn) thBtn.textContent = `3 · ${D.things.length} Outdoor Things`;
  const wrap = document.getElementById('layerControls');
  wrap.innerHTML = LAYERS.map(l => `<label class="lrow"><span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on?'checked':''}/><span class="sw" style="background:${l.sw}"></span>${h(l.label)}</span></label>`).join('');
  wrap.querySelectorAll('input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; syncLayers(); });
  const t = D.totals;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v" style="color:${t.new_garden_m2>=t.needed_m2?'var(--green)':'var(--coral)'}">${fmt0(t.new_garden_m2)} m²</div><div class="k">New beds / ${fmt0(t.needed_m2)} needed</div></div>
    <div class="kpi"><div class="v" style="color:var(--amber)">${fmt0(t.new_fence_m)} m</div><div class="k">New fence (${t.fence_wood_m3} m³)</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">${t.trees_game+t.trees_ours}</div><div class="k">${t.trees_game} game · ${t.trees_ours} ours</div></div>
    <div class="kpi"><div class="v">${t.things}</div><div class="k">Outdoor things · ${t.root_heaps} clamps</div></div>`;
  document.getElementById('problemBox').innerHTML = D.problems.length
    ? `<div class="alert-box"><b>Open problem:</b> ${D.problems.map(h).join(' · ')}</div>`
    : `<div class="ok-box">All garden &amp; ground checks pass.</div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
  document.getElementById('surfaceList').innerHTML = D.surfaces.map(s => `<div class="srow" data-code="${s.code}"><span class="sw" style="background:${s.colour}"></span><span>${h(s.name)}</span><span class="area">${fmt0(s.area_m2)} m²</span></div>`).join('');
  document.querySelectorAll('.srow').forEach(r => r.onclick = () => selectSurface(Number(r.dataset.code)));
}

let gLayers = {};
function buildMap(){
  svg.innerHTML = '';
  el('image', { href: D.surface_png, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none', style: 'image-rendering:pixelated' }, svg);

  const gB = el('g', { id: 'ly-bldgs' }, svg);
  D.shapes.forEach(s => el('polygon', { points: ptsStr(s.footprint_m), fill: 'rgba(30,24,20,.45)', stroke: s.known?'#d6cbb8':'#8a8070', 'stroke-width': 0.7 }, gB));
  D.s5_lines.forEach(b => el('polyline', { points: ptsStr(b.line_m), fill: 'none', stroke: '#c2925b', 'stroke-width': 0.65, 'stroke-opacity': 0.7 }, gB));
  if (D.flume && D.flume.line_m && D.flume.line_m.length >= 2) {
    const fPts = ptsStr(D.flume.line_m);
    el('polyline', { points: fPts, fill: 'none', stroke: '#8c6239', 'stroke-width': 3.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gB);
    el('polyline', { points: fPts, fill: 'none', stroke: '#5cc8d7', 'stroke-width': 1.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gB);
    const lp = D.flume.line_m.find(p => p[0] >= 575 && p[1] >= -1515) || D.flume.line_m[D.flume.line_m.length - 1];
    const [fx, fy] = toSvg(lp[0], lp[1]);
    const flb = el('text', { x: fx - 2, y: fy - 5, 'text-anchor': 'end', fill: '#a5f3fc', 'font-size': 3.2, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.9, 'paint-order': 'stroke', 'pointer-events': 'none' }, gB);
    flb.textContent = 'Mill channel';
  }

  const gG = el('g', { id: 'ly-gardens' }, svg);
  const defs = el('defs', {}, svg);
  const gp = el('pattern', { id: 'pat-furrow', width: 2.4, height: 2.4, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(20)' }, defs);
  el('rect', { width: 2.4, height: 2.4, fill: 'rgba(84,64,43,0.42)' }, gp);
  el('line', { x1: 0, y1: 1.2, x2: 2.4, y2: 1.2, stroke: '#76c462', 'stroke-width': 0.55, 'stroke-opacity': 0.72 }, gp);

  D.new_ways.forEach(nw => el('polyline', { points: ptsStr(nw.line_m), fill: 'none', stroke: '#c2b08d', 'stroke-width': 1.2, 'stroke-dasharray': '2,1.5' }, gG));
  D.gardens.forEach(gd => {
    const poly = el('polygon', { points: ptsStr(gd.line_m), fill: 'url(#pat-furrow)', stroke: '#76c462', 'stroke-width': 1.15, style: 'cursor:pointer' }, gG);
    el('title', {}, poly).textContent = `${gd.name} (${gd.area_m2} m²) — ${gd.grows}`;
    poly.onclick = () => showGarden(gd.id);
    if (gd.gate_m){
      const [gx,gy] = toSvg(gd.gate_m[0], gd.gate_m[1]);
      el('rect', { x: gx-1.2, y: gy-1.2, width: 2.4, height: 2.4, fill: '#e8c468', stroke: '#0b1116', 'stroke-width': 0.45 }, gG);
    }
    if (gd.line_m.length){
      const cx = gd.line_m.reduce((s,p)=>s+p[0],0)/gd.line_m.length;
      const cy = gd.line_m.reduce((s,p)=>s+p[1],0)/gd.line_m.length;
      const [sx,sy] = toSvg(cx, cy);
      const t = el('text', { x: sx, y: sy, 'text-anchor': 'middle', fill: '#d2f7c5', 'font-size': 3.2, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.9, 'paint-order': 'stroke', 'pointer-events': 'none' }, gG);
      t.textContent = `${gd.name} (${gd.area_m2} m²)`;
    }
  });
  D.clamps.forEach(cl => {
    const [x,y] = toSvg(cl.at_m[0], cl.at_m[1]);
    el('rect', { x: x-cl.size_m[0]/2, y: y-cl.size_m[1]/2, width: cl.size_m[0], height: cl.size_m[1], rx: 0.6, fill: '#7c5333', stroke: '#e8c468', 'stroke-width': 0.65 }, gG);
  });

  const gF = el('g', { id: 'ly-felled' }, svg);
  D.felled.forEach(t => {
    const [x,y] = toSvg(t[0], t[1]);
    el('circle', { cx: x, cy: y, r: 0.9, fill: '#8f6f4a', stroke: '#3d2f20', 'stroke-width': 0.35 }, gF);
  });

  const gT = el('g', { id: 'ly-trees', 'pointer-events': 'none' }, svg);
  D.trees.forEach(t => {
    const [x,y] = toSvg(t[0], t[1]);
    const isMaple = t[3] === 1, isGame = t[4] === 1;
    const r = isMaple ? Number((D.crown_m && D.crown_m.maple) || 2.2) : Number((D.crown_m && D.crown_m.pine) || 2.6);
    el('circle', {
      cx: x, cy: y, r,
      fill: isMaple ? '#c49635' : (isGame ? '#2c4d2e' : '#244028'),
      'fill-opacity': isMaple ? 0.58 : 0.42,
      stroke: isMaple ? '#8a641b' : '#182b1a',
      'stroke-width': 0.35
    }, gT);
  });

  const gTh = el('g', { id: 'ly-things' }, svg);
  D.things.forEach(th => {
    const [x,y] = toSvg(th.at_m[0], th.at_m[1]);
    let node;
    if (th.id === 'chop') {
      node = el('circle', { cx: x, cy: y, r: 1.1, fill: '#a08058', stroke: '#2b1e12', 'stroke-width': 0.4, style: 'cursor:pointer' }, gTh);
    } else if (th.id.includes('ash') || th.id === 'sand') {
      node = el('rect', { x: x-1.3, y: y-1.3, width: 2.6, height: 2.6, fill: th.id==='sand'?'#eb7260':'#9aa5b1', stroke: '#0b1116', 'stroke-width': 0.45, style: 'cursor:pointer' }, gTh);
    } else if (th.id.includes('bench') || th.id === 'rail' || th.id === 'sawhorse' || th.id === 'lute') {
      node = el('rect', { x: x-1.9, y: y-0.9, width: 3.8, height: 1.8, rx: 0.4, fill: '#c49635', stroke: '#0b1116', 'stroke-width': 0.4, style: 'cursor:pointer' }, gTh);
    } else {
      node = el('polygon', { points: `${x},${y-1.7} ${x+1.7},${y} ${x},${y+1.7} ${x-1.7},${y}`, fill: '#e8c468', stroke: '#0b1116', 'stroke-width': 0.45, style: 'cursor:pointer' }, gTh);
    }
    el('title', {}, node).textContent = `${th.name} — ${th.why}`;
    node.onclick = () => showThing(th);
  });

  gLayers = { gardens: gG, things: gTh, trees: gT, felled: gF, bldgs: gB };
  syncLayers();
  document.getElementById('hudStatus').innerHTML = `<b>0.5 m painted ground</b> &middot; Toggle trees off to inspect every garden bed &amp; yard surface`;
}

function syncLayers(){
  for (const [id, on] of Object.entries(layerState)){
    if (gLayers[id]) gLayers[id].style.display = on ? '' : 'none';
  }
}

function selectSurface(code){
  const s = D.surfaces.find(x => x.code === code); if (!s) return;
  document.querySelectorAll('.srow').forEach(r => r.classList.toggle('sel', Number(r.dataset.code) === code));
  document.getElementById('detailBox').innerHTML = `<div style="display:flex;align-items:center;gap:7px;margin-bottom:4px"><span style="width:16px;height:16px;border-radius:3px;background:${s.colour};border:1px solid #fff3"></span><div style="font-size:12px;font-weight:800;color:#fff">${h(s.name)}</div></div><div class="meta-box"><b>Area:</b> ${fmt0(s.area_m2)} m² &middot; <b>Colour:</b> ${s.colour}<br/><b>Why it covers this ground:</b> ${h(s.why)}</div>`;
}
function showGarden(gid){
  const gd = D.gardens.find(x => x.id === gid); if (!gd) return;
  document.getElementById('detailBox').innerHTML = `<div style="font-size:12px;font-weight:800;color:#a8e69a">${h(gd.name)} (${gd.id})</div><div class="meta-box"><b>Area:</b> ${gd.area_m2} m² &middot; <b>Fence:</b> ${gd.fence_m} m<br/><b>Grows:</b> ${h(gd.grows)}<br/><b>Why here:</b> ${h(gd.why)}</div>`;
}
function showThing(th){
  document.getElementById('detailBox').innerHTML = `<div style="font-size:12px;font-weight:800;color:var(--gold)">${h(th.name)}</div><div class="meta-box"><b>Beside:</b> ${h(th.beside || 'yard')}<br/><b>Why:</b> ${h(th.why)}</div>`;
}

function renderTabs(){
  const totA = D.surfaces.reduce((s,x)=>s+Number(x.area_m2||0),0) || 1;
  document.getElementById('btab-surfaces').innerHTML = `<table><thead><tr><th>Swatch</th><th>Surface</th><th class="num-r">Area m²</th><th class="num-r">Share</th><th>Why it is here</th></tr></thead><tbody>${D.surfaces.map(s=>`<tr style="cursor:pointer" onclick="selectSurface(${s.code})"><td><span style="display:inline-block;width:16px;height:11px;border-radius:2px;background:${s.colour};border:1px solid #fff3"></span></td><td><b>${h(s.name)}</b></td><td class="num-r">${fmt0(s.area_m2)}</td><td class="num-r">${(s.area_m2/totA*100).toFixed(1)}%</td><td style="font-size:8.5px;color:#cbd8e5">${h(s.why)}</td></tr>`).join('')}</tbody></table>`;
  const oldG = Object.entries(D.old_gardens || {}).map(([k,v]) => `<b>${h(k)}:</b> ${v.june_h} h June / ${v.early_may_h} h early May`).join(' · ');
  document.getElementById('btab-gardens').innerHTML = `<div class="cgrid">${D.gardens.map(gd=>`<div class="gcard" onclick="showGarden('${gd.id}')"><h4><span>${h(gd.name)}</span><span>${gd.area_m2} m²</span></h4><div><b>Grows:</b> ${h(gd.grows)}</div><div style="font-size:8.5px;color:#b8cbde;margin-top:2px">${h(gd.why)} · Fence ${gd.fence_m} m${gd.sun?.june_h!==undefined?` · ${gd.sun.june_h} h June sun`:''}</div></div>`).join('')}</div><div class="meta-box" style="margin-top:8px"><b>Existing S5 gardens:</b> ${oldG || '—'} &middot; <b>Root clamps (${D.clamps.length}):</b> ${D.clamps.map(c=>`${h(c.garden)} (${c.size_m.join('×')} m, ${c.from_gate_m} m from gate)`).join(' · ')}</div>`;
  document.getElementById('btab-things').innerHTML = `<table><thead><tr><th>Object</th><th>Beside</th><th>Why it is there</th></tr></thead><tbody>${D.things.map(th=>`<tr><td><b>${h(th.name)}</b></td><td>${h(th.beside||'—')}</td><td style="font-size:8.5px;color:#cbd8e5">${h(th.why)}</td></tr>`).join('')}</tbody></table>`;
  const t = D.totals;
  document.getElementById('btab-trees').innerHTML = `<div class="meta-box"><b>Trees on ground:</b> ${t.trees_game+t.trees_ours} total (${t.trees_game} from game kept local · ${t.trees_ours} ours). <b>Felled logs / stumps:</b> ${t.felled}. <b>Left out for sun:</b> ${t.left_out_for_sun}.</div>`;
  document.getElementById('btab-open').innerHTML = D.problems.length ? `<div class="alert-box"><b>Open ground problems:</b><ul style="padding-left:15px;margin-top:4px">${D.problems.map(p=>`<li>${h(p)}</li>`).join('')}</ul></div>` : `<div class="ok-box">Zero ground problems reported.</div>`;
}

function switchBTab(t){
  document.querySelectorAll('.btab').forEach(b=>b.classList.toggle('active',b.dataset.btab===t));
  ['surfaces','gardens','things','trees','open'].forEach(k=>document.getElementById('btab-'+k).classList.toggle('hidden',k!==t));
}

let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button===0 && !e.target.closest('circle[style],polygon[style]')) drag={sx:e.clientX,sy:e.clientY,vx:view.x,vy:view.y}; });
window.addEventListener('pointermove', e => {
  const rect = svg.getBoundingClientRect();
  if (rect.width && e.clientX>=rect.left && e.clientX<=rect.right && e.clientY>=rect.top && e.clientY<=rect.bottom){
    document.getElementById('hoverCoords').textContent = `E ${(W.west+view.x+((e.clientX-rect.left)/rect.width)*view.w).toFixed(1)} m · N ${(W.north-(view.y+((e.clientY-rect.top)/rect.height)*view.h)).toFixed(1)} m`;
  }
  if (!drag) return;
  view.x=drag.vx-((e.clientX-drag.sx)/rect.width)*view.w; view.y=drag.vy-((e.clientY-drag.sy)/rect.height)*view.h; applyView();
});
window.addEventListener('pointerup', ()=>drag=null);
mapWrap.addEventListener('wheel', e => {
  e.preventDefault(); const rect=svg.getBoundingClientRect();
  const mx=view.x+((e.clientX-rect.left)/rect.width)*view.w, my=view.y+((e.clientY-rect.top)/rect.height)*view.h;
  const nw=Math.min(MAP_W*1.4,Math.max(35,view.w*(e.deltaY>0?1.18:1/1.18))), sc=nw/view.w;
  view.w=nw; view.h*=sc; view.x=mx-(mx-view.x)*sc; view.y=my-(my-view.y)*sc; applyView();
}, {passive:false});

document.querySelectorAll('.btab').forEach(b=>b.onclick=()=>switchBTab(b.dataset.btab));
document.querySelectorAll('.vpbtn').forEach(b=>b.onclick=()=>setPreset(b.dataset.vp));
document.getElementById('btnZoomIn').onclick=()=>{const cx=view.x+view.w/2,cy=view.y+view.h/2;view.w*=0.72;view.h*=0.72;view.x=cx-view.w/2;view.y=cy-view.h/2;applyView();};
document.getElementById('btnZoomOut').onclick=()=>{const cx=view.x+view.w/2,cy=view.y+view.h/2;view.w=Math.min(MAP_W*1.4,view.w*1.38);view.h=Math.min(MAP_H*1.4,view.h*1.38);view.x=cx-view.w/2;view.y=cy-view.h/2;applyView();};
document.getElementById('btnReset').onclick=()=>setPreset('village');
document.getElementById('btnExpand').onclick=()=>{const d=document.getElementById('bottomDeck');const e=d.classList.toggle('expanded');document.getElementById('btnExpand').innerHTML=e?'&#x2923; Collapse':'&#x2922; Expand';setTimeout(applyView,50);};
window.addEventListener('resize', applyView);

renderSidebar();
buildMap();
renderTabs();
selectSurface(16);
setPreset('village');
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
