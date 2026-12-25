"""Compile the local survey into an editable, engine-neutral plan and registered terrain."""

from survey import ROOT, OUT, read, save, watercourses
from plan import anchor, LIMIT, streets, trial, rect, segments, along, at
from scipy.ndimage import distance_transform_edt
from shapely import LineString
import cv2
import math as m
import numpy as np
import networkx as nx
import csv


def earth(E, P, s, W):
    ox, oy = read("pipeline/survey/city/terrain.json")["origin"]
    raw = (
        np.flipud(
            np.load(ROOT / "pipeline/survey/city/terrain.npz")["exterior"][
                -560 - oy : 860 - oy, -240 - ox : 1260 - ox
            ]
        ).copy()
        * s
    )
    assert raw.shape == (1420, 1500)
    np.save(OUT / "bluff.npy", raw)
    target = np.full_like(raw, np.nan)

    def point(p):
        return round(p[0] + 240), round(859 - p[1])

    def ribbon(p, q, width, start, end):
        x, y = point(p)
        u, v = point(q)
        r = width / 2 / s
        X, Y = max(0, int(min(x, u) - r - 2)), max(0, int(min(y, v) - r - 2))
        view = target[Y : max(Y, int(max(y, v) + r + 2)), X : max(X, int(max(x, u) + r + 2))]
        j, i = np.indices(view.shape)
        dx, dy = u - x, v - y
        t = np.clip(((i + X - x) * dx + (j + Y - y) * dy) / max(1, dx * dx + dy * dy), 0, 1)
        mask = (i + X - x - dx * t) ** 2 + (j + Y - y - dy * t) ** 2 <= r * r
        view[mask] = start + (end - start) * t[mask]

    for b in P:
        pad = rect(b["xy"], m.radians(b["yaw"]), (b["w"] + 0.6) / s, (b["d"] + 0.6) / s)
        cv2.fillPoly(target, [np.int32([point(p) for p in pad.exterior.coords])], b["z"] - 0.18)
        curb = along(b["door"], b["station"], b["foundation"]["steps"] * 0.30 / b["run"])
        ribbon(
            b["station"],
            curb,
            1.7,
            b["z"] - 0.26 - b["foundation"]["steps"] * 0.17,
            b["z"] - 0.26 - b["foundation"]["steps"] * 0.17,
        )
        if b["foundation"]["steps"]:
            ribbon(curb, b["door"], 1.7, b["z"] - 0.26 - b["foundation"]["steps"] * 0.17, b["z"] - 0.18)
        if b["ref"]:
            b["anchor"] = anchor(b["ref"])
        b["delta"] = round(b["z"] - float(raw[point(b["xy"])[::-1]]), 2)
    for name, k, w, p, q in E:
        ribbon(p, q, w + 1, p[2] * s - 0.32, q[2] * s - 0.32)
    # Span hollow ground. Leave the valley below the arches.
    target = np.minimum(target, raw + 3.25)
    # Keep the surveyed chasm below the drawbridge open.
    for x, y, r in [(115.6, 257, 19), (584, 550, 21)]:
        cv2.circle(target, point((x, y)), r, float("nan"), -1)
    for name, w, ps in watercourses():
        for p, q in segments(ps):
            ribbon(p, q, w + 1.4, p[2] * s - 1, q[2] * s - 1)
    wet = np.zeros_like(raw, "uint8")
    for name, w, ps in watercourses():
        cv2.polylines(wet, [np.int32([point(p) for p in ps])], False, 1, max(1, round(w / s)))
    np.save(OUT / "wet.npy", wet)
    dist, idx = distance_transform_edt(np.isnan(target), return_indices=True)
    near = target[tuple(idx)]
    mix = np.clip(1 - dist / 47, 0, 1).astype("f")
    ground = raw + (near - raw) * mix * mix * (3 - 2 * mix)
    for r in (15, 6, 2, 0.85):
        weight = np.clip(dist / r, 0, 1).astype("f")
        ground += weight * (cv2.GaussianBlur(ground, (0, 0), r) - ground)
    # A rounded raster endpoint can put a hillside through a tread. Cut back to
    # the exact continuous profile including a one-cell interpolation shoulder.
    for _, kind, width, p, q in E:
        margin = width / (2 * s) + 1.45
        x, y = p[0] + 240, 859 - p[1]
        dx, dy = q[0] - p[0], p[1] - q[1]
        left = max(0, int(min(x, x + dx) - margin))
        top = max(0, int(min(y, y + dy) - margin))
        view = ground[top : int(max(y, y + dy) + margin + 1), left : int(max(x, x + dx) + margin + 1)]
        j, i = np.indices(view.shape)
        u, v = i + left - x, j + top - y
        t = np.clip((dx * u + dy * v) / (dx * dx + dy * dy), 0, 1)
        inside = (u - dx * t) ** 2 + (v - dy * t) ** 2 <= margin**2
        bed = (p[2] + t * (q[2] - p[2])) * s - (0.53 if kind == "steps" else 0.32)
        np.minimum(view, bed, out=view, where=inside)
    np.save(OUT / "grade.npy", ground)
    for wall in W:
        points = []
        for p, q in segments(wall.pop("ps")):
            for i in range(n := m.ceil(m.dist(p, q) * s / 4)):
                points.append(along(p, q, i / n))
        wall["ps"] = [(*v, float(ground[point(v)[::-1]])) for v in points + [q]]
    return ground


