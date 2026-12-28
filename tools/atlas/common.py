"""Shared loaders, raster generators, and visual styles for Riverwood Atlas sheets (S1, S2, ...).

Keeps every sheet visually unified and strictly data-driven at build time.
"""
from __future__ import annotations

import base64
import io
import json
import re
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.atlas import ledger  # noqa: E402

DATA_DIR = ROOT / "pipeline/cities/riverwood/atlas/data"
ATLAS_DIR = ROOT / "cities/riverwood/atlas"
SHEETS_DIR = ROOT / "pipeline/cities/riverwood/atlas/sheets"

# Sheet navigation links shared across every sheet header
SHEET_NAV = [
    ("S0", "Why It Exists", "S0.html"),
    ("S1", "S1 · Land & Water", "S1.html"),
    ("S2", "S2 · People & Work", "S2.html"),
    ("S3", "S3 · Movement", "S3.html"),
    ("S4", "S4 · Plots & Buildings", "S4.html"),
    ("S5", "S5 · Boundaries & Gates", "S5.html"),
    ("S6", "S6 · Shaping the Ground", "S6.html"),
    ("S7", "S7 · Buildings & Street", "S7.html"),
    ("S8", "S8 · Services", "S8.html"),
    ("S9", "S9 · Goods & Stores", "S9.html"),
    ("S10", "S10 · Day & Year", "S10.html"),
    ("S11", "S11 · Belief & Custom", "S11.html"),
    ("S12", "S12 · Buildings Drawn", "S12.html"),
    ("S13", "S13 · The Look", "S13.html"),
    ("S14", "S14 · Whole Ground", "S14.html"),
    ("S15", "S15 · Shots Drawn", "S15.html"),
    ("S16", "S16 · Does It Fit?", "S16.html"),
]


def sheet_status(active_id: str) -> str:
    """Read a sheet's status string from cities/riverwood/atlas/sheets.yaml."""
    sheets_meta = yaml.safe_load((ATLAS_DIR / "sheets.yaml").read_text(encoding="utf-8")).get("sheets", [])
    return next((str(x.get("status", "drafted")) for x in sheets_meta if x.get("id") == active_id), "drafted")


def sheet_status_label(active_id: str) -> str:
    """Human-readable label for the sheet header pill, derived from sheets.yaml."""
    st = sheet_status(active_id)
    if st == "approved_by_user":
        return "Approved"
    return st.replace("_", " ").capitalize()


