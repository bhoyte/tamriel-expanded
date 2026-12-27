"""Build Riverwood Atlas Sheet S10 (A day and a year) using the shared atlas layout.

Reads dynamically at build time from:
  - cities/riverwood/atlas/days.yaml
  - cities/riverwood/atlas/draft/S3.yaml, S4.yaml, S5.yaml
  - pipeline/cities/riverwood/atlas/data/land.json, rasters (via common.py)

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S10.html
"""
from __future__ import annotations

import json
import re

import yaml

from common import (  # noqa: E402
    ATLAS_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    load_base_atlas_data,
    sheet_nav_html,
    sheet_status,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S10.html"


def _centroid(pts: list[list[float]]) -> list[float]:
    return [
        round(sum(float(p[0]) for p in pts) / len(pts), 1),
        round(sum(float(p[1]) for p in pts) / len(pts), 1),
    ]


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "historical review", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "village data", s, flags=re.I)
    return s


def build() -> None:
    base = load_base_atlas_data()
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5_yaml = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))
    days = yaml.safe_load((ATLAS_DIR / "days.yaml").read_text(encoding="utf-8"))

    shapes, home_cent = [], {}
    for b in s4_yaml.get("buildings", []):
        fp = b.get("footprint_m") or []
        pos = _centroid(fp) if fp else None
        if pos:
            home_cent[b["id"]] = pos
        shapes.append({
            "id": b["id"], "label": b.get("label") or b["id"], "kind": b.get("kind", "building"),
            "known": bool(b.get("known")),
            "footprint_m": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in fp],
            "at_m": pos,
        })

    homes_out = []
    for hm in days["homes"]:
        hid = hm["id"]
        if hid not in home_cent:
            raise ValueError(f"Unresolved home ID: {hid}")
        mh = hm.get("monthly_hours", {})
        month_totals = [round(sum(float(arr[i]) for arr in mh.values()), 1) for i in range(12)]
        homes_out.append({
            "id": hid, "at_m": home_cent[hid], "people": hm["people"], "known": bool(hm.get("known")),
            "names": hm.get("names") or [], "ages": hm.get("ages") or [],
            "shape": _clean_prose(hm.get("shape")), "equivalents": hm.get("equivalents"),
            "firewood": hm.get("firewood"), "month_totals": month_totals,
            "january": {"hours": [{"hour": int(x["hour"]), "trace": _clean_prose(x.get("trace")), "work_min": x.get("work_min") or {}} for x in hm["january"]["hours"]]},
            "august": {"hours": [{"hour": int(x["hour"]), "trace": _clean_prose(x.get("trace")), "work_min": x.get("work_min") or {}} for x in hm["august"]["hours"]]},
        })

    payload = {
        "sheet": {
            "id": "S10", "title": days["title"], "status": sheet_status("S10"),
            "question": "What does each of the 12 homes do from waking to sleep — in January and August — shown through light, smoke and traces?",
        },
        "window": base["window"],
        "rasters": {"hillshade": base["rasters"]["hillshade"]},
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": [c for c in base["contours_compact"] if c["z"] % 10 == 0 or c["major"]],
        "keep_clear": [{"id": k["id"], "path_m": k["path_m"]} for k in s3_yaml["keep_clear"]],
        "shapes": shapes,
        "s5_lines": [{"id": b["id"], "kind": b["kind"], "line_m": b["line_m"]} for b in s5_yaml.get("boundaries", [])],
        "population": {**days["population"], "note": _clean_prose(days["population"].get("note"))},
        "totals": days["totals"],
        "embry": {"place": days["embry"]["place"], "home": days["embry"]["home"], "january": _clean_prose(days["embry"]["january"]), "august": _clean_prose(days["embry"]["august"])},
        "tasks": days["tasks"],
        "reading": [_clean_prose(r) for r in days["reading"]],
        "named_routines": [{"name": k, "routine": _clean_prose(v)} for k, v in days["named_routines"].items()],
        "months": [{
            "month": m["month"], "work": _clean_prose(m.get("work")), "trace": _clean_prose(m.get("trace")),
            "capacity_days": m["capacity_days"], "local_days": m["local_days"], "away_days": m["away_days"],
            "free_days": m["free_days"], "saw_shifts": m["saw_shifts"], "pack_turns": m["pack_turns"], "guests": m["guests"],
        } for m in days["months"]],
        "homes": homes_out,
        "limits": [
            "Never multiply a sample day by 31 — each sample sits inside its month's real ledger.",
            "Saw shifts run March–May only (40 shifts total, zero in January & August).",
            "No invented names for the 30 added residents — only ages and family shape.",
            "Embry sleeps in the Sleeping Giant Inn's pallet loft (Orgnar gets a box bed in the kitchen; neither has a game bed — see S12's 54 beds).",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S10"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S10"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S10 — A Day and a Year</title>
<style>
__SHARED_CSS__
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.clock-ctl{display:flex;align-items:center;gap:6px;background:#0a0f14;border:1px solid var(--border);border-radius:6px;padding:3px 7px}
.clock-time{font-size:12px;font-weight:800;color:var(--gold);font-variant-numeric:tabular-nums;min-width:42px;text-align:center}
.clock-slider{width:110px;accent-color:var(--gold);cursor:pointer}
.h-chip{display:inline-block;padding:1.5px 5px;border-radius:3px;font-size:7.6px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.h-known{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.h-added{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.h-unass{background:#361c2e;color:#f7a7d5;border:1px solid #a84d82}
.h-saw{background:#3a2815;color:#ffd089;border:1px solid #b57b2a}
.cgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px}
.hcard{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--cyan);border-radius:6px;padding:7px 9px;font-size:9.2px;line-height:1.36;cursor:pointer}
.hcard.known{border-left-color:var(--green)}
.hcard.embry{border-left-color:#e06da8;background:#191421}
.hcard h4{font-size:10.1px;color:#fff;display:flex;justify-content:space-between;gap:5px;flex-wrap:wrap;margin-bottom:2px}
.hr-row{display:flex;gap:5px;padding:2.5px 4px;border-radius:3px;font-size:8.6px;line-height:1.3;border-bottom:1px solid #1a2735;cursor:pointer}
.hr-row.now{background:#223142;border:1px solid var(--gold)}
.hr-h{min-width:22px;font-weight:800;color:var(--gold);font-variant-numeric:tabular-nums}
.hr-m{min-width:34px;color:#8be3b5;font-variant-numeric:tabular-nums;text-align:right}
.matrix-wrap{overflow-x:auto}
.matrix-wrap th,.matrix-wrap td{font-size:7.6px;padding:3px 3.5px}
.cell-act{background:#1c3b32;color:#b8f2d4}
.cell-busy{background:#3b3019;color:#ffe29a}
.cell-hi{outline:2px solid var(--gold)}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.1px;line-height:1.36}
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
  .clock-ctl{width:100%;justify-content:space-between}
  .clock-slider{flex:1;width:auto}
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
  .ilist{max-height:190px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S10</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; A Day and a Year <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="seasonSeg">
      <button data-s="january" class="active">Jan 17</button>
      <button data-s="august">Aug 17</button>
    </div>
    <div class="clock-ctl">
      <button class="vpbtn" id="btnPrevH" style="padding:2px 6px">&#9664;</button>
      <span class="clock-time" id="clockLbl">07:00</span>
      <input id="clockSlider" class="clock-slider" type="range" min="0" max="23" value="7"/>
      <button class="vpbtn" id="btnNextH" style="padding:2px 6px">&#9654;</button>
    </div>
    <button class="vpbtn" data-vp="village">Village</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div class="card">
      <div class="sect-title">Annual Totals</div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div class="meta-box" id="embrySide" style="border-left:3px solid #e06da8"></div>
    <div class="lim-box">
      <div class="sect-title" style="color:var(--amber);margin-bottom:2px">Clock Rules</div>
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
          <button class="btab active" data-btab="hours">1 &middot; Hourly Traces (00–23)</button>
          <button class="btab" data-btab="homes">2 &middot; 12 Homes &amp; Embry</button>
          <button class="btab" data-btab="year">3 &middot; Year Ledger (12 mo)</button>
          <button class="btab" data-btab="named">4 &middot; 14 Named Routines</button>
          <button class="btab" data-btab="rules">5 &middot; How the Clock Works</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-hours"></div>
        <div id="btab-homes" class="hidden"></div>
        <div id="btab-year" class="hidden"></div>
        <div id="btab-named" class="hidden"></div>
        <div id="btab-rules" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div class="sect-title">12 Households <span style="color:var(--muted)">click to trace</span></div>
    <div class="ilist" id="itemList"></div>
    <div class="card" id="detailBox" style="flex:1;overflow-y:auto"></div>
  </aside>
</div>

<script>
const D = __PAYLOAD__;
const W = D.window;
const SVG_NS = 'http://www.w3.org/2000/svg';
const svg = document.getElementById('mapSvg');
let curSeason = 'january', curHour = 7, selHome = 'Sleeping Giant Inn';

const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt0 = n => Math.round(Number(n??0)).toLocaleString('en-US');
const toSvg = (wx, wy) => [wx - W.west, W.north - wy];
const ptsStr = pts => pts.map(p => { const [x,y] = toSvg(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' ');
const sumMin = wm => Object.values(wm||{}).reduce((s,v)=>s+Number(v||0),0);
const workCol = m => m >= 180 ? '#ffd166' : m >= 90 ? '#e29a4b' : m > 0 ? '#56c48a' : '#253546';

const MAP_W = W.east - W.west, MAP_H = W.north - W.south;
let view = { x: 0, y: 0, w: 300, h: 220 };
function setPreset(){
  const [x0,x1,y0,y1] = [620, 845, -1595, -1385];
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
  const p = D.population, t = D.totals;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v" style="color:var(--green)">${p.total}</div><div class="k">${p.homes} homes · ${p.added} added ages</div></div>
    <div class="kpi"><div class="v" style="color:var(--gold)">${fmt0(t.available_days)} d</div><div class="k">${fmt0(t.local_days)} + ${fmt0(t.outside_days)} + ${t.spare_days} sp</div></div>
    <div class="kpi"><div class="v" style="color:var(--amber)">${t.saw_shifts}</div><div class="k">Saw shifts (Mar–May)</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${fmt0(t.guest_days)}</div><div class="k">Guest-d · ${t.pack_turns} pack turns</div></div>`;
  document.getElementById('embrySide').innerHTML = `<b>Embry (Inn loft pallet):</b> ${h(D.embry[curSeason])} Orgnar sleeps in a kitchen box bed (neither has a game bed; see S12).`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
}

let gHomes;
function buildStaticMap(){
  svg.innerHTML = '';
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, svg);
  const gW = el('g', {}, svg);
  D.water_bodies.forEach(wb => wb.rings.forEach(r => el('polygon', { points: ptsStr(r), fill: '#1c445c', 'fill-opacity': 0.78, stroke: '#5cc8d7', 'stroke-width': 0.6 }, gW)));
  const gC = el('g', {}, svg);
  D.contours.forEach(c => c.lines.forEach(ln => el('polyline', { points: ptsStr(ln), fill: 'none', stroke: c.major?'rgba(220,232,242,.34)':'rgba(180,200,218,.14)', 'stroke-width': c.major?0.7:0.35 }, gC)));
  D.keep_clear.forEach(k => el('polyline', { points: ptsStr(k.path_m), fill: 'none', stroke: '#cbd5e1', 'stroke-width': 1.8, 'stroke-opacity': 0.24 }, gC));
  D.s5_lines.forEach(b => el('polyline', { points: ptsStr(b.line_m), fill: 'none', stroke: '#b39562', 'stroke-width': 0.75, 'stroke-opacity': 0.6 }, gC));
  const homeIds = new Set(D.homes.map(x=>x.id));
  const gOther = el('g', {}, svg);
  D.shapes.filter(s=>!homeIds.has(s.id)).forEach(s => el('polygon', { points: ptsStr(s.footprint_m), fill: '#182430', 'fill-opacity': 0.78, stroke: '#4c657d', 'stroke-width': 0.5 }, gOther));
  gHomes = el('g', { id: 'ly-homes' }, svg);
  renderHomes();
}

function drawSmokeWisps(parent, x, y, intense){
  const col = intense ? '#ffe5a3' : '#d6e3ef';
  el('path', { d: `M${x-1.2},${y-2.5} Q${x-2.8},${y-6.2} ${x-0.8},${y-9.5}`, fill: 'none', stroke: col, 'stroke-opacity': intense?0.78:0.48, 'stroke-width': 0.75, 'stroke-linecap': 'round' }, parent);
  el('path', { d: `M${x+1.4},${y-3.0} Q${x+2.9},${y-6.8} ${x+1.0},${y-10.4}`, fill: 'none', stroke: col, 'stroke-opacity': intense?0.62:0.35, 'stroke-width': 0.6, 'stroke-linecap': 'round' }, parent);
}
function drawCupIcon(parent, x, y){
  const g = el('g', {}, parent);
  el('circle', { cx: x, cy: y, r: 3.4, fill: '#361c2e', stroke: '#e06da8', 'stroke-width': 0.7 }, g);
  el('rect', { x: x-1.4, y: y-1.3, width: 2.8, height: 2.6, rx: 0.4, fill: '#f7a7d5' }, g);
  el('path', { d: `M${x+1.4},${y-0.8} C${x+2.4},${y-0.8} ${x+2.4},${y+0.9} ${x+1.4},${y+0.9}`, fill: 'none', stroke: '#f7a7d5', 'stroke-width': 0.5 }, g);
}

function renderHomes(){
  gHomes.innerHTML = '';
  const shMap = Object.fromEntries(D.shapes.map(s=>[s.id,s]));
  let totMin = 0, actCnt = 0; const snippets = [];
  D.homes.forEach(hm => {
    const sh = shMap[hm.id]; if (!sh) return;
    const slot = hm[curSeason].hours[curHour];
    const m = sumMin(slot.work_min); totMin += m; if (m>0) actCnt++;
    if (snippets.length < 3 && slot.trace) snippets.push(`<b>${h(hm.id.split(' ')[0].replace("'s",''))}:</b> ${h(slot.trace)}`);
    const isSel = selHome === hm.id;
    const col = workCol(m);
    const g = el('g', { style: 'cursor:pointer' }, gHomes);
    g.onclick = () => selectHome(hm.id);
    // Warm glow halo on busy homes
    const [cx,cy] = toSvg(hm.at_m[0], hm.at_m[1]);
    if (m >= 90) el('circle', { cx, cy, r: 10.5, fill: '#e8c468', 'fill-opacity': 0.16, 'pointer-events': 'none' }, g);
    el('polygon', { points: ptsStr(sh.footprint_m), fill: col, 'fill-opacity': m>0?0.9:0.78, stroke: isSel?'#fff':(m>0?'#ffd166':'#647d96'), 'stroke-width': isSel?1.8:0.85 }, g);
    if (m > 0 || curSeason === 'january' && (curHour >= 6 && curHour <= 21)){
      drawSmokeWisps(g, cx, cy - 3.5, m >= 90);
    }
    const shortLbl = hm.id.startsWith('NH-') ? hm.id : hm.id.split(' ')[0].replace("'s",'');
    const tx = el('text', { x: cx, y: cy+1.3, 'text-anchor': 'middle', fill: m>=90?'#0b1116':'#f2f6fa', 'font-size': 2.9, 'font-weight': 800, stroke: m>=90?'none':'#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
    tx.textContent = m > 0 ? `${shortLbl} ${m}m` : shortLbl;
    if (hm.id === D.embry.place && (curHour >= 17 || curHour <= 2)){
      drawCupIcon(g, cx + 8.5, cy - 6.5);
    }
  });
  const hh = String(curHour).padStart(2,'0') + ':00';
  document.getElementById('clockLbl').textContent = hh;
  document.getElementById('embrySide').innerHTML = `<b>Embry (Inn loft pallet):</b> ${h(D.embry[curSeason])} Orgnar sleeps in a kitchen box bed (neither has a game bed; see S12).`;
  document.getElementById('hudStatus').innerHTML = `<b>${curSeason==='january'?'Jan 17':'Aug 17'} &middot; ${hh}</b> — <b>${totMin}</b> person-min across ${actCnt}/12 homes${(curHour>=17||curHour<=2)?' &middot; <span style="color:#f7a7d5">Embry cup at Inn</span>':''}<div style="font-size:8.6px;color:#b8cbde;margin-top:2px">${snippets.join(' &middot; ')}</div>`;
}

function renderList(){
  const list = document.getElementById('itemList');
  list.innerHTML = D.homes.map(hm => {
    const m = sumMin(hm[curSeason].hours[curHour].work_min);
    return `<div class="irow ${hm.id===selHome?'sel':''}" data-id="${h(hm.id)}"><span>${h(hm.id)}</span><span class="h-chip ${m>0?'h-saw':'h-added'}">${m}m</span></div>`;
  }).join('');
  list.querySelectorAll('.irow').forEach(r => r.onclick = () => selectHome(r.dataset.id));
}
function selectHome(id){ selHome = id; renderList(); renderHomes(); renderDetail(); }

function monthSpark(totals){
  const maxV = Math.max(...totals, 1), w=230, hh=32, bw=(w-24)/12;
  const bars = totals.map((v,i)=>`<rect x="${(12+i*bw+1).toFixed(1)}" y="${(hh-4-Math.max(2,v/maxV*(hh-8))).toFixed(1)}" width="${(bw-2).toFixed(1)}" height="${Math.max(2,v/maxV*(hh-8)).toFixed(1)}" fill="${(i===0||i===7)?'#ffd166':(i>=2&&i<=4?'#e29a4b':'#5cc8d7')}" rx="1"/>`).join('');
  return `<svg style="width:100%;height:34px;background:#0c141c;border:1px solid #1e2e3d;border-radius:4px;margin-top:3px" viewBox="0 0 ${w} ${hh}">${bars}</svg>`;
}
function renderDetail(){
  const hm = D.homes.find(x=>x.id===selHome); if (!hm) return;
  const who = hm.names.length ? hm.names.join(', ') : `Ages: ${hm.ages.join(', ')}`;
  const hrs = hm[curSeason].hours.map(x => {
    const m = sumMin(x.work_min);
    return `<div class="hr-row ${x.hour===curHour?'now':''}" data-h="${x.hour}"><div class="hr-h">${String(x.hour).padStart(2,'0')}</div><div style="flex:1">${h(x.trace)}</div><div class="hr-m">${m?m+'m':''}</div></div>`;
  }).join('');
  const db = document.getElementById('detailBox');
  db.innerHTML = `<div style="font-size:12px;font-weight:800;color:#fff">${h(hm.id)}</div><div style="font-size:8.6px;color:var(--muted)">${h(who)} &middot; ${h(hm.firewood)}</div><div style="font-size:8.8px;color:#b8cbde;margin:3px 0">${h(hm.shape)}</div>${monthSpark(hm.month_totals)}<div style="margin-top:5px">${hrs}</div>`;
  db.querySelectorAll('.hr-row').forEach(r => r.onclick = () => setHour(Number(r.dataset.h)));
}

function renderHoursTab(){
  const hdrs = Array.from({length:24}, (_,i)=>`<th style="${i===curHour?'color:#fff;background:#223142':''}">${String(i).padStart(2,'0')}</th>`).join('');
  const rows = D.homes.map(hm => `<tr><td style="white-space:nowrap;cursor:pointer" onclick="selectHome('${hm.id.replace(/'/g,"\\'")}')"><b>${h(hm.id)}</b></td>${hm[curSeason].hours.map(x=>{const m=sumMin(x.work_min); return `<td class="${m>=120?'cell-busy':(m>0?'cell-act':'')} ${x.hour===curHour?'cell-hi':''}" style="text-align:center;cursor:pointer" title="${h(x.trace)}" onclick="selectHome('${hm.id.replace(/'/g,"\\'")}');setHour(${x.hour})">${m||''}</td>`;}).join('')}</tr>`).join('');
  document.getElementById('btab-hours').innerHTML = `<div class="matrix-wrap"><table><thead><tr><th>Home</th>${hdrs}</tr></thead><tbody>${rows}</tbody></table></div>`;
}
function renderOtherTabs(){
  document.getElementById('btab-homes').innerHTML = `<div class="cgrid">${D.homes.map(hm=>`<div class="hcard ${hm.known?'known':''}" onclick="selectHome('${hm.id.replace(/'/g,"\\'")}')"><h4><span>${h(hm.id)}</span><span class="h-chip ${hm.known?'h-known':'h-added'}">${hm.known?'Known':'Added'} · ${hm.people}</span></h4><div style="font-size:8.4px;color:#dbe8f5">${hm.names.length?'<b>Names:</b> '+h(hm.names.join(', ')):'<b>Ages (no names):</b> '+h(hm.ages.join(', '))}</div><div style="color:#b8cbde;margin-top:2px">${h(hm.shape)}</div></div>`).join('')}<div class="hcard embry"><h4><span>Embry (Unassigned)</span><span class="h-chip h-unass">Inn loft pallet</span></h4><div>${h(D.population.note)} Sleeps on a pallet in the Inn's loft (Orgnar in a kitchen box bed) — see S12's 54 beds.</div></div></div>`;
  const maxC = Math.max(...D.months.map(m=>m.capacity_days), 1);
  const bars = D.months.map(m=>`<div style="display:flex;flex-direction:column;align-items:center;flex:1;gap:2px"><div style="font-size:7.2px;color:#ffd089">${m.saw_shifts?m.saw_shifts+' saw':''}</div><div style="height:82px;display:flex;flex-direction:column;justify-content:flex-end;width:72%;gap:1px">${m.free_days?`<div style="height:${Math.max(2,m.free_days/maxC*76).toFixed(1)}px;background:#ffd166"></div>`:''}<div style="height:${(m.away_days/maxC*76).toFixed(1)}px;background:#5cc8d7"></div><div style="height:${(m.local_days/maxC*76).toFixed(1)}px;background:#56c48a"></div></div><div style="font-size:7.8px;color:#cbd8e5">${m.month.slice(0,3)}</div></div>`).join('');
  document.getElementById('btab-year').innerHTML = `<div class="meta-box"><b>Total: ${fmt0(D.totals.local_days)} local (green) + ${fmt0(D.totals.outside_days)} away (cyan) + ${D.totals.spare_days} spare (gold) = ${fmt0(D.totals.available_days)} d</b><div style="display:flex;gap:3px;align-items:flex-end;margin-top:6px">${bars}</div></div><table><thead><tr><th>Month</th><th class="num-r">Cap d</th><th class="num-r">Local d</th><th class="num-r">Away d</th><th class="num-r">Spare</th><th class="num-r">Saw</th><th class="num-r">Pack</th><th class="num-r">Guests</th><th>Work &amp; trace</th></tr></thead><tbody>${D.months.map(m=>`<tr><td><b>${h(m.month)}</b></td><td class="num-r">${m.capacity_days}</td><td class="num-r">${m.local_days}</td><td class="num-r">${m.away_days}</td><td class="num-r" style="${m.free_days?'color:#ffd166;font-weight:800':''}">${m.free_days}</td><td class="num-r">${m.saw_shifts?`<span class="h-chip h-saw">${m.saw_shifts}</span>`:'0'}</td><td class="num-r">${m.pack_turns}</td><td class="num-r">${m.guests}</td><td style="font-size:8.2px">${h(m.work)} <i>${h(m.trace)}</i></td></tr>`).join('')}</tbody></table>`;
  document.getElementById('btab-named').innerHTML = `<div class="cgrid">${D.named_routines.map(n=>`<div class="hcard known"><h4><span>${h(n.name)}</span><span class="h-chip h-known">Game window</span></h4><div style="color:#d6e3ef">${h(n.routine)}</div></div>`).join('')}</div>`;
  document.getElementById('btab-rules').innerHTML = `<div class="meta-box"><ul style="padding-left:15px;display:flex;flex-direction:column;gap:4px">${D.reading.map(r=>`<li>${h(r)}</li>`).join('')}</ul></div>`;
}

function setHour(hr){ curHour = Math.max(0, Math.min(23, Number(hr)||0)); document.getElementById('clockSlider').value = String(curHour); renderHomes(); renderList(); renderDetail(); renderHoursTab(); }
function switchBTab(t){ document.querySelectorAll('.btab').forEach(b=>b.classList.toggle('active',b.dataset.btab===t)); ['hours','homes','year','named','rules'].forEach(k=>document.getElementById('btab-'+k).classList.toggle('hidden',k!==t)); }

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
document.querySelectorAll('.vpbtn[data-vp]').forEach(b=>b.onclick=()=>setPreset());
document.querySelectorAll('#seasonSeg button').forEach(b=>b.onclick=()=>{curSeason=b.dataset.s;document.querySelectorAll('#seasonSeg button').forEach(x=>x.classList.toggle('active',x===b));renderHomes();renderList();renderDetail();renderHoursTab();});
document.getElementById('clockSlider').oninput = e => setHour(e.target.value);
document.getElementById('btnPrevH').onclick = () => setHour((curHour+23)%24);
document.getElementById('btnNextH').onclick = () => setHour((curHour+1)%24);
document.getElementById('btnZoomIn').onclick=()=>{const cx=view.x+view.w/2,cy=view.y+view.h/2;view.w*=0.72;view.h*=0.72;view.x=cx-view.w/2;view.y=cy-view.h/2;applyView();};
document.getElementById('btnZoomOut').onclick=()=>{const cx=view.x+view.w/2,cy=view.y+view.h/2;view.w=Math.min(MAP_W*1.4,view.w*1.38);view.h=Math.min(MAP_H*1.4,view.h*1.38);view.x=cx-view.w/2;view.y=cy-view.h/2;applyView();};
document.getElementById('btnReset').onclick=()=>setPreset();
document.getElementById('btnExpand').onclick=()=>{const d=document.getElementById('bottomDeck');const e=d.classList.toggle('expanded');document.getElementById('btnExpand').innerHTML=e?'&#x2923; Collapse':'&#x2922; Expand';setTimeout(applyView,50);};
window.addEventListener('resize', applyView);

renderSidebar();
buildStaticMap();
renderList();
renderDetail();
renderHoursTab();
renderOtherTabs();
setPreset();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
