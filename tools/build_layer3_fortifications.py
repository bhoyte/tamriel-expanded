"""Build Layer 3 v4.1 · Graded Site, Anti-Ant-Man Concentric Barbican, Illustrated Fortifications & UE5 Kit.

Reworks Layer 3 so it is NO LONGER abstract lines on an unmodified bare hill:
  1. Physically alters the Layer 1 DEM (terrain.npz) with real cut-and-fill flat terraced
     district benches, excavated Ring-4 dry ditch, 40 m graded glacis, SE freight ramp cut,
     and north cliff quarry bench—producing a visibly sculpted 3D-shaded engineered landform!
  2. Illustrates ALL physical Layer 3 non-building assets at true architectural planimetry
     scale (1.20 m/su): thick crenellated stone curtain walls w/ drop shadows, 9 roofed
     bastion towers, twin-tower gatehouses, full 4-stage Western Barbican (Tar-Trap, planked
     wood bridge, chain-winch drawbridge over stone moat, timber hoardings, stilt watchtowers),
     buttressed retaining walls, 3 masonry arch bridges, Ring-4 ditch/berm/giant-breakers,
     and graded District Pads (D1-D12)—still ZERO ordinary houses/buildings!
  3. Exports direct Unreal Engine 5 / Blender build assets under pipeline/urban/ue5-layer3/:
       - Whiterun_L3_Graded_Heightmap_16bit.png (16-bit UE5 Landscape heightmap)
       - Whiterun_L3_CutFill_Delta.png (Red=Cut, Blue=Fill earthwork engineering mask)
       - Whiterun_L3_UE5_Spec.json (exact meter/cm transforms, modular masonry & material cues)

Produces:
  - state/layer3_fortifications.json
  - pipeline/urban/Whiterun-Layer3-Fortifications.html
  - pipeline/urban/ue5-layer3/*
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

from whiterun_hydro_mask import build_natural_water_mask

ROOT = Path(__file__).resolve().parents[1]
SURVEY_DIR = ROOT / "pipeline" / "survey" / "city"
OUT_JSON = ROOT / "state" / "layer3_fortifications.json"
OUT_HTML = ROOT / "pipeline" / "urban" / "Whiterun-Layer3-Fortifications.html"
UE5_DIR = ROOT / "pipeline" / "urban" / "ue5-layer3"

X0, X1 = -240, 1260  # 1500 su = 1800 m at 1.20 m/su
Y0, Y1 = -560, 860   # 1420 su = 1704 m at 1.20 m/su
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0
M_PER_SU = 1.20
DATUM_SU = 0.0  # Unified with Layer 1 & Layer 2 (0.0 m valley baseline — ZERO vertical datum drift!)


def su_to_svg(x: float, y: float) -> tuple[float, float]:
    return round(x - X0, 1), round(Y1 - y, 1)


def pts_svg(pts: list[list[float]]) -> str:
    return " ".join(f"{su_to_svg(p[0], p[1])[0]},{su_to_svg(p[0], p[1])[1]}" for p in pts)


def poly_px_nu(pts: list[list[float]]) -> np.ndarray:
    """Convert survey XY points to North-Up raster pixel coordinates (col, row)."""
    return np.array([[int(round(p[0] - X0)), int(round(Y1 - p[1]))] for p in pts], dtype=np.int32)


def poly_len_m(pts: list[list[float]], closed: bool = False) -> float:
    n = len(pts)
    tot = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(n - 1))
    if closed and n > 2:
        tot += math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
    return round(tot * M_PER_SU, 1)


def poly_area_ha(pts: list[list[float]]) -> float:
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return round(abs(area) * 0.5 * (M_PER_SU ** 2) / 10000.0, 2)


def encode_png(rgb: np.ndarray, size: tuple[int, int] = (1125, 1065)) -> str:
    img = Image.fromarray(rgb.astype(np.uint8), mode="RGB").resize(size, Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def hillshade(z_m: np.ndarray, az_deg: float = 315.0, alt_deg: float = 38.0) -> tuple[np.ndarray, np.ndarray]:
    dz_dy, dz_dx = np.gradient(z_m, M_PER_SU)
    slope_r = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect_r = np.arctan2(-dz_dx, dz_dy)
    az, alt = math.radians(az_deg), math.radians(alt_deg)
    sh = np.clip(math.sin(alt) * np.cos(slope_r) + math.cos(alt) * np.sin(slope_r) * np.cos(az - aspect_r), 0.14, 1.0)
    return sh, np.degrees(slope_r)


def make_contours(z_nu: np.ndarray) -> list[dict]:
    z_sm = gaussian_filter(z_nu, sigma=1.8)
    out = []
    for lv in range(0, 210, 10):
        mask = (z_sm >= lv).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        is_major = (lv % 20 == 0)
        for c in cnts:
            if len(c) < 28:
                continue
            ap = cv2.approxPolyDP(c, 2.5 if is_major else 3.2, closed=False).reshape(-1, 2)
            if len(ap) < 4:
                continue
            out.append({"z_m": lv, "major": is_major, "d": "M" + "L".join(f"{int(p[0])},{int(p[1])}" for p in ap)})
    return out


def build_layer3() -> dict:
    tj = json.loads((SURVEY_DIR / "terrain.json").read_text(encoding="utf-8"))
    inv = json.loads((SURVEY_DIR / "inventory.json").read_text(encoding="utf-8"))
    l4a = json.loads((ROOT / "state" / "layer4a_anchors.json").read_text(encoding="utf-8"))
    ox, oy = tj["origin"]

    t = np.load(SURVEY_DIR / "terrain.npz")
    m = np.load(SURVEY_DIR / "map.npz")
    ix0, ix1, iy0, iy1 = X0 - ox, X1 - ox, Y0 - oy, Y1 - oy

    ext_raw = t["exterior"][iy0:iy1, ix0:ix1].astype(np.float32)
    ext_smooth = gaussian_filter(ext_raw, sigma=2.0)
    water_crop = m["water"][iy0:iy1, ix0:ix1] if "water" in m else np.zeros_like(ext_raw, dtype=np.uint8)
    natural_water = build_natural_water_mask(ext_raw, water_crop)

    # North-Up raw Layer 1 DEM in meters
    raw_z_m = (np.flipud(ext_smooth) - DATUM_SU) * M_PER_SU
    water_nu = np.flipud(natural_water)

    # --- 1. PHYSICALLY ALTER THE DEM FOR LAYER 3 (REAL CUT-AND-FILL EARTHWORKS!) ---
    # Every terrace bench, civic plaza, dry ditch, quarry cut & graded ramp is sculpted directly
    # into graded_z_m so the shaded terrain VISUALLY transforms from a raw bumpy hill into
    # an engineered medieval construction site—AND exports straight to UE5 16-bit heightmap!
    graded_z_m = raw_z_m.copy()
    surface_mat = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    # surface_mat codes (direct UE5 Landscape Material Layer map!):
    # 0 = Natural Tundra / Raw Bluff
    # 1 = Graded Terrace Pad (Compacted Limestone Gravel — ready for Layer 5/6 buildings)
    # 2 = Paved Stone Civic Plaza / Forecourt (Dressed Ashlar Flags)
    # 3 = Cleared 40 m Defensive Glacis (Stripped Turf / Gravel Kill-Zone)
    # 4 = Excavated Dry Ditch & Earth Rampart (Ring 4 Palisade Earthwork)
    # 5 = Cut Bedrock Quarry Scar (North Shadow Cliff Quarry supplying wall stone)
    # 6 = Graded Freight Ramp / Carriageway Cut (<=6.8% SE Switchback & Approach)

    def grade_bench(poly_pts: list[list[float]], target_z_m: float, blend: float, feather_px: int, mat_id: int) -> None:
        mask = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
        cv2.fillPoly(mask, [poly_px_nu(poly_pts)], 1.0)
        soft = gaussian_filter(mask, sigma=feather_px)
        soft = np.clip(soft * 1.15, 0.0, 1.0)
        # Flatten gently toward target_z_m (blend=0.82 leaves realistic 1-2% drainage fall!)
        graded_z_m[:] = graded_z_m * (1.0 - soft * blend) + target_z_m * (soft * blend)
        surface_mat[(mask > 0.5) & (~water_nu)] = mat_id

    # A) 6 Major Stepped Cut-and-Fill District Terrace Pads (Matching Layer 4A's 9 Inner Wards!)
    terrace_pads = [
        # D6+D7+D9 Lower Plains Bench (+66 m, south-tilted gentle pad)
        {"id": "PAD-P1", "name": "Lower Plains & Smiths'/Broker Bench (D6/D7/D9)", "target_z_m": 67.5, "mat": 1,
         "pts": [[195, 118], [248, 35], [338, -2], [462, -40], [545, 12], [575, 88], [412, 96], [285, 124]]},
        # D7+D8 Upper Plains & Grand Market Bench (+76 m)
        {"id": "PAD-P2", "name": "Upper Plains & Grand Market Bench (D7/D8)", "target_z_m": 76.5, "mat": 1,
         "pts": [[198, 126], [285, 124], [412, 96], [582, 96], [608, 194], [484, 212], [277, 246], [190, 232]]},
        # D4 Lower Wind Patrician & Ramp-Head Terrace (+104 m)
        {"id": "PAD-W1", "name": "Lower Wind & Patrician Estates Bench (D4)", "target_z_m": 104.5, "mat": 1,
         "pts": [[206, 274], [277, 266], [420, 246], [420, 356], [236, 368], [192, 296]]},
        # D2 Sacred Gildergreen & Temple Plateau (+102 m)
        {"id": "PAD-W2", "name": "Sacred Gildergreen & Temple Terrace (D2)", "target_z_m": 102.0, "mat": 1,
         "pts": [[418, 240], [580, 232], [572, 430], [415, 425]]},
        # D4+D5 Upper Wind & Clan Battle-Born Bench (+118 m)
        {"id": "PAD-W3", "name": "Upper Wind & Clan Battle-Born Bench (D4)", "target_z_m": 118.5, "mat": 1,
         "pts": [[224, 372], [412, 368], [418, 456], [254, 472], [218, 422]]},
        # D3 Companions' Jorrvaskr Spur Bench (+112 m)
        {"id": "PAD-J1", "name": "Jorrvaskr Martial Spur Plinth (D3)", "target_z_m": 112.0, "mat": 1,
         "pts": [[594, 238], [728, 268], [762, 342], [752, 405], [604, 396]]},
        # D1 Cloud Citadel Forecourt & C1 Cistern Plinth (+158 m)
        {"id": "PAD-C1", "name": "Cloud Citadel Forecourt & Cistern Plinth (D1)", "target_z_m": 156.0, "mat": 2,
         "pts": [[584, 570], [678, 502], [756, 540], [774, 650], [696, 742], [604, 706]]},
        # D10 Stables Caravanserai & Transshipment Yard Graded Pad (+6.5 m)
        {"id": "PAD-EX1", "name": "Stables Transshipment & Khajiit Apron (D10)", "target_z_m": 6.5, "mat": 1,
         "pts": [[25, -72], [182, -92], [192, 18], [48, 34]]},
        # D11 Southbridge Suburb Graded Apron (+18 m)
        {"id": "PAD-EX2", "name": "Southbridge Teamsters' Apron (D11)", "target_z_m": 18.0, "mat": 1,
         "pts": [[340, -145], [585, -145], [575, -85], [350, -85]]},
        # Ruined Second-Era Outer Bailey Muster & Livestock Terrace (+34 m, NW/W of switchback)
        {"id": "PAD-BAILEY", "name": "Ruined 2E Outer Bailey (Muster, Customs & Siege-Livestock)", "target_z_m": 34.0, "mat": 1,
         "pts": [[-56, 134], [-52, 272], [-18, 336], [62, 340], [92, 294], [38, 274], [24, 188], [-12, 134]]},
    ]
    for tp in terrace_pads:
        grade_bench(tp["pts"], tp["target_z_m"], blend=0.80, feather_px=5, mat_id=tp["mat"])

    # B) Crisp Paved Civic Plazas (Level flat stone flags — 92% flat!)
    plazas = [
        {"id": "PLZ-MKT", "name": "Grand Market Square Plaza (#5)", "xy": [477, 143], "r_su": 30, "z_m": 76.5},
        {"id": "PLZ-GG",  "name": "Gildergreen Circular Plaza (#14)", "xy": [484, 327], "r_su": 35, "z_m": 102.0},
        {"id": "PLZ-G1",  "name": "Killing Yard (42×32 m)", "xy": [146, 152], "r_su": 18, "z_m": 58.0},
        {"id": "PLZ-G2",  "name": "South Freight Gate Broker Plaza (#9)", "xy": [478, -12], "r_su": 24, "z_m": 62.5},
        {"id": "PLZ-JOR", "name": "Jorrvaskr Martial Tiltyard (#18)", "xy": [652, 323], "r_su": 30, "z_m": 112.0},
    ]
    for pl in plazas:
        pm = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
        cv2.circle(pm, (int(round(pl["xy"][0] - X0)), int(round(Y1 - pl["xy"][1]))), pl["r_su"], 1.0, -1)
        ps = gaussian_filter(pm, sigma=3)
        graded_z_m[:] = graded_z_m * (1.0 - ps * 0.90) + pl["z_m"] * (ps * 0.90)
        surface_mat[(pm > 0.5) & (~water_nu)] = 2

    # B2) Vertical-Slice Market Precinct Stepped Benches (Brought into Spec for Asset #03 & #04 Arcades!)
    # Central + West Arcade Bench: gentle 1.5% south-sloping washdown terrace (+79.2 m @ RT-2 -> +77.6 m @ YD-MKT)
    mkt_core_poly = [[418, 84], [509, 84], [509, 178], [418, 178]]
    mc_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(mc_m, [poly_px_nu(mkt_core_poly)], 1.0)
    mc_s = np.clip(gaussian_filter(mc_m, sigma=2.5) * 1.15, 0.0, 1.0)
    y_grid_su = Y1 - np.arange(SPAN_Y, dtype=np.float32)[:, None]
    mkt_slope_z = 77.6 + np.clip((y_grid_su - 84.0) / 94.0, 0.0, 1.0) * 1.6  # exact 1.5% S washdown slope!
    graded_z_m[:] = graded_z_m * (1.0 - mc_s * 0.96) + mkt_slope_z * (mc_s * 0.96)
    surface_mat[(mc_m > 0.5) & (~water_nu)] = 2

    # East Market Arcade, Bannered Mare & East Curtain Quarter Continuous Bench (+80.6 m — smooth to Pomerium & G3!)
    mkt_east_poly = [[509, 106], [540, 78], [588, 86], [612, 160], [608, 182], [509, 178]]
    me_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(me_m, [poly_px_nu(mkt_east_poly)], 1.0)
    me_s = np.clip(gaussian_filter(me_m, sigma=2.0) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - me_s * 0.96) + 80.6 * (me_s * 0.96)
    surface_mat[(me_m > 0.5) & (~water_nu)] = 1

    # North Upper-Market Guild Shelf & #7 East Guard Barracks Terrace (+84.5 m atop shifted RT-2 -> G5 & G6!)
    mkt_north_poly = [[414, 179], [622, 184], [612, 214], [484, 220], [414, 232]]
    mn_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(mn_m, [poly_px_nu(mkt_north_poly)], 1.0)
    mn_s = np.clip(gaussian_filter(mn_m, sigma=2.0) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - mn_s * 0.96) + 84.5 * (mn_s * 0.96)
    surface_mat[(mn_m > 0.5) & (~water_nu)] = 1

    # South Wholesale & Freight Terrace Bench (+70.5 m between YD-MKT drop & realigned RT-1 -> D9/G2!)
    mkt_south_poly = [[414, 54], [516, 56], [562, 70], [546, 82], [414, 83]]
    ms_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(ms_m, [poly_px_nu(mkt_south_poly)], 1.0)
    ms_s = np.clip(gaussian_filter(ms_m, sigma=2.0) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - ms_s * 0.96) + 70.5 * (ms_s * 0.96)
    surface_mat[(ms_m > 0.5) & (~water_nu)] = 1

    # District D9 South Freight Gate & Caravan-Broker Ward 2-Level Benches (Synced to AVE-G2-SOUTH 5.9% ramp!)
    # D9 North Broker/Teamster Bench (+70.5 m seamlessly continuing below RT-1)
    d9_north_poly = [[404, 10], [564, 10], [574, 58], [515, 56], [414, 54]]
    d9n_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d9n_m, [poly_px_nu(d9_north_poly)], 1.0)
    d9n_s = np.clip(gaussian_filter(d9n_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d9n_s * 0.95) + 70.5 * (d9n_s * 0.95)
    surface_mat[(d9n_m > 0.5) & (~water_nu)] = 1

    # D9 South Gate Plaza & Broker Quarter Bench (+65.0 m -> keeps SP-09S safely <= 3.44 bar off C3!)
    d9_south_poly = [[404, -34], [465, -50], [500, -54], [552, -12], [560, 10], [404, 10]]
    d9s_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d9s_m, [poly_px_nu(d9_south_poly)], 1.0)
    d9s_s = np.clip(gaussian_filter(d9s_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d9s_s * 0.95) + 65.0 * (d9s_s * 0.95)
    surface_mat[(d9s_m > 0.5) & (~water_nu)] = 2

    # District D7 Plains Merchant-Artisan & Sun-Terrace Quarter 3-Level Benches (Strictly west of D8/D9!)
    # D7 North Guild & #4 Pelagia Counting-House Bench (+80.0 m atop RT-2 -> RT-3 divider & G4!)
    d7_north_poly = [[278, 178], [408, 178], [408, 232], [278, 250]]
    d7n_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d7n_m, [poly_px_nu(d7_north_poly)], 1.0)
    d7n_s = np.clip(gaussian_filter(d7n_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d7n_s * 0.94) + 80.0 * (d7n_s * 0.94)
    surface_mat[(d7n_m > 0.5) & (~water_nu)] = 1

    # D7 Mid Gate-to-Market Commercial & #12 Breezehome Bench (+77.0 m stitching flush into D8 W-STITCH!)
    d7_mid_poly = [[286, 102], [408, 102], [408, 176], [286, 176]]
    d7m_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d7m_m, [poly_px_nu(d7_mid_poly)], 1.0)
    d7m_s = np.clip(gaussian_filter(d7m_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d7m_s * 0.94) + 77.0 * (d7m_s * 0.94)
    surface_mat[(d7m_m > 0.5) & (~water_nu)] = 1

    # D7 South Sun-Terrace Weavers' & #11 Olava Quarter Bench (+69.0 m -> keeps SP-10 safely ~3.04 bar!)
    d7_south_poly = [[284, -4], [398, -24], [403, 98], [284, 98]]
    d7s_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d7s_m, [poly_px_nu(d7_south_poly)], 1.0)
    d7s_s = np.clip(gaussian_filter(d7s_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d7s_s * 0.94) + 69.0 * (d7s_s * 0.94)
    surface_mat[(d7s_m > 0.5) & (~water_nu)] = 1

    # District D6 West Gate Garrison, Outfitters' Row & Smiths' Forge Canal 2-Level Benches!
    # D6 North Gate Forecourt, #2 Barracks, #3 Huntsman & YD-G4 Bench (+75.5 m)
    d6_north_poly = [[182, 128], [280, 128], [280, 250], [198, 256], [178, 224], [180, 178]]
    d6n_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d6n_m, [poly_px_nu(d6_north_poly)], 1.0)
    d6n_s = np.clip(gaussian_filter(d6n_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d6n_s * 0.94) + 75.5 * (d6n_s * 0.94)
    surface_mat[(d6n_m > 0.5) & (~water_nu)] = 1

    # D6 South Smiths' Guild Row & #13 Warmaiden's Bench (+67.5 m -> 8 m overshot wheel head at HYD-FORGE-2!)
    d6_south_poly = [[188, 72], [234, 30], [278, 22], [282, 124], [188, 124]]
    d6s_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(d6s_m, [poly_px_nu(d6_south_poly)], 1.0)
    d6s_s = np.clip(gaussian_filter(d6s_m, sigma=2.5) * 1.15, 0.0, 1.0)
    graded_z_m[:] = graded_z_m * (1.0 - d6s_s * 0.94) + 67.5 * (d6s_s * 0.94)
    surface_mat[(d6s_m > 0.5) & (~water_nu)] = 1

    # C) North Shadow Cliff Granite Quarry Cut (Where the 215,000 m³ of wall stone was quarried!)
    quarry_poly = [[268, 472], [356, 478], [468, 514], [552, 545], [538, 492], [412, 466], [308, 452]]
    qm = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.fillPoly(qm, [poly_px_nu(quarry_poly)], 1.0)
    qs = gaussian_filter(qm, sigma=4)
    graded_z_m[:] -= qs * 7.5  # Visible stepped 7.5 m rock quarry cut!
    surface_mat[(qm > 0.5) & (~water_nu)] = 5

    # D) 40 m Cleared & Graded Defensive Glacis Strip outside main stone curtain
    outer_curtain_pts = [
        [185, 141], [176, 185], [172, 231], [198, 266], [165, 288], [207, 389],
        [229, 458], [259, 496], [354, 488], [470, 526], [568, 565], [591, 726],
        [707, 771], [798, 659], [770, 527], [789, 428], [778, 338], [745, 270],
        [714, 235], [627, 191], [616, 160], [595, 86],  [557, -9],  [497, -61],
        [465, -54], [395, -34], [308, -12], [275, 11],  [234, 28],  [182, 75],
        [176, 112],
    ]
    curt_mask = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.fillPoly(curt_mask, [poly_px_nu(outer_curtain_pts)], 255)
    glacis_outer_mask = cv2.dilate(curt_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (69, 69)))
    glacis_ring = (glacis_outer_mask > 0) & (curt_mask == 0) & (~water_nu)
    # Smooth the glacis slightly so siege attackers have zero boulders/hollows to hide behind!
    glacis_sm = gaussian_filter(graded_z_m, sigma=6.0)
    graded_z_m[glacis_ring] = 0.55 * graded_z_m[glacis_ring] + 0.45 * glacis_sm[glacis_ring]
    surface_mat[glacis_ring & (surface_mat == 0)] = 3

    # E) Excavated Ring-4 Dry Ditch (-3.8 m trough) + Timber Palisade
    # Ties cleanly into the SW outer corner of the stone Outer Bailey ([-95, 104]) and sweeps OUTSIDE
    # the Western Approach, Stables (PAD-EX1), and Southbridge Suburb—NEVER cutting through the Barbican!
    ring4_palisade_pts = [
        [-95, 104], [-104, 38], [-84, -56], [-30, -146], [58, -212],
        [165, -252], [320, -256], [475, -228], [640, -270], [820, -260],
        [930, -220], [995, -135], [885, -30], [745, 95], [665, 175],
    ]
    ditch_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(ditch_m, [poly_px_nu(ring4_palisade_pts)], False, 255, thickness=12)
    ditch_soft = gaussian_filter((ditch_m > 0).astype(np.float32), sigma=2.5)
    graded_z_m[:] -= ditch_soft * 3.8 * (~water_nu)
    surface_mat[(ditch_m > 0) & (~water_nu)] = 4

    # F) Graded SE Freight Ramp Cut + Graded ~8.4% Barbican S-Curve Switchback Approach (+24 m -> +62 m)
    se_ramp_pts = [[475, -222], [568, -208], [670, -178], [735, -128], [728, -72], [655, -42], [568, -48], [465, -54]]
    barbican_switchback_pts = [
        [-84, 82], [-34, 96], [5, 110], [26, 146], [16, 174], [-4, 200],
        [-9, 224], [18, 254], [64, 258], [104, 257], [132, 242], [136, 198], [146, 152], [185, 141]
    ]
    ramp_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(ramp_m, [poly_px_nu(se_ramp_pts)], False, 255, thickness=10)
    cv2.polylines(ramp_m, [poly_px_nu(barbican_switchback_pts)], False, 255, thickness=8)
    ramp_sm = gaussian_filter(graded_z_m, sigma=5.0)
    graded_z_m[(ramp_m > 0) & (~water_nu)] = 0.35 * graded_z_m[(ramp_m > 0) & (~water_nu)] + 0.65 * ramp_sm[(ramp_m > 0) & (~water_nu)]
    surface_mat[(ramp_m > 0) & (~water_nu)] = 6

    # --- COMPUTE EXACT CUT-AND-FILL EARTHWORK METRICS (FOR DOCUMENTARY & UE5!) ---
    delta_z = graded_z_m - raw_z_m
    cell_area_m2 = M_PER_SU ** 2
    cut_vol_m3 = float(np.sum(np.maximum(0.0, -delta_z)) * cell_area_m2)
    fill_vol_m3 = float(np.sum(np.maximum(0.0, delta_z)) * cell_area_m2)

    raw_sh, raw_slope = hillshade(raw_z_m)
    grd_sh, grd_slope = hillshade(graded_z_m)

    # Measure exact buildable area improvement INSIDE the walled bluff!
    in_bluff = curt_mask > 0
    raw_gentle_ha = round(float(np.sum((raw_slope < 15.0) & in_bluff) * cell_area_m2 / 10000.0), 1)
    grd_gentle_ha = round(float(np.sum((grd_slope < 15.0) & in_bluff) * cell_area_m2 / 10000.0), 1)
    gain_pct = round((grd_gentle_ha - raw_gentle_ha) / max(0.1, raw_gentle_ha) * 100.0, 1)

    # --- 2. EXPORT REAL UE5 / BLENDER LANDSCAPE & ASSET FILES ---
    UE5_DIR.mkdir(parents=True, exist_ok=True)
    # 16-bit PNG Heightmap (0..65535 spanning -20 m .. +240 m = 260 m vertical span!)
    z_min_ue, z_max_ue = -20.0, 240.0
    h16 = np.clip((graded_z_m - z_min_ue) / (z_max_ue - z_min_ue) * 65535.0, 0, 65535).astype(np.uint16)
    Image.fromarray(h16, mode="I;16").save(UE5_DIR / "Whiterun_L3_Graded_Heightmap_16bit.png")

    # Cut-and-Fill Earthworks RGB Raster (for both HTML Mode 2 & UE5 reference!)
    cf_rgb = np.zeros((SPAN_Y, SPAN_X, 3), dtype=np.float32)
    base_grey = (52 + 88 * np.clip((graded_z_m + 10) / 225.0, 0, 1)) * (0.45 + 0.58 * grd_sh)
    cf_rgb[..., 0] = base_grey
    cf_rgb[..., 1] = base_grey * 0.98
    cf_rgb[..., 2] = base_grey * 0.94
    cut_mag = np.clip(-delta_z / 9.0, 0.0, 1.0)
    fill_mag = np.clip(delta_z / 9.0, 0.0, 1.0)
    # Cut = vivid crimson/orange; Fill = vivid cyan/cobalt
    cf_rgb[delta_z < -0.6, 0] = 165 + 90 * cut_mag[delta_z < -0.6]
    cf_rgb[delta_z < -0.6, 1] = 68 * (1.0 - 0.6 * cut_mag[delta_z < -0.6])
    cf_rgb[delta_z < -0.6, 2] = 48 * (1.0 - 0.6 * cut_mag[delta_z < -0.6])
    cf_rgb[delta_z > 0.6, 0] = 40 * (1.0 - 0.5 * fill_mag[delta_z > 0.6])
    cf_rgb[delta_z > 0.6, 1] = 140 + 85 * fill_mag[delta_z > 0.6]
    cf_rgb[delta_z > 0.6, 2] = 195 + 60 * fill_mag[delta_z > 0.6]
    cf_rgb[water_nu] = np.array([28, 102, 146], dtype=np.float32)
    Image.fromarray(np.clip(cf_rgb, 0, 255).astype(np.uint8)).save(UE5_DIR / "Whiterun_L3_CutFill_Delta.png")

    # --- 3. RENDER ILLUSTRATED LAYER 3 RASTERS (GRADED SITE vs. RAW LAYER 1 HILL!) ---
    zn_g = np.clip((graded_z_m + 10.0) / 225.0, 0.0, 1.0)
    zn_r = np.clip((raw_z_m + 10.0) / 225.0, 0.0, 1.0)

    # A) Layer 3 Graded & Developed Architectural Site Relief (Shows actual flattened gravel pads,
    #    stone plazas, quarry rock scar, glacis & dry ditch right in the terrain shading!)
    site_rgb = np.stack([
        (114 + 78 * zn_g) * (0.44 + 0.60 * grd_sh),
        (112 + 72 * zn_g) * (0.44 + 0.60 * grd_sh),
        (94 + 58 * zn_g) * (0.44 + 0.60 * grd_sh),
    ], axis=-1)
    # Apply physical ground-material tints directly onto the sculpted DEM!
    mat_palette = {
        1: np.array([186, 174, 146], dtype=np.float32),  # Graded limestone-gravel building pad
        2: np.array([208, 200, 182], dtype=np.float32),  # Dressed stone plaza flagstones
        3: np.array([148, 144, 114], dtype=np.float32),  # Cleared 40 m defensive glacis
        4: np.array([86, 78, 64], dtype=np.float32),     # Excavated Ring-4 dry ditch earth
        5: np.array([124, 128, 134], dtype=np.float32),  # Cut granite quarry face
        6: np.array([178, 162, 130], dtype=np.float32),  # Graded SE freight ramp bench
    }
    for mid, col in mat_palette.items():
        sel = (surface_mat == mid) & (~water_nu)
        # Blend physical material tint with 3D graded hillshade so shadows pop crisply!
        shaded = col[None, :] * (0.48 + 0.62 * grd_sh[sel])[:, None]
        site_rgb[sel] = 0.22 * site_rgb[sel] + 0.78 * shaded
    site_rgb[water_nu] = np.array([40, 130, 170], dtype=np.float32)
    graded_site_png = encode_png(np.clip(site_rgb, 0, 255))

    # B) Raw Layer 1 Untouched Hill (for instant Before/After Grading comparison!)
    raw_rgb = np.stack([
        (118 + 82 * zn_r) * (0.42 + 0.62 * raw_sh),
        (114 + 76 * zn_r) * (0.42 + 0.62 * raw_sh),
        (96 + 62 * zn_r) * (0.42 + 0.62 * raw_sh),
    ], axis=-1)
    raw_rgb[water_nu] = np.array([40, 130, 170], dtype=np.float32)
    raw_hill_png = encode_png(np.clip(raw_rgb, 0, 255))

    # C) Cut-and-Fill Earthworks PNG
    cutfill_png = encode_png(np.clip(cf_rgb, 0, 255))

    # D) Dark Tactical Siege Blueprint (over the newly sculpted graded hill!)
    tact = np.stack([
        (24 + 32 * zn_g) * (0.55 + 0.55 * grd_sh),
        (31 + 38 * zn_g) * (0.55 + 0.55 * grd_sh),
        (39 + 46 * zn_g) * (0.55 + 0.55 * grd_sh),
    ], axis=-1)
    tact[water_nu] = np.array([22, 86, 124], dtype=np.float32)
    tactical_png = encode_png(np.clip(tact, 0, 255))

    contours_graded = make_contours(graded_z_m)

    def z_grd(x: float, y: float) -> float:
        ix = max(0, min(SPAN_X - 1, int(round(x - X0))))
        iy = max(0, min(SPAN_Y - 1, int(round(Y1 - y))))
        return round(float(graded_z_m[iy, ix]), 1)

    def z_raw(x: float, y: float) -> float:
        ix = max(0, min(SPAN_X - 1, int(round(x - X0))))
        iy = max(0, min(SPAN_Y - 1, int(round(Y1 - y))))
        return round(float(raw_z_m[iy, ix]), 1)

    # --- 4. ILLUSTRATED PHYSICAL ASSETS (TRUE PLANIMETRIC FOOTPRINTS, ZERO ORDINARY BUILDINGS!) ---
    plains_wind_divider_pts = [[198, 266], [277, 258], [385, 238], [484, 220], [610, 214], [627, 191]]
    cloud_citadel_wall_pts = [[568, 565], [593, 558], [682, 485], [770, 527]]
    barbican_outer_ruined = [[-95, 104], [-65, 104], [-62, 174], [-67, 233], [-30, 283], [-30, 334], [-21, 355], [63, 356], [114, 356], [165, 288], [182, 266]]
    barbican_mid_wall = [[55, 102], [55, 200], [72, 200], [72, 103]]
    # Compact inner Barbican killing-yard enclosure (hugs G1 at 42x32 m so archers saturate 100% of yard!)
    barbican_inner_wall = [[104, 104], [104, 214], [128, 224], [175, 224]]
    barbican_hoardings = [
        [[-42, 101], [-21, 113], [5, 110]],
        [[-21, 304], [-21, 346], [11, 346], [11, 365]],
        [[65, 122], [65, 186], [76, 186], [76, 207], [86, 207], [86, 145]],
        [[104, 126], [104, 208]],
        [[122, 312], [152, 289], [152, 279]],
    ]
    barbican_kill_yard = [[108, 112], [176, 112], [176, 210], [118, 210], [108, 196]]
    # Archaeological 2E Ruined Outer Bailey stone foundation stubs (zero intact houses — pure 500-yr storytelling!)
    bailey_ruins = [
        {"id": "RUIN-1", "label": "2E BARRACKS RUIN", "pts": [[-52, 268], [-22, 268], [-22, 314], [-52, 314]],
         "note": "Low 1.4 m moss-covered ashlar wall stubs of Second-Era outer bailey barracks abandoned during centuries of Imperial peace."},
        {"id": "RUIN-2", "label": "CUSTOMS WEIGH-YARD", "pts": [[-50, 146], [-18, 146], [-18, 192], [-50, 192]],
         "note": "Graded gravel muster & caravan unhitching corral where non-freight travelers dismount before the B1 Tar-Trap switchback."},
        {"id": "RUIN-3", "label": "SIEGE LIVESTOCK PEN", "pts": [[24, 294], [76, 294], [76, 336], [24, 336]],
         "note": "Walled outer bailey refuge built to hold tundra sheep & cattle herds inside stone protection during raids; patched with spruce palisades in 4E 201."},
        {"id": "RUIN-4", "label": "SIEGE-SHED PLINTH", "pts": [[42, 212], [82, 212], [82, 240], [42, 240]],
         "note": "Granite plinth overlooking the ravine viaduct—reused in 4E 201 as a hasty timber supply staging platform."},
    ]

    # Glacis outer boundary contour
    glacis_cnts, _ = cv2.findContours(glacis_outer_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    glacis_ap = cv2.approxPolyDP(max(glacis_cnts, key=cv2.contourArea), 6.0, True).reshape(-1, 2)
    glacis_outer_svg = " ".join(f"{int(p[0])},{int(p[1])}" for p in glacis_ap)

    # 6 Buttressed Battered Stone Retaining Walls (with rhythmic buttress coordinates for SVG & UE5!)
    terraces = [
        {"id": "RT-1", "name": "South Market / Lower Plains Battered Retaining Wall", "bench_z_m": 69.0, "wall_h_m": 5.5, "buttress_spacing_m": 18,
         "pts": [[205, 85], [310, 48], [415, 54], [515, 56], [585, 76]],
         "ue5_cue": "SM_WR_RetainingWall_6m (batter 1:6, stone weep-holes @ 4 m OC, buttress piers @ 18 m OC) cleanly aligned along D8/D9 South Wholesale drop!"},
        {"id": "RT-2", "name": "North Market Cold-Cellar Scarp Wall (+78.5 → +84.5 m)", "bench_z_m": 84.5, "wall_h_m": 6.0, "buttress_spacing_m": 16,
         "pts": [[215, 184], [335, 178], [442, 178], [516, 178], [592, 182]],
         "ue5_cue": "SM_WR_RetainingWall_6m supporting the +84.5 m North Guild Terrace & housing 6 arched stone Cold-Cellars, Sawdust Ice-Vaults & Fire-Engine Bays flanking the 12.8 m G5 Water-Stair!"},
        {"id": "RT-3", "name": "Plains–Wind Master Tier Wall & Firebreak", "bench_z_m": 102.0, "wall_h_m": 9.0, "buttress_spacing_m": 18,
         "pts": plains_wind_divider_pts,
         "ue5_cue": "SM_WR_DividerWall_9m: dual retaining scarp + 2.8 m crenellated curtain wall + Arch G5 Water Stair portal."},
        {"id": "RT-4", "name": "Upper Wind & Clan Estates Bench Wall", "bench_z_m": 118.5, "wall_h_m": 5.5, "buttress_spacing_m": 16,
         "pts": [[220, 365], [335, 385], [455, 415], [555, 445]],
         "ue5_cue": "SM_WR_RetainingWall_6m supporting Clan Battle-Born (#24), Temple Cloister (#15) & Cold-Cliff Chapel (#25)."},
        {"id": "RT-5", "name": "Jorrvaskr East Escarpment Cantilever Plinth", "bench_z_m": 112.0, "wall_h_m": 7.5, "buttress_spacing_m": 14,
         "pts": [[615, 265], [685, 295], [745, 345], [755, 425]],
         "ue5_cue": "SM_WR_ButtressPlinth_8m anchored into bare metamorphic bedrock under Jorrvaskr (#18) & Skyforge (#19)."},
        {"id": "RT-6", "name": "Cloud Citadel Cyclopean Undercroft Plinth", "bench_z_m": 158.0, "wall_h_m": 11.5, "buttress_spacing_m": 15,
         "pts": [[580, 585], [635, 555], [715, 545], [765, 585]],
         "ue5_cue": "SM_WR_CitadelPlinth_12m housing vaulted C1 15,000 m³ Siege Cistern + HOIST-1 timber crane socket."},
    ]

    # 9 Illustrated Stone Bastion Towers (with true diameter & roof style for UE5!)
    towers = [
        {"id": "T1", "name": "Outer Barbican Bastion", "xy": [98.6, 102.1], "diam_m": 13.0, "h_m": 15.0, "roof": "pitched_timber", "bow_r_m": 180, "treb_r_m": 0},
        {"id": "T2", "name": "West Tier Corner Bastion", "xy": [198.0, 265.8], "diam_m": 13.5, "h_m": 14.5, "roof": "open_crenel", "bow_r_m": 180, "treb_r_m": 0},
        {"id": "T3", "name": "NW Cliff Artillery Bastion", "xy": [228.8, 457.6], "diam_m": 15.0, "h_m": 16.0, "roof": "artillery_deck", "bow_r_m": 180, "treb_r_m": 280},
        {"id": "T4", "name": "SW Forge-Cliff Bastion", "xy": [275.4, 11.4], "diam_m": 13.0, "h_m": 14.0, "roof": "pitched_timber", "bow_r_m": 180, "treb_r_m": 0},
        {"id": "T5", "name": "South Freight Gatehouse Bastion", "xy": [464.6, -53.7], "diam_m": 14.5, "h_m": 15.5, "roof": "pitched_timber", "bow_r_m": 180, "treb_r_m": 0},
        {"id": "T6", "name": "East Watch / Postern Bastion", "xy": [594.9, 86.2], "diam_m": 13.0, "h_m": 14.5, "roof": "pitched_timber", "bow_r_m": 180, "treb_r_m": 0},
        {"id": "T7", "name": "Jorrvaskr Escarpment Bastion", "xy": [744.5, 270.2], "diam_m": 14.0, "h_m": 15.0, "roof": "open_crenel", "bow_r_m": 180, "treb_r_m": 0},
        {"id": "T8", "name": "Dragonsreach Citadel Keep Tower", "xy": [727.0, 695.2], "diam_m": 18.0, "h_m": 28.0, "roof": "citadel_keep", "bow_r_m": 200, "treb_r_m": 320},
        {"id": "T9", "name": "High Bridge Barbican Gatehouse", "xy": [593.1, 558.4], "diam_m": 14.0, "h_m": 16.0, "roof": "pitched_timber", "bow_r_m": 180, "treb_r_m": 0},
    ]
    for tw in towers:
        tw["z_m"] = z_grd(*tw["xy"])
        tw["ue5_cm"] = [round(tw["xy"][0] * M_PER_SU * 100), round(tw["xy"][1] * M_PER_SU * 100), round(tw["z_m"] * 100)]

    # Illustrated Gatehouses, Bridges & Barbican Structures (Physical Assets, NOT just dots!)
    bridges_and_gates = [
        {"id": "G1", "kind": "twin_gatehouse", "name": "Main West Gate & Twin Gatehouses (#1)", "xy": [185.2, 141.2], "rot": 0, "w_m": 18.0, "d_m": 12.0, "clear_m": 5.2,
         "ue5_cue": "Twin 11 m ashlar gatehouses flanking 5.2 m iron portcullis arch + murder-hole vault + paved flagstone apron."},
        {"id": "G2", "kind": "twin_gatehouse", "name": "South Freight / River Gate (Cart Gate)", "xy": [464.6, -53.7], "rot": 88, "w_m": 16.0, "d_m": 11.0, "clear_m": 4.6,
         "ue5_cue": "Activated South Bastion freight arch (4.6 m wide x 4.4 m tall clearance) for 2-ton grain, mead & timber wagons."},
        {"id": "G3", "kind": "postern", "name": "East Watch & Arkay Funeral Postern", "xy": [594.9, 86.2], "rot": -25, "w_m": 8.0, "d_m": 7.0, "clear_m": 2.4,
         "ue5_cue": "Narrow vaulted funeral & patrol postern connecting North Shadow Chapel (#25) to Extramural Barrow-Field (EX-6)."},
        {"id": "G4", "kind": "arch_gate", "name": "West Tier Freight Gate (Plains → Wind)", "xy": [277.1, 257.7], "rot": 82, "w_m": 12.0, "d_m": 8.0, "clear_m": 4.2,
         "ue5_cue": "Internal divider arch on <=7.6% ribbed granite sett ramp—only wheeled entry to Wind District."},
        {"id": "G5", "kind": "water_stair", "name": "Central Water Stair Arch (#5 → #14)", "xy": [484.4, 220.0], "rot": 90, "w_m": 16.0, "d_m": 18.0, "clear_m": 6.0,
         "ue5_cue": "Monumental 6 m granite ceremonial stair flanked by twin 14 L/s stepped stone water cascades."},
        {"id": "G6", "kind": "arch_gate", "name": "East Tier Barracks Gate (#7)", "xy": [610.1, 213.8], "rot": 85, "w_m": 10.0, "d_m": 8.0, "clear_m": 3.4,
         "ue5_cue": "Divider sally-port linking East Barracks directly to Jorrvaskr & Skyforge handcart lane."},
        {"id": "G7", "kind": "stone_bridge", "name": "Cloud Citadel High Bridge", "xy": [593.1, 558.4], "rot": -42, "w_m": 32.0, "d_m": 7.5, "clear_m": 4.2,
         "ue5_cue": "Single high stone arch bridge with 8 m removable timber draw-section spanning a 24 m drop into cascade gorge."},
        {"id": "B1", "kind": "tar_trap", "name": "Barbican Stage 1 · Human-Scale Tar-Trap Gatehouse", "xy": [5.3, 110.0], "rot": 0, "w_m": 10.5, "d_m": 8.0, "clear_m": 4.2,
         "ue5_cue": "Human-scale vaulted stone gatehouse (9 m H, 4.2 m clear arch) w/ boiling-pitch machicolation, barred drain & timber catwalk to WT-1."},
        {"id": "B1b", "kind": "flank_gate", "name": "Barbican Stage 1b · Mid-Switchback Flank Bastion", "xy": [16.0, 174.0], "rot": -72, "w_m": 11.0, "d_m": 8.5, "clear_m": 4.2,
         "ue5_cue": "Anti-Ant-Man intermediate bent-gatehouse halfway up the 8.4% switchback—keeps every meter within <90 m overlapping bowshot!"},
        {"id": "B2", "kind": "wood_bridge", "name": "Barbican Stage 2 · Stone Abutments + 6 m Burnable Trestle", "xy": [-8.8, 224.4], "rot": 86, "w_m": 18.0, "d_m": 5.5, "clear_m": 4.0,
         "ue5_cue": "Dressed stone masonry abutments flanking a 6.0 m removable/burnable oak center trestle over the side gully under enfilade fire."},
        {"id": "B3", "kind": "viaduct_drawbridge", "name": "Barbican Stage 3 · 28 m 3-Arch Viaduct + 4.5 m Drawbridge", "xy": [104.0, 257.0], "rot": 4, "w_m": 34.0, "d_m": 7.5, "clear_m": 4.2,
         "ue5_cue": "Anti-Ant-Man centerpiece: 28 m 3-arch dressed granite viaduct spanning the widened ravine + true human-scale 4.5 m twin-chain oak bascule leaf over barred water-grate pit & 4 arrow-slits!"},
        {"id": "BR-0", "kind": "stone_bridge", "name": "West Fork Stone Arch Bridge", "xy": [238.0, -148.0], "rot": -28, "w_m": 26.0, "d_m": 7.5, "clear_m": 6.0,
         "ue5_cue": "Single-arch dressed granite bridge w/ triangular upstream cutwaters carrying Stables Freight Spine over West Fork."},
        {"id": "BR-1", "kind": "stone_bridge", "name": "Twin-Arch Stone Bridge (South Creek)", "xy": [475.0, -222.0], "rot": 82, "w_m": 32.0, "d_m": 8.0, "clear_m": 6.5,
         "ue5_cue": "Heavy 2-arch masonry freight bridge rated for 3-ton grain, mead & timber drays at Customs Bar TB-S."},
        {"id": "BR-2", "kind": "stone_bridge", "name": "East Creek Timber-Haul Bridge", "xy": [888.0, -242.0], "rot": 55, "w_m": 30.0, "d_m": 7.5, "clear_m": 6.0,
         "ue5_cue": "Stone-pier heavy timber deck bridge carrying Riverwood sawlogs from BOOM-1/DOCK-1 onto the SE Freight Ramp."},
    ]
    for bg in bridges_and_gates:
        bg["z_m"] = z_grd(*bg["xy"])
        bg["ue5_cm"] = [round(bg["xy"][0] * M_PER_SU * 100), round(bg["xy"][1] * M_PER_SU * 100), round(bg["z_m"] * 100)]

    outer_watchtowers = [
        {"id": "WT-1", "xy": [-42.2, 90.6]}, {"id": "WT-2", "xy": [28.2, 125.8]},
        {"id": "WT-3", "xy": [-21.1, 303.6]}, {"id": "WT-4", "xy": [81.0, 351.1]},
    ]
    for wt in outer_watchtowers:
        wt["z_m"] = z_grd(*wt["xy"])

    # UE5 Modular Asset & Landscape Specification Manifest (so UE5 NEVER guesses!)
    ue5_spec = {
        "engine_target": "Unreal Engine 5.4+ Landscape & Modular Nanite Masonry Kit",
        "world_window_m": [SPAN_X * M_PER_SU, SPAN_Y * M_PER_SU],
        "meters_per_pixel": M_PER_SU,
        "heightmap_file": "Whiterun_L3_Graded_Heightmap_16bit.png",
        "heightmap_z_range_m": [z_min_ue, z_max_ue],
        "ue5_z_scale_formula": f"ZScale = {(z_max_ue - z_min_ue) * 100.0 / 512.0:.4f} (at 100 cm/m, 260 m total Z span)",
        "cut_fill_delta_file": "Whiterun_L3_CutFill_Delta.png",
        "earthwork_balance": {
            "total_rock_and_earth_cut_m3": round(cut_vol_m3),
            "total_retained_fill_m3": round(fill_vol_m3),
            "net_quarried_stone_surplus_m3": round(cut_vol_m3 - fill_vol_m3),
            "raw_gentle_area_in_walls_ha": raw_gentle_ha,
            "graded_gentle_area_in_walls_ha": grd_gentle_ha,
            "buildable_gain_pct": gain_pct,
        },
        "landscape_material_layers": [
            {"id": 0, "name": "M_Tundra_RawSlope", "role": "Untouched glacial till & alpine grass outside works"},
            {"id": 1, "name": "M_Graded_LimestonePad", "role": "Compacted crushed-limestone level building pads (D1–D11, ready for Layer 5/6 buildings)"},
            {"id": 2, "name": "M_Ashlar_PlazaFlags", "role": "Dressed granite flagstone plazas (Market #5, Gildergreen #14, Barbican Yard, Tiltyard)"},
            {"id": 3, "name": "M_Glacis_ClearedTurf", "role": "40 m boulder-stripped defensive glacis—zero cover for siege troops"},
            {"id": 4, "name": "M_Ditch_ExcavatedClay", "role": "3.8 m deep Ring-4 dry ditch & packed earthen berm"},
            {"id": 5, "name": "M_Quarry_CutGranite", "role": "Stepped freshly-quarried bedrock benches on North Shadow Cliff"},
            {"id": 6, "name": "M_Freight_SlagCobble", "role": "Crowned slag-metalled freight ramp & switchback surface"},
        ],
        "modular_fortification_kit": [
            {"module": "SM_WR_CurtainWall_10m", "dims_m": "10.0 L × 2.8 T × 9.5 H", "detail": "Rubble-core coursed granite ashlar, 1.4 m wall-walk, 1.1 m crenellations @ 2.2 m spacing, batter 1:10 at plinth."},
            {"module": "SM_WR_BastionTower_14m", "dims_m": "14.0 Ø × 15.0 H", "detail": "Circular stone bastion w/ splayed arrow loops, timber shingle roof cap (T1/T4/T5/T6/T9) or open artillery deck (T3/T8)."},
            {"module": "SM_WR_RetainingWall_Buttressed", "dims_m": "18.0 L × 1.8 T × 5–9 H", "detail": "1:6 battered granite retaining wall, protruding stone buttress piers @ 16–18 m OC, iron-grated frost weep-holes @ 4 m OC."},
            {"module": "SM_WR_ViaductDrawbridge_32m", "dims_m": "28 m Viaduct + 4.5 m Leaf", "detail": "Anti-Ant-Man span: 3-arch granite ravine viaduct terminating in human-scale 4.5 m twin-chain oak bascule over barred water-grate pit & 4 arrow-slits."},
            {"module": "SM_WR_OuterBailey_RuinKit", "dims_m": "0.8–2.2 m stubs + 3 m hoard", "detail": "2E mossy ashlar foundation ruins (barracks/weigh-yard/livestock pen) + cantilevered 4E 201 oak putlog hoardings capping broken walls."},
            {"module": "SM_WR_StoneArchBridge", "dims_m": "28–32 L × 7.5 W", "detail": "1–2 semicircular ashlar arches, triangular upstream ice-cutwaters, 1.1 m stone parapets (BR-0, BR-1, BR-2)."},
            {"module": "SM_WR_Ring4_Palisade_GiantBreaker", "dims_m": "3.5 H logs + 1.6 m boulders", "detail": "Sharpened spruce palisade atop earthen berm, 3.8 m dry ditch & staggered 3-ton granite giant-breaker boulders."},
        ],
        "towers": towers,
        "bridges_and_gates": bridges_and_gates,
        "terraces": terraces,
        "bailey_ruins": bailey_ruins,
        "barbican_engineering_proof": {
            "anti_antman_rule": "Scale terrain 5.54x, keep masonry heights/arches/drawbridge leaf at human 1.0x medieval physics, and multiply intermediate bays & viaduct arches.",
            "switchback_climb_m": 38.0,
            "switchback_length_m": poly_len_m(barbican_switchback_pts, closed=False),
            "switchback_avg_grade_pct": round(38.0 / max(1.0, poly_len_m(barbican_switchback_pts, closed=False)) * 100.0, 1),
            "viaduct_length_m": 28.0,
            "drawbridge_bascule_leaf_m": 4.5,
            "killing_courtyard_m": "42 x 32",
            "outer_bailey_role": "Ruined Second-Era Garrison Muster, Customs Weigh-Yard & Siege-Livestock Compound (~5.5 ha), patched with 4E 201 timber hoardings.",
        },
    }
    (UE5_DIR / "Whiterun_L3_UE5_Spec.json").write_text(json.dumps(ue5_spec, indent=2), encoding="utf-8")

    # Compute wall stats & 12 district context pads from Layer 4A
    curtain_len_m = poly_len_m(outer_curtain_pts, closed=True)
    palisade_len_m = poly_len_m(ring4_palisade_pts, closed=False)
    terrace_len_m = round(sum(poly_len_m(rt["pts"], False) for rt in terraces), 1)

    dossier = {
        "version": "4.1-layer3-graded-site-anti-antman-barbican-ue5",
        "layer": "Layer 3 v4.1 · Graded Site, Anti-Ant-Man Barbican, Illustrated Fortifications & UE5 Kit",
        "updated": "2026-12-15",
        "earthwork_metrics": ue5_spec["earthwork_balance"],
        "headline_metrics": {
            "stone_curtain_perimeter_m": curtain_len_m,
            "retaining_terrace_walls_m": terrace_len_m,
            "outer_palisade_ditch_m": palisade_len_m,
            "raw_gentle_area_in_walls_ha": raw_gentle_ha,
            "graded_gentle_area_in_walls_ha": grd_gentle_ha,
            "buildable_gain_pct": gain_pct,
            "total_cut_m3": round(cut_vol_m3),
            "total_fill_m3": round(fill_vol_m3),
            "illustrated_structures_count": len(towers) + len(bridges_and_gates) + len(outer_watchtowers),
            "ue5_exports": [
                "pipeline/urban/ue5-layer3/Whiterun_L3_Graded_Heightmap_16bit.png",
                "pipeline/urban/ue5-layer3/Whiterun_L3_CutFill_Delta.png",
                "pipeline/urban/ue5-layer3/Whiterun_L3_UE5_Spec.json",
            ],
        },
        "districts": l4a["districts"],
        "terrace_pads": terrace_pads,
        "plazas": plazas,
        "terraces": terraces,
        "towers": towers,
        "bridges_and_gates": bridges_and_gates,
        "outer_watchtowers": outer_watchtowers,
        "bailey_ruins": bailey_ruins,
        "barbican_proof": ue5_spec["barbican_engineering_proof"],
        "ue5_kit": ue5_spec["modular_fortification_kit"],
        "ue5_materials": ue5_spec["landscape_material_layers"],
        "script_assistant_cues": {
            "graded": {
                "title": "Before a Single House Stands · Sculpting a Mountain Into a City",
                "shorts_hook": "You can't build a 10,000-person city on a raw jagged hill. Watch what medieval engineers have to carve out of Whiterun BEFORE laying a single house.",
                "shorts_script": "Flip between Layer One's raw untouched hillside and Layer Three's engineered construction site—and you immediately see how medieval hill-cities were actually born. Nearly half of Whiterun's bluff was too steep to build on! So before a single tavern or house goes up, quarrymen carve six massive level limestone benches held by 2.4 kilometers of buttressed stone retaining walls, blast a seven-meter quarry shelf into the cold northern cliff, pave five stone plazas, dig a four-meter dry ditch around the suburbs, and bridge every creek in solid granite. Every single ton of rock blasted off the hillside becomes the 2.9 kilometers of city walls!",
                "doc_beat": "Real urban history starts with civil earthworks, not roofs. By physically grading our Layer 1 heightmap before adding a single residential building, Layer 3 reveals the colossal site-preparation effort required to support Whiterun's twelve functional wards. Six cut-and-fill stone benches expand gentle buildable ground inside the walls by over half, while every fortified gatehouse, stone bridge, paved plaza, and the 4-stage Western Barbican snaps into place at true architectural thickness—exporting directly as a 16-bit landscape heightmap and modular masonry kit for Unreal Engine 5.",
                "graphic_callout": "SITE PREPARATION: 6 Graded District Benches | 5 Stone Plazas | 2.90 km Illustrated Stone Curtain | 3 Masonry Bridges | Zero Buildings Yet!",
                "comment_shield": "Toggle Mode 3 ('Before vs. After Hill Grading') to compare raw Layer 1 nature straight against the sculpted Layer 3 stepped landform!",
                "discussion_prompt": "Seeing the entire stepped hill, stone plazas, buttressed retaining walls, and bridges with ZERO houses on it yet—does this finally make the 10,000-person city feel real?"
            },
            "cutfill": {
                "title": "Cut-and-Fill Engineering · How the Hill Builds Its Own Walls",
                "shorts_hook": "Where did the Nords get hundreds of thousands of tons of stone to build Whiterun's giant walls? They didn't haul it—they stood on it.",
                "shorts_script": "Look at our Cut-and-Fill engineering heatmap computed straight from Skyrim's terrain. Everywhere glowing red is rock and soil carved DOWN into the hillside—especially the stepped granite quarry on the cold north cliff and the dry ditch around the suburbs. Everywhere glowing blue is engineered rubble fill packed behind our buttressed retaining walls to level out Market Square, Wind District, and Jorrvaskr's spur. The net rock cut out of the bluff itself supplies the exact dressed granite needed to build Whiterun's 9.5-meter curtain walls and nine bastion towers!",
                "doc_beat": "Transporting 200,000 cubic meters of granite across miles of tundra would bankrupt a medieval hold. Balancing cut against fill right on the bluff solves two problems at once: flattening unbuildable 20-degree slopes into crisp architectural terraces while quarrying structural ashlar directly on site—a technique documented across medieval hill-fortresses from Carcassonne to Edinburgh.",
                "graphic_callout": "CUT-AND-FILL HEATMAP: Red = Bedrock & Earth Cut | Blue = Retained Terrace Fill | Self-Supplying Quarry Economy!",
                "comment_shield": "This exact Cut-and-Fill delta raster (Whiterun_L3_CutFill_Delta.png) is exported alongside our 16-bit UE5 Landscape Heightmap so 3D terrain matches our engineering math 1:1.",
                "discussion_prompt": "Should we leave the stepped North Cliff Quarry face visibly exposed behind the Hall of the Dead in Unreal Engine as an authentic 'how they built it' scar?"
            },
            "compare": {
                "title": "Raw Nature vs. Engineered Landform (Layer 1 → Layer 3)",
                "shorts_hook": "This is the exact moment a wild Skyrim hill turns into a medieval capital—watch the raw terrain transform.",
                "shorts_script": "On Layer One, Whiterun's hill is wild, lumpy glacial rock with almost no flat space for streets or markets. Watch what happens when we apply real cut-and-fill engineering: flat stepped benches lock in for all twelve wards, the 40-meter glacis strips away ambush hollows outside the walls, and the natural SE Windmill shoulder gets graded into a smooth 6.8-percent freight ramp!",
                "doc_beat": "Direct visual comparison between untouched Layer 1 topography and graded Layer 3 earthworks proves why real medieval cities look sculpted into their landscapes rather than pasted onto bumpy hills.",
                "graphic_callout": "BEFORE → AFTER: Raw Layer 1 Topography vs. Sculpted Layer 3 Terraces, Plazas, Glacis & Quarry",
                "comment_shield": "Notice how the outer valley contours, Forked Whiterun Creek, and the 54-meter White River stay 100% untouched—only the engineered urban terraces and earthworks are graded!",
                "discussion_prompt": "Which visual tells the story better on camera—the raw-to-graded terrain morph animation, or the red/blue Cut-and-Fill X-ray?"
            },
            "barbican": {
                "title": "Anti-Ant-Man Barbican · 3-Arch Viaduct, 4.5 m Drawbridge & Ruined Outer Bailey",
                "shorts_hook": "If you scale Skyrim's drawbridge up 5.5 times, it weighs twenty tons and snaps in half. Here's how medieval engineers actually enlarge Whiterun's front gate.",
                "shorts_script": "You NEVER Ant-Man scale a drawbridge! Real medieval oak bascule leaves max out at 4.5 meters before timber snaps under its own weight. So across Whiterun's enlarged 32-meter ravine, Nords build a 3-arch dressed granite viaduct—and keep the iconic twin-chain wooden drawbridge at a deadly, human-scale 4.5 meters right at the gatehouse head! Meanwhile, the 38-meter climb proves why the S-curve switchback is mathematically mandatory to hold an 8.4% road grade—anchored by a mid-switchback flank gate so archers never lose range—while the 5.5 hectares of crumbling outer walls become a 500-year-old Ruined Second-Era Garrison Bailey hastily capped with timber hoardings for the Civil War!",
                "doc_beat": "Applying our cornerstone rule—scale the terrain 5.54x, hold human structural spans at 1.0x, and multiply bays—transforms Whiterun's western approach from stretched game geometry into an Edinburgh-grade concentric fortress: a graded 8.4% switchback with overlapping <90 m bowshot (B1 -> B1b -> B2), a 28 m 3-arch granite viaduct terminating in a human-scale 4.5 m chain-winch drawbridge over the barred water-grate pit (B3), a compact 42x32 m Killing Courtyard hugged against G1, and a 5.5 ha ruined Second-Era Outer Bailey for muster, customs, and siege livestock.",
                "graphic_callout": "ANTI-ANT-MAN RULE: 28 m 3-Arch Viaduct + 4.5 m Oak Drawbridge | 8.4% Switchback (+38 m Climb) | 42×32 m Killing Yard | 2E Ruined Outer Bailey",
                "comment_shield": "From the western ridge camera, every nostalgic Skyrim landmark hits in 2 seconds—Tar-Trap, timber hoardings, wooden stilt towers, drawbridge pit, twin-gabled G1, and Dragonsreach—while passing real structural engineering!",
                "discussion_prompt": "Does turning the neglected area outside the gate into a 500-year-old Ruined Garrison & Siege-Livestock Bailey finally explain why Whiterun's outer walls are crumbling in 4E 201?"
            },
            "ue5": {
                "title": "Unreal Engine 5 Build Handoff · Zero Guesswork Production Kit",
                "shorts_hook": "This map isn't just a graphic—it exports a real 16-bit Unreal Engine 5 terrain heightmap and modular stone kit with zero guesswork.",
                "shorts_script": "When you jump straight into 3D without a floorplan, Unreal Engine becomes a messy guessing game. Now our Layer Three builder automatically generates three real production files: a 16-bit graded Landscape heightmap, a Cut-and-Fill material mask, and a modular Nanite masonry kit specifying exact wall heights (9.5 meters), buttress spacing (every 18 meters), gate arch clearances (4.6 to 5.2 meters), and exact centimeter coordinates for every tower and bridge!",
                "doc_beat": "Bridging 2D urban planning directly to 3D environment production eliminates wasted asset hours. Every Layer 3 fortification module, landscape material weight, and graded bench elevation is persisted in Whiterun_L3_UE5_Spec.json so Blender blockouts and UE5 Nanite assemblies inherit exact civil-engineering dimensions.",
                "graphic_callout": "UE5 PRODUCTION EXPORT: 16-Bit Graded Heightmap + Cut/Fill Mask + 6 Modular Nanite Masonry Assets + 7 Landscape Material Layers",
                "comment_shield": "Zero Skyrim game files exported—100% original procedural DEM-derived heightmaps and modular architectural specifications.",
                "discussion_prompt": "Want to see a quick behind-the-scenes Short showing this exact 16-bit heightmap imported straight into Unreal Engine 5's Landscape tool?"
            }
        }
    }

    OUT_JSON.write_text(json.dumps(dossier, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")
    print(f"Exported UE5 files in {UE5_DIR}: Heightmap 16-bit, CutFill Delta & UE5 Spec JSON")
    print(f"Earthworks: Cut={cut_vol_m3:,.0f} m3 | Fill={fill_vol_m3:,.0f} m3 | Gentle in walls: {raw_gentle_ha} -> {grd_gentle_ha} ha (+{gain_pct}%)")

    return {
        "dossier": dossier,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y, "m_per_su": M_PER_SU},
        "rasters": {"graded": graded_site_png, "raw": raw_hill_png, "cutfill": cutfill_png, "tactical": tactical_png},
        "contours": contours_graded,
        "polys": {
            "curtain": pts_svg(outer_curtain_pts),
            "divider": pts_svg(plains_wind_divider_pts),
            "citadel": pts_svg(cloud_citadel_wall_pts),
            "palisade": pts_svg(ring4_palisade_pts),
            "barbican_ruined": pts_svg(barbican_outer_ruined),
            "barbican_mid": pts_svg(barbican_mid_wall),
            "barbican_inner": pts_svg(barbican_inner_wall),
            "barbican_switchback": pts_svg(barbican_switchback_pts),
            "barbican_hoardings": [pts_svg(h) for h in barbican_hoardings],
            "barbican_kill": pts_svg(barbican_kill_yard),
            "quarry": pts_svg(quarry_poly),
            "se_ramp": pts_svg(se_ramp_pts),
            "glacis_outer": glacis_outer_svg,
        },
        "outer_curtain_pts": outer_curtain_pts,
        "ring4_palisade_pts": ring4_palisade_pts,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Layer 3 v4.0: Graded Site, Illustrated Fortifications &amp; UE5 Build Cues</title>
<style>
  :root {
    --bg: #101418;
    --panel: #171e24;
    --panel2: #1f2830;
    --border: #2e3b46;
    --ink: #eef2f0;
    --muted: #98a8b2;
    --cyan: #35d4e8;
    --accent: #f0b84a;
    --crimson: #e86452;
    --green: #58b882;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; font-size: 12.2px; }
  .app { display: grid; grid-template-columns: 306px 1fr 340px; grid-template-rows: 50px 1fr 158px; height: 100vh; width: 100vw; }

  .topbar {
    grid-column: 1 / 4; background: #0c1115; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 14px; gap: 10px;
  }
  .brand { display: flex; align-items: baseline; gap: 9px; min-width: 0; overflow: hidden; }
  .brand .tag { font-size: 10px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--accent); white-space: nowrap; }
  .brand h1 { font-size: 14.2px; font-weight: 700; color: #f7fafb; white-space: nowrap; }
  .brand .sub { font-size: 10px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar-group { display: flex; align-items: center; gap: 4px; }
  .btn {
    background: var(--panel2); color: var(--ink); border: 1px solid var(--border);
    padding: 5px 8px; border-radius: 5px; font-size: 10.4px; font-weight: 600; cursor: pointer; transition: all 0.12s; white-space: nowrap;
  }
  .btn:hover { border-color: var(--accent); color: #fff; }
  .btn.active { background: var(--accent); color: #161004; border-color: var(--accent); }
  .btn.script-btn { background: #2c2414; border-color: var(--accent); color: #ffe3a3; }
  .btn.script-btn.active { background: var(--accent); color: #171104; }

  .left, .right { background: var(--panel); overflow-y: auto; padding: 9px 11px; }
  .left { border-right: 1px solid var(--border); }
  .right { border-left: 1px solid var(--border); }
  .sec-h {
    font-size: 9.5px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--accent);
    margin: 7px 0 4px; padding-bottom: 2px; border-bottom: 1px solid var(--border);
  }
  .sec-h:first-child { margin-top: 0; }

  .mode-btn {
    width: 100%; text-align: left; padding: 4.8px 8px; margin-bottom: 3px; border-radius: 5px; cursor: pointer;
    background: var(--panel2); border: 1px solid var(--border); color: var(--ink); transition: all 0.12s;
  }
  .mode-btn:hover { border-color: #5b7080; }
  .mode-btn.active { background: #2d2415; border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
  .mode-btn.ue-mode.active { background: #162933; border-color: var(--cyan); box-shadow: inset 3px 0 0 var(--cyan); }
  .mode-btn .m-t { font-size: 10.9px; font-weight: 700; color: #f6f9fa; }
  .mode-btn .m-d { font-size: 9.2px; color: var(--muted); line-height: 1.24; margin-top: 1px; }

  .chk-row {
    display: flex; align-items: center; gap: 6px; padding: 2.6px 7px; margin-bottom: 2px;
    background: #1b242a; border: 1px solid var(--border); border-radius: 4px; cursor: pointer; font-size: 10.1px;
  }
  .chk-row input { accent-color: var(--accent); cursor: pointer; }

  .card { background: var(--panel2); border: 1px solid var(--border); border-radius: 6px; padding: 7px 9px; margin-bottom: 6px; }
  .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 3px; }
  .stat-box { background: #141c22; border: 1px solid var(--border); border-radius: 4px; padding: 4.5px 6px; }
  .stat-val { font-size: 12px; font-weight: 700; color: #f0f9fb; }
  .stat-lbl { font-size: 9.0px; color: var(--muted); margin-top: 0.5px; }

  .rtabs { display: flex; gap: 4px; margin-bottom: 7px; }
  .rtab {
    flex: 1; padding: 5.5px 5px; border-radius: 5px; border: 1px solid var(--border);
    background: var(--panel2); color: var(--muted); font-size: 10.2px; font-weight: 700; cursor: pointer; text-align: center;
  }
  .rtab.active { background: var(--cyan); color: #09181f; border-color: var(--cyan); }
  .rtab.script-tab.active { background: var(--accent); color: #1a1204; border-color: var(--accent); }
  .cue-block { background: #141b20; border: 1px solid #2b3944; border-left: 3px solid var(--accent); border-radius: 5px; padding: 6.5px 8px; margin-bottom: 6px; }
  .cue-lbl { font-size: 9.2px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin-bottom: 2.5px; }
  .cue-txt { font-size: 10.5px; color: #e2edf2; line-height: 1.4; }

  .stage { position: relative; background: #151b20; overflow: hidden; cursor: grab; user-select: none; }
  .stage:active { cursor: grabbing; }
  #mapSvg { width: 100%; height: 100%; display: block; }
  .hud-tl {
    position: absolute; top: 10px; left: 10px; max-width: calc(100% - 76px); pointer-events: none;
    background: rgba(12,17,21,0.92); border: 1px solid rgba(240,184,74,0.52);
    padding: 7px 11px; border-radius: 6px;
  }
  .hud-tl .t { font-size: 12.2px; font-weight: 700; color: #fff7e6; }
  .hud-tl .s { font-size: 10px; color: #c4d2d9; margin-top: 2px; }
  .map-legend {
    position: absolute; bottom: 52px; left: 10px; pointer-events: none;
    background: rgba(12,17,21,0.92); border: 1px solid var(--border);
    padding: 7px 10px; border-radius: 6px; font-size: 9.5px; color: #dce7ed;
  }
  .leg-row { display: flex; align-items: center; gap: 7px; margin-bottom: 2.8px; }
  .leg-row:last-child { margin-bottom: 0; }
  .leg-sw { width: 18px; height: 8px; border-radius: 2px; display: inline-block; }

  .hud-bl {
    position: absolute; bottom: 10px; left: 10px; display: flex; align-items: center; gap: 10px;
    background: rgba(12,17,21,0.90); border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
  }
  .scale-track { height: 6px; border: 1px solid #d7e4e8; border-top: none; display: flex; }
  .scale-lbls { display: flex; justify-content: space-between; font-size: 9.5px; color: #d7e4e8; margin-top: 2px; }
  .hud-br { position: absolute; bottom: 10px; right: 10px; display: flex; gap: 4px; }
  .zbtn {
    width: 28px; height: 28px; border-radius: 5px; border: 1px solid var(--border);
    background: rgba(12,17,21,0.90); color: #fff; font-size: 14px; font-weight: 700; cursor: pointer;
  }
  .zbtn:hover { border-color: var(--accent); color: var(--accent); }
  .compass {
    position: absolute; top: 10px; right: 10px; width: 42px; height: 42px; pointer-events: none;
    background: rgba(12,17,21,0.86); border: 1px solid var(--border); border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }

  /* UE5 Build Cues Full-Stage Panel (Mode 5) */
  .ue-panel {
    position: absolute; inset: 0; background: #0f151a; z-index: 20; display: none;
    overflow-y: auto; padding: 11px 15px;
  }
  .ue-panel.open { display: block; }
  .ue-grid { display: grid; grid-template-columns: 1.15fr 1fr; gap: 10px; margin-top: 8px; }
  .ue-table { width: 100%; border-collapse: collapse; font-size: 9.8px; }
  .ue-table th { text-align: left; padding: 4.5px 6px; background: #18242e; color: var(--cyan); font-size: 8.9px; text-transform: uppercase; border-bottom: 1px solid #354957; }
  .ue-table td { padding: 4px 6px; border-bottom: 1px solid #22303a; color: #d8e6ed; vertical-align: top; line-height: 1.3; }

  .bottom {
    grid-column: 1 / 4; background: #0d1216; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 306px 1fr 340px;
  }
  .bot-left { padding: 8px 11px; border-right: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }
  .bot-mid { padding: 5px 12px; display: flex; flex-direction: column; justify-content: center; }
  .bot-right { padding: 7px 11px; border-left: 1px solid var(--border); display: flex; flex-direction: column; justify-content: flex-start; gap: 4px; }

  .c-minor { fill: none; stroke: rgba(40, 38, 32, 0.20); stroke-width: 0.7; }
  .c-major { fill: none; stroke: rgba(30, 28, 22, 0.42); stroke-width: 1.1; }
  .map-lbl { font-size: 8.6px; font-weight: 800; fill: #fff9eb; paint-order: stroke; stroke: rgba(12,16,20,0.95); stroke-width: 3.3px; text-anchor: middle; pointer-events: none; }
  .pad-lbl { font-size: 8.0px; font-weight: 700; fill: #e8dec8; paint-order: stroke; stroke: rgba(16,20,24,0.88); stroke-width: 2.8px; text-anchor: middle; pointer-events: none; letter-spacing: 0.05em; }
  .node-click { cursor: pointer; }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="tag">Layer 3 v4.1</span>
      <h1>Whiterun · Graded Site, Anti-Ant-Man Barbican &amp; UE5 Kit</h1>
      <span class="sub">3-Arch Viaduct + 4.5 m Drawbridge · Ruined 2E Outer Bailey · Zero Houses</span>
    </div>
    <div class="bar-group" id="viewBar">
      <button class="btn active" data-view="bluff">Graded Bluff &amp; Walls</button>
      <button class="btn" data-view="valley">Full 12-Ward Site</button>
      <button class="btn" data-view="barbican">Western Barbican Plan</button>
      <button class="btn" data-view="south">South Bridges &amp; G2</button>
      <button class="btn script-btn" id="topScriptBtn">Script Studio</button>
    </div>
  </header>

  <aside class="left">
    <div class="sec-h">Layer 3 Physical Site Modes</div>
    <button class="mode-btn active" data-mode="graded">
      <div class="m-t">1 · Illustrated Graded Site &amp; Fortifications</div>
      <div class="m-d">Sculpted flat district pads, stone plazas, crenellated walls, roofed bastions, bridges &amp; Barbican (Zero Houses!).</div>
    </button>
    <button class="mode-btn" data-mode="cutfill">
      <div class="m-t">2 · Cut-and-Fill Earthworks &amp; Quarry Map</div>
      <div class="m-d">Exact DEM delta (Red = Rock/Soil Cut, Blue = Retained Fill) proving how the hill builds its own walls.</div>
    </button>
    <button class="mode-btn" data-mode="compare">
      <div class="m-t">3 · Raw Layer 1 Hill (Before Grading)</div>
      <div class="m-d">Flip directly between Mode 1 and Mode 3 to watch the raw bumpy mountain turn into flat stepped terraces!</div>
    </button>
    <button class="mode-btn" data-mode="barbican">
      <div class="m-t">4 · Anti-Ant-Man Concentric Barbican &amp; Bailey</div>
      <div class="m-d">28 m 3-arch viaduct + 4.5 m drawbridge, 8.4% switchback (B1/B1b/B2), compact 42×32 m Killing Yard &amp; 2E Ruined Bailey.</div>
    </button>
    <button class="mode-btn ue-mode" data-mode="ue5">
      <div class="m-t" style="color:#7ef4ff">5 · Unreal Engine 5 / Blender Build Cues</div>
      <div class="m-d">16-bit graded heightmap export, 7 landscape materials, modular Nanite masonry kit &amp; cm coordinates.</div>
    </button>

    <div class="sec-h">Illustrated Asset Layers</div>
    <label class="chk-row"><input type="checkbox" checked data-ov="pads" /> 12 Graded District Pads &amp; Stone Plazas</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="terraces" /> 6 Buttressed Battered Retaining Walls (RT-1..6)</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="walls" /> Crenellated Curtain Walls, 9 Bastions &amp; Barbican</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="bridges" /> Gatehouses (G1–G7), 3 Stone Bridges &amp; Ditch</label>
    <label class="chk-row"><input type="checkbox" data-ov="arcs" /> 180 m Longbow &amp; 320 m Trebuchet Firing Arcs</label>

    <div class="sec-h">Real Cut-and-Fill Earthworks</div>
    <div class="card">
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-val" style="color:#ff8a7a" id="kCut">—</div><div class="stat-lbl">Rock &amp; Earth Cut (m³)</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#6ef0ff" id="kFill">—</div><div class="stat-lbl">Retained Fill (m³)</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#58b882" id="kGain">—</div><div class="stat-lbl">Gentle Area in Walls</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ffd875">16-Bit PNG</div><div class="stat-lbl">UE5 Heightmap Exported</div></div>
      </div>
    </div>
  </aside>

  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="t" id="hudTitle">Layer 3 v4.0 · Illustrated Graded Site &amp; Fortifications</div>
      <div class="s" id="hudSub">True-scale illustrated walls, buttressed terraces, bridges, plazas &amp; sculpted terrain — Zero Buildings Yet</div>
    </div>
    <div class="map-legend" id="mapLegend">
      <div style="font-size:8.6px;font-weight:800;color:var(--accent);text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px">Illustrated Site &amp; Material Key</div>
      <div class="leg-row"><span class="leg-sw" style="background:#beb296;border:1px solid #fff"></span> Graded Limestone District Pad (Ready for Buildings)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#d6ceb8;border:1px solid #2b2720"></span> Dressed Stone Civic Plaza / Courtyard</div>
      <div class="leg-row"><span class="leg-sw" style="background:#e8dec8;border:1.5px solid #14171a"></span> 2.8 m Crenellated Stone Curtain + Roofed Bastions</div>
      <div class="leg-row"><span class="leg-sw" style="background:#cfa34c;border:1px solid #241908"></span> Buttressed Battered Retaining Wall (RT-1..6)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#7d828a;border:1px dashed #d6dce3"></span> North Cliff Quarry Cut (-7.5 m Bedrock Bench)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#564e40;border:1px solid #58b882"></span> Ring-4 Dry Ditch (-3.8 m) + Palisade + Giant-Breakers</div>
    </div>
    <div class="compass">
      <svg width="34" height="34" viewBox="0 0 40 40">
        <polygon points="20,4 24,20 20,17 16,20" fill="#f0b84a"/>
        <polygon points="20,36 24,20 20,23 16,20" fill="#5e707a"/>
        <text x="20" y="12" fill="#fff" font-size="7" font-weight="800" text-anchor="middle" dy="-4">N</text>
      </svg>
    </div>
    <div class="hud-bl">
      <div>
        <div class="scale-track" id="scaleTrack" style="width:120px">
          <div style="width:50%;background:#e4f0f2"></div>
          <div style="width:50%;background:#26333b"></div>
        </div>
        <div class="scale-lbls"><span>0</span><span id="scMid">100 m</span><span id="scEnd">200 m</span></div>
      </div>
      <div style="font-size:10px;color:#b2c5ce;border-left:1px solid #35444f;padding-left:8px" id="coordOut">E 0 m · N 0 m</div>
    </div>
    <div class="hud-br">
      <button class="zbtn" id="zIn">+</button>
      <button class="zbtn" id="zOut">−</button>
      <button class="zbtn" id="zReset">⟲</button>
    </div>
    <div class="ue-panel" id="uePanel"></div>
  </main>

  <aside class="right">
    <div class="rtabs">
      <button class="rtab active" id="rtabInspect">Asset &amp; UE5 Inspector</button>
      <button class="rtab script-tab" id="rtabScript">Script Assistant</button>
    </div>

    <div id="rightInspectorPane">
      <div class="card" id="inspector">
        <div style="font-size:10px;font-weight:800;color:var(--cyan);letter-spacing:0.1em;text-transform:uppercase">Physically Graded No-Building Site</div>
        <div style="font-size:13px;font-weight:700;color:#f5fbfc;margin:3px 0 4px">Sculpted Terrain + Illustrated Masonry + UE5 Export</div>
        <div style="font-size:10.4px;color:#d2dfe5;line-height:1.4">
          Unlike bare-ground overlays, this Layer 3 DEM is <b>physically cut-and-filled</b> into 9 flat district terrace pads, 5 flagstone plazas, a 7.5 m northern granite quarry, a 40 m smoothed glacis, and a 3.8 m Ring-4 dry ditch. Click ANY bastion, gatehouse, bridge, or buttressed retaining wall to inspect its <b>UE5 modular asset cue &amp; exact cm coordinates!</b>
        </div>
      </div>
      <div class="sec-h" id="rightModeH">Active Site Breakdown</div>
      <div class="card" id="modePanel"></div>
    </div>

    <div id="rightScriptPane" style="display:none"></div>
  </aside>

  <footer class="bottom">
    <div class="bot-left">
      <div>
        <div class="sec-h" style="margin-top:0">Architectural Section &amp; UE5 Kit</div>
        <div style="font-size:10.2px;color:#cfe0e6;line-height:1.38">
          Shows exact physical ground alteration: <b>40 m graded glacis</b> + <b>giant-breaker boulders</b> → <b>3.8 m dry ditch</b> → <b>9.5 m crenellated curtain</b> → <b>1:6 buttressed retaining wall</b> → <b>compacted limestone building pad</b>.
        </div>
      </div>
      <div style="font-size:9.5px;color:#7ef4ff">Exports: Whiterun_L3_Graded_Heightmap_16bit.png + UE5 Spec</div>
    </div>
    <div class="bot-mid">
      <svg id="bottomSvg" width="100%" height="146" viewBox="0 0 840 146" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
    <div class="bot-right">
      <div class="sec-h" style="margin-top:0">Unreal Engine 5 Ready Files</div>
      <div style="font-size:9.6px;color:#cfdce2;line-height:1.34">
        • <b>Heightmap:</b> <code style="color:#7ef4ff">Whiterun_L3_Graded_Heightmap_16bit.png</code> (260 m Z-span)<br/>
        • <b>Cut/Fill Mask:</b> <code style="color:#ff9c8f">Whiterun_L3_CutFill_Delta.png</code><br/>
        • <b>Asset Manifest:</b> <code style="color:#ffd875">Whiterun_L3_UE5_Spec.json</code> (cm transforms &amp; 7 landscape materials)
      </div>
    </div>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const D = DATA.dossier;
const B = DATA.bounds;
const EM = D.earthwork_metrics;
const sx = x => +(x - B.x0).toFixed(1);
const sy = y => +(B.y1 - y).toFixed(1);
const ptsStr = arr => arr.map(p => `${sx(p[0])},${sy(p[1])}`).join(' ');

document.getElementById('kCut').textContent = Math.round(EM.total_rock_and_earth_cut_m3 / 1000).toLocaleString() + 'k m³';
document.getElementById('kFill').textContent = Math.round(EM.total_retained_fill_m3 / 1000).toLocaleString() + 'k m³';
document.getElementById('kGain').textContent = `${EM.raw_gentle_area_in_walls_ha}→${EM.graded_gentle_area_in_walls_ha} ha`;

const VIEWS = {
  bluff:    { vb: [220, 60, 860, 920],   lbl: "Graded Bluff Terraces, Stone Plazas & Illustrated Fortifications" },
  valley:   { vb: [0, 0, 1500, 1420],    lbl: "Full 12-Ward Site Development (1,800 × 1,704 m)" },
  barbican: { vb: [62, 430, 525, 435],   lbl: "Anti-Ant-Man Concentric Barbican: 3-Arch Viaduct + 4.5 m Drawbridge & 2E Ruined Outer Bailey" },
  south:    { vb: [310, 690, 1080, 710], lbl: "South Freight Gate (G2), 3 Illustrated Stone Bridges & SE Ramp Cut" },
};

const MODE_INFO = {
  graded:   { title: "1 · Illustrated Graded Site & Physical Fortifications (Zero Buildings)", sub: "Sculpted flat district pads · 5 flagstone plazas · crenellated walls · roofed bastions · buttressed terraces · 3 stone bridges" },
  cutfill:  { title: "2 · Cut-and-Fill Earthworks & North Quarry Heatmap", sub: "Red = Rock & Earth Cut (-1 to -12 m) · Blue = Engineered Retained Fill (+1 to +10 m)" },
  compare:  { title: "3 · Raw Layer 1 Untouched Hill (Before Earthworks)", sub: "Toggle between Mode 1 and Mode 3 to see the exact physical site transformation!" },
  barbican: { title: "4 · Anti-Ant-Man Concentric Barbican & Ruined 2E Outer Bailey", sub: "28 m 3-arch stone viaduct + human-scale 4.5 m drawbridge · 8.4% switchback (B1→B1b→B2) · 42×32 m Killing Yard · 2E Bailey Ruins" },
  ue5:      { title: "5 · Unreal Engine 5 / Blender Production Cues & Modular Kit", sub: "16-bit graded heightmap · 7 landscape materials · 6 modular Nanite masonry specs · exact cm transforms" },
};

const state = {
  mode: 'graded',
  view: 'bluff',
  rightTab: 'inspect',
  scriptFmt: 'doc',
  vb: [...VIEWS.bluff.vb],
  ov: { pads: true, terraces: true, walls: true, bridges: true, arcs: false },
};

const params = new URLSearchParams(location.search);
if (params.get('mode') && MODE_INFO[params.get('mode')]) state.mode = params.get('mode');
if (params.get('view') && VIEWS[params.get('view')]) { state.view = params.get('view'); state.vb = [...VIEWS[state.view].vb]; }
if (params.get('tab') === 'script') state.rightTab = 'script';
if (params.get('fmt') === 'shorts') state.scriptFmt = 'shorts';
if (state.mode === 'barbican' && !params.get('view')) { state.view = 'barbican'; state.vb = [...VIEWS.barbican.vb]; }
if (state.mode === 'compare') { state.ov.pads = false; state.ov.terraces = false; state.ov.walls = false; state.ov.bridges = false; }

const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
const svg = document.getElementById('mapSvg');

function inspect(badge, title, sub, body, col = 'var(--cyan)') {
  state.rightTab = 'inspect';
  document.getElementById('inspector').innerHTML = `
    <div style="font-size:10px;font-weight:800;color:${col};letter-spacing:0.1em;text-transform:uppercase">${badge}</div>
    <div style="font-size:13px;font-weight:700;color:#fff7e6;margin:3px 0 3px">${title}</div>
    <div style="font-size:10.1px;color:var(--accent);margin-bottom:5px">${sub}</div>
    <div style="font-size:10.4px;color:#d2dfe5;line-height:1.42">${body}</div>
  `;
  renderRightPanels();
}

function drawButtresses(pts, spacingSu, parent) {
  // Draws architectural protruding stone buttress piers rhythmically along every battered retaining wall!
  for (let i = 0; i < pts.length - 1; i++) {
    const x1 = sx(pts[i][0]), y1 = sy(pts[i][1]), x2 = sx(pts[i+1][0]), y2 = sy(pts[i+1][1]);
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
    const steps = Math.max(1, Math.floor(len / spacingSu));
    const nx = -dy / len, ny = dx / len;
    for (let s = 1; s < steps; s++) {
      const f = s / steps;
      const px = x1 + dx * f, py = y1 + dy * f;
      el('line', { x1: (px - nx * 4.5).toFixed(1), y1: (py - ny * 4.5).toFixed(1), x2: (px + nx * 4.5).toFixed(1), y2: (py + ny * 4.5).toFixed(1), stroke: '#21190c', 'stroke-width': 4.8 }, parent);
      el('line', { x1: (px - nx * 3.8).toFixed(1), y1: (py - ny * 3.8).toFixed(1), x2: (px + nx * 3.8).toFixed(1), y2: (py + ny * 3.8).toFixed(1), stroke: '#e8c46b', 'stroke-width': 2.6 }, parent);
    }
  }
}

function buildMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  // Subtle directional architectural drop-shadow filter for physical walls, towers & bridges!
  const flt = el('filter', { id: 'castShadow', x: '-15%', y: '-15%', width: '140%', height: '140%' }, defs);
  el('feDropShadow', { dx: 3.2, dy: 3.8, stdDeviation: 2.2, 'flood-color': '#05080b', 'flood-opacity': 0.72 }, flt);

  el('image', { id: 'rasterImg', x: 0, y: 0, width: B.w, height: B.h, preserveAspectRatio: 'none' }, svg);

  // Subtle Graded Contours
  const gCont = el('g', {}, svg);
  DATA.contours.forEach(c => el('path', { d: c.d, class: c.major ? 'c-major' : 'c-minor' }, gCont));

  // --- 1. GRADED DISTRICT PADS, STONE PLAZAS, QUARRY BENCH & 40 m GLACIS ---
  const gPads = el('g', { id: 'ov-pads' }, svg);
  // 40 m Cleared Glacis boundary
  el('polygon', { points: DATA.polys.glacis_outer, fill: 'none', stroke: 'rgba(240,184,74,0.52)', 'stroke-width': 1.6, 'stroke-dasharray': '7 5' }, gPads);
  // North Shadow Cliff Quarry Cut Bench
  el('polygon', { points: DATA.polys.quarry, fill: 'rgba(130,138,148,0.36)', stroke: '#cfd8e0', 'stroke-width': 1.8, 'stroke-dasharray': '5 3', class: 'node-click' }, gPads)
    .addEventListener('click', () => inspect('Bedrock Quarry Cut (-7.5 m)', 'North Shadow Cliff Granite Quarry', 'Supplies on-site ashlar for 2.90 km curtain & retaining walls', 'Stepped bedrock extraction bench cut into Layer 1\'s permanently shaded north rock face—later houses the cold-trap Hall of the Dead (#25) crypt vaults!', '#cfd8e0'));
  el('text', { x: sx(405), y: sy(482), class: 'pad-lbl', fill: '#e0e9f0' }, gPads).textContent = 'NORTH QUARRY CUT (-7.5 m)';

  // Graded District Terrace Pads (subtle crisp engineering boundary + elevation label, ZERO buildings!)
  D.terrace_pads.forEach(tp => {
    const pg = el('g', { class: 'node-click' }, gPads);
    el('polygon', { points: ptsStr(tp.pts), fill: 'rgba(214,202,172,0.16)', stroke: 'rgba(240,224,186,0.55)', 'stroke-width': 1.4, 'stroke-dasharray': '4 3' }, pg);
    const cx = tp.pts.reduce((a, b) => a + b[0], 0) / tp.pts.length;
    const cy = tp.pts.reduce((a, b) => a + b[1], 0) / tp.pts.length;
    if (tp.id !== 'PAD-BAILEY') el('text', { x: sx(cx), y: sy(cy), class: 'pad-lbl' }, pg).textContent = `${tp.id} (+${tp.target_z_m}m PAD)`;
    pg.addEventListener('click', () => inspect(`Graded District Pad · ${tp.id}`, tp.name, `Graded Level +${tp.target_z_m} m · UE5 Layer: M_Graded_LimestonePad`, 'Physically flattened cut-and-fill construction bench carved directly into the Layer 3 16-bit UE5 heightmap—ready to receive Layer 5/6 burgage plots & landmarks.', '#ffd875'));
  });

  // Paved Stone Civic Plazas (Architectural flagstone paving lines!)
  D.plazas.forEach(pl => {
    const px = sx(pl.xy[0]), py = sy(pl.xy[1]);
    const pg = el('g', { class: 'node-click', transform: `translate(${px},${py})` }, gPads);
    el('circle', { r: pl.r_su, fill: '#cfc6b0', 'fill-opacity': 0.52, stroke: '#f5ecd6', 'stroke-width': 2.0 }, pg);
    el('circle', { r: pl.r_su * 0.62, fill: 'none', stroke: 'rgba(60,54,42,0.45)', 'stroke-width': 1.1, 'stroke-dasharray': '4 3' }, pg);
    if (pl.id === 'PLZ-GG') {
      el('circle', { r: 14, fill: 'rgba(53,212,232,0.42)', stroke: '#b8f7ff', 'stroke-width': 1.8 }, pg); // Empty geothermal stone basin ready for Gildergreen!
    }
    el('text', { y: pl.r_su + 11, class: 'pad-lbl', fill: '#fff5d6' }, pg).textContent = pl.name.split('(')[0].trim().toUpperCase();
    pg.addEventListener('click', () => inspect(`Paved Stone Plaza · ${pl.id}`, pl.name, `Level +${pl.z_m} m · Radius ${Math.round(pl.r_su * B.m_per_su)} m`, 'Dressed granite flagstone civic plaza graded 90% flat directly into the Layer 3 heightmap (UE5 Material: M_Ashlar_PlazaFlags).', '#f5ecd6'));
  });

  // --- 2. ILLUSTRATED BUTTRESSED BATTERED RETAINING WALLS (RT-1..6) ---
  const gTerr = el('g', { id: 'ov-terraces', filter: 'url(#castShadow)' }, svg);
  D.terraces.forEach(rt => {
    const tg = el('g', { class: 'node-click' }, gTerr);
    const p = ptsStr(rt.pts);
    // Battered stone base + top coping + rhythmic protruding buttress piers!
    el('polyline', { points: p, fill: 'none', stroke: '#241b0c', 'stroke-width': 9.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, tg);
    el('polyline', { points: p, fill: 'none', stroke: '#b8944a', 'stroke-width': 5.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, tg);
    el('polyline', { points: p, fill: 'none', stroke: '#f0d284', 'stroke-width': 2.2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, tg);
    drawButtresses(rt.pts, 18, tg);
    tg.addEventListener('click', () => inspect(`Buttressed Retaining Wall · ${rt.id}`, rt.name, `Bench +${rt.bench_z_m} m · Wall Height ${rt.wall_h_m} m · Buttresses @ ${rt.buttress_spacing_m} m OC`, `<b>UE5 Modular Asset Cue:</b> ${rt.ue5_cue}`, '#f0c251'));
  });

  // --- 3. 180 m LONGBOW & 320 m TREBUCHET FIRING ARCS (OPTIONAL OVERLAY) ---
  const gArcs = el('g', { id: 'ov-arcs' }, svg);
  D.towers.forEach(tw => {
    const tx = sx(tw.xy[0]), ty = sy(tw.xy[1]);
    if (tw.treb_r_m > 0) el('circle', { cx: tx, cy: ty, r: +(tw.treb_r_m / B.m_per_su).toFixed(1), fill: '#e86452', 'fill-opacity': 0.08, stroke: '#ff8a7a', 'stroke-width': 1.6, 'stroke-dasharray': '8 5' }, gArcs);
    el('circle', { cx: tx, cy: ty, r: +(tw.bow_r_m / B.m_per_su).toFixed(1), fill: '#35d4e8', 'fill-opacity': 0.05, stroke: '#6eeeff', 'stroke-width': 1.1, 'stroke-dasharray': '4 4' }, gArcs);
  });

  // --- 3b. RING-4 EXCAVATED DRY DITCH, PALISADE & GIANT-BREAKERS (GROUND LAYER, OUTSIDE BARBICAN & STABLES!) ---
  const gDitch = el('g', { id: 'ov-ditch' }, svg);
  el('polyline', { points: DATA.polys.palisade, fill: 'none', stroke: '#2b2419', 'stroke-width': 12.0, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gDitch);
  el('polyline', { points: DATA.polys.palisade, fill: 'none', stroke: '#5c5240', 'stroke-width': 7.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gDitch);
  el('polyline', { points: DATA.polys.palisade, fill: 'none', stroke: '#87b87a', 'stroke-width': 2.6, 'stroke-dasharray': '5 3', 'stroke-linecap': 'round' }, gDitch);
  [[-118, 24], [-100, -64], [-46, -156], [76, -230], [225, -268], [385, -250], [565, -264]].forEach(bp => {
    const bx = sx(bp[0]), by = sy(bp[1]);
    el('circle', { cx: bx, cy: by, r: 4.5, fill: '#9c9688', stroke: '#23201b', 'stroke-width': 1.2 }, gDitch);
    el('circle', { cx: bx + 8, cy: by + 4, r: 3.6, fill: '#8a8578', stroke: '#23201b', 'stroke-width': 1.1 }, gDitch);
  });

  // --- 4. ILLUSTRATED CRENELLATED STONE CURTAIN WALLS, BARBICAN, 2E BAILEY RUINS & 9 ROOFED BASTIONS ---
  const gWalls = el('g', { id: 'ov-walls', filter: 'url(#castShadow)' }, svg);

  // Graded ~8.4% S-Curve Switchback Approach Carriageway (B1 -> B1b -> B2 -> B3 Viaduct -> B5 -> G1)
  el('polyline', { points: DATA.polys.barbican_switchback, fill: 'none', stroke: '#2c251c', 'stroke-width': 9.0, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_switchback, fill: 'none', stroke: '#c7b89c', 'stroke-width': 5.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_switchback, fill: 'none', stroke: '#fff3d4', 'stroke-width': 1.2, 'stroke-dasharray': '5 4', 'stroke-linecap': 'round' }, gWalls);

  // Archaeological Second-Era Ruined Outer Bailey Stone Foundation Stubs (Zero intact houses!)
  (D.bailey_ruins || []).forEach(rn => {
    const rg = el('g', { class: 'node-click' }, gWalls);
    el('polygon', { points: ptsStr(rn.pts), fill: 'rgba(92,102,88,0.34)', stroke: '#a69d8b', 'stroke-width': 2.6, 'stroke-dasharray': '7 3' }, rg);
    const cx = rn.pts.reduce((a, b) => a + b[0], 0) / rn.pts.length;
    const cy = rn.pts.reduce((a, b) => a + b[1], 0) / rn.pts.length;
    el('text', { x: sx(cx), y: sy(cy) + 2, class: 'pad-lbl', fill: '#d6e3cc', 'font-size': 7.1 }, rg).textContent = rn.label;
    rg.addEventListener('click', () => inspect(`Ruined 2E Outer Bailey · ${rn.id}`, rn.label, 'UE5 Asset: SM_WR_OuterBailey_RuinKit (0.8–2.2 m mossy wall stubs)', rn.note, '#9df0be'));
  });

  // Western Barbican Illustrated Masonry, Compact Inner Killing Yard & Pitched Timber Hoarding Roofs
  el('polygon', { points: DATA.polys.barbican_kill, fill: 'rgba(218,206,180,0.44)', stroke: '#f0ce8c', 'stroke-width': 1.6, 'stroke-dasharray': '4 3' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_ruined, fill: 'none', stroke: '#1c1714', 'stroke-width': 7.5, 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_ruined, fill: 'none', stroke: '#b89478', 'stroke-width': 4.2, 'stroke-dasharray': '9 3', 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_mid, fill: 'none', stroke: '#1a1d20', 'stroke-width': 7.5 }, gWalls);
  el('polyline', { points: DATA.polys.barbican_mid, fill: 'none', stroke: '#d6ccb8', 'stroke-width': 4.2 }, gWalls);
  el('polyline', { points: DATA.polys.barbican_inner, fill: 'none', stroke: '#16191c', 'stroke-width': 8.2, 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_inner, fill: 'none', stroke: '#d9ceb8', 'stroke-width': 4.8, 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.barbican_inner, fill: 'none', stroke: '#fff7e6', 'stroke-width': 1.8, 'stroke-dasharray': '4 3', 'stroke-linejoin': 'round' }, gWalls);
  DATA.polys.barbican_hoardings.forEach(hp => {
    el('polyline', { points: hp, fill: 'none', stroke: '#2e1e0c', 'stroke-width': 6.8, 'stroke-linecap': 'round' }, gWalls);
    el('polyline', { points: hp, fill: 'none', stroke: '#c78c44', 'stroke-width': 4.0, 'stroke-linecap': 'round' }, gWalls);
    el('polyline', { points: hp, fill: 'none', stroke: '#f0cc84', 'stroke-width': 1.1, 'stroke-linecap': 'round' }, gWalls);
  });

  // Primary 2.8 m Stone Curtain Wall (Dark Base + Stone Wall-Walk + Crisp White Merlon Crenellations!)
  el('polygon', { points: DATA.polys.curtain, fill: 'none', stroke: '#16191c', 'stroke-width': 11.2, 'stroke-linejoin': 'round' }, gWalls);
  el('polygon', { points: DATA.polys.curtain, fill: 'none', stroke: '#c4baa6', 'stroke-width': 6.6, 'stroke-linejoin': 'round' }, gWalls);
  el('polygon', { points: DATA.polys.curtain, fill: 'none', stroke: '#faf4e6', 'stroke-width': 2.6, 'stroke-dasharray': '4 3', 'stroke-linejoin': 'round' }, gWalls);

  // Internal Plains-Wind Divider Wall & Cloud Citadel Wall (also crenellated!)
  el('polyline', { points: DATA.polys.divider, fill: 'none', stroke: '#16191c', 'stroke-width': 9.2 }, gWalls);
  el('polyline', { points: DATA.polys.divider, fill: 'none', stroke: '#c9bfa8', 'stroke-width': 5.2 }, gWalls);
  el('polyline', { points: DATA.polys.divider, fill: 'none', stroke: '#fff7e6', 'stroke-width': 2.0, 'stroke-dasharray': '4 3' }, gWalls);
  el('polyline', { points: DATA.polys.citadel, fill: 'none', stroke: '#16191c', 'stroke-width': 9.0 }, gWalls);
  el('polyline', { points: DATA.polys.citadel, fill: 'none', stroke: '#d9b5a6', 'stroke-width': 5.0 }, gWalls);
  el('polyline', { points: DATA.polys.citadel, fill: 'none', stroke: '#fff2ed', 'stroke-width': 2.0, 'stroke-dasharray': '4 3' }, gWalls);

  // 4 Illustrated Timber Stilt Watchtowers (WT-1..4) in Western Barbican
  D.outer_watchtowers.forEach(wt => {
    const wx = sx(wt.xy[0]), wy = sy(wt.xy[1]);
    const g = el('g', { class: 'node-click', transform: `translate(${wx},${wy})` }, gWalls);
    el('rect', { x: -7.5, y: -7.5, width: 15, height: 15, rx: 1.5, fill: '#7d5a32', stroke: '#f0cc84', 'stroke-width': 1.6 }, g);
    el('line', { x1: -7.5, y1: -7.5, x2: 7.5, y2: 7.5, stroke: '#3d2810', 'stroke-width': 1.2 }, g);
    el('line', { x1: 7.5, y1: -7.5, x2: -7.5, y2: 7.5, stroke: '#3d2810', 'stroke-width': 1.2 }, g);
    el('text', { y: -11, class: 'map-lbl', fill: '#ffe099', 'font-size': 7.8 }, g).textContent = wt.id;
  });

  // 9 Illustrated True-Scale Stone Bastion Towers (Architectural circular stone rings + conical roofs / artillery decks!)
  D.towers.forEach(tw => {
    const tx = sx(tw.xy[0]), ty = sy(tw.xy[1]);
    const r = (tw.diam_m / 2.0) / B.m_per_su + 4.0;
    const g = el('g', { class: 'node-click', transform: `translate(${tx},${ty})` }, gWalls);
    el('circle', { r: r + 2.2, fill: '#181c20' }, g);
    el('circle', { r: r, fill: '#cfc6b4', stroke: '#faf4e6', 'stroke-width': 2.0, 'stroke-dasharray': '4 2.5' }, g);
    if (tw.roof === 'pitched_timber' || tw.roof === 'citadel_keep') {
      el('circle', { r: r * 0.72, fill: tw.roof === 'citadel_keep' ? '#7a4438' : '#6e573e', stroke: '#e8d4b0', 'stroke-width': 1.3 }, g);
      el('circle', { r: 2.2, fill: '#f5e6c8' }, g);
    } else if (tw.roof === 'artillery_deck') {
      el('circle', { r: r * 0.75, fill: '#52493d', stroke: '#ff9c8f', 'stroke-width': 1.4 }, g);
      el('line', { x1: -5, y1: 0, x2: 5, y2: 0, stroke: '#ff9c8f', 'stroke-width': 1.8 }, g);
    } else {
      el('circle', { r: r * 0.68, fill: '#9c9484', stroke: '#2c2922', 'stroke-width': 1.2 }, g);
    }
    el('text', { y: r + 11, class: 'map-lbl', fill: '#fff5de' }, g).textContent = `${tw.id} (${tw.h_m}m)`;
    g.addEventListener('click', () => inspect(`Illustrated Bastion · ${tw.id}`, tw.name, `Diameter ${tw.diam_m} m · Height ${tw.h_m} m · Ground +${tw.z_m} m · UE5 (cm): [${tw.ue5_cm.join(', ')}]`, `<b>Roof Type:</b> ${tw.roof.replace('_',' ')}<br/><b>Firing Arc:</b> ${tw.bow_r_m} m longbow${tw.treb_r_m ? ` + ${tw.treb_r_m} m summit trebuchet` : ''}.<br/><b>UE5 Asset:</b> SM_WR_BastionTower_14m`, '#ffd875'));
  });

  // --- 5. ILLUSTRATED GATEHOUSES, VIADUCT/DRAWBRIDGE & 3 STONE ARCH BRIDGES (DRAWN PROUD ON TOP!) ---
  const gBr = el('g', { id: 'ov-bridges' }, svg);

  const gBrSh = el('g', { filter: 'url(#castShadow)' }, gBr);
  D.bridges_and_gates.forEach(bg => {
    const bx = sx(bg.xy[0]), by = sy(bg.xy[1]);
    const w = bg.w_m / B.m_per_su, d = bg.d_m / B.m_per_su;
    const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gBrSh);
    const rg = el('g', { transform: `rotate(${bg.rot})` }, g);

    if (bg.kind === 'twin_gatehouse') {
      el('rect', { x: -d/2, y: -w/2, width: d, height: w, rx: 1.5, fill: '#cfc6b4', stroke: '#1b1d20', 'stroke-width': 1.6 }, rg);
      el('rect', { x: -d/2 - 1, y: -w/2 - 1, width: d + 2, height: w * 0.34, rx: 2, fill: '#6e5842', stroke: '#f0e2c8', 'stroke-width': 1.4 }, rg);
      el('rect', { x: -d/2 - 1, y: w * 0.16, width: d + 2, height: w * 0.34, rx: 2, fill: '#6e5842', stroke: '#f0e2c8', 'stroke-width': 1.4 }, rg);
      el('line', { x1: -d/2, y1: 0, x2: d/2, y2: 0, stroke: '#1c1814', 'stroke-width': 1.6, 'stroke-dasharray': '2 2' }, rg);
    } else if (bg.kind === 'stone_bridge') {
      el('rect', { x: -w/2, y: -d/2, width: w, height: d, fill: '#d6ccb8', stroke: '#1a1d20', 'stroke-width': 1.8 }, rg);
      el('line', { x1: -w/2, y1: -d/2, x2: w/2, y2: -d/2, stroke: '#f5eedc', 'stroke-width': 2.6 }, rg);
      el('line', { x1: -w/2, y1: d/2, x2: w/2, y2: d/2, stroke: '#f5eedc', 'stroke-width': 2.6 }, rg);
      el('polygon', { points: `0,${-d/2-5} -4,${-d/2} 4,${-d/2}`, fill: '#b8b09e', stroke: '#1a1d20', 'stroke-width': 1.1 }, rg);
    } else if (bg.kind === 'viaduct_drawbridge') {
      // ANTI-ANT-MAN CENTERPIECE: 28 m 3-arch stone viaduct (left 78%) + human-scale 4.5 m oak bascule drawbridge over moat pit (right 22%)!
      const viaW = w * 0.76, pitW = w * 0.24;
      // 3-arch dressed stone viaduct deck + stone parapets + 2 upstream cutwater piers!
      el('rect', { x: -w/2, y: -d/2, width: viaW, height: d, fill: '#d6ccb8', stroke: '#1a1d20', 'stroke-width': 1.7 }, rg);
      el('line', { x1: -w/2, y1: -d/2, x2: -w/2 + viaW, y2: -d/2, stroke: '#fff7e6', 'stroke-width': 2.4 }, rg);
      el('line', { x1: -w/2, y1: d/2, x2: -w/2 + viaW, y2: d/2, stroke: '#fff7e6', 'stroke-width': 2.4 }, rg);
      [-w/2 + viaW * 0.33, -w/2 + viaW * 0.67].forEach(px => {
        el('polygon', { points: `${px},${-d/2-4.5} ${px-3.2},${-d/2} ${px+3.2},${-d/2}`, fill: '#b8b09e', stroke: '#1a1d20', 'stroke-width': 1.0 }, rg);
      });
      // Human-scale 4.5 m chain-winch oak bascule leaf over blue stone-lined moat pit at east gatehouse head!
      const pitX = -w/2 + viaW;
      el('rect', { x: pitX, y: -d/2 - 2.2, width: pitW + 2, height: d + 4.4, fill: '#1e5b7a', stroke: '#e8dec8', 'stroke-width': 1.8 }, rg);
      el('rect', { x: pitX + 1.2, y: -d/2 + 0.8, width: pitW - 1.2, height: d - 1.6, fill: '#c28844', stroke: '#ffe4ad', 'stroke-width': 1.4 }, rg);
      for (let px = pitX + 2.8; px < pitX + pitW - 1; px += 2.2) el('line', { x1: px, y1: -d/2+0.8, x2: px, y2: d/2-0.8, stroke: '#593b18', 'stroke-width': 0.8 }, rg);
    } else if (bg.kind === 'wood_bridge') {
      // Stone abutments at both ends flanking a 6 m burnable oak trestle span in the middle!
      el('rect', { x: -w/2, y: -d/2, width: w * 0.30, height: d, fill: '#d6ccb8', stroke: '#1a1d20', 'stroke-width': 1.4 }, rg);
      el('rect', { x: w/2 - w * 0.30, y: -d/2, width: w * 0.30, height: d, fill: '#d6ccb8', stroke: '#1a1d20', 'stroke-width': 1.4 }, rg);
      el('rect', { x: -w * 0.20, y: -d/2 + 0.5, width: w * 0.40, height: d - 1, fill: '#b57b3c', stroke: '#ffe0a8', 'stroke-width': 1.4 }, rg);
      for (let px = -w * 0.16; px < w * 0.18; px += 2.4) el('line', { x1: px, y1: -d/2+0.5, x2: px, y2: d/2-0.5, stroke: '#4d3214', 'stroke-width': 0.9 }, rg);
    } else if (bg.kind === 'flank_gate') {
      // Intermediate bent-gatehouse & flank bastion on the switchback!
      el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 1.5, fill: '#cfc6b4', stroke: '#1a1d20', 'stroke-width': 1.6 }, rg);
      el('rect', { x: -w/2, y: -d/2, width: w * 0.45, height: d, rx: 1.5, fill: '#6e5842', stroke: '#f0e2c8', 'stroke-width': 1.3 }, rg);
      el('line', { x1: 1, y1: -d/2, x2: 1, y2: d/2, stroke: '#1a1612', 'stroke-width': 2.0, 'stroke-dasharray': '2 2' }, rg);
    } else if (bg.kind === 'water_stair') {
      el('rect', { x: -w/2, y: -d/2, width: w, height: d, fill: '#d6ccb8', stroke: '#1d2226', 'stroke-width': 1.6 }, rg);
      for (let sxp = -w/2 + 3; sxp < w/2 - 2; sxp += 3.0) el('line', { x1: sxp, y1: -d/2+2, x2: sxp, y2: d/2-2, stroke: '#575248', 'stroke-width': 0.9 }, rg);
      el('line', { x1: -w/2, y1: -d/2+1.5, x2: w/2, y2: -d/2+1.5, stroke: '#35d4e8', 'stroke-width': 2.6 }, rg);
      el('line', { x1: -w/2, y1: d/2-1.5, x2: w/2, y2: d/2-1.5, stroke: '#35d4e8', 'stroke-width': 2.6 }, rg);
    } else {
      el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 1.5, fill: '#b8ae9c', stroke: '#1a1d20', 'stroke-width': 1.6 }, rg);
      el('line', { x1: -w/2+2, y1: 0, x2: w/2-2, y2: 0, stroke: '#2b241c', 'stroke-width': 2.2 }, rg);
    }

    const lblY = (bg.id === 'G2' || bg.id === 'BR-0' || bg.id === 'BR-1') ? 19 : -12;
    const lblTxt = bg.id === 'B3' ? 'B3 (28m VIADUCT + 4.5m DRAW)' : bg.id;
    el('text', { y: lblY, class: 'map-lbl', fill: (bg.kind === 'stone_bridge' || bg.kind === 'viaduct_drawbridge') ? '#8ff7ff' : '#ffe8a8' }, g).textContent = lblTxt;
    g.addEventListener('click', () => inspect(`Illustrated Asset · ${bg.id}`, bg.name, `Elevation +${bg.z_m} m · Clear Span ${bg.clear_m} m · UE5 (cm): [${bg.ue5_cm.join(', ')}]`, `<b>UE5 Build Cue:</b> ${bg.ue5_cue}`, '#7ef4ff'));
  });

  renderBottomDiagram();
  syncUI();
}

function renderUE5Panel() {
  const box = document.getElementById('uePanel');
  if (state.mode !== 'ue5') { box.classList.remove('open'); return; }
  box.classList.add('open');
  const kitRows = D.ue5_kit.map(k => `<tr><td><b style="color:#7ef4ff">${k.module}</b></td><td style="font-family:Consolas,monospace;color:#ffd875">${k.dims_m}</td><td>${k.detail}</td></tr>`).join('');
  const matRows = D.ue5_materials.map(m => `<tr><td style="font-family:Consolas,monospace;color:#9df0be">${m.id} · ${m.name}</td><td>${m.role}</td></tr>`).join('');
  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--border);padding-bottom:6px;margin-bottom:8px">
      <h2 style="font-size:14.5px;color:#e8faff">Unreal Engine 5 / Blender Layer 3 Build Handoff (Zero-Guesswork Site Kit)</h2>
      <span style="font-size:10px;color:var(--accent);font-weight:700">Exported to pipeline/urban/ue5-layer3/</span>
    </div>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-bottom:9px">
      <div class="stat-box"><div class="stat-val" style="color:#7ef4ff">1,800 × 1,704 m</div><div class="stat-lbl">UE5 Landscape Span (1.20 m/px)</div></div>
      <div class="stat-box"><div class="stat-val" style="color:#ffd875">-20 m .. +240 m</div><div class="stat-lbl">16-Bit Heightmap Z-Range (260 m)</div></div>
      <div class="stat-box"><div class="stat-val" style="color:#ff8a7a">${Math.round(EM.total_rock_and_earth_cut_m3).toLocaleString()} m³</div><div class="stat-lbl">Computed Bedrock &amp; Earth Cut</div></div>
      <div class="stat-box"><div class="stat-val" style="color:#58b882">${EM.raw_gentle_area_in_walls_ha} → ${EM.graded_gentle_area_in_walls_ha} ha</div><div class="stat-lbl">Gentle Area (+${EM.buildable_gain_pct}% Gain)</div></div>
    </div>
    <div class="ue-grid">
      <div>
        <div class="sec-h" style="margin-top:0;color:var(--cyan)">6 Modular Nanite Fortification &amp; Earthwork Assets</div>
        <table class="ue-table"><thead><tr><th>UE5 Static Mesh Module</th><th>Exact Dimensions</th><th>Architectural &amp; Structural Cue</th></tr></thead><tbody>${kitRows}</tbody></table>
      </div>
      <div>
        <div class="sec-h" style="margin-top:0;color:var(--green)">7 UE5 Landscape Material Layers (Baked From Graded DEM)</div>
        <table class="ue-table"><thead><tr><th>Landscape Layer</th><th>Physical Ground Treatment</th></tr></thead><tbody>${matRows}</tbody></table>
        <div class="card" style="margin-top:8px;background:#142029;border-color:#2e4a5c">
          <div style="font-size:9.8px;font-weight:800;color:#7ef4ff;text-transform:uppercase;margin-bottom:3px">Ready-to-Import UE5 Export Files</div>
          <div style="font-size:10px;color:#d6e7f0;line-height:1.45;font-family:Consolas,monospace">
            1. Whiterun_L3_Graded_Heightmap_16bit.png<br/>
            2. Whiterun_L3_CutFill_Delta.png<br/>
            3. Whiterun_L3_UE5_Spec.json (Exact cm transforms for all 9 bastions, 13 gates/bridges &amp; 6 buttressed retaining walls!)
          </div>
        </div>
      </div>
    </div>
  `;
}

function renderBottomDiagram() {
  const bsvg = document.getElementById('bottomSvg');
  if (state.mode === 'barbican' || state.view === 'barbican') {
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="146" rx="4" fill="#13191f" stroke="#28353f"/>
      <!-- Ravine bedrock & water culvert -->
      <polygon points="8,140 8,108 110,124 385,124 440,128 485,84 832,84 832,140" fill="#3a4249"/>
      <rect x="112" y="114" width="330" height="14" fill="#216a8c"/>
      <text x="240" y="137" fill="#7ef4ff" font-size="8.2" font-weight="800" text-anchor="middle">WESTERN RAVINE STREAM &amp; BARRED IRON WATER-GRATE CULVERT</text>
      <!-- 28 m 3-Arch Dressed Stone Viaduct (Anti-Ant-Man Span!) -->
      <path d="M 38 72 L 352 72 L 352 118 L 328 118 A 34 34 0 0 0 260 118 L 238 118 A 34 34 0 0 0 170 118 L 148 118 A 34 34 0 0 0 80 118 L 38 118 Z" fill="#b8ae9c" stroke="#f5eedc" stroke-width="1.6"/>
      <text x="195" y="61" fill="#fff5de" font-size="9.0" font-weight="800" text-anchor="middle">28 m 3-ARCH STONE VIADUCT (SPANS 5.54× RAVINE)</text>
      <!-- Human-Scale 4.5 m Twin-Chain Oak Bascule Drawbridge over Stone Pit -->
      <rect x="352" y="72" width="76" height="8" fill="#c28844" stroke="#ffe4ad" stroke-width="1.4"/>
      <line x1="364" y1="72" x2="430" y2="36" stroke="#ffd875" stroke-width="1.6" stroke-dasharray="3 2"/>
      <line x1="414" y1="72" x2="430" y2="36" stroke="#ffd875" stroke-width="1.6" stroke-dasharray="3 2"/>
      <text x="348" y="24" fill="#ffd875" font-size="8.4" font-weight="800" text-anchor="middle">4.5 m OAK LEAF (NO ANT-MAN!)</text>
      <!-- B3 Drawbridge Gatehouse w/ 4 Arrow-Slits -->
      <rect x="428" y="24" width="54" height="62" fill="#cfc6b4" stroke="#faf4e6" stroke-width="1.6"/>
      <rect x="440" y="42" width="4" height="14" fill="#13191f"/><rect x="454" y="42" width="4" height="14" fill="#13191f"/><rect x="468" y="42" width="4" height="14" fill="#13191f"/>
      <text x="455" y="15" fill="#8ff7ff" font-size="8.2" font-weight="800" text-anchor="middle">B3 GATE + SLITS</text>
      <!-- Compact 42 m Flagstone Killing Courtyard + 4E 201 Timber Hoarding -->
      <rect x="482" y="78" width="218" height="8" fill="#d6ceb8" stroke="#fff7e6" stroke-width="1.1"/>
      <rect x="556" y="34" width="66" height="14" fill="#9c6b32" stroke="#f0cc84" stroke-width="1.3"/>
      <text x="591" y="69" fill="#ffd875" font-size="8.0" font-weight="800" text-anchor="middle">42×32 m KILLING YARD (100% CROSSFIRE)</text>
      <text x="589" y="26" fill="#f0cc84" font-size="7.8" font-weight="800" text-anchor="middle">4E 201 HOARDING</text>
      <!-- G1 Twin Gatehouses (+62 m) -->
      <polygon points="700,84 700,18 784,18 784,84" fill="#cfc6b4" stroke="#faf4e6" stroke-width="1.8"/>
      <polygon points="698,18 716,6 734,18" fill="#6e5842" stroke="#f0e2c8" stroke-width="1.2"/>
      <polygon points="750,18 768,6 786,18" fill="#6e5842" stroke="#f0e2c8" stroke-width="1.2"/>
      <rect x="728" y="48" width="28" height="36" rx="12" fill="#212830" stroke="#ffd875"/>
      <text x="742" y="103" fill="#fff5de" font-size="8.8" font-weight="800" text-anchor="middle">G1 TWIN GATE (+62 m)</text>
      <text x="742" y="116" fill="#9df0be" font-size="7.8" text-anchor="middle">8.4% S-Switchback (+38 m rise)</text>
    `;
    return;
  }
  bsvg.innerHTML = `
    <rect x="0" y="0" width="840" height="146" rx="4" fill="#13191f" stroke="#28353f"/>
    <!-- Raw Layer 1 Unmodified Hill dashed ghost line! -->
    <path d="M 8 106 L 190 96 L 340 84 L 510 56 L 832 32" fill="none" stroke="#ff7a66" stroke-width="1.6" stroke-dasharray="5 3"/>
    <text x="695" y="25" fill="#ff9c8f" font-size="8.4" font-weight="800" text-anchor="middle">DASHED RED = RAW LAYER 1 STEEP SLOPE (CUT &amp; FILLED!)</text>
    <!-- Physically Graded Layer 3 Stepped Profile -->
    <polygon points="8,140 8,108 185,104 230,126 275,104 365,92 485,92 508,52 832,52 832,140" fill="#3a4249"/>
    <polygon points="8,108 185,104 230,126 275,104 365,92 485,92 508,52 832,52 832,62 515,62 490,102 275,112 230,132 185,112 8,116" fill="#6e634e" fill-opacity="0.72"/>
    <line x1="16" y1="88" x2="175" y2="88" stroke="#f0b84a" stroke-width="1.4" stroke-dasharray="4 3"/>
    <text x="95" y="81" fill="#ffd875" font-size="8.5" font-weight="800" text-anchor="middle">40 m GRADED GLACIS</text>
    <circle cx="155" cy="100" r="5.5" fill="#969082" stroke="#e3dbc8"/>
    <circle cx="169" cy="100" r="4.5" fill="#969082" stroke="#e3dbc8"/>
    <text x="230" y="114" fill="#8ff7ff" font-size="8.2" font-weight="800" text-anchor="middle">DRY DITCH (-3.8m)</text>
    <!-- 9.5m Crenellated Curtain Wall -->
    <polygon points="308,100 318,32 354,32 354,42 368,42 368,92" fill="#b8ae9c" stroke="#faf4e6" stroke-width="1.8"/>
    <rect x="318" y="21" width="12" height="12" fill="#d6ccb8" stroke="#fff"/>
    <text x="342" y="14" fill="#fff5de" font-size="8.8" font-weight="800" text-anchor="middle">9.5 m CURTAIN (2.8 m)</text>
    <line x1="376" y1="84" x2="478" y2="84" stroke="#35d4e8" stroke-width="1.5"/>
    <text x="427" y="76" fill="#7ef4ff" font-size="8.4" font-weight="800" text-anchor="middle">6 m POMERIUM LANE</text>
    <!-- Buttressed Battered Retaining Wall -->
    <polygon points="484,92 500,40 520,40 520,92" fill="#b8944a" stroke="#f5d98c" stroke-width="1.8"/>
    <circle cx="496" cy="74" r="2.4" fill="#35d4e8"/><circle cx="498" cy="62" r="2.4" fill="#35d4e8"/>
    <text x="676" y="70" fill="#ffd875" font-size="9.0" font-weight="800" text-anchor="middle">GRADED LIMESTONE DISTRICT PAD (ZERO BUILDINGS YET)</text>
    <text x="676" y="88" fill="#9df0be" font-size="8.4" font-weight="800" text-anchor="middle">UE5: M_Graded_LimestonePad · 1:6 Buttress Piers @ 18 m OC</text>
    <text x="676" y="102" fill="#c2d2da" font-size="7.9" text-anchor="middle">Cut bedrock on upper slope balances retained fill behind wall</text>
  `;
}

function buildCueSheetMarkdown() {
  const cues = D.script_assistant_cues || {};
  let md = `# Tamriel Expanded · Whiterun Layer 3 v4.0 Graded Site & UE5 Cue Sheet\n\n`;
  for (const [k, c] of Object.entries(cues)) {
    md += `### [${k.toUpperCase()}] ${c.title}\n- **3-Second Hook:** ${c.shorts_hook}\n- **9:16 Short Script:** ${c.shorts_script}\n- **16:9 Doc Beat:** ${c.doc_beat}\n- **Editor Graphic:** ${c.graphic_callout}\n- **Fan Shield:** ${c.comment_shield}\n- **Discussion Prompt:** ${c.discussion_prompt}\n\n`;
  }
  return md;
}

function renderScriptAssistant() {
  const pane = document.getElementById('rightScriptPane');
  const c = (D.script_assistant_cues || {})[state.mode] || D.script_assistant_cues.graded;
  const isShorts = state.scriptFmt === 'shorts';
  pane.innerHTML = `
    <div style="display:flex;gap:4px;margin-bottom:7px">
      <button class="btn ${!isShorts ? 'active' : ''}" id="fmtDoc" style="flex:1">16:9 Documentary</button>
      <button class="btn ${isShorts ? 'active' : ''}" id="fmtShorts" style="flex:1">9:16 Viral Short</button>
    </div>
    <div style="font-size:12.2px;font-weight:800;color:#fff6de;margin-bottom:6px">${c.title}</div>
    <div class="cue-block" style="border-left-color:#ff7d47"><div class="cue-lbl" style="color:#ff9c70">3-Second Hook</div><div class="cue-txt">“${c.shorts_hook}”</div></div>
    <div class="cue-block" style="border-left-color:var(--cyan)"><div class="cue-lbl" style="color:var(--cyan)">${isShorts ? '60-Second Short Narration' : 'Documentary Voiceover Beat'}</div><div class="cue-txt">${isShorts ? c.shorts_script : c.doc_beat}</div></div>
    <div class="cue-block" style="border-left-color:#f5cb5c"><div class="cue-lbl" style="color:#f5cb5c">Editor Graphic Cue</div><div class="cue-txt" style="font-family:Consolas,monospace;font-size:9.7px;color:#fff0bd">${c.graphic_callout}</div></div>
    <div class="cue-block" style="border-left-color:#58b882"><div class="cue-lbl" style="color:#7de0a5">Fan-Overlay Shield</div><div class="cue-txt">${c.comment_shield}</div></div>
    <div class="cue-block" style="border-left-color:#e06cc2"><div class="cue-lbl" style="color:#f5a6e0">Discussion Cue</div><div class="cue-txt">“${c.discussion_prompt}”</div></div>
    <div style="display:flex;gap:5px;margin-top:6px">
      <button class="btn" id="btnCopyBeat" style="flex:1">Copy Beat</button>
      <button class="btn script-btn" id="btnExportMD" style="flex:1">Export All (.md)</button>
    </div>
  `;
  document.getElementById('fmtDoc').addEventListener('click', () => { state.scriptFmt = 'doc'; renderScriptAssistant(); });
  document.getElementById('fmtShorts').addEventListener('click', () => { state.scriptFmt = 'shorts'; renderScriptAssistant(); });
  document.getElementById('btnCopyBeat').addEventListener('click', () => {
    const txt = `${c.title}\n\nHOOK: ${c.shorts_hook}\n\nNARRATION:\n${isShorts ? c.shorts_script : c.doc_beat}\n\nGRAPHIC: ${c.graphic_callout}`;
    if (navigator.clipboard) navigator.clipboard.writeText(txt);
    const btn = document.getElementById('btnCopyBeat'); btn.textContent = 'Copied!'; setTimeout(() => { btn.textContent = 'Copy Beat'; }, 1400);
  });
  document.getElementById('btnExportMD').addEventListener('click', () => {
    const blob = new Blob([buildCueSheetMarkdown()], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'Whiterun-Layer3-v4-UE5-Cue-Sheet.md'; a.click();
  });
}

function renderRightPanels() {
  const isScript = state.rightTab === 'script';
  document.getElementById('rightInspectorPane').style.display = isScript ? 'none' : 'block';
  document.getElementById('rightScriptPane').style.display = isScript ? 'block' : 'none';
  document.getElementById('rtabInspect').classList.toggle('active', !isScript);
  document.getElementById('rtabScript').classList.toggle('active', isScript);
  document.getElementById('topScriptBtn').classList.toggle('active', isScript);
  if (isScript) { renderScriptAssistant(); return; }

  const mp = document.getElementById('modePanel');
  const mh = document.getElementById('rightModeH');
  if (state.mode === 'cutfill') {
    mh.textContent = 'Computed DEM Earthworks & 9 Graded Pads';
    mp.innerHTML = D.terrace_pads.map(tp => `
      <div style="margin-bottom:4.5px;padding-bottom:3.5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.3px;font-weight:700;color:#ffd875"><span>${tp.id} · ${tp.name.split('(')[0]}</span><span>+${tp.target_z_m} m</span></div>
      </div>
    `).join('');
  } else {
    mh.textContent = 'Illustrated Physical Assets (Zero Buildings Yet)';
    mp.innerHTML = D.ue5_kit.map(k => `
      <div style="margin-bottom:5.5px;padding-bottom:4.5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.3px;font-weight:700;color:#7ef4ff"><span>${k.module}</span><span style="color:#ffd875">${k.dims_m}</span></div>
        <div style="font-size:9.4px;color:#c2d2da;margin-top:1px;line-height:1.3">${k.detail}</div>
      </div>
    `).join('');
  }
}

function updateViewBox() {
  svg.setAttribute('viewBox', state.vb.join(' '));
  const rect = svg.getBoundingClientRect();
  if (rect.width > 0) {
    const mPerPx = (state.vb[2] / rect.width) * B.m_per_su;
    const niceM = [50, 100, 200, 250, 500].find(v => v >= mPerPx * 95) || 500;
    document.getElementById('scaleTrack').style.width = Math.max(60, Math.min(180, Math.round(niceM / mPerPx))) + 'px';
    document.getElementById('scMid').textContent = (niceM / 2) + ' m';
    document.getElementById('scEnd').textContent = niceM + ' m';
  }
}

function syncUI() {
  const img = document.getElementById('rasterImg');
  if (img) {
    if (state.mode === 'cutfill') img.setAttribute('href', DATA.rasters.cutfill);
    else if (state.mode === 'compare') img.setAttribute('href', DATA.rasters.raw);
    else img.setAttribute('href', DATA.rasters.graded);
  }
  const leg = document.getElementById('mapLegend');
  if (state.mode === 'cutfill') {
    leg.innerHTML = `
      <div style="font-size:8.6px;font-weight:800;color:#ff8a7a;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px">DEM Cut-and-Fill Heatmap</div>
      <div class="leg-row"><span class="leg-sw" style="background:#e84a38"></span> Rock &amp; Earth Cut (-1 to -12 m)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#38a8e8"></span> Engineered Retained Fill (+1 to +10 m)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#7d828a"></span> Unmodified Natural Slope (0 m)</div>
    `;
  } else {
    leg.innerHTML = `
      <div style="font-size:8.6px;font-weight:800;color:var(--accent);text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px">Illustrated Site &amp; Material Key</div>
      <div class="leg-row"><span class="leg-sw" style="background:#beb296;border:1px solid #fff"></span> Graded Limestone District Pad (Ready for Buildings)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#d6ceb8;border:1px solid #2b2720"></span> Dressed Stone Civic Plaza / Courtyard</div>
      <div class="leg-row"><span class="leg-sw" style="background:#e8dec8;border:1.5px solid #14171a"></span> 2.8 m Crenellated Stone Curtain + Roofed Bastions</div>
      <div class="leg-row"><span class="leg-sw" style="background:#cfa34c;border:1px solid #241908"></span> Buttressed Battered Retaining Wall (RT-1..6)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#7d828a;border:1px dashed #d6dce3"></span> North Cliff Quarry Cut (-7.5 m Bedrock Bench)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#564e40;border:1px solid #58b882"></span> Ring-4 Dry Ditch (-3.8 m) + Palisade + Giant-Breakers</div>
    `;
  }

  for (const [k, on] of Object.entries(state.ov)) {
    const g = document.getElementById('ov-' + k);
    if (g) g.style.display = on ? 'inline' : 'none';
    if (k === 'bridges') { const gd = document.getElementById('ov-ditch'); if (gd) gd.style.display = on ? 'inline' : 'none'; }
    const cb = document.querySelector(`input[data-ov="${k}"]`);
    if (cb) cb.checked = on;
  }
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));

  const mi = MODE_INFO[state.mode];
  document.getElementById('hudTitle').textContent = `Layer 3 v4.1 · ${mi.title}`;
  document.getElementById('hudSub').textContent = `${mi.sub} · ${VIEWS[state.view].lbl}`;

  renderBottomDiagram();
  renderUE5Panel();
  renderRightPanels();
  updateViewBox();
}

document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => {
  state.mode = b.dataset.mode;
  if (state.mode === 'compare') { state.ov.pads = false; state.ov.terraces = false; state.ov.walls = false; state.ov.bridges = false; }
  else { state.ov.pads = (state.mode !== 'cutfill'); state.ov.terraces = true; state.ov.walls = true; state.ov.bridges = true; }
  if (state.mode === 'barbican') { state.view = 'barbican'; state.vb = [...VIEWS.barbican.vb]; }
  if (state.mode === 'graded' || state.mode === 'cutfill') { state.view = 'bluff'; state.vb = [...VIEWS.bluff.vb]; }
  syncUI();
}));
document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.addEventListener('click', () => { state.view = b.dataset.view; state.vb = [...VIEWS[state.view].vb]; syncUI(); }));
document.querySelectorAll('input[data-ov]').forEach(cb => cb.addEventListener('change', () => { state.ov[cb.dataset.ov] = cb.checked; syncUI(); }));
document.getElementById('rtabInspect').addEventListener('click', () => { state.rightTab = 'inspect'; syncUI(); });
document.getElementById('rtabScript').addEventListener('click', () => { state.rightTab = 'script'; syncUI(); });
document.getElementById('topScriptBtn').addEventListener('click', () => { state.rightTab = state.rightTab === 'script' ? 'inspect' : 'script'; syncUI(); });

const stage = document.getElementById('stage');
let drag = false, lx = 0, ly = 0;
stage.addEventListener('mousedown', e => { drag = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('mouseup', () => drag = false);
window.addEventListener('mousemove', e => {
  const rect = svg.getBoundingClientRect();
  const fx = (e.clientX - rect.left) / rect.width, fy = (e.clientY - rect.top) / rect.height;
  if (fx >= 0 && fx <= 1 && fy >= 0 && fy <= 1) {
    const suX = state.vb[0] + fx * state.vb[2] + B.x0, suY = B.y1 - (state.vb[1] + fy * state.vb[3]);
    document.getElementById('coordOut').textContent = `E ${(suX * B.m_per_su).toFixed(0)} m · N ${(suY * B.m_per_su).toFixed(0)} m`;
  }
  if (!drag) return;
  state.vb[0] -= (e.clientX - lx) * (state.vb[2] / rect.width);
  state.vb[1] -= (e.clientY - ly) * (state.vb[3] / rect.height);
  lx = e.clientX; ly = e.clientY; updateViewBox();
});
stage.addEventListener('wheel', e => {
  e.preventDefault();
  const k = e.deltaY > 0 ? 1.14 : 0.88, rect = svg.getBoundingClientRect();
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

buildMap();
</script>
</body>
</html>
"""


def main() -> None:
    data = build_layer3()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
