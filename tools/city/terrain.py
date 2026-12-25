"""Compare candidate footprints to the untouched exterior, before grading."""

import math
import numpy as np
from survey import ROOT, read
import cv2

ox, oy = read("pipeline/survey/city/terrain.json")["origin"]
RAW = np.flipud(
    np.load(ROOT / "pipeline/survey/city/terrain.npz")["exterior"][
        -560 - oy : 860 - oy, -240 - ox : 1260 - ox
    ]
).copy()
SMOOTH = cv2.GaussianBlur(RAW, (0, 0), 7)


def target(x, y):
    return float(SMOOTH[859 - round(y), 240 + round(x)])


def sample(x, y):
    u, v = x + 240, 859 - y
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    return (RAW[j, i] * (1 - a) + RAW[j, i + 1] * a) * (1 - b) + (
        RAW[j + 1, i] * (1 - a) + RAW[j + 1, i + 1] * a
    ) * b


def evaluate(c, a, w, d, z, s, named=False):
    # Every survey raster point under the pad plus perimeter samples and the door.
    x, y = c
    co, si = math.cos(a), math.sin(a)
    hw, hd = w / s / 2, d / s / 2
    r = math.ceil(math.hypot(hw, hd)) + 1
    if abs(z - s * float(RAW[859 - round(y), 240 + round(x)])) > (10 if named else 6):
        return
    X = np.arange(round(x) - r, round(x) + r + 1) - x
    Y = (np.arange(round(y) - r, round(y) + r + 1) - y)[:, None]
    mask = (np.abs(X * co + Y * si) <= hw) & (np.abs(-X * si + Y * co) <= hd)
    grid = RAW[859 - round(y) - r : 860 - round(y) + r, 240 + round(x) - r : 241 + round(x) + r][
        mask[::-1]
    ]
    limit = 11.85 if named else 5.9
    if max(z - s * float(grid.min()), s * float(grid.max()) - z - 1.02) > limit:
        return
    x1 = np.linspace(-hw, hw, math.ceil(w) + 1)
    y1 = np.linspace(-hd, hd, math.ceil(d) + 1)
    u = np.concatenate((x1, x1, np.full_like(y1, hw), np.full_like(y1, -hw)))
    v = np.concatenate((np.full_like(x1, hd), np.full_like(x1, -hd), y1, y1))
    boundary = sample(x + u * co - v * si, y + u * si + v * co)
    levels = np.concatenate((boundary, grid)) * s
    # Raise the sill with an exterior stair on the uphill side. Avoid a below-street door.
    steps = 0 if named else min(6, max(0, round((float(grid.mean()) * s - z - 0.35) / 0.17)))
    z += steps * 0.17
    fill = max(0.0, z - levels.min())
    cut = max(0.0, levels.max() - z)
    if max(fill, cut) > limit:
        return
    delta = z - grid * s
    mean = float(np.abs(delta).mean())
    if not named and mean > 2.85:
        return
    return dict(
        steps=steps,
        cut=round(cut, 2),
        fill=round(fill, 2),
        mean=round(mean, 2),
        excavation=round(float(np.maximum(-delta, 0).mean()) * w * d, 1),
        support=round(float(np.maximum(delta, 0).mean()) * w * d, 1),
        method=("rock bench" if cut > fill else "vaulted undercroft")
        if max(fill, cut) > 4
        else ("stepped footing" if max(fill, cut) > 1.5 else "shallow plinth"),
    )
