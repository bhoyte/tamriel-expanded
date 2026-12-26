"""Turn the generated Slaughterfish into one we can pose: smooth sides, olive eyes, plain jaw tips, 28 teeth, and weights for jaws and fins. Free.

Run: python tools/slaughterfish/real_prep.py
Reads pipeline/slaughterfish/model/raw/ (the model at 170,000 faces, in the grey fish's coordinates, and its three pictures).
Writes pipeline/slaughterfish/model/fish.npz and skin.png. Centimetres at 120 cm long: x from tail to jaw tips, y its left, z up.
Tooth places and lengths follow our own count of the game's fish (24 at the tips, 4 at the corners); no game mesh is copied.
"""

import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, grey_opening
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

DIR = Path(__file__).resolve().parents[2] / "pipeline/slaughterfish/model"
A = np.array
HINGE = A((36.5, -3.3))  # The corner of the mouth: x and z
OPEN = 25.0  # The model was made with its mouth open this far
MID = A([(-60, -2), (-48, -2), (-40, -2), (-32, -1.8), (-24, -1.9), (-16, -1.5), (-8, -0.7), (4, -0.8), (12, 0), (16, 0), (24, -0.9), (32, -2.2), (60, -3)])
EYE = A((38.05, 1.75))
TEETH = [  # x, side, length, forward lean, thickness; upper then lower, then each row's corner tooth
    [(57.9, 0.5, 1.2, 12, 0.9), (57.5, 1.2, 1.7, 12, 0.9), (56.9, 1.75, 1.7, 8, 0.9), (56.0, 2.05, 3.1, 8, 1.0), (54.7, 1.95, 1.7, 4, 0.9), (53.4, 1.95, 1.6, 2, 0.9), (43.6, 2.7, 2.4, -4, 1.15)],
    [(58.4, 0.55, 3.4, 30, 1.0), (57.7, 1.3, 2.6, 26, 0.95), (56.6, 1.8, 1.9, 18, 0.9), (55.2, 1.95, 2.8, 14, 1.0), (54.0, 1.95, 1.8, 8, 0.9), (52.7, 1.95, 1.7, 5, 0.9), (41.9, 3.1, 2.3, 0, 1.15)]]


def smooth(k):
    k = np.clip(k, 0, 1)
    return k * k * (3 - 2 * k)


def normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    out = np.stack([np.bincount(f.ravel(), np.repeat(n[:, k], 3), len(v)) for k in range(3)], 1)
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]


# ---- The body as a radius for every station and angle, so that fins stand out from it
XS, NA = np.arange(-60, 60.1, 0.6), 72


def polar(v):
    c = np.interp(v[:, 0], *MID.T)
    return np.hypot(v[:, 1], v[:, 2] - c), np.arctan2(v[:, 1], v[:, 2] - c)  # 0 is straight up


def bins(v, th):
    return np.clip(((v[:, 0] + 60) / 0.6 + 0.5).astype(int), 0, len(XS) - 1), ((th / (2 * math.pi) * NA + 0.5).astype(int)) % NA


def look_up(grid, v, th):
    i, j = np.clip((v[:, 0] + 60) / 0.6, 0, len(XS) - 1.001), th / (2 * math.pi) * NA
    a, b = i.astype(int), np.floor(j).astype(int)
    p, q = i - a, j - b
    g = lambda k, m: grid[k, m % NA]
    return (1 - p) * ((1 - q) * g(a, b) + q * g(a, b + 1)) + p * ((1 - q) * g(a + 1, b) + q * g(a + 1, b + 1))


def filled(total, count, s):
    return gaussian_filter(total, s, mode=("nearest", "wrap")) / np.maximum(gaussian_filter(count.astype(float), s, mode=("nearest", "wrap")), 1e-9)


