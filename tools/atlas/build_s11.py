"""Build Riverwood Atlas Sheet S11 (Belief and custom) as one offline HTML page.

Reads dynamically at build time from:
  - cities/riverwood/atlas/draft/S11.yaml
  - cities/riverwood/atlas/draft/S3.yaml, S4.yaml, S5.yaml
  - pipeline/cities/riverwood/atlas/data/land.json, rasters (via common.py)
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S11.html
"""
from __future__ import annotations

import json
import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    collect_used_claims,
    load_base_atlas_data,
    sheet_nav_html,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S11.html"


def build() -> None:
    base = load_base_atlas_data()
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5_yaml = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))
    s11_yaml = yaml.safe_load((ATLAS_DIR / "draft/S11.yaml").read_text(encoding="utf-8"))
    used_claims = collect_used_claims(s11_yaml["items"], base["claims_map"], base["old_claims"])

    payload = {
        "sheet": {
            "id": "S11",
            "title": s11_yaml["title"],
            "status": s11_yaml["status"],
            "note": s11_yaml["note"],
            "question": "What holds these 44 people together — belief, death, feasts, songs, carvings and quarrels — and where does each sit?",
        },
        "window": base["window"],
        "rasters": {"hillshade": base["rasters"]["hillshade"]},
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": [c for c in base["contours_compact"] if c["z"] % 10 == 0 or c["major"]],
        "keep_clear": [{"id": k["id"], "path_m": k["path_m"]} for k in s3_yaml["keep_clear"]],
        "shapes": [{"id": b["id"], "kind": b["kind"], "known": bool(b.get("known")), "footprint_m": b["footprint_m"]} for b in s4_yaml["buildings"]],
        "s5_lines": [{"id": b["id"], "kind": b["kind"], "line_m": b["line_m"]} for b in s5_yaml.get("boundaries", [])],
        "items": s11_yaml["items"],
        "feasts": s11_yaml["feasts"],
        "songs": s11_yaml["songs"],
        "quarrels": s11_yaml["quarrels"],
        "carvings": s11_yaml["carvings_and_marks"],
        "needs_sources": s11_yaml["needs_sources"],
        "claims": used_claims,
        "limits": [
            "Every entry is marked game, real practice, or ours — no invented museum sources.",
            "Riverwood is poor: no stone chapel, rich hall, gilded icons or jarl's judge.",
            "No characters appear on screen — culture shows only through physical marks left behind.",
            "Real-practice entries wait for primary-source ledger checks before narration states them as fact.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S11"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S11"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S11 — Belief and Custom</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.o-chip{display:inline-block;padding:1.5px 5.5px;border-radius:3px;font-size:8px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.o-game{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.o-real{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.o-ours{background:#2d243b;color:#d6b8ff;border:1px solid #7d5aa8}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px}
.ccard{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--gold);border-radius:6px;padding:7px 9px;font-size:9.8px;line-height:1.38}
.ccard h4{font-size:10.6px;color:#fff;margin-bottom:2px;display:flex;justify-content:space-between;gap:5px;flex-wrap:wrap}
.ccard .cm{font-size:8.6px;color:var(--muted);margin-bottom:4px}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.3px;line-height:1.35}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.ifilter .fbtn{padding:2.5px 5.5px;font-size:8.8px}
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
  .mapwrap{order:1;flex:none;height:54vh;touch-action:none}
  aside.right{order:2;border-left:none;overflow:visible;display:flex;flex-direction:column}
  #detailBox{order:-1;flex:none!important;overflow:visible!important}
  .bottom{order:3}
  aside.left{order:4;border-right:none;overflow:visible}
  .bottom,.bottom.tall,.bottom.expanded{height:auto}
  .btabs,.btabs .grp{flex-wrap:wrap;height:auto}
  .bbody{max-height:60vh;overflow:auto}
  .two-col{grid-template-columns:1fr}
  .ilist{max-height:200px}
  .hud-tl{max-width:calc(100% - 56px);font-size:9.4px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S11</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Belief and Custom <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <button class="vpbtn" data-vp="village">Village</button>
    <button class="vpbtn" data-vp="burial">Burial Bench</button>
    <button class="vpbtn" data-vp="shrine">Bridge Shrine</button>
    <button class="vpbtn" data-vp="green">Moot Green</button>
    <button class="vpbtn" data-vp="bend">Maple Bench</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Where Each Idea Comes From</div>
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
          <button class="btab active" data-btab="feasts">1 &middot; 3 Feasts &amp; Year</button>
          <button class="btab" data-btab="quarrels">2 &middot; Songs &amp; Quarrels</button>
          <button class="btab" data-btab="carvings">3 &middot; Carvings &amp; Marks</button>
          <button class="btab" data-btab="provenance">4 &middot; Game / Real / Ours</button>
          <button class="btab" data-btab="sources">5 &middot; Needs Verification</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-feasts"></div>
        <div id="btab-quarrels" class="hidden"></div>
        <div id="btab-carvings" class="hidden"></div>
        <div id="btab-provenance" class="hidden"></div>
        <div id="btab-sources" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">Custom &amp; Belief Places <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="game">Game</button>
        <button class="fbtn" data-f="real practice">Real practice</button>
        <button class="fbtn" data-f="ours">Ours</button>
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
function originChip(o) {
  const cls = o === 'game' ? 'o-game' : (o === 'real practice' ? 'o-real' : 'o-ours');
  return `<span class="o-chip ${cls}">${h(o)}</span>`;
}

const MAP_W = W.east - W.west, MAP_H = W.north - W.south;
let view = { x: 0, y: 0, w: 300, h: 220 };
const PRESETS = {
  village: [620, 895, -1590, -1320],
  burial: [835, 900, -1375, -1315],
  shrine: [760, 820, -1435, -1380],
  green: [700, 765, -1495, -1435],
  bend: [655, 725, -1545, -1480],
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
function focusCoords(wx, wy, spanM = 95) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

const LAYERS = [
  { id: 'pins', label: `Belief & custom places (${D.items.length})`, sw: '#e8c468', on: true },
  { id: 'shapes', label: '41 S4 shapes (context)', sw: '#64748b', on: true },
  { id: 's5', label: 'S5 gates & wattle fences', sw: '#d97706', on: true },
  { id: 'kc', label: 'Keep-clear routes', sw: '#94a3b8', on: true },
  { id: 'contours', label: '10 m contours', sw: '#6b7d8e', on: true },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));

function renderLayerControls() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const wrap = document.getElementById('layerControls');
  wrap.innerHTML = LAYERS.map(l => `<label class="lrow"><span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.sw}"></span>${h(l.label)}</span></label>`).join('');
  wrap.querySelectorAll('input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; syncLayers(); });
  const cGame = D.items.filter(i => i.origin === 'game').length;
  const cReal = D.items.filter(i => i.origin === 'real practice').length;
  const cOurs = D.items.filter(i => i.origin === 'ours').length;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v" style="color:var(--green)">${cGame}</div><div class="k">From game &amp; lore</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${cReal}</div><div class="k">Real practice (check)</div></div>
    <div class="kpi"><div class="v" style="color:#d6b8ff">${cOurs}</div><div class="k">Ours (village staging)</div></div>
    <div class="kpi"><div class="v">${D.feasts.length}</div><div class="k">Annual village feasts</div></div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
}

const ORIGIN_COL = { 'game': '#56c48a', 'real practice': '#5cc8d7', 'ours': '#c084fc' };
let gLayers = {};
function buildStaticMap() {
  svg.innerHTML = '';
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, svg);
  const gWater = el('g', { id: 'ly-water' }, svg);
  D.water_bodies.forEach(wb => wb.rings.forEach(r => el('polygon', { points: ptsStr(r), fill: '#1c445c', 'fill-opacity': 0.72, stroke: '#5cc8d7', 'stroke-width': 0.6 }, gWater)));
  const gCont = el('g', { id: 'ly-contours' }, svg);
  D.contours.forEach(c => c.lines.forEach(ln => el('polyline', { points: ptsStr(ln), fill: 'none', stroke: c.major ? 'rgba(220,232,242,.36)' : 'rgba(180,200,218,.15)', 'stroke-width': c.major ? 0.7 : 0.35 }, gCont)));
  const gKC = el('g', { id: 'ly-kc' }, svg);
  D.keep_clear.forEach(k => el('polyline', { points: ptsStr(k.path_m), fill: 'none', stroke: '#cbd5e1', 'stroke-width': 0.85, 'stroke-dasharray': '3,2.5', 'stroke-opacity': 0.45 }, gKC));
  const gS5 = el('g', { id: 'ly-s5' }, svg);
  D.s5_lines.forEach(b => el('polyline', { points: ptsStr(b.line_m), fill: 'none', stroke: b.kind === 'gate' ? '#f5c451' : '#d97706', 'stroke-width': b.kind === 'gate' ? 2.0 : 0.85, 'stroke-opacity': 0.75 }, gS5));
  const gShapes = el('g', { id: 'ly-shapes' }, svg);
  D.shapes.forEach(s => el('polygon', { points: ptsStr(s.footprint_m), fill: s.known ? '#94a3b8' : '#475569', 'fill-opacity': s.kind === 'yard' ? 0.14 : 0.3, stroke: '#64748b', 'stroke-width': 0.5 }, gShapes));

  // Highlight special ground patches (Burial bench & Moot green)
  const gPatches = el('g', {}, gShapes);
  const [bx, by] = toSvg(868.0, -1344.0);
  el('circle', { cx: bx, cy: by, r: 9.5, fill: '#c084fc', 'fill-opacity': 0.18, stroke: '#c084fc', 'stroke-width': 0.85, 'stroke-dasharray': '2,1.5' }, gPatches);
  const [gx, gy] = toSvg(729.6, -1466.1);
  el('circle', { cx: gx, cy: gy, r: 7.5, fill: '#e8c468', 'fill-opacity': 0.18, stroke: '#e8c468', 'stroke-width': 0.85, 'stroke-dasharray': '2,1.5' }, gPatches);

  gLayers = { contours: gCont, kc: gKC, s5: gS5, shapes: gShapes, pins: el('g', { id: 'ly-pins' }, svg), sel: el('g', { id: 'ly-sel' }, svg) };
  renderPins();
  syncLayers();
  document.getElementById('hudStatus').innerHTML = `<b style="color:#56c48a">Green:</b> game &amp; lore &middot; <b style="color:#5cc8d7">Cyan:</b> real practice &middot; <b style="color:#d6b8ff">Purple:</b> ours (village staging)`;
}

function drawCulturalIcon(g, it, x, y, col) {
  const grp = el('g', { style: 'cursor:pointer' }, g);
  el('title', {}, grp).textContent = `${it.name} (${it.origin})`;
  grp.onclick = () => selectItem(it.id, false, true);
  if (it.id === 'S11-burial-ground') {
    // Stacked fieldstone cairn + upright pine marker
    el('path', { d: `M${x-4.2},${y+2.2} Q${x},${y-3.4} ${x+4.2},${y+2.2} Z`, fill: '#7a828c', stroke: col, 'stroke-width': 0.8 }, grp);
    el('line', { x1: x-2.2, y1: y-2.4, x2: x-2.2, y2: y+1.2, stroke: '#d6b8ff', 'stroke-width': 0.7 }, grp);
    el('line', { x1: x+2.2, y1: y-1.8, x2: x+2.2, y2: y+1.4, stroke: '#d6b8ff', 'stroke-width': 0.7 }, grp);
  } else if (it.id === 'S11-bridge-shrine') {
    // Roofed timber post-shrine silhouette
    el('line', { x1: x, y1: y-1.2, x2: x, y2: y+3.0, stroke: col, 'stroke-width': 1.1 }, grp);
    el('polygon', { points: `${x-3.5},${y-0.8} ${x},${y-4.2} ${x+3.5},${y-0.8}`, fill: '#183344', stroke: col, 'stroke-width': 0.85 }, grp);
  } else if (it.id === 'S11-gathering-green') {
    // Stone bonfire ring + warm flame + curved bench marks
    el('circle', { cx: x, cy: y, r: 3.4, fill: '#2a221c', stroke: '#9aa5b1', 'stroke-width': 0.8, 'stroke-dasharray': '1.2,0.8' }, grp);
    el('circle', { cx: x, cy: y, r: 1.5, fill: '#f59e0b' }, grp);
  } else if (it.id === 'S11-kept-wood') {
    // Protection-forest pines + notched foot post
    el('path', { d: `M${x-2.6},${y+1.2} L${x},${y-3.6} L${x+2.6},${y+1.2} Z`, fill: '#2f5a32', stroke: '#8be3b5', 'stroke-width': 0.7 }, grp);
    el('line', { x1: x, y1: y+1.2, x2: x, y2: y+3.6, stroke: '#d6a43e', 'stroke-width': 1.2 }, grp);
  } else if (it.id === 'S11-maple-bench') {
    // Autumn vine maple crown + timber bench
    el('circle', { cx: x, cy: y-1.8, r: 2.8, fill: '#d6a43e', 'fill-opacity': 0.9, stroke: '#0b1116', 'stroke-width': 0.5 }, grp);
    el('rect', { x: x-2.8, y: y+1.2, width: 5.6, height: 1.5, fill: '#8b5e34', stroke: '#0b1116', 'stroke-width': 0.4 }, grp);
  } else if (it.id === 'S11-carved-horns-signs') {
    // Hanging painted trade sign
    el('line', { x1: x-2.6, y1: y-2.4, x2: x+2.6, y2: y-2.4, stroke: col, 'stroke-width': 0.7 }, grp);
    el('rect', { x: x-2.2, y: y-1.8, width: 4.4, height: 3.4, rx: 0.4, fill: '#6b2720', stroke: col, 'stroke-width': 0.65 }, grp);
  } else if (it.id === 'S11-inn-hearth') {
    // Warm hearth lantern glow
    el('circle', { cx: x, cy: y, r: 4.2, fill: '#e8c468', 'fill-opacity': 0.25 }, grp);
    el('rect', { x: x-1.9, y: y-2.4, width: 3.8, height: 4.8, rx: 0.6, fill: '#e8c468', stroke: '#0b1116', 'stroke-width': 0.65 }, grp);
  } else if (it.id === 'S11-north-gate-custom' || it.id === 'S11-south-gate-watch') {
    // Timber gate-post frame
    el('path', { d: `M${x-2.6},${y+2.4} L${x-2.6},${y-2.2} L${x+2.6},${y-2.2} L${x+2.6},${y+2.4}`, fill: 'none', stroke: col, 'stroke-width': 1.0 }, grp);
  } else {
    el('circle', { cx: x, cy: y, r: 2.8, fill: col, stroke: '#0b1116', 'stroke-width': 0.7 }, grp);
  }
}

function renderPins() {
  const g = gLayers.pins;
  g.innerHTML = '';
  D.items.forEach(it => {
    if (!it.at_m) return;
    const [x, y] = toSvg(it.at_m[0], it.at_m[1]);
    const col = ORIGIN_COL[it.origin] || '#e8c468';
    drawCulturalIcon(g, it, x, y, col);
    const short = it.name.split('—')[0].split('(')[0].trim().replace('Sleeping Giant Inn', 'Inn').replace("Gerdur's yard & mill porch", "Gerdur's").replace('Wayside timber shrine at the North Bridge', 'Bridge shrine').replace('Village moot & bonfire green', 'Moot green').replace('Burial bench', 'Burial').replace('Quiet vine maple bench overlooking the mill bend', 'Maple bench').replace('The kept wood', 'Kept wood').replace('Crossed gable horns & painted wooden trade signs', 'Signs & horns').replace('Shared garden-gate rule & flower borders', 'Garden rule').replace('Forge threshold', 'Forge mark').replace('North Gate boundary custom & cart tally post', 'N Gate custom').replace('South Gate pine edge & wartime muster mark', 'S Gate').replace('Open: exact lore gods, grave law & song titles', '');
    if (short) {
      const ly = it.id === 'S11-north-gate-custom' ? y - 6.0 : (it.id === 'S11-bridge-shrine' ? y + 6.4 : y - 5.2);
      const lb = el('text', { x: x, y: ly, 'text-anchor': 'middle', fill: '#f8fafc', 'font-size': 2.8, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.75, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
      lb.textContent = short;
    }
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
  const filt = D.items.filter(i => curFilter === 'all' || i.origin === curFilter);
  document.getElementById('itemCount').textContent = `${filt.length} / ${D.items.length}`;
  const list = document.getElementById('itemList');
  list.innerHTML = filt.map(i => `<div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${h(i.id)}"><span>${h(i.name)}</span>${originChip(i.origin)}</div>`).join('');
  list.querySelectorAll('.irow').forEach(r => r.onclick = () => selectItem(r.dataset.id, true, true));
}
function selectItem(id, zoom = false, scrollMob = false) {
  const it = itemById(id);
  if (!it) return;
  selItemId = id;
  renderItemList();
  const gs = gLayers.sel;
  gs.innerHTML = '';
  if (it.at_m) {
    const [sx, sy] = toSvg(it.at_m[0], it.at_m[1]);
    el('circle', { cx: sx, cy: sy, r: 6.5, fill: 'none', stroke: '#fff', 'stroke-width': 1.2, 'stroke-dasharray': '2,1.5' }, gs);
    if (zoom) focusCoords(it.at_m[0], it.at_m[1], 95);
  }
  const qBox = it.question ? `<div class="meta-box" style="border-left:3px solid var(--coral)"><b>Open question:</b> ${h(it.question)}</div>` : '';
  const clHtml = (it.sources || []).map(cid => {
    const c = D.claims[cid];
    if (!c) return '';
    return `<div class="claimbox ${c.tier === 'tier4_reconstruction' ? 't4' : ''}"><span class="cid">${h(c.id)}</span> · <span style="color:var(--muted);font-size:8.6px">${h(c.tier.replace(/_/g, ' '))}${c.verified ? ' · verified' : ''}</span><div style="margin-top:2px">${h(c.statement)}</div></div>`;
  }).join('');
  const db = document.getElementById('detailBox');
  db.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:6px">
      <div style="font-size:12.4px;font-weight:800;color:#fff;line-height:1.25">${h(it.name)}</div>${originChip(it.origin)}
    </div>
    <div style="font-size:9px;color:var(--muted);margin-top:2px">${h(it.place_note || '')}</div>
    ${qBox}
    <div style="font-size:10.3px;line-height:1.4;margin-top:6px"><b style="color:var(--gold)">What:</b> ${h(it.job)}</div>
    <div style="font-size:10.2px;line-height:1.4;margin-top:5px;color:#d6e2ec"><b style="color:var(--cyan)">Why:</b> ${h(it.why)}</div>
    <div class="meta-box" style="border-left:3px solid var(--green)"><b>Visible marks (no people on screen):</b> ${h(it.shows_no_people)}</div>
    ${clHtml ? `<div style="margin-top:7px"><div class="sect-title" style="margin-bottom:2px">Sources</div>${clHtml}</div>` : ''}`;
  if (scrollMob && window.innerWidth <= 900) db.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function renderTabs() {
  document.getElementById('btab-feasts').innerHTML = `<div class="cgrid">${D.feasts.map(f => `<div class="ccard"><h4><span>${h(f.name)}</span>${originChip(f.origin)}</h4><div class="cm">${h(f.when)} &middot; ${h(f.where)}</div><div>${h(f.story)}</div><div class="meta-box" style="margin-top:5px"><b>Left behind on screen:</b> ${h(f.marks_left)}</div></div>`).join('')}</div>`;
  document.getElementById('btab-quarrels').innerHTML = `<div class="two-col"><div><div class="sect-title" style="margin-bottom:4px">Songs &amp; Rhythm</div>${D.songs.map(s => `<div class="ccard" style="margin-bottom:6px"><h4><span>${h(s.title)}</span>${originChip(s.origin)}</h4><div class="cm">${h(s.where)}</div><div>${h(s.note)}</div></div>`).join('')}</div><div><div class="sect-title" style="margin-bottom:4px">Quarrels &amp; Who Settles Them</div>${D.quarrels.map(q => `<div class="ccard" style="margin-bottom:6px"><h4><span>${h(q.topic)}</span>${originChip(q.origin)}</h4><div class="cm"><b>Between:</b> ${h(q.between)} &middot; <b>Settled by:</b> ${h(q.settled_by)}</div><div><b>Mark left behind:</b> ${h(q.mark)}</div></div>`).join('')}</div></div>`;
  document.getElementById('btab-carvings').innerHTML = `<div class="cgrid">${D.carvings.map(c => `<div class="ccard"><h4><span>${h(c.mark)}</span>${originChip(c.origin)}</h4><div class="cm">${h(c.where)}</div><div>${h(c.meaning)}</div></div>`).join('')}</div>`;
  document.getElementById('btab-provenance').innerHTML = `<table><thead><tr><th>Place / Custom</th><th>Tag</th><th>Category</th><th>Visible Mark (No People)</th></tr></thead><tbody>${D.items.map(i => `<tr class="b-row" onclick="selectItem('${i.id}', true, true)"><td><b>${h(i.name)}</b></td><td>${originChip(i.origin)}</td><td>${h(i.category)}</td><td>${h(i.shows_no_people)}</td></tr>`).join('')}</tbody></table>`;
  document.getElementById('btab-sources').innerHTML = `<div class="ccard"><h4><span>Primary-Source Checks Requested</span><span class="o-chip o-ours">Open</span></h4><ul style="padding-left:16px;margin-top:5px;display:flex;flex-direction:column;gap:4px">${D.needs_sources.map(x => `<li>${h(x)}</li>`).join('')}</ul></div>`;
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['feasts', 'quarrels', 'carvings', 'provenance', 'sources'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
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
document.querySelectorAll('#itemFilter .fbtn').forEach(b => b.onclick = () => { curFilter = b.dataset.f; document.querySelectorAll('#itemFilter .fbtn').forEach(x => x.classList.toggle('active', x === b)); renderItemList(); });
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
renderTabs();
renderItemList();
selectItem(qp.get('item') || 'S11-bridge-shrine', false, false);
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
