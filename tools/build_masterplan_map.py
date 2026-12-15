"""Build the interactive multi-layer 2D Whiterun Master Floorplan (v0.1: Layers 1-4).

Reads local Skyrim SE survey outputs in pipeline/survey/city/ (without distributing
any game assets) and state/masterplan.json to generate a crisp, illustrated,
GIS-accurate HTML/SVG masterplan at pipeline/urban/Whiterun-Masterplan.html.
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
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
SURVEY_DIR = ROOT / "pipeline" / "survey" / "city"
STATE_PLAN = ROOT / "state" / "masterplan.json"
OUT_HTML = ROOT / "pipeline" / "urban" / "Whiterun-Masterplan.html"

# Map window in survey coordinates (X east, Y north)
X0, X1 = -240, 1260  # 1500 su = 1800 m at 1.20 m/su
Y0, Y1 = -560, 860   # 1420 su = 1704 m at 1.20 m/su
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0


def sx_to_svg(x: float) -> float:
    return round(x - X0, 1)


def sy_to_svg(y: float) -> float:
    # Flip Y so North is UP in SVG
    return round(Y1 - y, 1)


def pts_to_svg(pts) -> str:
    return " ".join(f"{sx_to_svg(p[0])},{sy_to_svg(p[1])}" for p in pts)


def mask_to_svg_paths(mask: np.ndarray, origin_x: int, origin_y: int, eps: float = 1.6, min_area: float = 18.0) -> list[str]:
    """Extract clean simplified SVG path strings from a binary raster mask."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    paths: list[str] = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue
        approx = cv2.approxPolyDP(cnt, eps, True)
        if len(approx) < 3:
            continue
        coords = []
        for pt in approx[:, 0, :]:
            wx = origin_x + int(pt[0])
            wy = origin_y + int(pt[1])
            coords.append(f"{sx_to_svg(wx)},{sy_to_svg(wy)}")
        paths.append("M " + " L ".join(coords) + " Z")
    return paths


def render_hillshade_png(land_crop: np.ndarray, mode: str = "summer") -> str:
    """Create a clean illustrated cartographic parchment + subtle relief PNG (base64)."""
    # Fill NaNs smoothly
    arr = land_crop.copy()
    nan_mask = ~np.isfinite(arr)
    if nan_mask.any():
        arr[nan_mask] = np.nanmedian(arr)

    smooth = gaussian_filter(arr, sigma=4.5)
    # Downsample 2x for lightweight crisp embedding (750 x 710)
    small = smooth[::2, ::2]
    # Flip vertically so row 0 is North (Y1)
    small = np.flipud(small)

    # Hillshade from NW (315 deg, 42 deg altitude)
    dy, dx = np.gradient(small, 2.0, 2.0)
    slope = np.arctan(np.hypot(dx, dy) * 0.85)
    aspect = np.arctan2(-dy, dx)
    az = math.radians(315.0)
    alt = math.radians(44.0)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0.25, 1.0)

    # Normalize height for warm hypsometric tinting
    z_norm = np.clip((small - 0.0) / 170.0, 0.0, 1.0)

    # Palettes per season (illustrated cartographic style matching Images 4 & 5)
    palettes = {
        "summer": (np.array([175, 168, 128]), np.array([203, 193, 152]), np.array([154, 150, 138])),
        "autumn": (np.array([182, 158, 114]), np.array([204, 177, 130]), np.array([158, 146, 130])),
        "winter": (np.array([204, 211, 216]), np.array([228, 233, 237]), np.array([172, 182, 192])),
        "spring": (np.array([162, 174, 132]), np.array([196, 196, 158]), np.array([154, 154, 142])),
    }
    c_low, c_mid, c_high = palettes[mode]

    # Piecewise hypsometric blend
    t1 = np.clip(z_norm / 0.55, 0.0, 1.0)[..., None]
    t2 = np.clip((z_norm - 0.55) / 0.45, 0.0, 1.0)[..., None]
    base_rgb = c_low * (1 - t1) + c_mid * t1
    base_rgb = base_rgb * (1 - t2) + c_high * t2

    # Gentle cartographic hillshade modulation
    factor = (0.78 + 0.30 * shade)[..., None]
    rgb = np.clip(base_rgb * factor, 0, 255).astype(np.uint8)

    # Highlight steep cliffs (>32 deg) in rocky slate-grey like Image 4
    steep = np.degrees(np.arctan(np.hypot(dx, dy))) > 27.0
    rock_col = np.array([124, 128, 126], dtype=np.uint8) if mode != "winter" else np.array([138, 147, 156], dtype=np.uint8)
    rgb[steep] = (rgb[steep].astype(np.float32) * 0.45 + rock_col.astype(np.float32) * 0.55).astype(np.uint8)

    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def extract_contour_paths(land_crop: np.ndarray, step_su: float = 15.0) -> list[dict]:
    """Generate smooth topographic contour polylines in SVG coords."""
    arr = land_crop.copy()
    arr[~np.isfinite(arr)] = np.nanmedian(arr)
    smooth = gaussian_filter(arr, sigma=6.0)
    # Work at 2 su spacing for clean smooth contours
    sub = smooth[::2, ::2]
    levels = np.arange(0.0, 185.0, step_su)
    out = []
    for lv in levels:
        mask = (sub >= lv).astype(np.uint8) * 255
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        seg_paths = []
        for cnt in contours:
            if len(cnt) < 10:
                continue
            approx = cv2.approxPolyDP(cnt, 2.2, False)
            if len(approx) < 4:
                continue
            pts = []
            for p in approx[:, 0, :]:
                wx = X0 + int(p[0]) * 2
                wy = Y0 + int(p[1]) * 2
                pts.append(f"{sx_to_svg(wx)},{sy_to_svg(wy)}")
            seg_paths.append("M " + " L ".join(pts))
        if seg_paths:
            out.append({
                "z_su": float(lv),
                "z_m": round(float(lv) * 0.52, 1),
                "major": (int(round(lv)) % 30 == 0),
                "d": " ".join(seg_paths),
            })
    return out