def body(v):
    r, th = polar(v)
    i, j = bins(v, th)
    count = np.zeros((len(XS), NA))
    np.add.at(count, (i, j), 1)
    high = np.zeros((len(XS), NA))
    np.maximum.at(high, (i, j), r)
    high = np.where(count > 0, high, np.nan)
    for row in high:  # Close the few empty bins from their neighbours round the ring
        bad = np.isnan(row)
        if bad.any() and not bad.all():
            k = np.arange(NA)
            row[bad] = np.interp(k[bad], np.r_[k[~bad] - NA, k[~bad], k[~bad] + NA], np.tile(row[~bad], 3))
    return grey_opening(np.nan_to_num(high), size=(1, 11), mode="wrap"), r, th, i, j


def shape(v, f):
    core, r, th, i, j = body(v)
    extra = r - look_up(core, v, th)
    flat = extra < 0.4
    total, count = np.zeros_like(core), np.zeros_like(core)
    np.add.at(total, (i[flat], j[flat]), r[flat]), np.add.at(count, (i[flat], j[flat]), 1)
    fine, soft = filled(total, count, (0.7, 0.7)), filled(total, count, (4.5, 2.6))
    known = smooth(gaussian_filter(count.astype(float), 0.7, mode=("nearest", "wrap")) / 0.3)  # Nothing moves where only fin was seen
    much = smooth((XS + 46) / 8) * smooth((23 - XS) / 5)  # Not the tail, and not the gill covers
    push = look_up(gaussian_filter((soft - fine) * known, 0.8, mode=("nearest", "wrap")) * much[:, None], v, th)
    skin = smooth((0.55 - extra) / 0.35) * look_up(known, v, th)  # Open skin goes right onto the smooth surface; fin roots only follow it
    push = push * (1 - skin) + skin * (look_up(soft, v, th) - r) * np.interp(v[:, 0], XS, much)
    c = np.interp(v[:, 0], *MID.T)
    v = v.copy()
    v[:, 1] += np.sin(th) * push
    v[:, 2] += np.cos(th) * push
    # The gums keep bumps where the painted-out teeth were: ease them away, but leave the nostrils alone
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    near = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(v), len(v))).tocsr()
    near.data[:] = 1
    near = diags(1 / np.maximum(np.asarray(near.sum(1)).ravel(), 1)) @ near
    gum = smooth((v[:, 0] - 40.5) / 2) * np.where(v[:, 2] > -3.3, smooth((1.9 - v[:, 2]) / 1.0), smooth((v[:, 2] + 8.6) / 0.8))
    for _ in range(14):
        for k in (0.55, -0.56):
            v += (gum * k)[:, None] * (near @ v - v)
    return v


def fins(v):
    """Which fin each point belongs to (0 none, 1-3 left pairs, 4-6 right pairs, 7 back, 8 under) and how far out it stands."""
    core, r, th, *_ = body(v)
    extra = np.clip(r - look_up(core, v, th), 0, None)
    which = np.zeros(len(v), int)
    middle = (np.abs(v[:, 1]) < 1.7) & (v[:, 0] < 14) & (v[:, 0] > -45)
    z = v[:, 2] - np.interp(v[:, 0], *MID.T)
    which[middle & (z > 0) & (extra > 0.05)], which[middle & (z < 0) & (extra > 0.05) & (v[:, 0] < -22)] = 7, 8
    for k, (a, b) in enumerate(((25, 7.5), (6, -10), (-11.5, -28))):
        for side in (1, -1):
            which[(v[:, 0] < a) & (v[:, 0] > b) & (v[:, 1] * side > 2.2) & (z < -3) & (extra > 0.15)] = k + 1 + (0 if side == 1 else 3)
    return which, np.where(which > 0, extra, 0), core