def sheet_nav_html(active_id: str) -> str:
    links = []
    for sid, label, href in SHEET_NAV:
        cls = "snav active" if sid == active_id else "snav"
        links.append(f'<a class="{cls}" href="{href}">{label}</a>')
    enable_map_labels = "false" if active_id == "S12" else "true"
    helper_js = f"""<script>(function(){{
try{{
  function scrollNav(){{
    var w=document.querySelector('.snav-wrap'), a=w&&w.querySelector('.snav.active');
    if(!w||!a) return;
    w.scrollLeft=Math.max(0, a.offsetLeft - Math.max(8, (w.clientWidth - a.offsetWidth)/2));
  }}
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', scrollNav);
  else scrollNav();
  window.addEventListener('load', scrollNav);
  window.addEventListener('resize', scrollNav);
  if({enable_map_labels} && typeof MutationObserver!=='undefined'){{
    var busy=false, raf=null;
    function scaleMapLabels(){{
      if(busy) return;
      var svg=document.getElementById('mapSvg'), mw=document.getElementById('mapWrap');
      if(!svg||!mw) return;
      var vbStr=svg.getAttribute('viewBox');
      if(!vbStr) return;
      var vb=vbStr.trim().split(/[\\s,]+/).map(Number);
      if(vb.length!==4||!vb[2]||!isFinite(vb[2])) return;
      var rect=mw.getBoundingClientRect();
      var rw=rect.width||window.innerWidth||900, rh=rect.height||500;
      var pxPerU=rw/vb[2];
      var targetPx=(window.innerWidth&&window.innerWidth<=700)?13:11.5;
      var fs=Math.max(1.8, Math.min(48, targetPx/Math.max(pxPerU, 0.15)));
      var sw=fs*0.28;
      busy=true;
      try{{
        var texts=Array.prototype.slice.call(svg.querySelectorAll('text'));
        var selG=document.getElementById('ly-sel');
        var items=texts.filter(function(t){{ return t.getAttribute('data-fixed')!=='1'; }}).map(function(t, idx){{
          var p=t.getAttribute('data-prio');
          var inSel=selG&&selG.contains(t);
          var prio=(inSel||p==='1')?0:(p==='2'?2:1);
          return {{t:t, prio:prio, idx:idx}};
        }});
        items.sort(function(a,b){{ return a.prio-b.prio || a.idx-b.idx; }});
        var placed=[];
        items.forEach(function(it){{
          var t=it.t;
          if(!t.getAttribute('data-orig-anchor')) t.setAttribute('data-orig-anchor', t.getAttribute('text-anchor')||'start');
          var orig=t.getAttribute('data-orig-anchor');
          t.setAttribute('font-size', fs.toFixed(2));
          if(t.getAttribute('stroke')) t.setAttribute('stroke-width', sw.toFixed(2));
          var x=parseFloat(t.getAttribute('x')), y=parseFloat(t.getAttribute('y'));
          if(!isFinite(x)||!isFinite(y)){{ t.style.display=''; return; }}
          var sx=(x-vb[0])*pxPerU, sy=(y-vb[1])*pxPerU;
          if(sx<-40||sx>rw+40||sy<-20||sy>rh+20){{ t.style.display='none'; return; }}
          if(it.prio===2 && pxPerU<3.5){{ t.style.display='none'; return; }}
          var txt=(t.textContent||'').trim();
          var tw=Math.max(24, txt.length*targetPx*0.56);
          var th=targetPx*1.25;
          var anc=orig;
          if(orig==='middle'){{
            if(sx+tw/2>rw-6) anc='end';
            else if(sx-tw/2<6) anc='start';
          }}
          t.setAttribute('text-anchor', anc);
          var bx0=anc==='end'?sx-tw:(anc==='middle'?sx-tw/2:sx);
          var bx1=bx0+tw, by0=sy-th*0.8, by1=sy+th*0.25;
          var hit=false;
          if(it.prio>0){{
            for(var i=0;i<placed.length;i++){{
              var q=placed[i];
              if(!(bx1+3<q[0]||bx0-3>q[2]||by1+2<q[1]||by0-2>q[3])){{ hit=true; break; }}
            }}
          }}
          if(hit){{ t.style.display='none'; }}
          else{{ t.style.display=''; placed.push([bx0,by0,bx1,by1]); }}
        }});
      }} finally {{ busy=false; }}
    }}
    function sched(){{ if(raf) cancelAnimationFrame(raf); raf=requestAnimationFrame(scaleMapLabels); }}
    function wire(){{
      var svg=document.getElementById('mapSvg');
      if(!svg) return;
      var obs=new MutationObserver(function(muts){{
        if(busy) return;
        for(var i=0;i<muts.length;i++){{
          var m=muts[i];
          if(m.type==='childList' || (m.type==='attributes'&&m.attributeName==='viewBox')){{ sched(); return; }}
        }}
      }});
      obs.observe(svg, {{attributes:true, attributeFilter:['viewBox'], childList:true, subtree:true}});
      setTimeout(scaleMapLabels, 80);
      setTimeout(scaleMapLabels, 300);
      window.addEventListener('resize', sched);
    }}
    if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', wire);
    else wire();
  }}
}}catch(e){{}}
}})();</script>"""
    return '<nav class="snav-wrap" title="Switch atlas sheet">' + "".join(links) + "</nav>" + helper_js


def png_b64(arr: np.ndarray, mode: str = "RGBA") -> str:
    buf = io.BytesIO()
    Image.fromarray(arr, mode=mode).save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def make_hillshade_png(z: np.ndarray, sc: np.ndarray, step: float) -> str:
    """NW-lit terrain hillshade tinted by elevation, with water softly separated."""
    dy, dx = np.gradient(z, step)
    nx, ny, nz = -dx, dy, np.ones_like(z)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
    az, el = math.radians(315.0), math.radians(36.0)
    lx = math.sin(az) * math.cos(el)
    ly = math.cos(az) * math.cos(el)
    lz = math.sin(el)
    shade = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    shade = 0.28 + 0.72 * shade

    z_dry = z[sc != 255]
    z0, z1 = float(np.percentile(z_dry, 2)), float(np.percentile(z_dry, 98))
    t = np.clip((z - z0) / max(z1 - z0, 1.0), 0.0, 1.0)

    stops = np.array([0.0, 0.22, 0.52, 0.78, 1.0])
    r_c = np.interp(t, stops, [66, 78, 86, 108, 146])
    g_c = np.interp(t, stops, [84, 92, 89, 106, 142])
    b_c = np.interp(t, stops, [68, 72, 74, 98, 138])

    rgb = np.stack([r_c * shade, g_c * shade, b_c * shade], axis=-1)
    rgb[sc == 255] = [34, 72, 90]
    out = np.clip(rgb, 0, 255).astype(np.uint8)
    return png_b64(out, mode="RGB")


