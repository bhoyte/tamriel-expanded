"""Our own simple Slaughterfish for the grey film: one shape for all three fish, bent and posed with plain arithmetic.

Centimetres at the hunter's size: x runs from the tail (-60) to the jaw tips (60), y is its left, z is up. The proportions follow
reviews/slaughterfish_shape_and_strike.md. Every shape here is ours; no game file is read. Needs numpy only, so checks run without Blender.
"""

import math

import numpy as np

HINGE = 37.0, 0.0  # Where the jaws turn: x and z
SHARE = 0.38  # How much of the gape the upper jaw and head take; the lower jaw does the rest
ST = np.array([  # x, depth, width, middle height
    (-51, 7.6, 2.0, 0.2), (-46, 8.9, 3.2, 0.2), (-38, 11.5, 5.6, 0.2), (-25, 16.0, 9.5, 0.4), (-8, 21.0, 13.8, 0.6), (6, 24.0, 17.0, 0.6),
    (18, 22.0, 17.0, 0.2), (28, 18.0, 14.5, 0.0), (35, 14.5, 12.2, 0.0), (39, 9.5, 9.5, 0.2)])
UP = np.array([(30, 8.0, 11, 3.0), (38, 6.4, 9.4, 2.6), (43, 4.0, 6.4, 1.9), (49, 3.0, 4.8, 1.5), (54, 3.1, 4.8, 1.6), (57, 4.8, 6.2, 2.2), (59, 4.2, 5.4, 2.0), (60, 1.6, 2.4, 1.6)])
LOW = np.array([(31, 5.0, 10, -4.0), (38, 4.6, 9.0, -3.2), (43, 3.4, 6.2, -2.0), (49, 2.6, 4.6, -1.5), (54, 2.9, 4.6, -1.7), (57, 4.8, 6.0, -2.5), (59, 4.0, 5.2, -2.2), (60, 1.6, 2.4, -1.6)])
BACK = [(18, 0), (15, 6), (12, 4.5), (9, 9), (5, 6.5), (2, 10), (-2, 6.5), (-5, 8.5), (-9, 4.5), (-12, 5.5), (-15, 0)], [(-17, 0), (-20, 5), (-22, 3), (-25, 5), (-28, 2.4), (-31, 0)], [(-33, 0), (-37, 3.6), (-41, 2.6), (-45, 4), (-50, 0)]
UNDER = [(-18, 0), (-23, 5), (-27, 4), (-32, 6.5), (-36, 4), (-41, 5.5), (-45, 3), (-50, 0)]
TEETH = [  # x, side, length, forward lean in degrees; upper then lower
    [(58.6, 0.9, 1.9, 22), (57.6, 2.1, 3.0, 18), (56.0, 2.4, 1.7, 12), (54.4, 2.0, 1.4, 6), (52.6, 1.9, 1.2, 4), (43.5, 2.5, 2.0, 0), (40.8, 3.4, 2.2, 0)],
    [(59.0, 0.8, 2.0, 30), (58.0, 1.9, 3.7, 30), (56.2, 2.3, 1.8, 18), (54.2, 1.9, 1.5, 10), (52.2, 1.8, 1.3, 6), (44.6, 2.4, 2.0, 0), (42.0, 3.2, 2.2, 0)]]
PAIRS = [(24, 6.8, -5.2, 17, 8.5), (5, 6.6, -8.0, 14, 6.5), (-15, 4.6, -6.4, 11, 6.0)]  # Claw fins: x, side, height, length, breadth
SKIN, BELLY, TOOTH, EYE, RED, SCAR = range(6)


def at(table, x):
    return [np.interp(x, table[:, 0], table[:, k]) for k in (1, 2, 3)]


