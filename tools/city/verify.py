"""Independent checks on the delivered artifacts. No rebuild or engine required."""

from survey import OUT, read, PINS
from plan import public, LIMIT, at, segments, rect
import math as m
import shapely as sh
from shapely import LineString, Point
import numpy as np
from scipy.ndimage import map_coordinates
from terrain import RAW, sample
from collections import Counter
import csv
import networkx as nx
import json
from PIL import Image
import struct, hashlib

D = read(OUT / "city.json")
P = D["buildings"]
s = D["scale"]
E = D["streets"]
N = D["nodes"]
ids = {b["id"]: b for b in P}
assert len(ids) == len(P)
assert {b["num"] for b in P if b.get("num")} | {1, 5, 14} == set(range(1, 27))
assert sum(b["residents"] for b in P) == 10000
assert sum(b["residents"] for b in P if b["inside"]) == 5200
assert sum(b["capacity"] for b in P) == 2224
G = nx.Graph()
for u, v, i, L in D["edges"]:
    G.add_edge(u, v, length=L, i=i)
    assert abs(m.hypot(m.dist(N[u][:2], N[v][:2]) * s, N[u][2] - N[v][2]) - L) < 0.001
assert nx.is_connected(G)
for xy, z in PINS.items():
    assert any(tuple(p[:2]) == xy and abs(z * s - p[2]) < 0.0001 for p in N)
for name, k, w, p, q in E:
    assert abs(p[2] - q[2]) <= LIMIT[k] * m.dist(p[:2], q[:2]) + 1e-5
for name, w, ps in D["water"]:
    assert all(a[2] > b[2] for a, b in segments(ps))
assert all(b["free"] > 2 for b in D["crossings"])
ground = np.load(OUT / "grade.npy")


def h(p):
    return ground[859 - round(p[1]), 240 + round(p[0])]


def via(t):
    result = nx.path_weight(G, t["via"], "length")
    if "length" in t:
        assert abs(result - t["length"]) < 0.1
    return result


for t in D["meal"]:
    via(t)
for t in D["meal"][:2]:
    assert all(E[G[a][b]["i"]][1] == "cart" for a, b in segments(t["via"]))
reservations, walls, inside = public(E, s)
foot = [rect(b["xy"], m.radians(b["yaw"]), (b["w"] + 0.8) / s, (b["d"] + 0.8) / s) for b in P]
plots = sh.STRtree(foot)
blocked = sh.STRtree(reservations)
deepest = 0
for i, b in enumerate(P):
    assert list(plots.query(foot[i], predicate="intersects")) == [i]
    assert not len(blocked.query(foot[i], predicate="intersects"))
    assert b["homes"] <= b["capacity"]
    assert b["inside"] == inside.contains(Point(b["xy"]))
    assert h(b["xy"]) <= b["z"] and h(b["door"]) <= b["z"] + 0.01

    x, y = b["xy"]
    assert abs(float(RAW[859 - round(y), 240 + round(x)]) * s + b["delta"] - b["z"]) < 0.006
    assert abs(b["delta"]) < 5
    u, v = np.meshgrid(
        np.linspace(-b["w"] / 2, b["w"] / 2, 31), np.linspace(-b["d"] / 2, b["d"] / 2, 41)
    )
    angle = m.radians(b["yaw"])
    heights = (
        sample(
            x + (u * m.cos(angle) - v * m.sin(angle)) / s, y + (u * m.sin(angle) + v * m.cos(angle)) / s
        )
        * s
    )
    deepest = max(deepest, np.max(np.abs(heights - b["z"])))
    assert np.max(np.abs(heights - b["z"])) < (10 if b["ref"] else 6.25), (b["title"], b["id"])
    assert abs(N[b["node"]][2] + b["foundation"]["steps"] * 0.17 - b["z"]) < 0.001
    assert m.dist(b["station"], N[b["node"]][:2]) < 0.001
    assert m.dist(at(b["xy"], m.radians(b["yaw"]), 0, -b["d"] / 2 / s), b["door"]) < 1e-5
    path = LineString([b["station"], b["door"]]).buffer(0.72 / s)
    assert set(plots.query(path, predicate="intersects")) == {i}
    for t, u in [("water", "cistern"), ("bread", "bakehouse"), ("waste", "collection court")]:
        dest = ids[b[t]["id"]]
        assert dest["use"] == u and b[t]["via"][0] == b["node"] and b[t]["via"][-1] == dest["node"]
        assert abs(via(b[t]) + b["link_m"] + dest["link_m"] - b[t]["walk"]) < 0.1
    for k in ["feed", "haul"]:
        if k in b:
            via(b[k])
for key, use in [("water", "cistern"), ("bread", "bakehouse"), ("waste", "collection court")]:
    supply = [b for b in P if b["use"] == use]
    assert sum(b["served"] for b in supply) == 10000
    for b in supply:
        assert b["served"] == sum(t["residents"] for t in P if t[key]["id"] == b["id"])
    G.add_edges_from([(-1, b["node"], dict(length=b["link_m"])) for b in supply])
    dist = nx.single_source_dijkstra_path_length(G, -1, weight="length")
    G.remove_node(-1)
    for b in P:
        assert abs(dist[b["node"]] + b["link_m"] - b[key]["walk"]) < 0.1
assert sum(b.get("litresPerDay", 0) for b in P) == 300000
assert sum(b.get("haul", {}).get("dailyKg", 0) for b in P) == 12000
occupied = [LineString([p[:2], q[:2]]).buffer(w / 2 / s) for n, k, w, p, q in E]
occupied.extend(LineString([p[:2] for p in ps]).buffer(w / 2 / s) for _, w, ps in D["water"])
for b in D["market"]["stalls"]:
    stall = rect(b["xy"], b["a"], b["w"] / s, b["d"] / s)
    assert not any(stall.intersects(x) for x in occupied)
    assert not len(plots.query(stall, predicate="intersects"))
    occupied.append(stall)
