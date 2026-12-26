"""The real Slaughterfish in the grey fish's poses. Needs numpy and scipy only, so checks run without Blender.

fit(fish) gives fish.py the real body: the same Pose(spot, yaw, bend, jaw, size, hold, pitch, roll) then moves the real mesh, and the
staging in graybox.py carries over. A pose has a few more controls, with quiet defaults:
    tuck     degrees the six claw fins lie back against the body (negative flares them)
    flutter  degrees they beat, and beat, where in the beat they are
    sink     the height of its own that sits on the spot: its middle runs about 2 cm under the line the grey fish was drawn on
    crest    0 to 1, how flat the back and underside fins lie; press (station, spread, amount) flattens them at one place, under a bite
"""

import math
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parents[2] / "pipeline/slaughterfish/model/fish.npz"
A = np.array
HINGE = 36.5, -3.3
OPEN, LINE = 25.0, 13.5  # How far the modelled mouth stands open, and the slope of the shut mouth, in degrees
LEAST = 8.0  # The teeth meet here; the mouth never shuts further


def ease(k):
    k = np.clip(k, 0, 1)
    return k * k * (3 - 2 * k)


def fit(F):
    z = np.load(FILE)
    D = {k: z[k] for k in z.files}
    v, which, out = D["v"], D["which"], D["out"]
    n = len(v)
    F.HINGE, F.REAL = HINGE, D
    F.VERTS = np.concatenate([v, D["tv"]])
    F.RISE_UP = np.concatenate([D["up"], (D["tj"] == 1).astype(float)])
    F.DROP_LOW = np.concatenate([D["low"], (D["tj"] == 2).astype(float)])
    paired = [(k, np.flatnonzero(which == k)) for k in range(1, 7)]
    sheets = np.flatnonzero(which >= 7)
    mid = np.interp(v[sheets, 0], [-60, -48, -40, -32, -24, -16, -8, 4, 12, 16, 24, 32, 60], [-2, -2, -2, -1.8, -1.9, -1.5, -0.7, -0.8, 0, 0, -0.9, -2.2, -3])
    ray = np.stack([np.zeros(len(sheets)), v[sheets, 1], v[sheets, 2] - mid], 1)
    ray /= np.linalg.norm(ray, axis=1)[:, None]

    def shut(jaw):
        return LEAST + max(0, jaw - LEAST) if jaw > LEAST + 2 else LEAST + max(0, jaw) * 2 / (LEAST + 2)

    def gape(self, p, up, low):
        p = np.array(p, float)
        j = shut(self.jaw)
        a = np.radians(up * j * F.SHARE + low * (OPEN - j * (1 - F.SHARE)))
        c, s = np.cos(a), np.sin(a)
        x, h = p[:, 0] - HINGE[0], p[:, 2] - HINGE[1]
        p[:, 0], p[:, 2] = HINGE[0] + c * x - s * h, HINGE[1] + s * x + c * h
        return p

    def fins(self, p):
        for k, at in paired:
            side = 1 if k < 4 else -1
            a = self.tuck + self.flutter * math.sin(2 * math.pi * (self.beat - 0.13 * ((k - 1) % 3) + (0 if side == 1 else 0.5)))
            a = np.radians(a) * ease(out[at] / 2.4)
            ax, q = D["axes"][k], p[at] - D["pivots"][k]
            p[at] = D["pivots"][k] + q * np.cos(a)[:, None] + np.cross(ax, q) * np.sin(a)[:, None] + ax * (q @ ax)[:, None] * (1 - np.cos(a))[:, None]
        flat = np.full(len(sheets), float(self.crest))
        if self.press:
            x, wide, much = self.press
            flat = np.maximum(flat, much * np.exp(-(((v[sheets, 0] - x) / wide) ** 2)))
        a, h = np.radians(80 * np.clip(flat, 0, 1)), out[sheets]
        p[sheets] += ray * (h * (np.cos(a) - 1))[:, None]
        p[sheets, 0] -= h * np.sin(a)
        return p

    def bend(self, p):
        a = np.interp(p[:, 0], F.GRID, self.turn)
        x, y = (np.interp(p[:, 0], F.GRID, self.path[:, k]) for k in (0, 1))
        beyond = np.clip(p[:, 0] - F.GRID[-1], 0, None)
        return self.spot + self.size * np.stack([x + beyond * np.cos(a) - p[:, 1] * np.sin(a), y + beyond * np.sin(a) + p[:, 1] * np.cos(a), p[:, 2] - self.sink], 1) @ self.R.T

    def place(self, p, part=None):
        p = np.atleast_2d(np.array(p, float))
        part = np.zeros(len(p), int) if part is None else part
        return bend(self, gape(self, p, (part == 1).astype(float), (part == 2).astype(float)))

    def whole(self):
        """Every point of the fish, teeth last."""
        p = F.VERTS.copy()
        p[:n] = fins(self, p[:n])
        return bend(self, gape(self, p, F.RISE_UP, F.DROP_LOW))

    def bite(self, reach=19.0):
        a = math.radians(LINE + shut(self.jaw) * (F.SHARE - 0.5))
        return bend(self, A([(HINGE[0] + reach * math.cos(a), 0, HINGE[1] + reach * math.sin(a))]))[0]

    P = F.Pose
    P.place, P.whole, P.bite = place, whole, bite
    P.tuck, P.flutter, P.beat, P.crest, P.press, P.sink = 6.0, 5.0, 0.0, 0.10, None, 0.0
    F.BODY = n
    F.FACES = D["f"]
    return D


def room(F, hunter, prey):
    """How far each of the hunter's 28 teeth is from the prey's skin, in cm; negative is inside it. Upper row, then lower."""
    from scipy.spatial import cKDTree

    body = prey.whole()[: F.BODY]
    f = F.FACES
    m = np.cross(body[f[:, 1]] - body[f[:, 0]], body[f[:, 2]] - body[f[:, 0]])
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    c = body[f].mean(1)
    tree = cKDTree(c)
    all_ = hunter.whole()[F.BODY :].reshape(28, -1, 3)  # Each tooth's own points
    d, k = tree.query(all_[:, 12 * 2 :], k=5)  # From the gum up
    sign = np.sign(np.einsum("...k,...k", all_[:, 24:, None] - c[k], m[k]).mean(-1))
    return (d.min(-1) * sign).min(1).reshape(2, 14)
