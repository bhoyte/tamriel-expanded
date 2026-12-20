"""Build an undirected, noded transport network with one design level per junction."""

import math
import numpy as np
import networkx as nx
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from plan_geometry import (
    S,
    boxes,
    Grid,
    ward,
    plan,
    collisions,
    bypass,
    chain,
    length,
    require,
    sample,
    stations,
    obstacles,
)


def roads(x):
    if isinstance(x, list):
        for k in x:
            yield from roads(k)
    elif isinstance(x, dict):
        if "pts_su" in x and "id" in x and ("width_m" in x or "w_m" in x):
            yield x
        else:
            for v in x.values():
                yield from roads(v)


def authored():
    return {
        i["id"]: (i.get("width_m", i.get("w_m")), i["pts_su"])
        for i in roads(ward["placed_assets"])
    }


def traces():
    old = authored()
    merged = {**old, **plan["links"]}
    traces = {}
    for key, (w, pts) in merged.items():
        w = plan["widths_m"].get(key, w)
        pts = plan["overrides"].get(key, pts)
        ctrl = []
        for p in pts:
            if len(collisions(p, p, w / 2 + 0.2)):
                g = Grid(np.subtract(p, 24), np.add(p, 24), w / 2 + 0.4)
                p = g.xy(g.nearest(p))
            if not ctrl or ctrl[-1] != tuple(p):
                ctrl.append(tuple(p))
        pts = ctrl[:1]
        for a, b in zip(ctrl, ctrl[1:]):
            pts.extend(bypass(a, b, w)[1:])
        traces[key] = ("cart" if key in plan["cart"] else "foot", w, pts)
    for key, pts in plan["approaches"].items():
        traces[key] = (
            "west" if key == "CO-1" else "south",
            4 if key == "CO-1" else 4.6,
            list(map(tuple, pts)),
        )
    return traces


def key(p):
    return tuple(round(float(v), 7) for v in p)


def intersect(a, b, c, d):
    def det(u, v):
        return u[0] * v[1] - u[1] * v[0]

    u, v, w = np.subtract(b, a), np.subtract(d, c), np.subtract(c, a)
    den = det(u, v)
    if abs(den) > 1e-9:
        t, f = det(w, v) / den, det(w, u) / den
        if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= f <= 1 + 1e-9:
            yield key(a + t * u)
    elif abs(det(w, u)) < 1e-8:
        for p in (a, b, c, d):
            if all(
                min(x, y) <= z <= max(x, y) and min(s, t) <= z <= max(s, t)
                for x, y, s, t, z in zip(a, b, c, d, p)
            ):
                yield p


def graph(traces):
    sections = [
        (name, a, b, {a, b})
        for name, (_, _, pts) in traces.items()
        for a, b in zip(pts, pts[1:])
    ]
    for i, (_, a, b, s) in enumerate(sections):
        for _, c, d, t in sections[:i]:
            for p in intersect(a, b, c, d):
                s.add(p)
                t.add(p)
    g = nx.Graph()
    for name, a, b, s in sections:
        mode, w, _ = traces[name]
        seq = sorted(s, key=lambda p: length(a, p))
        for u, v in zip(seq, seq[1:]):
            n = math.ceil(length(u, v) / 8)
            nodes = [key(p) for p in np.linspace(u, v, n + 1)]
            for x, y in zip(nodes, nodes[1:]):
                if not g.has_edge(x, y):
                    g.add_edge(x, y, names=[], limit=1, width=0)
                e = g[x][y]
                e["names"].append(name)
                e["limit"] = min(e["limit"], plan["grades_pct"][mode] / 100)
                e["width"] = max(e["width"], w)
    return g


def levels(g):
    """Minimum absolute vertical displacement under two-sided segment grade limits."""
    controls = {
        tuple(map(float, k.split(","))): v for k, v in plan["controls_m"].items()
    }
    require(
        not controls.keys() - g.nodes,
        f"Missing fixed levels {controls.keys() - g.nodes}",
    )
    ids = {p: i for i, p in enumerate(g)}
    n = len(ids)
    rows = []
    rhs = []

    def limit(i, j, a, b, c):
        rows.extend([(len(rhs), i, a), (len(rhs), j, b)])
        rhs.append(c)

    bounds = []
    for p, i in ids.items():
        h = sample(*p)
        bounds.append((controls[p],) * 2 if p in controls else (None, None))
        limit(i, n + i, 1, -1, h)
        limit(i, n + i, -1, -1, -h)
    for a, b, e in g.edges(data=True):
        for x, y in [(a, b), (b, a)]:
            limit(ids[x], ids[y], 1, -1, e["limit"] * length(a, b))
    # Keep the two ascents monotonic in the direction of travel.
    for name in plan["approaches"]:
        pts = plan["approaches"][name]
        for start, end in zip(pts, pts[1:]):
            path = nx.shortest_path(
                g, tuple(start), tuple(end), weight=lambda a, b, e: length(a, b)
            )
            for a, b in zip(path, path[1:]):
                limit(ids[a], ids[b], 1, -1, 0)
    i, j, v = zip(*rows)
    sol = linprog(
        [0] * n + [1] * n,
        A_ub=coo_matrix((v, (i, j))),
        b_ub=rhs,
        bounds=bounds + [(0, None)] * n,
        method="highs",
    )
    require(sol.success, sol.message)
    return dict(zip(g, sol.x[:n]))