def jaws(v):
    """How much each point follows the upper jaw and the lower jaw, 0 to 1. The cheek stretches between them."""
    ahead = smooth((v[:, 0] - 25) / 11)
    line = HINGE[1] + np.clip(v[:, 0] - HINGE[0], 0, None) * 0.02 - np.clip(HINGE[0] - v[:, 0], 0, None) * 0.10
    b = 0.3 + 0.42 * np.clip(39 - v[:, 0], 0, 12)
    up = smooth((v[:, 2] - line + b) / (2 * b))
    return ahead * up, ahead * (1 - up)


def teeth(v, f):
    """Curved cones set into the gums. Returns points, faces, which jaw, how far up the tooth each point is, and the tips of each row."""
    n = normals(v, f)
    pts, faces, jaw, rise, tips = [], [], [], [], [[], []]
    for p, row in enumerate(TEETH):
        sign = -1 if p == 0 else 1  # Upper teeth hang down
        gum = v[(v[:, 0] > 39) & ((v[:, 2] > -3.2) == (p == 0)) & (n[:, 2] * sign > 0.45)]
        for x, y, long, lean, fat in row:
            for side in (1, -1):
                here = gum[np.abs(gum[:, 0] - x) < 0.5]
                y_ = min(y, 0.74 * np.abs(here[:, 1]).max()) * side  # Inside the edge of the jaw, never on its cheek
                foot = A((x, y_, np.median(here[np.argsort(np.abs(here[:, 1] - y_))[:10], 2])))
                a = math.radians(lean)
                out = A((math.sin(a), 0.10 * side, sign * math.cos(a)))
                out /= np.linalg.norm(out)
                root, whole, r = foot - out * 0.55, long + 0.55, (0.15 + 0.085 * long) * fat
                hook = A((-1, 0, 0)) * long * 0.10
                b, rings, around = len(pts) and sum(map(len, pts)), 9, 12
                u = np.cross(out, (0, 1, 0))
                u /= np.linalg.norm(u)
                w = np.cross(out, u)
                q = np.arange(around) * 2 * math.pi / around
                ring = []
                for k in np.linspace(0, 1, rings):
                    ring.append(root + out * whole * k + hook * k**2.2 + r * (1 - k**1.5) ** 0.85 * (np.cos(q)[:, None] * u + np.sin(q)[:, None] * w) + (0 if k < 1 else 0))
                pts.append(np.concatenate(ring))
                faces += [(b + i * around + k, b + i * around + (k + 1) % around, b + (i + 1) * around + (k + 1) % around, b + (i + 1) * around + k) for i in range(rings - 1) for k in range(around)]
                jaw += [p + 1] * rings * around
                rise.append(np.repeat(np.linspace(0, 1, rings), around))
                tips[p].append(root + out * whole + hook)
    return np.concatenate(pts), A(faces), A(jaw), np.concatenate(rise), [A(t) for t in tips]


# ---- Paint, by where each spot of the picture sits on the fish
def texels(v, f, uv, chosen, size):
    where, at = [], []
    for k in chosen:
        t = uv[k] * size
        t = np.stack([t[:, 0], size - t[:, 1]], 1)
        lo, hi = np.floor(t.min(0) - 1.5).astype(int), np.ceil(t.max(0) + 1.5).astype(int)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        p = np.stack([gx.ravel() + 0.5, gy.ravel() + 0.5], 1)
        m = np.stack([t[1] - t[0], t[2] - t[0]], 1)
        if abs(np.linalg.det(m)) < 1e-6:
            continue
        bc = (p - t[0]) @ np.linalg.inv(m).T
        bc = np.column_stack([1 - bc.sum(1), bc])
        ok = bc.min(1) > -0.6 / max(1, math.sqrt(abs(np.linalg.det(m))) / 2)
        bc = np.clip(bc[ok], 0, 1)
        where.append(np.stack([gy.ravel(), gx.ravel()], 1)[ok]), at.append(bc / bc.sum(1, keepdims=True) @ v[f[k]])
    where, at = np.concatenate(where), np.concatenate(at)
    inside = ((where >= 0) & (where < size)).all(1)
    return where[inside], at[inside]


