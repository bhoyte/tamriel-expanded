"""Foundation schedules, door proposals and walkable water easements for the Plains."""

import math
import numpy as np
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from plan_geometry import (
    S,
    Grid,
    sites,
    sample,
    terrain,
    bounds,
    plan,
    collisions,
    require,
    water,
    length,
)


def pads():
    result = {}
    for name, site in sites.items():
        lo, hi = terrain(site)
        base = site["ue5_cm"][2] / 100
        kind = "level sill"
        if hi - lo > 0.5:
            kind = "retained pad"
        if hi - lo > 2:
            kind = "stepped plinth"
        if hi - lo > 4:
            kind = "split undercroft"
        # Bound extreme cuts and fills, leaving headroom on the low side of steep sites.
        floor = float(np.clip(base, lo + 0.35 * (hi - lo), hi - 0.25 * (hi - lo)))
        if name == "D6-G1-GATE":
            floor = 75.5
            kind = "open arch"
        if name == "MKT-SERVICE":
            floor = 77.6
            kind = "open court"
        a, b = bounds(site)
        cells = []
        if hi - lo > 0.5:
            # Stair the support base to the low corner of each clipped terrain interval.
            x, y = [
                np.linspace(lower, r, math.ceil((r - lower) * S / 3) + 1)
                for lower, r in zip(a, b)
            ]
            for left, right in zip(x, x[1:]):
                for low, high in zip(y, y[1:]):
                    low_z, high_z = terrain(
                        dict(
                            ue5_cm=[60 * (left + right), 60 * (low + high)],
                            dims_m=[S * (right - left), S * (high - low)],
                        )
                    )
                    bottom = math.floor((min(low_z, floor) - 0.3) * 4) / 4
                    cells.append([left, low, right, high, bottom, high_z])
        result[name] = dict(
            kind=kind,
            bounds=[a.tolist(), b.tolist()],
            low=lo,
            high=hi,
            floor=floor,
            prior=base,
            cut_m=max(0, hi - floor),
            support_m=max(0, floor - lo),
            cells=cells,
            residents=site["residents"],
        )
    return result


def taps():
    return {
        t["id"]: tuple(plan["heads_su"].get(t["id"], t["xy"]))
        for t in water["standpipes"]
    }


def circulation(street):
    grid = Grid([161, -68], [636, 267], 0.45)
    height = sample(grid.x, grid.y)
    # Interpolate the street surface across its width, choosing the closest centreline.
    near = np.full(height.shape, np.inf)
    center = []
    for e in street["edges"]:
        a, b = [np.array(street["nodes"][e[k]][:3]) for k in ("a", "b")]
        if min(a[0], b[0]) < 175 or min(a[1], b[1]) < -60:
            continue
        center.extend(np.linspace(a[:2], b[:2], 8))
        margin = e["width_m"] / 2 / S
        x, y = np.floor((np.minimum(a, b)[:2] - margin) * 2 - grid.o).astype(int)
        X, Y = np.ceil((np.maximum(a, b)[:2] + margin) * 2 - grid.o).astype(int) + 1
        loc = np.s_[max(0, y) : Y, max(0, x) : X]
        u, v = grid.x[loc] - a[0], grid.y[loc] - a[1]
        i, j, k = b - a
        f = np.clip((u * i + v * j) / (i * i + j * j), 0, 1)
        d = np.hypot(u - f * i, v - f * j)
        mask = (d <= margin) & (d < near[loc])
        height[loc][mask] = a[2] + f[mask] * k
        near[loc][mask] = d[mask]
    sources = {
        grid.nearest(p): k
        for k, p in taps().items()
        if 180 < p[0] < 600 and -50 < p[1] < 230
    }
    require(
        all(grid.xy(i) == taps()[k] for i, k in sources.items()), "Blocked standpipe"
    )
    cost = grid.graph(np.ones_like(height), height)
    dist, prev, root = dijkstra(
        cost,
        indices=list(sources),
        directed=False,
        min_only=True,
        return_predecessors=True,
    )
    return grid, height, sources, dist, prev, root, cKDTree(center)


def walks(street, pads):
    grid, height, sources, dist, prev, root, tree = circulation(street)
    result = {}
    for name, pad in pads.items():
        if not pad["residents"]:
            continue
        a, b = np.array(pad["bounds"])
        options = []
        for axis in [0, 1]:
            for sign in [-1, 1]:
                for f, offset in [
                    (f, r)
                    for f in [0.5, 0.25, 0.75, 0.15, 0.85]
                    for r in [0.85, 1.8, 3, 5, 7, 9, 11]
                ]:
                    door = a + f * (b - a)
                    door[axis] = a[axis] if sign < 0 else b[axis]
                    q = door.copy()
                    q[axis] += sign * offset
                    col, row = np.rint(q * 2 - grid.o).astype(int)
                    if not grid.free[row, col]:
                        continue
                    i = row * grid.x.shape[1] + col
                    start = grid.xy(i)
                    # Door lies exactly on its own wall. The outward connector must be clear.
                    if (
                        sign * (start[axis] - door[axis]) <= 0
                        or len(collisions(door, start, -0.001))
                        or not np.isfinite(dist[i])
                    ):
                        continue
                    dz = height.flat[i] - pad["floor"]
                    if abs(dz) > 0.55 * length(door, start):
                        continue
                    lead = math.hypot(length(door, start), dz)
                    score = (
                        dist[i]
                        + lead * 1.8
                        + 2 * abs(dz)
                        + 0.3 * S * tree.query(start)[0]
                    )
                    options.append((score, i, lead, door.tolist()))
        require(bool(options), "No entrance " + name)
        _, i, lead, door = min(options)
        pts = [[*door, pad["floor"]]]
        j = i
        while j >= 0:
            pts.append([*grid.xy(j), height.flat[j]])
            j = prev[j]
        require(pts[-1][:2] == list(taps()[sources[root[i]]]), "Tap mismatch")
        delta = np.diff(pts, axis=0)
        slope = np.abs(delta[:, 2]) / np.linalg.norm(delta[:, :2] * S, axis=1)
        result[name] = dict(
            tap=sources[root[i]],
            walk_m=lead + dist[i],
            points=pts,
            stairs=bool(max(slope) > 0.12),
            max_pct=max(slope) * 100,
        )
    return result
