"""Shared geometry for the M1 proposal. XY survey units, Z and dimensions in metres."""

import hashlib
import math
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from plains_placements import ROOT, placements, read, require

STATE = ROOT / "state"
OUT = ROOT / "pipeline/urban/whiterun-engineering"
plan = read(STATE / "engineering_plan.json")
for name, digest in read(STATE / "engineering_inputs.json").items():
    content = (ROOT / name).read_bytes()
    if not name.endswith(".png"):
        content = content.replace(b"\r\n", b"\n")
    require(
        hashlib.sha256(content).hexdigest() == digest,
        "Review source change before rebuilding M1: " + name,
    )
water, fort, anchors, ward = [
    read(STATE / (name + ".json"))
    for name in (
        "layer2_hydrology",
        "layer3_fortifications",
        "layer4a_anchors",
        "layer4_conveyance",
    )
]
require(
    read(STATE / "districts.json")
    == fort["districts"]
    == anchors["districts"]
    == ward["districts_12"],
    "district drift",
)
_, sites = placements()
require(
    all(i["yaw"] % 180 == 0 for i in sites.values()),
    "rotated site needs polygon survey",
)
S = plan["meters_per_su"]
require(S == 1.2, "review survey scale")
z = (
    np.asarray(
        Image.open(OUT.parent / "ue5-layer3/Whiterun_L3_Graded_Heightmap_16bit.png")
    ).astype(float)
    * 260
    / 65535
    - 20
)


def sample(x, y):
    u, v = x + 240, 860 - y
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    f, g = u - i, v - j
    return (
        z[j, i] * (1 - f - g)
        + z[j, i + 1] * f
        + z[j + 1, i] * g
        + np.maximum(0, f + g - 1)
        * (z[j, i] + z[j + 1, i + 1] - z[j + 1, i] - z[j, i + 1])
    )


def length(a, b):
    return math.dist(a, b) * S


def chain(pts):
    return np.cumsum([0] + [length(a, b) for a, b in zip(pts, pts[1:])])


def stations(points):
    """Every slope break of the triangular terrain, including diagonals."""
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        u, v = np.asarray(a), np.asarray(b)
        ks = set()
        for x, y in zip([*u, u[0] - u[1]], [*v, v[0] - v[1]]):
            for i in range(math.floor(min(x, y)) + 1, math.ceil(max(x, y))):
                k = round(float((i - x) / (y - x)), 10)
                if 0 < k < 1:
                    ks.add(k)
        out.extend(u + k * (v - u) for k in sorted(ks))
        out.append(b)
    return np.array(out, float)


def terrain(row):
    x, y = np.array(row["ue5_cm"][:2]) / 120
    w, d = np.array(row["dims_m"][:2]) / 2.4
    left, right, low, high = x - w, x + w, y - d, y + d
    X, Y = (
        np.arange(np.ceil(left), np.floor(right) + 1),
        np.arange(np.ceil(low), np.floor(high) + 1),
    )
    # diagonals are x-y = integer in SU
    pts = [(i, j) for i in X for j in Y]
    for i in (left, right):
        pts.extend(
            (i, j)
            for j in [
                low,
                high,
                *Y,
                *np.arange(np.ceil(low - i), np.floor(high - i) + 1) + i,
            ]
        )
    for j in (low, high):
        pts.extend(
            (i, j)
            for i in [*X, *np.arange(np.ceil(left - j), np.floor(right - j) + 1) + j]
        )
    h = sample(*np.array(pts).T)
    return float(h.min()), float(h.max())


def bounds(site):
    center = np.array(site["ue5_cm"][:2]) / 120
    half = np.array(site["dims_m"][:2]) / 2.4
    return np.array([center - half, center + half])


# Replace the solid stable proxy with a paved freight court. G1 is a controlled opening.
obstacles = {
    k: bounds(v) for k, v in sites.items() if k not in ("MKT-SERVICE", "D6-G1-GATE")
}
boxes = np.array(list(obstacles.values()))