def make_slope_png(sc: np.ndarray) -> str:
    """RGBA overlay matching land.json slope_class.png bands."""
    rgba = np.zeros((*sc.shape, 4), dtype=np.uint8)
    palette = {
        0: (78, 186, 128, 145),   # <5% flat bench
        1: (132, 204, 114, 135),  # 5-7.5% cartable
        2: (224, 198, 92, 135),   # 7.5-15% moderate
        3: (228, 138, 66, 140),   # 15-30% steep
        4: (206, 86, 72, 145),    # 30-60% very steep
        5: (146, 52, 66, 155),    # >60% cliff
    }
    for k, col in palette.items():
        rgba[sc == k] = col
    return png_b64(rgba, mode="RGBA")


def make_winter_sun_png(sun_u8: np.ndarray) -> str:
    """Midwinter 3D direct sun-hours raster at 45 deg north (value / 25 = hours)."""
    hours = sun_u8.astype(np.float64) / 25.0
    rgba = np.zeros((*hours.shape, 4), dtype=np.uint8)
    rgba[hours == 0.0] = (24, 42, 86, 178)
    rgba[(hours > 0.0) & (hours < 1.0)] = (74, 108, 152, 148)
    rgba[(hours >= 1.0) & (hours < 2.5)] = (208, 184, 108, 148)
    rgba[(hours >= 2.5) & (hours < 4.5)] = (245, 180, 56, 175)
    rgba[hours >= 4.5] = (255, 224, 118, 182)
    return png_b64(rgba, mode="RGBA")


def make_flood_png(flood_u8: np.ndarray) -> str:
    """Stepped whole-metre flood envelopes (+1 m to +4 m, value // 50 = metres)."""
    lvl = flood_u8 // 50
    rgba = np.zeros((*lvl.shape, 4), dtype=np.uint8)
    rgba[lvl == 1] = (120, 232, 245, 205)
    rgba[lvl == 2] = (44, 166, 240, 212)
    rgba[lvl == 3] = (116, 118, 236, 208)
    rgba[lvl >= 4] = (224, 96, 164, 208)
    return png_b64(rgba, mode="RGBA")


def make_flood_band_pngs(flood_u8: np.ndarray) -> dict[str, str]:
    """Individual RGBA PNG overlays keyed '1'..'4' matching make_flood_png colours."""
    lvl = flood_u8 // 50
    palette = {
        "1": (lvl == 1, (120, 232, 245, 205)),
        "2": (lvl == 2, (44, 166, 240, 212)),
        "3": (lvl == 3, (116, 118, 236, 208)),
        "4": (lvl >= 4, (224, 96, 164, 208)),
    }
    out: dict[str, str] = {}
    for k, (mask, col) in palette.items():
        rgba = np.zeros((*lvl.shape, 4), dtype=np.uint8)
        rgba[mask] = col
        out[k] = png_b64(rgba, mode="RGBA")
    return out


def make_rock_png(rk: np.ndarray) -> str:
    rgba = np.zeros((*rk.shape, 4), dtype=np.uint8)
    rgba[rk] = (214, 114, 92, 92)
    return png_b64(rgba, mode="RGBA")


def make_winter_png(z: np.ndarray, sc: np.ndarray) -> str:
    """Visual snow overlay proxy (labelled as seasonal visualization, not measured snowpack)."""
    rgba = np.zeros((*z.shape, 4), dtype=np.uint8)
    dry = sc != 255
    snow_alpha = np.clip((z - 12.0) / 60.0 * 145.0, 28.0, 165.0).astype(np.uint8)
    rgba[dry, 0] = 224
    rgba[dry, 1] = 236
    rgba[dry, 2] = 248
    rgba[dry, 3] = snow_alpha[dry]
    rgba[sc == 255] = (176, 218, 240, 110)
    return png_b64(rgba, mode="RGBA")


