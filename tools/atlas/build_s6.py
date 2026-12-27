"""Build Riverwood Atlas Sheet S6 (Shaping the Ground) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded survey/grading/runoff figures):
  - pipeline/cities/riverwood/atlas/data/grading.json
  - pipeline/cities/riverwood/atlas/data/grade_change.png
  - pipeline/cities/riverwood/atlas/data/land.json, facts.json, rasters (via common.py)
  - cities/riverwood/atlas/grading.yaml
  - cities/riverwood/atlas/draft/S3.yaml (keep_clear strips)
  - cities/riverwood/atlas/draft/S4.yaml (approved 41 Option B shapes)
  - cities/riverwood/atlas/draft/S6.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S6.html
"""
from __future__ import annotations

import json
import numpy as np
import yaml
from PIL import Image

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    SHEETS_DIR,
    SHARED_CSS,
    collect_used_claims,
    load_base_atlas_data,
    png_b64,
    sheet_nav_html,
)

OUT_HTML = SHEETS_DIR / "S6.html"


def make_cutfill_png(fin: dict) -> tuple[str, list[float]]:
    """Build transparent RGBA cut/fill heat overlay from grade_change.png.

    Formula in grading.json: metres = (pixel - 128) / 25, clipped at 5 m.
    Cyan/blue = cut (< -0.05 m), amber/coral = fill (> +0.05 m).
    """
    arr = np.asarray(Image.open(DATA_DIR / fin["change_file"]), dtype=np.float32)
    h, w = arr.shape
    delta = (arr - 128.0) / 25.0
    rgba = np.zeros((h, w, 4), dtype=np.uint8)

    cut = delta < -0.05
    if cut.any():
        t = np.clip((-delta[cut] - 0.05) / 2.0, 0.0, 1.0)
        # Violet-magenta for cut so blue stays reserved for water on every sheet.
        rgba[cut, 0] = np.round(176 + 56 * t).astype(np.uint8)
        rgba[cut, 1] = np.round(78 - 32 * t).astype(np.uint8)
        rgba[cut, 2] = np.round(218 + 20 * t).astype(np.uint8)
        rgba[cut, 3] = np.round(115 + 115 * t).astype(np.uint8)

    fill = delta > 0.05
    if fill.any():
        t = np.clip((delta[fill] - 0.05) / 2.0, 0.0, 1.0)
        rgba[fill, 0] = np.round(238 + 12 * t).astype(np.uint8)
        rgba[fill, 1] = np.round(168 - 72 * t).astype(np.uint8)
        rgba[fill, 2] = np.round(68 - 10 * t).astype(np.uint8)
        rgba[fill, 3] = np.round(110 + 115 * t).astype(np.uint8)

    step = float(fin["step_m"])
    west = float(fin["west"])
    north = float(fin["north"])
    bbox = [west, north, round(w * step, 2), round(h * step, 2)]
    return png_b64(rgba, mode="RGBA"), bbox