def collisions(a, b, pad_m=0):
    """Closed square buffers conservatively include round joins and both end caps."""
    lo = boxes[:, 0] - pad_m / S
    hi = boxes[:, 1] + pad_m / S
    enter, leave = np.zeros(len(lo)), np.ones(len(lo))
    for j in range(2):
        d = b[j] - a[j]
        if abs(d) < 1e-10:
            leave[(lo[:, j] > a[j]) | (hi[:, j] < a[j])] = -1
        else:
            u, v = (lo[:, j] - a[j]) / d, (hi[:, j] - a[j]) / d
            enter = np.maximum(enter, np.minimum(u, v))
            leave = np.minimum(leave, np.maximum(u, v))
    return np.flatnonzero(enter <= leave)


class Grid:
    """Half-SU survey lattice with conservative obstacle clearance."""

    def __init__(self, lo, hi, clearance):
        self.o = np.floor(np.array(lo) * 2)
        w, h = np.ceil(np.array(hi) * 2 - self.o).astype(int) + 1
        self.x, self.y = np.meshgrid(
            *[(np.arange(n) + a) / 2 for n, a in zip((w, h), self.o)]
        )
        self.free = np.ones((h, w), bool)
        for lower, r in boxes:
            x, y = np.maximum(0, np.ceil((lower - clearance / S) * 2 - self.o)).astype(
                int
            )
            X, Y = np.maximum(0, np.floor((r + clearance / S) * 2 - self.o) + 1).astype(
                int
            )
            self.free[y:Y, x:X] = False

    def nearest(self, pt):
        col, row = np.rint(np.array(pt) * 2 - self.o).astype(int)
        if self.free[row, col]:
            return row * self.x.shape[1] + col
        return int(
            np.argmin(
                np.where(
                    self.free, (self.x - pt[0]) ** 2 + (self.y - pt[1]) ** 2, np.inf
                )
            )
        )

    def graph(self, cost, height=None):
        idx = np.arange(self.x.size).reshape(self.x.shape)
        edges = []
        for dr, dc in [(1, 0), (0, 1), (1, 1), (1, -1)]:
            a = idx[: len(idx) - dr, max(-dc, 0) : idx.shape[1] - max(dc, 0)]
            b = a + dr * idx.shape[1] + dc
            ok = self.free.flat[a] & self.free.flat[b]
            if dr and dc:
                ok &= self.free.flat[a + dc] & self.free.flat[b - dc]
            a, b = a[ok], b[ok]
            dist = math.hypot(dr, dc) * S / 2
            if height is not None:
                dz = height.flat[a] - height.flat[b]
                ok = np.abs(dz) <= dist * 0.55 + 1e-8
                a, b, dist = a[ok], b[ok], np.hypot(dist, dz[ok])
            edges.append((a, b, dist * (cost.flat[a] + cost.flat[b]) / 2))
        a, b, w = map(np.concatenate, zip(*edges))
        return coo_matrix((w, (a, b)), shape=(idx.size, idx.size)).tocsr()

    def xy(self, i):
        return (float(self.x.flat[i]), float(self.y.flat[i]))


def bypass(a, b, width):
    r = width / 2 + 0.08
    if not len(collisions(a, b, r)):
        return [a, b]
    grid = Grid(np.minimum(a, b) - 32, np.maximum(a, b) + 32, r + 0.08)
    # Penalise distance from the authored alignment. Preserve original controls when clear.
    k = np.clip(
        ((grid.x - a[0]) * (b[0] - a[0]) + (grid.y - a[1]) * (b[1] - a[1]))
        / math.dist(a, b) ** 2,
        0,
        1,
    )
    cost = (
        1
        + np.hypot(grid.x - a[0] - k * (b[0] - a[0]), grid.y - a[1] - k * (b[1] - a[1]))
        * 0.04
    )
    start, end = grid.nearest(a), grid.nearest(b)
    d, prev = dijkstra(
        grid.graph(cost), directed=False, indices=start, return_predecessors=True
    )
    require(np.isfinite(d[end]), f"Blocked corridor {a} to {b}")
    route = []
    while end != start:
        route.append(grid.xy(end))
        end = prev[end]
    route = [a] + route[::-1] + [b]
    out = [a]
    i = 0
    while i < len(route) - 1:
        i = next(
            j
            for j in range(len(route) - 1, i, -1)
            if not len(collisions(out[-1], route[j], r))
        )
        out.append(route[i])
    return out