def collect_used_claims(items: list[dict], claims_map: dict, old_claims: set[str]) -> dict[str, dict]:
    """Extract only claim cards referenced by a sheet's items (compact offline payload)."""
    used: dict[str, dict] = {}
    for it in items:
        for src in it.get("sources") or []:
            if src in claims_map and src not in used:
                c = claims_map[src]
                used[src] = {
                    "id": c["id"],
                    "tier": c["tier"],
                    "verified": bool(c.get("verified")),
                    "replaced": src in old_claims,
                    "statement": c.get("statement", ""),
                    "sources": c.get("sources", []),
                }
    return used


def load_base_atlas_data() -> dict:
    """Load shared Riverwood DEM, rasters, facts, landmarks, contours, and claims ledger."""
    land = json.loads((DATA_DIR / "land.json").read_text(encoding="utf-8"))
    facts = json.loads((DATA_DIR / "facts.json").read_text(encoding="utf-8"))
    sheets_yaml = yaml.safe_load((ATLAS_DIR / "sheets.yaml").read_text(encoding="utf-8"))
    claims_map, old_claims = ledger(ROOT / "cities/riverwood/claims.jsonl")

    w = land["window"]
    step = float(w["step_m"])
    code = np.asarray(Image.open(DATA_DIR / "ground_16bit.png"), dtype=np.float64)
    z = land["ground"]["low"] + code / 65535.0 * (land["ground"]["high"] - land["ground"]["low"])
    sc = np.asarray(Image.open(DATA_DIR / "slope_class.png"), dtype=np.uint8)
    rk = np.asarray(Image.open(DATA_DIR / "rock.png"), dtype=np.uint8) > 0
    sun_u8 = np.asarray(Image.open(DATA_DIR / "sun_hours.png"), dtype=np.uint8)
    flood_u8 = np.asarray(Image.open(DATA_DIR / "flood_m.png"), dtype=np.uint8)

    ws45 = facts["winter_sun"]["45 north"]
    ws60 = facts["winter_sun"]["60 north"]
    fl_facts = facts["flood"]
    vw_facts = facts["views"]

    falls_by_name = {f["name"]: f for f in land["water"]["falls"]}
    fall_markers = []
    for key_lbl, short_name in [
        ("Upper fall lip", "upper"),
        ("Middle fall lip", "middle"),
        ("Lower fall lip", "lower"),
    ]:
        tgt = vw_facts["targets"][key_lbl]
        fmeta = falls_by_name[short_name]
        fall_markers.append({
            "name": f"{short_name.capitalize()} fall",
            "at_m": [round(float(tgt["at_m"][0]), 1), round(float(tgt["at_m"][1]), 1)],
            "drop_m": round(float(fmeta["drop_m"]), 1),
            "lip_width_m": round(float(fmeta["lip_width_m"]), 1),
        })

    water_markers = {
        "fill": {"id": "000AAA10", "label": "Bucket fill (000AAA10)", "at_m": [667.5, -1381.2]},
        "pour": {"id": "pour", "label": "Trough pour", "at_m": [746.7, -1543.7]},
    }

    landmarks_out = []
    for r in land["landmarks"]:
        rec = dict(r)
        if "footprint_m" in r:
            p = np.array(r["footprint_m"], dtype=float)
            ii = np.clip(((w["north"] - p[:, 1]) / step).round().astype(int), 0, w["pixels"] - 1)
            jj = np.clip(((p[:, 0] - w["west"]) / step).round().astype(int), 0, w["pixels"] - 1)
            rec["footprint_fall_m"] = round(float(np.ptp(z[ii, jj])), 2)
        i0 = int(np.clip(round((w["north"] - r["at_m"][1]) / step), 0, w["pixels"] - 1))
        j0 = int(np.clip(round((r["at_m"][0] - w["west"]) / step), 0, w["pixels"] - 1))
        rec["dem_z_m"] = round(float(z[i0, j0]), 2)
        nm = r["name"]
        if nm in ws45["midwinter"]["at"]:
            rec["sun45_h"] = ws45["midwinter"]["at"][nm]
            rec["dark45_d"] = ws45["days_a_year_without_sun"][nm]
        if nm in ws60["days_a_year_without_sun"]:
            rec["dark60_d"] = ws60["days_a_year_without_sun"][nm]
        if nm in fl_facts["lowest_ground_under_m"]:
            rec["flood_margin_m"] = fl_facts["lowest_ground_under_m"][nm]
        landmarks_out.append(rec)

    contours_compact = [
        {"z": float(lvl), "major": abs(float(lvl) % 25.0) < 0.01, "lines": segs}
        for lvl, segs in sorted(land["contours_m"].items(), key=lambda kv: float(kv[0]))
    ]

    area_total_ha = round((w["east"] - w["west"]) * (w["north"] - w["south"]) / 10000.0, 1)
    rock_pct = round(100.0 * float(rk.mean()), 1)
    trace_counts = {k: len(v) for k, v in land["traces"]["points"].items()}

    rasters = {
        "hillshade": make_hillshade_png(z, sc, step),
        "slope": make_slope_png(sc),
        "winter_sun": make_winter_sun_png(sun_u8),
        "flood": make_flood_png(flood_u8),
        "rock": make_rock_png(rk),
        "winter": make_winter_png(z, sc),
    }

    return {
        "land": land,
        "facts": facts,
        "sheets_yaml": sheets_yaml,
        "claims_map": claims_map,
        "old_claims": old_claims,
        "z": z,
        "sc": sc,
        "rk": rk,
        "window": w,
        "step": step,
        "area_total_ha": area_total_ha,
        "rock_pct": rock_pct,
        "trace_counts": trace_counts,
        "fall_markers": fall_markers,
        "water_markers": water_markers,
        "landmarks_out": landmarks_out,
        "contours_compact": contours_compact,
        "rasters": rasters,
    }