def build_data() -> dict:
    with open(STATE_PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    with open(SURVEY_DIR / "terrain.json", encoding="utf-8") as f:
        tj = json.load(f)
    ox, oy = tj["origin"]  # [-429, -801]

    m = np.load(SURVEY_DIR / "map.npz")
    t = np.load(SURVEY_DIR / "terrain.npz")
    proj = np.load(SURVEY_DIR / "projections.npz")
    with open(SURVEY_DIR / "inventory.json", encoding="utf-8") as f:
        inv = json.load(f)

    # Crop terrain to [X0..X1, Y0..Y1]
    ix0, ix1 = X0 - ox, X1 - ox
    iy0, iy1 = Y0 - oy, Y1 - oy
    land_crop = m["land"][iy0:iy1, ix0:ix1]
    water_crop = np.isfinite(m["water"][iy0:iy1, ix0:ix1]).astype(np.uint8) * 255

    # Extract 4 seasonal hillshade base PNGs
    hillshades = {s: render_hillshade_png(land_crop, s) for s in ("summer", "autumn", "winter", "spring")}
    contours = extract_contour_paths(land_crop, step_su=15.0)

    # Extract real White River & survey water polygons
    water_clean = cv2.morphologyEx(water_crop, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    water_paths = mask_to_svg_paths(water_clean, X0, Y0, eps=2.4, min_area=120.0)

    # Rasterize WhiterunWorld walls, rocks, and buildings from projections.npz
    def raster_group(items, dilate=0):
        mask = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
        for it in items:
            if it["id"] not in proj.files:
                continue
            arr = proj[it["id"]]
            off_x, off_y = it["offset"]
            sx = off_x + ox
            sy = off_y + oy
            vy, vx = np.where(np.isfinite(arr))
            gx = sx + vx - X0
            gy = sy + vy - Y0
            ok = (gx >= 0) & (gx < SPAN_X) & (gy >= 0) & (gy < SPAN_Y)
            mask[gy[ok], gx[ok]] = 255
        if dilate > 0:
            mask = cv2.dilate(mask, np.ones((dilate, dilate), np.uint8))
        return mask

    # Walls (WhiterunWorld + narrow outer approach wall curtains in Tamriel, excluding huge paved gate courts)
    approach_paving_names = {"WRWallGateDrawBridge01", "WRWallGateTarTrap01", "WRWallMainGate01EXT"}
    wall_items = [
        x for x in inv
        if not x.get("disabled")
        and x.get("group") == "wall"
        and x["name"] not in approach_paving_names
        and (
            x.get("world") == "WhiterunWorld"
            or (x.get("world") == "Tamriel" and -60 <= x["pivot"][0] <= 240 and 40 <= x["pivot"][1] <= 360)
        )
    ]
    wall_mask = raster_group(wall_items, dilate=2)
    wall_mask = cv2.morphologyEx(wall_mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    wall_paths = mask_to_svg_paths(wall_mask, X0, Y0, eps=1.8, min_area=35.0)

    # Rocks & cliff crags around city & approach (for Image 4 illustrated rock-outcrop look!)
    rock_items = [
        x for x in inv
        if not x.get("disabled")
        and x.get("group") == "rock"
        and -120 <= x["pivot"][0] <= 900
        and -180 <= x["pivot"][1] <= 840
    ]
    rock_mask = raster_group(rock_items, dilate=0)
    rock_paths = mask_to_svg_paths(rock_mask, X0, Y0, eps=2.8, min_area=120.0)

    # Canonical buildings (WhiterunWorld buildings + outer Stables, Honningbrew, Windmills, Pelagia, Battle-Born)
    bld_items = [
        x for x in inv
        if not x.get("disabled")
        and x.get("group") == "building"
        and (
            (x.get("world") == "WhiterunWorld" and "scaf" not in x["name"].lower() and "stable" not in x["name"].lower())
            or (
                x.get("world") == "Tamriel"
                and any(k in x["name"].lower() for k in ("stable", "meadery", "windmill", "shack02"))
                and X0 + 40 <= x["pivot"][0] <= X1 - 40
                and Y0 + 40 <= x["pivot"][1] <= Y1 - 40
            )
        )
    ]
    # Keep castles separate for distinct roof styling
    castle_items = [x for x in bld_items if "castle" in x["name"].lower()]
    civic_items = [x for x in bld_items if any(k in x["name"].lower() for k in ("temple", "jorvaskr", "skyforge", "hallofthedead", "bannered"))]
    other_bld_items = [x for x in bld_items if x not in castle_items and x not in civic_items]

    castle_paths = mask_to_svg_paths(raster_group(castle_items, dilate=0), X0, Y0, eps=1.6, min_area=40.0)
    civic_paths = mask_to_svg_paths(raster_group(civic_items, dilate=0), X0, Y0, eps=1.6, min_area=40.0)
    house_paths = mask_to_svg_paths(raster_group(other_bld_items, dilate=0), X0, Y0, eps=1.6, min_area=30.0)

    # Towers/bastions
    tower_items = [
        x for x in inv
        if not x.get("disabled")
        and ("tower" in x["name"].lower() or "guardhouse" in x["name"].lower())
        and 120 <= x["pivot"][0] <= 840
        and -100 <= x["pivot"][1] <= 760
    ]
    tower_paths = mask_to_svg_paths(raster_group(tower_items, dilate=0), X0, Y0, eps=1.6, min_area=25.0)

    # Passages / stairs / bridges + outer paved approach courts
    pass_items = [
        x for x in inv
        if not x.get("disabled")
        and (
            (
                x.get("group") == "passage"
                and any(k in x["name"].lower() for k in ("stair", "bridge"))
                and -60 <= x["pivot"][0] <= 700
                and 80 <= x["pivot"][1] <= 660
            )
            or (x["name"] in approach_paving_names and x.get("world") == "Tamriel")
        )
    ]
    stair_paths = mask_to_svg_paths(raster_group(pass_items, dilate=0), X0, Y0, eps=1.6, min_area=30.0)

    # Compute clean defensive ring polygons in survey coordinates (derived directly from wall/terrain geometry)
    ring_polys = {
        "R1": {
            "name": "Ring 1 · Cloud District (5.5 ha · ~300 res)",
            "color": "#c9a24b",
            "pts": [[535, 555], [565, 645], [635, 735], [735, 780], [818, 725], [815, 620], [745, 535], [655, 505], [570, 515]],
        },
        "R2": {
            "name": "Ring 2 · Wind District (16.5 ha · ~2,200 res)",
            "color": "#4f8d7b",
            "pts": [[192, 245], [190, 395], [220, 480], [340, 505], [465, 515], [555, 515], [655, 505], [745, 535], [800, 455], [790, 315], [755, 245], [610, 214], [484, 222], [360, 232], [275, 250]],
        },
        "R3": {
            "name": "Ring 3 · Plains District (23.1 ha · ~4,300 res)",
            "color": "#c46d43",
            "pts": [[185, 141], [192, 245], [275, 250], [360, 232], [484, 222], [610, 214], [618, 125], [595, 50], [525, -42], [465, -65], [355, -35], [240, 12], [185, 85]],
        },
        "R4": {
            "name": "Ring 4 · Extramural Lower Town, Stables & River Strip (32.5 ha · ~3,200 res)",
            "color": "#4b7b9b",
            "pts": [
                [-165, -105], [-105, 80], [-45, 235], [65, 360], [140, 345], [150, 185], [140, 65],
                [215, -45], [345, -95], [465, -120], [585, -70], [685, 25], [785, 145], [965, 110],
                [1120, -65], [1110, -295], [1065, -405], [860, -495], [670, -455], [420, -420],
                [235, -435], [45, -385], [-115, -245],
            ],
        },
    }

    # 40 m (33 su) cleared defensive glacis band wrapping the outer stone walls
    glacis_outer = [
        [142, 145], [152, 265], [150, 415], [195, 515], [330, 545], [470, 550], [525, 655],
        [620, 775], [745, 820], [855, 745], [852, 605], [835, 455], [825, 305], [790, 218],
        [655, 185], [658, 105], [630, 25], [552, -78], [468, -108], [340, -76], [212, -24], [145, 62],
    ]
    glacis_inner = [
        [185, 141], [192, 245], [190, 395], [220, 480], [340, 505], [465, 515], [535, 555],
        [565, 645], [635, 735], [735, 780], [818, 725], [815, 620], [745, 535], [800, 455],
        [790, 315], [755, 245], [610, 214], [618, 125], [595, 50], [525, -42], [465, -65],
        [355, -35], [240, 12], [185, 85],
    ]

    # Outer earthen bank, dry ditch & timber palisade line (Ring 4 defense)
    palisade_pts = [
        [-155, -100], [-110, 65], [-55, 215], [20, 345], [105, 365],
        # breaks at cliffs on north; resumes on south-west to east river
        [-155, -100], [-115, -235], [45, -380], [265, -410], [455, -395],
        [665, -435], [845, -475], [965, -415], [1035, -335], [1020, -180], [955, -45], [840, 95],
    ]
    palisade_west = [[-155, -100], [-110, 65], [-55, 215], [20, 345], [105, 365]]
    palisade_south_east = [
        [-155, -100], [-115, -235], [45, -380], [265, -410], [455, -395],
        [665, -435], [845, -475], [965, -415], [1035, -335], [1020, -180], [955, -45], [840, 95],
    ]

    # Solar / Thermal zones (Layer 1)
    north_shadow_poly = [[210, 455], [335, 515], [475, 520], [550, 635], [635, 755], [755, 795], [810, 745], [705, 675], [610, 585], [510, 480], [365, 450], [250, 415]]
    south_solar_poly = [[205, 115], [315, 155], [480, 175], [585, 155], [565, 35], [465, -40], [320, 5], [225, 55]]
    odor_cone_poly = [[860, -120], [1220, -45], [1235, -310], [925, -355]]

    # Sanitation & Night-Soil culverts + SE composting beds (Layer 2)
    sanitation_culverts = [
        [[325, 95], [335, 25], [345, -45], [395, -165], [585, -260]],
        [[480, 125], [492, 35], [505, -55], [565, -175], [685, -255]],
        [[560, 130], [575, 40], [600, -45], [670, -165], [785, -230]],
    ]
    compost_beds_poly = [[575, -235], [790, -195], [820, -295], [600, -325]]

    # Seasonal overlay geometries
    fairground_poly = [[-95, -25], [55, -55], [45, -195], [-105, -165]]
    khajiit_camp_poly = [[5, -80], [95, -85], [105, -170], [15, -160]]
    snowdrift_polys = [
        [[545, 50], [605, 45], [575, -55], [495, -75]],
        [[615, 200], [655, 195], [645, 110], [600, 115]],
        [[195, 125], [225, 120], [215, 45], [185, 55]],
    ]
    winter_lantern_spine = [[185, 141], [260, 138], [327, 131], [477, 144], [545, 140], [477, 144], [484, 220], [484, 327], [485, 455], [593, 558], [637, 606]]
    log_drive_river_line = [[1050, -550], [1075, -460], [1085, -345], [1110, -210], [1190, -60], [1235, 95]]

    # Elevation profile stations (Stables -> Gate -> Market -> Gildergreen -> Dragonsreach)
    profile_pts = [
        {"label": "Stables", "dist_m": 0, "z_m": 8.0},
        {"label": "Wood Bridge", "dist_m": 310, "z_m": 15.0},
        {"label": "Drawbridge", "dist_m": 620, "z_m": 25.5},
        {"label": "Main Gate", "dist_m": 825, "z_m": 33.0},
        {"label": "Warmaiden's", "dist_m": 925, "z_m": 34.5},
        {"label": "Breezehome", "dist_m": 1005, "z_m": 36.5},
        {"label": "Market (#5)", "dist_m": 1190, "z_m": 40.5},
        {"label": "Gildergreen", "dist_m": 1410, "z_m": 51.5},
        {"label": "Upper Pools", "dist_m": 1615, "z_m": 82.0},
        {"label": "Dragonsreach", "dist_m": 1755, "z_m": 88.0},
    ]

    return {
        "plan": plan,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y},
        "hillshades": hillshades,
        "contours": contours,
        "survey_paths": {
            "water": water_paths,
            "walls": wall_paths,
            "rocks": rock_paths,
            "castle": castle_paths,
            "civic": civic_paths,
            "houses": house_paths,
            "towers": tower_paths,
            "stairs": stair_paths,
        },
        "geometry": {
            "rings": {k: {"name": v["name"], "color": v["color"], "pts": pts_to_svg(v["pts"])} for k, v in ring_polys.items()},
            "glacis_path": f"M {pts_to_svg(glacis_outer).replace(' ', ' L ')} Z M {pts_to_svg(list(reversed(glacis_inner))).replace(' ', ' L ')} Z",
            "palisade_west": pts_to_svg(palisade_west),
            "palisade_se": pts_to_svg(palisade_south_east),
            "north_shadow": pts_to_svg(north_shadow_poly),
            "south_solar": pts_to_svg(south_solar_poly),
            "odor_cone": pts_to_svg(odor_cone_poly),
            "sanitation_culverts": [pts_to_svg(c) for c in sanitation_culverts],
            "compost_beds": pts_to_svg(compost_beds_poly),
            "fairground": pts_to_svg(fairground_poly),
            "khajiit_camp": pts_to_svg(khajiit_camp_poly),
            "snowdrifts": [pts_to_svg(p) for p in snowdrift_polys],
            "winter_lantern_spine": pts_to_svg(winter_lantern_spine),
            "log_drive_river": pts_to_svg(log_drive_river_line),
            "profile": profile_pts,
        },
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Whiterun 10,000 Master Floorplan (v0.1)</title>
<style>
  :root {
    --bg: #15191c;
    --panel: #1b2126;
    --panel-2: #222a30;
    --border: #303a42;
    --ink: #eef0ec;
    --muted: #9fa9b0;
    --accent: #d9a441;
    --teal: #3fb8af;
    --rust: #d86e48;
    --blue: #5fa8e6;
    --green: #69b578;
    --paper: #f4efe3;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, -apple-system, sans-serif; font-size: 13px; }
  .app { display: grid; grid-template-columns: 292px 1fr 310px; grid-template-rows: 52px 1fr 78px; height: 100vh; width: 100vw; }
  .topbar {
    grid-column: 1 / 4; background: #101618; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px; gap: 14px;
  }
  .brand { display: flex; align-items: baseline; gap: 10px; }
  .brand .kicker { font-size: 10px; letter-spacing: 0.16em; text-transform: uppercase; color: var(--accent); font-weight: 700; }
  .brand h1 { font-size: 16px; font-weight: 700; letter-spacing: 0.02em; color: #f6f1e4; }
  .brand .sub { font-size: 11px; color: var(--muted); }
  .view-bar, .season-bar { display: flex; align-items: center; gap: 5px; }
  .pill {
    background: var(--panel-2); color: var(--ink); border: 1px solid var(--border);
    padding: 5px 10px; border-radius: 5px; font-size: 11px; font-weight: 600; cursor: pointer;
    transition: all 0.14s ease;
  }
  .pill:hover { border-color: var(--accent); color: #fff; }
  .pill.active { background: var(--accent); color: #14181a; border-color: var(--accent); }
  .pill.season.active { background: #2c6e6a; color: #f5faf9; border-color: #4dc0b7; }
  .left, .right {
    background: var(--panel); overflow-y: auto; padding: 12px 13px;
  }
  .left { border-right: 1px solid var(--border); }
  .right { border-left: 1px solid var(--border); }
  .sec-title {
    font-size: 10px; text-transform: uppercase; letter-spacing: 0.14em; color: var(--accent);
    font-weight: 700; margin: 12px 0 7px; padding-bottom: 4px; border-bottom: 1px solid var(--border);
  }
  .sec-title:first-child { margin-top: 2px; }
  .layer-row {
    display: flex; align-items: flex-start; gap: 8px; padding: 7px 8px; margin-bottom: 5px;
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 6px; cursor: pointer;
    transition: border-color 0.12s;
  }
  .layer-row:hover { border-color: #556470; }
  .layer-row.on { border-color: #5d7a82; background: #232f35; }
  .layer-row input { margin-top: 2px; accent-color: var(--accent); cursor: pointer; }
  .layer-row .l-name { font-weight: 650; font-size: 12px; color: #f4f1e8; }
  .layer-row .l-desc { font-size: 10.5px; color: var(--muted); line-height: 1.35; margin-top: 2px; }
  .swatch { width: 10px; height: 10px; border-radius: 2px; display: inline-block; margin-right: 5px; vertical-align: middle; }
  .legend-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 5px 8px; font-size: 10.5px; color: #cfd6da; margin-top: 4px; }
  .legend-item { display: flex; align-items: center; gap: 6px; }
  .leg-line { width: 16px; height: 3px; border-radius: 2px; display: inline-block; flex-shrink: 0; }
  .leg-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 6px; }
  .stat-box { background: var(--panel-2); border: 1px solid var(--border); border-radius: 5px; padding: 7px 8px; }
  .stat-val { font-size: 15px; font-weight: 700; color: #f6eedb; }
  .stat-lbl { font-size: 10px; color: var(--muted); margin-top: 1px; }

  .stage {
    position: relative; background: #242829; overflow: hidden; cursor: grab; user-select: none;
  }
  .stage:active { cursor: grabbing; }
  #mapSvg { width: 100%; height: 100%; display: block; }
  .hud-tl {
    position: absolute; top: 12px; left: 12px; pointer-events: none;
    background: rgba(16, 22, 24, 0.86); border: 1px solid rgba(217,164,65,0.45);
    padding: 7px 11px; border-radius: 6px; backdrop-filter: blur(4px);
  }
  .hud-tl .title { font-size: 12px; font-weight: 700; color: #f5ebd4; }
  .hud-tl .meta { font-size: 10.5px; color: #b9c5cb; margin-top: 2px; }
  .hud-bl {
    position: absolute; bottom: 12px; left: 12px; display: flex; align-items: center; gap: 10px;
    background: rgba(16, 22, 24, 0.88); border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
  }
  .scale-bar { display: flex; flex-direction: column; gap: 2px; }
  .scale-track { height: 6px; border: 1px solid #d9d3c3; border-top: none; display: flex; }
  .scale-seg { height: 100%; }
  .scale-labels { display: flex; justify-content: space-between; font-size: 9.5px; color: #d8d4c8; }
  .hud-br {
    position: absolute; bottom: 12px; right: 12px; display: flex; gap: 4px;
  }
  .zoom-btn {
    width: 30px; height: 30px; border-radius: 5px; border: 1px solid var(--border);
    background: rgba(16,22,24,0.9); color: #fff; font-size: 15px; font-weight: 700; cursor: pointer;
  }
  .zoom-btn:hover { border-color: var(--accent); color: var(--accent); }
  .compass {
    position: absolute; top: 12px; right: 12px; width: 48px; height: 48px; pointer-events: none;
    background: rgba(16,22,24,0.84); border: 1px solid var(--border); border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }

  .inspector-card {
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 7px; padding: 10px 11px; margin-bottom: 8px;
  }
  .insp-badge {
    display: inline-block; font-size: 10px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;
    background: rgba(217,164,65,0.18); color: var(--accent); border: 1px solid rgba(217,164,65,0.45);
    padding: 2px 6px; border-radius: 4px; margin-bottom: 5px;
  }
  .insp-title { font-size: 14px; font-weight: 700; color: #f9f4e7; margin-bottom: 4px; }
  .insp-sub { font-size: 11px; color: var(--muted); margin-bottom: 7px; }
  .insp-row { margin-top: 7px; padding-top: 7px; border-top: 1px solid var(--border); }
  .insp-k { font-size: 10px; text-transform: uppercase; letter-spacing: 0.1em; color: var(--teal); font-weight: 700; margin-bottom: 2px; }
  .insp-v { font-size: 11.5px; color: #dde3e6; line-height: 1.45; }
  .lm-list { display: grid; grid-template-columns: 1fr; gap: 3px; max-height: 280px; overflow-y: auto; padding-right: 3px; }
  .lm-chip {
    display: flex; align-items: center; gap: 7px; padding: 4px 6px; border-radius: 4px;
    background: #1d2429; border: 1px solid transparent; cursor: pointer; font-size: 11px; color: #d6dde1;
  }
  .lm-chip:hover { border-color: var(--accent); background: #263037; }
  .lm-chip.active { border-color: var(--accent); background: #2d3630; color: #fff; }
  .lm-num {
    width: 20px; height: 20px; border-radius: 50%; background: #2b4a5e; color: #f6f3ea;
    border: 1px solid #88b9d8; font-size: 10px; font-weight: 700; display: inline-flex;
    align-items: center; justify-content: center; flex-shrink: 0;
  }

  .bottombar {
    grid-column: 1 / 4; background: #101618; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 292px 1fr 310px; align-items: center;
  }
  .bottom-left { padding: 8px 14px; border-right: 1px solid var(--border); height: 100%; display: flex; flex-direction: column; justify-content: center; }
  .bottom-left .bl-t { font-size: 10px; text-transform: uppercase; letter-spacing: 0.12em; color: var(--accent); font-weight: 700; }
  .bottom-left .bl-s { font-size: 11px; color: #c7d1d6; margin-top: 2px; line-height: 1.3; }
  .profile-wrap { padding: 4px 16px; height: 100%; display: flex; flex-direction: column; justify-content: center; }
  .bottom-right { padding: 8px 13px; border-left: 1px solid var(--border); height: 100%; display: flex; flex-direction: column; justify-content: center; }
  .clock-line { font-size: 10.5px; color: #c7d1d6; line-height: 1.35; }
  .clock-line b { color: var(--accent); }

  /* SVG semantic styles */
  .contour-minor { fill: none; stroke: rgba(74, 64, 48, 0.24); stroke-width: 0.9; }
  .contour-major { fill: none; stroke: rgba(58, 49, 36, 0.48); stroke-width: 1.6; }
  .survey-rock { fill: #7f8482; fill-opacity: 0.62; stroke: #4b504e; stroke-width: 1.1; }
  .survey-wall { fill: #333a3e; stroke: #171b1e; stroke-width: 1.8; stroke-linejoin: round; }
  .survey-tower { fill: #262c30; stroke: #111517; stroke-width: 1.5; }
  .survey-stair { fill: #aba494; stroke: #5a5448; stroke-width: 1.0; }
  .survey-house { fill: #b8986c; stroke: #3f3122; stroke-width: 1.4; }
  .survey-civic { fill: #9c794e; stroke: #2c2116; stroke-width: 1.8; }
  .survey-castle { fill: #7b664b; stroke: #1f1912; stroke-width: 2.2; }
  .survey-water { fill: #69a9bd; fill-opacity: 0.72; stroke: #3b7185; stroke-width: 1.2; }

  .lm-pin { cursor: pointer; }
  .lm-pin circle { fill: #243b4a; stroke: #f7f1e1; stroke-width: 2.1; transition: transform 0.12s; }
  .lm-pin:hover circle { fill: #d9a441; stroke: #14191b; }
  .lm-pin.selected circle { fill: #d9a441; stroke: #14191b; stroke-width: 2.8; }
  .lm-pin text { fill: #fffaf0; font-size: 11px; font-weight: 800; text-anchor: middle; dominant-baseline: central; pointer-events: none; }
  .lm-pin.selected text, .lm-pin:hover text { fill: #121618; }

  .map-label { font-family: "Segoe UI", system-ui, sans-serif; font-weight: 700; paint-order: stroke; stroke: rgba(20,24,26,0.88); stroke-width: 3.6px; stroke-linejoin: round; fill: #f9f3e3; pointer-events: none; }
  .map-label-sub { font-family: "Segoe UI", system-ui, sans-serif; font-weight: 600; paint-order: stroke; stroke: rgba(20,24,26,0.85); stroke-width: 3px; fill: #d4e8ec; pointer-events: none; }
  .clickable-node { cursor: pointer; }
</style>
</head>
<body>
<div class="app">
  <!-- TOP BAR -->
  <header class="topbar">
    <div class="brand">
      <span class="kicker">Tamriel Expanded · Masterplan v0.1</span>
      <h1>Whiterun · 10,000 Residents</h1>
      <span class="sub">45.1 ha Walled Core + 32.5 ha Lower Town · Layers 1–4 Locked</span>
    </div>
    <div class="view-bar" id="viewBar">
      <button class="pill active" data-view="core">Walled Core</button>
      <button class="pill" data-view="valley">Whole Valley</button>
      <button class="pill" data-view="gate">Gate &amp; Drawbridge</button>
      <button class="pill" data-view="south">South Cart Gate &amp; River</button>
      <button class="pill" data-view="hoists">Dragonsreach &amp; Hoists</button>
    </div>
    <div class="season-bar" id="seasonBar">
      <button class="pill season active" data-season="summer">Summer · Midyear</button>
      <button class="pill season" data-season="autumn">Autumn · Harvest</button>
      <button class="pill season" data-season="winter">Winter · New Life</button>
      <button class="pill season" data-season="spring">Spring · First Seed</button>
    </div>
  </header>

  <!-- LEFT LAYER STACK -->
  <aside class="left">
    <div class="sec-title">Masterplan Layer Stack</div>
    <label class="layer-row on" data-layer="base">
      <input type="checkbox" checked data-toggle="base" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#b8986c"></span>Base Survey &amp; Architecture</div>
        <div class="l-desc">Real Skyrim SE terrain relief, rock crags, stone walls, canonical structures &amp; White River.</div>
      </div>
    </label>
    <label class="layer-row on" data-layer="landmarks">
      <input type="checkbox" checked data-toggle="landmarks" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#243b4a;border:1px solid #f7f1e1"></span>All 26 Canonical Landmarks</div>
        <div class="l-desc">Numbered 1–26 (Image 5 index) + outer lore anchors. Click any badge to inspect.</div>
      </div>
    </label>
    <label class="layer-row on" data-layer="l1">
      <input type="checkbox" checked data-toggle="l1" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#d9a441"></span>L1 · Environment &amp; Microclimate</div>
        <div class="l-desc">5.2 m contours, WNW→ESE wind, warm south solar terraces, north cold/icehouse belt &amp; 3 windmills.</div>
      </div>
    </label>
    <label class="layer-row on" data-layer="l2">
      <input type="checkbox" checked data-toggle="l2" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#2cc7d6"></span>L2 · Artesian Water &amp; Sanitation</div>
        <div class="l-desc">32 L/s fault spring, sealed potable standpipes, Gildergreen warm basin, twin cascades &amp; SE night-soil beds.</div>
      </div>
    </label>
    <label class="layer-row on" data-layer="l3">
      <input type="checkbox" checked data-toggle="l3" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#c46d43"></span>L3 · Defensive Rings, Gates &amp; Glacis</div>
        <div class="l-desc">4 concentric rings, 40 m cleared glacis, outer palisade &amp; Toll Bars, South Freight Gate (#G2).</div>
      </div>
    </label>
    <label class="layer-row on" data-layer="l4">
      <input type="checkbox" checked data-toggle="l4" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#e58b38"></span>L4 · Conveyance, Log Boom &amp; Hoists</div>
        <div class="l-desc">5-tier road/grade network, White River log-driving boom, mule switchbacks &amp; 2 treadwheel cranes.</div>
      </div>
    </label>
    <label class="layer-row on" data-layer="seasonOverlay">
      <input type="checkbox" checked data-toggle="seasonOverlay" />
      <div>
        <div class="l-name"><span class="swatch" style="background:#9d7ce6"></span>Seasonal &amp; Holiday Pulse</div>
        <div class="l-desc">Dynamic Midyear Fair, Harvest staging, Winter drifts + New Life lanterns, First Seed compost run.</div>
      </div>
    </label>

    <div class="sec-title">Key Map Symbols</div>
    <div class="legend-grid">
      <div class="legend-item"><span class="leg-line" style="background:#2cc7d6;height:4px"></span>Surface Cascade</div>
      <div class="legend-item"><span class="leg-line" style="background:#7ceeff;border-top:2px dashed #0a3c47;height:0"></span>Potable Pipe</div>
      <div class="legend-item"><span class="leg-line" style="background:#c97334;border-top:2px dashed #4a230a;height:0"></span>Waste Culvert</div>
      <div class="legend-item"><span class="leg-dot" style="background:#00e5ff;border:1.5px solid #0d2b35"></span>Standpipe (120m)</div>
      <div class="legend-item"><span class="leg-line" style="background:#f1b853;height:4px"></span>Heavy Wagon Rd</div>
      <div class="legend-item"><span class="leg-line" style="background:#e06a3c;height:3px"></span>Freight / Cart Rd</div>
      <div class="legend-item"><span class="leg-line" style="background:#d98ee0;height:3px"></span>Mule Switchback</div>
      <div class="legend-item"><span class="leg-line" style="background:#f5f0e2;border-top:2px dotted #222;height:0"></span>Ceremonial Stair</div>
      <div class="legend-item"><span class="leg-dot" style="background:#ff4f38;border:1.5px solid #fff"></span>Treadwheel Hoist</div>
      <div class="legend-item"><span class="leg-dot" style="background:#e6a825;border:1.5px solid #111"></span>Gate / Toll Bar</div>
    </div>

    <div class="sec-title">Master Scale &amp; Target Math</div>
    <div class="stat-grid">
      <div class="stat-box"><div class="stat-val">45.1 ha</div><div class="stat-lbl">Walled core (Tallinn: 42)</div></div>
      <div class="stat-box"><div class="stat-val">32.5 ha</div><div class="stat-lbl">Extramural Lower Town</div></div>
      <div class="stat-box"><div class="stat-val">6,800 / 3,200</div><div class="stat-lbl">Inside / Outside Split</div></div>
      <div class="stat-box"><div class="stat-val">32 L/sec</div><div class="stat-lbl">Artesian Fault Spring</div></div>
      <div class="stat-box"><div class="stat-val">1.20 m/su</div><div class="stat-lbl">Horiz · 0.52 m/su Vert</div></div>
      <div class="stat-box"><div class="stat-val">26 / 26</div><div class="stat-lbl">Landmarks Preserved</div></div>
    </div>

    <div class="sec-title">Next Layers (Queued)</div>
    <div style="font-size:10.5px;color:var(--muted);line-height:1.45">
      · <b>Layer 5:</b> Urban Metabolism &amp; Logistics (tonnage, bakeries, granaries, shambles)<br/>
      · <b>Layer 6:</b> Burgage Plots, Wards &amp; Verified 10,000 Housing Math<br/>
      · <b>Layer 7:</b> Civic, Social &amp; Daily Amenities<br/>
      · <b>Layer 8:</b> Regional Hinterland Catchments
    </div>
  </aside>

  <!-- CENTER MAP STAGE -->
  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="title" id="hudTitle">Walled Core · All 26 Landmarks + Layers 1–4</div>
      <div class="meta" id="hudMeta">Drag to pan · Scroll to zoom · Click any numbered landmark, gate, or hoist</div>
    </div>
    <div class="compass">
      <svg width="40" height="40" viewBox="0 0 40 40">
        <polygon points="20,4 24,20 20,17 16,20" fill="#d9a441"/>
        <polygon points="20,36 24,20 20,23 16,20" fill="#6b7882"/>
        <text x="20" y="13" fill="#fff" font-size="7" font-weight="800" text-anchor="middle" dy="-5">N</text>
      </svg>
    </div>
    <div class="hud-bl">
      <div class="scale-bar">
        <div class="scale-track" id="scaleTrack" style="width:120px">
          <div class="scale-seg" style="width:50%;background:#ece5d3"></div>
          <div class="scale-seg" style="width:50%;background:#323c42"></div>
        </div>
        <div class="scale-labels"><span id="scale0">0</span><span id="scaleMid">100 m</span><span id="scaleEnd">200 m</span></div>
      </div>
      <div style="font-size:10px;color:#b2bfc6;border-left:1px solid #35414a;padding-left:9px" id="cursorCoords">E 0 m · N 0 m</div>
    </div>
    <div class="hud-br">
      <button class="zoom-btn" id="btnZoomIn" title="Zoom in">+</button>
      <button class="zoom-btn" id="btnZoomOut" title="Zoom out">−</button>
      <button class="zoom-btn" id="btnReset" title="Reset view">⟲</button>
    </div>
  </main>

  <!-- RIGHT INSPECTOR -->
  <aside class="right">
    <div class="sec-title">Engineering Inspector</div>
    <div class="inspector-card" id="inspector">
      <div class="insp-badge">Masterplan v0.1</div>
      <div class="insp-title">Click Any Landmark, Gate, or Hoist</div>
      <div class="insp-sub">Lore is the brick, science and engineering is the mortar.</div>
      <div class="insp-row">
        <div class="insp-k">Locked Architectural Decisions</div>
        <div class="insp-v">
          • <b>Artesian fault spring</b> (32 L/s, lightly geothermal) under Dragonsreach feeds 4 segregated circuits and keeps the Gildergreen frost-free.<br/>
          • <b>South Freight / River Gate (#G2)</b> activated at the south bastion right below Ysolda's (#9).<br/>
          • <b>Treadwheel Hoists</b> on hidden N/E flanks of Dragonsreach (32 m lift) &amp; Skyforge (16 m lift).<br/>
          • <b>White River Log Drive</b> floats Riverwood pine into a SE timber boom.
        </div>
      </div>
    </div>

    <div class="sec-title">Active Season &amp; Holiday Pulse</div>
    <div class="inspector-card" id="seasonCard"></div>

    <div class="sec-title">All 26 Landmarks (Image 5 Index)</div>
    <div class="lm-list" id="lmList"></div>
  </aside>

  <!-- BOTTOM ELEVATION PROFILE & TRAFFIC CLOCK -->
  <footer class="bottombar">
    <div class="bottom-left">
      <div class="bl-t">Stables → Dragonsreach Climb</div>
      <div class="bl-s">1,755 m total route · +80 m rise (+55 m inside walls)<br/>Approach avg 3.3% / peak 7.5% (wagon-navigable)</div>
    </div>
    <div class="profile-wrap">
      <svg id="profileSvg" width="100%" height="66" viewBox="0 0 760 66" preserveAspectRatio="none"></svg>
    </div>
    <div class="bottom-right">
      <div class="clock-line"><b>04:00–06:30</b> Night-soil egress (South Gate) · Ovens lit</div>
      <div class="clock-line"><b>06:30–10:00</b> Inbound freight priority (West &amp; South Gates)</div>
      <div class="clock-line"><b>10:00–16:00</b> Cart-free Market Square · <b>Dusk:</b> Curfew &amp; Bars shut</div>
    </div>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const PLAN = DATA.plan;
const B = DATA.bounds;
const G = DATA.geometry;
const S = DATA.survey_paths;

const sx = x => +(x - B.x0).toFixed(1);
const sy = y => +(B.y1 - y).toFixed(1);
const ptsStr = arr => arr.map(p => `${sx(p[0])},${sy(p[1])}`).join(' ');

const VIEWS = {
  core:   { vb: [350, 50, 790, 910],   title: "Walled Core (45.1 ha) · All 26 Landmarks + Layers 1–4" },
  valley: { vb: [0, 0, 1500, 1420],    title: "Whole Whiterun Valley · 4 Rings, White River & Hinterland Edge" },
  gate:   { vb: [85, 450, 520, 490],   title: "Western Approach · Stables Caravanserai, Drawbridge & Smiths' Row" },
  south:  { vb: [500, 720, 920, 620],  title: "South Freight Gate (#G2), Compost Beds & White River Log Boom" },
  hoists: { vb: [615, 45, 520, 560],   title: "Cloud & East Wind · Dragonsreach & Skyforge Treadwheel Hoists" },
};

const state = {
  view: 'core',
  season: 'summer',
  layers: { base: true, landmarks: true, l1: true, l2: true, l3: true, l4: true, seasonOverlay: true },
  vb: [...VIEWS.core.vb],
  selectedId: null,
};

// Parse URL params for clean scripted plate captures
const params = new URLSearchParams(location.search);
if (params.get('view') && VIEWS[params.get('view')]) {
  state.view = params.get('view');
  state.vb = [...VIEWS[state.view].vb];
}
if (params.get('season') && PLAN.layer_1_environment.seasons_and_holidays[params.get('season')]) {
  state.season = params.get('season');
}
if (params.get('layers')) {
  const wanted = new Set(params.get('layers').split(','));
  for (const k of Object.keys(state.layers)) state.layers[k] = wanted.has(k);
}
if (params.get('hud') === 'minimal') {
  document.querySelector('.hud-tl .meta').style.display = 'none';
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

  // Diagonal hatch for 40m defensive glacis
  const patGlacis = el('pattern', { id: 'patGlacis', width: 10, height: 10, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' }, defs);
  el('line', { x1: 0, y1: 0, x2: 0, y2: 10, stroke: '#e85a4f', 'stroke-width': 2.2, 'stroke-opacity': 0.55 }, patGlacis);

  // Cold north shadow hatch
  const patCold = el('pattern', { id: 'patCold', width: 9, height: 9, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(-35)' }, defs);
  el('line', { x1: 0, y1: 0, x2: 0, y2: 9, stroke: '#62a8e5', 'stroke-width': 2.0, 'stroke-opacity': 0.55 }, patCold);

  // Arrowheads
  const mkArrow = (id, color) => {
    const m = el('marker', { id, viewBox: '0 0 10 10', refX: 7, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto-start-reverse' }, defs);
    el('path', { d: 'M 1 1.5 L 9 5 L 1 8.5 z', fill: color }, m);
  };
  mkArrow('arrWind', '#e5c158');
  mkArrow('arrWater', '#0c4f63');
  mkArrow('arrLog', '#5e3c1e');

  // --- LAYER: BASE SURVEY ---
  const gBase = el('g', { id: 'layer-base' }, svg);
  el('image', {
    id: 'hillshadeImg', x: 0, y: 0, width: B.w, height: B.h,
    href: DATA.hillshades[state.season], preserveAspectRatio: 'none'
  }, gBase);

  // Continuous White River ribbon along the real SE/East valley floor + surveyed water
  const gBaseWater = el('g', {}, gBase);
  el('polyline', {
    points: ptsStr([[1038, -560], [1072, -455], [1085, -345], [1112, -210], [1175, -80], [1232, 85], [1258, 250]]),
    fill: 'none', stroke: '#5fa4ba', 'stroke-width': 44, 'stroke-opacity': 0.52, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'
  }, gBaseWater);
  el('polyline', {
    points: ptsStr([[1038, -560], [1072, -455], [1085, -345], [1112, -210], [1175, -80], [1232, 85], [1258, 250]]),
    fill: 'none', stroke: '#3b7185', 'stroke-width': 2.0, 'stroke-dasharray': '6 6', 'stroke-opacity': 0.6
  }, gBaseWater);
  S.water.forEach(d => el('path', { d, class: 'survey-water' }, gBaseWater));
  el('text', { x: sx(1152), y: sy(-145), class: 'map-label-sub', 'font-size': 11, 'text-anchor': 'middle', transform: `rotate(-72 ${sx(1152)} ${sy(-145)})` }, gBaseWater).textContent = "WHITE RIVER (FLOWING NE)";

  // Survey rocky crags
  const gRocks = el('g', {}, gBase);
  S.rocks.forEach(d => el('path', { d, class: 'survey-rock' }, gRocks));

  // Survey stairs & bridges
  const gStairs = el('g', {}, gBase);
  S.stairs.forEach(d => el('path', { d, class: 'survey-stair' }, gStairs));

  // Survey stone walls & towers
  const gWalls = el('g', {}, gBase);
  S.walls.forEach(d => el('path', { d, class: 'survey-wall' }, gWalls));
  S.towers.forEach(d => el('path', { d, class: 'survey-tower' }, gWalls));

  // Survey canonical buildings
  const gBlds = el('g', {}, gBase);
  S.houses.forEach(d => el('path', { d, class: 'survey-house' }, gBlds));
  S.civic.forEach(d => el('path', { d, class: 'survey-civic' }, gBlds));
  S.castle.forEach(d => el('path', { d, class: 'survey-castle' }, gBlds));

  // Gildergreen canopy signature (changes color in winter!)
  const ggx = sx(484.4), ggy = sy(327.4);
  el('circle', { id: 'ggWaterRing', cx: ggx, cy: ggy, r: 46, fill: 'none', stroke: '#4fa8c2', 'stroke-width': 7, 'stroke-opacity': 0.85 }, gBase);
  el('circle', { id: 'ggCanopy', cx: ggx, cy: ggy, r: 30, fill: '#d87ba0', 'fill-opacity': 0.82, stroke: '#7a3554', 'stroke-width': 2 }, gBase);

  // --- LAYER 3: DEFENSIVE RINGS & GLACIS (under lines so roads read clearly!) ---
  const gL3 = el('g', { id: 'layer-l3' }, svg);
  ['R4', 'R3', 'R2', 'R1'].forEach(rk => {
    const r = G.rings[rk];
    el('polygon', {
      points: r.pts, fill: r.color, 'fill-opacity': rk === 'R4' ? 0.14 : 0.16,
      stroke: r.color, 'stroke-width': rk === 'R4' ? 2.2 : 2.6,
      'stroke-dasharray': rk === 'R4' ? '9 5' : 'none', 'stroke-opacity': 0.85
    }, gL3);
  });
  // 40 m Cleared Defensive Glacis (even-odd donut around main walls)
  el('path', {
    d: G.glacis_path, fill: 'url(#patGlacis)', 'fill-rule': 'evenodd',
    stroke: '#e85a4f', 'stroke-width': 1.4, 'stroke-dasharray': '5 4', 'stroke-opacity': 0.78
  }, gL3);

  // Outer earthen bank, ditch & timber palisade
  el('polyline', { points: G.palisade_west, fill: 'none', stroke: '#6c4928', 'stroke-width': 4.5, 'stroke-dasharray': '10 4', 'stroke-linecap': 'round' }, gL3);
  el('polyline', { points: G.palisade_se, fill: 'none', stroke: '#6c4928', 'stroke-width': 4.5, 'stroke-dasharray': '10 4', 'stroke-linecap': 'round' }, gL3);

  // Ring district watermark labels
  const ringLabels = [
    [685, 755, "RING 1 · CLOUD CITADEL (5.5 ha)"],
    [350, 488, "RING 2 · WIND PLATEAU (16.5 ha)"],
    [412, 16,  "RING 3 · PLAINS CORE (23.1 ha)"],
    [255, -295, "RING 4 · EXTRAMURAL LOWER TOWN & STABLES (32.5 ha)"],
    [225, -45, "40 m CLEARED GLACIS"],
  ];
  ringLabels.forEach(([x, y, txt]) => {
    const t = el('text', { x: sx(x), y: sy(y), class: 'map-label-sub', 'font-size': 11, 'text-anchor': 'middle' }, gL3);
    t.textContent = txt;
  });

  // --- LAYER 1: ENVIRONMENT & MICROCLIMATE ---
  const gL1 = el('g', { id: 'layer-l1' }, svg);
  DATA.contours.forEach(c => {
    el('path', { d: c.d, class: c.major ? 'contour-major' : 'contour-minor' }, gL1);
  });
  // Solar & Shadow micro-zones
  el('polygon', { points: G.south_solar, fill: '#f2c14e', 'fill-opacity': 0.16, stroke: '#d99a26', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }, gL1);
  el('polygon', { points: G.north_shadow, fill: 'url(#patCold)', stroke: '#5fa8e6', 'stroke-width': 1.8, 'stroke-dasharray': '6 3' }, gL1);
  el('polygon', { points: G.odor_cone, fill: '#b36b43', 'fill-opacity': 0.16, stroke: '#b36b43', 'stroke-width': 1.4, 'stroke-dasharray': '4 4' }, gL1);

  // Prevailing WNW -> ESE wind streamlines
  const windLines = [
    [[-160, 620], [120, 490]],
    [[-150, 380], [90, 268]],
    [[140, 690], [420, 560]],
    [[820, 490], [1120, 350]],
    [[640, -180], [940, -320]],
  ];
  windLines.forEach(([a, b]) => {
    el('line', {
      x1: sx(a[0]), y1: sy(a[1]), x2: sx(b[0]), y2: sy(b[1]),
      stroke: '#e5c158', 'stroke-width': 2.2, 'stroke-dasharray': '8 6', 'stroke-opacity': 0.85,
      'marker-end': 'url(#arrWind)'
    }, gL1);
  });
  const l1Labels = [
    [-25, 565, "PREVAILING WIND · WNW → ESE"],
    [535, 680, "NORTH SHADOW BELT (ICEHOUSES & CRYPTS)"],
    [390, 108, "WARM SOUTH SOLAR TERRACE"],
    [1045, -180, "DOWNWIND INDUSTRIAL ZONE"],
  ];
  l1Labels.forEach(([x, y, txt]) => {
    const t = el('text', { x: sx(x), y: sy(y), class: 'map-label-sub', 'font-size': 10.5, 'text-anchor': 'middle' }, gL1);
    t.textContent = txt;
  });

  // 3 Canonical Ridge Windmills
  PLAN.layer_1_environment.windmills.forEach(wm => {
    const gx = sx(wm.survey_xy[0]), gy = sy(wm.survey_xy[1]);
    const g = el('g', { class: 'clickable-node', transform: `translate(${gx},${gy})` }, gL1);
    el('circle', { r: 10, fill: '#3f3524', stroke: '#f0cb69', 'stroke-width': 2 }, g);
    el('line', { x1: -7, y1: -7, x2: 7, y2: 7, stroke: '#f0cb69', 'stroke-width': 2 }, g);
    el('line', { x1: 7, y1: -7, x2: -7, y2: 7, stroke: '#f0cb69', 'stroke-width': 2 }, g);
    const lbl = el('text', { y: 19, class: 'map-label-sub', 'font-size': 9.5, 'text-anchor': 'middle' }, g);
    lbl.textContent = wm.name;
    g.addEventListener('click', () => inspectCustom('Layer 1 · Wind Power', wm.name, `Survey (${wm.survey_xy[0]}, ${wm.survey_xy[1]})`, 'Canonical Whiterun tundra windmill.', 'Positioned on exposed outer ridges catching steady WNW→ESE tundra winds to grind grain for 10,000 residents.'));
  });

  // --- LAYER 2: UNIFIED ARTESIAN WATERSHED & SANITATION ---
  const gL2 = el('g', { id: 'layer-l2' }, svg);
  const hydCentral = PLAN.layer_2_hydrology.circuits.find(c => c.id === 'HYD-3A');
  const hydWest = PLAN.layer_2_hydrology.circuits.find(c => c.id === 'HYD-3B');

  // Open surface cascades (bright turquoise with outer dark casing)
  [hydCentral.path_survey_xy, hydWest.path_survey_xy, hydWest.moat_branch_survey_xy].forEach(arr => {
    const p = ptsStr(arr);
    el('polyline', { points: p, fill: 'none', stroke: '#104959', 'stroke-width': 7.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gL2);
    el('polyline', { points: p, fill: 'none', stroke: '#3cd8ea', 'stroke-width': 4.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'marker-mid': 'url(#arrWater)' }, gL2);
  });

  // Gildergreen geothermal microclimate halo
  el('circle', { cx: ggx, cy: ggy, r: 58, fill: '#3cd8ea', 'fill-opacity': 0.14, stroke: '#7ef2ff', 'stroke-width': 1.8, 'stroke-dasharray': '5 4' }, gL2);

  // Sealed Clean Potable Conduits from Summit Cisterns to Ward Standpipes
  const sp = PLAN.layer_2_hydrology.potable_standpipes_survey_xy;
  const springXY = [605, 560];
  const pipeLines = [
    [springXY, [430, 365], [335, 360], [285, 138], [385, 65]],
    [[430, 365], [477, 144], [535, 55]],
    [[430, 365], [615, 305]],
    [[285, 138], [115, 35]],
  ];
  pipeLines.forEach(arr => {
    el('polyline', { points: ptsStr(arr), fill: 'none', stroke: '#9bf6ff', 'stroke-width': 2.2, 'stroke-dasharray': '4 4', 'stroke-opacity': 0.92 }, gL2);
  });
  sp.forEach((p, idx) => {
    const px = sx(p[0]), py = sy(p[1]);
    el('circle', { cx: px, cy: py, r: 42, fill: 'none', stroke: '#7ceeff', 'stroke-width': 0.8, 'stroke-dasharray': '2 4', 'stroke-opacity': 0.45 }, gL2);
    const dot = el('circle', { cx: px, cy: py, r: 5.5, fill: '#00e5ff', stroke: '#0c2c38', 'stroke-width': 1.8, class: 'clickable-node' }, gL2);
    dot.addEventListener('click', () => inspectCustom('Layer 2 · Clean Potable', `Ward Standpipe #${idx + 1}`, `Gravity-fed sealed conduit · 120 m walk radius`, 'Clean water access & bucket-brigade fire defense.', 'Tapped directly from vaulted Dragonsreach cisterns before surface runoff ever touches the water; stays ice-free in winter.'));
  });

  // Artesian Fault Spring starburst beneath Dragonsreach
  const spg = el('g', { class: 'clickable-node', transform: `translate(${sx(605)},${sy(560)})` }, gL2);
  el('circle', { r: 16, fill: '#0b4e63', stroke: '#7ef2ff', 'stroke-width': 2.6 }, spg);
  el('circle', { r: 7, fill: '#aef8ff' }, spg);
  const spLbl = el('text', { y: -22, class: 'map-label', 'font-size': 10.5, 'text-anchor': 'middle' }, spg);
  spLbl.textContent = "ARTESIAN FAULT SPRING (32 L/s · +82 m)";
  spg.addEventListener('click', () => inspectCustom('Layer 2 · Source', 'Dragonsreach Artesian Fault Spring', 'Elevation +82 m · 25–40 L/s nominal · 30-day vaulted siege cisterns', 'Explains Whiterun’s twin summit pools and why a lush flowering Gildergreen thrives in frozen Skyrim.', 'Pressurized, lightly geothermal fault spring rising through the bluff bedrock: siege-proof, gravity-fed across all 3 tiers, and unfrozen in winter.'));

  // Separated Sanitation Culverts & SE Night-Soil Compost Beds
  G.sanitation_culverts.forEach(p => {
    el('polyline', { points: p, fill: 'none', stroke: '#c97334', 'stroke-width': 3.2, 'stroke-dasharray': '6 4', 'stroke-linecap': 'round' }, gL2);
  });
  el('polygon', { points: G.compost_beds, fill: '#a66232', 'fill-opacity': 0.28, stroke: '#d88245', 'stroke-width': 1.8, 'stroke-dasharray': '5 3' }, gL2);
  const cbLbl = el('text', { x: sx(700), y: sy(-265), class: 'map-label-sub', 'font-size': 10, 'text-anchor': 'middle' }, gL2);
  cbLbl.textContent = "SE NIGHT-SOIL COMPOSTING & MANURE BEDS";

  // --- LAYER 4: CONVEYANCE, LOG BOOM & HOISTS ---
  const gL4 = el('g', { id: 'layer-l4' }, svg);
  const tierStyles = {
    1: { stroke: '#e8b95b', width: 7.0, casing: '#3a2b14', dash: 'none' },
    2: { stroke: '#e6783e', width: 5.2, casing: '#3b1c0e', dash: 'none' },
    3: { stroke: '#d68ae0', width: 3.8, casing: '#2d1633', dash: '7 4' },
    4: { stroke: '#f7f1e1', width: 3.6, casing: '#24292c', dash: '3 3' },
  };
  PLAN.layer_4_conveyance.corridors.forEach(c => {
    const st = tierStyles[c.tier];
    const p = ptsStr(c.points);
    const cg = el('g', { class: 'clickable-node' }, gL4);
    el('polyline', { points: p, fill: 'none', stroke: st.casing, 'stroke-width': st.width + 2.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, cg);
    el('polyline', { points: p, fill: 'none', stroke: st.stroke, 'stroke-width': st.width, 'stroke-dasharray': st.dash, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, cg);
    cg.addEventListener('click', () => inspectCustom(`Layer 4 · Tier ${c.tier} Corridor`, c.name, `Width ${c.width_m} m · Max grade ${c.max_grade_pct}%`, 'Grade-segregated movement hierarchy.', 'Separates heavy regional ox-wagons, city carts, pack-mules, and ceremonial pedestrian stairs so traffic never gridlocks the drawbridge or market.'));
  });

  // White River Log-Driving Corridor + Timber Boom
  el('polyline', { points: G.log_drive_river, fill: 'none', stroke: '#8f5b2e', 'stroke-width': 4.5, 'stroke-dasharray': '12 6', 'marker-mid': 'url(#arrLog)' }, gL4);
  const boomXY = PLAN.layer_4_conveyance.white_river_log_drive.timber_boom_survey_xy;
  const bg = el('g', { class: 'clickable-node', transform: `translate(${sx(boomXY[0])},${sy(boomXY[1])})` }, gL4);
  el('rect', { x: -24, y: -9, width: 48, height: 18, rx: 4, fill: '#5e3a1c', stroke: '#f2c15a', 'stroke-width': 2 }, bg);
  const bt = el('text', { y: 1, fill: '#fff5df', 'font-size': 8.5, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, bg);
  bt.textContent = "LOG BOOM";
  const bSub = el('text', { y: 21, class: 'map-label', 'font-size': 10, 'text-anchor': 'middle' }, bg);
  bSub.textContent = "WHITE RIVER TIMBER BOOM & YARD";
  bg.addEventListener('click', () => inspectCustom('Layer 4 · Decision 3 Locked', 'White River Log-Driving Boom & Seasoning Yard', 'SE White River Bend · Spring–Autumn floating', 'Solves Whiterun’s tundra firewood deficit without 25+ daily ox-carts choking the south highway.', PLAN.layer_4_conveyance.white_river_log_drive.role));

  // Treadwheel Mechanical Hoists (Decision 2)
  PLAN.layer_4_conveyance.mechanical_hoists.forEach(h => {
    const hx = sx(h.survey_xy[0]), hy = sy(h.survey_xy[1]);
    const bx = sx(h.base_landing_survey_xy[0]), by = sy(h.base_landing_survey_xy[1]);
    el('line', { x1: bx, y1: by, x2: hx, y2: hy, stroke: '#ff5c42', 'stroke-width': 3, 'stroke-dasharray': '4 3' }, gL4);
    const hg = el('g', { class: 'clickable-node', transform: `translate(${hx},${hy})` }, gL4);
    el('circle', { r: 12, fill: '#cf3420', stroke: '#fff7e8', 'stroke-width': 2.4 }, hg);
    el('circle', { r: 5, fill: 'none', stroke: '#fff7e8', 'stroke-width': 1.8 }, hg);
    const ht = el('text', { x: 16, y: 4, class: 'map-label', 'font-size': 10.5 }, hg);
    ht.textContent = `${h.name.split(' ')[0].toUpperCase()} HOIST (${h.lift_m}m)`;
    hg.addEventListener('click', () => inspectCustom('Layer 4 · Decision 2 Locked', h.name, `Vertical lift: ${h.lift_m} m · Hidden N/E service flank`, 'Inspired by Mont-Saint-Michel’s Grande Roue medieval treadwheel crane.', h.role));
  });

  // Gates & Toll Bars (Layer 3 interactive markers placed above roads!)
  const gGates = el('g', { id: 'layer-gates' }, gL3);
  PLAN.layer_3_defense_rings.gates.forEach(gt => {
    const gx = sx(gt.survey_xy[0]), gy = sy(gt.survey_xy[1]);
    const isSouth = gt.id === 'G2';
    const gg = el('g', { class: 'clickable-node', transform: `translate(${gx},${gy})` }, gGates);
    el('rect', { x: -10, y: -10, width: 20, height: 20, rx: 3, transform: 'rotate(45)', fill: isSouth ? '#e85a4f' : '#e6a825', stroke: '#14181a', 'stroke-width': 2 }, gg);
    const t = el('text', { y: 1, fill: '#14181a', 'font-size': 8.5, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, gg);
    t.textContent = gt.id;
    if (isSouth || gt.id === 'G3') {
      const lb = el('text', { y: 24, class: 'map-label', 'font-size': 10.5, 'text-anchor': 'middle' }, gg);
      lb.textContent = isSouth ? "SOUTH FREIGHT GATE (#G2)" : "EAST POSTERN (#G3)";
    }
    gg.addEventListener('click', () => inspectCustom(`Layer 3 · Gate ${gt.id}`, gt.name, gt.kind.replace(/_/g, ' '), 'Fortified wall penetration.', gt.note));
  });
  PLAN.layer_3_defense_rings.outer_toll_bars.forEach(tb => {
    const tx = sx(tb.survey_xy[0]), ty = sy(tb.survey_xy[1]);
    const tg = el('g', { class: 'clickable-node', transform: `translate(${tx},${ty})` }, gGates);
    el('rect', { x: -14, y: -6, width: 28, height: 12, rx: 2, fill: '#6c4928', stroke: '#f0cb69', 'stroke-width': 1.8 }, tg);
    const lb = el('text', { y: 18, class: 'map-label-sub', 'font-size': 9.5, 'text-anchor': 'middle' }, tg);
    lb.textContent = tb.name.split('(')[0].trim();
    tg.addEventListener('click', () => inspectCustom('Layer 3 · Outer Defense', tb.name, 'Timber-and-stone toll barrier + giant-breaker bollards', 'Protects Ring 4 approaches & collects customs tolls.', 'Locks at dusk curfew; late caravans camp at the Stables Caravanserai & Khajiit grounds.'));
  });

  // --- SEASONAL & HOLIDAY OVERLAY ---
  const gSeas = el('g', { id: 'layer-seasonOverlay' }, svg);
  // Summer fairground
  const sSummer = el('g', { id: 'seas-summer' }, gSeas);
  el('polygon', { points: G.fairground, fill: '#e6b843', 'fill-opacity': 0.28, stroke: '#f4d168', 'stroke-width': 2, 'stroke-dasharray': '5 3' }, sSummer);
  el('text', { x: sx(-25), y: sy(-110), class: 'map-label', 'font-size': 10, 'text-anchor': 'middle' }, sSummer).textContent = "MIDYEAR TRADE FAIRGROUND";
  el('polygon', { points: G.khajiit_camp, fill: '#b876d8', 'fill-opacity': 0.25, stroke: '#d69df0', 'stroke-width': 1.6 }, sSummer);
  el('text', { x: sx(55), y: sy(-125), class: 'map-label-sub', 'font-size': 9, 'text-anchor': 'middle' }, sSummer).textContent = "KHAJIIT CARAVANS";

  // Autumn harvest staging
  const sAutumn = el('g', { id: 'seas-autumn' }, gSeas);
  el('polygon', { points: G.fairground, fill: '#d87638', 'fill-opacity': 0.34, stroke: '#f5a55e', 'stroke-width': 2.2 }, sAutumn);
  el('text', { x: sx(-25), y: sy(-110), class: 'map-label', 'font-size': 10, 'text-anchor': 'middle' }, sAutumn).textContent = "HARVEST WAGON & CATTLE STAGING";

  // Winter snowdrifts + New Life Lantern Procession
  const sWinter = el('g', { id: 'seas-winter' }, gSeas);
  G.snowdrifts.forEach(p => el('polygon', { points: p, fill: '#eef6fc', 'fill-opacity': 0.65, stroke: '#9fc3de', 'stroke-width': 1.6 }, sWinter));
  el('polyline', { points: G.winter_lantern_spine, fill: 'none', stroke: '#ffbe3d', 'stroke-width': 8, 'stroke-opacity': 0.35, 'stroke-linecap': 'round' }, sWinter);
  el('polyline', { points: G.winter_lantern_spine, fill: 'none', stroke: '#ffe082', 'stroke-width': 2.6, 'stroke-dasharray': '4 8', 'stroke-linecap': 'round' }, sWinter);
  el('text', { x: sx(380), y: sy(154), class: 'map-label', 'font-size': 10, 'text-anchor': 'middle' }, sWinter).textContent = "NEW LIFE / SATURALIA LANTERN SPINE";

  // Spring thaw compost run
  const sSpring = el('g', { id: 'seas-spring' }, gSeas);
  el('line', { x1: sx(680), y1: sy(-260), x2: sx(160), y2: sy(-440), stroke: '#86d67a', 'stroke-width': 3, 'stroke-dasharray': '6 5', 'marker-end': 'url(#arrWind)' }, sSpring);
  el('line', { x1: sx(760), y1: sy(-210), x2: sx(940), y2: sy(220), stroke: '#86d67a', 'stroke-width': 3, 'stroke-dasharray': '6 5', 'marker-end': 'url(#arrWind)' }, sSpring);
  el('text', { x: sx(440), y: sy(-345), class: 'map-label', 'font-size': 10, 'text-anchor': 'middle' }, sSpring).textContent = "FIRST SEED COMPOST RUN TO FARMS";

  // --- LAYER: ALL 26 LANDMARKS + OUTER ANCHORS ---
  const gLm = el('g', { id: 'layer-landmarks' }, svg);
  PLAN.outer_anchors.filter(oa => oa.id !== 'OUT-LOGBOOM').forEach(oa => {
    const ox = sx(oa.survey_xy[0]), oy = sy(oa.survey_xy[1]);
    const g = el('g', { class: 'clickable-node', transform: `translate(${ox},${oy})` }, gLm);
    el('rect', { x: -6, y: -6, width: 12, height: 12, rx: 2, fill: '#355c47', stroke: '#e8f5ec', 'stroke-width': 1.8 }, g);
    const lb = el('text', { y: -12, class: 'map-label', 'font-size': 10, 'text-anchor': 'middle' }, g);
    lb.textContent = oa.name;
    g.addEventListener('click', () => inspectCustom('Outer Lore Anchor', oa.name, `Survey (${oa.survey_xy[0]}, ${oa.survey_xy[1]})`, 'Ring 4 / Hinterland integration.', oa.role));
  });

  PLAN.landmarks_26.forEach(lm => {
    const lx = sx(lm.survey_xy[0]), ly = sy(lm.survey_xy[1]);
    const g = el('g', { class: 'lm-pin', 'data-lm': lm.num, transform: `translate(${lx},${ly})` }, gLm);
    el('circle', { r: 12.5 }, g);
    const t = el('text', {}, g);
    t.textContent = lm.num;
    g.addEventListener('click', (e) => { e.stopPropagation(); selectLandmark(lm.num); });
  });

  applyVisibility();
  applySeason();
  updateViewBox();
}

function applyVisibility() {
  for (const [k, on] of Object.entries(state.layers)) {
    const node = document.getElementById('layer-' + k);
    if (node) node.style.display = on ? 'inline' : 'none';
    const cb = document.querySelector(`input[data-toggle="${k}"]`);
    if (cb) {
      cb.checked = on;
      cb.closest('.layer-row').classList.toggle('on', on);
    }
  }
}

function applySeason() {
  const img = document.getElementById('hillshadeImg');
  if (img) img.setAttribute('href', DATA.hillshades[state.season]);
  const gg = document.getElementById('ggCanopy');
  if (gg) {
    const cols = { summer: '#d87ba0', autumn: '#d98850', winter: '#e0d3dc', spring: '#e69ab8' };
    gg.setAttribute('fill', cols[state.season]);
  }
  ['summer', 'autumn', 'winter', 'spring'].forEach(s => {
    const node = document.getElementById('seas-' + s);
    if (node) node.style.display = (s === state.season) ? 'inline' : 'none';
  });
  document.querySelectorAll('.pill.season').forEach(b => b.classList.toggle('active', b.dataset.season === state.season));

  const info = PLAN.layer_1_environment.seasons_and_holidays[state.season];
  document.getElementById('seasonCard').innerHTML = `
    <div class="insp-badge">${info.months}</div>
    <div class="insp-title">${info.holiday}</div>
    <div class="insp-v" style="margin-bottom:6px">${info.environmental_state}</div>
    <div class="insp-k">Spatial Map Overlay</div>
    <div class="insp-v">${info.spatial_overlay}</div>
  `;
}

function updateViewBox() {
  svg.setAttribute('viewBox', state.vb.join(' '));
  // Compute real metre scale bar
  const rect = svg.getBoundingClientRect();
  if (rect.width > 0) {
    const suPerPx = state.vb[2] / rect.width;
    const mPerPx = suPerPx * PLAN.scale_and_datum.horizontal_m_per_survey_unit;
    const rawM = mPerPx * 130;
    const steps = [25, 50, 100, 200, 250, 500];
    const niceM = steps.find(v => v >= rawM * 0.75) || 500;
    const barPx = Math.max(60, Math.min(180, Math.round(niceM / mPerPx)));
    document.getElementById('scaleTrack').style.width = barPx + 'px';
    document.getElementById('scaleMid').textContent = (niceM / 2) + ' m';
    document.getElementById('scaleEnd').textContent = niceM + ' m';
  }
}

function inspectCustom(badge, title, sub, lore, mortar) {
  state.selectedId = null;
  document.querySelectorAll('.lm-pin.selected, .lm-chip.active').forEach(n => n.classList.remove('selected', 'active'));
  document.getElementById('inspector').innerHTML = `
    <div class="insp-badge">${badge}</div>
    <div class="insp-title">${title}</div>
    <div class="insp-sub">${sub}</div>
    <div class="insp-row"><div class="insp-k">Lore Brick</div><div class="insp-v">${lore}</div></div>
    <div class="insp-row"><div class="insp-k">Engineering Mortar</div><div class="insp-v">${mortar}</div></div>
  `;
}

function selectLandmark(num) {
  const lm = PLAN.landmarks_26.find(x => x.num === num);
  if (!lm) return;
  state.selectedId = num;
  document.querySelectorAll('.lm-pin').forEach(n => n.classList.toggle('selected', +n.dataset.lm === num));
  document.querySelectorAll('.lm-chip').forEach(n => n.classList.toggle('active', +n.dataset.lm === num));
  const mx = (lm.survey_xy[0] * 1.2).toFixed(0);
  const my = (lm.survey_xy[1] * 1.2).toFixed(0);
  document.getElementById('inspector').innerHTML = `
    <div class="insp-badge">Landmark #${lm.num} · ${lm.district}</div>
    <div class="insp-title">${lm.name}</div>
    <div class="insp-sub">Masterplan coords: E ${mx} m, N ${my} m</div>
    <div class="insp-row"><div class="insp-k">Lore Brick</div><div class="insp-v">${lm.lore}</div></div>
    <div class="insp-row"><div class="insp-k">Engineering Mortar</div><div class="insp-v">${lm.mortar}</div></div>
  `;
}

function buildLandmarkList() {
  const box = document.getElementById('lmList');
  box.innerHTML = '';
  PLAN.landmarks_26.forEach(lm => {
    const d = document.createElement('div');
    d.className = 'lm-chip';
    d.dataset.lm = lm.num;
    d.innerHTML = `<span class="lm-num">${lm.num}</span><span>${lm.name}</span>`;
    d.addEventListener('click', () => {
      selectLandmark(lm.num);
      // Smoothly center on landmark if zoomed in
      const lx = sx(lm.survey_xy[0]), ly = sy(lm.survey_xy[1]);
      state.vb[0] = lx - state.vb[2] / 2;
      state.vb[1] = ly - state.vb[3] / 2;
      updateViewBox();
    });
    box.appendChild(d);
  });
}

function buildElevationProfile() {
  const psvg = document.getElementById('profileSvg');
  const pts = G.profile;
  const maxD = 1755, maxZ = 100;
  const X = d => 52 + (d / maxD) * 645;
  const Y = z => 48 - (z / maxZ) * 36;
  const areaPts = `52,48 ` + pts.map(p => `${X(p.dist_m).toFixed(1)},${Y(p.z_m).toFixed(1)}`).join(' ') + ` ${X(maxD).toFixed(1)},48`;
  const linePts = pts.map(p => `${X(p.dist_m).toFixed(1)},${Y(p.z_m).toFixed(1)}`).join(' ');
  psvg.innerHTML = `
    <polygon points="${areaPts}" fill="rgba(217,164,65,0.22)" />
    <polyline points="${linePts}" fill="none" stroke="#d9a441" stroke-width="2.2" />
    ${pts.filter((_, i) => [0, 2, 3, 6, 7, 9].includes(i)).map(p => `
      <circle cx="${X(p.dist_m).toFixed(1)}" cy="${Y(p.z_m).toFixed(1)}" r="3.2" fill="#f7eed7" stroke="#14181a" stroke-width="1.2"/>
      <text x="${X(p.dist_m).toFixed(1)}" y="61" fill="#b4c0c7" font-size="9" text-anchor="middle">${p.label} (+${p.z_m}m)</text>
    `).join('')}
  `;
}

// Wire controls
document.querySelectorAll('input[data-toggle]').forEach(cb => {
  cb.addEventListener('change', () => {
    state.layers[cb.dataset.toggle] = cb.checked;
    applyVisibility();
  });
});
document.querySelectorAll('#viewBar .pill').forEach(btn => {
  btn.addEventListener('click', () => {
    state.view = btn.dataset.view;
    state.vb = [...VIEWS[state.view].vb];
    document.querySelectorAll('#viewBar .pill').forEach(b => b.classList.toggle('active', b === btn));
    document.getElementById('hudTitle').textContent = VIEWS[state.view].title;
    updateViewBox();
  });
});
document.querySelectorAll('#seasonBar .pill').forEach(btn => {
  btn.addEventListener('click', () => {
    state.season = btn.dataset.season;
    applySeason();
  });
});

// Pan & Zoom
const stage = document.getElementById('stage');
let dragging = false, lastX = 0, lastY = 0;
stage.addEventListener('mousedown', e => { dragging = true; lastX = e.clientX; lastY = e.clientY; });
window.addEventListener('mouseup', () => dragging = false);
window.addEventListener('mousemove', e => {
  const rect = svg.getBoundingClientRect();
  const px = (e.clientX - rect.left) / rect.width;
  const py = (e.clientY - rect.top) / rect.height;
  const curSuX = state.vb[0] + px * state.vb[2] + B.x0;
  const curSuY = B.y1 - (state.vb[1] + py * state.vb[3]);
  document.getElementById('cursorCoords').textContent = `E ${(curSuX * 1.2).toFixed(0)} m · N ${(curSuY * 1.2).toFixed(0)} m`;
  if (!dragging) return;
  const dx = (e.clientX - lastX) * (state.vb[2] / rect.width);
  const dy = (e.clientY - lastY) * (state.vb[3] / rect.height);
  state.vb[0] -= dx; state.vb[1] -= dy;
  lastX = e.clientX; lastY = e.clientY;
  updateViewBox();
});
stage.addEventListener('wheel', e => {
  e.preventDefault();
  const factor = e.deltaY > 0 ? 1.14 : 0.88;
  const rect = svg.getBoundingClientRect();
  const mx = state.vb[0] + ((e.clientX - rect.left) / rect.width) * state.vb[2];
  const my = state.vb[1] + ((e.clientY - rect.top) / rect.height) * state.vb[3];
  state.vb[2] = Math.max(140, Math.min(2200, state.vb[2] * factor));
  state.vb[3] = Math.max(130, Math.min(2000, state.vb[3] * factor));
  state.vb[0] = mx - ((e.clientX - rect.left) / rect.width) * state.vb[2];
  state.vb[1] = my - ((e.clientY - rect.top) / rect.height) * state.vb[3];
  updateViewBox();
}, { passive: false });

document.getElementById('btnZoomIn').addEventListener('click', () => {
  const cx = state.vb[0] + state.vb[2]/2, cy = state.vb[1] + state.vb[3]/2;
  state.vb[2] *= 0.8; state.vb[3] *= 0.8;
  state.vb[0] = cx - state.vb[2]/2; state.vb[1] = cy - state.vb[3]/2;
  updateViewBox();
});
document.getElementById('btnZoomOut').addEventListener('click', () => {
  const cx = state.vb[0] + state.vb[2]/2, cy = state.vb[1] + state.vb[3]/2;
  state.vb[2] *= 1.25; state.vb[3] *= 1.25;
  state.vb[0] = cx - state.vb[2]/2; state.vb[1] = cy - state.vb[3]/2;
  updateViewBox();
});
document.getElementById('btnReset').addEventListener('click', () => {
  state.vb = [...VIEWS[state.view].vb];
  updateViewBox();
});
window.addEventListener('resize', updateViewBox);

// Sync initial active view button & HUD title
document.querySelectorAll('#viewBar .pill').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
document.getElementById('hudTitle').textContent = VIEWS[state.view].title;

buildLandmarkList();
buildElevationProfile();
buildMap();
</script>
</body>
</html>
"""


def main() -> None:
    data = build_data()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