assert not any(Point(D["market"]["well"]).buffer(1.5 / s).intersects(x) for x in occupied)
for g, a in [((185, 142), 0), ((464, -53), m.pi / 2), ((115.6, 247), m.pi / 2), ((-9, 224), m.pi / 2)]:
    for side in [-1, 1]:
        assert not len(
            plots.query(Point(at(g, a, 0, side * 7.25 / s)).buffer(4 / s), predicate="intersects")
        )
with (OUT / "Whiterun.glb").open("rb") as f:
    magic, ver, n, L, kind = struct.unpack("<4sIII4s", f.read(20))
    assert magic == b"glTF" and ver == 2 and kind == b"JSON"
    meta = json.loads(f.read(L))
    placed = {b["extras"]["id"]: b for b in meta["nodes"] if "id" in b.get("extras", {})}
    assert placed.keys() == ids.keys()
    for id, b in ids.items():
        obj = placed[id]
        x, y, z = b["xyz"]
        assert obj["extras"]["use"] == b["use"]
        assert m.dist(obj["translation"], (x, z, -y)) < 0.001
ue = read(OUT / "ue_check.json")
assert ue["actors"] == len(P) and ue["maxDoorErrorCm"] < 1
assert (OUT / "WhiterunTerraces/Content/City/WhiterunLots.umap").stat().st_size > 1000000
assert (OUT / "Whiterun.blend").stat().st_size > 1000000
hashes = set()
for i in range(1, 9):
    file = OUT / (str(i) + ".webp")
    with Image.open(file) as img:
        assert img.size == (6000, 5680)
    hashes.add(hashlib.sha256(file.read_bytes()).hexdigest())
assert len(hashes) == 8
viewer = (OUT.parent / "Whiterun-Terrain.html").read_text(encoding="utf8")
payload = json.JSONDecoder().raw_decode(viewer.split("const data=", 1)[1])[0]
for k in D:
    assert D[k] == payload[k], k
assert payload["climb"] == read(OUT / "climb.json")
old = {b["id"]: b for b in read(OUT.parent / "whiterun-city/city.json")["buildings"]}
flow = read(OUT / "allocation.json")
prior = D["review"]
assert len(prior) == 205 and {r["id"] for r in prior} == {
    i for i, v in old.items() if abs(v["delta"]) > 12
}
with (OUT / "205-sites.csv").open(encoding="utf-8-sig", newline="") as f:
    assert [r["id"] for r in csv.DictReader(f)] == [r["id"] for r in prior]
received = Counter()
for i, shares in flow.items():
    assert i in old and all(k in ids and isinstance(v, int) and v > 0 for k, v in shares.items())
    received.update(shares)
assert all(received[i] == b["homes"] for i, b in ids.items())
assert all(sum(flow.get(i, {}).values()) == b["homes"] for i, b in old.items())
assert sum(r["homes"] for r in prior) == 460
for r in prior:
    prev = old[r["id"]]
    dest = ids[r["to"]]
    assert r["delta"] == prev["delta"] and r["afterDelta"] == dest["delta"]
    assert r["allocations"] == flow[r["id"]] and r["homes"] == prev["homes"]
    if prev["ref"]:
        assert dest["id"] == prev["id"]
    elif r["homes"]:
        assert r["to"] in r["allocations"]
    else:
        assert dest["use"] == prev["use"]
print(
    "205 sites reconciled, households",
    sum(received.values()),
    "independent footprint maximum",
    round(deepest, 2),
)
for name, k, w, p, q in E:
    x, y, z = np.linspace(p, q, max(61, int(m.dist(p, q) * s * 2))).T
    dx, dy = np.subtract(q, p)[:2]
    for offset in np.linspace(-0.5, 0.5, 5):
        f = offset * w / (s * m.hypot(dx, dy))
        bed = map_coordinates(ground, [859 - y - f * dx, 240 + x - f * dy], order=1)
        assert (bed < z * s - 0.1).all(), (name, k, max(bed - z * s))
print(
    "Verified",
    len(P),
    "plots,",
    len(G),
    "nodes,",
    G.number_of_edges(),
    "links,",
    len(placed),
    "GLB IDs,",
    ue["actors"],
    "UE envelopes and 8 plates.",
)
print(
    "Grade review:",
    sum(abs(b["delta"]) > 12 for b in P),
    "centres beyond 12 m. Open head range:",
    np.percentile([b["feed"]["staticHead"] for b in P if "feed" in b], [0, 100]),
)

S = D["supply"]
assert len(S["drops"]) == 19 and S["peak_m"] <= 26 and S["minResidual_m"] >= 0.5
for i, j in enumerate(S["drops"]):
    assert j["litresPerDay"] == sum(
        b["litresPerDay"] for b in P if "feed" in b and i in b["feed"]["tanks"]
    )
    assert all(
        LineString([p[:2] for p in ps]).distance(Point(j["xy"])) * s > w / 2 + 1
        for _, w, ps in D["water"]
    )
    assert any(n["name"] == j["id"] for n in meta["nodes"])
assert sum(b["capacity"] for b in P if abs(b["delta"]) <= 12) == 2224
print(
    "Supply screen",
    len(S["drops"]),
    "breaks, peak",
    S["peak_m"],
    "m, low residual",
    S["minResidual_m"],
    "m",
)
