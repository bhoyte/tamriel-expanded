"""Build Riverwood Atlas Sheet S9 (Goods and stores) using the shared atlas layout.

Reads dynamically at build time from:
  - cities/riverwood/atlas/goods.yaml
  - cities/riverwood/atlas/draft/S3.yaml, S4.yaml, S5.yaml
  - pipeline/cities/riverwood/atlas/data/land.json, rasters (via common.py)

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S9.html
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
    load_base_atlas_data,
    sheet_nav_html,
    sheet_status,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S9.html"


def _centroid(pts: list[list[float]]) -> list[float]:
    return [
        round(sum(float(p[0]) for p in pts) / len(pts), 2),
        round(sum(float(p[1]) for p in pts) / len(pts), 2),
    ]


def _build_places_map(s4_yaml: dict, s5_yaml: dict) -> dict[str, dict]:
    places: dict[str, dict] = {}
    for b in s4_yaml.get("buildings", []):
        fp = b.get("footprint_m") or []
        pos = b.get("at_m") or (_centroid(fp) if fp else None)
        if pos:
            places[b["id"]] = {
                "id": b["id"],
                "label": b.get("label") or b["id"],
                "kind": b.get("kind", "building"),
                "known": bool(b.get("known")),
                "at_m": [round(float(pos[0]), 2), round(float(pos[1]), 2)],
            }
    for b in s5_yaml.get("boundaries", []):
        ln = b.get("line_m") or b.get("polygon_m") or []
        pos = _centroid(ln) if ln else None
        if pos:
            places[b["id"]] = {
                "id": b["id"],
                "label": b.get("label") or b["id"],
                "kind": b.get("kind", "boundary"),
                "known": False,
                "at_m": [round(float(pos[0]), 2), round(float(pos[1]), 2)],
            }
    return places


def build() -> None:
    base = load_base_atlas_data()
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5_yaml = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))
    goods = yaml.safe_load((ATLAS_DIR / "goods.yaml").read_text(encoding="utf-8"))
    places = _build_places_map(s4_yaml, s5_yaml)
    ground_path = DATA_DIR / "ground.json"
    if ground_path.exists():
        gj = json.loads(ground_path.read_text(encoding="utf-8"))
        for gd in gj.get("gardens", []):
            pts = gd.get("line_m") or []
            if pts:
                places[gd["id"]] = {
                    "id": gd["id"],
                    "label": gd.get("name") or gd["id"],
                    "kind": "garden",
                    "known": False,
                    "at_m": _centroid(pts),
                }

    missing = set()
    for it in goods["items"]:
        if it["place"] not in places:
            missing.add(it["place"])
    for tl in goods["tools"]:
        if tl["place"] not in places:
            missing.add(tl["place"])
        if isinstance(tl.get("distributed"), dict):
            for dp in tl["distributed"]:
                if dp not in places:
                    missing.add(dp)
    if missing:
        raise ValueError(f"Unresolved place IDs: {sorted(missing)}")

    items_out = [{
        "id": it["id"], "name": it["name"], "place": it["place"], "unit": it["unit"],
        "container": it.get("container", ""), "capacity": it.get("capacity", 0),
        "received": it.get("received", it.get("owned", 0)), "issued": it.get("issued", 0),
        "stock": it["stock"], "full_pct": it["full_pct"], "end_month": it.get("end_month"),
        "sign": it.get("sign", ""), "basis": it.get("basis", "trial"),
        "commodity": it.get("commodity"), "gate_cost_d": it.get("gate_cost_d"),
    } for it in goods["items"]]

    tools_out = [{
        "id": tl["id"], "name": tl["name"], "place": tl["place"], "distributed": tl.get("distributed"),
        "owned": tl["owned"], "container": tl.get("container", ""), "mends_each_year": tl.get("mends_each_year", 0),
        "days": tl.get("days", 0), "charged_to": tl.get("charged_to", "works"),
        "sign": tl.get("sign", ""), "basis": tl.get("basis", "trial"),
    } for tl in goods["tools"]]

    ground_totals = {}
    if ground_path.exists():
        ground_totals = json.loads(ground_path.read_text(encoding="utf-8")).get("totals", {})
    uk_data = goods["upkeep"]
    works_used = int(uk_data.get("works_used", 0))
    works_allowed = int(uk_data.get("works_allowed", 270 if "270" in str(uk_data.get("verdict", "")) else 250))
    stress_gap = int(uk_data.get("stress_gap_days", 0))
    g_new = int(ground_totals.get("new_garden_m2", 0))
    g_need = int(ground_totals.get("needed_m2", 0))
    payload = {
        "sheet": {
            "id": "S9", "title": goods["title"], "status": sheet_status("S9"), "case": goods["case"],
            "question": "What does Riverwood keep, use, buy, mend and store each month — and does its upkeep fit the wood and labour left?",
        },
        "snapshot_months": goods["snapshot_months"],
        "month_order": goods["month_order"],
        "read_me": goods.get("read_me", []),
        "window": base["window"],
        "rasters": {"hillshade": base["rasters"]["hillshade"]},
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": [c for c in base["contours_compact"] if c["z"] % 10 == 0 or c["major"]],
        "keep_clear": [{"id": k["id"], "path_m": k["path_m"]} for k in s3_yaml["keep_clear"]],
        "shapes": [{"id": b["id"], "kind": b["kind"], "known": bool(b.get("known")), "footprint_m": b["footprint_m"]} for b in s4_yaml["buildings"]],
        "s5_lines": [{"id": b["id"], "kind": b["kind"], "line_m": b["line_m"]} for b in s5_yaml.get("boundaries", [])],
        "places": places,
        "items": items_out,
        "tools": tools_out,
        "calendar": goods["calendar"],
        "trade": goods["trade"],
        "garden": goods["garden"],
        "smith": goods["smith"],
        "wood": goods["wood"],
        "upkeep": {**uk_data, "works_allowed": works_allowed},
        "ground_totals": ground_totals,
        "open_points": goods["open_points"],
        "limits": [
            "Only rows tagged IMPORT count toward the 43.6 t import bill — meal, brew and fuel transfers never double-count.",
            "Hired pack train returns home empty; zero lumber sale is credited to revenue.",
            f"Upkeep fits inside {works_allowed} works days ({works_used} d used, 1 spare day outside it in Aug), but misses by {stress_gap} d at half roof output.",
            f"S14 places {g_new:,} m² of new garden beds against {g_need:,} m² needed (soil assumed equal to the mill's garden beds).",
            "Hens eat sweepings and scraps (at most 38 kg grain/yr, RW-REC-052). Thatch reed is cut at Lake Ilinalta in winter (7–8 d, RW-REC-053; our idea, no game reed).",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S9"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S9"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S9 — Goods and Stores</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.b-chip{display:inline-block;padding:1.5px 5px;border-radius:3px;font-size:7.8px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.b-pack{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.b-trial{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.b-conditional{background:#3a2815;color:#ffd089;border:1px solid #b57b2a}
.b-unfunded{background:#361c2e;color:#f7a7d5;border:1px solid #a84d82}
.c-tag{display:inline-block;padding:1px 4px;border-radius:3px;font-size:7.2px;font-weight:800;background:#1f3328;color:#7ee8ad;border:1px solid #397a58;margin-left:3px}
.fill-bar{display:flex;align-items:center;gap:4px;font-size:8.2px;font-variant-numeric:tabular-nums}
.fill-track{flex:1;min-width:40px;height:7px;background:#15202a;border:1px solid #293c4d;border-radius:3px;overflow:hidden}
.fill-val{height:100%;border-radius:2px}
.spark{width:100%;height:34px;display:block;margin-top:3px;background:#0c141c;border:1px solid #1e2e3d;border-radius:4px}
.item-card{background:#0f1720;border:1px solid #243547;border-left:3px solid var(--cyan);border-radius:5px;padding:6px 8px;margin-bottom:5px;font-size:9.1px;line-height:1.34}
.item-card.conditional{border-left-color:var(--amber)}
.item-card.unfunded{border-left-color:#e06da8}
.item-card.pack{border-left-color:var(--green)}
.item-card h5{font-size:9.8px;color:#fff;display:flex;justify-content:space-between;gap:5px;flex-wrap:wrap;margin-bottom:2px}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.1px;line-height:1.36}
.big-bar{height:16px;background:#131e28;border:1px solid #283c4e;border-radius:4px;overflow:hidden;display:flex;margin:4px 0}
.big-seg{height:100%;display:flex;align-items:center;justify-content:center;font-size:8px;font-weight:800;color:#0b1117;white-space:nowrap;overflow:hidden}
.num-r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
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
  .ilist{max-height:190px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S9</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Goods and Stores <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="monthSeg"></div>
    <div class="seg" id="modeSeg">
      <button data-m="stock" class="active">Stock (45)</button>
      <button data-m="tools">Tools (65)</button>
    </div>
    <button class="vpbtn" data-vp="village">Village</button>
    <button class="vpbtn" data-vp="stores">Core Stores</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div class="card">
      <div class="sect-title">Annual Ledger</div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div class="meta-box" id="stressAlert" style="border-left:3px solid var(--coral)"></div>
    <div class="lim-box">
      <div class="sect-title" style="color:var(--amber);margin-bottom:2px">Honesty Rules</div>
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
          <button class="btab active" data-btab="stock">1 &middot; Stock Ledger (45)</button>
          <button class="btab" data-btab="upkeep">2 &middot; Upkeep &amp; Stress Test</button>
          <button class="btab" data-btab="tools">3 &middot; Tools (65) &amp; Forge</button>
          <button class="btab" data-btab="economy">4 &middot; Wood, Garden &amp; Trade</button>
          <button class="btab" data-btab="calendar">5 &middot; Pack Calendar &amp; Open</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-stock"></div>
        <div id="btab-upkeep" class="hidden"></div>
        <div id="btab-tools" class="hidden"></div>
        <div id="btab-economy" class="hidden"></div>
        <div id="btab-calendar" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">Stores &amp; Yards <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="pack">Pack</button>
        <button class="fbtn" data-f="trial">Trial</button>
        <button class="fbtn" data-f="conditional">Cond.</button>
        <button class="fbtn" data-f="unfunded">Unfunded</button>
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
let curMonth = 0, curMode = 'stock', curBasis = 'all', selPlace = 'ST-cellar';

const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (n,d=1) => Number(n??0).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const fmt0 = n => Math.round(Number(n??0)).toLocaleString('en-US');
const toSvg = (wx, wy) => [wx - W.west, W.north - wy];
const ptsStr = pts => pts.map(p => { const [x,y] = toSvg(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' ');
const pctCol = p => p >= 70 ? '#56c48a' : p >= 30 ? '#5cc8d7' : p > 0 ? '#e29a4b' : '#58697a';
const basisChip = b => `<span class="b-chip b-${h(b)}">${h(b)}</span>`;

const MAP_W = W.east - W.west, MAP_H = W.north - W.south;
let view = { x: 0, y: 0, w: 300, h: 220 };
const PRESETS = { village: [620, 845, -1600, -1385], stores: [655, 815, -1555, -1425] };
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
  const nice = [5,10,20,25,50,100,200].find(m => m*pxPerM >= 55) || 200;
  document.getElementById('scaleBar').style.width = `${Math.round(nice*pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
}

function renderSidebar(){
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const comm = D.items.filter(i => i.commodity);
  const uk = D.upkeep, g = D.garden, gt = D.ground_totals || {};
  const worksCap = uk.works_allowed || 270;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v" style="color:var(--green)">${fmt(D.trade.import_kg/1000,1)} t</div><div class="k">${comm.length} imports · ${fmt0(D.trade.bill_d)}d bill</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${uk.works_used}/${worksCap} d</div><div class="k">Upkeep · ${worksCap-uk.works_used} d spare</div></div>
    <div class="kpi"><div class="v" style="color:var(--amber)">+${fmt(uk.additional_wood_m3,2)}</div><div class="k">Upkeep m³ (${fmt(uk.headroom_after_m3,1)} left)</div></div>
    <div class="kpi"><div class="v" style="color:var(--coral)">-${uk.stress_gap_days} d</div><div class="k">Half-speed roofs</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">${fmt0(gt.new_garden_m2 || 0)} m²</div><div class="k">S14 beds / ${fmt0(gt.needed_m2 || 0)} needed</div></div>
    <div class="kpi"><div class="v">${D.tools.length}</div><div class="k">Tool sets (${fmt(D.tools.reduce((s,t)=>s+Number(t.days||0),0),0)} d/yr)</div></div>`;
  document.getElementById('stressAlert').innerHTML = `<b>Garden &amp; upkeep check:</b> S14 places ${fmt0(gt.new_garden_m2 || 0)} m² of new beds against ${fmt0(gt.needed_m2 || 0)} m² needed (soil unknown). Upkeep takes ${uk.works_used}/${worksCap} works days and misses by <b>${uk.stress_gap_days} d</b> at half roof output.`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
  const mSeg = document.getElementById('monthSeg');
  mSeg.innerHTML = D.snapshot_months.map((m,i) => `<button data-mi="${i}" class="${i===curMonth?'active':''}">${h(m.slice(0,3))}</button>`).join('');
  mSeg.querySelectorAll('button').forEach(b => b.onclick = () => { curMonth = Number(b.dataset.mi); mSeg.querySelectorAll('button').forEach(x=>x.classList.toggle('active',x===b)); renderBins(); renderDetail(); renderStockTab(); });
}

let gBins, gSel;
function buildStaticMap(){
  svg.innerHTML = '';
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, svg);
  const gW = el('g', {}, svg);
  D.water_bodies.forEach(wb => wb.rings.forEach(r => el('polygon', { points: ptsStr(r), fill: '#1c445c', 'fill-opacity': 0.78, stroke: '#5cc8d7', 'stroke-width': 0.6 }, gW)));
  const gC = el('g', {}, svg);
  D.contours.forEach(c => c.lines.forEach(ln => el('polyline', { points: ptsStr(ln), fill: 'none', stroke: c.major?'rgba(220,232,242,.34)':'rgba(180,200,218,.14)', 'stroke-width': c.major?0.7:0.35 }, gC)));
  D.keep_clear.forEach(k => el('polyline', { points: ptsStr(k.path_m), fill: 'none', stroke: '#cbd5e1', 'stroke-width': 1.8, 'stroke-opacity': 0.24 }, gC));
  D.s5_lines.forEach(b => {
    const isPad = b.id === 'FN-cow-paddock';
    el('polyline', { points: ptsStr(b.line_m), fill: isPad?'rgba(226,154,75,.14)':'none', stroke: isPad?'#e29a4b':'#a18254', 'stroke-width': isPad?1.5:0.75, 'stroke-opacity': isPad?0.9:0.6 }, gC);
  });
  const gB = el('g', {}, svg);
  D.shapes.forEach(s => el('polygon', { points: ptsStr(s.footprint_m), fill: s.known?'#2d4052':'#1b2733', 'fill-opacity': 0.86, stroke: '#6c87a1', 'stroke-width': 0.6 }, gB));
  gBins = el('g', { id: 'ly-bins' }, svg);
  gSel = el('g', { id: 'ly-sel' }, svg);
  renderBins();
}

function getPlaceData(pid){
  const items = D.items.filter(i => i.place === pid && (curBasis === 'all' || i.basis === curBasis));
  const tools = [];
  D.tools.forEach(tl => {
    if (curBasis !== 'all' && tl.basis !== curBasis) return;
    if (tl.distributed && typeof tl.distributed === 'object'){
      if (pid in tl.distributed) tools.push({ ...tl, local_count: tl.distributed[pid], is_dist: true });
    } else if (tl.place === pid){ tools.push({ ...tl, local_count: tl.owned, is_dist: false }); }
  });
  return { items, tools };
}

function renderBins(){
  gBins.innerHTML = ''; gSel.innerHTML = '';
  const mName = D.snapshot_months[curMonth];
  Object.keys(D.places).forEach(pid => {
    const pl = D.places[pid];
    const { items, tools } = getPlaceData(pid);
    const list = curMode === 'stock' ? items : tools;
    if (!list.length) return;
    const [cx, cy] = toSvg(pl.at_m[0], pl.at_m[1]);
    const isSel = selPlace === pid;
    const g = el('g', { style: 'cursor:pointer' }, gBins);
    g.onclick = () => selectPlace(pid);

    if (curMode === 'stock'){
      // Draw a miniature framed vertical store-bin filled to the month's level!
      const avgPct = list.reduce((s,x) => s + Number(x.full_pct[curMonth]||0), 0) / list.length;
      const risk = list.some(x => x.basis==='conditional' || x.basis==='unfunded');
      const col = pctCol(avgPct);
      const bw = 5.0, bh = Math.min(9.5, 5.4 + list.length * 0.7);
      const fillH = Math.max(0.4, (Math.min(100, Math.max(0, avgPct)) / 100) * (bh - 1.1));
      if (isSel) el('rect', { x: cx-bw/2-1.8, y: cy-bh/2-1.8, width: bw+3.6, height: bh+3.6, rx: 1.4, fill: 'none', stroke: '#e8c468', 'stroke-width': 1.1 }, gSel);
      el('rect', { x: cx-bw/2, y: cy-bh/2, width: bw, height: bh, rx: 0.8, fill: '#0b1219', stroke: risk?'#f7a7d5':'#cfdce8', 'stroke-width': risk?0.85:0.6, 'stroke-dasharray': risk?'1.8,1.1':'none' }, g);
      el('rect', { x: cx-bw/2+0.55, y: cy+bh/2-0.55-fillH, width: bw-1.1, height: fillH, rx: 0.25, fill: col }, g);
      // Horizontal crate slat lines
      el('line', { x1: cx-bw/2, y1: cy, x2: cx+bw/2, y2: cy, stroke: 'rgba(11,18,25,.45)', 'stroke-width': 0.4 }, g);
      const prio = isSel ? '1' : '2';
      const tx = el('text', { x: cx, y: cy+0.9, 'text-anchor': 'middle', fill: '#fff', 'font-size': 2.25, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.65, 'paint-order': 'stroke', 'pointer-events': 'none', 'data-fixed': '1' }, g);
      tx.textContent = `${Math.round(avgPct)}%`;
      const lbl = el('text', { x: cx, y: cy+bh/2+4.2, 'text-anchor': 'middle', fill: '#e9eff5', 'font-size': 2.1, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.65, 'paint-order': 'stroke', 'pointer-events': 'none', 'data-prio': prio }, g);
      lbl.textContent = pid.length > 13 ? pl.label.split(' ')[0] : pid;
    } else {
      const cnt = tools.reduce((s,t) => s + Number(t.local_count||0), 0);
      if (isSel) el('circle', { cx, cy, r: 7.2, fill: 'none', stroke: '#e8c468', 'stroke-width': 1.2 }, gSel);
      el('rect', { x: cx-4.2, y: cy-3.2, width: 8.4, height: 6.4, rx: 1.0, fill: '#183344', stroke: '#5cc8d7', 'stroke-width': 0.75 }, g);
      const tx = el('text', { x: cx, y: cy+1.2, 'text-anchor': 'middle', fill: '#fff', 'font-size': 3.2, 'font-weight': 800, 'pointer-events': 'none', 'data-fixed': '1' }, g);
      tx.textContent = `${cnt}`;
    }
  });
  document.getElementById('hudStatus').innerHTML = `<b>${h(mName)} snapshot</b> &middot; Framed bins fill/empty dynamically by month &middot; Dashed pink = conditional/unfunded`;
}

function renderList(){
  const active = Object.keys(D.places).filter(pid => { const d = getPlaceData(pid); return curMode==='stock'?d.items.length:d.tools.length; });
  document.getElementById('itemCount').textContent = `${active.length} places`;
  const list = document.getElementById('itemList');
  list.innerHTML = active.map(pid => {
    const d = getPlaceData(pid);
    const avg = d.items.length ? Math.round(d.items.reduce((s,x)=>s+Number(x.full_pct[curMonth]||0),0)/d.items.length) : 100;
    const badge = curMode==='stock' ? `<span class="b-chip b-trial">${avg}%</span>` : `<span class="b-chip b-pack">${d.tools.reduce((s,t)=>s+t.local_count,0)}</span>`;
    return `<div class="irow ${pid===selPlace?'sel':''}" data-id="${h(pid)}"><span>${h(pid)}</span>${badge}</div>`;
  }).join('');
  list.querySelectorAll('.irow').forEach(r => r.onclick = () => selectPlace(r.dataset.id));
}
function selectPlace(pid){ selPlace = pid; renderList(); renderBins(); renderDetail(); }

function sparkSvg(endMonth, cap, col){
  if (!endMonth?.length) return '';
  const maxV = Math.max(cap||1, ...endMonth, 0.001);
  const w=230, hh=30, pad=3;
  const pts = endMonth.map((v,i)=>`${(pad+i/11*(w-pad*2)).toFixed(1)},${(hh-pad-Math.max(0,v)/maxV*(hh-pad*2)).toFixed(1)}`).join(' ');
  const mi = [0,3,6,9][curMonth];
  const mx = pad+mi/11*(w-pad*2), my = hh-pad-Math.max(0,endMonth[mi])/maxV*(hh-pad*2);
  return `<svg class="spark" viewBox="0 0 ${w} ${hh}" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="${col}" stroke-width="1.6"/><circle cx="${mx.toFixed(1)}" cy="${my.toFixed(1)}" r="2.6" fill="#e8c468" stroke="#0b1117" stroke-width="0.7"/></svg>`;
}
function renderDetail(){
  const db = document.getElementById('detailBox');
  const pl = D.places[selPlace];
  const { items, tools } = getPlaceData(selPlace);
  const mName = D.snapshot_months[curMonth];
  let out = `<div style="font-size:12px;font-weight:800;color:#fff">${h(pl?.label||selPlace)}</div><div style="font-size:8.6px;color:var(--muted);margin-bottom:6px">${h(selPlace)} · ${h(mName)} snapshot</div>`;
  items.forEach(it => {
    const pct = it.full_pct[curMonth], col = pctCol(pct);
    out += `<div class="item-card ${h(it.basis)}"><h5><span>${h(it.name)}${it.commodity?'<span class="c-tag">IMPORT</span>':''}</span>${basisChip(it.basis)}</h5><div style="font-size:8.2px;color:#b8c9d9">${h(it.container)}</div><div class="fill-bar"><div class="fill-track"><div class="fill-val" style="width:${Math.min(100,Math.max(0,pct))}%;background:${col}"></div></div><b>${fmt(it.stock[curMonth],it.unit==='kg'?0:1)}/${fmt(it.capacity,it.unit==='kg'?0:1)}</b> (${fmt(pct,0)}%)</div>${sparkSvg(it.end_month,it.capacity,col)}<div style="font-size:8.1px;color:#d6e3ef;margin-top:2px"><b>Shows:</b> ${h(it.sign)}</div></div>`;
  });
  tools.forEach(tl => {
    out += `<div class="item-card"><h5><span>${h(tl.name)} × ${tl.local_count}</span><span class="b-chip b-trial">${h(tl.charged_to)}</span></h5><div style="font-size:8.1px;color:#b8c9d9">${h(tl.container)} · ${tl.mends_each_year} mends/yr</div></div>`;
  });
  db.innerHTML = out;
}

function renderStockTab(){
  const hdrs = D.snapshot_months.map((m,i)=>`<th class="num-r" style="${i===curMonth?'color:#fff':''}">${m.slice(0,3)} %</th>`).join('');
  const rows = D.items.filter(i => curBasis==='all' || i.basis===curBasis);
  document.getElementById('btab-stock').innerHTML = `<table><thead><tr><th>Item</th><th>Place</th><th>Basis</th><th>Container</th><th class="num-r">Cap.</th>${hdrs}<th>Visible mark</th></tr></thead><tbody>${rows.map(it=>`<tr style="cursor:pointer" onclick="selectPlace('${it.place.replace(/'/g,"\\'")}')"><td><b>${h(it.name)}</b>${it.commodity?'<span class="c-tag">IMPORT</span>':''}</td><td>${h(it.place)}</td><td>${basisChip(it.basis)}</td><td style="font-size:8.2px">${h(it.container)}</td><td class="num-r">${fmt(it.capacity,it.unit==='kg'?0:1)} ${h(it.unit)}</td>${it.full_pct.map((p,i)=>`<td class="num-r" style="min-width:58px;${i===curMonth?'background:#182634':''}"><div class="fill-bar"><div class="fill-track"><div class="fill-val" style="width:${Math.min(100,Math.max(0,p))}%;background:${pctCol(p)}"></div></div>${Math.round(p)}%</div></td>`).join('')}<td style="font-size:8.2px;color:#c8d6e4">${h(it.sign)}</td></tr>`).join('')}</tbody></table>`;
}
function renderOtherTabs(){
  const uk = D.upkeep, sm = D.smith, g = D.garden, tr = D.trade, w = D.wood, c = D.calendar;
  const totJ = uk.jobs.reduce((s,j)=>s+j.person_days,0), totF = uk.additional_forest_days.reduce((a,b)=>a+b,0), totL = uk.unassigned_works_days.reduce((a,b)=>a+b,0);
  const worksCap = uk.works_allowed || 270;
  document.getElementById('btab-upkeep').innerHTML = `<div class="two-col" style="margin-bottom:8px"><div class="meta-box"><b>${worksCap} works days:</b><div class="big-bar"><div class="big-seg" style="width:${(totJ/worksCap*100).toFixed(1)}%;background:#56c48a">${totJ}d jobs</div><div class="big-seg" style="width:${(totF/worksCap*100).toFixed(1)}%;background:#e29a4b">${totF}d</div><div class="big-seg" style="width:${(Math.max(0,totL)/worksCap*100).toFixed(1)}%;background:#3a5875;color:#eef">${totL}d left</div></div>${h(uk.verdict)}</div><div class="meta-box"><b>Wood headroom (+${fmt(uk.additional_wood_m3,2)} m³):</b><div class="big-bar"><div class="big-seg" style="width:${(uk.additional_wood_m3/uk.headroom_before_m3*100).toFixed(1)}%;background:#e29a4b">${fmt(uk.additional_wood_m3,1)}</div><div class="big-seg" style="width:${(uk.headroom_after_m3/uk.headroom_before_m3*100).toFixed(1)}%;background:#5cc8d7">${fmt(uk.headroom_after_m3,2)} m³ left</div></div>Half-speed roofs need <b>${uk.stress_days} d</b> (miss by <b>${uk.stress_gap_days} d</b>).</div></div><table><thead><tr><th>Job</th><th class="num-r">Annual</th><th class="num-r">Days</th><th class="num-r">Add. m³</th><th>Rule</th></tr></thead><tbody>${uk.jobs.map(j=>`<tr><td><b>${h(j.name)}</b></td><td class="num-r">${fmt(j.annual,1)} ${h(j.unit)}</td><td class="num-r">${j.person_days}</td><td class="num-r">${fmt(j.additional_m3,2)}</td><td style="font-size:8.2px">${h(j.rule)}</td></tr>`).join('')}</tbody></table>`;
  const ironParts = Object.entries(sm.iron_trial_kg), iSum = ironParts.reduce((s,[,v])=>s+v,0), iCols=['#eb7260','#e29a4b','#5cc8d7','#56c48a','#8e9aad'];
  document.getElementById('btab-tools').innerHTML = `<div class="two-col" style="margin-bottom:8px"><div class="meta-box"><b>Smith (${sm.days} d):</b> ${sm.paid_repairs}d paid · ${sm.local_tool_days}d tools · ${sm.other_local_days}d other local.</div><div class="meta-box"><b>Iron (${sm.iron_kg} kg trial):</b><div class="big-bar">${ironParts.map(([k,v],i)=>`<div class="big-seg" style="width:${(v/iSum*100).toFixed(1)}%;background:${iCols[i%5]}">${v}</div>`).join('')}</div></div></div><table><thead><tr><th>Tool</th><th>Where</th><th class="num-r">Owned</th><th class="num-r">Mends/yr</th><th class="num-r">Days</th><th>Charged</th></tr></thead><tbody>${D.tools.map(t=>`<tr><td><b>${h(t.name)}</b></td><td style="font-size:8.2px">${h(t.distributed&&typeof t.distributed==='object'?Object.entries(t.distributed).map(([k,v])=>`${k} (${v})`).join(', '):t.place)}</td><td class="num-r">${t.owned}</td><td class="num-r">${t.mends_each_year}</td><td class="num-r">${fmt(t.days,2)}</td><td>${h(t.charged_to)}</td></tr>`).join('')}</tbody></table>`;
  const fenced = g.fenced_gross_m2.reduce((a,b)=>a+b,0);
  const gt = D.ground_totals || {};
  document.getElementById('btab-economy').innerHTML = `<div class="two-col"><div class="meta-box"><b>Gardens (S14 resolved):</b><div class="big-bar"><div class="big-seg" style="width:${Math.min(100,((gt.new_garden_m2||fenced)/(gt.needed_m2||g.required_gross_m2)*100)).toFixed(1)}%;background:#56c48a">${fmt0(gt.new_garden_m2||fenced)} m² new beds</div></div>S5 fenced ${fmt0(fenced)} m²; S14 now places <b>${fmt0(gt.new_garden_m2||0)} m²</b> across 5 beds vs <b>${fmt0(gt.needed_m2||0)} m²</b> needed (soil quality still unknown).</div><div class="meta-box"><b>Trade balance (${fmt0(tr.balance_d)}d):</b> Bill -${fmt0(tr.bill_d)}d vs Inn +${fmt0(tr.receipts_d.inn)}d, stable +${fmt0(tr.receipts_d.stable)}d, forge +${fmt0(tr.receipts_d.repair)}d, outside +${fmt0(tr.outside_d)}d. Board sales: ${tr.board_sales_m3} m³.</div></div><div class="meta-box"><b>Wood (m³ solid):</b> Cap ${fmt(w.cap_m3,1)} · Base ${fmt(w.base_m3,1)} · Firewood ${fmt(w.fire_solid_m3,1)} (${fmt(w.fire_stacked_m3,1)} stacked) · Sawlogs ${fmt(w.sawlog_m3,1)} (${w.sawn_boards} boards) · Charcoal ${fmt(w.charcoal_wood_m3,1)}.</div>`;
  document.getElementById('btab-calendar').innerHTML = `<div class="meta-box" style="border-left:3px solid var(--amber)"><b>Open limits:</b> ${D.open_points.map(h).join(' · ')}</div><table><thead><tr><th>Month</th><th class="num-r">Days</th><th class="num-r">Guests</th><th class="num-r">Pack loads</th><th class="num-r">Avail d</th><th class="num-r">Local d</th><th class="num-r">Away d</th><th class="num-r">Spare d</th></tr></thead><tbody>${D.month_order.map((m,i)=>`<tr><td><b>${m}</b></td><td class="num-r">${c.month_days[i]}</td><td class="num-r">${c.guests[i]}</td><td class="num-r">${c.loads[i]}</td><td class="num-r">${c.available[i]}</td><td class="num-r">${c.local[i]}</td><td class="num-r">${c.outside[i]}</td><td class="num-r" style="${c.spare[i]?'color:#56c48a;font-weight:800':''}">${c.spare[i]}</td></tr>`).join('')}</tbody></table>`;
}

function switchBTab(t){
  document.querySelectorAll('.btab').forEach(b=>b.classList.toggle('active',b.dataset.btab===t));
  ['stock','upkeep','tools','economy','calendar'].forEach(k=>document.getElementById('btab-'+k).classList.toggle('hidden',k!==t));
}

let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => { if (e.button===0) drag={sx:e.clientX,sy:e.clientY,vx:view.x,vy:view.y}; });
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
  const nw=Math.min(MAP_W*1.4,Math.max(45,view.w*(e.deltaY>0?1.18:1/1.18))), sc=nw/view.w;
  view.w=nw; view.h*=sc; view.x=mx-(mx-view.x)*sc; view.y=my-(my-view.y)*sc; applyView();
}, {passive:false});

document.querySelectorAll('.btab').forEach(b=>b.onclick=()=>switchBTab(b.dataset.btab));
document.querySelectorAll('.vpbtn').forEach(b=>b.onclick=()=>setPreset(b.dataset.vp));
document.querySelectorAll('#modeSeg button').forEach(b=>b.onclick=()=>{curMode=b.dataset.m;document.querySelectorAll('#modeSeg button').forEach(x=>x.classList.toggle('active',x===b));renderBins();renderList();renderDetail();});
document.querySelectorAll('#itemFilter .fbtn').forEach(b=>b.onclick=()=>{curBasis=b.dataset.f;document.querySelectorAll('#itemFilter .fbtn').forEach(x=>x.classList.toggle('active',x===b));renderBins();renderList();renderStockTab();renderDetail();});
document.getElementById('btnZoomIn').onclick=()=>{const cx=view.x+view.w/2,cy=view.y+view.h/2;view.w*=0.72;view.h*=0.72;view.x=cx-view.w/2;view.y=cy-view.h/2;applyView();};
document.getElementById('btnZoomOut').onclick=()=>{const cx=view.x+view.w/2,cy=view.y+view.h/2;view.w=Math.min(MAP_W*1.4,view.w*1.38);view.h=Math.min(MAP_H*1.4,view.h*1.38);view.x=cx-view.w/2;view.y=cy-view.h/2;applyView();};
document.getElementById('btnReset').onclick=()=>setPreset('village');
document.getElementById('btnExpand').onclick=()=>{const d=document.getElementById('bottomDeck');const e=d.classList.toggle('expanded');document.getElementById('btnExpand').innerHTML=e?'&#x2923; Collapse':'&#x2922; Expand';setTimeout(applyView,50);};
window.addEventListener('resize', applyView);

renderSidebar();
buildStaticMap();
renderList();
renderDetail();
renderStockTab();
renderOtherTabs();
setPreset('village');
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