def services(P, G, N, s):
    for inside, count in [(True, 1040), (False, 960)]:
        group = [b for b in P if b["inside"] == inside and b["capacity"]]
        for b in group:
            b["homes"] = 1
        spare = sorted(
            ((j / b["capacity"], b["id"], b) for b in group for j in range(1, b["capacity"])),
            key=lambda x: x[:2],
        )
        for _, _, b in spare[: count - len(group)]:
            b["homes"] += 1
    assert sum(b["homes"] for b in P) == 2000
    for b in P:
        b["run"] = m.dist(b["door"], b["station"]) * s
        steps = b["foundation"]["steps"]
        b["link_m"] = b["run"] + steps * (m.hypot(0.3, 0.17) - 0.3)
        b["residents"] = 5 * b["homes"]
    for use, key in [("cistern", "water"), ("collection court", "waste"), ("bakehouse", "bread")]:
        supplies = {b["node"]: b for b in P if b["use"] == use}
        virtual = -1
        for n, b in supplies.items():
            G.add_edge(virtual, n, length=b["link_m"])
        dist, path = nx.single_source_dijkstra(G, virtual, weight="length")
        G.remove_node(virtual)
        for b in P:
            dest = supplies[path[b["node"]][1]]
            b[key] = dict(
                id=dest["id"], walk=round(dist[b["node"]] + b["link_m"], 1), via=path[b["node"]][:0:-1]
            )
            dest["served"] = dest.get("served", 0) + b["residents"]
    for b in P:
        if b["use"] == "cistern":
            b["litresPerDay"] = b["served"] * 30
            b["storage_m3"] = round(b["w"] * b["d"] * 0.55 * 1.2, 2)
            b["outlets"] = max(1, m.ceil(b["litresPerDay"] / (10 * 60 * 10 * 0.65)))

    # Test the detour via the metalled incline, using only cart links up to transfer.
    def locate(xy):
        return min(G, key=lambda i: m.dist(N[i][:2], xy))

    # Covered supply follows the street easement. Cost discourages re-climbs.
    # Report static head (no assumed relief). A high value flags a break tank study.
    header = locate((657, 604))
    transfer = next(b for b in P if b["use"] == "night soil transfer")
    for b in P:
        if b["use"] == "cistern":
            path = nx.shortest_path(
                G, header, b["node"], weight=lambda i, j, e: e["length"] + 40 * max(0, N[j][2] - N[i][2])
            )
            b["feed"] = dict(
                via=path,
                length=round(nx.path_weight(G, path, "length"), 1),
                staticHead=round(N[header][2] + 3 - b["z"], 1),
                regain=round(sum(max(0, N[j][2] - N[i][2]) for i, j in segments(path)), 1),
            )
        if b["use"] == "collection court":
            path = nx.shortest_path(G, b["node"], transfer["node"], weight="length")
            b["haul"] = dict(
                to=transfer["id"],
                via=path,
                length=round(nx.path_weight(G, path, "length"), 1),
                dailyKg=round(b["served"] * 1.2),
                steps=any(G[i][j]["kind"] == "steps" for i, j in segments(path)),
            )
    cart = nx.subgraph_view(G, filter_edge=lambda a, b: G[a][b]["kind"] == "cart")
    meal = []

    def trip(a, b, title, g=G):
        via = nx.shortest_path(g, a, b, weight="length")
        meal.append(
            dict(
                title=title,
                via=via,
                length=round(nx.path_weight(G, via, "length"), 1),
                rise=round(sum(max(0, N[j][2] - N[i][2]) for i, j in segments(via)), 1),
            )
        )

    def house(name):
        return next(b["node"] for b in P if b["title"] == name)

    gate = locate((464, -53))
    oven = next(b for b in P if b["id"] == next(t["bread"]["id"] for t in P if t["num"] == 6))
    trip(house("Pelagia Farm"), house("Pelagia mill"), "Farm to mill", cart)
    trip(house("Pelagia mill"), gate, "Flour by cart", cart)
    trip(gate, oven["node"], "Fresh teams at the gate")
    trip(oven["node"], house("The Bannered Mare"), "Bread for the inn")
    return meal