def body_clearance(points, vehicle):
    """Screen the rigid cart body in plan. Steering and animal teams are outside this model."""
    centers = np.array(points)[:, :2] * S
    vectors = np.diff(centers, axis=0)
    headings = np.unwrap(np.arctan2(vectors[:, 1], vectors[:, 0]))
    half = (boxes[:, 1] - boxes[:, 0]) * S / 2
    xy = boxes.mean(axis=1) * S
    result = math.inf
    for i, (vec, theta) in enumerate(zip(vectors, headings)):
        dist = float(np.linalg.norm(vec))
        # Straight translation is an oriented rectangle. At the joint, test rotation
        # in one-degree steps, subtracting a bound for the corner arc between samples.
        L = vehicle["vehicle_length_m"] / 2
        W = vehicle["vehicle_width_m"] / 2
        tests = [(centers[i] + vec / 2, theta, L + dist / 2, 0)]
        if i:
            count = math.ceil(abs(math.degrees(theta - headings[i - 1])))
            if count:
                error = math.hypot(L, W) * math.radians(0.5)
                tests.extend(
                    (centers[i], angle, L, error)
                    for angle in np.linspace(headings[i - 1], theta, count + 1)
                )
        for center, angle, front, error in tests:
            x, y = math.cos(angle), math.sin(angle)
            axes = np.array([[1, 0], [0, 1], [x, y], [-y, x]])
            gap = (
                np.abs((xy - center) @ axes.T)
                - half @ np.abs(axes.T)
                - np.array([front, W]) @ np.abs(axes[2:] @ axes.T)
            )
            result = min(result, float(gap.max(axis=1).min()) - error)
    return result


def streets():
    t = traces()
    g = graph(t)
    require(nx.is_connected(g), "Disconnected public routes")
    h = levels(g)
    ix = {p: i for i, p in enumerate(g)}
    edges = []
    for a, b, e in g.edges(data=True):
        dist = length(a, b)
        grade = abs(h[b] - h[a]) / dist
        require(grade <= e["limit"] + 1e-7, "Grade failure " + str(e))
        require(not len(collisions(a, b, e["width"] / 2)), f"Width conflict at {a} {b}")
        pts = stations([a, b])
        delta = np.interp(chain(pts), [0, dist], [h[a], h[b]]) - sample(*pts.T)
        edges.append(
            dict(
                a=ix[a],
                b=ix[b],
                routes=e["names"],
                width_m=e["width"],
                length_m=dist,
                grade_pct=grade * 100,
                min_delta_m=delta.min(),
                max_delta_m=delta.max(),
            )
        )
    baseline = [
        (k, list(obstacles)[j])
        for k, (_, pts) in authored().items()
        for a, b in zip(pts, pts[1:])
        for j in collisions(a, b, -0.05)
    ]
    require(len(set(baseline)) == 14, "Baseline conflicts changed")
    routes = {}
    for name, (mode, w, pts) in t.items():
        sub = nx.Graph((a, b) for a, b, e in g.edges(data=True) if name in e["names"])
        require(
            nx.is_tree(sub) and max(dict(sub.degree).values()) == 2,
            "Route doubles back " + name,
        )
        path = nx.shortest_path(sub, pts[0], pts[-1])
        d = chain(path)
        require(abs(d[-1] - chain(pts)[-1]) < 0.001, "length drift " + name)
        grades = np.diff([h[p] for p in path]) / np.diff(d)
        routes[name] = dict(
            mode=mode,
            width_m=w,
            nodes=[ix[p] for p in path],
            length_m=d[-1],
            rise_m=h[path[-1]] - h[path[0]],
            max_pct=100 * max(abs(grades)),
        )
    # Publish the two entire grade-controlled trips, preserving the market transfer.
    trips = {}
    for name, names in [
        ("West", ["CO-1", "AVE-GATE-G1", "AVE-GATE-MKT", "AVE-WEST"]),
        ("South", ["AV-2", "AVE-G2-SOUTH", "AVE-SOUTH"]),
    ]:
        ids = []
        for k in names:
            seq = routes[k]["nodes"]
            if ids and seq[-1] == ids[-1]:
                seq = seq[::-1]
            require(not ids or ids[-1] == seq[0], name + " missing connection")
            ids += seq[1:] if ids else seq
        trips[name] = ids
    return dict(
        nodes=[[*p, h[p], sample(*p)] for p in g],
        edges=edges,
        routes=routes,
        trips=trips,
        body_clearance_m={
            name: body_clearance([list(g)[i] for i in path], plan["scenario"])
            for name, path in trips.items()
        },
        prior_conflicts=sorted(set(baseline)),
        length_m=sum(e["length_m"] for e in edges),
    )
