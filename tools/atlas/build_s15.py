"""Build Riverwood Atlas Sheet S15 (The shots, drawn) as one offline HTML page.

Reads dynamically at build time (all pictures stay strictly local in pipeline/):
  - pipeline/cities/riverwood/atlas/data/shots.json
  - pipeline/cities/riverwood/atlas/data/shots/*.jpg
  - cities/riverwood/atlas/views.yaml
  - pipeline/cities/riverwood/atlas/data/land.json
  - cities/riverwood/atlas/draft/S4.yaml
  - cities/riverwood/atlas/draft/S5.yaml

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S15.html
"""
from __future__ import annotations

import base64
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
    sheet_status,
    sheet_status_label,
)

OUT_HTML = SHEETS_DIR / "S15.html"

# Visually verified [x_pct, y_pct] notice pin positions inside each 16:9 shot picture.
NOTICE_PINS = {
    "S01": [[38, 82], [96, 63], [50, 81]],
    "S02": [[46, 26], [38, 72], [26, 51]],
    "S03": [[34, 67], [43, 62], [15, 65]],
    "S04": [[57, 58], [86, 49], [80, 39]],
    "S05": [[44, 58], [52, 74], [60, 42]],
    "S06": [[44, 42], [74, 46]],
    "S07": [[50, 78], [74, 72], [52, 58]],
}


def _clean_prose(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"\b(Codex|Claude|Gemini)\b('s)?", "review", s, flags=re.I)
    s = re.sub(r"\b[\w-]+\.(json|jsonl|yaml|yml)\b", "village data", s, flags=re.I)
    s = re.sub(r"\bBlender\b|\bUnreal\b", "3D", s, flags=re.I)
    return s


def _jpg_b64(rel_path: str) -> str:
    p = DATA_DIR / rel_path
    if not p.exists():
        raise FileNotFoundError(f"Missing shot picture: {p}")
    return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def _format_problem(prob: str, shots_by_id: dict[str, dict]) -> str:
    m = re.match(r"^(S\d+)\s+loses its subject in the 9:16 cut", prob.strip())
    if m:
        sid = m.group(1)
        sh = shots_by_id.get(sid, {})
        up = sh.get("upright") or {}
        pct = round(float(up.get("keeps_least", 0)) * 100)
        note = sh.get("upright_note", "")
        tail = f" {note}" if note else ""
        return f"{sid} ({sh.get('name', sid)}) keeps only {pct}% of its subject in a vertical 9:16 cut.{tail}"
    return _clean_prose(re.sub(r":\s*\{[^}]*\}", "", prob))


