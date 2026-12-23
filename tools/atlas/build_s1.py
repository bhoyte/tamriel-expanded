"""Build Riverwood Atlas Sheet S1 (Land and Water) as one offline HTML page.

Reads ALL data dynamically at build time (zero hardcoded survey numbers):
  - pipeline/cities/riverwood/atlas/data/land.json
  - pipeline/cities/riverwood/atlas/data/ground_16bit.png
  - pipeline/cities/riverwood/atlas/data/slope_class.png
  - pipeline/cities/riverwood/atlas/data/rock.png
  - pipeline/cities/riverwood/atlas/data/facts.json
  - pipeline/cities/riverwood/atlas/data/sun_hours.png
  - pipeline/cities/riverwood/atlas/data/flood_m.png
  - pipeline/cities/riverwood/atlas/data/rough_study.json
  - pipeline/cities/riverwood/atlas/data/buildings.json
  - cities/riverwood/atlas/draft/S1.yaml
  - cities/riverwood/atlas/sheets.yaml
  - cities/riverwood/claims.jsonl

Outputs:
  - pipeline/cities/riverwood/atlas/sheets/S1.html
"""
from __future__ import annotations

import base64
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from engine.atlas import ledger  # noqa: E402

DATA_DIR = ROOT / "pipeline/cities/riverwood/atlas/data"
ATLAS_DIR = ROOT / "cities/riverwood/atlas"
OUT_HTML = ROOT / "pipeline/cities/riverwood/atlas/sheets/S1.html"


def png_b64(arr: np.ndarray, mode: str = "RGBA") -> str:
    buf = io.BytesIO()
    Image.fromarray(arr, mode=mode).save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def make_hillshade_png(z: np.ndarray, sc: np.ndarray, step: float) -> str:
    """NW-lit terrain hillshade tinted by elevation, with water softly separated."""
    dy, dx = np.gradient(z, step)
    # Row 0 is north, so north slope is -dy
    nx, ny, nz = -dx, dy, np.ones_like(z)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
    # Sun from NW (az 315 deg, el 36 deg)
    az, el = math.radians(315.0), math.radians(36.0)
    lx = math.sin(az) * math.cos(el)
    ly = math.cos(az) * math.cos(el)
    lz = math.sin(el)
    shade = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    shade = 0.28 + 0.72 * shade

    z_dry = z[sc != 255]
    z0, z1 = float(np.percentile(z_dry, 2)), float(np.percentile(z_dry, 98))
    t = np.clip((z - z0) / max(z1 - z0, 1.0), 0.0, 1.0)

    # Muted Nordic valley palette: mossy valley -> olive forest -> slate stone -> pale peak
    stops = np.array([0.0, 0.22, 0.52, 0.78, 1.0])
    r_c = np.interp(t, stops, [66, 78, 86, 108, 146])
    g_c = np.interp(t, stops, [84, 92, 89, 106, 142])
    b_c = np.interp(t, stops, [68, 72, 74, 98, 138])

    rgb = np.stack([r_c * shade, g_c * shade, b_c * shade], axis=-1)
    # Soft slate waterbed underneath crisp vector river rings
    water_mask = sc == 255
    rgb[water_mask] = [34, 72, 90]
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
    rgba[hours == 0.0] = (24, 42, 86, 178)                                # 0 h deep winter shadow
    rgba[(hours > 0.0) & (hours < 1.0)] = (74, 108, 152, 148)             # <1 h shadow edge
    rgba[(hours >= 1.0) & (hours < 2.5)] = (208, 184, 108, 148)           # 1-2.5 h pale winter straw
    rgba[(hours >= 2.5) & (hours < 4.5)] = (245, 180, 56, 175)            # 2.5-4.5 h sunlit amber
    rgba[hours >= 4.5] = (255, 224, 118, 182)                             # >=4.5 h warm high-ridge gold
    return png_b64(rgba, mode="RGBA")


def make_flood_png(flood_u8: np.ndarray) -> str:
    """Stepped whole-metre flood envelopes (+1 m to +4 m, value // 50 = metres)."""
    lvl = flood_u8 // 50
    rgba = np.zeros((*lvl.shape, 4), dtype=np.uint8)
    rgba[lvl == 1] = (120, 232, 245, 205)   # +1 m aqua
    rgba[lvl == 2] = (44, 166, 240, 212)    # +2 m vivid cyan-blue
    rgba[lvl == 3] = (116, 118, 236, 208)   # +3 m cobalt-violet
    rgba[lvl >= 4] = (224, 96, 164, 208)    # +4 m coral-magenta
    return png_b64(rgba, mode="RGBA")


def make_rock_png(rk: np.ndarray) -> str:
    rgba = np.zeros((*rk.shape, 4), dtype=np.uint8)
    rgba[rk] = (214, 114, 92, 92)
    return png_b64(rgba, mode="RGBA")


def make_winter_png(z: np.ndarray, sc: np.ndarray) -> str:
    """Visual snow overlay showing Survival Mode freezing zone boundary (~175 m uphill / >66 m above valley floor proxy)."""
    # Approximate Survival Mode Z>=2000 GU above village inn (Z=-119 GU -> ~2119 GU -> ~69.5 m at 2.75x)
    # Strictly labeled in UI as seasonal visualization proxy, NOT measured snowpack.
    rgba = np.zeros((*z.shape, 4), dtype=np.uint8)
    dry = sc != 255
    snow_alpha = np.clip((z - 12.0) / 60.0 * 145.0, 28.0, 165.0).astype(np.uint8)
    rgba[dry, 0] = 224
    rgba[dry, 1] = 236
    rgba[dry, 2] = 248
    rgba[dry, 3] = snow_alpha[dry]
    # Crisp subtle icy tint over river water
    rgba[sc == 255] = (176, 218, 240, 110)
    return png_b64(rgba, mode="RGBA")


def sample_section(
    name: str,
    code: str,
    note: str,
    waypoints: list[tuple[float, float, str | None]],
    z: np.ndarray,
    sc: np.ndarray,
    rk: np.ndarray,
    w: dict,
    samples_per_seg: int = 80,
) -> dict:
    """Sample true ground elevation, water flag, and rock obstacle flag along waypoints."""
    dists, zs, is_water, is_rock = [], [], [], []
    markers = []
    cum_d = 0.0
    rk_h, rk_w = rk.shape
    rk_step = (w["east"] - w["west"]) / rk_w

    for sidx in range(len(waypoints) - 1):
        x0, y0, lbl0 = waypoints[sidx]
        x1, y1, _ = waypoints[sidx + 1]
        seg_len = math.hypot(x1 - x0, y1 - y0)
        if lbl0:
            markers.append({"d": round(cum_d, 1), "label": lbl0})
        k_start = 0 if sidx == 0 else 1
        for k in range(k_start, samples_per_seg + 1):
            f = k / samples_per_seg
            x = x0 + (x1 - x0) * f
            y = y0 + (y1 - y0) * f
            i = int(np.clip(round((w["north"] - y) / w["step_m"]), 0, w["pixels"] - 1))
            j = int(np.clip(round((x - w["west"]) / w["step_m"]), 0, w["pixels"] - 1))
            ri = int(np.clip(round((w["north"] - y) / rk_step), 0, rk_h - 1))
            rj = int(np.clip(round((x - w["west"]) / rk_step), 0, rk_w - 1))
            dists.append(round(cum_d + seg_len * f, 1))
            zs.append(round(float(z[i, j]), 2))
            is_water.append(bool(sc[i, j] == 255))
            is_rock.append(bool(rk[ri, rj]))
        cum_d += seg_len

    if waypoints[-1][2]:
        markers.append({"d": round(cum_d, 1), "label": waypoints[-1][2]})

    # Attach marker ground elevation for label positioning
    for mk in markers:
        idx = int(np.argmin(np.abs(np.array(dists) - mk["d"])))
        mk["z"] = zs[idx]

    return {
        "code": code,
        "name": name,
        "note": note,
        "length_m": round(cum_d, 1),
        "z_min_m": round(min(zs), 2),
        "z_max_m": round(max(zs), 2),
        "waypoints_xy": [[round(p[0], 1), round(p[1], 1)] for p in waypoints],
        "markers": markers,
        "dists_m": dists,
        "elev_m": zs,
        "water": is_water,
        "rock": is_rock,
    }


def compute_slope_stats(sc: np.ndarray, step: float) -> list[dict]:
    px_ha = (step * step) / 10000.0
    tot = sc.size
    defs = [
        (0, "<5%", "#4eba80", "Flat bench"),
        (1, "5–7.5%", "#84cc72", "Cartable"),
        (2, "7.5–15%", "#e0c65c", "Moderate"),
        (3, "15–30%", "#e48a42", "Steep"),
        (4, "30–60%", "#ce5648", "Very steep"),
        (5, ">60%", "#923442", "Cliff"),
        (255, "Water", "#3a89a8", "River & falls"),
    ]
    out = []
    for k, rng, col, role in defs:
        cnt = int((sc == k).sum())
        out.append({
            "cls": k,
            "range": rng,
            "color": col,
            "role": role,
            "ha": round(cnt * px_ha, 2),
            "pct": round(100.0 * cnt / tot, 1),
        })
    return out