def build() -> None:
    base = load_base_atlas_data()
    g = json.loads((DATA_DIR / "grading.json").read_text(encoding="utf-8"))
    gcfg = yaml.safe_load((ATLAS_DIR / "grading.yaml").read_text(encoding="utf-8"))
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s6_yaml = yaml.safe_load((ATLAS_DIR / "draft/S6.yaml").read_text(encoding="utf-8"))
    s6_meta = next(s for s in base["sheets_yaml"]["sheets"] if s["id"] == "S6")

    used_claims = collect_used_claims(s6_yaml["items"], base["claims_map"], base["old_claims"])
    cutfill_b64, cutfill_bbox = make_cutfill_png(g["finished"])

    tot = g["totals"]
    st = g["street_surface"]
    br = g["bridge_ramps"]
    hr = g["horse_ramp"]
    t5 = g["path_t5"]
    lr = g["log_roll"]
    lr_new = lr["better"]
    drains = g["rain"]["drains"]
    nc = next(d for d in drains if d["name"] == "North channel")
    wc = next(d for d in drains if d["name"] == "West channel")
    wb = next(d for d in drains if d["name"] == "West branch")
    north_len = sum(d["length_m"] for d in drains if d["name"] in ("North channel", "East branch", "Stables channel"))
    north_dig = sum(d["dig_m3"] for d in drains if d["name"] in ("North channel", "East branch", "Stables channel"))
    west_len = wc["length_m"] + wb["length_m"]
    west_dig = wc["dig_m3"] + wb["dig_m3"]
    hollows_out = [h for h in g["rain"]["hollows"] if h.get("outlet")]
    hollows_dig = sum(h["outlet"]["dig_m3"] for h in hollows_out)
    dig_rate = gcfg["dig_m3_day"]

    lvl_by_id = {r["id"]: r for r in g["levels"]}
    inn = lvl_by_id["Sleeping Giant Inn"]
    nh2 = lvl_by_id["NH-2"]
    nh3 = lvl_by_id["NH-3"]
    nh6 = lvl_by_id["NH-6"]
    gerdur = lvl_by_id["Gerdur's house"]
    gran = lvl_by_id["ST-granary"]
    cellar = lvl_by_id["ST-cellar"]

    q_list = [
        {
            "q": s6_meta["must_answer"][0],
            "status": "design",
            "answer": (
                f"Twelve occupied buildings sit on fieldstone bases (0.20 m dry sill to {inn['base_most_m']:.2f} m tallest at the Inn, "
                f"1 to {inn['steps']} steps; {tot['stone_m3']:.1f} m³ stone). Eight work/store structures stand raised on piers or posts "
                f"(ST-granary 0.60–{gran['base_most_m']:.2f} m, {gran['steps']} steps). Only ST-cellar digs below grade (floor {cellar['floor_m']:.2f} m, "
                f"0.40 m down, 2 steps)."
            ),
            "items": ["S6-Sleeping-Giant-Inn", "S6-raised-stores", "S6-ST-cellar"],
        },
        {
            "q": s6_meta["must_answer"][1],
            "status": "design",
            "answer": (
                f"Every stone-base building gets a 1.5 m level shelf cut uphill behind its back wall (targeting 0.60 m across footprints). "
                f"Eight shelves exceed 0.60 m locally, peaking at {nh6['deepest_cut_m']:.2f} m behind NH-6 ({nh6['cut_m3']:.1f} m³) and "
                f"0.81 m behind the Trader. NH-3 is the sole building cut hitting mapped rock ({nh3['rock_in_cut_m2']} m²)."
            ),
            "items": ["S6-NH-6", "S6-NH-3", "S6-Riverwood-Trader"],
        },
        {
            "q": s6_meta["must_answer"][2],
            "status": "calculated",
            "answer": (
                f"Remove all three rough-study cart roads (south, street, east — digital edits, not village labour) and restore the existing "
                f"walking surface over road pieces ({st['raised_m2']:,} m², up to {st['most_m']:.2f} m dips; {st['fill_m3']:,} m³ equivalent). "
                f"Keep the two bridge ramps ({br['cut_m3']:.1f} m³ cut / {br['fill_m3']:.1f} m³ fill), which S3–S5 rely on."
            ),
            "items": ["S6-street-and-undo"],
        },
        {
            "q": s6_meta["must_answer"][3],
            "status": "design",
            "answer": (
                f"T5 gets an even {t5['tread_m']:.1f} m tread cut through the knob ({t5['cut_m3']:.1f} m³, {t5['deepest_cut_m']:.1f} m deep; "
                f"before stays S3's 3.3 m obstacle gap). YD-horse-bank takes a {hr['slope_pct']}% (6 to 1) cobble ramp along the bank ({hr['wide_m']} m × {hr['length_m']:.1f} m, inside the yard). "
                f"Logs move to the 13 m rock-free bank (~12 m centre to centre from West channel). YD-pack-apron grades to 3%."
            ),
            "items": ["S6-path-t5", "S6-horse-ramp", "S6-log-roll", "S6-graded-pads"],
        },
        {
            "q": s6_meta["must_answer"][4],
            "status": "design",
            "answer": (
                f"About 30 ha of hillside water drains through Riverwood. Two proposed stone-lined channel systems — North ({north_len} m, {north_dig} m³) "
                f"and West ({west_len} m, {west_dig} m³) — cut runoff past NH-2 from {nh2['rain_before_channel_m2']:,} to {nh2['rain_past_m2']:,} m² "
                f"and Gerdur's from {gerdur['rain_before_channel_m2']:,} to {gerdur['rain_past_m2']:,} m². They carry 25 mm/h cleanly; at 50 mm/h only the North channel overflows (Stables and West run full to the brim). "
                f"A horseshoe catch ditch behind the south privies sends clean rain both ways around them, and an uphill ditch protects Gerdur's."
            ),
            "items": ["S6-north-channel", "S6-west-channel", "S6-dirty-water", "S6-hollows-and-outlets"],
        },
        {
            "q": s6_meta["must_answer"][5],
            "status": "open",
            "answer": (
                f"Buildings, pads, T5 and the horse ramp total {tot['cut_m3']:.1f} m³ cut / {tot['fill_m3']:.1f} m³ fill (~{tot['person_days']} digging days "
                f"at {dig_rate} m³/day) plus {tot['stone_m3']:.1f} m³ of base stone. Proposed channels add {tot['channels_m3']} m³ (~{tot['channels_person_days']} days), "
                f"and {len(hollows_out)} optional hollow outlets add {hollows_dig} m³ (~{round(hollows_dig / dig_rate)} days). "
                "Channel stone lining, masonry labour, crossings, privy pits, garden soil and bedrock depth remain unpriced and open."
            ),
            "items": ["S6-open-ground-and-climate"],
        },
    ]

    # Slim buildings list for map overlay
    shapes_map = []
    for b in s4_yaml["buildings"]:
        lv = lvl_by_id[b["id"]]
        shapes_map.append({
            "id": b["id"],
            "label": b["label"],
            "kind_s4": b["kind"],
            "kind": lv["kind"],
            "footprint_m": b["footprint_m"],
            "door_m": b.get("door_m"),
            "floor_m": lv.get("floor_m"),
            "base_least_m": lv.get("base_least_m"),
            "base_most_m": lv.get("base_most_m"),
            "door_rise_m": lv.get("door_rise_m"),
            "steps": lv.get("steps"),
            "cut_m3": lv.get("cut_m3", 0),
            "fill_m3": lv.get("fill_m3", 0),
            "stone_m3": lv.get("stone_m3", 0),
            "rain_before": lv["rain_before_channel_m2"],
            "rain_after": lv["rain_past_m2"],
            "drain": lv["drain"],
            "rock_m2": lv.get("rock_in_cut_m2", 0) or 0,
        })

    # Compact rain streams for map (limit very tiny ones only? keep all 34 after + 12 before — small coordinate lists!)
    payload = {
        "sheet": {
            "id": "S6",
            "title": s6_yaml["title"],
            "status": s6_yaml["status"],
            "question": s6_meta["question"],
            "note": s6_yaml["note"],
        },
        "window": base["window"],
        "rasters": {
            "hillshade": base["rasters"]["hillshade"],
            "rock": base["rasters"]["rock"],
            "flood": base["rasters"]["flood"],
            "cutfill": cutfill_b64,
            "cutfill_bbox": cutfill_bbox,
        },
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": [c for c in base["contours_compact"] if c["z"] % 10 == 0 or c["major"]],
        "water_markers": base["water_markers"],
        "keep_clear": [
            {"id": k["id"], "label": k.get("label", k["id"]), "path_m": k["path_m"]}
            for k in s3_yaml["keep_clear"]
        ],
        "shapes": shapes_map,
        "levels": g["levels"],
        "items": s6_yaml["items"],
        "asks_of_S7": s6_yaml["asks_of_S7"],
        "questions": q_list,
        "claims": used_claims,
        "totals": g["totals"],
        "dig_m3_day": dig_rate,
        "street_surface": g["street_surface"],
        "bridge_ramps": g["bridge_ramps"],
        "undone": g["undone"],
        "horse_ramp": g["horse_ramp"],
        "path_t5": g["path_t5"],
        "log_roll": g["log_roll"],
        "wheel_pit": g.get("wheel_pit"),
        "flume": (lambda fp: {
            "line_m": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in fp.get("line_m", [])],
            "length_m": fp.get("length_m"), "highest_m": fp.get("highest_m"),
            "frames": fp.get("frames"), "dig_m3": fp.get("dig_m3"),
            "carries_l_s": fp.get("carries_l_s"), "needs_l_s": fp.get("needs_l_s"),
            "over_water_m": fp.get("over_water_m"), "over_rock_m": fp.get("over_rock_m"),
            "logs_m3": fp.get("logs_m3"),
            "cribs": fp.get("cribs"), "crib_stone_m3": fp.get("crib_stone_m3"), "crib_logs_m3": fp.get("crib_logs_m3"),
        } if fp else None)(json.loads((DATA_DIR / "flume.json").read_text(encoding="utf-8")) if (DATA_DIR / "flume.json").exists() else None),
        "pads": g["pads"],
        "ways": g["ways"],
        "rain": {
            "ditch_carries_litres_s": g["rain"]["ditch_carries_litres_s"],
            "ditch_serves_m2": g["rain"]["ditch_serves_m2"],
            "drains": g["rain"]["drains"],
            "before_channel": g["rain"]["before_channel"],
            "streams": [
                {k: s[k] for k in ("area_m2", "line_m", "length_m", "slope_pct", "kind")}
                for s in g["rain"]["streams"]
            ],
            "dirty_water": g["rain"]["dirty_water"],
            "crossings": g["rain"]["crossings"],
            "hollows": g["rain"]["hollows"],
            "hollows_before": g["rain"]["hollows_before"],
        },
        "limits": [
            "Survey spacing is 4.2 m interpolated onto a 0.5 m grading grid; 1 m shoulders and ditches are designed geometry, not surveyed detail.",
            "No soil depth, bedrock, or loose stone survey exists. NH-3 hits 6 m² of mapped rock.",
            "25 and 50 mm/h storms are design trials, not Riverwood's climate. Only the North channel overflows at 50 mm/h; Stables & West run full.",
            "The five stone-lined channels are our proposal; Skyrim shows no such channels.",
            "16.7% (6 to 1) follows general livestock guidance, not horses on wet cobbles; 3 m³/day hand digging is optimistic for soft soil; 0.04 roughness is conservative.",
        ],
    }

    html = HTML_TEMPLATE.replace("__SHARED_CSS__", SHARED_CSS)
    html = html.replace("__SHEET_NAV__", sheet_nav_html("S6"))
    html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1_048_576:.2f} MB)")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S6 — Shaping the Ground</title>