def build() -> None:
    shots_data = json.loads((DATA_DIR / "shots.json").read_text(encoding="utf-8"))
    views_yaml = yaml.safe_load((ATLAS_DIR / "views.yaml").read_text(encoding="utf-8"))
    land = json.loads((DATA_DIR / "land.json").read_text(encoding="utf-8"))
    s4 = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5 = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))

    views_by_id = {sh["id"]: sh for sh in views_yaml.get("shots", [])}
    shots_out = []
    shots_by_id = {}

    for sh in shots_data["shots"]:
        sid = sh["id"]
        v = views_by_id.get(sid, {})
        pics_b64 = {}
        for season, rel in (sh.get("pictures") or {}).items():
            pics_b64[season] = _jpg_b64(rel)
        entry = {
            "id": sid,
            "name": sh["name"],
            "eye_m": [round(float(x), 1) for x in sh["eye_m"]],
            "look_m": [round(float(x), 1) for x in sh["look_m"]],
            "eye_high_m": float(sh["eye_high_m"]),
            "view_deg": float(sh["view_deg"]),
            "shift": float(v.get("shift", 0.0)),
            "subjects": sh.get("subjects", []),
            "teaches": _clean_prose(sh.get("teaches", "")),
            "differs": _clean_prose(sh.get("differs", "")),
            "caption": _clean_prose(sh.get("caption", "")),
            "notice": [_clean_prose(n) for n in sh.get("notice", [])],
            "pins": NOTICE_PINS.get(sid, []),
            "pictures": pics_b64,
            "phone": _jpg_b64(sh["phone"]["file"]) if sh.get("phone") else "",
            "seasons": list(pics_b64.keys()),
            "sees": sh.get("sees", {}),
            "upright": sh.get("upright", {}),
            "upright_note": _clean_prose(v.get("upright_note", "")),
            "upright_least": float(v.get("upright_least", views_yaml.get("need", {}).get("upright", 0.6))),
            "buildings_seen": int(sh.get("buildings_seen", 0)),
        }
        shots_out.append(entry)
        shots_by_id[sid] = entry

    # Map features for the compact camera locator map
    w = land["window"]
    river_rings = []
    for body in land.get("water", {}).get("bodies", []):
        for ring in body.get("rings", []):
            pts = [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in ring[::2]]
            if len(pts) >= 3:
                river_rings.append(pts)

    bldgs = []
    for b in s4.get("buildings", []):
        if b.get("kind") == "yard" or not b.get("footprint_m"):
            continue
        bldgs.append({
            "id": b["id"],
            "known": bool(b.get("known")),
            "pts": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in b["footprint_m"]],
        })

    # Special non-building subject markers for the locator map (GT-south, Stone bridge)
    specials = {}
    for g in s5.get("boundaries", []):
        if g.get("id") == "GT-south" and g.get("line_m"):
            specials["GT-south"] = {"kind": "line", "pts": g["line_m"]}
    for lm in land.get("landmarks", []):
        if lm.get("name") == "Stone bridge" and lm.get("at_m"):
            specials["Stone bridge"] = {"kind": "bridge", "at_m": lm["at_m"]}

    problems_out = [_format_problem(p, shots_by_id) for p in (shots_data.get("problems") or [])]

    payload = {
        "sheet": {
            "id": "S15",
            "title": "The shots, drawn",
            "status": sheet_status("S15"),
            "question": "What does each of the seven views show, and what does it teach that you would miss in the game?",
            "note": _clean_prose(shots_data.get("note", "")),
        },
        "window": {
            "west": float(w["west"]),
            "east": float(w["east"]),
            "north": float(w["north"]),
            "south": float(w["south"]),
        },
        "river_rings": river_rings,
        "buildings": bldgs,
        "specials": specials,
        "shots": shots_out,
        "mill": json.loads((DATA_DIR / "mill.json").read_text(encoding="utf-8")) if (DATA_DIR / "mill.json").exists() else {},
        "wheel_spec": views_yaml.get("wheel", {}),
        "bridge_spec": views_yaml.get("bridge", {}),
        "need": views_yaml.get("need", {}),
        "problems": problems_out,
        "limits": [
            "Every shot is drawn flat from sheets S4–S14 — zero 3D tools yet.",
            "Smoke follows the valley breeze (northeast on still mornings, up-valley on warm afternoons).",
            "Two low weirs drive the wheel. We fitted the wheel to the river.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S15"))
    html = html.replace("__STATUS_LABEL__", sheet_status_label("S15"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    size_mb = OUT_HTML.stat().st_size / 1_048_576
    print(f"Wrote {OUT_HTML} ({size_mb:.2f} MB) — {len(shots_out)} shots, {sum(len(s['pictures']) for s in shots_out)} pictures")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Riverwood Atlas — S15: The shots, drawn</title>
<style>
__SHARED_CSS__
.alert-box{background:#241918;border:1px solid #6b3b31;border-left:3px solid var(--coral);border-radius:6px;padding:6px 8px;font-size:9.3px;line-height:1.38;color:#f1d7d1}
.ok-box{background:#13211b;border:1px solid #2e5d48;border-left:3px solid var(--green);border-radius:6px;padding:6px 8px;font-size:9.3px;line-height:1.38;color:#d2f0e0}
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:8.9px;line-height:1.36;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 8px;font-size:9.4px;line-height:1.38;color:#d2dee9}
.shot-list{display:flex;flex-direction:column;gap:4px}
.scard{background:#131d27;border:1px solid #1f2e3d;border-radius:6px;padding:6px 8px;cursor:pointer;display:flex;flex-direction:column;gap:2px}
.scard:hover{border-color:#4b6782;background:#192633}
.scard.sel{border-color:var(--gold);background:#1c2c3b}
.scard-top{display:flex;justify-content:space-between;align-items:center;gap:6px}
.sid-badge{font-size:9px;font-weight:900;color:#14120b;background:var(--gold);border-radius:3px;padding:1px 5px;letter-spacing:.04em}
.scard-name{font-size:11px;font-weight:700;color:#fff;flex:1}
.scard-sub{font-size:8.9px;color:var(--muted);line-height:1.25}
.pill-row{display:flex;gap:3px;flex-wrap:wrap;margin-top:1px}
.mpill{font-size:7.9px;font-weight:800;padding:1px 4px;border-radius:3px;text-transform:uppercase;letter-spacing:.03em}
.mp-aut{background:#342716;color:#efc47f;border:1px solid #7d5b28}
.mp-win{background:#16293d;color:#9cd1f5;border:1px solid #35638f}
.mp-warn{background:#3a2220;color:#ffb0a3;border:1px solid #a04d42}
.mp-ok{background:#153124;color:#8be3b5;border:1px solid #3c8c67}

.stage{flex:1;overflow-y:auto;padding:10px 12px;background:#070c10;display:flex;flex-direction:column;gap:9px;min-height:0}
.stage-bar{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;background:#0d141b;border:1px solid var(--border);border-radius:7px;padding:7px 10px}
.stage-title{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
.stage-title .id{font-size:11px;font-weight:900;color:var(--gold);letter-spacing:.06em}
.stage-title h2{font-family:var(--serif);font-size:18px;color:#fff;font-weight:700}
.stage-controls{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.pic-grid{display:grid;grid-template-columns:1fr;gap:10px;align-items:start}
.pic-grid.pair{grid-template-columns:1fr 1fr}
.pic-frame{background:#0b1116;border:1px solid var(--border);border-radius:7px;overflow:hidden;display:flex;flex-direction:column}
.pic-head{display:flex;justify-content:space-between;align-items:center;padding:4px 9px;background:#0f1821;border-bottom:1px solid #1e2d3b;font-size:9.6px;color:#cbd8e5}
.pic-head b{color:var(--gold)}
.pic-box{position:relative;width:100%;aspect-ratio:16/9;background:#05080c;overflow:hidden}
.pic-box img{width:100%;height:100%;display:block;object-fit:cover}
.pic-box svg.overlay{position:absolute;inset:0;width:100%;height:100%;display:block;pointer-events:none}
.cut-badge{position:absolute;top:8px;z-index:3;font-size:12px;font-weight:800;padding:3px 8px;border-radius:5px;border:1.5px solid var(--gold);background:rgba(14,22,30,0.92);color:#e8c468;white-space:nowrap;pointer-events:none}
.cut-badge.warn{border-color:#eb7260;background:rgba(92,31,26,0.94);color:#ffc6bd}
.pic-pin{position:absolute;transform:translate(-50%,-50%);width:28px;height:28px;border-radius:50%;background:rgba(11,17,22,0.90);border:2.2px solid #e8c468;color:#e8c468;font-size:14px;font-weight:900;display:flex;align-items:center;justify-content:center;cursor:pointer;z-index:4;padding:0;line-height:1;box-shadow:0 2px 6px rgba(0,0,0,.55)}
.pic-pin.hi{background:#e8c468;color:#14120b;border-color:#0b1116;transform:translate(-50%,-50%) scale(1.14)}

.ov-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:10px}
.ov-card{background:#0d141b;border:1px solid var(--border);border-radius:7px;overflow:hidden;cursor:pointer;display:flex;flex-direction:column}
.ov-card:hover{border-color:var(--gold)}
.ov-imgs{display:grid;grid-template-columns:1fr;background:#05080c}
.ov-imgs.pair{grid-template-columns:1fr 1fr}
.ov-imgs img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}
.ov-cap{padding:7px 9px;display:flex;flex-direction:column;gap:2px}
.ov-cap .top{display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:11px;font-weight:700;color:#fff}
.ov-cap .quote{font-family:var(--serif);font-size:11px;color:#e8c468;font-style:italic}

.cap-card{background:linear-gradient(180deg,#16212c,#101922);border:1px solid #354b61;border-left:3px solid var(--gold);border-radius:7px;padding:9px 11px}
.cap-card .lbl{font-size:8.4px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--gold);margin-bottom:3px}
.cap-card .q{font-family:var(--serif);font-size:15px;line-height:1.28;color:#fff;font-style:italic}
.mini-wrap{background:#091017;border:1px solid var(--border);border-radius:6px;overflow:hidden}
svg#miniMap{width:100%;height:210px;display:block}
.mini-cap{display:flex;justify-content:space-between;padding:4px 7px;font-size:8.8px;color:var(--muted);background:#0c141c;border-top:1px solid #1d2b39}

.notice-list{display:flex;flex-direction:column;gap:4px}
.nrow{display:flex;align-items:flex-start;gap:7px;background:#131d27;border:1px solid #1f2e3d;border-radius:5px;padding:5px 7px;font-size:9.8px;line-height:1.34;color:#dde7f0;cursor:pointer}
.nrow:hover,.nrow.hi{border-color:var(--gold);background:#1c2c3b}
.nnum{width:17px;height:17px;border-radius:50%;background:#1e3142;border:1.5px solid var(--gold);color:var(--gold);font-size:9.2px;font-weight:900;display:flex;align-items:center;justify-content:center;flex-shrink:0;margin-top:1px}
.nrow.hi .nnum{background:var(--gold);color:#14120b}

.subj-row{background:#0e161d;border:1px solid #1f2e3d;border-radius:5px;padding:5px 7px;font-size:9.4px;display:flex;flex-direction:column;gap:2px}
.subj-row .sh{display:flex;justify-content:space-between;font-weight:700;color:#fff}
.subj-row .sm{color:var(--muted);font-variant-numeric:tabular-nums}
.num-r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}

.toggle-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:4px 9px;border-radius:5px;font-size:10px;font-weight:700;cursor:pointer;white-space:nowrap}
.toggle-btn.on{background:#2d2614;border-color:var(--gold);color:var(--gold)}
.toggle-btn:hover{border-color:var(--gold)}

@media (max-width: 700px){
  .workspace > .center,.workspace > main.center{display:contents!important}
  .stage{order:1!important;padding:8px!important;overflow:visible!important}
  .workspace > aside.right{order:2!important}
  .workspace > aside.left{display:contents!important}
  .workspace > aside.left > *{order:3;margin:0 10px 10px}
  .workspace > aside.left > div:first-child{order:0;margin:8px 0 0;padding:0 8px}
  .shot-list{display:flex!important;flex-direction:row!important;overflow-x:auto;gap:6px!important;padding-bottom:6px}
  .shot-list .scard{flex:none;min-height:44px;display:flex;align-items:center}
  .shot-list .scard-sub,.shot-list .pill-row{display:none}
  .bottom{order:4!important}
  .pic-pin{width:30px!important;height:30px!important;min-width:30px!important;min-height:30px!important;font-size:14px!important;padding:0!important}
  .cut-badge{font-size:13px!important;padding:3px 8px!important}
}
@media (max-width: 900px){
  body{height:auto;min-height:100vh;overflow-y:auto;overflow-x:hidden}
  header{padding:8px 10px}
  h1{font-size:15px}
  .workspace{display:flex;flex-direction:column;overflow:visible;min-height:0}
  aside,aside.right{border-right:none;border-left:none;border-bottom:1px solid var(--border);overflow:visible}
  .center{overflow:visible}
  .stage{overflow:visible;padding:8px}
  .pic-grid.pair{grid-template-columns:1fr}
  .ov-grid{grid-template-columns:1fr}
  .bottom,.bottom.tall{height:auto;min-height:220px}
  .bbody{overflow-x:auto}
  .shot-list{display:grid;grid-template-columns:1fr;gap:4px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="sbadge">S15</span>
    __SHEET_NAV__
    <div>
      <h1>The shots, drawn <span class="status-pill">__STATUS_LABEL__</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="modeSeg">
      <button data-mode="single" class="active">Single Shot</button>
      <button data-mode="overview">All 7 Overview</button>
    </div>
    <button class="toggle-btn on" id="btnUpright" title="Shade the 9:16 vertical crop">9:16 Cut: ON</button>
    <button class="toggle-btn on" id="btnPins" title="Show numbered notice markers on picture">Notice Pins: ON</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title"><span>Seven Shots</span><span style="color:var(--muted);font-weight:600">flat 2D</span></div>
      <div class="shot-list" id="shotList"></div>
    </div>
    <div class="card">
      <div class="sect-title"><span>At a Glance</span></div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div id="problemBox"></div>
    <div class="lim-box">
      <b>Limits to keep in mind</b>
      <ul id="limitsList"></ul>
    </div>
  </aside>

  <main class="center">
    <div class="stage" id="stage"></div>
    <div class="bottom" id="bottomPanel">
      <div class="btabs">
        <div class="grp">
          <button class="btab active" data-btab="shots">All 7 Shots</button>
          <button class="btab" data-btab="camera">Camera, Limits &amp; Wheel</button>
        </div>
        <button class="vpbtn" id="btnExpand">Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-shots"></div>
        <div id="btab-camera" class="hidden"></div>
      </div>
    </div>
  </main>

  <aside class="right">
    <div id="rightPanel"></div>
  </aside>
</div>

<script>
const D = __PAYLOAD__;
const SVG_NS = 'http://www.w3.org/2000/svg';
const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const el = (t, a={}, p=null) => { const n = document.createElementNS(SVG_NS, t); for (const [k,v] of Object.entries(a)) n.setAttribute(k, v); if (p) p.appendChild(n); return n; };

let state = {
  shotId: D.shots[0].id,
  mode: 'single',          // 'single' | 'overview'
  seasonView: 'pair',      // 'pair' | 'autumn' | 'winter'
  showUpright: true,
  showPins: true,
  hiPin: -1,
};

function parseHash(){
  const raw = (location.hash || '').replace(/^#/, '');
  if (!raw) return;
  const [sidPart, qPart] = raw.split('?');
  const sid = sidPart.toUpperCase();
  if (D.shots.some(s => s.id === sid)) state.shotId = sid;
  if (sid === 'OVERVIEW') state.mode = 'overview';
  if (qPart) {
    const params = new URLSearchParams(qPart);
    if (params.get('upright') === '0') state.showUpright = false;
    if (params.get('upright') === '1') state.showUpright = true;
    if (params.get('pins') === '0') state.showPins = false;
    if (params.get('pins') === '1') state.showPins = true;
  }
}

function activeShot(){
  return D.shots.find(s => s.id === state.shotId) || D.shots[0];
}

function syncHeaderButtons(){
  const bu = document.getElementById('btnUpright');
  bu.classList.toggle('on', state.showUpright);
  bu.textContent = state.showUpright ? '9:16 Cut: ON' : '9:16 Cut: OFF';
  const bp = document.getElementById('btnPins');
  bp.classList.toggle('on', state.showPins);
  bp.textContent = state.showPins ? 'Notice Pins: ON' : 'Notice Pins: OFF';
  document.querySelectorAll('#modeSeg button').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
}

function renderSidebar(){
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const list = document.getElementById('shotList');
  list.innerHTML = D.shots.map(s => {
    const warn = (s.upright?.keeps_least ?? 1) < (s.upright_least ?? D.need.upright ?? 0.6);
    const pills = s.seasons.map(se => se === 'autumn'
      ? '<span class="mpill mp-aut">Autumn</span>'
      : '<span class="mpill mp-win">Winter</span>').join('')
      + (warn ? '<span class="mpill mp-warn">9:16 tight</span>' : '');
    return `<div class="scard ${s.id===state.shotId && state.mode==='single' ? 'sel' : ''}" data-sid="${s.id}">
      <div class="scard-top"><span class="sid-badge">${s.id}</span><span class="scard-name">${h(s.name)}</span></div>
      <div class="scard-sub">${h(s.caption)}</div>
      <div class="pill-row">${pills}</div>
    </div>`;
  }).join('');
  list.querySelectorAll('.scard').forEach(c => c.onclick = () => {
    state.shotId = c.dataset.sid;
    state.mode = 'single';
    state.seasonView = 'pair';
    state.hiPin = -1;
    renderAll();
  });

  const pairs = D.shots.filter(s => s.seasons.length === 2).length;
  const ml = D.mill || {};
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${D.shots.length}</div><div class="k">Shots (${pairs} season pairs)</div></div>
    <div class="kpi"><div class="v" style="color:var(--green)">0</div><div class="k">3D tools used</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${ml.wheel?.kw } kW</div><div class="k">Wheel power (turns ${ml.wheel?.turns_days } d/yr)</div></div>
    <div class="kpi"><div class="v" style="color:${D.problems.length ? 'var(--coral)' : 'var(--green)'}">${D.problems.length}</div><div class="k">Framing warning${D.problems.length===1?'':'s'}</div></div>`;

  document.getElementById('problemBox').innerHTML = D.problems.length
    ? `<div class="alert-box"><b>Open framing check:</b><br/>${D.problems.map(h).join('<br/>')}</div>`
    : `<div class="ok-box">All seven shots pass framing and 9:16 checks.</div>`;
  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
}

function buildOverlaySvg(sh){
  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.setAttribute('viewBox', '0 0 1280 720');
  svg.setAttribute('class', 'overlay');

  if (state.showUpright && sh.upright && typeof sh.upright.left === 'number' && typeof sh.upright.wide === 'number') {
    const x1 = sh.upright.left * 1280;
    const w = sh.upright.wide * 1280;
    const x2 = x1 + w;
    el('rect', { x: 0, y: 0, width: Math.max(0, x1).toFixed(1), height: 720, fill: 'rgba(6,10,15,0.56)' }, svg);
    el('rect', { x: x2.toFixed(1), y: 0, width: Math.max(0, 1280 - x2).toFixed(1), height: 720, fill: 'rgba(6,10,15,0.56)' }, svg);
    el('line', { x1: x1.toFixed(1), y1: 0, x2: x1.toFixed(1), y2: 720, stroke: '#e8c468', 'stroke-width': 3, 'stroke-dasharray': '12,8' }, svg);
    el('line', { x1: x2.toFixed(1), y1: 0, x2: x2.toFixed(1), y2: 720, stroke: '#e8c468', 'stroke-width': 3, 'stroke-dasharray': '12,8' }, svg);
  }
  return svg;
}

function appendHtmlOverlays(box, sh){
  if (state.showUpright && sh.upright && typeof sh.upright.left === 'number' && typeof sh.upright.wide === 'number') {
    const keepPct = Math.round((sh.upright.keeps_least ?? 0) * 100);
    const warn = (sh.upright.keeps_least ?? 1) < (sh.upright_least ?? D.need.upright ?? 0.6);
    const badge = document.createElement('div');
    badge.className = 'cut-badge' + (warn ? ' warn' : '');
    const leftPct = Math.min(62, Math.max(2, sh.upright.left * 100 + 1));
    badge.style.left = leftPct.toFixed(1) + '%';
    badge.textContent = `9:16 keeps ${keepPct}%`;
    box.appendChild(badge);
  }
  if (state.showPins && sh.pins && sh.pins.length) {
    sh.notice.forEach((nText, i) => {
      const pt = sh.pins[i];
      if (!pt) return;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `pic-pin ${state.hiPin === i ? 'hi' : ''}`;
      btn.setAttribute('data-pin', i);
      btn.style.left = pt[0] + '%';
      btn.style.top = pt[1] + '%';
      btn.title = `${i + 1}. ${nText}`;
      btn.textContent = String(i + 1);
      btn.onmouseenter = () => highlightPin(i);
      btn.onmouseleave = () => highlightPin(-1);
      btn.onclick = () => highlightPin(state.hiPin === i ? -1 : i);
      box.appendChild(btn);
    });
  }
}

function highlightPin(idx){
  state.hiPin = idx;
  document.querySelectorAll('.pic-pin').forEach(p => {
    p.classList.toggle('hi', Number(p.getAttribute('data-pin')) === idx);
  });
  document.querySelectorAll('.nrow').forEach(r => r.classList.toggle('hi', Number(r.dataset.pin) === idx));
}

function renderStage(){
  const stage = document.getElementById('stage');
  if (state.mode === 'overview') {
    stage.innerHTML = `<div class="stage-bar">
      <div class="stage-title"><span class="id">ALL 7</span><h2>Sequence overview</h2></div>
      <div style="font-size:9.8px;color:var(--muted)">Click any shot to inspect framing, notice pins and camera cone</div>
    </div>
    <div class="ov-grid" id="ovGrid"></div>`;
    const grid = document.getElementById('ovGrid');
    const strip = document.createElement('div');
    strip.style.cssText = 'grid-column:1/-1;display:flex;gap:8px;overflow-x:auto;padding:2px 0 8px';
    strip.innerHTML = D.shots.filter(s => s.phone).map(s => `<figure style="margin:0;flex:1 0 118px;max-width:190px;text-align:center"><img src="${s.phone}" alt="${h(s.name)}, filmed upright" style="width:100%;border-radius:6px;display:block"/><figcaption style="font-size:10.5px;color:var(--muted);margin-top:3px">${h(s.name)}</figcaption></figure>`).join('');
    grid.appendChild(strip);
    D.shots.forEach(s => {
      const card = document.createElement('div');
      card.className = 'ov-card';
      const imgs = s.seasons.map(se => `<img src="${s.pictures[se]}" alt="${h(s.name)} — ${se}"/>`).join('');
      const warn = (s.upright?.keeps_least ?? 1) < (s.upright_least ?? D.need.upright ?? 0.6);
      card.innerHTML = `<div class="ov-imgs ${s.seasons.length === 2 ? 'pair' : ''}">${imgs}</div>
        <div class="ov-cap">
          <div class="top"><span><span class="sid-badge">${s.id}</span> ${h(s.name)}</span>
          <span class="mpill ${warn ? 'mp-warn' : 'mp-ok'}">9:16 ${Math.round((s.upright?.keeps_least??0)*100)}%</span></div>
          <div class="quote">"${h(s.caption)}"</div>
        </div>`;
      card.onclick = () => { state.shotId = s.id; state.mode = 'single'; state.seasonView = 'pair'; state.hiPin = -1; renderAll(); };
      grid.appendChild(card);
    });
    return;
  }

  const sh = activeShot();
  const hasPair = sh.seasons.length === 2;
  const shownSeasons = hasPair
    ? (state.seasonView === 'pair' ? ['autumn', 'winter'] : [state.seasonView])
    : sh.seasons;
  const keepPct = Math.round((sh.upright?.keeps_least ?? 0) * 100);
  const warn = (sh.upright?.keeps_least ?? 1) < (sh.upright_least ?? D.need.upright ?? 0.6);

  stage.innerHTML = `<div class="stage-bar">
    <div class="stage-title">
      <span class="id">${sh.id}</span>
      <h2>${h(sh.name)}</h2>
      <span class="mpill ${warn ? 'mp-warn' : 'mp-ok'}">9:16 keeps ${keepPct}%</span>
      <span class="mpill" style="background:#152230;border:1px solid #2b4258;color:#b8d0e4">${sh.buildings_seen} building${sh.buildings_seen === 1 ? "" : "s"} in view</span>
    </div>
    <div class="stage-controls">
      ${hasPair ? `<div class="seg" id="seasonSeg">
        <button data-sv="pair" class="${state.seasonView==='pair'?'active':''}">Side-by-Side</button>
        <button data-sv="autumn" class="${state.seasonView==='autumn'?'active':''}">Autumn</button>
        <button data-sv="winter" class="${state.seasonView==='winter'?'active':''}">Winter</button>
      </div>` : `<span class="mpill ${sh.seasons[0]==='winter'?'mp-win':'mp-aut'}">${h(sh.seasons[0])}</span>`}
    </div>
  </div>
  <div class="pic-grid ${shownSeasons.length===2 ? 'pair' : ''}" id="picGrid"></div>
  <div class="meta-box" style="font-size:9px;color:var(--muted)"><b>How these drawings were made:</b> ${h(D.sheet.note)}</div>`;

  const sSeg = document.getElementById('seasonSeg');
  if (sSeg) sSeg.querySelectorAll('button').forEach(b => b.onclick = () => { state.seasonView = b.dataset.sv; renderStage(); });

  const picGrid = document.getElementById('picGrid');
  shownSeasons.forEach(se => {
    const frame = document.createElement('div');
    frame.className = 'pic-frame';
    const label = se === 'autumn' ? 'Autumn afternoon' : 'Midwinter afternoon';
    frame.innerHTML = `<div class="pic-head"><span><b>${h(label)}</b> &middot; ${sh.eye_high_m} m eye height &middot; ${sh.view_deg}° view</span><span>16:9 flat render</span></div>`;
    const box = document.createElement('div');
    box.className = 'pic-box';
    const img = document.createElement('img');
    img.src = sh.pictures[se];
    img.alt = `${sh.id} ${sh.name} — ${se}`;
    box.appendChild(img);
    box.appendChild(buildOverlaySvg(sh));
    appendHtmlOverlays(box, sh);
    frame.appendChild(box);
    picGrid.appendChild(frame);
  });
}

function buildMiniMap(sh){
  const svg = document.getElementById('miniMap');
  if (!svg) return;
  svg.innerHTML = '';
  const [ex, ey] = sh.eye_m;
  const [lx, ly] = sh.look_m;
  const dx = lx - ex, dy = ly - ey;
  const dist = Math.hypot(dx, dy) || 40;
  const ang = Math.atan2(dy, dx);
  const half = (sh.view_deg * Math.PI / 180) / 2;
  const coneLen = Math.max(55, Math.min(185, dist * 1.25));
  const pL = [ex + Math.cos(ang - half) * coneLen, ey + Math.sin(ang - half) * coneLen];
  const pR = [ex + Math.cos(ang + half) * coneLen, ey + Math.sin(ang + half) * coneLen];

  // Fit bounds around eye, look, and cone with generous margin
  let xs = [ex, lx, pL[0], pR[0]];
  let ys = [ey, ly, pL[1], pR[1]];
  if (sh.id === 'S01' || sh.id === 'S07') { xs.push(625, 835); ys.push(-1635, -1385); }
  else if (sh.id === 'S06') { xs.push(710, 825); ys.push(-1355, -1265); }
  else { xs.push(Math.min(ex, lx) - 28, Math.max(ex, lx) + 28); ys.push(Math.min(ey, ly) - 28, Math.max(ey, ly) + 28); }

  const minX = Math.min(...xs) - 14, maxX = Math.max(...xs) + 14;
  const minY = Math.min(...ys) - 14, maxY = Math.max(...ys) + 14;
  const W = maxX - minX, H = maxY - minY;
  const aspect = 300 / 210;
  let vx = minX, vw = W, vh = W / aspect;
  if (vh < H) { vh = H; vw = H * aspect; }
  const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
  const left = cx - vw / 2, top = cy + vh / 2;
  const toS = (wx, wy) => [wx - left, top - wy];
  const pts = arr => arr.map(p => { const [x, y] = toS(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' ');

  svg.setAttribute('viewBox', `0 0 ${vw.toFixed(1)} ${vh.toFixed(1)}`);
  el('rect', { x: 0, y: 0, width: vw.toFixed(1), height: vh.toFixed(1), fill: '#12201b' }, svg);

  D.river_rings.forEach(ring => {
    el('polygon', { points: pts(ring), fill: '#244e63', stroke: '#4d8299', 'stroke-width': 0.8 }, svg);
  });

  const subjSet = new Set(sh.subjects || []);
  D.buildings.forEach(b => {
    const hi = subjSet.has(b.id);
    el('polygon', {
      points: pts(b.pts),
      fill: hi ? 'rgba(232,196,104,0.68)' : (b.known ? '#594b3b' : '#3d3933'),
      stroke: hi ? '#ffe28f' : (b.known ? '#b8a282' : '#70685c'),
      'stroke-width': hi ? 1.6 : 0.7
    }, svg);
  });

  if (subjSet.has('GT-south') && D.specials['GT-south']) {
    el('polyline', { points: pts(D.specials['GT-south'].pts), fill: 'none', stroke: '#ffe28f', 'stroke-width': 2.8, 'stroke-linecap': 'round' }, svg);
  }
  if (subjSet.has('Stone bridge') && D.specials['Stone bridge']) {
    const [bx, by] = toS(...D.specials['Stone bridge'].at_m);
    el('rect', { x: (bx - 22).toFixed(1), y: (by - 4).toFixed(1), width: 44, height: 8, rx: 2, fill: 'rgba(232,196,104,0.8)', stroke: '#ffe28f', 'stroke-width': 1.2 }, svg);
  }

  // FOV wedge + camera eye
  const [sx, sy] = toS(ex, ey);
  const [tx, ty] = toS(lx, ly);
  const [lpx, lpy] = toS(pL[0], pL[1]);
  const [rpx, rpy] = toS(pR[0], pR[1]);
  el('polygon', {
    points: `${sx.toFixed(1)},${sy.toFixed(1)} ${lpx.toFixed(1)},${lpy.toFixed(1)} ${rpx.toFixed(1)},${rpy.toFixed(1)}`,
    fill: 'rgba(92,200,215,0.20)',
    stroke: '#5cc8d7',
    'stroke-width': 1.1,
    'stroke-dasharray': '3,2'
  }, svg);
  el('line', { x1: sx.toFixed(1), y1: sy.toFixed(1), x2: tx.toFixed(1), y2: ty.toFixed(1), stroke: '#5cc8d7', 'stroke-width': 1.2 }, svg);
  el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: Math.max(2.6, vw * 0.017).toFixed(2), fill: '#e8c468', stroke: '#0b1116', 'stroke-width': 1.1 }, svg);
  el('circle', { cx: tx.toFixed(1), cy: ty.toFixed(1), r: Math.max(1.5, vw * 0.009).toFixed(2), fill: '#5cc8d7' }, svg);
}

function renderRight(){
  const sh = activeShot();
  const seesRows = Object.entries(sh.sees || {}).map(([name, m]) => `
    <div class="subj-row">
      <div class="sh"><span>${h(name)}</span><span>${(Number(m.of_picture_pct ?? 0)).toFixed(1)}% of frame</span></div>
      <div class="sm">Seen ${Math.round((m.seen??0)*100)}% &middot; In frame ${Math.round((m.in_frame??0)*100)}%</div>
    </div>`).join('');

  document.getElementById('rightPanel').innerHTML = `
    <div class="cap-card">
      <div class="lbl">On-screen caption</div>
      <div class="q">"${h(sh.caption)}"</div>
    </div>

    <div style="margin-top:8px">
      <div class="sect-title"><span>Where the camera stands</span><span style="color:var(--cyan);font-weight:700">${sh.view_deg}° view</span></div>
      <div class="mini-wrap">
        <svg id="miniMap" viewBox="0 0 300 210"></svg>
        <div class="mini-cap"><span>Gold: subject &middot; Cyan: view cone</span><span>${sh.eye_high_m} m high</span></div>
      </div>
    </div>

    <div class="card" style="margin-top:8px">
      <div class="sect-title"><span>What it teaches</span></div>
      <div style="font-size:10.3px;line-height:1.4;color:#e4edf5">${h(sh.teaches)}</div>
      <div class="sect-title" style="margin-top:8px"><span>How it differs from the game</span></div>
      <div style="font-size:10px;line-height:1.38;color:#c9d8e6">${h(sh.differs)}</div>
    </div>

    <div style="margin-top:8px">
      <div class="sect-title"><span>Notice on the picture</span><span style="color:var(--muted);font-weight:600">hover or click</span></div>
      <div class="notice-list">
        ${sh.notice.map((n, i) => `<div class="nrow ${state.hiPin===i?'hi':''}" data-pin="${i}"><span class="nnum">${i+1}</span><span>${h(n)}</span></div>`).join('')}
      </div>
      ${sh.upright_note ? `<div class="alert-box" style="margin-top:6px"><b>Vertical 9:16 note:</b> ${h(sh.upright_note)}</div>` : ''}
    </div>

    <div style="margin-top:8px">
      <div class="sect-title"><span>Subject check</span></div>
      <div style="display:flex;flex-direction:column;gap:4px">${seesRows}</div>
    </div>`;

  buildMiniMap(sh);
  document.querySelectorAll('.nrow').forEach(r => {
    const idx = Number(r.dataset.pin);
    r.onmouseenter = () => highlightPin(idx);
    r.onmouseleave = () => highlightPin(-1);
    r.onclick = () => highlightPin(state.hiPin === idx ? -1 : idx);
  });
}

function renderBottom(){
  const rows = D.shots.map(s => {
    const pct = Math.round((s.upright?.keeps_least ?? 0) * 100);
    const warn = (s.upright?.keeps_least ?? 1) < (s.upright_least ?? D.need.upright ?? 0.6);
    return `<tr style="cursor:pointer" data-sid="${s.id}">
      <td><b>${s.id}</b></td>
      <td>${h(s.name)}</td>
      <td>${h(s.seasons.join(' / '))}</td>
      <td>${h(s.subjects.join(', '))}</td>
      <td class="num-r">${s.buildings_seen}</td>
      <td class="num-r" style="color:${warn?'var(--coral)':'var(--green)'};font-weight:700">${pct}%</td>
      <td style="font-style:italic;color:#e8c468">"${h(s.caption)}"</td>
    </tr>`;
  }).join('');
  document.getElementById('btab-shots').innerHTML = `<table>
    <thead><tr><th>Shot</th><th>Title</th><th>Seasons</th><th>Subjects</th><th class="num-r">Bldgs</th><th class="num-r">9:16</th><th>Caption</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>`;
  document.querySelectorAll('#btab-shots tr[data-sid]').forEach(tr => tr.onclick = () => {
    state.shotId = tr.dataset.sid; state.mode = 'single'; state.seasonView = 'pair'; state.hiPin = -1; renderAll();
  });

  const ml = D.mill || {};
  const ws = D.wheel_spec || {};
  const nd = D.need || {};
  const camRows = D.shots.map(s => `<tr>
    <td><b>${s.id}</b></td>
    <td class="num-r">${s.eye_m[0]}, ${s.eye_m[1]}</td>
    <td class="num-r">${s.look_m[0]}, ${s.look_m[1]}</td>
    <td class="num-r">${s.eye_high_m} m</td>
    <td class="num-r">${s.view_deg}°</td>
    <td class="num-r">${Math.round((s.upright?.left??0)*100)}%</td>
    <td class="num-r">${Math.round((s.upright?.wide??0)*100)}%</td>
  </tr>`).join('');
  document.getElementById('btab-camera').innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px;margin-bottom:8px">
      <div class="meta-box"><b>Framing rules</b><br/>Seen: &ge;${Math.round((nd.seen??0.5)*100)}% &middot; In frame: &ge;${Math.round((nd.in_frame??0.8)*100)}% &middot; Picture share: &ge;${nd.of_picture_pct??1}% &middot; 9:16 cut: &ge;${Math.round((nd.upright??0.6)*100)}%</div>
      <div class="meta-box"><b>Wheel and weirs (S05)</b><br/>Size: ${ws.across_m ?? 6.11} m across &times; ${ws.wide_m ?? 1.48} m wide &middot; River: <b>${ml.river?.mean_m3s ?? 24} m&sup3;/s</b> (${ml.river?.speed_m_s ?? 0.4} m/s) &middot; Weirs hold it back <b>${ml.raise_m} m</b> &middot; At the wheel: <b>${ml.wheel?.speed_m_s} m/s</b> &middot; Power: <b>${ml.wheel?.kw } kW</b> (needs ${ml.wheel?.needs_kw ?? 2.24} kW) &middot; Turns <b>${ml.wheel?.turns_days } days a year</b>.</div>
      <div class="meta-box"><b>Stone bridge (S06)</b><br/>Crown deck: <b>${(D.bridge_spec||{}).crown_m ?? 6.7} m</b> above usual water &middot; Three arches: 15.5 / 18 / 15.5 m (84 m long — pan or crop main arch for 9:16).</div>
    </div>
    <table>
      <thead><tr><th>Shot</th><th class="num-r">Eye (m)</th><th class="num-r">Look (m)</th><th class="num-r">Height</th><th class="num-r">View</th><th class="num-r">9:16 Left</th><th class="num-r">9:16 Wide</th></tr></thead>
      <tbody>${camRows}</tbody>
    </table>`;
}

function renderAll(){
  syncHeaderButtons();
  renderSidebar();
  renderStage();
  renderRight();
}

document.getElementById('btnUpright').onclick = () => { state.showUpright = !state.showUpright; syncHeaderButtons(); renderStage(); };
document.getElementById('btnPins').onclick = () => { state.showPins = !state.showPins; syncHeaderButtons(); renderStage(); };
document.querySelectorAll('#modeSeg button').forEach(b => b.onclick = () => { state.mode = b.dataset.mode; renderAll(); });
document.querySelectorAll('.btab').forEach(b => b.onclick = () => {
  const t = b.dataset.btab;
  document.querySelectorAll('.btab').forEach(x => x.classList.toggle('active', x.dataset.btab === t));
  document.getElementById('btab-shots').classList.toggle('hidden', t !== 'shots');
  document.getElementById('btab-camera').classList.toggle('hidden', t !== 'camera');
});
document.getElementById('btnExpand').onclick = () => {
  const bp = document.getElementById('bottomPanel');
  const exp = bp.classList.toggle('expanded');
  document.getElementById('btnExpand').textContent = exp ? 'Collapse' : 'Expand';
};

parseHash();
renderBottom();
renderAll();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