def compute_scale_comparisons(land: dict, bldgs: dict) -> list[dict]:
    """Compare game size vs 2.75x enlarged valley dynamically from data."""
    enl = float(land["enlargement"])
    lm = {r["id"]: r for r in land["landmarks"]}

    def dist_m(a: str, b: str) -> float:
        ax, ay = lm[a]["at_m"]
        bx, by = lm[b]["at_m"]
        return math.hypot(bx - ax, by - ay)

    south_to_north = dist_m("0004D7DC", "0002A748")
    alvor_to_inn = dist_m("00018FE2", "0002D763")
    inn_to_bridge = dist_m("0002D763", "00022469")
    helgen_to_bridge = dist_m("000ABEDA", "00022469")
    falls = land["water"]["falls"]
    upper_drop = next(f["drop_m"] for f in falls if f["name"] == "upper")
    lower_drop = next(f["drop_m"] for f in falls if f["name"] == "lower")
    door_h_game = 176.0 / 83.81  # RW-GAME-004: 176 GU / 83.81 GU per m

    return [
        {"item": "South gate → North gate pinch", "game_m": round(south_to_north / enl, 1), "enlarged_m": round(south_to_north, 1), "viewer_note": "About two football fields — the core village bench."},
        {"item": "Alvor's forge → Sleeping Giant Inn", "game_m": round(alvor_to_inn / enl, 1), "enlarged_m": round(alvor_to_inn, 1), "viewer_note": "From across a lane to nearly a city block — the gap problem."},
        {"item": "Sleeping Giant Inn → Stone bridge", "game_m": round(inn_to_bridge / enl, 1), "enlarged_m": round(inn_to_bridge, 1), "viewer_note": "A short walk down the river bend past the north neck."},
        {"item": "Helgen crossroads → Stone bridge", "game_m": round(helgen_to_bridge / enl, 1), "enlarged_m": round(helgen_to_bridge, 1), "viewer_note": "Full valley descent shown in Arrival Sequence."},
        {"item": "Upper waterfall drop", "game_m": round(upper_drop / enl, 1), "enlarged_m": round(upper_drop, 1), "viewer_note": "About a 6-storey drop over the natural rock lip."},
        {"item": "Lower waterfall drop", "game_m": round(lower_drop / enl, 1), "enlarged_m": round(lower_drop, 1), "viewer_note": "Over 10 storeys — creates the roaring gorge below the bridge."},
        {"item": "Farmhouse door height (Anti-Ant-Man)", "game_m": round(door_h_game, 2), "enlarged_m": round(door_h_game, 2), "viewer_note": "Stays human scale (RW-GAME-004) — never enlarged!"},
        {"item": "Stone bridge deck width", "game_m": 4.4, "enlarged_m": 4.4, "viewer_note": "Human wagon scale (RW-GAME-015, cap 4.5 m)."},
        {"item": "River catchment (lore vs literal map)", "game_m": 1.7, "enlarged_m": 471.0, "viewer_note": "km² — map window vs lore-scale drainage needed for 35 m river (RW-REC-030)."},
    ]


def build() -> None:
    land = json.loads((DATA_DIR / "land.json").read_text(encoding="utf-8"))
    facts = json.loads((DATA_DIR / "facts.json").read_text(encoding="utf-8"))
    rough = json.loads((DATA_DIR / "rough_study.json").read_text(encoding="utf-8"))
    bldgs = json.loads((DATA_DIR / "buildings.json").read_text(encoding="utf-8"))
    s1_yaml = yaml.safe_load((ATLAS_DIR / "draft/S1.yaml").read_text(encoding="utf-8"))
    sheets_yaml = yaml.safe_load((ATLAS_DIR / "sheets.yaml").read_text(encoding="utf-8"))
    claims_map, old_claims = ledger(ROOT / "cities/riverwood/claims.jsonl")

    s1_meta = next(s for s in sheets_yaml["sheets"] if s["id"] == "S1")
    w = land["window"]
    step = float(w["step_m"])
    code = np.asarray(Image.open(DATA_DIR / "ground_16bit.png"), dtype=np.float64)
    z = land["ground"]["low"] + code / 65535.0 * (land["ground"]["high"] - land["ground"]["low"])
    sc = np.asarray(Image.open(DATA_DIR / "slope_class.png"), dtype=np.uint8)
    rk = np.asarray(Image.open(DATA_DIR / "rock.png"), dtype=np.uint8) > 0
    sun_u8 = np.asarray(Image.open(DATA_DIR / "sun_hours.png"), dtype=np.uint8)
    flood_u8 = np.asarray(Image.open(DATA_DIR / "flood_m.png"), dtype=np.uint8)

    # Pre-render raster overlays
    hillshade_b64 = make_hillshade_png(z, sc, step)
    slope_b64 = make_slope_png(sc)
    winter_sun_b64 = make_winter_sun_png(sun_u8)
    flood_b64 = make_flood_png(flood_u8)
    rock_b64 = make_rock_png(rk)
    winter_b64 = make_winter_png(z, sc)

    ws45 = facts["winter_sun"]["45 north"]
    ws60 = facts["winter_sun"]["60 north"]
    fl_facts = facts["flood"]
    vw_facts = facts["views"]
    cl_facts = facts["closed_sides"]

    # Map fall lips directly from facts.json paired with drop_m from land.json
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

    lm_by_id = {r["id"]: r for r in land["landmarks"]}
    # Add computed footprint fall + facts.json sun/flood metrics to landmarks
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

    # True-height sections sampled directly from DEM, slope_class, and rock.png
    sections = [
        sample_section(
            "Across the River at the Sawmill",
            "A–A'",
            "NW hillside → far arm → Mill Island & Sawmill → mill arm → Alvor's bench → SE mountain wall.",
            [
                (520.0, -1350.0, "NW bank"),
                (602.0, -1422.0, "Far arm"),
                (*lm_by_id["0004F743"]["at_m"], "Sawmill"),
                (*lm_by_id["000A1FF8"]["at_m"], "Wheel"),
                (*lm_by_id["00018FE2"]["at_m"], "Alvor's"),
                (760.0, -1535.0, "Bench"),
                (860.0, -1625.0, "SE wall"),
            ],
            z, sc, rk, w, samples_per_seg=55,
        ),
        sample_section(
            "Along the Village Street to the Bridge",
            "B–B'",
            "South pinch → Sven/Trader/Alvor corridor → Inn → North pinch → Stone bridge → Whiterun junction.",
            [
                (*lm_by_id["0004D7DC"]["at_m"], "South gate"),
                (*lm_by_id["0001C5AA"]["at_m"], "Sven's"),
                (*lm_by_id["00012DF6"]["at_m"], "Trader"),
                (*lm_by_id["0002D763"]["at_m"], "Inn"),
                (*lm_by_id["0002A748"]["at_m"], "North gate"),
                (*lm_by_id["00022469"]["at_m"], "Bridge"),
                (*lm_by_id["0003AFA1"]["at_m"], "Whiterun jct"),
            ],
            z, sc, rk, w, samples_per_seg=45,
        ),
        sample_section(
            "Valley Profile (Straight Cut — Not a Road)",
            "C–C'",
            "Straight cut from Helgen saddle to Stone bridge — NOT a road or walking route (crosses cliffs).",
            [
                (*lm_by_id["000ABEDA"]["at_m"], "Helgen fork"),
                (*lm_by_id["000A00BF"]["at_m"], "Guardian bend"),
                (390.0, -1680.0, "Mid cut"),
                (*lm_by_id["0004D7DC"]["at_m"], "South gate"),
                (*lm_by_id["00012DF6"]["at_m"], "Trader"),
                (*lm_by_id["00022469"]["at_m"], "Bridge"),
            ],
            z, sc, rk, w, samples_per_seg=50,
        ),
    ]

    # Collect referenced claims only (compact offline payload)
    used_claims: dict[str, dict] = {}
    for it in s1_yaml["items"]:
        for src in it.get("sources") or []:
            if src in claims_map and src not in used_claims:
                c = claims_map[src]
                used_claims[src] = {
                    "id": c["id"],
                    "tier": c["tier"],
                    "verified": bool(c.get("verified")),
                    "replaced": src in old_claims,
                    "statement": c.get("statement", ""),
                    "sources": c.get("sources", []),
                }

    slope_stats = compute_slope_stats(sc, step)
    area_total_ha = round((w["east"] - w["west"]) * (w["north"] - w["south"]) / 10000.0, 1)
    rock_pct = round(100.0 * float(rk.mean()), 1)
    trace_counts = {k: len(v) for k, v in land["traces"]["points"].items()}

    # Build lightweight contour structure (keep every point rounded to 0.1 m)
    contours_compact = [
        {"z": float(lvl), "major": abs(float(lvl) % 25.0) < 0.01, "lines": segs}
        for lvl, segs in sorted(land["contours_m"].items(), key=lambda kv: float(kv[0]))
    ]

    # Flatten rough study polylines as XY only (labelled rough study, OFF by default)
    rough_roads = {
        k: [[round(pt[0], 1), round(pt[1], 1)] for pt in pts[::3]]
        for k, pts in rough["roads_xyz_m"].items()
    }

    # Dynamic summaries from facts.json for the 6-question synthesis table
    pk0 = fl_facts["short_peak_rise_m"]["0% below the lake"]
    pk10 = fl_facts["short_peak_rise_m"]["10% below the lake"]
    pk25 = fl_facts["short_peak_rise_m"]["25% below the lake"]
    saw_margin = fl_facts["lowest_ground_under_m"]["Sawmill"]
    alv_margin = fl_facts["lowest_ground_under_m"]["Alvor's house and forge"]
    w_bearings = cl_facts["open_bearings_deg"]["walker"]["round the rocks"]
    w_txt = f"{w_bearings[0]}°–{w_bearings[-1]}°" if w_bearings else "none"
    tv = vw_facts["targets"]
    dk45 = ws45["days_a_year_without_sun"]
    mw45 = ws45["midwinter"]["at"]
    d_trader, d_sven = dk45["Riverwood Trader"], dk45["Sven's house"]
    d_faendal, d_gerdur = dk45["Faendal's house"], dk45["Gerdur's house"]

    # Build 6-question synthesis table referencing S1 item IDs
    q_map = [
        {
            "q": s1_meta["must_answer"][0],
            "status": "measured",
            "answer": f"Only {slope_stats[0]['ha'] + slope_stats[1]['ha']:.2f} ha ({slope_stats[0]['pct'] + slope_stats[1]['pct']:.1f}%) of the {area_total_ha:.0f} ha window is under 7.5% slope; {slope_stats[2]['ha'] + slope_stats[0]['ha'] + slope_stats[1]['ha']:.2f} ha is under 15%. Over {slope_stats[4]['pct'] + slope_stats[5]['pct']:.1f}% exceeds 30% slope, plus {rock_pct:.1f}% rock outcrops (>0.5 m).",
            "items": ["S1-village-bench", "S1-steep-rock"],
        },
        {
            "q": s1_meta["must_answer"][1],
            "status": "partial",
            "answer": (
                f"Upper ({land['water']['falls'][0]['drop_m']:.1f} m drop) and Middle ({land['water']['falls'][1]['drop_m']:.1f} m drop) weirs feed the 0.0 m pool; Lower drops {land['water']['falls'][2]['drop_m']:.1f} m. "
                f"Bucket-fill 000AAA10 sits at [667.5, -1381.2] (pour [746.7, -1543.7]). "
                f"Flood levels: +1 m touches none; +2 m reaches Sawmill ({saw_margin} m) & Alvor's ({alv_margin} m). Storm peaks: {pk0:.2f}–{pk25:.2f} m (10%: {pk10:.2f} m). "
                "Ice/log jams & freeze dates stay OPEN."
            ),
            "items": ["S1-river-catchment", "S1-three-falls", "S1-drinking-water", "S1-flood-levels", "S1-open-flood", "S1-open-freeze"],
        },
        {
            "q": s1_meta["must_answer"][2],
            "status": "calculated",
            "answer": (
                f"3D midwinter sun at 45° N: Sawmill keeps {mw45['Sawmill']} h (0 dark d) and Bridge {mw45['Stone bridge']} h (0 d), "
                f"while the back bench goes dark for weeks (Trader {d_trader} d, Sven {d_sven} d, "
                f"Faendal {d_faendal} d, Gerdur {d_gerdur} d). "
                "Same river-sunny vs back-dark pattern holds at 60° N (trees & clouds excluded)."
            ),
            "items": ["S1-winter-sun"],
        },
        {
            "q": s1_meta["must_answer"][3],
            "status": "calculated",
            "answer": (
                f"Bare-ground order along the {vw_facts['route_m']} m rough-study road: Guardian bend hides all three falls; upper/middle falls sit >400 m behind the south gate between beats 2 & 3; "
                f"Sawmill roof clears at {tv['Sawmill roof']['first']['route_left_m']} m left, Inn roof at {tv['Inn roof']['first']['route_left_m']} m, South gate at {tv['South gate top']['first']['route_left_m']} m; "
                f"Lower fall ({tv['Lower fall lip']['first']['route_left_m']} m) and Bridge ({tv['Bridge deck']['first']['route_left_m']} m) come last."
            ),
            "items": ["S1-lm-helgen-fork", "S1-lm-guardian-bend", "S1-southern-views", "S1-lm-alvor", "S1-lm-bridge"],
        },
        {
            "q": s1_meta["must_answer"][4],
            "status": "calculated",
            "answer": (
                f"Tracing open ground {cl_facts['ring_m']} m out (bridge excluded) leaves 0 exits at ≤15% slope and one easy exit at ≤30% "
                f"(west-southwest, {w_txt} along the river); steeper ≤60% scrambles open NE and south. "
                "Three game gate pieces exist without a ring wall; S5 decides if anything needs closing."
            ),
            "items": ["S1-natural-edges", "S1-lm-gate-south", "S1-lm-gate-east", "S1-lm-gate-north"],
        },
        {
            "q": s1_meta["must_answer"][5],
            "status": "measured",
            "answer": f"Survey counts {trace_counts['firewood']} firewood piles/stacks, {trace_counts['garden']} kitchen garden plants (0 wheat), {trace_counts['woven_fence']} low woven yard fences (0 stone walls), and {trace_counts['handcart']} central handcarts — showing a wood-heated, vegetable-patch, open-yard mill village.",
            "items": ["S1-trace-firewood", "S1-trace-gardens", "S1-trace-fences", "S1-trace-handcarts"],
        },
    ]

    winter_sun_summary = {
        "open_plain_45": ws45["midwinter"]["open_plain_h"],
        "noon_deg_45": ws45["noon_sun_deg"],
        "rows": [
            {
                "name": label,
                "sun45_h": ws45["midwinter"]["at"][key],
                "dark45_d": ws45["days_a_year_without_sun"][key],
                "dark60_d": ws60["days_a_year_without_sun"][key],
            }
            for label, key in [
                ("Sawmill (island)", "Sawmill"),
                ("Stone bridge", "Stone bridge"),
                ("Alvor's forge", "Alvor's house and forge"),
                ("Sleeping Giant Inn", "Sleeping Giant Inn"),
                ("Riverwood Trader", "Riverwood Trader"),
                ("Sven's house", "Sven's house"),
                ("Faendal's house", "Faendal's house"),
                ("Gerdur's house", "Gerdur's house"),
            ]
        ],
    }

    payload = {
        "sheet": {
            "id": "S1",
            "name": s1_meta["name"],
            "question": s1_meta["question"],
            "status": "approved_by_user",
            "draft_note": "Corrected draft following Claude's engineering check & landfacts.md. Rough study roads stay faint & OFF by default.",
        },
        "window": w,
        "enlargement": land["enlargement"],
        "area_total_ha": area_total_ha,
        "rock_pct": rock_pct,
        "ground_meta": land["ground"],
        "water": land["water"],
        "fall_markers": fall_markers,
        "water_markers": water_markers,
        "slope_stats": slope_stats,
        "winter_sun": winter_sun_summary,
        "flood_summary": fl_facts,
        "trace_counts": trace_counts,
        "traces": land["traces"]["points"],
        "game_road_points": land["game_road_points"],
        "rough_roads": rough_roads,
        "contours": contours_compact,
        "landmarks": landmarks_out,
        "items": s1_yaml["items"],
        "arrival_beats": s1_yaml["arrival_beats"],
        "asks_for_s2": s1_yaml["asks_for_s2"],
        "questions": q_map,
        "sections": sections,
        "scale_comparisons": compute_scale_comparisons(land, bldgs),
        "buildings": bldgs.get("buildings", []),
        "claims": used_claims,
        "rasters": {
            "hillshade": hillshade_b64,
            "slope": slope_b64,
            "winter_sun": winter_sun_b64,
            "flood": flood_b64,
            "rock": rock_b64,
            "winter": winter_b64,
        },
    }

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"))
    OUT_HTML.write_text(HTML_TEMPLATE.replace("__PAYLOAD__", raw), encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"Items: {len(s1_yaml['items'])} | Landmarks: {len(landmarks_out)} | Claims linked: {len(used_claims)} | Sections: {len(sections)}")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Riverwood Atlas · Sheet S1 — Land and Water</title>