def speckle(p, scale, seed):
    """Smooth random mottling in space, so it crosses the picture's seams without a line."""
    rng = np.random.default_rng(seed)
    g = gaussian_filter(rng.normal(size=(48, 48, 48)), 1.2, mode="wrap")
    g /= g.std()
    q = p / scale
    i = np.floor(q).astype(int)
    u = smooth(q - i)
    out = 0
    for c in range(8):
        o = A([(c >> k) & 1 for k in range(3)])
        out = out + np.prod(np.where(o, u, 1 - u), 1) * g[tuple(((i + o) % 48).T)]
    return out


def paint(v, f, uv):
    im = np.asarray(Image.open(DIR / "raw/Image_0.png").convert("RGB")).astype(float) / 255
    im = im.copy()
    size, mid = len(im), v[f].mean(1)
    # Jaw tips: the generated picture has black and white dots here
    k = np.flatnonzero(mid[:, 0] > 51)
    w, p = texels(v, f, uv, k, size)
    old = im[w[:, 0], w[:, 1]]
    upper = p[:, 2] > -3.2
    slate, tan, rust = A((0.255, 0.265, 0.27)), A((0.42, 0.33, 0.27)), A((0.40, 0.235, 0.18))
    high = np.where(upper, smooth((p[:, 2] - 0.4) / 2.2), 0.35 * smooth((p[:, 2] + 8.6) / 2))[:, None]
    new = high * slate + (1 - high) * np.where(upper[:, None], tan, rust * 0.55 + tan * 0.45)
    new = new * (1 + 0.13 * speckle(p, 0.5, 1) + 0.09 * speckle(p, 0.16, 2))[:, None]
    pit = np.exp(-(((p[:, 0] - NOSE[0]) / 0.42) ** 2 + ((p[:, 2] - NOSE[1]) / 0.34) ** 2) ** 2) * upper * (np.abs(p[:, 1]) > 0.6)
    new *= (1 - 0.82 * pit)[:, None]
    mix = smooth((p[:, 0] - 51.5) / 3.5)[:, None]
    im[w[:, 0], w[:, 1]] = old * (1 - mix) + np.clip(new, 0, 1) * mix
    # Eyes: a black pupil, dull olive iris and a hair-thin gold rim, in dark red flesh
    k = np.flatnonzero((np.hypot(mid[:, 0] - EYE[0], mid[:, 2] - EYE[1]) < 1.7) & (np.abs(mid[:, 1]) > 3.2))
    w, p = texels(v, f, uv, k, size)
    q = np.hypot(p[:, 0] - EYE[0], p[:, 2] - EYE[1])
    a = np.arctan2(p[:, 2] - EYE[1], p[:, 0] - EYE[0])
    streak = 1 + 0.16 * np.sin(a * 23 + 3 * np.sin(a * 5)) + 0.10 * np.sin(a * 57)
    c = np.where((q < 0.45)[:, None], A((0.006, 0.006, 0.006)), A((0.175, 0.170, 0.070)) * (streak * (0.62 + 0.55 * smooth((q - 0.3) / 0.5)))[:, None])
    c = np.where(((q > 0.86) & (q < 0.91))[:, None], A((0.46, 0.34, 0.12)), c)
    c = np.where((q > 0.92)[:, None], A((0.03, 0.012, 0.012)), c)
    mix = smooth((1.12 - q) / 0.12)[:, None]
    im[w[:, 0], w[:, 1]] = im[w[:, 0], w[:, 1]] * (1 - mix) + c * mix
    Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype("uint8")).save(DIR / "skin.png")
    # The first hunter's old scar, pale and puckered, behind its left cheek
    line = A([(35.0, 4.6), (32.0, 2.6), (28.5, 1.4), (24.5, -1.8), (21.5, -3.4)])
    k = np.flatnonzero((mid[:, 1] > 2) & (mid[:, 0] > 19) & (mid[:, 0] < 37) & (mid[:, 2] > -6) & (mid[:, 2] < 7))
    w, p = texels(v, f, uv, k, size)
    far, along = np.full(len(p), 9.0), np.zeros(len(p))
    for i, (a, b) in enumerate(zip(line, line[1:])):
        u = np.clip(((p[:, [0, 2]] - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
        d = np.linalg.norm(p[:, [0, 2]] - a - u[:, None] * (b - a), axis=1)
        along, far = np.where(d < far, (i + u) / 4, along), np.minimum(d, far)
    wide = (0.20 + 0.42 * np.sin(math.pi * np.clip(along, 0.04, 0.96))) * (1 + 0.25 * speckle(p, 0.7, 5))
    core, rim = smooth((wide + 0.12 - far) / 0.30)[:, None] * 0.90, (smooth((wide + 0.55 - far) / 0.6) * 0.40)[:, None]
    old = im[w[:, 0], w[:, 1]]
    old = old * (1 - rim) + old * A((0.46, 0.29, 0.27)) * rim
    im[w[:, 0], w[:, 1]] = old * (1 - core) + A((0.57, 0.48, 0.43)) * (1 + 0.10 * speckle(p, 0.25, 6))[:, None] * core
    Image.fromarray((np.clip(im, 0, 1) * 255 + 0.5).astype("uint8")).save(DIR / "skin_scar.png")


if __name__ == "__main__":
    raw = np.load(DIR / "raw/raw.npz")
    v0, f, uv = raw["v"], raw["f"], raw["uv"]
    v = shape(v0, f)
    which, out, core = fins(v)
    # The nostril: the darkest spot on the side of the upper knob
    im = np.asarray(Image.open(DIR / "raw/Image_0.png").convert("L")).astype(float)
    k = np.flatnonzero((v[f].mean(1)[:, 0] > 54.5) & (v[f].mean(1)[:, 2] > 1.2) & (v[f].mean(1)[:, 1] > 0.8))
    w, p = texels(v, f, uv, k, len(im))
    cell = np.round(p[:, [0, 2]] / 0.3).astype(int)
    keys, inv = np.unique(cell, axis=0, return_inverse=True)
    tone = np.bincount(inv.ravel(), im[w[:, 0], w[:, 1]]) / np.bincount(inv.ravel())
    NOSE = keys[tone.argmin()] * 0.3
    print("nostril at", NOSE.round(1), "tones", np.sort(tone)[:4].round(0), "usual", np.median(tone).round(0))
    up, low = jaws(v)
    tv, tf, tj, rise, tips = teeth(v, f)
    moved = np.linalg.norm(v - v0, axis=1)
    print("moved: middle", np.median(moved).round(2), "most", moved.max().round(2), "cm;", sum(map(len, tips)), "teeth")
    pivots, axes = np.zeros((9, 3)), np.zeros((9, 3))
    for k in range(1, 7):
        m = which == k
        root, far = v[m & (out < 1.2)].mean(0), v[m & (out > np.percentile(out[m], 85))].mean(0)
        way = (far - root) / np.linalg.norm(far - root)
        ax = np.cross(way, (-1.0, 0, 0))
        pivots[k], axes[k] = root, ax / np.linalg.norm(ax)
        print("fin", k, m.sum(), "root", root.round(1), "tip", far.round(1), "swept back", round(math.degrees(math.asin(-way[0]))), "degrees")
    print("back fin", (which == 7).sum(), out[which == 7].max().round(1), " under", (which == 8).sum(), out[which == 8].max().round(1))
    np.savez_compressed(DIR / "fish.npz", v=v, f=f, uv=uv, which=which, out=out, up=up, low=low, pivots=pivots, axes=axes, tv=tv, tf=tf, tj=tj, rise=rise, tip1=tips[0], tip2=tips[1], xs=XS, core=core)
    paint(v, f, uv)
    print("saved")