def build():
    """Points, faces, what each face is made of, and which part each point belongs to (0 body, 1 upper jaw, 2 lower jaw)."""
    v, f, mat, part = [], [], [], []

    def add(points, faces, m, p):
        b = len(v)
        v.extend(points), part.extend([p] * len(points))
        for k, q in enumerate(faces):
            f.append(tuple(b + i for i in q)), mat.append(m[k] if isinstance(m, list) else m)

    def tube(table, step, p, around=20):
        xs = np.linspace(table[0, 0], table[-1, 0], int((table[-1, 0] - table[0, 0]) / step) + 1)
        pts, faces, m = [], [], []
        for x in xs:
            d, w, c = at(table, x)
            for k in range(around):
                a = 2 * math.pi * k / around
                pts.append((x, w / 2 * math.sin(a), c + d / 2 * math.cos(a)))
        for i in range(len(xs) - 1):
            for k in range(around):
                faces.append((i * around + k, i * around + (k + 1) % around, (i + 1) * around + (k + 1) % around, (i + 1) * around + k))
                m.append(BELLY if 0.30 < (k + 0.5) / around < 0.70 or p == 2 and xs[i] < 46 else SKIN)
        for i in (0, len(xs) - 1):
            faces.append(tuple(i * around + k for k in range(around))), m.append(SKIN)
        add(pts, faces, m, p)

    tube(ST, 1.6, 0), tube(UP, 0.8, 1), tube(LOW, 0.8, 2)

    def blade(line, side, m):  # A ragged sheet standing on the back or hanging under the belly
        pts, faces = [], []
        for x, h in line:
            d, _, c = at(ST, x)
            pts += [(x, 0, c + side * (d / 2 - 1)), (x - h * 0.45, 0, c + side * (d / 2 + h))]
        faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)]
        add(pts, faces, m, 0)

    for line in BACK:
        blade(line, 1, SKIN)
    blade(UNDER, -1, BELLY)
    add([(-49, 0, 4), (-54, 0, 6.6), (-60, 0, 6.2), (-58, 0, 2.4), (-60.5, 0, 0.8), (-58.5, 0, -1.4), (-59.5, 0, -5), (-54, 0, -6), (-49, 0, -3.6)], [(0, 1, 2, 3), (0, 3, 4, 5, 8), (8, 5, 6, 7)], SKIN, 0)
    for x, y, z, long, broad in PAIRS:  # Thick at the root, three hard points at the end
        for s in (1, -1):
            out = np.array((-0.72, 0.62 * s, -0.32)) / np.linalg.norm((-0.72, 0.62, -0.32))
            wide = np.array((-0.62, -0.30 * s, -0.72))
            wide -= out * wide.dot(out)
            wide /= np.linalg.norm(wide)
            thick = np.cross(out, wide)
            root = np.array((x, y * s, z))
            edge = [(0, -0.35), (0.55, -0.55), (1.0, -0.62), (0.72, -0.22), (1.05, 0.02), (0.70, 0.22), (0.92, 0.62), (0.5, 0.5), (0, 0.35)]
            pts = [tuple(root + out * long * a + wide * broad * b + thick * q * 1.1 * (1 - 0.85 * a)) for q in (1, -1) for a, b in edge]
            n = len(edge)
            faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
            add(pts, faces, BELLY, 0)
    tips = [[], []]
    for p, row in enumerate(TEETH):
        sign = -1 if p == 0 else 1
        for x, y, long, lean in row:
            d, _, c = at(UP if p == 0 else LOW, x)
            for s in (1, -1):
                a = math.radians(lean)
                foot = np.array((x, y * s * 0.9, c + sign * d * 0.36))
                tip = foot + np.array((math.sin(a), 0, sign * math.cos(a))) * (long + d * 0.14)
                r = 0.16 + 0.09 * long
                add([(foot[0] + r * math.cos(q), foot[1] + r * math.sin(q), foot[2]) for q in np.arange(6) * math.pi / 3] + [tuple(tip)], [(k, (k + 1) % 6, 6) for k in range(6)], TOOTH, p + 1)
                tips[p].append(tip)
    for s in (1, -1):
        for r, m, push in ((1.7, RED, -0.35), (1.15, EYE, 0.45)):
            pts = [(39.0 + r * math.cos(a) * math.cos(b), s * (4.4 + push + r * 0.8 * math.sin(b)), 4.0 + r * math.sin(a) * math.cos(b)) for b in np.linspace(-1.5, 1.5, 7) for a in np.arange(12) * math.pi / 6]
            add(pts, [(12 * i + k, 12 * i + (k + 1) % 12, 12 * i + 12 + (k + 1) % 12, 12 * i + 12 + k) for i in range(6) for k in range(12)], m, 1)
    line = [(33.5, 6.3, 5.0), (31, 7.4, 3.0), (28, 7.75, 1.0), (24.5, 8.5, -1.6)]  # The hunter's scar, behind its left cheek
    add([(x + e * 0.5, y + 0.15, z + e * 0.6) for x, y, z in line for e in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], SCAR, 0)
    return np.array(v, float), f, np.array(mat), np.array(part), [np.array(t) for t in tips]


def smooth(k):
    k = np.clip(k, 0, 1)
    return k * k * (3 - 2 * k)


GRID = np.arange(-62.0, 62.5, 0.5)


