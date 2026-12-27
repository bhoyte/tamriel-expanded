"""Check routes against the real shapes of the game's rock and cliff pieces.

Pieces are enlarged with the terrain, because they are part of the landform.
Shapes are read from the player's own files and never written out.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from engine.adapters import meshes
from engine.adapters import skyrim as sk

FOLDERS = ("landscape/rocks/", "landscape/mountains/", "landscape/dirtcliffs/")


def turn(rot):
    """Game placement: clockwise about each axis, heading first."""
    (cx, cy, cz), (sx, sy, sz) = np.cos(rot), -np.sin(rot)
    x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return x @ y @ z


def speckle(tri, gap):
    """Points covering triangles so that neighbours are at most about `gap` apart."""
    long = np.linalg.norm(tri - np.roll(tri, 1, 1), axis=2).max(1)
    parts = np.maximum(1, np.ceil(long / gap)).astype(int)
    out = []
    for n in np.unique(parts):
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        keep = i + j <= n
        w = np.stack([i[keep], j[keep], n - i[keep] - j[keep]], 1) / n
        out.append((w @ tri[parts == n]).reshape(-1, 3))
    return np.concatenate(out) if out else np.empty((0, 3))


def pieces(refs, load, factor, datum, low, high, folders=FOLDERS):
    """Triangles in metres for every enabled piece from these folders reaching the box. Rock and cliffs unless told otherwise."""
    size = {}
    middle, half = (np.array(low) + high) / 2, (np.array(high) - low) / 2
    for r in refs:
        model = (r.get("model") or "").lower().replace("\\", "/")
        if r["disabled"] or r["enable_parent"] or not model.startswith(folders):
            continue
        tri = load(model)
        if tri is None or not len(tri):
            continue
        if model not in size:
            size[model] = np.linalg.norm(tri, axis=2).max()
        away = abs(np.array(r["game_xyz"][:2]) * factor - middle) - half
        if away.max() > size[model] * r["scale"] * factor:
            continue
        at = np.array(r["game_xyz"]) - [0, 0, datum]
        tri = (tri @ turn(np.array(r["rot_rad"])).T * r["scale"] + at) * factor
        lo, hi = tri.min((0, 1)), tri.max((0, 1))
        if (lo[:2] < high).all() and (hi[:2] > low).all():
            yield r, tri


def rock_top(refs, load, factor, datum, low, high, step, folders=FOLDERS):
    """Highest rock surface in each cell, and which piece it belongs to."""
    shape = np.ceil((np.array(high) - low) / step).astype(int)[::-1]
    top = np.full(shape, -np.inf)
    owner = np.full(shape, -1)
    names = []
    for r, tri in pieces(refs, load, factor, datum, low, high, folders):
        near = (tri[:, :, :2].max(1) > low).all(1) & (tri[:, :, :2].min(1) < high).all(1)
        p = speckle(tri[near], step * 0.7)
        j, i = ((p[:, :2] - low) / step).astype(int).T
        ok = (p[:, :2] >= low).all(1) & (i < shape[0]) & (j < shape[1])
        i, j, z = i[ok], j[ok], p[ok, 2]
        mine = np.full(shape, -np.inf)
        np.maximum.at(mine, (i, j), z)
        better = mine > top
        top[better] = mine[better]
        owner[better] = len(names)
        names.append([r["name"], r["form_id"]])
    return top, owner, names


@lru_cache
def library():
    return meshes.library(sk.DEFAULT_ESM.parent)


def relief(refs, data, terrain, low, high, step):
    """Rock surface height above the ground, per cell. Empty cells are -inf."""
    top, owner, names = rock_top(refs, data["load"], data["factor"], data["datum"], low, high, step)
    x = low[0] + (np.arange(top.shape[1]) + 0.5) * step
    y = low[1] + (np.arange(top.shape[0]) + 0.5) * step
    ground = terrain(np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)).reshape(top.shape)
    return dict(rel=top - ground, ground=ground, owner=owner, names=names, low=np.array(low, float), step=step)


def touching(r, strip):
    """Tallest rock above ground across each station of a (n, m, 2) strip."""
    j, i = np.moveaxis(((strip - r["low"]) / r["step"]).astype(int), -1, 0)
    if min(i.min(), j.min()) < 0 or i.max() >= r["rel"].shape[0] or j.max() >= r["rel"].shape[1]:
        raise ValueError("Route leaves the checked area")
    return r["rel"][i, j]


def clearance(r, D, xy, width, limit):
    """Length of route whose cleared strip touches rock, and the pieces involved."""
    v = np.gradient(xy, axis=0)
    side = v[:, ::-1] * [-1, 1] / np.linalg.norm(v, axis=1)[:, None]
    strip = xy[:, None] + side[:, None] * np.linspace(-width / 2, width / 2, 13)[None, :, None]
    high = touching(r, strip)
    worst = high.max(1)
    length = np.append(np.diff(D), 0)
    j, i = np.moveaxis(((strip - r["low"]) / r["step"]).astype(int), -1, 0)
    hit = np.unique(r["owner"][i, j][high > limit])
    return dict(
        rock_height_limit_m=limit,
        blocked_m=float(length[worst > limit].sum()),
        blocked_1m_m=float(length[worst > 1].sum()),
        tallest_m=float(max(0, worst.max())),
        pieces=[r["names"][k] for k in hit if k >= 0],
    )


def footprint(r, points, limit):
    """Share of a pad or yard under rock, and the pieces standing on it."""
    high = touching(r, points)
    j, i = np.moveaxis(((points - r["low"]) / r["step"]).astype(int), -1, 0)
    hit = np.unique(r["owner"][i, j][high > limit])
    return dict(
        covered_pct=float((high > limit).mean() * 100),
        tallest_m=float(max(0, high.max())),
        pieces=[r["names"][k] for k in hit if k >= 0],
    )


def search(r, open_ground, start, stop, bearing, c):
    """Cheapest route with height, heading and rock clearance solved together.

    Cells are `c["cell_m"]` apart with sixteen headings. Tread height moves in
    half metres and stays within 3 m of the ground.
    """
    from scipy.ndimage import distance_transform_edt
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra

    size, low, g = c["cell_m"], r["low"], r["step"]
    clear = distance_transform_edt(r["rel"] <= c["rock_m"]) * g
    ny, nx = (np.array(clear.shape) * g / size).astype(int)
    x, y = (low[k] + (np.arange(n) + 0.5) * size for k, n in enumerate((nx, ny)))
    P = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
    at = lambda p: tuple(((p - low) / g).astype(int)[:, ::-1].T)
    ground = r["ground"][at(P)]
    ok = (clear[at(P)] > c["clear_m"]) & open_ground(P)
    moves = []
    for q in range(4):
        for a, b in [(2, 0), (2, 1), (1, 1), (1, 2)]:
            for _ in range(q):
                a, b = -b, a
            moves.append((a, b))
    angle = np.array([np.arctan2(b, a) for a, b in moves])
    wrap = lambda t: abs((t + np.pi) % (2 * np.pi) - np.pi)
    ids = np.arange(nx * ny).reshape(ny, nx)
    base = np.round(ground * 2).astype(int)
    reach, m, n = 6, 13, 16
    number = np.full(nx * ny, -1)
    number[ok] = np.arange(ok.sum())
    rows, cols, costs = [], [], []
    for k, (a, b) in enumerate(moves):
        i, j = np.mgrid[max(0, -b) : ny - max(0, b), max(0, -a) : nx - max(0, a)]
        u, v = ids[i, j].ravel(), ids[i + b, j + a].ravel()
        run = size * np.hypot(a, b)
        good = ok[u] & ok[v]
        for q in (0.25, 0.5, 0.75):
            good &= clear[at(P[u] * (1 - q) + P[v] * q)] > c["clear_m"]
        u, v = u[good], v[good]
        middle = r["ground"][at((P[u] + P[v]) / 2)]
        most = int(c["grade"] * run * 2)
        for offset in range(-reach, reach + 1):
            here = base[u] + offset
            for change in range(-most, most + 1):
                there = here + change - base[v] + reach
                off = (here + change) / 2 - ground[v]
                half = (here + change / 2) / 2 - middle
                s = (there >= 0) & (there < m) & (abs(off) < 3) & (abs(half) < 3)
                weight = run * (1 + (off[s] ** 2 + half[s] ** 2) / 3)
                for h in range(n):
                    bend = wrap(angle[k] - angle[h])
                    if bend < 0.9:
                        rows.append(((number[u[s]] * m + offset + reach) * n + h).astype(np.int32))
                        cols.append(((number[v[s]] * m + there[s]) * n + k).astype(np.int32))
                        costs.append((weight + c["turn_cost"] * bend**2).astype(np.float32))
    total = ok.sum() * m * n
    graph = csr_matrix((np.concatenate(costs), (np.concatenate(rows), np.concatenate(cols))), shape=(total, total))
    near = lambda p: int(np.where(ok, np.linalg.norm(P - p[:2], axis=1), np.inf).argmin())
    level = lambda q, h: int(np.clip(round(h * 2) - base[q] + reach, 0, m - 1))
    a, b = near(start), near(stop)
    first = (number[a] * m + level(a, start[2])) * n + int(wrap(angle - np.arctan2(bearing[1], bearing[0])).argmin())
    dist, before = dijkstra(graph, indices=first, return_predecessors=True)
    last = (number[b] * m + level(b, stop[2])) * n
    last += int(dist[last : last + n].argmin())
    if not np.isfinite(dist[last]):
        raise ValueError("No route clears the rock within this grade")
    way = [last]
    while way[-1] != first:
        way.append(before[way[-1]])
    return P[np.flatnonzero(ok)[np.array(way[::-1]) // n // m]]


def ease(p, start, stop, bearing, spacing, sigma):
    """Even spacing and slightly rounded corners."""
    from scipy.ndimage import gaussian_filter1d

    p = np.vstack([start[:2], p[1:-1], stop[:2]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, d[-1], round(d[-1] / spacing) + 1)
    out = np.column_stack([gaussian_filter1d(np.interp(q, d, a), sigma, mode="nearest") for a in p.T])
    out[0], out[-1] = p[0], p[-1]
    out[1] = out[0] + np.array(bearing) * spacing
    return out


def survey(s, box):
    """Rock relief over a box, using the regional survey already loaded."""
    from engine import freight as f

    origin, z, step, *_ = s.plot["haul_surface"]
    data = dict(load=library(), factor=s.factor, datum=s.datum)
    terrain = lambda p: f.sample(z, np.array(origin), step, p)[0]
    return relief(s.plot["regional_context"][0], data, terrain, box[:2], box[2:], 0.5)


def main(city):
    """Search for the pack trail line and print it for `line_m` in city.yaml."""
    from engine import freight as f
    from engine import options as op

    s, _ = f.build(city)
    base = f.screen(s)
    opt = s.spec["access_options"]["routes"]["pack"]
    origin, z, step, obs, tan, *_ = s.plot["haul_surface"]
    original, path, *_ = s.plot["haul"]
    pad = op.yard(s, path, base["road_ids"])
    c = opt["rock_search"]
    r = survey(s, c["box_m"])
    start = [*path[0], original[2][0]]
    stop = [*pad["entry_m"], pad["level_m"]]

    def free(p):
        ok = (f.sample(obs, np.array(origin), step, p)[0] > c["setback_m"]) & (p[:, 0] > c["west_m"])
        for x, y, reach in c["avoid_m"]:
            ok &= np.linalg.norm(p - [x, y], axis=1) > reach
        return ok

    line = ease(search(r, free, start, stop, tan, c), start, stop, tan, c["node_m"], c["round"])
    print("line_m:", [[round(float(v), 1) for v in p] for p in line])


if __name__ == "__main__":
    import sys

    main(sys.argv[1])