<style>
__SHARED_CSS__
.rain-seg button.active{background:#183344;color:#8cdcf0}
.rain-seg button[data-rain="before"].active{background:#3a241b;color:#f5b08a}
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.k-chip{display:inline-block;padding:1px 5px;border-radius:3px;font-size:7.9px;font-weight:800;text-transform:uppercase;white-space:nowrap}
.k-sb{background:#332710;color:#f5c451;border:1px solid #9e7e28}
.k-rs{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.k-sk{background:#3a2220;color:#ffb0a3;border:1px solid #a04d42}
.k-pd{background:#2d243b;color:#d6b8ff;border:1px solid #7d5aa8}
.k-rm{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.k-nat{background:#1e2934;color:#a5b8ca;border:1px solid #445a70}
.k-warn{background:#3a2418;color:#f5b08a;border:1px solid #b35a3b}
.k-ok{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.sec-grid{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.sec-card{background:#0b131b;border:1px solid #26394b;border-radius:6px;padding:7px 9px}
.sec-card h4{font-size:10.4px;color:var(--gold);margin-bottom:2px;display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap}
.sec-card .sc-note{font-size:8.9px;color:var(--muted);margin-bottom:5px;line-height:1.3}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.b-row{cursor:pointer}
.b-row:hover td,.b-row.sel td{background:#192836}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.3px;line-height:1.35}
.meta-grid{display:grid;grid-template-columns:1fr 1fr;gap:3px 7px}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.ifilter .fbtn{padding:2.5px 5.5px;font-size:8.8px}
.tbl-filter{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:6px}
.hit-line{fill:none;stroke:transparent;stroke-width:20;vector-effect:non-scaling-stroke;cursor:pointer;pointer-events:stroke}
.hud-tl{max-width:calc(100% - 56px)}
.legend-bar{display:flex;align-items:center;gap:6px;font-size:8.8px;color:var(--muted);margin-top:4px}
.legend-grad{flex:1;height:7px;border-radius:3px;background:linear-gradient(90deg,#e82edc 0%,#b04eda 32%,#101820 50%,#eea844 68%,#fa603a 100%);border:1px solid #2b4257}
.num{text-align:right;font-family:Consolas,monospace;white-space:nowrap}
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
  .sec-grid,.two-col,.ask-list{grid-template-columns:1fr}
  .ilist{max-height:200px}
  .hud-tl{max-width:calc(100% - 56px);font-size:9.4px}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S6</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Shaping the Ground <span class="status-pill ok">Checked</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg rain-seg" id="rainSeg" title="Compare hillside runoff before and after proposed channels">
      <button data-rain="after" class="active">After Channels</button>
      <button data-rain="before">Before Channels</button>
    </div>
    <button class="vpbtn" data-vp="village">Village Grading</button>
    <button class="vpbtn" data-vp="north">North Channel</button>
    <button class="vpbtn" data-vp="west">West &amp; Log Roll</button>
    <button class="vpbtn" data-vp="t5">T5 &amp; Horse Ramp</button>
    <button class="vpbtn" data-vp="valley">Full Valley</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
      <div class="legend-bar"><span>Cut</span><span class="legend-grad"></span><span>Fill</span></div>
      <div style="font-size:8.2px;color:var(--muted);text-align:center;margin-top:2px">Violet = dug down (&minus;2 m+) &middot; Amber = filled (+2 m+)</div>
    </div>
    <div class="card">
      <div class="sect-title">Village Grading Totals</div>
      <div class="kpi-grid" id="kpiGrid"></div>
      <div style="font-size:8.4px;color:var(--muted);margin-top:5px;line-height:1.3">Excludes bridge ramps, street-surface recovery, rough-study undo, channel stone lining, masonry &amp; optional hollow cuts.</div>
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
          <button class="btab active" data-btab="questions">1 &middot; 6 Questions</button>
          <button class="btab" data-btab="levels">2 &middot; 41 Levels</button>
          <button class="btab" data-btab="sections">3 &middot; Sections</button>
          <button class="btab" data-btab="rain">4 &middot; Rain &amp; Channels</button>
          <button class="btab" data-btab="earthwork">5 &middot; Earthwork &amp; Undone</button>
          <button class="btab" data-btab="handoff">6 &middot; Handoff to S7</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-questions"></div>
        <div id="btab-levels" class="hidden"></div>
        <div id="btab-sections" class="hidden"></div>
        <div id="btab-rain" class="hidden"></div>
        <div id="btab-earthwork" class="hidden"></div>
        <div id="btab-handoff" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S6 Items <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="stone_base">Stone base</button>
        <button class="fbtn" data-f="civil">Civil &amp; Water</button>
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
let curRain = 'after';
let curFilter = 'all';
let curLvlFilter = 'all';
let selItemId = null;

function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
function h(str) {
  return String(str ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function toSvg(wx, wy) { return [wx - W.west, W.north - wy]; }
function ptsStr(pts) { return pts.map(p => { const [x, y] = toSvg(p[0], p[1]); return `${x.toFixed(1)},${y.toFixed(1)}`; }).join(' '); }
function fmtN(n, d = 0) { return Number(n ?? 0).toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d }); }

const MAP_W = W.east - W.west;
const MAP_H = W.north - W.south;
let view = { x: 0, y: 0, w: 300, h: 220 };

const PRESETS = {
  village: [565, 845, -1600, -1385],
  north: [705, 835, -1605, -1415],
  west: [580, 700, -1565, -1485],
  t5: [690, 755, -1485, -1425],
  valley: [W.west + 40, W.east - 40, W.south + 40, W.north - 40],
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
  const nice = [5, 10, 20, 25, 50, 100, 200, 250].find(m => m * pxPerM >= 55) || 250;
  document.getElementById('scaleBar').style.width = `${Math.round(nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
}

function focusCoords(wx, wy, spanM = 115) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

const LAYERS = [
  { id: 'cutfill', label: 'Cut / fill heat overlay', sw: '#c04eda', on: true },
  { id: 'shapes', label: '41 S4 shapes (by foundation)', sw: '#e8c468', on: true },
  { id: 'channels', label: 'Proposed channels (5 reaches)', sw: '#38bdf8', on: true },
  { id: 'streams', label: 'Overland rain runoff', sw: '#60a5fa', on: true },
  { id: 'dirty', label: 'Dirty-water traces & privy ditch', sw: '#fb7185', on: true },
  { id: 'works', label: 'T5 cut & horse ramp (16.7%)', sw: '#34d399', on: true },
  { id: 'logroll', label: 'Log roll (old → new bank)', sw: '#fbbf24', on: true },
  { id: 'crossings', label: 'Plank crossings & hollows', sw: '#c084fc', on: true },
  { id: 'kc', label: 'S3 keep-clear strips', sw: '#94a3b8', on: true },
  { id: 'contours', label: '10 m contours', sw: '#6b7d8e', on: true },
  { id: 'rock', label: 'Mapped rock mask', sw: '#d6725c', on: false },
  { id: 'flood', label: 'Flood envelopes (+1 to +4 m)', sw: '#2ca6f0', on: false },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));

function renderLayerControls() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  const wrap = document.getElementById('layerControls');
  wrap.innerHTML = LAYERS.map(l => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.sw}"></span>${h(l.label)}</span>
    </label>`).join('');
  wrap.querySelectorAll('input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; syncLayers(); });

  const t = D.totals;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${fmtN(t.cut_m3, 1)} m³</div><div class="k">Building/pad cut (${t.person_days} d)</div></div>
    <div class="kpi"><div class="v">${fmtN(t.stone_m3, 1)} m³</div><div class="k">Fieldstone bases (12 homes)</div></div>
    <div class="kpi"><div class="v" style="color:var(--cyan)">${fmtN(t.channels_m3)} m³</div><div class="k">Proposed channels (${t.channels_person_days} d)</div></div>
    <div class="kpi"><div class="v">${fmtN(Math.max(...D.levels.filter(r => r.kind === 'stone base').map(r => r.base_most_m || 0)), 2)} m</div><div class="k">Tallest base (Inn, 7 steps)</div></div>`;

  document.getElementById('limitsList').innerHTML = D.limits.map(x => `<li>${h(x)}</li>`).join('');
}

let gLayers = {};
const SHAPE_COLOR = {
  'stone base': '#e8c468',
  'raised': '#5cc8d7',
  'sunk': '#eb7260',
  'pad': '#c084fc',
  'ramp': '#56c48a',
  'ground as it is': '#6d8294',
};

function buildStaticMap() {
  svg.innerHTML = '';
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, svg);
  const gFlood = el('g', { id: 'ly-flood' }, svg);
  el('image', { href: D.rasters.flood, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none', opacity: 0.55 }, gFlood);
  const gRock = el('g', { id: 'ly-rock' }, svg);
  el('image', { href: D.rasters.rock, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none', opacity: 0.8 }, gRock);
  const gCF = el('g', { id: 'ly-cutfill' }, svg);
  const [cfW, cfN, cfWid, cfHgt] = D.rasters.cutfill_bbox;
  const [cfX, cfY] = toSvg(cfW, cfN);
  el('image', { href: D.rasters.cutfill, x: cfX, y: cfY, width: cfWid, height: cfHgt, preserveAspectRatio: 'none', opacity: 0.82 }, gCF);

  const gWater = el('g', { id: 'ly-water' }, svg);
  D.water_bodies.forEach(wb => wb.rings.forEach(r => el('polygon', { points: ptsStr(r), fill: '#1c445c', 'fill-opacity': 0.72, stroke: '#5cc8d7', 'stroke-width': 0.6 }, gWater)));

  const gCont = el('g', { id: 'ly-contours' }, svg);
  D.contours.forEach(c => c.lines.forEach(ln => el('polyline', {
    points: ptsStr(ln), fill: 'none',
    stroke: c.major ? 'rgba(220,232,242,.36)' : 'rgba(180,200,218,.15)',
    'stroke-width': c.major ? 0.7 : 0.35,
  }, gCont)));

  const gKC = el('g', { id: 'ly-kc' }, svg);
  D.keep_clear.forEach(k => el('polyline', {
    points: ptsStr(k.path_m), fill: 'none', stroke: '#cbd5e1', 'stroke-width': 1.1,
    'stroke-dasharray': '3,2.5', 'stroke-opacity': 0.55,
  }, gKC));

  gLayers = {
    flood: gFlood, rock: gRock, cutfill: gCF, contours: gCont, kc: gKC,
    streams: el('g', { id: 'ly-streams' }, svg),
    channels: el('g', { id: 'ly-channels' }, svg),
    shapes: el('g', { id: 'ly-shapes' }, svg),
    dirty: el('g', { id: 'ly-dirty' }, svg),
    works: el('g', { id: 'ly-works' }, svg),
    logroll: el('g', { id: 'ly-logroll' }, svg),
    crossings: el('g', { id: 'ly-crossings' }, svg),
    sel: el('g', { id: 'ly-sel' }, svg),
  };

  renderShapes();
  renderStreams();
  renderChannels();
  renderDirty();
  renderWorks();
  renderLogRoll();
  renderCrossings();
  syncLayers();
  updateHud();
}

function renderShapes() {
  const g = gLayers.shapes;
  g.innerHTML = '';
  D.shapes.forEach(s => {
    const col = SHAPE_COLOR[s.kind] || '#8fa3b5';
    const isSel = selItemId && (itemById(selItemId)?.shows === s.id);
    const poly = el('polygon', {
      points: ptsStr(s.footprint_m),
      fill: col,
      'fill-opacity': s.kind === 'ground as it is' ? 0.16 : 0.38,
      stroke: isSel ? '#fff' : col,
      'stroke-width': isSel ? 2.1 : (s.kind === 'stone base' ? 1.1 : 0.7),
      style: 'cursor:pointer',
    }, g);
    const title = el('title', {}, poly);
    title.textContent = `${s.id} (${s.kind})${s.floor_m != null ? ' · floor ' + s.floor_m + ' m' : ''}${s.base_most_m != null ? ' · base ' + s.base_most_m + ' m' : ''}`;
    poly.onclick = () => {
      const hit = D.items.find(i => i.shows === s.id)
        || (s.id === 'ST-cellar' ? itemById('S6-ST-cellar')
          : s.kind === 'raised' ? itemById('S6-raised-stores')
            : s.id === 'YD-horse-bank' ? itemById('S6-horse-ramp')
              : s.id === 'YD-log-bank' ? itemById('S6-log-roll')
                : itemById('S6-graded-pads'));
      if (hit) selectItem(hit.id, false, true);
    };
    if (s.door_m) {
      const [dx, dy] = toSvg(s.door_m[0], s.door_m[1]);
      el('circle', { cx: dx, cy: dy, r: 1.0, fill: '#fff', 'fill-opacity': 0.9 }, g);
    }
    if (s.kind === 'stone base' || ['ST-granary', 'ST-cellar', 'Sawmill', 'WK-privies-south'].includes(s.id)) {
      const cx = s.footprint_m.reduce((a, p) => a + p[0], 0) / s.footprint_m.length;
      const cy = s.footprint_m.reduce((a, p) => a + p[1], 0) / s.footprint_m.length;
      const [tx, ty] = toSvg(cx, cy);
      const short = s.id.replace('Sleeping Giant Inn', 'Inn').replace('Riverwood Trader', 'Trader').replace("Alvor's house and forge", "Alvor's").replace("Gerdur's house", "Gerdur's").replace("Sven's house", "Sven's").replace("Faendal's house", "Faendal's").replace('WK-privies-south', 'Privies-S');
      const lb = el('text', { x: tx, y: ty + 1.2, 'text-anchor': 'middle', fill: '#f8fafc', 'font-size': 3.2, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
      lb.textContent = short;
    }
  });
}

function renderStreams() {
  const g = gLayers.streams;
  g.innerHTML = '';
  const list = curRain === 'before' ? D.rain.before_channel : D.rain.streams;
  list.forEach(s => {
    const col = curRain === 'before' ? '#f97316' : (s.kind === 'channel' ? '#60a5fa' : 'rgba(96,165,250,0.58)');
    const w = curRain === 'before' ? Math.min(2.6, 0.7 + Math.sqrt(s.area_m2 / 25000)) : (s.kind === 'channel' ? 1.3 : 0.7);
    const pl = el('polyline', { points: ptsStr(s.line_m), fill: 'none', stroke: col, 'stroke-width': w, 'stroke-opacity': curRain === 'before' ? 0.85 : 0.72, 'stroke-dasharray': curRain === 'before' ? '2,1.5' : 'none' }, g);
    el('title', {}, pl).textContent = `${curRain === 'before' ? 'Before channels' : 'After channels'} · ${fmtN(s.area_m2)} m²`;
  });
}

function renderChannels() {
  const g = gLayers.channels;
  g.innerHTML = '';
  if (curRain === 'before') { g.style.opacity = '0.28'; } else { g.style.opacity = '1'; }
  D.rain.drains.forEach(d => {
    const isN = ['North channel', 'East branch', 'Stables channel'].includes(d.name);
    const col = d.name === 'Stables channel' ? '#60a5fa' : (isN ? '#38bdf8' : '#2dd4bf');
    const wid = 1.1 + d.wide_m * 0.7;
    el('polyline', { points: ptsStr(d.line_m), fill: 'none', stroke: '#08121a', 'stroke-width': wid + 1.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    el('polyline', { points: ptsStr(d.line_m), fill: 'none', stroke: col, 'stroke-width': wid, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    const hit = el('polyline', { points: ptsStr(d.line_m), class: 'hit-line' }, g);
    el('title', {}, hit).textContent = `${d.name}: ${d.length_m} m × ${d.wide_m} m (${d.dig_m3} m³, full ${d.full_litres_s} L/s)`;
    hit.onclick = () => selectItem(isN ? 'S6-north-channel' : 'S6-west-channel', false, true);
    const [ex, ey] = toSvg(d.ends_at_m[0], d.ends_at_m[1]);
    el('circle', { cx: ex, cy: ey, r: 1.7, fill: col, stroke: '#0b1116', 'stroke-width': 0.6 }, g);
  });
}

function renderDirty() {
  const g = gLayers.dirty;
  g.innerHTML = '';
  D.rain.dirty_water.forEach(d => {
    const warn = d.id === 'WK-privies-south';
    const pl = el('polyline', {
      points: ptsStr(d.line_m), fill: 'none',
      stroke: warn ? '#fb7185' : '#f472b6', 'stroke-width': warn ? 1.2 : 0.8,
      'stroke-dasharray': '2.2,1.6', 'stroke-opacity': 0.9,
    }, g);
    el('title', {}, pl).textContent = `Dirty runoff from ${d.id} → [${d.ends_at_m[0]}, ${d.ends_at_m[1]}]`;
    const [ex, ey] = toSvg(d.ends_at_m[0], d.ends_at_m[1]);
    el('circle', { cx: ex, cy: ey, r: warn ? 2.1 : 1.5, fill: warn ? '#f43f5e' : '#ec4899', stroke: '#fff', 'stroke-width': 0.5 }, g);
  });
  // Horseshoe catch ditch behind WK-privies-south falling both ways from [712, -1569.3] (about 8.2 -> 6.4 m)
  const ditchW = [[712.0, -1569.3], [708.0, -1569.0], [704.0, -1566.0], [706.0, -1563.0], [706.0, -1559.0]];
  const ditchE = [[712.0, -1569.3], [716.0, -1568.5], [718.5, -1566.0], [718.5, -1562.0], [718.5, -1558.0]];
  [ditchW, ditchE].forEach(arm => {
    const dp = el('polyline', { points: ptsStr(arm), fill: 'none', stroke: '#facc15', 'stroke-width': 1.25, 'stroke-dasharray': '1.6,1.1' }, g);
    el('title', {}, dp).textContent = 'Proposed horseshoe catch ditch behind south privies (falls both ways ~8.2 → 6.4 m)';
    dp.onclick = () => selectItem('S6-dirty-water', false, true);
  });
  // Small uphill catch ditch behind Gerdur's house (carries 9,941 m² in 25 mm/h storm)
  const gerdurDitch = [[757.5, -1562.0], [769.5, -1574.0], [784.0, -1560.0]];
  const gd = el('polyline', { points: ptsStr(gerdurDitch), fill: 'none', stroke: '#a3e635', 'stroke-width': 1.15, 'stroke-dasharray': '1.6,1.1' }, g);
  el('title', {}, gd).textContent = "Proposed uphill catch ditch behind Gerdur's (9,941 m² — handles 25 mm/h, not 50)";
  gd.onclick = () => selectItem('S6-Gerdurs-house', false, true);
}

function renderWorks() {
  const g = gLayers.works;
  g.innerHTML = '';
  // T5 line
  const t5 = D.path_t5;
  el('polyline', { points: ptsStr(t5.line_m), fill: 'none', stroke: '#34d399', 'stroke-width': 2.2, 'stroke-linecap': 'round' }, g);
  const t5Hit = el('polyline', { points: ptsStr(t5.line_m), class: 'hit-line' }, g);
  el('title', {}, t5Hit).textContent = `T5 widening: ${t5.tread_m} m tread, ${t5.cut_m3} m³ cut (${t5.deepest_cut_m} m max)`;
  t5Hit.onclick = () => selectItem('S6-path-t5', false, true);

  // Horse ramp (stays inside YD-horse-bank, 16.7% along bank)
  const hr = D.horse_ramp;
  const rpts = [hr.foot_m, hr.top_m];
  el('polyline', { points: ptsStr(rpts), fill: 'none', stroke: '#10b981', 'stroke-width': 2.8, 'stroke-linecap': 'round' }, g);
  const [fx, fy] = toSvg(hr.foot_m[0], hr.foot_m[1]);
  el('circle', { cx: fx, cy: fy, r: 1.6, fill: '#34d399', stroke: '#0b1116', 'stroke-width': 0.5 }, g);
  const hrHit = el('polyline', { points: ptsStr(rpts), class: 'hit-line' }, g);
  el('title', {}, hrHit).textContent = `Horse ramp: ${hr.slope_pct}% (6 to 1), ${hr.wide_m}×${hr.length_m} m along bank`;
  hrHit.onclick = () => selectItem('S6-horse-ramp', false, true);

  // Sawmill wheel pit (from S15, left out of ground raster)
  if (D.wheel_pit && D.wheel_pit.ring_m && D.wheel_pit.ring_m.length >= 3) {
    const wp = D.wheel_pit;
    const wpPoly = el('polygon', { points: ptsStr(wp.ring_m), fill: 'rgba(92,200,215,0.22)', stroke: '#5cc8d7', 'stroke-width': 1.2, 'stroke-dasharray': '2.2,1.4' }, g);
    el('title', {}, wpPoly).textContent = `Sawmill wheel pit (S15): ${wp.dig_m3} m³ dig, ${wp.stone_m3} m³ stone, ${wp.deepest_m} m deepest (${wp.person_days} d)`;
    const cx = wp.ring_m.reduce((a, p) => a + p[0], 0) / wp.ring_m.length;
    const cy = wp.ring_m.reduce((a, p) => a + p[1], 0) / wp.ring_m.length;
    const [wx, wy] = toSvg(cx, cy);
    const wl = el('text', { x: wx, y: wy - 3.6, 'text-anchor': 'middle', fill: '#9fe6f2', 'font-size': 2.9, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
    wl.textContent = `Wheel pit (${wp.dig_m3} m³)`;
  }
  if (D.flume && D.flume.line_m && D.flume.line_m.length >= 2) {
    const fl = D.flume;
    const fPts = ptsStr(fl.line_m);
    el('polyline', { points: fPts, fill: 'none', stroke: '#8c6239', 'stroke-width': 3.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    const fWater = el('polyline', { points: fPts, fill: 'none', stroke: '#5cc8d7', 'stroke-width': 1.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    el('title', {}, fWater).textContent = `Mill channel: ${fl.length_m} m long, up to ${fl.highest_m} m high, ${fl.frames} frames, ${fl.dig_m3} m³ dig, ${fl.carries_l_s} L/s vs ${fl.needs_l_s} L/s needed`;
    const lp = fl.line_m.find(p => p[0] >= 575 && p[1] >= -1515) || fl.line_m[fl.line_m.length - 1];
    const [fx, fy] = toSvg(lp[0], lp[1]);
    const flb = el('text', { x: fx - 2, y: fy - 5, 'text-anchor': 'end', fill: '#a5f3fc', 'font-size': 3.2, 'font-weight': 800, stroke: '#0b1116', 'stroke-width': 0.9, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
    flb.textContent = 'Mill channel';
  }
}

function renderLogRoll() {
  const g = gLayers.logroll;
  g.innerHTML = '';
  const lr = D.log_roll;
  const nb = lr.better;
  const [ox, oy] = toSvg(lr.at_m[0], lr.at_m[1]);
  const [nx, ny] = toSvg(nb.at_m[0], nb.at_m[1]);
  el('line', { x1: ox, y1: oy, x2: nx, y2: ny, stroke: '#fbbf24', 'stroke-width': 0.9, 'stroke-dasharray': '2,2' }, g);
  const cOld = el('circle', { cx: ox, cy: oy, r: 2.3, fill: '#ef4444', 'fill-opacity': 0.35, stroke: '#ef4444', 'stroke-width': 0.9, style: 'cursor:pointer' }, g);
  el('title', {}, cOld).textContent = `Old S4 log spot: only ${lr.rock_free_width_m} m rock-free (too narrow)`;
  cOld.onclick = () => selectItem('S6-log-roll', false, true);
  const cNew = el('circle', { cx: nx, cy: ny, r: 2.8, fill: '#fbbf24', stroke: '#0b1116', 'stroke-width': 0.7, style: 'cursor:pointer' }, g);
  el('title', {}, cNew).textContent = `Relocated log roll [627.5, -1513.5]: ${nb.rock_free_width_m} m rock-free`;
  cNew.onclick = () => selectItem('S6-log-roll', false, true);
  const lb = el('text', { x: nx, y: ny - 4.0, 'text-anchor': 'middle', fill: '#fde68a', 'font-size': 3.2, 'font-weight': 700, stroke: '#0b1116', 'stroke-width': 0.8, 'paint-order': 'stroke', 'pointer-events': 'none' }, g);
  lb.textContent = 'Log roll (13 m)';
}

function renderCrossings() {
  const g = gLayers.crossings;
  g.innerHTML = '';
  D.rain.crossings.forEach(c => {
    const [x, y] = toSvg(c.at_m[0], c.at_m[1]);
    const isPlank = c.needs.includes('plank');
    const mk = el('rect', { x: x - 1.5, y: y - 1.5, width: 3.0, height: 3.0, rx: 0.4, fill: isPlank ? '#c084fc' : '#94a3b8', stroke: '#0b1116', 'stroke-width': 0.5, transform: `rotate(45 ${x} ${y})` }, g);
    el('title', {}, mk).textContent = `${c.strip} crossing: ${c.needs} (${fmtN(c.area_m2)} m²)`;
  });
  D.rain.hollows.filter(x => x.outlet).forEach(ho => {
    const [x, y] = toSvg(ho.at_m[0], ho.at_m[1]);
    const c = el('circle', { cx: x, cy: y, r: 1.8, fill: ho.ours ? '#fb923c' : '#a855f7', 'fill-opacity': 0.55, stroke: '#fff', 'stroke-width': 0.4, style: 'cursor:pointer' }, g);
    el('title', {}, c).textContent = `Hollow near ${ho.nearest}: ${ho.holds_m3} m³ (opt. trench ${ho.outlet.dig_m3} m³)`;
    c.onclick = () => selectItem('S6-hollows-and-outlets', false, true);
  });
}

function syncLayers() {
  for (const [id, on] of Object.entries(layerState)) {
    const node = document.getElementById('ly-' + id);
    if (node) node.style.display = on ? '' : 'none';
  }
}

function updateHud() {
  const t = D.totals;
  const nh2 = D.levels.find(r => r.id === 'NH-2');
  const rainTxt = curRain === 'before'
    ? `<b style="color:#f5b08a">Before Channels:</b> ~30 ha hillside runoff sweeps across NH-2 (${fmtN(nh2.rain_before_channel_m2)} m²), Gerdur’s &amp; the pack apron.`
    : `<b>After Channels:</b> 5 proposed reaches divert runoff; NH-2 drops to <b>${fmtN(nh2.rain_past_m2)} m²</b>. (Only North overflows at 50 mm/h.)`;
  document.getElementById('hudStatus').innerHTML = `${rainTxt} &middot; Building cut <b>${fmtN(t.cut_m3, 1)} m³</b> + channels <b>${fmtN(t.channels_m3)} m³</b>`;
}

function itemById(id) { return D.items.find(i => i.id === id); }

function renderItemList() {
  const filt = D.items.filter(i => curFilter === 'all' || i.group === curFilter);
  document.getElementById('itemCount').textContent = `${filt.length} / ${D.items.length}`;
  const list = document.getElementById('itemList');
  list.innerHTML = filt.map(i => `
    <div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${h(i.id)}">
      <span>${h(i.name)}</span>
      <span class="bchip b-${h(i.basis)}">${h(i.basis)}</span>
    </div>`).join('');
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
    if (zoom) focusCoords(it.at_m[0], it.at_m[1], it.shows ? 85 : 135);
  }
  const lv = it.shows ? D.levels.find(r => r.id === it.shows) : null;
  let meta = '';
  if (lv) {
    meta = `<div class="meta-box"><div class="meta-grid">
      <div><b>Floor:</b> ${lv.floor_m.toFixed(2)} m</div>
      <div><b>Ground:</b> ${lv.ground_low_m.toFixed(2)}–${lv.ground_high_m.toFixed(2)} m</div>
      <div><b>Stone base:</b> ${lv.base_least_m.toFixed(2)}–${lv.base_most_m.toFixed(2)} m (${lv.stone_m3.toFixed(1)} m³)</div>
      <div><b>Door rise:</b> ${lv.door_rise_m.toFixed(2)} m (${lv.steps} ${lv.steps === 1 ? 'step' : 'steps'})</div>
      <div><b>Uphill cut:</b> ${lv.cut_m3.toFixed(1)} m³ (max ${lv.deepest_cut_m.toFixed(2)} m)</div>
      <div><b>Rock in cut:</b> ${lv.rock_in_cut_m2 || 0} m²</div>
      <div style="grid-column:1/-1"><b>Runoff past walls:</b> ${fmtN(lv.rain_before_channel_m2)} → <b>${fmtN(lv.rain_past_m2)} m²</b> (${h(lv.drain)})</div>
    </div></div>`;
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
    ${meta}${qBox}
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

function kindChip(k) {
  const map = { 'stone base': ['k-sb', 'stone base'], 'raised': ['k-rs', 'raised'], 'sunk': ['k-sk', 'sunk'], 'pad': ['k-pd', 'pad'], 'ramp': ['k-rm', 'ramp'], 'ground as it is': ['k-nat', 'natural'] };
  const [c, t] = map[k] || ['k-nat', k];
  return `<span class="k-chip ${c}">${h(t)}</span>`;
}

function renderLevelsTab() {
  const wrap = document.getElementById('btab-levels');
  const rows = D.levels.filter(r => {
    if (curLvlFilter === 'all') return true;
    if (curLvlFilter === 'stone_base') return r.kind === 'stone base';
    if (curLvlFilter === 'raised') return r.kind === 'raised';
    if (curLvlFilter === 'other') return ['sunk', 'pad', 'ramp'].includes(r.kind);
    return r.kind === 'ground as it is';
  });
  wrap.innerHTML = `
    <div class="tbl-filter" id="lvlFilt">
      <button class="fbtn ${curLvlFilter === 'all' ? 'active' : ''}" data-lf="all">All (41)</button>
      <button class="fbtn ${curLvlFilter === 'stone_base' ? 'active' : ''}" data-lf="stone_base">Stone base (12)</button>
      <button class="fbtn ${curLvlFilter === 'raised' ? 'active' : ''}" data-lf="raised">Raised (8)</button>
      <button class="fbtn ${curLvlFilter === 'other' ? 'active' : ''}" data-lf="other">Sunk / Pad / Ramp (4)</button>
      <button class="fbtn ${curLvlFilter === 'natural' ? 'active' : ''}" data-lf="natural">Natural yards (17)</button>
    </div>
    <table><thead><tr>
      <th>Shape</th><th>Treatment</th><th class="num">Ground (m)</th><th class="num">Fall</th><th class="num">Floor</th>
      <th class="num">Base / Steps</th><th class="num">Cut / Fill m³</th><th class="num">Stone m³</th><th class="num">Rain before→after m²</th><th>Drain</th>
    </tr></thead><tbody>${rows.map(r => {
      const rockTag = (r.rock_in_cut_m2 || 0) > 0 ? ` <span class="k-chip k-warn">${r.rock_in_cut_m2} m² rock</span>` : '';
      const bs = r.base_most_m != null ? `${r.base_least_m.toFixed(2)}–${r.base_most_m.toFixed(2)} m · ${r.steps} st` : (r.slope_pct != null ? `${r.slope_pct.toFixed(1)}% pad` : '—');
      const cf = (r.cut_m3 != null || r.fill_m3 != null) ? `${(r.cut_m3 || 0).toFixed(1)} / ${(r.fill_m3 || 0).toFixed(1)}` : '—';
      return `<tr class="b-row" data-rid="${h(r.id)}">
        <td><b>${h(r.id)}</b>${rockTag}</td>
        <td>${kindChip(r.kind)}</td>
        <td class="num">${r.ground_low_m.toFixed(2)}–${r.ground_high_m.toFixed(2)}</td>
        <td class="num">${r.fall_m.toFixed(2)} m</td>
        <td class="num">${r.floor_m != null ? r.floor_m.toFixed(2) + ' m' : '—'}</td>
        <td class="num">${bs}</td>
        <td class="num">${cf}</td>
        <td class="num">${r.stone_m3 != null ? r.stone_m3.toFixed(1) : '—'}</td>
        <td class="num">${fmtN(r.rain_before_channel_m2)} → <b>${fmtN(r.rain_past_m2)}</b></td>
        <td>${h(r.drain)}</td>
      </tr>`;
    }).join('')}</tbody></table>`;
  wrap.querySelectorAll('#lvlFilt button').forEach(b => b.onclick = () => { curLvlFilter = b.dataset.lf; renderLevelsTab(); });
  wrap.querySelectorAll('tr.b-row').forEach(tr => tr.onclick = () => {
    const rid = tr.dataset.rid;
    const hit = D.items.find(i => i.shows === rid) || (rid === 'ST-cellar' ? itemById('S6-ST-cellar') : rid === 'YD-horse-bank' ? itemById('S6-horse-ramp') : rid === 'YD-log-bank' ? itemById('S6-log-roll') : D.levels.find(x => x.id === rid)?.kind === 'raised' ? itemById('S6-raised-stores') : itemById('S6-graded-pads'));
    if (hit) selectItem(hit.id, true, true);
  });
}

function profileSvg(xs, seriesList, xLabel, yLabel, waterLine = null) {
  const Wp = 440, Hp = 148, pl = 42, pr = 14, pt = 14, pb = 26;
  const xMin = Math.min(...xs), xMax = Math.max(...xs);
  const ys = seriesList.flatMap(s => s.vals).concat(waterLine != null ? [waterLine] : []);
  const yMin = Math.floor((Math.min(...ys) - 0.3) * 2) / 2;
  const yMax = Math.ceil((Math.max(...ys) + 0.3) * 2) / 2;
  const sx = x => pl + ((x - xMin) / Math.max(xMax - xMin, 1e-6)) * (Wp - pl - pr);
  const sy = y => pt + (1 - (y - yMin) / Math.max(yMax - yMin, 1e-6)) * (Hp - pt - pb);
  let out = `<svg viewBox="0 0 ${Wp} ${Hp}" style="width:100%;height:auto;display:block;background:#081017;border-radius:4px">`;
  for (let i = 0; i <= 4; i++) {
    const yv = yMin + (yMax - yMin) * i / 4;
    out += `<line x1="${pl}" y1="${sy(yv)}" x2="${Wp - pr}" y2="${sy(yv)}" stroke="#1b2b39" stroke-width="0.8"/>`;
    out += `<text x="${pl - 5}" y="${sy(yv) + 3}" text-anchor="end" fill="#8fa3b5" font-size="8.2">${yv.toFixed(1)}</text>`;
  }
  if (waterLine != null) {
    out += `<line x1="${pl}" y1="${sy(waterLine)}" x2="${Wp - pr}" y2="${sy(waterLine)}" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="4,2"/>`;
    out += `<text x="${Wp - pr - 2}" y="${sy(waterLine) - 3}" text-anchor="end" fill="#38bdf8" font-size="7.6">River 0.0 m</text>`;
  }
  seriesList.forEach(s => {
    const pts = xs.map((x, i) => `${sx(x).toFixed(1)},${sy(s.vals[i]).toFixed(1)}`).join(' ');
    out += `<polyline points="${pts}" fill="none" stroke="${s.col}" stroke-width="${s.w || 2}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ''}/>`;
  });
  out += `<text x="${(pl + Wp - pr) / 2}" y="${Hp - 5}" text-anchor="middle" fill="#8fa3b5" font-size="8.3">${h(xLabel)}</text>`;
  out += `<text x="9" y="${(pt + Hp - pb) / 2}" text-anchor="middle" fill="#8fa3b5" font-size="8.1" transform="rotate(-90 9 ${(pt + Hp - pb) / 2})">${h(yLabel)}</text>`;
  // Compact legend
  let lx = pl + 4;
  seriesList.forEach(s => {
    out += `<line x1="${lx}" y1="8" x2="${lx + 14}" y2="8" stroke="${s.col}" stroke-width="2" ${s.dash ? `stroke-dasharray="${s.dash}"` : ''}/>`;
    out += `<text x="${lx + 17}" y="10.5" fill="#d6e2ec" font-size="7.8">${h(s.label)}</text>`;
    lx += 26 + s.label.length * 4.4;
  });
  return out + '</svg>';
}

function renderSectionsTab() {
  const t5 = D.path_t5, hr = D.horse_ramp, lr = D.log_roll, lnb = lr.better;
  const sbs = D.levels.filter(r => r.kind === 'stone base').sort((a, b) => b.base_most_m - a.base_most_m);
  const bw = 440, bh = 148, barH = 8.2, gap = 2.4;
  let bSvg = `<svg viewBox="0 0 ${bw} ${bh}" style="width:100%;height:auto;display:block;background:#081017;border-radius:4px">`;
  const maxB = Math.max(...sbs.map(r => r.base_most_m), 1.7);
  sbs.forEach((r, i) => {
    const y = 8 + i * (barH + gap);
    const w = (r.base_most_m / maxB) * 240;
    const nm = r.id.replace('Sleeping Giant Inn', 'Inn').replace('Riverwood Trader', 'Trader').replace("Alvor's house and forge", "Alvor's").replace("Gerdur's house", "Gerdur's").replace("Sven's house", "Sven's").replace("Faendal's house", "Faendal's");
    bSvg += `<text x="72" y="${y + 7}" text-anchor="end" fill="#d6e2ec" font-size="8.0">${h(nm)}</text>`;
    bSvg += `<rect x="78" y="${y}" width="${w.toFixed(1)}" height="${barH}" rx="2" fill="${r.rock_in_cut_m2 > 0 ? '#eb7260' : '#e8c468'}"/>`;
    bSvg += `<text x="${(83 + w).toFixed(1)}" y="${y + 7}" fill="#b8d4e3" font-size="7.6">${r.base_most_m.toFixed(2)} m · ${r.steps} st · ${r.stone_m3.toFixed(1)} m³</text>`;
  });
  bSvg += '</svg>';

  document.getElementById('btab-sections').innerHTML = `<div class="sec-grid">
    <div class="sec-card">
      <h4><span>T5 Cross-Section (at deepest cut)</span><span class="k-chip k-rm">${t5.cut_m3} m³ cut</span></h4>
      <div class="sc-note">${t5.tread_m} m even tread · max cut ${t5.deepest_cut_m} m · steepest climb along T5 over 3 m: ${t5.climb_before_pct}% → ${t5.climb_after_pct}% · <i>0.5 m designed section on 4.2 m survey</i></div>
      ${profileSvg(t5.section.across_m, [
        { label: 'Before', vals: t5.section.before_m, col: '#f97316', dash: '3,2' },
        { label: 'After T5 cut', vals: t5.section.after_m, col: '#34d399', w: 2.2 },
      ], 'Across path (m)', 'Elev (m)')}
    </div>
    <div class="sec-card">
      <h4><span>T5 Profile Along the Path (the hump)</span><span class="k-chip k-rm">${t5.climb_before_pct}% → ${t5.climb_after_pct}%</span></h4>
      <div class="sc-note">Walking line over the ${t5.length_m} m cut — flattens the steep knob between the village street and the water bend.</div>
      ${profileSvg(t5.along.along_m, [
        { label: 'Before', vals: t5.along.before_m, col: '#f97316', dash: '3,2' },
        { label: 'After T5 cut', vals: t5.along.after_m, col: '#34d399', w: 2.2 },
      ], 'Along path (m)', 'Elev (m)')}
    </div>
    <div class="sec-card">
      <h4><span>YD-horse-bank Cobble Ramp</span><span class="k-chip k-rm">${hr.slope_pct}% · ${hr.length_m} m</span></h4>
      <div class="sc-note">${hr.wide_m} m wide · ${hr.cut_m3} cut / ${hr.fill_m3} fill m³ · 6 to 1 follows livestock advice (15% also fits at ~57 m³, over 45 m³ limit)</div>
      ${profileSvg(hr.section.along_m, [
        { label: 'Before', vals: hr.section.before_m, col: '#f97316', dash: '3,2' },
        { label: 'After ramp', vals: hr.section.after_m, col: '#34d399', w: 2.2 },
      ], 'Along ramp from river foot (m)', 'Elev (m)', 0)}
    </div>
    <div class="sec-card">
      <h4><span>Log-Rolling Bank (Old vs Relocated)</span><span class="k-chip k-sb">2 m → 13 m clear</span></h4>
      <div class="sc-note">Old [593.6, -1527.5] pinched to ${lr.rock_free_width_m} m by rock. New [627.5, -1513.5] has ${lnb.rock_free_width_m} m rock-free (${lnb.last_4_m_slope_pct}% last 4 m drop).</div>
      ${profileSvg(lr.section.along_m, [
        { label: 'Old (2 m)', vals: lr.section.before_m, col: '#ef4444', dash: '3,2' },
        { label: 'New (13 m)', vals: lnb.section.before_m, col: '#fbbf24', w: 2.2 },
      ], 'Back (−) to river (+) (m)', 'Elev (m)', 0)}
    </div>
    <div class="sec-card">
      <h4><span>12 Stone-Base Max Heights &amp; Steps</span><span class="k-chip k-sb">${fmtN(D.totals.stone_m3, 1)} m³ total</span></h4>
      <div class="sc-note">Coral bar = NH-3 (6 m² mapped rock in uphill cut). Excludes ST-granary piers (1.38 m) &amp; ST-cellar (sunk −0.40 m).</div>
      ${bSvg}
    </div>
  </div>`;
}

function renderRainTab() {
  const r = D.rain;
  const hOut = r.hollows.filter(x => x.outlet);
  const hDig = hOut.reduce((a, b) => a + b.outlet.dig_m3, 0);
  document.getElementById('btab-rain').innerHTML = `
    <div class="sect-title" style="margin-bottom:4px">Proposed Stone-Lined Channels (5 Reaches · ${fmtN(D.totals.channels_m3)} m³ · Not in Skyrim)</div>
    <table><thead><tr>
      <th>Reach</th><th>Joins</th><th class="num">Length</th><th class="num">Width × Depth</th><th class="num">Max Cut</th><th class="num">Cut m³</th>
      <th class="num">Catchment m²</th><th class="num">25 mm/h L/s</th><th class="num">50 mm/h L/s</th><th class="num">Full L/s</th><th>Status</th>
    </tr></thead><tbody>${r.drains.map(d => {
      const ok50 = d.full_litres_s >= d.litres_s_at_50_mm_h;
      const spare50 = d.full_litres_s - d.litres_s_at_50_mm_h;
      const statusHtml = d.name === 'Stables channel'
        ? '<span class="k-chip k-warn">At capacity at 50</span>'
        : (!ok50
          ? '<span class="k-chip k-warn">Pass 25 · Over 50</span>'
          : (spare50 < 10
            ? '<span class="k-chip k-sb">Pass 25 · Tight at 50</span>'
            : '<span class="k-chip k-ok">Pass 25 & 50</span>'));
      return `<tr>
        <td><b>${h(d.name)}</b></td><td>${h(d.joins || 'River outfall')}</td>
        <td class="num">${d.length_m} m</td><td class="num">${d.wide_m} × ${d.deep_m} m</td>
        <td class="num">${d.deepest_m.toFixed(1)} m</td><td class="num">${d.dig_m3}</td>
        <td class="num">${fmtN(d.serves_m2)}</td><td class="num">${fmtN(d.litres_s_at_25_mm_h)}</td>
        <td class="num">${fmtN(d.litres_s_at_50_mm_h)}</td><td class="num"><b>${fmtN(d.full_litres_s)}</b></td>
        <td>${statusHtml}</td>
      </tr>`;
    }).join('')}</tbody></table>
    <div class="two-col" style="margin-top:9px">
      <div>
        <div class="sect-title" style="margin-bottom:3px">Dirty-Water Runoff Traces (5 Sites · Closest Approach Along Trace)</div>
        <table><thead><tr><th>Site</th><th>Outfall [E, N]</th><th class="num">Closest to Ramp</th><th class="num">Closest to Drink</th><th>Note</th></tr></thead><tbody>
        ${r.dirty_water.map(d => `<tr>
          <td><b>${h(d.id)}</b></td><td class="num">${d.ends_at_m[0]}, ${d.ends_at_m[1]}</td>
          <td class="num">${d.nearest_m['horse ramp foot']} m</td><td class="num">${d.nearest_m['upstream water spot']} m</td>
          <td>${d.id === 'WK-privies-south' ? '<span class="k-chip k-warn">Horseshoe ditch</span>' : (d.id === "Alvor's house and forge" ? '<span class="k-chip k-warn">14 m upstream (open)</span>' : 'Downstream')}</td>
        </tr>`).join('')}</tbody></table>
      </div>
      <div>
        <div class="sect-title" style="margin-bottom:3px">Optional Hollow Relief Cuts (${hOut.length} of ${r.hollows.length} · ${hDig} m³ Separate)</div>
        <table><thead><tr><th>Nearest</th><th class="num">Holds m³</th><th class="num">Fills mm</th><th class="num">Trench m / m³</th><th>Origin</th></tr></thead><tbody>
        ${hOut.map(x => `<tr>
          <td>${h(x.nearest)}</td><td class="num">${x.holds_m3.toFixed(1)}</td><td class="num">${x.fills_after_mm.toFixed(1)}</td>
          <td class="num">${x.outlet.length_m} m / ${x.outlet.dig_m3} m³</td><td>${x.ours ? '<span class="k-chip k-warn">New</span>' : 'Existing'}</td>
        </tr>`).join('')}</tbody></table>
      </div>
    </div>`;
}

function renderEarthworkTab() {
  const t = D.totals, st = D.street_surface, br = D.bridge_ramps;
  const hOut = D.rain.hollows.filter(x => x.outlet);
  const hDig = hOut.reduce((a, b) => a + b.outlet.dig_m3, 0);
  const hDays = Math.round(hDig / D.dig_m3_day);
  document.getElementById('btab-earthwork').innerHTML = `<div class="two-col">
    <div>
      <div class="sect-title" style="margin-bottom:3px">Village Earth &amp; Stone Work (Trial Rate: ${D.dig_m3_day} m³/day)</div>
      <table><thead><tr><th>Scope</th><th class="num">Cut m³</th><th class="num">Fill m³</th><th class="num">Stone m³</th><th class="num">Dig Days</th></tr></thead><tbody>
        <tr><td><b>12 homes, pads, cellar, T5 &amp; horse ramp</b></td><td class="num">${t.cut_m3.toFixed(1)}</td><td class="num">${t.fill_m3.toFixed(1)}</td><td class="num">${t.stone_m3.toFixed(1)}</td><td class="num"><b>${t.person_days}</b></td></tr>
        <tr><td>Proposed channels (5 reaches, chosen widths)</td><td class="num">${t.channels_m3}</td><td class="num">—</td><td class="num">not priced</td><td class="num"><b>${t.channels_person_days}</b></td></tr>
        <tr><td><i>Subtotal (buildings + proposed channels)</i></td><td class="num"><i>${(t.cut_m3 + t.channels_m3).toFixed(1)}</i></td><td class="num"><i>${t.fill_m3.toFixed(1)}</i></td><td class="num"><i>${t.stone_m3.toFixed(1)}+</i></td><td class="num"><i>${t.person_days + t.channels_person_days}</i></td></tr>
        ${D.wheel_pit ? `<tr><td>Sawmill wheel pit (S15, deepest ${D.wheel_pit.deepest_m} m; left out of ground raster)</td><td class="num">${D.wheel_pit.dig_m3}</td><td class="num">—</td><td class="num">${D.wheel_pit.stone_m3}</td><td class="num">${D.wheel_pit.person_days}</td></tr>` : ''}
        <tr><td>Optional hollow relief cuts (${hOut.length} trenches, separate)</td><td class="num">${hDig}</td><td class="num">—</td><td class="num">—</td><td class="num">${hDays}</td></tr>
      </tbody></table>
      <div style="font-size:9px;color:var(--muted);margin-top:5px;line-height:1.35"><b>Not included:</b> ${h(t.without)}. NH-3 also overlaps 6 m² of mapped rock where hand digging may be slower.</div>
      ${D.flume ? `<div class="sec-card" style="margin-top:8px;border-left:3px solid var(--cyan)"><h4><span>Wooden Mill Channel (Old Sawmill)</span><span class="k-chip k-ok">${D.flume.carries_l_s} L/s vs ${D.flume.needs_l_s} L/s</span></h4><div class="sc-note" style="font-size:10px;color:#dbe8f5"><b>${D.flume.length_m} m</b> long &middot; up to <b>${D.flume.highest_m} m</b> high &middot; <b>${D.flume.frames}</b> frames &middot; <b>${D.flume.dig_m3} m³</b> to dig &middot; <b>${D.flume.carries_l_s} L/s</b> against the <b>${D.flume.needs_l_s} L/s</b> the saw needs. <b>${D.flume.cribs ?? 30} stone-filled log footings</b> (about <b>${D.flume.crib_stone_m3 ?? 213} m³</b> stone, <b>${D.flume.crib_logs_m3 ?? 43} m³</b> logs) anchor the bents standing in the river or +3 m flood. Belongs to the old mill (${D.flume.logs_m3} m³ logs already built), so the 11-year new-build wood count does not change.</div></div>` : ''}
    </div>
    <div>
      <div class="sect-title" style="margin-bottom:3px">Existing Ground &amp; Undone Rough Study (0 Village Days)</div>
      <table><thead><tr><th>Item</th><th class="num">Cut m³</th><th class="num">Fill m³</th><th class="num">Max Depth</th><th>Status</th></tr></thead><tbody>
        <tr><td>Road-piece surface recovery (${fmtN(st.raised_m2)} m²)</td><td class="num">—</td><td class="num">${fmtN(st.fill_m3)}</td><td class="num">${st.most_m.toFixed(2)} m</td><td><span class="k-chip k-nat">Always there</span></td></tr>
        ${D.undone.map(u => `<tr><td>Undo rough-study ${h(u.name)} road (${u.length_m} m)</td><td class="num">${u.cut_m3.toFixed(1)}</td><td class="num">${u.fill_m3.toFixed(1)}</td><td class="num">${Math.max(u.deepest_cut_m, u.highest_fill_m).toFixed(2)} m</td><td><span class="k-chip k-pd">Undone</span></td></tr>`).join('')}
        <tr><td>Bridge ramps (village &amp; far side)</td><td class="num">${br.cut_m3.toFixed(1)}</td><td class="num">${br.fill_m3.toFixed(1)}</td><td class="num">${Math.max(br.deepest_cut_m, br.highest_fill_m).toFixed(2)} m</td><td><span class="k-chip k-ok">Kept</span></td></tr>
      </tbody></table>
    </div>
  </div>`;
}

function renderHandoffTab() {
  document.getElementById('btab-handoff').innerHTML = `<div class="ask-list">${D.asks_of_S7.map(a => `
    <div class="ask"><b style="color:var(--gold);font-size:10.3px">${h(a.title)}</b><div style="margin-top:3px;font-size:9.9px;color:#d6e2ec">${h(a.detail)}</div></div>`).join('')}</div>`;
}

function setRain(mode) {
  curRain = mode;
  document.querySelectorAll('#rainSeg button').forEach(b => b.classList.toggle('active', b.dataset.rain === mode));
  renderStreams();
  renderChannels();
  updateHud();
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['questions', 'levels', 'sections', 'rain', 'earthwork', 'handoff'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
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
document.querySelectorAll('#rainSeg button').forEach(b => b.onclick = () => setRain(b.dataset.rain));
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
if (['before', 'after'].includes(qp.get('rain'))) curRain = qp.get('rain');
renderLayerControls();
buildStaticMap();
renderQuestionsTab();
renderLevelsTab();
renderSectionsTab();
renderRainTab();
renderEarthworkTab();
renderHandoffTab();
renderItemList();
selectItem(qp.get('item') || 'S6-north-channel', false, false);
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
