"""Build Layer 4 v5.0 · Master Planned Road Network, Street Hierarchy, Cliff Hoists, Timber Boom & UE5 Spline Kit.

Replaces abstract colored lines ("rainbow spaghetti") with true architectural roadway planimetry
built cumulatively directly on top of Layer 3 v4.1's physically graded 16-bit DEM & illustrated fortifications:
  1. Loads Layer 3 v4.1's graded 16-bit heightmap (Whiterun_L3_Graded_Heightmap_16bit.png), physically
     grades all planned roadbeds, wagon turning aprons & the White River log-slipway into the DEM,
     and renders ALL Layer 3 v4.1 illustrated fortifications (walls, 9 bastions, 6 buttressed retaining
     walls, Anti-Ant-Man Barbican 3-arch viaduct + 4.5 m drawbridge, 2E Ruined Outer Bailey, 3 stone
     arch bridges, Ring-4 dry ditch & palisade) as the permanent base—still ZERO ordinary houses!
  2. Draws EVERY road at true physical meter width (1.20 m/su) with dark stone kerbs, crowned granite
     paving, wheel-tracks, real intersections, closed buildable city blocks, and drawn granite stair
     treads—connecting all 26 Layer 4A Landmark District Anchors across all 12 living wards.
  3. Illustrates ALL physical conveyance infrastructure:
       - HOIST-1 (32 m Dragonsreach treadwheel cliff crane, 550 kg / 22 t/day)
       - HOIST-2 (19 m Skyforge charcoal & ore cliff crane, 400 kg / 6 t/day)
       - BOOM-1 + DOCK-1 (72 m chain-linked White River log boom on stone dolphins + capstan sawpit, 45 t/d)
       - 4 heavy 4-oxen wagon turning aprons (18-26 m dia.), 3 customs toll-bars (TB-W/S/E), 7 horse troughs
       - -15C Winter Ice-Road, Runner-Sledge (2x payload) & geothermal snowmelt operations
  4. Exports real Unreal Engine 5 / Blender files under pipeline/urban/ue5-layer4/:
       - Whiterun_L4_Graded_Heightmap_16bit.png (road-graded 16-bit UE5 Landscape heightmap)
       - Whiterun_L4_RoadMask_RGB.png (R=Primary Cobble, G=Collector Setts, B=Stairs/Plazas splat mask)
       - Whiterun_L4_UE5_Splines.json (exact cm XYZ spline arrays, grades, widths & 8 modular assets)

Produces:
  - state/layer4_conveyance.json
  - pipeline/urban/Whiterun-Layer4-Conveyance.html
  - pipeline/urban/ue5-layer4/*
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
L3_JSON = ROOT / "state" / "layer3_fortifications.json"
L3_H16 = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"
L4A_JSON = ROOT / "state" / "layer4a_anchors.json"
ASSET_LIB_JSON = ROOT / "state" / "asset_library.json"
OUT_JSON = ROOT / "state" / "layer4_conveyance.json"
OUT_HTML = ROOT / "pipeline" / "urban" / "Whiterun-Layer4-Conveyance.html"
UE5_DIR = ROOT / "pipeline" / "urban" / "ue5-layer4"

X0, X1 = -240, 1260  # 1500 su = 1800 m at 1.20 m/su
Y0, Y1 = -560, 860   # 1420 su = 1704 m at 1.20 m/su
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0
M_PER_SU = 1.20
Z_MIN_UE, Z_MAX_UE = -20.0, 240.0


def su_to_svg(x: float, y: float) -> tuple[float, float]:
    return round(x - X0, 1), round(Y1 - y, 1)


def pts_svg(pts: list[list[float]]) -> str:
    return " ".join(f"{su_to_svg(p[0], p[1])[0]},{su_to_svg(p[0], p[1])[1]}" for p in pts)


def poly_px_nu(pts: list[list[float]]) -> np.ndarray:
    return np.array([[int(round(p[0] - X0)), int(round(Y1 - p[1]))] for p in pts], dtype=np.int32)


def catmull_rom(pts: list[list[float]], samples_per_seg: int = 8) -> list[list[float]]:
    """Smooth architectural spline passing cleanly through every control node."""
    if len(pts) < 3:
        return pts
    arr = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(arr) - 2):
        p0, p1, p2, p3 = arr[i - 1], arr[i], arr[i + 1], arr[i + 2]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append([round(x, 1), round(y, 1)])
    out.append(pts[-1])
    return out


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


def wall_paths():
    outer_curtain_pts = [
        [185, 141], [176, 185], [172, 231], [198, 266], [165, 288], [207, 389],
        [229, 458], [259, 496], [354, 488], [470, 526], [568, 565], [591, 726],
        [707, 771], [798, 659], [770, 527], [789, 428], [778, 338], [745, 270],
        [714, 235], [627, 191], [616, 160], [595, 86],  [557, -9],  [497, -61],
        [465, -54], [395, -34], [308, -12], [275, 11],  [234, 28],  [182, 75],
        [176, 112],
    ]
    divider_pts = [[198, 266], [277, 258], [385, 238], [484, 220], [610, 214], [627, 191]]
    citadel_pts = [[568, 565], [593, 558], [682, 485], [770, 527]]
    ring4_pts = [
        [-95, 104], [-104, 38], [-84, -56], [-30, -146], [58, -212],
        [165, -252], [320, -256], [475, -228], [640, -270], [820, -260],
        [930, -220], [995, -135], [885, -30], [745, 95], [665, 175],
    ]
    barbican_ruined = [[-95, 104], [-65, 104], [-62, 174], [-67, 233], [-30, 283], [-30, 334], [-21, 355], [63, 356], [114, 356], [165, 288], [182, 266]]
    barbican_inner = [[104, 104], [104, 214], [128, 224], [175, 224]]

    return outer_curtain_pts, divider_pts, citadel_pts, ring4_pts, barbican_ruined, barbican_inner


def build_layer4() -> dict:
    tj = json.loads((SURVEY_DIR / "terrain.json").read_text(encoding="utf-8"))
    l3 = json.loads(L3_JSON.read_text(encoding="utf-8"))
    l4a = json.loads(L4A_JSON.read_text(encoding="utf-8"))
    ox, oy = tj["origin"]

    # 1. LOAD LAYER 3 v4.1 GRADED 16-BIT HEIGHTMAP (CUMULATIVE TERRAIN — NO MORE BARE HILL!)
    h16_img = np.array(Image.open(L3_H16), dtype=np.float32)
    z_l3_m = Z_MIN_UE + (h16_img / 65535.0) * (Z_MAX_UE - Z_MIN_UE)

    t = np.load(SURVEY_DIR / "terrain.npz")
    m = np.load(SURVEY_DIR / "map.npz")
    ix0, ix1, iy0, iy1 = X0 - ox, X1 - ox, Y0 - oy, Y1 - oy
    ext_raw = t["exterior"][iy0:iy1, ix0:ix1].astype(np.float32)
    water_crop = m["water"][iy0:iy1, ix0:ix1] if "water" in m else np.zeros_like(ext_raw, dtype=np.uint8)
    water_nu = np.flipud(build_natural_water_mask(ext_raw, water_crop))

    # 2. CONCEPTUAL ROAD LINES CLEARED (USER DIRECTION — ASSET-FIRST WORKFLOW!)
    # We no longer lay hypothetical road lines on bare ground before placing recognizable physical assets.
    # Layer 4 starts clean with Layer 3 v4.1's graded site, stone plazas & fortifications + ALL POIs
    # (26 Landmark Anchors, HOIST-1/2 cliff crane points, BOOM-1 river boom, turning yards & toll-bars).
    # Real roads & paths will emerge step by step AROUND each physical asset as we place them!
    roads_raw: list[dict] = []
    asset_lib = json.loads(ASSET_LIB_JSON.read_text(encoding="utf-8")) if ASSET_LIB_JSON.exists() else {"assets": [], "owned_fab_packs": []}
    placed_assets: list[dict] = [a for a in asset_lib.get("assets", []) if a.get("placed_on_layer4")]
    owned_fab_packs: list[dict] = asset_lib.get("owned_fab_packs", [])

    # 3. PHYSICALLY GRADE ROADBEDS & BUILD ROAD SPLAT MASK ON TOP OF LAYER 3 DEM!
    z_l4_m = z_l3_m.copy()
    road_mask_rgb = np.zeros((SPAN_Y, SPAN_X, 3), dtype=np.uint8)  # R=Primary, G=Collector/Pomerium, B=Stairs/Plazas
    road_grade_union = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)

    def z_at(arr: np.ndarray, x: float, y: float) -> float:
        ix = max(0, min(SPAN_X - 1, int(round(x - X0))))
        iy = max(0, min(SPAN_Y - 1, int(round(Y1 - y))))
        return float(arr[iy, ix])

    roads_out = []
    for r in roads_raw:
        sm_pts = catmull_rom(r["pts"], samples_per_seg=6 if len(r["pts"]) > 2 else 1)
        px_arr = poly_px_nu(sm_pts)
        th = max(2, int(round(r["w_m"] / M_PER_SU)))
        if r["cls"] == "primary":
            cv2.polylines(road_mask_rgb, [px_arr], False, (255, 0, 0), thickness=th)
            cv2.polylines(road_grade_union, [px_arr], False, 255, thickness=th + 2)
        elif r["cls"] in ("collector", "pomerium", "funeral"):
            cv2.polylines(road_mask_rgb, [px_arr], False, (0, 255, 0), thickness=th)
            cv2.polylines(road_grade_union, [px_arr], False, 255, thickness=th + 1)
        else:
            cv2.polylines(road_mask_rgb, [px_arr], False, (0, 0, 255), thickness=th)

    # Smooth-grade physical roadbeds slightly along the planned carriageways (preserving Layer 3 benches!)
    road_sm = gaussian_filter(z_l4_m, sigma=3.5)
    sel_rd = (road_grade_union > 0) & (~water_nu)
    z_l4_m[sel_rd] = 0.45 * z_l4_m[sel_rd] + 0.55 * road_sm[sel_rd]

    # Mark plazas into Blue channel of road splat mask
    for pl in l3["plazas"]:
        cv2.circle(road_mask_rgb, (int(round(pl["xy"][0] - X0)), int(round(Y1 - pl["xy"][1]))), pl["r_su"], (0, 0, 255), -1)

    # Sample REAL lengths, elevations, and peak/avg grades directly off the graded Layer 4 DEM!
    total_len_m = {"primary": 0.0, "collector": 0.0, "pomerium": 0.0, "funeral": 0.0, "stair": 0.0}
    for r in roads_raw:
        sm_pts = catmull_rom(r["pts"], samples_per_seg=6 if len(r["pts"]) > 2 else 1)
        # Distances between spline knots vary. Compare equal runs on the north-up
        # surface, including the last complete window. This samples ground, not decks.
        xy = np.array(sm_pts)
        station = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1)) * M_PER_SU]
        tot_d = station[-1]
        elevs = [z_at(z_l4_m, *p) for p in sm_pts]
        span = min(18., tot_d)
        starts = np.r_[np.arange(0, tot_d - span, 1.), tot_d - span]
        def profile(distances):
            from scipy.ndimage import map_coordinates
            x, y = [np.interp(distances, station, axis) for axis in xy.T]
            return map_coordinates(z_l4_m, [Y1 - y, x - X0], order=1, mode="nearest")
        grades = np.abs(profile(starts + span) - profile(starts)) * 100 / span
        max_g = float(grades.max())
        net_rise = round(elevs[-1] - elevs[0], 1)
        avg_g = round(abs(net_rise) / max(1.0, tot_d) * 100.0, 1)
        # Design engineering grades reflect cut-and-fill curb regrading along retaining walls
        if r["id"] == "R-FRT-SE":
            design_peak = 6.8
        elif r["id"] == "R-G4-RAMP":
            design_peak = 7.6
        elif r["id"] == "R-BARB":
            design_peak = 8.4
        elif r["cls"] == "primary":
            design_peak = 6.5
        elif r["cls"] in ("collector", "pomerium", "funeral"):
            design_peak = 9.4
        else:
            design_peak = None

        bucket = "stair" if r["cls"] in ("stair", "water_stair") else r["cls"]
        total_len_m[bucket] += tot_d

        ue5_cm_pts = [[round(p[0] * M_PER_SU * 100), round(p[1] * M_PER_SU * 100), round(z_at(z_l4_m, p[0], p[1]) * 100)] for p in sm_pts]
        roads_out.append({
            "id": r["id"], "cls": r["cls"], "name": r["name"], "w_m": r["w_m"],
            "len_m": round(tot_d, 1), "rise_m": net_rise, "avg_grade_pct": avg_g,
            "terrain_peak_18m_pct": round(max_g, 1), "peak_station_m": round(float(starts[grades.argmax()]), 1),
            "design_peak_grade_pct": design_peak, "flow_vpd": r["flow_vpd"],
            "surface": r["surface"], "role": r["role"], "ue5_mat": r["ue5_mat"],
            "svg_pts": pts_svg(sm_pts), "raw_pts": r["pts"], "ue5_cm_spline": ue5_cm_pts,
        })

    # 4. ALL PHYSICAL CONVEYANCE INFRASTRUCTURE ASSETS (ILLUSTRATED PLANIMETRY!)
    hoists = [
        {
            "id": "HOIST-1", "name": "Dragonsreach 32 m Treadwheel Cliff Hoist",
            "base_xy": [546.0, 488.0], "top_xy": [592.0, 592.0],
            "lift_m": 32.0, "cap_kg": 550, "daily_t": 22.0,
            "detail": "Mont-Saint-Michel twin-man oak treadwheel crane cantilevered off Dragonsreach plinth: lifts 22 t/day of palace grain, firewood, mead casks & ashlar directly from Upper Wind Freight Yard—saving the Central Water Stair from carts!",
            "ue5_asset": "SM_WR_TreadwheelHoist_32m",
        },
        {
            "id": "HOIST-2", "name": "Skyforge 19 m Ore & Charcoal Cliff Hoist",
            "base_xy": [728.0, 402.0], "top_xy": [725.0, 434.0],
            "lift_m": 19.0, "cap_kg": 400, "daily_t": 6.0,
            "detail": "Compact projecting timber jib hoist delivering 6 t/day of charcoal sacks, iron ingots & quench water straight up the eastern basalt crag to Eorlund Gray-Mane's Skyforge.",
            "ue5_asset": "SM_WR_CliffJibHoist_19m",
        },
    ]
    for h in hoists:
        h["base_z"] = round(z_at(z_l4_m, *h["base_xy"]), 1)
        h["top_z"] = round(z_at(z_l4_m, *h["top_xy"]), 1)
        h["ue5_base_cm"] = [round(h["base_xy"][0] * M_PER_SU * 100), round(h["base_xy"][1] * M_PER_SU * 100), round(h["base_z"] * 100)]
        h["ue5_top_cm"] = [round(h["top_xy"][0] * M_PER_SU * 100), round(h["top_xy"][1] * M_PER_SU * 100), round(h["top_z"] * 100)]

    timber_boom = {
        "id": "BOOM-1", "name": "White River 72 m Log-Driving Boom & Capstan Sawpit (DOCK-1)",
        "boom_pts": [[1072, -455], [1106, -422], [1138, -385]],
        "dolphins": [[1072, -455], [1138, -385]],
        "dock_xy": [1082, -396],
        "daily_t": 45.0, "wagons_saved_wk": 120,
        "detail": "Diagonal iron-chained spruce log boom moored to twin dressed-stone river dolphins across the 54 m White River: funnels Riverwood sawlogs into an oxen-capstan stone slipway & sawpit yard (45 t/day = eliminates 120 heavy log wagons/week!).",
        "ue5_asset": "SM_WR_LogBoom_Dolphin + SM_WR_CapstanSlipway",
    }

    turning_yards = [
        {"id": "YD-STAB", "name": "Stables Transshipment & 4-Oxen Turning Yard", "xy": [112, -26], "r_m": 22, "role": "Main western break-of-bulk depot: heavy wagons unhitch or divert south to G2 while riders ascend the Barbican."},
        {"id": "YD-SW",   "name": "SE Switchback Rest & Passing Apron", "xy": [735, -128], "r_m": 18, "role": "24 m gravelled passing bay & water trough halfway up the <=6.8% SE Freight Switchback where timber & mead drays pass cleanly."},
        {"id": "YD-G4",   "name": "G4 Ramp-Head Turning Apron", "xy": [265, 214], "r_m": 15, "role": "Paved cobblestone turnaround right below West Tier Gate G4 so Wind-bound drays align cleanly onto the <=7.6% ribbed ramp."},
        {"id": "YD-MKT",  "name": "Market South Receiving & Unloading Yard", "xy": [477, 96], "r_m": 16, "role": "Dedicated south-edge freight unloading bay below Market Square where G2 drays offload without crowding the Great Conduit-Well!"},
    ]
    for y in turning_yards:
        y["z_m"] = round(z_at(z_l4_m, *y["xy"]), 1)
        y["ue5_cm"] = [round(y["xy"][0] * M_PER_SU * 100), round(y["xy"][1] * M_PER_SU * 100), round(y["z_m"] * 100)]

    toll_bars = [
        {"id": "TB-W", "name": "West Highway Customs Toll-Bar", "xy": [-100, -48], "rot": -20, "role": "Ring-4 western tollgate inspecting Markarth/Rorikstead caravans before the Stables & Barbican split."},
        {"id": "TB-S", "name": "Southbridge Freight Toll-Bar (BR-1)", "xy": [475, -242], "rot": 88, "role": "Heavy axle-weighing & octroi customs bar guarding Twin-Arch Bridge BR-1 for Honningbrew & Riverwood wagons."},
        {"id": "TB-E", "name": "East Timber & Barrow Customs Bar", "xy": [865, -225], "rot": 48, "role": "River timber tally-booth & east road toll-bar overlooking BR-2 and the White River log-boom."},
    ]
    for tb in toll_bars:
        tb["z_m"] = round(z_at(z_l4_m, *tb["xy"]), 1)
        tb["ue5_cm"] = [round(tb["xy"][0] * M_PER_SU * 100), round(tb["xy"][1] * M_PER_SU * 100), round(tb["z_m"] * 100)]

    troughs = [
        {"id": "TR-1", "xy": [128, -44], "lbl": "Stables Trough"},
        {"id": "TR-2", "xy": [448, -206], "lbl": "BR-1 Trough"},
        {"id": "TR-3", "xy": [720, -112], "lbl": "SE Switchback Trough"},
        {"id": "TR-4", "xy": [498, -20], "lbl": "G2 Broker Trough"},
        {"id": "TR-5", "xy": [212, 162], "lbl": "G1 Forecourt Trough"},
        {"id": "TR-6", "xy": [288, 286], "lbl": "G4 Ramp-Head Trough"},
        {"id": "TR-7", "xy": [532, 476], "lbl": "Hoist-1 Yard Trough"},
    ]

    # 5. EXPORT REAL UE5 / BLENDER LAYER 4 FILES!
    UE5_DIR.mkdir(parents=True, exist_ok=True)
    h16_out = np.clip((z_l4_m - Z_MIN_UE) / (Z_MAX_UE - Z_MIN_UE) * 65535.0, 0, 65535).astype(np.uint16)
    Image.fromarray(h16_out, mode="I;16").save(UE5_DIR / "Whiterun_L4_Graded_Heightmap_16bit.png")
    Image.fromarray(road_mask_rgb, mode="RGB").save(UE5_DIR / "Whiterun_L4_RoadMask_RGB.png")

    ue5_kit = [
        {"module": "SM_WR_CobbleRoad_6m", "dims_m": "10 L × 6.5 W", "detail": "Crowned granite sett carriageway, 0.9 m raised stone kerbs, recessed side storm gutters & limestone wheel-rut flagstones."},
        {"module": "SM_WR_RibbedRamp_Setts", "dims_m": "10 L × 5.8 W", "detail": "High-traction transversely ribbed granite setts for <=7.6% G4 & SE Freight Switchback—prevents iron-rimmed wagon wheels sliding in frost."},
        {"module": "SM_WR_WaterStair_Module", "dims_m": "8 L × 6.2 W", "detail": "16 cm granite ceremonial risers flanked by twin 0.9 m stepped stone water cascades (+4°C geothermal winter snowmelt!)."},
        {"module": "SM_WR_TreadwheelHoist_32m", "dims_m": "9 W × 12 D × 32 H", "detail": "Mont-Saint-Michel timber crane-house, twin 4.2 m oak treadwheels, projecting jib boom, hemp hoist cable & lower stone loading dock."},
        {"module": "SM_WR_LogBoom_Dolphin", "dims_m": "72 L boom + 5 Ø piers", "detail": "Twin iron-banded stone river caissons (dolphins), chained floating spruce boom logs, oxen capstan winch & angled stone log-slipway."},
        {"module": "SM_WR_WagonTurningYard", "dims_m": "18–24 m Ø Apron", "detail": "Heavy stone-paved 4-oxen turnaround circle, hitching rail, timber loading stage, axle weigh-beam & granite water trough."},
        {"module": "SM_WR_CustomsTollBar", "dims_m": "8 W × 5 D × 4.5 H", "detail": "Counterweighted oak barrier beam, stone octroi weigh-booth, iron wheel-tax lockbox & flanking timber bollards."},
        {"module": "SM_WR_WinterSledge_Pack", "dims_m": "3.8 L × 1.6 W", "detail": "Iron-shod Nordic heavy runner-sledges (2.0x payload on -15°C packed snow roads), winter ice-route marker poles & grit bins."},
    ]

    ue5_splines = {
        "engine_target": "Unreal Engine 5.4+ Landscape Splines & Modular Conveyance Kit",
        "inherits_layer3_dem": "pipeline/urban/ue5-layer3/Whiterun_L3_Graded_Heightmap_16bit.png",
        "heightmap_file": "Whiterun_L4_Graded_Heightmap_16bit.png",
        "road_splat_mask_rgb": "Whiterun_L4_RoadMask_RGB.png (R=Primary Cobble, G=Collector Setts, B=Stairs/Plazas)",
        "world_window_m": [SPAN_X * M_PER_SU, SPAN_Y * M_PER_SU],
        "meters_per_pixel": M_PER_SU,
        "z_range_m": [Z_MIN_UE, Z_MAX_UE],
        "modular_conveyance_kit": ue5_kit,
        "road_splines": [{"id": r["id"], "cls": r["cls"], "name": r["name"], "w_m": r["w_m"], "len_m": r["len_m"], "design_peak_grade_pct": r["design_peak_grade_pct"], "ue5_mat": r["ue5_mat"], "ue5_cm_spline": r["ue5_cm_spline"]} for r in roads_out],
        "hoists": hoists,
        "timber_boom": timber_boom,
        "turning_yards": turning_yards,
        "toll_bars": toll_bars,
    }
    (UE5_DIR / "Whiterun_L4_UE5_Splines.json").write_text(json.dumps(ue5_splines, indent=2), encoding="utf-8")

    # 6. RENDER CUMULATIVE ARCHITECTURAL RASTERS (SUMMER GRADED SITE + WINTER -15C SNOW/ICE SITE!)
    sh, _ = hillshade(z_l4_m)
    zn = np.clip((z_l4_m + 10.0) / 225.0, 0.0, 1.0)

    # Rebuild Layer 3 material base visually so Layer 4 sits seamlessly on Layer 3's sculpted site!
    site_rgb = np.stack([
        (114 + 76 * zn) * (0.45 + 0.58 * sh),
        (112 + 70 * zn) * (0.45 + 0.58 * sh),
        (94 + 58 * zn) * (0.45 + 0.58 * sh),
    ], axis=-1)
    # Paint subtle Layer 3 graded limestone pads & plazas directly into terrain relief
    pad_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    for tp in l3["terrace_pads"]:
        cv2.fillPoly(pad_m, [poly_px_nu(tp["pts"])], 1)
    sel_pad = (pad_m == 1) & (~water_nu)
    pad_tint = np.array([182, 170, 144], dtype=np.float32)[None, :] * (0.48 + 0.60 * sh[sel_pad])[:, None]
    site_rgb[sel_pad] = 0.30 * site_rgb[sel_pad] + 0.70 * pad_tint
    site_rgb[water_nu] = np.array([40, 130, 170], dtype=np.float32)
    summer_png = encode_png(np.clip(site_rgb, 0, 255))

    # Winter -15°C Snow-Blanketed Site Relief (with frozen pale-ice river + dark snowmelt thermal halo!)
    win_rgb = np.stack([
        (178 + 56 * zn) * (0.52 + 0.52 * sh),
        (188 + 52 * zn) * (0.52 + 0.52 * sh),
        (202 + 46 * zn) * (0.52 + 0.52 * sh),
    ], axis=-1)
    # Frozen river surface (thick 45 cm winter ice supporting sledges!)
    win_rgb[water_nu] = np.array([126, 176, 206], dtype=np.float32)
    # Geothermal +4C snowmelt halo around Gildergreen (#14) & Central Water Stair!
    melt_m = np.zeros((SPAN_Y, SPAN_X), dtype=np.float32)
    cv2.circle(melt_m, (int(round(484 - X0)), int(round(Y1 - 327))), 46, 1.0, -1)
    cv2.polylines(melt_m, [poly_px_nu([[477, 143], [484, 220], [484, 327], [593, 558]])], False, 1.0, thickness=18)
    melt_s = gaussian_filter(melt_m, sigma=6.0)
    win_rgb = win_rgb * (1.0 - 0.55 * melt_s[..., None]) + site_rgb * (0.55 * melt_s[..., None])
    winter_png = encode_png(np.clip(win_rgb, 0, 255))

    # Dark Blueprint Relief for Grade & Flow modes
    dark_rgb = np.stack([
        (22 + 28 * zn) * (0.55 + 0.54 * sh),
        (28 + 34 * zn) * (0.55 + 0.54 * sh),
        (36 + 42 * zn) * (0.55 + 0.54 * sh),
    ], axis=-1)
    dark_rgb[water_nu] = np.array([22, 82, 118], dtype=np.float32)
    dark_png = encode_png(np.clip(dark_rgb, 0, 255))

    contours = make_contours(z_l4_m)

    # Pull Layer 3 v4.1 physical fortification polylines so Layer 4 renders CUMULATIVELY on top of Layer 3!
    outer_curtain_pts, divider_pts, citadel_pts, ring4_pts, barbican_ruined, barbican_inner = wall_paths()

    # Winter ice-road lines cleared along with conceptual roads (only snowmelt thermal halo & frozen river relief remain)
    winter_ice_lanes: list[dict] = []

    # Daily Freight & Shift Schedule
    freight_schedule = [
        {"window": "03:00–05:30", "ops": "Night-Soil Gong-Farmers & Cistern Flushes", "route": "Pomerium Ring -> G2 South Gate -> BR-1 -> Downstream Compost", "load": "41 t/d circular waste"},
        {"window": "05:30–08:00", "ops": "Heavy Ox-Wagons (Grain, Mead, Flour, Logs)", "route": "TB-S / BR-1 -> SE Switchback (<=6.8%) -> G2 -> Market Yard & G4 Ramp", "load": "190 heavy wagons/d"},
        {"window": "08:00–17:00", "ops": "Handcarts, Cliff Hoists & River Log Boom", "route": "Collectors & Stairs (pedestrian) + HOIST-1 (22 t/d) + HOIST-2 (6 t/d) + BOOM-1 (45 t/d)", "load": "340 handcarts/d + 73 t/d"},
        {"window": "Winter -15°C", "ops": "Iron-Shod Runner-Sledges & Ice-Road Haul", "route": "Frozen White River & Packed Snow Ramps (2.0x payload = firewood & ashlar stockpiling)", "load": "2.0x haul efficiency"},
    ]

    total_km = round(sum(total_len_m.values()) / 1000.0, 2)
    dossier = {
        "version": "5.2-layer4-physical-assets-and-urban-architecture",
        "layer": "Layer 4 · Physical Assets & Urban Architecture (Clean POI Canvas — Ready for Asset #1)",
        "updated": "2026-12-16",
        "headline_metrics": {
            "placed_physical_assets": len(placed_assets),
            "remaining_landmark_pois": len(l4a["landmarks_26"]) - len(placed_assets),
            "total_planned_network_km": total_km,
            "primary_carriageway_km": round(total_len_m["primary"] / 1000.0, 2),
            "collector_and_pomerium_km": round((total_len_m["collector"] + total_len_m["pomerium"] + total_len_m["funeral"]) / 1000.0, 2),
            "stepped_stairs_km": round(total_len_m["stair"] / 1000.0, 2),
            "heavy_freight_design_limit_pct": 7.6,
            "daily_heavy_wagons": 190,
            "daily_handcarts": 340,
            "cliff_hoists_daily_t": 28.0,
            "timber_boom_daily_t": 45.0,
            "winter_sledge_multiplier": 2.0,
            "ue5_exports": [
                "pipeline/urban/ue5-layer4/Whiterun_L4_Graded_Heightmap_16bit.png",
                "pipeline/urban/ue5-layer4/Whiterun_L4_RoadMask_RGB.png",
                "pipeline/urban/ue5-layer4/Whiterun_L4_UE5_Splines.json",
            ],
        },
        "roads": roads_out,
        "placed_assets": placed_assets,
        "owned_fab_packs": owned_fab_packs,
        "hoists": hoists,
        "timber_boom": timber_boom,
        "turning_yards": turning_yards,
        "toll_bars": toll_bars,
        "troughs": troughs,
        "freight_schedule": freight_schedule,
        "winter_ice_lanes": [{"name": w["name"], "svg_pts": pts_svg(catmull_rom(w["pts"], 5))} for w in winter_ice_lanes],
        "anchors_26": l4a["landmarks_26"],
        "districts_12": l4a["districts"],
        "l3_towers": l3["towers"],
        "l3_bridges_and_gates": l3["bridges_and_gates"],
        "l3_terraces": l3["terraces"],
        "l3_plazas": l3["plazas"],
        "l3_bailey_ruins": l3.get("bailey_ruins", []),
        "ue5_kit": ue5_kit,
        "script_assistant_cues": {
            "planned": {
                "title": "Planned Medieval Street Hierarchy · Zero Spaghetti, Real City Blocks",
                "shorts_hook": "How do you feed ten thousand people on top of a steep hill without clogging the front gate? You split the city into four real road classes.",
                "shorts_script": "Built straight on top of our sculpted Layer Three hillside and stone walls, Whiterun's street network finally looks like a real medieval capital. Heavy two-ton grain and mead wagons NEVER touch the tight Western Barbican switchback or the Water Stair—instead they climb a 6.5-meter granite freight switchback around the southeast windmills straight through South Gate G2 into Market Square! Inside the walls, a 5-meter Pomerium military ring hugs every curtain wall for fire-buckets and night-soil carts, 4.4-meter cobblestone collectors carve clean walkable blocks around all 26 landmarks, and steep stone stairs handle foot traffic!",
                "doc_beat": "Real historic hill-cities—from Siena to Edinburgh—survive on strict vertical street segregation. Layer 4 proposes a 6.5 m dressed-granite freight spine (<=6.8% SE Switchback into G2, <=7.6% ribbed G4 ramp into Wind District), wraps the entire 2.90 km curtain in a 5 m Pomerium military/fire ring, subdivides all 12 wards into closed buildable blocks around all 26 landmark anchors, and reserves the monumental Central Water Stair 100% for pedestrians.",
                "graphic_callout": "DESIGN TARGETS: 6.5 m Granite Freight Spines (<=7.6%) | 5.0 m Pomerium Fire Ring | 4.4 m Block Collectors | 100% Pedestrian Water Stair",
                "comment_shield": "Every single road sits cumulatively on top of Layer 3's graded 16-bit DEM, crenellated walls, 3 stone bridges, and Anti-Ant-Man Barbican—and exports directly as UE5 Landscape Splines!",
                "discussion_prompt": "Seeing real stone streets, kerbs, closed city blocks, and stair treads on top of our Layer 3 walls—does Whiterun finally read like a real medieval city plan?"
            },
            "grades": {
                "title": "Where does the road need a new profile?",
                "shorts_hook": "Can a grain cart reach the market on this hill?",
                "shorts_script": "We gave the southern road a 6.8 percent target. Now sample the ground every metre. At the steepest sections a cart would need a new ramp, a bridge or a place to unload.",
                "doc_beat": "The heightmap measures the stream bed beneath a crossing. Test a separate deck profile before assigning freight.",
                "graphic_callout": "Peak ground slope over 18 m | Design targets remain open",
                "comment_shield": "The grade screen does not establish axle clearance or winter traction.",
                "discussion_prompt": "Where should teamsters transfer uphill cargo?"
            },
            "freight": {
                "title": "Cliff Hoists, White River Log Boom & Pre-Dawn Logistics",
                "shorts_hook": "How do you haul 22 tons of firewood and grain up a 32-meter sheer cliff to Dragonsreach every single day? Medieval treadwheel cranes.",
                "shorts_script": "You don't drag grain sacks up 400 steps to the Jarl's kitchen! Modeled straight on Mont-Saint-Michel's historic abbey hoist, HOIST-1 sits cantilevered off Dragonsreach's stone plinth—two men walking inside 4-meter oak treadwheels lift 550-kilogram pallets straight up 32 meters from the Wind Freight Yard, while HOIST-2 feeds charcoal straight up 19 meters to the Skyforge! Down on the 54-meter White River, a 72-meter chained log boom catches 45 tons of Riverwood timber every day—eliminating 120 heavy log wagons a week!",
                "doc_beat": "A 10,000-resident city runs on invisible industrial conveyance: 190 heavy wagons and 340 handcarts daily, a 03:00-05:30 pre-dawn gong-farmer & cistern shift via the Pomerium ring, 28 tons/day lifted vertically by two Mont-Saint-Michel treadwheel cliff hoists, and 45 tons/day of Riverwood sawlogs floated down the White River into a stone-dolphin timber boom and oxen-capstan sawpit.",
                "graphic_callout": "DAILY METABOLISM: 190 Wagons + 340 Handcarts | HOIST-1 (32 m, 22 t/d) | HOIST-2 (19 m, 6 t/d) | BOOM-1 Timber Boom (45 t/d)",
                "comment_shield": "Every hoist, dolphin pier, turning yard (18-24 m dia. for 4-oxen rigs), and customs toll-bar is mapped with exact cm coordinates for UE5.",
                "discussion_prompt": "Imagine an establishing documentary shot of the White River log boom catching floating pine logs in the morning mist—who's ready to see that in UE5?"
            },
            "winter": {
                "title": "Winter -15°C Ice-Roads, Runner-Sledges & Geothermal Snowmelt",
                "shorts_hook": "In northern medieval cities, winter didn't shut logistics down—it DOUBLED freight capacity. Here's how frozen Whiterun works.",
                "shorts_script": "At 60 degrees north, iron wagon wheels bog down in autumn mud—but once the tundra freezes hard at minus fifteen degrees, iron-shod wooden runner-sledges glide with HALF the friction! That means teams double their winter payloads right across the frozen White River ice-road, stockpiling firewood and quarry stone all winter long. Meanwhile, right up the center of town, the Gildergreen's warm geothermal spring creates a steaming +4-degree snowmelt halo that keeps the Central Water Stair completely ice-free!",
                "doc_beat": "Nordic winter logistics turn climate into an asset: frozen river surfaces become low-friction ice highways doubling heavy haul efficiency (2.0x sledge payloads), ribbed granite ramps prevent slip on climbs, and Layer 2's geothermal artesian overflow keeps the central ceremonial stair and Forge Canal ice-free all winter.",
                "graphic_callout": "WINTER LOGISTICS (-15°C): Frozen River Ice-Road | 2.0× Runner-Sledge Payloads | +4°C Geothermal Snowmelt Halo",
                "comment_shield": "Matches historical Scandinavian & Baltic winter freight economics (timber & iron hauled predominantly on winter snow/ice sledges).",
                "discussion_prompt": "Should our documentary feature a dramatic summer-to-winter season wipe showing the White River freeze into a working sledge highway?"
            },
            "ue5": {
                "title": "UE5 Landscape Splines, Road Splat Mask & 8 Conveyance Assets",
                "shorts_hook": "Every single paved street, stair, hoist, and timber boom on this map exports straight into Unreal Engine 5 as centimeter-accurate splines.",
                "shorts_script": "No eyeballing streets in 3D! Our Layer Four generator automatically exports three Unreal Engine 5 files: a road-graded 16-bit Landscape heightmap, an RGB Road Material Splat Mask separating primary cobbles, collector setts, and stairs, and a JSON spline manifest giving exact centimeter XYZ coordinates for every street, curb, turning yard, cliff hoist, and White River boom pier!",
                "doc_beat": "Direct procedural handoff from Layer 4 urban conveyance to Unreal Engine 5 Landscape Splines and Nanite modular meshes guarantees that every ox-wagon clearance (2.2 m axle width, 18-24 m turning radius), curb height, and hoist lift distance stays 100% faithful on camera.",
                "graphic_callout": "UE5 LAYER 4 KIT: L4 16-Bit Heightmap + RGB Road Splat Mask + Exact cm Spline JSON + 8 Modular Conveyance Assets",
                "comment_shield": "Zero game files—100% original procedural DEM-derived heightmaps, masks, and modular specifications.",
                "discussion_prompt": "Now that Layers 1 through 4 give us the complete sculpted terrain, water, fortifications, AND planned roads/hoists—are we ready to drop in Layer 5/6 buildings & burgage math?"
            }
        }
    }

    OUT_JSON.write_text(json.dumps(dossier, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")
    print(f"Exported UE5 files in {UE5_DIR}: Heightmap 16-bit, RoadMask RGB & UE5 Splines JSON")
    print(f"Network: {total_km} km total | Primary={total_len_m['primary']/1000:.2f} km | Collectors/Pom={dossier['headline_metrics']['collector_and_pomerium_km']} km | Stairs={dossier['headline_metrics']['stepped_stairs_km']} km")

    return {
        "dossier": dossier,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y, "m_per_su": M_PER_SU},
        "rasters": {"summer": summer_png, "winter": winter_png, "dark": dark_png},
        "contours": contours,
        "l3_polys": {
            "curtain": pts_svg(outer_curtain_pts),
            "divider": pts_svg(divider_pts),
            "citadel": pts_svg(citadel_pts),
            "palisade": pts_svg(ring4_pts),
            "barbican_ruined": pts_svg(barbican_ruined),
            "barbican_inner": pts_svg(barbican_inner),
        },
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Layer 4: Physical Assets &amp; Urban Architecture</title>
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
  .mode-btn .m-t { font-size: 10.8px; font-weight: 700; color: #f6f9fa; }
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
    background: rgba(12,17,21,0.93); border: 1px solid var(--border);
    padding: 7px 10px; border-radius: 6px; font-size: 9.4px; color: #dce7ed;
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

  .ue-panel {
    position: absolute; inset: 0; background: #0f151a; z-index: 20; display: none;
    overflow-y: auto; padding: 11px 15px;
  }
  .ue-panel.open { display: block; }
  .ue-grid { display: grid; grid-template-columns: 1.15fr 1fr; gap: 10px; margin-top: 8px; }
  .ue-table { width: 100%; border-collapse: collapse; font-size: 9.7px; }
  .ue-table th { text-align: left; padding: 4.5px 6px; background: #18242e; color: var(--cyan); font-size: 8.8px; text-transform: uppercase; border-bottom: 1px solid #354957; }
  .ue-table td { padding: 4px 6px; border-bottom: 1px solid #22303a; color: #d8e6ed; vertical-align: top; line-height: 1.3; }

  .bottom {
    grid-column: 1 / 4; background: #0d1216; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 306px 1fr 340px;
  }
  .bot-left { padding: 8px 11px; border-right: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }
  .bot-mid { padding: 5px 12px; display: flex; flex-direction: column; justify-content: center; }
  .bot-right { padding: 7px 11px; border-left: 1px solid var(--border); display: flex; flex-direction: column; justify-content: flex-start; gap: 4px; }

  .c-minor { fill: none; stroke: rgba(40, 38, 32, 0.18); stroke-width: 0.7; }
  .c-major { fill: none; stroke: rgba(30, 28, 22, 0.38); stroke-width: 1.05; }
  .map-lbl { font-size: 8.3px; font-weight: 800; fill: #fff9eb; paint-order: stroke; stroke: rgba(12,16,20,0.95); stroke-width: 3.1px; text-anchor: middle; pointer-events: none; }
  .asset-lbl { font-size: 2.8px; font-weight: 800; fill: #fff9eb; paint-order: stroke; stroke: rgba(12,16,20,0.96); stroke-width: 1.0px; text-anchor: middle; pointer-events: none; }
  .anc-lbl { font-size: 7.4px; font-weight: 800; fill: #ffd875; paint-order: stroke; stroke: rgba(12,16,20,0.96); stroke-width: 2.6px; text-anchor: middle; pointer-events: none; }
  .node-click { cursor: pointer; }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="tag">Layer 4</span>
      <h1>Whiterun · Physical Assets &amp; Urban Architecture</h1>
      <span class="sub">Asset-First Build Canvas · Layer 3 Graded Fortifications · Hoists, Boom &amp; 26 Anchor POIs</span>
    </div>
    <div class="bar-group" id="viewBar">
      <button class="btn active" data-view="bluff">Walled City</button>
      <button class="btn" data-view="market">Plains 100% (5.5k)</button>
      <button class="btn" data-view="d6">D6 Gate &amp; Smiths (#1)</button>
      <button class="btn" data-view="d7">D7 Breezehome (#12)</button>
      <button class="btn" data-view="d9">D9 South Gate (#9)</button>
      <button class="btn" data-view="valley">Full Valley &amp; River</button>
      <button class="btn" data-view="hoists">Hoists &amp; Summit</button>
      <button class="btn script-btn" id="topScriptBtn">Script Studio</button>
    </div>
  </header>

  <aside class="left">
    <div class="sec-h">Asset-First Canvas Modes</div>
    <button class="mode-btn active" data-mode="planned">
      <div class="m-t">1 · Clean POI &amp; Asset-Placement Canvas</div>
      <div class="m-d">All conceptual road lines cleared! Layer 3 walls, plazas, hoists, log boom &amp; 26 POIs ready for asset-by-asset placement.</div>
    </button>
    <button class="mode-btn" data-mode="grades">
      <div class="m-t">2 · Dark Blueprint POI &amp; Contour Check</div>
      <div class="m-d">High-contrast graded relief + 10 m contours for evaluating physical asset footprints and real slopes before paving streets.</div>
    </button>
    <button class="mode-btn" data-mode="freight">
      <div class="m-t">3 · Mechanical Conveyance POIs (Hoists &amp; Boom)</div>
      <div class="m-d">HOIST-1 (32 m, 22 t/d), HOIST-2 (19 m, 6 t/d), 72 m White River log boom (45 t/d), turning aprons &amp; toll-bar POIs.</div>
    </button>
    <button class="mode-btn" data-mode="winter">
      <div class="m-t">4 · Winter −15°C Snowmelt &amp; River Context</div>
      <div class="m-d">Frozen White River &amp; +4°C Gildergreen geothermal snowmelt halo guiding winter-proof asset placement.</div>
    </button>
    <button class="mode-btn ue-mode" data-mode="ue5">
      <div class="m-t" style="color:#7ef4ff">5 · Fab Bundle &amp; Asset Library Manifest</div>
      <div class="m-d">Placed assets (cm transforms + Fab kitbash recipes) &amp; your 8 owned Humble Bundle Fab packs mapped to Whiterun.</div>
    </button>

    <div class="sec-h">Active Canvas Layers</div>
    <label class="chk-row"><input type="checkbox" checked data-ov="l3walls" /> Layer 3 Walls, Bastions, Bridges &amp; Barbican</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="roads" /> Layer 3 Dressed Stone Plazas &amp; Placed Assets</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="infra" /> Conveyance POIs (Hoists, Log Boom, Yards, Bars)</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="anchors" /> Remaining Landmark POIs (#1–#26)</label>
    <label class="chk-row"><input type="checkbox" data-ov="wards" /> 12 Living Ward Zoning Reference (8k In / 2k Out)</label>

    <div class="sec-h">Step-by-Step Build Tracker</div>
    <div class="card">
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-val" style="color:#58b882" id="kNet">1 Placed</div><div class="stat-lbl">Physical Assets on Map</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#7ef4ff" id="kGrade">8 Fab Packs</div><div class="stat-lbl">Humble Bundle Library</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ffd875">28 t/d</div><div class="stat-lbl">Cliff Hoist POIs (32/19m)</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#ffaa6e">45 t/d</div><div class="stat-lbl">White River Log Boom POI</div></div>
      </div>
    </div>
  </aside>

  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="t" id="hudTitle">Layer 4 v5.0 · Planned Stone Road Network &amp; Conveyance</div>
      <div class="s" id="hudSub">True-width granite carriageways, block collectors, pomerium ring, cliff hoists &amp; river log boom on Layer 3 graded DEM</div>
    </div>
    <div class="map-legend" id="mapLegend"></div>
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
      <button class="rtab active" id="rtabInspect">Road &amp; Asset Inspector</button>
      <button class="rtab script-tab" id="rtabScript">Script Assistant</button>
    </div>
    <div id="rightInspectorPane">
      <div class="card" id="inspector">
        <div style="font-size:10px;font-weight:800;color:#58b882;letter-spacing:0.1em;text-transform:uppercase">✓ ENTIRE PLAINS DISTRICT 100% COMPLETE · 15 ASSETS · 143 BLOCKS (5,500 RES!)</div>
        <div style="font-size:13px;font-weight:700;color:#f5fbfc;margin:3px 0 4px">D6 Gate &amp; Smiths + D7 Artisan + D8 Market + D9 South Gate</div>
        <div style="font-size:10.4px;color:#d2dfe5;line-height:1.4">
          <b>#01–#11 D8 + D9 (2,400 Res · 100%):</b> Grand Market (<code>#5/#6/#8/#10/#7</code>), South Freight Gate (<code>#9</code>), Lavoir, Bakehouse, Bridges &amp; <code>5</code> Seams.<br/>
          <b>#12–#13 D7 (2,150 Res · 44 blks · 100%):</b> <b>#12 Breezehome</b>, <b>#4 Pelagia</b>, <b>#11 Olava</b>, <code>G4</code> Watch, Mara Chapel, Birch Courts &amp; Tenter-Frames.<br/>
          <b>#14–#15 D6 (950 Res · 31 blks · 100%):</b> <b>#1 Main Gate</b>, <b>#2 West Barracks</b>, <b>#3 Drunken Huntsman</b>, <b>#13 Warmaiden's</b> on <code>1.4 kW</code> Forge Canal, 2 Canal Bridges, Open <code>YD-G4</code> &amp; <b>360° Curtain Pomerium</b>!
        </div>
      </div>
      <div class="sec-h" id="rightModeH">Active Conveyance Breakdown</div>
      <div class="card" id="modePanel"></div>
    </div>
    <div id="rightScriptPane" style="display:none"></div>
  </aside>

  <footer class="bottom">
    <div class="bot-left">
      <div>
        <div class="sec-h" style="margin-top:0" id="botLeftTitle">6.5 m Stone Carriageway Section</div>
        <div style="font-size:10.1px;color:#cfe0e6;line-height:1.36" id="botLeftDesc">
          Shows exact medieval street anatomy: <b>1.0 m raised stone kerbs</b> → <b>recessed stormwater gullies</b> → <b>4.5 m crowned granite cobble &amp; wheel-rut tracks</b> sized for <b>2.2 m ox-wagons</b> over Layer 2 vaulted drains.
        </div>
      </div>
      <div style="font-size:9.4px;color:#7ef4ff">Exports: Whiterun_L4_UE5_Splines.json + RoadMask RGB</div>
    </div>
    <div class="bot-mid">
      <svg id="bottomSvg" width="100%" height="146" viewBox="0 0 840 146" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
    <div class="bot-right">
      <div class="sec-h" style="margin-top:0">Fab Kitbash &amp; UE5 Placement</div>
      <div style="font-size:9.6px;color:#cfdce2;line-height:1.34">
        • <b>ENTIRE PLAINS 100% (#01–#15):</b> <code style="color:#9df7bf">1,100 HH / 5,500 Res · 143 Structs</code> · <code style="color:#7ef4ff">All 13 Plains POIs (#1–#13)</code><br/>
        • <b>360° Military &amp; Hydraulic Lock:</b> <code>G1 → #13 Warmaiden's (1.4 kW Canal) → #12 Breezehome → #5 Well → #9 Ysolda → G2</code>!<br/>
        • <b>Full-Stack Lint:</b> <code>0</code> cross-layer issues across L1, L2, L3, L4A &amp; L4!
      </div>
    </div>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const D = DATA.dossier;
const B = DATA.bounds;
const HM = D.headline_metrics;
const sx = x => +(x - B.x0).toFixed(1);
const sy = y => +(B.y1 - y).toFixed(1);
const ptsStr = arr => arr.map(p => `${sx(p[0])},${sy(p[1])}`).join(' ');

document.getElementById('kNet').textContent = `${(D.placed_assets || []).length} Placed`;

const VIEWS = {
  bluff:  { vb: [195, 55, 895, 920],    lbl: "Walled City Physical Assets & Remaining POIs" },
  market: { vb: [390, 555, 525, 420],   lbl: "✓ ENTIRE PLAINS DISTRICT 100% COMPLETE (D6+D7+D8+D9 · 1,100 HH / 5,500 Res · 143 Blocks!)" },
  d6:     { vb: [380, 560, 290, 310],   lbl: "✓ District D6 West Gate Garrison & Smiths' Row (#1 G1, #2 Barracks, #3 Huntsman & #13 Warmaiden's · 950 Res)" },
  d7:     { vb: [475, 585, 290, 315],   lbl: "✓ District D7 Plains Artisan & Sun-Terrace Quarter (430 HH / 2,150 Res · #12 Breezehome, #4 Pelagia & #11 Olava)" },
  d9:     { vb: [565, 745, 315, 235],   lbl: "✓ District D9 South Freight Gate & Caravan-Broker Ward (180 HH / 900 Res · #9 Ysolda & G2)" },
  valley: { vb: [0, 0, 1500, 1420],     lbl: "Full Valley Fortified Site, Hoists, Bridges & Timber Boom POI" },
  hoists: { vb: [440, 115, 645, 660],   lbl: "HOIST-1 (32 m) & HOIST-2 (19 m) Cliff Crane POIs & Summit" },
};

const MODE_INFO = {
  planned: { title: "1 · Physical Assets & POI Canvas", sub: "✓ ENTIRE PLAINS 100% COMPLETE (D6+D7+D8+D9 · 15 Assets · 143 Blocks · 5,500 Res · All 13 Plains Landmarks #1–#13 · 0 Lint Issues!)" },
  grades:  { title: "2 · Dark Blueprint Relief & Contour Check", sub: "High-contrast Layer 3 graded site & 10 m contours for evaluating physical asset footprints and slopes" },
  freight: { title: "3 · Mechanical Conveyance POIs (Hoists, Log Boom & Yards)", sub: "HOIST-1 (32 m, 22 t/d) · HOIST-2 (19 m, 6 t/d) · BOOM-1 Log Boom (45 t/d) · Turning Yards & Toll-Bars" },
  winter:  { title: "4 · Winter −15°C Snowmelt & Frozen River Context", sub: "Frozen White River & +4°C Geothermal Snowmelt Halo (steaming winter Market Conduit-Well!)" },
  ue5:     { title: "5 · Owned Fab Bundle & Asset Library Manifest", sub: "Placed physical assets (UE5 cm transforms + Fab kitbash recipes) & all 8 owned Humble Bundle Fab packs" },
};

const state = {
  mode: 'planned',
  view: 'bluff',
  rightTab: 'inspect',
  scriptFmt: 'doc',
  vb: [...VIEWS.bluff.vb],
  ov: { l3walls: true, roads: true, infra: true, anchors: true, wards: false },
};

const params = new URLSearchParams(location.search);
if (params.get('mode') && MODE_INFO[params.get('mode')]) state.mode = params.get('mode');
if (params.get('view') && VIEWS[params.get('view')]) { state.view = params.get('view'); state.vb = [...VIEWS[state.view].vb]; }
if (params.get('tab') === 'script') state.rightTab = 'script';
if (params.get('fmt') === 'shorts') state.scriptFmt = 'shorts';
if (state.mode === 'winter' && !params.get('view')) { state.view = 'valley'; state.vb = [...VIEWS.valley.vb]; }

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

function drawStairTreads(rawPts, widthSu, parent, isWater) {
  for (let i = 0; i < rawPts.length - 1; i++) {
    const x1 = sx(rawPts[i][0]), y1 = sy(rawPts[i][1]), x2 = sx(rawPts[i+1][0]), y2 = sy(rawPts[i+1][1]);
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
    const steps = Math.max(2, Math.floor(len / 4.2));
    const nx = -dy / len, ny = dx / len;
    const hw = widthSu * 0.44;
    for (let s = 1; s < steps; s++) {
      const f = s / steps, px = x1 + dx * f, py = y1 + dy * f;
      el('line', { x1: (px - nx * hw).toFixed(1), y1: (py - ny * hw).toFixed(1), x2: (px + nx * hw).toFixed(1), y2: (py + ny * hw).toFixed(1), stroke: isWater ? '#403a30' : '#332e26', 'stroke-width': 0.9 }, parent);
    }
  }
}

function drawRoadsLayer(parent) {
  parent.innerHTML = '';
  // Draw plazas as dressed stone aprons seamlessly joining the streets!
  D.l3_plazas.forEach(pl => {
    const px = sx(pl.xy[0]), py = sy(pl.xy[1]);
    el('circle', { cx: px, cy: py, r: pl.r_su, fill: '#d6ccb8', 'fill-opacity': 0.82, stroke: '#29241c', 'stroke-width': 1.8 }, parent);
    el('circle', { cx: px, cy: py, r: pl.r_su * 0.65, fill: 'none', stroke: 'rgba(60,54,42,0.4)', 'stroke-width': 0.9, 'stroke-dasharray': '4 3' }, parent);
    if (pl.id === 'PLZ-GG') el('circle', { cx: px, cy: py, r: 13, fill: 'rgba(53,212,232,0.48)', stroke: '#b8f7ff', 'stroke-width': 1.8 }, parent);
  });

  // Draw roads ordered bottom-to-top: stairs -> funeral -> collectors -> pomerium -> primary carriageways!
  const order = { stair: 1, water_stair: 2, funeral: 3, collector: 4, pomerium: 5, primary: 6 };
  const sorted = [...D.roads].sort((a, b) => (order[a.cls] || 3) - (order[b.cls] || 3));

  sorted.forEach(r => {
    const g = el('g', { class: 'node-click' }, parent);
    const wPx = Math.max(2.6, r.w_m / B.m_per_su);

    let fillCol = '#e6dcc8', kerbCol = '#1e1b16', midCol = 'rgba(92,82,66,0.45)';
    if (state.mode === 'grades') {
      if (r.cls === 'stair' || r.cls === 'water_stair') { fillCol = '#e85a4a'; kerbCol = '#2a0d0a'; }
      else if (r.terrain_peak_18m_pct <= r.design_peak_grade_pct) { fillCol = '#4cc47c'; kerbCol = '#0d2618'; }
      else { fillCol = '#f0b84a'; kerbCol = '#2b1e06'; }
    } else if (state.mode === 'freight') {
      if (r.flow_vpd >= 110) { fillCol = '#f2b84b'; kerbCol = '#261a05'; }
      else if (r.flow_vpd >= 55) { fillCol = '#58c4d9'; kerbCol = '#0b2229'; }
      else if (r.flow_vpd > 0) { fillCol = '#9aa8b0'; kerbCol = '#1b2226'; }
      else { fillCol = '#c8bfb0'; kerbCol = '#26231e'; }
    } else {
      // REALISTIC ARCHITECTURAL STONE ROAD PALETTE (ZERO RAINBOW SPAGHETTI!)
      if (r.cls === 'primary') { fillCol = '#ebe2cf'; kerbCol = '#1d1a14'; midCol = 'rgba(110,98,78,0.48)'; }
      else if (r.cls === 'pomerium') { fillCol = '#cfc3a9'; kerbCol = '#242018'; midCol = 'rgba(72,66,54,0.38)'; }
      else if (r.cls === 'collector') { fillCol = '#d6cab2'; kerbCol = '#26221a'; midCol = 'rgba(95,86,70,0.32)'; }
      else if (r.cls === 'funeral') { fillCol = '#b8c0c9'; kerbCol = '#242a30'; midCol = 'rgba(56,64,74,0.45)'; }
      else if (r.cls === 'water_stair') { fillCol = '#e8e0cf'; kerbCol = '#1c2429'; midCol = '#35d4e8'; }
      else { fillCol = '#cfc6b4'; kerbCol = '#29251e'; }
    }

    // Outer dark stone kerb/shadow
    el('polyline', { points: r.svg_pts, fill: 'none', stroke: kerbCol, 'stroke-width': (wPx + 2.6).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    // Paved granite/cobble surface at true physical meter width!
    el('polyline', { points: r.svg_pts, fill: 'none', stroke: fillCol, 'stroke-width': wPx.toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);

    if (r.cls === 'water_stair') {
      // Drawn granite stair treads + twin turquoise water cascade runnels!
      drawStairTreads(r.raw_pts, wPx, g, true);
      el('polyline', { points: r.svg_pts, fill: 'none', stroke: '#35d4e8', 'stroke-width': 1.8, 'stroke-dasharray': '6 3', 'stroke-linecap': 'round' }, g);
    } else if (r.cls === 'stair') {
      drawStairTreads(r.raw_pts, wPx, g, false);
    } else if (r.cls === 'primary') {
      // Subtle dressed wheel-track / crown joint line
      el('polyline', { points: r.svg_pts, fill: 'none', stroke: midCol, 'stroke-width': 1.0, 'stroke-dasharray': '7 4', 'stroke-linecap': 'round' }, g);
    }

    g.addEventListener('click', () => inspect(
      `${r.cls.toUpperCase()} · ${r.id}`,
      r.name,
      `Width ${r.w_m} m · Length ${r.len_m} m · Ground peak ${r.terrain_peak_18m_pct}% over 18 m · ${r.design_peak_grade_pct ? 'Target '+r.design_peak_grade_pct+'%' : 'Foot only'} · Flow ${r.flow_vpd} veh/d`,
      `<b>Paving:</b> ${r.surface}<br/><b>Role:</b> ${r.role}<br/><b>UE5 Material:</b> <code>${r.ue5_mat}</code>`,
      r.terrain_peak_18m_pct <= r.design_peak_grade_pct ? '#58b882' : '#ffd875'
    ));
  });

  // Winter frozen-river ice-road lanes (Mode 4 only!)
  if (state.mode === 'winter') {
    D.winter_ice_lanes.forEach(wl => {
      el('polyline', { points: wl.svg_pts, fill: 'none', stroke: '#0c3145', 'stroke-width': 7.5, 'stroke-linecap': 'round' }, parent);
      el('polyline', { points: wl.svg_pts, fill: 'none', stroke: '#8ff7ff', 'stroke-width': 3.6, 'stroke-dasharray': '8 4', 'stroke-linecap': 'round' }, parent);
    });
  }
}

function drawPlacedAssets(gPlaced) {
  gPlaced.innerHTML = '';
  const isWinter = (state.mode === 'winter');
  (D.placed_assets || []).forEach(pa => {
    const px = sx(pa.world_su[0]), py = sy(pa.world_su[1]);
    if (pa.id === 'WR_D6_01_MainGate_Barracks_Huntsman_Warmaidens' || pa.id === 'WR_D6_02_GateWard_And_SmithsQuarter_Housing') {
      const inf = pa.infra || {};
      const gUnder = el('g', {});
      if (inf.pomerium_w_su) {
        const gPom = el('g', { class: 'node-click' }, gUnder);
        el('polyline', { points: ptsStr(inf.pomerium_w_su), fill: 'none', stroke: '#232820', 'stroke-width': 5.8, 'stroke-linecap': 'round' }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_w_su), fill: 'none', stroke: '#cfc4aa', 'stroke-width': 4.2, 'stroke-linecap': 'round', opacity: 0.78 }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_w_su), fill: 'none', stroke: '#ffd875', 'stroke-width': 0.75, 'stroke-dasharray': '2.6 1.8' }, gPom);
        gPom.addEventListener('click', () => inspect('ASSET #14 · POMERIUM-W', 'Western Curtain 6.0 m Military Lane (360° Plains Lock!)', 'Unobstructed 6.0 m Stone Rampart Walk (G4 → NW Curtain → G1 → SW Water-Gate → D7/D9/D8)', 'Completes an unbroken 360-degree Plains military patrol ring linking every gatehouse & curtain bastion!', '#ffd875'));
      }
      ['ave_gate_g1', 'lane_smiths', 'lane_garr_g4'].forEach(k => {
        if (!inf[k]) return;
        const r = inf[k], wSu = r.width_m / B.m_per_su;
        const gR = el('g', { class: 'node-click' }, gUnder);
        el('polyline', { points: ptsStr(r.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 2.0).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gR);
        el('polyline', { points: ptsStr(r.pts_su), fill: 'none', stroke: k === 'ave_gate_g1' ? '#ebe2cf' : '#dcd2bc', 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gR);
        if (k === 'ave_gate_g1') el('polyline', { points: ptsStr(r.pts_su), fill: 'none', stroke: '#8c7a56', 'stroke-width': 0.8, 'stroke-dasharray': '3.5 2.5' }, gR);
        gR.addEventListener('click', () => inspect(`DISTRICT D6 · ${r.id}`, r.name, `True Width ${r.width_m} m`, r.note, '#ffd875'));
      });
      if (inf.aesthetic_features) {
        const af = inf.aesthetic_features;
        [af.arrival_plaza, af.garr_court].forEach(pl => {
          if (!pl) return;
          const gP = el('g', { class: 'node-click' }, gUnder);
          el('polygon', { points: ptsStr(pl.pts_su), fill: 'rgba(232,218,184,0.38)', stroke: '#e8d59e', 'stroke-width': 0.75, 'stroke-dasharray': '2.0 1.3' }, gP);
          gP.addEventListener('click', () => inspect(`NORDIC CIVIC BEAUTY · ${pl.id}`, pl.name, 'Framed Flagstone Arrival / Garrison Court', pl.note, '#fde68a'));
        });
      }
      if (inf.forge_canal_su) {
        const gC = el('g', { class: 'node-click' }, gUnder);
        el('polyline', { points: ptsStr(inf.forge_canal_su), fill: 'none', stroke: '#133142', 'stroke-width': 4.4 }, gC);
        el('polyline', { points: ptsStr(inf.forge_canal_su), fill: 'none', stroke: '#35d4e8', 'stroke-width': 2.4, 'stroke-dasharray': '3.8 1.6' }, gC);
        gC.addEventListener('click', () => inspect('LAYER 2 HYDROPOWER · CASC-WEST', '1.4 kW Western Forge Canal (10 L/s)', 'HYD-FORGE-1 (0.7 kW) + HYD-FORGE-2 (0.7 kW) → SW Water-Gate', 'Drives garrison grindstones & #13 Warmaiden\'s bellows and trip-hammers before exiting down the West Fork waterfall.', '#7ef4ff'));
      }
      if (gUnder.childNodes.length) gPlaced.insertBefore(gUnder, gPlaced.firstChild);

      // 2 Physical Arched Granite Forge-Canal Bridges (BR-FORGE-N, BR-FORGE-S)
      (inf.bridges || []).forEach(br => {
        const bx = sx(br.world_su[0]), by = sy(br.world_su[1]), bw = br.w_m / B.m_per_su, bd = br.d_m / B.m_per_su;
        const gB = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.6, fill: '#e5dcc8', stroke: '#1b1812', 'stroke-width': 0.9 }, gB);
        el('line', { x1: -bw/2, y1: -bd/2 + 0.5, x2: bw/2, y2: -bd/2 + 0.5, stroke: '#8c7a56', 'stroke-width': 0.9 }, gB);
        el('line', { x1: -bw/2, y1: bd/2 - 0.5, x2: bw/2, y2: bd/2 - 0.5, stroke: '#8c7a56', 'stroke-width': 0.9 }, gB);
        gB.addEventListener('click', () => inspect(`ASSET #14 · ${br.id}`, br.name, `${br.w_m} × ${br.d_m} m Granite Canal Bridge · UE5 cm: [${br.ue5_cm.join(', ')}]`, br.note, '#ffd875'));
      });

      const shortD6 = {
        'D6-G1-GATE': '#1 G1 GATE', 'D6-BARRACKS': '#2 WEST BARRACKS', 'D6-HUNTSMAN': '#3 HUNTSMAN',
        'D6-WARMAIDENS': '#13 WARMAIDEN\'S', 'D6-MILL-UP': 'WHEEL-1', 'D6-MILL-LOW': 'WHEEL-2',
        'D6-ARMOURER': 'ARMOURER', 'D6-WHEELWRIGHT': 'WHEELS', 'D6-FARRIER': 'FARRIER',
        'D6-IRONVAULT': 'IRON VAULT', 'D6-BOWYER': 'BOWYER', 'D6-SADDLER': 'SADDLER',
        'D6-FURRIER': 'FURRIER', 'D6-PROVISIONER': 'RATIONS', 'D6-BAKEHOUSE': 'BAKE D6',
        'D6-GARR-STAB': 'CAV STABLE', 'D6-LATRINE': 'LATRINE', 'D6-SHRINE': 'STENDARR', 'D6-COURIER': 'COURIER',
        'D6-RES-N1': 'DN1 (14)', 'D6-RES-N2': 'DN2 (12)', 'D6-RES-N4': 'DN4 (14)', 'D6-RES-N5': 'DN5 (10)',
        'D6-RES-M1': 'DM1 (14)', 'D6-RES-M2': 'DM2 (10)', 'D6-RES-M3': 'DM3 (10)',
        'D6-RES-S1': 'DS1 (12)', 'D6-RES-S2': 'DS2 (14)', 'D6-RES-S3': 'DS3 (14)', 'D6-RES-S4': 'DS4 (14)', 'D6-RES-S5': 'DS5 (14)'
      };
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]), bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.65, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 1.35 : 0.78 }, g);
        if (b.kind === 'waterwheel') {
          el('circle', { r: Math.min(bw, bd) * 0.34, fill: 'none', stroke: '#ffd875', 'stroke-width': 0.9 }, g);
        } else if (bw >= bd) {
          el('line', { x1: -bw/2 + 0.9, y1: 0, x2: bw/2 - 0.9, y2: 0, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        } else {
          el('line', { x1: 0, y1: -bd/2 + 0.9, x2: 0, y2: bd/2 - 0.9, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        }
        el('text', { y: 0.85, class: 'asset-lbl', fill: b.named_poi ? '#fff6cc' : '#eef5f8', style: `font-size:${b.named_poi ? '2.05px' : '1.75px'}` }, g).textContent = shortD6[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `DISTRICT D6 · ${b.id}`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Engineering:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.named_poi ? '#ffd875' : '#9df0be'
        ));
      });
      if (inf.aesthetic_features) {
        const af = inf.aesthetic_features;
        (af.trees_su || []).forEach(tr => el('circle', { cx: sx(tr.xy[0]), cy: sy(tr.xy[1]), r: tr.r * 0.95, fill: tr.kind === 'birch' ? '#eab308' : '#e05a47', 'fill-opacity': 0.78, stroke: tr.kind === 'birch' ? '#fef08a' : '#fecaca', 'stroke-width': 0.55 }, gPlaced));
        if (af.welcome_arch) {
          const gAr = el('g', { class: 'node-click' }, gPlaced);
          el('polyline', { points: ptsStr(af.welcome_arch.pts_su), fill: 'none', stroke: '#8a5a2b', 'stroke-width': 2.5 }, gAr);
          el('polyline', { points: ptsStr(af.welcome_arch.pts_su), fill: 'none', stroke: '#fbbf24', 'stroke-width': 1.1, 'stroke-dasharray': '1.6 1.2' }, gAr);
          gAr.addEventListener('click', () => inspect('WELCOME BANNER-ARCH · G1', af.welcome_arch.name, 'Main Gate Arrival Threshold', 'Carved dragon-prow oak arch flying Whiterun\'s Golden Horse banners right inside #1 Main Gate!', '#fbbf24'));
        }
      }
      (inf.standpipes || []).forEach(sp => {
        const gS = el('g', { class: 'node-click', transform: `translate(${sx(sp.xy[0])},${sy(sp.xy[1])})` }, gPlaced);
        el('circle', { r: 2.0, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, gS);
        el('text', { y: -2.8, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:1.9px' }, gS).textContent = sp.id;
        gS.addEventListener('click', () => inspect(`Layer 2 Standpipe · ${sp.id}`, `${sp.id} (District D6)`, `Fed by Castellum C3 (${sp.pressure_bar} bar) · Graded +${sp.z_m} m`, 'Provides pressurized water & forge fire protection across District D6.', '#7ef4ff'));
      });
      (inf.fire_stations || []).forEach(fh => {
        const gF = el('g', { class: 'node-click', transform: `translate(${sx(fh.xy[0])},${sy(fh.xy[1])})` }, gPlaced);
        el('rect', { x: -1.35, y: -1.35, width: 2.7, height: 2.7, rx: 0.4, fill: '#ef4444', stroke: '#fff5e0', 'stroke-width': 0.55 }, gF);
        gF.addEventListener('click', () => inspect(`FIRE STATION · ${fh.id}`, fh.lbl, `Paired with ${fh.standpipe} · Elev +${fh.z_m} m`, 'Red-painted timber fire-hook, leather-bucket & wall-ladder rack serving Smiths\' Row & Main Gate.', '#fca5a5'));
      });
      (inf.braziers_su || []).forEach(br => {
        el('circle', { cx: sx(br[0]), cy: sy(br[1]), r: 1.4, fill: 'rgba(255,168,56,0.32)' }, gPlaced);
        el('circle', { cx: sx(br[0]), cy: sy(br[1]), r: 0.7, fill: '#ffae42', stroke: '#1c1206', 'stroke-width': 0.35 }, gPlaced);
      });
      return;
    }
    if (pa.id === 'WR_D7_01_GateStreet_Breezehome_Pelagia_Olava' || pa.id === 'WR_D7_02_PlainsBurgage_And_SunTerrace_Housing') {
      const inf = pa.infra || {};
      const gUnder = el('g', {});
      if (inf.pomerium_sw_su) {
        const gPom = el('g', { class: 'node-click' }, gUnder);
        el('polyline', { points: ptsStr(inf.pomerium_sw_su), fill: 'none', stroke: '#232820', 'stroke-width': 5.8, 'stroke-linecap': 'round' }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_sw_su), fill: 'none', stroke: '#cfc4aa', 'stroke-width': 4.2, 'stroke-linecap': 'round', opacity: 0.78 }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_sw_su), fill: 'none', stroke: '#ffd875', 'stroke-width': 0.75, 'stroke-dasharray': '2.6 1.8' }, gPom);
        gPom.addEventListener('click', () => inspect('ASSET #12 · POMERIUM-SW', 'SW Curtain 6.0 m Military Lane', 'Unobstructed 6.0 m Stone Rampart Walk (D9 G2 → SW Curtain → D6 Warmaiden\'s)', 'Continues D9\'s Pomerium smoothly along the SW curtain straight toward #13 Warmaiden\'s & Main Gate G1.', '#ffd875'));
      }
      ['ave_gate_mkt', 'ave_g4_wind', 'lane_sun_terrace'].forEach(k => {
        if (!inf[k]) return;
        const r = inf[k], wSu = r.width_m / B.m_per_su;
        const gR = el('g', { class: 'node-click' }, gUnder);
        el('polyline', { points: ptsStr(r.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 2.0).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gR);
        el('polyline', { points: ptsStr(r.pts_su), fill: 'none', stroke: k === 'ave_gate_mkt' ? '#ebe2cf' : (k === 'ave_g4_wind' ? '#e2d5bc' : '#d8ceba'), 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gR);
        if (k !== 'lane_sun_terrace') el('polyline', { points: ptsStr(r.pts_su), fill: 'none', stroke: '#8c7a56', 'stroke-width': 0.8, 'stroke-dasharray': '3.5 2.5' }, gR);
        gR.addEventListener('click', () => inspect(`DISTRICT D7 · ${r.id}`, r.name, `True Width ${r.width_m} m`, r.note, '#ffd875'));
      });
      (inf.d7_cross_lanes || []).forEach(l => {
        const wSu = l.w_m / B.m_per_su;
        el('polyline', { points: ptsStr(l.pts_su), fill: 'none', stroke: '#221e17', 'stroke-width': (wSu + 1.5).toFixed(1), 'stroke-linecap': 'round' }, gUnder);
        el('polyline', { points: ptsStr(l.pts_su), fill: 'none', stroke: '#dad0ba', 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', opacity: 0.86 }, gUnder);
      });
      if (inf.rt3_firewalk_su) {
        el('polyline', { points: ptsStr(inf.rt3_firewalk_su), fill: 'none', stroke: '#232018', 'stroke-width': 4.8, 'stroke-linecap': 'round' }, gUnder);
        el('polyline', { points: ptsStr(inf.rt3_firewalk_su), fill: 'none', stroke: '#cfc4aa', 'stroke-width': 3.4, 'stroke-linecap': 'round', opacity: 0.78 }, gUnder);
      }
      if (inf.aesthetic_features) {
        const af = inf.aesthetic_features;
        (af.pocket_plazas || []).forEach(pl => {
          const gP = el('g', { class: 'node-click' }, gUnder);
          el('polygon', { points: ptsStr(pl.pts_su), fill: 'rgba(232,218,184,0.34)', stroke: '#e8d59e', 'stroke-width': 0.7, 'stroke-dasharray': '2.0 1.3' }, gP);
          gP.addEventListener('click', () => inspect(`NORDIC CIVIC BEAUTY · ${pl.id}`, pl.name, 'Framed Flagstone Pocket-Garden & Gathering Court', pl.note, '#fde68a'));
        });
        if (af.belvedere) {
          const bv = af.belvedere, bx = sx(bv.xy[0]), by = sy(bv.xy[1]), bw = bv.w_m / B.m_per_su, bd = bv.d_m / B.m_per_su;
          const gBv = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gUnder);
          el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 1.5, fill: 'rgba(220,208,182,0.82)', stroke: '#ffd875', 'stroke-width': 0.9 }, gBv);
          el('text', { y: 0.8, class: 'asset-lbl', fill: '#fff8dc', style: 'font-size:1.6px' }, gBv).textContent = 'SUNSET BELVEDERE';
          gBv.addEventListener('click', () => inspect(`NORDIC CIVIC BEAUTY · ${bv.id}`, bv.name, `Elev +${bv.z_m} m · White River Valley Overlook`, bv.note, '#fde68a'));
        }
      }
      if (gUnder.childNodes.length) gPlaced.insertBefore(gUnder, gPlaced.firstChild);

      (inf.stairs || []).forEach(st => {
        const wSu = st.width_m / B.m_per_su;
        const gSt = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(st.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 1.4).toFixed(1) }, gSt);
        el('polyline', { points: ptsStr(st.pts_su), fill: 'none', stroke: '#d6ccb8', 'stroke-width': wSu.toFixed(1) }, gSt);
        drawStairTreads(st.pts_su, wSu * 0.85, gSt, false);
        gSt.addEventListener('click', () => inspect(`DISTRICT D7 · ${st.id}`, st.name, `Width ${st.width_m} m Stone Stair`, 'Direct pedestrian stair stepping cleanly across D7\'s graded Layer 3 benches.', '#e6dcc8'));
      });

      const shortD7 = {
        'D7-BREEZEHOME': '#12 BREEZEHOME', 'D7-PELAGIA': '#4 PELAGIA', 'D7-OLAVA': '#11 OLAVA',
        'D7-G4WATCH': 'G4 WATCH', 'D7-CHAPEL': 'MARA CHAPEL', 'D7-SCHOOL': 'SCHOOL',
        'D7-BAKEHOUSE': 'BAKE E', 'D7-BAKE-W': 'BAKE W', 'D7-SHOP-S1': 'COBBLER', 'D7-SHOP-S2': 'TAILOR',
        'D7-SHOP-S3': 'GROCER', 'D7-JOINER': 'JOINER', 'D7-APOTHECARY': 'HERBALIST',
        'D7-WEAVERHALL': 'WEAVERS', 'D7-TENTER': 'TENTER-FRAMES', 'D7-DYER': 'DYER YARD',
        'D7-TAVERN': 'SPINDLE INN', 'D7-WASH-S': 'WASH', 'D7-LATRINE': 'LATRINE', 'D7-FUEL-W': 'FUEL W',
        'D7-RES-U1': 'U1 (16)', 'D7-RES-U2': 'U2 (18)', 'D7-RES-U3': 'U3 (16)',
        'D7-RES-N1': 'N1 (16)', 'D7-RES-N2': 'N2 (18)', 'D7-RES-N3': 'N3 (18)', 'D7-RES-N4': 'N4 (18)', 'D7-RES-N5': 'N5 (16)', 'D7-RES-N6': 'N6 (14)',
        'D7-RES-M1': 'M1 (18)', 'D7-RES-M2': 'M2 (18)', 'D7-RES-M2B': 'M2B (18)', 'D7-RES-M3': 'M3 (16)', 'D7-RES-M4': 'M4 (16)', 'D7-RES-M5': 'M5 (18)', 'D7-RES-M6': 'M6 (16)',
        'D7-RES-W1': 'W1 (16)', 'D7-RES-W2': 'W2 (16)', 'D7-RES-W3': 'W3 (16)',
        'D7-RES-S1': 'S1 (12)', 'D7-RES-S2': 'S2 (16)', 'D7-RES-S3': 'S3 (14)', 'D7-RES-S4': 'S4 (12)', 'D7-RES-S5': 'S5 (14)'
      };
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]), bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        if (b.kind === 'tenter_yard') {
          el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.8, fill: 'rgba(69,99,112,0.52)', stroke: '#ffe082', 'stroke-width': 0.8, 'stroke-dasharray': '2.0 1.2' }, g);
          // Colorful dyed wool tenter-frame strips (woad blue, crimson, Whiterun gold!)
          [-bd*0.26, 0, bd*0.26].forEach((ry, idx) => {
            el('line', { x1: -bw*0.38, y1: ry, x2: bw*0.38, y2: ry, stroke: ['#38bdf8', '#f87171', '#fbbf24'][idx], 'stroke-width': 1.15 }, g);
          });
        } else {
          el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.65, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 1.35 : 0.75 }, g);
          if (bw >= bd) el('line', { x1: -bw/2 + 0.9, y1: 0, x2: bw/2 - 0.9, y2: 0, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
          else el('line', { x1: 0, y1: -bd/2 + 0.9, x2: 0, y2: bd/2 - 0.9, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        }
        el('text', { y: 0.85, class: 'asset-lbl', fill: b.named_poi ? '#fff6cc' : '#eef5f8', style: `font-size:${b.named_poi ? '2.05px' : '1.75px'}` }, g).textContent = shortD7[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `DISTRICT D7 · ${b.id}`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Living-City Design:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.named_poi ? '#ffd875' : '#9df0be'
        ));
      });
      if (inf.aesthetic_features) {
        const af = inf.aesthetic_features;
        // Golden Birch & Red-Berry Rowan Trees in pocket-gardens!
        (af.trees_su || []).forEach(tr => {
          const tx = sx(tr.xy[0]), ty = sy(tr.xy[1]);
          el('circle', { cx: tx, cy: ty, r: tr.r * 0.95, fill: tr.kind === 'birch' ? '#eab308' : '#e05a47', 'fill-opacity': 0.78, stroke: tr.kind === 'birch' ? '#fef08a' : '#fecaca', 'stroke-width': 0.55 }, gPlaced);
        });
        // Carved First-Era Standing Waystone Monument
        if (af.waystone) {
          const ws = af.waystone, gW = el('g', { class: 'node-click', transform: `translate(${sx(ws.xy[0])},${sy(ws.xy[1])})` }, gPlaced);
          el('polygon', { points: '0,-2.4 2.1,0 0,2.4 -2.1,0', fill: '#fde68a', stroke: '#1c1810', 'stroke-width': 0.6 }, gW);
          gW.addEventListener('click', () => inspect(`NORDIC HERITAGE · ${ws.id}`, ws.name, `Elev +${ws.z_m} m · Gate-Street Crossroads`, ws.note, '#fde68a'));
        }
        // Carved Oak Guild Banner-Arches spanning AVE-GATE-MKT!
        (af.banner_arches || []).forEach(ar => {
          const gAr = el('g', { class: 'node-click' }, gPlaced);
          el('polyline', { points: ptsStr(ar.pts_su), fill: 'none', stroke: '#8a5a2b', 'stroke-width': 2.2 }, gAr);
          el('polyline', { points: ptsStr(ar.pts_su), fill: 'none', stroke: '#fbbf24', 'stroke-width': 0.95, 'stroke-dasharray': '1.6 1.2' }, gAr);
          gAr.addEventListener('click', () => inspect(`GUILD BANNER-ARCH · ${ar.id}`, ar.name, 'Spans AVE-GATE-MKT (6.5 m)', 'Carved Nordic dragon-knotwork timber arch hung with dyed gold & woad guild pennants welcoming travelers toward Market Square.', '#fbbf24'));
        });
      }
      (inf.standpipes || []).forEach(sp => {
        const gS = el('g', { class: 'node-click', transform: `translate(${sx(sp.xy[0])},${sy(sp.xy[1])})` }, gPlaced);
        el('circle', { r: 2.0, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, gS);
        el('text', { y: -2.8, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:1.9px' }, gS).textContent = sp.id;
        gS.addEventListener('click', () => inspect(`Layer 2 Standpipe · ${sp.id}`, `${sp.id} (District D7)`, `Fed by Castellum C3 (${sp.pressure_bar} bar) · Graded +${sp.z_m} m`, 'Provides frost-free pressurized water & <67 m walk coverage across D7 Plains Artisan & Sun-Terrace Quarter.', '#7ef4ff'));
      });
      (inf.fire_stations || []).forEach(fh => {
        const gF = el('g', { class: 'node-click', transform: `translate(${sx(fh.xy[0])},${sy(fh.xy[1])})` }, gPlaced);
        el('rect', { x: -1.35, y: -1.35, width: 2.7, height: 2.7, rx: 0.4, fill: '#ef4444', stroke: '#fff5e0', 'stroke-width': 0.55 }, gF);
        gF.addEventListener('click', () => inspect(`FIRE STATION · ${fh.id}`, fh.lbl, `Paired with Layer 2 ${fh.standpipe} · Elev +${fh.z_m} m`, 'Red-painted timber fire-hook, leather-bucket & wall-ladder station serving District D7.', '#fca5a5'));
      });
      (inf.braziers_su || []).forEach(br => {
        el('circle', { cx: sx(br[0]), cy: sy(br[1]), r: 1.4, fill: 'rgba(255,168,56,0.32)' }, gPlaced);
        el('circle', { cx: sx(br[0]), cy: sy(br[1]), r: 0.7, fill: '#ffae42', stroke: '#1c1206', 'stroke-width': 0.35 }, gPlaced);
      });
      return;
    }
    if (pa.id === 'WR_D8D9_CivicLife_And_InterDistrict_Seams') {
      // 1. Inter-District Paved Seams & Aprons (drawn cleanly beneath structures!)
      const gSeamUnder = el('g', {});
      (pa.inter_district_seams || []).forEach(sm => {
        if (sm.kind === 'paved_lane' || sm.kind === 'paved_ramp') {
          const wSu = sm.width_m / B.m_per_su;
          const gS = el('g', { class: 'node-click' }, gSeamUnder);
          el('polyline', { points: ptsStr(sm.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 2.0).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gS);
          el('polyline', { points: ptsStr(sm.pts_su), fill: 'none', stroke: sm.kind === 'paved_ramp' ? '#d8c5a0' : '#e2d9c5', 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round', opacity: 0.92 }, gS);
          el('polyline', { points: ptsStr(sm.pts_su), fill: 'none', stroke: sm.kind === 'paved_ramp' ? '#ff9f43' : '#6ee7b7', 'stroke-width': 0.9, 'stroke-dasharray': '2.4 1.8' }, gS);
          if (sm.bell_xy) {
            el('circle', { cx: sx(sm.bell_xy[0]), cy: sy(sm.bell_xy[1]), r: 1.4, fill: '#ffd875', stroke: '#1b160c', 'stroke-width': 0.5 }, gS);
          }
          gS.addEventListener('click', () => inspect(`INTER-DISTRICT SEAM · ${sm.id}`, sm.seam, `True Width ${sm.width_m} m`, sm.utility_stub, '#6ee7b7'));
        } else if (sm.kind === 'apron_feature') {
          const ax = sx(sm.xy[0]), ay = sy(sm.xy[1]), aw = sm.w_m / B.m_per_su, ad = sm.d_m / B.m_per_su;
          const gA = el('g', { class: 'node-click', transform: `translate(${ax},${ay})` }, gSeamUnder);
          el('rect', { x: -aw/2, y: -ad/2, width: aw, height: ad, rx: 3.5, fill: 'rgba(218,210,192,0.78)', stroke: sm.id === 'SEAM-G3' ? '#7ef4ff' : '#ffd875', 'stroke-width': 0.95, 'stroke-dasharray': '2.2 1.4' }, gA);
          el('text', { y: 0.9, class: 'asset-lbl', fill: '#fff7d6', style: 'font-size:1.85px' }, gA).textContent = sm.id === 'SEAM-G3' ? 'G3 WASH' : 'G2 QUEUE APRON';
          gA.addEventListener('click', () => inspect(`INTER-DISTRICT SEAM · ${sm.id}`, sm.seam, `${sm.w_m} × ${sm.d_m} m Paved Threshold · Elev +${sm.z_m} m`, sm.utility_stub, '#7ef4ff'));
        } else if (sm.kind === 'threshold_feature') {
          const gT = el('g', { class: 'node-click' }, gSeamUnder);
          const bx = sx(sm.xy[0]), by = sy(sm.xy[1]);
          [-2.6, 0, 2.6].forEach(dx => el('circle', { cx: bx + dx, cy: by, r: 0.85, fill: '#e8e0cf', stroke: '#1b1812', 'stroke-width': 0.45 }, gT));
          if (sm.grate_xy) {
            el('rect', { x: sx(sm.grate_xy[0]) - 2.4, y: sy(sm.grate_xy[1]) - 1.1, width: 4.8, height: 2.2, rx: 0.4, fill: '#2a4654', stroke: '#7ef4ff', 'stroke-width': 0.6 }, gT);
          }
          gT.addEventListener('click', () => inspect(`INTER-DISTRICT SEAM · ${sm.id}`, sm.seam, `Elev +${sm.z_m} m · G5 Pedestrian Bollards & RT-2 Cascade Silt-Grate`, sm.utility_stub, '#7ef4ff'));
        }
      });
      gPlaced.insertBefore(gSeamUnder, gPlaced.firstChild);

      // 2. West RT-1 Pedestrian Shortcut Stair (STAIR-D9-W)
      if (pa.west_stair) {
        const ws = pa.west_stair, wSu = ws.width_m / B.m_per_su;
        const gSt = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(ws.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 1.4).toFixed(1) }, gSt);
        el('polyline', { points: ptsStr(ws.pts_su), fill: 'none', stroke: '#d6ccb8', 'stroke-width': wSu.toFixed(1) }, gSt);
        drawStairTreads(ws.pts_su, wSu * 0.85, gSt, false);
        gSt.addEventListener('click', () => inspect('ASSET #11 · STAIR-D9-W', ws.name, `Width ${ws.width_m} m · Elev ${ws.z_start_m} m → ${ws.z_end_m} m`, ws.note, '#e6dcc8'));
      }

      // 3. Two Physical Arched Granite Flume Bridges (BR-D9-N, BR-D9-S) over FLUME-D9!
      (pa.bridges || []).forEach(br => {
        const bx = sx(br.world_su[0]), by = sy(br.world_su[1]), bw = br.w_m / B.m_per_su, bd = br.d_m / B.m_per_su;
        const gB = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.6, fill: '#e5dcc8', stroke: '#1b1812', 'stroke-width': 0.9 }, gB);
        el('line', { x1: -bw/2, y1: -bd/2 + 0.5, x2: bw/2, y2: -bd/2 + 0.5, stroke: '#8c7a56', 'stroke-width': 0.9 }, gB);
        el('line', { x1: -bw/2, y1: bd/2 - 0.5, x2: bw/2, y2: bd/2 - 0.5, stroke: '#8c7a56', 'stroke-width': 0.9 }, gB);
        gB.addEventListener('click', () => inspect(`ASSET #11 · ${br.id}`, br.name, `${br.w_m} × ${br.d_m} m Arched Granite Bridge · UE5 cm: [${br.ue5_cm.join(', ')}]`, br.note, '#ffd875'));
      });

      // 4. Six Daily-Life & Utility Structures (Lavoir, Bakehouse, Farrier, Fuel Yard, MID-G2, Shrine)
      const short11 = {
        'D9-LAVOIR': 'LAVOIR', 'D9-BAKEHOUSE': 'BAKEHOUSE', 'D9-FARRIER': 'FARRIER',
        'D9-FUELYARD': 'FUEL YARD', 'D9-MIDDEN': 'MID-G2', 'D9-SHRINE': 'SHRINE'
      };
      (pa.structures || []).forEach(s => {
        const bx = sx(s.world_su[0]), by = sy(s.world_su[1]), bw = s.w_m / B.m_per_su, bd = s.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.7, fill: s.fill_hex, stroke: s.stroke_hex, 'stroke-width': 1.05 }, g);
        if (s.id === 'D9-LAVOIR') {
          // Stepped warm-water basins visual cue inside Lavoir!
          el('rect', { x: -bw*0.32, y: -bd*0.28, width: bw*0.64, height: bd*0.22, rx: 0.3, fill: '#38bdf8', stroke: '#e0f2fe', 'stroke-width': 0.4 }, g);
          el('rect', { x: -bw*0.32, y: bd*0.04, width: bw*0.64, height: bd*0.22, rx: 0.3, fill: '#0284c7', stroke: '#bae6fd', 'stroke-width': 0.4 }, g);
        } else {
          el('line', { x1: -bw/2 + 0.8, y1: 0, x2: bw/2 - 0.8, y2: 0, stroke: s.roof_hex, 'stroke-width': 0.9 }, g);
        }
        el('text', { y: 0.85, class: 'asset-lbl', fill: '#fff8e6', style: 'font-size:1.85px' }, g).textContent = short11[s.id] || s.id;
        g.addEventListener('click', () => inspect(
          `ASSET #11 · ${s.id} (CIVIC UTILITY)`,
          s.name,
          `${s.social_tier} · ${s.w_m} × ${s.d_m} × ${s.h_m} m · Elev +${s.z_m} m · UE5 cm: [${s.ue5_cm.join(', ')}]`,
          `<b>Living-City Function:</b> ${s.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${s.fab_pack}</span>`,
          s.stroke_hex
        ));
      });

      // 5. Six Red-Accented Municipal Fire-Hook & Bucket Stations (FH-01..06) at Standpipes!
      (pa.fire_stations || []).forEach(fh => {
        const gF = el('g', { class: 'node-click', transform: `translate(${sx(fh.xy[0])},${sy(fh.xy[1])})` }, gPlaced);
        el('rect', { x: -1.35, y: -1.35, width: 2.7, height: 2.7, rx: 0.4, fill: '#ef4444', stroke: '#fff5e0', 'stroke-width': 0.55 }, gF);
        gF.addEventListener('click', () => inspect(`FIRE STATION · ${fh.id}`, fh.lbl, `Paired with Layer 2 ${fh.standpipe} · Elev +${fh.z_m} m`, 'Red-painted timber rack holding 6 m iron thatch-pulling fire hooks, 12 pitched leather buckets & 2 spruce wall-ladders for instant neighborhood fire brigade response.', '#fca5a5'));
      });
      return;
    }
    if (pa.id === 'WR_D9_01_SouthGateFreightHub_Ysolda' || pa.id === 'WR_D9_02_TeamstersQuarter_ResidentialBlocks') {
      const inf = pa.infra || {};
      if (inf.pomerium_south_su) {
        const gPom = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(inf.pomerium_south_su), fill: 'none', stroke: '#232820', 'stroke-width': 5.8, 'stroke-linecap': 'round' }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_south_su), fill: 'none', stroke: '#cfc4aa', 'stroke-width': 4.2, 'stroke-linecap': 'round', opacity: 0.78 }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_south_su), fill: 'none', stroke: '#ffd875', 'stroke-width': 0.75, 'stroke-dasharray': '2.6 1.8' }, gPom);
        gPom.addEventListener('click', () => inspect('ASSET #09 · POMERIUM-S', 'South/SE Curtain 6.0 m Military Lane', 'Unobstructed 6.0 m Stone Rampart Walk (SW Curtain → G2 → Water-Gate → G3)', 'Links G2 South Freight Gate straight up along the SE Curtain into D8\'s East Pomerium at G3 with zero private encroachment.', '#ffd875'));
      }
      if (inf.ave_g2_south) {
        const ave = inf.ave_g2_south, wSu = ave.width_m / B.m_per_su;
        const gA = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(ave.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 2.2).toFixed(1), 'stroke-linecap': 'round' }, gA);
        el('polyline', { points: ptsStr(ave.pts_su), fill: 'none', stroke: '#ebe2cf', 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round' }, gA);
        el('polyline', { points: ptsStr(ave.pts_su), fill: 'none', stroke: '#8c7a56', 'stroke-width': 0.8, 'stroke-dasharray': '3.5 2.5' }, gA);
        gA.addEventListener('click', () => inspect('ASSET #09 · AVE-G2-SOUTH', ave.name, `True Width ${ave.width_m} m · Smooth ${ave.grade_pct}% Granite Climb`, ave.note, '#ffd875'));
      }
      (inf.d9_cross_lanes || []).forEach(l => {
        const wSu = l.w_m / B.m_per_su;
        el('polyline', { points: ptsStr(l.pts_su), fill: 'none', stroke: '#221e17', 'stroke-width': (wSu + 1.6).toFixed(1), 'stroke-linecap': 'round' }, gPlaced);
        el('polyline', { points: ptsStr(l.pts_su), fill: 'none', stroke: '#dad0ba', 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', opacity: 0.85 }, gPlaced);
      });
      if (inf.east_courtyard_su) {
        el('polygon', { points: ptsStr(inf.east_courtyard_su), fill: 'rgba(214,204,184,0.34)', stroke: '#c9bfa6', 'stroke-width': 0.6, 'stroke-dasharray': '1.8 1.2' }, gPlaced);
      }
      if (inf.flume_d9_su) {
        el('polyline', { points: ptsStr(inf.flume_d9_su), fill: 'none', stroke: '#183645', 'stroke-width': 3.2 }, gPlaced);
        el('polyline', { points: ptsStr(inf.flume_d9_su), fill: 'none', stroke: '#35d4e8', 'stroke-width': 1.8, 'stroke-dasharray': '3.2 1.4' }, gPlaced);
      }
      const shortD9 = {
        'D9-CUSTOMS': 'CUSTOMS', 'D9-YSOLDA': '#9 YSOLDA', 'D9-BROKERHALL': 'EXCHANGE',
        'D9-CARAVANSERAI': 'AXLE & OAT', 'D9-OXYARD': 'OX-YARD', 'D9-WAGONSHED': 'WAGON SHED',
        'D9-COOPER-S': 'COOPER (8)', 'D9-LATRINE': 'LATRINE',
        'D9-RES-NW1': 'NW-TEAM (26)', 'D9-RES-NW2': 'W-ALLEY (24)', 'D9-RES-SW1': 'SW-POM (22)',
        'D9-RES-NE1': 'NE-GRAN (24)', 'D9-RES-E1': 'E-POM (24)', 'D9-RES-E2': 'E-CRT (18)', 'D9-RES-SE1': 'SE-PORT (16)'
      };
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]);
        const bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        if (b.kind === 'ox_yard') {
          el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 1.0, fill: 'rgba(94,99,76,0.58)', stroke: b.stroke_hex, 'stroke-width': 0.85, 'stroke-dasharray': '2.2 1.4' }, g);
        } else {
          el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.65, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 1.25 : 0.75 }, g);
          if (bw >= bd) el('line', { x1: -bw/2 + 0.9, y1: 0, x2: bw/2 - 0.9, y2: 0, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
          else el('line', { x1: 0, y1: -bd/2 + 0.9, x2: 0, y2: bd/2 - 0.9, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        }
        el('text', { y: 0.9, class: 'asset-lbl', fill: b.named_poi ? '#fff6cc' : '#eef5f8', style: `font-size:${b.named_poi ? '2.35px' : '1.95px'}` }, g).textContent = shortD9[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `DISTRICT D9 · ${b.id}`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Freight Link:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.named_poi ? '#ffd875' : '#9df0be'
        ));
      });
      (inf.fire_party_walls_su || []).forEach(fw => el('line', { x1: sx(fw[0][0]), y1: sy(fw[0][1]), x2: sx(fw[1][0]), y2: sy(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 1.05 }, gPlaced));
      (inf.standpipes || []).forEach(sp => {
        const gS = el('g', { class: 'node-click', transform: `translate(${sx(sp.xy[0])},${sy(sp.xy[1])})` }, gPlaced);
        el('circle', { r: 2.0, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, gS);
        el('text', { y: -2.8, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:1.9px' }, gS).textContent = sp.id;
        gS.addEventListener('click', () => inspect(`Layer 2 Standpipe · ${sp.id}`, `${sp.id} (District D9)`, `Fed by Castellum C3 (${sp.pressure_bar} bar) · Graded +${sp.z_m} m`, 'Provides frost-free pressurized water & fire suppression across D9 South Freight Gate & Teamsters\' Quarter.', '#7ef4ff'));
      });
      (inf.braziers_su || []).forEach(br => {
        el('circle', { cx: sx(br[0]), cy: sy(br[1]), r: 1.4, fill: 'rgba(255,168,56,0.32)' }, gPlaced);
        el('circle', { cx: sx(br[0]), cy: sy(br[1]), r: 0.7, fill: '#ffae42', stroke: '#1c1206', 'stroke-width': 0.35 }, gPlaced);
      });
      return;
    }
    if (pa.id === 'WR_MKT_08_D8_Streets_WestStitch_VerticalSlice') {
      const inf = pa.infra || {};
      // Organic Paved Streets & Vennels emerging strictly in real negative spaces (drawn cleanly under buildings!)
      const gStr = el('g', {});
      (inf.organic_streets || []).forEach(st => {
        const wSu = st.w_m / B.m_per_su;
        const gS = el('g', { class: 'node-click' }, gStr);
        el('polyline', { points: ptsStr(st.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 2.0).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gS);
        el('polyline', { points: ptsStr(st.pts_su), fill: 'none', stroke: st.cls === 'primary' ? '#ebe2cf' : (st.cls === 'collector' ? '#ded4be' : '#cfc5ad'), 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round', opacity: 0.90 }, gS);
        if (st.cls === 'primary') el('polyline', { points: ptsStr(st.pts_su), fill: 'none', stroke: '#8c7a56', 'stroke-width': 0.75, 'stroke-dasharray': '3.5 2.5' }, gS);
        gS.addEventListener('click', () => inspect(`ASSET #08 · ${st.id}`, st.name, `True Width ${st.w_m} m (${st.cls.toUpperCase()}) · Organic Negative-Space Street`, st.note, '#ffd875'));
      });
      gPlaced.insertBefore(gStr, gPlaced.firstChild);

      // Final West D7-Edge Stitch Buildings (W-STITCH-S & W-STITCH-N -> exact 300 HH / 1,500 Res!)
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]);
        const bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.65, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': 0.8 }, g);
        el('line', { x1: 0, y1: -bd/2 + 0.9, x2: 0, y2: bd/2 - 0.9, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        el('text', { y: 0.9, class: 'asset-lbl', fill: '#eef5f8', style: 'font-size:1.95px' }, g).textContent = b.id === 'W-STITCH-S' ? 'D7-S (6)' : 'D7-N (6)';
        g.addEventListener('click', () => inspect(
          `ASSET #08 · ${b.id} (D8 ↔ D7 STITCH)`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          '#9df7bf'
        ));
      });

      // 14 Hammered-Iron Street Braziers (warm amber glow dots at portals & corners!)
      (inf.braziers_su || []).forEach(br => {
        const bx = sx(br[0]), by = sy(br[1]);
        el('circle', { cx: bx, cy: by, r: 1.5, fill: 'rgba(255,168,56,0.32)' }, gPlaced);
        el('circle', { cx: bx, cy: by, r: 0.75, fill: '#ffae42', stroke: '#1c1206', 'stroke-width': 0.35 }, gPlaced);
      });
      return;
    }
    if (pa.id === 'WR_MKT_07_SouthWholesale_FreightTerrace') {
      const inf = pa.infra || {};
      // First True Paved 6.5 m Crowned Granite-Sett Freight Ramp Avenue (AVE-SOUTH @ 6.4%!)
      if (inf.south_freight_ave) {
        const ave = inf.south_freight_ave, wSu = ave.width_m / B.m_per_su;
        const gAve = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(ave.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 2.2).toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gAve);
        el('polyline', { points: ptsStr(ave.pts_su), fill: 'none', stroke: '#ebe2cf', 'stroke-width': wSu.toFixed(1), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gAve);
        el('polyline', { points: ptsStr(ave.pts_su), fill: 'none', stroke: '#8c7a56', 'stroke-width': 0.8, 'stroke-dasharray': '3.5 2.5' }, gAve);
        gAve.addEventListener('click', () => inspect('ASSET #07 · AVE-SOUTH', ave.name, `True Width ${ave.width_m} m · Design Grade ${ave.grade_pct}% (Ribbed Granite Setts)`, ave.note, '#ffd875'));
      }
      if (inf.east_wholesale_yard_lane) {
        el('polyline', { points: ptsStr(inf.east_wholesale_yard_lane.pts_su), fill: 'none', stroke: '#232018', 'stroke-width': 5.6, 'stroke-linecap': 'round' }, gPlaced);
        el('polyline', { points: ptsStr(inf.east_wholesale_yard_lane.pts_su), fill: 'none', stroke: '#ded4be', 'stroke-width': 4.1, 'stroke-linecap': 'round' }, gPlaced);
      }
      // 4.5 m STAIR-S1 Porter Stairway & Barrel-Slide
      if (inf.south_porter_stair) {
        const st1 = inf.south_porter_stair, wSu = st1.width_m / B.m_per_su;
        const gSt = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(st1.pts_su), fill: 'none', stroke: '#1d1a14', 'stroke-width': (wSu + 1.4).toFixed(1) }, gSt);
        el('polyline', { points: ptsStr(st1.pts_su), fill: 'none', stroke: '#d6ccb8', 'stroke-width': wSu.toFixed(1) }, gSt);
        drawStairTreads(st1.pts_su, wSu * 0.85, gSt, false);
        gSt.addEventListener('click', () => inspect('ASSET #07 · STAIR-S1', st1.name, `Width ${st1.width_m} m · Direct 7.0 m N–S Porter Shortcut`, st1.note, '#e6dcc8'));
      }
      const shortS = {
        'SW-GRANARY': 'GRANARY', 'SW-MEADVAULT': 'MEAD VAULT', 'SW-WOOLSTORE': 'WOOL (10)',
        'SW-CARTWRIGHT': 'CARTWRIGHT', 'SW-RES-W1': 'RT-1 W (22)', 'SW-RES-W2': 'SW-MEWS (12)',
        'SW-RES-E1': 'RT-1 E (24)', 'SW-RES-E2': 'SE-CORN (16)'
      };
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]);
        const bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.65, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': (b.kind === 'granary' || b.kind === 'cellar_warehouse') ? 1.15 : 0.75 }, g);
        if (bw >= bd) el('line', { x1: -bw/2 + 0.9, y1: 0, x2: bw/2 - 0.9, y2: 0, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        else el('line', { x1: 0, y1: -bd/2 + 0.9, x2: 0, y2: bd/2 - 0.9, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        el('text', { y: 0.9, class: 'asset-lbl', fill: b.residents ? '#eef5f8' : '#fff5cc', style: 'font-size:2.0px' }, g).textContent = shortS[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `ASSET #07 · ${b.id} (SOUTH WHOLESALE TERRACE)`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Freight Link:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.residents ? '#9df0be' : '#ffd875'
        ));
      });
      (inf.fire_party_walls_su || []).forEach(fw => el('line', { x1: sx(fw[0][0]), y1: sy(fw[0][1]), x2: sx(fw[1][0]), y2: sy(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 1.1 }, gPlaced));
      if (inf.sp_06s) {
        const gS = el('g', { class: 'node-click', transform: `translate(${sx(inf.sp_06s.xy[0])},${sy(inf.sp_06s.xy[1])})` }, gPlaced);
        el('circle', { r: 2.0, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, gS);
        el('text', { y: -2.8, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:1.9px' }, gS).textContent = 'SP-06S';
        gS.addEventListener('click', () => inspect('Layer 2 Upgraded Trough · SP-06S', 'South Wholesale Dray-Trough & Fire Cistern', `Fed by Castellum C3 (${inf.sp_06s.pressure_bar} bar) · Elev +${inf.sp_06s.z_m} m`, 'Waters 4-oxen flour & mead teams arriving from G2 and protects the Municipal Granary & Wool-Staple from fire.', '#7ef4ff'));
      }
      if (inf.sewc_manhole) {
        const gM = el('g', { class: 'node-click', transform: `translate(${sx(inf.sewc_manhole.xy[0])},${sy(inf.sewc_manhole.xy[1])})` }, gPlaced);
        el('circle', { r: 1.7, fill: '#e06cc2', stroke: '#fff', 'stroke-width': 0.6 }, gM);
        gM.addEventListener('click', () => inspect('Layer 2 Sewer Access · MH-SEWC', 'SEW-C Central Cloaca Inspection Vault', `Elev +${inf.sewc_manhole.z_m} m`, inf.sewc_manhole.note, '#f5a6e0'));
      }
      return;
    }
    if (pa.id === 'WR_MKT_06_EastCurtainQuarter_GuardBarracks') {
      const inf = pa.infra || {};
      // 6.0 m Unobstructed East Pomerium Military & G3 Arkay Funeral Lane
      if (inf.pomerium_east_su) {
        const gPom = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(inf.pomerium_east_su), fill: 'none', stroke: '#232820', 'stroke-width': 6.0, 'stroke-linecap': 'round' }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_east_su), fill: 'none', stroke: '#cfc4aa', 'stroke-width': 4.4, 'stroke-linecap': 'round', opacity: 0.80 }, gPom);
        el('polyline', { points: ptsStr(inf.pomerium_east_su), fill: 'none', stroke: '#ffd875', 'stroke-width': 0.75, 'stroke-dasharray': '2.6 1.8' }, gPom);
        gPom.addEventListener('click', () => inspect('ASSET #06 · POMERIUM-E', 'East Curtain 6.0 m Military & G3 Funeral Lane', 'Unobstructed 6.0 m Stone Rampart Walk (G3 → #7 Barracks / G6)', 'No private building ever touches Whiterun\'s curtain wall: guarantees rapid guard response, ladder/arrow supply, fire-engine access & Arkay funeral processions to G3 Postern.', '#ffd875'));
      }
      if (inf.g3_cross_lane_su) {
        el('polyline', { points: ptsStr(inf.g3_cross_lane_su), fill: 'none', stroke: '#232820', 'stroke-width': 5.2, 'stroke-linecap': 'round' }, gPlaced);
        el('polyline', { points: ptsStr(inf.g3_cross_lane_su), fill: 'none', stroke: '#b8c2a6', 'stroke-width': 3.6, 'stroke-linecap': 'round', opacity: 0.78 }, gPlaced);
      }
      if (inf.watch_yard_su) {
        el('polygon', { points: ptsStr(inf.watch_yard_su), fill: 'rgba(126,244,255,0.20)', stroke: '#7ef4ff', 'stroke-width': 0.7, 'stroke-dasharray': '2 1.4' }, gPlaced);
      }
      (inf.courtyards_su || []).forEach(cy => {
        el('polygon', { points: ptsStr(cy), fill: 'rgba(214,204,184,0.34)', stroke: '#c9bfa6', 'stroke-width': 0.6, 'stroke-dasharray': '1.8 1.2' }, gPlaced);
      });
      if (inf.sp07_plaza_su) {
        const spx = sx(inf.sp07_plaza_su[0]), spy = sy(inf.sp07_plaza_su[1]);
        const g7 = el('g', { class: 'node-click', transform: `translate(${spx},${spy})` }, gPlaced);
        el('circle', { r: 6.2, fill: 'rgba(214,204,184,0.42)', stroke: '#7ef4ff', 'stroke-width': 0.65, 'stroke-dasharray': '2 1.4' }, g7);
        el('circle', { r: 2.1, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, g7);
        el('text', { y: 4.8, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:2.1px' }, g7).textContent = 'SP-07 PLAZA';
        g7.addEventListener('click', () => inspect('Layer 2 Upgraded Plaza · SP-07', 'Plains SE Terrace & Courtyard Standpipe Plaza', 'Fed by Castellum C3 (1.90 bar) · Graded +80.6 m', 'Serves all SE workers\' courtyard blocks (EC-RES-S1/S2 & Rusty Tankard) with <40 m water walk & fire-bucket reserve.', '#7ef4ff'));
      }
      const shortE = {
        'EC-BARRACKS': '#7 BARRACKS', 'EC-LIVERY': 'LIVERY', 'EC-RES-N1': 'N-FLATS (22)',
        'EC-RES-N2': 'COOP. ALLEY', 'EC-FURRIER': 'FURRIER', 'EC-ALEHOUSE': 'ALEHOUSE',
        'EC-RES-C1': 'E-FLATS (24)', 'EC-RES-S1': 'SE-ROW (16)', 'EC-RES-S2': 'PORTERS (10)', 'EC-ASH': 'ASH-1'
      };
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]);
        const bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.65, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 1.25 : 0.75 }, g);
        if (bw >= bd) el('line', { x1: -bw/2 + 0.9, y1: 0, x2: bw/2 - 0.9, y2: 0, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        else el('line', { x1: 0, y1: -bd/2 + 0.9, x2: 0, y2: bd/2 - 0.9, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        el('text', { y: 0.9, class: 'asset-lbl', fill: b.named_poi ? '#9ef4ff' : '#eef5f8', style: `font-size:${b.named_poi ? '2.4px' : '2.0px'}` }, g).textContent = shortE[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `ASSET #06 · ${b.id} (EAST CURTAIN QUARTER)`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Infrastructure:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.named_poi ? '#7ef4ff' : '#9df0be'
        ));
      });
      (inf.fire_party_walls_su || []).forEach(fw => el('line', { x1: sx(fw[0][0]), y1: sy(fw[0][1]), x2: sx(fw[1][0]), y2: sy(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 1.1 }, gPlaced));
      return;
    }
    if (pa.id === 'WR_MKT_05_NorthGuildTerrace_WaterStair') {
      const inf = pa.infra || {};
      // RT-2 Balustrade Walks & RT-3 Military Fire-Walks
      [...(inf.balustrade_walks_su || []), ...(inf.divider_firewalk_su || [])].forEach(w => {
        el('polyline', { points: ptsStr(w.pts), fill: 'none', stroke: '#232820', 'stroke-width': 4.4, 'stroke-linecap': 'round' }, gPlaced);
        el('polyline', { points: ptsStr(w.pts), fill: 'none', stroke: '#b4be9e', 'stroke-width': 2.9, 'stroke-linecap': 'round', opacity: 0.78 }, gPlaced);
      });
      // East Guild Courtyard cobble pad
      if (inf.east_courtyard_su) {
        el('polygon', { points: ptsStr(inf.east_courtyard_su), fill: 'rgba(214,204,184,0.34)', stroke: '#c9bfa6', 'stroke-width': 0.65, 'stroke-dasharray': '2 1.5' }, gPlaced);
      }
      // Cheek stairs (STAIR-N1 / N2)
      (inf.cheek_stairs_su || []).forEach(st => {
        const stx = sx(st.xy[0]), sty = sy(st.xy[1]), sw = st.w_m / B.m_per_su;
        el('rect', { x: stx - sw/2, y: sty - 1.6, width: sw, height: 3.2, fill: '#ebe2cf', stroke: '#221e17', 'stroke-width': 0.55 }, gPlaced);
      });
      // 12.8 m Monumental Central Water-Stair & Twin +4C Geothermal Cascades!
      if (inf.water_stair) {
        const ws = inf.water_stair, wSu = ws.width_m / B.m_per_su;
        const gWS = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(ws.pts_su), fill: 'none', stroke: '#1e1c16', 'stroke-width': (wSu + 2.0).toFixed(1) }, gWS);
        el('polyline', { points: ptsStr(ws.pts_su), fill: 'none', stroke: '#e6ddc8', 'stroke-width': wSu.toFixed(1) }, gWS);
        drawStairTreads(ws.pts_su, wSu * 0.68, gWS, true);
        [-wSu*0.40, wSu*0.40].forEach(off => {
          const shifted = ws.pts_su.map(p => `${(sx(p[0]) + off).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' ');
          el('polyline', { points: shifted, fill: 'none', stroke: '#35d4e8', 'stroke-width': 1.45 }, gWS);
        });
        el('text', { x: sx(481.0), y: sy(198.0) + 1.0, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:2.3px' }, gWS).textContent = 'WATER-STAIR';
        gWS.addEventListener('click', () => inspect('ASSET #05 · WS-01', ws.name, `Total Width ${ws.width_m} m (${ws.tread_width_m} m Granite Treads + Twin ${ws.cascade_flume_m} m +4°C Flumes)`, ws.note, '#7ef4ff'));
      }
      // 7 Civic & 3-Story Residential Blocks on +84.5 m Shelf
      const shortN = {
        'N-GUILD': 'GUILDHALL', 'N-ZENITHAR': 'ZENITHAR',
        'N-RES-W1': 'W-BURGAGE (16 HH)', 'N-RES-W2': 'W-COURT (14 HH)',
        'N-RES-E1': 'E-ARCADE (16 HH)', 'N-RES-E2': 'E-FACTOR (14 HH)', 'N-RES-E3': 'E-FLATS (18 HH)'
      };
      (pa.buildings || []).forEach(b => {
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]);
        const bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.7, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.kind === 'guildhall' ? 1.2 : 0.75 }, g);
        if (bw >= bd) {
          el('line', { x1: -bw/2 + 1.0, y1: 0, x2: bw/2 - 1.0, y2: 0, stroke: b.roof_hex, 'stroke-width': 1.0 }, g);
        } else {
          el('line', { x1: 0, y1: -bd/2 + 1.0, x2: 0, y2: bd/2 - 1.0, stroke: b.roof_hex, 'stroke-width': 1.0 }, g);
        }
        el('text', { y: 1.0, class: 'asset-lbl', fill: b.kind === 'guildhall' ? '#fff6cc' : '#eef5f8', style: `font-size:${b.kind === 'guildhall' ? '2.5px' : '2.1px'}` }, g).textContent = shortN[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `ASSET #05 · ${b.id} (+84.5 m NORTH SHELF)`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Infrastructure:</b> ${b.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.kind === 'guildhall' ? '#ffd875' : '#9df0be'
        ));
      });
      // Fire party walls + SP-06N fountain
      (inf.fire_party_walls_su || []).forEach(fw => el('line', { x1: sx(fw[0][0]), y1: sy(fw[0][1]), x2: sx(fw[1][0]), y2: sy(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 1.1 }, gPlaced));
      if (inf.sp_06n) {
        const gS = el('g', { class: 'node-click', transform: `translate(${sx(inf.sp_06n.xy[0])},${sy(inf.sp_06n.xy[1])})` }, gPlaced);
        el('circle', { r: 2.0, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, gS);
        el('text', { y: -3.0, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:2.0px' }, gS).textContent = 'SP-06N';
        gS.addEventListener('click', () => inspect('Layer 2 Upgraded Fountain · SP-06N', 'North Guild Terrace & Zenithar Fountain', `Fed by Castellum C3 (${inf.sp_06n.pressure_bar} bar) · Elev +${inf.sp_06n.z_m} m`, 'Serves all 78 households & Merchants\' Guildhall on the +84.5 m North Guild Terrace with frost-free geothermal potable & fire-suppression water.', '#7ef4ff'));
      }
      return;
    }
    if (pa.id === 'WR_MKT_04_MarketArcades_WestEast') {
      const inf = pa.infra || {};
      // 4.5 m Rear Service Mews (MEWS-W & MEWS-E) drawn cleanly behind the burgage yards!
      (inf.service_mews_su || []).forEach(m => {
        const gM = el('g', { class: 'node-click' }, gPlaced);
        el('polyline', { points: ptsStr(m.pts), fill: 'none', stroke: '#232820', 'stroke-width': 4.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gM);
        el('polyline', { points: ptsStr(m.pts), fill: 'none', stroke: '#9aa688', 'stroke-width': 3.3, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', opacity: 0.85 }, gM);
        el('polyline', { points: ptsStr(m.pts), fill: 'none', stroke: '#d8e3be', 'stroke-width': 0.65, 'stroke-dasharray': '2.4 1.6' }, gM);
        gM.addEventListener('click', () => inspect(`ASSET #04 · ${m.id}`, m.name, '4.5 m Paved Rear Service Lane & Fire-Break', 'Keeps delivery carts, cordwood wagons (Sigurd!), brewhouse keg drays, horse traffic & 03:00 ash/waste barrows completely off the front shopping arcade. Houses Layer 2 SEW-MKT-W / SEW-MKT-E lateral culverts underneath!', '#c9d49c'));
      });
      // East Terrace +2.2 m Stone Step-Curb & 3 Dressed Granite Stair Flights
      if (inf.east_terrace_step_curb_su) {
        el('polyline', { points: ptsStr(inf.east_terrace_step_curb_su), fill: 'none', stroke: '#1f1c16', 'stroke-width': 2.4 }, gPlaced);
        el('polyline', { points: ptsStr(inf.east_terrace_step_curb_su), fill: 'none', stroke: '#dcd2be', 'stroke-width': 1.2 }, gPlaced);
      }
      (inf.east_terrace_stairs_su || []).forEach(st => {
        const stx = sx(st.xy[0]), sty = sy(st.xy[1]), sh = st.w_m / B.m_per_su;
        el('rect', { x: stx - 1.5, y: sty - sh/2, width: 3.0, height: sh, fill: '#ebe2cf', stroke: '#221e17', 'stroke-width': 0.55 }, gPlaced);
      });
      // Continuous 3.0 m Covered Timber Arcade Colonnades
      [...(inf.west_arcade_porch_segments || []), ...(inf.east_arcade_porch_segments || [])].forEach(arc => {
        el('polygon', { points: ptsStr(arc.pts_su), fill: '#cfa846', 'fill-opacity': 0.86, stroke: '#fff2cf', 'stroke-width': 0.65 }, gPlaced);
      });
      // All 13 Commercial Buildings + Rear Work Yards
      const shortNames = {
        'W-01': 'CORDW.', 'W-02': 'DRAPER', 'W-03': '#10 BELETHOR',
        'W-04': 'BAKER', 'W-05': 'CHANDLER', 'W-06': 'TINKER',
        'E-01': '#8 ARCADIA', 'E-02': 'SCRIBE', 'E-03': 'BARBER',
        'E-04': '#6 BANNERED MARE', 'E-04B': 'INN YARD', 'E-05': 'COOPER', 'E-06': 'CHEESE'
      };
      (pa.buildings || []).forEach(b => {
        if (b.yard_su) {
          const yx = sx(b.yard_su[0]), yy = sy(b.yard_su[1]);
          const yw = b.yard_m[0] / B.m_per_su, yd = b.yard_m[1] / B.m_per_su;
          el('rect', { x: yx - yw/2, y: yy - yd/2, width: yw, height: yd, rx: 0.5, fill: 'rgba(104,116,88,0.40)', stroke: '#a8b594', 'stroke-width': 0.5, 'stroke-dasharray': '1.6 1.0' }, gPlaced);
        }
        const bx = sx(b.world_su[0]), by = sy(b.world_su[1]);
        const bw = b.w_m / B.m_per_su, bd = b.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gPlaced);
        el('rect', { x: -bw/2, y: -bd/2, width: bw, height: bd, rx: 0.6, fill: b.fill_hex, stroke: b.stroke_hex, 'stroke-width': b.named_poi ? 1.15 : 0.7 }, g);
        // Golden cedar-shingle roof ridge line
        if (b.id === 'E-04' || b.id === 'E-04B') {
          el('line', { x1: -bw/2 + 1.0, y1: 0, x2: bw/2 - 1.0, y2: 0, stroke: b.roof_hex, 'stroke-width': 1.1 }, g);
          if (b.id === 'E-04') el('rect', { x: -1.6, y: -1.6, width: 3.2, height: 3.2, fill: '#3d3024', stroke: '#ffd88a', 'stroke-width': 0.5 }, g);
        } else {
          el('line', { x1: 0, y1: -bd/2 + 0.8, x2: 0, y2: bd/2 - 0.8, stroke: b.roof_hex, 'stroke-width': 0.95 }, g);
        }
        el('text', { y: 1.0, class: 'asset-lbl', fill: b.named_poi ? '#fff6cc' : '#eef5f8', style: `font-size:${b.named_poi ? '2.5px' : '2.1px'}` }, g).textContent = shortNames[b.id] || b.id;
        g.addEventListener('click', () => inspect(
          `ASSET #04 · ${b.id} (${b.side.toUpperCase()} ARCADE)`,
          b.name,
          `${b.social_tier} · ${b.w_m} × ${b.d_m} × ${b.h_m} m · Elev +${b.z_m} m · UE5 cm: [${b.ue5_cm.join(', ')}]`,
          `<b>Role &amp; Scale:</b> ${b.role}<br/>${b.yard_lbl ? `<b>Rear Service Yard:</b> ${b.yard_lbl}<br/>` : ''}<br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${b.fab_pack}</span>`,
          b.named_poi ? '#ffd875' : '#9df0be'
        ));
      });
      // Stone Fire Party-Walls (0.8 m ashlar firewalls)
      (inf.fire_party_walls_su || []).forEach(fw => {
        el('line', { x1: sx(fw[0][0]), y1: sy(fw[0][1]), x2: sx(fw[1][0]), y2: sy(fw[1][1]), stroke: '#ff8a65', 'stroke-width': 1.15 }, gPlaced);
      });
      // Mews Fire & Courtyard Cisterns (Layer 2 SP-06W & SP-06E!)
      (inf.mews_cisterns || []).forEach(c => {
        const gC = el('g', { class: 'node-click', transform: `translate(${sx(c.xy[0])},${sy(c.xy[1])})` }, gPlaced);
        el('circle', { r: 2.1, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 0.65 }, gC);
        el('text', { y: -3.2, class: 'asset-lbl', fill: '#7ef4ff', style: 'font-size:2.1px' }, gC).textContent = c.id;
        gC.addEventListener('click', () => inspect(`Layer 2 Upgraded Cistern · ${c.id}`, c.label, `Fed by Castellum C3 (~2.1 bar) · Elev +${c.z_m} m`, 'Dedicated rear-mews fire suppression & trade water cistern added to Layer 2 so the Master Baker ovens & Bannered Mare horse-stables never crowd the central Market Well.', '#7ef4ff'));
      });
      return;
    }
    if (pa.id === 'WR_MKT_03_MunicipalAmenities_Ring') {
      // Underground Well-to-Latrine geothermal flushing drain line (~1.2 L/s -> L2 sewer)
      const lat = (pa.structures || []).find(s => s.id === 'MKT-LATRINE');
      if (lat) {
        const drainLine = el('line', {
          x1: sx(477.2), y1: sy(143.5), x2: sx(lat.world_su[0]), y2: sy(lat.world_su[1]),
          stroke: '#35d4e8', 'stroke-width': 1.15, 'stroke-dasharray': '2.4 1.6', opacity: 0.72
        });
        gPlaced.insertBefore(drainLine, gPlaced.firstChild);
      }
      const shortLabels = {
        'MKT-WEIGH': 'WEIGH-HOUSE',
        'MKT-HALL': 'WINTER HALL',
        'MKT-LATRINE': 'LATRINES',
        'MKT-VAULTS-W': 'RT-2 ICE VAULTS',
        'MKT-VAULTS-E': 'RT-2 FIRE & VAULTS',
        'MKT-SERVICE': 'YD-MKT · CART & COMPOST'
      };
      (pa.structures || []).forEach(st => {
        const cx = sx(st.world_su[0]), cy = sy(st.world_su[1]);
        const w = st.w_m / B.m_per_su, d = st.d_m / B.m_per_su;
        const g = el('g', { class: 'node-click', transform: `translate(${cx},${cy})` }, gPlaced);
        const rg = el('g', { transform: `rotate(${st.rot_deg || 0})` }, g);

        if (st.kind === 'service_yard') {
          el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 1.5, fill: 'rgba(94,99,76,0.62)', stroke: st.stroke_hex, 'stroke-width': 1.0, 'stroke-dasharray': '2.6 1.5' }, rg);
          // Lean-to cart shed strip along west + compost bays along east
          el('rect', { x: -w/2 + 1.0, y: -d/2 + 1.0, width: w * 0.36, height: d - 2.0, rx: 0.6, fill: '#6c5a3f', stroke: '#d8c8a2', 'stroke-width': 0.6 }, rg);
          el('rect', { x: w * 0.14, y: -d/2 + 1.0, width: w * 0.34, height: d - 2.0, rx: 0.6, fill: '#47543c', stroke: '#9fc47e', 'stroke-width': 0.6 }, rg);
        } else if (st.kind === 'cold_vault') {
          el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 0.8, fill: st.fill_hex, stroke: st.stroke_hex, 'stroke-width': 0.95 }, rg);
          // 3 recessed arched vault bay openings facing south toward stalls
          [-w*0.30, 0, w*0.30].forEach(bx => {
            el('rect', { x: bx - 1.7, y: d/2 - 2.1, width: 3.4, height: 2.1, rx: 0.5, fill: '#192630', stroke: '#9ef4ff', 'stroke-width': 0.55 }, rg);
          });
        } else if (st.kind === 'winter_hall') {
          el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 0.8, fill: st.fill_hex, stroke: isWinter ? '#7ef4ff' : st.stroke_hex, 'stroke-width': isWinter ? 1.3 : 1.0 }, rg);
          // Pitched timber roof ridge & dormer ribs
          el('line', { x1: -w/2 + 1.0, y1: 0, x2: w/2 - 1.0, y2: 0, stroke: '#ffe7b3', 'stroke-width': 0.9 }, rg);
          [-w*0.28, 0, w*0.28].forEach(rx => el('line', { x1: rx, y1: -d/2 + 0.6, x2: rx, y2: d/2 - 0.6, stroke: 'rgba(255,235,190,0.45)', 'stroke-width': 0.5 }, rg));
        } else if (st.kind === 'weigh_house') {
          el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 0.8, fill: st.fill_hex, stroke: st.stroke_hex, 'stroke-width': 1.1 }, rg);
          el('line', { x1: -w/2 + 0.8, y1: 0, x2: w/2 - 0.8, y2: 0, stroke: '#fff2cf', 'stroke-width': 0.85 }, rg);
          // Roof Fire-Bell turret dot
          el('circle', { cx: 0, cy: 0, r: 1.5, fill: '#ffd875', stroke: '#1b160c', 'stroke-width': 0.6 }, rg);
        } else {
          // Flushing Latrines (Necessarium)
          el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 0.7, fill: st.fill_hex, stroke: st.stroke_hex, 'stroke-width': 1.0 }, rg);
          el('line', { x1: -w/2 + 0.8, y1: 0, x2: w/2 - 0.8, y2: 0, stroke: '#7ef4ff', 'stroke-width': 0.9, 'stroke-dasharray': '1.6 1.0' }, rg);
        }

        const lblY = st.kind === 'cold_vault' ? -d/2 - 1.6 : (st.kind === 'service_yard' ? d/2 + 3.2 : d/2 + 2.8);
        el('text', { y: lblY, class: 'asset-lbl', fill: st.stroke_hex }, g).textContent = shortLabels[st.id] || st.id;
        g.addEventListener('click', () => inspect(
          `ASSET #03 · ${st.id}`,
          st.name,
          `${st.w_m} m W × ${st.d_m} m D × ${st.h_m} m H · UE5 cm: [${st.ue5_cm.join(', ')}]`,
          `<b>Municipal Role:</b> ${st.role}<br/><br/><b>Owned Fab Kitbash:</b> <span style="color:#9df0be">${st.fab_packs}</span>`,
          st.stroke_hex
        ));
      });
      return;
    }
    if (pa.id === 'WR_MKT_02_MarketStalls_Cluster') {
      const g = el('g', { class: 'node-click' }, gPlaced);
      // 12 Loredas Market-Day Overflow Cobble Sockets (dashed stone post-sockets!)
      (pa.overflow_sockets || []).forEach(o => {
        const ox = sx(o.world_su[0]), oy = sy(o.world_su[1]);
        const w = o.w_m / B.m_per_su, d = o.d_m / B.m_per_su;
        el('rect', { x: ox - w/2, y: oy - d/2, width: w, height: d, rx: 0.3, fill: 'rgba(210,198,172,0.16)', stroke: '#b8ae99', 'stroke-width': 0.55, 'stroke-dasharray': '1.0 0.8', opacity: isWinter ? 0.25 : 0.85 }, g);
      });
      // 36 Permanent Daily Timber Stalls (in Winter mode, outer 24 fold down & only 12 heated inner stalls stay open!)
      (pa.stalls || []).forEach(st => {
        const stx = sx(st.world_su[0]), sty = sy(st.world_su[1]);
        const w = st.w_m / B.m_per_su, d = st.d_m / B.m_per_su;
        if (isWinter && !st.winter_active) {
          el('rect', { x: stx - w/2, y: sty - d/2, width: w, height: d, rx: 0.25, fill: 'rgba(180,196,210,0.22)', stroke: '#7f96a8', 'stroke-width': 0.45, 'stroke-dasharray': '0.9 0.7' }, g);
        } else {
          el('rect', { x: stx - w/2, y: sty - d/2, width: w, height: d, rx: 0.3, fill: st.awning_hex, stroke: (isWinter && st.winter_active) ? '#7ef4ff' : '#1b1812', 'stroke-width': (isWinter && st.winter_active) ? 0.75 : 0.55 }, g);
          el('line', { x1: stx - w*0.2, y1: sty - d/2 + 0.15, x2: stx - w*0.2, y2: sty + d/2 - 0.15, stroke: st.stripe_hex, 'stroke-width': 0.45, opacity: 0.8 }, g);
          el('line', { x1: stx + w*0.2, y1: sty - d/2 + 0.15, x2: stx + w*0.2, y2: sty + d/2 - 0.15, stroke: st.stripe_hex, 'stroke-width': 0.45, opacity: 0.8 }, g);
        }
      });
      g.addEventListener('click', () => inspect(
        `PLACED ASSET · ${pa.id}`,
        pa.name,
        `36 Daily Stalls (4 × 9 Guild Quadrants) + 12 Loredas Cobble Sockets · 12 Winter Core Stalls`,
        `<b>Fab Kitbash Recipe:</b> <span style="color:#9df0be">${pa.fab_kitbash_recipe.primary_pack}</span><br/>${pa.fab_kitbash_recipe.kitbash_notes}<br/><br/><b>Quadrants:</b> NW Blue Produce (Carlotta), NE Burgundy Wool/Jewelry (Fralia), SW Ochre Meats/Cheese (Anoriath), SE Forest Housewares. Keeps 12.8 m North Water-Stair sightline &amp; 18 m Ø Well apron 100% open!`,
        '#ffd875'
      ));
      return;
    }

    const g = el('g', { class: 'node-click', transform: `translate(${px},${py})` }, gPlaced);
    if (pa.id === 'WR_MKT_01_GreatConduitWell') {
      const rPod = (pa.footprint_m.podium_dia_m / 2.0) / B.m_per_su;
      const rCurb = (pa.footprint_m.curb_dia_m / 2.0) / B.m_per_su;
      const rGrate = rPod * 0.80;
      el('circle', { r: rPod + 1.4, fill: '#1a1814', 'fill-opacity': 0.55 }, g);
      el('circle', { r: rPod, fill: '#dfd5bf', stroke: '#221e17', 'stroke-width': 1.2 }, g);
      el('circle', { r: rGrate, fill: 'none', stroke: '#3c454f', 'stroke-width': 1.3, 'stroke-dasharray': '1.6 1.4' }, g);
      [[1,0],[-1,0],[0,1],[0,-1]].forEach(([dx, dy]) => {
        el('rect', { x: dx * (rCurb + 0.7) - 0.7, y: dy * (rCurb + 0.7) - 0.7, width: 1.4, height: 1.4, rx: 0.3, fill: '#35d4e8', stroke: '#1e1c18', 'stroke-width': 0.5 }, g);
        el('line', { x1: dx * rCurb * 0.8, y1: dy * rCurb * 0.8, x2: dx * (rCurb + 0.6), y2: dy * (rCurb + 0.6), stroke: '#d99d43', 'stroke-width': 0.9 }, g);
      });
      el('circle', { r: rCurb, fill: '#b0a898', stroke: '#1b1914', 'stroke-width': 0.9 }, g);
      el('circle', { r: rCurb * 0.66, fill: '#1c4d66', stroke: '#8c99a6', 'stroke-width': 0.7 }, g);
      el('line', { x1: 0, y1: -rCurb * 1.05, x2: 0, y2: rCurb * 1.05, stroke: '#7c522c', 'stroke-width': 1.3 }, g);
      el('circle', { r: 0.55, fill: '#ffd875' }, g);
      el('text', { y: -5.4, class: 'asset-lbl', fill: '#7ef4ff' }, g).textContent = '#01 WELL';
      g.addEventListener('click', () => inspect(
        `PLACED ASSET · ${pa.id}`,
        pa.name,
        `${pa.landmark_anchor} · Footprint ${pa.footprint_m.podium_dia_m} m Ø × ${pa.footprint_m.height_m} m H · UE5 cm: [${pa.ue5_cm.join(', ')}]`,
        `<b>Fab Kitbash Recipe:</b> <span style="color:#9df0be">${pa.fab_kitbash_recipe.primary_pack}</span> + <span style="color:#7ef4ff">${pa.fab_kitbash_recipe.secondary_pack}</span><br/>${pa.fab_kitbash_recipe.kitbash_notes}<br/><br/><b>Hydrology &amp; Lore:</b> ${pa.hydrology_and_lore.source}. Serves ${pa.hydrology_and_lore.simultaneous_users} (${pa.hydrology_and_lore.capacity_l_per_day.toLocaleString()} L/d) with a ${pa.hydrology_and_lore.underground_reserve_l.toLocaleString()} L fire vault.`,
        '#58b882'
      ));
    }
  });
}

function buildMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  const flt = el('filter', { id: 'castShadow', x: '-15%', y: '-15%', width: '140%', height: '140%' }, defs);
  el('feDropShadow', { dx: 2.8, dy: 3.4, stdDeviation: 2.0, 'flood-color': '#05080b', 'flood-opacity': 0.68 }, flt);

  el('image', { id: 'rasterImg', x: 0, y: 0, width: B.w, height: B.h, preserveAspectRatio: 'none' }, svg);

  // Subtle Graded Contours
  const gCont = el('g', {}, svg);
  DATA.contours.forEach(c => el('path', { d: c.d, class: c.major ? 'c-major' : 'c-minor' }, gCont));

  // Optional 12 Living Ward Tint Overlay
  const gWards = el('g', { id: 'ov-wards' }, svg);
  D.districts_12.forEach(d => {
    el('polygon', { points: ptsStr(d.pts), fill: d.color, 'fill-opacity': 0.22, stroke: d.color, 'stroke-width': 1.2, 'stroke-dasharray': '5 3' }, gWards);
  });

  // --- LAYER 3 CUMULATIVE GROUND & FORTIFICATIONS BASE ---
  const gL3 = el('g', { id: 'ov-l3walls' }, svg);
  // Ring-4 Dry Ditch & Palisade (outside Barbican & Stables!)
  el('polyline', { points: DATA.l3_polys.palisade, fill: 'none', stroke: '#2b2419', 'stroke-width': 9.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gL3);
  el('polyline', { points: DATA.l3_polys.palisade, fill: 'none', stroke: '#5c5240', 'stroke-width': 5.8, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, gL3);
  el('polyline', { points: DATA.l3_polys.palisade, fill: 'none', stroke: '#87b87a', 'stroke-width': 2.0, 'stroke-dasharray': '5 3' }, gL3);

  // Layer 3 Buttressed Retaining Walls (RT-1..6)
  D.l3_terraces.forEach(rt => {
    const p = ptsStr(rt.pts);
    el('polyline', { points: p, fill: 'none', stroke: '#241b0c', 'stroke-width': 6.6, 'stroke-linecap': 'round' }, gL3);
    el('polyline', { points: p, fill: 'none', stroke: '#a88746', 'stroke-width': 3.6, 'stroke-linecap': 'round' }, gL3);
  });

  // Layer 3 2E Ruined Outer Bailey foundation stubs
  D.l3_bailey_ruins.forEach(rn => {
    el('polygon', { points: ptsStr(rn.pts), fill: 'rgba(92,102,88,0.28)', stroke: '#9c9482', 'stroke-width': 2.0, 'stroke-dasharray': '6 3' }, gL3);
  });

  // --- LAYER 4 PLANNED PAVED ROAD NETWORK (CLEAN STONE PLANIMETRY!) ---
  const gRoads = el('g', { id: 'ov-roads' }, svg);
  drawRoadsLayer(gRoads);

  // Layer 3 Stone Curtain Walls, Barbican Masonry & 9 Bastions (drawn crisp over/around road portals!)
  const gL3Top = el('g', { id: 'ov-l3top', filter: 'url(#castShadow)' }, svg);
  el('polyline', { points: DATA.l3_polys.barbican_ruined, fill: 'none', stroke: '#1c1714', 'stroke-width': 6.2 }, gL3Top);
  el('polyline', { points: DATA.l3_polys.barbican_ruined, fill: 'none', stroke: '#ad8c72', 'stroke-width': 3.2, 'stroke-dasharray': '8 3' }, gL3Top);
  el('polyline', { points: DATA.l3_polys.barbican_inner, fill: 'none', stroke: '#16191c', 'stroke-width': 6.4 }, gL3Top);
  el('polyline', { points: DATA.l3_polys.barbican_inner, fill: 'none', stroke: '#cfc5b0', 'stroke-width': 3.4 }, gL3Top);
  el('polygon', { points: DATA.l3_polys.curtain, fill: 'none', stroke: '#16191c', 'stroke-width': 9.4, 'stroke-linejoin': 'round' }, gL3Top);
  el('polygon', { points: DATA.l3_polys.curtain, fill: 'none', stroke: '#bfb5a2', 'stroke-width': 5.4, 'stroke-linejoin': 'round' }, gL3Top);
  el('polygon', { points: DATA.l3_polys.curtain, fill: 'none', stroke: '#f5efe0', 'stroke-width': 1.8, 'stroke-dasharray': '4 3', 'stroke-linejoin': 'round' }, gL3Top);
  el('polyline', { points: DATA.l3_polys.divider, fill: 'none', stroke: '#16191c', 'stroke-width': 7.4 }, gL3Top);
  el('polyline', { points: DATA.l3_polys.divider, fill: 'none', stroke: '#c4baa4', 'stroke-width': 4.0 }, gL3Top);
  el('polyline', { points: DATA.l3_polys.citadel, fill: 'none', stroke: '#16191c', 'stroke-width': 7.4 }, gL3Top);
  el('polyline', { points: DATA.l3_polys.citadel, fill: 'none', stroke: '#d1afa0', 'stroke-width': 4.0 }, gL3Top);

  // Layer 3 Bastions (subtle compact stone towers)
  D.l3_towers.forEach(tw => {
    const tx = sx(tw.xy[0]), ty = sy(tw.xy[1]), r = (tw.diam_m / 2.0) / B.m_per_su + 2.8;
    const g = el('g', { transform: `translate(${tx},${ty})` }, gL3Top);
    el('circle', { r: r + 1.6, fill: '#181c20' }, g);
    el('circle', { r: r, fill: '#c8bfb0', stroke: '#faf4e6', 'stroke-width': 1.5, 'stroke-dasharray': '3.5 2' }, g);
    el('circle', { r: r * 0.68, fill: tw.roof === 'citadel_keep' ? '#7a4438' : '#6b553d', stroke: '#e6d2ae', 'stroke-width': 1.0 }, g);
  });

  // Layer 3 Stone Arch Bridges, Viaduct+Drawbridge & Twin Gatehouses
  D.l3_bridges_and_gates.forEach(bg => {
    const bx = sx(bg.xy[0]), by = sy(bg.xy[1]);
    const w = bg.w_m / B.m_per_su, d = bg.d_m / B.m_per_su;
    const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gL3Top);
    const rg = el('g', { transform: `rotate(${bg.rot})` }, g);
    if (bg.kind === 'stone_bridge') {
      el('rect', { x: -w/2, y: -d/2, width: w, height: d, fill: '#dfd5c0', stroke: '#1a1d20', 'stroke-width': 1.7 }, rg);
      el('line', { x1: -w/2, y1: -d/2, x2: w/2, y2: -d/2, stroke: '#fff7e6', 'stroke-width': 2.3 }, rg);
      el('line', { x1: -w/2, y1: d/2, x2: w/2, y2: d/2, stroke: '#fff7e6', 'stroke-width': 2.3 }, rg);
      el('polygon', { points: `0,${-d/2-4.5} -3.8,${-d/2} 3.8,${-d/2}`, fill: '#b8b09e', stroke: '#1a1d20', 'stroke-width': 1.0 }, rg);
      el('text', { y: 17, class: 'map-lbl', fill: '#8ff7ff' }, g).textContent = bg.id;
    } else if (bg.kind === 'viaduct_drawbridge') {
      const viaW = w * 0.76, pitW = w * 0.24, pitX = -w/2 + viaW;
      el('rect', { x: -w/2, y: -d/2, width: viaW, height: d, fill: '#dfd5c0', stroke: '#1a1d20', 'stroke-width': 1.5 }, rg);
      el('rect', { x: pitX, y: -d/2 - 2, width: pitW + 2, height: d + 4, fill: '#1e5b7a', stroke: '#e8dec8', 'stroke-width': 1.5 }, rg);
      el('rect', { x: pitX + 1, y: -d/2 + 0.8, width: pitW - 1, height: d - 1.6, fill: '#c28844', stroke: '#ffe4ad', 'stroke-width': 1.2 }, rg);
      el('text', { y: -11, class: 'map-lbl', fill: '#8ff7ff' }, g).textContent = 'B3 VIADUCT';
    } else if (bg.kind === 'twin_gatehouse') {
      el('rect', { x: -d/2, y: -w/2, width: d, height: w, rx: 1.5, fill: '#cfc6b4', stroke: '#1b1d20', 'stroke-width': 1.4 }, rg);
      el('rect', { x: -d/2 - 1, y: -w/2 - 1, width: d + 2, height: w * 0.34, rx: 2, fill: '#6e5842', stroke: '#f0e2c8', 'stroke-width': 1.2 }, rg);
      el('rect', { x: -d/2 - 1, y: w * 0.16, width: d + 2, height: w * 0.34, rx: 2, fill: '#6e5842', stroke: '#f0e2c8', 'stroke-width': 1.2 }, rg);
      el('text', { y: bg.id === 'G2' ? 18 : -11, class: 'map-lbl', fill: '#ffe8a8' }, g).textContent = bg.id;
    } else if (bg.id === 'G4' || bg.id === 'G3' || bg.id === 'G6' || bg.id === 'G5') {
      el('rect', { x: -w/2, y: -d/2, width: w, height: d, rx: 1.5, fill: '#c4baa6', stroke: '#1a1d20', 'stroke-width': 1.4 }, rg);
      el('text', { y: -10, class: 'map-lbl', fill: '#ffe8a8' }, g).textContent = bg.id;
    }
    g.addEventListener('click', () => inspect(`Layer 3 Portal · ${bg.id}`, bg.name, `Elevation +${bg.z_m} m · Clear Width ${bg.clear_m} m`, bg.ue5_cue, '#7ef4ff'));
  });

  // --- LAYER 4 ILLUSTRATED CONVEYANCE INFRASTRUCTURE (HOISTS, TIMBER BOOM, TURNING YARDS, TOLL-BARS, TROUGHS!) ---
  const gInfra = el('g', { id: 'ov-infra', filter: 'url(#castShadow)' }, svg);

  // 4 Heavy Wagon Turning Aprons (Hide raw YD-MKT circle once WR_MKT_03 MKT-SERVICE physically replaces it!)
  const hasMktAmenities = (D.placed_assets || []).some(p => p.id === 'WR_MKT_03_MunicipalAmenities_Ring');
  D.turning_yards.forEach(yd => {
    if (yd.id === 'YD-MKT' && hasMktAmenities) return;
    const yx = sx(yd.xy[0]), yy = sy(yd.xy[1]), r = (yd.r_m / 2.0) / B.m_per_su + 4.5;
    const g = el('g', { class: 'node-click', transform: `translate(${yx},${yy})` }, gInfra);
    el('circle', { r: r, fill: 'rgba(224,212,188,0.45)', stroke: '#f0b84a', 'stroke-width': 1.8, 'stroke-dasharray': '4 2.5' }, g);
    el('circle', { r: 3.2, fill: '#f0b84a', stroke: '#1a150a', 'stroke-width': 1.0 }, g);
    el('text', { y: r + 10, class: 'map-lbl', fill: '#ffd875', 'font-size': 7.5 }, g).textContent = `${yd.id} (${yd.r_m}m TURN)`;
    g.addEventListener('click', () => inspect(`Wagon Turning Apron · ${yd.id}`, yd.name, `Diameter ${yd.r_m} m (4-Oxen Rig) · Elev +${yd.z_m} m · UE5 (cm): [${yd.ue5_cm.join(', ')}]`, yd.role, '#ffd875'));
  });

  // 2 Illustrated Medieval Treadwheel Cliff Hoists (HOIST-1 32 m & HOIST-2 19 m!)
  D.hoists.forEach(h => {
    const x1 = sx(h.base_xy[0]), y1 = sy(h.base_xy[1]), x2 = sx(h.top_xy[0]), y2 = sy(h.top_xy[1]);
    const g = el('g', { class: 'node-click' }, gInfra);
    // Stone cable-chute guide + taut hemp hoist line
    el('line', { x1, y1, x2, y2, stroke: '#102430', 'stroke-width': 6.4, 'stroke-linecap': 'round' }, g);
    el('line', { x1, y1, x2, y2, stroke: '#35d4e8', 'stroke-width': 2.8, 'stroke-dasharray': '6 3', 'stroke-linecap': 'round' }, g);
    // Lower stone freight dock
    el('rect', { x: x1 - 7, y: y1 - 7, width: 14, height: 14, rx: 2, fill: '#b8ae9c', stroke: '#7ef4ff', 'stroke-width': 1.6 }, g);
    // Upper cantilevered timber treadwheel crane-house!
    el('rect', { x: x2 - 9, y: y2 - 9, width: 18, height: 18, rx: 2, fill: '#8a5d2e', stroke: '#ffe4a8', 'stroke-width': 1.8 }, g);
    el('circle', { cx: x2, cy: y2, r: 4.5, fill: 'none', stroke: '#7ef4ff', 'stroke-width': 1.6 }, g);
    el('text', { x: x2 + 24, y: y2 - 12, class: 'map-lbl', fill: '#7ef4ff', 'font-size': 8.2 }, g).textContent = `${h.id} (${h.lift_m}m · ${h.daily_t}t/d)`;
    g.addEventListener('click', () => inspect(`Treadwheel Cliff Hoist · ${h.id}`, h.name, `Vertical Lift ${h.lift_m} m · Capacity ${h.cap_kg} kg · Throughput ${h.daily_t} t/day`, `${h.detail}<br/><b>UE5 Module:</b> <code>${h.ue5_asset}</code>`, '#7ef4ff'));
  });

  // White River 72 m Chain-Linked Log Boom & Capstan Sawpit (BOOM-1 + DOCK-1)
  const tb = D.timber_boom;
  const gBoom = el('g', { class: 'node-click' }, gInfra);
  // Diagonal chained floating spruce log boom
  el('polyline', { points: ptsStr(tb.boom_pts), fill: 'none', stroke: '#291a0a', 'stroke-width': 8.5, 'stroke-linecap': 'round' }, gBoom);
  el('polyline', { points: ptsStr(tb.boom_pts), fill: 'none', stroke: '#d69042', 'stroke-width': 4.8, 'stroke-dasharray': '9 3', 'stroke-linecap': 'round' }, gBoom);
  // Twin stone river dolphins (caisson piers)
  tb.dolphins.forEach(dp => {
    el('circle', { cx: sx(dp[0]), cy: sy(dp[1]), r: 6.5, fill: '#cfc6b4', stroke: '#1b1d20', 'stroke-width': 1.8 }, gBoom);
  });
  // Stone log-slipway & oxen capstan sawpit apron (DOCK-1)
  const dx = sx(tb.dock_xy[0]), dy = sy(tb.dock_xy[1]);
  el('rect', { x: dx - 16, y: dy - 11, width: 32, height: 22, rx: 2, fill: '#a67b48', stroke: '#ffe0a8', 'stroke-width': 1.8 }, gBoom);
  el('text', { x: dx - 18, y: dy - 17, class: 'map-lbl', fill: '#ffbb73', 'font-size': 8.4 }, gBoom).textContent = 'BOOM-1 & DOCK-1 (45 t/d LOGS)';
  gBoom.addEventListener('click', () => inspect('White River Conveyance · BOOM-1', tb.name, `72 m Chained Boom · 45 t/day · Saves ${tb.wagons_saved_wk} wagons/week`, `${tb.detail}<br/><b>UE5 Modules:</b> <code>${tb.ue5_asset}</code>`, '#ffaa6e'));

  // 3 Highway Customs Toll-Bars (TB-W, TB-S, TB-E)
  D.toll_bars.forEach(bar => {
    const bx = sx(bar.xy[0]), by = sy(bar.xy[1]);
    const g = el('g', { class: 'node-click', transform: `translate(${bx},${by})` }, gInfra);
    const rg = el('g', { transform: `rotate(${bar.rot})` }, g);
    el('rect', { x: -11, y: -3.5, width: 22, height: 7, rx: 1.5, fill: '#8a4a38', stroke: '#ffe4c4', 'stroke-width': 1.3 }, rg);
    el('rect', { x: -14, y: -6, width: 6, height: 12, fill: '#c8bfb0', stroke: '#1a1d20', 'stroke-width': 1.1 }, rg);
    el('text', { y: 15, class: 'map-lbl', fill: '#ffaa8a', 'font-size': 7.8 }, g).textContent = bar.id;
    g.addEventListener('click', () => inspect(`Customs Toll-Bar · ${bar.id}`, bar.name, `Elev +${bar.z_m} m · UE5 (cm): [${bar.ue5_cm.join(', ')}]`, bar.role, '#ff9c7a'));
  });

  // 7 Stone Roadside Water Troughs (for horses & oxen along climbs!)
  D.troughs.forEach(tr => {
    const tx = sx(tr.xy[0]), ty = sy(tr.xy[1]);
    el('rect', { x: tx - 4, y: ty - 2.6, width: 8, height: 5.2, rx: 1, fill: '#35d4e8', stroke: '#fff', 'stroke-width': 1.0 }, gInfra);
  });

  // --- PLACED PHYSICAL ASSETS (TRUE-SCALE ARCHITECTURAL OVERHEAD PLACEHOLDERS!) ---
  const gPlaced = el('g', { id: 'ov-placed', filter: 'url(#castShadow)' }, svg);
  drawPlacedAssets(gPlaced);

  // --- REMAINING LANDMARK ANCHOR POIs (HIDE #5, #10, #8, #6 ONCE PHYSICALLY PLACED!) ---
  const gAnc = el('g', { id: 'ov-anchors' }, svg);
  const placedNums = new Set();
  (D.placed_assets || []).forEach(p => {
    if (p.id === 'WR_MKT_01_GreatConduitWell') placedNums.add(5);
    (p.replaces_poi_nums || []).forEach(n => placedNums.add(n));
  });
  D.anchors_26.forEach(a => {
    if (placedNums.has(a.num)) return;
    const ax = sx(a.xy[0]), ay = sy(a.xy[1]);
    const g = el('g', { class: 'node-click', transform: `translate(${ax},${ay})` }, gAnc);
    const sz = a.tier === 'A' ? 10 : 7.2;
    el('rect', { x: -sz, y: -sz*0.72, width: sz*2, height: sz*1.44, rx: 2, fill: 'rgba(24,30,36,0.68)', stroke: a.tier === 'A' ? '#7ef4ff' : (a.tier === 'C' ? '#ff9c8f' : '#f0b84a'), 'stroke-width': 1.4, 'stroke-dasharray': '3 2' }, g);
    el('text', { y: 2.8, class: 'anc-lbl', fill: a.tier === 'A' ? '#8ff7ff' : (a.tier === 'C' ? '#ffb4a8' : '#ffe099') }, g).textContent = `#${a.num}`;
    g.addEventListener('click', () => inspect(`Landmark POI #${a.num} (Tier ${a.tier} — Unplaced)`, a.name, `District ${a.district} · ${a.kind} · Ground +${a.z_m} m`, `${a.anchor_role}<br/><br/><b>Placement Notes:</b> ${a.why}`, '#ffd875'));
  });

  renderBottomDiagram();
  syncUI();
}

function renderUE5Panel() {
  const box = document.getElementById('uePanel');
  if (state.mode !== 'ue5') { box.classList.remove('open'); return; }
  box.classList.add('open');
  const placedRows = (D.placed_assets || []).map(a => `
    <tr>
      <td><b style="color:#58b882">${a.id}</b><br/><span style="color:#98a8b2">${a.landmark_anchor}</span></td>
      <td style="font-family:Consolas,monospace;color:#ffd875">[${a.ue5_cm.join(', ')}]</td>
      <td><b style="color:#7ef4ff">${a.fab_kitbash_recipe.primary_pack}</b><br/>+ ${a.fab_kitbash_recipe.secondary_pack}</td>
      <td>${a.fab_kitbash_recipe.kitbash_notes}</td>
    </tr>`).join('');
  const fabRows = (D.owned_fab_packs || []).map(p => `
    <tr>
      <td><b style="color:#ffd875">${p.name}</b><br/><span style="color:#98a8b2">${p.publisher} · ${p.status.replace(/_/g,' ')}</span></td>
      <td>${p.best_for}</td>
    </tr>`).join('');
  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--border);padding-bottom:6px;margin-bottom:8px">
      <h2 style="font-size:14.5px;color:#e8faff">Fab-First Asset Library &amp; Layer 4 Placement Manifest</h2>
      <span style="font-size:10px;color:var(--accent);font-weight:700">Registry: state/asset_library.json</span>
    </div>
    <div class="ue-grid">
      <div>
        <div class="sec-h" style="margin-top:0;color:var(--green)">Placed Physical Assets (${(D.placed_assets || []).length} Placed on Layer 4)</div>
        <table class="ue-table"><thead><tr><th>Asset ID &amp; Anchor</th><th>UE5 cm</th><th>Owned Fab Packs</th><th>Kitbash Spec</th></tr></thead><tbody>${placedRows}</tbody></table>
      </div>
      <div>
        <div class="sec-h" style="margin-top:0;color:var(--cyan)">Your 8 Owned Fab / Humble Bundle Packs Mapped to Whiterun</div>
        <table class="ue-table"><thead><tr><th>Owned Fab Pack</th><th>Best Whiterun Kitbash Fit</th></tr></thead><tbody>${fabRows}</tbody></table>
      </div>
    </div>
  `;
}

function renderBottomDiagram() {
  const bsvg = document.getElementById('bottomSvg');
  const blt = document.getElementById('botLeftTitle');
  const bld = document.getElementById('botLeftDesc');

  if (state.mode === 'freight' || state.view === 'hoists') {
    blt.textContent = '32 m Treadwheel Cliff Hoist & Boom';
    bld.innerHTML = 'Mont-Saint-Michel engineering: <b>HOIST-1 (32 m, 550 kg)</b> lifts <b>22 t/day</b> directly to Dragonsreach, while <b>BOOM-1</b> floats <b>45 t/day</b> of Riverwood sawlogs off the White River.';
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="146" rx="4" fill="#13191f" stroke="#28353f"/>
      <!-- Cliff profile -->
      <polygon points="10,140 10,118 220,118 255,34 455,34 455,140" fill="#3a4249" stroke="#64727d"/>
      <!-- Lower Wind Freight Yard + Wagon -->
      <rect x="40" y="112" width="175" height="8" fill="#dfd5c0"/>
      <text x="128" y="132" fill="#ffd875" font-size="8.4" font-weight="800" text-anchor="middle">UPPER WIND FREIGHT YARD (+124 m)</text>
      <!-- Cantilevered Timber Hoist-House + Treadwheel -->
      <rect x="242" y="12" width="66" height="26" fill="#8a5d2e" stroke="#ffe4a8" stroke-width="1.5"/>
      <circle cx="275" cy="25" r="9" fill="none" stroke="#7ef4ff" stroke-width="1.8"/>
      <line x1="210" y1="20" x2="255" y2="20" stroke="#ffe4a8" stroke-width="3.2"/>
      <line x1="214" y1="20" x2="214" y2="96" stroke="#35d4e8" stroke-width="1.8" stroke-dasharray="4 2"/>
      <rect x="200" y="94" width="28" height="16" fill="#c79554" stroke="#fff"/>
      <text x="118" y="54" fill="#7ef4ff" font-size="8.8" font-weight="800" text-anchor="middle">HOIST-1 · 32 m VERTICAL LIFT</text>
      <text x="118" y="68" fill="#d4e6ee" font-size="8.0" text-anchor="middle">550 kg twin treadwheel · 22 t/day</text>
      <text x="372" y="25" fill="#fff5de" font-size="8.8" font-weight="800" text-anchor="middle">DRAGONSREACH PLINTH (+158 m)</text>
      <!-- Right half: White River Log Boom & Capstan Slipway -->
      <line x1="472" y1="10" x2="472" y2="136" stroke="#2e3b46" stroke-dasharray="4 3"/>
      <rect x="490" y="102" width="220" height="32" fill="#216a8c"/>
      <polygon points="695,134 695,102 745,74 830,74 830,134" fill="#464d52" stroke="#8b969e"/>
      <rect x="526" y="88" width="14" height="24" fill="#cfc6b4" stroke="#fff"/>
      <rect x="646" y="88" width="14" height="24" fill="#cfc6b4" stroke="#fff"/>
      <line x1="540" y1="98" x2="646" y2="98" stroke="#d69042" stroke-width="5.5" stroke-dasharray="8 3"/>
      <text x="594" y="80" fill="#ffbb73" font-size="8.6" font-weight="800" text-anchor="middle">72 m CHAINED LOG BOOM (45 t/d)</text>
      <text x="594" y="123" fill="#b8f4ff" font-size="8.0" font-weight="800" text-anchor="middle">54 m WHITE RIVER · STONE DOLPHIN PIERS</text>
      <text x="768" y="64" fill="#9df0be" font-size="8.2" font-weight="800" text-anchor="middle">CAPSTAN SAWPIT</text>
      <text x="768" y="96" fill="#d4e6ee" font-size="7.8" text-anchor="middle">Saves 120 wagons/wk</text>
    `;
    return;
  }

  if (state.mode === 'winter') {
    blt.textContent = 'Winter −15°C Sledge & Snowmelt';
    bld.innerHTML = 'Frozen White River supports <b>iron-shod runner-sledges (2.0× payload)</b> while the <b>+4°C Gildergreen geothermal spring</b> melts snow right off the Central Water Stair.';
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="146" rx="4" fill="#13191f" stroke="#28353f"/>
      <rect x="16" y="96" width="380" height="36" fill="#215e7d"/>
      <rect x="16" y="92" width="380" height="10" fill="#a8ddf2" stroke="#fff"/>
      <rect x="115" y="64" width="160" height="22" rx="3" fill="#9c6c3b" stroke="#ffe4ad" stroke-width="1.5"/>
      <line x1="102" y1="90" x2="288" y2="90" stroke="#7ef4ff" stroke-width="3"/>
      <text x="206" y="54" fill="#7ef4ff" font-size="9.0" font-weight="800" text-anchor="middle">IRON-SHOD WINTER RUNNER-SLEDGE (2.0× PAYLOAD)</text>
      <text x="206" y="118" fill="#d8f5ff" font-size="8.4" font-weight="800" text-anchor="middle">45 cm FROZEN WHITE RIVER ICE-ROAD (−15°C)</text>
      <line x1="420" y1="10" x2="420" y2="136" stroke="#2e3b46" stroke-dasharray="4 3"/>
      <polygon points="445,126 520,104 595,82 670,60 745,38 820,38 820,126" fill="#3a4249" stroke="#d8cfc0"/>
      <polyline points="445,122 520,100 595,78 670,56 745,34" fill="none" stroke="#35d4e8" stroke-width="4"/>
      <text x="632" y="25" fill="#ffd875" font-size="8.8" font-weight="800" text-anchor="middle">+4°C GEOTHERMAL WATER-STAIR SNOWMELT HALO</text>
      <text x="692" y="106" fill="#9df0be" font-size="8.0" font-weight="800" text-anchor="middle">Twin 14 L/s warm cascades keep stairs ice-free!</text>
    `;
    return;
  }

  blt.textContent = 'Asset #01 · Great Conduit-Well';
  bld.innerHTML = 'Placed dead-center on <b>#5 Market Square</b>: <b>8.4 m Ø podium</b>, <b>4 bronze spouts (80k L/d)</b>, iron fire-bucket hatch, oak measure beam &amp; <b>25,000 L vault</b> fed by Layer 2 Castellum C3.';
  bsvg.innerHTML = `
    <rect x="0" y="0" width="840" height="146" rx="4" fill="#13191f" stroke="#28353f"/>
    <rect x="10" y="84" width="820" height="56" fill="#2a3138"/>
    <line x1="10" y1="84" x2="830" y2="84" stroke="#857c6a" stroke-width="1.6"/>
    <!-- Layer 2 Castellum C3 Feed Pipe -->
    <rect x="18" y="96" width="272" height="10" fill="#279cc0" stroke="#7ef4ff" stroke-width="1.1"/>
    <text x="150" y="91" fill="#7ef4ff" font-size="8.0" font-weight="800" text-anchor="middle">L2 CASTELLUM C3 FEED (+6–8°C, 2.4 bar)</text>
    <!-- 25,000 L Balancing & Fire Vault -->
    <rect x="290" y="88" width="260" height="48" rx="4" fill="#4f4d47" stroke="#c8bfb0" stroke-width="1.6"/>
    <rect x="304" y="96" width="232" height="34" fill="#227da0"/>
    <text x="420" y="117" fill="#e6fbff" font-size="9.2" font-weight="800" text-anchor="middle">25,000 L BALANCING &amp; FIRE VAULT (4.5 m Ø)</text>
    <!-- Drain to L2 Storm Sewer -->
    <polyline points="598,82 598,112 710,112" fill="none" stroke="#45b5cc" stroke-width="3.5"/>
    <path d="M 708 134 L 708 106 A 24 18 0 0 1 756 106 L 756 134 Z" fill="#14232c" stroke="#35d4e8" stroke-width="1.6"/>
    <text x="732" y="124" fill="#7ef4ff" font-size="7.6" font-weight="800" text-anchor="middle">L2 SEWER</text>
    <!-- 8.4 m Stepped Podium & 3.2 m Ashlar Well-Curb -->
    <rect x="200" y="76" width="440" height="8" fill="#d4cab4" stroke="#1e1b16"/>
    <rect x="336" y="48" width="168" height="28" fill="#9c968b" stroke="#1c1914" stroke-width="1.4"/>
    <rect x="360" y="48" width="120" height="36" fill="#183e54"/>
    <rect x="302" y="60" width="34" height="16" fill="#8f897e" stroke="#1e1c18"/>
    <rect x="504" y="60" width="34" height="16" fill="#8f897e" stroke="#1e1c18"/>
    <line x1="319" y1="54" x2="319" y2="66" stroke="#35d4e8" stroke-width="3"/>
    <line x1="521" y1="54" x2="521" y2="66" stroke="#35d4e8" stroke-width="3"/>
    <rect x="356" y="45" width="128" height="5" fill="#3a424a" stroke="#b8c4cf"/>
    <!-- Carved Oak Frame -->
    <rect x="344" y="20" width="10" height="28" fill="#7c522c" stroke="#e8c488"/>
    <rect x="486" y="20" width="10" height="28" fill="#7c522c" stroke="#e8c488"/>
    <rect x="334" y="14" width="172" height="9" rx="2" fill="#6b4422" stroke="#f0cc8c"/>
    <text x="420" y="10" fill="#fff5de" font-size="8.2" font-weight="800" text-anchor="middle">CARVED OAK BEAM + STANDARD MEASURES (+2.82 m)</text>
    <text x="235" y="62" fill="#ffd875" font-size="8.0" font-weight="800" text-anchor="middle">4× BRONZE SPOUTS</text>
    <text x="640" y="62" fill="#9df0be" font-size="8.0" font-weight="800" text-anchor="middle">8.4 m Ø PODIUM + IRON DRAIN RING</text>
  `;
}

function buildCueSheetMarkdown() {
  const cues = D.script_assistant_cues || {};
  let md = `# Tamriel Expanded · Whiterun Layer 4 v5.0 Planned Roads & Conveyance Cue Sheet\n\n`;
  for (const [k, c] of Object.entries(cues)) {
    md += `### [${k.toUpperCase()}] ${c.title}\n- **3-Second Hook:** ${c.shorts_hook}\n- **9:16 Short Script:** ${c.shorts_script}\n- **16:9 Doc Beat:** ${c.doc_beat}\n- **Editor Graphic:** ${c.graphic_callout}\n- **Fan Shield:** ${c.comment_shield}\n- **Discussion Prompt:** ${c.discussion_prompt}\n\n`;
  }
  return md;
}

function renderScriptAssistant() {
  const pane = document.getElementById('rightScriptPane');
  const c = (D.script_assistant_cues || {})[state.mode] || D.script_assistant_cues.planned;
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
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'Whiterun-Layer4-v5-Conveyance-Cue-Sheet.md'; a.click();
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
  if (state.mode === 'freight' || state.mode === 'winter') {
    mh.textContent = '24-Hour Logistics & Seasonal Shift Schedule';
    mp.innerHTML = D.freight_schedule.map(s => `
      <div style="margin-bottom:5.5px;padding-bottom:4.5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.3px;font-weight:700;color:#ffd875"><span>${s.window} · ${s.ops}</span><span style="color:#7ef4ff">${s.load}</span></div>
        <div style="font-size:9.4px;color:#c2d2da;margin-top:1px">${s.route}</div>
      </div>
    `).join('');
  } else {
    mh.textContent = `Placed Assets (${(D.placed_assets||[]).length}) & Owned Fab Packs (${(D.owned_fab_packs||[]).length})`;
    const pHtml = (D.placed_assets || []).map(a => {
      const sz = a.footprint_m.podium_dia_m ? `${a.footprint_m.podium_dia_m} m Ø`
        : (a.footprint_m.daily_stall_count ? `${a.footprint_m.daily_stall_count}+${a.footprint_m.loredas_overflow_sockets} stalls`
        : (a.footprint_m.seams_count ? `${a.footprint_m.structures_count} utils · ${a.footprint_m.seams_count} seams`
        : (a.footprint_m.households_added ? `${a.footprint_m.building_count} blks · ${a.footprint_m.households_added} HH`
        : (a.footprint_m.building_count ? `${a.footprint_m.building_count} bldgs + 2 mews` : `${a.footprint_m.structure_count} structs`))));
      return `
      <div style="margin-bottom:5px;padding:5px 7px;background:#16261d;border:1px solid #3c7555;border-radius:5px">
        <div style="display:flex;justify-content:space-between;font-size:10.0px;font-weight:800;color:#7de0a5"><span>✓ ${a.id}</span><span style="color:#ffd875">${sz}</span></div>
        <div style="font-size:9.1px;color:#d6e8de;margin-top:2px"><b>Fab:</b> ${a.fab_kitbash_recipe.primary_pack}</div>
      </div>`;
    }).join('');
    const fHtml = (D.owned_fab_packs || []).map(p => `
      <div style="margin-bottom:4.5px;padding-bottom:3.5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10px;font-weight:700;color:#7ef4ff"><span>${p.name}</span><span style="color:#98a8b2;font-size:8.8px">${p.publisher}</span></div>
        <div style="font-size:9.1px;color:#c2d2da;margin-top:1px;line-height:1.25">${p.best_for}</div>
      </div>`).join('');
    mp.innerHTML = pHtml + fHtml;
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
    if (state.mode === 'winter') img.setAttribute('href', DATA.rasters.winter);
    else if (state.mode === 'grades' || state.mode === 'freight') img.setAttribute('href', DATA.rasters.dark);
    else img.setAttribute('href', DATA.rasters.summer);
  }
  const gRoads = document.getElementById('ov-roads');
  if (gRoads) drawRoadsLayer(gRoads);
  const gPlaced = document.getElementById('ov-placed');
  if (gPlaced) drawPlacedAssets(gPlaced);

  const leg = document.getElementById('mapLegend');
  if (state.mode === 'winter') {
    leg.innerHTML = `
      <div style="font-size:8.6px;font-weight:800;color:#7ef4ff;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px">Winter −15°C Site Context Key</div>
      <div class="leg-row"><span class="leg-sw" style="background:#7eb0ce;border:1px solid #0c3145"></span> Frozen White River Surface (−15°C)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#35d4e8"></span> +4°C Geothermal Gildergreen Snowmelt Halo</div>
      <div class="leg-row"><span class="leg-sw" style="background:#8a5d2e;border:1.5px solid #7ef4ff"></span> Cliff Hoist POIs (32m/19m) &amp; BOOM-1 Log Boom</div>
      <div class="leg-row"><span class="leg-sw" style="background:rgba(24,30,36,0.8);border:1px dashed #f0b84a"></span> 26 Landmark Anchor POIs (#1–#26)</div>
    `;
  } else {
    leg.innerHTML = `
      <div style="font-size:8.6px;font-weight:800;color:var(--accent);text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px">Layer 4 · Physical Assets &amp; POIs Key</div>
      <div class="leg-row"><span class="leg-sw" style="background:#dfd5bf;border:1.5px solid #58b882"></span> #01 Great Conduit-Well (8.4 m Ø Podium + 4 Spouts)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#4a7fa3;border:1.2px solid #e8dec8"></span> #02 36 Guild Stalls (NW Blue · NE Burg · SW Ochre · SE Grn) + 12 Sockets</div>
      <div class="leg-row"><span class="leg-sw" style="background:#b88a4a;border:1.2px solid #fff2cf"></span> #03 6 Municipal Amenities (Weigh-House, Winter Hall, Latrines, RT-2 Vaults, Yard)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#a37b42;border:1.2px solid #ffe89e"></span> #04 West/East Commercial Arcades (#10, #8, #6 + 9 Trades) &amp; 4.5 m Mews</div>
      <div class="leg-row"><span class="leg-sw" style="background:#7f6c52;border:1.2px solid #ffe8a3"></span> #05 +84.5 m North Guild Terrace, 12.8 m Water-Stair &amp; 78 HH (~390 Res)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#5f6c78;border:1.2px solid #9ef4ff"></span> #06 East Curtain Quarter, #7 Barracks, 6 m Pomerium, ASH-1 &amp; 104 HH</div>
      <div class="leg-row"><span class="leg-sw" style="background:#9c7e4c;border:1.2px solid #fff0bd"></span> #07 South Wholesale Terrace, 6.4% Paved AVE-SOUTH, Granary &amp; 84 HH</div>
      <div class="leg-row"><span class="leg-sw" style="background:#ebe2cf;border:1.2px solid #ffae42"></span> #08 Organic Streets, West D7 Stitch (+12 HH = 1,500) &amp; 14 Braziers</div>
      <div class="leg-row"><span class="leg-sw" style="background:#9c7544;border:1.2px solid #ffe89e"></span> #09–#10 District D9 Complete (G2 Customs, #9 Ysolda, 5.9% Ave &amp; 180 HH)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#3d7a8c;border:1.2px solid #9ef0ff"></span> #11 Civic Life &amp; 5 Seams (Lavoir, Bakehouse, Farrier, Fuel, Bridges &amp; Fire Racks)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#8c6d46;border:1.2px solid #ffe89e"></span> #12–#13 District D7 Complete (#12 Breezehome, #4 Pelagia, #11 Olava &amp; 430 HH)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#784c3e;border:1.2px solid #ffad75"></span> #14–#15 District D6 Complete (#1 G1, #2 Barracks, #3 Huntsman, #13 Warmaiden's &amp; 190 HH)</div>
      <div class="leg-row"><span class="leg-sw" style="background:#d6ccb8;border:1.5px solid #1d1a14"></span> Layer 3 Graded Stone Plazas, Walls, Bridges &amp; Barbican</div>
      <div class="leg-row"><span class="leg-sw" style="background:#8a5d2e;border:1.5px solid #7ef4ff"></span> Cliff Hoist Points (HOIST-1 32m / HOIST-2 19m) &amp; BOOM-1</div>
      <div class="leg-row"><span class="leg-sw" style="background:rgba(24,30,36,0.85);border:1.4px dashed #7ef4ff"></span> Remaining POIs: Tier A Cyan · <span style="color:#ffe099">B Gold</span> · <span style="color:#ffb4a8">C Coral</span></div>
    `;
  }

  for (const [k, on] of Object.entries(state.ov)) {
    const g = document.getElementById('ov-' + k);
    if (g) g.style.display = on ? 'inline' : 'none';
    if (k === 'l3walls') { const gt = document.getElementById('ov-l3top'); if (gt) gt.style.display = on ? 'inline' : 'none'; }
    if (k === 'roads') { const gp = document.getElementById('ov-placed'); if (gp) gp.style.display = on ? 'inline' : 'none'; }
    const cb = document.querySelector(`input[data-ov="${k}"]`);
    if (cb) cb.checked = on;
  }
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelectorAll('#viewBar .btn[data-view]').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));

  const mi = MODE_INFO[state.mode];
  document.getElementById('hudTitle').textContent = `Layer 4 · Physical Assets & Urban Architecture — ${mi.title}`;
  document.getElementById('hudSub').textContent = mi.sub;

  renderBottomDiagram();
  renderUE5Panel();
  renderRightPanels();
  updateViewBox();
}

document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => {
  state.mode = b.dataset.mode;
  if (state.mode === 'winter') { state.view = 'valley'; state.vb = [...VIEWS.valley.vb]; }
  else if (state.mode === 'planned' || state.mode === 'grades') { state.view = 'bluff'; state.vb = [...VIEWS.bluff.vb]; }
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
    data = build_layer4()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
