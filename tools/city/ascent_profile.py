"""A measured longitudinal section along the walk to the hall. No invented terrain."""

import math
import numpy as np
import networkx as nx
from survey import read, OUT, save
from terrain import sample


def climb(D):
    E = D["streets"]
    s = D["scale"]
    N = D["nodes"]
    G = nx.Graph()
    for u, v, i, length in D["edges"]:
        name, k, *_ = E[i]
        if name in (
            "Western ascent",
            "Plains high street",
            "Water Stair",
            "Sacred circuit",
            "Summit stair",
            "High bridge",
        ):
            G.add_edge(u, v, length=length, kind=k)

    def closest(x, y):
        return min(G, key=lambda n: math.dist(N[n][:2], (x, y)))

    start = closest(66.72, -51.76)
    end = closest(657, 604)
    path = nx.shortest_path(G, start, end, weight="length")
    pts = []
    distance = up = down = 0
    for a, b in zip(path, path[1:]):
        p, q = np.array(N[a]), np.array(N[b])
        length = math.dist(p[:2], q[:2]) * s
        for f in np.linspace(0, 1, math.ceil(length / 2.5), endpoint=False):
            x, y, z = p + f * (q - p)
            pts.append([round(v, 2) for v in (x, y, distance + f * length, z, float(sample(x, y)) * s)])
        distance += length
        up += max(0, q[2] - p[2])
        down += max(0, p[2] - q[2])
    x, y, z = N[end]
    pts.append([x, y, round(distance, 2), z, round(float(sample(np.float64(x), np.float64(y))) * s, 2)])
    result = dict(
        samples=pts,
        length=round(nx.path_weight(G, path, "length"), 1),
        up=round(up, 1),
        down=round(down, 1),
        columns=["eastSU", "northSU", "chainage_m", "deck_m", "exterior_m"],
    )
    return result


if __name__ == "__main__":
    section = climb(read(OUT / "city.json"))
    save("climb.json", section)
    print(section["length"], section["up"], section["down"], len(section["samples"]))
