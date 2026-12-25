"""Build the registered street, water, property and service model. Metres unless marked SU."""

from survey import SITES, VALLEY, TITLES, PIVOT, PINS, wall_paths, routes, watercourses
import math as m, collections, itertools, hashlib
import shapely as sh
from shapely import Point, LineString, Polygon
import numpy as np
import networkx as nx
from scipy.optimize import linprog
from terrain import evaluate, target
from scipy.sparse import lil_matrix, vstack, hstack, eye, csr_matrix


LIMIT = dict(cart=0.08, lane=0.12, pack=0.19, steps=0.57, bridge=0.045)


def along(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def at(o, a, x, y=0):
    return (o[0] + x * m.cos(a) - y * m.sin(a), o[1] + x * m.sin(a) + y * m.cos(a))


def rect(o, a, w, d):
    return Polygon(
        [at(o, a, x * w, y * d) for x, y in [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]]
    )


def segments(ps):
    return zip(ps, ps[1:])


def streets():
    source = [
        (LineString([p[:2], q[:2]]), name, kind, w, p, q)
        for name, kind, w, ps in routes()
        for p, q in segments(ps)
    ]
    tree = sh.STRtree([s[0] for s in source])
    E = []
    pref = {}
    for line in sh.get_parts(sh.union_all([s[0] for s in source])):
        for p, q in segments(list(line.coords)):
            l, name, kind, w, a, b = source[tree.nearest(Point(along(p, q, 0.5)))]
            p, q = [tuple(round(x, 5) for x in c) for c in (p, q)]
            if p == q:
                continue
            for k in p, q:
                old = along(a, b, l.project(Point(k), normalized=True))[2]
                pref[k] = old if name == "Western ascent" else target(*k) + 0.25
            E.append((p, q, name, kind, w))
    assert not PINS.keys() - pref.keys(), PINS.keys() - pref.keys()
    ids = {k: i for i, k in enumerate(pref)}
    n = len(ids)
    A = lil_matrix((2 * (len(E) + n), 2 * n))
    B = []

    def diff(i, j, d):
        for sign in [-1, 1]:
            t = len(B)
            A[t, i] = sign
            if j < n:
                A[t, j] = -sign
                B.append(d)
            else:
                A[t, j] = -1
                B.append(sign * d)

    for p, q, _, kind, _ in E:
        diff(ids[p], ids[q], m.dist(p, q) * LIMIT[kind])
    for p, i in ids.items():
        diff(i, n + i, pref[p])
    # Penalise excessive departures along the complete street, not just its endpoints.
    tests = []
    clear = []
    for p, q, name, kind, w in E:
        L = m.dist(p, q)
        if name not in ("Western ascent", "High bridge"):
            for t in np.linspace(0, 1, 2 + m.ceil(L / 9))[1:-1]:
                tests.append((p, q, t, target(*along(p, q, t))))
        line = LineString([p, q])
        for _, _, ps in watercourses():
            for a, b in segments(ps):
                river = LineString([a[:2], b[:2]])
                hit = line.intersection(river)
                if not hit.is_empty:
                    clear.append(
                        (
                            p,
                            q,
                            line.project(hit, normalized=True),
                            along(a, b, river.project(hit, normalized=True))[2] + 2.1,
                        )
                    )

    def coefficients(rows):
        M = lil_matrix((len(rows), 2 * n))
        for j, (p, q, t, h) in enumerate(rows):
            M[j, ids[p]] = 1 - t
            M[j, ids[q]] = t
        return M.tocsr(), np.array([r[3] for r in rows])

    M, Z = coefficients(tests)
    C, R = coefficients(clear)
    base = vstack((A, -C))
    k = len(Z)
    mat = vstack(
        [hstack([base, csr_matrix((base.shape[0], k))]), hstack([M, -eye(k)]), hstack([-M, -eye(k)])]
    )
    fit = linprog(
        [0] * n + [1] * n + [1.7] * k,
        mat,
        np.r_[B, -R, Z + 3.5, -Z + 3.5],
        bounds=[(PINS[p], PINS[p]) if p in PINS else (None, None) for p in pref] + [(0, None)] * (n + k),
    )
    if not fit.success:
        G = nx.Graph()
        for p, q, name, k, w in E:
            G.add_edge(p, q, weight=m.dist(p, q) * LIMIT[k])
        for p, q in itertools.combinations(PINS, 2):
            if nx.shortest_path_length(G, p, q, "weight") < abs(PINS[p] - PINS[q]) - 1e-4:
                print(p, q, nx.shortest_path(G, p, q, "weight"))
        raise ValueError(fit.message)
    return [
        (name, k, w, (*p, float(fit.x[ids[p]])), (*q, float(fit.x[ids[q]]))) for p, q, name, k, w in E
    ]


# Road reservations include the full width. Clip masonry first, then allocate frontage.
def public(E, s):
    roads = [LineString([p[:2], q[:2]]).buffer((w / 2 + 0.45) / s, quad_segs=4) for _, _, w, p, q in E]
    wet = [
        LineString([p[:2] for p in ps]).buffer((w / 2 + 1) / s, quad_segs=4)
        for _, w, ps in watercourses()
    ]
    curtain, mid, crown, _, outer, inner = wall_paths()
    holes = sh.union_all(roads + wet).buffer(1.5 / s)
    walls = []
    reserve = roads + wet
    for name, w, h, ps in [
        ("Curtain", 3.6, 9, curtain + [curtain[0]]),
        ("Wind terrace", 2.5, 5, mid),
        ("Cloud terrace", 3, 6, crown),
        ("Outer bailey", 2, 3, outer),
        ("Gate court", 2.4, 5, inner),
    ]:
        for part in sh.get_parts(LineString(ps).difference(holes)):
            if part.length * s < 3:
                continue
            walls.append(dict(name=name, w=w, h=h, ps=list(part.coords)))
            reserve.append(part.buffer((w / 2 + 2.4) / s))
    for p, r in [
        ((477, 144), 16),
        ((484, 327), 26),
        ((185, 142), 10),
        ((464, -53), 10),
        ((625, 324), 3),
        ((647, 447), 7),
    ]:
        reserve.append(Point(p).buffer(r / s))
    return reserve, walls, Polygon(curtain)


def district(p, inside):
    x, y = p
    if inside.contains(Point(p)):
        if y > 510:
            return "Cloud"
        if x > 580 and y > 220:
            return "Companions"
        if y > 270 - 0.1 * x:
            return "Wind"
        return "Plains"
    if y < -320 or (x > 865 and y > 75):
        return "Farms"
    if x < 220:
        return "Stables"
    if x < 570:
        return "Southbridge"
    return "Millbank"


def anchor(ref):
    return tuple(map(float, ref[5:].split(","))) if ref.startswith("mark:") else PIVOT[ref][:2]


def UID(key):
    return hashlib.sha1(key.encode()).hexdigest()[:9].upper()


def position(E, s):
    reserve, walls, inside = public(E, s)
    base = sh.STRtree(reserve)
    bins = collections.defaultdict(list)
    props = []

    def keys(poly):
        x, y, X, Y = poly.bounds
        return itertools.product(
            range(int(x // 30), int(X // 30) + 1), range(int(y // 30), int(Y // 30) + 1)
        )

    def put(
        i, t, side, w, d, f, use, title=None, num=None, ref=None, setback=2, angle=None, probe=False
    ):
        name, k, r, p, q = E[i]
        station = along(p, q, t)
        a = (
            angle
            if angle is not None
            else m.atan2(q[1] - p[1], q[0] - p[0]) + (m.pi if side == -1 else 0)
        )
        door = at(station, a, 0, (r / 2 + setback) / s)
        c = at(door, a, 0, d * 0.5 / s)
        plot = rect(c, a, (w + 1.8) / s, (d + 1.8) / s)
        if len(base.query(plot, predicate="intersects")):
            return
        path = LineString([door, at(station, a, 0, (r / 2 + (2.22 if num == 18 else 1.38)) / s)]).buffer(
            0.75 / s
        )
        if len(base.query(path, predicate="intersects")):
            return
        for shape in [plot, path]:
            if any(shape.intersects(item) for key in keys(shape) for item in bins[key]):
                return
        ward = district(c, inside)
        if not title and ward in ("Cloud", "Companions", "Farms"):
            return
        if num and not inside.contains(plot):
            return
        if (
            not title
            and name
            in (
                "Plains high street",
                "Wind ascent",
                "Market crescent",
                "Sun street",
                "East lane",
                "South gate road",
                "Weavers row",
                "Hall lane",
                "West ridge",
                "Gate watch",
            )
            and not inside.contains(plot)
        ):
            return
        fit = evaluate(c, a, w, d, station[2] * s, s, bool(title))
        if not fit:
            return
        if probe:
            return fit
        for obj in (plot, path):
            for key in keys(obj):
                bins[key].append(obj)
        key = title or (name + " " + str([round(v, 3) for v in station[:2]]) + str(side))
        record = dict(
            id="WR-" + UID(key),
            foundation=fit,
            title=title,
            num=num,
            ref=ref,
            ward=ward,
            use=use,
            w=w,
            d=d,
            f=f,
            xy=c,
            yaw=m.degrees(a) % 360,
            z=station[2] * s + fit["steps"] * 0.17,
            door=door,
            street=name,
            edge=i,
            t=t,
            station=station[:2],
        )
        if ref:
            record["shift"] = round(m.dist(c, anchor(ref)) * s, 1)
        props.append(record)
        return True

    choices = {
        26: ["High bridge"],
        18: ["Forge stair"],
        19: ["Forge stair"],
        15: ["Temple approach", "Clan street", "Upper gardens", "Hall lane"],
        25: ["Hall lane", "Wool walk"],
        13: ["Plains high street", "Smiths court"],
        12: ["Plains high street", "Breezehome row", "Smiths court"],
        6: ["Market crescent", "East lane", "Inn lane"],
        3: ["Huntsman row", "Plains high street", "Plains upper"],
        17: ["Orators walk"],
        7: ["East watch", "East tier steps", "Plains upper"],
        2: ["Gate watch", "Plains high street", "Huntsman row"],
    }
    for n, title, (ref, w, d, f, use) in [
        (n, TITLES[n], SITES[n])
        for n in [26, 18, 19, 15, 25, 13, 12, 6, 3, 17, 7, 2, 24, 20, 16, 21, 22, 23, 10, 8, 4, 9, 11]
    ] + [(None, title, x) for title, *x in VALLEY]:
        dst = anchor(ref)
        opts = []
        for i, (name, k, r, p, q) in enumerate(E):
            if n in choices and name not in choices[n]:
                continue
            if n not in choices and k in ("bridge", "steps") and use != "undercroft":
                continue
            if use == "windmill" and name not in (
                "Farm road",
                "Coopers walk",
                "Mill lane",
                "East farm track",
            ):
                continue
            L = m.dist(p[:2], q[:2])
            if m.dist(p[:2], dst) > 135 + L:
                continue
            for side in (1, -1):
                a = m.atan2(q[1] - p[1], q[0] - p[0]) + (m.pi if side == -1 else 0)
                if n == 26:
                    if q[:2] != (657, 604) or side != 1:
                        continue
                    a = -m.pi * 0.25
                if n == 18 and (p[:2] != (625, 324) or side != -1):
                    continue
                for j in range(round(L / 2) + 1):
                    t = j / max(1, round(L / 2))
                    for gap in [5, 8, 12, 16, 21] if n == 26 else [2.6, 6, 11, 15]:
                        c = at(along(p, q, t), a, 0, (r / 2 + gap + d / 2) / s)
                        score = m.dist(c, dst) * s + gap * 0.17 + abs(q[2] - p[2]) / L * w * 0.6
                        if n == 26 and t != 1:
                            continue
                        if score > 70:
                            continue
                        if n == 18 and t > 0:
                            continue
                        # A small displacement costs less than a tall podium.
                        dz = abs(target(*c) - along(p, q, t)[2]) * s
                        opts.append((score + 1.65 * dz, i, t, side, gap, a))
        best = None
        for score, i, t, side, gap, a in sorted(opts):
            if best and score > best[0]:
                break
            fit = put(i, t, side, w, d, f, use, title, n, ref, gap, a, True)
            if not fit:
                continue
            peak = max(fit["cut"], fit["fill"])
            penalty = score + 2.4 * fit["mean"] + max(0, peak - 5) ** 2 * 1.8
            if not best or penalty < best[0]:
                best = (penalty, i, t, side, gap, a)
        if best:
            _, i, t, side, gap, a = best
            assert put(i, t, side, w, d, f, use, title, n, ref, gap, a)
        else:
            print("UNSITED", title)
    banned = (
        "Western ascent",
        "Crown walk",
        "Sacred circuit",
        "High bridge",
        "Underforge walk",
        "Jorrvaskr court",
        "White River road",
        "South causeway",
        "East farm track",
        "Farm road",
        "Meadery track",
    )
    rng = np.random.default_rng(98)
    for i, (name, k, r, p, q) in enumerate(E):
        L = m.dist(p[:2], q[:2]) * s
        grade = abs(q[2] - p[2]) * s / L
        if k in ("steps", "bridge") or name in banned or grade > 0.139 or L < 8:
            continue
        if name == "Mill climb" and p[1] > -70:
            continue
        # Keep the approach pasture, mill clearance and river freight apron open.
        for side in [1, -1]:
            if (
                name
                in (
                    "Western road",
                    "Drovers lane",
                    "Farrier row",
                    "Mill climb",
                    "Malt lane",
                    "Coopers walk",
                )
                and side == -1
            ):
                continue
            if name == "Southbridge row" and side == 1:
                continue
            if name == "Western road" and p[0] < -100:
                continue
            j = 2.0
            while j < L - 5:
                w = float(rng.choice([7.5, 8, 8.5, 9, 9.5, 10, 10.5]))
                d = float(rng.choice([11, 12, 13, 13.5, 14]))
                f = (
                    3
                    if k == "cart"
                    or (
                        p[0] > 240
                        and p[0] < 575
                        and 0 < p[1] < 420
                        and grade < 0.11
                        and rng.random() < 0.65
                    )
                    or name
                    in (
                        "Market crescent",
                        "Huntsman row",
                        "Plains upper",
                        "Breezehome row",
                        "South gate road",
                    )
                    else 2
                )
                if j + w / 2 > L:
                    break
                if put(i, (j + w / 2) / L, side, w, d, f, "house", setback=2.2):
                    j += w + 2.25
                else:
                    j += 2.2
    return props, walls, inside


def programme(P, E, s):
    # Reserve complete structures before calculating homes. A frontage is a finite resource.
    def allocate(use, xy, filter_fn=lambda b: True):
        b = min(
            (b for b in P if not b["title"] and b["use"] == "house" and filter_fn(b)),
            key=lambda b: m.dist(xy, b["xy"]),
        )
        b.update(
            use=use,
            title=use.capitalize() + " · " + b["ward"],
            f=2 if use in ("granary", "infirmary", "hostel", "guildhall") else 1,
        )

    for use, xy in [
        ("granary", (464, -65)),
        ("granary", (490, -165)),
        ("granary", (325, 132)),
        ("granary", (687, -176)),
        ("freight exchange", (464, -53)),
        ("hay loft", (4, -60)),
        ("stock pens", (140, -103)),
        ("cartwright", (89, -64)),
        ("wool exchange", (400, 110)),
        ("hostel", (130, -50)),
        ("infirmary", (418, 371)),
        ("guildhall", (306, 391)),
        ("bath house", (458, 235)),
        ("cloth hall", (314, 77)),
        ("kiln", (795, -125)),
        ("charcoal store", (564, -176)),
        ("timber yard", (780, -145)),
        ("fish market", (479, -170)),
        ("carters inn", (300, -135)),
        ("night soil transfer", (404, -160)),
    ]:
        allocate(
            use,
            xy,
            (lambda b: E[b["edge"]][1] == "cart")
            if use in ("granary", "freight exchange", "timber yard", "night soil transfer")
            else (lambda b: True),
        )
    # Spread public services by actual walking distances. Start with a market oven,
    # then cover the most isolated occupied frontages before assigning shop trades.
    G, nodes, edges = network(P, E, s)
    for kind, title, limit, seed in [
        ("bakehouse", "Bakehouse", 232, (517, 99)),
        ("collection court", "Collection court", 242, (413, 36)),
        ("fuel shed", "Fuel shed", 260, (258, 110)),
        ("cistern", "Conduit house", 120, (477, 144)),
    ]:
        dist = {}
        for _ in range(155):
            candidates = [b for b in P if b["use"] == "house"]
            b = (
                min(candidates, key=lambda b: m.dist(seed, b["xy"]))
                if not dist
                else max(candidates, key=lambda b: dist.get(b["node"], 1e6))
            )
            if dist.get(b["node"], 1e6) < limit:
                break
            b.update(use=kind, title=title + " · " + b["ward"], f=1)
            for n, l in nx.single_source_dijkstra_path_length(G, b["node"], weight="length").items():
                dist[n] = min(dist.get(n, 1e6), l)
    for b in P:
        if b["use"] == "house":
            k = int(b["id"][3:7], 16)
            if k % 5 == 1 or (b["street"] in ("Market crescent", "Plains high street") and k % 4):
                trades = {
                    "Wind": [
                        "scrivener",
                        "tailor",
                        "bookbinder",
                        "embroiderer",
                        "cloth dealer",
                        "woodcarver",
                        "furrier",
                        "messenger",
                        "jeweller",
                        "candle shop",
                        "herb seller",
                        "lodgings",
                    ],
                    "Plains": [
                        "clothier",
                        "cobbler",
                        "chandler",
                        "grocer",
                        "weaver",
                        "potter",
                        "brewer",
                        "draper",
                        "currier",
                        "brass worker",
                        "locksmith",
                        "basketmaker",
                        "cheesemonger",
                        "butcher",
                        "fishmonger",
                        "cheesemonger",
                        "vintner",
                        "poulterer",
                        "cutler",
                        "haberdasher",
                        "tavern",
                        "fruit seller",
                        "furrier",
                        "innkeeper",
                    ],
                    "Stables": [
                        "saddler",
                        "wheelwright",
                        "harness shop",
                        "ostler",
                        "hay merchant",
                        "drover",
                        "cart hire",
                        "tack shop",
                        "leather merchant",
                    ],
                    "Millbank": ["cooper", "joiner", "miller"],
                    "Southbridge": ["porter lodge", "ropemaker", "cooper"],
                }[b["ward"]]
                b["use"] = trades[k // 5 % len(trades)]
                b["mixed"] = True
            b["title"] = b["use"].capitalize() + " · " + b["street"]
        floors = b["f"] - 1 if b.get("mixed") else b["f"] if b["use"] == "house" else 0
        b["capacity"] = (
            int(b["w"] * b["d"] * floors * 0.78 / 50)
            if floors
            else int(b["use"] in ("dwelling", "factor", "broker", "produce", "clan hall"))
        )
        b["homes"] = 0
        b["phase"] = (
            5
            if b["ref"] and b["use"] not in ("honey store", "malt house")
            else 7
            if b["use"] == "house"
            else 6
        )
    return G, nodes, edges


def network(P, E, s):
    G = nx.Graph()
    nodes = []
    lookup = {}
    edges = []

    def node(v):
        key = tuple(round(x, 5) for x in v[:2])
        if key not in lookup:
            lookup[key] = len(nodes)
            nodes.append([*key, round(v[2] * s, 5)])
        return lookup[key]

    for i, (name, k, w, p, q) in enumerate(E):
        stops = {0: node(p), 1: node(q)}
        for b in P:
            if b["edge"] == i:
                b["node"] = stops[b["t"]] = node(along(p, q, b["t"]))
        for a, b in segments(sorted(stops)):
            u, v = stops[a], stops[b]
            if u == v:
                continue
            run = m.dist(nodes[u][:2], nodes[v][:2]) * s
            length = m.hypot(run, nodes[u][2] - nodes[v][2])
            G.add_edge(u, v, length=length, kind=k, street=name)
            edges.append([u, v, i, round(length, 4)])
    assert nx.is_connected(G)
    return G, nodes, edges


def trial(s, E):
    P, W, I = position(E, s)
    G, N, F = programme(P, E, s)
    for b in P:
        b["inside"] = I.contains(Point(b["xy"]))
    a, b = [sum(x["capacity"] for x in P if x["inside"] == inside) for inside in (True, False)]
    counts = dict(
        scale=s,
        sites=sum(bool(x["ref"]) for x in P),
        plots=len(P),
        inside=a,
        outside=b,
        at95=int(0.95 * (a + b)) * 5,
        shift=round(np.mean([x["shift"] for x in P if x["ref"]]), 1),
    )
    return counts, (P, W, G, N, F)
