"""Build the dedicated Layer 1 Bare Expanded Land Base Atlas for Whiterun.

STRICT LAYER 1 RULES:
- ZERO buildings, ZERO walls, ZERO roads, ZERO urban footnotes.
- Strict 1:1:1 proportional enlargement from vanilla Skyrim SE bare terrain
  (5.54x linear = 1.20 m per survey unit horizontally AND vertically).
- Computes true relief topography, 5-class geotechnical slope/buildability,
  geological/substrate composition, pre-urban ecological landcover,
  60 deg N solar insolation, WNW->ESE topographic wind exposure & snowdrifts,
  natural surface runoff, and true 1:1 orthogonal cross-sections (A-A' and B-B').

Outputs:
- state/layer1_base.json (authoritative quantitative Layer 1 dossier)
- pipeline/urban/Whiterun-Layer1-Base.html (interactive multi-mode base atlas)
"""
from __future__ import annotations

import base64
import io
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, shift

from whiterun_hydro_mask import build_natural_water_mask

ROOT = Path(__file__).resolve().parents[1]
SURVEY_DIR = ROOT / "pipeline" / "survey" / "city"
OUT_JSON = ROOT / "state" / "layer1_base.json"
OUT_HTML = ROOT / "pipeline" / "urban" / "Whiterun-Layer1-Base.html"

# Study window in survey units (X east, Y north)
X0, X1 = -240, 1260  # 1500 su = 1800 m at 1.20 m/su
Y0, Y1 = -560, 860   # 1420 su = 1704 m at 1.20 m/su
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0

# STRICT 1:1:1 PROPORTIONAL SCALE TO VANILLA GAME
# Vanilla 1x human-door = 0.2165 m/su (walled bluff = 1.52 ha)
# Enlarged 5.543x uniform XYZ = 1.20 m/su (walled bluff = 46.7 ha, ~Tallinn 42 ha)
M_PER_SU = 1.20
VANILLA_M_PER_SU = 0.216495
LINEAR_ENLARGEMENT = M_PER_SU / VANILLA_M_PER_SU  # 5.5428x
AREA_ENLARGEMENT = LINEAR_ENLARGEMENT ** 2        # 30.72x
HA_PER_SU2 = (M_PER_SU ** 2) / 10000.0            # 0.000144 ha per 1x1 su pixel
DATUM_SU = 0.0  # White River valley baseline ~0 su


def sx(x: float) -> float:
    return round(x - X0, 1)


def sy(y: float) -> float:
    return round(Y1 - y, 1)


def to_png_b64(rgb: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def multi_hillshade(z: np.ndarray, step: float = 2.0) -> np.ndarray:
    """Swiss/Imhof-style multi-directional shaded relief (0..1)."""
    dy, dx = np.gradient(z, step, step)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dy, dx)

    def hs(az_deg: float, alt_deg: float) -> np.ndarray:
        az = math.radians(az_deg)
        alt = math.radians(alt_deg)
        v = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        return np.clip(v, 0.0, 1.0)

    # Blend primary NW light (315 deg) with subtle W (270) and N (355) fill for crisp 3D depth
    s = 0.62 * hs(315, 40) + 0.22 * hs(275, 32) + 0.16 * hs(355, 52)
    return np.clip(s, 0.18, 1.0)


def compute_wind_exposure(z_north_up: np.ndarray) -> np.ndarray:
    """Compute directional topographic exposure for WNW -> ESE wind (from azimuth 295 deg).

    In north-up image coords: East is +col, South is +row.
    Upwind WNW direction = (-cos(25 deg), -sin(25 deg)) = (-0.906 col, -0.423 row).
    Positive = exposed wind-scoured ridge; Negative = sheltered lee pocket (snowdrift/smoke trap).
    """
    h, w = z_north_up.shape
    upwind_max_angle = np.full((h, w), -90.0, dtype=np.float32)
    # Sample upwind distances from 6 to 90 pixels (14 m to 216 m at 2-su grid)
    for d in (6, 12, 22, 36, 56, 84):
        dc = -0.906 * d
        dr = -0.423 * d
        # Shift array so pixel (r,c) gets value from (r+dr, c+dc) -> scipy shift uses (-dr, -dc)
        z_up = shift(z_north_up, shift=(-dr, -dc), order=1, mode="nearest")
        ang = np.degrees(np.arctan2(z_up - z_north_up, d * 2.0))
        upwind_max_angle = np.maximum(upwind_max_angle, ang)

    # Also compare local height against neighborhood mean (TPI) for ridge crest boost
    tpi = z_north_up - gaussian_filter(z_north_up, sigma=18.0)
    # Exposure score: high TPI + low upwind horizon blocking
    exp = (tpi / 18.0) - (np.maximum(upwind_max_angle, 0.0) / 14.0)
    return np.clip(exp, -1.5, 1.5)


def compute_solar_insolation(z_north_up: np.ndarray, step: float = 2.0) -> np.ndarray:
    """Compute 60 deg N Nordic winter-weighted solar insolation (-1 deep north shadow .. +1 warm south slope)."""
    dy, dx = np.gradient(z_north_up, step, step)
    # In north-up array: +row = South, +col = East.
    # Surface normal vector n = (-dx, -dy_south, 1) normalized, where dy = dz/d(south)
    # So southward tilt = -dy (if z drops going south, slope faces south!)
    nx = -dx
    ny_south = -dy  # positive means normal points South!
    nz = np.ones_like(z_north_up)
    nlen = np.sqrt(nx * nx + ny_south * ny_south + nz * nz)
    nx /= nlen
    ny_south /= nlen
    nz /= nlen

    # Weighted blend of low Nordic winter noon sun (10 deg alt, S), spring/autumn (30 deg, S/SW), and afternoon SW sun
    def dot_sun(az_from_south_deg: float, alt_deg: float) -> np.ndarray:
        alt = math.radians(alt_deg)
        az = math.radians(az_from_south_deg)  # 0=South, +35=SSW/SW, -35=SSE/SE
        sx_v = -math.sin(az) * math.cos(alt)  # West is -x
        sy_v = math.cos(az) * math.cos(alt)   # South is +y_south
        sz_v = math.sin(alt)
        return np.clip(nx * sx_v + ny_south * sy_v + nz * sz_v, 0.0, 1.0)

    # Winter-heavy index so north shadow cold-traps stand out cleanly
    rad = 0.45 * dot_sun(0, 11) + 0.30 * dot_sun(32, 24) + 0.25 * dot_sun(-30, 24)
    # Cast winter horizon shadow from South (rows > r) for low 12 deg winter sun!
    shadow = np.zeros_like(z_north_up)
    for d in (6, 14, 26, 44, 68):
        z_south = shift(z_north_up, shift=(-d, 0), order=1, mode="nearest")
        ang = np.degrees(np.arctan2(z_south - z_north_up, d * step))
        shadow = np.maximum(shadow, np.clip((ang - 10.0) / 14.0, 0.0, 1.0))

    score = (rad - 0.36) * 2.4 - 0.65 * shadow
    return np.clip(score, -1.0, 1.0)


def compute_natural_drainage(z_north_up: np.ndarray) -> list[str]:
    """Compute realistic natural pre-urban steepest-descent runoff paths off the bare bluff."""
    sm = gaussian_filter(z_north_up, sigma=4.0)
    h, w = sm.shape
    dy, dx = np.gradient(sm, 2.0, 2.0)

    # Seed points along upper crag, wind terrace, western gorge, and ridges
    seeds_survey = [
        (690, 660), (620, 580), (540, 510), (485, 440), (420, 420),
        (330, 450), (260, 410), (225, 295), (155, 275), (720, 410),
        (640, 260), (520, 240), (360, 175), (275, 130), (770, 610),
        (510, 620), (300, 560), (830, 420), (880, 120),
    ]
    paths = []
    for sx_pt, sy_pt in seeds_survey:
        c = (sx_pt - X0) / 2.0
        r = (Y1 - sy_pt) / 2.0
        pts = []
        for _ in range(260):
            ic, ir = int(round(c)), int(round(r))
            if ir < 4 or ir >= h - 4 or ic < 4 or ic >= w - 4:
                break
            pts.append((c * 2.0, r * 2.0))
            gx = dx[ir, ic]
            gy = dy[ir, ic]
            mag = math.hypot(gx, gy)
            if mag < 0.015:
                break
            c -= (gx / mag) * 2.2
            r -= (gy / mag) * 2.2
        if len(pts) >= 12:
            # Decimate for clean SVG polyline
            pts_d = pts[::3] + [pts[-1]]
            d_str = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts_d)
            paths.append(d_str)
    return paths