def compile_plan():
    E = streets()
    tests = []
    selected = None
    for s in (1.15, 1.25, 1.3, 1.35, 1.4, 1.45):
        result, model = trial(s, E)
        tests.append(result)
        if s == 1.4:
            selected = model
    s = 1.4
    P, W, G, N, F = selected
    assert tests[4]["sites"] == 34
    meal = services(P, G, N, s)
    earth(E, P, s, W)
    spans = {}
    for i, (name, k, w, p, q) in enumerate(E):
        l = LineString([p[:2], q[:2]])
        for stream, width, ps in watercourses():
            for a, b in segments(ps):
                r = LineString([a[:2], b[:2]])
                x = l.intersection(r)
                if x.is_empty:
                    continue
                deck = along(p, q, l.project(x, normalized=True))
                z = along(a, b, r.project(x, normalized=True))[2]
                angle = m.atan2(q[1] - p[1], q[0] - p[0])
                L = (width + 3) / abs(m.sin(angle - m.atan2(b[1] - a[1], b[0] - a[0])))
                spans[tuple(deck[:2])] = dict(
                    edge=i,
                    water=stream,
                    xy=deck[:2],
                    angle=angle,
                    w=w,
                    length=L,
                    z=deck[2] * s,
                    free=round((deck[2] - z) * s, 2),
                )

    def xyz(p, z):
        return [round(v, 4) for v in ((p[0] - 477) * s, (p[1] - 144) * s, z - 77.44 * s)]

    for b in P:
        b["xyz"] = xyz(b["xy"], b["z"])
        b["entrance"] = xyz(b["door"], b["z"])
        b["ue_cm"] = [round(v * k, 2) for v, k in zip(b["xyz"], (100, -100, 100))]
        b["ue_yaw"] = -b["yaw"]
        b["eaves"] = dict(citadel=18, temple=10, windmill=12, **{"mead hall": 9}).get(
            b["use"], b["f"] * 3 + 0.5
        )
        b["ridge"] = b["eaves"] + min(14, min(b["w"], b["d"]) * 0.55)
    with (OUT / "properties.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            "id title use street ward homes residents width depth eaves ridge east north up yaw ue_x_cm ue_y_cm ue_z_cm ue_yaw door_e door_n door_z node".split()
        )
        for b in P:
            writer.writerow(
                [b[k] for k in "id title use street ward homes residents w d eaves ridge".split()]
                + [*b["xyz"], b["yaw"], *b["ue_cm"], b["ue_yaw"], *b["entrance"], b["node"]]
            )
    data = dict(
        schema="WR/3.0",
        scale=s,
        origin=[477, 144, 77.44],
        frame="xy,door,station,anchor in east/north survey units; z in metres above survey datum. xyz and entrance in metres relative to market. ue_cm in centimetres E/S/up. yaw degrees CCW from east along frontage; door at local -Y. Nodes xSU,ySU,zMetres. edges from,to,street index,lengthMetres. Street and water polylines xyz SU. Wall points xSU,ySU,zMetres. Crossing angle radians.",
        trials=tests,
        buildings=P,
        nodes=N,
        edges=F,
        streets=E,
        limits=LIMIT,
        walls=W,
        water=watercourses(),
        crossings=list(spans.values()),
        meal=meal,
    )
    data["market"] = dict(
        well=[473, 151],
        stalls=[
            dict(xy=at((477, 144), m.radians(j), r), a=m.radians(j), w=2.8, d=3.35)
            for r, j in [
                (8, 0),
                (8, 260),
                (8, 290),
                (11.6, 0),
                (11.6, 20),
                (11.6, 100),
                (11.6, 120),
                (11.6, 140),
                (11.6, 250),
                (11.6, 270),
                (11.6, 290),
                (11.6, 340),
            ]
        ],
    )
    from headworks import distribute

    data["supply"] = distribute(P, N, G, s)
    print("pressure breaks", len(data["supply"]["drops"]), data["supply"]["peak_m"])
    from works import schedule

    schedule(data)
    save("city.json", data)
    print(
        tests[4],
        [(x["title"], x["length"]) for x in meal],
        len(spans),
        min(x["free"] for x in spans.values()),
    )
    print(
        "service walks",
        [
            (k, np.percentile([b[k]["walk"] for b in P if b["homes"]], [50, 95, 100]))
            for k in ["water", "bread", "waste"]
        ],
    )


if __name__ == "__main__":
    compile_plan()
