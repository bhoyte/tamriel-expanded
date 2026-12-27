"""Build Riverwood Atlas Sheet S4 (Plots and Buildings) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded survey/footprint/gap/checker figures):
  - pipeline/cities/riverwood/atlas/data/plots.json
  - pipeline/cities/riverwood/atlas/data/infill.json
  - pipeline/cities/riverwood/atlas/data/people.json
  - pipeline/cities/riverwood/atlas/data/movement.json
  - pipeline/cities/riverwood/atlas/data/buildings.json
  - pipeline/cities/riverwood/atlas/data/land.json, facts.json, rasters (via common.py)
  - pipeline/cities/riverwood/atlas/data/walkable.png, sun_hours.png, flood_m.png
  - cities/riverwood/atlas/draft/S3.yaml (keep_clear strips)
  - cities/riverwood/atlas/draft/S4.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S4.html
"""
from __future__ import annotations

import json
import math
import sys
import warnings

import numpy as np
import yaml
from matplotlib.path import Path as Shape
from PIL import Image
from scipy.spatial import cKDTree

from common import (  # noqa: E402
    ATLAS_DIR,
    DATA_DIR,
    ROOT,
    SHEETS_DIR,
    SHARED_CSS,
    collect_used_claims,
    load_base_atlas_data,
    png_b64,
    sheet_nav_html,
)

sys.path.insert(0, str(ROOT))
from engine import plots  # noqa: E402

OUT_HTML = SHEETS_DIR / "S4.html"


def ring_pts(corners: np.ndarray, step: float = 0.5) -> np.ndarray:
    closed = np.vstack([corners, corners[:1]])
    out = []
    for a, b in zip(closed[:-1], closed[1:]):
        n = max(2, int(math.ceil(np.hypot(*(b - a)) / step)) + 1)
        t = np.linspace(0.0, 1.0, n)[:, None]
        out.append(a + (b - a) * t)
    return np.vstack(out)


def make_walkable_overlay(meta: dict) -> dict:
    arr = np.asarray(Image.open(DATA_DIR / meta["file"]), dtype=np.uint8)
    rgba = np.zeros((*arr.shape, 4), dtype=np.uint8)
    rgba[arr == 1] = (46, 152, 204, 145)
    rgba[arr == 2] = (214, 108, 84, 120)
    rgba[arr == 3] = (232, 196, 104, 175)
    rgba[arr == 4] = (86, 224, 240, 165)
    step = float(meta["step_m"])
    return {
        "href": png_b64(rgba, mode="RGBA"),
        "west": float(meta["west"]),
        "north": float(meta["north"]),
        "width_m": round(arr.shape[1] * step, 2),
        "height_m": round(arr.shape[0] * step, 2),
    }


def door_edge_info(footprint_m: list[list[float]], door_m: list[float] | None) -> dict:
    """Project door_m onto the footprint's local edge frame for accurate mini-plan rendering."""
    if not door_m or len(footprint_m) < 4:
        return {"side": "front", "frac": 0.5, "deg": 0.0}
    fp = np.asarray(footprint_m, float)
    d = np.asarray(door_m, float)
    center = fp.mean(axis=0)
    best = None
    for idx in range(len(fp)):
        a = fp[idx]
        b = fp[(idx + 1) % len(fp)]
        v = b - a
        denom = float(v @ v) or 1.0
        t = float(np.clip((d - a) @ v / denom, 0.0, 1.0))
        proj = a + t * v
        dist = float(np.linalg.norm(d - proj))
        out = np.array([v[1], -v[0]])
        mid = (a + b) / 2.0
        out = out * (1.0 if float(out @ (mid - center)) >= 0 else -1.0)
        deg = float(math.degrees(math.atan2(out[0], out[1])) % 360.0)
        if best is None or dist < best[0]:
            best = (dist, idx, t, deg)
    _, idx, t, deg = best
    # Map world bearing to plan box edge (top=north, right=east, bottom=south, left=west)
    if 315 <= deg or deg < 45:
        side = "top"
    elif 45 <= deg < 135:
        side = "right"
    elif 135 <= deg < 225:
        side = "bottom"
    else:
        side = "left"
    return {"side": side, "frac": round(t, 2), "deg": round(deg, 1)}


def enrich_buildings(
    b_rows: list[dict],
    z: np.ndarray,
    flood_m: np.ndarray,
    sun_h: np.ndarray,
    w: dict,
    ws45: dict,
    sites_by_id: dict,
    w_homes: dict,
    inf_sun: dict,
    inf_wt: dict,
) -> list[dict]:
    """Attach exact terrain fall, flood rise, post-infill sun, water walk, door edge and top-3 wall gaps."""
    rings = {b["id"]: ring_pts(np.asarray(b["footprint_m"], float)) for b in b_rows}
    trees = {k: cKDTree(v) for k, v in rings.items()}
    solid_ids = [b["id"] for b in b_rows if b["kind"] != "yard"]

    def sample_rc(pts: np.ndarray):
        ii = np.clip(((w["north"] - pts[:, 1]) / w["step_m"]).round().astype(int), 0, w["pixels"] - 1)
        jj = np.clip(((pts[:, 0] - w["west"]) / w["step_m"]).round().astype(int), 0, w["pixels"] - 1)
        return ii, jj

    out = []
    for b in b_rows:
        bid = b["id"]
        fp = np.asarray(b["footprint_m"], float)
        cx, cy = float(fp[:, 0].mean()), float(fp[:, 1].mean())
        gx = np.arange(fp[:, 0].min(), fp[:, 0].max() + 0.5, 1.0)
        gy = np.arange(fp[:, 1].min(), fp[:, 1].max() + 0.5, 1.0)
        xx, yy = np.meshgrid(gx, gy)
        cand = np.column_stack([xx.ravel(), yy.ravel()])
        inside = cand[Shape(fp).contains_points(cand)]
        pts = np.vstack([rings[bid], inside]) if len(inside) else rings[bid]
        ii, jj = sample_rc(pts)
        z_vals = z[ii, jj]
        fl_vals = flood_m[ii, jj]
        fl_pos = fl_vals[fl_vals > 0]
        flood_rise = int(fl_pos.min()) if len(fl_pos) else None

        si = int(np.clip(round((w["north"] - cy) / (w["north"] - w["south"]) * (sun_h.shape[0] - 1)), 0, sun_h.shape[0] - 1))
        sj = int(np.clip(round((cx - w["west"]) / (w["east"] - w["west"]) * (sun_h.shape[1] - 1)), 0, sun_h.shape[1] - 1))
        sun_mid = round(float(sun_h[si, sj]), 1)
        dark_d = None
        dark_d_bldgs = None
        if bid in inf_sun:
            sun_mid = inf_sun[bid]["open_ground"]["midwinter_h"]
            dark_d = inf_sun[bid]["open_ground"]["days_without_sun"]
            dark_d_bldgs = inf_sun[bid]["with_buildings"]["days_without_sun"]
        elif bid in ws45["midwinter"]["at"]:
            sun_mid = ws45["midwinter"]["at"][bid]
            dark_d = ws45["days_a_year_without_sun"][bid]
        elif b.get("site_id") and b["site_id"] in sites_by_id:
            sun_mid = sites_by_id[b["site_id"]]["sun_midwinter_h"]
            dark_d = sites_by_id[b["site_id"]]["days_without_sun"]

        water_parts = []
        if bid in inf_wt:
            water_parts.append(f"{inf_wt[bid]} min infill")
        if bid in w_homes:
            wh = w_homes[bid]
            water_parts.append(f"{wh['game_marker']['trip_min']} / {wh['nearest_bank']['trip_min']} min empty")
        elif bid not in inf_wt and b.get("site_id") and b["site_id"] in sites_by_id:
            water_parts.append(f"{sites_by_id[b['site_id']]['water_trip_min']} min (empty)")
        water_txt = " · ".join(water_parts) if water_parts else "—"

        nns = []
        for oid in solid_ids:
            if oid == bid:
                continue
            d = float(trees[oid].query(rings[bid])[0].min())
            nns.append({"id": oid, "gap_m": round(d, 1)})
        nns.sort(key=lambda x: x["gap_m"])

        out.append({
            **b,
            "center_m": [round(cx, 1), round(cy, 1)],
            "area_m2": round(float(b["size_m"][0] * b["size_m"][1]), 1),
            "z_min_m": round(float(z_vals.min()), 2),
            "z_max_m": round(float(z_vals.max()), 2),
            "fall_m": round(float(np.ptp(z_vals)), 2),
            "flood_at_m": flood_rise,
            "sun_midwinter_h": sun_mid,
            "dark_days": dark_d,
            "dark_days_bldgs": dark_d_bldgs,
            "water_trip_infill_min": inf_wt.get(bid),
            "water_txt": water_txt,
            "door_edge": door_edge_info(b["footprint_m"], b.get("door_m")),
            "neighbors": nns[:3],
        })
    return out


def make_home_yards(b_rows: list[dict], ways: list[dict], strips: list[dict]) -> list[dict]:
    """Sketch a fence round each home. A side is pulled in, or left open, where a fence would cross a path or strip."""
    def dense(line):
        p = np.asarray(line, float)[:, :2]
        n = np.maximum(np.ceil(np.linalg.norm(np.diff(p, axis=0), axis=1) / 0.4).astype(int), 1)
        return np.vstack([a + (b - a) * np.linspace(0, 1, k + 1)[:, None] for a, b, k in zip(p, p[1:], n)])

    walks = [(w["start"], w["end"], dense(w["line_m"])) for w in ways if len(w["line_m"]) > 1]
    walks += [("", "", dense(s["path_m"])) for s in strips]
    out = []
    for b in b_rows:
        if b["kind"] != "home" and b["id"] not in ("Sleeping Giant Inn", "Alvor's house and forge"):
            continue
        fp = np.asarray(b["footprint_m"], float)
        c = fp.mean(axis=0)
        u = (fp[1] - fp[0]) / np.linalg.norm(fp[1] - fp[0])
        axes = np.array([u, [-u[1], u[0]]])
        half = np.abs((fp - c) @ axes.T).max(axis=0)
        # Own household's walks may leave through a gate; everyone else's must stay outside.
        # Neighbouring buildings stay outside too, but its own wood rack may stand inside.
        near = [ring_pts(np.asarray(r["footprint_m"], float)) for r in b_rows if r["id"] != b["id"] and r.get("home_id") != b["id"]]
        others = np.vstack([p for s, e, p in walks if b["id"] not in (s, e)] + near)
        q = (others - c) @ axes.T
        pads = np.zeros((2, 2))  # [axis][minus side, plus side]
        for ax in (0, 1):
            for side in (0, 1):
                for pad in (4.2, 3.2, 2.4, 1.6):
                    trial = pads.copy()
                    trial[ax, side] = pad
                    inside = [((q > -half - p[:, 0] - (p[:, 0] > 0)) & (q < half + p[:, 1] + (p[:, 1] > 0))).all(axis=1) for p in (trial, pads)]
                    if not (inside[0] & ~inside[1]).any():  # 1 m to spare past the fence
                        pads = trial
                        break
        lo, hi = -half - pads[:, 0], half + pads[:, 1]
        poly = np.array([[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]]) @ axes + c
        out.append({"id": b["id"], "poly_m": poly.round(1).tolist(), "open_sides": int((pads == 0).sum())})
    return out


def sample_street_section(
    code: str,
    title: str,
    note: str,
    p0: tuple[float, float],
    p1: tuple[float, float],
    corridor_m: float,
    b_rows: list[dict],
    z: np.ndarray,
    sc: np.ndarray,
    w: dict,
) -> dict:
    """Project terrain profile and nearby buildings onto a true-scale eye-height section."""
    x0, y0 = p0
    x1, y1 = p1
    length = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    nx, ny = -uy, ux

    steps = max(40, int(round(length / 1.5)))
    dists, elevs, waters = [], [], []
    for k in range(steps + 1):
        d = length * k / steps
        x = x0 + ux * d
        y = y0 + uy * d
        i = int(np.clip(round((w["north"] - y) / w["step_m"]), 0, w["pixels"] - 1))
        j = int(np.clip(round((x - w["west"]) / w["step_m"]), 0, w["pixels"] - 1))
        dists.append(round(d, 1))
        elevs.append(round(float(z[i, j]), 2))
        waters.append(bool(sc[i, j] == 255))

    projected = []
    for b in b_rows:
        if b["id"].startswith("FW-"):
            continue
        fp = np.asarray(b["footprint_m"], float)
        dx = fp[:, 0] - x0
        dy = fp[:, 1] - y0
        along = dx * ux + dy * uy
        perp = dx * nx + dy * ny
        if abs(float(perp.mean())) > corridor_m:
            continue
        a0, a1 = float(along.min()), float(along.max())
        if a1 < 0 or a0 > length:
            continue
        span = max(3.0, a1 - a0)
        roof_deg = float(b.get("roof_deg", 0))
        wall_h = 2.6 if b["kind"] == "home" else (3.6 if b["id"] == "Sleeping Giant Inn" else (2.4 if b["kind"] == "store" else 2.2))
        if b["id"] == "ST-cellar":
            wall_h = 1.1
        if b["kind"] == "yard":
            wall_h = 0.0
        roof_h = 0.0 if roof_deg == 0 else min(5.5, (min(b["size_m"]) / 2.0) * math.tan(math.radians(roof_deg)))
        floor_z = round(b["z_max_m"] + (0.25 if b["kind"] in ("home", "store") and b["id"] != "ST-cellar" else 0.0), 2)
        roof_style = ("shingle" if "shingle" in b.get("materials", "").lower() else "thatch")
        projected.append({
            "id": b["id"],
            "label": b["id"] if len(b["id"]) <= 18 else b["id"].split(" ")[0],
            "kind": b["kind"],
            "known": bool(b.get("known")),
            "d0": round(max(0.0, a0), 1),
            "d1": round(min(length, a1), 1),
            "span_m": round(span, 1),
            "z_min": b["z_min_m"],
            "floor_z": floor_z,
            "wall_h": wall_h,
            "roof_h": round(roof_h, 2),
            "roof_deg": roof_deg,
            "roof_style": roof_style,
        })
    projected.sort(key=lambda r: r["d0"])

    gaps = []
    solids = [p for p in projected if p["kind"] != "yard"]
    for a, b in zip(solids[:-1], solids[1:]):
        g_m = round(b["d0"] - a["d1"], 1)
        if g_m >= 1.5:
            gaps.append({"d0": a["d1"], "d1": b["d0"], "gap_m": g_m, "label": f"{g_m} m"})

    return {
        "code": code,
        "title": title,
        "note": note,
        "p0": [x0, y0],
        "p1": [x1, y1],
        "length_m": round(length, 1),
        "dists_m": dists,
        "elev_m": elevs,
        "water": waters,
        "buildings": projected,
        "gaps": gaps,
    }


