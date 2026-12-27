"""Could one burning building light the next one?

python -m engine.firegap riverwood

Uses the real walls on S12, not the plots on S4. A burning building is a set of flat faces, walls and roof up to the
ridge, all giving off heat at once. The heat that reaches each neighbour's walls is added up face by face.
Bare wood catches from a spark or flame after about ten minutes at 12.6 kW per square metre (RW-HIST-100).
Writes atlas/data/firegap.json (local only).
"""

import itertools
import json
import sys

import numpy as np

from engine import rooms
from engine.atlas import paths
from engine.schema import load_yaml

LIGHTS = 12.6         # kW/m2 on the neighbour
BURNING = (84, 168)   # kW/m2 leaving a building with a small or a large store of fuel. The report's own two figures
FARTHEST_M = 25


def faces(b, spot, step=0.8):
    """Every wall of a building as small patches: middle, outward direction, area and height above water."""
    mid, right, out = (np.array(spot[k]) for k in ("middle_m", "right", "out"))
    wide, deep = b["size"]
    zero = spot["floor_m"] or 0.0
    at = lambda x, y: mid + right * (x - wide / 2) + out * (deep / 2 - y)
    spots, ways, areas, walls = [], [], [], []
    for s in b["shells"]:
        if s["walls"] == "none":
            continue
        (x0, x1), (y0, y1) = s["x"], s["y"]
        top, ridge = s.get("top", 2.5), s.get("ridge", s.get("top", 2.5))
        for p, q, way in ((at(x0, y0), at(x1, y0), out), (at(x1, y1), at(x0, y1), -out), (at(x0, y1), at(x0, y0), -right), (at(x1, y0), at(x1, y1), right)):
            long = np.hypot(*(q - p))
            n, m = max(2, round(long / step)), max(2, round(ridge / step))
            u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(m) + 0.5) / m)
            xy = p + (q - p) * u.reshape(-1, 1)
            z = v.ravel() * ridge
            spots.append(np.column_stack([xy, zero + z]))
            ways.append(np.tile(way, (len(z), 1)))
            areas.append(np.full(len(z), long * ridge / len(z)))
            walls.append(z <= top)
    return np.vstack(spots), np.vstack(ways), np.concatenate(areas), np.concatenate(walls)


def heat(burning, target, power, spot):
    """Most heat on any patch of each of the target's walls, in kW/m2."""
    p, n, a, _ = burning
    q, m, _, wall = target
    q, m = q[wall], m[wall]
    d = q[:, None] - p[None]
    r2 = (d**2).sum(2)
    r = np.sqrt(r2)
    leave = (d[:, :, :2] * n[None]).sum(2) / r
    land = -(d[:, :, :2] * m[:, None]).sum(2) / r
    share = np.where((leave > 0) & (land > 0), leave * land / (np.pi * r2) * a[None], 0).sum(1)
    out, right = np.array(spot["out"]), np.array(spot["right"])
    sides = dict(front=out, back=-out, left=-right, right=right)
    return {k: float(power * min(share[m @ w > 0.9].max(initial=0), 1)) for k, w in sides.items()}


def run(city):
    out, drafts = paths(city)
    cfg = load_yaml(drafts / "buildings.yaml")
    spots = {b["id"]: b for b in json.loads((out / "data/rooms.json").read_text(encoding="utf-8"))["buildings"]}
    shape = {n: faces(rooms.build(n, cfg), s) for n, s in spots.items() if any(q["walls"] != "none" for q in rooms.build(n, cfg)["shells"])}
    plaster = {n: b.get("plaster", []) for n, b in cfg["buildings"].items()}
    pairs = []
    for a, b in itertools.combinations(shape, 2):
        if np.hypot(*(np.array(spots[a]["middle_m"]) - spots[b]["middle_m"])) > 45:
            continue
        gap = np.hypot(*(shape[a][0][:, None, :2] - shape[b][0][None, :, :2]).transpose(2, 0, 1)).min()
        if gap > FARTHEST_M:
            continue
        for x, y in ((a, b), (b, a)):
            if "stone" in (spots[x]["walls"], spots[y]["walls"]):  # Stone walls under turf neither burn like this nor catch
                continue
            hot = heat(shape[x], shape[y], BURNING[0], spots[y])
            low = max(hot.values())
            covered = plaster.get(y, [])
            pairs.append(dict(
                burning=x, next_to_it=y, walls_apart_m=round(float(gap), 1), heat_kw_m2=[round(low, 1), round(low * BURNING[1] / BURNING[0], 1)],
                walls_that_would_light=[k for k, v in hot.items() if v > LIGHTS], plastered=covered,
                lights=any(v > LIGHTS and k not in covered for k, v in hot.items()), may_light=low * BURNING[1] / BURNING[0] > LIGHTS,
            ))
    pairs.sort(key=lambda p: -p["heat_kw_m2"][0])
    result = dict(lights_at_kw_m2=LIGHTS, burning_kw_m2=BURNING, pairs=pairs, note="No wind, sparks, falling thatch or firefighting. Sparks can carry farther than heat.")
    (out / "data/firegap.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    for p in run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")["pairs"]:
        if p["may_light"]:
            print(p["burning"], "->", p["next_to_it"], p["walls_apart_m"], "m", p["heat_kw_m2"], p["walls_that_would_light"], "plastered:", p["plastered"], "LIGHTS" if p["lights"] else "")