def swim(t, much=1.0, beat=1.0, wave=95.0):
    """How far each point of the spine is turned by a gentle swimming wave, in degrees."""
    return much * (1.2 + 13 * smooth((22 - GRID) / 75)) * np.sin(2 * math.pi * (GRID / wave + beat * t)) * (GRID < 200)


def curl(front, back=0.0, at_=4.0):
    """One smooth bend: the head turned `front` degrees to its left, and the tail end swung to the same side by `back`."""
    return front * smooth((GRID - at_) / 28) - back * smooth((at_ - GRID) / 48)


class Pose:
    """A fish at one moment. `hold` is the station on its spine that sits exactly at `spot`, pointing along yaw."""

    def __init__(self, spot, yaw, bend=0.0, jaw=4.0, size=1.0, hold=5.0, pitch=0.0, roll=0.0):
        turn = np.zeros_like(GRID) + bend
        head = GRID > 32
        turn[head] = np.interp(32, GRID, turn)  # The skull doesn't bend
        turn = np.radians(turn - np.interp(hold, GRID, turn))
        self.turn = turn
        path = np.stack([np.concatenate([[0], np.cumsum((g[1:] + g[:-1]) / 2 * 0.5)]) for g in (np.cos(turn), np.sin(turn))], 1)
        self.path = path - [np.interp(hold, GRID, path[:, k]) for k in (0, 1)]
        self.jaw, self.size, self.spot, self.yaw = jaw, size, np.array(spot, float), yaw
        y, p, r = (math.radians(q) for q in (yaw, pitch, roll))
        self.R = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]]) @ np.array([[math.cos(p), 0, -math.sin(p)], [0, 1, 0], [math.sin(p), 0, math.cos(p)]]) @ np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])

    def gape(self, p, part):
        p = np.array(p, float)
        for which, a in ((1, self.jaw * SHARE), (2, -self.jaw * (1 - SHARE))):
            m = part == which
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            x, z = p[m, 0] - HINGE[0], p[m, 2] - HINGE[1]
            p[m, 0], p[m, 2] = HINGE[0] + c * x - s * z, HINGE[1] + s * x + c * z
        return p

    def place(self, p, part=None):
        p = np.atleast_2d(np.array(p, float))
        p = self.gape(p, np.zeros(len(p), int) if part is None else part)
        a = np.interp(p[:, 0], GRID, self.turn)
        x, y = (np.interp(p[:, 0], GRID, self.path[:, k]) for k in (0, 1))
        beyond = np.clip(p[:, 0] - GRID[-1], 0, None)
        local = np.stack([x + beyond * np.cos(a) - p[:, 1] * np.sin(a), y + beyond * np.sin(a) + p[:, 1] * np.cos(a), p[:, 2]], 1)
        return self.spot + self.size * local @ self.R.T

    def bite(self, reach=19.0):
        """The middle of the gap between the jaws, `reach` from the hinge."""
        a = math.radians(self.jaw * (SHARE - 0.5))
        return self.place([(HINGE[0] + reach * math.cos(a), 0, HINGE[1] + reach * math.sin(a))])[0]

    @property
    def facing(self):
        return self.yaw + math.degrees(self.turn[-1])


def depth_inside(prey, points, fins=False):
    """How deep world points sit inside the prey's body, in cm; negative is clear water. Good near the station it is held by."""
    q = (points - prey.spot) @ prey.R / prey.size
    near = np.argmin(((q[:, None, :2] - prey.path[None]) ** 2).sum(2), 1)
    x, off = GRID[near], q[:, :2] - prey.path[near]
    y = -off[:, 0] * np.sin(prey.turn[near]) + off[:, 1] * np.cos(prey.turn[near])
    d, w, c = at(ST, x)
    top, low = c + d / 2, c - d / 2
    if fins:  # Back and belly fins as solid sheets
        for line in BACK:
            a = np.array(sorted(line))
            top = np.where(np.abs(y) < 0.5, np.maximum(top, c + d / 2 + np.interp(x, a[:, 0], a[:, 1], 0, 0)), top)
        a = np.array(sorted(UNDER))
        low = np.where(np.abs(y) < 0.5, np.minimum(low, c - d / 2 - np.interp(x, a[:, 0], a[:, 1], 0, 0)), low)
    edge = np.sqrt(np.clip(1 - (y / (w / 2)) ** 2, 0, None))
    mid, half = (top + low) / 2, (top - low) / 2 * edge
    return np.where((np.abs(y) < w / 2) & (x > GRID[0]) & (x < 60), half - np.abs(q[:, 2] - mid), -np.maximum(np.abs(y) - w / 2, 0) - 0.01) * prey.size
