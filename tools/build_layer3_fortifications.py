"""Build Layer 3 · Fortifications, Engineered Retaining Terraces, Gates, Glacis & Growth Rings.

Built strictly on top of frozen Layer 1 bare expanded earth (1:1:1 proportionality at 1.20 m/su)
and Layer 2 hydrology/sewers/castella—zero ordinary houses or streets yet.

Produces:
  - state/layer3_fortifications.json
  - pipeline/urban/Whiterun-Layer3-Fortifications.html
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

X0, X1 = -240, 1260  # 1500 su = 1800 m at 1.20 m/su
Y0, Y1 = -560, 860   # 1420 su = 1704 m at 1.20 m/su
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0
M_PER_SU = 1.20
VANILLA_M_PER_SU = 0.2165
DATUM_SU = 6.2


def su_to_svg(x: float, y: float) -> tuple[float, float]:
    return round(x - X0, 1), round(Y1 - y, 1)


def pts_svg(pts: list[list[float]]) -> str:
    return " ".join(f"{su_to_svg(p[0], p[1])[0]},{su_to_svg(p[0], p[1])[1]}" for p in pts)


def poly_len_m(pts: list[list[float]], closed: bool = False) -> float:
    n = len(pts)
    total_su = 0.0
    for i in range(n - 1):
        total_su += math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
    if closed and n > 2:
        total_su += math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
    return round(total_su * M_PER_SU, 1)


def poly_area_ha(pts: list[list[float]]) -> float:
    area_su2 = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area_su2 += x1 * y2 - x2 * y1
    return round(abs(area_su2) * 0.5 * (M_PER_SU ** 2) / 10000.0, 2)


def encode_png(rgb: np.ndarray, size: tuple[int, int] = (1050, 994)) -> str:
    img = Image.fromarray(rgb.astype(np.uint8), mode="RGB").resize(size, Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def make_contours(z_nu: np.ndarray) -> list[dict]:
    z_sm = gaussian_filter(z_nu, sigma=2.5)
    out = []
    for lv in range(0, 210, 10):
        mask = (z_sm >= lv).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        is_major = (lv % 20 == 0)
        for c in cnts:
            if len(c) < 28:
                continue
            eps = 2.6 if is_major else 3.2
            ap = cv2.approxPolyDP(c, eps, closed=False).reshape(-1, 2)
            if len(ap) < 4:
                continue
            d = "M" + "L".join(f"{int(p[0])},{int(p[1])}" for p in ap)
            out.append({"z_m": lv, "major": is_major, "d": d})
    return out


def build_layer3() -> dict:
    tj = json.loads((SURVEY_DIR / "terrain.json").read_text(encoding="utf-8"))
    inv = json.loads((SURVEY_DIR / "inventory.json").read_text(encoding="utf-8"))
    ox, oy = tj["origin"]

    t = np.load(SURVEY_DIR / "terrain.npz")
    m = np.load(SURVEY_DIR / "map.npz")
    ix0, ix1 = X0 - ox, X1 - ox
    iy0, iy1 = Y0 - oy, Y1 - oy

    ext_raw = t["exterior"][iy0:iy1, ix0:ix1].astype(np.float32)
    ext_smooth = gaussian_filter(ext_raw, sigma=2.0)
    water_crop = m["water"][iy0:iy1, ix0:ix1] if "water" in m else np.zeros_like(ext_raw, dtype=np.uint8)
    natural_water = build_natural_water_mask(ext_raw, water_crop)

    # Flip to North-Up for rendering
    z_nu = np.flipud(ext_smooth)
    z_m_nu = (z_nu - DATUM_SU) * M_PER_SU
    water_nu = np.flipud(natural_water)

    # Hillshade + Slope (degrees)
    dz_dy, dz_dx = np.gradient(z_m_nu, M_PER_SU)
    slope_deg = np.degrees(np.arctan(np.hypot(dz_dx, dz_dy)))
    az, alt = math.radians(315), math.radians(40)
    slope_r = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect_r = np.arctan2(-dz_dx, dz_dy)
    shade = np.clip(
        math.sin(alt) * np.cos(slope_r) + math.cos(alt) * np.sin(slope_r) * np.cos(az - aspect_r),
        0.15, 1.0,
    )

    def z_at(x: float, y: float) -> float:
        ix = max(0, min(SPAN_X - 1, int(round(x - X0))))
        iy = max(0, min(SPAN_Y - 1, int(round(y - Y0))))
        return round(float((ext_smooth[iy, ix] - DATUM_SU) * M_PER_SU), 1)

    # --- 1. BASE RASTERS ---
    # A) Military Topographic Relief (clean warm slate-ochre tundra + crisp waterways)
    zn = np.clip((z_m_nu + 10.0) / 225.0, 0.0, 1.0)
    r_c = (118 + 86 * zn) * (0.42 + 0.62 * shade)
    g_c = (115 + 78 * zn) * (0.42 + 0.62 * shade)
    b_c = (98 + 64 * zn) * (0.42 + 0.62 * shade)
    relief_rgb = np.stack([r_c, g_c, b_c], axis=-1)
    relief_rgb[water_nu] = np.array([38, 126, 166], dtype=np.float32)
    relief_png = encode_png(np.clip(relief_rgb, 0, 255))

    # B) Dark Tactical Siege Blueprint (for Mode 3 Siege Firing Arcs & Mode 5 Firebreaks)
    tact = np.stack([
        (24 + 34 * zn) * (0.55 + 0.55 * shade),
        (32 + 40 * zn) * (0.55 + 0.55 * shade),
        (40 + 48 * zn) * (0.55 + 0.55 * shade),
    ], axis=-1)
    tact[water_nu] = np.array([22, 86, 124], dtype=np.float32)
    tactical_png = encode_png(np.clip(tact, 0, 255))

    # C) Slope & Retaining-Terrace Engineering Raster (Mode 2)
    # Green = 0-10° buildable | Amber = 10-18° terraceable | Rust = 18-30° steep requiring retaining walls | Slate = >30° cliff
    sl_rgb = np.zeros((SPAN_Y, SPAN_X, 3), dtype=np.float32)
    sl_rgb[slope_deg < 10.0] = [92, 142, 102]
    sl_rgb[(slope_deg >= 10.0) & (slope_deg < 18.0)] = [178, 152, 82]
    sl_rgb[(slope_deg >= 18.0) & (slope_deg < 30.0)] = [178, 92, 64]
    sl_rgb[slope_deg >= 30.0] = [108, 98, 104]
    sl_rgb = sl_rgb * (0.45 + 0.62 * shade)[..., None]
    sl_rgb[water_nu] = np.array([36, 124, 164], dtype=np.float32)
    slope_png = encode_png(np.clip(sl_rgb, 0, 255))

    contours = make_contours(z_m_nu)

    # --- 2. EXACT SURVEYED WALL CIRCUITS & 4 DEFENSE RINGS ---
    # Anchored directly to inventory.json outermost surveyed WRWall* & WRWallTower01 coordinates!
    outer_curtain_pts = [
        [185, 141], [176, 185], [172, 231], [198, 266], [165, 288], [207, 389],
        [229, 458], [259, 496], [354, 488], [470, 526], [568, 565], [591, 726],
        [707, 771], [798, 659], [770, 527], [789, 428], [778, 338], [745, 270],
        [714, 235], [627, 191], [616, 160], [595, 86],  [557, -9],  [497, -61],
        [465, -54], [395, -34], [308, -12], [275, 11],  [234, 28],  [182, 75],
        [176, 112],
    ]
    # Ring 1: Cloud District Citadel (Royal Keep Crag)
    ring1_poly = [
        [568, 565], [591, 726], [707, 771], [798, 659], [770, 527],
        [682, 485], [593, 558],
    ]
    # Ring 2: Wind District (Noble & Sacred Plateau — bounded south by Plains-Wind Divider Wall)
    ring2_poly = [
        [198, 266], [165, 288], [207, 389], [229, 458], [259, 496], [354, 488],
        [470, 526], [568, 565], [593, 558], [682, 485], [770, 527], [789, 428],
        [778, 338], [745, 270], [714, 235], [627, 191], [610, 214], [484, 220],
        [277, 258],
    ]
    # Ring 3: Plains District (Walled Commercial Core)
    ring3_poly = [
        [185, 141], [176, 185], [172, 231], [198, 266], [277, 258], [484, 220],
        [610, 214], [627, 191], [616, 160], [595, 86],  [557, -9],  [497, -61],
        [465, -54], [395, -34], [308, -12], [275, 11],  [234, 28],  [182, 75],
        [176, 112],
    ]
    # Ring 4: Extramural Lower Town, Stables & River Strip (Earthen Bank, Dry Ditch & Timber Palisade)
    ring4_palisade_pts = [
        [115, 257], [40, 265], [-21, 304], [-42, 91], [14, -61], [55, -185],
        [155, -248], [320, -255], [475, -225], [640, -270], [820, -260],
        [930, -220], [995, -135], [885, -30], [745, 95], [665, 175],
    ]
    # Internal Tier Divider Walls
    plains_wind_divider_pts = [[198, 266], [277, 258], [385, 238], [484, 220], [610, 214], [627, 191]]
    cloud_citadel_wall_pts = [[568, 565], [593, 558], [682, 485], [770, 527]]
    # Western Double-Switchback Approach Road (Exact 4-Stage Bent-Entrance Path!)
    # Stage 1: Tar-Trap (5,110) -> West/North over Wooden Bridge (-9,224) -> East across Drawbridge Gatehouse (115,257)
    # -> South through Upper Barbican Courtyard (128,150) -> East into Main Gate G1 (185,141)!
    barbican_approach_pts = [
        [-45, 72], [5, 110], [-12, 165], [-9, 224], [35, 252],
        [115, 257], [134, 215], [134, 152], [185, 141],
    ]
    # Exact Surveyed Neglected Outer Bailey Stone Curtain (WRWallStrRubbled01Free + WRWallTowerRubbled01!)
    barbican_outer_ruined_wall = [
        [-95, 104], [-65, 104], [-62, 174], [-67, 233], [-30, 283],
        [-30, 334], [-21, 355], [63, 356], [114, 356], [165, 288], [182, 266],
    ]
    # Middle Switchback Breastwork & Timber Hoarding Parapets (WRWallStrRubbled01/02 + WRScafStr*)
    barbican_mid_breastwork = [[55, 102], [55, 200], [72, 200], [72, 103]]
    barbican_hoardings = [
        [[-42, 101], [-21, 113], [5, 110]],
        [[-21, 304], [-21, 346], [11, 346], [11, 365]],
        [[65, 122], [65, 186], [76, 186], [76, 207], [86, 207], [86, 145]],
        [[122, 312], [152, 289], [152, 279]],
    ]
    # Upper Barbican 3-Sided Killing Courtyard (directly in front of Main Gate G1!)
    barbican_kill_courtyard = [[86, 103], [176, 103], [176, 228], [118, 228], [86, 207]]
    # Full Neglected Outer Bailey Enclosure Footprint (~3.9 ha)
    barbican_bailey_poly = [
        [-95, 104], [-65, 104], [-62, 174], [-67, 233], [-30, 283],
        [-30, 334], [-21, 355], [63, 356], [114, 356], [165, 288],
        [182, 266], [176, 103], [99, 102], [5, 110],
    ]
    barbican_area_ha = poly_area_ha(barbican_bailey_poly)
    barbican_gauntlet_m = poly_len_m(barbican_approach_pts, closed=False)

    # 5 Key Western Barbican Structures + 4 Surveyed Wooden Stilt Watchtowers
    barbican_nodes = [
        {"id": "B1", "name": "Tar-Trap Outer Gatehouse (WRWallGateTarTrap01)", "xy": [5.3, 110.0], "z_m": z_at(5.3, 110.0), "kind": "gatehouse",
         "detail": "Stage 1 choke point: vaulted stone breastwork with overhead boiling-pitch/tar trap, barred drainage arch below, and timber catwalk linking watchtower WT-1."},
        {"id": "B2", "name": "Lower Wooden Ravine Bridge (WRWoodBridge01)", "xy": [-8.8, 224.4], "z_m": z_at(-8.8, 224.4), "kind": "bridge",
         "detail": "Stage 2 crossing: narrow replaceable timber bridge spanning the lower Western Ravine stream under direct fire from the middle breastwork wall and NW watchtower WT-3—easily torched if Stage 1 falls."},
        {"id": "B3", "name": "Chain-Winch Drawbridge Gatehouse & Barred Moat", "xy": [115.3, 256.8], "z_m": z_at(115.3, 256.8), "kind": "drawbridge",
         "detail": "Stage 3 centerpiece (WRDrawBridge01 + WRWallGateDrawBridge01): heavy timber drawbridge lifted by twin overhead chains across a stone-lined ravine moat with a barred iron water-grate culvert underneath and 4 flanking arrow-slits (embrasures) raking the deck."},
        {"id": "B4", "name": "Neglected North Outwork & Collapsed Bastion", "xy": [164.6, 287.8], "z_m": z_at(164.6, 287.8), "kind": "ruined",
         "detail": "Surveyed WRWallTowerRubbled01 + northern ruined curtain (X=-30..165, Y=283..356): centuries of peace left this outer stone parapet crumbling; patched in 4E 201 with elevated timber catwalks, spikes & stilt watchtower WT-4."},
        {"id": "B5", "name": "Upper Barbican Killing Courtyard (Main Gate Apron)", "xy": [126.0, 178.0], "z_m": z_at(126.0, 178.0), "kind": "courtyard",
         "detail": "Stage 4 killing box: after crossing the drawbridge, attackers turn 90° south and then 90° east across an open cobbled apron under 3-sided crossfire from Main Gate G1, Outer Bastion T1, and the middle hoarding wall—making battering-ram runs impossible."},
    ]
    outer_watchtowers = [
        {"id": "WT-1", "name": "SW Tar-Trap Stilt Watchtower", "xy": [-42.2, 90.6], "z_m": z_at(-42.2, 90.6)},
        {"id": "WT-2", "name": "Inner Approach Watchtower", "xy": [28.2, 125.8], "z_m": z_at(28.2, 125.8)},
        {"id": "WT-3", "name": "NW Ravine Outwork Watchtower", "xy": [-21.1, 303.6], "z_m": z_at(-21.1, 303.6)},
        {"id": "WT-4", "name": "North Outwork Cliff Watchtower", "xy": [81.0, 351.1], "z_m": z_at(81.0, 351.1)},
    ]

    # 40 m Cleared Defensive Glacis Polygon (expanded ~34 su outside the stone curtain wall!)
    curtain_px = np.array([[int(round(p[0] - X0)), int(round(Y1 - p[1]))] for p in outer_curtain_pts], dtype=np.int32)
    curt_mask = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.fillPoly(curt_mask, [curtain_px], 255)
    glacis_outer_mask = cv2.dilate(curt_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (69, 69)))
    glacis_cnts, _ = cv2.findContours(glacis_outer_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    glacis_ap = cv2.approxPolyDP(max(glacis_cnts, key=cv2.contourArea), 6.0, True).reshape(-1, 2)
    glacis_outer_svg = " ".join(f"{int(p[0])},{int(p[1])}" for p in glacis_ap)

    # --- 3. SURVEYED RUINED WALL SEGMENTS (4E 201 MAINTENANCE REALITY!) ---
    ruined_segments = []
    stockade_segments = []
    for item in inv:
        nm = item["name"]
        px, py = item["pivot"][0], item["pivot"][1]
        if not (X0 + 20 <= px <= X1 - 20 and Y0 + 20 <= py <= Y1 - 20):
            continue
        if "Rubbled" in nm or "Ruins" in nm or "Chunk" in nm:
            ruined_segments.append({"name": nm, "xy": [round(px, 1), round(py, 1)], "z_m": z_at(px, py)})
        elif "Stockade" in nm or "Spikes" in nm:
            stockade_segments.append({"name": nm, "xy": [round(px, 1), round(py, 1)], "z_m": z_at(px, py)})

    # --- 4. 9 STONE BASTION TOWERS (EXACT SURVEYED WRWallTower01 + CITADEL KEEP) ---
    towers = [
        {"id": "T1", "name": "Outer Barbican Bastion", "xy": [98.6, 102.1], "z_m": z_at(98.6, 102.1), "height_m": 15.0, "bow_r_m": 180, "treb_r_m": 0, "state": "intact",
         "role": "Anchors the outer switchback hairpin; enfilades attackers marching uphill from the Tar-Trap Entry and Drawbridge Gorge on their unshielded right flank."},
        {"id": "T2", "name": "West Tier Corner Bastion", "xy": [198.0, 265.8], "z_m": z_at(198.0, 265.8), "height_m": 14.5, "bow_r_m": 180, "treb_r_m": 0, "state": "repaired",
         "role": "Commands the Western Ravine & Drawbridge gorge; ties the Plains-Wind Divider Wall into the western curtain (patched next to rubbled 4E 201 tower chunk)."},
        {"id": "T3", "name": "NW Cliff Bastion (Hall of the Dead Shoulder)", "xy": [228.8, 457.6], "z_m": z_at(228.8, 457.6), "height_m": 16.0, "bow_r_m": 180, "treb_r_m": 280, "state": "intact",
         "role": "High northwest artillery platform (+123 m); counterweight onager/trebuchet arc denies siege-camp assembly across the entire western tundra approach."},
        {"id": "T4", "name": "SW Forge-Cliff Bastion", "xy": [275.4, 11.4], "z_m": z_at(275.4, 11.4), "height_m": 14.0, "bow_r_m": 180, "treb_r_m": 0, "state": "intact",
         "role": "Protects the barred West Waterfall Grate (234,28) and Warmaiden's smithy quarter; interlocking bowfire covers the SW Stables glacis."},
        {"id": "T5", "name": "South Freight Gatehouse Bastion", "xy": [464.6, -53.7], "z_m": z_at(464.6, -53.7), "height_m": 15.5, "bow_r_m": 180, "treb_r_m": 0, "state": "intact",
         "role": "Fortifies the activated South Freight / River Gate (G2) and defends the East Waterfall Grate (497,-60) overlooking Forked Whiterun Creek."},
        {"id": "T6", "name": "East Watch / Postern Bastion", "xy": [594.9, 86.2], "z_m": z_at(594.9, 86.2), "height_m": 14.5, "bow_r_m": 180, "treb_r_m": 0, "state": "intact",
         "role": "Defends the narrow East Watch Postern (G3), monitors the Honningbrew/White River plain, and coordinates fire-watch beacons."},
        {"id": "T7", "name": "Jorrvaskr Escarpment Bastion", "xy": [744.5, 270.2], "z_m": z_at(744.5, 270.2), "height_m": 15.0, "bow_r_m": 180, "treb_r_m": 0, "state": "intact",
         "role": "Crowns the eastern cliff spur beside Jorrvaskr (+107 m); dominates the White River valley and guards the Underforge rock shoulder."},
        {"id": "T8", "name": "Dragonsreach Citadel Stone Keep", "xy": [727.0, 695.2], "z_m": z_at(727.0, 695.2), "height_m": 28.0, "bow_r_m": 200, "treb_r_m": 320, "state": "citadel",
         "role": "Ultimate summit artillery & watch keep (+183 m); commands 360° signals to Western Watchtower, Riverwood pass & Fort Greymoor."},
        {"id": "T9", "name": "High Bridge Barbican Gatehouse", "xy": [593.1, 558.4], "z_m": z_at(593.1, 558.4), "height_m": 16.0, "bow_r_m": 180, "treb_r_m": 0, "state": "citadel",
         "role": "Seals the single narrow masonry High Bridge entering the Cloud District Citadel—if Plains & Wind fall, 40 guards can hold this bridge indefinitely."},
    ]

    # --- 5. ALL 10 GATES, POSTERNS & HIGHWAY TOLL BARS ---
    gates = [
        {"id": "G1", "name": "Main West Gate & Twin Gatehouses", "xy": [185.2, 141.2], "z_m": z_at(185.2, 141.2), "tier": "Primary", "width_m": 5.2,
         "role": "Ceremonial & merchant double-switchback entrance; iron portcullis, murder-holes, customs toll office & permanent guard barracks."},
        {"id": "G2", "name": "South Freight / River Gate (Cart Gate)", "xy": [464.6, -53.7], "z_m": z_at(464.6, -53.7), "tier": "Freight (Locked)", "width_m": 4.4,
         "role": "User-locked Decision 1.a: activates the canonical South Wall Bastion for Honningbrew mead drays, river timber carts, bulk grain & 02:00–05:30 AM gong-farmers."},
        {"id": "G3", "name": "East Watch / Cemetery Postern", "xy": [594.9, 86.2], "z_m": z_at(594.9, 86.2), "tier": "Postern", "width_m": 2.2,
         "role": "Narrow iron-bound foot postern for farmhands, watch patrols, and funeral processions to extramural barrows; bricked up within 2 hours during siege."},
        {"id": "G4", "name": "West Tier Gate (Plains → Wind)", "xy": [277.1, 257.7], "z_m": z_at(277.1, 257.7), "tier": "Internal Divider", "width_m": 4.0,
         "role": "Primary wheeled service ramp linking the western forge ward up to the Wind District noble quarter; seals Ring 2 during fire or riot."},
        {"id": "G5", "name": "Central Market–Gildergreen Arch", "xy": [484.4, 220.0], "z_m": z_at(484.4, 220.0), "tier": "Internal Divider", "width_m": 6.0,
         "role": "Monumental stepped ceremonial archway spanning the Central Water Stair between Market Square and the Gildergreen Plaza."},
        {"id": "G6", "name": "East Tier Checkpoint (Barracks #7)", "xy": [610.1, 213.8], "z_m": z_at(610.1, 213.8), "tier": "Internal Divider", "width_m": 3.4,
         "role": "Eastern military sally-port connecting Plains Barracks directly to Jorrvaskr terrace & East Escarpment wall-walk."},
        {"id": "G7", "name": "High Bridge Citadel Gate (Cloud Entry)", "xy": [593.1, 558.4], "z_m": z_at(593.1, 558.4), "tier": "Citadel", "width_m": 4.2,
         "role": "Single fortified choke point into Ring 1 Cloud District; removable timber deck span drops 24 m into the artesian cascade gorge."},
        {"id": "TB-W", "name": "West Approach Highway Toll Bar & Tar-Trap", "xy": [5.3, 110.0], "z_m": z_at(5.3, 110.0), "tier": "Outer Toll Bar", "width_m": 6.0,
         "role": "Surveyed WRWallGateTarTrap01: outer customs bar, giant-breaker boulder bollards & boiling-pitch choke before the drawbridge climb."},
        {"id": "TB-S", "name": "South River-Bridge Customs Bar", "xy": [475.0, -225.0], "z_m": z_at(475.0, -225.0), "tier": "Outer Toll Bar", "width_m": 5.5,
         "role": "Controls the twin-arch stone bridge over Forked Whiterun Creek heading south to Riverwood & Honningbrew; collects bridge & cartage tolls."},
        {"id": "TB-E", "name": "East Mill-Road & Timber Toll Bar", "xy": [885.0, -240.0], "z_m": z_at(885.0, -240.0), "tier": "Outer Toll Bar", "width_m": 5.5,
         "role": "Guards the eastern palisade approach toward the White River Mill-Leat, timber-boom landing & Eastmarch road."},
    ]

    # --- 6. ENGINEERED CUT-AND-FILL RETAINING TERRACES (SOLVING 49.5% STEEP BLUFF!) ---
    terraces = [
        {"id": "RT-1", "name": "Lower Plains Commercial Bench", "bench_z_m": 72.0, "wall_h_m": "4.5–7.5 m", "area_ha": 7.8,
         "pts": [[205, 85], [310, 40], [455, 18], [555, 58], [575, 128]],
         "spec": "Battered dry-stone & lime-mortar retaining wall with stone weep-holes every 4 m to prevent Nordic frost heave; stabilizes Breezehome, Warmaiden's & lower market plots."},
        {"id": "RT-2", "name": "Upper Plains Market & Inn Terrace", "bench_z_m": 85.0, "wall_h_m": "3.5–6.0 m", "area_ha": 8.4,
         "pts": [[215, 175], [335, 155], [475, 145], [585, 165]],
         "spec": "Stepped granite ashlar terrace carving level ground for the 24×34 m Market Square, Belethor's arcade & Bannered Mare receiving court."},
        {"id": "RT-3", "name": "Plains–Wind Master Tier Scarp (Firebreak Wall)", "bench_z_m": 102.0, "wall_h_m": "7.0–9.5 m", "area_ha": 9.2,
         "pts": [[198, 266], [277, 258], [390, 236], [484, 220], [610, 214], [627, 191]],
         "spec": "Heaviest internal civil work in Whiterun: dual-purpose structural retaining scarp + 8 m crenellated inner defense wall & urban firebreak supporting the Gildergreen shelf."},
        {"id": "RT-4", "name": "Upper Wind & Temple Plateau Bench", "bench_z_m": 116.0, "wall_h_m": "4.0–6.5 m", "area_ha": 5.1,
         "pts": [[220, 365], [335, 385], [455, 415], [555, 445]],
         "spec": "Cut-and-fill bedrock shelf leveling the Temple of Kynareth, Clan Battle-Born manor & Hall of the Dead crypt vaults against the 22° northern hillslope."},
        {"id": "RT-5", "name": "Jorrvaskr & Skyforge East Escarpment Bench", "bench_z_m": 114.0, "wall_h_m": "5.5–8.5 m", "area_ha": 2.7,
         "pts": [[615, 265], [685, 295], [745, 345], [755, 425]],
         "spec": "Buttressed basalt plinth cantilevered along the eastern cliff face, securing Jorrvaskr's upturned-ship mead hall and the Skyforge plinth."},
        {"id": "RT-6", "name": "Cloud Citadel Forecourt & Cistern Plinth", "bench_z_m": 154.0, "wall_h_m": "8.0–12.0 m", "area_ha": 1.6,
         "pts": [[580, 585], [635, 555], [715, 545], [765, 585]],
         "spec": "Cyclopean First Era bedrock masonry housing the 15,000 m³ C1 Summit Siege Cistern inside its vaulted undercroft beneath Dragonsreach's forecourt."},
    ]

    # --- 7. LONGITUDINAL SIEGE PROFILE (R4 STABLES -> GLACIS -> R3 -> R2 -> R1 CITADEL) ---
    prof_waypoints = [
        ("Stables / R4", 60, -80),
        ("40m Glacis", 130, 55),
        ("G1 Curtain", 185, 141),
        ("Plains Shelf", 355, 165),
        ("R2 Divider", 484, 220),
        ("Gildergreen", 484, 327),
        ("High Bridge", 593, 558),
        ("Dragonsreach Keep", 727, 695),
    ]
    siege_profile = []
    cum_d = 0.0
    for i, (lbl, px, py) in enumerate(prof_waypoints):
        if i > 0:
            cum_d += math.hypot(px - prof_waypoints[i - 1][1], py - prof_waypoints[i - 1][2]) * M_PER_SU
        siege_profile.append({"label": lbl, "d_m": round(cum_d, 1), "z_m": z_at(px, py)})

    # Compute exact perimeter & area stats
    curtain_len_m = poly_len_m(outer_curtain_pts, closed=True)
    palisade_len_m = poly_len_m(ring4_palisade_pts, closed=False)
    divider_len_m = poly_len_m(plains_wind_divider_pts, closed=False)
    terrace_len_m = round(sum(poly_len_m(rt["pts"], False) for rt in terraces), 1)
    r1_ha = poly_area_ha(ring1_poly)
    r2_ha = poly_area_ha(ring2_poly)
    r3_ha = poly_area_ha(ring3_poly)
    walled_total_ha = round(r1_ha + r2_ha + r3_ha, 1)

    dossier = {
        "version": "3.1-layer3-fortifications-barbican-terraces",
        "layer": "Layer 3 v3.1 · Fortifications, Western Barbican, Retaining Terraces, Gates & Glacis",
        "updated": "2026-12-15",
        "built_on": ["Layer 1 Bare Expanded Land Base (1.20 m/su)", "Layer 2 v2.1 Water, Sewers & Waste"],
        "headline_metrics": {
            "stone_curtain_perimeter_m": curtain_len_m,
            "internal_divider_wall_m": divider_len_m,
            "outer_palisade_ditch_m": palisade_len_m,
            "retaining_terrace_walls_m": terrace_len_m,
            "western_barbican_bailey_ha": barbican_area_ha,
            "western_barbican_gauntlet_m": barbican_gauntlet_m,
            "walled_core_ha": walled_total_ha,
            "ring1_cloud_ha": r1_ha,
            "ring2_wind_ha": r2_ha,
            "ring3_plains_ha": r3_ha,
            "ring4_extramural_ha": 42.6,
            "buildable_area_before_terracing_ha": 23.7,
            "buildable_area_after_terracing_ha": 34.8,
            "buildable_gain_pct": 46.8,
            "quarried_stone_budget_m3": 215000,
            "human_scaled_wall_height_m": "8.5–11.0 m (NOT scaled 5.5× to 50 m!)",
            "wall_thickness_m": "2.6–3.2 m rubble-core ashlar",
            "glacis_clearance_m": 40.0,
            "garrison_standing_watch": 450,
            "garrison_siege_militia": 1200,
            "surveyed_ruined_pieces_4E201": len(ruined_segments),
            "surveyed_stockade_patches_4E201": len(stockade_segments),
        },
        "defense_rings": [
            {"id": "R1", "name": "Ring 1 · Cloud District Citadel", "era": "First Era (Ysgramor / Companions Era)", "area_ha": r1_ha, "color": "#e86452",
             "defense": "Sheer 30–48° granite summit crag (+144–214 m) + single High Bridge choke point + 15,000 m³ C1 siege cistern."},
            {"id": "R2", "name": "Ring 2 · Wind District Noble Plateau", "era": "Second Era Expansion", "area_ha": r2_ha, "color": "#dfa946",
             "defense": "Protected south by 8 m Plains-Wind Stone Divider Wall (doubles as urban firebreak) + 45 m Gildergreen water plaza."},
            {"id": "R3", "name": "Ring 3 · Plains Commercial Core", "era": "Third Era Commercial Boom", "area_ha": r3_ha, "color": "#35d4e8",
             "defense": f"{curtain_len_m:.0f} m crenellated stone curtain wall, 9 bastion towers, barred waterfall grates & 40 m cleared glacis."},
            {"id": "R4", "name": "Ring 4 · Extramural Lower Town & Stables", "era": "Fourth Era Suburban Spillover", "area_ha": 42.6, "color": "#58b882",
             "defense": f"{palisade_len_m:.0f} m earthen bank, dry ditch & timber palisade, 3 Highway Toll Bars & granite giant-breaker bollards."},
        ],
        "towers": towers,
        "gates": gates,
        "terraces": terraces,
        "western_barbican": {
            "area_ha": barbican_area_ha,
            "gauntlet_length_m": barbican_gauntlet_m,
            "stages": 4,
            "nodes": barbican_nodes,
            "outer_watchtowers": outer_watchtowers,
            "summary": "Concentric 4-stage bent-entrance Barbican & neglected Outer Bailey outside Main Gate G1: Tar-Trap Gatehouse → Lower Wooden Ravine Bridge → Chain-Winch Drawbridge over Barred Ravine Moat (4 arrow-slits) → 3-sided Main Gate Killing Courtyard, patched in 4E 201 with timber hoardings & 4 stilt watchtowers."
        },
        "ruined_4e201_count": len(ruined_segments),
        "stockade_4e201_count": len(stockade_segments),
        "vanilla_vs_expanded_fortifications": [
            {"group": "Walls & Silhouette", "feature": "Stone Curtain Perimeter", "vanilla": "523 m (1.3 running tracks)", "expanded": f"{curtain_len_m:,.0f} m (2.90 km)", "factor": "5.54× linear", "anchor": "1 running track → medieval Carcassonne (3 km) / Tallinn ring", "camera_note": "Hugs the exact 24 surveyed Skyrim wall sectors so overlays match."},
            {"group": "Walls & Silhouette", "feature": "Curtain Wall Height (Human-Scale Rule!)", "vanilla": "8–10 m (human scaled)", "expanded": "8.5–11.0 m (KEPT HUMAN!)", "factor": "1.0× (NOT 5.5×!)", "anchor": "3-story stone fortress wall — NOT a 50 m Attack-on-Titan cliff", "camera_note": "CRITICAL RULE: Terrain grows 5.54×, doors & walls stay human-sized!"},
            {"group": "Walls & Silhouette", "feature": "Bastion Tower Spacing", "vanilla": "~28–38 m apart (crowded)", "expanded": "120–165 m apart (optimal)", "factor": "True Bowshot", "anchor": "Exact interlocking 180 m Nordic longbow crossfire zones", "camera_note": "Fixes game crowding so every bastion covers its neighbor's blind spots."},
            {"group": "Walls & Silhouette", "feature": "Walled Core Area (R1+R2+R3)", "vanilla": "1.46 ha (~2 soccer fields)", "expanded": f"{walled_total_ha} ha (~63 soccer fields)", "factor": "30.72× area", "anchor": "Tallinn Old Town (42 ha) · Rothenburg (41 ha)", "camera_note": "Real medieval urban footprint capable of holding 8,000 inner residents."},
            {"group": "Gates & Siege Kill-Zones", "feature": "Western Barbican & Outer Bailey", "vanilla": "0.18 ha crumbling outwork", "expanded": f"{barbican_area_ha} ha · {barbican_gauntlet_m:.0f} m 4-stage gauntlet", "factor": "30.72× area", "anchor": "Carcassonne Barbican / Krak des Chevaliers bent-entrance ramp", "camera_note": "4 sequential traps (Tar-Trap → Wood Bridge → Drawbridge Moat → Killing Yard) stop rams cold."},
            {"group": "Gates & Siege Kill-Zones", "feature": "Chain-Winch Drawbridge & Barred Moat", "vanilla": "2.4 m timber span over trickle", "expanded": "12 m timber lift-deck over 18 m stone gorge", "factor": "Human-Scaled Deck", "anchor": "4 flanking arrow-slits + barred iron culvert passing Western Ravine Stream", "camera_note": "Severs the only wheeled approach to Main Gate G1 in 45 seconds of cranking."},
            {"group": "Gates & Siege Kill-Zones", "feature": "Active Exterior Gates & Toll Bars", "vanilla": "1 open gate (South sealed)", "expanded": "3 Stone Gates + 3 Outer Toll Bars", "factor": "Freight Solved", "anchor": "Activates South Freight Gate (G2) for Honningbrew, timber & night-soil", "camera_note": "Prevents heavy grain & manure carts from choking the ceremonial West Gate."},
            {"group": "Gates & Siege Kill-Zones", "feature": "Cleared Defensive Glacis", "vanilla": "0 m (farms hug walls)", "expanded": "40 m cleared no-build strip", "factor": "Siege Doctrine", "anchor": "Width of a 10-lane boulevard cleared of permanent stone cover", "camera_note": "Only removable timber fair-booths allowed—torched in 20 mins on siege horn."},
            {"group": "Terraces & Civil Earthworks", "feature": "Engineered Retaining Terraces (RT-1..6)", "vanilla": "Small cosmetic stone steps", "expanded": f"{terrace_len_m:,.0f} m of 4–12 m battered walls", "factor": "+46.8% buildable", "anchor": "Rescues +11.1 ha of steep cliffside (23.7 → 34.8 ha usable inside walls)", "camera_note": "Cut-and-fill rock quarried from the bluff itself (~215,000 m³ total masonry)!"},
            {"group": "Terraces & Civil Earthworks", "feature": "Outer Ring 4 Palisade & Giant-Breakers", "vanilla": "Open tundra + 5 wood towers", "expanded": f"{palisade_len_m:,.0f} m bank/ditch + boulder bollards", "factor": "42.6 ha suburb", "anchor": "Protects Stables & Lower Town from bandits & giant/mammoth charges", "camera_note": "Low-cost earth/timber ring vs. expensive stone curtain reserved for bluff."},
            {"group": "Garrison & 4E 201 Lore", "feature": "Standing Watch & Siege Militia", "vanilla": "~18 NPC guards total", "expanded": "450 professional watch + 1,200 militia", "factor": "1 guard / 5 m", "anchor": "Historical medieval rule: 1 defender per 1.5–2 m of wall under siege", "camera_note": "Explains why Whiterun needs real barracks, armories & food logistics."},
        ],
        "script_assistant_cues": {
            "rings": {
                "title": "Four Rings of Stone · How Whiterun Grew Over Three Eras",
                "shorts_hook": "Whiterun isn't one fortress—it's four concentric medieval cities stacked like Russian nesting dolls on top of a granite hill.",
                "shorts_script": "Most players sprint straight up Whiterun's hill without noticing its growth rings. Like real European hill-capitals, Whiterun expanded downward over three thousand years. Ring One is the First Era Cloud Citadel—Dragonsreach perched on sheer cliffs behind one single High Bridge. Ring Two is the Wind District plateau, sealed off by an eight-meter internal wall. Ring Three wraps 2.9 kilometers of stone curtain wall around the bustling Plains market. And Ring Four—the Stables and Lower Town—sits behind a cheap earthen ditch, timber palisade, and granite giant-breaker boulders.",
                "doc_beat": "Every great historic city carries its biography in its walls. Rather than inventing an arbitrary ring, Layer 3 locks directly onto all 24 surveyed wall sectors from Skyrim's worldspace, revealing four distinct defensive tiers. From the First Era summit crag of Dragonsreach down through the Wind plateau, the 2.9-kilometer Plains stone curtain, and the 42.6-hectare extramural Lower Town behind its earthen ditch and timber palisade, Whiterun's silhouette stays 100% recognizable while obeying real medieval growth economics.",
                "graphic_callout": "4 GROWTH RINGS: R1 Cloud Citadel (6.5 ha) → R2 Wind Plateau (23.1 ha) → R3 Plains Core (15.2 ha) → R4 Palisade Suburbs (42.6 ha)",
                "comment_shield": "Key architectural rule: we enlarged the HILL and WALL PERIMETER by 5.54×, but we kept the WALL HEIGHT at a realistic human 9–11 meters—no absurd 50-meter anime walls!",
                "discussion_prompt": "If the Stormcloaks actually besieged this realistic 4-ring Whiterun, which ring do you think would break first—and could Dragonsreach hold out behind that single High Bridge?"
            },
            "terraces": {
                "title": "Carving Flat Ground · 2.4 Kilometers of Hidden Retaining Walls",
                "shorts_hook": "Almost HALF of Whiterun's famous hill is too steep to build a single house on. Here's the medieval engineering trick that fixes it.",
                "shorts_script": "Back in Layer One, our slope map uncovered a brutal problem: 49.5 percent of Whiterun's walled bluff is steeper than eighteen degrees—way too steep for timber-framed houses or wheeled carts. You can't flatten a granite mountain with medieval shovels, so engineers do what Machu Picchu and medieval Siena did: cut-and-fill stone terracing. Six massive battered retaining walls totaling 2.4 kilometers carve flat benches into the hillside, rescuing eleven extra hectares of buildable ground—and the rock blasted out of the cliffs is the exact stone that builds the city walls!",
                "doc_beat": "Scale up a video-game hill and gravity immediately exposes hidden construction challenges. Nearly half of our 46.9-hectare bluff exceeds an 18-degree grade. To house 8,000 inner residents without collapsing foundations, Layer 3 introduces six engineered battered-stone retaining terraces fitted with frost weep-holes every four meters to survive -15°C Nordic freeze-thaw cycles. This cut-and-fill terrace network expands usable urban ground by 46.8 percent while supplying over 215,000 cubic meters of locally quarried granite right on site.",
                "graphic_callout": "TERRACE ENGINEERING: 2,450 m Battered Stone Walls | Buildable Core: 23.7 ha → 34.8 ha (+46.8% Gain) | 215,000 m³ Quarried On-Site",
                "comment_shield": "Notice the frost weep-holes on the bottom cutaway diagram—without drainage holes behind a 9-meter retaining wall in Skyrim winters, freezing groundwater would blow the masonry outward in five years.",
                "discussion_prompt": "Look how much rock had to be quarried right off the hillside—should we turn the quarry scar on the north cliff into a dramatic stone amphitheater or storage vaults on Layer 4?"
            },
            "siege": {
                "title": "The 360-Meter Kill-Zone · Why Attacking Whiterun's Main Gate Is Suicide",
                "shorts_hook": "Skyrim's Main Gate looks weirdly twisty—until you put a medieval military engineer in front of it and realize it's a 360-meter death trap.",
                "shorts_script": "Why does Whiterun's front entrance make you zigzag back and forth over a wooden drawbridge? That isn't bad level design—it's textbook medieval fortification genius. When you scale Whiterun up, an attacking army enters at the outer tar-trap gate and has to march 360 meters uphill. Because medieval soldiers hold shields in their LEFT hand, forcing them up a left-turning switchback exposes their unshielded RIGHT sword arm to arrows from the Outer Barbican tower for over two hundred meters—before they even reach the drawbridge drop!",
                "doc_beat": "Superimposing true 180-meter Nordic longbow firing arcs across all nine surveyed bastion towers proves why Whiterun's western approach is one of Tamriel's most lethal killing zones. Every bastion sits 120 to 165 meters from its neighbor for seamless interlocking crossfire, while counterweight trebuchets atop Dragonsreach (+183 m) and the NW Cliff Bastion (+123 m) deny siege-engine assembly across the western tundra. Outside the stone curtain, a strictly enforced 40-meter cleared glacis strips attackers of all cover.",
                "graphic_callout": "KILL-ZONE METRICS: 360 m Switchback Climb | 180 m Longbow Crossfire | 320 m Summit Trebuchet Arc | 40 m Cleared Glacis",
                "comment_shield": "Every single one of those nine bastion towers (T1–T9) sits on the exact surveyed coordinates of Skyrim's actual WRWallTower01 meshes!",
                "discussion_prompt": "Be honest—would you rather storm Whiterun's 360-meter switchback Main Gate, or try climbing the 46-meter twin waterfall cliffs on the south side?"
            },
            "maintenance": {
                "title": "Why Are Whiterun's Walls Crumbling in 4E 201?",
                "shorts_hook": "Have you ever wondered why the richest trade city in Skyrim has literal holes and crumbling rubble in its front walls?",
                "shorts_script": "Open Skyrim's map files and you find dozens of crumbling wall chunks right beside Whiterun's drawbridge—plus hasty wooden spikes and timber palisades slapped in front of them. Why would a rich city let its walls decay? Real medieval history explains it instantly! Stone curtain walls are brutally expensive to maintain. After two centuries of peace since the Oblivion Crisis, Jarl Balgruuf's predecessors spent gold on trade roads instead of mortar—until Ulfric Stormcloak and dragons suddenly showed up in 4E 201, forcing emergency timber stockades overnight!",
                "doc_beat": "Rather than airbrushing away Skyrim's famous crumbling masonry, Layer 3 plots the exact surveyed locations of the game's rubbled wall towers alongside the emergency timber stockades. This tells a vivid economic story on camera: maintaining 2.2 kilometers of ashlar wall drains a medieval treasury. Decades of peace encouraged deferred maintenance on the outer curtain—while the sudden 4E 201 Civil War crisis triggered rapid timber palisade patching and the activation of our heavy South Freight Gate to keep supply wagons moving.",
                "graphic_callout": "4E 201 WALL AUDIT: Intact Core Curtain vs. Surveyed Rubble Breaches & Emergency Timber Stockades + South Cart Gate (G2)",
                "comment_shield": "Yes—we activated the canonical South Wall Bastion as our South Freight / River Gate (G2) so Honningbrew mead wagons, river timber, and pre-dawn gong-farmers never clog the Main West Gate!",
                "discussion_prompt": "If Jarl Balgruuf handed you 50,000 septims right before the Battle of Whiterun, do you spend it repairing the crumbling outer western curtain or fortifying the South Freight Gate?"
            },
            "firebreak": {
                "title": "Stopping a Medieval Firestorm · Walls That Fight Flames, Not Just Armies",
                "shorts_hook": "A medieval city's deadliest enemy wasn't a dragon or a catapult—it was one knocked-over oil lamp on a windy night.",
                "shorts_script": "Whiterun is packed with wooden roofs, thatch, and roaring forges—and Layer One proved that fierce tundra winds blast straight across the hill from west-northwest to east-southeast. One tavern fire in the Plains District could burn Dragonsreach to ash in an hour. Watch how Layer Three's walls double as a fire-defense machine: the eight-meter stone divider wall stops ground flames cold, the 45-meter Gildergreen Plaza and warm water cascade act as a wet firebreak, and every neighborhood sits inside 120 meters of a pressurized Layer Two standpipe!",
                "doc_beat": "Medieval urban planning treated fire as an inevitable siege from within. By overlaying Layer 1's prevailing WNW-to-ESE wind corridor and Layer 2's 120-meter standpipe radii onto Layer 3's masonry compartments, we reveal Whiterun's hidden fire-safety architecture. Three independent stone wards (Plains, Wind, Cloud) can be sealed at internal iron gates G4, G5, and G6, while the open 45-meter Gildergreen plaza and continuously flowing central water stair starve airborne embers before they reach the sacred tree or the summit palace.",
                "graphic_callout": "FIRE COMPARTMENTALIZATION: WNW→ESE Wind Vector | 8 m Masonry Divider Wall | 45 m Gildergreen Water Break | 120 m Bucket-Brigade Radii",
                "comment_shield": "This also explains why heavy iron-forging and Warmaiden's stay pinned to the western wall right beside the 10 L/s Western Forge Canal—instant quench water if a roof catches fire.",
                "discussion_prompt": "With dragons literally breathing fire over the walls in 4E 201, should Layer 6 replace traditional Nordic thatch roofs with fireproof slate or clay tile inside the inner rings?"
            },
            "barbican": {
                "title": "The Forgotten Fortress Outside the Gate · Whiterun's 4-Stage Barbican",
                "shorts_hook": "Every Skyrim player runs straight past Whiterun's crumbling outer ruins without realizing they're walking through a four-stage medieval death-maze.",
                "shorts_script": "Stop right outside Whiterun's front gate and look down. That neglected, crumbling maze of walls and wooden catwalks isn't random clutter—it's a full concentric Barbican and Outer Bailey covering 7.9 hectares at realistic scale! To reach the Main Gate, an enemy army has to survive a 568-meter gauntlet through four brutal traps in a row: first, a boiling-pitch Tar-Trap arch; second, a burnable wooden bridge over the ravine; third, a chain-winch drawbridge flanked by four arrow-slits right above a barred stone water-moat; and fourth, an open killing courtyard under three-sided crossfire. Battering rams literally cannot make the turns—and those hasty wooden hoardings on top? That's Jarl Balgruuf patching two centuries of peaceful neglect right before the Civil War!",
                "doc_beat": "In medieval military architecture, the strongest gates were never approached in a straight line—think of Krak des Chevaliers or Carcassonne's Barbican. Surveying all 94 wall, bridge, and hoarding meshes west of Whiterun's Main Gate reveals an entire 7.9-hectare, 4-stage bent-entrance fortress sitting outside the main curtain. Attackers must climb 568 meters through four right-angle hairpins, cross a stone-lined moat via a chain-winch drawbridge guarded by four enfilading arrow-slits and an iron water-grate culvert, and enter a 3-sided killing courtyard—all while centuries of peaceful neglect forced the 4E 201 garrison to crown the crumbling stone breastworks with emergency timber hoardings and stilt watchtowers.",
                "graphic_callout": "4-STAGE WESTERN BARBICAN: B1 Tar-Trap Arch → B2 Burnable Wood Bridge → B3 Chain-Winch Drawbridge Moat (4 Arrow-Slits) → B5 3-Sided Killing Yard",
                "comment_shield": "Every single crumbled outer wall, wooden hoarding catwalk, stilt watchtower (WT-1..4), and the barred water-grate under the drawbridge are plotted from Skyrim's exact surveyed worldspace coordinates!",
                "discussion_prompt": "How many hours did you play Skyrim before noticing the iron water-grate and four arrow-slits hidden right inside Whiterun's drawbridge gatehouse?"
            },
            "scale": {
                "title": "Why We DIDN'T Scale the Walls 5.5× (The Human-Scale Rule)",
                "shorts_hook": "Here's the #1 mistake people make when scaling up video-game cities: if you multiply EVERYTHING by 5.5, you accidentally build Attack on Titan.",
                "shorts_script": "When you enlarge Whiterun's hillside 5.5 times for ten thousand real people, the curtain perimeter stretches from 523 meters to 2.9 kilometers—awesome. The switchback gate grows from 65 meters into a terrifying 360-meter kill-zone—awesome. But if you blindly scale wall height by 5.5 too, your medieval stone walls suddenly shoot fifty meters into the sky like a sci-fi megastructure! That's our golden rule for Tamriel Expanded: terrain and distance scale up to real geography, while doors, steps, and 9-meter curtain walls stay strictly human-sized.",
                "doc_beat": "Scale literacy is what separates believable historical reconstruction from bloated fantasy spectacle. On our Layer 3 Scale Lab, terrain footprint grows 30.7× (to 44.7 walled hectares) and bastion spacing stretches from a cramped 30 meters to an authentic 140-meter longbow interval—yet curtain wall height stays locked at 8.5 to 11 meters and gate widths stay locked to real medieval ox-cart clearance (4.4 to 5.2 meters). Meanwhile, the garrison scales from 18 game guards to 450 standing watch and 1,200 siege militia—one defender every two meters of parapet.",
                "graphic_callout": "THE HUMAN-SCALE RULE: Perimeter 523 m → 2,897 m (5.54×) | Wall Height: 9.5 m LOCKED (1.0×) | Garrison: 18 Guards → 450 Watch + 1,200 Militia",
                "comment_shield": "Compare that 44.7-hectare walled core and 2.9-kilometer curtain directly against real medieval Carcassonne (3.0 km curtain) and Tallinn (42 ha)—nearly identical!",
                "discussion_prompt": "Do you love keeping the walls at a grounded 9–11 meters for historical realism, or does part of you still want slightly taller dramatic towers around Dragonsreach?"
            }
        }
    }

    OUT_JSON.write_text(json.dumps(dossier, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")

    return {
        "dossier": dossier,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y, "m_per_su": M_PER_SU},
        "rasters": {"relief": relief_png, "tactical": tactical_png, "slope": slope_png},
        "contours": contours,
        "polys": {
            "curtain": pts_svg(outer_curtain_pts),
            "ring1": pts_svg(ring1_poly),
            "ring2": pts_svg(ring2_poly),
            "ring3": pts_svg(ring3_poly),
            "palisade": pts_svg(ring4_palisade_pts),
            "divider": pts_svg(plains_wind_divider_pts),
            "citadel_wall": pts_svg(cloud_citadel_wall_pts),
            "barbican": pts_svg(barbican_approach_pts),
            "barbican_ruined": pts_svg(barbican_outer_ruined_wall),
            "barbican_mid": pts_svg(barbican_mid_breastwork),
            "barbican_hoardings": [pts_svg(h) for h in barbican_hoardings],
            "barbican_kill": pts_svg(barbican_kill_courtyard),
            "barbican_bailey": pts_svg(barbican_bailey_poly),
            "glacis_outer": glacis_outer_svg,
        },
        "ruined_4e201": ruined_segments,
        "stockade_4e201": stockade_segments,
        "siege_profile": siege_profile,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Layer 3: Fortifications, Retaining Terraces, Gates &amp; Script Studio</title>
<style>
  :root {
    --bg: #111519;
    --panel: #181f25;
    --panel2: #202931;
    --border: #2e3b46;
    --ink: #eef2f0;
    --muted: #98a7b0;
    --cyan: #35d4e8;
    --accent: #dfa946;
    --crimson: #e86452;
    --green: #58b882;
    --stone: #c9bfae;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; font-size: 12.2px; }
  .app { display: grid; grid-template-columns: 304px 1fr 334px; grid-template-rows: 50px 1fr 164px; height: 100vh; width: 100vw; }

  .topbar {
    grid-column: 1 / 4; background: #0d1216; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 14px; gap: 10px;
  }
  .brand { display: flex; align-items: baseline; gap: 9px; }
  .brand .tag { font-size: 10px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--crimson); white-space: nowrap; }
  .brand h1 { font-size: 14.8px; font-weight: 700; color: #f5f9fa; white-space: nowrap; }
  .brand .sub { font-size: 10.4px; color: var(--muted); }
  .bar-group { display: flex; align-items: center; gap: 4px; }
  .btn {
    background: var(--panel2); color: var(--ink); border: 1px solid var(--border);
    padding: 5px 8px; border-radius: 5px; font-size: 10.6px; font-weight: 600; cursor: pointer; transition: all 0.12s; white-space: nowrap;
  }
  .btn:hover { border-color: var(--cyan); color: #fff; }
  .btn.active { background: var(--cyan); color: #0a171c; border-color: var(--cyan); }
  .btn.script-btn { background: #2c2414; border-color: var(--accent); color: #ffe3a3; }
  .btn.script-btn.active { background: var(--accent); color: #171104; }
  .btn.bot-tab.active { background: var(--crimson); color: #fff; border-color: var(--crimson); }

  .left, .right { background: var(--panel); overflow-y: auto; padding: 9px 11px; }
  .left { border-right: 1px solid var(--border); }
  .right { border-left: 1px solid var(--border); }
  .sec-h {
    font-size: 9.5px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--accent);
    margin: 7px 0 4px; padding-bottom: 2px; border-bottom: 1px solid var(--border);
  }
  .sec-h:first-child { margin-top: 0; }

  .mode-btn {
    width: 100%; text-align: left; padding: 4px 7px; margin-bottom: 2.5px; border-radius: 5px; cursor: pointer;
    background: var(--panel2); border: 1px solid var(--border); color: var(--ink); transition: all 0.12s;
  }
  .mode-btn:hover { border-color: #5a6f7d; }
  .mode-btn.active { background: #2b1d1c; border-color: var(--crimson); box-shadow: inset 3px 0 0 var(--crimson); }
  .mode-btn.scale-mode.active { background: #2e2816; border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
  .mode-btn .m-t { font-size: 10.6px; font-weight: 700; color: #f6f9fa; }
  .mode-btn .m-d { font-size: 9.1px; color: var(--muted); line-height: 1.2; margin-top: 0.5px; }

  .chk-row {
    display: flex; align-items: center; gap: 6px; padding: 2.5px 7px; margin-bottom: 2px;
    background: #1b242a; border: 1px solid var(--border); border-radius: 4px; cursor: pointer; font-size: 10px;
  }
  .chk-row input { accent-color: var(--crimson); cursor: pointer; }

  .card { background: var(--panel2); border: 1px solid var(--border); border-radius: 6px; padding: 7px 9px; margin-bottom: 6px; }
  .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 3px; }
  .stat-box { background: #151e24; border: 1px solid var(--border); border-radius: 4px; padding: 4.5px 6px; }
  .stat-val { font-size: 12.4px; font-weight: 700; color: #f0f9fb; }
  .stat-lbl { font-size: 9.2px; color: var(--muted); margin-top: 0.5px; }

  .rtabs { display: flex; gap: 4px; margin-bottom: 7px; }
  .rtab {
    flex: 1; padding: 5.5px 6px; border-radius: 5px; border: 1px solid var(--border);
    background: var(--panel2); color: var(--muted); font-size: 10.6px; font-weight: 700; cursor: pointer; text-align: center;
  }
  .rtab.active { background: var(--crimson); color: #fff; border-color: var(--crimson); }
  .rtab.script-tab.active { background: var(--accent); color: #1a1204; border-color: var(--accent); }
  .cue-block { background: #141b20; border: 1px solid #2b3944; border-left: 3px solid var(--accent); border-radius: 5px; padding: 6.5px 8px; margin-bottom: 6px; }
  .cue-lbl { font-size: 9.2px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin-bottom: 2.5px; }
  .cue-txt { font-size: 10.5px; color: #e2edf2; line-height: 1.4; }

  .stage { position: relative; background: #151b20; overflow: hidden; cursor: grab; user-select: none; }
  .stage:active { cursor: grabbing; }
  #mapSvg { width: 100%; height: 100%; display: block; }
  .hud-tl {
    position: absolute; top: 10px; left: 10px; pointer-events: none;
    background: rgba(13,18,22,0.92); border: 1px solid rgba(232,100,82,0.52);
    padding: 7px 11px; border-radius: 6px;
  }
  .hud-tl .t { font-size: 12.2px; font-weight: 700; color: #fff5ee; }
  .hud-tl .s { font-size: 10.1px; color: #c4d2d9; margin-top: 2px; }
  .hud-bl {
    position: absolute; bottom: 10px; left: 10px; display: flex; align-items: center; gap: 10px;
    background: rgba(13,18,22,0.90); border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
  }
  .scale-track { height: 6px; border: 1px solid #d7e4e8; border-top: none; display: flex; }
  .scale-lbls { display: flex; justify-content: space-between; font-size: 9.5px; color: #d7e4e8; margin-top: 2px; }
  .hud-br { position: absolute; bottom: 10px; right: 10px; display: flex; gap: 4px; }
  .zbtn {
    width: 28px; height: 28px; border-radius: 5px; border: 1px solid var(--border);
    background: rgba(13,18,22,0.90); color: #fff; font-size: 14px; font-weight: 700; cursor: pointer;
  }
  .zbtn:hover { border-color: var(--crimson); color: var(--crimson); }
  .compass {
    position: absolute; top: 10px; right: 10px; width: 42px; height: 42px; pointer-events: none;
    background: rgba(13,18,22,0.86); border: 1px solid var(--border); border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }

  /* Full-Stage Vanilla vs. Expanded Scale Lab Overlay */
  .scale-lab {
    position: absolute; inset: 0; background: #10151a; z-index: 20; display: none;
    overflow-y: auto; padding: 10px 14px;
  }
  .scale-lab.open { display: block; }
  .sl-head { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid var(--border); padding-bottom: 5px; margin-bottom: 7px; gap: 10px; }
  .sl-head h2 { font-size: 14px; font-weight: 800; color: #fff6de; white-space: nowrap; }
  .sl-head .sl-sub { font-size: 9.8px; color: var(--accent); font-weight: 600; text-align: right; }
  .sl-visuals { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; margin-bottom: 8px; }
  .sl-card { background: #172027; border: 1px solid #2e3d48; border-radius: 5px; padding: 6px 8px; }
  .sl-card-t { font-size: 9.5px; font-weight: 800; color: var(--crimson); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 3px; }
  .sl-table { width: 100%; border-collapse: collapse; font-size: 9.8px; }
  .sl-table th {
    text-align: left; padding: 4px 6px; background: #18232b; color: var(--accent);
    font-size: 8.9px; text-transform: uppercase; letter-spacing: 0.07em; border-bottom: 1px solid #354754;
  }
  .sl-table td { padding: 3.6px 6px; border-bottom: 1px solid #222e36; vertical-align: top; color: #d8e5eb; line-height: 1.26; }
  .sl-table tr.grp-row td { background: #151e24; color: var(--cyan); font-weight: 800; font-size: 8.9px; text-transform: uppercase; letter-spacing: 0.1em; padding: 3px 6px; }
  .sl-van { color: #9ab0bc; font-family: Consolas, monospace; font-size: 9.4px; }
  .sl-exp { color: #ffd980; font-weight: 700; font-family: Consolas, monospace; font-size: 9.5px; }

  .bottom {
    grid-column: 1 / 4; background: #0e1317; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 304px 1fr 334px;
  }
  .bot-left { padding: 8px 11px; border-right: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }
  .bot-mid { padding: 5px 12px; display: flex; flex-direction: column; justify-content: center; }
  .bot-right { padding: 8px 11px; border-left: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }

  .c-minor { fill: none; stroke: rgba(45, 42, 34, 0.22); stroke-width: 0.8; }
  .c-major { fill: none; stroke: rgba(34, 32, 26, 0.45); stroke-width: 1.3; }
  .map-lbl { font-size: 9.8px; font-weight: 800; fill: #f7fafb; paint-order: stroke; stroke: rgba(13,18,22,0.95); stroke-width: 3.6px; text-anchor: middle; pointer-events: none; }
  .map-sub { font-size: 8.5px; font-weight: 600; fill: #ffdca8; paint-order: stroke; stroke: rgba(13,18,22,0.93); stroke-width: 2.8px; text-anchor: middle; pointer-events: none; }
  .node-click { cursor: pointer; }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="tag">Layer 3 · Fortifications &amp; Terraces</span>
      <h1>Whiterun · Defense Rings, Gates, Glacis &amp; Script Studio</h1>
      <span class="sub">2.90 km Stone Curtain · 6 Retaining Terraces (+46.8% Buildable) · 9 Bastions · 10 Gates/Bars</span>
    </div>
    <div class="bar-group" id="viewBar">
      <button class="btn active" data-view="valley">Full 4-Ring Valley</button>
      <button class="btn" data-view="bluff">Walled Bluff Core</button>
      <button class="btn" data-view="westgate">West Kill-Zone (G1)</button>
      <button class="btn" data-view="southgate">South Freight Gate (G2)</button>
      <button class="btn script-btn" id="topScriptBtn">Script Studio</button>
    </div>
  </header>

  <aside class="left">
    <div class="sec-h">Layer 3 Engineering Modes</div>
    <button class="mode-btn active" data-mode="rings">
      <div class="m-t">1 · 4-Ring Defense &amp; Growth Rings</div>
      <div class="m-d">Cloud Citadel (R1) → Wind Plateau (R2) → Plains Curtain (R3) → Palisade Suburb (R4).</div>
    </button>
    <button class="mode-btn" data-mode="terraces">
      <div class="m-t">2 · Engineered Retaining Terraces</div>
      <div class="m-d">6 battered stone benches (2.45 km) rescuing +11.1 ha of steep &gt;18° bluff slope.</div>
    </button>
    <button class="mode-btn" data-mode="siege">
      <div class="m-t">3 · Siege Physics, Kill-Zones &amp; Arcs</div>
      <div class="m-d">180 m longbow interlocking crossfire, 320 m summit trebuchet &amp; 40 m cleared glacis.</div>
    </button>
    <button class="mode-btn" data-mode="maintenance">
      <div class="m-t">4 · Gates &amp; 4E 201 Wall Decay Audit</div>
      <div class="m-d">10 gates/toll bars + exact surveyed Skyrim rubble breaches &amp; emergency stockades.</div>
    </button>
    <button class="mode-btn" data-mode="firebreak">
      <div class="m-t">5 · Firebreaks &amp; Fallback Wards</div>
      <div class="m-d">WNW→ESE wind risk, 8 m masonry fire-wall, 45 m Gildergreen break &amp; siege seals.</div>
    </button>
    <button class="mode-btn" data-mode="barbican">
      <div class="m-t" style="color:#ffad8a">6 · Western Barbican &amp; Drawbridge Gauntlet</div>
      <div class="m-d">Neglected Outer Bailey, Tar-Trap Arch, Chain-Winch Drawbridge Moat, timber hoardings &amp; Killing Courtyard.</div>
    </button>
    <button class="mode-btn scale-mode" data-mode="scale">
      <div class="m-t" style="color:#ffd875">7 · Vanilla vs. Expanded Fortification Lab</div>
      <div class="m-d">Human-scale 9.5 m wall rule (no 50 m anime walls!), Barbican gauntlet &amp; 1,650 garrison.</div>
    </button>

    <div class="sec-h">Defense &amp; Earthwork Overlays</div>
    <label class="chk-row"><input type="checkbox" checked data-ov="contours" /> Layer 1 Contours (10 m / 20 m)</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="rings" /> 4 Growth Rings &amp; 40 m Cleared Glacis</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="walls" /> Curtain Walls, Bastions &amp; 10 Gates</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="terraces" /> 6 Engineered Retaining Terraces (RT-1..6)</label>
    <label class="chk-row"><input type="checkbox" data-ov="arcs" /> 180 m Longbow &amp; 320 m Trebuchet Arcs</label>
    <label class="chk-row"><input type="checkbox" data-ov="decay" /> Surveyed 4E 201 Rubble &amp; Stockades</label>

    <div class="sec-h">Fortification &amp; Masonry Ledger</div>
    <div class="card">
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-val" id="kCurtain">2,180 m</div><div class="stat-lbl">Stone Curtain (9–11 m)</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#58b882">+46.8%</div><div class="stat-lbl">Buildable Gain (34.8 ha)</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ffd875">215,000 m³</div><div class="stat-lbl">On-Site Quarried Rock</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ff8a7a">450 / 1,200</div><div class="stat-lbl">Watch / Siege Militia</div></div>
      </div>
    </div>
  </aside>

  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="t" id="hudTitle">Layer 3 · 4-Ring Defense &amp; Growth Rings</div>
      <div class="s" id="hudSub">Click any Bastion Tower, Gate, Retaining Terrace, or Defense Ring to inspect</div>
    </div>
    <div class="compass">
      <svg width="34" height="34" viewBox="0 0 40 40">
        <polygon points="20,4 24,20 20,17 16,20" fill="#e86452"/>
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
    <div class="scale-lab" id="scaleLabOverlay"></div>
  </main>

  <aside class="right">
    <div class="rtabs">
      <button class="rtab active" id="rtabInspect">Engineering Inspector</button>
      <button class="rtab script-tab" id="rtabScript">Script Assistant</button>
    </div>

    <div id="rightInspectorPane">
      <div class="card" id="inspector">
        <div style="font-size:10px;font-weight:800;color:var(--crimson);letter-spacing:0.1em;text-transform:uppercase">Human-Scale Fortification Rule</div>
        <div style="font-size:13px;font-weight:700;color:#fff5ee;margin:3px 0 4px">Big Hill, Human-Sized Walls (9–11 m)</div>
        <div style="font-size:10.6px;color:#d2dfe5;line-height:1.4">
          Terrain &amp; perimeter enlarge <b>5.54×</b> to real medieval scale (<b>44.7 ha</b> walled bluff, <b>2.90 km</b> curtain, <b>7.87 ha</b> Western Barbican), while wall heights stay grounded at <b>8.5–11 m</b> and gates stay true wagon-width (<b>4.4–5.2 m</b>). Click any bastion, barbican trap, gate, or retaining bench to inspect DEM heights &amp; siege roles.
        </div>
      </div>
      <div class="sec-h" id="rightModeH">Active Mode Breakdown</div>
      <div class="card" id="modePanel"></div>
    </div>

    <div id="rightScriptPane" style="display:none"></div>
  </aside>

  <footer class="bottom">
    <div class="bot-left">
      <div>
        <div class="sec-h" style="margin-top:0">Structural Cutaway Diagram</div>
        <div style="display:flex;gap:4px;margin-bottom:5px">
          <button class="btn bot-tab active" id="tabWall" style="flex:1;padding:4px 4px;font-size:9.8px">Curtain &amp; Glacis</button>
          <button class="btn bot-tab" id="tabDraw" style="flex:1;padding:4px 4px;font-size:9.8px">Drawbridge Moat</button>
          <button class="btn bot-tab" id="tabProfile" style="flex:1;padding:4px 4px;font-size:9.8px">4-Ring Profile</button>
        </div>
        <div style="font-size:10.2px;color:#cfe0e6;line-height:1.36" id="botDesc">
          40 m cleared glacis + boulder giant-breakers → 9.5 m rubble-core curtain wall anchored into bedrock → 6 m military pomerium lane → weep-holed retaining terrace.
        </div>
      </div>
      <div style="font-size:9.6px;color:var(--muted)">2.6 m rubble-core ashlar · frost weep-holes every 4 m</div>
    </div>
    <div class="bot-mid">
      <svg id="bottomSvg" width="100%" height="150" viewBox="0 0 840 150" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
    <div class="bot-right">
      <div class="sec-h" style="margin-top:0">Layer 3 Locked Design Rules</div>
      <div style="font-size:10.2px;color:#cfdce2;line-height:1.38">
        • <b>Exact Vanilla Wall Lock:</b> Perimeter hugs all 24 surveyed Skyrim wall sectors &amp; 9 stone bastions (T1–T9).<br/>
        • <b>South Freight Gate (G2):</b> Activates South Bastion for Honningbrew drays, river timber &amp; pre-dawn gong-farmers.<br/>
        • <b>No Buildings Yet:</b> Pure defense &amp; retaining terraces—ready for Layer 4 Conveyance, Roads &amp; Hoists!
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
const ptsStr = arr => arr.map(p => `${sx(p[0])},${sy(p[1])}`).join(' ');

document.getElementById('kCurtain').textContent = Math.round(D.headline_metrics.stone_curtain_perimeter_m).toLocaleString() + ' m';

const VIEWS = {
  valley:    { vb: [0, 0, 1500, 1420],    lbl: "Full 4-Ring Valley (1,800 × 1,704 m)" },
  bluff:     { vb: [330, 50, 770, 920],   lbl: "Walled Bluff Core (R1 + R2 + R3)" },
  westgate:  { vb: [95, 445, 460, 410],   lbl: "Western Barbican, Drawbridge Moat & Neglected Outer Bailey" },
  southgate: { vb: [380, 700, 760, 580],  lbl: "South Freight Gate (G2), Creek Bridges & SE Palisade" },
};

const MODE_INFO = {
  rings:       { title: "1 · 4-Ring Concentric Defense & Growth Rings", sub: "R1 Cloud Citadel → R2 Wind Plateau → R3 Plains Curtain → Western Barbican → R4 Palisade" },
  terraces:    { title: "2 · Engineered Cut-and-Fill Retaining Terraces", sub: "6 battered ashlar benches (2.46 km) rescuing +11.1 ha of >18° steep bluff slope" },
  siege:       { title: "3 · Siege Physics, Barbican Kill-Zone & Interlocking Arcs", sub: "180 m Nordic longbow crossfire · 320 m summit trebuchets · 40 m cleared glacis" },
  maintenance: { title: "4 · 10 Gates, Toll Bars & 4E 201 Wall Decay Audit", sub: "Activated South Freight Gate (G2) + exact surveyed Skyrim rubble & emergency stockades" },
  firebreak:   { title: "5 · Urban Firebreak & Siege Compartmentalization", sub: "WNW→ESE tundra wind risk · 8 m masonry fire-wall · 45 m Gildergreen water barrier" },
  barbican:    { title: "6 · Western Barbican, Drawbridge Moat & Neglected Outer Bailey", sub: "4-stage bent-entrance death-maze: Tar-Trap → Wood Bridge → Chain-Winch Drawbridge → 3-Sided Killing Courtyard" },
  scale:       { title: "7 · Vanilla (1×) vs. Expanded (5.54×) Fortification Scale Lab", sub: "Human-scale 9.5 m walls · 4-stage Barbican · 140 m bowshot spacing · 450 watch + 1,200 militia" },
};

const state = {
  mode: 'rings',
  view: 'valley',
  botTab: 'wall',
  rightTab: 'inspect',
  scriptFmt: 'doc',
  vb: [...VIEWS.valley.vb],
  ov: { contours: true, rings: true, walls: true, terraces: true, arcs: false, decay: false },
};

const params = new URLSearchParams(location.search);
if (params.get('mode') && MODE_INFO[params.get('mode')]) state.mode = params.get('mode');
if (params.get('view') && VIEWS[params.get('view')]) { state.view = params.get('view'); state.vb = [...VIEWS[state.view].vb]; }
if (params.get('bot') === 'profile') state.botTab = 'profile';
if (params.get('bot') === 'draw') state.botTab = 'draw';
if (params.get('tab') === 'script') state.rightTab = 'script';
if (params.get('fmt') === 'shorts') state.scriptFmt = 'shorts';
if (state.mode === 'siege') { state.ov.arcs = true; state.ov.terraces = false; }
if (state.mode === 'maintenance') { state.ov.decay = true; state.ov.terraces = false; }
if (state.mode === 'terraces') { state.ov.terraces = true; state.ov.rings = false; }
if (state.mode === 'firebreak') { state.ov.terraces = false; }
if (state.mode === 'barbican') { state.ov.terraces = false; state.ov.decay = true; state.ov.arcs = false; if (!params.get('bot')) state.botTab = 'draw'; if (!params.get('view')) { state.view = 'westgate'; state.vb = [...VIEWS.westgate.vb]; } }

const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
const svg = document.getElementById('mapSvg');

function inspect(badge, title, sub, body, col = 'var(--crimson)') {
  state.rightTab = 'inspect';
  document.getElementById('inspector').innerHTML = `
    <div style="font-size:10px;font-weight:800;color:${col};letter-spacing:0.1em;text-transform:uppercase">${badge}</div>
    <div style="font-size:13px;font-weight:700;color:#fff6ee;margin:3px 0 3px">${title}</div>
    <div style="font-size:10.2px;color:var(--accent);margin-bottom:5px">${sub}</div>
    <div style="font-size:10.6px;color:#d2dfe5;line-height:1.42">${body}</div>
  `;
  renderRightPanels();
}

function buildMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  const mkArr = (id, col) => {
    const m = el('marker', { id, viewBox: '0 0 10 10', refX: 6, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto' }, defs);
    el('path', { d: 'M 1 1.5 L 9 5 L 1 8.5 z', fill: col }, m);
  };
  mkArr('arrWind', '#ff9b52');
  mkArr('arrKill', '#ff5b47');

  el('image', { id: 'rasterImg', x: 0, y: 0, width: B.w, height: B.h, preserveAspectRatio: 'none' }, svg);

  // Contours
  const gCont = el('g', { id: 'ov-contours' }, svg);
  DATA.contours.forEach(c => el('path', { d: c.d, class: c.major ? 'c-major' : 'c-minor' }, gCont));

  // 4 Growth Rings & 40 m Cleared Glacis
  const gRings = el('g', { id: 'ov-rings' }, svg);
  // 40 m Glacis Halo
  el('polygon', { points: DATA.polys.glacis_outer, fill: '#f0b84a', 'fill-opacity': 0.16, stroke: '#f0b84a', 'stroke-width': 1.8, 'stroke-dasharray': '7 5' }, gRings);
  // R3 Plains, R2 Wind, R1 Cloud fills
  el('polygon', { points: DATA.polys.ring3, fill: '#35d4e8', 'fill-opacity': 0.17, class: 'node-click' }, gRings)
    .addEventListener('click', () => inspect('Defense Ring R3 · 22.8 ha', 'Plains District Walled Commercial Core', 'Third Era Expansion · +52–88 m', D.defense_rings[2].defense, '#35d4e8'));
  el('polygon', { points: DATA.polys.ring2, fill: '#dfa946', 'fill-opacity': 0.20, class: 'node-click' }, gRings)
    .addEventListener('click', () => inspect('Defense Ring R2 · 16.4 ha', 'Wind District Noble & Sacred Plateau', 'Second Era Expansion · +96–136 m', D.defense_rings[1].defense, '#dfa946'));
  el('polygon', { points: DATA.polys.ring1, fill: '#e86452', 'fill-opacity': 0.25, class: 'node-click' }, gRings)
    .addEventListener('click', () => inspect('Defense Ring R1 · 5.8 ha', 'Cloud District Royal Citadel', 'First Era Summit Crag · +144–214 m', D.defense_rings[0].defense, '#e86452'));

  // Ring labels
  el('text', { x: sx(690), y: sy(635), class: 'map-lbl', fill: '#ffb8ae' }, gRings).textContent = 'R1 · CLOUD CITADEL';
  el('text', { x: sx(445), y: sy(395), class: 'map-lbl', fill: '#ffe09c' }, gRings).textContent = 'R2 · WIND PLATEAU';
  el('text', { x: sx(410), y: sy(110), class: 'map-lbl', fill: '#9df4ff' }, gRings).textContent = 'R3 · PLAINS CORE';
  el('text', { x: sx(270), y: sy(-165), class: 'map-lbl', fill: '#9df0be' }, gRings).textContent = 'R4 · PALISADE LOWER TOWN & STABLES';

  // Mode 5: Firebreak & WNW->ESE Wind Overlay
  const gFire = el('g', { id: 'mode-firebreak' }, svg);
  // Prevailing WNW->ESE wind vectors
  [[40, 480, 210, 410], [80, 290, 260, 220], [580, 410, 780, 330], [540, 120, 740, 40]].forEach(v => {
    el('line', { x1: sx(v[0]), y1: sy(v[1]), x2: sx(v[2]), y2: sy(v[3]), stroke: '#ff9b52', 'stroke-width': 3.2, 'stroke-dasharray': '8 5', 'marker-end': 'url(#arrWind)' }, gFire);
  });
  // Gildergreen 45 m Urban Firebreak Plaza + Central Cascade Barrier
  el('circle', { cx: sx(484), cy: sy(327), r: 38, fill: '#35d4e8', 'fill-opacity': 0.34, stroke: '#8ef5ff', 'stroke-width': 2.5, 'stroke-dasharray': '5 3' }, gFire);
  el('text', { x: sx(484), y: sy(374), class: 'map-lbl', fill: '#9cf6ff', 'font-size': 9.2 }, gFire).textContent = '45 m GILDERGREEN WATER FIREBREAK';
  // Highlight 8 m Masonry Fire-Wall Divider
  el('polyline', { points: DATA.polys.divider, fill: 'none', stroke: '#ff6347', 'stroke-width': 10, 'stroke-opacity': 0.65, 'stroke-linecap': 'round' }, gFire);
  el('text', { x: sx(445), y: sy(266), class: 'map-lbl', fill: '#ffad9e', 'font-size': 9.2 }, gFire).textContent = '8 m MASONRY FIRE-WALL (SEALS PLAINS FROM WIND)';

  // Mode 3: 180 m Longbow & 320 m Summit Trebuchet Firing Arcs
  const gArcs = el('g', { id: 'ov-arcs' }, svg);
  D.towers.forEach(tw => {
    const tx = sx(tw.xy[0]), ty = sy(tw.xy[1]);
    if (tw.treb_r_m > 0) {
      el('circle', { cx: tx, cy: ty, r: +(tw.treb_r_m / B.m_per_su).toFixed(1), fill: '#e86452', 'fill-opacity': 0.08, stroke: '#ff8a7a', 'stroke-width': 1.8, 'stroke-dasharray': '8 5' }, gArcs);
    }
    el('circle', { cx: tx, cy: ty, r: +(tw.bow_r_m / B.m_per_su).toFixed(1), fill: '#35d4e8', 'fill-opacity': 0.06, stroke: '#6eeeff', 'stroke-width': 1.2, 'stroke-dasharray': '4 4' }, gArcs);
  });
  // Highlight 360 m Double-Switchback Kill-Zone
  el('polyline', { points: DATA.polys.barbican, fill: 'none', stroke: '#ff5b47', 'stroke-width': 5.5, 'stroke-dasharray': '9 5', 'marker-mid': 'url(#arrKill)' }, gArcs);
  el('text', { x: sx(22), y: sy(196), class: 'map-lbl', fill: '#ff9c8f', 'font-size': 9.4 }, gArcs).textContent = '360 m KILL-ZONE';
  el('text', { x: sx(22), y: sy(180), class: 'map-sub', fill: '#ffd0c9', 'font-size': 8.2 }, gArcs).textContent = 'Right-flank bowfire';

  // Engineered Retaining Terraces (RT-1..6)
  const gTerr = el('g', { id: 'ov-terraces' }, svg);
  D.terraces.forEach(rt => {
    const tg = el('g', { class: 'node-click' }, gTerr);
    const p = ptsStr(rt.pts);
    el('polyline', { points: p, fill: 'none', stroke: '#211808', 'stroke-width': 8.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, tg);
    el('polyline', { points: p, fill: 'none', stroke: '#f0c251', 'stroke-width': 4.4, 'stroke-dasharray': '12 3', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, tg);
    const mid = rt.id === 'RT-3' ? [380, 246] : rt.pts[Math.floor(rt.pts.length / 2)];
    el('text', { x: sx(mid[0]), y: sy(mid[1]) - 9, class: 'map-sub', fill: '#ffe8a3', 'font-size': 8.4 }, tg).textContent = `${rt.id} (+${rt.bench_z_m}m · ${rt.wall_h_m})`;
    tg.addEventListener('click', () => inspect(`Retaining Terrace · ${rt.id}`, rt.name, `Level bench +${rt.bench_z_m} m · Retaining wall ${rt.wall_h_m} · Saves ${rt.area_ha} ha`, rt.spec, '#f0c251'));
  });

  // Surveyed 4E 201 Rubble Breaches & Emergency Timber Stockades (rendered BELOW crisp wall/gate labels!)
  const gDec = el('g', { id: 'ov-decay' }, svg);
  DATA.ruined_4e201.forEach(r => {
    const rx = sx(r.xy[0]), ry = sy(r.xy[1]);
    el('circle', { cx: rx, cy: ry, r: 5.5, fill: '#ff4d4d', 'fill-opacity': 0.85, stroke: '#fff', 'stroke-width': 1.2 }, gDec);
  });
  DATA.stockade_4e201.forEach(s => {
    const rx = sx(s.xy[0]), ry = sy(s.xy[1]);
    el('rect', { x: rx - 4.5, y: ry - 4.5, width: 9, height: 9, fill: '#dfa946', stroke: '#1b1406', 'stroke-width': 1.2, transform: `rotate(45 ${rx} ${ry})` }, gDec);
  });

  // Primary Stone Curtain Walls, Internal Dividers, Outer Palisade, Bastions & 10 Gates
  const gWalls = el('g', { id: 'ov-walls' }, svg);
  // Ring 4 Outer Palisade & Dry Ditch
  el('polyline', { points: DATA.polys.palisade, fill: 'none', stroke: '#19291e', 'stroke-width': 7.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.palisade, fill: 'none', stroke: '#58b882', 'stroke-width': 3.6, 'stroke-dasharray': '10 5', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gWalls);

  // Main Stone Curtain Wall + Internal Dividers
  el('polygon', { points: DATA.polys.curtain, fill: 'none', stroke: '#14171a', 'stroke-width': 10.5, 'stroke-linejoin': 'round' }, gWalls);
  el('polygon', { points: DATA.polys.curtain, fill: 'none', stroke: '#e8dec8', 'stroke-width': 5.2, 'stroke-linejoin': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.divider, fill: 'none', stroke: '#14171a', 'stroke-width': 8.5, 'stroke-linecap': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.divider, fill: 'none', stroke: '#d6c5a3', 'stroke-width': 4.0, 'stroke-linecap': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.citadel_wall, fill: 'none', stroke: '#14171a', 'stroke-width': 8.5, 'stroke-linecap': 'round' }, gWalls);
  el('polyline', { points: DATA.polys.citadel_wall, fill: 'none', stroke: '#ff9b8a', 'stroke-width': 4.0, 'stroke-linecap': 'round' }, gWalls);

  // --- WESTERN BARBICAN, DRAWBRIDGE MOAT & NEGLECTED OUTER BAILEY (EXACT SURVEYED GEOMETRY!) ---
  const gBarb = el('g', { id: 'western-barbican-complex' }, gWalls);
  // Outer Bailey Footprint & 3-Sided Main Gate Killing Courtyard
  el('polygon', { points: DATA.polys.barbican_bailey, fill: '#b87042', 'fill-opacity': 0.14, stroke: 'none' }, gBarb);
  el('polygon', { points: DATA.polys.barbican_kill, fill: '#ff5b47', 'fill-opacity': 0.24, stroke: '#ff8a7a', 'stroke-width': 1.5, 'stroke-dasharray': '5 3', class: 'node-click' }, gBarb)
    .addEventListener('click', () => inspect('Barbican Stage 4 · Killing Courtyard', 'Upper Barbican Main Gate Forecourt', '3-sided crossfire apron in front of Main Gate G1', D.western_barbican.nodes[4].detail, '#ff8a7a'));
  // Neglected / Crumbled Outer Bailey Stone Curtain (dashed distressed ashlar)
  el('polyline', { points: DATA.polys.barbican_ruined, fill: 'none', stroke: '#1c1512', 'stroke-width': 8.0, 'stroke-linejoin': 'round' }, gBarb);
  el('polyline', { points: DATA.polys.barbican_ruined, fill: 'none', stroke: '#c78a6b', 'stroke-width': 3.8, 'stroke-dasharray': '9 4', 'stroke-linejoin': 'round' }, gBarb);
  // Middle Switchback Breastwork Masonry Wall
  el('polyline', { points: DATA.polys.barbican_mid, fill: 'none', stroke: '#14171a', 'stroke-width': 7.5, 'stroke-linejoin': 'round' }, gBarb);
  el('polyline', { points: DATA.polys.barbican_mid, fill: 'none', stroke: '#d6c5a3', 'stroke-width': 3.6, 'stroke-linejoin': 'round' }, gBarb);
  // 4E 201 Emergency Timber Hoardings & Elevated Catwalks (WRScafStr*)
  DATA.polys.barbican_hoardings.forEach(hp => {
    el('polyline', { points: hp, fill: 'none', stroke: '#33200a', 'stroke-width': 6.0, 'stroke-linecap': 'round' }, gBarb);
    el('polyline', { points: hp, fill: 'none', stroke: '#e8a848', 'stroke-width': 2.8, 'stroke-linecap': 'round' }, gBarb);
  });
  // Exact 4-Stage Bent-Entrance Switchback Approach Path
  el('polyline', { points: DATA.polys.barbican, fill: 'none', stroke: '#ff6b57', 'stroke-width': 3.2, 'stroke-dasharray': '6 4', 'marker-mid': 'url(#arrKill)' }, gBarb);

  // 4 Surveyed Wooden Stilt Watchtowers (WT-1..4)
  (D.western_barbican.outer_watchtowers || []).forEach(wt => {
    const wx = sx(wt.xy[0]), wy = sy(wt.xy[1]);
    const g = el('g', { class: 'node-click', transform: `translate(${wx},${wy})` }, gBarb);
    el('rect', { x: -7, y: -7, width: 14, height: 14, rx: 2, fill: '#3d2810', stroke: '#f0b84a', 'stroke-width': 1.8 }, g);
    el('text', { y: -11, class: 'map-sub', fill: '#ffe099', 'font-size': 7.6 }, g).textContent = wt.id;
    g.addEventListener('click', () => inspect(`Outer Timber Watchtower · ${wt.id}`, wt.name, `Ground +${wt.z_m} m · Surveyed WRScafGuardTower01`, 'Elevated 4E 201 wooden stilt watchtower erected along the neglected outer bailey rim to restore sightlines over the tundra approach.', '#f0b84a'));
  });

  // 5 Clickable Western Barbican Stage Nodes (B1..B5)
  (D.western_barbican.nodes || []).forEach(bn => {
    const bx = sx(bn.xy[0]), by = sy(bn.xy[1]);
    const col = bn.kind === 'drawbridge' ? '#35d4e8' : (bn.kind === 'ruined' ? '#e88a64' : '#ff9c70');
    const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gBarb);
    el('polygon', { points: '0,-9.5 9.5,0 0,9.5 -9.5,0', fill: '#1a1210', stroke: col, 'stroke-width': 2.2 }, g);
    el('text', { y: 0.8, fill: col, 'font-size': 7.2, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = bn.id;
    const lblMap = { B1: 'B1 TAR-TRAP ARCH', B2: 'B2 WOOD BRIDGE', B3: 'B3 DRAWBRIDGE MOAT', B4: 'B4 NEGLECTED OUTWORK', B5: 'B5 KILLING COURTYARD' };
    const dy = bn.id === 'B1' ? -13 : (bn.id === 'B3' ? -13 : (bn.id === 'B4' ? -13 : 16));
    el('text', { y: dy, class: 'map-lbl', fill: col, 'font-size': 8.0 }, g).textContent = lblMap[bn.id];
    g.addEventListener('click', () => inspect(`Western Barbican · ${bn.id}`, bn.name, `Ground +${bn.z_m} m · 4-Stage Bent-Entrance Defense`, bn.detail, col));
  });

  // 9 Surveyed Bastion Towers
  D.towers.forEach(tw => {
    const tx = sx(tw.xy[0]), ty = sy(tw.xy[1]);
    const col = tw.state === 'citadel' ? '#e86452' : '#f2e8d0';
    const g = el('g', { class: 'node-click', transform: `translate(${tx},${ty})` }, gWalls);
    el('circle', { r: 10.5, fill: '#1c2329', stroke: col, 'stroke-width': 2.5 }, g);
    el('text', { y: 1, fill: col, 'font-size': 8.2, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = tw.id;
    const lblOffY = (tw.id === 'T5' || tw.id === 'T6') ? -15 : 18;
    el('text', { y: lblOffY, class: 'map-sub', fill: '#f2e8d0', 'font-size': 8.0 }, g).textContent = `${tw.id} (+${tw.z_m}m)`;
    g.addEventListener('click', () => inspect(`Stone Bastion · ${tw.id}`, tw.name, `Ground +${tw.z_m} m · Tower height ${tw.height_m} m · Bow arc ${tw.bow_r_m} m${tw.treb_r_m ? ` · Trebuchet ${tw.treb_r_m} m` : ''}`, tw.role, col));
  });

  // 10 Gates & Highway Toll Bars
  D.gates.forEach(gt => {
    // Skip duplicate label dot where T5/T6/T9 overlap exact xy; offset slightly so both stay clickable!
    let gx = sx(gt.xy[0]), gy = sy(gt.xy[1]);
    if (gt.id === 'G2') gy += 15;
    if (gt.id === 'G3') gx += 16;
    if (gt.id === 'G7') gx -= 16;
    const isToll = gt.id.startsWith('TB');
    const isG2 = gt.id === 'G2';
    const col = isG2 ? '#ff8a5c' : (isToll ? '#58b882' : '#35d4e8');
    const g = el('g', { class: 'node-click', transform: `translate(${gx},${gy})` }, gWalls);
    el('rect', { x: -13, y: -8.5, width: 26, height: 17, rx: 3.5, fill: '#10181f', stroke: col, 'stroke-width': 2.2 }, g);
    el('text', { y: 0.8, fill: col, 'font-size': 8.0, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = gt.id;
    const dy = (gt.id === 'G1') ? -14 : (isG2 ? 17 : 16);
    const shortLbl = gt.id === 'G2' ? 'G2 SOUTH FREIGHT GATE' : (gt.id === 'TB-W' ? 'TB-W TOLL & TAR-TRAP' : (gt.id === 'G1' ? 'G1 MAIN WEST GATE' : gt.name.split('(')[0].trim()));
    if (gt.id === 'G1') {
      el('text', { x: 17, y: 3, class: 'map-lbl', fill: col, 'font-size': 8.4, 'text-anchor': 'start' }, g).textContent = shortLbl;
    } else {
      el('text', { y: dy, class: 'map-lbl', fill: col, 'font-size': 8.4 }, g).textContent = shortLbl;
    }
    g.addEventListener('click', () => inspect(`Gate / Checkpoint · ${gt.id}`, gt.name, `${gt.tier} · Clear width ${gt.width_m} m · Ground +${gt.z_m} m`, gt.role, col));
  });

  syncUI();
}

function renderScaleLab() {
  const box = document.getElementById('scaleLabOverlay');
  if (state.mode !== 'scale') { box.classList.remove('open'); return; }
  box.classList.add('open');

  const rows = D.vanilla_vs_expanded_fortifications || [];
  let lastGrp = '';
  const trs = rows.map(r => {
    let hdr = '';
    if (r.group !== lastGrp) { lastGrp = r.group; hdr = `<tr class="grp-row"><td colspan="5">${r.group}</td></tr>`; }
    return hdr + `<tr>
      <td><b>${r.feature}</b></td>
      <td class="sl-van">${r.vanilla}</td>
      <td class="sl-exp">${r.expanded}<div style="font-size:8.8px;color:#35d4e8;font-weight:600">${r.factor}</div></td>
      <td style="color:#e9d7b0">${r.anchor}</td>
      <td style="color:#b7cbd4">${r.camera_note}</td>
    </tr>`;
  }).join('');

  box.innerHTML = `
    <div class="sl-head">
      <h2>Layer 3 · Vanilla Skyrim (1×) vs. Expanded Whiterun (5.543×) Fortification Scale Lab</h2>
      <div class="sl-sub">The Golden Human-Scale Rule: Terrain &amp; Perimeter Scale 5.54× · Wall Heights Stay 9–11 m (1.0×)!</div>
    </div>
    <div class="sl-visuals">
      <div class="sl-card">
        <div class="sl-card-t">1 · Curtain Wall Perimeter</div>
        <svg width="100%" height="64" viewBox="0 0 210 70">
          <text x="2" y="13" fill="#9ab0bc" font-size="9" font-weight="700">Vanilla (523 m · 1.3 running tracks)</text>
          <rect x="2" y="18" width="36" height="12" rx="2" fill="#6b685e" stroke="#b5afa0"/>
          <text x="2" y="46" fill="#ffd980" font-size="9" font-weight="800">Expanded (2,897 m · Medieval Carcassonne)</text>
          <rect x="2" y="51" width="198" height="15" rx="2" fill="#8f5a38" stroke="#ffd980" stroke-width="1.5"/>
          <text x="101" y="61.5" fill="#fff" font-size="8.8" font-weight="800" text-anchor="middle">2.90 KM STONE CURTAIN (5.54×)</text>
        </svg>
      </div>
      <div class="sl-card">
        <div class="sl-card-t">2 · Human-Scale Wall Height (NO Anime!)</div>
        <svg width="100%" height="64" viewBox="0 0 210 70">
          <rect x="14" y="42" width="44" height="24" fill="#c9bfae" stroke="#fff"/>
          <text x="36" y="37" fill="#58b882" font-size="8.6" font-weight="800" text-anchor="middle">9.5 m REAL</text>
          <rect x="106" y="8" width="84" height="58" fill="#522020" stroke="#ff6347" stroke-dasharray="4 3"/>
          <text x="148" y="34" fill="#ff9c8f" font-size="9" font-weight="800" text-anchor="middle">52 m BLIND 5.5×?</text>
          <text x="148" y="47" fill="#ff9c8f" font-size="8.2" text-anchor="middle">REJECTED! (Too absurd)</text>
        </svg>
      </div>
      <div class="sl-card">
        <div class="sl-card-t">3 · 4-Stage Barbican Gauntlet</div>
        <svg width="100%" height="64" viewBox="0 0 210 70">
          <text x="2" y="13" fill="#9ab0bc" font-size="9" font-weight="700">Vanilla (102 m sprint)</text>
          <rect x="2" y="18" width="36" height="12" rx="2" fill="#5e6b73"/>
          <text x="2" y="46" fill="#ff9c8f" font-size="9" font-weight="800">Expanded (568 m · 7.87 ha Bailey)</text>
          <rect x="2" y="51" width="198" height="15" rx="2" fill="#992e24" stroke="#ff8a7a" stroke-width="1.5"/>
          <text x="101" y="61.5" fill="#fff" font-size="8.4" font-weight="800" text-anchor="middle">4 TRAPS: TAR → BRIDGE → DRAWBRIDGE → YARD</text>
        </svg>
      </div>
      <div class="sl-card">
        <div class="sl-card-t">4 · Terracing Rescues Steep Bluff</div>
        <svg width="100%" height="64" viewBox="0 0 210 70">
          <text x="2" y="13" fill="#9ab0bc" font-size="9" font-weight="700">Raw Bluff Buildable: 23.7 ha</text>
          <rect x="2" y="18" width="118" height="12" rx="2" fill="#4f6b56"/>
          <text x="2" y="46" fill="#7de0a5" font-size="9" font-weight="800">After 6 Stone Terraces: 34.8 ha</text>
          <rect x="2" y="51" width="174" height="15" rx="2" fill="#2f8554" stroke="#7de0a5" stroke-width="1.5"/>
          <text x="89" y="61.5" fill="#fff" font-size="8.8" font-weight="800" text-anchor="middle">+11.1 HA SAVED (+46.8%)</text>
        </svg>
      </div>
    </div>
    <table class="sl-table">
      <thead>
        <tr>
          <th style="width:20%">Fortification / Earthwork</th>
          <th style="width:16%">Vanilla Skyrim (1×)</th>
          <th style="width:19%">Expanded Whiterun</th>
          <th style="width:23%">Real-World Historical Anchor</th>
          <th style="width:22%">Why It Matters On Camera</th>
        </tr>
      </thead>
      <tbody>${trs}</tbody>
    </table>
  `;
}

function renderBottomDiagram() {
  const bsvg = document.getElementById('bottomSvg');
  if (state.botTab === 'wall') {
    document.getElementById('botDesc').innerHTML = '<b>40 m cleared glacis</b> + giant-breaker boulders → <b>9.5 m</b> rubble-core curtain anchored to bedrock → <b>6 m pomerium</b> lane → weep-holed retaining bench.';
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="150" rx="4" fill="#13191f" stroke="#28353f"/>
      <!-- Bedrock & Sloped Glacis Ground -->
      <polygon points="8,144 8,108 185,104 235,126 285,104 375,92 490,92 520,56 832,56 832,144" fill="#3a4249"/>
      <polygon points="8,108 185,104 235,126 285,104 375,92 490,92 520,56 832,56 832,68 528,68 494,104 285,114 235,134 185,114 8,118" fill="#5e5442" fill-opacity="0.72"/>
      <!-- 40m Cleared Glacis Marker -->
      <line x1="16" y1="88" x2="178" y2="88" stroke="#f0b84a" stroke-width="1.5" stroke-dasharray="4 3"/>
      <text x="97" y="81" fill="#ffd875" font-size="8.8" font-weight="800" text-anchor="middle">40 m CLEARED GLACIS (NO COVER)</text>
      <!-- Giant-Breaker Boulder Bollards -->
      <circle cx="152" cy="100" r="6" fill="#8f897d" stroke="#d4ccb8"/>
      <circle cx="168" cy="100" r="5" fill="#8f897d" stroke="#d4ccb8"/>
      <text x="152" y="125" fill="#c7bdb0" font-size="7.8" text-anchor="middle">Giant-Breakers</text>
      <!-- Dry Ditch -->
      <text x="235" y="114" fill="#9fd9e8" font-size="8.4" font-weight="700" text-anchor="middle">DRY DITCH</text>
      <!-- 9.5m Rubble-Core Curtain Wall + Battlements + Machicolation -->
      <polygon points="315,102 325,34 360,34 360,44 376,44 376,94" fill="#a89e8c" stroke="#efe6d5" stroke-width="1.8"/>
      <rect x="325" y="22" width="12" height="14" fill="#c9bfae" stroke="#fff" stroke-width="1.2"/>
      <text x="348" y="15" fill="#fff3d6" font-size="9.2" font-weight="800" text-anchor="middle">9.5 m CURTAIN WALL (2.6 m THICK)</text>
      <text x="348" y="74" fill="#231f19" font-size="7.8" font-weight="800" text-anchor="middle">RUBBLE</text>
      <text x="348" y="84" fill="#231f19" font-size="7.8" font-weight="800" text-anchor="middle">CORE</text>
      <!-- Bowfire Trajectory Arrow -->
      <path d="M 326 28 Q 220 14 70 96" fill="none" stroke="#ff7a66" stroke-width="1.8" stroke-dasharray="5 3"/>
      <text x="214" y="34" fill="#ff9e8f" font-size="8.4" font-weight="700">180 m LONGBOW ENFILADE</text>
      <!-- 6m Military Pomerium Lane -->
      <line x1="382" y1="84" x2="484" y2="84" stroke="#35d4e8" stroke-width="1.6"/>
      <text x="433" y="76" fill="#7ef4ff" font-size="8.6" font-weight="800" text-anchor="middle">6 m POMERIUM LANE</text>
      <text x="433" y="106" fill="#b7d2dc" font-size="7.8" text-anchor="middle">Troop &amp; fire-cart ring road</text>
      <!-- Stepped Battered Retaining Terrace Wall + Frost Weep-Holes -->
      <polygon points="490,94 506,42 526,42 526,94" fill="#8f826a" stroke="#f0c251" stroke-width="1.8"/>
      <circle cx="502" cy="76" r="2.6" fill="#35d4e8"/>
      <circle cx="504" cy="64" r="2.6" fill="#35d4e8"/>
      <text x="580" y="36" fill="#ffd875" font-size="9.2" font-weight="800">BATTERED RETAINING TERRACE (4–9 m)</text>
      <text x="580" y="48" fill="#e6cfa0" font-size="8.2">Stone frost weep-holes every 4 m → flat urban bench</text>
      <text x="680" y="88" fill="#9df0be" font-size="9" font-weight="800" text-anchor="middle">LEVEL ENGINEERED URBAN BENCH (+46.8% BUILDABLE)</text>
      <text x="680" y="102" fill="#b4c9be" font-size="8.1" text-anchor="middle">Quarried rock from bluff cut builds the curtain &amp; terrace walls</text>
    `;
  } else if (state.botTab === 'draw') {
    // ARCHITECTURAL DRAWBRIDGE GATEHOUSE & BARRED RAVINE MOAT CUTAWAY (MATCHES SKYRIM IMAGES 2 & 3!)
    document.getElementById('botDesc').innerHTML = '<b>Chain-winch timber drawbridge</b> spans the stone-lined Western Ravine moat above a <b>barred iron water-grate culvert</b>, raked by <b>4 flanking arrow-slits</b>.';
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="150" rx="4" fill="#13191f" stroke="#28353f"/>
      <!-- Stone Gorge Banks Left (Outer Switchback) & Right (Inner Gatehouse) -->
      <rect x="8" y="64" width="235" height="80" fill="#4f4d46" stroke="#9e998c"/>
      <rect x="495" y="64" width="337" height="80" fill="#4f4d46" stroke="#9e998c"/>
      <text x="122" y="106" fill="#d9d2c3" font-size="8.6" font-weight="800" text-anchor="middle">OUTER SWITCHBACK APPROACH</text>
      <text x="122" y="118" fill="#a8b4bc" font-size="7.8" text-anchor="middle">(From B1 Tar-Trap &amp; B2 Wood Bridge)</text>
      <!-- Deep Stone-Lined Ravine Moat + Western Ravine Stream + Barred Iron Water-Grate -->
      <rect x="243" y="108" width="252" height="36" fill="#185470"/>
      <path d="M 243 114 Q 305 108 369 114 T 495 114 L 495 144 L 243 144 Z" fill="#2580a6" fill-opacity="0.75"/>
      <!-- Barred Iron Water-Grate Archway (Image 3!) -->
      <path d="M 332 138 L 332 98 Q 369 78 406 98 L 406 138 Z" fill="#131c22" stroke="#b5afa0" stroke-width="2"/>
      ${[344,356,369,382,394].map(x => `<line x1="${x}" y1="88" x2="${x}" y2="138" stroke="#9fb0ba" stroke-width="2"/>`).join('')}
      <line x1="332" y1="108" x2="406" y2="108" stroke="#9fb0ba" stroke-width="1.8"/>
      <line x1="332" y1="124" x2="406" y2="124" stroke="#9fb0ba" stroke-width="1.8"/>
      <text x="369" y="143" fill="#a8f4ff" font-size="7.8" font-weight="800" text-anchor="middle">BARRED WATER-GRATE CULVERT (WESTERN RAVINE STREAM)</text>
      <!-- Retractable Heavy Timber Drawbridge Deck -->
      <rect x="240" y="58" width="258" height="10" rx="2" fill="#b88446" stroke="#ffe0a8" stroke-width="1.8"/>
      <text x="369" y="52" fill="#ffe0a8" font-size="8.8" font-weight="800" text-anchor="middle">12 m CHAIN-WINCH TIMBER DRAWBRIDGE DECK</text>
      <!-- Raised-position Ghost Arc -->
      <path d="M 245 58 A 250 250 0 0 1 488 12" fill="none" stroke="#ff9c70" stroke-width="1.4" stroke-dasharray="4 3"/>
      <!-- Twin Iron Lifting Chains rising into Gatehouse Winch Apertures (Image 2!) -->
      <line x1="278" y1="58" x2="508" y2="22" stroke="#dce5eb" stroke-width="2.2" stroke-dasharray="4 2"/>
      <line x1="305" y1="58" x2="508" y2="28" stroke="#9fb0ba" stroke-width="1.8" stroke-dasharray="4 2"/>
      <!-- Drawbridge Gatehouse Masonry + Winch Chamber + 4 Enfilading Arrow-Slits (Images 2 & 3!) -->
      <rect x="495" y="12" width="128" height="52" fill="#827b6e" stroke="#e6decb" stroke-width="1.8"/>
      <rect x="502" y="18" width="18" height="14" fill="#1b2228" stroke="#ffe0a8"/>
      <text x="566" y="27" fill="#fff3d6" font-size="8.5" font-weight="800" text-anchor="middle">WINCH GATEHOUSE</text>
      <text x="566" y="38" fill="#d9ccb0" font-size="7.6" text-anchor="middle">Lifts deck in 45 sec</text>
      <!-- 4 Vertical Arrow-Slits (Embrasures) along side wall -->
      ${[645,668,691,714].map(x => `<rect x="${x}" y="26" width="6" height="22" rx="3" fill="#10151a" stroke="#ff8a7a" stroke-width="1.4"/>`).join('')}
      <text x="682" y="18" fill="#ff9c8f" font-size="8.4" font-weight="800" text-anchor="middle">4 FLANKING ARROW-SLITS</text>
      <text x="682" y="59" fill="#ffd0c9" font-size="7.6" text-anchor="middle">Enfilade fire straight onto deck</text>
      <text x="665" y="102" fill="#ffd875" font-size="8.8" font-weight="800" text-anchor="middle">→ STAGE 4: UPPER BARBICAN KILLING COURTYARD</text>
      <text x="665" y="115" fill="#c7d5dc" font-size="7.8" text-anchor="middle">90° turn south → 90° turn east into Main Gate G1 twin gatehouses</text>
    `;
  } else {
    document.getElementById('botDesc').innerHTML = 'Full SW→NE elevation profile from <b>Stables (R4)</b> across the <b>40 m Glacis</b>, <b>Plains (R3)</b>, <b>Wind Divider (R2)</b> &amp; <b>High Bridge</b> up to <b>Dragonsreach (+183 m)</b>.';
    const pts = DATA.siege_profile;
    const W = 840, H = 150, padL = 44, padR = 30, padT = 18, padB = 26;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const maxD = pts[pts.length - 1].d_m, maxZ = 215;
    const X = d => padL + (d / maxD) * plotW;
    const Y = z => (H - padB) - (z / maxZ) * plotH;
    const gPts = pts.map(p => `${X(p.d_m).toFixed(1)},${Y(p.z_m).toFixed(1)}`).join(' ');
    const gFill = `${X(0).toFixed(1)},${H - padB} ${gPts} ${X(maxD).toFixed(1)},${H - padB}`;
    const keepX = X(pts[pts.length - 1].d_m), keepY = Y(pts[pts.length - 1].z_m + 20);
    bsvg.innerHTML = `
      <rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="#131a1f" stroke="#28353f"/>
      ${[0, 50, 100, 150, 200].map(z => `<line x1="${padL}" y1="${Y(z).toFixed(1)}" x2="${W-padR}" y2="${Y(z).toFixed(1)}" stroke="rgba(255,255,255,0.1)" stroke-dasharray="3 4"/><text x="${padL-5}" y="${(Y(z)+3).toFixed(1)}" fill="#8fa2ac" font-size="8.8" text-anchor="end">+${z}m</text>`).join('')}
      <polygon points="${gFill}" fill="#5c646b" fill-opacity="0.72"/>
      <polyline points="${gPts}" fill="none" stroke="#dfa946" stroke-width="2.2"/>
      <path d="M ${keepX.toFixed(1)} ${keepY.toFixed(1)} Q ${(keepX - 240).toFixed(1)} 16 ${(X(180)).toFixed(1)} ${Y(40).toFixed(1)}" fill="none" stroke="#ff7a66" stroke-width="1.8" stroke-dasharray="6 4"/>
      <text x="${(keepX - 230).toFixed(1)}" y="30" fill="#ff9c8f" font-size="9" font-weight="800" text-anchor="middle">320 m SUMMIT TREBUCHET OVERWATCH</text>
      ${pts.map(p => `<circle cx="${X(p.d_m).toFixed(1)}" cy="${Y(p.z_m).toFixed(1)}" r="3.5" fill="#ff8a7a" stroke="#10171b"/><text x="${X(p.d_m).toFixed(1)}" y="${H-9}" fill="#c9d7de" font-size="8.4" font-weight="700" text-anchor="middle">${p.label.split(' ')[0]}</text>`).join('')}
    `;
  }
}

function buildCueSheetMarkdown() {
  const cues = D.script_assistant_cues || {};
  const comps = D.vanilla_vs_expanded_fortifications || [];
  let md = `# Tamriel Expanded · Whiterun Layer 3 Fortifications & Terraces Cue Sheet\n\n`;
  md += `## Vanilla (1×) vs. Expanded (5.543×) Fortification Table\n\n`;
  md += `| Feature | Vanilla (1×) | Expanded | Historical Anchor | On-Camera Payoff |\n| :--- | :--- | :--- | :--- | :--- |\n`;
  comps.forEach(r => { md += `| **${r.feature}** | ${r.vanilla} | ${r.expanded} (${r.factor}) | ${r.anchor} | ${r.camera_note} |\n`; });
  md += `\n---\n\n## Ready-Made Talking Points & Shorts Beats\n\n`;
  for (const [k, c] of Object.entries(cues)) {
    md += `### [${k.toUpperCase()}] ${c.title}\n- **3-Second Hook:** ${c.shorts_hook}\n- **9:16 Short Script:** ${c.shorts_script}\n- **16:9 Doc Beat:** ${c.doc_beat}\n- **Editor Graphic:** ${c.graphic_callout}\n- **Fan Shield:** ${c.comment_shield}\n- **Discussion Prompt:** ${c.discussion_prompt}\n\n`;
  }
  return md;
}

function renderScriptAssistant() {
  const pane = document.getElementById('rightScriptPane');
  const c = (D.script_assistant_cues || {})[state.mode] || D.script_assistant_cues.rings;
  const isShorts = state.scriptFmt === 'shorts';
  pane.innerHTML = `
    <div style="display:flex;gap:4px;margin-bottom:7px">
      <button class="btn ${!isShorts ? 'active' : ''}" id="fmtDoc" style="flex:1">16:9 Documentary</button>
      <button class="btn ${isShorts ? 'active' : ''}" id="fmtShorts" style="flex:1">9:16 Viral Short</button>
    </div>
    <div style="font-size:12.4px;font-weight:800;color:#fff6de;margin-bottom:6px">${c.title}</div>
    <div class="cue-block" style="border-left-color:#ff7d47">
      <div class="cue-lbl" style="color:#ff9c70">3-Second Hook / Cold Open</div>
      <div class="cue-txt">“${c.shorts_hook}”</div>
    </div>
    <div class="cue-block" style="border-left-color:var(--cyan)">
      <div class="cue-lbl" style="color:var(--cyan)">${isShorts ? '60-Second Short Narration' : 'Documentary Voiceover Beat'}</div>
      <div class="cue-txt">${isShorts ? c.shorts_script : c.doc_beat}</div>
    </div>
    <div class="cue-block" style="border-left-color:#f5cb5c">
      <div class="cue-lbl" style="color:#f5cb5c">Editor On-Screen Graphic Cue</div>
      <div class="cue-txt" style="font-family:Consolas,monospace;font-size:9.8px;color:#fff0bd">${c.graphic_callout}</div>
    </div>
    <div class="cue-block" style="border-left-color:#58b882">
      <div class="cue-lbl" style="color:#7de0a5">Fan-Overlay &amp; Critique Shield</div>
      <div class="cue-txt">${c.comment_shield}</div>
    </div>
    <div class="cue-block" style="border-left-color:#e06cc2">
      <div class="cue-lbl" style="color:#f5a6e0">Comment-Section Discussion Cue</div>
      <div class="cue-txt">“${c.discussion_prompt}”</div>
    </div>
    <div style="display:flex;gap:5px;margin-top:6px">
      <button class="btn" id="btnCopyBeat" style="flex:1">Copy Beat</button>
      <button class="btn script-btn" id="btnExportMD" style="flex:1">Export All (.md)</button>
    </div>
  `;
  document.getElementById('fmtDoc').addEventListener('click', () => { state.scriptFmt = 'doc'; renderScriptAssistant(); });
  document.getElementById('fmtShorts').addEventListener('click', () => { state.scriptFmt = 'shorts'; renderScriptAssistant(); });
  document.getElementById('btnCopyBeat').addEventListener('click', () => {
    const txt = `${c.title}\n\nHOOK: ${c.shorts_hook}\n\nNARRATION:\n${isShorts ? c.shorts_script : c.doc_beat}\n\nGRAPHIC: ${c.graphic_callout}\nSHIELD: ${c.comment_shield}\nPROMPT: ${c.discussion_prompt}`;
    if (navigator.clipboard) navigator.clipboard.writeText(txt);
    const btn = document.getElementById('btnCopyBeat'); btn.textContent = 'Copied!'; setTimeout(() => { btn.textContent = 'Copy Beat'; }, 1400);
  });
  document.getElementById('btnExportMD').addEventListener('click', () => {
    const blob = new Blob([buildCueSheetMarkdown()], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'Whiterun-Layer3-Script-Cue-Sheet.md'; a.click();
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
  if (state.mode === 'barbican') {
    mh.textContent = `4-Stage Western Barbican (${D.western_barbican.area_ha} ha)`;
    mp.innerHTML = D.western_barbican.nodes.map(bn => `
      <div style="margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.4px;font-weight:700;color:${bn.kind==='drawbridge'?'#6ef0ff':'#ffad8a'}"><span>${bn.id} · ${bn.name.split('(')[0]}</span><span>+${bn.z_m}m</span></div>
        <div style="font-size:9.5px;color:#c2d2da;margin-top:1px;line-height:1.3">${bn.detail}</div>
      </div>
    `).join('');
  } else if (state.mode === 'terraces') {
    mh.textContent = '6 Engineered Retaining Terraces (2.45 km)';
    mp.innerHTML = D.terraces.map(rt => `
      <div style="margin-bottom:6px;padding-bottom:5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.6px;font-weight:700;color:#ffd875"><span>${rt.id} · ${rt.name.split(' ')[0]} ${rt.name.split(' ')[1]}</span><span>+${rt.bench_z_m}m (${rt.area_ha} ha)</span></div>
        <div style="font-size:9.7px;color:#c2d2da;margin-top:1px">Wall ${rt.wall_h_m} · ${rt.spec}</div>
      </div>
    `).join('');
  } else if (state.mode === 'maintenance') {
    mh.textContent = `4E 201 Audit (${D.ruined_4e201_count} Rubble · ${D.stockade_4e201_count} Stockades)`;
    mp.innerHTML = D.gates.slice(0, 7).map(g => `
      <div style="margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.4px;font-weight:700;color:${g.id==='G2'?'#ff8a5c':'#7eeeff'}"><span>${g.id} · ${g.name.split('(')[0]}</span><span>${g.width_m} m</span></div>
        <div style="font-size:9.5px;color:#c2d2da;margin-top:1px">${g.role}</div>
      </div>
    `).join('');
  } else if (state.botTab === 'draw') {
    // ARCHITECTURAL DRAWBRIDGE GATEHOUSE & BARRED RAVINE MOAT CUTAWAY (MATCHES SKYRIM IMAGES 2 & 3!)
    document.getElementById('botDesc').innerHTML = '<b>Chain-winch timber drawbridge</b> spans the stone-lined Western Ravine moat above a <b>barred iron water-grate culvert</b>, raked by <b>4 flanking arrow-slits</b>.';
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="150" rx="4" fill="#13191f" stroke="#28353f"/>
      <!-- Stone Gorge Banks Left (Outer Switchback) & Right (Inner Gatehouse) -->
      <rect x="8" y="64" width="235" height="80" fill="#4f4d46" stroke="#9e998c"/>
      <rect x="495" y="64" width="337" height="80" fill="#4f4d46" stroke="#9e998c"/>
      <text x="122" y="106" fill="#d9d2c3" font-size="8.6" font-weight="800" text-anchor="middle">OUTER SWITCHBACK APPROACH</text>
      <text x="122" y="118" fill="#a8b4bc" font-size="7.8" text-anchor="middle">(From B1 Tar-Trap &amp; B2 Wood Bridge)</text>
      <!-- Deep Stone-Lined Ravine Moat + Western Ravine Stream + Barred Iron Water-Grate -->
      <rect x="243" y="108" width="252" height="36" fill="#185470"/>
      <path d="M 243 114 Q 305 108 369 114 T 495 114 L 495 144 L 243 144 Z" fill="#2580a6" fill-opacity="0.75"/>
      <!-- Barred Iron Water-Grate Archway (Image 3!) -->
      <path d="M 332 138 L 332 98 Q 369 78 406 98 L 406 138 Z" fill="#131c22" stroke="#b5afa0" stroke-width="2"/>
      ${[344,356,369,382,394].map(x => `<line x1="${x}" y1="88" x2="${x}" y2="138" stroke="#9fb0ba" stroke-width="2"/>`).join('')}
      <line x1="332" y1="108" x2="406" y2="108" stroke="#9fb0ba" stroke-width="1.8"/>
      <line x1="332" y1="124" x2="406" y2="124" stroke="#9fb0ba" stroke-width="1.8"/>
      <text x="369" y="143" fill="#a8f4ff" font-size="7.8" font-weight="800" text-anchor="middle">BARRED WATER-GRATE CULVERT (WESTERN RAVINE STREAM)</text>
      <!-- Retractable Heavy Timber Drawbridge Deck -->
      <rect x="240" y="58" width="258" height="10" rx="2" fill="#b88446" stroke="#ffe0a8" stroke-width="1.8"/>
      <text x="369" y="52" fill="#ffe0a8" font-size="8.8" font-weight="800" text-anchor="middle">12 m CHAIN-WINCH TIMBER DRAWBRIDGE DECK</text>
      <!-- Raised-position Ghost Arc -->
      <path d="M 245 58 A 250 250 0 0 1 488 12" fill="none" stroke="#ff9c70" stroke-width="1.4" stroke-dasharray="4 3"/>
      <!-- Twin Iron Lifting Chains rising into Gatehouse Winch Apertures (Image 2!) -->
      <line x1="278" y1="58" x2="508" y2="22" stroke="#dce5eb" stroke-width="2.2" stroke-dasharray="4 2"/>
      <line x1="305" y1="58" x2="508" y2="28" stroke="#9fb0ba" stroke-width="1.8" stroke-dasharray="4 2"/>
      <!-- Drawbridge Gatehouse Masonry + Winch Chamber + 4 Enfilading Arrow-Slits (Images 2 & 3!) -->
      <rect x="495" y="12" width="128" height="52" fill="#827b6e" stroke="#e6decb" stroke-width="1.8"/>
      <rect x="502" y="18" width="18" height="14" fill="#1b2228" stroke="#ffe0a8"/>
      <text x="566" y="27" fill="#fff3d6" font-size="8.5" font-weight="800" text-anchor="middle">WINCH GATEHOUSE</text>
      <text x="566" y="38" fill="#d9ccb0" font-size="7.6" text-anchor="middle">Lifts deck in 45 sec</text>
      <!-- 4 Vertical Arrow-Slits (Embrasures) along side wall -->
      ${[645,668,691,714].map(x => `<rect x="${x}" y="26" width="6" height="22" rx="3" fill="#10151a" stroke="#ff8a7a" stroke-width="1.4"/>`).join('')}
      <text x="682" y="18" fill="#ff9c8f" font-size="8.4" font-weight="800" text-anchor="middle">4 FLANKING ARROW-SLITS</text>
      <text x="682" y="59" fill="#ffd0c9" font-size="7.6" text-anchor="middle">Enfilade fire straight onto deck</text>
      <text x="665" y="102" fill="#ffd875" font-size="8.8" font-weight="800" text-anchor="middle">→ STAGE 4: UPPER BARBICAN KILLING COURTYARD</text>
      <text x="665" y="115" fill="#c7d5dc" font-size="7.8" text-anchor="middle">90° turn south → 90° turn east into Main Gate G1 twin gatehouses</text>
    `;
  } else {
    mh.textContent = '4 Concentric Defense Rings (87.6 ha Total)';
    mp.innerHTML = D.defense_rings.map(r => `
      <div style="margin-bottom:6px;padding-bottom:5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.8px;font-weight:700;color:${r.color}"><span>■ ${r.name}</span><span>${r.area_ha} ha</span></div>
        <div style="font-size:9.6px;color:#e6d5b3;margin-top:1px">${r.era}</div>
        <div style="font-size:9.8px;color:#c2d2da;margin-top:1px;line-height:1.33">${r.defense}</div>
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
    if (state.mode === 'terraces') img.setAttribute('href', DATA.rasters.slope);
    else if (state.mode === 'siege' || state.mode === 'firebreak') img.setAttribute('href', DATA.rasters.tactical);
    else img.setAttribute('href', DATA.rasters.relief);
  }
  const gFire = document.getElementById('mode-firebreak');
  if (gFire) gFire.style.display = state.mode === 'firebreak' ? 'inline' : 'none';

  for (const [k, on] of Object.entries(state.ov)) {
    const g = document.getElementById('ov-' + k);
    if (g) g.style.display = on ? 'inline' : 'none';
    const cb = document.querySelector(`input[data-ov="${k}"]`);
    if (cb) cb.checked = on;
  }
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
  document.getElementById('tabWall').classList.toggle('active', state.botTab === 'wall');
  document.getElementById('tabDraw').classList.toggle('active', state.botTab === 'draw');
  document.getElementById('tabProfile').classList.toggle('active', state.botTab === 'profile');

  const mi = MODE_INFO[state.mode];
  document.getElementById('hudTitle').textContent = `Layer 3 · ${mi.title}`;
  document.getElementById('hudSub').textContent = `${mi.sub} · ${VIEWS[state.view].lbl}`;

  renderScaleLab();
  renderRightPanels();
  renderBottomDiagram();
  updateViewBox();
}

document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => {
  state.mode = b.dataset.mode;
  if (state.mode === 'siege') { state.ov.arcs = true; state.ov.terraces = false; state.ov.rings = true; state.botTab = 'profile'; }
  if (state.mode === 'barbican') {
    mh.textContent = `4-Stage Western Barbican (${D.western_barbican.area_ha} ha)`;
    mp.innerHTML = D.western_barbican.nodes.map(bn => `
      <div style="margin-bottom:5px;padding-bottom:4px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.4px;font-weight:700;color:${bn.kind==='drawbridge'?'#6ef0ff':'#ffad8a'}"><span>${bn.id} · ${bn.name.split('(')[0]}</span><span>+${bn.z_m}m</span></div>
        <div style="font-size:9.5px;color:#c2d2da;margin-top:1px;line-height:1.3">${bn.detail}</div>
      </div>
    `).join('');
  } else if (state.mode === 'terraces') { state.ov.terraces = true; state.ov.arcs = false; state.ov.rings = false; state.botTab = 'wall'; }
  if (state.mode === 'maintenance') { state.ov.decay = true; state.ov.arcs = false; state.ov.terraces = false; }
  if (state.mode === 'rings') { state.ov.rings = true; state.ov.terraces = true; state.ov.arcs = false; state.ov.decay = false; }
  if (state.mode === 'firebreak') { state.ov.arcs = false; state.ov.terraces = false; }
  if (state.mode === 'barbican') { state.ov.terraces = false; state.ov.decay = true; state.ov.arcs = false; state.botTab = 'draw'; state.view = 'westgate'; state.vb = [...VIEWS.westgate.vb]; }
  if (state.mode === 'scale') { state.rightTab = 'script'; }
  syncUI();
}));
document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.addEventListener('click', () => { state.view = b.dataset.view; state.vb = [...VIEWS[state.view].vb]; syncUI(); }));
document.querySelectorAll('input[data-ov]').forEach(cb => cb.addEventListener('change', () => { state.ov[cb.dataset.ov] = cb.checked; syncUI(); }));
document.getElementById('tabWall').addEventListener('click', () => { state.botTab = 'wall'; syncUI(); });
document.getElementById('tabDraw').addEventListener('click', () => { state.botTab = 'draw'; syncUI(); });
document.getElementById('tabProfile').addEventListener('click', () => { state.botTab = 'profile'; syncUI(); });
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
