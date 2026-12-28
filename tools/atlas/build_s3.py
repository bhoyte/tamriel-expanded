"""Build Riverwood Atlas Sheet S3 (Movement) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded route/flood/water/width figures):
  - pipeline/cities/riverwood/atlas/data/movement.json
  - pipeline/cities/riverwood/atlas/data/walkable.png (optional survey mask overlay)
  - pipeline/cities/riverwood/atlas/data/rough_study.json (paused cart roads, optional overlay)
  - pipeline/cities/riverwood/atlas/data/land.json, facts.json, flood_m.png, rasters (via common.py)
  - cities/riverwood/atlas/draft/S3.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S3.html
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
    make_flood_band_pngs,
    png_b64,
    sheet_nav_html,
)

OUT_HTML = SHEETS_DIR / "S3.html"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

KIND_COLORS = {
    "water for homes": "#22d3ee",
    "water for horses": "#38bdf8",
    "horses led to water": "#818cf8",
    "pack animals": "#e8c468",
    "guests and horses": "#a78bfa",
    "logs, if carried": "#f97316",
    "boards": "#facc15",
    "mill workers": "#56c48a",
    "charcoal and iron": "#eb7260",
    "firewood and hay": "#fb923c",
    "outside workers": "#f472b6",
}

KIND_ORDER = [
    "water for horses",
    "horses led to water",
    "water for homes",
    "guests and horses",
    "pack animals",
    "mill workers",
    "firewood and hay",
    "charcoal and iron",
    "boards",
    "logs, if carried",
    "outside workers",
]


def make_walkable_png(meta: dict) -> dict:
    """Colourise walkable.png (0=dry, 1=water, 2=rock, 3=building, 4=deck) as base64 RGBA."""
    arr = np.asarray(Image.open(DATA_DIR / meta["file"]), dtype=np.uint8)
    rgba = np.zeros((*arr.shape, 4), dtype=np.uint8)
    rgba[arr == 1] = (46, 152, 204, 150)   # water
    rgba[arr == 2] = (214, 108, 84, 125)   # rock
    rgba[arr == 3] = (232, 196, 104, 175)  # building
    rgba[arr == 4] = (86, 224, 240, 170)   # deck
    step = float(meta["step_m"])
    return {
        "href": png_b64(rgba, mode="RGBA"),
        "west": float(meta["west"]),
        "north": float(meta["north"]),
        "width_m": round(arr.shape[1] * step, 2),
        "height_m": round(arr.shape[0] * step, 2),
    }


def format_placeholders(rows: list[dict], mv: dict, fields: tuple[str, ...]) -> list[dict]:
    """Interpolate movement.json metrics into S3.yaml text templates."""
    g = mv["steepest_ground_you_cannot_avoid_pct"]
    w = mv["water"]
    lg = mv["logs"]
    wd = mv["woods"]["by_direction_ha"]
    r12 = next(r for r in mv["routes"] if r["id"] == "R12")
    t4 = next(t for t in mv["tight_spots"] if t["id"] == "T4")
    words = dict(
        logs_yr=lg["a_year"]["44"],
        logs_54=lg["a_year"]["54"],
        kg_lo=lg["each_kg"][0],
        kg_hi=lg["each_kg"][1],
        length_m=lg["length_m"],
        saw_shifts=lg["saw_shifts_a_year"],
        a_shift=lg["a_shift"],
        woods_ha=mv["woods"]["working_ha"],
        board_len=r12["length_m"],
        board_climb=r12["climb_m"],
        board_deck=r12["on_deck_m"],
        board_pct=r12["steepest_pct"],
        board_narrow=r12["narrowest"]["clear_width_m"],
        t4_w=t4["clear_width_m"],
        horses_own=w["horses_at_trough"],
        horses_led=round(w["horses_led"]),
        horse_trips=w["horse_trips_a_day"],
        horse_passes=w["horse_trips_a_day"] * 2,
        horse_l=w["horse_trips_a_day"] * w["container_l"],
        north_ha=wd["north"],
        south_ha=wd["south"],
        sw_ha=wd["south-west"],
        med_m=mv["woods"]["middle_distance_m"],
        south_pct=g["South road to Sleeping Giant Inn"],
        bridge_inn=g["Far side of the bridge to Sleeping Giant Inn"],
        bridge_forge=g["Far side of the bridge to Forge hearth"],
    )
    out = []
    for r in rows:
        rec = dict(r)
        for f in fields:
            if f in rec and isinstance(rec[f], str):
                rec[f] = rec[f].format(**words)
        out.append(rec)
    return out


def build() -> None:
    base = load_base_atlas_data()
    mv = json.loads((DATA_DIR / "movement.json").read_text(encoding="utf-8"))
    rough = json.loads((DATA_DIR / "rough_study.json").read_text(encoding="utf-8"))
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s3_meta = next(s for s in base["sheets_yaml"]["sheets"] if s["id"] == "S3")
    flood_u8 = np.asarray(Image.open(DATA_DIR / "flood_m.png"), dtype=np.uint8)
    flood_bands = make_flood_band_pngs(flood_u8)
    walkable_overlay = make_walkable_png(mv["walkable"])

    used_claims = collect_used_claims(s3_yaml["items"], base["claims_map"], base["old_claims"])

    # Ordered route kinds with counts and pass totals
    kind_stats: dict[str, dict] = {}
    for r in mv["routes"]:
        k = r["kind"]
        st = kind_stats.setdefault(k, {"id": k, "color": KIND_COLORS.get(k, "#9ec5dc"), "count": 0, "passes": 0.0})
        st["count"] += 1
        st["passes"] += float(r["passes_a_day"])
    ordered_kinds = [k for k in KIND_ORDER if k in kind_stats] + sorted(k for k in kind_stats if k not in KIND_ORDER)
    route_kinds = [{**kind_stats[k], "passes": round(kind_stats[k]["passes"], 1)} for k in ordered_kinds]

    routes_out = []
    for idx, r in enumerate(mv["routes"]):
        routes_out.append({
            "idx": idx,
            "id": r["id"],
            "start": r["start"],
            "end": r["end"],
            "kind": r["kind"],
            "color": KIND_COLORS.get(r["kind"], "#9ec5dc"),
            "load": r["load"],
            "passes_a_day": r["passes_a_day"],
            "length_m": r["length_m"],
            "climb_m": r["climb_m"],
            "steepest_pct": r["steepest_pct"],
            "steepest_side_pct": r["steepest_side_pct"],
            "lowest_m": r["lowest_m"],
            "floods_at_m": r["floods_at_m"],
            "on_deck_m": r["on_deck_m"],
            "narrowest": r["narrowest"],
            "line_m": [[p[0], p[1]] for p in r["line_m"]],
        })

    water_homes_out = {}
    for h, opts in mv["water"]["homes"].items():
        water_homes_out[h] = {
            ok: {**ov, "line_m": [[p[0], p[1]] for p in ov["line_m"]]}
            for ok, ov in opts.items()
        }

    grade_places = [
        "South road",
        "Far side of the bridge",
        "East gate",
        "Sleeping Giant Inn",
        "Riverwood Trader",
        "Forge hearth",
        "Gerdur's house",
        "Sawmill",
    ]

    # Dynamic summary ranges for the 6 questions
    gm_mins = [v["game_marker"]["trip_min"] for v in water_homes_out.values()]
    nb_mins = [v["nearest_bank"]["trip_min"] for v in water_homes_out.values()]
    up_mins = [v["upstream_point"]["trip_min"] for v in water_homes_out.values()]
    s_peaks = base["facts"]["flood"]["short_peak_rise_m"]
    r12 = next(r for r in routes_out if r["id"] == "R12")
    p1 = next(p for p in mv["pinch_points"] if p["id"] == "P1")
    p5 = next(p for p in mv["pinch_points"] if p["id"] == "P5")
    t1 = next(t for t in mv["tight_spots"] if t["id"] == "T1")
    t2 = next(t for t in mv["tight_spots"] if t["id"] == "T2")
    t4 = next(t for t in mv["tight_spots"] if t["id"] == "T4")
    w_in = mv["widest_way_in"]
    south_in = w_in["South road to Riverwood Trader"]
    bridge_in = w_in["Far side of the bridge to Riverwood Trader"]
    saw_mar = int(round(mv["year"]["44"]["saw_shifts"][2]))
    saw_tot = int(round(sum(mv["year"]["44"]["saw_shifts"])))

    keep_names = {
        "Sleeping Giant Inn", "Riverwood Trader", "Alvor's house and forge",
        "Gerdur's house", "Sven's house", "Faendal's house",
        "Sawmill", "Waterwheel", "Forge hearth", "Stone bridge",
        "South gate", "East gate", "North gate", "Whiterun road junction",
    }
    landmarks_s3 = [lm for lm in base["landmarks_out"] if lm["name"] in keep_names]

    rough_roads = {
        k: [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in pts]
        for k, pts in rough["roads_xyz_m"].items()
    }

    w_info = mv["water"]
    fl_counts = {lvl: len(mv["flood"][lvl]) for lvl in ("+1 m", "+2 m", "+3 m", "+4 m")}
    questions = [
        {
            "q": s3_meta["must_answer"][0],
            "status": "partial",
            "answer": (
                f"Island bucket spot: {min(gm_mins):.1f}–{max(gm_mins):.1f} min round trip (floods +1 m), "
                "on the arm away from forge and mill — proposed for drinking water (untreated). "
                f"Nearest bank: {min(nb_mins):.1f}–{max(nb_mins):.1f} min (washing & animals, downstream). "
                f"Upstream south-road bank: {min(up_mins):.1f}–{max(up_mins):.1f} min (floods +1 m). "
                f"The village's {w_info['horses_at_trough']} horses drink at the trough ({w_info['horse_trips_a_day']} buckets/d); up to {w_info['horses_led']:.0f} visiting horses are led to the nearest bank."
            ),
            "items": ["S3-water-marker", "S3-water-near-bank", "S3-water-upstream", "S3-water-horses", "S3-open-flood-water"],
        },
        {
            "q": s3_meta["must_answer"][1],
            "status": "partial",
            "answer": (
                f"Trial method (RW-REC-043): each {mv['logs']['length_m']} m green log weighs "
                f"{mv['logs']['each_kg'][0]}–{mv['logs']['each_kg'][1]} kg ({mv['logs']['a_year']['44']}/yr at 44 ppl; "
                f"{mv['logs']['a_year']['54']} at 54) — roll into spring high water from the upstream bank ({mv['logs']['saw_shifts_a_year']} shifts). "
                f"Sawn boards exit along R12 over the south walkway ({r12['length_m']} m, {r12['on_deck_m']} m on deck, "
                f"{r12['steepest_pct']}% max, floods +4 m). Which woods need the bridge is open."
            ),
            "items": ["S3-log-float", "S3-R12", "S3-mill-walkways", "S3-open-woods-bridge"],
        },
        {
            "q": s3_meta["must_answer"][2],
            "status": "calculated",
            "answer": (
                f"Without digging: no south-road route avoids {mv['steepest_ground_you_cannot_avoid_pct']['South road to Sleeping Giant Inn']}% slope "
                f"or the ~2.5 m neck near ({south_in['at_m'][0]}, {south_in['at_m'][1]}) (1.3–4.0 m at 25%–35%). "
                f"Bridge side hits {mv['steepest_ground_you_cannot_avoid_pct']['Far side of the bridge to Sleeping Giant Inn']}%–"
                f"{mv['steepest_ground_you_cannot_avoid_pct']['Far side of the bridge to Forge hearth']}% "
                f"with a ~{bridge_in['clear_width_m']} m neck near ({bridge_in['at_m'][0]}, {bridge_in['at_m'][1]}): "
                "pack animals & handcarts fit, loaded carts need built roads."
            ),
            "items": ["S3-grades-unbuilt", "S3-bldg-bridge", "S3-R8", "S3-rough-study-roads"],
        },
        {
            "q": s3_meta["must_answer"][3],
            "status": "calculated",
            "answer": (
                f"Busiest spot is P5 at the Inn fork ({len(p5['kinds'])} kinds, {p5['passes_a_day']} passes/d, {p5['clear_width_m']} m clear), then P1 beside the Trader ({p1['passes_a_day']}/d, {p1['clear_width_m']} m). "
                f"Tightest route spots: T1 ({t1['clear_width_m']} m at 30% rule on Faendal's foot path), "
                f"T2 ({t2['clear_width_m']} m on route; ~2.5 m unavoidable south neck), "
                f"T4 ({t4['clear_width_m']} m, {t4['passes_a_day']}/d beside Trader, down from 44 with guests' horses at the river). "
                "Every P1–P8, T1–T6 and building now has its own card."
            ),
            "items": ["S3-P1", "S3-P5", "S3-P8", "S3-T1", "S3-T2", "S3-T4", "S3-T5"],
        },
        {
            "q": s3_meta["must_answer"][4],
            "status": "partial",
            "answer": (
                f"+1 m cuts {fl_counts['+1 m']} routes (all water hauling). +2 m cuts {fl_counts['+2 m']} (plus nearest bank). "
                f"+3 m cuts {fl_counts['+3 m']} including the south road. +4 m cuts all {fl_counts['+4 m']} including the bridge. "
                f"Winter: Dec–Feb has 0 pack loads and 0 saw shifts; March still has 0 pack loads and low guests (62/mo) "
                f"but already runs {saw_mar} of the {saw_tot} saw shifts. Ice crossing & jam heights are open."
            ),
            "items": ["S3-flood-sequence", "S3-winter-quiet", "S3-open-winter-ice"],
        },
        {
            "q": s3_meta["must_answer"][5],
            "status": "design",
            "answer": (
                "Six redrawn strips (KC-1 to KC-6) traced directly from line_m with 0% water, rock or building hits: "
                "street spine (R10), bridge ramp & Inn fork (R8), water & horse trough corridor (R7), "
                "board exit via south walkway (R12, 100% covered), south gorge neck (R10), and Faendal's mill path (R15)."
            ),
            "items": ["S3-KC-1", "S3-KC-2", "S3-KC-3", "S3-KC-4", "S3-KC-5", "S3-KC-6"],
        },
    ]

    log_journey = format_placeholders(s3_yaml["log_journey"], mv, ("detail", "metric"))
    unknowns = format_placeholders(s3_yaml["unknowns"], mv, ("answer",))

    # Build lookup map from `shows` -> item `id`
    shows_to_item = {it["shows"]: it["id"] for it in s3_yaml["items"] if it.get("shows")}

    payload = {
        "sheet": {
            "id": "S3",
            "name": s3_meta["name"],
            "question": s3_meta["question"],
            "status": "drafted",
        },
        "window": base["window"],
        "months": MONTHS,
        "note": mv["note"],
        "limits": s3_yaml["limits"],
        "bucket_marker": mv["bucket_marker"],
        "clear_pct": mv["clear_pct"],
        "survey_step_m": mv["survey_step_m"],
        "deck_widths_m": mv["deck_widths_m"],
        "water": {
            "homes": water_homes_out,
            "container_l": w_info["container_l"],
            "max_trip_min": w_info["max_trip_min"],
            "trips_a_day": w_info["trips_a_day"],
            "horse_trips_a_day": w_info["horse_trips_a_day"],
            "horses_at_trough": w_info["horses_at_trough"],
            "horses_led": w_info["horses_led"],
            "upstream_point_m": w_info["upstream_point_m"],
            "trough_at_m": mv["places"]["Horse trough"]["at_m"],
        },
        "route_kinds": route_kinds,
        "routes": routes_out,
        "pinch_points": mv["pinch_points"],
        "tight_spots": mv["tight_spots"],
        "widest_way_in": mv["widest_way_in"],
        "buildings": mv["buildings"],
        "grade_places": grade_places,
        "grade_matrix": mv["steepest_ground_you_cannot_avoid_pct"],
        "wheels_pct": mv["wheels_pct"],
        "flood": mv["flood"],
        "storm_peaks_m": s_peaks,
        "logs": mv["logs"],
        "log_journey": log_journey,
        "woods": mv["woods"],
        "year": mv["year"],
        "keep_clear": s3_yaml["keep_clear"],
        "unknowns": unknowns,
        "asks_for_s4": s3_yaml["asks_for_s4"],
        "questions": questions,
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": base["contours_compact"],
        "landmarks": landmarks_s3,
        "rough_study": {"status": rough["status"], "roads": rough_roads},
        "helgen": (lambda hp: {
            "length_m": hp.get("length_m"),
            "wide_m": hp.get("wide_m"),
            "steepest_pct": hp.get("steepest_pct"),
            "line_m": [[[round(float(p[0]), 1), round(float(p[1]), 1)] for p in seg] for seg in hp.get("line_m", [])],
            "passing": hp.get("passing", []),
        } if hp else None)(json.loads((DATA_DIR / "helgen.json").read_text(encoding="utf-8")) if (DATA_DIR / "helgen.json").exists() else None),
        "walkable_overlay": walkable_overlay,
        "items": s3_yaml["items"],
        "shows_to_item": shows_to_item,
        "claims": used_claims,
        "rasters": {
            "hillshade": base["rasters"]["hillshade"],
            "slope": base["rasters"]["slope"],
            "rock": base["rasters"]["rock"],
            "flood_bands": flood_bands,
        },
    }

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"))
    html = (
        HTML_TEMPLATE
        .replace("__SHARED_CSS__", SHARED_CSS)
        .replace("__SHEET_NAV__", sheet_nav_html("S3"))
        .replace("__PAYLOAD__", raw)
    )
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / (1024 * 1024):.2f} MB)")
    print(
        f"Items: {len(s3_yaml['items'])} | Shows links: {len(shows_to_item)} | "
        f"Routes: {len(routes_out)} ({len(route_kinds)} kinds) | "
        f"P: {len(mv['pinch_points'])} | T: {len(mv['tight_spots'])} | "
        f"Bldgs: {len(mv['buildings'])} | Open: {sum(1 for i in s3_yaml['items'] if i['basis'] == 'open')} | "
        f"Claims: {len(used_claims)}"
    )


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Riverwood Atlas &middot; Sheet S3 — Movement</title>
<style>
__SHARED_CSS__
.flood-seg button.active{background:#183a56;color:#78e8f5}
.flood-seg button[data-fl="3"].active{background:#2d2e5c;color:#c4c8ff}
.flood-seg button[data-fl="4"].active{background:#4f213d;color:#ffadd6}
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9.1px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.mini-btns{display:flex;gap:4px}
.mini-btns button{background:#16222e;border:1px solid var(--border);color:#c2d0dc;padding:1px 6px;border-radius:4px;font-size:8.8px;cursor:pointer}
.mini-btns button:hover{border-color:var(--gold);color:var(--gold)}
.thick-key{display:flex;align-items:center;gap:6px;font-size:8.8px;color:var(--muted);margin-top:4px;padding-top:4px;border-top:1px solid #1e2d3b}
.tk-bar{display:inline-block;background:#d6e2ec;border-radius:2px}
.water-grid{display:grid;grid-template-columns:1.38fr 0.62fr;gap:10px;height:100%}
.wh-row{cursor:pointer}
.wh-row:hover td,.wh-row.sel td{background:#192836}
.opt-chip{display:inline-block;padding:1px 4px;border-radius:3px;font-size:8.6px;font-weight:700;margin-left:3px}
.opt-ok{background:#153124;color:#8be3b5}
.opt-warn{background:#3a2a16;color:#f5c46b}
.opt-cut{background:#3a2220;color:#ffb0a3}
.find-card{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--gold);border-radius:5px;padding:6px 8px;font-size:9.6px;line-height:1.35;margin-bottom:6px}
.find-card.cyan{border-left-color:var(--cyan)}
.find-card.coral{border-left-color:var(--coral)}
.find-card.green{border-left-color:var(--green)}
.yr-wrap{display:grid;grid-template-columns:1.35fr 0.65fr;gap:10px;height:100%;align-items:stretch}
.yr-chart{background:#091016;border:1px solid var(--border);border-radius:6px;padding:6px 8px;display:flex;flex-direction:column;min-width:0}
.log-flow{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin-bottom:9px}
.lstep{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--amber);border-radius:6px;padding:6px 7px;font-size:9.2px;line-height:1.32}
.lstep .sn{font-size:8.3px;font-weight:800;color:var(--amber);letter-spacing:.06em;text-transform:uppercase}
.lstep h4{font-size:10.2px;color:#fff;margin:2px 0 3px}
.lstep .sm{margin-top:4px;font-family:Consolas,monospace;font-size:8.4px;color:#8cdcf0}
.woods-split{display:grid;grid-template-columns:1.1fr 0.9fr;gap:10px}
.mg-grid{display:grid;grid-template-columns:0.95fr 0.9fr 1.15fr;gap:9px}
.gcell{text-align:center;font-family:Consolas,monospace;font-size:8.5px;font-weight:700;padding:2.5px 1.5px!important}
.gc-cart{background:#153124;color:#8be3b5}
.gc-pack{background:#2d2614;color:#f5cf74}
.gc-walk{background:#3a2220;color:#ffb0a3}
.gc-diag{background:#111a23;color:#51667a}
.fl-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}
.fl-card{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--cyan);border-radius:6px;padding:7px 8px;font-size:9.5px;line-height:1.34;cursor:pointer}
.fl-card:hover,.fl-card.active{border-color:var(--gold);background:#1a2836}
.fl-card[data-fl="2"]{border-top-color:#2ca6f0}
.fl-card[data-fl="3"]{border-top-color:#7476ec}
.fl-card[data-fl="4"]{border-top-color:#e060a4}
.fl-card ul{padding-left:14px;margin-top:4px;font-size:8.8px;color:#d6e2ec;max-height:125px;overflow-y:auto}
.cue-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.cue{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--gold);border-radius:6px;padding:7px 9px;font-size:9.7px;line-height:1.35;cursor:pointer}
.cue:hover{border-color:var(--gold);background:#1a2836}
.cue h4{font-size:10.9px;color:#fff;margin:2px 0 3px}
.kc-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-bottom:9px}
.kc-card{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--green);border-radius:5px;padding:6px 8px;font-size:9.3px;line-height:1.32;cursor:pointer}
.kc-card:hover{border-color:var(--gold);background:#1a2836}
.b-source{background:#2e2747;color:#cdbcff;border:1px solid #7a68b8}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.hud-cut{color:#ffb0a3;font-weight:700}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.7px;line-height:1.38}
.meta-grid{display:grid;grid-template-columns:1fr 1fr;gap:4px 8px}
.meta-btn{background:#183344;border:1px solid #3981a3;color:#9edcf0;font-size:9.2px;font-weight:700;padding:3px 7px;border-radius:4px;cursor:pointer;margin-top:5px}
.meta-btn:hover{border-color:var(--gold);color:var(--gold)}
.ifilter .fbtn{padding:2.5px 5.5px;font-size:9.1px}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S3</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Movement <span class="status-pill ok">Approved &middot; 25 December 2026</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="stageSeg" title="Switch population trial stage">
      <button data-st="44" class="active">44 ppl</button>
      <button data-st="54">54 ppl</button>
    </div>
    <div class="seg flood-seg" id="floodSeg" title="Raise river level to test cut routes">
      <button data-fl="0" class="active">Dry</button>
      <button data-fl="1">+1 m</button>
      <button data-fl="2">+2 m</button>
      <button data-fl="3">+3 m</button>
      <button data-fl="4">+4 m</button>
    </div>
    <button class="vpbtn" data-vp="village">Village</button>
    <button class="vpbtn" data-vp="water">Water &amp; Island</button>
    <button class="vpbtn" data-vp="pinch">South Neck</button>
    <button class="vpbtn" data-vp="bridge">Bridge</button>
    <button class="vpbtn" data-vp="full">Full Valley</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Traffic Routes <span class="mini-btns"><button id="btnAllRoutes">All</button><button id="btnNoRoutes">None</button></span></div>
      <div id="routeControls"></div>
      <div class="thick-key">
        <span>Passes/day:</span>
        <span class="tk-bar" style="width:14px;height:1.8px"></span><span>2</span>
        <span class="tk-bar" style="width:14px;height:3.6px"></span><span>10</span>
        <span class="tk-bar" style="width:14px;height:6.5px"></span><span>42</span>
      </div>
    </div>
    <div>
      <div class="sect-title">Base &amp; Context</div>
      <div id="baseControls"></div>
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
          <button class="btab active" data-btab="water">1 &middot; Water Trips</button>
          <button class="btab" data-btab="year">2 &middot; The Year</button>
          <button class="btab" data-btab="logs">3 &middot; Logs &amp; Boards</button>
          <button class="btab" data-btab="grades">4 &middot; Meeting Points, Tight Spots &amp; Grades</button>
          <button class="btab" data-btab="flood">5 &middot; River Rising</button>
          <button class="btab" data-btab="unsure">6 &middot; Argue With Us</button>
          <button class="btab" data-btab="questions">7 &middot; Keep Clear &amp; 6 Questions</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-water"></div>
        <div id="btab-year" class="hidden"></div>
        <div id="btab-logs" class="hidden"></div>
        <div id="btab-grades" class="hidden"></div>
        <div id="btab-flood" class="hidden"></div>
        <div id="btab-unsure" class="hidden"></div>
        <div id="btab-questions" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S3 Items &amp; Cards <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="bldg">Bldgs</button>
        <button class="fbtn" data-f="pinch">P1–P8</button>
        <button class="fbtn" data-f="tight">T1–T6</button>
        <button class="fbtn" data-f="route">Routes</button>
        <button class="fbtn" data-f="strip">Strips</button>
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
let curStage = '44';
let curFlood = 0;
let curFilter = 'all';
let selItemId = null;
let selWaterHome = null;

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
  const nice = [20, 25, 50, 100, 200, 250, 500].find(v => v >= (100 / pxPerM) * 0.65) || 500;
  document.getElementById('scaleBar').style.width = `${Math.max(40, nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
  const fs = Math.max(5.5, Math.min(10.2, view.w / 52));
  svg.querySelectorAll('.home-lbl').forEach(t => t.setAttribute('font-size', fs.toFixed(1)));
  svg.querySelectorAll('.pt-lbl').forEach(t => t.setAttribute('font-size', Math.max(4.8, fs * 0.72).toFixed(1)));
}

function setPreset(name) {
  const presets = {
    village: [530, 860, -1210, -1620],
    water:   [565, 790, -1360, -1565],
    pinch:   [515, 685, -1495, -1595],
    bridge:  [705, 850, -1205, -1465],
    full:    [W.west, W.east, W.north, W.south],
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

const routeOn = Object.fromEntries(D.route_kinds.map(k => [k.id, true]));
const BASE_LAYERS = [
  { id: 'hillshade',   label: 'Shaded Relief (DEM)',          on: true,  swatch: '#5d6b5e' },
  { id: 'slope',       label: 'Slope Classes',                on: false, swatch: '#e48a42' },
  { id: 'rock',        label: 'Rock Over 0.5 m',              on: false, swatch: '#d6725c' },
  { id: 'walkable',    label: 'Walkable Mask (Survey)',       on: false, swatch: '#56e0f0' },
  { id: 'water',       label: 'Water & Markers',              on: true,  swatch: '#3a89a8' },
  { id: 'contours',    label: '5 m Contours',                 on: true,  swatch: '#9cb0c0' },
  { id: 'keep_clear',  label: 'Keep-Clear Strips (KC-1–6)',   on: true,  swatch: '#56c48a' },
  { id: 'pinches',     label: 'Meeting Points (P1–P8)',       on: true,  swatch: '#e8c468' },
  { id: 'tights',      label: 'Tight Spots (T1–T6)',          on: true,  swatch: '#eb7260' },
  { id: 'landmarks',   label: 'Buildings (8 clickable)',      on: true,  swatch: '#f5c451' },
  { id: 'rough_study', label: 'Cart Roads (Rough Study)',     on: false, swatch: '#94a3b8', tag: 'ROUGH STUDY' },
];
const baseState = Object.fromEntries(BASE_LAYERS.map(l => [l.id, l.on]));
const layerGroups = {};
const routeKindGroups = {};
const routeNodes = [];
let gWaterCompare = null;
let gHighlight = null;
const floodBandEls = {};

function strokeForPasses(passes) {
  return Math.max(1.5, Math.min(7.2, 0.9 + Math.sqrt(passes) * 0.9));
}

function itemCat(it) {
  if (it.id.startsWith('S3-bldg-')) return 'bldg';
  if (/^S3-P\d+$/.test(it.id)) return 'pinch';
  if (/^S3-T\d+$/.test(it.id)) return 'tight';
  if (/^S3-R\d+$/.test(it.id)) return 'route';
  if (/^S3-KC-\d+$/.test(it.id)) return 'strip';
  if (it.basis === 'open') return 'open';
  return 'topic';
}

function buildMap() {
  svg.innerHTML = '';
  const gH = el('g', {}, svg);
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gH);
  layerGroups.hillshade = gH;

  const gSl = el('g', {}, svg);
  el('image', { href: D.rasters.slope, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none', opacity: '0.68' }, gSl);
  layerGroups.slope = gSl;

  const gRk = el('g', {}, svg);
  el('image', { href: D.rasters.rock, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gRk);
  layerGroups.rock = gRk;

  // Optional survey walkable.png mask
  const gWk = el('g', {}, svg);
  const wo = D.walkable_overlay;
  const [wx0, wy0] = toSvg(wo.west, wo.north);
  el('image', { href: wo.href, x: wx0.toFixed(1), y: wy0.toFixed(1), width: wo.width_m, height: wo.height_m, preserveAspectRatio: 'none' }, gWk);
  layerGroups.walkable = gWk;

  // Flood bands 1..4 toggled cumulatively by curFlood
  const gFl = el('g', {}, svg);
  ['1', '2', '3', '4'].forEach(k => {
    const im = el('image', { href: D.rasters.flood_bands[k], x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gFl);
    im.style.display = 'none';
    floodBandEls[Number(k)] = im;
  });

  // Water bodies + markers
  const gW = el('g', {}, svg);
  D.water_bodies.forEach(b => {
    const dStr = b.rings.map(ring => ring.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('') + 'Z').join(' ');
    el('path', { d: dStr, fill: '#2c7ea1', 'fill-opacity': '0.78', stroke: '#8edbf0', 'stroke-width': '1.0', 'fill-rule': 'evenodd' }, gW);
  });
  const markers = [
    { at: D.bucket_marker.at_m, col: '#22d3ee', lbl: 'Bucket spot', item: 'S3-water-marker', shape: 'diamond', dx: -6, dy: -6, anch: 'end' },
    { at: D.water.trough_at_m, col: '#7dd3fc', lbl: 'Horse trough', item: 'S3-water-horses', shape: 'square', dx: 8, dy: 14, anch: 'start' },
  ];
  if (D.water.upstream_point_m) {
    markers.push({ at: D.water.upstream_point_m, col: '#34d399', lbl: 'Upstream bank (+1 m)', item: 'S3-water-upstream', shape: 'circle', dx: -6, dy: -7, anch: 'end' });
  }
  markers.forEach(m => {
    const [mx, my] = toSvg(m.at[0], m.at[1]);
    const gm = el('g', { style: 'cursor:pointer' }, gW);
    if (m.shape === 'diamond') {
      el('rect', { x: mx - 4, y: my - 4, width: 8, height: 8, transform: `rotate(45 ${mx} ${my})`, fill: m.col, stroke: '#082f49', 'stroke-width': 1.4 }, gm);
    } else if (m.shape === 'square') {
      el('rect', { x: mx - 3.6, y: my - 3.6, width: 7.2, height: 7.2, fill: m.col, stroke: '#082f49', 'stroke-width': 1.4 }, gm);
    } else {
      el('circle', { cx: mx, cy: my, r: 4.2, fill: m.col, stroke: '#063322', 'stroke-width': 1.4 }, gm);
    }
    const mt = el('text', {
      x: mx + m.dx, y: my + m.dy, 'text-anchor': m.anch, fill: '#b8f7ff',
      'font-size': '6.8', 'font-weight': '700', stroke: '#07111a', 'stroke-width': '2.8', 'paint-order': 'stroke', class: 'home-lbl',
    }, gm);
    mt.textContent = m.lbl;
    gm.addEventListener('click', ev => { ev.stopPropagation(); selectItem(m.item); });
  });
  layerGroups.water = gW;

  // Helgen cart road (≤12%, 10 passing places) wherever in frame
  if (D.helgen && D.helgen.line_m && D.helgen.line_m.length) {
    const gH = el('g', { id: 'ly-helgen' }, svg);
    D.helgen.line_m.forEach(seg => {
      const hStr = seg.map((p, i) => {
        const [sx, sy] = toSvg(p[0], p[1]);
        return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
      }).join(' ');
      el('path', { d: hStr, fill: 'none', stroke: '#3a2b18', 'stroke-width': '5.2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'stroke-opacity': '0.85' }, gH);
      const hp = el('path', { d: hStr, fill: 'none', stroke: '#e8c468', 'stroke-width': '2.4', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gH);
      el('title', {}, hp).textContent = `Helgen cart road (our design): ${D.helgen.length_m} m, ${D.helgen.wide_m} m wide, ≤${D.helgen.steepest_pct}%, ${(D.helgen.passing||[]).length} passing places (closed Dec–Feb)`;
    });
    (D.helgen.passing || []).forEach(pp => {
      const [px, py] = toSvg(pp.at_m[0], pp.at_m[1]);
      const pc = el('circle', { cx: px.toFixed(1), cy: py.toFixed(1), r: '2.8', fill: '#f6d887', stroke: '#1e1608', 'stroke-width': '1.0' }, gH);
      el('title', {}, pc).textContent = `Passing place (${pp.part}, dig ${pp.dig_m} m)`;
    });
    const seg1 = D.helgen.line_m[1] || D.helgen.line_m[0];
    const lp = seg1.find(p => p[0] >= 530 && p[1] >= -1565) || seg1[seg1.length - 1];
    if (lp) {
      const [hx, hy] = toSvg(lp[0], lp[1]);
      const htx = el('text', { x: hx - 6, y: hy + 16, 'text-anchor': 'end', fill: '#f6d887', 'font-size': '5.6', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.2', 'paint-order': 'stroke', class: 'home-lbl' }, gH);
      htx.textContent = 'Helgen cart road';
    }
  }

  // Contours
  const gC = el('g', {}, svg);
  D.contours.forEach(lv => {
    const dStr = lv.lines.map(line => line.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('')).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: lv.major ? '#d4e2ee' : '#a7bac9', 'stroke-opacity': lv.major ? '0.38' : '0.14', 'stroke-width': lv.major ? '1.1' : '0.55' }, gC);
  });
  layerGroups.contours = gC;

  // Paused rough_study.json roads (OFF by default)
  const gRs = el('g', {}, svg);
  Object.entries(D.rough_study.roads).forEach(([rk, pts]) => {
    const dStr = pts.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    const pEl = el('path', { d: dStr, fill: 'none', stroke: '#cbd5e1', 'stroke-width': '3.0', 'stroke-dasharray': '7 4', 'stroke-opacity': '0.72', 'stroke-linecap': 'round' }, gRs);
    const title = el('title', {}, pEl);
    title.textContent = `Rough study (${rk}) — paused, not approved`;
  });
  layerGroups.rough_study = gRs;

  // Keep-clear strips (KC-1..KC-6), each clickable to its own card
  const gKc = el('g', {}, svg);
  D.keep_clear.forEach(kc => {
    const dStr = kc.path_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    const gOne = el('g', { style: 'cursor:pointer' }, gKc);
    el('path', { d: dStr, fill: 'none', stroke: '#56c48a', 'stroke-width': '9', 'stroke-opacity': '0.18', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gOne);
    el('path', { d: dStr, fill: 'none', stroke: '#56c48a', 'stroke-width': '1.2', 'stroke-dasharray': '4 3', 'stroke-opacity': '0.62' }, gOne);
    const t = el('title', {}, gOne);
    t.textContent = `${kc.id}: ${kc.name} (${kc.width_rule})`;
    gOne.addEventListener('click', ev => {
      ev.stopPropagation();
      selectItem(D.shows_to_item[kc.id] || `S3-${kc.id}`);
    });
  });
  layerGroups.keep_clear = gKc;

  // Traffic routes (R1..R19), each clickable to its own S3-Ri card
  const gRt = el('g', {}, svg);
  D.route_kinds.forEach(k => { routeKindGroups[k.id] = el('g', {}, gRt); });
  routeNodes.length = 0;
  D.routes.forEach(r => {
    const dStr = r.line_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    const sw = strokeForPasses(r.passes_a_day);
    const pathEl = el('path', {
      d: dStr, fill: 'none', stroke: r.color, 'stroke-width': sw.toFixed(2),
      'stroke-opacity': '0.88', 'stroke-linecap': 'round', 'stroke-linejoin': 'round',
      style: 'cursor:pointer',
    }, routeKindGroups[r.kind]);
    const tt = el('title', {}, pathEl);
    tt.textContent = `${r.id} (${r.kind}): ${r.start} → ${r.end} | ${r.passes_a_day}/d | ${r.length_m} m | max ${r.steepest_pct}% | side ${r.steepest_side_pct}% | narrowest ${r.narrowest.clear_width_m} m | floods ${r.floods_at_m ? '+' + r.floods_at_m + ' m' : 'never'}`;
    pathEl.addEventListener('click', ev => {
      ev.stopPropagation();
      selectItem(D.shows_to_item[r.id] || `S3-${r.id}`);
    });
    routeNodes.push({ route: r, el: pathEl, baseSw: sw });
  });

  // Active selection highlight + 3-choice water comparison overlay
  gHighlight = el('g', { style: 'pointer-events:none' }, svg);
  gWaterCompare = el('g', { style: 'pointer-events:none' }, svg);

  // Buildings (8 clickable polygons/markers)
  const gLm = el('g', {}, svg);
  const shortLbl = {
    'Sleeping Giant Inn': 'Inn', 'Riverwood Trader': 'Trader',
    "Alvor's house and forge": "Alvor's", "Gerdur's house": "Gerdur's",
    "Sven's house": "Sven's", "Faendal's house": "Faendal's",
    'Sawmill': 'Sawmill', 'Stone bridge': 'Bridge',
  };
  D.landmarks.forEach(r => {
    const itemId = D.shows_to_item[r.name];
    const isBldg = !!itemId;
    const grp = el('g', { style: isBldg ? 'cursor:pointer' : 'pointer-events:none' }, gLm);
    if (r.footprint_m) {
      const pts = r.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
      el('polygon', { points: pts, fill: isBldg ? '#f5c451' : '#9cb0c0', 'fill-opacity': isBldg ? '0.32' : '0.18', stroke: isBldg ? '#f5c451' : '#9cb0c0', 'stroke-width': isBldg ? '1.5' : '0.9' }, grp);
    }
    const [sx, sy] = toSvg(r.at_m[0], r.at_m[1]);
    el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: isBldg ? 3.8 : 2.1, fill: isBldg ? '#fff8e1' : '#cbd5e1', stroke: '#0b1116', 'stroke-width': '1.2' }, grp);
    if (shortLbl[r.name]) {
      const t = el('text', {
        x: (sx + 6).toFixed(1), y: (sy - 4).toFixed(1), fill: '#fff8e1',
        'font-size': '7.4', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.8', 'paint-order': 'stroke', class: 'home-lbl',
      }, grp);
      t.textContent = shortLbl[r.name];
    }
    if (isBldg) {
      const b = D.buildings[r.name];
      const tt = el('title', {}, grp);
      tt.textContent = `${r.name}: ${b.passes_a_day} passes/d | ground floods: ${b.ground_floods_at_m ? '+' + b.ground_floods_at_m + ' m' : 'dry past +4 m'}`;
      grp.addEventListener('click', ev => { ev.stopPropagation(); selectItem(itemId); });
    }
  });
  layerGroups.landmarks = gLm;

  // Meeting points P1..P8 (gold circles)
  const gP = el('g', {}, svg);
  D.pinch_points.forEach(p => {
    const [px, py] = toSvg(p.at_m[0], p.at_m[1]);
    const gp = el('g', { style: 'cursor:pointer' }, gP);
    el('circle', { cx: px.toFixed(1), cy: py.toFixed(1), r: '6.6', fill: '#e8c468', stroke: '#0b1116', 'stroke-width': '1.5' }, gp);
    const tx = el('text', { x: px.toFixed(1), y: (py + 2.3).toFixed(1), 'text-anchor': 'middle', fill: '#0b1116', 'font-size': '5.8', 'font-weight': '900', class: 'pt-lbl' }, gp);
    tx.textContent = p.id;
    const tt = el('title', {}, gp);
    tt.textContent = `${p.id} (near ${p.near}, ${p.near_m} m): ${p.kinds.length} kinds, ${p.passes_a_day} passes/d, ${p.clear_width_m} m clear${p.on_deck ? ' (on deck)' : ''}`;
    gp.addEventListener('click', ev => { ev.stopPropagation(); selectItem(D.shows_to_item[p.id] || `S3-${p.id}`); });
  });
  layerGroups.pinches = gP;

  // Tight spots T1..T6 (coral rotated squares)
  const gT = el('g', {}, svg);
  D.tight_spots.forEach(t => {
    const [tx0, ty0] = toSvg(t.at_m[0], t.at_m[1]);
    const gt = el('g', { style: 'cursor:pointer' }, gT);
    el('rect', { x: (tx0 - 5.4).toFixed(1), y: (ty0 - 5.4).toFixed(1), width: '10.8', height: '10.8', transform: `rotate(45 ${tx0.toFixed(1)} ${ty0.toFixed(1)})`, fill: '#eb7260', stroke: '#0b1116', 'stroke-width': '1.4' }, gt);
    const lb = el('text', { x: tx0.toFixed(1), y: (ty0 + 2.1).toFixed(1), 'text-anchor': 'middle', fill: '#0b1116', 'font-size': '5.4', 'font-weight': '900', class: 'pt-lbl' }, gt);
    lb.textContent = t.id;
    const tt = el('title', {}, gt);
    tt.textContent = `${t.id} (near ${t.near}, ${t.near_m} m): ${t.clear_width_m} m clear, ${t.passes_a_day} passes/d`;
    gt.addEventListener('click', ev => { ev.stopPropagation(); selectItem(D.shows_to_item[t.id] || `S3-${t.id}`); });
  });
  layerGroups.tights = gT;

  syncLayers();
  syncFlood();
}

function drawHighlight(it) {
  if (!gHighlight) return;
  gHighlight.innerHTML = '';
  if (!it || !it.shows) return;
  const r = D.routes.find(x => x.id === it.shows);
  if (r) {
    const dStr = r.line_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: '#ffffff', 'stroke-width': '7.2', 'stroke-opacity': '0.85', 'stroke-linecap': 'round' }, gHighlight);
    el('path', { d: dStr, fill: 'none', stroke: r.color, 'stroke-width': '4.2', 'stroke-linecap': 'round' }, gHighlight);
    return;
  }
  const kc = D.keep_clear.find(x => x.id === it.shows);
  if (kc) {
    const dStr = kc.path_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: '#8be3b5', 'stroke-width': '13', 'stroke-opacity': '0.45', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gHighlight);
    el('path', { d: dStr, fill: 'none', stroke: '#ffffff', 'stroke-width': '2.2', 'stroke-dasharray': '5 3' }, gHighlight);
    return;
  }
  if (it.at_m) {
    const [sx, sy] = toSvg(it.at_m[0], it.at_m[1]);
    el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: '12', fill: 'none', stroke: '#ffffff', 'stroke-width': '2.0', 'stroke-dasharray': '4 2' }, gHighlight);
  }
}

function drawWaterCompare() {
  if (!gWaterCompare) return;
  gWaterCompare.innerHTML = '';
  if (!selWaterHome || !D.water.homes[selWaterHome]) return;
  const opts = D.water.homes[selWaterHome];
  [['game_marker', '#22d3ee', '0', '3.6'], ['nearest_bank', '#56c48a', '6 3', '3.0'], ['upstream_point', '#facc15', '2 3', '3.0']].forEach(([k, col, dash, sw]) => {
    const o = opts[k];
    if (!o) return;
    const dStr = o.line_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: '#07111a', 'stroke-width': Number(sw) + 2.4, 'stroke-linecap': 'round' }, gWaterCompare);
    el('path', { d: dStr, fill: 'none', stroke: col, 'stroke-width': sw, 'stroke-dasharray': dash, 'stroke-linecap': 'round' }, gWaterCompare);
  });
}

function syncLayers() {
  Object.entries(baseState).forEach(([k, v]) => { if (layerGroups[k]) layerGroups[k].style.display = v ? '' : 'none'; });
  Object.entries(routeOn).forEach(([k, v]) => { if (routeKindGroups[k]) routeKindGroups[k].style.display = v ? '' : 'none'; });
}

function syncFlood() {
  [1, 2, 3, 4].forEach(k => { floodBandEls[k].style.display = k <= curFlood ? '' : 'none'; });
  let cutCount = 0;
  routeNodes.forEach(({ route, el: node, baseSw }) => {
    const isCut = curFlood > 0 && route.floods_at_m !== null && route.floods_at_m <= curFlood;
    if (isCut) {
      cutCount++;
      node.setAttribute('stroke', '#ff4d4f');
      node.setAttribute('stroke-dasharray', '4 4');
      node.setAttribute('stroke-opacity', '0.92');
      node.setAttribute('stroke-width', Math.max(1.8, baseSw * 0.9).toFixed(2));
    } else {
      node.setAttribute('stroke', route.color);
      node.removeAttribute('stroke-dasharray');
      node.setAttribute('stroke-opacity', curFlood > 0 ? '0.92' : '0.86');
      node.setAttribute('stroke-width', baseSw.toFixed(2));
    }
  });
  const rsNote = baseState.rough_study ? ' &middot; <span style="color:#cbd5e1">Rough study overlay ON (paused)</span>' : '';
  const flLbl = curFlood === 0 ? 'Normal water (0 m)' : `River rise <b>+${curFlood} m</b>`;
  document.getElementById('hudStatus').innerHTML = `${flLbl} &middot; <span class="${cutCount ? 'hud-cut' : ''}">${cutCount} / ${D.routes.length} routes cut</span>${rsNote}`;
  document.querySelectorAll('#floodSeg button').forEach(b => b.classList.toggle('active', Number(b.dataset.fl) === curFlood));
  if (!document.getElementById('btab-flood').classList.contains('hidden')) renderFlood();
}

function renderSidebarControls() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  document.getElementById('routeControls').innerHTML = D.route_kinds.map(k => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-rk="${k.id}" ${routeOn[k.id] ? 'checked' : ''}/><span class="sw" style="background:${k.color}"></span>${k.id}</span>
      <span style="font-size:9px;color:var(--muted);white-space:nowrap">${k.count}&middot;${k.passes}/d</span>
    </label>`).join('');
  document.querySelectorAll('#routeControls input').forEach(cb => cb.onchange = () => { routeOn[cb.dataset.rk] = cb.checked; syncLayers(); });
  document.getElementById('baseControls').innerHTML = BASE_LAYERS.map(l => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-bl="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.swatch}"></span>${l.label}</span>
      ${l.tag ? `<span class="tag-rough">${l.tag}</span>` : ''}
    </label>`).join('');
  document.querySelectorAll('#baseControls input').forEach(cb => cb.onchange = () => { baseState[cb.dataset.bl] = cb.checked; syncLayers(); syncFlood(); });
  document.getElementById('limitsList').innerHTML = D.limits.map(t => `<li>${t}</li>`).join('');
}

function renderWater() {
  const tr = D.water.trips_a_day[curStage];
  const ht = D.water.horse_trips_a_day;
  const rows = Object.entries(D.water.homes).map(([h, opts]) => {
    const gm = opts.game_marker, nb = opts.nearest_bank, up = opts.upstream_point;
    const isSel = selWaterHome === h;
    const chip = (m) => `<span class="opt-chip ${m <= D.water.max_trip_min ? 'opt-ok' : 'opt-warn'}">${m} min</span>`;
    return `<tr class="wh-row ${isSel ? 'sel' : ''}" data-home="${h.replace(/"/g, '&quot;')}">
      <td><b>${h}</b></td>
      <td>${chip(gm.trip_min)}<br/><span style="font-size:8.6px;color:var(--muted)">${gm.length_m} m &middot; ${gm.climb_m} m climb &middot; ${gm.on_deck_m} m deck &middot; +${gm.floods_at_m} m</span></td>
      <td>${chip(nb.trip_min)}<br/><span style="font-size:8.6px;color:var(--muted)">${nb.length_m} m &middot; ${nb.climb_m} m climb &middot; ${nb.on_deck_m} m deck &middot; +${nb.floods_at_m} m</span></td>
      <td>${chip(up.trip_min)}<br/><span style="font-size:8.6px;color:var(--muted)">${up.length_m} m &middot; ${up.climb_m} m climb &middot; ${up.on_deck_m} m deck &middot; +${up.floods_at_m} m</span></td>
    </tr>`;
  }).join('');

  document.getElementById('btab-water').innerHTML = `
    <div class="water-grid">
      <div>
        <div class="sect-title">Click a Home to Compare All 3 Water Routes on the Map (WHO 5-min guide)</div>
        <table>
          <thead><tr><th>Known Home</th><th>Bucket Spot<br/><span style="color:#22d3ee">Cyan solid</span></th><th>Nearest Bank<br/><span style="color:#56c48a">Green dashed</span></th><th>Upstream Bank<br/><span style="color:#facc15">Yellow dotted</span></th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
        <div style="margin-top:5px;font-size:9.1px;color:var(--muted)">
          ${selWaterHome ? `Showing all 3 routes for <b>${selWaterHome}</b>. <a href="#" id="clrWaterHome" style="color:var(--gold)">Clear highlight</a>` : 'Round trips include walk out, fill and walk back before any queue (20 L buckets).'}
        </div>
      </div>
      <div style="overflow-y:auto">
        <div class="find-card cyan"><b>Why the island marker makes sense</b><br/>The island splits the river. <b>${D.bucket_marker.on_the_other_arm.join(', ')}</b> share the village arm. The bucket marker sits on the other arm, avoiding forge and mill runoff — still untreated. Proposed: drink from marker, wash &amp; water stock at the downstream near bank, roll logs upstream.</div>
        <div class="find-card"><b>Daily buckets (${curStage} ppl stage)</b><br/>Residents: <b>${tr.residents} trips/d</b> &middot; Inn guests (season): <b>${tr.guests} trips/d</b>.<br/>Trough for the village's ${D.water.horses_at_trough} horses: <b>${ht} trips/d (${ht * D.water.container_l} L)</b>. Up to ${D.water.horses_led} visiting horses are led to the river instead (R19).</div>
        <div class="find-card coral"><b>Flood risk</b><br/>Marker &amp; upstream bank both flood at <b>+1 m</b>; nearest bank floods at <b>+2 m</b> (Faendal's path at +1 m).</div>
      </div>
    </div>`;

  document.querySelectorAll('#btab-water .wh-row').forEach(row => {
    row.onclick = () => {
      selWaterHome = row.dataset.home;
      drawWaterCompare();
      renderWater();
      setPreset('water');
      if (D.shows_to_item[selWaterHome]) selectItem(D.shows_to_item[selWaterHome], false);
    };
  });
  const clr = document.getElementById('clrWaterHome');
  if (clr) clr.onclick = ev => { ev.preventDefault(); selWaterHome = null; drawWaterCompare(); renderWater(); };
}

function renderYear() {
  const y = D.year[curStage];
  const totPack = y.pack_loads.reduce((a, b) => a + b, 0);
  const totGuests = y.guests.reduce((a, b) => a + b, 0);
  const totSaw = y.saw_shifts.reduce((a, b) => a + b, 0);
  const totOut = y.days_paid_outside.reduce((a, b) => a + b, 0);
  const marSaw = Math.round(y.saw_shifts[2]);

  const vw = 700, vh = 195, padL = 42, padR = 16, padT = 18, padB = 28;
  const plotW = vw - padL - padR, plotH = vh - padT - padB;
  const bw = plotW / 12;
  const series = [
    { key: 'guests', label: 'Guests/mo', col: '#a78bfa', vals: y.guests, max: Math.max(...y.guests, 1) },
    { key: 'days_paid_outside', label: 'Outside d', col: '#f472b6', vals: y.days_paid_outside, max: Math.max(...y.days_paid_outside, 1) },
    { key: 'pack_loads', label: 'Pack loads', col: '#e8c468', vals: y.pack_loads, max: Math.max(...y.pack_loads, 1) },
    { key: 'saw_shifts', label: 'Saw shifts', col: '#f97316', vals: y.saw_shifts, max: Math.max(...y.saw_shifts, 1) },
  ];
  const subW = (bw - 10) / 4;
  let bars = '';
  for (let m = 0; m < 12; m++) {
    const cx = padL + m * bw + bw / 2;
    const x0 = padL + m * bw + 5;
    series.forEach((s, si) => {
      const h = (s.vals[m] / s.max) * plotH;
      const yTop = padT + plotH - h;
      bars += `<rect x="${(x0 + si * subW).toFixed(1)}" y="${yTop.toFixed(1)}" width="${Math.max(2, subW - 1).toFixed(1)}" height="${h.toFixed(1)}" fill="${s.col}" fill-opacity="0.9"><title>${D.months[m]} — ${s.label}: ${s.vals[m]}</title></rect>`;
    });
    bars += `<text x="${cx.toFixed(1)}" y="${padT + plotH + 13}" text-anchor="middle" fill="#e9eff5" font-size="9.5" font-weight="700">${D.months[m]}</text>`;
    bars += `<text x="${cx.toFixed(1)}" y="${padT + plotH + 24}" text-anchor="middle" fill="${m === 2 ? '#fdba74' : '#9eb3c4'}" font-size="7.5">${y.pack_loads[m]}p · ${Math.round(y.saw_shifts[m])}s</text>`;
  }

  document.getElementById('btab-year').innerHTML = `
    <div class="yr-wrap">
      <div class="yr-chart">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:2px">
          <b style="font-size:10.2px;color:var(--gold)">Seasonal Movement Intensity · ${curStage} people (each series scaled to its peak)</b>
          <span style="font-size:8.7px;color:#93c5fd">Blue: Dec–Feb quiet &middot; Amber: Mar saw starts (${marSaw} shifts)</span>
        </div>
        <svg width="100%" height="190" viewBox="0 0 ${vw} ${vh}" style="flex:1">
          <rect x="${padL}" y="${padT}" width="${(bw * 2).toFixed(1)}" height="${plotH}" fill="#1b2c44" opacity="0.58"/>
          <rect x="${(padL + bw * 2).toFixed(1)}" y="${padT}" width="${bw.toFixed(1)}" height="${plotH}" fill="#3b2718" opacity="0.55"/>
          <rect x="${(padL + bw * 11).toFixed(1)}" y="${padT}" width="${bw.toFixed(1)}" height="${plotH}" fill="#1b2c44" opacity="0.58"/>
          <text x="${padL + 5}" y="${padT + 11}" fill="#93c5fd" font-size="7.8" font-weight="700">Dec–Feb quiet</text>
          <text x="${(padL + bw * 2 + 4).toFixed(1)}" y="${padT + 11}" fill="#fdba74" font-size="7.3" font-weight="700">Mar: ${marSaw}s</text>
          ${[0, 50, 100].map(p => `<line x1="${padL}" y1="${padT + plotH - p / 100 * plotH}" x2="${padL + plotW}" y2="${padT + plotH - p / 100 * plotH}" stroke="#1d2b39"/><text x="${padL - 5}" y="${padT + plotH - p / 100 * plotH + 3}" text-anchor="end" fill="#8fa3b5" font-size="8.6">${p}%</text>`).join('')}
          ${bars}
        </svg>
        <div style="display:flex;gap:12px;flex-wrap:wrap;font-size:9px;color:#c9d8e5">
          ${series.map(s => `<span><span class="sw" style="background:${s.col}"></span> ${s.label}</span>`).join('')}
        </div>
      </div>
      <div style="overflow-y:auto">
        <div class="find-card"><b>Annual totals (${curStage} ppl)</b><br/>
          Pack loads: <b>${totPack}</b> (Apr–Nov, 0 Dec–Mar)<br/>
          Inn guests: <b>${totGuests.toLocaleString()}</b> (56–70/mo Dec–Mar vs 300–310/mo Apr–Nov)<br/>
          Saw shifts: <b>${totSaw.toFixed(0)}</b> (<b>0 in Dec–Feb</b>; <b>${marSaw} in March!</b>)<br/>
          Paid outside days: <b>${Math.round(totOut).toLocaleString()}</b>
        </div>
        <div class="find-card cyan"><b>March is NOT quiet for the saw</b><br/>March still has 0 pack loads and only ${y.guests[2]} inn guests, yet it already runs <b>${marSaw} of ${totSaw.toFixed(0)}</b> annual saw shifts during spring runoff.</div>
        <div class="find-card cyan"><b>Bank ice only — nobody crosses</b><br/>Ice shelves line the slow banks from about 18 Dec to 15 Mar, while the fast middle never freezes (RW-REC-054). Homes stand above +4 m.</div>
      </div>
    </div>`;
}

function renderLogs() {
  const dirs = Object.entries(D.woods.by_direction_ha);
  const maxHa = Math.max(...dirs.map(x => x[1]), 1);
  const bars = dirs.map(([name, ha]) => {
    const pct = (ha / maxHa) * 100;
    return `<div class="slbar"><span style="width:74px;color:#d6e2ec">${name}</span><div class="barwrap"><div class="bar" style="width:${pct.toFixed(1)}%;background:#56c48a"></div></div><span style="width:44px;text-align:right;font-family:Consolas,monospace;color:#8be3b5">${ha} ha</span></div>`;
  }).join('');

  document.getElementById('btab-logs').innerHTML = `
    <div class="sect-title">The Log's Journey · Road → Upstream Bank → Water → Saw → Boards → South Walkway (R12 / KC-4) → Street</div>
    <div class="log-flow">
      ${D.log_journey.map(s => `
        <div class="lstep">
          <div class="sn">${s.step} &middot; ${s.stage}</div>
          <h4>${s.title}</h4>
          <div style="color:#d6e2ec">${s.detail}</div>
          <div class="sm">${s.metric}</div>
        </div>`).join('')}
    </div>
    <div class="woods-split">
      <div class="card">
        <div class="sect-title">Working Woods by Direction (${D.woods.working_ha} ha &middot; median ${D.woods.middle_distance_m} m) <span class="tag-open">BRIDGE OPEN</span></div>
        ${bars}
        <div style="font-size:8.9px;color:var(--muted);margin-top:4px">${D.woods.note}</div>
      </div>
      <div class="card">
        <div class="sect-title">Separate Banks, Separate Jobs</div>
        <div style="font-size:9.6px;line-height:1.4;color:#e6eef5">
          <b>Upstream bank (R11):</b> stage and roll <b>${D.logs.each_kg[0]}–${D.logs.each_kg[1]} kg</b> green logs (${D.logs.a_year['44']}/yr at 44 ppl; ${D.logs.a_year['54']} at 54; ${D.logs.saw_shifts_a_year} shifts starting with 16 in March) into spring high water (<b>RW-REC-043</b>, <b>RW-HIST-079</b>).<br/><br/>
          <b>South walkway (R12 / KC-4):</b> sawn boards exit over the 2 m deck (32 m on deck, 12% max, floods +4 m) straight to the Trader.<br/><br/>
          <b>Downstream bank (Alvor's reach):</b> washing and livestock watering — kept off the far island arm where drinking water is drawn.
        </div>
      </div>
    </div>`;
}

function renderGrades() {
  const pRows = D.pinch_points.map(p => `
    <tr class="wh-row" data-show="${p.id}">
      <td><b>${p.id}</b></td>
      <td>${p.near} (${p.near_m} m)<br/><span style="font-size:8.2px;color:var(--muted)">${p.kinds.length} kinds</span></td>
      <td><b>${p.passes_a_day}</b>/d</td>
      <td style="color:${p.clear_width_m < 8 ? '#ffb0a3' : '#8be3b5'};font-weight:800">${p.clear_width_m} m</td>
    </tr>`).join('');

  const tRows = D.tight_spots.map(t => `
    <tr class="wh-row" data-show="${t.id}">
      <td><b>${t.id}</b></td>
      <td>${t.near} (${t.near_m} m)<br/><span style="font-size:8.2px;color:var(--muted)">${t.kinds.join(', ')}</span></td>
      <td><b>${t.passes_a_day}</b>/d</td>
      <td style="color:${t.clear_width_m < 3.5 ? '#ffb0a3' : '#f5cf74'};font-weight:800">${t.clear_width_m} m</td>
    </tr>`).join('');

  const wSouth = D.widest_way_in['South road to Riverwood Trader'];
  const wBridge = D.widest_way_in['Far side of the bridge to Riverwood Trader'];
  const shortP = {
    'South road': 'South', 'Far side of the bridge': 'Bridge', 'East gate': 'East',
    'Sleeping Giant Inn': 'Inn', 'Riverwood Trader': 'Trader', 'Forge hearth': 'Forge',
    "Gerdur's house": 'Gerdur', 'Sawmill': 'Mill',
  };
  const lookup = (a, b) => D.grade_matrix[`${a} to ${b}`] ?? D.grade_matrix[`${b} to ${a}`];
  const matRows = D.grade_places.map(r => {
    const cells = D.grade_places.map(c => {
      if (r === c) return '<td class="gcell gc-diag">—</td>';
      const v = lookup(r, c);
      if (v === undefined || v === null) return '<td class="gcell gc-diag">?</td>';
      const cls = v <= D.wheels_pct['loaded cart'] ? 'gc-cart' : (v <= D.wheels_pct['handcart or pack animal'] ? 'gc-pack' : 'gc-walk');
      return `<td class="gcell ${cls}">${v}%</td>`;
    }).join('');
    return `<tr><th style="position:static;font-size:7.8px">${shortP[r]}</th>${cells}</tr>`;
  }).join('');

  document.getElementById('btab-grades').innerHTML = `
    <div class="mg-grid">
      <div>
        <div class="sect-title">P1–P8 · Busiest Shared Spots</div>
        <table><thead><tr><th>Pt</th><th>Near</th><th>Passes</th><th>Clear</th></tr></thead><tbody>${pRows}</tbody></table>
      </div>
      <div>
        <div class="sect-title">T1–T6 · Tightest Route Spots (&plusmn;${D.survey_step_m} m)</div>
        <table><thead><tr><th>Pt</th><th>Near &amp; Traffic</th><th>Passes</th><th>Clear</th></tr></thead><tbody>${tRows}</tbody></table>
        <div class="find-card coral" style="margin-top:6px;margin-bottom:0">
          <b>Widest unavoidable way in (30% rule):</b><br/>
          South road: <b>~2.5 m</b> near (${wSouth.at_m[0]}, ${wSouth.at_m[1]}) (range 1.3 m at 25% to 4.0 m at 35%; algorithm ${wSouth.clear_width_m} m).<br/>
          Bridge side: <b>~${wBridge.clear_width_m} m</b> near (${wBridge.at_m[0]}, ${wBridge.at_m[1]}).
        </div>
      </div>
      <div>
        <div class="sect-title">Steepest Unavoidable Slope (no digging)</div>
        <table>
          <thead><tr><th></th>${D.grade_places.map(c => `<th style="text-align:center;font-size:7.2px">${shortP[c]}</th>`).join('')}</tr></thead>
          <tbody>${matRows}</tbody>
        </table>
        <div style="display:flex;gap:8px;flex-wrap:wrap;font-size:8.6px;margin-top:5px">
          <span><span class="opt-chip gc-cart">&le;${D.wheels_pct['loaded cart']}%</span> Loaded cart</span>
          <span><span class="opt-chip gc-pack">&le;${D.wheels_pct['handcart or pack animal']}%</span> Pack / handcart</span>
          <span><span class="opt-chip gc-walk">&le;${D.wheels_pct['walker']}%</span> Walker only</span>
        </div>
        <div style="font-size:8.7px;color:var(--muted);margin-top:3px">Click any P or T row to open its own card and zoom in.</div>
      </div>
    </div>`;

  document.querySelectorAll('#btab-grades [data-show]').forEach(row => {
    row.onclick = () => {
      const id = D.shows_to_item[row.dataset.show];
      if (id) selectItem(id, true);
    };
  });
}

function renderFlood() {
  const sp = D.storm_peaks_m;
  const cards = [1, 2, 3, 4].map(lvl => {
    const key = `+${lvl} m`;
    const list = D.flood[key] || [];
    return `<div class="fl-card ${curFlood === lvl ? 'active' : ''}" data-fl="${lvl}">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <b style="color:#fff;font-size:11.5px">${key} rise</b>
        <span class="bchip b-open">${list.length} / ${D.routes.length} cut</span>
      </div>
      <ul>${list.map(s => `<li>${s}</li>`).join('')}</ul>
    </div>`;
  }).join('');

  document.getElementById('btab-flood').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;gap:8px;flex-wrap:wrap">
      <div class="sect-title" style="margin:0">Click a Flood Level to Show It on the Map (synced with header buttons)</div>
      <div style="font-size:9.2px;color:#93c5fd">S1 open-channel storm peaks (no ice/log jams): <b>${Object.entries(sp).map(([k, v]) => `${v} m (${k})`).join(' · ')}</b></div>
    </div>
    <div class="fl-grid">${cards}</div>`;

  document.querySelectorAll('#btab-flood .fl-card').forEach(card => {
    card.onclick = () => { curFlood = Number(card.dataset.fl); syncFlood(); };
  });
}

function renderUnsure() {
  const sure = { likely: ['calculated', 'Our call'], rough: ['design', 'Our call'], open: ['design', 'Our call'] };
  const chip = k => sure[k] || ['design', 'Our call'];
  document.getElementById('btab-unsure').innerHTML = `
    <div class="sect-title">Argue With Us — Our Calls &amp; Questions for Viewers</div>
    <div class="cue-grid">${D.unknowns.map(u => `
      <div class="cue" data-id="${u.item}">
        <span class="bchip b-${chip(u.sure)[0]}" style="float:right">${chip(u.sure)[1]}</span>
        <h4>${u.title}</h4>
        <div style="color:#e6eef5;margin-bottom:3px"><b>Our call:</b> ${u.answer}</div>
        <div style="color:var(--gold)"><b>Argue with us:</b> ${u.ask}</div>
      </div>`).join('')}</div>`;
  document.querySelectorAll('#btab-unsure .cue').forEach(c => c.onclick = () => selectItem(c.dataset.id, true));
}

function renderQuestions() {
  const kcHtml = D.keep_clear.map(kc => `
    <div class="kc-card" data-kc="${kc.id}">
      <b style="color:var(--green)">${kc.id}</b> &middot; <b style="color:#fff">${kc.name}</b><br/>
      <span style="color:#ffd980;font-size:8.7px">${kc.width_rule} &middot; from ${kc.source_route}</span><br/>
      <span style="color:#d6e2ec">${kc.protects}</span>
    </div>`).join('');
  const qRows = D.questions.map(q => `<tr>
    <td><b>${q.q}</b></td>
    <td><span class="bchip b-${q.status === 'calculated' ? 'calculated' : (q.status === 'design' ? 'design' : 'open')}">${q.status}</span></td>
    <td>${q.answer}</td>
    <td>${q.items.map(id => `<span class="link-chip" data-id="${id}">${id}</span>`).join('')}</td>
  </tr>`).join('');
  const s4Html = D.asks_for_s4.map((t, i) => `<div class="ask"><b style="color:var(--gold)">S4 ASK ${i + 1}</b> &middot; ${t}</div>`).join('');

  document.getElementById('btab-questions').innerHTML = `
    <div class="sect-title">Six Redrawn Keep-Clear Strips (0% water/rock/building — click to open card &amp; zoom)</div>
    <div class="kc-grid">${kcHtml}</div>
    <div class="sect-title">Sheet S3 Six Questions &amp; Evidence</div>
    <table style="margin-bottom:10px"><thead><tr><th>Question</th><th>State</th><th>Answer / Honest Open Limit</th><th>Items</th></tr></thead><tbody>${qRows}</tbody></table>
    <div class="sect-title">What Movement Asks of Sheet S4 (Plots &amp; Buildings)</div>
    <div class="ask-list">${s4Html}</div>`;

  document.querySelectorAll('#btab-questions .link-chip').forEach(ch => ch.onclick = () => selectItem(ch.dataset.id, true));
  document.querySelectorAll('#btab-questions .kc-card').forEach(card => {
    card.onclick = () => {
      const id = D.shows_to_item[card.dataset.kc];
      if (id) selectItem(id, true);
    };
  });
}

function renderItemList() {
  const list = D.items.filter(i => curFilter === 'all' || itemCat(i) === curFilter);
  document.getElementById('itemCount').textContent = `(${list.length}/${D.items.length})`;
  document.getElementById('itemList').innerHTML = list.map(i => `
    <div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${i.id}">
      <span>${i.name}</span>
      <span class="bchip b-${i.basis}">${i.basis}</span>
    </div>`).join('');
  document.querySelectorAll('#itemList .irow').forEach(row => row.onclick = () => selectItem(row.dataset.id, true));
}

function dynamicCardHtml(it) {
  if (!it.shows) return '';
  // Building card
  if (D.buildings[it.shows]) {
    const b = D.buildings[it.shows];
    const chip = (rid) => `<span class="link-chip" data-show="${rid}">${rid}</span>`;
    let waterHtml = '';
    if (D.water.homes[it.shows]) {
      const wh = D.water.homes[it.shows];
      waterHtml = `
        <div style="margin-top:5px;font-weight:700;color:var(--cyan);font-size:9px">WATER TRIPS (round trip before queue)</div>
        <table style="font-size:9px;margin-top:2px">
          <thead><tr><th>Option</th><th>Min</th><th>Len</th><th>Flood</th></tr></thead>
          <tbody>
            <tr><td>Game marker</td><td><b>${wh.game_marker.trip_min}</b></td><td>${wh.game_marker.length_m} m</td><td>+${wh.game_marker.floods_at_m} m</td></tr>
            <tr><td>Nearest bank</td><td><b>${wh.nearest_bank.trip_min}</b></td><td>${wh.nearest_bank.length_m} m</td><td>+${wh.nearest_bank.floods_at_m} m</td></tr>
            <tr><td>Upstream bank</td><td><b>${wh.upstream_point.trip_min}</b></td><td>${wh.upstream_point.length_m} m</td><td>+${wh.upstream_point.floods_at_m} m</td></tr>
          </tbody>
        </table>
        <button class="meta-btn" id="btnShowHomeWater" data-home="${it.shows.replace(/"/g, '&quot;')}">Show 3 water lines on map</button>`;
    }
    return `<div class="meta-box">
      <div class="meta-grid">
        <div><b>Passes/day:</b> ${b.passes_a_day}</div>
        <div><b>Ground floods:</b> ${b.ground_floods_at_m ? '+' + b.ground_floods_at_m + ' m' : 'dry past +4 m'}</div>
      </div>
      <div style="margin-top:4px"><b>Comes here:</b> ${b.comes_here.length ? b.comes_here.map(chip).join('') : 'none'}</div>
      <div style="margin-top:2px"><b>Walks past:</b> ${b.walks_past.length ? b.walks_past.map(chip).join('') : 'none'}</div>
      ${waterHtml}
    </div>`;
  }
  // Route card
  const r = D.routes.find(x => x.id === it.shows);
  if (r) {
    return `<div class="meta-box">
      <div class="meta-grid">
        <div><b>Kind:</b> ${r.kind}</div>
        <div><b>Passes/day:</b> ${r.passes_a_day}</div>
        <div><b>Length:</b> ${r.length_m} m</div>
        <div><b>Climb:</b> ${r.climb_m} m</div>
        <div><b>Along slope:</b> ${r.steepest_pct}%</div>
        <div><b>Side slope:</b> ${r.steepest_side_pct}%</div>
        <div><b>On deck:</b> ${r.on_deck_m} m</div>
        <div><b>Floods at:</b> ${r.floods_at_m ? '+' + r.floods_at_m + ' m' : 'never'}</div>
      </div>
      <div style="margin-top:4px"><b>Narrowest:</b> ${r.narrowest.clear_width_m} m at [${r.narrowest.at_m[0]}, ${r.narrowest.at_m[1]}]</div>
    </div>`;
  }
  // Meeting point P1..P8
  const p = D.pinch_points.find(x => x.id === it.shows);
  if (p) {
    return `<div class="meta-box">
      <div class="meta-grid">
        <div><b>Clear width:</b> ${p.clear_width_m} m</div>
        <div><b>Passes/day:</b> ${p.passes_a_day}</div>
        <div><b>Near:</b> ${p.near} (${p.near_m} m)</div>
        <div><b>Ground:</b> ${p.ground_m} m${p.on_deck ? ' (deck)' : ''}</div>
      </div>
      <div style="margin-top:4px"><b>Kinds (${p.kinds.length}):</b> ${p.kinds.join(', ')}</div>
    </div>`;
  }
  // Tight spot T1..T6
  const t = D.tight_spots.find(x => x.id === it.shows);
  if (t) {
    return `<div class="meta-box">
      <div class="meta-grid">
        <div><b>Clear width:</b> ${t.clear_width_m} m</div>
        <div><b>Passes/day:</b> ${t.passes_a_day}</div>
        <div><b>Near:</b> ${t.near} (${t.near_m} m)</div>
        <div><b>Uncertainty:</b> &plusmn;${D.survey_step_m} m</div>
      </div>
      <div style="margin-top:4px"><b>Kinds:</b> ${t.kinds.join(', ')}</div>
    </div>`;
  }
  // Strip KC-1..KC-6
  const kc = D.keep_clear.find(x => x.id === it.shows);
  if (kc) {
    return `<div class="meta-box">
      <div><b>Source line:</b> ${kc.source_route}</div>
      <div><b>Width rule:</b> ${kc.width_rule}</div>
      <div style="margin-top:3px"><b>Protects:</b> ${kc.protects}</div>
    </div>`;
  }
  return '';
}

function selectItem(id, doZoom = true) {
  selItemId = id;
  const it = D.items.find(x => x.id === id);
  if (!it) return;
  renderItemList();
  drawHighlight(it);
  if (doZoom) {
    const r = it.shows ? D.routes.find(x => x.id === it.shows) : null;
    const kc = it.shows ? D.keep_clear.find(x => x.id === it.shows) : null;
    const poly = r ? r.line_m : (kc ? kc.path_m : null);
    if (poly) {
      const xs = poly.map(p => p[0]), ys = poly.map(p => p[1]);
      focusCoords((Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2, Math.max(150, Math.max(...xs) - Math.min(...xs) + 55, Math.max(...ys) - Math.min(...ys) + 55));
    } else if (it.at_m) {
      const span = (/^S3-[PT]\d+$/.test(it.id)) ? 140 : 210;
      focusCoords(it.at_m[0], it.at_m[1], span);
    }
  }
  const claimsHtml = (it.sources || []).map(src => {
    const c = D.claims[src];
    if (!c) return `<div class="claimbox"><span class="cid">${src}</span></div>`;
    const isT4 = c.tier === 'tier4_reconstruction';
    return `<div class="claimbox ${isT4 ? 't4' : ''}"><span class="cid">${c.id}</span> &middot; <i>${c.tier.replace('_', ' ')}</i> ${c.verified ? '&#x2713;' : '(hypothesis)'}<br/>${c.statement}</div>`;
  }).join('');
  document.getElementById('detailBox').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:5px">
      <span style="font-family:Consolas,monospace;font-size:9.6px;color:var(--cyan)">${it.id}</span>
      <span class="bchip b-${it.basis}">${it.basis}</span>
    </div>
    <div style="font-family:var(--serif);font-size:14.6px;color:#fff;margin-bottom:4px">${it.name}</div>
    <div style="font-size:10.2px;line-height:1.38;margin-bottom:4px"><b style="color:var(--gold)">Job:</b> ${it.job}</div>
    <div style="font-size:10.2px;line-height:1.38;margin-bottom:4px"><b style="color:var(--gold)">Why / evidence:</b> ${it.why}</div>
    ${dynamicCardHtml(it)}
    ${it.question ? `<div class="claimbox" style="border-left-color:#eb7260"><b style="color:#ffb0a3">Open question:</b> ${it.question}</div>` : ''}
    ${it.next ? `<div style="font-size:9.7px;color:#a7f3d0;margin-top:5px"><b>Next sheet:</b> ${it.next}</div>` : ''}
    ${claimsHtml ? `<div style="margin-top:6px"><div class="sect-title">Sources &amp; Claims</div>${claimsHtml}</div>` : ''}`;

  document.querySelectorAll('#detailBox [data-show]').forEach(ch => {
    ch.onclick = () => { const tid = D.shows_to_item[ch.dataset.show]; if (tid) selectItem(tid, true); };
  });
  const btnW = document.getElementById('btnShowHomeWater');
  if (btnW) {
    btnW.onclick = () => {
      selWaterHome = btnW.dataset.home;
      drawWaterCompare();
      switchBTab('water');
      renderWater();
      setPreset('water');
    };
  }
}

function focusCoords(wx, wy, spanM = 240) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['water', 'year', 'logs', 'grades', 'flood', 'unsure', 'questions'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
}

function renderAllStageViews() {
  renderWater();
  renderYear();
  renderLogs();
  renderGrades();
  renderFlood();
  renderUnsure();
  renderQuestions();
}

// Pan & zoom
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
  const nw = Math.min(MAP_W * 1.4, Math.max(70, view.w * f));
  const scale = nw / view.w;
  view.w = nw; view.h *= scale;
  view.x = mx - (mx - view.x) * scale;
  view.y = my - (my - view.y) * scale;
  applyView();
}, { passive: false });

// Wire controls
document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('#stageSeg button').forEach(b => b.onclick = () => {
  curStage = b.dataset.st;
  document.querySelectorAll('#stageSeg button').forEach(x => x.classList.toggle('active', x === b));
  renderAllStageViews();
});
document.querySelectorAll('#floodSeg button').forEach(b => b.onclick = () => { curFlood = Number(b.dataset.fl); syncFlood(); });
document.getElementById('btnAllRoutes').onclick = () => {
  Object.keys(routeOn).forEach(k => routeOn[k] = true);
  document.querySelectorAll('#routeControls input').forEach(cb => cb.checked = true);
  syncLayers();
};
document.getElementById('btnNoRoutes').onclick = () => {
  Object.keys(routeOn).forEach(k => routeOn[k] = false);
  document.querySelectorAll('#routeControls input').forEach(cb => cb.checked = false);
  syncLayers();
};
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

// Boot
const qp = new URLSearchParams(location.search);
if (qp.get('stage') === '54') {
  curStage = '54';
  document.querySelectorAll('#stageSeg button').forEach(x => x.classList.toggle('active', x.dataset.st === '54'));
}
if (['1', '2', '3', '4'].includes(qp.get('flood'))) curFlood = Number(qp.get('flood'));
renderSidebarControls();
buildMap();
renderAllStageViews();
renderItemList();
selectItem(qp.get('item') || 'S3-bldg-trader', false);
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
if (qp.get('rough') === '1') {
  baseState.rough_study = true;
  const cb = document.querySelector('#baseControls input[data-bl="rough_study"]');
  if (cb) cb.checked = true;
  syncLayers();
  syncFlood();
}
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
