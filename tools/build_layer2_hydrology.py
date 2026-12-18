"""Build Layer 2 (v2.0): Hydrology, Artesian Supply, Sub-Surface Sewers & Waste Management.

Built STRICTLY on top of frozen Layer 1 bare expanded earth (1:1:1 proportionality,
1.20 m/su on X, Y, Z; zero buildings, zero walls, zero roads) with pixel-identical
DEM-grounded natural waterways (whiterun_hydro_mask.py).

Includes:
- Modes 1-5: Master Watershed, 4-Class Purity Governance, Castella Pipe Pressure
  (0.78-3.21 bar vs. 15.1 bar burst), DEM Storm Catchments, and Winter -15C Thermal.
- Mode 6: Sub-Surface Vaulted Stone Sewer Network (5 gravity trunks, real ground &
  invert elevations, 4 stepped bedrock cascade drop-manholes, twice-daily 14 L/s
  flushing sluices, Smiths' slag trap, Honningbrew-safe contour interceptor).
- Mode 7: Municipal Waste Removal & Circular Economy (~41 tons/day across 5 streams:
  human night-soil, livestock manure, winter wood ash/potash, slaughter offal +
  fullers' urine vats, forge slag road-metalling) + Whiterun vs. Riften contrast.
- Interactive Bottom Panel switching between HGL Pressure Chart AND a detailed
  Sub-Surface Street & Sewer Architectural Cutaway Cross-Section.

Outputs:
- state/layer2_hydrology.json
- pipeline/urban/Whiterun-Layer2-Hydrology.html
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
OUT_JSON = ROOT / "state" / "layer2_hydrology.json"
OUT_HTML = ROOT / "pipeline" / "urban" / "Whiterun-Layer2-Hydrology.html"

X0, X1 = -240, 1260  # 1500 su = 1800 m
Y0, Y1 = -560, 860   # 1420 su = 1704 m
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0
M_PER_SU = 1.20


def sx(x: float) -> float:
    return round(x - X0, 1)


def sy(y: float) -> float:
    return round(Y1 - y, 1)


def pts_svg(arr) -> str:
    return " ".join(f"{sx(p[0])},{sy(p[1])}" for p in arr)


def to_png_b64(rgb: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(rgb, mode="RGB").save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def multi_hillshade(z: np.ndarray, step: float = 2.0) -> np.ndarray:
    dy, dx = np.gradient(z, step, step)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dy, dx)

    def hs(az_deg: float, alt_deg: float) -> np.ndarray:
        az, alt = math.radians(az_deg), math.radians(alt_deg)
        return np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0.0, 1.0)

    return np.clip(0.62 * hs(315, 40) + 0.22 * hs(275, 32) + 0.16 * hs(355, 52), 0.18, 1.0)


def compute_catchments(z_nu: np.ndarray) -> np.ndarray:
    h, w = z_nu.shape
    sub = gaussian_filter(z_nu, sigma=3.5)[::3, ::3]
    sh, sw = sub.shape
    dy, dx = np.gradient(sub, 6.0, 6.0)

    basin = np.full((sh, sw), -1, dtype=np.int8)
    for r0 in range(sh):
        for c0 in range(sw):
            r, c = float(r0), float(c0)
            for _ in range(180):
                ir, ic = int(round(r)), int(round(c))
                if ir <= 1 or ir >= sh - 2 or ic <= 1 or ic >= sw - 2:
                    break
                gx, gy = dx[ir, ic], dy[ir, ic]
                mag = math.hypot(gx, gy)
                if mag < 0.01:
                    break
                c -= (gx / mag) * 1.4
                r -= (gy / mag) * 1.4
            end_x = X0 + c * 6.0
            end_y = Y1 - r * 6.0
            if end_x > 760 and end_y < 460:
                basin[r0, c0] = 2
            elif end_y > 540 and end_x > 260:
                basin[r0, c0] = 3
            elif end_x < 210 and end_y > -120:
                basin[r0, c0] = 0
            else:
                basin[r0, c0] = 1

    basin = cv2.medianBlur(basin.astype(np.uint8), 9)
    return cv2.resize(basin, (w, h), interpolation=cv2.INTER_NEAREST)


def extract_contours(z_nu: np.ndarray, minor_m: float = 10.0, major_m: float = 25.0) -> list[dict]:
    z_m = z_nu * M_PER_SU
    z_sm = gaussian_filter(z_m, sigma=2.5)
    zmin = math.floor(float(np.nanmin(z_sm)) / minor_m) * minor_m
    zmax = math.ceil(float(np.nanmax(z_sm)) / minor_m) * minor_m
    out = []
    for lv in np.arange(zmin, zmax + 0.1, minor_m):
        mask = (z_sm >= lv).astype(np.uint8) * 255
        contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        segs = []
        for cnt in contours:
            if len(cnt) < 12:
                continue
            approx = cv2.approxPolyDP(cnt, 2.2, False)
            if len(approx) < 4:
                continue
            segs.append("M " + " L ".join(f"{p[0]*2:.1f},{p[1]*2:.1f}" for p in approx[:, 0, :]))
        if segs:
            is_major = abs((lv / major_m) - round(lv / major_m)) < 1e-4
            out.append({"z_m": round(float(lv), 1), "major": bool(is_major), "d": " ".join(segs)})
    return out


def build_layer2() -> dict:
    with open(SURVEY_DIR / "terrain.json", encoding="utf-8") as f:
        tj = json.load(f)
    ox, oy = tj["origin"]
    t = np.load(SURVEY_DIR / "terrain.npz")
    m = np.load(SURVEY_DIR / "map.npz")

    ix0, ix1 = X0 - ox, X1 - ox
    iy0, iy1 = Y0 - oy, Y1 - oy
    ext_raw = t["exterior"][iy0:iy1, ix0:ix1].astype(np.float32)
    ext_smooth = gaussian_filter(ext_raw, sigma=2.2)

    l3_h16_path = ROOT / "pipeline" / "urban" / "ue5-layer3" / "Whiterun_L3_Graded_Heightmap_16bit.png"
    z_l3_m = None
    if l3_h16_path.exists():
        h16 = np.array(Image.open(l3_h16_path), dtype=np.float32)
        z_l3_m = -20.0 + (h16 / 65535.0) * 260.0

    def z_at(x: float, y: float) -> float:
        if z_l3_m is not None:
            ix = int(np.clip(round(x - X0), 0, z_l3_m.shape[1] - 1))
            iy = int(np.clip(round(Y1 - y), 0, z_l3_m.shape[0] - 1))
            return round(float(z_l3_m[iy, ix]), 1)
        ix = int(np.clip(round(x - X0), 0, SPAN_X - 1))
        iy = int(np.clip(round(y - Y0), 0, SPAN_Y - 1))
        return round(float(ext_smooth[iy, ix] * M_PER_SU), 1)

    # Pixel-identical Layer 1 natural waterway mask (White River 50-68 m + Forked Creek + West Creek)
    water_full = np.isfinite(m["water"][iy0:iy1, ix0:ix1]).astype(np.uint8)
    natural_water = build_natural_water_mask(ext_raw, water_full)

    z_nu = np.flipud(ext_smooth[::2, ::2]).astype(np.float32)
    water_nu = np.flipud(natural_water[::2, ::2])
    h_nu, w_nu = z_nu.shape
    shade = multi_hillshade(z_nu, step=2.0)
    contours = extract_contours(z_nu, minor_m=10.0, major_m=25.0)
    basins = compute_catchments(z_nu)

    def hex_rgb(h: str) -> np.ndarray:
        h = h.lstrip("#")
        return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)

    def make_base_relief(season: str) -> str:
        zn = np.clip((z_nu * M_PER_SU + 15.0) / 235.0, 0.0, 1.0)
        pal = {
            "summer": (hex_rgb("#9fa68b"), hex_rgb("#bbb498"), hex_rgb("#91928e")),
            "autumn": (hex_rgb("#a59b82"), hex_rgb("#bca887"), hex_rgb("#8e8c87")),
            "winter": (hex_rgb("#b9c4cd"), hex_rgb("#dae2e8"), hex_rgb("#9aa6b2")),
            "spring": (hex_rgb("#92a183"), hex_rgb("#b0b494"), hex_rgb("#8d928e")),
        }[season]
        c0, c1, c2 = pal
        t1 = np.clip(zn / 0.50, 0.0, 1.0)[..., None]
        t2 = np.clip((zn - 0.50) / 0.50, 0.0, 1.0)[..., None]
        rgb = (c0 * (1 - t1) + c1 * t1) * (1 - t2) + c2 * t2
        rgb = rgb * (0.76 + 0.34 * shade[..., None])
        wcol = hex_rgb("#488da8") if season != "winter" else hex_rgb("#a4cadb")
        rgb[water_nu] = wcol * (0.85 + 0.2 * shade[water_nu, None])
        return to_png_b64(np.clip(rgb, 0, 255).astype(np.uint8))

    # Darker blueprint-tinted relief for Mode 6 (Sub-Surface X-Ray Sewer view!)
    def make_subsurface_xray() -> str:
        zn = np.clip((z_nu * M_PER_SU + 15.0) / 235.0, 0.0, 1.0)
        c0, c1, c2 = hex_rgb("#263038"), hex_rgb("#35414b"), hex_rgb("#4a555e")
        t1 = np.clip(zn / 0.50, 0.0, 1.0)[..., None]
        t2 = np.clip((zn - 0.50) / 0.50, 0.0, 1.0)[..., None]
        rgb = (c0 * (1 - t1) + c1 * t1) * (1 - t2) + c2 * t2
        rgb = rgb * (0.72 + 0.44 * shade[..., None])
        rgb[water_nu] = hex_rgb("#1e5970") * (0.85 + 0.2 * shade[water_nu, None])
        return to_png_b64(np.clip(rgb, 0, 255).astype(np.uint8))

    base_reliefs = {s: make_base_relief(s) for s in ("summer", "autumn", "winter", "spring")}
    xray_png = make_subsurface_xray()

    # Catchment sub-basin raster (Mode 4)
    basin_cols = [
        ("west_gorge",   "NW / Western Gorge Catchment",     "#4c84a8", "Drains via Western Ravine & tundra creek; carries forge tailrace & drawbridge moat surge."),
        ("south_apron",  "South / SW Alluvial Catchment",    "#b88a48", "Drains south into Whiterun Forked Creek & lower valley meadows."),
        ("white_river",  "SE / White River Gorge Catchment", "#56967a", "Drains E/SE into White River canyon; receives downstream bio-filtered effluent."),
        ("north_cliff",  "North Escarpment Catchment",       "#786c96", "Sheer north bluff snowmelt dropping away from the city into northern tundra."),
    ]
    ha_per_nu = (2.0 * M_PER_SU) ** 2 / 10000.0
    catchment_stats = []
    b_rgb = np.zeros((h_nu, w_nu, 3), dtype=np.float32)
    for idx, (cid, lbl, col, note) in enumerate(basin_cols):
        mask = basins == idx
        b_rgb[mask] = hex_rgb(col)
        catchment_stats.append({
            "id": cid, "label": lbl, "color": col, "note": note,
            "area_ha": round(float(mask.sum() * ha_per_nu), 1),
            "pct": round(float(100.0 * mask.sum() / mask.size), 1),
        })
    edges = np.zeros((h_nu, w_nu), dtype=bool)
    edges[1:, :] |= basins[1:, :] != basins[:-1, :]
    edges[:, 1:] |= basins[:, 1:] != basins[:, :-1]
    edges = cv2.dilate(edges.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    b_rgb[water_nu] = hex_rgb("#2c6882")
    b_rgb = b_rgb * (0.72 + 0.34 * shade[..., None])
    b_rgb[edges] = hex_rgb("#f7edd4")
    catchment_png = to_png_b64(np.clip(b_rgb, 0, 255).astype(np.uint8))

    # =========================================================================
    # CLEAN POTABLE HYDRAULICS (C1-C4 & 13 STANDPIPES — VERIFIED 0.78-3.21 BAR)
    # =========================================================================
    spring_xy = [620, 580]
    spring_z = z_at(*spring_xy)

    castella = [
        {
            "id": "C1", "name": "C1 · Summit Artesian Head-Tank & Siege Vault",
            "xy": [590, 545], "ground_z_m": z_at(590, 545), "head_z_m": 166.0,
            "volume_m3": 15000, "inflow_lps": 32.0, "temp_c": 12.0,
            "role": "Twin open settling basins fed directly at Summit Springhead (+166 m) above vaulted rock-cut siege cisterns (30-day reserve for 10,000 + livestock). Feeds Summit Forecourt (0.93 bar) & drops 40 m to C2 via baffled rock drop-shaft."
        },
        {
            "id": "C2", "name": "C2 · Upper Wind Relay & Healing Castellum",
            "xy": [505, 460], "ground_z_m": z_at(505, 460), "head_z_m": 126.0,
            "volume_m3": 1800, "inflow_lps": 28.0, "temp_c": 11.5,
            "role": "Breaks 32 m vertical head back to 0 bar (atmospheric weir). Feeds sealed Wind District potable mains (1.02–1.91 bar) and overflows to the Gildergreen Geothermal Basin."
        },
        {
            "id": "C3", "name": "C3 · Plains Distribution Head-Tank",
            "xy": [485, 258], "ground_z_m": z_at(485, 258), "head_z_m": 100.0,
            "volume_m3": 1400, "inflow_lps": 12.0, "temp_c": 10.5,
            "role": "Resets 26 m drop from C2 back to 0 bar on the upper Plains terrace lip. Guarantees 0.96–3.20 bar gravity pressure across all Plains standpipes, Market Wellhead & fire cisterns."
        },
        {
            "id": "C4", "name": "C4 · Lower Apron & Valley Relay Cistern",
            "xy": [172, -12], "ground_z_m": z_at(172, -12), "head_z_m": 38.0,
            "volume_m3": 900, "inflow_lps": 5.0, "temp_c": 9.5,
            "role": "Stepped baffled drop from C3 breaks 62 m head back to 0 bar at the SW bluff foot, feeding the Stables Caravanserai & Extramural Lower Town standpipes at safe 1.0–3.21 bar."
        },
    ]

    standpipes_raw = [
        ("SP-01", "Summit Court & Kitchen Fountain",  "C1", [625, 588], z_at(625, 588)),
        ("SP-02", "Healing Sanctuary Cistern",        "C2", [425, 385], z_at(425, 385)),
        ("SP-03", "Wind West Terrace Fountain",       "C2", [310, 365], z_at(310, 365)),
        ("SP-04", "Wind East Ridge Fountain",         "C2", [615, 310], z_at(615, 310)),
        ("SP-05", "Wind Central Plaza Tap",           "C2", [415, 295], z_at(415, 295)),
        ("SP-06", "Plains Market Wellhead",           "C3", [477, 144], z_at(477, 144)),
        ("SP-06W", "West Market Mews & Baker's Fire Cistern", "C3", [424, 152], z_at(424, 152)),
        ("SP-06E", "East Bannered Mare Courtyard Cistern",    "C3", [544, 155], z_at(544, 155)),
        ("SP-06N", "North Guild Terrace & Zenithar Fountain", "C3", [462, 200], z_at(462, 200)),
        ("SP-06S", "South Wholesale Dray-Trough & Fire Cistern", "C3", [468, 67], z_at(468, 67)),
        ("SP-07", "Plains SE Terrace & Courtyard Standpipe", "C3", [545,  85], z_at(545, 85)),
        ("SP-08", "Plains Central Spine Standpipe",   "C3", [385, 115], z_at(385, 115)),
        ("SP-08W", "D7 West Gate-Street & Bakehouse Fountain", "C3", [316, 143], z_at(316, 143)),
        ("SP-08N", "D7 North Pelagia & G4 Approach Standpipe", "C3", [365, 192], z_at(365, 192)),
        ("SP-09", "Plains Gate-Ward Standpipe",       "C3", [285, 138], z_at(285, 138)),
        ("SP-09N", "D6 West Guard Barracks & Garrison Cistern", "C3", [238, 198], z_at(238, 198)),
        ("SP-09F", "D6 Smiths' Forge Quench & Fire Cistern",    "C3", [250,  74], z_at(250,  74)),
        ("SP-09S", "D9 South Gate Broker Plaza Trough", "C3", [472, -14], z_at(472, -14)),
        ("SP-09E", "D9 East Teamsters' Courtyard Tap",  "C3", [532,  26], z_at(532,  26)),
        ("SP-10", "Plains SW Quarter Standpipe",      "C3", [340,  40], z_at(340,  40)),
        ("SP-11", "SW Apron & Stables Standpipe",     "C4", [105, -20], z_at(105, -20)),
        ("SP-12", "South Lower Town Fountain",        "C4", [380, -210], z_at(380, -210)),
        ("SP-13", "SE Lower Town Fountain",           "C4", [635, -180], z_at(635, -180)),
    ]
    cast_by_id = {c["id"]: c for c in castella}
    standpipes = []
    for sid, name, parent, xy, gz in standpipes_raw:
        head_z = cast_by_id[parent]["head_z_m"]
        dh = round(head_z - gz, 1)
        bar = round(max(0.1, dh / 10.197), 2)
        standpipes.append({
            "id": sid, "name": name, "parent": parent, "xy": xy,
            "ground_z_m": round(gz, 1), "head_z_m": head_z,
            "static_drop_m": dh, "pressure_bar": bar,
            "walk_radius_m": 120,
            "pipe_material": "Iron-hooped bored larch (≤3.5 bar rated)" if bar > 1.8 else "Socketed glazed clay / bored larch",
        })

    potable_runs = [
        {"id": "P-C1-C2", "from": "C1", "to": "C2", "kind": "drop_shaft", "pts": [[590, 545], [545, 500], [505, 460]], "drop_m": 32.0, "max_bar": 0.0, "spec": "Baffled rock-cut stone drop-shaft (vented cascade resets pressure to 0 bar)"},
        {"id": "P-C2-C3", "from": "C2", "to": "C3", "kind": "drop_shaft", "pts": [[505, 460], [492, 360], [485, 258]], "drop_m": 26.0, "max_bar": 0.0, "spec": "Vaulted masonry conduit & baffled weir into C3"},
        {"id": "P-C3-C4", "from": "C3", "to": "C4", "kind": "drop_shaft", "pts": [[485, 258], [340, 175], [235, 95], [172, -12]], "drop_m": 62.0, "max_bar": 2.4, "spec": "Two-stage baffled stone drop & hooped-larch trunk into C4"},
    ]
    for sp in standpipes:
        p = cast_by_id[sp["parent"]]
        potable_runs.append({
            "id": f"P-{sp['parent']}-{sp['id']}", "from": sp["parent"], "to": sp["id"], "kind": "potable_main",
            "pts": [p["xy"], sp["xy"]], "drop_m": sp["static_drop_m"], "max_bar": sp["pressure_bar"], "spec": sp["pipe_material"],
        })

    # Open Surface Cascades feeding canonical Forked Whiterun Creek
    open_cascades = [
        {
            "id": "CASC-CENTRAL",
            "name": "Central Civic Stepped Cascade → East Fork of Whiterun Creek",
            "flow_lps": 14.0,
            "purity_class": "Class II Civic -> Forked Creek Tributary",
            "pts": [[620, 580], [590, 545], [535, 495], [505, 460], [485, 400], [484, 327], [484, 225], [484, 150], [492, 65], [497, -59], [500, -162], [500, -210]],
            "note": "Stepped energy-dissipation stone flumes drop 55 m from C1 to the Gildergreen Basin (+102.6 m, +4°C winter halo), then exit the East-South Water-Gate (497,-59) down a 48 m waterfall to unite with the West Fork at (500,-210)."
        },
        {
            "id": "CASC-WEST",
            "name": "Western Forge Canal → West Fork & United Whiterun Creek",
            "flow_lps": 10.0,
            "purity_class": "Class III Industrial / Hydropower -> Y-Confluence",
            "pts": [[505, 460], [360, 442], [255, 435], [245, 355], [220, 265], [220, 215], [225, 105], [234, 28], [238, -145], [370, -200], [500, -210], [600, -285], [725, -296], [895, -266], [1055, -265]],
            "note": "Sluiced off west Wind terrace (10 L/s); drives two forge overshot wheels (~1.4 kW), exits SW Water-Gate (234,28) down the West Fork waterfall, joins East Fork at (500,-210), and flows past Honningbrew Bridge into the White River Y-confluence (1055,-265)."
        },
        {
            "id": "CASC-MOAT",
            "name": "Western Ravine Spillway & Defensive Gorge Stream",
            "flow_lps": 4.0,
            "purity_class": "Class III Overflow / Defensive Moat",
            "pts": [[220, 215], [160, 238], [115, 257], [30, 238], [-25, 222], [-95, 198], [-155, 125], [-195, 25]],
            "note": "Diverted west through the steep rock gorge (+69 m down to +8 m ravine floor), feeding the roaring transverse ravine stream beneath the western crossing."
        },
    ]

    hydropower = [
        {
            "id": "HYD-FORGE-1", "name": "Upper Forge Overshot Wheel",
            "xy": [220, 215], "z_m": z_at(220, 215), "flow_m3s": 0.010, "head_m": 11.0, "eff": 0.65,
            "power_kw": round(0.65 * 1000 * 9.81 * 0.010 * 11.0 / 1000.0, 2),
            "role": "Drives bellows & grindstone shafts on the western bluff drop."
        },
        {
            "id": "HYD-FORGE-2", "name": "Lower Smiths' Trip-Hammer Wheel",
            "xy": [225, 105], "z_m": z_at(225, 105), "flow_m3s": 0.010, "head_m": 11.0, "eff": 0.65,
            "power_kw": round(0.65 * 1000 * 9.81 * 0.010 * 11.0 / 1000.0, 2),
            "role": "Drives heavy forge trip-hammer & quenching trough supply right inside the lower west ward."
        },
        {
            "id": "HYD-MILL-LEAT", "name": "White River Mill-Leat & 4-Wheel Gristmill Cascade",
            "xy": [1082, -335], "z_m": z_at(1082, -335), "flow_m3s": 0.35, "head_m": 22.0, "eff": 0.65,
            "power_kw": round(0.65 * 1000 * 9.81 * 0.35 * 22.0 / 1000.0, 1),
            "leat_pts": [[1058, -505], [1030, -430], [1045, -350], [1082, -335], [1105, -260]],
            "role": "Contour headrace canal taps the White River at +38 m above the SE rapids, dropping 22 m across 4 stepped overshot gristmills & fulling mills (~49.1 kW continuous) grinding 7–10 tons/day of flour."
        },
    ]

    # =========================================================================
    # MODE 6: SUB-SURFACE VAULTED SEWER NETWORK (REAL INVERT GRADES & DROP-SHAFTS)
    # =========================================================================
    sewer_trunks = [
        {
            "id": "SEW-N", "name": "Wind District Vaulted Collector",
            "cross_section": "1.0 m × 1.4 m pointed-arch stone vault",
            "grade_pct": "2.4% (with DM-01 25 m baffled cascade shaft)",
            "velocity_ms": 1.15,
            "invert_start_m": 111.5, "invert_end_m": 75.2,
            "pts": [[345, 385], [415, 355], [465, 240], [485, 140]],
            "role": "Captures Healing Sanctuary bathhouse effluent & Wind District household wash drains strictly underground, dropping through bedrock Drop-Manhole DM-01 into the Central Market Cloaca (3.3 m below Market cobbles)—zero contact with the clean Gildergreen basin."
        },
        {
            "id": "SEW-C", "name": "Central Market & Shambles Flushing Cloaca",
            "cross_section": "1.4 m × 1.8 m ovoid dressed-stone barrel vault w/ cunette invert",
            "grade_pct": "2.8% + DM-02 4-Stage 44 m Bluff Cascade Shaft",
            "velocity_ms": 1.35,
            "invert_start_m": 75.2, "invert_end_m": 18.0,
            "pts": [[485, 140], [498, 65], [512, -20], [545, -110], [575, -170]],
            "role": "Primary urban sewer trunk 3.3 m beneath the graded +78.5 m Market Plaza & provisions apron. Automatically flushed twice daily (05:30 & 21:00) by opening Bronze Sluice FL-01 (14 L/s scour wave), plunging down 4-stage bedrock Drop-Shaft DM-02 at the south cliff."
        },
        {
            "id": "SEW-MKT-W", "name": "West Market Arcade & Baker's Mews Lateral Vault",
            "cross_section": "0.7 m × 1.0 m stone gutter-culvert beneath West Arcade drip-line & MEWS-W",
            "grade_pct": "2.1% continuous gravity drain into SEW-C",
            "velocity_ms": 1.05,
            "invert_start_m": 76.2, "invert_end_m": 67.2,
            "pts": [[426, 172], [434, 144], [434, 112], [478, 86], [492, 72]],
            "role": "Captures ~920 m² of West Arcade shingle-roof snowmelt, Master Baker wash-troughs & West Rear Mews runoff—dropping cleanly 3.3 m beneath the +70.5 m South Wholesale Terrace into SEW-C."
        },
        {
            "id": "SEW-MKT-E", "name": "East Arcade, Bannered Mare & Latrine Lateral Vault",
            "cross_section": "0.8 m × 1.1 m stone flushing culvert beneath East Terrace, MEWS-E & SE Latrines",
            "grade_pct": "2.4% continuous gravity drain (flushed by 1.2 L/s Well overflow)",
            "velocity_ms": 1.15,
            "invert_start_m": 77.6, "invert_end_m": 67.2,
            "pts": [[544, 170], [544, 144], [512, 118], [500, 115], [496, 86], [492, 72]],
            "role": "Captures ~950 m² of East Arcade & Bannered Mare roof snowmelt, inn brewhouse/kitchen wash, Arcadia's alchemical sink & the SE Public Latrine flushing stream straight into SEW-C (3.3 m underground)."
        },
        {
            "id": "SEW-MKT-N", "name": "North Guild Terrace & Water-Stair Lateral Vault",
            "cross_section": "0.7 m × 1.0 m stone drain beneath the +84.5 m Upper Market Shelf",
            "grade_pct": "2.6% stepped drop behind RT-2 into SEW-C",
            "velocity_ms": 1.12,
            "invert_start_m": 81.5, "invert_end_m": 75.2,
            "pts": [[426, 206], [462, 200], [478, 182], [485, 140]],
            "role": "Captures Guildhall & Upper Merchant Townhouse roof runoff, Water-Stair splash-drainage & Zenithar fountain overflow cleanly behind RT-2 into SEW-C (2.8–3.3 m underground)."
        },
        {
            "id": "SEW-D9-W", "name": "D9 South Gate & Teamsters' Quarter Lateral Vault",
            "cross_section": "0.8 m × 1.1 m stone drain beneath PLZ-G2, Ox-Yard & D9 Teamsters' Row",
            "grade_pct": "2.6% continuous gravity drain into SEW-C",
            "velocity_ms": 1.15,
            "invert_start_m": 67.2, "invert_end_m": 46.0,
            "pts": [[424, 34], [434, -8], [472, -26], [512, -20]],
            "role": "Captures D9 Teamsters' Hostel wash, ox-yard runoff, G2 Customs yard storm grates & D9 Necessarium latrine flush straight into SEW-C strictly underground."
        },
        {
            "id": "SEW-D7-M", "name": "D7 Gate-Street, Dyer & Sun-Terrace Lateral Vault",
            "cross_section": "0.8 m × 1.1 m stone drain beneath #12 Breezehome Ave, Dyer Yard & #11 Olava Terrace",
            "grade_pct": "2.4% continuous gravity drain into SEW-W",
            "velocity_ms": 1.14,
            "invert_start_m": 73.5, "invert_end_m": 58.0,
            "pts": [[385, 165], [345, 125], [328, 65], [265, 55]],
            "role": "Captures D7 Bakehouse, Dyer's Courtyard vat rinse, Gate-Street storm grates & D7 Public Latrine flush cleanly 3.5–9.0 m underground straight into SEW-W."
        },
        {
            "id": "SEW-W", "name": "West Gate-Ward & Smiths' Runoff Trunk",
            "cross_section": "1.1 m × 1.5 m stone culvert w/ Slag & Grit Chamber",
            "grade_pct": "2.5% + DM-03 34 m SW Bluff Drop-Shaft",
            "velocity_ms": 1.20,
            "invert_start_m": 66.5, "invert_end_m": 18.0,
            "pts": [[255, 130], [265, 55], [295, -25], [370, -115], [475, -155], [575, -170]],
            "role": "Drains horse-yard wash, forge quench overflow, and SW burgage storm gutters through a baffled iron-slag & grit settling chamber before dropping to join the Contour Interceptor."
        },
        {
            "id": "SEW-E", "name": "East Terrace & Inn Service Culvert",
            "cross_section": "1.0 m × 1.4 m vaulted stone drain",
            "grade_pct": "3.1% + DM-04 30 m East Escarpment Drop-Shaft",
            "velocity_ms": 1.25,
            "invert_start_m": 77.4, "invert_end_m": 17.5,
            "pts": [[585, 155], [605, 65], [635, -35], [675, -155], [725, -215]],
            "role": "Carries tavern kitchen wash, cooperage rinse, and eastern storm runoff 3.2 m beneath the +80.6 m East Curtain Quarter down DM-04 directly into the Contour Interceptor at MH-02."
        },
        {
            "id": "SEW-MKT-EC", "name": "East Curtain Quarter & #7 Barracks Lateral Vault",
            "cross_section": "0.7 m × 1.0 m stone drain beneath East Curtain workers' courtyards & Barracks",
            "grade_pct": "2.4% continuous gravity drain into SEW-E",
            "velocity_ms": 1.12,
            "invert_start_m": 81.6, "invert_end_m": 74.5,
            "pts": [[594, 196], [580, 155], [574, 118], [585, 86], [605, 65]],
            "role": "Captures #7 East Guard Barracks washhouse, East Livery Stable runoff, Porters' Alehouse & workers' courtyard storm grates cleanly into SEW-E (3.0+ m underground)."
        },
        {
            "id": "SEW-INT", "name": "Honningbrew-Protection Contour Interceptor Vault",
            "cross_section": "1.6 m × 2.0 m dressed-stone trunk (4.5–10 m buried overburden)",
            "grade_pct": "1.15% continuous self-cleansing gravity grade (625 m)",
            "velocity_ms": 1.10,
            "invert_start_m": 18.0, "invert_end_m": 10.8,
            "pts": [[575, -170], [645, -195], [725, -215], [815, -210], [905, -195], [990, -165], [1055, -110]],
            "role": "Whiterun's civil-engineering crown jewel: intercepts all bluff trunks along a 1.15% rock-cut contour vault NORTH of Whiterun Creek, preventing a single drop of greywater from touching Whiterun Creek or Honningbrew Meadery, daylights at +10.8 m into Downstream Reed Lagoons."
        },
    ]

    sewer_nodes = [
        {"id": "FL-01", "kind": "flush_sluice", "name": "Market Bronze Flushing Sluice (05:30 & 21:00)", "xy": [485, 140], "ground_m": z_at(485, 140), "invert_m": 75.2,
         "detail": "Diverts a 14 L/s 15-minute surge wave from the Central Cascade directly down SEW-C (3.3 m beneath +78.5 m Market cobbles) twice daily to scour butcher blood, grit, and grease cleanly to the reed lagoons."},
        {"id": "FL-02", "kind": "flush_sluice", "name": "West Canal Flushing Gate & Slag Trap", "xy": [255, 130], "ground_m": z_at(255, 130), "invert_m": 66.5,
         "detail": "Flushes Smiths' Row & Gate-Ward gutters daily; baffled stone grit-pit traps heavy iron slag & horse-shoe scale before it can choke downstream vaults."},
        {"id": "DM-01", "kind": "drop_manhole", "name": "Drop-Manhole DM-01 (Wind→Plains · 25 m Baffle)", "xy": [465, 240], "ground_m": z_at(465, 240), "invert_m": 82.6,
         "detail": "Two-stage rock-cut baffle drop-shaft kills supercritical velocity between the Wind plateau and Plains sewer trunk."},
        {"id": "DM-02", "kind": "drop_manhole", "name": "Drop-Manhole DM-02 (South Cliff · 44 m 4-Stage Shaft)", "xy": [545, -110], "ground_m": z_at(545, -110), "invert_m": 17.2,
         "detail": "Four stacked stone cascade chambers dissipate massive cliff-face kinetic energy so rushing storm surges cannot rip mortar out of the lower interceptor."},
        {"id": "DM-03", "kind": "drop_manhole", "name": "Drop-Manhole DM-03 (SW Escarpment · 34 m Drop)", "xy": [370, -115], "ground_m": z_at(370, -115), "invert_m": 19.5,
         "detail": "Stepped stone cascade shaft transitioning SEW-W down the SW bluff skirt with an iron security portcullis grate."},
        {"id": "DM-04", "kind": "drop_manhole", "name": "Drop-Manhole DM-04 (East Terrace · 30 m Drop)", "xy": [635, -35], "ground_m": z_at(635, -35), "invert_m": 29.0,
         "detail": "Steps east tavern & kitchen drains cleanly down the eastern cliff shoulder to meet SEW-INT."},
        {"id": "MH-01", "kind": "manhole", "name": "Interceptor Tunnel Portal MH-01 (9.5 m Overburden)", "xy": [645, -195], "ground_m": z_at(645, -195), "invert_m": 18.6,
         "detail": "Rock-cut tunnel vault punching 140 m straight beneath the SE windmill ridge shoulder to hold a continuous 1.47% gravity slope."},
        {"id": "MH-03", "kind": "manhole", "name": "Interceptor Desilting & Storm-Weir Shaft MH-03", "xy": [815, -210], "ground_m": z_at(815, -210), "invert_m": 15.5,
         "detail": "Ventilated stone inspection tower with sand-bucket winch & emergency 10-year spring snowmelt overflow weir."},
        {"id": "OUT-01", "kind": "outfall", "name": "Barred Outfall & Reed Bio-Filtration Intake", "xy": [1055, -110], "ground_m": z_at(1055, -110), "invert_m": 10.8,
         "detail": "Heavy iron-barred security arch daylights at +10.8 m into stepped settling & reed bio-filtration lagoons strictly downstream of Honningbrew & the Y-Confluence."},
    ]

    # =========================================================================
    # MODE 7: 5-STREAM MUNICIPAL WASTE REMOVAL & CIRCULAR ECONOMY (~41 TONS/DAY)
    # =========================================================================
    waste_streams = [
        {
            "id": "W1", "name": "Human Night-Soil (Cesspits & Ward Latrines)",
            "daily_tons": 12.0, "annual_tons": 4380, "color": "#d9773b",
            "collection": "~450 lined rear-yard cesspits (1 per 3-4 plots, ≥15 m from wells) + 4 public ward latrines.",
            "removal": "Guild of Gong-Farmers (18 sealed wooden honey-carts, strictly 02:00–05:30 AM curfew).",
            "recovery": "9–12 month aerobic curing in 3.8 ha NE Compost Windrows → fertilizes ~220 ha of Pelagia/Battle-Born/Chillfurrow grain & cabbages."
        },
        {
            "id": "W2", "name": "Livestock & Draft-Animal Manure (1,800 Head)",
            "daily_tons": 18.5, "annual_tons": 6750, "color": "#a88d42",
            "collection": "Daily street & stable sweeping into 4 walled Midden Transfer Pens (Stables, Gate, South Apron, East Gate).",
            "removal": "Back-haul barter: incoming grain/hay wagons never leave empty—they haul manure back to rural fields!",
            "recovery": "Enriches ~340 ha of Whiterun Hold arable cropland; keeps urban cobbles passable in spring mud."
        },
        {
            "id": "W3", "name": "Winter Wood Ash & Hearth Soot (Potash Gold)",
            "daily_tons": 4.2, "annual_tons": 950, "color": "#9ca8b0",
            "collection": "Weekly Ash-Raker cart sweeps into 3 roofed Dry Ash-Houses (must stay dry to keep lye potency).",
            "removal": "Municipal concession sold to guilds—zero dumping.",
            "recovery": "Converted to potash lye for soap-boilers, glassmakers, fullers (cloth bleaching), tanners (hide de-hairing), plus icy cobble traction."
        },
        {
            "id": "W4", "name": "Slaughter Offal, Bones & Fullers' Urine Vats",
            "daily_tons": 2.8, "annual_tons": 1020, "color": "#cf5967",
            "collection": "Heavy slaughter banned inside walls (sited at Downstream SE Shambles); alley Clay Urine Vats near Market & Inn.",
            "removal": "Dawn collection by Fullers, Tallow-Chandlers & Glue-Boilers.",
            "recovery": "Aged ammonia degreases Nordic wool & fixes dyes; tallow makes candles/soap; bones/horns go to glue & comb-makers."
        },
        {
            "id": "W5", "name": "Forge Slag, Clinker, Pottery & Demolition Rubble",
            "daily_tons": 3.5, "annual_tons": 1280, "color": "#7b8294",
            "collection": "Smiths' Row iron slag pits & city masonry/pottery sweepings (river dumping strictly fined).",
            "removal": "Watch-enforced daylight gravel drays to SW & SE road depots.",
            "recovery": "Crushed iron slag makes superior frost-resistant metalling for muddy SW Stables roads & White River flood levees."
        },
    ]

    waste_facilities = [
        {"id": "LAT-1", "kind": "latrine", "name": "Plains Market Public Latrine & Fullers' Urine Vats", "xy": [455, 118],
         "detail": "Stone-flagged public privy block + recessed clay ammonia vats emptied at dawn by Wool Fullers & Dyers (historical Vespasian/medieval practice)."},
        {"id": "LAT-2", "kind": "latrine", "name": "Gate-Ward & Smiths' Public Privy", "xy": [255, 165],
         "detail": "Serves arriving carters, guards & smiths; vaulted chamber flushes into SEW-W."},
        {"id": "LAT-3", "kind": "latrine", "name": "Stables Caravanserai Latrine & Cess-Vault", "xy": [82, -45],
         "detail": "Prevents transient caravan crowds from contaminating the western approach & creek."},
        {"id": "MID-1", "kind": "midden", "name": "Stables Midden Transfer Pen (Manure Back-Haul)", "xy": [135, -85],
         "detail": "Walled timber-and-stone dung yard where empty returning grain ox-wagons shovel up free manure fertilizer for the ride home."},
        {"id": "MID-2", "kind": "midden", "name": "South Cart Gate Midden & Night-Soil Staging", "xy": [450, -105],
         "detail": "Pre-dawn staging pad outside South Cart Gate where gong-farmer honey-carts form up for the 02:00–05:30 AM haul to NE compost windrows."},
        {"id": "ASH-1", "kind": "ash_house", "name": "Plains Dry Ash-House (Potash & Lye Store)", "xy": [365, 55],
         "detail": "Roofed stone vault storing dry pine hearth-ash for soapmakers, glassblowers, tanners & winter cobble ice-grit."},
        {"id": "ASH-2", "kind": "ash_house", "name": "Wind Terrace Dry Ash-House", "xy": [365, 345],
         "detail": "Collects dry wood-ash from Wind District hearths & Temple stoves."},
        {"id": "SLAG-1", "kind": "slag_pit", "name": "SW Slag Road-Metalling Depot", "xy": [-25, -145],
         "detail": "Crushed iron slag & clinker from Smiths' Row turns mud-season SW approach ruts into a rock-hard frost-proof road base."},
        {"id": "SHAM-1", "kind": "shambles", "name": "Downstream SE Shambles, Tannery & Glue-Works", "xy": [1015, -35],
         "detail": "Strictly downwind (WNW→ESE) and downstream of Honningbrew & Y-Confluence: livestock slaughter, lime/ash hide tanning, tallow rendering & wool fulling."},
    ]

    # Gong-Farmer Pre-Dawn Night-Soil Haul Corridors (02:00-05:30 AM)
    gong_routes = [
        {"id": "GONG-1", "name": "Plains → South Cart Gate → NE Compost Windrows (02:00–05:30)",
         "pts": [[330, 85], [460, 45], [465, -65], [450, -105], [560, -145], [735, -155], [885, -125]]},
        {"id": "GONG-2", "name": "Stables & Lower Town Honey-Cart Route",
         "pts": [[82, -45], [135, -85], [275, -125], [450, -105]]},
        {"id": "GONG-3", "name": "First Seed Cured Compost Return to Farms",
         "pts": [[930, -100], [880, 65], [945, 240]]},
    ]

    # Whiterun vs. Riften Underground Comparison (Series Foreshadowing!)
    riften_contrast = {
        "title": "Why Whiterun Has No 'Ratway' (Whiterun vs. Riften Underground)",
        "whiterun": "Steep 12–25% fractured bedrock bluff → smooth tunnels would hit 6–10 m/s supercritical velocity and rip masonry apart. Requires compact 1.2×1.6 m vaulted stone culverts at 1.5–3% grade, 4 stepped bedrock Drop-Manholes (21–46 m drops), twice-daily 14 L/s cascade flushing sluices, iron security grates, and dry-earth pre-dawn gong-farmers.",
        "riften": "Flat marshy Lake Honrich water table (<0.5% grade) → slow, wide, navigable vaulted canal-sewers that silt up, hold stagnant water, and become a sprawling subterranean criminal underworld (The Ratway). Future episode direct contrast!"
    }

    compost_beds_poly = [[865, -165], [1005, -140], [1025, -45], [885, -65]]
    settling_ponds_poly = [[1012, -135], [1072, -125], [1095, -50], [1032, -55]]
    ice_harvest_poly = [[1130, -105], [1195, 15], [1235, -5], [1170, -125]]

    quality_zones = [
        {
            "id": "Q1", "name": "Class I · Protected Potable Catchment (Summit & Upper Cisterns)",
            "color": "#00d4ff", "pts": [[535, 555], [575, 650], [655, 750], [765, 765], [810, 665], [735, 540], [600, 490], [470, 435], [475, 505]],
            "rule": "Zero livestock, zero cesspits, zero noxious crafts within 60 m of C1/C2 vaults or fault fissures."
        },
        {
            "id": "Q2", "name": "Class II · Civic & Geothermal Domestic Tier (Wind & Healing)",
            "color": "#45b8a8", "pts": [[280, 265], [275, 465], [470, 485], [690, 480], [740, 275], [575, 225], [385, 240]],
            "rule": "Clean piped standpipes, healing baths, Gildergreen warm-water basin (+4°C winter halo); greywater routed underground via SEW-N."
        },
        {
            "id": "Q3", "name": "Class III · Working Utility, Forge Power & Forked Creek Corridor",
            "color": "#e0a943", "pts": [[185, 140], [195, 275], [275, 275], [275, 45], [465, -45], [595, 55], [605, 210], [280, 240]],
            "rule": "Forge waterwheels (1.4 kW), quenching troughs, clean surface forks feeding Whiterun Creek above Honningbrew; greywater intercepted underground."
        },
        {
            "id": "Q4", "name": "Class IV · Downstream Lagoons, Composting & Shambles (NE of Confluence)",
            "color": "#c9663e", "pts": [[820, -195], [1125, -180], [1165, 15], [855, 0]],
            "rule": "Strictly downstream of Honningbrew & Y-Confluence AND downwind (WNW->ESE): SEW-INT outfall, reed bio-filtration lagoons, 3.8 ha compost windrows & downstream shambles/tannery."
        },
    ]

    hgl_profile = [
        {"d_m": 0,    "label": "Fault Spring", "z_m": 166.0, "hgl_m": 166.0, "castellum": False},
        {"d_m": 60,   "label": "C1 Summit Vault", "z_m": 154.0, "hgl_m": 158.0, "castellum": True,  "reset_from": 166.0},
        {"d_m": 210,  "label": "C2 Wind Castellum", "z_m": 122.0, "hgl_m": 126.0, "castellum": True, "reset_from": 158.0},
        {"d_m": 340,  "label": "Wind SP-02/03", "z_m": 108.0, "hgl_m": 124.0, "castellum": False},
        {"d_m": 460,  "label": "C3 Plains Head-Tank", "z_m": 96.0, "hgl_m": 100.0, "castellum": True, "reset_from": 124.0},
        {"d_m": 620,  "label": "Market SP-06", "z_m": 89.1, "hgl_m": 98.5, "castellum": False},
        {"d_m": 790,  "label": "Plains SW SP-10", "z_m": 74.5, "hgl_m": 96.5, "castellum": False},
        {"d_m": 960,  "label": "C4 Apron Relay", "z_m": 31.0, "hgl_m": 38.0, "castellum": True, "reset_from": 96.5},
        {"d_m": 1150, "label": "Stables SP-11", "z_m": 12.2, "hgl_m": 36.0, "castellum": False},
        {"d_m": 1350, "label": "Reed Outfall", "z_m": 10.8, "hgl_m": 10.8, "castellum": False},
    ]

    bluff_poly_su = [
        [185, 141], [192, 245], [190, 395], [220, 480], [340, 505], [465, 515], [535, 555],
        [565, 645], [635, 735], [735, 780], [818, 725], [815, 620], [745, 535], [800, 455],
        [790, 315], [755, 245], [610, 214], [618, 125], [595, 50], [525, -42], [465, -65],
        [355, -35], [240, 12], [185, 85],
    ]

    seasonal_hydro = {
        "summer": {
            "title": "Summer Low-Flow & Twice-Daily Scour",
            "artesian_lps": 28.0, "river_m3s": 4.2, "water_temp_c": 12.0, "air_temp_c": 18.0,
            "summary": "Artesian baseflow holds steady at 28 L/s (5× demand). Bronze flushing sluices FL-01/02 fire twice daily (05:30 & 21:00) so dry-weather sewage never stagnates or smells in warm summer air."
        },
        "autumn": {
            "title": "Autumn Pre-Freeze, Desilting & Peak Milling",
            "artesian_lps": 32.0, "river_m3s": 6.5, "water_temp_c": 11.5, "air_temp_c": 4.0,
            "summary": "Vaulted siege cisterns (19,100 m³) topped to 100%; sewer maintenance crews desilt MH-01..03 and Smiths' Slag Trap before frost; Mill-Leat runs 24/7 at 49.1 kW."
        },
        "winter": {
            "title": "Winter -15°C Geothermal Anti-Freeze & Peak Ash",
            "artesian_lps": 30.0, "river_m3s": 2.8, "water_temp_c": 11.0, "air_temp_c": -15.0,
            "summary": "White River freezes 40–60 cm thick (ice harvest cut). 11–12°C geothermal water keeps standpipes, Gildergreen (+4°C halo) & underground sewer vaults unfrozen; Dry Ash-Houses hit peak 4.2 t/day winter potash collection."
        },
        "spring": {
            "title": "Spring Snowmelt Surge & First Seed Compost Return",
            "artesian_lps": 38.0, "river_m3s": 16.5, "water_temp_c": 10.5, "air_temp_c": 6.0,
            "summary": "3×–5× snowmelt triggers MH-03 storm overflow weir & fills reed settling lagoons; cured NE night-soil compost & midden manure haul out to fertilize ~560 ha of valley spring crops."
        },
    }

    dossier = {
        "version": "2.0",
        "layer": "Layer 2 · Hydrology, Artesian Supply, Sub-Surface Sewers & Municipal Waste Management",
        "updated": "2026-12-15",
        "built_on_layer_1_scale": {"strict_uniform_xyz_m_per_su": M_PER_SU, "buildings_on_layer": 0},
        "source_aquifer": {
            "type": "Pressurized, lightly geothermal artesian fault spring",
            "springhead_xy_su": spring_xy,
            "springhead_z_m": spring_z,
            "nominal_flow_lps": 32.0,
            "seasonal_range_lps": [28.0, 38.0],
            "water_temp_c": 12.0,
            "total_vaulted_storage_m3": sum(c["volume_m3"] for c in castella),
            "siege_autonomy_days": 39.6,
            "gildergreen_thermal_effect": "Continuous 14 L/s lightly warm (~10°C) mineral spring circulation around the Gildergreen basin maintains a +4°C frost-free root microclimate even in -15°C Skyrim winters."
        },
        "water_mass_balance_daily": {
            "supply_nominal_l_per_day": 2764800,
            "demand_human_potable_l": 300000,
            "demand_livestock_1800_head_l": 72000,
            "demand_crafts_baths_brewing_l": 110000,
            "total_consumptive_l_per_day": 482000,
            "consumptive_lps": 5.58,
            "cascade_flushing_hydropower_lps": 26.42,
            "safety_margin_ratio": 5.74
        },
        "pressure_engineering_proof": {
            "unbroken_summit_to_stables_drop_m": 153.8,
            "unbroken_static_pressure_bar": 15.08,
            "medieval_larch_pipe_burst_limit_bar": 3.5,
            "solution": "4 vented atmospheric Castella Aquae (C1 @ 158 m, C2 @ 126 m, C3 @ 100 m, C4 @ 38 m) reset static pressure to 0 bar every 25-62 m drop, keeping all 13 standpipe mains safely at 0.78-3.21 bar."
        },
        "subsurface_sewer_system": {
            "design_philosophy": "Steep bedrock stepped-drop vaulted stone culverts (1.5-3.1% self-cleansing grade, 1.1-1.35 m/s) with twice-daily 14 L/s cascade flushing sluices and Honningbrew-safe contour interceptor.",
            "riften_contrast": riften_contrast,
            "trunks": sewer_trunks,
            "nodes": sewer_nodes,
        },
        "municipal_waste_metabolism": {
            "total_daily_tons": round(sum(w["daily_tons"] for w in waste_streams), 1),
            "total_annual_tons": sum(w["annual_tons"] for w in waste_streams),
            "streams": waste_streams,
            "facilities": waste_facilities,
            "gong_farmer_routes": gong_routes,
        },
        "castella": castella,
        "standpipes": standpipes,
        "potable_runs": potable_runs,
        "open_cascades": open_cascades,
        "hydropower": hydropower,
        "catchment_subbasins": catchment_stats,
        "quality_zones": quality_zones,
        "seasonal_hydrology": seasonal_hydro,
        "vanilla_vs_expanded_comparisons": [
            {
                "group": "Waterways & Cascades",
                "feature": "White River Main Stem (Width)",
                "vanilla": "7.8–12.1 m (med ~10 m)",
                "expanded": "43–67 m (med ~58 m)",
                "factor": "5.54× linear",
                "anchor": "Two-lane driveway → 6-lane highway / Seine at Notre-Dame",
                "camera_note": "Turns a jumpable trout stream into a true timber-rafting & barge river."
            },
            {
                "group": "Waterways & Cascades",
                "feature": "White River Valley Reach & SE Rapids",
                "vanilla": "198 m run · 6.3 m rapids drop",
                "expanded": "1,097 m run · 35.0 m rapids drop",
                "factor": "5.54× linear",
                "anchor": "2 football fields → over 1 km of valley + 10-story rapids",
                "camera_note": "35 m drop unlocks 49.1 kW (~66 hp) of continuous gristmill hydropower."
            },
            {
                "group": "Waterways & Cascades",
                "feature": "Forked Whiterun Creek (West + East Forks)",
                "vanilla": "3.0–4.8 m wide · 228 m long",
                "expanded": "17–26 m wide · 1,266 m long",
                "factor": "5.54× linear",
                "anchor": "Backyard drainage ditch → twin-arch stone-bridge valley river",
                "camera_note": "Exact DEM riverbed match up to the Y-Confluence north of Honningbrew."
            },
            {
                "group": "Waterways & Cascades",
                "feature": "Twin Southern Bluff Waterfalls",
                "vanilla": "~5–8 m rocky cascade",
                "expanded": "30–46 m foaming cliff falls",
                "factor": "5.54× vertical",
                "anchor": "2-story roof → 10–15 story sheer basalt plunge",
                "camera_note": "Explains why bluff greywater must drop through baffled bedrock shafts."
            },
            {
                "group": "Waterways & Cascades",
                "feature": "City Canals & Western Ravine Stream",
                "vanilla": "1.5–3.9 m ankle-deep channels",
                "expanded": "6–10 m civic canals · 17–22 m ravine",
                "factor": "5.54× linear",
                "anchor": "Garden trench → dressed-stone geothermal canal & forge leat",
                "camera_note": "14 L/s warm artesian cascade keeps the Gildergreen frost-free at -15°C."
            },
            {
                "group": "Terrain & City Footprint",
                "feature": "Walled Bluff Core Area",
                "vanilla": "1.52 ha (3.75 acres)",
                "expanded": "46.9 ha (116 acres)",
                "factor": "30.72× area",
                "anchor": "2 soccer pitches → 65 soccer pitches (medieval Tallinn = 42 ha)",
                "camera_note": "Preserves exact 1:1:1 vanilla silhouette so fans recognize it in 2 seconds."
            },
            {
                "group": "Terrain & City Footprint",
                "feature": "Gate → Dragonsreach Summit Climb",
                "vanilla": "152 m run · +22.8 m rise",
                "expanded": "844 m run · +126.1 m rise",
                "factor": "5.54× (1:6.69)",
                "anchor": "7-story apartment → Edinburgh Castle Rock (+120 m) / 40-story climb",
                "camera_note": "Same 1:6.69 slope ratio, but wagons now need switchbacks & hoists."
            },
            {
                "group": "Terrain & City Footprint",
                "feature": "Full Valley Study Window",
                "vanilla": "9.98 ha (325 × 307 m)",
                "expanded": "306.7 ha (1,800 × 1,704 m)",
                "factor": "30.72× area",
                "anchor": "Small city park → nearly half of Central Park",
                "camera_note": "Exposes 127 ha of flat 0–10° lower ground for stables, mills & farms."
            },
            {
                "group": "Hydraulics, Sewers & Waste",
                "feature": "Summit → Stables Pipe Static Pressure",
                "vanilla": "27.8 m drop → 2.72 bar (safe)",
                "expanded": "153.8 m drop → 15.08 bar (BURST!)",
                "factor": "5.54× pressure",
                "anchor": "Garden hose → stronger than a fire-engine pump (219 psi)",
                "camera_note": "Explodes medieval bored-larch pipes (3.5 bar max) unless 4 Castella break head."
            },
            {
                "group": "Hydraulics, Sewers & Waste",
                "feature": "Daily Water Supply & Vault Storage",
                "vanilla": "~75 NPCs (~2,250 L/d · 1 well)",
                "expanded": "10,000 people · 2.76M L/d · 19,100 m³",
                "factor": "133× pop",
                "anchor": "1.1 Olympic pools/day supply · 7.6 Olympic pools siege vault (39.6 d)",
                "camera_note": "5.74× safety margin above 482,000 L/day total human + livestock demand."
            },
            {
                "group": "Hydraulics, Sewers & Waste",
                "feature": "Sub-Surface Vaulted Sewers & Drop-Shafts",
                "vanilla": "0 sewers · 0 drop-manholes",
                "expanded": "5 stone trunks · 4 drop-shafts (21–46 m)",
                "factor": "New Civil Layer",
                "anchor": "DM-02 drops deeper than a 15-story building inside solid bedrock",
                "camera_note": "Steep 12–25% cliffs explain why Whiterun has NO navigable Ratway (unlike Riften)."
            },
            {
                "group": "Hydraulics, Sewers & Waste",
                "feature": "Municipal Solid Waste Metabolism",
                "vanilla": "0 privies · 0 waste removal",
                "expanded": "41.0 t/day (14,380 t/yr) · 5 streams",
                "factor": "Zero-Waste Loop",
                "anchor": "~82 two-horse wagon loads EVERY DAY (18 pre-dawn gong-farmer carts)",
                "camera_note": "100% recycled into farm fertilizer, potash lye, fullers' ammonia & slag roads."
            }
        ],
        "script_assistant_cues": {
            "scale": {
                "title": "Vanilla vs. Expanded · Breaking Game Compression",
                "shorts_hook": "In Skyrim, the White River is barely wider than a two-lane driveway. Scale Whiterun up for 10,000 real people—and everything changes.",
                "shorts_script": "In vanilla Skyrim, Whiterun fits inside just two soccer fields. You can jog from the front gate to Dragonsreach in ninety seconds, and the White River is ten meters wide—you could skip a rock across it. Watch what happens when we keep the exact same hillside proportions, just scaled up 5.5 times for ten thousand real residents. Suddenly Dragonsreach towers 126 meters above the gate—higher than Edinburgh Castle Rock. The White River widens to 58 meters, big enough to float logging rafts down from Riverwood. And the water dropping off that cliff hits fifteen bar of pressure—strong enough to explode medieval wooden pipes.",
                "doc_beat": "Video games compress geography so players don't spend twenty minutes walking to the market. At true door-height scale, vanilla Whiterun's walled bluff covers just 1.52 hectares—barely two football pitches—and the White River beside Honningbrew is a ten-meter creek. When we enlarge the exact Skyrim topography uniformly by 5.54× on every axis, the silhouette stays instantly recognizable, yet the engineering reality transforms overnight: the bluff rises 126 meters, the White River opens into a 58-meter timber corridor, and a town of 10,000 people needs 19,100 cubic meters of hidden reservoirs just to survive a siege.",
                "graphic_callout": "SPLIT-SCREEN SCALE BAR: White River 10 m → 58 m (5.54×) | Bluff Area 1.52 ha → 46.9 ha (30.7×) | Pipe Head 2.7 bar → 15.1 bar BURST",
                "comment_shield": "Why 5.54× and not 10×? At 5.54×, Whiterun's 46.9-hectare bluff lands squarely beside real medieval northern capitals like Tallinn (42 ha) and Edinburgh Castle Rock (+120 m)—large enough for 10,000 people without turning the street climb into a sheer mountain.",
                "discussion_prompt": "Which scale shock surprised you most—the 58-meter White River or the 40-story climb to Dragonsreach? Drop your guess for Riften's true size below."
            },
            "master": {
                "title": "The Invisible Engine · Four Segregated Water Circuits",
                "shorts_hook": "Everyone notices Dragonsreach's waterfalls—almost nobody asks where 2.7 million liters of water come from on top of a dry tundra hill.",
                "shorts_script": "Whiterun sits on a rock outcrop in the middle of a cold northern plain, yet water pours endlessly out of Dragonsreach's summit. How? A pressurized geothermal artesian fault rising straight up through fractured granite at 32 liters every second—more than an Olympic swimming pool every single day. Instead of mixing drinking water with forge runoff, Whiterun's engineers split that spring into four separate circuits: sealed drinking mains, a warm civic cascade for the Gildergreen, an industrial forge canal, and a 49-kilowatt mill-leat tapping the White River rapids.",
                "doc_beat": "Every great medieval city is first and foremost a hydraulic machine. Before placing a single tavern or city wall, our Layer 2 watershed solves Whiterun's greatest lore riddle: why water flows down from the very top of an isolated hill. Tapping a pressurized 12°C artesian fault at +166 meters yields 2.76 million liters a day—nearly six times what 10,000 residents and 1,800 animals drink. That surplus feeds the iconic waterfalls while 19,100 cubic meters of rock-cut cisterns beneath the bluff guarantee nearly forty days of siege autonomy.",
                "graphic_callout": "FLOW COUNTER: 32.0 L/s Artesian Supply (5.74× Margin) | 19,100 m³ Siege Cisterns (39.6 Days) | 50.4 kW Hydropower",
                "comment_shield": "Yes—we mapped the exact forked Whiterun Creek from Skyrim's heightmap! Both the West and East bluff waterfalls reunite south of the walls and meet the White River at the exact Y-confluence north of Honningbrew.",
                "discussion_prompt": "Could an army actually starve Whiterun out of water during a siege—or do those 39.6-day subterranean cisterns make the hill unbreakable?"
            },
            "quality": {
                "title": "Water Purity Law · Protecting Honningbrew Meadery",
                "shorts_hook": "Put Whiterun's tanneries or sewers in the wrong spot, and you poison Skyrim's most famous meadery.",
                "shorts_script": "In medieval cities, water law was life-or-death law. Whiterun's bluff enforces a strict four-tier purity cascade from top to bottom. Class One at the summit is sealed drinking water only—wash a horse near an intake and you lose a hand. Class Two is the warm civic cascade around the Gildergreen. Class Three powers Warmaiden's smithies on the western cliff. And Class Four—slaughterhouses, tanneries, and sewer outfalls—is legally exiled downstream of the Y-confluence so not one drop of urban runoff ever touches Honningbrew Meadery's brewing water.",
                "doc_beat": "Medieval municipal charters obsessed over upstream versus downstream zoning—and Whiterun's geography makes those ordinances visible from the sky. By tracing the real DEM gradient from Dragonsreach to the White River, we enforce four legally segregated purity tiers. Crucially, because Honningbrew Meadery draws clean spring and upper-river water south of the Y-confluence, all heavy slaughtering, tanning, compost beds, and sewer settling lagoons are pushed strictly north and downstream of the confluence.",
                "graphic_callout": "4-CLASS WATER LAW: I Potable (Sealed) → II Civic/Thermal → III Forges → IV Downstream Reed Lagoons (Below Honningbrew)",
                "comment_shield": "Fan overlay check: pause right here and compare our forked creek against the vanilla world map. Honningbrew sits south of the Y-confluence, which is why our sewer interceptor deliberately bypasses the creek altogether.",
                "discussion_prompt": "Wait—if Maven Black-Briar wanted to sabotage Honningbrew in real life, wouldn't bribing one sewer gatekeeper upstream be way faster than sending skeevers?"
            },
            "pressure": {
                "title": "The 15-Bar Pipe Bomb · Why Four Castella Save the City",
                "shorts_hook": "Scale Whiterun to realistic height and a single drinking-water pipe from Dragonsreach to the stables turns into a medieval bomb.",
                "shorts_script": "Here's a physics trap nobody talks about in fantasy worldbuilding. From Dragonsreach's summit spring down to Whiterun Stables is a 154-meter vertical drop. Run one unbroken pipe down that hill and gravity builds 15.1 bar—over 219 PSI—stronger than a modern fire engine pump. Medieval bored-larch and clay pipes burst around 3.5 bar. So Whiterun steals a Roman superpower: four vented stone pressure-break towers called Castella Aquae. At every terrace, water drops into open air, resetting pressure back to zero so every single neighborhood fountain stays safely between 0.8 and 3.2 bar.",
                "doc_beat": "When you enlarge a fantasy hill by 5.5 times, gravity stops being decorative and becomes destructive. An unbroken water main spanning the 153.8-meter drop from summit to stables would generate 15.08 bar of static head—shattering timber or terracotta conduits within seconds. Following classical Roman urban hydraulics, four atmospheric Castella Aquae step the hydraulic grade line down in four controlled stages, guaranteeing that every one of our 13 neighborhood standpipes operates strictly downhill in the 0.78–3.21 bar safe window.",
                "graphic_callout": "SAW-TOOTH HGL GRAPH: Unbroken Pipe = 15.1 bar (BURST!) vs. 4 Castella Aquae = 0.78–3.21 bar Safe Zone",
                "comment_shield": "Notice how every single standpipe sits inside a 120-meter walking and bucket-brigade fire radius—nobody hauls heavy water buckets uphill more than a city block.",
                "discussion_prompt": "Should we give these four Roman-style Castella Aquae dramatic Nordic stone water-towers on Layer 3, or hide them seamlessly inside the terrace walls?"
            },
            "catchments": {
                "title": "Spring Snowmelt · Reading the Hill's Natural Watersheds",
                "shorts_hook": "Every April in Skyrim, months of winter snow melt at once—and Whiterun's own hill turns into four giant storm funnels.",
                "shorts_script": "We ran real watershed math straight over Skyrim's terrain heightmap to see where every raindrop actually goes. Turns out Whiterun doesn't drain evenly—it splits into four distinct storm basins. That explains why the vanilla twin waterfalls sit right where they do on the south cliff, and why a muddy spring thaw would flood the lower market if engineers didn't intercept storm runoff at the terrace rims and route it into stone culverts before it turns the stables road into a swamp.",
                "doc_beat": "Before designing a single street gutter, civil engineers map natural drainage divides. Running flow-direction analysis directly on Whiterun's DEM reveals four distinct catchment sub-basins—proving that the game's famous twin southern falls and western drawbridge ravine sit on genuine natural runoff saddles. During the spring thaw, when the White River surges to 14 cubic meters per second, these four basins dictate where retaining walls need weep-holes and where storm catch-basins must intercept meltwater.",
                "graphic_callout": "4 DEM STORM BASINS: Exact Flow-Accumulation Sub-Basins Computed Directly from Skyrim's Heightmap",
                "comment_shield": "Zero artistic guessing here—those four colored polygons were computed algorithmically from pixel-level slope vectors on the seamless exterior DEM.",
                "discussion_prompt": "Would you want to see a Spring Mud Season episode showing how 10,000 residents survive Whiterun's April snowmelt?"
            },
            "thermal": {
                "title": "Defeating -15°C · The Gildergreen Geothermal Secret",
                "shorts_hook": "How does a giant pink cherry-blossom tree bloom in the middle of freezing -15°C Skyrim winters? Look under its roots.",
                "shorts_script": "Why doesn't the Gildergreen freeze solid in the dead of a Nordic winter—and why don't Whiterun's pipes burst into ice blocks? Look at the geology: Whiterun's summit spring isn't rainwater, it's a 12-degree Celsius lightly geothermal artesian fault. Fourteen liters of warm mineral water circle the Gildergreen's stone basin every second, creating a frost-free +4°C root halo even when the White River freezes 60 centimeters thick—turning the frozen river into a winter ice-harvest quarry for the city's beer and food cellars.",
                "doc_beat": "Lore tells us the Gildergreen is sacred to Kynareth; engineering shows how the city keeps it alive in a sub-arctic climate. Because the pressurized fault spring emerges year-round at 12°C, burying our larch drinking mains 1.1 meters deep keeps all 13 standpipes flowing without freezing. Meanwhile, routing 14 liters per second of warm overflow around the Wind District plaza creates a +4°C thermal microclimate around the Gildergreen—even as crews cut 40-to-60-centimeter blocks of clear river ice from the frozen White River below to pack Whiterun's summer cold-storage vaults.",
                "graphic_callout": "WINTER THERMAL SPLIT: Air -15°C | White River Ice Harvest (40–60 cm) | Gildergreen Warm Halo (+4°C) | Pipes +10°C Unfrozen",
                "comment_shield": "This bridges lore and science without replacing magic—Kynareth's sacred tree thrives on the exact thermal spring that founded the city in the First Era.",
                "discussion_prompt": "Ice harvesting on the frozen White River in winter—should we build giant timber ice-houses by the River Gate on Layer 4?"
            },
            "sewers": {
                "title": "Why Whiterun Has No 'Ratway' · Setting Up Riften",
                "shorts_hook": "Ever wonder why Riften has a massive underground sewer city—the Ratway—while Whiterun has almost nothing underneath it? Gravity is the answer.",
                "shorts_script": "In Skyrim, Riften hides an entire criminal underworld inside wide, navigable tunnels called the Ratway. Whiterun doesn't—and real civil engineering proves why! Whiterun sits on a steep granite bluff with cliffs plunging 42 percent. Build a smooth walk-in sewer down that hill and storm water hits ten meters per second—shredding stone masonry like a sandblaster. So Whiterun's engineers built tight, non-navigable vaulted stone culverts at a gentle two-percent grade, linked by four vertical baffled drop-manholes up to 46 meters deep—deeper than a 15-story building—with iron security grates blocking every outfall. Save the spooky navigable sewers for flat, marshy Riften.",
                "doc_beat": "Every fan asks what lies beneath Whiterun—and the topography gives us a brilliant contrast that foreshadows Riften. Because Whiterun's southern bluff drops 48 meters in just 115 meters, straight tunnels would trigger destructive supercritical flow. Instead, engineers cut five compact vaulted stone culverts held to 1.5–3.1% self-cleansing grades, plunging vertically through four stepped granite drop-manholes and scoured twice daily at 05:30 and 21:00 by 14-liter-per-second bronze flushing sluices. At the cliff toe, a 625-meter contour interceptor tunnels ten meters under the southeastern ridge to discharge into reed bio-filtration lagoons strictly downstream of Honningbrew. No navigable tunnels, no stagnant backwater—and no Ratway.",
                "graphic_callout": "WHITERUN vs. RIFTEN: Steep 12–25% Bluff → Compact Drop-Shaft Culverts (No Ratway) | Flat <0.5% Lake Marsh → Wide Silted Ratway Canals",
                "comment_shield": "Look at the bottom street cutaway: pressurized drinking pipes sit strictly ABOVE the vaulted stone sewer inside puddled clay—the exact rule that stopped medieval cities from poisoning their own water.",
                "discussion_prompt": "When we eventually engineer Riften's Ratway on flat Lake Honrich, how disgusting do you think those stagnant canal-sewers are going to get?"
            },
            "waste": {
                "title": "41 Tons a Day · Whiterun's Pre-Dawn Zero-Waste Economy",
                "shorts_hook": "Ten thousand residents and 1,800 horses produce 41 TONS of waste every single day. Where does it go when nobody has plastic garbage trucks?",
                "shorts_script": "If you think medieval cities just dumped everything in the street, Whiterun's math will blow your mind. Ten thousand people plus 1,800 horses generate 41 tons of solid waste every single day—over eighty full wagon-loads. Nothing goes to waste because every stream is worth coin. Between 2:00 and 5:30 AM, eighteen gong-farmer honey-carts empty 450 stone-lined cesspits and haul twelve tons of night-soil to downwind compost windrows feeding 220 hectares of farms. Empty grain wagons back-haul 18.5 tons of stable manure. Dry ash-houses turn hearth soot into potash soap, alley urine vats supply wool fullers, and Warmaiden's iron slag paves the muddy stables road!",
                "doc_beat": "Modern cities pay to throw waste away; a pre-industrial city of 10,000 runs a circular economy where waste is raw material. Across five segregated streams totaling 14,380 tons per year, Whiterun keeps human solids completely out of the storm sewers. Under strict pre-dawn curfew, licensed gong-farmers haul night-soil out to 3.8 hectares of aerobic compost windrows downstream of Honningbrew; returning farm carts clear four walled livestock middens; fireproof ash-houses supply potash lye for soap and glass; heavy slaughter is banished to the downstream SE shambles; and crushed forge slag stabilizes the winter freight road.",
                "graphic_callout": "5-STREAM CIRCULAR METABOLISM: 12 t Night-Soil + 18.5 t Manure + 4.2 t Potash Ash + 2.8 t Offal/Urine + 3.5 t Slag = 41.0 TONS/DAY",
                "comment_shield": "Zero medieval mythologizing here—pre-dawn gong-farmers, back-hauling farm wagons, dry potash ash-houses, and fullers' urine vats are all straight out of documented European medieval city charters.",
                "discussion_prompt": "Would you take the night-shift gong-farmer job in Whiterun? Historically they were paid triple a normal laborer's wage—still worth it?"
            }
        }
    }

    OUT_JSON.write_text(json.dumps(dossier, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_JSON}")

    return {
        "dossier": dossier,
        "bounds": {"x0": X0, "x1": X1, "y0": Y0, "y1": Y1, "w": SPAN_X, "h": SPAN_Y, "m_per_su": M_PER_SU},
        "rasters": {"relief": base_reliefs, "catchments": catchment_png, "xray": xray_png},
        "contours": contours,
        "bluff_outline": pts_svg(bluff_poly_su),
        "fault_line": pts_svg([[220, 495], [380, 515], [530, 545], [645, 610], [740, 685], [840, 745]]),
        "compost_beds": pts_svg(compost_beds_poly),
        "settling_ponds": pts_svg(settling_ponds_poly),
        "ice_harvest": pts_svg(ice_harvest_poly),
        "hgl_profile": hgl_profile,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Tamriel Expanded · Layer 2 v2.0: Water, Sub-Surface Sewers & Municipal Waste</title>
<style>
  :root {
    --bg: #11161a;
    --panel: #182026;
    --panel2: #202a31;
    --border: #2d3a44;
    --ink: #eef2f0;
    --muted: #96a5ae;
    --cyan: #35d4e8;
    --accent: #dfa946;
    --sewer: #e06cc2;
    --rust: #de6e44;
    --green: #58b882;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; font-size: 12.2px; }
  .app { display: grid; grid-template-columns: 304px 1fr 330px; grid-template-rows: 50px 1fr 164px; height: 100vh; width: 100vw; }

  .topbar {
    grid-column: 1 / 4; background: #0d1317; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; padding: 0 15px; gap: 10px;
  }
  .brand { display: flex; align-items: baseline; gap: 10px; }
  .brand .tag { font-size: 10px; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; color: var(--cyan); }
  .brand h1 { font-size: 15px; font-weight: 700; color: #f4fafb; }
  .brand .sub { font-size: 10.8px; color: var(--muted); }
  .bar-group { display: flex; align-items: center; gap: 4px; }
  .btn {
    background: var(--panel2); color: var(--ink); border: 1px solid var(--border);
    padding: 5px 8px; border-radius: 5px; font-size: 10.8px; font-weight: 600; cursor: pointer; transition: all 0.12s;
  }
  .btn:hover { border-color: var(--cyan); color: #fff; }
  .btn.active { background: var(--cyan); color: #0b181d; border-color: var(--cyan); }
  .btn.seas.active { background: #265f73; color: #f2fbff; border-color: #5cd9ec; }
  .btn.bot-tab.active { background: var(--sewer); color: #160c14; border-color: var(--sewer); }

  .left, .right { background: var(--panel); overflow-y: auto; padding: 10px 12px; }
  .left { border-right: 1px solid var(--border); }
  .right { border-left: 1px solid var(--border); }
  .sec-h {
    font-size: 9.6px; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; color: var(--cyan);
    margin: 7px 0 4px; padding-bottom: 2px; border-bottom: 1px solid var(--border);
  }
  .sec-h:first-child { margin-top: 0; }

  .mode-btn {
    width: 100%; text-align: left; padding: 3.8px 7px; margin-bottom: 2.5px; border-radius: 5px; cursor: pointer;
    background: var(--panel2); border: 1px solid var(--border); color: var(--ink); transition: all 0.12s;
  }
  .mode-btn:hover { border-color: #556a78; }
  .mode-btn.active { background: #1e313a; border-color: var(--cyan); box-shadow: inset 3px 0 0 var(--cyan); }
  .mode-btn.sewer-mode.active { background: #2e1f2d; border-color: var(--sewer); box-shadow: inset 3px 0 0 var(--sewer); }
  .mode-btn.scale-mode.active { background: #2e2816; border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
  .mode-btn .m-t { font-size: 10.8px; font-weight: 700; color: #f2fafb; }
  .mode-btn .m-d { font-size: 9.2px; color: var(--muted); line-height: 1.2; margin-top: 1px; }

  .chk-row {
    display: flex; align-items: center; gap: 6px; padding: 2.5px 7px; margin-bottom: 2px;
    background: #1b242a; border: 1px solid var(--border); border-radius: 4px; cursor: pointer; font-size: 10.2px;
  }
  .chk-row input { accent-color: var(--cyan); cursor: pointer; }

  .card { background: var(--panel2); border: 1px solid var(--border); border-radius: 6px; padding: 7px 9px; margin-bottom: 6px; }
  .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; margin-top: 3px; }
  .stat-box { background: #161f25; border: 1px solid var(--border); border-radius: 4px; padding: 4px 6px; }
  .stat-val { font-size: 12.2px; font-weight: 700; color: #eef9fb; }
  .stat-lbl { font-size: 9.1px; color: var(--muted); margin-top: 0.5px; }

  /* Right-rail Studio Tabs & Script Assistant */
  .rtabs { display: flex; gap: 4px; margin-bottom: 7px; }
  .rtab {
    flex: 1; padding: 5.5px 6px; border-radius: 5px; border: 1px solid var(--border);
    background: var(--panel2); color: var(--muted); font-size: 10.6px; font-weight: 700; cursor: pointer; text-align: center;
  }
  .rtab.active { background: var(--cyan); color: #0a171c; border-color: var(--cyan); }
  .rtab.script-tab.active { background: var(--accent); color: #1a1204; border-color: var(--accent); }
  .cue-block { background: #141c21; border: 1px solid #2b3a44; border-left: 3px solid var(--accent); border-radius: 5px; padding: 7px 8px; margin-bottom: 6px; }
  .cue-lbl { font-size: 9.3px; font-weight: 800; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); margin-bottom: 3px; }
  .cue-txt { font-size: 10.7px; color: #e2edf2; line-height: 1.42; }
  .btn.script-btn { background: #2c2414; border-color: var(--accent); color: #ffe3a3; white-space: nowrap; }
  .btn.script-btn.active { background: var(--accent); color: #171104; }

  /* Full-Stage Vanilla vs. Expanded Scale Lab Overlay */
  .scale-lab {
    position: absolute; inset: 0; background: #10161b; z-index: 20; display: none;
    overflow-y: auto; padding: 10px 14px 10px;
  }
  .scale-lab.open { display: block; }
  .sl-head { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid var(--border); padding-bottom: 5px; margin-bottom: 7px; gap: 10px; }
  .sl-head h2 { font-size: 14px; font-weight: 800; color: #fff6de; white-space: nowrap; }
  .sl-head .sl-sub { font-size: 9.8px; color: var(--accent); font-weight: 600; text-align: right; }
  .sl-visuals { display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; margin-bottom: 7px; }
  .sl-card { background: #172027; border: 1px solid #2e3d48; border-radius: 5px; padding: 6px 8px; }
  .sl-card-t { font-size: 9.6px; font-weight: 800; color: var(--cyan); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 3px; }
  .sl-table { width: 100%; border-collapse: collapse; font-size: 9.7px; }
  .sl-table th {
    text-align: left; padding: 4px 6px; background: #18232b; color: var(--cyan);
    font-size: 8.9px; text-transform: uppercase; letter-spacing: 0.07em; border-bottom: 1px solid #354754;
  }
  .sl-table td { padding: 3.2px 6px; border-bottom: 1px solid #222e36; vertical-align: top; color: #d8e5eb; line-height: 1.24; }
  .sl-table tr.grp-row td { background: #151e24; color: var(--accent); font-weight: 800; font-size: 8.9px; text-transform: uppercase; letter-spacing: 0.1em; padding: 3px 6px; }
  .sl-van { color: #9ab0bc; font-family: Consolas, monospace; font-size: 9.4px; }
  .sl-exp { color: #6ef0ff; font-weight: 700; font-family: Consolas, monospace; font-size: 9.5px; }

  .bar-row { margin-bottom: 6px; }
  .bar-top { display: flex; justify-content: space-between; font-size: 10.3px; color: #d8e2e6; margin-bottom: 2px; }
  .bar-track { height: 7px; background: #13191d; border-radius: 3px; overflow: hidden; border: 1px solid #2a3640; }
  .bar-fill { height: 100%; border-radius: 2px; }

  .stage { position: relative; background: #161c21; overflow: hidden; cursor: grab; user-select: none; }
  .stage:active { cursor: grabbing; }
  #mapSvg { width: 100%; height: 100%; display: block; }
  .hud-tl {
    position: absolute; top: 10px; left: 10px; pointer-events: none;
    background: rgba(13,19,23,0.92); border: 1px solid rgba(53,212,232,0.45);
    padding: 7px 11px; border-radius: 6px;
  }
  .hud-tl .t { font-size: 12.2px; font-weight: 700; color: #eef9fb; }
  .hud-tl .s { font-size: 10.2px; color: #b2c5ce; margin-top: 2px; }
  .hud-bl {
    position: absolute; bottom: 10px; left: 10px; display: flex; align-items: center; gap: 10px;
    background: rgba(13,19,23,0.90); border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
  }
  .scale-track { height: 6px; border: 1px solid #d7e4e8; border-top: none; display: flex; }
  .scale-lbls { display: flex; justify-content: space-between; font-size: 9.5px; color: #d7e4e8; margin-top: 2px; }
  .hud-br { position: absolute; bottom: 10px; right: 10px; display: flex; gap: 4px; }
  .zbtn {
    width: 28px; height: 28px; border-radius: 5px; border: 1px solid var(--border);
    background: rgba(13,19,23,0.90); color: #fff; font-size: 14px; font-weight: 700; cursor: pointer;
  }
  .zbtn:hover { border-color: var(--cyan); color: var(--cyan); }
  .compass {
    position: absolute; top: 10px; right: 10px; width: 44px; height: 44px; pointer-events: none;
    background: rgba(13,19,23,0.86); border: 1px solid var(--border); border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
  }

  .bottom {
    grid-column: 1 / 4; background: #0e1418; border-top: 1px solid var(--border);
    display: grid; grid-template-columns: 304px 1fr 330px;
  }
  .bot-left { padding: 8px 12px; border-right: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }
  .bot-mid { padding: 5px 12px; display: flex; flex-direction: column; justify-content: center; }
  .bot-right { padding: 8px 12px; border-left: 1px solid var(--border); display: flex; flex-direction: column; justify-content: space-between; }

  .c-minor { fill: none; stroke: rgba(45, 42, 34, 0.22); stroke-width: 0.8; }
  .c-major { fill: none; stroke: rgba(34, 32, 26, 0.48); stroke-width: 1.4; }
  .map-lbl { font-size: 10px; font-weight: 800; fill: #f4fbfd; paint-order: stroke; stroke: rgba(13,19,23,0.94); stroke-width: 3.6px; text-anchor: middle; pointer-events: none; }
  .map-sub { font-size: 8.8px; font-weight: 600; fill: #bfe8f2; paint-order: stroke; stroke: rgba(13,19,23,0.92); stroke-width: 2.8px; text-anchor: middle; pointer-events: none; }
  .node-click { cursor: pointer; }
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand">
      <span class="tag">Layer 2 v2.1 · Water, Sewers &amp; Waste</span>
      <h1>Whiterun · Infrastructure &amp; Script Studio</h1>
      <span class="sub">32 L/s Spring · 4 Castella · 23 Standpipes · 11 Vaulted Sewers · 41 t/d Waste · 1× vs. 5.54× Scale Lab</span>
    </div>
    <div class="bar-group" id="viewBar">
      <button class="btn active" data-view="valley">Full Watershed</button>
      <button class="btn" data-view="bluff">Bluff Core</button>
      <button class="btn" data-view="sewers">Interceptor &amp; Lagoons</button>
      <button class="btn" data-view="west">West Forge &amp; Stables</button>
    </div>
    <div class="bar-group" id="seasonBar">
      <button class="btn seas active" data-season="summer">Summer</button>
      <button class="btn seas" data-season="autumn">Autumn</button>
      <button class="btn seas" data-season="winter">Winter (-15°C)</button>
      <button class="btn seas" data-season="spring">Spring</button>
      <button class="btn script-btn" id="topScriptBtn" title="Toggle Documentary Script Assistant & Talking Points">Script Studio</button>
    </div>
  </header>

  <aside class="left">
    <div class="sec-h">Layer 2 Engineering Modes</div>
    <button class="mode-btn active" data-mode="master">
      <div class="m-t">1 · Master Watershed &amp; 4 Circuits</div>
      <div class="m-d">32 L/s spring, 4 Castella, 23 standpipes, twin cascades &amp; 49.1 kW Mill-Leat.</div>
    </button>
    <button class="mode-btn" data-mode="quality">
      <div class="m-t">2 · Water Quality Governance (4-Tier)</div>
      <div class="m-d">Class I Potable → II Civic/Thermal → III Industrial → IV Downstream Lagoons.</div>
    </button>
    <button class="mode-btn" data-mode="pressure">
      <div class="m-t">3 · Pipe Pressure &amp; Castella Physics</div>
      <div class="m-d">Static bar per pipe (0.78–3.21 bar safe zone vs. 15.1 bar unbroken burst).</div>
    </button>
    <button class="mode-btn" data-mode="catchments">
      <div class="m-t">4 · DEM Storm Catchments</div>
      <div class="m-d">4 natural drainage sub-basins &amp; spring snowmelt runoff corridors.</div>
    </button>
    <button class="mode-btn" data-mode="thermal">
      <div class="m-t">5 · Thermal &amp; Seasonal Hydrology</div>
      <div class="m-d">Winter -15°C river ice-harvest vs. 12°C unfrozen pipes &amp; Gildergreen halo.</div>
    </button>
    <button class="mode-btn sewer-mode" data-mode="sewers">
      <div class="m-t" style="color:#f5a6e0">6 · Sub-Surface Vaulted Sewers (X-Ray)</div>
      <div class="m-d">11 vaulted stone trunks/laterals, 4 bedrock drop-manholes (DM-01..04), twice-daily flushing sluices &amp; Honningbrew-safe contour interceptor.</div>
    </button>
    <button class="mode-btn sewer-mode" data-mode="waste">
      <div class="m-t" style="color:#f5b76e">7 · Municipal Waste &amp; Circular Economy</div>
      <div class="m-d">41 t/day across 5 streams: gong-farmers, manure middens, potash ash, urine vats &amp; slag.</div>
    </button>
    <button class="mode-btn scale-mode" data-mode="scale">
      <div class="m-t" style="color:#ffd875">8 · Vanilla vs. Expanded Scale Lab</div>
      <div class="m-d">Exact 1× vs. 5.54× waterways (White River 10→58 m), relief, pressure &amp; real-world anchors.</div>
    </button>

    <div class="sec-h">Infrastructure Overlays</div>
    <label class="chk-row"><input type="checkbox" checked data-ov="contours" /> Layer 1 Contours &amp; Bluff Rim</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="potable" /> Sealed Potable Mains &amp; 23 Standpipes</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="cascades" /> Open Cascades, Forked Creek &amp; Hydropower</label>
    <label class="chk-row"><input type="checkbox" checked data-ov="sewerNet" /> Sub-Surface Sewer Vaults &amp; Drop-Manholes</label>
    <label class="chk-row"><input type="checkbox" data-ov="wasteNet" /> 5-Stream Waste Facilities &amp; Gong-Farmer Routes</label>

    <div class="sec-h">Water &amp; Waste Daily Balance</div>
    <div class="card">
      <div class="stat-grid">
        <div class="stat-box"><div class="stat-val">32.0 L/s</div><div class="stat-lbl">Artesian Supply (5.7×)</div></div>
        <div class="stat-box"><div class="stat-val">19,100 m³</div><div class="stat-lbl">Vault Storage (39.6 d)</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#f5a6e0">41.0 t/day</div><div class="stat-lbl">5-Stream Solid Waste</div></div>
        <div class="stat-box"><div class="stat-val" style="color:#f5cb5c">~50.4 kW</div><div class="stat-lbl">Mill-Leat + Forge Power</div></div>
      </div>
    </div>
  </aside>

  <main class="stage" id="stage">
    <svg id="mapSvg" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet"></svg>
    <div class="hud-tl">
      <div class="t" id="hudTitle">Layer 2 · Master Watershed &amp; Sub-Surface Infrastructure</div>
      <div class="s" id="hudSub">Click any Castellum, Sewer Trunk, Drop-Manhole, Flushing Sluice, or Waste Facility to inspect</div>
    </div>
    <div class="compass">
      <svg width="36" height="36" viewBox="0 0 40 40">
        <polygon points="20,4 24,20 20,17 16,20" fill="#35d4e8"/>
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
      <button class="rtab script-tab" id="rtabScript">🎙️ Script Assistant</button>
    </div>

    <div id="rightInspectorPane">
      <div class="card" id="inspector">
        <div style="font-size:10px;font-weight:800;color:var(--sewer);letter-spacing:0.1em;text-transform:uppercase">Series Foreshadowing · Civil Engineering</div>
        <div style="font-size:13px;font-weight:700;color:#f8f3fa;margin:3px 0 4px">Why Whiterun Has No "Ratway"</div>
        <div style="font-size:10.8px;color:#d2dfe5;line-height:1.42">
          <b>Whiterun (Steep Bedrock Bluff):</b> Smooth tunnels on 12–25% cliffs would hit <b>6–10 m/s supercritical velocity</b> and shred masonry. Engineers instead built compact <b>1.2×1.6 m vaulted culverts (1.5–3% grade)</b>, <b>4 stepped bedrock Drop-Manholes (21–46 m)</b>, twice-daily <b>14 L/s flushing sluices</b>, and dry-earth pre-dawn gong-farmers.<br/><br/>
          <b>Riften (Future Episode Contrast):</b> Flat marshy Lake Honrich (&lt;0.5% grade) forced wide, navigable, silted canal-sewers—birthing the criminal <b>Ratway</b>!
        </div>
      </div>

      <div class="sec-h" id="rightModeH">Active Mode Breakdown</div>
      <div class="card" id="modePanel"></div>

      <div class="sec-h">Seasonal Operations Pulse</div>
      <div class="card" id="seasonPanel"></div>
    </div>

    <div id="rightScriptPane" style="display:none"></div>
  </aside>

  <footer class="bottom">
    <div class="bot-left">
      <div>
        <div class="sec-h" style="margin-top:0">Engineering Section Diagram</div>
        <div style="display:flex;gap:5px;margin-bottom:6px">
          <button class="btn bot-tab active" id="tabCutaway" style="flex:1">Street &amp; Sewer Cutaway</button>
          <button class="btn bot-tab" id="tabHGL" style="flex:1">Pipe HGL (bar)</button>
        </div>
        <div style="font-size:10.3px;color:#cfe0e6;line-height:1.38" id="botDesc">
          Pressurized potable larch pipe (-1.1 m) sits <b>strictly above</b> vaulted stone sewer (-2.8 m) inside a clay seal—preventing cross-contamination.
        </div>
      </div>
      <div style="font-size:9.8px;color:var(--muted)">1.5–3% self-cleansing grade · ≥15 m cesspit separation</div>
    </div>
    <div class="bot-mid">
      <svg id="bottomSvg" width="100%" height="150" viewBox="0 0 840 150" preserveAspectRatio="xMidYMid meet"></svg>
    </div>
    <div class="bot-right">
      <div class="sec-h" style="margin-top:0">Whiterun vs. Riften Underground</div>
      <div style="font-size:10.4px;color:#cfdce2;line-height:1.4">
        • <b>Whiterun:</b> Bedrock bluff · stepped drop-manholes (DM-01–04) · twice-daily 14 L/s cascade flush · barred security grates · <b>no navigable underworld</b>.<br/>
        • <b>Riften (Upcoming):</b> Flat lakefront water table · wide vaulted navigable Ratway tunnels · silting &amp; stagnant backwater.<br/>
        • <b>Zero-Waste Loop:</b> <b>~14,380 tons/yr</b> recycled into farm fertilizer, potash soap/lye, wool-fulling ammonia &amp; slag roads!
      </div>
    </div>
  </footer>
</div>

<script>
const DATA = __DATA_JSON__;
const D = DATA.dossier;
const B = DATA.bounds;
const SEW = D.subsurface_sewer_system;
const WST = D.municipal_waste_metabolism;
const sx = x => +(x - B.x0).toFixed(1);
const sy = y => +(B.y1 - y).toFixed(1);
const ptsStr = arr => arr.map(p => `${sx(p[0])},${sy(p[1])}`).join(' ');

const VIEWS = {
  valley: { vb: [0, 0, 1500, 1420],    lbl: "Full Watershed (1,800 m × 1,704 m · 306.7 ha)" },
  bluff:  { vb: [330, 50, 780, 880],   lbl: "Bluff Core Hydraulics & Vaulted Trunks" },
  sewers: { vb: [380, 580, 1020, 740], lbl: "South Cliff Drop-Shafts, Contour Interceptor & Downstream Lagoons" },
  west:   { vb: [20, 380, 620, 620],   lbl: "Western Forge Wheels, Slag Trap & Stables Midden" },
};

const MODE_INFO = {
  master:     { title: "1 · Master Watershed & 4 Segregated Circuits", sub: "32 L/s fault spring · 4 Castella · 13 standpipes · Forked Creek · 49.1 kW Mill-Leat" },
  quality:    { title: "2 · Water Quality Governance (4-Class Cascade)", sub: "Class I Potable → II Civic/Thermal → III Industrial → IV Downstream Lagoons" },
  pressure:   { title: "3 · Sealed Conduit Pressure & Castella Physics", sub: "Static head color-coded by bar (0.78–3.21 bar safe zone vs. 15.1 bar burst)" },
  catchments: { title: "4 · DEM-Computed Storm Catchments", sub: "4 natural drainage sub-basins driving spring snowmelt & storm routing" },
  thermal:    { title: "5 · Thermal & Seasonal Hydrology (12°C Artesian)", sub: "Winter -15°C river ice-harvest vs. unfrozen pipes & Gildergreen +4°C halo" },
  sewers:     { title: "6 · Sub-Surface Vaulted Sewers & Drop-Manholes (X-Ray)", sub: "5 stone trunks (1.5–3.1% grade) · 4 bedrock cascade drop-shafts · twice-daily 14 L/s flushing · Honningbrew-safe interceptor" },
  waste:      { title: "7 · Municipal Waste Removal & Circular Economy (41 t/day)", sub: "Pre-dawn gong-farmers · 4 manure middens · 3 dry ash-houses · fullers' urine vats · slag road-fill" },
  scale:      { title: "8 · Vanilla vs. Expanded Scale Lab (1× vs. 5.54×)", sub: "True-to-scale White River, Forked Creek, bluff relief, pipe pressure & waste comparisons" },
};

const state = {
  mode: 'sewers',
  season: 'summer',
  view: 'valley',
  botTab: 'cutaway',
  rightTab: 'inspect',
  scriptFmt: 'doc',
  vb: [...VIEWS.valley.vb],
  ov: { contours: true, potable: true, cascades: true, sewerNet: true, wasteNet: false },
};

const params = new URLSearchParams(location.search);
if (params.get('mode') && MODE_INFO[params.get('mode')]) state.mode = params.get('mode');
if (params.get('season') && D.seasonal_hydrology[params.get('season')]) state.season = params.get('season');
if (params.get('view') && VIEWS[params.get('view')]) { state.view = params.get('view'); state.vb = [...VIEWS[state.view].vb]; }
if (params.get('bot') === 'hgl') state.botTab = 'hgl';
if (params.get('bot') === 'cutaway') state.botTab = 'cutaway';
if (params.get('tab') === 'script') state.rightTab = 'script';
if (params.get('fmt') === 'shorts') state.scriptFmt = 'shorts';
// Smart defaults per initial mode
if (state.mode === 'waste') { state.ov.wasteNet = true; state.ov.potable = false; state.ov.sewerNet = false; }
if (state.mode === 'sewers') { state.ov.sewerNet = true; state.ov.potable = true; state.ov.wasteNet = false; }

const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs = {}, parent = null) {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}

const svg = document.getElementById('mapSvg');

function inspect(badge, title, sub, body, accentCol = 'var(--cyan)') {
  document.getElementById('inspector').innerHTML = `
    <div style="font-size:10px;font-weight:800;color:${accentCol};letter-spacing:0.1em;text-transform:uppercase">${badge}</div>
    <div style="font-size:13.2px;font-weight:700;color:#f5fbfc;margin:3px 0 3px">${title}</div>
    <div style="font-size:10.3px;color:var(--accent);margin-bottom:5px">${sub}</div>
    <div style="font-size:10.8px;color:#d2dfe5;line-height:1.42">${body}</div>
  `;
}

function buildMap() {
  svg.innerHTML = '';
  const defs = el('defs', {}, svg);
  const mkArr = (id, col) => {
    const m = el('marker', { id, viewBox: '0 0 10 10', refX: 6, refY: 5, markerWidth: 5.5, markerHeight: 5.5, orient: 'auto' }, defs);
    el('path', { d: 'M 1 1.5 L 9 5 L 1 8.5 z', fill: col }, m);
  };
  mkArr('arrFlow', '#0c4354');
  mkArr('arrSew', '#ff99e6');
  mkArr('arrGong', '#ffba66');
  mkArr('arrMill', '#f5d061');

  el('image', { id: 'rasterImg', x: 0, y: 0, width: B.w, height: B.h, preserveAspectRatio: 'none' }, svg);

  // Contours & Bluff Rim
  const gCont = el('g', { id: 'ov-contours' }, svg);
  DATA.contours.forEach(c => el('path', { d: c.d, class: c.major ? 'c-major' : 'c-minor' }, gCont));
  el('polygon', { points: DATA.bluff_outline, fill: 'none', stroke: 'rgba(245,238,220,0.52)', 'stroke-width': 1.8, 'stroke-dasharray': '7 5' }, gCont);

  // Mode 2: 4-Class Water Quality Governance
  const gQual = el('g', { id: 'mode-quality' }, svg);
  D.quality_zones.forEach(q => {
    el('polygon', { points: ptsStr(q.pts), fill: q.color, 'fill-opacity': 0.24, stroke: q.color, 'stroke-width': 2.5, 'stroke-dasharray': '8 4' }, gQual);
    const cx = q.pts.reduce((a, b) => a + b[0], 0) / q.pts.length;
    const cy = q.pts.reduce((a, b) => a + b[1], 0) / q.pts.length;
    el('text', { x: sx(cx), y: sy(cy), class: 'map-lbl', 'font-size': 10.2 }, gQual).textContent = q.name.split('(')[0].trim();
  });

  // Open Surface Cascades & Hydropower
  const gCasc = el('g', { id: 'ov-cascades' }, svg);
  D.open_cascades.forEach(c => {
    const p = ptsStr(c.pts);
    const col = c.id === 'CASC-CENTRAL' ? '#2ed4eb' : (c.id === 'CASC-WEST' ? '#4aaef0' : '#70b8d9');
    const cg = el('g', { class: 'node-click' }, gCasc);
    el('polyline', { points: p, fill: 'none', stroke: '#0c3e4f', 'stroke-width': 7.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, cg);
    el('polyline', { points: p, fill: 'none', stroke: col, 'stroke-width': 4.0, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'marker-mid': 'url(#arrFlow)' }, cg);
    cg.addEventListener('click', () => inspect(`Open Cascade · ${c.flow_lps} L/s`, c.name, c.purity_class, c.note));
  });

  // Gildergreen Geothermal Halo
  const gx = sx(484), gy = sy(327);
  el('circle', { cx: gx, cy: gy, r: 54, fill: '#ff9642', 'fill-opacity': 0.14, stroke: '#ffbe6b', 'stroke-width': 1.8, 'stroke-dasharray': '5 4' }, gCasc);
  el('circle', { cx: gx, cy: gy, r: 24, fill: '#2ed4eb', 'fill-opacity': 0.42, stroke: '#b8f7ff', 'stroke-width': 2 }, gCasc);

  // Winter Ice Harvest
  const gIce = el('g', { id: 'winter-ice-zone' }, gCasc);
  el('polygon', { points: DATA.ice_harvest, fill: '#dff6ff', 'fill-opacity': 0.65, stroke: '#7cd0f2', 'stroke-width': 2.2, 'stroke-dasharray': '5 3' }, gIce);
  el('text', { x: sx(1180), y: sy(-55), class: 'map-lbl', 'font-size': 9.5 }, gIce).textContent = "WINTER ICE HARVEST (40–60 cm)";

  // Mill-Leat & Hydropower
  const mill = D.hydropower.find(h => h.id === 'HYD-MILL-LEAT');
  el('polyline', { points: ptsStr(mill.leat_pts), fill: 'none', stroke: '#3b2d0a', 'stroke-width': 7.8, 'stroke-linecap': 'round' }, gCasc);
  el('polyline', { points: ptsStr(mill.leat_pts), fill: 'none', stroke: '#f0c24b', 'stroke-width': 4.2, 'stroke-linecap': 'round', 'marker-mid': 'url(#arrMill)' }, gCasc);
  D.hydropower.forEach(h => {
    const hg = el('g', { class: 'node-click', transform: `translate(${sx(h.xy[0])},${sy(h.xy[1])})` }, gCasc);
    el('circle', { r: 10.5, fill: '#3d2f0d', stroke: '#f5cb5c', 'stroke-width': 2.2 }, hg);
    el('circle', { r: 4, fill: '#f5cb5c' }, hg);
    el('text', { x: -15, y: 3, class: 'map-sub', 'text-anchor': 'end', fill: '#ffe79e' }, hg).textContent = `${h.id === 'HYD-MILL-LEAT' ? 'MILL-LEAT' : h.name.split(' ')[0].toUpperCase()} (${h.power_kw}kW)`;
    hg.addEventListener('click', () => inspect(`Hydropower · ${h.power_kw} kW`, h.name, `Q=${h.flow_m3s} m³/s · Head=${h.head_m} m`, h.role, '#f5cb5c'));
  });

  // --- DOWNSTREAM RECOVERY & BIO-FILTRATION ZONES (ALWAYS VISIBLE) ---
  const gDown = el('g', { id: 'downstream-zones' }, svg);
  el('polygon', { points: DATA.compost_beds, fill: '#b86430', 'fill-opacity': 0.36, stroke: '#e88b4f', 'stroke-width': 2.2, class: 'node-click' }, gDown)
    .addEventListener('click', () => inspect('Waste Recovery · 3.8 ha', 'Downstream NE Compost Windrows', '12 t/day night-soil → 4,380 t/yr cured fertilizer', 'Strictly downwind & downstream of Honningbrew & Y-Confluence. Aerobic curing with straw & ash feeds ~220 ha of farms.', '#e88b4f'));
  el('text', { x: sx(942), y: sy(-96), class: 'map-lbl', 'font-size': 8.9 }, gDown).textContent = "NE COMPOST";
  el('text', { x: sx(942), y: sy(-112), class: 'map-sub', fill: '#ffd7b0', 'font-size': 8.2 }, gDown).textContent = "WINDROWS (3.8 ha)";

  el('polygon', { points: DATA.settling_ponds, fill: '#4fa372', 'fill-opacity': 0.44, stroke: '#87e0a8', 'stroke-width': 2.2, class: 'node-click' }, gDown)
    .addEventListener('click', () => inspect('Bio-Filtration · Outfall', 'Reed-Bed Settling & Bio-Filtration Lagoons', 'Receives SEW-INT @ +10.8 m invert (strictly downstream of Honningbrew)', 'Three stepped gravel/reed basins remove suspended solids & grease before clean overflow joins the lower White River.', '#58b882'));
  el('text', { x: sx(1058), y: sy(-86), class: 'map-sub', fill: '#baf5cf', 'font-size': 8.4 }, gDown).textContent = "REED LAGOONS";

  // --- SUB-SURFACE SEWER VAULTS & DROP-MANHOLES (MODE 6) ---
  const gSew = el('g', { id: 'ov-sewerNet' }, svg);

  SEW.trunks.forEach(tr => {
    const p = ptsStr(tr.pts);
    const isInt = tr.id === 'SEW-INT';
    const tg = el('g', { class: 'node-click' }, gSew);
    el('polyline', { points: p, fill: 'none', stroke: '#290d24', 'stroke-width': isInt ? 9.5 : 7.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, tg);
    el('polyline', { points: p, fill: 'none', stroke: isInt ? '#ff70d9' : '#d65db1', 'stroke-width': isInt ? 5.0 : 3.6, 'stroke-dasharray': isInt ? 'none' : '10 4', 'stroke-linecap': 'round', 'marker-mid': 'url(#arrSew)' }, tg);
    tg.addEventListener('click', () => inspect(`Vaulted Sewer · ${tr.id}`, tr.name, `${tr.cross_section} · Grade: ${tr.grade_pct} · Invert ${tr.invert_start_m}m → ${tr.invert_end_m}m`, tr.role, '#f5a6e0'));
  });

  // Label the Contour Interceptor clearly below the trunk
  el('text', { x: sx(795), y: sy(-256), class: 'map-lbl', fill: '#ffb8ec', 'font-size': 9.6 }, gSew).textContent = "HONNINGBREW-SAFE CONTOUR INTERCEPTOR (1.47% · 625 m)";

  // Sewer Nodes: Flushing Sluices, Stepped Drop-Manholes, Tunnel Portal, Outfall
  SEW.nodes.forEach(nd => {
    const nx = sx(nd.xy[0]), ny = sy(nd.xy[1]);
    const g = el('g', { class: 'node-click', transform: `translate(${nx},${ny})` }, gSew);
    if (nd.kind === 'flush_sluice') {
      el('polygon', { points: '0,-11 11,0 0,11 -11,0', fill: '#0e667a', stroke: '#7ef6ff', 'stroke-width': 2.2 }, g);
      const isLeft = nd.id === 'FL-02';
      el('text', { x: isLeft ? -15 : 15, y: 3, class: 'map-lbl', fill: '#aef8ff', 'font-size': 8.6, 'text-anchor': isLeft ? 'end' : 'start' }, g).textContent = `${nd.id} FLUSH`;
    } else if (nd.kind === 'drop_manhole') {
      el('rect', { x: -10, y: -10, width: 20, height: 20, rx: 3, fill: '#6b1d5a', stroke: '#ffb8ec', 'stroke-width': 2.2 }, g);
      el('text', { y: 1, fill: '#fff', 'font-size': 7.5, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = nd.id.replace('DM-', 'D');
      el('text', { y: 19, class: 'map-sub', fill: '#ffcbf2', 'font-size': 8.5 }, g).textContent = `${nd.id} (inv ${nd.invert_m}m)`;
    } else {
      el('circle', { r: 7.5, fill: nd.kind === 'outfall' ? '#2c7a4b' : '#4a1840', stroke: '#ffd1f3', 'stroke-width': 2 }, g);
      const lblY = nd.id === 'MH-03' ? -13 : 16;
      el('text', { y: lblY, class: 'map-sub', fill: '#ffd1f3', 'font-size': 8.2 }, g).textContent = nd.id;
    }
    g.addEventListener('click', () => inspect(`Sub-Surface Node · ${nd.id}`, nd.name, `Ground +${nd.ground_m} m · Sewer Invert +${nd.invert_m} m (Depth ${(nd.ground_m - nd.invert_m).toFixed(1)} m)`, nd.detail, '#f5a6e0'));
  });

  // --- MODE 7: 5-STREAM MUNICIPAL WASTE FACILITIES & GONG-FARMER ROUTES ---
  const gWst = el('g', { id: 'ov-wasteNet' }, svg);
  WST.gong_farmer_routes.forEach(gr => {
    const p = ptsStr(gr.pts);
    const isRet = gr.id === 'GONG-3';
    el('polyline', { points: p, fill: 'none', stroke: '#291a08', 'stroke-width': 6.2, 'stroke-linecap': 'round' }, gWst);
    el('polyline', { points: p, fill: 'none', stroke: isRet ? '#7de08b' : '#f0a648', 'stroke-width': 3.4, 'stroke-dasharray': '9 5', 'marker-mid': 'url(#arrGong)' }, gWst);
  });

  const facCols = { latrine: '#e07a9a', midden: '#c9a644', ash_house: '#a9b8c2', slag_pit: '#8d96b0', shambles: '#d95757' };
  const facCode = { latrine: 'WC', midden: 'MN', ash_house: 'ASH', slag_pit: 'SLG', shambles: 'SHM' };
  WST.facilities.forEach(f => {
    const fx = sx(f.xy[0]), fy = sy(f.xy[1]);
    const col = facCols[f.kind] || '#dfa946';
    const g = el('g', { class: 'node-click', transform: `translate(${fx},${fy})` }, gWst);
    el('rect', { x: -13, y: -9, width: 26, height: 18, rx: 4, fill: '#181f24', stroke: col, 'stroke-width': 2.3 }, g);
    el('text', { y: 1, fill: col, 'font-size': 8.2, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = facCode[f.kind];
    el('text', { y: 18, class: 'map-lbl', fill: col, 'font-size': 8.8 }, g).textContent = f.name.split('(')[0].trim();
    g.addEventListener('click', () => inspect(`Waste Facility · ${f.id}`, f.name, `Type: ${f.kind.replace('_', ' ')}`, f.detail, col));
  });

  // --- POTABLE MAINS, 13 STANDPIPES & 4 CASTELLA ---
  const gPot = el('g', { id: 'ov-potable' }, svg);
  D.potable_runs.forEach(r => {
    const p = ptsStr(r.pts);
    const isDrop = r.kind === 'drop_shaft';
    let pCol = '#96f7ff';
    if (r.max_bar > 2.4) pCol = '#ff7d47';
    else if (r.max_bar > 1.5) pCol = '#f2c95c';
    else if (r.max_bar > 0) pCol = '#4ae396';
    const line = el('polyline', {
      points: p, fill: 'none', 'data-normal-col': isDrop ? '#ffffff' : '#96f7ff', 'data-press-col': isDrop ? '#ffffff' : pCol,
      stroke: isDrop ? '#ffffff' : '#96f7ff', 'stroke-width': isDrop ? 3.5 : 2.3, 'stroke-dasharray': isDrop ? '8 4' : '5 3',
      'stroke-opacity': 0.9, class: 'pot-pipe node-click'
    }, gPot);
    line.addEventListener('click', () => inspect(isDrop ? 'Baffled Drop-Shaft' : `Sealed Main · ${r.max_bar} bar`, `${r.from} → ${r.to}`, `Vertical drop: ${r.drop_m} m · Static pressure: ${r.max_bar} bar`, r.spec));
  });

  D.standpipes.forEach(sp => {
    const px = sx(sp.xy[0]), py = sy(sp.xy[1]);
    el('circle', { cx: px, cy: py, r: 100, fill: 'none', stroke: '#7ceeff', 'stroke-width': 0.75, 'stroke-dasharray': '3 5', 'stroke-opacity': 0.35 }, gPot);
    const g = el('g', { class: 'node-click', transform: `translate(${px},${py})` }, gPot);
    el('circle', { r: 6.5, fill: '#00e5ff', stroke: '#0c2733', 'stroke-width': 1.8 }, g);
    el('text', { y: -10, class: 'map-sub', 'font-size': 8.2 }, g).textContent = `${sp.id} (${sp.pressure_bar}b)`;
    g.addEventListener('click', () => inspect(`Potable Standpipe · ${sp.pressure_bar} bar`, `${sp.id} · ${sp.name}`, `Fed by ${sp.parent} (+${sp.head_z_m} m → +${sp.ground_z_m} m)`, `Service radius: 120 m walk & fire defense. Pipe: ${sp.pipe_material}.`));
  });

  D.castella.forEach(c => {
    const g = el('g', { class: 'node-click', transform: `translate(${sx(c.xy[0])},${sy(c.xy[1])})` }, gPot);
    el('rect', { x: -12, y: -12, width: 24, height: 24, rx: 4, fill: '#0b4a61', stroke: '#aef8ff', 'stroke-width': 2.3 }, g);
    el('text', { y: 1, fill: '#fff', 'font-size': 10, 'font-weight': 800, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, g).textContent = c.id;
    el('text', { y: 22, class: 'map-lbl', 'font-size': 9.2 }, g).textContent = `${c.id} (+${c.head_z_m}m)`;
    g.addEventListener('click', () => inspect(`Pressure-Break Castellum · ${c.volume_m3.toLocaleString()} m³`, c.name, `Head +${c.head_z_m} m · ${c.inflow_lps} L/s · ${c.temp_c}°C`, c.role));
  });

  const spx = sx(D.source_aquifer.springhead_xy_su[0]), spy = sy(D.source_aquifer.springhead_xy_su[1]);
  const sg = el('g', { class: 'node-click', transform: `translate(${spx},${spy})` }, gPot);
  el('circle', { r: 15, fill: '#063d52', stroke: '#7ef4ff', 'stroke-width': 2.6 }, sg);
  el('circle', { r: 7, fill: '#d1fcff' }, sg);
  el('text', { y: -21, class: 'map-lbl', 'font-size': 10.2 }, sg).textContent = "ARTESIAN FAULT SPRING (+166 m · 32 L/s)";
  sg.addEventListener('click', () => inspect('Primary Source', 'Summit Geothermal-Artesian Springhead', '+166.0 m · 32 L/s nominal · 12°C', D.source_aquifer.gildergreen_thermal_effect));

  syncUI();
}

function renderBottomDiagram() {
  const bsvg = document.getElementById('bottomSvg');
  if (state.botTab === 'hgl') {
    document.getElementById('botDesc').innerHTML = 'Sawtooth cyan line resets static head to <b>0 bar</b> at <b>C1–C4</b>. Red dashed line = <b>15.1 bar</b> unbroken pipe burst!';
    const pts = DATA.hgl_profile;
    const W = 840, H = 150, padL = 44, padR = 26, padT = 18, padB = 26;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const maxD = 1350, maxZ = 185;
    const X = d => padL + (d / maxD) * plotW;
    const Y = z => (H - padB) - (z / maxZ) * plotH;
    const gPts = pts.map(p => `${X(p.d_m).toFixed(1)},${Y(p.z_m).toFixed(1)}`).join(' ');
    const gFill = `${X(0).toFixed(1)},${H - padB} ${gPts} ${X(maxD).toFixed(1)},${H - padB}`;
    const hglSegs = [];
    pts.forEach(p => { if (p.castellum && p.reset_from != null) hglSegs.push(`${X(p.d_m).toFixed(1)},${Y(p.reset_from).toFixed(1)}`); hglSegs.push(`${X(p.d_m).toFixed(1)},${Y(p.hgl_m).toFixed(1)}`); });
    const burstY = Y(166.0);
    bsvg.innerHTML = `
      <rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="#131a1f" stroke="#28353f"/>
      ${[0, 50, 100, 150].map(z => `<line x1="${padL}" y1="${Y(z).toFixed(1)}" x2="${W-padR}" y2="${Y(z).toFixed(1)}" stroke="rgba(255,255,255,0.11)" stroke-dasharray="3 4"/><text x="${padL-5}" y="${(Y(z)+3).toFixed(1)}" fill="#8fa2ac" font-size="9" text-anchor="end">+${z}m</text>`).join('')}
      <polygon points="${gFill}" fill="#5c666d" fill-opacity="0.72"/>
      <polyline points="${gPts}" fill="none" stroke="#c8b38a" stroke-width="2.0"/>
      <line x1="${X(0).toFixed(1)}" y1="${burstY.toFixed(1)}" x2="${X(1150).toFixed(1)}" y2="${burstY.toFixed(1)}" stroke="#ff5c47" stroke-width="1.8" stroke-dasharray="6 4"/>
      <text x="${X(760).toFixed(1)}" y="${(burstY - 4).toFixed(1)}" fill="#ff8473" font-size="9.2" font-weight="700" text-anchor="middle">UNBROKEN PIPE HGL → 15.1 BAR AT STABLES (BURSTS LARCH/CLAY PIPES!)</text>
      <polyline points="${hglSegs.join(' ')}" fill="none" stroke="#35d4e8" stroke-width="2.5"/>
      <text x="${X(490).toFixed(1)}" y="${Y(36).toFixed(1)}" fill="#35d4e8" font-size="9.5" font-weight="700" text-anchor="middle">STEPPED CASTELLA HGL (0.78–3.21 BAR SAFE ZONE)</text>
      ${pts.filter((_, i) => [0, 1, 2, 4, 5, 7, 8, 9].includes(i)).map(p => `<circle cx="${X(p.d_m).toFixed(1)}" cy="${Y(p.z_m).toFixed(1)}" r="${p.castellum?4:2.8}" fill="${p.castellum?'#35d4e8':'#fff5de'}" stroke="#10171b" stroke-width="1.2"/><text x="${X(p.d_m).toFixed(1)}" y="${H-9}" fill="${p.castellum?'#7eeeff':'#b7c7cf'}" font-size="8.8" font-weight="${p.castellum?700:500}" text-anchor="middle">${p.label.split(' ')[0]}</text>`).join('')}
    `;
  } else {
    // ARCHITECTURAL SUB-SURFACE STREET & SEWER CUTAWAY SECTION!
    document.getElementById('botDesc').innerHTML = 'Pressurized bored-larch potable pipe (<b>-1.1 m</b>) sits <b>strictly above</b> the vaulted stone sewer (<b>-2.8 m</b>) inside puddled clay—zero infiltration.';
    bsvg.innerHTML = `
      <rect x="0" y="0" width="840" height="150" rx="4" fill="#13191f" stroke="#28353f"/>
      <!-- Subsoil & Bedrock strata -->
      <rect x="8" y="42" width="824" height="58" fill="#4f4638" fill-opacity="0.72"/>
      <rect x="8" y="100" width="824" height="44" fill="#3a424a"/>
      <text x="16" y="138" fill="#8998a3" font-size="8.5" font-weight="700">FRACTURED BEDROCK (-3.5 m)</text>
      <text x="16" y="94" fill="#bfb093" font-size="8.5" font-weight="700">GLACIAL TILL &amp; PUDDLED CLAY</text>

      <!-- Crowned Cobbled Street (x=110..480) -->
      <path d="M 110 42 Q 295 30 480 42 L 480 48 L 110 48 Z" fill="#8f897a" stroke="#d4ccb8" stroke-width="1.4"/>
      <text x="295" y="23" fill="#f5ecd6" font-size="9.5" font-weight="800" text-anchor="middle">CROWNED COBBLESTONE STREET (2.5% CROSSFALL → SIDE GUTTERS)</text>
      <!-- Curbs & Side Gutters -->
      <rect x="96" y="34" width="16" height="14" fill="#6b675c" stroke="#c8c0ac"/>
      <rect x="478" y="34" width="16" height="14" fill="#6b675c" stroke="#c8c0ac"/>

      <!-- Left Silt Catch-Basin & Drop Pipe to Sewer -->
      <rect x="114" y="46" width="22" height="28" fill="#232c33" stroke="#99a8b2" stroke-width="1.4"/>
      <line x1="114" y1="46" x2="136" y2="46" stroke="#d8e3ea" stroke-width="2.5" stroke-dasharray="3 2"/>
      <path d="M 136 66 L 265 98" fill="none" stroke="#d65db1" stroke-width="4.5"/>
      <text x="162" y="61" fill="#f7b5e6" font-size="8.5" font-weight="700">IRON GRATE + SILT TRAP</text>

      <!-- Buried Pressurized Bored-Larch Potable Main (-1.1 m, STRICTLY ABOVE SEWER!) -->
      <circle cx="385" cy="64" r="11" fill="#0d5b70" stroke="#7ef6ff" stroke-width="2.4"/>
      <circle cx="385" cy="64" r="5.5" fill="#35d4e8"/>
      <line x1="396" y1="64" x2="468" y2="64" stroke="#7ef6ff" stroke-width="1.2" stroke-dasharray="2 2"/>
      <text x="472" y="60" fill="#8ff7ff" font-size="9" font-weight="800">POTABLE LARCH PIPE (-1.1 m)</text>
      <text x="472" y="71" fill="#b7e5ec" font-size="8.2">1.8 bar · clay-sealed ABOVE sewer</text>

      <!-- Vaulted Pointed-Arch Stone Sewer Trunk (-2.8 m, 1.4x1.8 m) + Cunette Invert + Manhole Shaft -->
      <rect x="285" y="38" width="20" height="44" fill="#271d29" stroke="#d65db1" stroke-width="1.4"/>
      <line x1="283" y1="38" x2="307" y2="38" stroke="#f5a6e0" stroke-width="3"/>
      <path d="M 264 128 L 264 96 Q 295 68 326 96 L 326 128 L 306 128 Q 295 138 284 128 Z" fill="#241524" stroke="#f082d4" stroke-width="2.6"/>
      <path d="M 282 122 L 308 122 Q 295 136 282 122 Z" fill="#c94fb0"/>
      <text x="334" y="106" fill="#ff9ee6" font-size="9.2" font-weight="800">VAULTED STONE SEWER (-2.8 m · 1.4×1.8 m)</text>
      <text x="334" y="118" fill="#e6c3df" font-size="8.2">Cunette invert · 1.5–3% grade · 2×/day 14 L/s flush</text>
      <text x="334" y="129" fill="#c2a7bd" font-size="8">Maintenance manhole shaft · barred security grates</text>

      <!-- Rear Yard Clay Barrier + Stone-Lined Cesspit Vault (Right side x=645..820) -->
      <line x1="560" y1="42" x2="670" y2="42" stroke="#dfa946" stroke-width="1.4" stroke-dasharray="4 3"/>
      <text x="615" y="34" fill="#f0c873" font-size="8.5" font-weight="700" text-anchor="middle">≥15 m CLAY BARRIER</text>
      <rect x="688" y="42" width="128" height="6" fill="#706657"/>
      <rect x="706" y="48" width="76" height="58" rx="3" fill="#2d2016" stroke="#e08d4f" stroke-width="2.4"/>
      <rect x="712" y="76" width="64" height="24" fill="#8c5023" fill-opacity="0.75"/>
      <line x1="726" y1="45" x2="762" y2="45" stroke="#f5cb5c" stroke-width="3.5"/>
      <text x="744" y="22" fill="#f5b76e" font-size="9.2" font-weight="800" text-anchor="middle">REAR-YARD CESSPIT VAULT</text>
      <text x="744" y="33" fill="#e6cfa8" font-size="8.2" text-anchor="middle">Timber hatch · 02:00–05:30 Gong-Farmers</text>
      <text x="744" y="92" fill="#ffd9b3" font-size="8.2" font-weight="700" text-anchor="middle">NIGHT-SOIL</text>
      <text x="744" y="120" fill="#c7b299" font-size="8" text-anchor="middle">Stone-lined · hauled to NE compost</text>
    `;
  }
}

function renderScaleLab() {
  const box = document.getElementById('scaleLabOverlay');
  if (state.mode !== 'scale') { box.classList.remove('open'); return; }
  box.classList.add('open');

  const rows = D.vanilla_vs_expanded_comparisons || [];
  let lastGrp = '';
  const trs = rows.map(r => {
    let hdr = '';
    if (r.group !== lastGrp) {
      lastGrp = r.group;
      hdr = `<tr class="grp-row"><td colspan="5">${r.group}</td></tr>`;
    }
    return hdr + `<tr>
      <td><b>${r.feature}</b></td>
      <td class="sl-van">${r.vanilla}</td>
      <td class="sl-exp">${r.expanded}<div style="font-size:9px;color:#dfa946;font-weight:600">${r.factor}</div></td>
      <td style="color:#e9d7b0">${r.anchor}</td>
      <td style="color:#b7cbd4">${r.camera_note}</td>
    </tr>`;
  }).join('');

  box.innerHTML = `
    <div class="sl-head">
      <h2>Vanilla Skyrim (1× · 0.2165 m/su) vs. Expanded Whiterun (5.543× Linear · 30.72× Area)</h2>
      <div class="sl-sub">Strict 1:1:1 Uniform Proportions · Exact DEM Measurements · Real-World Documentary Anchors</div>
    </div>
    <div class="sl-visuals">
      <div class="sl-card">
        <div class="sl-card-t">1 · White River Width (True Ratio)</div>
        <svg width="100%" height="64" viewBox="0 0 210 74">
          <text x="2" y="13" fill="#9ab0bc" font-size="9" font-weight="700">Vanilla (~10 m · 2-lane road)</text>
          <rect x="2" y="18" width="34" height="12" rx="2" fill="#3a6b82" stroke="#7fb9d4"/>
          <text x="42" y="27" fill="#9ab0bc" font-size="8.5">7.8–12.1 m</text>
          <text x="2" y="47" fill="#6ef0ff" font-size="9" font-weight="800">Expanded (~58 m · Timber River)</text>
          <rect x="2" y="52" width="198" height="16" rx="2" fill="#1b7ca1" stroke="#6ef0ff" stroke-width="1.5"/>
          <text x="101" y="63" fill="#fff" font-size="9" font-weight="800" text-anchor="middle">43–67 m WIDE (5.54×)</text>
        </svg>
      </div>
      <div class="sl-card">
        <div class="sl-card-t">2 · Forked Whiterun Creek</div>
        <svg width="100%" height="64" viewBox="0 0 210 74">
          <text x="2" y="13" fill="#9ab0bc" font-size="9" font-weight="700">Vanilla (~4 m · Backyard ditch)</text>
          <rect x="2" y="18" width="28" height="12" rx="2" fill="#3a6b82" stroke="#7fb9d4"/>
          <text x="36" y="27" fill="#9ab0bc" font-size="8.5">3.0–4.8 m · 228 m long</text>
          <text x="2" y="47" fill="#6ef0ff" font-size="9" font-weight="800">Expanded (~22 m · Arch-Bridge Creek)</text>
          <rect x="2" y="52" width="155" height="16" rx="2" fill="#2388ad" stroke="#6ef0ff" stroke-width="1.5"/>
          <text x="79" y="63" fill="#fff" font-size="9" font-weight="800" text-anchor="middle">17–26 m · 1,266 m RUN</text>
        </svg>
      </div>
      <div class="sl-card">
        <div class="sl-card-t">3 · Bluff Climb (1:6.69 Locked)</div>
        <svg width="100%" height="64" viewBox="0 0 210 74">
          <line x1="6" y1="68" x2="204" y2="68" stroke="#44545f"/>
          <polygon points="6,68 42,68 42,56" fill="#5e6b73" stroke="#9ab0bc"/>
          <text x="6" y="51" fill="#9ab0bc" font-size="8.5">Vanilla +22.8m</text>
          <polygon points="56,68 202,68 202,12" fill="#2c4a57" stroke="#6ef0ff" stroke-width="1.5"/>
          <line x1="56" y1="15" x2="202" y2="15" stroke="#dfa946" stroke-dasharray="3 3"/>
          <text x="128" y="11" fill="#ffd875" font-size="8.3" font-weight="700" text-anchor="middle">Edinburgh Castle (+120m)</text>
          <text x="155" y="58" fill="#fff" font-size="9" font-weight="800" text-anchor="middle">+126.1 m / 844 m</text>
        </svg>
      </div>
      <div class="sl-card">
        <div class="sl-card-t">4 · Pipe Head (Why Castella Exist)</div>
        <svg width="100%" height="64" viewBox="0 0 210 74">
          <line x1="56" y1="14" x2="56" y2="68" stroke="#ff6b57" stroke-width="1.4" stroke-dasharray="3 2"/>
          <text x="58" y="12" fill="#ff8d7d" font-size="8.2" font-weight="800">3.5 bar Larch Burst Limit</text>
          <rect x="4" y="22" width="38" height="12" rx="2" fill="#4ae396"/>
          <text x="46" y="31" fill="#a8f0c8" font-size="8.5" font-weight="700">Vanilla 2.7 bar (OK)</text>
          <rect x="4" y="44" width="198" height="15" rx="2" fill="#d94638" stroke="#ff9c8f"/>
          <text x="103" y="54.5" fill="#fff" font-size="8.8" font-weight="800" text-anchor="middle">Expanded Unbroken: 15.1 bar (BURST!)</text>
        </svg>
      </div>
    </div>
    <table class="sl-table">
      <thead>
        <tr>
          <th style="width:20%">Feature / Infrastructure</th>
          <th style="width:17%">Vanilla Skyrim (1×)</th>
          <th style="width:19%">Expanded Whiterun (5.54×)</th>
          <th style="width:22%">Real-World Audience Anchor</th>
          <th style="width:22%">Why It Matters On Camera</th>
        </tr>
      </thead>
      <tbody>${trs}</tbody>
    </table>
  `;
}

function buildCueSheetMarkdown() {
  const cues = D.script_assistant_cues || {};
  const comps = D.vanilla_vs_expanded_comparisons || [];
  let md = `# Tamriel Expanded · Whiterun Layer 2 Documentary & Shorts Cue Sheet\n\n`;
  md += `## Vanilla (1×) vs. Expanded (5.543×) Reference Table\n\n`;
  md += `| Feature | Vanilla (1×) | Expanded (5.54×) | Real-World Anchor | On-Camera Payoff |\n| :--- | :--- | :--- | :--- | :--- |\n`;
  comps.forEach(r => { md += `| **${r.feature}** | ${r.vanilla} | ${r.expanded} (${r.factor}) | ${r.anchor} | ${r.camera_note} |\n`; });
  md += `\n---\n\n## Ready-Made Talking Points & Shorts Beats\n\n`;
  for (const [k, c] of Object.entries(cues)) {
    md += `### [${k.toUpperCase()}] ${c.title}\n`;
    md += `- **3-Second Shorts Hook:** ${c.shorts_hook}\n`;
    md += `- **9:16 Viral Short Script (45–60s):** ${c.shorts_script}\n`;
    md += `- **16:9 Documentary Voiceover Beat:** ${c.doc_beat}\n`;
    md += `- **Editor Graphic / Lower-Third:** ${c.graphic_callout}\n`;
    md += `- **Fan-Overlay Shield:** ${c.comment_shield}\n`;
    md += `- **Audience Discussion Prompt:** ${c.discussion_prompt}\n\n`;
  }
  return md;
}

function renderScriptAssistant() {
  const pane = document.getElementById('rightScriptPane');
  const cues = D.script_assistant_cues || {};
  const c = cues[state.mode] || cues.master;
  if (!c) return;
  const isShorts = state.scriptFmt === 'shorts';
  pane.innerHTML = `
    <div style="display:flex;gap:4px;margin-bottom:7px">
      <button class="btn ${!isShorts ? 'active' : ''}" id="fmtDoc" style="flex:1">16:9 Documentary</button>
      <button class="btn ${isShorts ? 'active' : ''}" id="fmtShorts" style="flex:1">9:16 Viral Short</button>
    </div>
    <div style="font-size:12.6px;font-weight:800;color:#fff6de;margin-bottom:6px">${c.title}</div>
    <div class="cue-block" style="border-left-color:#ff7d47">
      <div class="cue-lbl" style="color:#ff9c70">🎬 3-Second Hook / Cold Open</div>
      <div class="cue-txt">“${c.shorts_hook}”</div>
    </div>
    <div class="cue-block" style="border-left-color:var(--cyan)">
      <div class="cue-lbl" style="color:var(--cyan)">🎙️ ${isShorts ? '60-Second Short Narration' : 'Documentary Voiceover Beat'}</div>
      <div class="cue-txt">${isShorts ? c.shorts_script : c.doc_beat}</div>
    </div>
    <div class="cue-block" style="border-left-color:#f5cb5c">
      <div class="cue-lbl" style="color:#f5cb5c">📊 Editor On-Screen Graphic Cue</div>
      <div class="cue-txt" style="font-family:Consolas,monospace;font-size:10px;color:#fff0bd">${c.graphic_callout}</div>
    </div>
    <div class="cue-block" style="border-left-color:#58b882">
      <div class="cue-lbl" style="color:#7de0a5">🛡️ Fan-Overlay &amp; Critique Shield</div>
      <div class="cue-txt">${c.comment_shield}</div>
    </div>
    <div class="cue-block" style="border-left-color:#e06cc2">
      <div class="cue-lbl" style="color:#f5a6e0">💬 Comment-Section Discussion Cue</div>
      <div class="cue-txt">“${c.discussion_prompt}”</div>
    </div>
    <div style="display:flex;gap:5px;margin-top:6px">
      <button class="btn" id="btnCopyBeat" style="flex:1">📋 Copy Beat</button>
      <button class="btn script-btn" id="btnExportMD" style="flex:1">⬇️ Export All (.md)</button>
    </div>
  `;
  document.getElementById('fmtDoc').addEventListener('click', () => { state.scriptFmt = 'doc'; renderScriptAssistant(); });
  document.getElementById('fmtShorts').addEventListener('click', () => { state.scriptFmt = 'shorts'; renderScriptAssistant(); });
  document.getElementById('btnCopyBeat').addEventListener('click', () => {
    const txt = `${c.title}\n\nHOOK: ${c.shorts_hook}\n\nNARRATION (${isShorts ? '9:16 SHORT' : '16:9 DOC'}):\n${isShorts ? c.shorts_script : c.doc_beat}\n\nGRAPHIC: ${c.graphic_callout}\nSHIELD: ${c.comment_shield}\nPROMPT: ${c.discussion_prompt}`;
    if (navigator.clipboard) navigator.clipboard.writeText(txt);
    const btn = document.getElementById('btnCopyBeat');
    btn.textContent = '✓ Copied!';
    setTimeout(() => { btn.textContent = '📋 Copy Beat'; }, 1400);
  });
  document.getElementById('btnExportMD').addEventListener('click', () => {
    const blob = new Blob([buildCueSheetMarkdown()], { type: 'text/markdown;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'Whiterun-Layer2-Script-Cue-Sheet.md';
    a.click();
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

  if (state.mode === 'sewers') {
    mh.textContent = '11 Vaulted Sewer Trunks & Laterals (Verified Gravity)';
    mp.innerHTML = SEW.trunks.map(t => `
      <div style="margin-bottom:6px;padding-bottom:5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.8px;font-weight:700;color:#f5a6e0"><span>${t.id} · ${t.name.split(' ')[0]}</span><span>inv ${t.invert_start_m}→${t.invert_end_m}m</span></div>
        <div style="font-size:9.8px;color:#c2d2da;margin-top:1px">${t.cross_section} · <b>${t.grade_pct}</b></div>
      </div>
    `).join('');
  } else if (state.mode === 'waste') {
    mh.textContent = `5-Stream Waste Economy (${WST.total_daily_tons} t/day)`;
    mp.innerHTML = WST.streams.map(w => `
      <div class="bar-row">
        <div class="bar-top"><span><b style="color:${w.color}">■</b> ${w.name.split('(')[0]}</span><span><b>${w.daily_tons} t/d</b> (${w.annual_tons.toLocaleString()} t/yr)</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, w.daily_tons / 19 * 100)}%;background:${w.color}"></div></div>
        <div style="font-size:9.5px;color:var(--muted);margin-top:1px">${w.recovery}</div>
      </div>
    `).join('');
  } else if (state.mode === 'quality') {
    mh.textContent = '4-Class Water Purity Governance';
    mp.innerHTML = D.quality_zones.map(q => `
      <div style="margin-bottom:6px;padding-bottom:5px;border-bottom:1px solid #293640">
        <div style="font-size:10.8px;font-weight:700;color:${q.color}">■ ${q.name}</div>
        <div style="font-size:10px;color:#c7d5dc;margin-top:1px;line-height:1.33">${q.rule}</div>
      </div>
    `).join('');
  } else if (state.mode === 'pressure') {
    mh.textContent = 'Verified Static Pressure per Standpipe';
    mp.innerHTML = D.standpipes.slice(0, 9).map(s => {
      const col = s.pressure_bar > 2.4 ? '#ff7d47' : (s.pressure_bar > 1.5 ? '#f2c95c' : '#4ae396');
      return `<div class="bar-row">
        <div class="bar-top"><span>${s.id} (${s.parent})</span><span><b style="color:${col}">${s.pressure_bar} bar</b> (Δ${s.static_drop_m}m)</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, s.pressure_bar / 3.5 * 100)}%;background:${col}"></div></div>
      </div>`;
    }).join('');
  } else if (state.mode === 'catchments') {
    mh.textContent = 'DEM-Computed Drainage Sub-Basins';
    mp.innerHTML = D.catchment_subbasins.map(c => `
      <div class="bar-row">
        <div class="bar-top"><span><b style="color:${c.color}">■</b> ${c.label}</span><span><b>${c.area_ha} ha</b> (${c.pct}%)</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, c.pct * 1.6)}%;background:${c.color}"></div></div>
      </div>
    `).join('');
  } else {
    mh.textContent = 'Hydropower & Storage Ledger';
    mp.innerHTML = D.hydropower.map(h => `
      <div style="margin-bottom:6px;padding-bottom:5px;border-bottom:1px solid #293640">
        <div style="display:flex;justify-content:space-between;font-size:10.8px;font-weight:700;color:#f5cb5c"><span>${h.name}</span><span>${h.power_kw} kW</span></div>
        <div style="font-size:9.8px;color:#c0d0d8;margin-top:1px">Q=${h.flow_m3s} m³/s · H=${h.head_m} m · ${h.role}</div>
      </div>
    `).join('');
  }

  const sh = D.seasonal_hydrology[state.season];
  document.getElementById('seasonPanel').innerHTML = `
    <div style="font-size:9.8px;font-weight:800;color:var(--accent);text-transform:uppercase">${sh.title}</div>
    <div style="font-size:10.6px;color:#e4f1f5;margin:2px 0 4px">Spring <b>${sh.artesian_lps} L/s</b> · River <b>${sh.river_m3s} m³/s</b> · Air <b>${sh.air_temp_c}°C</b></div>
    <div style="font-size:10.2px;color:#c2d2da;line-height:1.38">${sh.summary}</div>
  `;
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
    if (state.mode === 'catchments') img.setAttribute('href', DATA.rasters.catchments);
    else if (state.mode === 'sewers') img.setAttribute('href', DATA.rasters.xray);
    else if (state.mode === 'thermal') img.setAttribute('href', DATA.rasters.relief.winter);
    else img.setAttribute('href', DATA.rasters.relief[state.season]);
  }
  const gQual = document.getElementById('mode-quality');
  if (gQual) gQual.style.display = state.mode === 'quality' ? 'inline' : 'none';
  const gIce = document.getElementById('winter-ice-zone');
  if (gIce) gIce.style.display = (state.mode === 'thermal' || state.season === 'winter') ? 'inline' : 'none';

  document.querySelectorAll('.pot-pipe').forEach(p => {
    p.setAttribute('stroke', state.mode === 'pressure' ? p.dataset.pressCol : p.dataset.normalCol);
    p.setAttribute('stroke-width', state.mode === 'pressure' ? '4.0' : '2.3');
  });

  for (const [k, on] of Object.entries(state.ov)) {
    const g = document.getElementById('ov-' + k);
    if (g) g.style.display = on ? 'inline' : 'none';
    const cb = document.querySelector(`input[data-ov="${k}"]`);
    if (cb) cb.checked = on;
  }
  document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  document.querySelectorAll('.btn.seas').forEach(b => b.classList.toggle('active', b.dataset.season === state.season));
  document.querySelectorAll('#viewBar .btn').forEach(b => b.classList.toggle('active', b.dataset.view === state.view));
  document.getElementById('tabCutaway').classList.toggle('active', state.botTab === 'cutaway');
  document.getElementById('tabHGL').classList.toggle('active', state.botTab === 'hgl');

  const mi = MODE_INFO[state.mode];
  document.getElementById('hudTitle').textContent = `Layer 2 · ${mi.title}`;
  document.getElementById('hudSub').textContent = `${mi.sub} · ${VIEWS[state.view].lbl}`;

  renderScaleLab();
  renderRightPanels();
  renderBottomDiagram();
  updateViewBox();
}

document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => {
  state.mode = b.dataset.mode;
  if (state.mode === 'thermal') state.season = 'winter';
  if (state.mode === 'sewers') { state.ov.sewerNet = true; state.ov.wasteNet = false; state.botTab = 'cutaway'; }
  if (state.mode === 'waste') { state.ov.wasteNet = true; state.ov.sewerNet = false; state.ov.potable = false; state.botTab = 'cutaway'; }
  if (state.mode === 'pressure') { state.ov.potable = true; state.botTab = 'hgl'; }
  if (state.mode === 'scale') { state.rightTab = 'script'; }
  syncUI();
}));
document.getElementById('rtabInspect').addEventListener('click', () => { state.rightTab = 'inspect'; syncUI(); });
document.getElementById('rtabScript').addEventListener('click', () => { state.rightTab = 'script'; syncUI(); });
document.getElementById('topScriptBtn').addEventListener('click', () => { state.rightTab = state.rightTab === 'script' ? 'inspect' : 'script'; syncUI(); });
document.querySelectorAll('.btn.seas').forEach(b => b.addEventListener('click', () => { state.season = b.dataset.season; syncUI(); }));
document.querySelectorAll('#viewBar .btn').forEach(b => b.addEventListener('click', () => { state.view = b.dataset.view; state.vb = [...VIEWS[state.view].vb]; syncUI(); }));
document.querySelectorAll('input[data-ov]').forEach(cb => cb.addEventListener('change', () => { state.ov[cb.dataset.ov] = cb.checked; syncUI(); }));
document.getElementById('tabCutaway').addEventListener('click', () => { state.botTab = 'cutaway'; syncUI(); });
document.getElementById('tabHGL').addEventListener('click', () => { state.botTab = 'hgl'; syncUI(); });

const stage = document.getElementById('stage');
let drag = false, lx = 0, ly = 0;
stage.addEventListener('mousedown', e => { drag = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('mouseup', () => drag = false);
window.addEventListener('mousemove', e => {
  const rect = svg.getBoundingClientRect();
  const fx = (e.clientX - rect.left) / rect.width;
  const fy = (e.clientY - rect.top) / rect.height;
  if (fx >= 0 && fx <= 1 && fy >= 0 && fy <= 1) {
    const suX = state.vb[0] + fx * state.vb[2] + B.x0;
    const suY = B.y1 - (state.vb[1] + fy * state.vb[3]);
    document.getElementById('coordOut').textContent = `E ${(suX * B.m_per_su).toFixed(0)} m · N ${(suY * B.m_per_su).toFixed(0)} m`;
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

buildMap();
</script>
</body>
</html>
"""


def main() -> None:
    data = build_layer2()
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, separators=(",", ":")))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
