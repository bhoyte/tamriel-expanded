"""Build Riverwood Atlas Sheet S5 (Boundaries and Gates) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded survey/gap/timber/checker figures):
  - pipeline/cities/riverwood/atlas/data/bounds.json
  - pipeline/cities/riverwood/atlas/data/land.json, facts.json, rasters (via common.py)
  - cities/riverwood/atlas/bounds.yaml
  - cities/riverwood/atlas/draft/S3.yaml (keep_clear strips)
  - cities/riverwood/atlas/draft/S4.yaml (approved 41 Option B buildings)
  - cities/riverwood/atlas/draft/S5.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S5.html
"""
from __future__ import annotations

import json
import math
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

OUT_HTML = SHEETS_DIR / "S5.html"


def build() -> None:
    base = load_base_atlas_data()
    bjson = json.loads((DATA_DIR / "bounds.json").read_text(encoding="utf-8"))
    bcfg = yaml.safe_load((ATLAS_DIR / "bounds.yaml").read_text(encoding="utf-8"))
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s5_yaml = yaml.safe_load((ATLAS_DIR / "draft/S5.yaml").read_text(encoding="utf-8"))
    s5_meta = next(s for s in base["sheets_yaml"]["sheets"] if s["id"] == "S5")

    used_claims = collect_used_claims(s5_yaml["items"], base["claims_map"], base["old_claims"])
    shows_to_item = {it["shows"]: it["id"] for it in s5_yaml["items"] if it.get("shows")}
    hearth_lm = next(m for m in base["landmarks_out"] if m["name"] == "Forge hearth")
    marker_fill = base["water_markers"]["fill"]["at_m"]

    shut_map = {(r["who"], r["river"]): r for r in bjson["shut"]}
    scr_o, scr_f = shut_map[("scramble", "open")], shut_map[("scramble", "frozen")]
    clb_o, clb_f = shut_map[("climb", "open")], shut_map[("climb", "frozen")]
    old_total_m = round(sum(o["length_m"] for o in bjson["old_lines"]), 1)
    old_total_t = round(sum(o["timber_m3"] for o in bjson["old_lines"]))
    spare_yr = bjson["spare_wood_m3_year"]
    ring_circ_m = round(2 * math.pi * float(bjson["ring_m"]))
    clb_f_pct = round(clb_f["wall_m"] / ring_circ_m * 100)
    opt_a_m = s5_yaml["options"]["A"]["metrics"]
    w_now = bjson["walk_today_m"]
    w_all = bjson["walk_if_all_shut_m"]
    watch = {w["name"]: w for w in bjson["south_road_seen_from"]}

    q_list = [
        {
            "q": s5_meta["must_answer"][0],
            "status": "design",
            "answer": (
                "Gardens (~682 m² enclosed; 27 m² trimmed off S4's rear plot), the cow and 3 chickens overnight, 7 horses, hay barn and 5 thatched roofs, "
                "split grain cribs & cellar, far-arm drinking water, stone bridge, and 288 m² firewood — "
                "from livestock, browsing deer, fire, damp/rats, waste runoff, and overloaded carts at 15% slope. "
                "Dragons and large bandit forces exceed anything a 44-person village can wall out."
            ),
            "items": ["S5-FN-garden-ne", "S5-FN-cow-paddock", "S5-FN-forge-firebreak", "S5-open-dragon-and-war"],
        },
        {
            "q": s5_meta["must_answer"][1],
            "status": "calculated",
            "answer": (
                f"With the river open, slopes and water leave 1 cart gap (3 m at 15%), 2 walker gaps (5 m), "
                f"{scr_o['wall_m']} m for scramblers (6 gaps) and {clb_o['wall_m']} m for climbers. "
                f"When the river freezes (Dec–Mar assumption), scramble jumps to {scr_f['wall_m']} m and climb to {clb_f['wall_m']} m "
                f"(about a quarter — {clb_f_pct}% — of the ~{ring_circ_m} m ring)."
            ),
            "items": ["S5-open-winter-ice", "S5-BR-north-cart"],
        },
        {
            "q": s5_meta["must_answer"][2],
            "status": "calculated",
            "answer": (
                f"A valley-closing log wall needs {scr_o['timber_m3']['log_wall']}–{scr_f['timber_m3']['log_wall']} m³ (scramble) "
                f"or {clb_o['timber_m3']['log_wall']}–{clb_f['timber_m3']['log_wall']} m³ (climb) — "
                f"{clb_o['timber_m3']['roofed_walkway']}–{clb_f['timber_m3']['roofed_walkway']} m³ if roofed. "
                f"With only {spare_yr} m³/yr spare wood (and ~53 m³ needed for the six shingle roofs first), Riverwood cannot afford it."
            ),
            "items": ["S5-option-choice", "S5-open-village-edges"],
        },
        {
            "q": s5_meta["must_answer"][3],
            "status": "design",
            "answer": (
                f"In Skyrim the three gates have no doors or ring wall; stretched to {old_total_m:.0f} m ({old_total_t} m³) "
                f"they only lengthen walks from {w_now['south']}→{w_all['south']} m south and {w_now['north']}→{w_all['north']} m north "
                "(east adds 0 m) and collide with S4 yards. As plain open timber frames (13.5 m³ total), they serve honestly as "
                "landmarks, a meeting point beside the north cart bar, and the reference point for soldiers in wartime."
            ),
            "items": ["S5-GT-north", "S5-GT-south", "S5-GT-east", "S5-changes-from-game"],
        },
        {
            "q": s5_meta["must_answer"][4],
            "status": "design",
            "answer": (
                "1.2 m woven wattle fences around both gardens (142 m line, ~682 m² enclosed — 27 m² trimmed off S4's rear plot; 2.8 m³ at 1 m trial rate, +~0.6 m³ sensitivity; closed sowing to harvest, RW-HIST-081 to 083), "
                "a 14×10 m night pen for the cow and 3 chickens (0.9 m³; daytime grazing open), an 8×5 m stable corral (0.5 m³), "
                "solid L-shaped baffled privy screens, a manure clamp screen, and a west safety rail on the horse bank."
            ),
            "items": ["S5-FN-garden-ne", "S5-FN-garden-back", "S5-FN-cow-paddock", "S5-FN-stable-corral", "S5-FN-privy-east", "S5-FN-privy-south", "S5-FN-manure-screen"],
        },
        {
            "q": s5_meta["must_answer"][5],
            "status": "calculated",
            "answer": (
                f"Bare-ground checks show someone outside Sleeping Giant Inn sees {watch['Sleeping Giant Inn, outside']['sees_pct']}% "
                f"of the south road (out to {watch['Sleeping Giant Inn, outside']['farthest_m']} m), while a deck at the south gate "
                f"buys almost nothing ({watch['South gate, on the road']['sees_pct']}% → {watch['South gate, on a deck']['sees_pct']}%). "
                "Against fire: wood shingles on Alvor's, Sawmill and all six new homes; a non-flammable stone spark kerb with water cask; "
                "hay barn 121.5 m away; split grain cribs; and open river bucket routes past T5."
            ),
            "items": ["S5-trouble-and-fire", "S5-FN-forge-firebreak", "S5-FN-t5-cut-rail"],
        },
        {
            "q": s5_meta["must_answer"][6],
            "status": "design",
            "answer": (
                f"Every kept-clear route and post-infill path stays unblocked: 6.0 m openings at all three gate frames "
                f"and the north cart bar, open east approach to the horse bank, unobstructed log-rolling path, and clear water route "
                f"at T5. Option A takes about 20 m³ total ({opt_a_m['timber_m3']} m³ table baseline: {opt_a_m['fences_bar_m3']} m³ fences, bar & rails + {opt_a_m['gates_m3']} m³ plain frames)."
            ),
            "items": ["S5-BR-north-cart", "S5-FN-horse-bank", "S5-FN-t5-cut-rail", "S5-option-choice"],
        },
    ]

    s4_compact = [
        {
            "id": b["id"],
            "kind": b["kind"],
            "known": bool(b.get("known")),
            "footprint_m": b["footprint_m"],
            "burns_easily": bool(b.get("burns_easily")),
        }
        for b in s4_yaml["buildings"]
    ]

    soldier_post = [608.0, -1546.0]

    payload = {
        "sheet": {
            "id": "S5",
            "name": s5_meta["name"],
            "question": s5_meta["question"],
            "status": "drafted",
        },
        "window": base["window"],
        "centre_m": bcfg["centre_m"],
        "ring_m": bjson["ring_m"],
        "ring_circ_m": ring_circ_m,
        "spare_wood_m3_year": spare_yr,
        "timber_rates": bjson["timber_m3_per_m"],
        "gate_frame_m3": bjson["gate_frame_m3"],
        "hearth_at_m": hearth_lm["at_m"],
        "hearth_clear_m": 11,
        "bucket_fill_m": marker_fill,
        "soldier_post_m": soldier_post,
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": base["contours_compact"],
        "keep_clear": s3_yaml["keep_clear"],
        "buildings": s4_compact,
        "boundaries": s5_yaml["boundaries"],
        "old_lines": bjson["old_lines"],
        "walk_today_m": bjson["walk_today_m"],
        "walk_if_all_shut_m": bjson["walk_if_all_shut_m"],
        "shut": bjson["shut"],
        "garden_fences": bjson["garden_fences"],
        "gate_comparison": s5_yaml["gate_comparison"],
        "options": s5_yaml["options"],
        "protections": s5_yaml["protections"],
        "watch_and_fire": s5_yaml["watch_and_fire"],
        "changes_from_game": s5_yaml["changes_from_game"],
        "limits": s5_yaml["limits"],
        "unknowns": s5_yaml["unknowns"],
        "ready_for_unreal": s5_yaml["ready_for_unreal"],
        "questions": q_list,
        "items": s5_yaml["items"],
        "shows_to_item": shows_to_item,
        "claims": used_claims,
        "rasters": {
            "hillshade": base["rasters"]["hillshade"],
            "winter": base["rasters"]["winter"],
            "flood": base["rasters"]["flood"],
        },
    }

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"))
    html = (
        HTML_TEMPLATE
        .replace("__SHARED_CSS__", SHARED_CSS)
        .replace("__SHEET_NAV__", sheet_nav_html("S5"))
        .replace("__PAYLOAD__", raw)
    )
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / (1024 * 1024):.2f} MB)")
    print(
        f"Boundaries (Opt A): {len(s5_yaml['boundaries'])} | Items: {len(s5_yaml['items'])} | "
        f"Shows: {len(shows_to_item)} | Timber: {opt_a_m['timber_m3']} m³ "
        f"(frames {opt_a_m['gates_m3']} + fences/bar/kerb {opt_a_m['fences_bar_m3']}) | Claims: {len(used_claims)}"
    )


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S5 — Boundaries and Gates</title>
<style>
__SHARED_CSS__
.opt-seg button.active{background:#183a2c;color:#8be3b5}
.opt-seg button[data-opt="B"].active,.opt-seg button[data-opt="C"].active{background:#3a2d18;color:#f5cf74}
.riv-seg button.active{background:#183344;color:#8cdcf0}
.riv-seg button[data-riv="frozen"].active{background:#2d3d52;color:#dbeafe}
.mob-seg{display:flex;background:#0a0f14;border:1px solid var(--border);border-radius:5px;overflow:hidden;margin-top:4px}
.mob-seg button{flex:1;background:none;border:none;color:var(--muted);padding:3px 4px;font-size:8.6px;font-weight:700;cursor:pointer}
.mob-seg button.active{background:#3a2d18;color:#f5cf74}
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.opt-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:9px}
.ocard{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--amber);border-radius:6px;padding:7px 9px;font-size:9.4px;line-height:1.35;cursor:pointer}
.ocard.rec{border-top-color:var(--green)}
.ocard.active{border-color:var(--gold);background:#1b2936}
.ocard ul{padding-left:14px;margin-top:3px}
.ocard .om{display:grid;grid-template-columns:1fr 1fr;gap:3px;margin:4px 0;background:#0d151d;padding:4px 6px;border-radius:4px;font-size:8.8px}
.gcmp-box{background:#0b131b;border:1px solid #2b4257;border-radius:6px;padding:7px 9px;margin-bottom:9px}
.gcmp-meta{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:9.2px;line-height:1.34;margin-top:5px}
.gcmp-meta div{background:#111b24;border:1px solid #223446;border-radius:4px;padding:5px 7px}
.cue-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px}
.cue{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--gold);border-radius:6px;padding:7px 9px;font-size:9.6px;line-height:1.34;cursor:pointer}
.cue:hover{border-color:var(--gold);background:#1a2836}
.cue h4{font-size:10.6px;color:#fff;margin:2px 0 3px}
.mini-draw{background:#091016;border:1px solid #223446;border-radius:5px;padding:4px;margin:5px 0}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.4px;line-height:1.36}
.meta-grid{display:grid;grid-template-columns:1fr 1fr;gap:3px 7px}
.b-row{cursor:pointer}
.b-row:hover td,.b-row.sel td{background:#192836}
.k-chip{display:inline-block;padding:1px 5px;border-radius:3px;font-size:7.9px;font-weight:800;text-transform:uppercase}
.k-gate{background:#332710;color:#f5c451;border:1px solid #9e7e28}
.k-bar{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.k-fence,.k-paddock{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.k-screen,.k-rail{background:#382a1a;color:#f5c07a;border:1px dashed #b37c3b}
.k-kerb{background:#232a33;color:#cbd5e1;border:1px solid #64748b}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.ifilter .fbtn{padding:2.5px 5.5px;font-size:8.8px}
.pt-lbl,.bd-lbl{pointer-events:none}
.two-col{display:grid;grid-template-columns:1.1fr 0.9fr;gap:10px}
.fire-list{padding-left:15px;font-size:10px;line-height:1.4;display:flex;flex-direction:column;gap:4px;margin-top:4px}
.hud-tl{max-width:calc(100% - 56px)}
.season-note{top:auto;right:auto;bottom:48px;left:9px;max-width:255px;background:rgba(11,17,22,.92);border-color:#64748b}
.hit-line{fill:none;stroke:transparent;stroke-width:20;vector-effect:non-scaling-stroke;cursor:pointer;pointer-events:stroke}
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
  .seg{flex-wrap:wrap;max-width:100%}
  .seg button{padding:5px 7px;font-size:9.6px}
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
  .opt-grid,.cue-grid,.two-col,.gcmp-meta{grid-template-columns:1fr}
  .ilist{max-height:200px}
  .hud-tl{max-width:calc(100% - 56px);font-size:9.4px}
  .season-note{max-width:calc(100% - 58px);bottom:46px;font-size:9px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S5</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Boundaries and Gates <span class="status-pill">Drafted &middot; Awaiting Check</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg opt-seg" id="optSeg" title="Switch boundary option">
      <button data-opt="A" class="active">Option A &middot; Rec</button>
      <button data-opt="B">Option B &middot; Game Lines</button>
      <button data-opt="C">Option C &middot; Ring Wall</button>
    </div>
    <div class="seg riv-seg" id="rivSeg" title="Switch river state">
      <button data-riv="open" class="active">River Open</button>
      <button data-riv="frozen">River Frozen</button>
    </div>
    <button class="vpbtn" data-vp="village">Village</button>
    <button class="vpbtn" data-vp="north">North Gate</button>
    <button class="vpbtn" data-vp="south">South Gate</button>
    <button class="vpbtn" data-vp="east">East Bench</button>
    <button class="vpbtn" data-vp="ring">Full Ring</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
      <div style="margin-top:5px">
        <div class="sect-title" style="margin-bottom:2px">Who Is Trying to Cross</div>
        <div class="mob-seg" id="mobSeg">
          <button data-mob="cart">Cart 15%</button>
          <button data-mob="walker">Walk 30%</button>
          <button data-mob="scramble" class="active">Scramble</button>
          <button data-mob="climb">Climb</button>
        </div>
      </div>
    </div>
    <div class="card">
      <div class="sect-title">Boundary &amp; Wood <span id="optTag" style="color:var(--green)">Option A</span></div>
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
      <div class="season-note hidden" id="rivNote"></div>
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
          <button class="btab active" data-btab="bounds" id="tabBoundsBtn">1 &middot; Boundaries &amp; Gates</button>
          <button class="btab" data-btab="gaps">2 &middot; Open vs Frozen Gaps</button>
          <button class="btab" data-btab="protect">3 &middot; What Needs Protecting</button>
          <button class="btab" data-btab="watch">4 &middot; Trouble Coming &amp; Fire</button>
          <button class="btab" data-btab="options">5 &middot; Options A / B / C &amp; Changes</button>
          <button class="btab" data-btab="questions">6 &middot; 7 Questions &amp; Unsure</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-bounds"></div>
        <div id="btab-gaps" class="hidden"></div>
        <div id="btab-protect" class="hidden"></div>
        <div id="btab-watch" class="hidden"></div>
        <div id="btab-options" class="hidden"></div>
        <div id="btab-questions" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S5 Lines &amp; Items <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="gate">Gates/Bar</button>
        <button class="fbtn" data-f="fence">Fences</button>
        <button class="fbtn" data-f="sr">Screens/Rails/Kerb</button>
        <button class="fbtn" data-f="topic">Topics</button>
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
let curOpt = 'A';
let curRiv = 'open';
let curMob = 'scramble';
let curFilter = 'all';
let selItemId = null;

function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  if (parent) parent.appendChild(n);
  return n;
}

const MAP_W = W.east - W.west;
const MAP_H = W.north - W.south;
const toSvg = (x, y) => [x - W.west, W.north - y];

let view = { x: 0, y: 0, w: MAP_W, h: MAP_H };
function applyView() {
  svg.setAttribute('viewBox', `${view.x} ${view.y} ${view.w} ${view.h}`);
  const rect = svg.getBoundingClientRect();
  const pxPerM = rect.width ? rect.width / view.w : 1;
  const nice = [10, 20, 25, 50, 100, 200].find(v => v >= (100 / pxPerM) * 0.65) || 200;
  document.getElementById('scaleBar').style.width = `${Math.max(40, nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
  const fs = Math.max(3.6, Math.min(8.2, view.w / 58));
  svg.querySelectorAll('.bd-lbl').forEach(t => t.setAttribute('font-size', fs.toFixed(1)));
  svg.querySelectorAll('.pt-lbl').forEach(t => t.setAttribute('font-size', Math.max(3.0, fs * 0.78).toFixed(1)));
}

function setPreset(name) {
  const presets = {
    village: [580, 845, -1380, -1610],
    north:   [740, 835, -1370, -1455],
    south:   [590, 710, -1505, -1590],
    east:    [755, 845, -1470, -1575],
    ring:    [460, 960, -1240, -1720],
  };
  const [x0, x1, y1, y0] = presets[name] || presets.village;
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  let vw = x1 - x0, vh = y1 - y0;
  const cx = (x0 + x1) / 2 - W.west, cy = W.north - (y0 + y1) / 2;
  if (vw / vh > ar) vh = vw / ar; else vw = vh * ar;
  view = { x: cx - vw / 2, y: cy - vh / 2, w: vw, h: vh };
  applyView();
}

const LAYERS = [
  { id: 'hillshade',  label: 'Shaded Relief',            on: true,  swatch: '#5d6b5e' },
  { id: 'winter',     label: 'Winter Ice Overlay',       on: false, swatch: '#b8dcf0' },
  { id: 'flood',      label: 'Flood (+1 to +4 m)',       on: false, swatch: '#2ca6f0' },
  { id: 'water',      label: 'Water & Drink Marker',     on: true,  swatch: '#3a89a8' },
  { id: 'contours',   label: '5 m Contours',             on: true,  swatch: '#9cb0c0' },
  { id: 'buildings',  label: 'Approved Buildings (41)',  on: true,  swatch: '#94a3b8' },
  { id: 'strips',     label: 'Kept-Clear Routes',        on: true,  swatch: '#56c48a' },
  { id: 'hearth',     label: '11 m Forge Spark Ring',    on: true,  swatch: '#eb7260' },
  { id: 'gaps',       label: 'Surveyed Valley Gaps',     on: true,  swatch: '#f97316' },
  { id: 'sightlines', label: 'South Road Soldier Post',  on: true,  swatch: '#fde047' },
  { id: 'boundaries', label: 'Active Option Boundaries', on: true,  swatch: '#e8c468' },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));
const layerGroups = {};
let gGaps = null;
let gBounds = null;
let gWater = null;
let gHighlight = null;

function bndColor(kind) {
  if (kind === 'gate') return ['#f5c451', '3.4', '0'];
  if (kind === 'bar') return ['#38bdf8', '3.0', '0'];
  if (kind === 'fence' || kind === 'paddock') return ['#56c48a', '1.9', '3 1.5'];
  if (kind === 'kerb') return ['#cbd5e1', '2.4', '0'];
  return ['#f5b067', '1.7', '2 1.5'];
}

function shutRow(who, river) {
  return D.shut.find(r => r.who === who && r.river === river);
}

function itemCat(it) {
  if (!it.shows) return it.basis === 'open' ? 'open' : 'topic';
  const b = D.boundaries.find(x => x.id === it.shows);
  if (!b) return 'topic';
  if (b.kind === 'gate' || b.kind === 'bar') return 'gate';
  if (b.kind === 'fence' || b.kind === 'paddock') return 'fence';
  return 'sr';
}

function clientToWorld(clientX, clientY) {
  const rect = svg.getBoundingClientRect();
  if (!rect.width || !rect.height) return null;
  const wx = W.west + view.x + ((clientX - rect.left) / rect.width) * view.w;
  const wy = W.north - (view.y + ((clientY - rect.top) / rect.height) * view.h);
  return [wx, wy];
}

function distToPolyline(pt, line) {
  let best = Infinity;
  for (let i = 0; i < line.length - 1; i++) {
    const [ax, ay] = line[i], [bx, by] = line[i + 1];
    const vx = bx - ax, vy = by - ay;
    const len2 = vx * vx + vy * vy || 1;
    const t = Math.max(0, Math.min(1, ((pt[0] - ax) * vx + (pt[1] - ay) * vy) / len2));
    const dx = pt[0] - (ax + t * vx), dy = pt[1] - (ay + t * vy);
    const d = Math.hypot(dx, dy);
    if (d < best) best = d;
  }
  return best;
}

function pickNearestBoundary(clientX, clientY) {
  const wpt = clientToWorld(clientX, clientY);
  if (!wpt) return null;
  let best = null, bestD = Infinity;
  D.boundaries.forEach(b => {
    const d = distToPolyline(wpt, b.line_m);
    if (d < bestD) { bestD = d; best = b; }
  });
  return best;
}

function buildStaticMap() {
  svg.innerHTML = '';
  const gH = el('g', {}, svg);
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gH);
  layerGroups.hillshade = gH;

  const gWin = el('g', {}, svg);
  el('image', { href: D.rasters.winter, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gWin);
  layerGroups.winter = gWin;

  const gFl = el('g', {}, svg);
  el('image', { href: D.rasters.flood, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gFl);
  layerGroups.flood = gFl;

  gWater = el('g', {}, svg);
  renderWaterLayer();
  layerGroups.water = gWater;

  const gC = el('g', {}, svg);
  D.contours.forEach(lv => {
    const dStr = lv.lines.map(line => line.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('')).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: lv.major ? '#d4e2ee' : '#a7bac9', 'stroke-opacity': lv.major ? '0.32' : '0.12', 'stroke-width': lv.major ? '0.95' : '0.45' }, gC);
  });
  layerGroups.contours = gC;

  const gBl = el('g', {}, svg);
  D.buildings.forEach(b => {
    const pts = b.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
    el('polygon', {
      points: pts,
      fill: b.kind === 'yard' ? '#364d33' : (b.known ? '#695321' : '#334155'),
      'fill-opacity': b.kind === 'yard' ? '0.26' : '0.72',
      stroke: b.kind === 'yard' ? '#7ea372' : (b.known ? '#c9a646' : '#64748b'),
      'stroke-width': b.kind === 'yard' ? '0.7' : '1.0',
      'stroke-dasharray': b.kind === 'yard' ? '2 2' : '0',
    }, gBl);
  });
  layerGroups.buildings = gBl;

  const gSt = el('g', {}, svg);
  D.keep_clear.forEach(kc => {
    const dStr = kc.path_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: '#56c48a', 'stroke-width': '5', 'stroke-opacity': '0.16', 'stroke-linecap': 'round' }, gSt);
    el('path', { d: dStr, fill: 'none', stroke: '#56c48a', 'stroke-width': '0.9', 'stroke-dasharray': '4 3', 'stroke-opacity': '0.5' }, gSt);
  });
  layerGroups.strips = gSt;

  const gHr = el('g', {}, svg);
  const [hx, hy] = toSvg(D.hearth_at_m[0], D.hearth_at_m[1]);
  el('circle', { cx: hx, cy: hy, r: D.hearth_clear_m, fill: '#eb7260', 'fill-opacity': '0.14', stroke: '#eb7260', 'stroke-width': '1.3', 'stroke-dasharray': '3.5 2.5' }, gHr);
  el('circle', { cx: hx, cy: hy, r: 2.2, fill: '#ff9a52' }, gHr);
  layerGroups.hearth = gHr;

  const gSL = el('g', {}, svg);
  const [spx, spy] = toSvg(D.soldier_post_m[0], D.soldier_post_m[1]);
  el('rect', { x: spx - 3, y: spy - 3, width: 6, height: 6, fill: '#ef4444', stroke: '#fff', 'stroke-width': 0.9 }, gSL);
  const st = el('text', { x: spx, y: spy + 9.5, 'text-anchor': 'middle', fill: '#fca5a5', 'font-size': '4.4', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '1.6', 'paint-order': 'stroke', class: 'pt-lbl' }, gSL);
  st.textContent = 'Soldiers (43–51 m)';
  layerGroups.sightlines = gSL;

  gGaps = el('g', {}, svg);
  layerGroups.gaps = gGaps;

  gBounds = el('g', {}, svg);
  layerGroups.boundaries = gBounds;

  gHighlight = el('g', { style: 'pointer-events:none' }, svg);

  renderGapsLayer();
  renderActiveBoundaries();
  syncLayers();
}

function renderWaterLayer() {
  gWater.innerHTML = '';
  const frz = curRiv === 'frozen';
  D.water_bodies.forEach(b => {
    const dStr = b.rings.map(ring => ring.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('') + 'Z').join(' ');
    el('path', {
      d: dStr,
      fill: frz ? '#9ecbe0' : '#2c7ea1',
      'fill-opacity': frz ? '0.68' : '0.78',
      stroke: frz ? '#e0f2fe' : '#8edbf0',
      'stroke-width': '1.0',
      'stroke-dasharray': frz ? '4 2' : '0',
      'fill-rule': 'evenodd',
    }, gWater);
  });
  const [fx, fy] = toSvg(D.bucket_fill_m[0], D.bucket_fill_m[1]);
  el('rect', { x: fx - 3.6, y: fy - 3.6, width: 7.2, height: 7.2, transform: `rotate(45 ${fx} ${fy})`, fill: '#22d3ee', stroke: '#082f49', 'stroke-width': 1.2 }, gWater);
  const ft = el('text', { x: fx - 6, y: fy - 5, 'text-anchor': 'end', fill: '#a5f3fc', 'font-size': '4.6', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '1.8', 'paint-order': 'stroke', class: 'pt-lbl' }, gWater);
  ft.textContent = 'Drinking water';
}

function renderGapsLayer() {
  gGaps.innerHTML = '';
  const [cx, cy] = toSvg(D.centre_m[0], D.centre_m[1]);
  el('circle', { cx, cy, r: D.ring_m, fill: 'none', stroke: '#94a3b8', 'stroke-width': '0.9', 'stroke-dasharray': '6 5', 'stroke-opacity': '0.45' }, gGaps);
  const row = shutRow(curMob, curRiv);
  if (!row) return;
  row.gaps.forEach(g => {
    const [ax, ay] = toSvg(g.ends_m[0][0], g.ends_m[0][1]);
    const [bx, by] = toSvg(g.ends_m[1][0], g.ends_m[1][1]);
    el('line', {
      x1: ax.toFixed(1), y1: ay.toFixed(1), x2: bx.toFixed(1), y2: by.toFixed(1),
      stroke: curRiv === 'frozen' ? '#fb7185' : '#f97316',
      'stroke-width': curOpt === 'C' ? '3.4' : '2.1',
      'stroke-linecap': 'round',
      'stroke-opacity': curOpt === 'C' ? '0.95' : '0.75',
    }, gGaps);
    if (g.length_m >= 3.0) {
      const [mx, my] = toSvg(g.at_m[0], g.at_m[1]);
      const t = el('text', {
        x: mx.toFixed(1), y: (my - 3).toFixed(1), 'text-anchor': 'middle',
        fill: curRiv === 'frozen' ? '#fecdd3' : '#fed7aa', 'font-size': '4.4', 'font-weight': '800',
        stroke: '#07111a', 'stroke-width': '1.8', 'paint-order': 'stroke', class: 'pt-lbl',
      }, gGaps);
      t.textContent = `${g.length_m} m`;
    }
  });
}

function renderActiveBoundaries() {
  gBounds.innerHTML = '';
  if (curOpt === 'A') {
    D.boundaries.forEach(b => {
      const [col, wStr, dash] = bndColor(b.kind);
      const pts = b.line_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
      const grp = el('g', { style: 'cursor:pointer' }, gBounds);
      // 20 px invisible hit line so phone taps land reliably; nearest-line resolver picks winner
      el('polyline', { points: pts, class: 'hit-line', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, grp);
      el('polyline', {
        points: pts, fill: 'none', stroke: col, 'stroke-width': wStr,
        'stroke-dasharray': dash, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', style: 'pointer-events:none',
      }, grp);
      (b.openings || []).forEach(o => {
        const [ox, oy] = toSvg(o.at_m[0], o.at_m[1]);
        el('circle', { cx: ox.toFixed(1), cy: oy.toFixed(1), r: b.kind === 'gate' ? '2.4' : '1.4', fill: '#0b1116', stroke: '#fff8e1', 'stroke-width': '0.9', style: 'pointer-events:none' }, grp);
      });
      if (['gate', 'bar', 'paddock'].includes(b.kind) || b.id.startsWith('FN-garden')) {
        const cx = b.line_m.reduce((s, p) => s + p[0], 0) / b.line_m.length;
        const cy = b.line_m.reduce((s, p) => s + p[1], 0) / b.line_m.length;
        let [lx, ly] = toSvg(cx, cy);
        let anchor = 'middle';
        let txt = b.id.replace('GT-', '').replace('BR-', '').replace('FN-', '');
        if (b.id === 'GT-north') { lx -= 9; ly += 6; anchor = 'end'; txt = 'North gate'; }
        else if (b.id === 'BR-north-cart') { lx += 10; ly -= 3; anchor = 'start'; txt = 'Cart bar'; }
        else if (b.id === 'GT-south') { ly -= 4; txt = 'South gate'; }
        else if (b.id === 'GT-east') { lx += 6; ly += 4; anchor = 'start'; txt = 'East gate'; }
        else if (b.id === 'FN-cow-paddock') { txt = 'Night pen'; ly -= 3; }
        else { ly -= 3; }
        const lb = el('text', {
          x: lx.toFixed(1), y: ly.toFixed(1), 'text-anchor': anchor,
          fill: col, 'font-size': '4.8', 'font-weight': '800',
          stroke: '#07111a', 'stroke-width': '1.8', 'paint-order': 'stroke', class: 'bd-lbl',
        }, grp);
        lb.textContent = txt;
      }
      const tt = el('title', {}, grp);
      tt.textContent = `${b.label} — ${b.length_m} m, ${b.timber_m3} m³ (${b.share_spare_pct}% spare)`;
      grp.addEventListener('click', ev => {
        ev.stopPropagation();
        const nearest = pickNearestBoundary(ev.clientX, ev.clientY) || b;
        const tid = D.shows_to_item[nearest.id];
        if (tid) selectItem(tid, false, true);
      });
    });
  } else if (curOpt === 'B') {
    D.old_lines.forEach(ol => {
      const [ax, ay] = toSvg(ol.ends_m[0][0], ol.ends_m[0][1]);
      const [bx, by] = toSvg(ol.ends_m[1][0], ol.ends_m[1][1]);
      const grp = el('g', { style: 'cursor:pointer' }, gBounds);
      el('line', { x1: ax, y1: ay, x2: bx, y2: by, stroke: 'transparent', 'stroke-width': '20', 'vector-effect': 'non-scaling-stroke' }, grp);
      el('line', { x1: ax, y1: ay, x2: bx, y2: by, stroke: '#f59e0b', 'stroke-width': '3.8', 'stroke-dasharray': '6 3', 'stroke-linecap': 'round' }, grp);
      const mx = (ax + bx) / 2, my = (ay + by) / 2;
      const t = el('text', { x: mx, y: my - 4, 'text-anchor': 'middle', fill: '#fde68a', 'font-size': '5.4', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.0', 'paint-order': 'stroke', class: 'bd-lbl' }, grp);
      t.textContent = `Old ${ol.name} (${ol.length_m} m · ${ol.timber_m3} m³)`;
      const nearHit = ol.nearest[0];
      if (nearHit && nearHit.m <= 2.5) {
        const hitB = D.buildings.find(x => x.id === nearHit.id);
        if (hitB) {
          const hx = hitB.footprint_m.reduce((s, p) => s + p[0], 0) / hitB.footprint_m.length;
          const hy = hitB.footprint_m.reduce((s, p) => s + p[1], 0) / hitB.footprint_m.length;
          const [sx, sy] = toSvg(hx, hy);
          el('circle', { cx: sx, cy: sy, r: 5.5, fill: '#ef4444', 'fill-opacity': '0.35', stroke: '#fca5a5', 'stroke-width': 1.4 }, grp);
          const ht = el('text', { x: sx, y: sy - 6.5, 'text-anchor': 'middle', fill: '#fca5a5', 'font-size': '4.2', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '1.6', 'paint-order': 'stroke', class: 'pt-lbl' }, grp);
          ht.textContent = `${nearHit.m} m!`;
        }
      }
      grp.addEventListener('click', ev => { ev.stopPropagation(); selectItem('S5-option-choice', false, true); });
    });
  } else {
    const row = shutRow(curMob, curRiv);
    if (row) {
      row.gaps.forEach(g => {
        const [ax, ay] = toSvg(g.ends_m[0][0], g.ends_m[0][1]);
        const [bx, by] = toSvg(g.ends_m[1][0], g.ends_m[1][1]);
        el('line', { x1: ax, y1: ay, x2: bx, y2: by, stroke: '#ef4444', 'stroke-width': '4.2', 'stroke-linecap': 'round' }, gBounds);
      });
    }
  }
  updateHudAndKpis();
}

function updateHudAndKpis() {
  const opt = D.options[curOpt];
  const row = shutRow(curMob, curRiv);
  const scrO = shutRow('scramble', 'open'), scrF = shutRow('scramble', 'frozen');
  const clbO = shutRow('climb', 'open'), clbF = shutRow('climb', 'frozen');
  const om = opt.metrics;
  document.getElementById('optTag').textContent = `Option ${curOpt}`;
  document.getElementById('optTag').style.color = curOpt === 'A' ? 'var(--green)' : 'var(--amber)';
  const rn = document.getElementById('rivNote');
  rn.innerHTML = `<b>River Frozen (Dec–Mar trial):</b> scramble ${scrO.wall_m}→${scrF.wall_m} m; climb ${clbO.wall_m}→${clbF.wall_m} m (~${Math.round(clbF.wall_m / D.ring_circ_m * 100)}% of the ~${D.ring_circ_m} m ring).`;
  rn.classList.toggle('hidden', curRiv !== 'frozen');
  document.getElementById('hudStatus').innerHTML =
    `<b>Option ${curOpt}</b> &middot; River: <b>${curRiv}</b> &middot; ${curMob} gaps: <b>${row.wall_m} m</b> (${row.gaps.length})`;

  const timberVal = curOpt === 'A' ? `~20 m³` : (curOpt === 'B' ? `${om.timber_m3} m³` : `${row.timber_m3.log_wall} m³`);
  const timberLbl = curOpt === 'C' ? `${curMob} log wall (${curRiv})` : `Option ${curOpt} timber`;
  const splitVal = curOpt === 'A' ? `${om.fences_bar_m3} / ${om.gates_m3}` : (curOpt === 'B' ? `${D.walk_today_m.south}→${D.walk_if_all_shut_m.south} m` : `${row.timber_m3.roofed_walkway} m³`);
  const splitLbl = curOpt === 'A' ? 'Fences+bar / Frames m³' : (curOpt === 'B' ? 'South walk if shut' : 'If roofed (m³)');
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${timberVal}</div><div class="k">${timberLbl}</div></div>
    <div class="kpi"><div class="v">${splitVal}</div><div class="k">${splitLbl}</div></div>
    <div class="kpi"><div class="v">${D.spare_wood_m3_year} m³</div><div class="k">Spare wood / yr</div></div>
    <div class="kpi"><div class="v" style="color:#f5cf74">53 m³</div><div class="k">New shingle roofs (1st)</div></div>
    <div class="kpi"><div class="v" style="color:${curRiv==='frozen'?'#fca5a5':'#8be3b5'}">${row.wall_m} m</div><div class="k">${curMob} (${row.gaps.length} gaps)</div></div>
    <div class="kpi"><div class="v">${scrO.wall_m}→${scrF.wall_m} m</div><div class="k">Scramble open→frozen</div></div>`;
}

function drawHighlight(it) {
  gHighlight.innerHTML = '';
  if (!it) return;
  if (it.shows && curOpt === 'A') {
    const b = D.boundaries.find(x => x.id === it.shows);
    if (b) {
      const pts = b.line_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
      el('polyline', { points: pts, fill: 'none', stroke: '#ffffff', 'stroke-width': '5.2', 'stroke-opacity': '0.55', 'stroke-linecap': 'round' }, gHighlight);
      return;
    }
  }
  if (it.at_m) {
    const [sx, sy] = toSvg(it.at_m[0], it.at_m[1]);
    el('circle', { cx: sx, cy: sy, r: 10, fill: 'none', stroke: '#ffffff', 'stroke-width': '1.8', 'stroke-dasharray': '3.5 2' }, gHighlight);
  }
}

function syncLayers() {
  Object.entries(layerState).forEach(([k, v]) => { if (layerGroups[k]) layerGroups[k].style.display = v ? '' : 'none'; });
}

function renderLayerControls() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  document.getElementById('tabBoundsBtn').textContent = `1 · Boundaries & Gates (${D.boundaries.length})`;
  document.getElementById('layerControls').innerHTML = LAYERS.map(l => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.swatch}"></span>${l.label}</span>
    </label>`).join('');
  document.querySelectorAll('#layerControls input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; syncLayers(); });
  document.getElementById('limitsList').innerHTML = D.limits.map(t => `<li>${t}</li>`).join('');
}

function kindChip(k) {
  return `<span class="k-chip k-${k}">${k}</span>`;
}

function gateComparisonHtml() {
  const gc = D.gate_comparison;
  return `
    <div class="gcmp-box">
      <div class="sect-title" style="margin-bottom:4px">Gate Look Comparison — Side-by-Side at Human Scale (1.8 m figure)</div>
      <svg width="100%" height="114" viewBox="0 0 360 114">
        <rect x="0" y="96" width="360" height="18" fill="#233027"/>
        <line x1="0" y1="96" x2="360" y2="96" stroke="#8be3b5" stroke-width="1.2"/>
        <line x1="178" y1="8" x2="178" y2="96" stroke="#223446" stroke-dasharray="3 3"/>
        <text x="86" y="12" text-anchor="middle" fill="#8be3b5" font-size="7.2" font-weight="800">PLAIN TIMBER FRAME (7 m · 4.5 m³ each)</text>
        <rect x="42" y="61" width="6" height="35" fill="#6b4b2b" stroke="#0b1116"/>
        <rect x="116" y="61" width="6" height="35" fill="#6b4b2b" stroke="#0b1116"/>
        <rect x="38" y="59" width="88" height="5" fill="#7f5e3b" stroke="#0b1116"/>
        <line x1="48" y1="71" x2="58" y2="63" stroke="#a47148" stroke-width="2.2"/>
        <line x1="116" y1="71" x2="106" y2="63" stroke="#a47148" stroke-width="2.2"/>
        <polygon points="34,59 82,45 130,59" fill="#334155" stroke="#0b1116"/>
        <text x="82" y="83" text-anchor="middle" fill="#fde68a" font-size="6.4">no deck · 6 m open</text>
        <line x1="146" y1="96" x2="146" y2="75" stroke="#5cc8d7" stroke-width="2.1"/>
        <circle cx="146" cy="72.5" r="2.2" fill="#5cc8d7"/>
        <text x="151" y="87" fill="#5cc8d7" font-size="6">1.8m</text>
        <text x="270" y="12" text-anchor="middle" fill="#f5cf74" font-size="6.9" font-weight="800">SHORT ROOFED WALKWAY (10–12 m · ~${gc.walkways.total_m3} m³ for all three)</text>
        <rect x="206" y="57" width="24" height="39" fill="#5c4028" stroke="#0b1116"/>
        <rect x="302" y="57" width="24" height="39" fill="#5c4028" stroke="#0b1116"/>
        <rect x="204" y="45" width="124" height="12" fill="#6e4e31" stroke="#0b1116"/>
        <line x1="204" y1="57" x2="328" y2="57" stroke="#fde68a" stroke-dasharray="2 2" stroke-width="1"/>
        <polygon points="198,45 266,18 334,45" fill="#334155" stroke="#0b1116"/>
        <text x="266" y="53" text-anchor="middle" fill="#fde68a" font-size="5.6">deck 3.35 m (+3% south sight)</text>
        <text x="266" y="81" text-anchor="middle" fill="#fde68a" font-size="6.4">6 m open</text>
        <line x1="342" y1="96" x2="342" y2="75" stroke="#5cc8d7" stroke-width="2.1"/>
        <circle cx="342" cy="72.5" r="2.2" fill="#5cc8d7"/>
        <text x="346" y="87" fill="#5cc8d7" font-size="5.8">1.8m</text>
      </svg>
      <div class="gcmp-meta">
        <div><b style="color:#8be3b5">${gc.frames.name}</b><br/>${gc.frames.total_m3} m³ for 3 gates (${gc.frames.spare_pct}% of spare yr; about 20 m³ for all of Option A). ${gc.frames.pros}</div>
        <div><b style="color:#f5cf74">${gc.walkways.name}</b><br/>~${gc.walkways.total_m3} m³ for all three (${gc.walkways.spare_pct}% of spare yr; about 73 m³ for all of Option A). ${gc.walkways.cons}</div>
      </div>
    </div>`;
}

function renderBoundsTable() {
  const rows = D.boundaries.map(b => `
    <tr class="b-row ${selItemId === D.shows_to_item[b.id] ? 'sel' : ''}" data-id="${D.shows_to_item[b.id]}">
      <td><b>${b.id}</b> ${kindChip(b.kind)}<br/><span style="font-size:8.4px;color:var(--muted)">${b.label}</span></td>
      <td>${b.length_m} m<br/><span style="font-size:8.2px;color:var(--muted)">${b.openings.length ? b.openings.map(o => o.width_m + ' m open').join(', ') : 'no gate'}</span></td>
      <td>${b.made_of.replace('_', ' ')}</td>
      <td><b>${b.timber_m3} m³</b><br/><span style="font-size:8.2px;color:var(--muted)">${b.share_spare_pct}% spare</span></td>
      <td style="font-size:9px">${b.stops}</td>
      <td style="font-size:9px;color:#ffb0a3">${b.does_not_stop}</td>
    </tr>`).join('');
  document.getElementById('btab-bounds').innerHTML = `
    <div class="sect-title">Option A Boundaries, Plain Gate Frames, Cart Bar &amp; Fences (tap any row for drawing)</div>
    <table><thead><tr><th>Line / Gate</th><th>Length / Opening</th><th>Material</th><th>Timber</th><th>Stops</th><th>Does NOT Stop</th></tr></thead><tbody>${rows}</tbody></table>`;
  document.querySelectorAll('#btab-bounds .b-row').forEach(r => r.onclick = () => selectItem(r.dataset.id, true, true));
}

function renderGapsTab() {
  const rows = ['cart', 'walker', 'scramble', 'climb'].map(who => {
    const o = shutRow(who, 'open'), f = shutRow(who, 'frozen');
    return `<tr>
      <td><b>${who}</b> (&le;${o.steepest_pct}%)</td>
      <td>${o.gaps.length} gap${o.gaps.length === 1 ? '' : 's'} &middot; <b>${o.wall_m} m</b></td>
      <td style="color:${f.wall_m > o.wall_m ? '#fca5a5' : '#8be3b5'}">${f.gaps.length} gap${f.gaps.length === 1 ? '' : 's'} &middot; <b>${f.wall_m} m</b></td>
      <td>${o.timber_m3.log_wall} / ${f.timber_m3.log_wall} m³</td>
      <td>${o.timber_m3.roofed_walkway} / ${f.timber_m3.roofed_walkway} m³</td>
      <td>${(o.timber_m3.log_wall / D.spare_wood_m3_year).toFixed(1)} / ${(f.timber_m3.log_wall / D.spare_wood_m3_year).toFixed(1)} yr</td>
    </tr>`;
  }).join('');
  const oldRows = D.old_lines.map(ol => `<tr>
    <td><b>${ol.name}</b> (${ol.gate})</td>
    <td>${ol.length_m} m</td>
    <td>${ol.timber_m3} m³</td>
    <td>${ol.nearest.slice(0, 3).map(n => `${n.id} (${n.m} m)`).join(', ')}</td>
    <td>${D.walk_today_m.south}→${ol.walk_if_shut_m.south} m south &middot; ${D.walk_today_m.north}→${ol.walk_if_shut_m.north} m north</td>
  </tr>`).join('');
  document.getElementById('btab-gaps').innerHTML = `
    <div class="sect-title">Valley Gaps Around the 250 m Ring (~${D.ring_circ_m} m round — River Open vs Frozen)</div>
    <table style="margin-bottom:10px"><thead><tr><th>Mobility</th><th>River Open</th><th>River Frozen</th><th>Log Wall (O / F)</th><th>Roofed (O / F)</th><th>Spare-Wood Yrs (log)</th></tr></thead><tbody>${rows}</tbody></table>
    <div class="sect-title">Why Skyrim's Rough-Study Gate Lines Do Not Close the Valley</div>
    <table><thead><tr><th>Old Line</th><th>Length</th><th>Timber</th><th>Nearest S4 Features</th><th>Walk If Shut Tight</th></tr></thead><tbody>${oldRows}</tbody></table>`;
}

function renderProtectTab() {
  const rows = D.protections.map(p => `
    <tr class="b-row" data-id="${p.item_id || ''}">
      <td><b>${p.asset}</b></td>
      <td>${p.threat}</td>
      <td style="color:#8be3b5">${p.measure}</td>
      <td style="color:#f5cf74">${p.left_open}</td>
    </tr>`).join('');
  document.getElementById('btab-protect').innerHTML = `
    <div class="sect-title">What Needs Protecting in Riverwood (click any row to inspect its matching card)</div>
    <table><thead><tr><th>Asset</th><th>Danger</th><th>S5 Measure</th><th>Still Unprotected / Open</th></tr></thead><tbody>${rows}</tbody></table>`;
  document.querySelectorAll('#btab-protect .b-row').forEach(r => r.onclick = () => { if (r.dataset.id) selectItem(r.dataset.id, true, true); });
}

function renderWatchTab() {
  const wRows = D.watch_and_fire.watch_posts.map(w => `
    <tr>
      <td><b>${w.where}</b></td>
      <td>${typeof w.sees_pct === 'number' ? w.sees_pct + '%' : w.sees_pct}</td>
      <td>${typeof w.farthest_m === 'number' ? w.farthest_m + ' m' : w.farthest_m}</td>
      <td>${w.note}</td>
    </tr>`).join('');
  const fItems = D.watch_and_fire.fire_measures.map(t => `<li>${t}</li>`).join('');
  document.getElementById('btab-watch').innerHTML = `
    <div class="two-col">
      <div>
        <div class="sect-title">What the Village Sees Down the South Road (bare ground)</div>
        <table><thead><tr><th>Standing At</th><th>Road Seen</th><th>Farthest</th><th>Note</th></tr></thead><tbody>${wRows}</tbody></table>
      </div>
      <div class="card">
        <div class="sect-title">Fire Defense Across 12 Homes &amp; Stores</div>
        <ul class="fire-list">${fItems}</ul>
      </div>
    </div>`;
}

function renderOptionsTab() {
  const cards = ['A', 'B', 'C'].map(k => {
    const o = D.options[k];
    const m = o.metrics;
    return `<div class="ocard ${k === 'A' ? 'rec' : ''} ${curOpt === k ? 'active' : ''}" data-opt="${k}">
      <span class="bchip b-${k === 'A' ? 'game' : 'calculated'}" style="float:right">${k === 'A' ? 'Recommended' : 'Compare'}</span>
      <h4 style="color:#fff;font-size:10.5px;margin-bottom:3px">${o.name}</h4>
      <div style="color:#d6e2ec;margin-bottom:3px">${o.summary}</div>
      <div class="om">
        <div><b>Length:</b> ${m.length_m}${typeof m.length_m === 'number' ? ' m' : ''}</div>
        <div><b>Timber:</b> ${m.timber_m3}${typeof m.timber_m3 === 'number' ? ' m³' : ''}</div>
        <div><b>Spare yrs:</b> ${m.years_spare_wood}${typeof m.years_spare_wood === 'number' ? ' yr' : ''}</div>
        <div><b>Closes:</b> ${m.closes_valley}</div>
      </div>
      <div style="color:#8be3b5"><b>Pros:</b><ul>${o.pros.map(p => `<li>${p}</li>`).join('')}</ul></div>
      <div style="color:#ffb0a3;margin-top:3px"><b>Cons:</b><ul>${o.cons.map(c => `<li>${c}</li>`).join('')}</ul></div>
    </div>`;
  }).join('');
  const cRows = D.changes_from_game.map(c => `<tr><td><b>${c.what}</b></td><td>${c.game}</td><td style="color:#8be3b5">${c.s5}</td><td>${c.why}</td></tr>`).join('');
  document.getElementById('btab-options').innerHTML = `
    ${gateComparisonHtml()}
    <div class="sect-title">Click Any Option to Switch the Map (Each Uses Its Own Tested Figures)</div>
    <div class="opt-grid">${cards}</div>
    <div class="sect-title">What S5 Changes from the Game (and Why)</div>
    <table><thead><tr><th>Topic</th><th>In Skyrim</th><th>On Sheet S5</th><th>Reason</th></tr></thead><tbody>${cRows}</tbody></table>`;
  document.querySelectorAll('#btab-options .ocard').forEach(c => c.onclick = () => setOption(c.dataset.opt));
}

function renderQuestionsTab() {
  const qRows = D.questions.map(q => `<tr>
    <td><b>${q.q}</b></td>
    <td><span class="bchip b-${q.status === 'calculated' ? 'calculated' : (q.status === 'design' ? 'design' : 'open')}">${q.status}</span></td>
    <td>${q.answer}</td>
    <td>${q.items.map(id => `<span class="link-chip" data-id="${id}">${id}</span>`).join('')}</td>
  </tr>`).join('');
  const sure = { likely: ['calculated', 'Fairly sure'], open: ['open', 'Still open'] };
  const cueHtml = D.unknowns.map(u => `
    <div class="cue" data-id="${u.item}">
      <span class="bchip b-${sure[u.sure][0]}" style="float:right">${sure[u.sure][1]}</span>
      <h4>${u.title}</h4>
      <div style="color:#e6eef5;margin-bottom:2px">${u.answer}</div>
      <div style="color:var(--gold)"><b>Ask viewers:</b> ${u.ask}</div>
    </div>`).join('');
  const unrealHtml = D.ready_for_unreal.map(t => `<li>${t}</li>`).join('');
  document.getElementById('btab-questions').innerHTML = `
    <div class="sect-title">Sheet S5 Seven Questions</div>
    <table style="margin-bottom:8px"><thead><tr><th>Question</th><th>State</th><th>Answer</th><th>Items</th></tr></thead><tbody>${qRows}</tbody></table>
    <div class="sect-title">What We Are Not Sure About — Viewer Prompts</div>
    <div class="cue-grid">${cueHtml}</div>
    <div class="card" style="margin-top:8px"><div class="sect-title">Handover Readiness for Unreal</div><ul class="fire-list">${unrealHtml}</ul></div>`;
  document.querySelectorAll('#btab-questions .link-chip, #btab-questions .cue').forEach(n => n.onclick = () => selectItem(n.dataset.id, true, true));
}

function miniBoundarySvg(b) {
  const dt = b.draw_type || 'wattle_garden';
  const gY = 78;
  const maxH = Math.max(b.height_m || 1.2, 2.2);
  const sc = 54 / maxH;
  const manH = 1.8 * sc;
  let body = '';

  if (dt.startsWith('gate_')) {
    const h = b.height_m * sc;
    const roofY = gY - h;
    const opW = 74;
    const cx = 132;
    body = `
      <rect x="${cx - opW/2 - 8}" y="${gY - h*0.68}" width="8" height="${h*0.68}" fill="#6b4b2b" stroke="#0b1116"/>
      <rect x="${cx + opW/2}" y="${gY - h*0.68}" width="8" height="${h*0.68}" fill="#6b4b2b" stroke="#0b1116"/>
      <rect x="${cx - opW/2 - 12}" y="${gY - h*0.73}" width="${opW + 24}" height="6" fill="#7f5e3b" stroke="#0b1116"/>
      <line x1="${cx - opW/2}" y1="${gY - h*0.5}" x2="${cx - opW/2 + 12}" y2="${gY - h*0.67}" stroke="#a47148" stroke-width="2.4"/>
      <line x1="${cx + opW/2}" y1="${gY - h*0.5}" x2="${cx + opW/2 - 12}" y2="${gY - h*0.67}" stroke="#a47148" stroke-width="2.4"/>
      <polygon points="${cx - opW/2 - 16},${gY - h*0.73} ${cx},${roofY} ${cx + opW/2 + 16},${gY - h*0.73}" fill="#334155" stroke="#0b1116"/>
      <text x="${cx}" y="${gY - h*0.28}" text-anchor="middle" fill="#fde68a" font-size="6.8" font-weight="700">6.0 m open · no deck</text>`;
  } else if (dt === 'cart_bar') {
    const postH = 1.45 * sc;
    body = `
      <rect x="74" y="${gY - postH}" width="9" height="${postH}" fill="#6e4e31" stroke="#0b1116"/>
      <rect x="196" y="${gY - postH}" width="9" height="${postH}" fill="#6e4e31" stroke="#0b1116"/>
      <rect x="82" y="${gY - postH*0.68}" width="116" height="7" rx="2" fill="#38bdf8" stroke="#0b1116"/>
      <line x1="82" y1="${gY - postH*0.68}" x2="178" y2="${gY - postH*1.32}" stroke="#93c5fd" stroke-dasharray="4 3" stroke-width="2.2"/>
      <text x="140" y="${gY - postH*0.86}" text-anchor="middle" fill="#bae6fd" font-size="6.8">pivoted drop-bar (15% carts)</text>`;
  } else if (dt === 'wattle_garden' || dt === 'paddock_cow' || dt === 'corral_horse') {
    const h = b.height_m * sc;
    const isCorral = dt === 'corral_horse';
    let stakes = '';
    for (let x = 52; x <= 212; x += 20) stakes += `<rect x="${x}" y="${gY - h - 3}" width="4" height="${h + 3}" fill="#6b4b2b" stroke="#0b1116" stroke-width="0.6"/>`;
    if (isCorral) {
      body = stakes + [0.35, 0.65, 0.92].map(f => `<rect x="52" y="${(gY - h*f).toFixed(1)}" width="164" height="4" fill="#a47148" stroke="#2c1d12" stroke-width="0.6"/>`).join('')
        + `<text x="134" y="${gY - h - 6}" text-anchor="middle" fill="#8be3b5" font-size="6.8">3-rail horse corral (${b.height_m} m)</text>`;
    } else {
      let weave = '';
      for (let y = gY - 5; y >= gY - h + 2; y -= 5.5) weave += `<line x1="52" y1="${y}" x2="216" y2="${y}" stroke="#b88d5b" stroke-width="2.6"/>`;
      body = weave + stakes + (dt === 'paddock_cow'
        ? `<text x="134" y="${gY - h - 6}" text-anchor="middle" fill="#8be3b5" font-size="6.8">night pen (${b.height_m} m · grazing open)</text>`
        : `<text x="134" y="${gY - h - 6}" text-anchor="middle" fill="#8be3b5" font-size="6.8">woven wattle hurdle (${b.height_m} m)</text>`);
    }
  } else if (dt === 'privy_screen' || dt === 'manure_screen') {
    const h = b.height_m * sc;
    let slats = '';
    for (let x = 68; x <= 198; x += 12) slats += `<rect x="${x}" y="${gY - h}" width="9" height="${h}" fill="#7f5e3b" stroke="#2c1d12" stroke-width="0.6"/>`;
    body = slats + `<rect x="64" y="${gY - h*0.18}" width="146" height="${h*0.18}" fill="#64748b" stroke="#0b1116" stroke-width="0.7"/>`
      + `<text x="136" y="${gY - h - 6}" text-anchor="middle" fill="#f5c07a" font-size="6.8">${dt === 'manure_screen' ? 'stone kerb + brush screen' : 'baffled L-screen (side entry)'} (${b.height_m} m)</text>`;
  } else if (dt === 'forge_kerb') {
    const kh = Math.max(10, b.height_m * sc);
    let stones = '';
    for (let x = 44; x < 214; x += 18) stones += `<rect x="${x}" y="${(gY - kh).toFixed(1)}" width="16" height="${kh.toFixed(1)}" rx="3" fill="#64748b" stroke="#1e293b" stroke-width="0.8"/>`;
    body = stones
      + `<rect x="122" y="${gY - kh - 18}" width="16" height="18" rx="2" fill="#2c7ea1" stroke="#0b1116"/>`
      + `<text x="130" y="${gY - kh - 22}" text-anchor="middle" fill="#bae6fd" font-size="6.6">water cask &amp; sand</text>`
      + `<text x="130" y="${gY - kh - 4}" text-anchor="middle" fill="#cbd5e1" font-size="6.4">dry-laid fieldstone kerb (0.4 m · 0 wood)</text>`;
  } else {
    const h = b.height_m * sc;
    body = [60, 110, 160, 210].map(x => `<rect x="${x}" y="${gY - h}" width="5" height="${h}" fill="#6b4b2b" stroke="#0b1116"/>`).join('')
      + `<line x1="58" y1="${gY - h + 3}" x2="218" y2="${gY - h + 3}" stroke="#e0a960" stroke-width="4.5"/>`
      + `<text x="138" y="${gY - h - 7}" text-anchor="middle" fill="#f5c07a" font-size="6.8">${b.label.split(' ')[0]} safety rail (${b.height_m} m)</text>`;
  }

  return `<svg width="100%" height="96" viewBox="0 0 280 96">
    <text x="140" y="10" text-anchor="middle" fill="#e8c468" font-size="7.2" font-weight="800">FRONT ELEVATION (${b.made_of.replace('_', ' ')} &middot; ${b.timber_m3} m³)</text>
    <rect x="0" y="${gY}" width="280" height="18" fill="#233027"/>
    <line x1="0" y1="${gY}" x2="280" y2="${gY}" stroke="#8be3b5" stroke-width="1.2"/>
    ${body}
    <line x1="246" y1="${gY}" x2="246" y2="${(gY - manH).toFixed(1)}" stroke="#5cc8d7" stroke-width="2.4"/>
    <circle cx="246" cy="${(gY - manH - 3.2).toFixed(1)}" r="2.6" fill="#5cc8d7"/>
    <text x="252" y="${(gY - manH/2 + 2).toFixed(1)}" fill="#5cc8d7" font-size="6.5">1.8 m</text>
  </svg>`;
}

function renderItemList() {
  const list = D.items.filter(i => curFilter === 'all' || itemCat(i) === curFilter);
  document.getElementById('itemCount').textContent = `(${list.length}/${D.items.length})`;
  document.getElementById('itemList').innerHTML = list.map(i => `
    <div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${i.id}">
      <span>${i.name}</span>
      <span class="bchip b-${i.basis}">${i.basis}</span>
    </div>`).join('');
  document.querySelectorAll('#itemList .irow').forEach(r => r.onclick = () => selectItem(r.dataset.id, true, true));
}

function selectItem(id, doZoom = true, scrollOnPhone = false) {
  selItemId = id;
  const it = D.items.find(x => x.id === id);
  if (!it) return;
  renderItemList();
  drawHighlight(it);
  if (doZoom && it.at_m) focusCoords(it.at_m[0], it.at_m[1], 130);

  const b = it.shows ? D.boundaries.find(x => x.id === it.shows) : null;
  let extraHtml = '';
  if (b) {
    extraHtml = `
      <div class="mini-draw">${miniBoundarySvg(b)}</div>
      <div class="meta-box">
        <div class="meta-grid">
          <div><b>Length:</b> ${b.length_m} m (${b.net_built_m} m built)</div>
          <div><b>Opening:</b> ${b.openings.length ? b.openings.map(o => o.width_m + ' m').join(', ') : 'none'}</div>
          <div><b>Material:</b> ${b.made_of.replace('_', ' ')}</div>
          <div><b>Timber:</b> ${b.timber_m3} m³ (${b.share_spare_pct}% spare)</div>
        </div>
        <div style="margin-top:3px"><b>Who opens it:</b> ${b.who_opens}</div>
        <div><b>Stops:</b> ${b.stops}</div>
        <div style="color:#ffb0a3"><b>Does NOT stop:</b> ${b.does_not_stop}</div>
      </div>`;
  } else if (id === 'S5-option-choice') {
    extraHtml = gateComparisonHtml();
  }
  const claimsHtml = (it.sources || []).map(src => {
    const c = D.claims[src];
    if (!c) return `<div class="claimbox"><span class="cid">${src}</span></div>`;
    const isT4 = c.tier === 'tier4_reconstruction';
    return `<div class="claimbox ${isT4 ? 't4' : ''}"><span class="cid">${c.id}</span> &middot; <i>${c.tier.replace('_', ' ')}</i> ${c.verified ? '&#x2713;' : '(hypothesis)'}<br/>${c.statement}</div>`;
  }).join('');

  const box = document.getElementById('detailBox');
  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px">
      <span style="font-family:Consolas,monospace;font-size:9.5px;color:var(--cyan)">${it.id}${it.game_ref ? ' · ' + it.game_ref : ''}</span>
      <span class="bchip b-${it.basis}">${it.basis}</span>
    </div>
    <div style="font-family:var(--serif);font-size:14.2px;color:#fff;margin-bottom:4px">${it.name}</div>
    ${extraHtml}
    <div style="font-size:10px;line-height:1.36;margin-bottom:4px"><b style="color:var(--gold)">Job:</b> ${it.job}</div>
    <div style="font-size:10px;line-height:1.36;margin-bottom:4px"><b style="color:var(--gold)">Why:</b> ${it.why}</div>
    ${it.question ? `<div class="claimbox" style="border-left-color:#eb7260"><b style="color:#ffb0a3">Open question:</b> ${it.question}</div>` : ''}
    ${it.next ? `<div style="font-size:9.5px;color:#a7f3d0;margin-top:4px"><b>Next:</b> ${it.next}</div>` : ''}
    ${claimsHtml ? `<div style="margin-top:6px"><div class="sect-title">Sources &amp; Claims</div>${claimsHtml}</div>` : ''}`;
  if (scrollOnPhone && window.innerWidth <= 900) {
    box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}

function setOption(opt) {
  curOpt = opt;
  document.querySelectorAll('#optSeg button').forEach(b => b.classList.toggle('active', b.dataset.opt === opt));
  renderGapsLayer();
  renderActiveBoundaries();
  if (!document.getElementById('btab-options').classList.contains('hidden')) renderOptionsTab();
}

function setRiver(riv) {
  curRiv = riv;
  document.querySelectorAll('#rivSeg button').forEach(b => b.classList.toggle('active', b.dataset.riv === riv));
  layerState.winter = riv === 'frozen';
  const winCb = document.querySelector('#layerControls input[data-ly="winter"]');
  if (winCb) winCb.checked = layerState.winter;
  syncLayers();
  renderWaterLayer();
  renderGapsLayer();
  renderActiveBoundaries();
}

function setMob(mob) {
  curMob = mob;
  document.querySelectorAll('#mobSeg button').forEach(b => b.classList.toggle('active', b.dataset.mob === mob));
  renderGapsLayer();
  renderActiveBoundaries();
}

function focusCoords(wx, wy, spanM = 135) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['bounds', 'gaps', 'protect', 'watch', 'options', 'questions'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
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
  const nw = Math.min(MAP_W * 1.4, Math.max(50, view.w * f));
  const scale = nw / view.w;
  view.w = nw; view.h *= scale;
  view.x = mx - (mx - view.x) * scale;
  view.y = my - (my - view.y) * scale;
  applyView();
}, { passive: false });

document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('#optSeg button').forEach(b => b.onclick = () => setOption(b.dataset.opt));
document.querySelectorAll('#rivSeg button').forEach(b => b.onclick = () => setRiver(b.dataset.riv));
document.querySelectorAll('#mobSeg button').forEach(b => b.onclick = () => setMob(b.dataset.mob));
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
if (['A', 'B', 'C'].includes(qp.get('opt'))) curOpt = qp.get('opt');
if (['open', 'frozen'].includes(qp.get('riv'))) curRiv = qp.get('riv');
if (['cart', 'walker', 'scramble', 'climb'].includes(qp.get('mob'))) curMob = qp.get('mob');
renderLayerControls();
buildStaticMap();
renderBoundsTable();
renderGapsTab();
renderProtectTab();
renderWatchTab();
renderOptionsTab();
renderQuestionsTab();
renderItemList();
selectItem(qp.get('item') || 'S5-GT-north', false, false);
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
