"""Vertical alignment screen for a shared street supply. No hydraulic capacity claim."""

from functools import lru_cache
from collections import defaultdict
import math


def distribute(P, N, G, scale):
    # Shortest path tree with a penalty on every rise. Split the pipe every ~4 m
    # to find locations for covered chambers. Subdivide only routes in actual use.
    branches = defaultdict(list)
    demand = defaultdict(int)
    pos = {}
    first = None
    for b in P:
        if "feed" not in b:
            continue
        path = b["feed"]["via"]
        first = path[0]
        for a, c in zip(path, path[1:]):
            if c not in branches[a]:
                branches[a].append(c)
        demand[path[-1]] += b["litresPerDay"]
        for v in path:
            pos[v] = N[v]
    graph = defaultdict(list)
    for a, children in branches.items():
        for c in children:
            prev = a
            L = G[a][c]["length"]
            n = math.ceil(L / 4)
            for j in range(1, n + 1):
                v = c if j == n else (a, c, j)
                pos[v] = [x + (y - x) * j / n for x, y in zip(N[a], N[c])]
                graph[prev].append((v, L / n))
                prev = v
    # Trunk at 2 m below deck. Atmospheric tank level 0.5 m below deck.
    # Allocate 2 m loss/km and require at least 0.5 m residual above the pipe
    # at every crest. Forbid static heads above 26 m anywhere along the tree.
    outlets = set(demand)
    dist = {first: 0}

    def downstream(v):
        for w, L in graph[v]:
            assert w not in dist
            dist[w] = dist[v] + L
            downstream(w)
            demand[v] += demand[w]

    downstream(first)
    assert demand[first] == 300000
    INF = 1000000
    decision = {}

    def level(v):
        return pos[v][2] + (3 if v == first else -0.5)

    from survey import watercourses
    from shapely import Point, LineString, STRtree

    wet = STRtree(
        [LineString([p[:2] for p in ps]).buffer((w / 2 + 1.5) / scale) for _, w, ps in watercourses()]
    )

    @lru_cache(None)
    def clear(v):
        if len(wet.query(Point(pos[v][:2]), predicate="intersects")):
            return False
        return all(
            math.dist(pos[v][:2], pt) > 7 for pt in [(464, -53), (477, 144), (484, 220), (277, 258)]
        )

    @lru_cache(None)
    def cost(v, src):
        H = level(src) - pos[v][2] + 2
        residual = H - 0.002 * (dist[v] - dist[src])
        if H > 26 or residual < (0.5 if v not in outlets else 2.0):
            return INF
        keep = sum(cost(w, src) for w, L in graph[v])
        # Discharge to a lower free surface, allowing for the nominal friction budget.
        release = (
            1 + sum(cost(w, v) for w, L in graph[v])
            if residual >= 2.5 and v != first and graph[v] and clear(v)
            else INF
        )
        decision[v, src] = release < keep
        return min(keep, release)

    import sys

    limit = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(limit, 4 * len(pos) + 20))
        total = cost(first, first)
    finally:
        sys.setrecursionlimit(limit)
    if total >= INF:
        raise ValueError("Realign supply or add a higher source")
    drops = []
    ids = {}
    peak = 0
    minimum = 1e5

    def collect(v, src, previous):
        nonlocal peak, minimum
        H = level(src) - pos[v][2] + 2
        residual = H - 0.002 * (dist[v] - dist[src])
        peak = max(peak, H)
        minimum = min(minimum, residual)
        if decision[v, src]:
            previous = previous + [len(drops)]
            drops.append(
                dict(
                    id="BR-%02d" % len(drops),
                    xy=pos[v][:2],
                    waterLevel=round(level(v), 3),
                    incoming=round(H, 3),
                    litresPerDay=demand[v],
                )
            )
            src = v
        if isinstance(v, int):
            ids[v] = previous
        for w, L in graph[v]:
            collect(w, src, previous)

    collect(first, first, [])
    for b in P:
        if "feed" in b:
            b["feed"]["tanks"] = ids[b["node"]]
    return dict(
        source=first,
        drops=drops,
        peak_m=round(peak, 3),
        minResidual_m=round(minimum, 3),
        assumptions="Pipe 2 m under street, 0.5 m covered water level, loss allowance 2 m/km. Static head cap 26 m. Excludes laterals, flows, storage transients and chamber siting conflicts.",
    )