SHARED_CSS = """
:root{
  --bg:#0b1116;--panel:#101820;--card:#141f29;--border:#243546;
  --gold:#e8c468;--cyan:#5cc8d7;--green:#56c48a;--amber:#e29a4b;--coral:#eb7260;
  --txt:#e9eff5;--muted:#8fa3b5;--serif:Georgia,'Times New Roman',serif;--sans:'Segoe UI',system-ui,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font-family:var(--sans);height:100vh;display:flex;flex-direction:column;overflow:hidden}
header{background:#0d141b;border-bottom:1px solid var(--border);padding:7px 14px;display:flex;justify-content:space-between;align-items:center;gap:8px 12px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:7px 10px;min-width:0;max-width:100%;flex-wrap:wrap;flex:1 1 auto}
.sbadge{background:var(--gold);color:#14120b;font-weight:900;font-size:11px;padding:4px 8px;border-radius:4px;letter-spacing:.08em;flex-shrink:0}
h1{font-family:var(--serif);font-size:17px;font-weight:700;color:#fff;letter-spacing:.01em}
.sub{font-size:10.3px;color:var(--muted)}
.status-pill{display:inline-block;background:#262417;border:1px solid #967c35;color:var(--gold);font-size:9px;font-weight:700;padding:2px 7px;border-radius:99px;margin-left:7px;text-transform:uppercase;letter-spacing:.06em;vertical-align:middle}
.status-pill.ok{background:#153124;border-color:#3c8c67;color:#8be3b5}
.snav-wrap{display:flex;flex-wrap:wrap;background:#0a0f14;border:1px solid var(--border);border-radius:6px;overflow:hidden;max-width:100%;min-width:0}
.snav{text-decoration:none;color:var(--muted);padding:3.5px 7px;font-size:9.3px;font-weight:700;letter-spacing:.02em;white-space:nowrap}
.snav:hover{color:#fff;background:#16222e}
.snav.active{background:#24384a;color:var(--gold)}
.hcontrols{display:flex;gap:6px;align-items:center;flex-wrap:wrap;max-width:100%;min-width:0}
.seg{display:flex;flex-wrap:wrap;background:#0a0f14;border:1px solid var(--border);border-radius:6px;overflow:hidden;max-width:100%}
.seg button{background:none;border:none;color:var(--muted);padding:5px 9px;font-size:10.2px;font-weight:600;cursor:pointer;white-space:nowrap}
.seg button.active{background:#223446;color:var(--gold)}
.vpbtn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:4px 8px;border-radius:5px;font-size:10.2px;cursor:pointer;white-space:nowrap}
.vpbtn:hover{border-color:var(--cyan);color:#fff}

.workspace{flex:1;display:grid;grid-template-columns:255px 1fr 325px;min-height:0;overflow:hidden}
aside{background:var(--panel);border-right:1px solid var(--border);overflow-y:auto;padding:9px 11px;display:flex;flex-direction:column;gap:9px}
aside.right{border-right:none;border-left:1px solid var(--border)}
.sect-title{font-size:9.3px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--gold);margin-bottom:4px;display:flex;justify-content:space-between;align-items:center}
.lrow{display:flex;align-items:center;justify-content:space-between;padding:3px 0;font-size:11px;color:#d6e2ec;cursor:pointer;gap:6px}
.lrow input{accent-color:var(--gold);cursor:pointer}
.lrow .lbl{display:flex;align-items:center;gap:6px;flex:1}
.sw{width:10px;height:10px;border-radius:2px;display:inline-block;flex-shrink:0}
.tag-open{font-size:8.2px;font-weight:800;background:#3a2220;color:#ffb0a3;border:1px solid #99493f;padding:1px 4px;border-radius:3px}
.tag-rough{font-size:8.2px;font-weight:700;background:#26292d;color:#b8c4ce;border:1px dashed #607282;padding:1px 4px;border-radius:3px}
.card{background:var(--card);border:1px solid var(--border);border-radius:7px;padding:8px 9px}
.kpi-grid{display:grid;grid-template-columns:1fr 1fr;gap:5px}
.kpi{background:#0e161d;border:1px solid #1d2b39;border-radius:5px;padding:5px 7px}
.kpi .v{font-size:13.5px;font-weight:800;color:var(--gold)}
.kpi .k{font-size:9.1px;color:var(--muted)}
.slbar{display:flex;align-items:center;gap:6px;font-size:10px;margin:2px 0}
.slbar .barwrap{flex:1;height:6px;background:#0b1116;border-radius:3px;overflow:hidden}
.slbar .bar{height:100%}

.center{display:flex;flex-direction:column;min-height:0;min-width:0;position:relative}
.mapwrap{flex:1;position:relative;overflow:hidden;background:#070c10;cursor:grab;min-height:200px}
.mapwrap:active{cursor:grabbing}
svg#mapSvg{width:100%;height:100%;display:block}
.hud-tl{position:absolute;top:9px;left:9px;background:rgba(11,17,22,.9);border:1px solid var(--border);border-radius:6px;padding:5px 9px;font-size:10.2px;pointer-events:none;max-width:390px}
.hud-tl b{color:var(--gold)}
.hud-bl{position:absolute;bottom:9px;left:9px;background:rgba(11,17,22,.9);border:1px solid var(--border);border-radius:6px;padding:4px 9px;font-size:9.8px;display:flex;align-items:center;gap:12px;pointer-events:none}
.scale-bar{height:6px;border:1.5px solid #e9eff5;border-top:none;min-width:60px}
.hud-br{position:absolute;bottom:9px;right:9px;display:flex;flex-direction:column;gap:4px}
.zbtn{width:27px;height:27px;background:rgba(16,24,32,.92);border:1px solid var(--border);color:#fff;border-radius:5px;cursor:pointer;font-size:14px;font-weight:700}
.zbtn:hover{border-color:var(--gold)}
.compass{position:absolute;top:9px;right:9px;width:34px;height:34px;border-radius:50%;background:rgba(11,17,22,.9);border:1px solid var(--border);display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:8.8px;font-weight:800;color:var(--gold);pointer-events:none}
.season-note{position:absolute;top:49px;right:9px;background:rgba(11,17,22,.9);border:1px solid #355066;border-radius:6px;padding:5px 8px;font-size:9.5px;color:#b8d7e8;max-width:225px;pointer-events:none}

.bottom{height:262px;background:#0e151d;border-top:2px solid var(--border);display:flex;flex-direction:column;flex-shrink:0}
.bottom.tall{height:335px}
.bottom.expanded{height:62vh}
.btabs{display:flex;gap:4px;padding:5px 10px;background:#0a1016;border-bottom:1px solid var(--border);align-items:center;justify-content:space-between;flex-wrap:nowrap}
.btabs .grp{display:flex;gap:4px;flex-wrap:nowrap;overflow-x:auto}
.btab{background:#15202b;border:1px solid var(--border);color:#b7c7d6;padding:4px 8px;border-radius:5px;font-size:10px;font-weight:600;cursor:pointer;white-space:nowrap}
.btab.active{background:#233547;border-color:var(--gold);color:var(--gold)}
.bbody{flex:1;overflow-y:auto;padding:9px 12px}
.hidden{display:none!important}

/* Inspector */
.ifilter{display:flex;gap:4px;flex-wrap:wrap}
.fbtn{background:#15202b;border:1px solid var(--border);color:#c2d0dc;padding:3px 7px;border-radius:4px;font-size:9.8px;cursor:pointer}
.fbtn.active{background:#24384a;border-color:var(--gold);color:var(--gold);font-weight:700}
.ilist{display:flex;flex-direction:column;gap:4px;max-height:245px;overflow-y:auto;padding-right:2px}
.irow{background:#131d27;border:1px solid #1f2e3d;border-radius:5px;padding:5px 8px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:10.6px}
.irow:hover,.irow.sel{border-color:var(--gold);background:#1b2936}
.bchip{font-size:8.2px;font-weight:800;padding:1.5px 5px;border-radius:3px;text-transform:uppercase;flex-shrink:0;white-space:nowrap}
.b-game{background:#193529;color:#8be3b5;border:1px solid #3c8c67}
.b-calculated{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.b-open{background:#3a2220;color:#ffb0a3;border:1px solid #a04d42}
.b-design{background:#2d243b;color:#d6b8ff;border:1px solid #7d5aa8}
.claimbox{background:#0c1319;border:1px solid #203140;border-left:3px solid var(--cyan);border-radius:4px;padding:5px 8px;margin-top:5px;font-size:10px;line-height:1.38}
.claimbox.t4{border-left-color:var(--amber)}
.claimbox .cid{font-weight:800;color:var(--cyan);font-family:Consolas,monospace;font-size:9.5px}
.claimbox.t4 .cid{color:var(--amber)}

table{width:100%;border-collapse:collapse;font-size:10.4px}
th{text-align:left;padding:4px 6px;background:#16222e;color:var(--gold);font-size:9px;text-transform:uppercase;border-bottom:1px solid var(--border);position:sticky;top:0}
td{padding:4px 6px;border-bottom:1px solid #1c2a38;vertical-align:top;line-height:1.32}
.ask-list{display:grid;grid-template-columns:1fr 1fr;gap:7px}
.ask{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--gold);border-radius:5px;padding:7px 9px;font-size:10.6px;line-height:1.38}
.link-chip{display:inline-block;background:#192836;border:1px solid #2f465c;color:#9edcf0;font-size:9px;padding:1px 5px;border-radius:4px;margin:2px 3px 0 0;cursor:pointer;font-family:Consolas,monospace}
.link-chip:hover{border-color:var(--gold);color:var(--gold)}

/* Phone-first rules below 700px: readable text & 44px touch targets on every sheet */
@media (max-width: 700px){
  body{height:auto!important;min-height:100vh!important;overflow-y:auto!important;overflow-x:hidden!important;font-size:15px!important}
  header{padding:10px!important;gap:8px!important}
  .brand{gap:8px!important;width:100%!important}
  h1{font-size:20px!important;line-height:1.25!important}
  h2{font-size:18px!important;line-height:1.25!important}
  .workspace{display:flex!important;flex-direction:column!important;overflow:visible!important;min-height:0!important}
  .workspace > .center,.workspace > main.center{order:1!important}
  .workspace > aside.right{order:2!important}
  .workspace > aside.left{order:3!important}
  aside,aside.right{width:100%!important;max-width:100%!important;border-right:none!important;border-left:none!important;border-bottom:1px solid var(--border)!important;overflow:visible!important;padding:12px!important}
  .center{overflow:visible!important;width:100%!important}
  .mapwrap{min-height:320px!important;height:52vh!important}
  .bottom,.bottom.tall{height:auto!important;min-height:240px!important}
  .bbody{overflow-x:auto!important;padding:10px!important}
  .btabs{flex-wrap:wrap!important;gap:6px!important;padding:8px!important}
  .btabs .grp{flex-wrap:wrap!important;overflow-x:visible!important;gap:6px!important}
  .snav-wrap{flex-wrap:nowrap!important;overflow-x:auto!important;width:100%!important;border-radius:6px;-webkit-overflow-scrolling:touch;gap:4px!important;padding:4px!important}
  .snav{flex:0 0 auto!important;white-space:nowrap!important;border-radius:4px!important}
  .hcontrols,.seg,.ifilter{flex-wrap:wrap!important;gap:6px!important}
  .ask-list,.kpi-grid{grid-template-columns:1fr!important;gap:8px!important}
  .ilist,.slist{max-height:360px!important}
  body,p,li,td,.card,.ask,.meta-box,.lim-box,.alert-box,.ok-box,.claimbox,.irow,.nrow,.scard,.srow,.lrow,.find-card,.story-box,.intro,.item-card,.pcard,.rcard,.ocard,.ccard,.hcard,.gcard,.secard,.tcard,.kc-card,.fl-card,.open-box,.open-card .build,.beat p,.cue,.lstep,.elev-card,.sketch-card{font-size:15px!important;line-height:1.45!important}
  .sub,.sect-title,th,.kpi .k,.vkpi .k,.bchip,.b-chip,.bchip-g,.mpill,.tag-open,.tag-rough,.status-pill,.sbadge,.sid-badge,.hud-tl,.hud-bl,.season-note,.mini-cap,.pic-head,.scard-sub,.scard-name,.subj-row,.link-chip,.slbar,.area,.srow .area,.sm,.k-chip,.l-chip,.o-chip,.p-chip,.c-tag,.h-chip,.opt-chip,.opt-note,.exag-badge,.map-note-pill,.sc-note,.sec-card .sc-note,.sec-side,.sec-sub,.v-kicker,.v-note,.badge,.bar-axis,.bar-seg,.beat .bn,.big-seg,.brow,.cap-card .lbl,.ccard .cm,.chk-note,.clock-time,.cue .cm,.cue .cn,.elev-card .em,.fill-bar,.fire-list,.gcell,.gcmp-meta,.grp-title,.hr-row,.ist,.ist b,.leg-tx span,.leg-tx strong,.legend-bar,.legend-row,.lstep .sm,.lstep .sn,.matrix-wrap td,.matrix-wrap th,.nb-item,.nnum,.not-placed,.ocard .om,.ov-cap .quote,.ov-cap .top,.rcard .cnt,.sketch-card .sn,.smeta,.stage-title .id,.swbox .hx,.swbox .lbl,.thick-key,.beat h4,.ccard h4,.cue h4,.elev-card h4,.gcard h4,.hcard h4,.item-card h5,.lstep h4,.rcard h4,.scard h4,.sec-card h4,.secard h4,.sketch-card h4,.tcard h3,[style*="font-size:7"],[style*="font-size:8"],[style*="font-size:9"],[style*="font-size:10"],[style*="font-size:11"],[style*="font-size:12"],[style*="font-size: 7"],[style*="font-size: 8"],[style*="font-size: 9"],[style*="font-size: 10"],[style*="font-size: 11"],[style*="font-size: 12"]{font-size:13px!important;line-height:1.35!important}
  .kpi .v,.vkpi .v{font-size:18px!important}
  .hud-tl{max-width:calc(100% - 56px)!important}
  .season-note{max-width:calc(100% - 18px)!important}
  button,.seg button,.mob-seg button,.mini-btns button,.vpbtn,.btab,.fbtn,.ifilter .fbtn,.zbtn,.snav,.exp-btn,.toggle-btn,.meta-btn,.sec-btn{min-height:44px!important;min-width:44px!important;padding:8px 12px!important;font-size:14px!important;display:inline-flex!important;align-items:center!important;justify-content:center!important}
  label.lrow,.irow,.scard,.nrow,.srow{min-height:44px!important;padding:8px 10px!important}
  table{display:block!important;overflow-x:auto!important;max-width:100%!important}
  th,td{padding:8px 10px!important}
}
"""


def card_answers(questions: list, items: list) -> list:
    """Answer each question from the cards it points to, so an answer can't fall behind its card."""
    by = {i["id"]: i for i in items}
    out = []
    for q in questions:
        cards = [by[k] for k in q["items"] if k in by]
        out.append(dict(q, status=cards[0]["basis"] if cards else q["status"], answer=" ".join(f"{i['name']}: {re.split(r'(?<=[.?!]) ', i['why'].strip())[0]}" for i in cards[:4]), items=[i["id"] for i in cards]))
    return out
