"""Shared DEM-grounded natural waterway extractor for Whiterun Layers 1 & 2.

Produces a 100% pixel-identical natural hydrology mask anchored to Skyrim SE's
carved exterior DEM (terrain.npz) and surveyed waterfalls (map.npz):
  1. White River Main Stem (proportionate 48-68 m wide channel sweeping NNE)
  2. Forked Whiterun Creek (West Fork @ 234,28 + East Fork @ 497,-59 uniting at
     500,-210 and flowing east along the exact carved riverbed to the Y-shaped
     White River confluence near Honningbrew at 1055,-265)
  3. Western Ravine Stream (flowing west beneath the drawbridge gorge to the
     western tundra creek)
"""
from __future__ import annotations

import cv2
import numpy as np

X0, X1 = -240, 1260  # 1500 su = 1800 m at 1.20 m/su
Y0, Y1 = -560, 860   # 1420 su = 1704 m at 1.20 m/su
SPAN_X = X1 - X0
SPAN_Y = Y1 - Y0

# Exact surveyed / DEM-carved thalweg centerlines (survey coordinates)
WHITE_RIVER_PTS = [
    [1065, -560], [1076, -505], [1110, -445], [1104, -390], [1094, -335],
    [1076, -278], [1085, -210], [1112, -135], [1146, -50],  [1178, 15],
    [1206, 68],   [1248, 132],  [1262, 210],  [1268, 300],
]

# West Fork dropping from SW bluff grate (234, 28) -> carved valley bed -> Y-confluence (1065, -268)
WHITERUN_CREEK_MAIN_PTS = [
    [234, 28],   [236, -50],  [238, -145], [295, -176], [370, -200],
    [445, -218], [500, -210], [546, -218], [600, -285], [655, -295],
    [725, -296], [805, -286], [895, -266], [975, -248], [1065, -268],
]

# East/Central Fork dropping from South bluff grate (497, -59) -> joins West Fork at (500, -210)
WHITERUN_CREEK_EAST_FORK_PTS = [
    [497, -59], [498, -110], [500, -162], [500, -210],
]

# Western Ravine Creek exiting west from drawbridge gorge
WESTERN_CREEK_PTS = [
    [155, 245], [115, 257], [42, 242], [-15, 224], [-78, 204],
    [-132, 184], [-158, 122], [-182, 42], [-212, -45], [-240, -115],
]


def _to_px(pts) -> np.ndarray:
    arr = np.array(pts, dtype=np.int32)
    arr[:, 0] -= X0
    arr[:, 1] -= Y0
    return arr


def build_natural_water_mask(ext_raw: np.ndarray, map_water_crop: np.ndarray) -> np.ndarray:
    """Return boolean (SPAN_Y, SPAN_X) natural water mask (South-Up matching ext_raw)."""
    yy_grid, xx_grid = np.mgrid[Y0:Y1, X0:X1]
    in_city_box = (xx_grid > 175) & (xx_grid < 825) & (yy_grid > -52) & (yy_grid < 790)

    # Start with surveyed exterior waterfalls & creek meshes outside the walled bluff
    mask = ((map_water_crop > 0) & (~in_city_box)).astype(np.uint8) * 255

    # 1. Proportioned White River Main Stem (48-68 m = 40-56 su wide!)
    #    Combine DEM-carved riverbed flooding within corridor + smooth organic width
    wr_corridor = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(wr_corridor, [_to_px(WHITE_RIVER_PTS)], False, 255, thickness=72)
    # Core guaranteed continuous channel (42 su = 50 m wide; widens to ~65 m in lower reach & confluence)
    wr_core = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(wr_core, [_to_px(WHITE_RIVER_PTS[:5])], False, 255, thickness=36)   # upper rapids ~43 m
    cv2.polylines(wr_core, [_to_px(WHITE_RIVER_PTS[4:])], False, 255, thickness=48)   # main stem ~58 m
    # Flood low carved White River trench where terrain drops below local water plane
    wr_low_basin = (wr_corridor > 0) & (ext_raw <= 5.8) & (yy_grid > -360) & (yy_grid < 110)
    mask[(wr_core > 0) | wr_low_basin] = 255

    # 2. Forked Whiterun Creek (West Fork + East Fork -> United Tributary -> Y-Confluence)
    ck_corridor = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(ck_corridor, [_to_px(WHITERUN_CREEK_MAIN_PTS[2:])], False, 255, thickness=44)
    # Flood exact carved riverbed where ext_raw <= 6.2 su inside the creek corridor!
    ck_flooded = (ck_corridor > 0) & (ext_raw <= 6.2) & (~in_city_box)
    # Continuous core channels (16-22 su = 19-26 m wide — proportional to Image 1 & 2!)
    ck_core = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(ck_core, [_to_px(WHITERUN_CREEK_MAIN_PTS[:3])], False, 255, thickness=14)   # West waterfall fork ~17 m
    cv2.polylines(ck_core, [_to_px(WHITERUN_CREEK_EAST_FORK_PTS)], False, 255, thickness=14)  # East waterfall fork ~17 m
    cv2.polylines(ck_core, [_to_px(WHITERUN_CREEK_MAIN_PTS[2:7])], False, 255, thickness=16)  # Upper valley reach ~19 m
    cv2.polylines(ck_core, [_to_px(WHITERUN_CREEK_MAIN_PTS[6:])], False, 255, thickness=22)   # United creek to confluence ~26 m
    # Y-shaped confluence basin right where creek meets White River (matches Image 1 & 3!)
    cv2.circle(ck_core, (1055 - X0, -265 - Y0), 34, 255, -1)
    mask[(ck_core > 0) | ck_flooded] = 255

    # 3. Western Ravine Stream (14-18 su = 17-22 m wide)
    wc_core = np.zeros((SPAN_Y, SPAN_X), dtype=np.uint8)
    cv2.polylines(wc_core, [_to_px(WESTERN_CREEK_PTS)], False, 255, thickness=15)
    mask[wc_core > 0] = 255

    # Clean smooth banks (no jagged staircase artifacts)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    mask = cv2.GaussianBlur(mask, (7, 7), 0)
    return mask >= 120