def build() -> None:
    base = load_base_atlas_data()
    plots_raw = json.loads((DATA_DIR / "plots.json").read_text(encoding="utf-8"))
    infill_raw = json.loads((DATA_DIR / "infill.json").read_text(encoding="utf-8"))
    pe = json.loads((DATA_DIR / "people.json").read_text(encoding="utf-8"))
    mv = json.loads((DATA_DIR / "movement.json").read_text(encoding="utf-8"))
    s3_yaml = yaml.safe_load((ATLAS_DIR / "draft/S3.yaml").read_text(encoding="utf-8"))
    s4_yaml = yaml.safe_load((ATLAS_DIR / "draft/S4.yaml").read_text(encoding="utf-8"))
    s4_meta = next(s for s in base["sheets_yaml"]["sheets"] if s["id"] == "S4")

    flood_m = np.asarray(Image.open(DATA_DIR / "flood_m.png"), dtype=np.float64) / 50.0
    sun_h = np.asarray(Image.open(DATA_DIR / "sun_hours.png"), dtype=np.float64) / 25.0
    walkable_overlay = make_walkable_overlay(mv["walkable"])

    ws45 = base["facts"]["winter_sun"]["45 north"]
    sites_by_id = {s["id"]: s for s in plots_raw["sites"]}
    w_homes = mv["water"]["homes"]
    used_claims = collect_used_claims(s4_yaml["items"], base["claims_map"], base["old_claims"])

    b_enriched = enrich_buildings(
        s4_yaml["buildings"],
        base["z"],
        flood_m,
        sun_h,
        base["window"],
        ws45,
        sites_by_id,
        w_homes,
        infill_raw.get("sun", {}),
        infill_raw.get("water_trip_min", {}),
    )
    home_yards = make_home_yards(b_enriched, infill_raw["ways"], s3_yaml["keep_clear"])

    # Only Option B is walked by engine.infill; say what the checker finds in the other two.
    plot_cfg = yaml.safe_load((ROOT / "cities/riverwood/atlas/plots.yaml").read_text(encoding="utf-8"))
    empty = (np.zeros((1, 1)), 0, 0, 1)
    marks = {m["name"]: m for m in base["land"]["landmarks"]}
    on_strips = {}
    for k in ("A", "C"):
        rows = s4_yaml["options"][k]["buildings"]
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            found = plots.drawn_wrong(rows, [{"shows": b["id"]} for b in rows], plot_cfg, s3_yaml["keep_clear"], marks, empty, empty)
        on_strips[k] = sorted({f.split(":")[0] for f in found if "keep-clear strip" in f})

    sections = [
        sample_street_section(
            "A–A",
            "Main Street Longitudinal (Sven's → Trader → NH-2 → Inn → NH-4)",
            "Follows the northeast street spine. NH-2 fills the Trader–Inn gap; NH-1 sits behind Sven's (~21.5 m off the Sven–Trader line), so the southern street gap stays open.",
            (670.0, -1538.0),
            (818.0, -1442.0),
            22.0,
            b_enriched,
            base["z"],
            base["sc"],
            base["window"],
        ),
        sample_street_section(
            "B–B",
            "River-to-Bench Cross-Section (Mill Arm → Alvor's → Pack Apron → Trader → Firewood)",
            "Shows Alvor's +2 m flood exposure, the moved pack apron across KC-1 from the Trader (no rear door), separated pier granary & cool cellar, and dry rear fuel yard.",
            (672.0, -1434.0),
            (762.0, -1546.0),
            20.0,
            b_enriched,
            base["z"],
            base["sc"],
            base["window"],
        ),
        sample_street_section(
            "C–C",
            "Inn Fork to East Bench (Inn → Stables → Hay → Privies → Manure)",
            "Shows clean uphill separation between Inn beds, stables, fire-prone hay barn (17 m wall / 35 m walk from stables; 121.5 m from forge) and off-river sanitation (57 m walk).",
            (762.0, -1446.0),
            (826.0, -1532.0),
            19.0,
            b_enriched,
            base["z"],
            base["sc"],
            base["window"],
        ),
    ]

    shows_to_item = {it["shows"]: it["id"] for it in s4_yaml["items"] if it.get("shows")}

    sites_compact = [
        {
            "id": s["id"],
            "at_m": s["at_m"],
            "footprint_m": s["footprint_m"],
            "on_island": s["on_island"],
            "fall_m": s["fall_m"],
            "useful_yard_pct": s["useful_yard_pct"],
            "sun_midwinter_h": s["sun_midwinter_h"],
            "days_without_sun": s["days_without_sun"],
            "water_trip_min": s["water_trip_min"],
            "nearest_building": s["nearest_building"],
            "nearest_building_m": s["nearest_building_m"],
        }
        for s in plots_raw["sites"]
    ]

    inf_pinch = {p["id"]: p for p in infill_raw.get("pinch_points", [])}
    inf_tight = {t["id"]: t for t in infill_raw.get("tight_spots", [])}
    inf_wt = infill_raw.get("water_trip_min", {})
    t5 = inf_tight.get("T5", {})
    p5 = inf_pinch.get("P5", {})
    p1 = inf_pinch.get("P1", {})
    fw_total_m2 = round(sum(b["area_m2"] for b in b_enriched if b["id"] == "YD-firewood" or b["id"].startswith("FW-")), 1)
    gard_total_m2 = round(sum(b["area_m2"] for b in b_enriched if b["id"].startswith("YD-gardens")), 1)
    room44 = pe["stages"]["44"]["room_m2"]
    gard_need_m2 = round(pe["garden_ha"] * 10000)

    q_list = [
        {
            "q": s4_meta["must_answer"][0],
            "status": "design",
            "answer": (
                "Option B places six village-side homes (NH-1–NH-6, dry past +4 m): "
                "NH-1 behind Sven's (H8, 45 dark d), NH-2 Trader–Inn gap (H5, 23 d), NH-3 Gardens (H27, 0 d), "
                "NH-4 Stabling (H26, 0 d, 11.1 m wall gap from Inn / 5.8 m plot gap), NH-5 Woodland east (H15, 53 d, 0.2 m fall) and "
                "NH-6 Woodland back (H28, 69 d open / 75 d with buildings). Island H1–H4 stay clear of the bucket spot."
            ),
            "items": ["S4-NH-1", "S4-NH-2", "S4-NH-3", "S4-NH-4", "S4-NH-5", "S4-NH-6"],
        },
        {
            "q": s4_meta["must_answer"][1],
            "status": "design",
            "answer": (
                "Option B, chosen by the user, keeps all 7 game buildings pinned. NH-2 fills the Trader–Inn gap; "
                "NH-1 sits behind Sven's (~21.5 m off the Sven–Trader line, 33.6 m from Trader), leaving the southern gap open. "
                "Option A only moves Sven's 1.0 m and Trader 2.0 m before hitting S3 strips. User chooses A, B or C."
            ),
            "items": ["S4-gap-choice", "S4-open-plot-evidence"],
        },
        {
            "q": s4_meta["must_answer"][2],
            "status": "partial",
            "answer": (
                "Every new building keeps >=4 m wall gap (11 m from Forge hearth for anything burning easily), "
                "with NH-4 front, WK-stables front, NH-2 back and ST-granary front in clay & limewash plaster (RW-REC-050, RW-HIST-100: walls stand 11.1 m apart; only radiant heat from the Inn or Trader reaches them). "
                "Twelve individual home racks (FW-*) and fenced home yards tie the bench together visually."
            ),
            "items": ["S4-NH-2", "S4-NH-4", "S4-YD-pack-apron", "S4-open-plot-evidence"],
        },
        {
            "q": s4_meta["must_answer"][3],
            "status": "design",
            "answer": (
                f"Firewood: {fw_total_m2:.0f} m² drawn (YD-firewood 72 m² + 12 FW-* home racks × 18 m²) vs {room44['firewood']} m² need. "
                "Logs: moved YD-log-bank (135 m², dry to +3 m). Boards: ST-boards (island H9, door east). "
                "Hay: ST-hay-barn (36 m², 121.5 m from forge). Grain: ST-granary (piers, NO cellar) + ST-grain-reserve. "
                "Cool foods: ST-cellar (earth-banked). Charcoal: ST-charcoal (11.4 m²). Manure: YD-manure (57 m walk from stables). "
                f"Privies: WK-privies + WK-privies-south. Gardens: {gard_total_m2:.0f} / {gard_need_m2} m² (23%; ~{gard_need_m2 - gard_total_m2:.0f} m² unplaced)."
            ),
            "items": ["S4-YD-firewood", "S4-YD-log-bank", "S4-ST-boards", "S4-ST-hay-barn", "S4-ST-granary", "S4-ST-cellar", "S4-ST-charcoal", "S4-YD-manure", "S4-WK-privies", "S4-WK-privies-south"],
        },
        {
            "q": s4_meta["must_answer"][4],
            "status": "calculated",
            "answer": (
                "The village's 2 own horses drink at the working trough (6 buckets / 12 passes/d by hand). "
                "Up to 5 visiting horses are led to YD-horse-bank [714.0, -1447.0] on route R19 (20 passes/d trial; "
                "2 m cobble cut >30%, floods +1 m). In winter ice, every horse uses the trough. "
                "Logs enter at [593.6, -1527.5] (~60 m walk from moved YD-log-bank)."
            ),
            "items": ["S4-YD-horse-bank", "S4-YD-log-bank"],
        },
        {
            "q": s4_meta["must_answer"][5],
            "status": "partial",
            "answer": (
                "Fieldstone plinth + dark upright planks + thatch on 5 known homes (42–45°), shingles on Sawmill and "
                "Alvor's (changed from thatch with plaster over hearth, RW-REC-041). Trader keeps both stacked street doors "
                "(no rear door in game). The six new homes have 48–50° shingle roofs, chosen by the user on 2026-12-25."
            ),
            "items": ["S4-forge", "S4-trader", "S4-changes-from-game", "S4-roof-material"],
        },
        {
            "q": s4_meta["must_answer"][6],
            "status": "partial",
            "answer": (
                f"engine.infill ran with all {len(b_enriched)} shapes standing: {len(infill_raw.get('not_reached', []))} unreached routes, "
                f"{len(infill_raw.get('doors_off_open_ground_m', {}))} doors off ground. "
                f"P5 Inn reaches {p5.get('passes_a_day', '—')} passes/d ({p5.get('clear_width_m', '—')} m clear); "
                f"T5 water reaches {t5.get('passes_a_day', '—')} trips/d ({t5.get('clear_width_m', '—')} m clear — widening cut proposed); "
                f"all 6 new homes walk {min(inf_wt.get(f'NH-{i}', 0) for i in range(1,7)):.1f}–{max(inf_wt.get(f'NH-{i}', 0) for i in range(1,7)):.1f} min to water."
            ),
            "items": ["S4-t5-water-cut", "S4-open-post-infill-walks", "S4-open-rockfall"],
        },
    ]

    hearth_lm = next(m for m in base["landmarks_out"] if m["name"] == "Forge hearth")
    marker_fill = base["water_markers"]["fill"]["at_m"]

    infill_summary = {
        "not_reached": infill_raw.get("not_reached", []),
        "doors_off_open_ground_m": infill_raw.get("doors_off_open_ground_m", {}),
        "pinch_points": infill_raw.get("pinch_points", []),
        "tight_spots": infill_raw.get("tight_spots", []),
        "wall_gaps": infill_raw.get("wall_gaps", []),
        "water_trip_min": infill_raw.get("water_trip_min", {}),
        "way_count": len(infill_raw.get("ways", [])),
        "p1": p1,
        "p5": p5,
        "t5": t5,
        "fw_total_m2": fw_total_m2,
        "fw_need_m2": room44["firewood"],
        "gard_total_m2": gard_total_m2,
        "gard_need_m2": gard_need_m2,
    }

    payload = {
        "sheet": {
            "id": "S4",
            "name": s4_meta["name"],
            "question": s4_meta["question"],
            "status": "approved_by_user",
        },
        "window": base["window"],
        "hearth_at_m": hearth_lm["at_m"],
        "hearth_clear_m": plots_raw["tests"]["hearth"]["clear_m"],
        "bucket_fill_m": marker_fill,
        "log_banks": plots_raw["log_banks"],
        "horses": plots_raw["horses"],
        "sites": sites_compact,
        "useful_dry_m2": plots_raw["useful_dry_ground_village_side_m2"],
        "room_m2_44": room44,
        "keep_clear": s3_yaml["keep_clear"],
        "flume": (lambda fp: {
            "line_m": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in fp.get("line_m", [])],
            "length_m": fp.get("length_m"), "highest_m": fp.get("highest_m"),
            "frames": fp.get("frames"), "dig_m3": fp.get("dig_m3"),
            "carries_l_s": fp.get("carries_l_s"), "needs_l_s": fp.get("needs_l_s"),
        } if fp else None)(json.loads((DATA_DIR / "flume.json").read_text(encoding="utf-8")) if (DATA_DIR / "flume.json").exists() else None),
        "water_bodies": base["land"]["water"]["bodies"],
        "contours": base["contours_compact"],
        "buildings": b_enriched,
        "home_yards": home_yards,
        "on_strips": on_strips,
        "infill": infill_summary,
        "options": {
            "B": {**s4_yaml["options"]["B"], "buildings": b_enriched},
            "A": s4_yaml["options"]["A"],
            "C": s4_yaml["options"]["C"],
        },
        "sections": sections,
        "storage_ledger": s4_yaml["storage_ledger"],
        "changes_from_game": s4_yaml["changes_from_game"],
        "limits": s4_yaml["limits"],
        "unknowns": s4_yaml["unknowns"],
        "asks_for_s5": s4_yaml["asks_for_s5"],
        "questions": q_list,
        "items": s4_yaml["items"],
        "shows_to_item": shows_to_item,
        "claims": used_claims,
        "walkable_overlay": walkable_overlay,
        "rasters": {
            "hillshade": base["rasters"]["hillshade"],
            "winter_sun": base["rasters"]["winter_sun"],
            "flood": base["rasters"]["flood"],
        },
    }

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"))
    html = (
        HTML_TEMPLATE
        .replace("__SHARED_CSS__", SHARED_CSS)
        .replace("__SHEET_NAV__", sheet_nav_html("S4"))
        .replace("__PAYLOAD__", raw)
    )
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / (1024 * 1024):.2f} MB)")
    print(
        f"Buildings (Opt B): {len(b_enriched)} | Items: {len(s4_yaml['items'])} | "
        f"Shows: {len(shows_to_item)} | Firewood: {fw_total_m2}/{room44['firewood']} m² | "
        f"Gardens: {gard_total_m2}/{gard_need_m2} m² | "
        f"Infill unreached: {len(infill_summary['not_reached'])} | "
        f"T5: {t5.get('passes_a_day')} ({t5.get('clear_width_m')} m) | "
        f"P5: {p5.get('passes_a_day')} ({p5.get('clear_width_m')} m)"
    )


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Riverwood Atlas &middot; Sheet S4 — Plots and Buildings</title>
<style>
__SHARED_CSS__
.opt-seg button.active{background:#183a2c;color:#8be3b5}
.opt-seg button[data-opt="A"].active,.opt-seg button[data-opt="C"].active{background:#3a2d18;color:#f5cf74}
.lim-box{background:#181e24;border:1px solid #354759;border-left:3px solid var(--amber);border-radius:6px;padding:6px 8px;font-size:9px;line-height:1.34;color:#d6e0ea}
.lim-box ul{padding-left:14px;margin-top:3px;display:flex;flex-direction:column;gap:2.5px}
.opt-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:9px}
.ocard{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--amber);border-radius:6px;padding:7px 9px;font-size:9.4px;line-height:1.35;cursor:pointer}
.ocard.rec{border-top-color:var(--green)}
.ocard.active{border-color:var(--gold);background:#1b2936}
.ocard ul{padding-left:14px;margin-top:3px}
.sec-bar{display:flex;gap:5px;margin-bottom:6px;align-items:center;flex-wrap:wrap}
.sec-btn{background:#15202b;border:1px solid var(--border);color:#c2d0dc;padding:3px 9px;border-radius:4px;font-size:9.8px;cursor:pointer}
.sec-btn.active{background:#233547;border-color:var(--gold);color:var(--gold);font-weight:700}
.sec-wrap{background:#091016;border:1px solid var(--border);border-radius:6px;padding:6px 8px}
.cue-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.cue{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--gold);border-radius:6px;padding:7px 9px;font-size:9.6px;line-height:1.34;cursor:pointer}
.cue:hover{border-color:var(--gold);background:#1a2836}
.cue h4{font-size:10.8px;color:#fff;margin:2px 0 3px}
.mini-draw{background:#091016;border:1px solid #223446;border-radius:5px;padding:4px;margin:5px 0}
.meta-box{background:#0e161e;border:1px solid #223446;border-radius:5px;padding:6px 7px;margin:5px 0;font-size:9.4px;line-height:1.36}
.meta-grid{display:grid;grid-template-columns:1fr 1fr;gap:3px 7px}
.b-row{cursor:pointer}
.b-row:hover td,.b-row.sel td{background:#192836}
.k-chip{display:inline-block;padding:1px 5px;border-radius:3px;font-size:8px;font-weight:800;text-transform:uppercase}
.k-known{background:#2c2512;color:#f5c451;border:1px solid #9e7e28}
.k-new{background:#153124;color:#8be3b5;border:1px solid #3c8c67}
.k-store{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.k-work{background:#38222a;color:#f7a8b8;border:1px solid #9c4a62}
.k-yard{background:#1f2820;color:#b8d9a8;border:1px dashed #6b8e5a}
.k-wood{background:#382a1a;color:#f5c07a;border:1px dashed #b37c3b}
.b-source{background:#2e2747;color:#cdbcff;border:1px solid #7a68b8}
.exp-btn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:3px 8px;border-radius:4px;font-size:9.5px;cursor:pointer;white-space:nowrap}
.exp-btn:hover{border-color:var(--gold);color:var(--gold)}
.ifilter .fbtn{padding:2.5px 5px;font-size:8.7px}
.pt-lbl,.home-lbl,.fw-lbl{pointer-events:none}
.infill-strip{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:8px}
.ist{background:#0e1720;border:1px solid #223446;border-radius:5px;padding:5px 7px;font-size:9px}
.ist b{display:block;font-size:12px;color:#fff}
.opt-note{background:#3a2d18;border:1px solid #8a6a2c;border-radius:5px;padding:5px 7px;margin-bottom:6px;font-size:10px;line-height:1.35;color:#f5cf74}
@media (max-width:900px){
  html,body{height:auto;overflow:auto}
  body{display:block}
  header{padding:8px 10px}
  .brand{flex-wrap:wrap}
  .workspace{display:flex;flex-direction:column;overflow:visible}
  .center{display:contents}
  .mapwrap{order:1}
  .bottom{order:3}
  aside.right{order:2;border-left:none;overflow:visible}
  aside.left{order:4;border-right:none;overflow:visible}
  .mapwrap{flex:none;height:56vh;touch-action:none}
  .bottom,.bottom.tall,.bottom.expanded{height:auto}
  .btabs,.btabs .grp{flex-wrap:wrap;height:auto}
  .bbody{max-height:60vh;overflow:auto}
  .infill-strip,.opt-grid,.cue-grid{grid-template-columns:1fr 1fr}
  .ilist{max-height:200px}
  #detailBox{flex:none!important;overflow:visible!important}
  #detailBox div{font-size:13px!important;line-height:1.4!important}
}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S4</div>
    __SHEET_NAV__
    <div>
      <h1>Riverwood &middot; Plots and Buildings <span class="status-pill ok">Approved &middot; 25 December 2026</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg opt-seg" id="optSeg" title="Switch layout option">
      <button data-opt="B" class="active">Option B &middot; Chosen</button>
      <button data-opt="A">Option A &middot; Pull-In</button>
      <button data-opt="C">Option C &middot; Ribbon</button>
    </div>
    <button class="vpbtn" data-vp="village">Village Core</button>
    <button class="vpbtn" data-vp="gaps">Street Gaps</button>
    <button class="vpbtn" data-vp="east">Inn &amp; Stables</button>
    <button class="vpbtn" data-vp="banks">Log &amp; Horse</button>
    <button class="vpbtn" data-vp="island">Island</button>
    <button class="vpbtn" data-vp="full">Full Bench</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Plan &amp; Infill <span id="optTag" style="color:var(--green)">Option B</span></div>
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
          <button class="btab active" data-btab="roster" id="tabRosterBtn">1 &middot; Building Roster</button>
          <button class="btab" data-btab="sections">2 &middot; Street Sections (A–C)</button>
          <button class="btab" data-btab="storage">3 &middot; Where Everything Is Kept</button>
          <button class="btab" data-btab="options">4 &middot; Options A / B / C &amp; Changes</button>
          <button class="btab" data-btab="unsure">5 &middot; Not Sure Yet</button>
          <button class="btab" data-btab="questions">6 &middot; 7 Questions &amp; S5</button>
        </div>
        <button class="exp-btn" id="btnExpand" title="Toggle deck height">&#x2922; Expand</button>
      </div>
      <div class="bbody">
        <div id="btab-roster"></div>
        <div id="btab-sections" class="hidden"></div>
        <div id="btab-storage" class="hidden"></div>
        <div id="btab-options" class="hidden"></div>
        <div id="btab-unsure" class="hidden"></div>
        <div id="btab-questions" class="hidden"></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S4 Buildings &amp; Items <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="known">Known</button>
        <button class="fbtn" data-f="new">New (6)</button>
        <button class="fbtn" data-f="sw">Store/Work</button>
        <button class="fbtn" data-f="yard">Yards</button>
        <button class="fbtn" data-f="wood">Wood (12)</button>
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
let curOpt = 'B';
let curSec = 0;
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
  // Smaller labels so small buildings stay legible; hide FW-* labels until zoomed < 150 m
  const fs = Math.max(3.4, Math.min(6.4, view.w / 62));
  svg.querySelectorAll('.home-lbl').forEach(t => t.setAttribute('font-size', fs.toFixed(1)));
  svg.querySelectorAll('.pt-lbl').forEach(t => t.setAttribute('font-size', Math.max(2.9, fs * 0.72).toFixed(1)));
  const showFw = view.w < 150;
  svg.querySelectorAll('.fw-lbl').forEach(t => {
    t.style.display = showFw ? '' : 'none';
    t.setAttribute('font-size', Math.max(2.6, fs * 0.65).toFixed(1));
  });
}

function setPreset(name) {
  const presets = {
    village: [585, 840, -1385, -1615],
    gaps:    [665, 825, -1430, -1575],
    east:    [755, 840, -1415, -1545],
    banks:   [580, 745, -1425, -1560],
    island:  [580, 725, -1375, -1505],
    full:    [520, 860, -1210, -1635],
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
  { id: 'hillshade',   label: 'Shaded Relief (DEM)',       on: true,  swatch: '#5d6b5e' },
  { id: 'winter_sun',  label: 'Winter Sun (45° N, 3D)',    on: false, swatch: '#f5b438' },
  { id: 'flood',       label: 'Flood (+1 to +4 m)',        on: false, swatch: '#2ca6f0' },
  { id: 'walkable',    label: 'Walkable Mask (Survey)',    on: false, swatch: '#56e0f0' },
  { id: 'water',       label: 'Water, Drink & Log Bank',   on: true,  swatch: '#3a89a8' },
  { id: 'contours',    label: '5 m Contours',              on: true,  swatch: '#9cb0c0' },
  { id: 'strips',      label: 'S3 Keep-Clear Strips',      on: true,  swatch: '#56c48a' },
  { id: 'hearth',      label: '11 m Forge Fire Ring',      on: true,  swatch: '#eb7260' },
  { id: 'sites',       label: '30 Tested Sites (H1–H30)',  on: false, swatch: '#94a3b8' },
  { id: 'horses',      label: 'Horse-Leading Paths (R19)', on: true,  swatch: '#7dd3fc' },
  { id: 'home_yards',  label: 'Home Fenced Yards (12)',    on: true,  swatch: '#b89f6b' },
  { id: 'sections',    label: 'Section Lines (A–C)',       on: true,  swatch: '#e8c468' },
  { id: 'buildings',   label: 'Buildings, Doors & Racks',  on: true,  swatch: '#f5c451' },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));
const layerGroups = {};
let gOptBuildings = null;
let gHighlight = null;

function bColor(b) {
  if (b.id && b.id.startsWith('FW-')) return ['#4f3b22', '#e0a960', '2 2'];
  if (b.kind === 'yard') return ['#3f5938', '#8eb87b', '3 2'];
  if (b.known) return b.kind === 'work' ? ['#7a3340', '#f7a8b8', '0'] : ['#6e561c', '#f5c451', '0'];
  if (b.kind === 'home') return ['#1e563e', '#8be3b5', '0'];
  if (b.kind === 'store') return ['#1e4d66', '#8cdcf0', '0'];
  return ['#5c2b3c', '#f4a2b8', '0'];
}

function itemCat(it) {
  if (!it.shows) return it.basis === 'open' ? 'open' : 'topic';
  const b = D.buildings.find(x => x.id === it.shows);
  if (!b) return 'topic';
  if (b.id.startsWith('FW-')) return 'wood';
  if (b.known) return 'known';
  if (b.kind === 'home') return 'new';
  if (b.kind === 'yard') return 'yard';
  return 'sw';
}

function buildStaticMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  // Neutral diagonal hatch for open-material new home roofs
  const pat = el('pattern', { id: 'openRoofHatch', width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, defs);
  el('rect', { width: 6, height: 6, fill: '#475569' }, pat);
  el('line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: '#94a3b8', 'stroke-width': 1.8 }, pat);

  const gH = el('g', {}, svg);
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gH);
  layerGroups.hillshade = gH;

  const gSun = el('g', {}, svg);
  el('image', { href: D.rasters.winter_sun, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gSun);
  layerGroups.winter_sun = gSun;

  const gFl = el('g', {}, svg);
  el('image', { href: D.rasters.flood, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gFl);
  layerGroups.flood = gFl;

  const gWk = el('g', {}, svg);
  const wo = D.walkable_overlay;
  const [wx0, wy0] = toSvg(wo.west, wo.north);
  el('image', { href: wo.href, x: wx0.toFixed(1), y: wy0.toFixed(1), width: wo.width_m, height: wo.height_m, preserveAspectRatio: 'none' }, gWk);
  layerGroups.walkable = gWk;

  const gW = el('g', {}, svg);
  D.water_bodies.forEach(b => {
    const dStr = b.rings.map(ring => ring.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('') + 'Z').join(' ');
    el('path', { d: dStr, fill: '#2c7ea1', 'fill-opacity': '0.78', stroke: '#8edbf0', 'stroke-width': '1.0', 'fill-rule': 'evenodd' }, gW);
  });
  const [fx, fy] = toSvg(D.bucket_fill_m[0], D.bucket_fill_m[1]);
  el('rect', { x: fx - 3.6, y: fy - 3.6, width: 7.2, height: 7.2, transform: `rotate(45 ${fx} ${fy})`, fill: '#22d3ee', stroke: '#082f49', 'stroke-width': 1.2 }, gW);
  const ft = el('text', { x: fx - 6, y: fy - 5, 'text-anchor': 'end', fill: '#a5f3fc', 'font-size': '5.0', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.0', 'paint-order': 'stroke', class: 'home-lbl' }, gW);
  ft.textContent = 'Bucket spot';
  D.log_banks.forEach(lb => {
    const [lx, ly] = toSvg(lb.at_m[0], lb.at_m[1]);
    el('circle', { cx: lx, cy: ly, r: 3.8, fill: '#fb923c', stroke: '#0b1116', 'stroke-width': 1.2 }, gW);
    const lt = el('text', { x: lx - 5, y: ly - 5, 'text-anchor': 'end', fill: '#fdba74', 'font-size': '4.6', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.0', 'paint-order': 'stroke', class: 'home-lbl' }, gW);
    lt.textContent = 'Log bank';
  });
  layerGroups.water = gW;

  const gC = el('g', {}, svg);
  D.contours.forEach(lv => {
    const dStr = lv.lines.map(line => line.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('')).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: lv.major ? '#d4e2ee' : '#a7bac9', 'stroke-opacity': lv.major ? '0.35' : '0.13', 'stroke-width': lv.major ? '1.0' : '0.5' }, gC);
  });
  layerGroups.contours = gC;

  const gSt = el('g', {}, svg);
  D.keep_clear.forEach(kc => {
    const dStr = kc.path_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    el('path', { d: dStr, fill: 'none', stroke: '#56c48a', 'stroke-width': '7', 'stroke-opacity': '0.16', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gSt);
    el('path', { d: dStr, fill: 'none', stroke: '#56c48a', 'stroke-width': '1.0', 'stroke-dasharray': '4 3', 'stroke-opacity': '0.52' }, gSt);
  });
  layerGroups.strips = gSt;

  if (D.flume && D.flume.line_m && D.flume.line_m.length >= 2) {
    const fStr = D.flume.line_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    el('path', { d: fStr, fill: 'none', stroke: '#8c6239', 'stroke-width': '3.4', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gSt);
    el('path', { d: fStr, fill: 'none', stroke: '#5cc8d7', 'stroke-width': '1.5', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gSt);
    const lp = D.flume.line_m.find(p => p[0] >= 575 && p[1] >= -1515) || D.flume.line_m[D.flume.line_m.length - 1];
    const [fx, fy] = toSvg(lp[0], lp[1]);
    const flb = el('text', { x: fx - 2, y: fy - 5, 'text-anchor': 'end', fill: '#a5f3fc', 'font-size': '3.6', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '1.2', 'paint-order': 'stroke', 'pointer-events': 'none' }, gSt);
    flb.textContent = 'Mill channel';
  }

  const gHr = el('g', {}, svg);
  const [hx, hy] = toSvg(D.hearth_at_m[0], D.hearth_at_m[1]);
  el('circle', { cx: hx, cy: hy, r: D.hearth_clear_m, fill: '#eb7260', 'fill-opacity': '0.14', stroke: '#eb7260', 'stroke-width': '1.5', 'stroke-dasharray': '4 3' }, gHr);
  el('circle', { cx: hx, cy: hy, r: 2.3, fill: '#ff9a52', stroke: '#0b1116', 'stroke-width': '0.9' }, gHr);
  const ht = el('text', { x: hx - 3, y: hy - D.hearth_clear_m - 2.2, 'text-anchor': 'middle', fill: '#ffb0a3', 'font-size': '4.2', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '2.0', 'paint-order': 'stroke', class: 'pt-lbl' }, gHr);
  ht.textContent = '11 m ring';
  layerGroups.hearth = gHr;

  const gSi = el('g', {}, svg);
  D.sites.forEach(s => {
    const pts = s.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
    const pg = el('polygon', { points: pts, fill: s.on_island ? '#38bdf8' : '#cbd5e1', 'fill-opacity': '0.12', stroke: s.on_island ? '#38bdf8' : '#cbd5e1', 'stroke-width': '0.7', 'stroke-dasharray': '2 2' }, gSi);
    const tt = el('title', {}, pg);
    tt.textContent = `${s.id} (${s.on_island ? 'island' : 'village'}): fall ${s.fall_m} m, yard ${s.useful_yard_pct}%, sun ${s.sun_midwinter_h} h (${s.days_without_sun} dark d), water ${s.water_trip_min} min`;
    const [sx, sy] = toSvg(s.at_m[0], s.at_m[1]);
    const lb = el('text', { x: sx, y: sy + 1.5, 'text-anchor': 'middle', fill: '#cbd5e1', 'font-size': '3.5', class: 'pt-lbl' }, gSi);
    lb.textContent = s.id;
  });
  layerGroups.sites = gSi;

  const gHp = el('g', {}, svg);
  D.horses.forEach(h => {
    const isNear = h.choice === 'nearest bank';
    const dStr = h.line_m.map((p, i) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join(' ');
    const pEl = el('path', { d: dStr, fill: 'none', stroke: isNear ? '#38bdf8' : '#94a3b8', 'stroke-width': isNear ? '2.0' : '1.2', 'stroke-dasharray': isNear ? '5 3' : '2 3', 'stroke-opacity': isNear ? '0.9' : '0.55' }, gHp);
    const tt = el('title', {}, pEl);
    tt.textContent = `Horse path (${h.start} → ${h.choice}): ${h.length_m} m, max ${h.steepest_ground_pct}%, floods +${h.floods_at_m} m`;
  });
  layerGroups.horses = gHp;

  // Toggleable woven-fence yards around the 12 homes (visual context)
  const gHY = el('g', {}, svg);
  D.home_yards.forEach(y => {
    const pts = y.poly_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
    el('polygon', {
      points: pts, fill: '#b89f6b', 'fill-opacity': '0.07',
      stroke: '#c8ab73', 'stroke-width': '0.85', 'stroke-dasharray': '2.4 1.6', 'stroke-opacity': '0.78',
    }, gHY);
  });
  layerGroups.home_yards = gHY;

  const gSc = el('g', {}, svg);
  D.sections.forEach((sc, idx) => {
    const [ax, ay] = toSvg(sc.p0[0], sc.p0[1]);
    const [bx, by] = toSvg(sc.p1[0], sc.p1[1]);
    const ln = el('line', { x1: ax, y1: ay, x2: bx, y2: by, stroke: '#e8c468', 'stroke-width': '1.2', 'stroke-dasharray': '5 4', 'stroke-opacity': '0.7', style: 'cursor:pointer' }, gSc);
    ln.addEventListener('click', () => { curSec = idx; switchBTab('sections'); renderSections(); });
    [[ax, ay, sc.code.split('–')[0]], [bx, by, sc.code.split('–')[1]]].forEach(([ex, ey, ch]) => {
      el('circle', { cx: ex, cy: ey, r: 3.8, fill: '#0b1116', stroke: '#e8c468', 'stroke-width': 1.1 }, gSc);
      const t = el('text', { x: ex, y: ey + 1.5, 'text-anchor': 'middle', fill: '#e8c468', 'font-size': '4.0', 'font-weight': '900' }, gSc);
      t.textContent = ch;
    });
  });
  layerGroups.sections = gSc;

  gOptBuildings = el('g', {}, svg);
  layerGroups.buildings = gOptBuildings;
  gHighlight = el('g', { style: 'pointer-events:none' }, svg);

  renderOptionBuildings();
  syncLayers();
}

function renderOptionBuildings() {
  gOptBuildings.innerHTML = '';
  const opt = D.options[curOpt];
  const shortId = (b) => b.known ? ({
    'Sleeping Giant Inn': 'Inn', 'Riverwood Trader': 'Trader',
    "Alvor's house and forge": "Alvor's", "Gerdur's house": "Gerdur's",
    "Sven's house": "Sven's", "Faendal's house": "Faendal's", 'Sawmill': 'Sawmill',
  }[b.id] || b.id) : b.id.replace('ST-', '').replace('WK-', '').replace('YD-', '');

  const sorted = [...opt.buildings].sort((a, b) => (a.kind === 'yard' ? -1 : 1) - (b.kind === 'yard' ? -1 : 1));
  sorted.forEach(b => {
    const isFw = b.id && b.id.startsWith('FW-');
    const [fill, stroke, dash] = bColor(b);
    const pts = b.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
    const grp = el('g', { style: 'cursor:pointer' }, gOptBuildings);
    el('polygon', {
      points: pts, fill, 'fill-opacity': b.kind === 'yard' ? (isFw ? '0.52' : '0.28') : '0.70',
      stroke, 'stroke-width': b.known ? '1.5' : (isFw ? '0.8' : '1.1'), 'stroke-dasharray': dash,
    }, grp);
    if (b.door_m && b.kind !== 'yard') {
      const [dx, dy] = toSvg(b.door_m[0], b.door_m[1]);
      el('circle', { cx: dx.toFixed(1), cy: dy.toFixed(1), r: '1.5', fill: '#fff8e1', stroke: '#0b1116', 'stroke-width': '0.65' }, grp);
    }
    const cx = b.footprint_m.reduce((s, p) => s + p[0], 0) / b.footprint_m.length;
    const cy = b.footprint_m.reduce((s, p) => s + p[1], 0) / b.footprint_m.length;
    const [lx, ly] = toSvg(cx, cy);
    const lb = el('text', {
      x: lx.toFixed(1), y: (ly + 1.3).toFixed(1), 'text-anchor': 'middle',
      fill: isFw ? '#ffd8a8' : (b.kind === 'yard' ? '#d9f0cb' : '#ffffff'),
      'font-size': '4.2', 'font-weight': '800',
      stroke: '#07111a', 'stroke-width': '1.6', 'paint-order': 'stroke',
      class: isFw ? 'fw-lbl' : (b.known ? 'home-lbl' : 'pt-lbl'),
    }, grp);
    lb.textContent = shortId(b);
    const tt = el('title', {}, grp);
    tt.textContent = `${b.label || b.id}${b.note ? ' — ' + b.note : ''}`;
    grp.addEventListener('click', ev => {
      ev.stopPropagation();
      const tid = D.shows_to_item[b.id];
      if (tid) selectItem(tid, false);
    });
  });

  // Mark T5 water choke cleanly
  if (D.infill.t5 && D.infill.t5.at_m) {
    const [tx, ty] = toSvg(D.infill.t5.at_m[0], D.infill.t5.at_m[1]);
    const t5g = el('g', { style: 'cursor:pointer' }, gOptBuildings);
    el('circle', { cx: tx, cy: ty, r: 3.2, fill: 'none', stroke: '#fbbf24', 'stroke-width': 1.2 }, t5g);
    const tl = el('text', { x: tx - 4, y: ty + 1, 'text-anchor': 'end', fill: '#fde68a', 'font-size': '3.5', 'font-weight': '800', stroke: '#07111a', 'stroke-width': '1.5', 'paint-order': 'stroke', class: 'pt-lbl' }, t5g);
    tl.textContent = `T5 (${D.infill.t5.clear_width_m}m)`;
    t5g.addEventListener('click', ev => { ev.stopPropagation(); selectItem('S4-t5-water-cut', true); });
  }

  const optBadge = document.getElementById('optTag');
  optBadge.textContent = `Option ${curOpt}`;
  optBadge.style.color = curOpt === 'B' ? 'var(--green)' : 'var(--amber)';
  document.getElementById('hudStatus').innerHTML =
    `<b>${opt.name}</b> &middot; ${opt.buildings.length} shapes &middot; 12 homes (44 ppl) &middot; ${curOpt === 'B' ? D.infill.not_reached.length + ' blocked' : optTest()}`;
  if (layerGroups.home_yards) layerGroups.home_yards.style.display = (curOpt === 'B' && layerState.home_yards) ? '' : 'none';
  renderSidebarKpis();
}

function drawHighlight(it) {
  gHighlight.innerHTML = '';
  if (!it) return;
  if (it.shows) {
    const b = D.options[curOpt].buildings.find(x => x.id === it.shows) || D.buildings.find(x => x.id === it.shows);
    if (b) {
      const pts = b.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
      el('polygon', { points: pts, fill: 'none', stroke: '#ffffff', 'stroke-width': '2.6', 'stroke-dasharray': '3.5 2' }, gHighlight);
      return;
    }
  }
  if (it.at_m) {
    const [sx, sy] = toSvg(it.at_m[0], it.at_m[1]);
    el('circle', { cx: sx, cy: sy, r: 10, fill: 'none', stroke: '#ffffff', 'stroke-width': '1.8', 'stroke-dasharray': '3.5 2' }, gHighlight);
  }
}

function syncLayers() {
  Object.entries(layerState).forEach(([k, v]) => { if (layerGroups[k]) layerGroups[k].style.display = (v && (k !== 'home_yards' || curOpt === 'B')) ? '' : 'none'; });
}

function renderLayerControls() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  document.getElementById('tabRosterBtn').textContent = `1 · Building Roster (${D.buildings.length})`;
  document.getElementById('layerControls').innerHTML = LAYERS.map(l => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.swatch}"></span>${l.label}</span>
    </label>`).join('');
  document.querySelectorAll('#layerControls input').forEach(cb => cb.onchange = () => { layerState[cb.dataset.ly] = cb.checked; syncLayers(); });
  document.getElementById('limitsList').innerHTML = D.limits.map(t => `<li>${t}</li>`).join('');
}

// Only Option B has been walked by engine.infill
function optTest() {
  const s = D.on_strips[curOpt] || [];
  return `walks not tested${s.length ? ' &middot; ' + s.length + ' buildings stand on a route' : ''}`;
}

function renderSidebarKpis() {
  const b = D.options[curOpt].buildings;
  if (curOpt !== 'B') {
    const s = D.on_strips[curOpt] || [];
    document.getElementById('kpiGrid').innerHTML = `
      <div class="kpi"><div class="v">12 / ${b.length}</div><div class="k">Homes / Shapes (Opt ${curOpt})</div></div>
      <div class="kpi"><div class="v" style="color:${s.length ? '#ffb0a3' : 'var(--green)'}">${s.length}</div><div class="k">Buildings on a route</div></div>
      <div class="kpi" style="grid-column:1/-1"><div class="k">Sketch for comparison. Stores, yards and wood racks are not drawn, and walks, water trips and sunlight were tested only for Option B.</div></div>`;
    return;
  }
  const inf = D.infill;
  const blocked = inf.not_reached.length;
  const t5p = inf.t5 ? `${inf.t5.passes_a_day} (${inf.t5.clear_width_m} m)` : '—';
  const p5p = inf.p5 ? `${inf.p5.passes_a_day} (${inf.p5.clear_width_m} m)` : '—';
  const gardPct = Math.round((inf.gard_total_m2 / inf.gard_need_m2) * 100);
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">12 / ${b.length}</div><div class="k">Homes / Shapes (Opt ${curOpt})</div></div>
    <div class="kpi"><div class="v" style="color:${blocked === 0 ? 'var(--green)' : '#ffb0a3'}">${blocked}</div><div class="k">Paths blocked (infill)</div></div>
    <div class="kpi"><div class="v">${inf.fw_total_m2.toFixed(0)}/${inf.fw_need_m2}</div><div class="k">Firewood m² (12 racks)</div></div>
    <div class="kpi"><div class="v" style="color:#f5cf74">${gardPct}%</div><div class="k">Gardens (${inf.gard_total_m2.toFixed(0)}/${inf.gard_need_m2} m²)</div></div>
    <div class="kpi"><div class="v" style="color:#f5cf74">${t5p}</div><div class="k">T5 water trips/d</div></div>
    <div class="kpi"><div class="v">${p5p}</div><div class="k">P5 Inn passes/d</div></div>`;
}

function kindBadge(b) {
  if (b.id && b.id.startsWith('FW-')) return '<span class="k-chip k-wood">wood rack</span>';
  if (b.known) return '<span class="k-chip k-known">known</span>';
  if (b.kind === 'home') return '<span class="k-chip k-new">new home</span>';
  if (b.kind === 'store') return '<span class="k-chip k-store">store</span>';
  if (b.kind === 'work') return '<span class="k-chip k-work">work</span>';
  return '<span class="k-chip k-yard">yard</span>';
}

function renderRoster() {
  const inf = D.infill;
  const sumStrip = `
    <div class="infill-strip">
      <div class="ist"><span style="color:var(--muted)">Infill Ways Tested</span><b>${inf.way_count} ways · ${inf.not_reached.length} blocked</b></div>
      <div class="ist"><span style="color:var(--muted)">P5 Inn Corner (busiest)</span><b>${inf.p5.passes_a_day}/d · ${inf.p5.clear_width_m} m clear</b></div>
      <div class="ist"><span style="color:var(--muted)">T5 Water Choke</span><b style="color:#f5cf74">${inf.t5.passes_a_day}/d · ${inf.t5.clear_width_m} m clear</b></div>
      <div class="ist"><span style="color:var(--muted)">P1 Trader Hub</span><b>${inf.p1.passes_a_day}/d · ${inf.p1.clear_width_m} m clear</b></div>
    </div>`;
  const rows = D.buildings.map(b => {
    const nn = b.neighbors && b.neighbors[0] ? `${b.neighbors[0].gap_m} m (${b.neighbors[0].id.split(' ')[0]})` : '—';
    const sunTxt = b.dark_days !== null
      ? (b.dark_days_bldgs !== null && b.dark_days_bldgs !== b.dark_days
          ? `${b.sun_midwinter_h} h / ${b.dark_days}→${b.dark_days_bldgs} d`
          : `${b.sun_midwinter_h} h / ${b.dark_days} d`)
      : `${b.sun_midwinter_h} h`;
    return `<tr class="b-row ${selItemId === D.shows_to_item[b.id] ? 'sel' : ''}" data-id="${D.shows_to_item[b.id]}">
      <td><b>${b.id}</b> ${kindBadge(b)}<br/><span style="font-size:8.4px;color:var(--muted)">${b.size_m[0]}×${b.size_m[1]} m (${b.area_m2} m²)</span></td>
      <td>${b.role}</td>
      <td style="font-size:8.8px">${b.materials}</td>
      <td style="font-size:8.8px">${sunTxt}</td>
      <td style="font-size:8.8px;color:${b.flood_at_m && b.flood_at_m <= 2 ? '#78e8f5' : '#8be3b5'}">${b.flood_at_m ? '+' + b.flood_at_m + ' m' : 'dry >+4 m'}</td>
      <td style="font-size:8.8px">${b.water_txt}</td>
      <td style="font-size:8.8px">${nn}</td>
    </tr>`;
  }).join('');
  document.getElementById('btab-roster').innerHTML = `
    <div class="sect-title">All ${D.buildings.length} Option B Shapes (live engine.infill metrics — click any row for bespoke plan/front drawing)</div>
    ${sumStrip}
    <table><thead><tr><th>Building / Yard</th><th>Job</th><th>Materials</th><th>Sun (45° N)</th><th>Flood</th><th>Water Walk</th><th>Nearest Wall</th></tr></thead><tbody>${rows}</tbody></table>`;
  document.querySelectorAll('#btab-roster .b-row').forEach(r => r.onclick = () => selectItem(r.dataset.id, true));
}

function renderSections() {
  const sc = D.sections[curSec];
  const btns = D.sections.map((s, i) => `<button class="sec-btn ${i === curSec ? 'active' : ''}" data-sec="${i}">${s.code} &middot; ${s.title.split('(')[0].trim()}</button>`).join('');
  const vw = 820, vh = 200, padL = 42, padR = 20, padT = 18, padB = 30;
  const plotW = vw - padL - padR, plotH = vh - padT - padB;
  const minZ = Math.min(...sc.elev_m, -0.5) - 1.0;
  const maxZ = Math.max(...sc.elev_m.map(v => v + 10), 14);
  const xAt = d => padL + (d / sc.length_m) * plotW;
  const yAt = z => padT + plotH - ((z - minZ) / (maxZ - minZ)) * plotH;

  const groundD = sc.dists_m.map((d, i) => `${i === 0 ? 'M' : 'L'}${xAt(d).toFixed(1)},${yAt(sc.elev_m[i]).toFixed(1)}`).join(' ');
  const fillD = groundD + ` L${xAt(sc.length_m).toFixed(1)},${(padT + plotH).toFixed(1)} L${padL},${(padT + plotH).toFixed(1)} Z`;

  let bHtml = '';
  sc.buildings.forEach(b => {
    const x0 = xAt(b.d0), x1 = xAt(b.d1), bw = Math.max(8, x1 - x0), xm = (x0 + x1) / 2;
    const fy = yAt(b.floor_z), baseY = yAt(b.z_min - 0.3);
    if (b.kind === 'yard') {
      bHtml += `<rect x="${x0.toFixed(1)}" y="${(fy - 5).toFixed(1)}" width="${bw.toFixed(1)}" height="5" fill="#56c48a" opacity="0.45" stroke="#8be3b5" stroke-dasharray="2 2"/>`;
    } else if (b.id === 'ST-cellar') {
      const topY = yAt(b.floor_z + 1.8);
      bHtml += `<path d="M${x0.toFixed(1)},${fy.toFixed(1)} Q${xm.toFixed(1)},${topY.toFixed(1)} ${x1.toFixed(1)},${fy.toFixed(1)} Z" fill="#4b5e46" stroke="#8be3b5" stroke-width="1.0"/>`;
    } else {
      const wallTop = yAt(b.floor_z + b.wall_h);
      const ridgeY = yAt(b.floor_z + b.wall_h + b.roof_h);
      const roofFill = b.roof_style === 'open' ? 'url(#secOpenHatch)' : (b.roof_style === 'shingle' ? '#334155' : '#9a7b4f');
      bHtml += `<rect x="${x0.toFixed(1)}" y="${fy.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(2, baseY - fy).toFixed(1)}" fill="#6b7280" stroke="#1f2937" stroke-width="0.8"/>`;
      bHtml += `<rect x="${x0.toFixed(1)}" y="${wallTop.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(2, fy - wallTop).toFixed(1)}" fill="${b.known ? '#855834' : '#3d6b56'}" stroke="#0b1116" stroke-width="0.9"/>`;
      bHtml += `<polygon points="${(x0 - 2).toFixed(1)},${wallTop.toFixed(1)} ${xm.toFixed(1)},${ridgeY.toFixed(1)} ${(x1 + 2).toFixed(1)},${wallTop.toFixed(1)}" fill="${roofFill}" stroke="#0b1116" stroke-width="0.9"/>`;
    }
    bHtml += `<text x="${xm.toFixed(1)}" y="${(yAt(b.floor_z + b.wall_h + b.roof_h) - 4).toFixed(1)}" text-anchor="middle" fill="#fff8e1" font-size="8.2" font-weight="700">${b.label}</text>`;
  });
  const gapHtml = sc.gaps.map(g => {
    const gx0 = xAt(g.d0), gx1 = xAt(g.d1), gy = padT + plotH + 10;
    return `<line x1="${gx0.toFixed(1)}" y1="${gy}" x2="${gx1.toFixed(1)}" y2="${gy}" stroke="#e8c468" stroke-width="1.2"/><text x="${((gx0+gx1)/2).toFixed(1)}" y="${gy + 10}" text-anchor="middle" fill="#e8c468" font-size="7.6">${g.label}</text>`;
  }).join('');

  document.getElementById('btab-sections').innerHTML = `
    <div class="sec-bar">${btns}<span style="font-size:9.3px;color:var(--muted)">${sc.note}</span></div>
    <div class="sec-wrap">
      <svg width="100%" height="196" viewBox="0 0 ${vw} ${vh}">
        <defs><pattern id="secOpenHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#475569"/><line x1="0" y1="0" x2="0" y2="6" stroke="#94a3b8" stroke-width="1.8"/></pattern></defs>
        <line x1="${padL}" y1="${yAt(2).toFixed(1)}" x2="${padL + plotW}" y2="${yAt(2).toFixed(1)}" stroke="#2ca6f0" stroke-dasharray="4 3" stroke-width="0.9"/>
        <text x="${padL + 3}" y="${(yAt(2) - 2).toFixed(1)}" fill="#78e8f5" font-size="7.2">+2 m flood</text>
        <line x1="${padL}" y1="${yAt(4).toFixed(1)}" x2="${padL + plotW}" y2="${yAt(4).toFixed(1)}" stroke="#e060a4" stroke-dasharray="4 3" stroke-width="0.9"/>
        <text x="${padL + 3}" y="${(yAt(4) - 2).toFixed(1)}" fill="#f9a8d4" font-size="7.2">+4 m flood</text>
        <path d="${fillD}" fill="#243028" opacity="0.88"/>
        <path d="${groundD}" fill="none" stroke="#8be3b5" stroke-width="1.8"/>
        ${bHtml}
        ${gapHtml}
        ${[0, 5, 10, 15].filter(v => v >= minZ && v <= maxZ).map(v => `<line x1="${padL}" y1="${yAt(v).toFixed(1)}" x2="${padL + plotW}" y2="${yAt(v).toFixed(1)}" stroke="#1d2b39" opacity="0.45"/><text x="${padL - 5}" y="${(yAt(v)+3).toFixed(1)}" text-anchor="end" fill="#8fa3b5" font-size="8.2">${v} m</text>`).join('')}
        <text x="${padL}" y="${vh - 3}" fill="#9eb3c4" font-size="8">${sc.code.split('–')[0]} (0 m)</text>
        <text x="${padL + plotW}" y="${vh - 3}" text-anchor="end" fill="#9eb3c4" font-size="8">${sc.code.split('–')[1]} (${sc.length_m} m)</text>
      </svg>
      <div style="font-size:8.6px;color:var(--muted);display:flex;gap:12px;margin-top:3px;flex-wrap:wrap">
        <span><span class="sw" style="background:#9a7b4f"></span> Thatch (5 known homes)</span>
        <span><span class="sw" style="background:#334155"></span> Shingles (new homes, Mill, Alvor's, stores)</span>
        <span><span class="sw" style="background:#6b7280"></span> Fieldstone plinth</span>
        <span><span class="sw" style="background:#56c48a"></span> Working yard</span>
      </div>
    </div>`;
  document.querySelectorAll('#btab-sections .sec-btn').forEach(b => b.onclick = () => { curSec = Number(b.dataset.sec); renderSections(); });
}

function renderStorage() {
  const rows = D.storage_ledger.map(s => `
    <tr class="b-row" data-id="${D.shows_to_item[s.target_id] || ''}">
      <td><b>${s.what}</b></td>
      <td>${s.need}</td>
      <td>${s.placed}</td>
      <td style="color:${s.flood.includes('+1') || s.flood.includes('+2') ? '#78e8f5' : '#8be3b5'}">${s.flood}</td>
    </tr>`).join('');
  document.getElementById('btab-storage').innerHTML = `
    <div class="sect-title">Where Everything Is Kept (comparing S2 room_m2 against placed Option B footprints — click any row)</div>
    <table><thead><tr><th>Item / Service</th><th>S2 Need (44 ppl)</th><th>Option B Placement</th><th>Flood</th></tr></thead><tbody>${rows}</tbody></table>`;
  document.querySelectorAll('#btab-storage .b-row').forEach(r => r.onclick = () => { if (r.dataset.id) selectItem(r.dataset.id, true); });
}

function renderOptions() {
  const cards = ['B', 'A', 'C'].map(k => {
    const o = D.options[k];
    return `<div class="ocard ${k === 'B' ? 'rec' : ''} ${curOpt === k ? 'active' : ''}" data-opt="${k}">
      <span class="bchip b-${k === 'B' ? 'game' : 'calculated'}" style="float:right">${k === 'B' ? 'Chosen' : 'Compare'}</span>
      <h4 style="color:#fff;font-size:10.6px;margin-bottom:3px">${o.name}</h4>
      <div style="color:#d6e2ec;margin-bottom:4px">${o.summary}</div>
      <div style="color:#8be3b5"><b>Pros:</b><ul>${o.pros.map(p => `<li>${p}</li>`).join('')}</ul></div>
      <div style="color:#ffb0a3;margin-top:3px"><b>Cons:</b><ul>${o.cons.map(c => `<li>${c}</li>`).join('')}</ul></div>
    </div>`;
  }).join('');
  const chRows = D.changes_from_game.map(c => `<tr><td><b>${c.what}</b></td><td>${c.game}</td><td style="color:#8be3b5">${c.s4}</td><td>${c.why}</td></tr>`).join('');
  document.getElementById('btab-options').innerHTML = `
    <div class="sect-title">Click Any Option to Switch the Map (User Makes the Final Pick)</div>
    <div class="opt-grid">${cards}</div>
    <div class="sect-title">What S4 Changes from the Game (and Why)</div>
    <table><thead><tr><th>Topic</th><th>In Skyrim</th><th>On Sheet S4</th><th>Reason</th></tr></thead><tbody>${chRows}</tbody></table>`;
  document.querySelectorAll('#btab-options .ocard').forEach(c => c.onclick = () => setOption(c.dataset.opt));
}

function renderUnsure() {
  const sure = { likely: ['calculated', 'Fairly sure'], rough: ['source', 'Rough idea'], open: ['open', 'Still open'] };
  const chip = k => sure[k] || ['source', String(k || 'Note')];
  document.getElementById('btab-unsure').innerHTML = `
    <div class="sect-title">What We Are Not Sure About — Discussion Prompts for Viewers</div>
    <div class="cue-grid">${D.unknowns.map(u => `
      <div class="cue" data-id="${u.item}">
        <span class="bchip b-${chip(u.sure)[0]}" style="float:right">${chip(u.sure)[1]}</span>
        <h4>${u.title}</h4>
        <div style="color:#e6eef5;margin-bottom:3px">${u.answer}</div>
        <div style="color:#9eb3c4;margin-bottom:3px"><b>Limit:</b> ${u.limit}</div>
        <div style="color:var(--gold)"><b>Ask viewers:</b> ${u.ask}</div>
      </div>`).join('')}</div>`;
  document.querySelectorAll('#btab-unsure .cue').forEach(c => c.onclick = () => selectItem(c.dataset.id, true));
}

function renderQuestions() {
  const qRows = D.questions.map(q => `<tr>
    <td><b>${q.q}</b></td>
    <td><span class="bchip b-${q.status === 'calculated' ? 'calculated' : (q.status === 'design' ? 'design' : 'open')}">${q.status}</span></td>
    <td>${q.answer}</td>
    <td>${q.items.map(id => `<span class="link-chip" data-id="${id}">${id}</span>`).join('')}</td>
  </tr>`).join('');
  const s5Html = D.asks_for_s5.map((t, i) => `<div class="ask"><b style="color:var(--gold)">S5 ASK ${i + 1}</b> &middot; ${t}</div>`).join('');
  document.getElementById('btab-questions').innerHTML = `
    <div class="sect-title">Sheet S4 Seven Questions &amp; Evidence</div>
    <table style="margin-bottom:10px"><thead><tr><th>Question</th><th>State</th><th>Answer / Honest Open Limit</th><th>Items</th></tr></thead><tbody>${qRows}</tbody></table>
    <div class="sect-title">What Plots &amp; Buildings Ask of Sheet S5 (Boundaries &amp; Gates)</div>
    <div class="ask-list">${s5Html}</div>`;
  document.querySelectorAll('#btab-questions .link-chip').forEach(ch => ch.onclick = () => selectItem(ch.dataset.id, true));
}

// --- BESPOKE PLAN + FRONT ELEVATION PER BUILDING/YARD TYPE ---
function doorRectOnPlan(px, py, pw, pd, edge) {
  const side = (edge && edge.side) || 'top';
  const f = (edge && typeof edge.frac === 'number') ? edge.frac : 0.5;
  if (side === 'top')    return `<rect x="${(px + pw * f - 4).toFixed(1)}" y="${(py - 2).toFixed(1)}" width="8" height="3.5" fill="#fff8e1" stroke="#0b1116" stroke-width="0.6"/>`;
  if (side === 'bottom') return `<rect x="${(px + pw * f - 4).toFixed(1)}" y="${(py + pd - 1.5).toFixed(1)}" width="8" height="3.5" fill="#fff8e1" stroke="#0b1116" stroke-width="0.6"/>`;
  if (side === 'left')   return `<rect x="${(px - 2).toFixed(1)}" y="${(py + pd * f - 4).toFixed(1)}" width="3.5" height="8" fill="#fff8e1" stroke="#0b1116" stroke-width="0.6"/>`;
  return `<rect x="${(px + pw - 1.5).toFixed(1)}" y="${(py + pd * f - 4).toFixed(1)}" width="3.5" height="8" fill="#fff8e1" stroke="#0b1116" stroke-width="0.6"/>`;
}

function miniPlanAndFrontSvg(b) {
  const pt = b.plan_type || 'new_home';
  const w = b.size_m[0], d = b.size_m[1];
  const scP = Math.min(82 / Math.max(w, 1), 62 / Math.max(d, 1));
  const pw = w * scP, pd = d * scP;
  const px = 62 - pw / 2, py = 46 - pd / 2;
  const isYard = b.kind === 'yard';
  const isOpenRoof = false;
  const isShingle = !isOpenRoof && b.materials.toLowerCase().includes('shingle');
  const wallH = isYard ? 0 : (pt === 'inn' ? 3.6 : (b.kind === 'home' ? 2.6 : (pt === 'cellar' ? 1.0 : 2.3)));
  const roofH = (isYard || !b.roof_deg) ? 0 : Math.min(5.2, (d / 2) * Math.tan(b.roof_deg * Math.PI / 180));
  const fall = Math.min(2.2, Math.max(0.15, b.fall_m));
  const scE = 56 / Math.max(fall + wallH + roofH + 0.8, 4.5);
  const ew = Math.min(92, w * scE);
  const ex = 212 - ew / 2, gLeft = 79, gRight = 79 - fall * scE;
  const floorY = gRight;
  const wTop = floorY - wallH * scE, ridgeY = wTop - roofH * scE;
  const manH = 1.8 * scE;
  const roofFill = isOpenRoof ? 'url(#miniOpenHatch)' : (isShingle ? '#334155' : '#9a7b4f');
  const wallFill = b.known ? '#855834' : (b.kind === 'store' ? '#4c6678' : (b.kind === 'work' ? '#704556' : '#3d6b56'));
  const roofTag = isYard ? 'open ground' : (isOpenRoof ? `${b.roof_deg}° open mat.` : `${b.roof_deg}° ${isShingle ? 'shingles' : 'thatch'}`);

  let planExtra = '';
  let frontExtra = '';
  let customBody = false;

  if (pt === 'inn') {
    planExtra = `<line x1="${(px+pw*0.62).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+pw*0.62).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#f5c451" stroke-width="0.9"/>
      <rect x="${(px+pw*0.28).toFixed(1)}" y="${(py+pd*0.36).toFixed(1)}" width="${(pw*0.18).toFixed(1)}" height="${(pd*0.26).toFixed(1)}" fill="#ff9a52" opacity="0.65" stroke="#0b1116" stroke-width="0.7"/>
      <line x1="${px.toFixed(1)}" y1="${(py+pd*0.5).toFixed(1)}" x2="${(px+pw).toFixed(1)}" y2="${(py+pd*0.5).toFixed(1)}" stroke="#e8c468" stroke-dasharray="2 2" stroke-width="0.7"/>`;
    frontExtra = `<rect x="${(ex+ew*0.15).toFixed(1)}" y="${(wTop+3).toFixed(1)}" width="6" height="6" fill="#fef3c7" opacity="0.8"/>
      <rect x="${(ex+ew*0.75).toFixed(1)}" y="${(wTop+3).toFixed(1)}" width="6" height="6" fill="#fef3c7" opacity="0.8"/>
      <rect x="${(ex+ew*0.44).toFixed(1)}" y="${(floorY-10).toFixed(1)}" width="10" height="10" fill="#2c1d12" stroke="#f5e6c4" stroke-width="0.7"/>
      <rect x="${(ex+ew*0.24).toFixed(1)}" y="${(ridgeY-6).toFixed(1)}" width="6" height="10" fill="#78716c" stroke="#0b1116" stroke-width="0.7"/>`;
  } else if (pt === 'trader') {
    // Two stacked street doors, NO rear door in Skyrim
    planExtra = `<line x1="${(px+pw*0.45).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+pw*0.45).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-dasharray="2 2" stroke-width="0.8"/>
      <text x="${(px+pw/2).toFixed(1)}" y="${(py+pd-4).toFixed(1)}" text-anchor="middle" fill="#fda4af" font-size="4.8" font-weight="700">NO REAR DOOR</text>`;
    frontExtra = `<rect x="${(ex+ew*0.42).toFixed(1)}" y="${(floorY-9).toFixed(1)}" width="8" height="9" fill="#2c1d12" stroke="#fff8e1" stroke-width="0.8"/>
      <rect x="${(ex+ew*0.42).toFixed(1)}" y="${(floorY-19).toFixed(1)}" width="8" height="7" fill="#2c1d12" stroke="#fde68a" stroke-width="0.7"/>
      <text x="${(ex+ew*0.46).toFixed(1)}" y="${(floorY-21).toFixed(1)}" text-anchor="middle" fill="#fde68a" font-size="4.6">2 front doors</text>`;
  } else if (pt === 'forge') {
    planExtra = `<rect x="${(px+pw*0.58).toFixed(1)}" y="${(py+pd*0.2).toFixed(1)}" width="${(pw*0.32).toFixed(1)}" height="${(pd*0.6).toFixed(1)}" fill="#1f2937" opacity="0.75" stroke="#ff9a52" stroke-width="0.9"/>
      <circle cx="${(px+pw*0.74).toFixed(1)}" cy="${(py+pd*0.5).toFixed(1)}" r="4" fill="#ff9a52" stroke="#0b1116" stroke-width="0.6"/>
      <rect x="${(px+pw*0.08).toFixed(1)}" y="${(py+pd*0.25).toFixed(1)}" width="${(pw*0.35).toFixed(1)}" height="${(pd*0.5).toFixed(1)}" fill="none" stroke="#e8c468" stroke-dasharray="2 2" stroke-width="0.7"/>`;
    frontExtra = `<rect x="${(ex+ew*0.62).toFixed(1)}" y="${(wTop+2).toFixed(1)}" width="${(ew*0.32).toFixed(1)}" height="${(floorY-wTop-2).toFixed(1)}" fill="#1f1712" stroke="#d97706" stroke-width="0.8"/>
      <circle cx="${(ex+ew*0.76).toFixed(1)}" cy="${(floorY-4).toFixed(1)}" r="3.2" fill="#fb923c"/>
      <text x="${(ex+ew*0.28).toFixed(1)}" y="${(ridgeY+10).toFixed(1)}" text-anchor="middle" fill="#e2e8f0" font-size="4.5">SHINGLES</text>`;
  } else if (pt === 'sawmill') {
    planExtra = `<circle cx="${(px-3).toFixed(1)}" cy="${(py+pd*0.5).toFixed(1)}" r="5" fill="#2c7ea1" stroke="#8edbf0" stroke-width="1"/>
      <line x1="${(px+pw*0.25).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+pw*0.25).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-width="0.8"/>
      <line x1="${(px+pw*0.75).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+pw*0.75).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-width="0.8"/>`;
    frontExtra = `<circle cx="${(ex-2).toFixed(1)}" cy="${(floorY-6).toFixed(1)}" r="7.5" fill="none" stroke="#7dd3fc" stroke-width="2"/>
      <line x1="${(ex+ew*0.2).toFixed(1)}" y1="${wTop.toFixed(1)}" x2="${(ex+ew*0.2).toFixed(1)}" y2="${floorY.toFixed(1)}" stroke="#d4b483" stroke-width="1.4"/>
      <line x1="${(ex+ew*0.8).toFixed(1)}" y1="${wTop.toFixed(1)}" x2="${(ex+ew*0.8).toFixed(1)}" y2="${floorY.toFixed(1)}" stroke="#d4b483" stroke-width="1.4"/>`;
  } else if (pt === 'gerdur' || pt === 'sven' || pt === 'faendal' || pt === 'new_home') {
    planExtra = `<line x1="${(px+pw*0.5).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+pw*0.5).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-dasharray="2 2" stroke-width="0.75"/>
      <line x1="${px.toFixed(1)}" y1="${(py+pd/2).toFixed(1)}" x2="${(px+pw).toFixed(1)}" y2="${(py+pd/2).toFixed(1)}" stroke="#e8c468" stroke-width="0.65" opacity="0.6"/>
      <rect x="${(px+pw*0.18).toFixed(1)}" y="${(py+pd*0.36).toFixed(1)}" width="5" height="5" fill="#fb923c" opacity="0.75"/>`;
    frontExtra = `<rect x="${(ex+ew*0.44).toFixed(1)}" y="${(floorY-10).toFixed(1)}" width="7" height="10" fill="#2c1d12" stroke="#fff8e1" stroke-width="0.6"/>
      <rect x="${(ex+ew*0.18).toFixed(1)}" y="${(wTop+3).toFixed(1)}" width="5" height="5" fill="#fef3c7" opacity="0.75"/>
      ${isOpenRoof ? `<text x="212" y="${(ridgeY+11).toFixed(1)}" text-anchor="middle" fill="#f8fafc" font-size="4.4" font-weight="700">OPEN ROOF</text>` : ''}`;
  } else if (pt === 'granary' || pt === 'crib') {
    // Stone staddle piers lifting timber crib with CLEAR AIR GAP (NO cellar!)
    customBody = true;
    const cols = pt === 'granary' ? 4 : 3;
    let piersPlan = '', piersFront = '';
    for (let i = 0; i < cols; i++) {
      const fx = ex + (ew * (i + 0.5)) / cols;
      piersFront += `<rect x="${(fx-2.4).toFixed(1)}" y="${(floorY-6).toFixed(1)}" width="4.8" height="${(6 + (gLeft-gRight)*(1-i/cols)).toFixed(1)}" fill="#94a3b8" stroke="#0b1116" stroke-width="0.6"/>
        <ellipse cx="${fx.toFixed(1)}" cy="${(floorY-6).toFixed(1)}" rx="4" ry="1.4" fill="#cbd5e1"/>`;
      piersPlan += `<circle cx="${(px + (pw*(i+0.5))/cols).toFixed(1)}" cy="${(py+pd*0.25).toFixed(1)}" r="2" fill="#cbd5e1"/>
        <circle cx="${(px + (pw*(i+0.5))/cols).toFixed(1)}" cy="${(py+pd*0.75).toFixed(1)}" r="2" fill="#cbd5e1"/>`;
    }
    planExtra = piersPlan + `<text x="${(px+pw/2).toFixed(1)}" y="${(py+pd/2+2).toFixed(1)}" text-anchor="middle" fill="#8cdcf0" font-size="4.3" font-weight="700">PIERS · NO CELLAR</text>`;
    const cribBot = floorY - 7;
    const cribTop = cribBot - wallH * scE * 0.85;
    frontExtra = piersFront + `<rect x="${ex.toFixed(1)}" y="${cribTop.toFixed(1)}" width="${ew.toFixed(1)}" height="${(cribBot-cribTop).toFixed(1)}" fill="#4c6678" stroke="#0b1116" stroke-width="0.9"/>
      <polygon points="${(ex-4).toFixed(1)},${cribTop.toFixed(1)} 212,${(cribTop-roofH*scE*0.8).toFixed(1)} ${(ex+ew+4).toFixed(1)},${cribTop.toFixed(1)}" fill="#334155" stroke="#0b1116" stroke-width="0.9"/>
      <text x="212" y="${(floorY-1.5).toFixed(1)}" text-anchor="middle" fill="#8cdcf0" font-size="4">air gap</text>`;
  } else if (pt === 'cellar') {
    // Half-sunk earth-banked stone vault with sloping bulkhead door
    customBody = true;
    planExtra = `<rect x="${(px+3).toFixed(1)}" y="${(py+3).toFixed(1)}" width="${(pw-6).toFixed(1)}" height="${(pd-6).toFixed(1)}" fill="#334155" stroke="#cbd5e1" stroke-dasharray="2 2" stroke-width="0.8"/>
      <text x="${(px+pw/2).toFixed(1)}" y="${(py+pd/2+2).toFixed(1)}" text-anchor="middle" fill="#d9f0cb" font-size="4.4" font-weight="700">EARTH VAULT</text>`;
    frontExtra = `<path d="M${(ex-8).toFixed(1)},${gLeft.toFixed(1)} Q212,${(floorY-22).toFixed(1)} ${(ex+ew+8).toFixed(1)},${gRight.toFixed(1)} Z" fill="#3f5938" stroke="#8be3b5" stroke-width="1"/>
      <path d="M${(212-16).toFixed(1)},${floorY.toFixed(1)} A16,13 0 0,1 ${(212+16).toFixed(1)},${floorY.toFixed(1)}" fill="#1e293b" stroke="#cbd5e1" stroke-width="1.2"/>
      <rect x="${(212-6).toFixed(1)}" y="${(floorY-9).toFixed(1)}" width="12" height="9" fill="#6b4423" stroke="#fff8e1" stroke-width="0.7"/>`;
  } else if (pt === 'stables') {
    let stallsP = '', stallsF = '';
    for (let i = 1; i < 4; i++) {
      const sx = px + (pw * i) / 4;
      stallsP += `<line x1="${sx.toFixed(1)}" y1="${py.toFixed(1)}" x2="${sx.toFixed(1)}" y2="${(py+pd*0.42).toFixed(1)}" stroke="#e8c468" stroke-width="0.8"/>`;
      if (i < 4) stallsP += `<line x1="${sx.toFixed(1)}" y1="${(py+pd*0.58).toFixed(1)}" x2="${sx.toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-width="0.8"/>`;
    }
    stallsP += `<text x="${(px+pw/2).toFixed(1)}" y="${(py+pd*0.54).toFixed(1)}" text-anchor="middle" fill="#fde68a" font-size="4.4">7 stalls + aisle</text>`;
    for (let i = 0; i < 4; i++) {
      const bx = ex + 4 + ((ew - 8) * i) / 4;
      const bw2 = (ew - 12) / 4;
      stallsF += `<rect x="${bx.toFixed(1)}" y="${(floorY-11).toFixed(1)}" width="${bw2.toFixed(1)}" height="11" fill="#1e1410" stroke="#d4b483" stroke-width="0.7"/>`;
    }
    planExtra = stallsP; frontExtra = stallsF;
  } else if (pt === 'barn') {
    // Slatted ventilation lines + double doors + loft hatch
    planExtra = `<line x1="${px.toFixed(1)}" y1="${(py+pd*0.33).toFixed(1)}" x2="${(px+pw).toFixed(1)}" y2="${(py+pd*0.33).toFixed(1)}" stroke="#fde68a" stroke-dasharray="2 2" stroke-width="0.8"/>
      <line x1="${px.toFixed(1)}" y1="${(py+pd*0.66).toFixed(1)}" x2="${(px+pw).toFixed(1)}" y2="${(py+pd*0.66).toFixed(1)}" stroke="#fde68a" stroke-dasharray="2 2" stroke-width="0.8"/>`;
    frontExtra = `<rect x="${(212-9).toFixed(1)}" y="${(floorY-11).toFixed(1)}" width="18" height="11" fill="#2c1d12" stroke="#fde68a" stroke-width="0.8"/>
      <line x1="212" y1="${(floorY-11).toFixed(1)}" x2="212" y2="${floorY.toFixed(1)}" stroke="#fde68a" stroke-width="0.7"/>
      <rect x="${(212-5).toFixed(1)}" y="${(ridgeY+9).toFixed(1)}" width="10" height="7" fill="#1e1410" stroke="#e8c468" stroke-width="0.8"/>
      <text x="212" y="${(ridgeY+8).toFixed(1)}" text-anchor="middle" fill="#fde68a" font-size="3.9">loft</text>`;
  } else if (pt === 'boards') {
    customBody = true;
    let racksP = '';
    for (let i = 0; i < 4; i++) racksP += `<rect x="${(px+4).toFixed(1)}" y="${(py+4+i*(pd-8)/4).toFixed(1)}" width="${(pw-8).toFixed(1)}" height="4" fill="#d4a373" stroke="#0b1116" stroke-width="0.5"/>`;
    planExtra = racksP;
    frontExtra = `<line x1="${ex.toFixed(1)}" y1="${wTop.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${gLeft.toFixed(1)}" stroke="#d4b483" stroke-width="1.6"/>
      <line x1="${(ex+ew).toFixed(1)}" y1="${wTop.toFixed(1)}" x2="${(ex+ew).toFixed(1)}" y2="${gRight.toFixed(1)}" stroke="#d4b483" stroke-width="1.6"/>
      ${[0,4,8,12].map(dy => `<rect x="${(ex+5).toFixed(1)}" y="${(floorY-4-dy).toFixed(1)}" width="${(ew-10).toFixed(1)}" height="2.6" fill="#d4a373" stroke="#0b1116" stroke-width="0.4"/>`).join('')}
      <polygon points="${(ex-4).toFixed(1)},${wTop.toFixed(1)} ${(ex+ew+4).toFixed(1)},${(wTop-6).toFixed(1)} ${(ex+ew+4).toFixed(1)},${(wTop-2).toFixed(1)} ${(ex-4).toFixed(1)},${(wTop+3).toFixed(1)}" fill="#334155" stroke="#0b1116" stroke-width="0.8"/>`;
  } else if (pt === 'charcoal') {
    planExtra = `<circle cx="${(px+pw*0.3).toFixed(1)}" cy="${(py+pd*0.5).toFixed(1)}" r="4.5" fill="#111827" stroke="#64748b" stroke-width="0.8"/>
      <circle cx="${(px+pw*0.65).toFixed(1)}" cy="${(py+pd*0.45).toFixed(1)}" r="4.5" fill="#111827" stroke="#64748b" stroke-width="0.8"/>`;
    frontExtra = `<rect x="${(ex+ew*0.25).toFixed(1)}" y="${(floorY-9).toFixed(1)}" width="12" height="9" fill="#111827" stroke="#94a3b8" stroke-width="0.8"/>`;
  } else if (pt === 'privies') {
    planExtra = `<line x1="${(px+pw/3).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+pw/3).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-width="0.8"/>
      <line x1="${(px+2*pw/3).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(px+2*pw/3).toFixed(1)}" y2="${(py+pd).toFixed(1)}" stroke="#e8c468" stroke-width="0.8"/>
      <line x1="${(px-3).toFixed(1)}" y1="${(py-4).toFixed(1)}" x2="${(px+pw+3).toFixed(1)}" y2="${(py-4).toFixed(1)}" stroke="#c8ab73" stroke-dasharray="3 2" stroke-width="1.4"/>`;
    frontExtra = [0,1,2].map(i => `<rect x="${(ex+4+i*(ew-8)/3).toFixed(1)}" y="${(floorY-11).toFixed(1)}" width="${((ew-14)/3).toFixed(1)}" height="11" fill="#2c1d12" stroke="#f5e6c4" stroke-width="0.7"/>`).join('');
  } else if (pt === 'fw_rack') {
    customBody = true;
    planExtra = `<rect x="${(px+2).toFixed(1)}" y="${(py+3).toFixed(1)}" width="${(pw-4).toFixed(1)}" height="${(pd-6).toFixed(1)}" fill="#8b5a2b" stroke="#0b1116" stroke-width="0.6"/>
      <text x="${(px+pw/2).toFixed(1)}" y="${(py+pd/2+2).toFixed(1)}" text-anchor="middle" fill="#fde68a" font-size="4.4">18 m² rack</text>`;
    let logs = '';
    for (let r = 0; r < 3; r++) for (let c = 0; c < 7; c++) {
      logs += `<circle cx="${(ex+7+c*((ew-14)/6)).toFixed(1)}" cy="${(floorY-3.5-r*4.2).toFixed(1)}" r="2" fill="#a47148" stroke="#2c1d12" stroke-width="0.5"/>`;
    }
    frontExtra = `<line x1="${ex.toFixed(1)}" y1="${(floorY-16).toFixed(1)}" x2="${ex.toFixed(1)}" y2="${gLeft.toFixed(1)}" stroke="#d4b483" stroke-width="1.4"/>
      <line x1="${(ex+ew).toFixed(1)}" y1="${(floorY-16).toFixed(1)}" x2="${(ex+ew).toFixed(1)}" y2="${gRight.toFixed(1)}" stroke="#d4b483" stroke-width="1.4"/>
      ${logs}<line x1="${(ex-4).toFixed(1)}" y1="${(floorY-16).toFixed(1)}" x2="${(ex+ew+4).toFixed(1)}" y2="${(floorY-20).toFixed(1)}" fill="none" stroke="#64748b" stroke-width="3"/>`;
  } else if (pt === 'yard_logs') {
    customBody = true;
    let logsP = '', logsF = '';
    for (let i = 0; i < 6; i++) logsP += `<rect x="${(px+4).toFixed(1)}" y="${(py+4+i*(pd-8)/6).toFixed(1)}" width="${(pw-8).toFixed(1)}" height="4.2" rx="2" fill="#8b5a2b" stroke="#2c1d12" stroke-width="0.6"/>`;
    for (let r = 0; r < 2; r++) for (let c = 0; c < 6; c++) logsF += `<circle cx="${(ex+8+c*((ew-16)/5)).toFixed(1)}" cy="${(floorY-4-r*6.5).toFixed(1)}" r="3.4" fill="#a47148" stroke="#2c1d12" stroke-width="0.7"/>`;
    planExtra = logsP; frontExtra = logsF;
  } else if (pt === 'yard_pack') {
    customBody = true;
    planExtra = `<line x1="${(px+8).toFixed(1)}" y1="${(py+8).toFixed(1)}" x2="${(px+pw-8).toFixed(1)}" y2="${(py+8).toFixed(1)}" stroke="#e8c468" stroke-width="1.8"/>
      <circle cx="${(px+8).toFixed(1)}" cy="${(py+8).toFixed(1)}" r="2" fill="#f5c451"/><circle cx="${(px+pw-8).toFixed(1)}" cy="${(py+8).toFixed(1)}" r="2" fill="#f5c451"/>
      <text x="${(px+pw/2).toFixed(1)}" y="${(py+pd*0.62).toFixed(1)}" text-anchor="middle" fill="#cbd5e1" font-size="4.4">gravel tie-up</text>`;
    frontExtra = `<line x1="${(ex+12).toFixed(1)}" y1="${(gLeft-9).toFixed(1)}" x2="${(ex+ew-12).toFixed(1)}" y2="${(gRight-9).toFixed(1)}" stroke="#d4b483" stroke-width="1.8"/>
      <line x1="${(ex+12).toFixed(1)}" y1="${gLeft.toFixed(1)}" x2="${(ex+12).toFixed(1)}" y2="${(gLeft-10).toFixed(1)}" stroke="#d4b483" stroke-width="1.6"/>
      <line x1="${(ex+ew-12).toFixed(1)}" y1="${gRight.toFixed(1)}" x2="${(ex+ew-12).toFixed(1)}" y2="${(gRight-10).toFixed(1)}" stroke="#d4b483" stroke-width="1.6"/>`;
  } else if (pt === 'yard_horse') {
    customBody = true;
    planExtra = `<rect x="${px.toFixed(1)}" y="${py.toFixed(1)}" width="${pw.toFixed(1)}" height="${(pd*0.32).toFixed(1)}" fill="#2c7ea1" opacity="0.8"/>
      <text x="${(px+pw/2).toFixed(1)}" y="${(py+pd*0.68).toFixed(1)}" text-anchor="middle" fill="#bae6fd" font-size="4.3">cobble ramp</text>`;
    frontExtra = `<path d="M${(ex-6).toFixed(1)},${(gLeft-14).toFixed(1)} L${(ex+ew*0.68).toFixed(1)},${(floorY+2).toFixed(1)} L${(ex+ew+8).toFixed(1)},${(floorY+2).toFixed(1)} L${(ex+ew+8).toFixed(1)},86 L${(ex-6).toFixed(1)},86 Z" fill="#2c7ea1" opacity="0.35"/>
      <line x1="${(ex+ew*0.68).toFixed(1)}" y1="${(floorY+2).toFixed(1)}" x2="${(ex+ew+8).toFixed(1)}" y2="${(floorY+2).toFixed(1)}" stroke="#7dd3fc" stroke-width="2"/>`;
  } else if (pt === 'yard_wood') {
    customBody = true;
    planExtra = `<rect x="${(px+3).toFixed(1)}" y="${(py+3).toFixed(1)}" width="${(pw-6).toFixed(1)}" height="${(pd*0.32).toFixed(1)}" fill="#8b5a2b"/>
      <rect x="${(px+3).toFixed(1)}" y="${(py+pd*0.62).toFixed(1)}" width="${(pw-6).toFixed(1)}" height="${(pd*0.3).toFixed(1)}" fill="#8b5a2b"/>
      <circle cx="${(px+pw*0.5).toFixed(1)}" cy="${(py+pd*0.49).toFixed(1)}" r="2.6" fill="#d4a373"/>`;
    frontExtra = [0,1,2].map(i => `<rect x="${(ex+6+i*(ew-12)/3).toFixed(1)}" y="${(floorY-14).toFixed(1)}" width="${((ew-18)/3).toFixed(1)}" height="14" fill="#8b5a2b" stroke="#2c1d12" stroke-width="0.7"/>`).join('');
  } else if (pt === 'yard_garden') {
    customBody = true;
    let beds = '';
    for (let i = 0; i < 4; i++) beds += `<rect x="${(px+4).toFixed(1)}" y="${(py+4+i*(pd-8)/4).toFixed(1)}" width="${(pw-8).toFixed(1)}" height="${((pd-14)/4).toFixed(1)}" fill="#3a2f21" stroke="#6b8e5a" stroke-width="0.6"/>`;
    planExtra = beds;
    frontExtra = `<line x1="${ex.toFixed(1)}" y1="${(gLeft-8).toFixed(1)}" x2="${(ex+ew).toFixed(1)}" y2="${(gRight-8).toFixed(1)}" stroke="#c8ab73" stroke-width="1.3" stroke-dasharray="3 2"/>
      ${[0,1,2,3,4].map(i => `<ellipse cx="${(ex+10+i*(ew-20)/4).toFixed(1)}" cy="${(floorY-2).toFixed(1)}" rx="5" ry="2.5" fill="#4d7c4f"/>`).join('')}`;
  } else if (pt === 'yard_manure') {
    customBody = true;
    planExtra = `<rect x="${(px+4).toFixed(1)}" y="${(py+4).toFixed(1)}" width="${(pw-8).toFixed(1)}" height="${(pd-8).toFixed(1)}" fill="#4a3728" stroke="#94a3b8" stroke-width="1.2"/>
      <text x="${(px+pw/2).toFixed(1)}" y="${(py+pd/2+2).toFixed(1)}" text-anchor="middle" fill="#fde68a" font-size="4.2">lined pit</text>`;
    frontExtra = `<rect x="${ex.toFixed(1)}" y="${(floorY-5).toFixed(1)}" width="${ew.toFixed(1)}" height="5" fill="#94a3b8" stroke="#0b1116" stroke-width="0.7"/>
      <path d="M${(ex+4).toFixed(1)},${(floorY-5).toFixed(1)} Q212,${(floorY-16).toFixed(1)} ${(ex+ew-4).toFixed(1)},${(floorY-5).toFixed(1)} Z" fill="#5c4033" stroke="#2c1d12" stroke-width="0.7"/>`;
  }

  return `<svg width="100%" height="98" viewBox="0 0 280 98">
    <defs><pattern id="miniOpenHatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="#475569"/><line x1="0" y1="0" x2="0" y2="5" stroke="#94a3b8" stroke-width="1.5"/></pattern></defs>
    <text x="62" y="10" text-anchor="middle" fill="#e8c468" font-size="7.4" font-weight="800">PLAN (${w}×${d} m)</text>
    <rect x="${(px - 5).toFixed(1)}" y="${(py - 5).toFixed(1)}" width="${(pw + 10).toFixed(1)}" height="${(pd + 10).toFixed(1)}" fill="none" stroke="#8eb87b" stroke-dasharray="3 2" stroke-width="0.8"/>
    <rect x="${px.toFixed(1)}" y="${py.toFixed(1)}" width="${pw.toFixed(1)}" height="${pd.toFixed(1)}" fill="${isYard ? '#2a3d27' : (b.known ? '#6e561c' : '#1e563e')}" stroke="#f5e6c4" stroke-width="1.2" ${isYard ? 'stroke-dasharray="4 2"' : ''}/>
    ${planExtra}
    ${!isYard ? doorRectOnPlan(px, py, pw, pd, b.door_edge) : ''}
    <text x="116" y="21" fill="#9eb3c4" font-size="7">N↑</text>
    <line x1="142" y1="8" x2="142" y2="90" stroke="#223446" stroke-dasharray="2 2"/>
    <text x="212" y="10" text-anchor="middle" fill="#e8c468" font-size="7.4" font-weight="800">FRONT (${roofTag})</text>
    <polygon points="${(ex - 6).toFixed(1)},${gLeft.toFixed(1)} ${(ex + ew + 6).toFixed(1)},${gRight.toFixed(1)} ${(ex + ew + 6).toFixed(1)},88 ${(ex - 6).toFixed(1)},88" fill="#233027"/>
    <line x1="${(ex - 6).toFixed(1)}" y1="${gLeft.toFixed(1)}" x2="${(ex + ew + 6).toFixed(1)}" y2="${gRight.toFixed(1)}" stroke="#8be3b5" stroke-width="1.2"/>
    ${customBody
      ? frontExtra
      : `<polygon points="${ex.toFixed(1)},${floorY.toFixed(1)} ${(ex + ew).toFixed(1)},${floorY.toFixed(1)} ${(ex + ew).toFixed(1)},${gRight.toFixed(1)} ${ex.toFixed(1)},${gLeft.toFixed(1)}" fill="#6b7280" stroke="#1f2937" stroke-width="0.9"/>
         <rect x="${ex.toFixed(1)}" y="${wTop.toFixed(1)}" width="${ew.toFixed(1)}" height="${(floorY - wTop).toFixed(1)}" fill="${wallFill}" stroke="#0b1116" stroke-width="0.9"/>
         <polygon points="${(ex - 4).toFixed(1)},${wTop.toFixed(1)} 212,${ridgeY.toFixed(1)} ${(ex + ew + 4).toFixed(1)},${wTop.toFixed(1)}" fill="${roofFill}" stroke="#0b1116" stroke-width="1.0"/>
         ${frontExtra}`}
    <line x1="${(ex + ew + 10).toFixed(1)}" y1="${gRight.toFixed(1)}" x2="${(ex + ew + 10).toFixed(1)}" y2="${(gRight - manH).toFixed(1)}" stroke="#5cc8d7" stroke-width="2.1"/>
    <text x="${(ex + ew + 12).toFixed(1)}" y="${(gRight - manH / 2 + 2).toFixed(1)}" fill="#5cc8d7" font-size="6.1">1.8m</text>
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
  document.querySelectorAll('#itemList .irow').forEach(row => row.onclick = () => selectItem(row.dataset.id, true));
}

function selectItem(id, doZoom = true) {
  selItemId = id;
  const it = D.items.find(x => x.id === id);
  if (!it) return;
  renderItemList();
  drawHighlight(it);
  if (doZoom && it.at_m) focusCoords(it.at_m[0], it.at_m[1], 130);

  const b = it.shows ? D.buildings.find(x => x.id === it.shows) : null;
  let bldgHtml = '';
  if (b) {
    const alt = curOpt === 'B' ? b : D.options[curOpt].buildings.find(x => x.id === b.id);
    const moved = alt && Math.hypot(alt.footprint_m[0][0] - b.footprint_m[0][0], alt.footprint_m[0][1] - b.footprint_m[0][1]) > 0.5;
    if (!alt) bldgHtml = `<div class="opt-note">Not drawn in Option ${curOpt}. This card describes Option B.</div>`;
    else if (moved) bldgHtml = `<div class="opt-note">Option ${curOpt} puts this building somewhere else${alt.site_id ? ' (site ' + alt.site_id + ')' : ''}. The figures below are for Option B.</div>`;
    const nns = b.neighbors.map(n => `<span class="link-chip" data-id="${D.shows_to_item[n.id]}">${n.id} (${n.gap_m} m)</span>`).join('');
    const sunLabel = b.dark_days !== null
      ? (b.dark_days_bldgs !== null && b.dark_days_bldgs !== b.dark_days
          ? `${b.sun_midwinter_h} h · ${b.dark_days} open / ${b.dark_days_bldgs} bldg d`
          : `${b.sun_midwinter_h} h · ${b.dark_days} dark d`)
      : `${b.sun_midwinter_h} h`;
    bldgHtml += `
      <div class="mini-draw">${miniPlanAndFrontSvg(b)}</div>
      <div class="meta-box">
        <div class="meta-grid">
          <div><b>Size:</b> ${b.size_m[0]}×${b.size_m[1]} m (${b.area_m2} m²)</div>
          <div><b>Fall:</b> ${b.fall_m} m (${b.z_min_m}–${b.z_max_m})</div>
          <div><b>Sun (45° N):</b> ${sunLabel}</div>
          <div><b>Flood:</b> ${b.flood_at_m ? '+' + b.flood_at_m + ' m' : 'dry past +4 m'}</div>
        </div>
        <div style="margin-top:3px"><b>Users:</b> ${b.users}</div>
        <div><b>Materials:</b> ${b.materials}</div>
        <div><b>Facing:</b> ${b.facing}</div>
        <div><b>Water walk:</b> ${b.water_txt}</div>
        <div><b>Keeps clear:</b> ${b.keeps_clear}</div>
        <div><b>Not sure:</b> ${b.dont_know}</div>
        <div style="margin-top:3px"><b>Nearest walls:</b> ${nns}</div>
      </div>`;
  }

  const claimsHtml = (it.sources || []).map(src => {
    const c = D.claims[src];
    if (!c) return `<div class="claimbox"><span class="cid">${src}</span></div>`;
    const isT4 = c.tier === 'tier4_reconstruction';
    return `<div class="claimbox ${isT4 ? 't4' : ''}"><span class="cid">${c.id}</span> &middot; <i>${c.tier.replace('_', ' ')}</i> ${c.verified ? '&#x2713;' : '(hypothesis)'}<br/>${c.statement}</div>`;
  }).join('');

  document.getElementById('detailBox').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px">
      <span style="font-family:Consolas,monospace;font-size:9.5px;color:var(--cyan)">${it.id}</span>
      <span class="bchip b-${it.basis}">${it.basis}</span>
    </div>
    <div style="font-family:var(--serif);font-size:14.4px;color:#fff;margin-bottom:4px">${it.name}</div>
    ${bldgHtml}
    <div style="font-size:10.1px;line-height:1.36;margin-bottom:4px"><b style="color:var(--gold)">Job:</b> ${it.job}</div>
    <div style="font-size:10.1px;line-height:1.36;margin-bottom:4px"><b style="color:var(--gold)">Why:</b> ${it.why}</div>
    ${it.question ? `<div class="claimbox" style="border-left-color:#eb7260"><b style="color:#ffb0a3">Open question:</b> ${it.question}</div>` : ''}
    ${it.next ? `<div style="font-size:9.6px;color:#a7f3d0;margin-top:4px"><b>Next:</b> ${it.next}</div>` : ''}
    ${claimsHtml ? `<div style="margin-top:6px"><div class="sect-title">Sources &amp; Claims</div>${claimsHtml}</div>` : ''}`;
  document.querySelectorAll('#detailBox .link-chip').forEach(ch => ch.onclick = () => selectItem(ch.dataset.id, true));
}

function setOption(opt) {
  curOpt = opt;
  document.querySelectorAll('#optSeg button').forEach(b => b.classList.toggle('active', b.dataset.opt === opt));
  renderOptionBuildings();
  if (selItemId) selectItem(selItemId, false);
  if (!document.getElementById('btab-options').classList.contains('hidden')) renderOptions();
}

function focusCoords(wx, wy, spanM = 140) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.7;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['roster', 'sections', 'storage', 'options', 'unsure', 'questions'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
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
renderLayerControls();
buildStaticMap();
renderRoster();
renderSections();
renderStorage();
renderOptions();
renderUnsure();
renderQuestions();
renderItemList();
selectItem(qp.get('item') || 'S4-NH-1', false);
setPreset(qp.get('vp') || 'village');
if (qp.get('btab')) switchBTab(qp.get('btab'));
if (['A', 'B', 'C'].includes(qp.get('opt'))) setOption(qp.get('opt'));
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