def extract_contours(z_north_up: np.ndarray, minor_m: float = 10.0, major_m: float = 25.0) -> list[dict]:
    """Extract clean topographic contours in REAL metres (strict 1:1:1 M_PER_SU)."""
    z_m = (z_north_up - DATUM_SU) * M_PER_SU
    z_sm = gaussian_filter(z_m, sigma=2.5)
    zmin = math.floor(float(np.nanmin(z_sm)) / minor_m) * minor_m
    zmax = math.ceil(float(np.nanmax(z_sm)) / minor_m) * minor_m
    levels = np.arange(zmin, zmax + 0.1, minor_m)
    out = []
    for lv in levels:
        mask = (z_sm >= lv).astype(np.uint8) * 255
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        segs = []
        label_pt = None
        best_len = 0
        for cnt in contours:
            if len(cnt) < 12:
                continue
            approx = cv2.approxPolyDP(cnt, 2.0, False)
            if len(approx) < 4:
                continue
            coords = [f"{p[0]*2:.1f},{p[1]*2:.1f}" for p in approx[:, 0, :]]
            segs.append("M " + " L ".join(coords))
            if len(approx) > best_len:
                best_len = len(approx)
                mid = approx[len(approx) // 2, 0]
                label_pt = [round(float(mid[0] * 2), 1), round(float(mid[1] * 2), 1)]
        if segs:
            is_major = abs((lv / major_m) - round(lv / major_m)) < 1e-4
            out.append({
                "z_m": round(float(lv), 1),
                "major": bool(is_major),
                "d": " ".join(segs),
                "label_pt": label_pt if is_major else None,
            })
    return out


def sample_section(z_full: np.ndarray, rock_mask: np.ndarray, p0: tuple[float, float], p1: tuple[float, float], n: int = 240) -> dict:
    """Sample a true 1:1 cross-section from survey point p0 to p1."""
    xs = np.linspace(p0[0], p1[0], n)
    ys = np.linspace(p0[1], p1[1], n)
    total_su = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    total_m = total_su * M_PER_SU
    pts = []
    for i in range(n):
        ix = int(np.clip(round(xs[i] - X0), 0, SPAN_X - 1))
        iy = int(np.clip(round(ys[i] - Y0), 0, SPAN_Y - 1))
        zm = float((z_full[iy, ix] - DATUM_SU) * M_PER_SU)
        is_rock = bool(rock_mask[iy, ix] > 0)
        pts.append({
            "d_m": round(total_m * i / (n - 1), 1),
            "z_m": round(zm, 1),
            "x_su": round(float(xs[i]), 1),
            "y_su": round(float(ys[i]), 1),
            "rock": is_rock,
        })
    return {
        "p0": list(p0),
        "p1": list(p1),
        "length_m": round(total_m, 1),
        "min_z_m": round(min(p["z_m"] for p in pts), 1),
        "max_z_m": round(max(p["z_m"] for p in pts), 1),
        "points": pts,
    }


def build_layer1() -> dict:
    with open(SURVEY_DIR / "terrain.json", encoding="utf-8") as f:
        tj = json.load(f)
    ox, oy = tj["origin"]

    t = np.load(SURVEY_DIR / "terrain.npz")
    m = np.load(SURVEY_DIR / "map.npz")
    proj = np.load(SURVEY_DIR / "projections.npz")
    with open(SURVEY_DIR / "inventory.json", encoding="utf-8") as f:
        inv = json.load(f)

    ix0, ix1 = X0 - ox, X1 - ox
    iy0, iy1 = Y0 - oy, Y1 - oy

    # 1. Seamless bare exterior terrain (ZERO buildings, ZERO cell seams!)
    ext_raw = t["exterior"][iy0:iy1, ix0:ix1].astype(np.float32)
    ext_smooth = gaussian_filter(ext_raw, sigma=2.2)

    # 2. Natural bare bedrock rock-outcrop mask ONLY (from surveyed rock group — zero buildings/walls!)
    rock_mask = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    for it in inv:
        if it.get("disabled") or it.get("group") != "rock":
            continue
        if it["id"] not in proj.files:
            continue
        arr = proj[it["id"]]
        off_x, off_y = it["offset"]
        sx0, sy0 = off_x + ox, off_y + oy
        vy, vx = np.where(np.isfinite(arr))
        gx = sx0 + vx - X0
        gy = sy0 + vy - Y0
        ok = (gx >= 0) & (gx < SPAN_X) & (gy >= 0) & (gy < SPAN_Y)
        rock_mask[gy[ok], gx[ok]] = 255

    # 3. Exact DEM-grounded natural waterway mask (White River 48-68 m + Forked Whiterun Creek + West Creek)
    water_full = np.isfinite(m["water"][iy0:iy1, ix0:ix1]).astype(np.uint8)
    natural_water = build_natural_water_mask(ext_raw, water_full)

    # 4. Downsample to 2-su analysis grid (750 x 710, North-Up!) for crisp raster maps & physics
    z_nu = np.flipud(ext_smooth[::2, ::2]).astype(np.float32)
    rock_nu = np.flipud(rock_mask[::2, ::2]) > 0
    water_nu = np.flipud(natural_water[::2, ::2])
    h_nu, w_nu = z_nu.shape

    # Compute exact terrain slope & aspect at strict 1:1:1 proportion
    dy, dx = np.gradient(z_nu, 2.0, 2.0)
    slope_deg = np.degrees(np.arctan(np.hypot(dx, dy)))
    shade = multi_hillshade(z_nu, step=2.0)
    wind_exp = compute_wind_exposure(z_nu)
    solar_idx = compute_solar_insolation(z_nu, step=2.0)
    drainage_paths = compute_natural_drainage(z_nu)
    contours = extract_contours(z_nu, minor_m=10.0, major_m=25.0)

    # 5. Reference natural hilltop bluff polygon (46.7 ha — ONLY for area stats & optional toggle)
    bluff_poly_su = [
        [185, 141], [192, 245], [190, 395], [220, 480], [340, 505], [465, 515], [535, 555],
        [565, 645], [635, 735], [735, 780], [818, 725], [815, 620], [745, 535], [800, 455],
        [790, 315], [755, 245], [610, 214], [618, 125], [595, 50], [525, -42], [465, -65],
        [355, -35], [240, 12], [185, 85],
    ]
    bp = np.array([[int((p[0] - X0) / 2), int((Y1 - p[1]) / 2)] for p in bluff_poly_su], dtype=np.int32)
    bluff_mask_nu = np.zeros((h_nu, w_nu), dtype=np.uint8)
    cv2.fillPoly(bluff_mask_nu, [bp], 1)
    bm = bluff_mask_nu.astype(bool)
    ha_per_nu = (2.0 * M_PER_SU) ** 2 / 10000.0  # 0.000576 ha per 2x2 su cell

    # 6. Exact 5-Class Geotechnical Slope Statistics
    slope_classes = [
        ("flat",     "0–5° · Flat / Prime Civic",        "#5aa469", slope_deg < 5.0),
        ("gentle",   "5–10° · Gentle / Cart-Buildable",  "#a8c66c", (slope_deg >= 5.0) & (slope_deg < 10.0)),
        ("moderate", "10–18° · Moderate / Terraced",     "#e0b857", (slope_deg >= 10.0) & (slope_deg < 18.0)),
        ("steep",    "18–30° · Steep / Retaining/Stair", "#d97a41", (slope_deg >= 18.0) & (slope_deg < 30.0)),
        ("cliff",    ">30° · Sheer Bedrock Cliff",       "#9e3b3b", slope_deg >= 30.0),
    ]
    slope_stats = []
    for cid, label, col, mask in slope_classes:
        v_ha = float(mask.sum() * ha_per_nu)
        v_pct = float(100.0 * mask.sum() / mask.size)
        b_ha = float((mask & bm).sum() * ha_per_nu)
        b_pct = float(100.0 * (mask & bm).sum() / bm.sum())
        slope_stats.append({
            "id": cid, "label": label, "color": col,
            "valley_ha": round(v_ha, 1), "valley_pct": round(v_pct, 1),
            "bluff_ha": round(b_ha, 1), "bluff_pct": round(b_pct, 1),
        })

    # 7. Exact Geological & Substrate Composition Model (5 Lithologies + Water)
    dist_water = cv2.distanceTransform((~water_nu).astype(np.uint8), cv2.DIST_L2, 5)
    dist_cliff = cv2.distanceTransform((slope_deg < 26.0).astype(np.uint8), cv2.DIST_L2, 5)
    z_m_nu = (z_nu - DATUM_SU) * M_PER_SU

    # Classify each pixel cleanly into dominant substrate
    geo_id = np.full((h_nu, w_nu), 2, dtype=np.uint8)  # default = 2: Glacial Till & Firm Loam
    # 3: Alluvial River Silt & Gravel (low valley near White River / western creek)
    alluvial = ((dist_water < 42) & (z_m_nu < 36.0) & (slope_deg < 11.0)) | ((z_m_nu < 18.0) & (slope_deg < 7.0))
    geo_id[alluvial] = 3
    # 4: Seasonal Wet Tundra / Peat Hollows (very flat low concavities)
    lap = z_nu - gaussian_filter(z_nu, sigma=10.0)
    wet_peat = (slope_deg < 4.5) & (z_m_nu < 30.0) & (lap < -0.6) & (~alluvial)
    geo_id[wet_peat] = 4
    # 1: Colluvium & Talus Scree Apron (skirts below steep cliffs, 16-28 deg)
    talus = ((dist_cliff > 0) & (dist_cliff < 18) & (slope_deg >= 15.0) & (slope_deg < 29.0)) | ((slope_deg >= 19.0) & (slope_deg < 29.0))
    geo_id[talus] = 1
    # 0: Exposed Fractured Bedrock Crag (sheer slopes >28 deg, surveyed bedrock outcrops, or summit crag >135 m)
    bedrock = (slope_deg >= 28.0) | rock_nu | (z_m_nu >= 145.0)
    geo_id[bedrock] = 0
    # 5: Natural River / Creek Channel
    geo_id[water_nu] = 5

    geo_meta = [
        (0, "bedrock",  "Exposed Fractured Bedrock Crag",   "#757a7e", "Metamorphic/limestone spine; high bearing strength, quarried foundations, rock-cut vaults & artesian fault."),
        (1, "talus",    "Colluvium & Talus Scree Apron",    "#a89476", "Loose cliff-base rockfall & weathered rubble; unstable unless stepped with deep retaining footings."),
        (2, "till",     "Glacial Till & Firm Loam Shelf",   "#c9b386", "Compacted glacial moraine & dry tundra loam; prime load-bearing ground for timber/stone foundations & cellars."),
        (3, "alluvial", "Alluvial Silt & River Gravel",     "#7da37e", "Fertile White River & creek floodplain sediment; prime farmland, softer bearing capacity, spring flood zone."),
        (4, "peat",     "Seasonal Wet Tundra / Peat",       "#5d7e82", "Flat low-lying meltwater depressions; poor mud-season drainage requiring stone/corduroy roadbeds."),
        (5, "water",    "Natural River & Creek Channel",    "#4a90a8", "White River valley floor & western tundra stream cutting below the bluff."),
    ]
    geo_stats = []
    for gid, key, label, col, note in geo_meta:
        mask = geo_id == gid
        geo_stats.append({
            "id": key, "label": label, "color": col, "note": note,
            "valley_ha": round(float(mask.sum() * ha_per_nu), 1),
            "valley_pct": round(float(100.0 * mask.sum() / mask.size), 1),
            "bluff_ha": round(float((mask & bm).sum() * ha_per_nu), 1),
            "bluff_pct": round(float(100.0 * (mask & bm).sum() / bm.sum()), 1),
        })

    # 8. Pre-Urban Natural Ecological Landcover Composition (6 biomes)
    eco_id = np.full((h_nu, w_nu), 1, dtype=np.uint8)  # 1: Tundra Bunchgrass & Heather
    # 3: Valley Arable Meadow (alluvial / gentle warm flats)
    eco_id[(geo_id == 3) | ((slope_deg < 8.0) & (z_m_nu < 40.0))] = 3
    # 2: Sheltered Hardy Nordic Pine Stands (moderate slopes, sheltered lee or mid-elevation pockets, not on flat meadow)
    pines = (wind_exp < 0.05) & (slope_deg >= 7.0) & (slope_deg < 26.0) & (z_m_nu > 22.0) & (z_m_nu < 135.0) & (~rock_nu)
    eco_id[pines] = 2
    # 4: Riparian Willow & Birch Corridor (hugging river/creek banks)
    riparian = (dist_water > 0) & (dist_water < 13)
    eco_id[riparian] = 4
    # 0: Bare Crag Stone & Alpine Lichen
    eco_id[bedrock] = 0
    # 5: Open River / Creek
    eco_id[water_nu] = 5

    eco_meta = [
        (0, "crag_lichen", "Bare Crag Stone & Lichen",      "#868b8d"),
        (1, "tundra",      "Wind-Scoured Tundra Grass",     "#bfb178"),
        (2, "pine",        "Sheltered Nordic Pine Stands",  "#4e7351"),
        (3, "meadow",      "Fertile Valley Meadow",         "#8fa868"),
        (4, "riparian",    "Riparian Willow & Birch",       "#5d8f75"),
        (5, "water",       "White River & Tundra Creek",    "#4a90a8"),
    ]
    eco_stats = []
    for eid, key, label, col in eco_meta:
        mask = eco_id == eid
        eco_stats.append({
            "id": key, "label": label, "color": col,
            "valley_ha": round(float(mask.sum() * ha_per_nu), 1),
            "valley_pct": round(float(100.0 * mask.sum() / mask.size), 1),
        })

    # 9. Render High-Res Cartographic Raster Layers (Base64 PNGs)
    def hex_rgb(h: str) -> np.ndarray:
        h = h.lstrip("#")
        return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)

    # (A) Relief Topography across 4 Seasons (Swiss Imhof Hypsometric Tints + Multi-Hillshade + Bare Rock + River)
    def make_relief(season: str) -> str:
        zn = np.clip((z_m_nu + 15.0) / 235.0, 0.0, 1.0)
        pal = {
            "summer": (hex_rgb("#9fae7a"), hex_rgb("#c9bc86"), hex_rgb("#b8aa8a"), hex_rgb("#8f918d")),
            "autumn": (hex_rgb("#a89b6a"), hex_rgb("#c9a568"), hex_rgb("#ad9474"), hex_rgb("#8e8c86")),
            "winter": (hex_rgb("#bfc8cf"), hex_rgb("#dde4e9"), hex_rgb("#eef3f7"), hex_rgb("#b0bac4")),
            "spring": (hex_rgb("#8ea370"), hex_rgb("#bcc082"), hex_rgb("#afa88d"), hex_rgb("#8c918e")),
        }[season]
        c0, c1, c2, c3 = pal
        # Smooth 3-stop hypsometric ramp
        rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
        t1 = np.clip(zn / 0.28, 0.0, 1.0)[..., None]
        t2 = np.clip((zn - 0.28) / 0.36, 0.0, 1.0)[..., None]
        t3 = np.clip((zn - 0.64) / 0.36, 0.0, 1.0)[..., None]
        rgb = c0 * (1 - t1) + c1 * t1
        rgb = rgb * (1 - t2) + c2 * t2
        rgb = rgb * (1 - t3) + c3 * t3

        # Blend natural bare bedrock cliff rock cleanly
        rock_col = hex_rgb("#7c8082") if season != "winter" else hex_rgb("#8d99a6")
        cliff_blend = np.clip((slope_deg - 23.0) / 14.0, 0.0, 0.72)
        cliff_blend = np.where(rock_nu, np.maximum(cliff_blend, 0.58), cliff_blend)[..., None]
        rgb = rgb * (1 - cliff_blend) + rock_col * cliff_blend

        # Seasonal snowdrifts in lee pockets (Winter) or spring wet-mud shimmer (Spring)
        if season == "winter":
            drift = np.clip((-wind_exp - 0.15) / 0.75, 0.0, 0.75)[..., None]
            rgb = rgb * (1 - drift) + hex_rgb("#f5faff") * drift
        elif season == "spring":
            mud = ((geo_id == 4) | ((geo_id == 3) & (slope_deg < 4.5)))[..., None]
            rgb = np.where(mud, rgb * 0.75 + hex_rgb("#6e6650") * 0.25, rgb)

        # Apply Swiss multi-directional hillshade (warm highlights, cool slate shadows!)
        hi = np.clip((shade - 0.52) / 0.48, 0.0, 1.0)[..., None]
        sh = np.clip((0.52 - shade) / 0.52, 0.0, 1.0)[..., None]
        rgb = rgb * (0.76 + 0.36 * shade[..., None])
        rgb = rgb + hi * hex_rgb("#fff7df") * 0.12 - sh * hex_rgb("#1c2b3a") * 0.16

        # Natural White River & Western Creek
        wcol = hex_rgb("#4e94ad") if season != "winter" else hex_rgb("#9ec3d6")
        rgb[water_nu] = wcol * (0.85 + 0.20 * shade[water_nu, None])
        return to_png_b64(np.clip(rgb, 0, 255).astype(np.uint8))

    relief_maps = {s: make_relief(s) for s in ("summer", "autumn", "winter", "spring")}

    # (B) Slope & Buildability Map (shaded!)
    slope_rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
    for _, _, col, mask in slope_classes:
        slope_rgb[mask] = hex_rgb(col)
    slope_rgb[water_nu] = hex_rgb("#3e7c96")
    slope_rgb *= (0.72 + 0.36 * shade[..., None])
    slope_png = to_png_b64(np.clip(slope_rgb, 0, 255).astype(np.uint8))

    # (C) Geological & Substrate Composition Map (shaded!)
    geo_rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
    for gid, _, _, col, _ in geo_meta:
        geo_rgb[geo_id == gid] = hex_rgb(col)
    geo_rgb *= (0.72 + 0.36 * shade[..., None])
    geo_png = to_png_b64(np.clip(geo_rgb, 0, 255).astype(np.uint8))

    # (D) Natural Landcover & Ecology Map (shaded!)
    eco_rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
    for eid, _, _, col in eco_meta:
        eco_rgb[eco_id == eid] = hex_rgb(col)
    eco_rgb *= (0.74 + 0.34 * shade[..., None])
    eco_png = to_png_b64(np.clip(eco_rgb, 0, 255).astype(np.uint8))

    # (E) Solar Aspect & 60 deg N Thermal Insolation Map
    # Diverging ramp: Deep North Cold Shadow (#285b96) -> Neutral (#d8d2be) -> Warm South Solar (#e68a2e)
    sol_rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
    neg = np.clip(-solar_idx, 0.0, 1.0)[..., None]
    pos = np.clip(solar_idx, 0.0, 1.0)[..., None]
    neu = hex_rgb("#d9d3c0")
    sol_rgb = neu * (1 - neg - pos) + hex_rgb("#245a96") * neg + hex_rgb("#e8892c") * pos
    sol_rgb[water_nu] = hex_rgb("#386a82")
    sol_rgb *= (0.78 + 0.28 * shade[..., None])
    solar_png = to_png_b64(np.clip(sol_rgb, 0, 255).astype(np.uint8))

    # (F) Wind Exposure & Lee Snowdrift Map (WNW -> ESE)
    # Exposed Ridge (#d95b38) -> Moderate (#dfd9c7) -> Sheltered Lee / Snowdrift (#3e7db8)
    wnd_rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
    wn = np.clip(wind_exp / 1.15, -1.0, 1.0)
    w_neg = np.clip(-wn, 0.0, 1.0)[..., None]
    w_pos = np.clip(wn, 0.0, 1.0)[..., None]
    wnd_rgb = neu * (1 - w_neg - w_pos) + hex_rgb("#3878b5") * w_neg + hex_rgb("#d95934") * w_pos
    wnd_rgb[water_nu] = hex_rgb("#356880")
    wnd_rgb *= (0.78 + 0.28 * shade[..., None])
    wind_png = to_png_b64(np.clip(wnd_rgb, 0, 255).astype(np.uint8))

    # 10. Downsampled telemetry probe grid (150 x 142 = 10-su spacing = 12 m) for instant hover probe!
    probe_step = 5  # 5 cells of 2-su = 10 su = 12 m
    z_p = np.round(z_m_nu[::probe_step, ::probe_step]).astype(int).tolist()
    sl_p = np.round(slope_deg[::probe_step, ::probe_step]).astype(int).tolist()
    ge_p = geo_id[::probe_step, ::probe_step].astype(int).tolist()
    we_p = np.round(wind_exp[::probe_step, ::probe_step] * 10).astype(int).tolist()
    so_p = np.round(solar_idx[::probe_step, ::probe_step] * 10).astype(int).tolist()

    # 11. True 1:1 Orthogonal Cross-Sections
    # A-A': SW Valley (-140, -340) -> Drawbridge/Plains -> Wind -> Dragonsreach Crag (760, 720) -> NE edge (940, 820)
    sec_A = sample_section(ext_smooth, rock_mask, (-140, -340), (920, 820), n=260)
    sec_A["id"] = "A"
    sec_A["name"] = "Section A–A′ · SW Valley → Bluff Climb → Summit Crag (SW→NE)"
    sec_A["markers"] = [
        {"d_m": 440,  "label": "SW Tundra Apron"},
        {"d_m": 825,  "label": "Plains Shelf"},
        {"d_m": 1165, "label": "Wind Plateau"},
        {"d_m": 1525, "label": "Summit Crag"},
        {"d_m": 1760, "label": "NE Drop"},
    ]

    # B-B': NW Tundra (80, 760) -> North Shadow Cliff -> Wind Plateau (485, 325) -> SE Shoulder -> White River Gorge (1180, -360)
    sec_B = sample_section(ext_smooth, rock_mask, (80, 760), (1180, -360), n=260)
    sec_B["id"] = "B"
    sec_B["name"] = "Section B–B′ · NW Tundra → North Cliff → Wind Shelf → White River Gorge (NW→SE)"
    sec_B["markers"] = [
        {"d_m": 310,  "label": "NW Tundra"},
        {"d_m": 650,  "label": "N Shadow Cliff"},
        {"d_m": 925,  "label": "Wind Shelf"},
        {"d_m": 1350, "label": "SE Shoulder"},
        {"d_m": 1750, "label": "White River"},
    ]

    # 12. Natural Landform Labels (ZERO buildings, purely geographical landform features!)
    landforms = [
        {"name": "DRAGONSREACH SUMMIT CRAG",    "xy": [705, 670], "z_m": 195, "note": "Sheer fractured bedrock spur rising ~165 m above valley datum; natural fortress plinth & artesian fault focus."},
        {"name": "NORTH SHADOW ESCARPMENT",     "xy": [410, 530], "z_m": 128, "note": "Permanently shaded N/NW rock face in winter (60°N sun altitude ~10°); natural cold-trap pocket."},
        {"name": "EASTERN CLIFF SPUR",          "xy": [745, 390], "z_m": 122, "note": "Exposed bare metamorphic rock shelf isolated from lower slopes by steep talus cliffs."},
        {"name": "MIDDLE BENCH (WIND SHELF)",   "xy": [455, 335], "z_m": 106, "note": "Elevated south-tilted glacial till terrace (+106 m), upwind of lower valley haze."},
        {"name": "LOWER BENCH (PLAINS SHELF)",  "xy": [410, 125], "z_m": 84,  "note": "Warm south-facing loam terrace catching maximum winter sunlight; earliest snowmelt on the bluff."},
        {"name": "WESTERN RAVINE & GORGE",      "xy": [75, 240],  "z_m": 24,  "note": "Steep rock-walled transverse stream cut separating the western tundra apron from the bluff."},
        {"name": "SW TUNDRA APRON",             "xy": [40, -140], "z_m": 16,  "note": "Gentle 3–7° glacial-till apron below the bluff; primary flat/gentle approach ground."},
        {"name": "SE WIND-EXPOSED SHOULDER",    "xy": [720, -120],"z_m": 42,  "note": "Unobstructed ridge catching steady WNW→ESE tundra winds; natural wind-power ridge."},
        {"name": "WHITE RIVER (50–68 m MAIN STEM)", "xy": [1145, -60],  "z_m": 4,  "note": "Proportionate 50–68 m wide river flowing NNE past the eastern bluff; wide enough for log-driving & gristmills."},
        {"name": "WHITERUN FORKED CREEK & CONFLUENCE", "xy": [720, -295], "z_m": 6, "note": "Natural forked spring-fed tributary uniting the twin southern bluff falls (SW & S grates) and joining the White River at the Y-confluence."},
        {"name": "ALLUVIAL SOUTH MEADOWS",      "xy": [450, -370],"z_m": 22,  "note": "Fertile gentle valley floor south of the forked creek; prime arable loam."},
    ]

    # Deep bedrock geological fault line running beneath the Dragonsreach crag & eastern spur
    fault_line = [[220, 495], [380, 515], [530, 545], [645, 610], [740, 685], [840, 745]]

    # Authoritative quantitative Layer 1 dossier (saved to state/layer1_base.json)
    dossier = {
        "version": "1.0",
        "layer": "Layer 1 · Bare Expanded Land Base (Zero Buildings)",
        "updated": "2026-12-14",
        "proportionality": {
            "strict_uniform_xyz": True,
            "vanilla_human_door_m_per_su": VANILLA_M_PER_SU,
            "expanded_m_per_su": M_PER_SU,
            "linear_enlargement_factor": round(LINEAR_ENLARGEMENT, 3),
            "area_enlargement_factor": round(AREA_ENLARGEMENT, 2),
            "vanilla_bluff_area_ha": round(46.7 / AREA_ENLARGEMENT, 2),
            "expanded_bluff_area_ha": round(float(bm.sum() * ha_per_nu), 1),
            "study_window_m": [round(SPAN_X * M_PER_SU), round(SPAN_Y * M_PER_SU)],
            "study_window_ha": round(float(bm.size * ha_per_nu), 1),
            "bluff_rise_to_run_ratio": "1 : 6.69 (exact vanilla 1:1:1 proportion preserved — zero vertical squashing)",
            "vanilla_gate_to_summit": {"run_m": 152, "rise_m": 22.8},
            "expanded_gate_to_summit": {"run_m": 844, "rise_m": 126.1},
            "real_world_relief_benchmarks": [
                "Edinburgh Castle Rock: ~120 m above valley",
                "Salzburg Hohensalzburg: ~120 m above Salzach River",
                "Tallinn Toompea + Lower Town: ~42 ha walled core",
                "Orvieto Volcanic Tuff Bluff: ~195 m above valley"
            ]
        },
        "relief_summary_m": {
            "valley_datum": 0.0,
            "min_elevation_m": round(float(z_m_nu.min()), 1),
            "max_elevation_m": round(float(z_m_nu.max()), 1),
            "total_relief_m": round(float(z_m_nu.max() - z_m_nu.min()), 1),
            "contour_interval_minor_m": 10.0,
            "contour_interval_major_m": 25.0,
        },
        "slope_buildability": slope_stats,
        "geological_composition": geo_stats,
        "ecological_landcover": eco_stats,
        "microclimate": {
            "latitude_model_deg_n": 60.0,
            "winter_solstice_noon_alt_deg": 10.0,
            "summer_solstice_noon_alt_deg": 53.0,
            "prevailing_wind": "WNW -> ESE (Azimuth 295 deg)",
            "wind_notes": "Exposed SW/SE/E shoulders receive strong steady tundra wind; SE lee pockets below cliffs trap winter snowdrifts and stagnant smoke.",
            "solar_notes": "South/SW-facing Plains & Wind shelves maximize low winter sunlight and melt first; N/NW crag escarpment sits in permanent deep-winter shadow.",
            "fault_line_note": "Deep SW-to-NE fractured bedrock fault beneath the summit bluff controls natural crag springs and rock-cut vault potential."
        },
        "cross_sections": {
            "A": {"name": sec_A["name"], "length_m": sec_A["length_m"], "min_z_m": sec_A["min_z_m"], "max_z_m": sec_A["max_z_m"]},
            "B": {"name": sec_B["name"], "length_m": sec_B["length_m"], "min_z_m": sec_B["min_z_m"], "max_z_m": sec_B["max_z_m"]},
        },
        "landforms": landforms,
    }

    OUT_JSON.write_text(json.dumps(dossier, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")

    # Scale comparison vanilla polygon (centered inside expanded bluff at exact 1 / 5.543 linear scale!)
    cx_b = float(np.mean([p[0] for p in bluff_poly_su]))
    cy_b = float(np.mean([p[1] for p in bluff_poly_su]))
    vanilla_mini = [
        [cx_b + (p[0] - cx_b) / LINEAR_ENLARGEMENT, cy_b + (p[1] - cy_b) / LINEAR_ENLARGEMENT]
        for p in bluff_poly_su
    ]

    return {
        "dossier": dossier,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y, "m_per_su": M_PER_SU},
        "rasters": {
            "relief": relief_maps,
            "slope": slope_png,
            "geology": geo_png,
            "ecology": eco_png,
            "solar": solar_png,
            "wind": wind_png,
        },
        "contours": contours,
        "drainage": drainage_paths,
        "fault_line": " ".join(f"{sx(p[0])},{sy(p[1])}" for p in fault_line),
        "bluff_outline": " ".join(f"{sx(p[0])},{sy(p[1])}" for p in bluff_poly_su),
        "vanilla_mini": " ".join(f"{sx(p[0])},{sy(p[1])}" for p in vanilla_mini),
        "sections": {"A": sec_A, "B": sec_B},
        "probe": {"step_su": probe_step * 2, "w": len(z_p[0]), "h": len(z_p), "z": z_p, "sl": sl_p, "ge": ge_p, "we": we_p, "so": so_p},
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Layer 1: Bare Expanded Whiterun Land Base</title>
<style>
  :root {
    --bg: #121619;
    --panel: #191f24;
    --panel2: #212930;
    --border: #2e3841;
    --ink: #eef0eb;
    --muted: #98a4ac;
    --accent: #dfa946;
    --teal: #4ac0b8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; font-size: 12.5px; }
  .app { display: grid; grid-template-columns: 298px 1fr 318px; grid-template-rows: 50px 1fr 142px; height: 100vh; width: 100vw; }

  .topbar {
    grid-column: 1 / 4; background: #0e1316; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 15px; gap: 12px;
  }
  .brand { display: flex; align-items: baseline; gap: 10px; }
  .brand .tag { font-size: 10px; font-weight: 800; letter-spacing: 0.15em; text-transform: uppercase; color: var(--accent); }
  .brand h1 { font-size: 15.5px; font-weight: 700; color: #f7f1e3; }
  .brand .sub { font-size: 11px; color: var(--muted); }
  .bar-group { display: flex; align-items: center; gap: 5px; }
  .btn {
    background: var(--panel2); color: var(--ink); border: 1px solid var(--border);
    padding: 5px 9px; border-radius: 5px; font-size: 11px; font-weight: 600; cursor: pointer; transition: all 0.12s;
  }
  .btn:hover { border-color: var(--accent); color: #fff; }
  .btn.active { background: var(--accent); color: #121618; border-color: var(--accent); }
  .btn.seas.active { background: #296865; color: #f3fbfa; border-color: #4ec4bc; }

  .left, .right { background: var(--panel); overflow-y: auto; padding: 11px 12px; }
  .left { border-right: 1px solid var(--border); }
  .right { border-left: 1px solid var(--border); }
  .sec-h {
    font-size: 10px; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent);
    margin: 12px 0 6px; padding-bottom: 4px; border-bottom: 1px solid var(--border);
  }
  .sec-h:first-child { margin-top: 1px; }

  .mode-btn {
    width: 100%; text-align: left; display: flex; align-items: flex-start; gap: 8px;
    padding: 7px 9px; margin-bottom: 5px; border-radius: 6px; cursor: pointer;
    background: var(--panel2); border: 1px solid var(--border); color: var(--ink); transition: all 0.12s;
  }
  .mode-btn:hover { border-color: #5b6a76; }
  .mode-btn.active { background: #263239; border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
  .mode-btn .m-t { font-size: 12px; font-weight: 700; color: #f8f3e8; }
  .mode-btn .m-d { font-size: 10.5px; color: var(--muted); line-height: 1.32; margin-top: 2px; }

  .chk-row {
    display: flex; align-items: center; gap: 7px; padding: 5px 7px; margin-bottom: 4px;
    background: #1d242a; border: 1px solid var(--border); border-radius: 5px; cursor: pointer; font-size: 11.5px;
  }
  .chk-row input { accent-color: var(--accent); cursor: pointer; }

  .card { background: var(--panel2); border: 1px solid var(--border); border-radius: 6px; padding: 9px 10px; margin-bottom: 8px; }
  .prop-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 5px; margin-top: 5px; }
  .prop-box { background: #182026; border: 1px solid var(--border); border-radius: 4px; padding: 6px 7px; }
  .prop-val { font-size: 13.5px; font-weight: 700; color: #f6eedb; }
  .prop-lbl { font-size: 9.8px; color: var(--muted); margin-top: 1px; }

  .bar-row { margin-bottom: 6px; }
  .bar-top { display: flex; justify-content: space-between; font-size: 10.5px; color: #d8dfe3; margin-bottom: 2px; }
  .bar-track { height: 7px; background: #14191d; border-radius: 3px; overflow: hidden; border: 1px solid #2a333b; }
  .bar-fill { height: 100%; border-radius: 2px; }

  .strata-box { display: flex; flex-direction: column; gap: 2px; margin-top: 5px; }
  .stratum { display: flex; align-items: center; justify-content: space-between; padding: 4px 7px; border-radius: 3px; font-size: 10.5px; color: #121618; font-weight: 700; }

  .stage { position: relative; background: #1d2226; overflow: hidden; cursor: grab; user-select: none; }
  .stage:active { cursor: grabbing; }
  #mapSvg { width: 100%; height: 100%; display: block; }
  .hud-tl {
    position: absolute; top: 10px; left: 10px; pointer-events: none;
    background: rgba(14,19,22,0.88); border: 1px solid rgba(223,169,70,0.45);
    padding: 7px 11px; border-radius: 6px;
  }
  .hud-tl .t { font-size: 12.5px; font-weight: 700; color: #f8f1e0; }
  .hud-tl .s { font-size: 10.5px; color: #b7c4cb; margin-top: 2px; }
  .hud-bl {
    position: absolute; bottom: 10px; left: 10px; display: flex; align-items: center; gap: 10px;
    background: rgba(14,19,22,0.9); border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
  }
  .scale-track { height: 6px; border: 1px solid #e2dccb; border-top: none; display: flex; }
  .scale-lbls { display: flex; justify-content: space-between; font-size: 9.5px; color: #e2dccb; margin-top: 2px; }
  .hud-br { position: absolute; bottom: 10px; right: 10px; display: flex; gap: 4px; }
  .zbtn {
    width: 29px; height: 29px; border-radius: 5px; border: 1px solid var(--border);
    background: rgba(14,19,22,0.9); color: #fff; font-size: 15px; font-weight: 700; cursor: pointer;
  }
  .zbtn:hover { border-color: var(--accent); color: var(--accent); }
  .compass {
    position: absolute; top: 10px; right: 10px; width: 46px; height: 46px; pointer-events: none;
    background: rgba(14,19,22,0.86); border: 1px solid var(--border); border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }
  .probe-bar {
    position: absolute; bottom: 10px; left: 50%; transform: translateX(-50%); pointer-events: none;
    background: rgba(14,19,22,0.90); border: 1px solid var(--border); padding: 6px 12px; border-radius: 6px;
    font-size: 10.8px; color: #dce5ea; white-space: nowrap;
  }
  .probe-bar b { color: var(--accent); }

  /* BOTTOM CROSS-SECTION PANEL */
  .bottom {
    grid-column: 1 / 4; background: #0f1418; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 298px 1fr 318px;
  }
  .bot-left { padding: 9px 13px; border-right: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }
  .bot-mid { padding: 6px 14px; display: flex; flex-direction: column; justify-content: center; }
  .bot-right { padding: 9px 12px; border-left: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }

  /* SVG styles */
  .c-minor { fill: none; stroke: rgba(45, 38, 28, 0.25); stroke-width: 0.85; }
  .c-major { fill: none; stroke: rgba(34, 28, 20, 0.54); stroke-width: 1.55; }
  .c-lbl { font-size: 9px; font-weight: 700; fill: #262018; paint-order: stroke; stroke: rgba(242,236,220,0.78); stroke-width: 2.5px; pointer-events: none; }
  .lf-lbl { font-size: 10.5px; font-weight: 800; letter-spacing: 0.04em; fill: #fff8e6; paint-order: stroke; stroke: rgba(16,20,23,0.9); stroke-width: 3.6px; text-anchor: middle; pointer-events: none; }
  .lf-sub { font-size: 9px; font-weight: 600; fill: #d0e2e8; paint-order: stroke; stroke: rgba(16,20,23,0.88); stroke-width: 2.8px; text-anchor: middle; pointer-events: none; }
  .sec-line { fill: none; stroke-width: 2.4; stroke-dasharray: 10 5; }
  .sec-badge circle { stroke: #121618; stroke-width: 2; }
  .sec-badge text { font-size: 11px; font-weight: 800; fill: #121618; text-anchor: middle; dominant-baseline: central; }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="tag">Layer 1 · Bare Land Base</span>
      <h1>Whiterun · Expanded Proportional Landform</h1>
      <span class="sub">Zero Buildings · Strict 1:1:1 Vanilla Proportion (5.54× Linear · 30.7× Area · 46.7 ha Bluff / 306.7 ha Valley)</span>
    </div>
    <div class="bar-group" id="viewBar">
      <button class="btn active" data-view="valley">Full Valley (307 ha)</button>
      <button class="btn" data-view="bluff">Bluff Core (46.7 ha)</button>
      <button class="btn" data-view="ravine">West Ravine &amp; Apron</button>
      <button class="btn" data-view="river">SE Ridge &amp; White River</button>
    </div>
    <div class="bar-group" id="seasonBar">
      <button class="btn seas active" data-season="summer">Summer</button>
      <button class="btn seas" data-season="autumn">Autumn</button>
      <button class="btn seas" data-season="winter">Winter</button>
      <button class="btn seas" data-season="spring">Spring</button>
    </div>
  </header>

  <aside class="left">
    <div class="sec-h">Layer 1 Scientific Base Modes</div>
    <button class="mode-btn active" data-mode="relief">
      <div><div class="m-t">1 · Relief Topography</div><div class="m-d">Swiss multi-directional hillshade, hypsometric elevation bands, bare crag rock &amp; natural streams.</div></div>
    </button>
    <button class="mode-btn" data-mode="slope">
      <div><div class="m-t">2 · Slope &amp; Buildability</div><div class="m-d">Exact 5-class geotechnical gradient (0–5° flat through &gt;30° sheer unbuildable cliff).</div></div>
    </button>
    <button class="mode-btn" data-mode="geology">
      <div><div class="m-t">3 · Geological Composition</div><div class="m-d">Bedrock crag, talus scree, glacial till/loam shelves, alluvial silt, wet peat &amp; bedrock fault.</div></div>
    </button>
    <button class="mode-btn" data-mode="ecology">
      <div><div class="m-t">4 · Natural Landcover</div><div class="m-d">Pre-urban tundra grass, crag lichen, sheltered Nordic pine, riparian willow &amp; fertile meadows.</div></div>
    </button>
    <button class="mode-btn" data-mode="solar">
      <div><div class="m-t">5 · Solar Aspect (60°N)</div><div class="m-d">Computed winter-weighted sun gain: warm south melt terraces vs. permanent north shadow cold-traps.</div></div>
    </button>
    <button class="mode-btn" data-mode="wind">
      <div><div class="m-t">6 · Wind Exposure (WNW→ESE)</div><div class="m-d">Topographic wind-scoured ridges (windmill sites) vs. sheltered SE lee pockets (snowdrift &amp; smoke traps).</div></div>
    </button>

    <div class="sec-h">Vector Analytical Overlays</div>
    <label class="chk-row"><input type="checkbox" checked data-ov="contours" /> Topographic Contours (10 m / 25 m)</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="sections" /> Cross-Section Cut Lines (A–A′ &amp; B–B′)</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="landforms" /> Natural Landform Labels</label>
    <label class="chk-row"><input type="checkbox" data-ov="drainage" /> Pre-Urban Surface Runoff &amp; Bedrock Fault</label>
    <label class="chk-row"><input type="checkbox" data-ov="windArrows" /> Prevailing Wind Streamlines (WNW→ESE)</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="proportion" /> Bluff Rim &amp; 1× Vanilla Scale Ghost</label>

    <div class="sec-h">Strict 1:1:1 Proportions</div>
    <div class="card">
      <div style="font-size:11px;color:#d6e0e5;line-height:1.4">
        <b>Zero vertical distortion.</b> Every X, Y, and Z axis scales identically by <b>5.54×</b> from vanilla 1× human-door scale (<span style="color:var(--accent)">1.20 m/su</span>).
      </div>
      <div class="prop-grid">
        <div class="prop-box"><div class="prop-val">1.5 → 46.7 ha</div><div class="prop-lbl">Bluff Core (30.7× area)</div></div>
        <div class="prop-box"><div class="prop-val">1 : 6.69</div><div class="prop-lbl">Exact Rise : Run Ratio</div></div>
        <div class="prop-box"><div class="prop-val">844 m / +126 m</div><div class="prop-lbl">Gate → Summit Climb</div></div>
        <div class="prop-box"><div class="prop-val">280 m</div><div class="prop-lbl">Total Window Relief</div></div>
      </div>
    </div>
  </aside>

  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="t" id="hudTitle">Layer 1 · Relief Topography (Bare Landform · Zero Buildings)</div>
      <div class="s" id="hudSub">Strict 1:1:1 proportional scale · 1,800 m × 1,704 m study window (306.7 ha)</div>
    </div>
    <div class="probe-bar" id="probeBar">Hover terrain to probe elevation, slope, geology &amp; wind exposure</div>
    <div class="compass">
      <svg width="38" height="38" viewBox="0 0 40 40">
        <polygon points="20,4 24,20 20,17 16,20" fill="#dfa946"/>
        <polygon points="20,36 24,20 20,23 16,20" fill="#66747e"/>
        <text x="20" y="12" fill="#fff" font-size="7" font-weight="800" text-anchor="middle" dy="-4">N</text>
      </svg>
    </div>
    <div class="hud-bl">
      <div>
        <div class="scale-track" id="scaleTrack" style="width:120px">
          <div style="width:50%;background:#ebe4d3"></div>
          <div style="width:50%;background:#2e373e"></div>
        </div>
        <div class="scale-lbls"><span>0</span><span id="scMid">100 m</span><span id="scEnd">200 m</span></div>
      </div>
      <div style="font-size:10px;color:#b2bfc7;border-left:1px solid #35414a;padding-left:8px" id="coordReadout">E 0 m · N 0 m</div>
    </div>
    <div class="hud-br">
      <button class="zbtn" id="zIn">+</button>
      <button class="zbtn" id="zOut">−</button>
      <button class="zbtn" id="zReset">⟲</button>
    </div>
  </main>

  <aside class="right">
    <div class="sec-h" id="rightTitle">Active Mode Quantitative Breakdown</div>
    <div class="card" id="modeBreakdown"></div>

    <div class="sec-h">Vanilla vs. Expanded Proportion Proof</div>
    <div class="card">
      <svg id="scaleCompareSvg" width="100%" height="112" viewBox="0 0 280 112"></svg>
      <div style="font-size:10.5px;color:var(--muted);line-height:1.38;margin-top:4px">
        Inner dashed polygon = <b>vanilla Skyrim at 1× human door (1.5 ha, 152 m run)</b>. Outer shape = <b>exact same bluff enlarged 5.54× (46.7 ha, 844 m run)</b>—comparable to Edinburgh Castle Rock (+120 m) &amp; Tallinn (42 ha).
      </div>
    </div>

    <div class="sec-h">Bluff Stratigraphic Composition</div>
    <div class="card">
      <div class="strata-box">
        <div class="stratum" style="background:#8fa868"><span>Topsoil &amp; Tundra Turf</span><span>0.3–1.2 m</span></div>
        <div class="stratum" style="background:#c9b386"><span>Glacial Till &amp; Loam Shelves</span><span>2–12 m</span></div>
        <div class="stratum" style="background:#a89476"><span>Colluvium / Cliff Talus Skirts</span><span>1–8 m</span></div>
        <div class="stratum" style="background:#7d858c;color:#f6f8fa"><span>Fractured Bedrock Bluff</span><span>+165 m crag</span></div>
        <div class="stratum" style="background:#3a7d96;color:#f4fbff"><span>Deep Artesian Fault Zone</span><span>SW→NE strike</span></div>
      </div>
    </div>
  </aside>

  <footer class="bottom">
    <div class="bot-left">
      <div>
        <div class="sec-h" style="margin-top:0">True Orthogonal Cross-Sections</div>
        <div style="display:flex;gap:5px;margin-bottom:6px">
          <button class="btn active" id="btnSecA" style="flex:1">A–A′ (SW→NE Climb)</button>
          <button class="btn" id="btnSecB" style="flex:1">B–B′ (NW→SE River)</button>
        </div>
        <div style="display:flex;gap:5px">
          <button class="btn active" id="btnExag1" style="flex:1">True 1:1 Ratio</button>
          <button class="btn" id="btnExag2" style="flex:1">2× Vertical Relief</button>
        </div>
      </div>
      <div style="font-size:10.5px;color:var(--muted)" id="secMeta">Span 1,878 m · True 1:1 horizontal-to-vertical proportion</div>
    </div>
    <div class="bot-mid">
      <svg id="sectionSvg" width="100%" height="126" viewBox="0 0 820 126" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
    <div class="bot-right">
      <div class="sec-h" style="margin-top:0">Geotechnical Takeaways (For Layers 2+)</div>
      <div style="font-size:10.8px;color:#cfd8dd;line-height:1.42">
        • <b>48.5% of the 46.7 ha bluff</b> is &gt;18° steep retaining slope or sheer bedrock cliff—forcing terraced urbanism.<br/>
        • <b>128.1 ha of 0–10° buildable ground</b> wraps the SW/S/SE valley floor—explaining why a 10k city spills outside the bluff.<br/>
        • <b>60°N solar + WNW wind physics</b> lock south terraces for warmth and north cliffs for refrigeration.
      </div>
    </div>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const D = DATA.dossier;
const B = DATA.bounds;
const sx = x => +(x - B.x0).toFixed(1);
const sy = y => +(B.y1 - y).toFixed(1);

const VIEWS = {
  valley: { vb: [0, 0, 1500, 1420],    label: "Full Valley Window (1,800 m × 1,704 m · 306.7 ha)" },
  bluff:  { vb: [330, 35, 820, 920],   label: "Whiterun Bluff Core (46.7 ha · Strict 1:1:1 Proportion)" },
  ravine: { vb: [30, 380, 620, 620],   label: "Western Approach Ravine & SW Tundra Apron" },
  river:  { vb: [620, 560, 860, 820],  label: "SE Wind-Exposed Shoulder & White River Gorge" },
};

const MODE_INFO = {
  relief:  { title: "1 · Relief Topography (Swiss Multi-Hillshade)", sub: "Bare landform · 10 m minor / 25 m major contours · zero buildings" },
  slope:   { title: "2 · Geotechnical Slope & Buildability", sub: "5 slope classes computed directly at strict 1:1:1 proportion" },
  geology: { title: "3 · Geological & Substrate Composition", sub: "Bedrock crag, talus scree, glacial till, alluvial silt & wet peat" },
  ecology: { title: "4 · Pre-Urban Ecological Landcover", sub: "Natural tundra, crag lichen, sheltered Nordic pine & riparian corridor" },
  solar:   { title: "5 · Solar Aspect & 60°N Thermal Insolation", sub: "Warm south/SW melt terraces vs. permanently shaded north crag cold-traps" },
  wind:    { title: "6 · Wind Exposure & Lee Snowdrifts (WNW→ESE)", sub: "Exposed wind-power ridges (orange) vs. sheltered SE lee drift pockets (blue)" },
};

const state = {
  mode: 'relief',
  season: 'summer',
  view: 'valley',
  vb: [...VIEWS.valley.vb],
  ov: { contours: true, sections: true, landforms: true, drainage: false, windArrows: false, proportion: true },
  secId: 'A',
  exag: 1,
};

const params = new URLSearchParams(location.search);
if (params.get('mode') && MODE_INFO[params.get('mode')]) state.mode = params.get('mode');
if (params.get('season') && DATA.rasters.relief[params.get('season')]) state.season = params.get('season');
if (params.get('view') && VIEWS[params.get('view')]) { state.view = params.get('view'); state.vb = [...VIEWS[state.view].vb]; }
if (params.get('sec') === 'B') state.secId = 'B';
if (params.get('exag') === '2') state.exag = 2;
if (params.get('ov')) {
  const s = new Set(params.get('ov').split(','));
  for (const k of Object.keys(state.ov)) state.ov[k] = s.has(k);
}

const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}

const svg = document.getElementById('mapSvg');

function buildMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  const mkArr = (id, col) => {
    const m = el('marker', { id, viewBox: '0 0 10 10', refX: 7, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto' }, defs);
    el('path', { d: 'M 1 1.5 L 9 5 L 1 8.5 z', fill: col }, m);
  };
  mkArr('arrW', '#f2c95c');

  // Base Raster Image
  el('image', { id: 'rasterImg', x: 0, y: 0, width: B.w, height: B.h, preserveAspectRatio: 'none' }, svg);

  // Contours overlay
  const gC = el('g', { id: 'ov-contours' }, svg);
  DATA.contours.forEach(c => {
    el('path', { d: c.d, class: c.major ? 'c-major' : 'c-minor' }, gC);
    if (c.major && c.label_pt && c.z_m >= 0) {
      const t = el('text', { x: c.label_pt[0], y: c.label_pt[1], class: 'c-lbl', 'text-anchor': 'middle' }, gC);
      t.textContent = `+${c.z_m}m`;
    }
  });

  // Natural Pre-Urban Drainage + Bedrock Fault Line
  const gD = el('g', { id: 'ov-drainage' }, svg);
  DATA.drainage.forEach(d => {
    el('path', { d, fill: 'none', stroke: '#2dcbe0', 'stroke-width': 2.0, 'stroke-opacity': 0.82, 'stroke-linecap': 'round' }, gD);
  });
  el('polyline', {
    points: DATA.fault_line, fill: 'none', stroke: '#ff5247', 'stroke-width': 3.4,
    'stroke-dasharray': '12 6', 'stroke-linecap': 'round'
  }, gD);
  el('text', { x: sx(610), y: sy(618), class: 'lf-lbl', 'font-size': 10, fill: '#ffb8b2' }, gD).textContent = "DEEP BEDROCK FAULT STRIKE (SW→NE)";

  // Wind streamlines (WNW -> ESE)
  const gW = el('g', { id: 'ov-windArrows' }, svg);
  const wLines = [
    [[-160, 680], [180, 520]], [[-170, 410], [150, 260]], [[-150, 120], [160, -25]],
    [[140, 740], [490, 575]], [[780, 560], [1140, 390]], [[640, 120], [1040, -68]],
    [[540, -180], [940, -365]],
  ];
  wLines.forEach(([a, b]) => {
    el('line', {
      x1: sx(a[0]), y1: sy(a[1]), x2: sx(b[0]), y2: sy(b[1]),
      stroke: '#f2c95c', 'stroke-width': 2.4, 'stroke-dasharray': '9 6', 'stroke-opacity': 0.9,
      'marker-end': 'url(#arrW)'
    }, gW);
  });

  // Bluff Rim Reference & 1x Vanilla Footprint Comparison Ghost
  const gP = el('g', { id: 'ov-proportion' }, svg);
  el('polygon', {
    points: DATA.bluff_outline, fill: 'none', stroke: '#f7efd8', 'stroke-width': 2.0,
    'stroke-dasharray': '8 5', 'stroke-opacity': 0.85
  }, gP);
  el('polygon', {
    points: DATA.vanilla_mini, fill: 'rgba(223,169,70,0.22)', stroke: '#dfa946', 'stroke-width': 2.0,
    'stroke-dasharray': '4 3'
  }, gP);
  el('text', { x: sx(505), y: sy(268), class: 'lf-sub', 'font-size': 9.2 }, gP).textContent = "1× VANILLA BLUFF (1.5 ha)";

  // Section Cut Lines A-A' and B-B'
  const gS = el('g', { id: 'ov-sections' }, svg);
  const drawCut = (sec, col, lbl0, lbl1) => {
    const x0 = sx(sec.p0[0]), y0 = sy(sec.p0[1]);
    const x1 = sx(sec.p1[0]), y1 = sy(sec.p1[1]);
    el('line', { x1: x0, y1: y0, x2: x1, y2: y1, class: 'sec-line', stroke: '#121618', 'stroke-width': 4.4 }, gS);
    el('line', { x1: x0, y1: y0, x2: x1, y2: y1, class: 'sec-line', stroke: col, 'stroke-width': 2.4 }, gS);
    [[x0, y0, lbl0], [x1, y1, lbl1]].forEach(([bx, by, txt]) => {
      const g = el('g', { class: 'sec-badge', transform: `translate(${bx},${by})`, style: 'cursor:pointer' }, gS);
      el('circle', { r: 13, fill: col }, g);
      el('text', {}, g).textContent = txt;
      g.addEventListener('click', () => { state.secId = sec.id; syncUI(); });
    });
  };
  drawCut(DATA.sections.A, '#f0b849', 'A', "A′");
  drawCut(DATA.sections.B, '#4ac0b8', 'B', "B′");

  // Natural Landform Labels (ZERO buildings!)
  const gL = el('g', { id: 'ov-landforms' }, svg);
  D.landforms.forEach(lf => {
    const x = sx(lf.xy[0]), y = sy(lf.xy[1]);
    el('circle', { cx: x, cy: y, r: 3.2, fill: '#fff8e6', stroke: '#14181b', 'stroke-width': 1.4 }, gL);
    el('text', { x, y: y - 9, class: 'lf-lbl' }, gL).textContent = lf.name;
    el('text', { x, y: y + 11, class: 'lf-sub' }, gL).textContent = `~+${lf.z_m} m`;
  });

  syncUI();
}

function renderScaleInset() {
  const sc = document.getElementById('scaleCompareSvg');
  // Map bluff_outline into [18..148, 8..104] and vanilla_mini side-by-side at exact 1/5.543 scale!
  const pts = DATA.bluff_outline.split(' ').map(s => s.split(',').map(Number));
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  const scale = Math.min(115 / (maxX - minX), 86 / (maxY - minY));
  const bigPts = pts.map(p => `${(24 + (p[0] - minX) * scale).toFixed(1)},${(12 + (p[1] - minY) * scale).toFixed(1)}`).join(' ');
  const ratio = 1 / D.proportionality.linear_enlargement_factor;
  const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
  const miniPts = pts.map(p => `${(208 + (p[0] - cx) * scale * ratio).toFixed(1)},${(55 + (p[1] - cy) * scale * ratio).toFixed(1)}`).join(' ');

  sc.innerHTML = `
    <rect x="2" y="2" width="276" height="108" rx="5" fill="#14191d" stroke="#2d3740"/>
    <polygon points="${bigPts}" fill="rgba(74,192,184,0.22)" stroke="#4ac0b8" stroke-width="1.8"/>
    <text x="80" y="102" fill="#d9ecea" font-size="9.5" font-weight="700" text-anchor="middle">Expanded (46.7 ha · 844 m)</text>
    <polygon points="${miniPts}" fill="rgba(223,169,70,0.45)" stroke="#dfa946" stroke-width="1.6"/>
    <text x="208" y="102" fill="#f0cb75" font-size="9.5" font-weight="700" text-anchor="middle">Vanilla 1× (1.5 ha · 152 m)</text>
    <text x="155" y="57" fill="#8b98a1" font-size="10" font-weight="700" text-anchor="middle">5.54×</text>
  `;
}

function renderBreakdown() {
  const box = document.getElementById('modeBreakdown');
  const title = document.getElementById('rightTitle');

  if (state.mode === 'slope') {
    title.textContent = 'Geotechnical Slope · Bluff (46.7 ha) vs. Valley';
    box.innerHTML = D.slope_buildability.map(s => `
      <div class="bar-row">
        <div class="bar-top"><span><b style="color:${s.color}">■</b> ${s.label}</span><span><b>${s.bluff_ha} ha</b> bluff (${s.bluff_pct}%) · ${s.valley_ha} ha val</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, s.bluff_pct * 2.2)}%;background:${s.color}"></div></div>
      </div>
    `).join('');
  } else if (state.mode === 'geology') {
    title.textContent = 'Geological & Substrate Composition';
    box.innerHTML = D.geological_composition.map(g => `
      <div class="bar-row">
        <div class="bar-top"><span><b style="color:${g.color}">■</b> ${g.label}</span><span><b>${g.valley_pct}%</b> (${g.valley_ha} ha)</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, g.valley_pct * 1.4)}%;background:${g.color}"></div></div>
        <div style="font-size:9.8px;color:var(--muted);margin-top:1px">${g.note}</div>
      </div>
    `).join('');
  } else if (state.mode === 'ecology') {
    title.textContent = 'Pre-Urban Ecological Landcover (306.7 ha)';
    box.innerHTML = D.ecological_landcover.map(e => `
      <div class="bar-row">
        <div class="bar-top"><span><b style="color:${e.color}">■</b> ${e.label}</span><span><b>${e.valley_pct}%</b> (${e.valley_ha} ha)</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, e.valley_pct * 1.6)}%;background:${e.color}"></div></div>
      </div>
    `).join('');
  } else if (state.mode === 'solar') {
    title.textContent = '60°N Nordic Solar & Thermal Aspect';
    box.innerHTML = `
      <div style="font-size:11px;color:#dbe3e8;line-height:1.45">
        <p style="margin-bottom:6px"><b style="color:#e8892c">■ Warm South/SW Terraces:</b> Catch low 10° winter sun directly; snow melts earliest—prime sunny settlement &amp; herb/garden aspect.</p>
        <p style="margin-bottom:6px"><b style="color:#d9d3c0">■ Neutral East/West Slopes:</b> Balanced morning/afternoon exposure.</p>
        <p><b style="color:#4689cc">■ Deep North Shadow Belt:</b> Permanently shadowed by the 165 m crag in winter—natural refrigeration for icehouses, cold cellars &amp; crypts.</p>
      </div>`;
  } else if (state.mode === 'wind') {
    title.textContent = 'WNW → ESE Topographic Wind Exposure';
    box.innerHTML = `
      <div style="font-size:11px;color:#dbe3e8;line-height:1.45">
        <p style="margin-bottom:6px"><b style="color:#d95934">■ Wind-Scoured Ridges (High Exposure):</b> Unobstructed WNW tundra gusts—ideal wind-power shoulders, highest winter windchill.</p>
        <p style="margin-bottom:6px"><b style="color:#d9d3c0">■ Moderate Slopes:</b> Steady ventilation sweeping smoke SE away from the bluff.</p>
        <p><b style="color:#4b90d1">■ Sheltered SE Lee Pockets:</b> Low wind speed behind cliffs—winter snowdrifts pile deep here and stagnant valley smoke settles.</p>
      </div>`;
  } else {
    title.textContent = 'Relief & Hypsometric Composition Summary';
    box.innerHTML = `
      <div style="font-size:11px;color:#dbe3e8;line-height:1.45;margin-bottom:7px">
        Pure bare terrain sampled from seamless Skyrim SE exterior topography + bedrock crag outcrops (<b>zero buildings or walls</b>).
      </div>
      ${D.slope_buildability.slice(0, 5).map(s => `
        <div class="bar-row" style="margin-bottom:4px">
          <div class="bar-top"><span><b style="color:${s.color}">■</b> ${s.label}</span><span><b>${s.bluff_pct}%</b> bluff · ${s.valley_pct}% valley</span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, s.bluff_pct * 2.2)}%;background:${s.color}"></div></div>
        </div>
      `).join('')}
    `;
  }
}

function renderCrossSection() {
  const sec = DATA.sections[state.secId];
  const ssvg = document.getElementById('sectionSvg');
  const W = 820, H = 126;
  const padL = 44, padR = 24, padT = 16, padB = 24;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const lenM = sec.length_m;

  // At TRUE 1:1 ratio, vertical pixels per metre MUST equal horizontal pixels per metre!
  const pxPerM_X = plotW / lenM;
  const zMinRef = -20;
  const maxFitPxPerM = (plotH - 22) / Math.max(120, sec.max_z_m - zMinRef);
  const pxPerM_Y = state.exag === 1 ? pxPerM_X : Math.min(pxPerM_X * 2.0, maxFitPxPerM);
  const actualExag = +(pxPerM_Y / pxPerM_X).toFixed(2);
  const baseY = H - padB;

  const X = d => padL + d * pxPerM_X;
  const Y = z => baseY - (z - zMinRef) * pxPerM_Y;

  const col = state.secId === 'A' ? '#f0b849' : '#4ac0b8';
  const surfPts = sec.points.map(p => `${X(p.d_m).toFixed(1)},${Y(p.z_m).toFixed(1)}`).join(' ');
  const fillPts = `${X(0).toFixed(1)},${baseY} ${surfPts} ${X(lenM).toFixed(1)},${baseY}`;
  // Sub-surface bedrock band ~18 m below till
  const bedPts = sec.points.map(p => `${X(p.d_m).toFixed(1)},${Math.min(baseY, Y(p.z_m - (p.rock ? 2 : 16))).toFixed(1)}`).join(' ');
  const bedFill = `${X(0).toFixed(1)},${baseY} ${bedPts} ${X(lenM).toFixed(1)},${baseY}`;

  // Elevation grid lines
  const gridZs = state.exag === 1 ? [0, 100, 200] : [0, 50, 100, 150, 200];
  const gridSvg = gridZs.map(z => {
    const yy = Y(z);
    if (yy < padT - 4 || yy > baseY + 2) return '';
    return `<line x1="${padL}" y1="${yy.toFixed(1)}" x2="${W - padR}" y2="${yy.toFixed(1)}" stroke="rgba(255,255,255,0.12)" stroke-dasharray="3 4"/>
            <text x="${padL - 5}" y="${(yy + 3).toFixed(1)}" fill="#8fa0aa" font-size="9" text-anchor="end">+${z}m</text>`;
  }).join('');

  const marksSvg = sec.markers.map(m => {
    const xx = X(m.d_m);
    // Find nearest point z
    const near = sec.points.reduce((a, b) => Math.abs(b.d_m - m.d_m) < Math.abs(a.d_m - m.d_m) ? b : a);
    const yy = Y(near.z_m);
    return `<line x1="${xx.toFixed(1)}" y1="${yy.toFixed(1)}" x2="${xx.toFixed(1)}" y2="${baseY}" stroke="rgba(255,255,255,0.22)" stroke-dasharray="2 3"/>
            <circle cx="${xx.toFixed(1)}" cy="${yy.toFixed(1)}" r="3" fill="#fff7e2" stroke="#111" stroke-width="1"/>
            <text x="${xx.toFixed(1)}" y="${H - 8}" fill="#cbd6dc" font-size="9.2" font-weight="600" text-anchor="middle">${m.label}</text>`;
  }).join('');

  ssvg.innerHTML = `
    <rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="#141a1f" stroke="#29333b"/>
    ${gridSvg}
    <polygon points="${fillPts}" fill="#9c8a68" fill-opacity="0.65"/>
    <polygon points="${bedFill}" fill="#5c646b" fill-opacity="0.88"/>
    <polyline points="${surfPts}" fill="none" stroke="${col}" stroke-width="2.2"/>
    ${marksSvg}
    <text x="${padL + 6}" y="${padT + 12}" fill="${col}" font-size="10" font-weight="700">${sec.name} · ${state.exag === 1 ? 'TRUE 1:1 UNEXAGGERATED' : `${actualExag}× VERTICAL RELIEF`}</text>
    <text x="${W - padR - 6}" y="${padT + 12}" fill="#93a2ab" font-size="9.5" text-anchor="end">Till/Loam (tan) over Fractured Bedrock (slate)</text>
  `;
  document.getElementById('secMeta').textContent = `Span ${sec.length_m} m · Min ${sec.min_z_m} m / Max +${sec.max_z_m} m · ${state.exag === 1 ? 'True 1:1 ratio' : `${actualExag}× vertical`}`;
}

function updateViewBox() {
  svg.setAttribute('viewBox', state.vb.join(' '));
  const rect = svg.getBoundingClientRect();
  if (rect.width > 0) {
    const mPerPx = (state.vb[2] / rect.width) * B.m_per_su;
    const rawM = mPerPx * 130;
    const steps = [50, 100, 200, 250, 500];
    const niceM = steps.find(v => v >= rawM * 0.72) || 500;
    const barPx = Math.max(60, Math.min(180, Math.round(niceM / mPerPx)));
    document.getElementById('scaleTrack').style.width = barPx + 'px';
    document.getElementById('scMid').textContent = (niceM / 2) + ' m';
    document.getElementById('scEnd').textContent = niceM + ' m';
  }
}

function syncUI() {
  const img = document.getElementById('rasterImg');
  const href = state.mode === 'relief' ? DATA.rasters.relief[state.season] : DATA.rasters[state.mode];
  if (img) img.setAttribute('href', href);

  for (const [k, on] of Object.entries(state.ov)) {
    const g = document.getElementById('ov-' + k);
    if (g) g.style.display = on ? 'inline' : 'none';
    const cb = document.querySelector(`input[data-ov="${k}"]`);
    if (cb) cb.checked = on;
  }
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelectorAll('.btn.seas').forEach(b => b.classList.toggle('active', b.dataset.season === state.season));
  document.querySelectorAll('#viewBar .btn').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
  document.getElementById('btnSecA').classList.toggle('active', state.secId === 'A');
  document.getElementById('btnSecB').classList.toggle('active', state.secId === 'B');
  document.getElementById('btnExag1').classList.toggle('active', state.exag === 1);
  document.getElementById('btnExag2').classList.toggle('active', state.exag === 2);

  const mi = MODE_INFO[state.mode];
  document.getElementById('hudTitle').textContent = `Layer 1 · ${mi.title}` + (state.mode === 'relief' ? ` (${state.season.toUpperCase()})` : '');
  document.getElementById('hudSub').textContent = `${mi.sub} · ${VIEWS[state.view].label}`;

  renderBreakdown();
  renderCrossSection();
  updateViewBox();
}

// Controls
document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => {
  state.mode = b.dataset.mode;
  if (state.mode === 'wind') state.ov.windArrows = true;
  if (state.mode === 'geology') state.ov.drainage = true;
  syncUI();
}));
document.querySelectorAll('.btn.seas').forEach(b => b.addEventListener('click', () => { state.season = b.dataset.season; state.mode = 'relief'; syncUI(); }));
document.querySelectorAll('#viewBar .btn').forEach(b => b.addEventListener('click', () => { state.view = b.dataset.view; state.vb = [...VIEWS[state.view].vb]; syncUI(); }));
document.querySelectorAll('input[data-ov]').forEach(cb => cb.addEventListener('change', () => { state.ov[cb.dataset.ov] = cb.checked; syncUI(); }));
document.getElementById('btnSecA').addEventListener('click', () => { state.secId = 'A'; syncUI(); });
document.getElementById('btnSecB').addEventListener('click', () => { state.secId = 'B'; syncUI(); });
document.getElementById('btnExag1').addEventListener('click', () => { state.exag = 1; syncUI(); });
document.getElementById('btnExag2').addEventListener('click', () => { state.exag = 2; syncUI(); });

// Pan, Zoom & Live Geotechnical Cursor Probe
const stage = document.getElementById('stage');
const GEO_NAMES = ["Fractured Bedrock", "Talus Scree", "Glacial Till / Loam", "Alluvial Silt", "Wet Peat Hollow", "River / Creek"];
let drag = false, lx = 0, ly = 0;
stage.addEventListener('mousedown', e => { drag = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('mouseup', () => drag = false);
window.addEventListener('mousemove', e => {
  const rect = svg.getBoundingClientRect();
  const fx = (e.clientX - rect.left) / rect.width;
  const fy = (e.clientY - rect.top) / rect.height;
  if (fx >= 0 && fx <= 1 && fy >= 0 && fy <= 1) {
    const svgX = state.vb[0] + fx * state.vb[2];
    const svgY = state.vb[1] + fy * state.vb[3];
    const suX = svgX + B.x0;
    const suY = B.y1 - svgY;
    document.getElementById('coordReadout').textContent = `E ${(suX * B.m_per_su).toFixed(0)} m · N ${(suY * B.m_per_su).toFixed(0)} m`;

    const P = DATA.probe;
    const pc = Math.floor(svgX / P.step_su);
    const pr = Math.floor(svgY / P.step_su);
    if (pr >= 0 && pr < P.h && pc >= 0 && pc < P.w) {
      const z = P.z[pr][pc];
      const sl = P.sl[pr][pc];
      const ge = GEO_NAMES[P.ge[pr][pc]] || "Till";
      const we = P.we[pr][pc] / 10;
      const wTxt = we > 0.25 ? "Exposed Ridge" : (we < -0.2 ? "Sheltered Lee" : "Moderate");
      const so = P.so[pr][pc] / 10;
      const sTxt = so > 0.2 ? "Warm South" : (so < -0.25 ? "North Shadow" : "Neutral");
      document.getElementById('probeBar').innerHTML = `Elev <b>+${z} m</b> · Slope <b>${sl}°</b> (${Math.round(Math.tan(sl*Math.PI/180)*100)}%) · Substrate <b>${ge}</b> · Sun <b>${sTxt}</b> · Wind <b>${wTxt}</b>`;
    }
  }
  if (!drag) return;
  state.vb[0] -= (e.clientX - lx) * (state.vb[2] / rect.width);
  state.vb[1] -= (e.clientY - ly) * (state.vb[3] / rect.height);
  lx = e.clientX; ly = e.clientY;
  updateViewBox();
});
stage.addEventListener('wheel', e => {
  e.preventDefault();
  const k = e.deltaY > 0 ? 1.14 : 0.88;
  const rect = svg.getBoundingClientRect();
  const mx = state.vb[0] + ((e.clientX - rect.left) / rect.width) * state.vb[2];
  const my = state.vb[1] + ((e.clientY - rect.top) / rect.height) * state.vb[3];
  state.vb[2] = Math.max(180, Math.min(2100, state.vb[2] * k));
  state.vb[3] = Math.max(170, Math.min(2000, state.vb[3] * k));
  state.vb[0] = mx - ((e.clientX - rect.left) / rect.width) * state.vb[2];
  state.vb[1] = my - ((e.clientY - rect.top) / rect.height) * state.vb[3];
  updateViewBox();
}, { passive: false });

document.getElementById('zIn').addEventListener('click', () => { const cx = state.vb[0]+state.vb[2]/2, cy = state.vb[1]+state.vb[3]/2; state.vb[2]*=0.8; state.vb[3]*=0.8; state.vb[0]=cx-state.vb[2]/2; state.vb[1]=cy-state.vb[3]/2; updateViewBox(); });
document.getElementById('zOut').addEventListener('click', () => { const cx = state.vb[0]+state.vb[2]/2, cy = state.vb[1]+state.vb[3]/2; state.vb[2]*=1.25; state.vb[3]*=1.25; state.vb[0]=cx-state.vb[2]/2; state.vb[1]=cy-state.vb[3]/2; updateViewBox(); });
document.getElementById('zReset').addEventListener('click', () => { state.vb = [...VIEWS[state.view].vb]; updateViewBox(); });
window.addEventListener('resize', updateViewBox);

renderScaleInset();
buildMap();
</script>
</body>
</html>
"""


def main() -> None:
    data = build_layer1()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