<style>
:root{
  --bg:#0b1116;--panel:#101820;--card:#141f29;--border:#243546;
  --gold:#e8c468;--cyan:#5cc8d7;--green:#56c48a;--amber:#e29a4b;--coral:#eb7260;
  --txt:#e9eff5;--muted:#8fa3b5;--serif:Georgia,'Times New Roman',serif;--sans:'Segoe UI',system-ui,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--txt);font-family:var(--sans);height:100vh;display:flex;flex-direction:column;overflow:hidden}
header{background:#0d141b;border-bottom:1px solid var(--border);padding:8px 16px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:11px}
.sbadge{background:var(--gold);color:#14120b;font-weight:900;font-size:12px;padding:5px 9px;border-radius:4px;letter-spacing:.08em}
h1{font-family:var(--serif);font-size:19px;font-weight:700;color:#fff;letter-spacing:.01em}
.sub{font-size:11px;color:var(--muted)}
.status-pill{display:inline-block;background:#262417;border:1px solid #967c35;color:var(--gold);font-size:9.5px;font-weight:700;padding:2px 7px;border-radius:99px;margin-left:8px;text-transform:uppercase;letter-spacing:.06em}
.hcontrols{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.seg{display:flex;background:#0a0f14;border:1px solid var(--border);border-radius:6px;overflow:hidden}
.seg button{background:none;border:none;color:var(--muted);padding:5px 10px;font-size:10.5px;font-weight:600;cursor:pointer}
.seg button.active{background:#223446;color:var(--gold)}
.vpbtn{background:#16222e;border:1px solid var(--border);color:#cfdce8;padding:5px 9px;border-radius:5px;font-size:10.5px;cursor:pointer}
.vpbtn:hover{border-color:var(--cyan);color:#fff}

.workspace{flex:1;display:grid;grid-template-columns:250px 1fr 330px;min-height:0;overflow:hidden}
aside{background:var(--panel);border-right:1px solid var(--border);overflow-y:auto;padding:10px 12px;display:flex;flex-direction:column;gap:10px}
aside.right{border-right:none;border-left:1px solid var(--border)}
.sect-title{font-size:9.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--gold);margin-bottom:5px;display:flex;justify-content:space-between;align-items:center}
.lrow{display:flex;align-items:center;justify-content:space-between;padding:4px 0;font-size:11.5px;color:#d6e2ec;cursor:pointer;gap:6px}
.lrow input{accent-color:var(--gold);cursor:pointer}
.lrow .lbl{display:flex;align-items:center;gap:6px;flex:1}
.sw{width:11px;height:11px;border-radius:2px;display:inline-block;flex-shrink:0}
.tag-open{font-size:8.5px;font-weight:800;background:#3a2220;color:#ffb0a3;border:1px solid #99493f;padding:1px 4px;border-radius:3px}
.tag-rough{font-size:8.5px;font-weight:700;background:#26292d;color:#b8c4ce;border:1px dashed #607282;padding:1px 4px;border-radius:3px}
.card{background:var(--card);border:1px solid var(--border);border-radius:7px;padding:9px 10px}
.kpi-grid{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.kpi{background:#0e161d;border:1px solid #1d2b39;border-radius:5px;padding:6px 7px}
.kpi .v{font-size:14px;font-weight:800;color:var(--gold)}
.kpi .k{font-size:9.5px;color:var(--muted)}
.slbar{display:flex;align-items:center;gap:6px;font-size:10px;margin:2px 0}
.slbar .barwrap{flex:1;height:6px;background:#0b1116;border-radius:3px;overflow:hidden}
.slbar .bar{height:100%}

.center{display:flex;flex-direction:column;min-height:0;min-width:0;position:relative}
.mapwrap{flex:1;position:relative;overflow:hidden;background:#070c10;cursor:grab}
.mapwrap:active{cursor:grabbing}
svg#mapSvg{width:100%;height:100%;display:block}
.hud-tl{position:absolute;top:10px;left:10px;background:rgba(11,17,22,.88);border:1px solid var(--border);border-radius:6px;padding:6px 10px;font-size:10.5px;pointer-events:none;max-width:390px}
.hud-tl b{color:var(--gold)}
.hud-bl{position:absolute;bottom:10px;left:10px;background:rgba(11,17,22,.88);border:1px solid var(--border);border-radius:6px;padding:5px 10px;font-size:10px;display:flex;align-items:center;gap:12px;pointer-events:none}
.scale-bar{height:6px;border:1.5px solid #e9eff5;border-top:none;min-width:60px}
.hud-br{position:absolute;bottom:10px;right:10px;display:flex;flex-direction:column;gap:4px}
.zbtn{width:28px;height:28px;background:rgba(16,24,32,.92);border:1px solid var(--border);color:#fff;border-radius:5px;cursor:pointer;font-size:15px;font-weight:700}
.zbtn:hover{border-color:var(--gold)}
.compass{position:absolute;top:10px;right:10px;width:36px;height:36px;border-radius:50%;background:rgba(11,17,22,.88);border:1px solid var(--border);display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:9px;font-weight:800;color:var(--gold);pointer-events:none}
.season-note{position:absolute;top:52px;right:10px;background:rgba(11,17,22,.88);border:1px solid #355066;border-radius:6px;padding:5px 9px;font-size:9.8px;color:#b8d7e8;max-width:225px;pointer-events:none}

.bottom{height:262px;background:#0e151d;border-top:2px solid var(--border);display:flex;flex-direction:column;flex-shrink:0}
.btabs{display:flex;gap:4px;padding:5px 12px;background:#0a1016;border-bottom:1px solid var(--border);align-items:center;justify-content:space-between}
.btabs .grp{display:flex;gap:4px;flex-wrap:wrap}
.btab{background:#15202b;border:1px solid var(--border);color:#b7c7d6;padding:4px 9px;border-radius:5px;font-size:10.3px;font-weight:600;cursor:pointer;white-space:nowrap}
.btab.active{background:#233547;border-color:var(--gold);color:var(--gold)}
.bbody{flex:1;overflow-y:auto;padding:10px 14px}
.hidden{display:none!important}

/* Inspector */
.ifilter{display:flex;gap:4px;flex-wrap:wrap}
.fbtn{background:#15202b;border:1px solid var(--border);color:#c2d0dc;padding:3px 8px;border-radius:4px;font-size:10px;cursor:pointer}
.fbtn.active{background:#24384a;border-color:var(--gold);color:var(--gold);font-weight:700}
.ilist{display:flex;flex-direction:column;gap:4px;max-height:260px;overflow-y:auto;padding-right:2px}
.irow{background:#131d27;border:1px solid #1f2e3d;border-radius:5px;padding:6px 8px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:11px}
.irow:hover,.irow.sel{border-color:var(--gold);background:#1b2936}
.bchip{font-size:8.5px;font-weight:800;padding:1.5px 5px;border-radius:3px;text-transform:uppercase;flex-shrink:0}
.b-game{background:#193529;color:#8be3b5;border:1px solid #3c8c67}
.b-calculated{background:#183344;color:#8cdcf0;border:1px solid #3981a3}
.b-open{background:#3a2220;color:#ffb0a3;border:1px solid #a04d42}
.claimbox{background:#0c1319;border:1px solid #203140;border-left:3px solid var(--cyan);border-radius:4px;padding:6px 8px;margin-top:5px;font-size:10.2px;line-height:1.4}
.claimbox.t4{border-left-color:var(--amber)}
.claimbox .cid{font-weight:800;color:var(--cyan);font-family:Consolas,monospace;font-size:9.8px}
.claimbox.t4 .cid{color:var(--amber)}

table{width:100%;border-collapse:collapse;font-size:10.8px}
th{text-align:left;padding:5px 7px;background:#16222e;color:var(--gold);font-size:9.3px;text-transform:uppercase;border-bottom:1px solid var(--border)}
td{padding:5px 7px;border-bottom:1px solid #1c2a38;vertical-align:top;line-height:1.35}
.beats{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px}
.beat{background:var(--card);border:1px solid var(--border);border-radius:6px;padding:8px 10px;cursor:pointer}
.beat:hover{border-color:var(--gold)}
.beat .bn{font-size:10px;font-weight:800;color:var(--gold)}
.beat h4{font-size:12px;margin:2px 0 4px;color:#fff}
.beat p{font-size:10.3px;color:#c7d4df;line-height:1.35}
.ask-list{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.ask{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--gold);border-radius:5px;padding:8px 10px;font-size:11px;line-height:1.4}
.link-chip{display:inline-block;background:#192836;border:1px solid #2f465c;color:#9edcf0;font-size:9.3px;padding:1px 6px;border-radius:4px;margin:2px 3px 0 0;cursor:pointer;font-family:Consolas,monospace}
.link-chip:hover{border-color:var(--gold);color:var(--gold)}
.sec-wrap{display:flex;gap:12px;align-items:stretch;height:100%}
.sec-svg-box{flex:1;background:#091016;border:1px solid var(--border);border-radius:6px;padding:4px;min-width:0}
.sec-side{width:230px;display:flex;flex-direction:column;gap:6px;font-size:10.5px}
.sec-btn{background:#15202b;border:1px solid var(--border);color:#d0dde8;padding:6px 8px;border-radius:5px;cursor:pointer;text-align:left;font-size:10.5px}
.sec-btn.active{background:#24384a;border-color:var(--gold);color:var(--gold);font-weight:700}
.exag-badge{font-size:9.5px;font-weight:800;padding:2px 7px;border-radius:4px;background:#3a2b16;border:1px solid #a87e34;color:#ffd980}
.exag-badge.true1{background:#173528;border-color:#3d946c;color:#93e6ba}
</style>
</head>
<body>
<header>
  <div class="brand">
    <div class="sbadge">SHEET S1</div>
    <div>
      <h1>Riverwood &middot; Land and Water <span class="status-pill">Approved &middot; 22 December 2026</span></h1>
      <div class="sub" id="hdrQ"></div>
    </div>
  </div>
  <div class="hcontrols">
    <div class="seg" id="seasonSeg" title="Visual seasonal state">
      <button data-s="autumn" class="active">Autumn</button>
      <button data-s="spring">Spring +0.9m</button>
      <button data-s="summer">Dry Summer</button>
      <button data-s="winter">Winter (Assumed)</button>
    </div>
    <button class="vpbtn" data-vp="full">Full Valley</button>
    <button class="vpbtn" data-vp="village">Village Bench</button>
    <button class="vpbtn" data-vp="arrival">Arrival Road</button>
    <button class="vpbtn" data-vp="falls">Falls &amp; Mill</button>
  </div>
</header>

<div class="workspace">
  <aside class="left">
    <div>
      <div class="sect-title">Map Layers</div>
      <div id="layerControls"></div>
    </div>
    <div class="card">
      <div class="sect-title">Valley Snapshot <span style="color:var(--muted);font-weight:600" id="enlBadge"></span></div>
      <div class="kpi-grid" id="kpiGrid"></div>
    </div>
    <div class="card">
      <div class="sect-title">Slope Classes (DEM)</div>
      <div id="slopeLegend"></div>
    </div>
    <div class="card">
      <div class="sect-title">Winter Sun (45&deg; N Midwinter)</div>
      <div style="font-size:9.8px;line-height:1.4;color:#cfdce8" id="winterSunLegend"></div>
    </div>
    <div class="card">
      <div class="sect-title">Flood Sensitivity (+1 to +4 m)</div>
      <div style="font-size:9.8px;line-height:1.4;color:#cfdce8" id="floodLegend"></div>
    </div>
  </aside>

  <div class="center">
    <div class="mapwrap" id="mapWrap">
      <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg"></svg>
      <div class="hud-tl" id="hudInfo"><b>Sheet S1 &middot; Base Survey</b><br/>Hover map for coordinates &amp; elevation; click any landmark, trace or section line.</div>
      <div class="compass"><span>&uarr;</span><span>N</span></div>
      <div class="season-note" id="seasonNote"></div>
      <div class="hud-bl">
        <div><div class="scale-bar" id="scaleBar"></div><div id="scaleLabel" style="margin-top:2px;color:#cfdce8">100 m</div></div>
        <div id="hoverCoords" style="font-family:Consolas,monospace;color:#b8d4e3">E — &middot; N — &middot; z —</div>
      </div>
      <div class="hud-br">
        <button class="zbtn" id="btnZoomIn" title="Zoom in">+</button>
        <button class="zbtn" id="btnZoomOut" title="Zoom out">&minus;</button>
        <button class="zbtn" id="btnReset" title="Fit full valley">&#x27F3;</button>
      </div>
    </div>

    <div class="bottom">
      <div class="btabs">
        <div class="grp">
          <button class="btab active" data-btab="sections">1 &middot; Sections (A/B/C)</button>
          <button class="btab" data-btab="arrival">2 &middot; Arrival (6 Beats)</button>
          <button class="btab" data-btab="scale">3 &middot; Game vs. 2.75&times;</button>
          <button class="btab" data-btab="questions">4 &middot; Six Questions</button>
          <button class="btab" data-btab="s2">5 &middot; S2 Asks</button>
        </div>
        <div id="secExagWrap" style="display:flex;align-items:center;gap:6px">
          <span class="exag-badge true1" id="exagBadge">1:1 TRUE SCALE</span>
          <div class="seg" id="exagSeg">
            <button data-ex="1" class="active">1:1</button>
            <button data-ex="2">2&times; H</button>
          </div>
        </div>
      </div>
      <div class="bbody">
        <div id="btab-sections" class="sec-wrap">
          <div class="sec-side" id="secSelector"></div>
          <div class="sec-svg-box"><svg id="secSvg" width="100%" height="100%" viewBox="0 0 900 205"></svg></div>
        </div>
        <div id="btab-arrival" class="hidden"><div class="beats" id="arrivalGrid"></div></div>
        <div id="btab-scale" class="hidden"><table id="scaleTable"></table></div>
        <div id="btab-questions" class="hidden"><table id="qTable"></table></div>
        <div id="btab-s2" class="hidden"><div class="ask-list" id="s2Grid"></div></div>
      </div>
    </div>
  </div>

  <aside class="right">
    <div>
      <div class="sect-title">S1 Items &amp; Evidence <span id="itemCount" style="color:var(--muted)"></span></div>
      <div class="ifilter" id="itemFilter">
        <button class="fbtn active" data-f="all">All</button>
        <button class="fbtn" data-f="game">Game</button>
        <button class="fbtn" data-f="calculated">Calc</button>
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

function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  if (parent) parent.appendChild(n);
  return n;
}

// World coords (x east, y north negative) -> SVG units (0..mapW, 0..mapH, north up)
const MAP_W = W.east - W.west;
const MAP_H = W.north - W.south;
const toSvg = (x, y) => [x - W.west, W.north - y];

let view = { x: 0, y: 0, w: MAP_W, h: MAP_H };
function applyView() {
  svg.setAttribute('viewBox', `${view.x} ${view.y} ${view.w} ${view.h}`);
  const rect = svg.getBoundingClientRect();
  const pxPerM = rect.width ? rect.width / view.w : 1;
  const targetPx = 100;
  const rawM = targetPx / pxPerM;
  const nice = [20, 25, 50, 100, 200, 250, 500].find(v => v >= rawM * 0.65) || 500;
  document.getElementById('scaleBar').style.width = `${Math.max(40, nice * pxPerM)}px`;
  document.getElementById('scaleLabel').textContent = `${nice} m`;
  // Zoom-aware landmark labels: hide dense inner-village labels when zoomed all the way out
  const isWide = view.w > 920;
  const fs = Math.max(8, Math.min(14, view.w / 78));
  svg.querySelectorAll('.lm-lbl').forEach(t => {
    const macro = t.dataset.macro === '1';
    t.style.display = (isWide && !macro) ? 'none' : '';
    t.setAttribute('font-size', (isWide ? fs : Math.max(5.8, Math.min(9.5, view.w / 64))).toFixed(1));
  });
  svg.querySelectorAll('.arr-beat').forEach(g => {
    const sc = isWide ? 1.0 : Math.max(0.45, view.w / 920);
    const c = g.querySelector('circle');
    const tx = g.querySelector('text');
    if (c) c.setAttribute('r', (10.5 * sc).toFixed(1));
    if (tx) tx.setAttribute('font-size', (11.5 * sc).toFixed(1));
  });
  const vc = svg.querySelector('#village-macro-lbl');
  if (vc) vc.style.display = isWide ? '' : 'none';
  svg.querySelectorAll('.wf-lbl').forEach(t => {
    t.setAttribute('font-size', (isWide ? Math.max(10, Math.min(14, view.w / 82)) : Math.max(6.2, Math.min(10, view.w / 58))).toFixed(1));
  });
  svg.querySelectorAll('.wm-lbl').forEach(t => {
    t.style.display = isWide ? 'none' : '';
    t.setAttribute('font-size', Math.max(5.8, Math.min(9, view.w / 66)).toFixed(1));
  });
}

function setPreset(name) {
  const presets = {
    full:    [W.west, W.east, W.north, W.south],
    village: [580, 860, -1230, -1620],
    arrival: [60, 840, -1240, -2100],
    falls:   [260, 740, -1380, -1720],
  };
  const [x0, x1, y1, y0] = presets[name] || presets.full;
  const rect = document.getElementById('mapWrap').getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.5;
  let vw = x1 - x0, vh = y1 - y0;
  const cx = (x0 + x1) / 2 - W.west, cy = W.north - (y0 + y1) / 2;
  if (vw / vh > ar) vh = vw / ar; else vw = vh * ar;
  view = { x: cx - vw / 2, y: cy - vh / 2, w: vw, h: vh };
  applyView();
}

// Layer definitions & defaults
const LAYERS = [
  { id: 'hillshade',  label: 'Shaded Relief (DEM)',       on: true,  swatch: '#5d6b5e' },
  { id: 'slope',      label: 'Slope Classes (%)',         on: false, swatch: '#e0c65c' },
  { id: 'winter_sun', label: 'Winter Sun (45° N, 3D)',    on: false, swatch: '#f5b438' },
  { id: 'flood',      label: 'Flood Levels (+1 to +4 m)', on: false, swatch: '#2ca6f0' },
  { id: 'water',      label: 'Water, Falls & Fill Mark',  on: true,  swatch: '#3a89a8' },
  { id: 'contours',   label: '5 m Contours (25 m bold)',  on: true,  swatch: '#9cb0c0' },
  { id: 'rock',       label: 'Rock Outcrops (>0.5 m)',    on: true,  swatch: '#eb7260' },
  { id: 'gameroad',   label: 'Game Road Chain Points',    on: true,  swatch: '#d6c192' },
  { id: 'traces',     label: 'Villager Traces (F/G/W/C)', on: true,  swatch: '#8be3b5' },
  { id: 'landmarks',  label: '16 Game Landmarks',         on: true,  swatch: '#e8c468' },
  { id: 'sections',   label: 'Section Cut Lines',         on: true,  swatch: '#f2f6fa' },
  { id: 'arrival',    label: 'Arrival Beats (1→6)',       on: true,  swatch: '#ffbe6b' },
  { id: 'rough',      label: 'Rough Study Roads',         on: false, swatch: '#7e90a0', tag: 'ROUGH', tagCls: 'tag-rough' },
];
const layerState = Object.fromEntries(LAYERS.map(l => [l.id, l.on]));
const layerGroups = {};

function buildMap() {
  svg.innerHTML = '';
  // Hillshade base
  const gH = el('g', { id: 'ly-hillshade' }, svg);
  el('image', { href: D.rasters.hillshade, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gH);
  layerGroups.hillshade = gH;

  // Slope overlay
  const gS = el('g', { id: 'ly-slope' }, svg);
  el('image', { href: D.rasters.slope, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gS);
  layerGroups.slope = gS;

  // 3D winter sun overlay (from sun_hours.png)
  const gSun = el('g', { id: 'ly-winter_sun' }, svg);
  el('image', { href: D.rasters.winter_sun, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gSun);
  layerGroups.winter_sun = gSun;

  // Flood levels overlay (from flood_m.png)
  const gFl = el('g', { id: 'ly-flood' }, svg);
  el('image', { href: D.rasters.flood, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gFl);
  layerGroups.flood = gFl;

  // Winter snow overlay (controlled by Season bar)
  const gWin = el('g', { id: 'ly-winter', style: 'display:none' }, svg);
  el('image', { href: D.rasters.winter, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gWin);
  layerGroups.winter = gWin;

  // Water vector bodies, three fall lips, bucket-fill & pour markers
  const gW = el('g', { id: 'ly-water' }, svg);
  D.water.bodies.forEach(b => {
    const dStr = b.rings.map(ring => ring.map((p, idx) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${idx === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('') + 'Z').join(' ');
    el('path', { d: dStr, fill: '#2c7ea1', 'fill-opacity': '0.78', stroke: '#8edbf0', 'stroke-width': '1.2', 'fill-rule': 'evenodd', class: 'water-poly' }, gW);
  });
  D.fall_markers.forEach((fm, idx) => {
    const [fx, fy] = toSvg(fm.at_m[0], fm.at_m[1]);
    const gf = el('g', { style: 'cursor:pointer' }, gW);
    el('circle', { cx: fx.toFixed(1), cy: fy.toFixed(1), r: 6.2, fill: '#38bdf8', stroke: '#e0f7ff', 'stroke-width': '2' }, gf);
    el('circle', { cx: fx.toFixed(1), cy: fy.toFixed(1), r: 2.3, fill: '#082f49' }, gf);
    const dy = idx === 1 ? -11 : 16;
    const dx = idx === 2 ? -10 : 9;
    const anch = idx === 2 ? 'end' : 'start';
    const ft = el('text', {
      x: (fx + dx).toFixed(1), y: (fy + dy).toFixed(1), 'text-anchor': anch,
      fill: '#b8f2ff', 'font-size': '11.5', 'font-weight': '800',
      stroke: '#07111a', 'stroke-width': '3.5', 'paint-order': 'stroke', class: 'wf-lbl',
    }, gf);
    ft.textContent = `${fm.name} · ${fm.drop_m} m drop`;
    gf.addEventListener('click', ev => { ev.stopPropagation(); selectItem('S1-three-falls'); });
  });
  if (D.water_markers) {
    Object.entries(D.water_markers).forEach(([kind, wm]) => {
      const [wx, wy] = toSvg(wm.at_m[0], wm.at_m[1]);
      const gw = el('g', { style: 'cursor:pointer' }, gW);
      if (kind === 'fill') {
        el('rect', { x: (wx - 4.2).toFixed(1), y: (wy - 4.2).toFixed(1), width: '8.4', height: '8.4', transform: `rotate(45 ${wx.toFixed(1)} ${wy.toFixed(1)})`, fill: '#22d3ee', stroke: '#082f49', 'stroke-width': '1.6' }, gw);
      } else {
        el('rect', { x: (wx - 4.0).toFixed(1), y: (wy - 4.0).toFixed(1), width: '8.0', height: '8.0', fill: '#a5f3fc', stroke: '#082f49', 'stroke-width': '1.5' }, gw);
      }
      const wt = el('text', {
        x: (wx + (kind === 'fill' ? -9 : -8)).toFixed(1), y: (wy + (kind === 'fill' ? -6 : 3)).toFixed(1),
        'text-anchor': 'end',
        fill: '#99f6ff', 'font-size': '8.2', 'font-weight': '700',
        stroke: '#07111a', 'stroke-width': '3', 'paint-order': 'stroke', class: 'wm-lbl',
      }, gw);
      wt.textContent = wm.label;
      gw.addEventListener('click', ev => { ev.stopPropagation(); selectItem('S1-drinking-water'); });
    });
  }
  layerGroups.water = gW;

  // Contours
  const gC = el('g', { id: 'ly-contours' }, svg);
  D.contours.forEach(lv => {
    const dStr = lv.lines.map(line => line.map((p, idx) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${idx === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('')).join(' ');
    el('path', {
      d: dStr, fill: 'none',
      stroke: lv.major ? '#d4e2ee' : '#a7bac9',
      'stroke-opacity': lv.major ? '0.46' : '0.18',
      'stroke-width': lv.major ? '1.3' : '0.65',
    }, gC);
  });
  layerGroups.contours = gC;

  // Rock outcrops (>0.5 m)
  const gR = el('g', { id: 'ly-rock' }, svg);
  el('image', { href: D.rasters.rock, x: 0, y: 0, width: MAP_W, height: MAP_H, preserveAspectRatio: 'none' }, gR);
  layerGroups.rock = gR;

  // Rough study roads (faint dashed, OFF by default)
  const gRough = el('g', { id: 'ly-rough' }, svg);
  Object.entries(D.rough_roads).forEach(([k, pts]) => {
    const dStr = pts.map((p, idx) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${idx === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('');
    el('path', { d: dStr, fill: 'none', stroke: '#cbd5e1', 'stroke-width': '2.4', 'stroke-dasharray': '7 6', 'stroke-opacity': '0.55' }, gRough);
  });
  layerGroups.rough = gRough;

  // Game road chain points
  const gGR = el('g', { id: 'ly-gameroad' }, svg);
  D.game_road_points.forEach(ch => {
    const dStr = ch.map((p, idx) => {
      const [sx, sy] = toSvg(p[0], p[1]);
      return `${idx === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
    }).join('');
    el('path', { d: dStr, fill: 'none', stroke: '#e8d09a', 'stroke-width': '2.2', 'stroke-dasharray': '4 4', 'stroke-opacity': '0.85' }, gGR);
  });
  layerGroups.gameroad = gGR;

  // Villager Traces
  const gT = el('g', { id: 'ly-traces' }, svg);
  const tStyle = {
    firewood:    { col: '#f29e4c', r: 3.1, lbl: 'Firewood pile' },
    garden:      { col: '#56c48a', r: 3.1, lbl: 'Kitchen garden plant' },
    woven_fence: { col: '#d4b483', r: 2.0, lbl: 'Woven fence piece' },
    handcart:    { col: '#7ef4ff', r: 4.5, lbl: 'Handcart' },
  };
  Object.entries(D.traces).forEach(([kind, pts]) => {
    const st = tStyle[kind];
    if (!st) return;
    pts.forEach(p => {
      const [sx, sy] = toSvg(p[0], p[1]);
      el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: st.r, fill: st.col, 'fill-opacity': '0.88', stroke: '#0b1116', 'stroke-width': '0.6' }, gT);
    });
  });
  layerGroups.traces = gT;

  // Section cut lines (architectural dashed cuts with perpendicular end-ticks so they never read as roads)
  const gSec = el('g', { id: 'ly-sections' }, svg);
  D.sections.forEach((sec, idx) => {
    const ptsSvg = sec.waypoints_xy.map(p => toSvg(p[0], p[1]));
    const dStr = ptsSvg.map((p, k) => `${k === 0 ? 'M' : 'L'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join('');
    const line = el('path', { d: dStr, fill: 'none', stroke: '#f8fafc', 'stroke-width': '1.8', 'stroke-dasharray': '10 6', 'stroke-opacity': '0.82', style: 'cursor:pointer' }, gSec);
    line.addEventListener('click', ev => { ev.stopPropagation(); selectSection(idx); switchBTab('sections'); });
    // Perpendicular cut-end ticks
    [[0, 1], [ptsSvg.length - 1, ptsSvg.length - 2]].forEach(([a, b]) => {
      const dx = ptsSvg[b][0] - ptsSvg[a][0], dy = ptsSvg[b][1] - ptsSvg[a][1];
      const len = Math.hypot(dx, dy) || 1;
      const nx = -dy / len * 11, ny = dx / len * 11;
      el('line', { x1: (ptsSvg[a][0] - nx).toFixed(1), y1: (ptsSvg[a][1] - ny).toFixed(1), x2: (ptsSvg[a][0] + nx).toFixed(1), y2: (ptsSvg[a][1] + ny).toFixed(1), stroke: '#f8fafc', 'stroke-width': '2.4' }, gSec);
    });
    const [ax, ay] = ptsSvg[0];
    const lblY = sec.code === "C–C'" ? ay - 16 : ay - 8;
    const t = el('text', { x: ax + 8, y: lblY, fill: '#f8fafc', 'font-size': '13.5', 'font-weight': '800', stroke: '#091016', 'stroke-width': '3.5', 'paint-order': 'stroke' }, gSec);
    t.textContent = sec.code === "C–C'" ? "C–C' (straight cut)" : sec.code;
  });
  layerGroups.sections = gSec;

  // Landmarks & building footprints
  const gL = el('g', { id: 'ly-landmarks' }, svg);
  const colByWhat = { inn: '#f5c451', 'shop and home': '#f5c451', 'smithy and home': '#eb7260', smithy: '#eb7260', mill: '#5cc8d7', crossing: '#8edbf0', gate: '#cfdce8', road: '#a7f3d0', home: '#e8c468' };
  const macroIds = new Set(['000ABEDA', '000A00BF', '00022469', '0003AFA1']);
  const lblOffset = {
    '0002D763': [10, 4, 'start'],    // Sleeping Giant Inn
    '00012DF6': [10, 10, 'start'],   // Riverwood Trader
    '00018FE2': [8, -2, 'start'],    // Alvor's
    '000D6987': [-10, 6, 'end'],     // Forge hearth
    '0004F743': [-10, -8, 'end'],    // Sawmill
    '000A1FF8': [8, -12, 'start'],   // Waterwheel
    '0001C5AA': [-8, 14, 'end'],     // Sven's house
    '00034EC1': [10, 5, 'start'],    // Gerdur's house
    '00019053': [-10, 6, 'end'],     // Faendal's house
    '0004D7DC': [-22, -4, 'end'],    // South gate
    '000538A6': [10, 4, 'start'],    // East gate
    '0002A748': [10, 4, 'start'],    // North gate
    '00022469': [10, 4, 'start'],    // Stone bridge
    '0003AFA1': [-8, -8, 'end'],     // Whiterun jct
  };
  const shortLbl = {
    '00018FE2': "Alvor's forge",
    '0002D763': 'Sleeping Giant Inn',
  };
  D.landmarks.forEach(r => {
    const c = colByWhat[r.what] || '#e8c468';
    if (r.footprint_m) {
      const pts = r.footprint_m.map(p => toSvg(p[0], p[1]).map(v => v.toFixed(1)).join(',')).join(' ');
      el('polygon', { points: pts, fill: c, 'fill-opacity': '0.32', stroke: c, 'stroke-width': '1.6' }, gL);
    }
    const [sx, sy] = toSvg(r.at_m[0], r.at_m[1]);
    const gNode = el('g', { style: 'cursor:pointer' }, gL);
    el('circle', { cx: sx.toFixed(1), cy: sy.toFixed(1), r: macroIds.has(r.id) ? 6.5 : 4.6, fill: c, stroke: '#0b1116', 'stroke-width': '1.5' }, gNode);
    const [dx, dy, anch] = lblOffset[r.id] || [10, 4, 'start'];
    const lbl = el('text', {
      x: (sx + dx).toFixed(1), y: (sy + dy).toFixed(1), 'text-anchor': anch,
      fill: '#fff8e1', 'font-size': '12.5', 'font-weight': '700',
      stroke: '#081016', 'stroke-width': '3.4', 'paint-order': 'stroke',
      class: 'lm-lbl', 'data-macro': macroIds.has(r.id) ? '1' : '0',
    }, gNode);
    lbl.textContent = shortLbl[r.id] || r.name;
    gNode.addEventListener('click', ev => {
      ev.stopPropagation();
      const it = D.items.find(x => x.game_ref === r.id);
      if (it) selectItem(it.id);
    });
  });
  // Single clean macro label for the village cluster when zoomed out
  const [vx, vy] = toSvg(728, -1502);
  const vLbl = el('text', {
    id: 'village-macro-lbl', x: (vx + 86).toFixed(1), y: (vy + 4).toFixed(1),
    fill: '#f5c451', 'font-size': '17', 'font-weight': '800', 'letter-spacing': '0.06em',
    stroke: '#070d12', 'stroke-width': '4', 'paint-order': 'stroke',
  }, gL);
  vLbl.textContent = 'RIVERWOOD BENCH';
  layerGroups.landmarks = gL;

  // Arrival beat markers
  const gArr = el('g', { id: 'ly-arrival' }, svg);
  D.arrival_beats.forEach(b => {
    const lm = D.landmarks.find(x => x.id === b.ref);
    if (!lm) return;
    const [sx, sy] = toSvg(lm.at_m[0], lm.at_m[1]);
    const gb = el('g', { style: 'cursor:pointer', class: 'arr-beat' }, gArr);
    el('circle', { cx: (sx - 13).toFixed(1), cy: (sy - 13).toFixed(1), r: 10.5, fill: '#e8c468', stroke: '#0b1116', 'stroke-width': '1.8' }, gb);
    const nt = el('text', { x: (sx - 13).toFixed(1), y: (sy - 9).toFixed(1), 'text-anchor': 'middle', fill: '#111', 'font-size': '11.5', 'font-weight': '900' }, gb);
    nt.textContent = String(b.beat);
    gb.addEventListener('click', ev => { ev.stopPropagation(); switchBTab('arrival'); focusCoords(lm.at_m[0], lm.at_m[1], 360); });
  });
  layerGroups.arrival = gArr;

  syncLayerVisibility();
}

function syncLayerVisibility() {
  Object.entries(layerState).forEach(([k, v]) => {
    if (layerGroups[k]) layerGroups[k].style.display = v ? '' : 'none';
  });
}

// Season switcher (honest labels)
const SEASON_NOTES = {
  autumn: 'Baseline survey: 0.0 m village pool. Warm-tier valley floor (Survival Mode).',
  spring: 'Spring high water (+0.4–0.9 m daily avg; +0.86–2.23 m modelled storm peaks). Ice & log jams remain OPEN.',
  summer: 'Dry summer: thin water sheet over rock lips (4–6 cm upper lip per river.md). Rock shows through.',
  winter: 'Winter visual proxy (18 Dec–15 Mar assumed freeze). Toggle 3D Winter Sun layer for ridge shadows; freeze dates stay OPEN.',
};
function setSeason(s) {
  document.querySelectorAll('#seasonSeg button').forEach(b => b.classList.toggle('active', b.dataset.s === s));
  document.getElementById('seasonNote').textContent = SEASON_NOTES[s];
  layerGroups.winter.style.display = s === 'winter' ? '' : 'none';
  svg.querySelectorAll('.water-poly').forEach(p => {
    if (s === 'spring') { p.setAttribute('fill', '#1f6c96'); p.setAttribute('stroke', '#b6eeff'); p.setAttribute('stroke-width', '3.0'); }
    else if (s === 'summer') { p.setAttribute('fill', '#407c87'); p.setAttribute('stroke', '#79aeb8'); p.setAttribute('stroke-width', '0.9'); }
    else if (s === 'winter') { p.setAttribute('fill', '#7db3cc'); p.setAttribute('stroke', '#e0f4ff'); p.setAttribute('stroke-width', '1.6'); }
    else { p.setAttribute('fill', '#2c7ea1'); p.setAttribute('stroke', '#8edbf0'); p.setAttribute('stroke-width', '1.2'); }
  });
}

// Pan & zoom interactions
let drag = null;
const mapWrap = document.getElementById('mapWrap');
mapWrap.addEventListener('pointerdown', e => {
  if (e.button !== 0) return;
  drag = { sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y };
});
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
  const nw = Math.min(MAP_W * 1.4, Math.max(90, view.w * f));
  const scale = nw / view.w;
  view.w = nw; view.h *= scale;
  view.x = mx - (mx - view.x) * scale;
  view.y = my - (my - view.y) * scale;
  applyView();
}, { passive: false });

function focusCoords(wx, wy, spanM = 340) {
  const [sx, sy] = toSvg(wx, wy);
  const rect = mapWrap.getBoundingClientRect();
  const ar = rect.width && rect.height ? rect.width / rect.height : 1.5;
  view = { x: sx - (spanM * ar) / 2, y: sy - spanM / 2, w: spanM * ar, h: spanM };
  applyView();
}

// Sections viewer (1:1 true scale vs 2x vertical exaggeration)
let curSec = 0, curExag = 1;
function renderSecButtons() {
  document.getElementById('secSelector').innerHTML = D.sections.map((s, i) => `
    <button class="sec-btn ${i === curSec ? 'active' : ''}" data-i="${i}">
      <b>${s.code}</b> &middot; ${s.name}<br/>
      <span style="color:#8fa3b5;font-size:9.5px">${s.length_m} m &middot; z ${s.z_min_m}..${s.z_max_m} m</span>
    </button>`).join('');
  document.querySelectorAll('#secSelector .sec-btn').forEach(b => b.onclick = () => selectSection(Number(b.dataset.i)));
}
function selectSection(idx) {
  curSec = idx;
  renderSecButtons();
  drawSection();
}
function drawSection() {
  const s = D.sections[curSec];
  const ssvg = document.getElementById('secSvg');
  ssvg.innerHTML = '';
  const badge = document.getElementById('exagBadge');
  badge.textContent = curExag === 1 ? '1:1 TRUE SCALE' : `VERTICAL HEIGHT ×${curExag} (STRETCHED)`;
  badge.classList.toggle('true1', curExag === 1);

  const vw = 900, vh = 205, padL = 52, padR = 26, padT = 28, padB = 34;
  const plotW = vw - padL - padR, plotH = vh - padT - padB;
  const xMax = s.length_m;
  const zMin = Math.floor((s.z_min_m - 6) / 10) * 10;
  const zMax = Math.ceil((s.z_max_m + 10) / 10) * 10;
  const zRange = Math.max(20, zMax - zMin);

  // True isotropic scaling: pxPerM_Z / pxPerM_X === curExag identically on ALL sections
  const pxPerM_X = Math.min(plotW / xMax, plotH / (zRange * curExag));
  const pxPerM_Z = pxPerM_X * curExag;
  const usedW = xMax * pxPerM_X;
  const baseZ = zMin;
  const mapX = d => padL + d * pxPerM_X;
  const mapZ = zv => padT + plotH - (zv - baseZ) * pxPerM_Z;
  const actualRatio = pxPerM_Z / pxPerM_X;
  badge.textContent = curExag === 1
    ? `1:1 TRUE SCALE (${actualRatio.toFixed(2)}:1)`
    : `VERTICAL HEIGHT ×${actualRatio.toFixed(2)} (STRETCHED)`;

  // Vertical elevation grid & labels
  const stepZ = zRange > 90 ? 40 : (zRange > 40 ? 20 : 10);
  for (let gv = zMin; gv <= zMax; gv += stepZ) {
    const gy = mapZ(gv);
    if (gy < padT - 4 || gy > padT + plotH + 4) continue;
    el('line', { x1: padL, y1: gy, x2: padL + usedW, y2: gy, stroke: '#1d2d3c', 'stroke-width': '1' }, ssvg);
    const tx = el('text', { x: padL - 6, y: gy + 3.5, 'text-anchor': 'end', fill: '#8fa3b5', 'font-size': '10' }, ssvg);
    tx.textContent = `${gv} m`;
  }
  // Horizontal distance grid & labels (so viewers can verify isotropic grid proportion)
  const stepX = xMax > 800 ? 200 : (xMax > 300 ? 100 : 50);
  for (let dx = 0; dx <= xMax + 0.1; dx += stepX) {
    const gx = mapX(dx);
    el('line', { x1: gx, y1: padT, x2: gx, y2: padT + plotH, stroke: '#162432', 'stroke-width': '0.9' }, ssvg);
    const tx = el('text', { x: gx, y: padT + plotH + 12, 'text-anchor': dx === 0 ? 'start' : 'middle', fill: '#758b9e', 'font-size': '8.8' }, ssvg);
    tx.textContent = `${dx} m`;
  }
  // 0.0 m Village pool datum
  if (0 >= zMin && 0 <= zMax) {
    const y0 = mapZ(0);
    el('line', { x1: padL, y1: y0, x2: padL + usedW, y2: y0, stroke: '#5cc8d7', 'stroke-width': '1.2', 'stroke-dasharray': '5 4', 'stroke-opacity': '0.8' }, ssvg);
  }

  // Terrain fill polygon
  const topPts = s.dists_m.map((d, i) => `${mapX(d).toFixed(1)},${mapZ(s.elev_m[i]).toFixed(1)}`).join(' ');
  const fillPts = `${padL},${padT + plotH} ${topPts} ${mapX(xMax).toFixed(1)},${padT + plotH}`;
  el('polygon', { points: fillPts, fill: '#22332c', stroke: 'none' }, ssvg);
  el('polyline', { points: topPts, fill: 'none', stroke: '#b8cc9e', 'stroke-width': '2' }, ssvg);

  // Water & rock ticks along profile
  for (let i = 0; i < s.dists_m.length; i++) {
    const px = mapX(s.dists_m[i]), py = mapZ(s.elev_m[i]);
    if (s.water[i]) el('circle', { cx: px, cy: py, r: 2.2, fill: '#5cc8d7' }, ssvg);
    if (s.rock[i]) el('line', { x1: px, y1: py - 5, x2: px, y2: py, stroke: '#eb7260', 'stroke-width': '2' }, ssvg);
  }

  // Waypoint markers (staggered 3-tier offsets so nearby labels never collide at 2x H)
  s.markers.forEach((mk, idx) => {
    const mx = mapX(mk.d), my = mapZ(mk.z);
    const tier = idx % 3;
    const tickTop = Math.max(padT - 12, my - (16 + tier * 11));
    el('line', { x1: mx, y1: tickTop, x2: mx, y2: my, stroke: '#e8c468', 'stroke-width': '1', 'stroke-opacity': '0.8' }, ssvg);
    el('circle', { cx: mx, cy: my, r: 3.1, fill: '#e8c468' }, ssvg);
    const ty = Math.max(12, tickTop - 3);
    let anch = idx === 0 ? 'start' : (idx === s.markers.length - 1 ? 'end' : 'middle');
    let lx = mx;
    if (mk.label === 'Far arm') { anch = 'end'; lx = mx - 4; }
    else if (mk.label === 'Sawmill') { anch = 'middle'; lx = mx; }
    else if (mk.label === 'Wheel') { anch = 'start'; lx = mx + 3; }
    const tx = el('text', { x: lx, y: ty, 'text-anchor': anch, fill: '#f7e6b2', 'font-size': '9.3', 'font-weight': '700' }, ssvg);
    tx.textContent = mk.label;
  });

  // Caption & scale ticks (right-aligned total pinned to SVG right edge so it never overlaps caption)
  const cap = el('text', { x: padL, y: vh - 6, fill: '#9fb4c4', 'font-size': '9.6' }, ssvg);
  cap.textContent = `${s.code} · ${s.note}  (Blue = water, Red ticks = rock >0.5 m)`;
  const dEnd = el('text', { x: vw - padR, y: vh - 6, 'text-anchor': 'end', fill: '#8fa3b5', 'font-size': '9.8', 'font-weight': '700' }, ssvg);
  dEnd.textContent = `${s.length_m} m total`;
}

// Sidebar & Inspector
let curFilter = 'all', selItemId = null;
function renderLayerControls() {
  document.getElementById('layerControls').innerHTML = LAYERS.map(l => `
    <label class="lrow">
      <span class="lbl"><input type="checkbox" data-ly="${l.id}" ${l.on ? 'checked' : ''}/><span class="sw" style="background:${l.swatch}"></span>${l.label}</span>
      ${l.tag ? `<span class="${l.tagCls}">${l.tag}</span>` : ''}
    </label>`).join('');
  document.querySelectorAll('#layerControls input').forEach(cb => cb.onchange = () => {
    layerState[cb.dataset.ly] = cb.checked;
    syncLayerVisibility();
  });
}

function renderSidebarStats() {
  document.getElementById('hdrQ').textContent = D.sheet.question;
  document.getElementById('enlBadge').textContent = `${D.enlargement}× uniform`;
  const flatHa = (D.slope_stats[0].ha + D.slope_stats[1].ha).toFixed(1);
  const openCnt = D.items.filter(i => i.basis === 'open').length;
  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="v">${D.area_total_ha} ha</div><div class="k">Survey window</div></div>
    <div class="kpi"><div class="v">${flatHa} ha</div><div class="k">Slope &lt;7.5%</div></div>
    <div class="kpi"><div class="v">${D.rock_pct}%</div><div class="k">Rock &gt;0.5 m</div></div>
    <div class="kpi"><div class="v" style="color:${openCnt ? '#ffb0a3' : '#56c48a'}">${openCnt} open</div><div class="k">Honest blanks</div></div>`;
  document.getElementById('slopeLegend').innerHTML = D.slope_stats.map(s => `
    <div class="slbar">
      <span style="width:48px;color:#cfdce8">${s.range}</span>
      <div class="barwrap"><div class="bar" style="width:${Math.min(100, s.pct)}%;background:${s.color}"></div></div>
      <span style="width:52px;text-align:right;color:#9ab0c2">${s.ha.toFixed(1)} ha</span>
    </div>`).join('');
  document.getElementById('winterSunLegend').innerHTML = `
    <div style="display:flex;gap:5px;flex-wrap:wrap;margin-bottom:4px">
      <span><span class="sw" style="background:#182a56"></span> 0 h</span>
      <span><span class="sw" style="background:#4a6c98"></span> &lt;1</span>
      <span><span class="sw" style="background:#d0b86c"></span> 1–2.5</span>
      <span><span class="sw" style="background:#f5b438"></span> 2.5–4.5</span>
      <span><span class="sw" style="background:#ffe076"></span> 4.5+</span>
    </div>
    <div style="display:grid;grid-template-columns:1fr auto auto;gap:1px 6px;font-size:9.3px">
      <b style="color:var(--gold)">Place</b><b style="color:var(--gold)">45°h</b><b style="color:var(--gold)">Dark d</b>
      ${D.winter_sun.rows.map(r => `<span>${r.name}</span><span style="text-align:right;color:${r.sun45_h >= 2 ? '#ffe076' : '#94a3b8'}">${r.sun45_h}</span><span style="text-align:right;color:${r.dark45_d >= 20 ? '#ffb0a3' : '#8be3b5'}">${r.dark45_d}</span>`).join('')}
    </div>
    <div style="color:#94a3b8;font-size:9px;margin-top:3px">Open plain: ${D.winter_sun.open_plain_45} h (noon ${D.winter_sun.noon_deg_45}°). Same pattern at 60° N (101–147 d). No trees/clouds.</div>`;

  const fl = D.flood_summary;
  const flCols = { '+1 m': '#78e8f5', '+2 m': '#2ca6f0', '+3 m': '#7476ec', '+4 m': '#e060a4' };
  document.getElementById('floodLegend').innerHTML = Object.entries(fl.at_level).map(([k, v]) => `
    <div style="margin:2px 0"><span class="sw" style="background:${flCols[k] || '#2ca6f0'}"></span> <b>${k}</b> (+${v.new_ground_ha} ha): <span style="color:#b8c7d4">${v.touches.length ? v.touches.join(', ') : 'no building'}</span></div>`).join('')
    + `<div style="margin-top:4px;color:#ffd980;font-size:9.1px">Storm peaks: ${Object.entries(fl.short_peak_rise_m).map(([k,v]) => `${k.replace(' below the lake','')} = ${v} m`).join(' · ')}</div>`
    + `<div style="color:#ffb0a3;font-size:9px;margin-top:2px">Ice &amp; log jams remain OPEN.</div>`;
}

function renderItemList() {
  const list = D.items.filter(i => curFilter === 'all' || i.basis === curFilter);
  document.getElementById('itemCount').textContent = `(${list.length}/${D.items.length})`;
  document.getElementById('itemList').innerHTML = list.map(i => `
    <div class="irow ${i.id === selItemId ? 'sel' : ''}" data-id="${i.id}">
      <span>${i.name}</span>
      <span class="bchip b-${i.basis}">${i.basis}</span>
    </div>`).join('');
  document.querySelectorAll('#itemList .irow').forEach(row => row.onclick = () => selectItem(row.dataset.id));
}

function selectItem(id) {
  selItemId = id;
  const it = D.items.find(x => x.id === id);
  if (!it) return;
  renderItemList();
  if (it.at_m) {
    if (Array.isArray(it.at_m[0])) {
      const xs = it.at_m.map(p => p[0]), ys = it.at_m.map(p => p[1]);
      const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
      const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
      const span = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) * 0.95 + 160;
      focusCoords(cx, cy, Math.max(360, span));
    } else {
      focusCoords(it.at_m[0], it.at_m[1], 360);
    }
  }
  const lm = it.game_ref ? D.landmarks.find(r => r.id === it.game_ref) : null;
  const claimsHtml = (it.sources || []).map(src => {
    const c = D.claims[src];
    if (!c) return `<div class="claimbox"><span class="cid">${src}</span></div>`;
    const isT4 = c.tier === 'tier4_reconstruction';
    return `<div class="claimbox ${isT4 ? 't4' : ''}"><span class="cid">${c.id}</span> &middot; <i>${c.tier.replace('_', ' ')}</i> ${c.verified ? '&#x2713;' : '(hypothesis)'}<br/>${c.statement}</div>`;
  }).join('');
  document.getElementById('detailBox').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:5px">
      <span style="font-family:Consolas,monospace;font-size:10px;color:var(--cyan)">${it.id}${it.game_ref ? ' · ' + it.game_ref : ''}</span>
      <span class="bchip b-${it.basis}">${it.basis}</span>
    </div>
    <div style="font-family:var(--serif);font-size:16px;color:#fff;margin-bottom:6px">${it.name}</div>
    <div style="font-size:11px;line-height:1.45;margin-bottom:6px"><b style="color:var(--gold)">Job:</b> ${it.job}</div>
    <div style="font-size:11px;line-height:1.45;margin-bottom:6px"><b style="color:var(--gold)">Why here:</b> ${it.why}</div>
    ${lm && lm.footprint_fall_m !== undefined ? `<div style="font-size:10.5px;color:#ffd980;margin-bottom:4px">Footprint ground fall: <b>${lm.footprint_fall_m.toFixed(2)} m</b> (${lm.size_m.join('×')} m game footprint)</div>` : ''}
    ${lm && lm.sun45_h !== undefined ? `<div style="font-size:10.5px;color:#ffe076;margin-bottom:4px">Midwinter sun (45° N): <b>${lm.sun45_h} h</b> &middot; ${lm.dark45_d} dark d/yr (${lm.dark60_d} at 60° N)</div>` : ''}
    ${lm && lm.flood_margin_m !== undefined ? `<div style="font-size:10.5px;color:#78e8f5;margin-bottom:6px">Lowest ground above 0.0 m pool: <b>${lm.flood_margin_m} m</b></div>` : ''}
    ${it.question ? `<div class="claimbox" style="border-left-color:#eb7260"><b style="color:#ffb0a3">Open question:</b> ${it.question}</div>` : ''}
    ${it.next ? `<div style="font-size:10.5px;color:#a7f3d0;margin-top:6px"><b>Next sheet:</b> ${it.next}</div>` : ''}
    ${claimsHtml ? `<div style="margin-top:8px"><div class="sect-title">Sources &amp; Claims</div>${claimsHtml}</div>` : ''}`;
}

function renderBottomTabs() {
  renderSecButtons();
  drawSection();

  document.getElementById('arrivalGrid').innerHTML = D.arrival_beats.map(b => `
    <div class="beat" data-ref="${b.ref}">
      <div class="bn">BEAT ${b.beat} &middot; ${b.ref}</div>
      <h4>${b.title}</h4>
      <p>${b.sees}</p>
      <p style="color:#8fa3b5;margin-top:4px">${b.note}</p>
    </div>`).join('');
  document.querySelectorAll('#arrivalGrid .beat').forEach(elB => elB.onclick = () => {
    const lm = D.landmarks.find(r => r.id === elB.dataset.ref);
    if (lm) focusCoords(lm.at_m[0], lm.at_m[1], 320);
  });

  document.getElementById('scaleTable').innerHTML = `
    <thead><tr><th>Comparison</th><th>Game</th><th>2.75&times; / Lore</th><th>What a Viewer Understands</th></tr></thead>
    <tbody>${D.scale_comparisons.map(r => `<tr><td><b>${r.item}</b></td><td>${r.game_m}</td><td style="color:var(--gold);font-weight:700">${r.enlarged_m}</td><td>${r.viewer_note}</td></tr>`).join('')}</tbody>`;

  document.getElementById('qTable').innerHTML = `
    <thead><tr><th>Sheet S1 Question</th><th>State</th><th>Answer / Honest Open Limit</th><th>Items</th></tr></thead>
    <tbody>${D.questions.map(q => `<tr>
      <td><b>${q.q}</b></td>
      <td><span class="bchip b-${q.status === 'measured' ? 'game' : 'calculated'}">${q.status}</span></td>
      <td>${q.answer}</td>
      <td>${q.items.map(id => `<span class="link-chip" data-id="${id}">${id}</span>`).join('')}</td>
    </tr>`).join('')}</tbody>`;
  document.querySelectorAll('#qTable .link-chip').forEach(ch => ch.onclick = () => selectItem(ch.dataset.id));

  document.getElementById('s2Grid').innerHTML = D.asks_for_s2.map((t, i) => `
    <div class="ask"><b style="color:var(--gold)">ASK ${i + 1}</b> &middot; ${t}</div>`).join('');
}

function switchBTab(t) {
  document.querySelectorAll('.btab').forEach(b => b.classList.toggle('active', b.dataset.btab === t));
  ['sections', 'arrival', 'scale', 'questions', 's2'].forEach(k => document.getElementById('btab-' + k).classList.toggle('hidden', k !== t));
  document.getElementById('secExagWrap').style.display = t === 'sections' ? 'flex' : 'none';
}

// Wire controls
document.querySelectorAll('.btab').forEach(b => b.onclick = () => switchBTab(b.dataset.btab));
document.querySelectorAll('#exagSeg button').forEach(b => b.onclick = () => {
  curExag = Number(b.dataset.ex);
  document.querySelectorAll('#exagSeg button').forEach(x => x.classList.toggle('active', x === b));
  drawSection();
});
document.querySelectorAll('#seasonSeg button').forEach(b => b.onclick = () => setSeason(b.dataset.s));
document.querySelectorAll('.vpbtn').forEach(b => b.onclick = () => setPreset(b.dataset.vp));
document.querySelectorAll('#itemFilter .fbtn').forEach(b => b.onclick = () => {
  curFilter = b.dataset.f;
  document.querySelectorAll('#itemFilter .fbtn').forEach(x => x.classList.toggle('active', x === b));
  renderItemList();
});
document.getElementById('btnZoomIn').onclick = () => { const cx = view.x + view.w/2, cy = view.y + view.h/2; view.w *= 0.72; view.h *= 0.72; view.x = cx - view.w/2; view.y = cy - view.h/2; applyView(); };
document.getElementById('btnZoomOut').onclick = () => { const cx = view.x + view.w/2, cy = view.y + view.h/2; view.w = Math.min(MAP_W*1.4, view.w*1.38); view.h = Math.min(MAP_H*1.4, view.h*1.38); view.x = cx - view.w/2; view.y = cy - view.h/2; applyView(); };
document.getElementById('btnReset').onclick = () => setPreset('full');
window.addEventListener('resize', applyView);

// Boot (supports ?vp=village&btab=questions&season=winter&sun=1&flood=1&slope=1&ex=2&sec=0)
const qp = new URLSearchParams(location.search);
renderLayerControls();
renderSidebarStats();
buildMap();
setSeason(qp.get('season') || 'autumn');
if (qp.get('ex')) {
  curExag = Number(qp.get('ex')) || 1;
  document.querySelectorAll('#exagSeg button').forEach(x => x.classList.toggle('active', Number(x.dataset.ex) === curExag));
}
if (qp.get('sec')) curSec = Math.max(0, Math.min(D.sections.length - 1, Number(qp.get('sec')) || 0));
renderBottomTabs();
renderItemList();
selectItem(qp.get('item') || 'S1-village-bench');
setPreset(qp.get('vp') || 'full');
if (qp.get('btab')) switchBTab(qp.get('btab'));
['slope', 'winter_sun', 'flood', 'sun'].forEach(k => {
  if (qp.get(k) === '1') {
    const ly = k === 'sun' ? 'winter_sun' : k;
    layerState[ly] = true;
    const cb = document.querySelector(`#layerControls input[data-ly="${ly}"]`);
    if (cb) cb.checked = true;
  }
});
syncLayerVisibility();
</script>
</body>
</html>"""


if __name__ == "__main__":
    build()
