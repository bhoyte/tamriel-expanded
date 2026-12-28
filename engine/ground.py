"""What covers every half metre of the village, for sheet S14.

    python -m engine.ground riverwood

Reads cities/<city>/atlas/ground.yaml with S3 to S12, and writes to pipeline/cities/<city>/atlas/data/:
ground.json (edges, clamps, trees, things, areas, problems) and surface.png (one number per cell).
Game tree places are game data, so these files stay out of Git.
"""

import json
import sys

import contourpy
import numpy as np
from matplotlib.path import Path as Shape
from PIL import Image
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, label, map_coordinates
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from engine import hydrology as hy
from engine.landfacts import Land, sun_hours
from engine.schema import load_yaml


class Grid:
    """The finished ground from S6, with masks for whatever stands on it."""

    def __init__(self, city):
        self.land = Land(city)
        data = self.land.data
        f = json.loads((data / "grading.json").read_text(encoding="utf-8"))["finished"]
        code = np.asarray(Image.open(data / f["file"])).astype(float)
        self.z = f["low"] + code / 65535 * (f["high"] - f["low"])
        self.step, self.west, self.north = f["step_m"], f["west"], f["north"]
        self.x = self.west + np.arange(self.z.shape[1]) * self.step
        self.y = self.north - np.arange(self.z.shape[0]) * self.step
        self.xy = np.stack(np.meshgrid(self.x, self.y), -1)
        self.flat = self.xy.reshape(-1, 2)
        dy, dx = np.gradient(self.z, self.step)
        self.slope = 100 * np.hypot(dx, dy)
        ij = np.array(self.land.cell(self.xy[..., 0], self.xy[..., 1])).round().astype(int)
        pick = lambda a: a[ij[0], ij[1]]
        self.wet, self.rock = pick(self.land.wet), pick(self.land.rock)
        self.level, self.ledges = river(self, json.loads((data / "grading.json").read_text(encoding="utf-8"))["river"])
        flood = pick(np.asarray(Image.open(data / "flood_m.png"))) / 50.0
        self.flood = np.where(flood == 0, 99, flood)

    def empty(self):
        return np.zeros(self.z.shape, bool)

    def inside(self, ring):
        return Shape(ring).contains_points(self.flat).reshape(self.z.shape)

    def away(self, mask):
        return distance_transform_edt(~mask) * self.step if mask.any() else np.full(mask.shape, 1e3)

    def off_line(self, line, reach):
        """Distance to a line, or infinity beyond reach."""
        p = np.array(line, float)[:, :2]
        gap = np.hypot(*np.diff(p, axis=0).T)
        t = np.r_[0, np.cumsum(gap)]
        s = np.linspace(0, t[-1], max(2, int(t[-1] / 0.25)))
        p = np.column_stack([np.interp(s, t, p[:, k]) for k in (0, 1)])
        out = np.full(self.z.shape, np.inf)
        i = slice(*np.searchsorted(-self.y, [-p[:, 1].max() - reach, -p[:, 1].min() + reach]) + [0, 1])
        j = slice(*np.searchsorted(self.x, [p[:, 0].min() - reach, p[:, 0].max() + reach]) + [0, 1])
        near = self.xy[i, j]
        if near.size:
            out[i, j] = cKDTree(p).query(near.reshape(-1, 2), distance_upper_bound=reach)[0].reshape(near.shape[:2])
        return out

    def at(self, p):
        i, j = round((self.north - p[1]) / self.step), round((p[0] - self.west) / self.step)
        return min(max(i, 0), self.z.shape[0] - 1), min(max(j, 0), self.z.shape[1] - 1)


def river(g, cfg):
    """Water level everywhere at average flow, and the rock ledges that hold the upper part back. Adds the new water to g.wet."""
    ledges = [np.array(cfg["mill_ledge_m"], float), np.array(cfg["far_ledge_m"], float)]
    b, c, along = cfg["bank"], np.array(cfg["wheel_m"], float), np.array(cfg["along"], float)
    s, t = (g.xy - c) @ along, (g.xy - c) @ np.array([along[1], -along[0]])
    g.wet = g.wet | (g.z < 0) & (s > -b["before_m"] - 5) & (s < b["after_m"] + 5) & (t > -b["inside_m"] - 1) & (t < 22)
    wall = (np.abs(s) < 0.8) & (t > -b["inside_m"] - 1.5) & (t < 2)  # The gap itself, where the water drops
    for line in ledges:
        wall |= g.off_line(line, 2) < 0.8
    low = (g.wet | (g.z < cfg["raise_m"])) & ~wall
    parts, _ = label(low)
    above = parts == parts[g.at(cfg["above_m"])]
    near = g.away(g.wet) < 12  # Hollows farther off stay dry
    g.wet = g.wet | (above & near)
    return np.where(above, cfg["raise_m"], 0.0), ledges


def area(ring):
    x, y = np.array(ring, float).T
    return abs(float(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))) / 2


def simplify(p, tol):
    """Douglas and Peucker's line thinning."""
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    d = b - a
    n = np.hypot(*d)
    off = np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / n if n else np.hypot(*(p - a).T)
    k = int(np.argmax(off))
    return np.vstack([simplify(p[: k + 1], tol)[:-1], simplify(p[k:], tol)]) if off[k] > tol else np.array([a, b])


def outline(g, mask, tol):
    """A fence line someone could build round a mask: few corners, and never outside it by more than a step."""
    lines = contourpy.contour_generator(g.x, g.y, mask.astype(float)).lines(0.5)
    p = max(lines, key=area)
    half = len(p) // 2
    return np.vstack([simplify(p[: half + 1], tol)[:-1], simplify(p[half:], tol)])


def find_garden(g, ok, row, cfg):
    """The largest piece near the seed that is wide enough everywhere, as a mask and a ring."""
    n = int(cfg["across_m"] / g.step / 2)
    i, j = np.indices((2 * n + 1, 2 * n + 1)) - n
    near = np.hypot(*(g.xy - np.array(row["seed_m"])).transpose(2, 0, 1)) <= row["reach_m"]
    wide = binary_opening(ok & near, np.hypot(i, j) <= n)
    parts, many = label(wide)
    if not many:
        raise ValueError(f"No ground for {row['id']}")
    best = parts == np.bincount(parts[parts > 0]).argmax()
    ring = outline(g, best, cfg["simplify_m"])
    return g.inside(ring) & ok, ring


def trips(g, ways, beside):
    """Trips a day over each cell, adding up ways that run side by side."""
    total = np.zeros(g.z.shape)
    for w in ways:
        total += np.where(np.isfinite(g.off_line(w["line_m"], beside)), w["passes_a_day"], 0)
    return total


def worn(g, total, cfg):
    """Trodden grass and bare earth. Busier ways are wider."""
    faint, bare = g.empty(), g.empty()
    for least, half in cfg["half_width_m"].items():
        wide = g.away(total >= least) <= max(0, half - cfg["beside_m"] + 0.5)
        core = (total >= least) & wide
        if least >= cfg["bare_from"]:
            bare |= core
        else:
            faint |= core
    return faint, bare


def ways_from(g, start, shut):
    """Easiest walk from one cell to all others on ground that isn't shut."""
    k = 3  # 1.5 m cells are enough for a walk
    free, z = ~shut[::k, ::k], g.z[::k, ::k]
    graph = hy.street_graph(free).tocoo()
    run = graph.data * g.step * k
    pct = 100 * np.abs(z.ravel()[graph.row] - z.ravel()[graph.col]) / run
    graph.data = np.where(pct <= 45, run * (1 + (pct / 15) ** 2), np.inf)
    xy = g.xy[::k, ::k].reshape(-1, 2)
    ids = np.flatnonzero(free)
    s = ids[np.argmin(((xy[ids] - start) ** 2).sum(1))]
    cost, back = dijkstra(graph.tocsr(), directed=False, indices=s, return_predecessors=True)
    return xy, cost, back


def join(g, start, shut, goal):
    """A walk from a new gate to the nearest cell of the goal."""
    xy, cost, back = ways_from(g, start, shut)
    ok = np.flatnonzero(goal[::3, ::3].ravel() & np.isfinite(cost))
    if not len(ok):
        return None
    n = [int(ok[np.argmin(cost[ok])])]
    while back[n[-1]] >= 0:
        n.append(back[n[-1]])
    return xy[n[::-1]].round(1).tolist()


def scatter(g, ok, gap, rng, taken):
    """Points at least gap apart on the ground that allows them, away from those already taken."""
    ids = np.flatnonzero(ok)
    rng.shuffle(ids)
    size = gap / np.sqrt(2)
    cells, out = {}, []
    key = lambda p: (int(p[0] // size), int(p[1] // size))
    for p in taken:
        cells.setdefault(key(p), []).append(np.asarray(p))
    for k in ids:
        p = g.flat[k]
        a, b = key(p)
        if all(np.hypot(*(p - q)) >= gap for i in range(-2, 3) for j in range(-2, 3) for q in cells.get((a + i, b + j), ())):
            cells.setdefault((a, b), []).append(p)
            out.append(p)
    return np.array(out).reshape(-1, 2)


def tall(g, rows, high, trees, crown):
    """Ground height with roofs and tree crowns on it. A crown is a cone, down to a quarter of the tree's height."""
    top = g.z.copy()
    for r, h in zip(rows, high):
        m = g.inside(r["footprint_m"])
        top[m] += h
    n = int(4 / g.step)
    for t in trees:
        i, j = g.at(t["at_m"])
        cut = np.s_[max(i - n, 0) : i + n + 1, max(j - n, 0) : j + n + 1]
        d = np.hypot(*(g.xy[cut] - np.array(t["at_m"])).transpose(2, 0, 1)) / crown[t["kind"]]
        top[cut] = np.where(d < 1, np.maximum(top[cut], g.z[i, j] + t["height_m"] * (1 - 0.75 * d)), top[cut])

    def height(x, y):
        i, j = (g.north - np.asarray(y)) / g.step, (np.asarray(x) - g.west) / g.step
        here = (i >= 0) & (i <= g.z.shape[0] - 1) & (j >= 0) & (j <= g.z.shape[1] - 1)
        return np.where(here, map_coordinates(top, [i, j], order=0, mode="nearest"), g.land.height(x, y))

    return height


def sun_on(g, mask, height, dec):
    """Middle hours of sun over a garden, from up to 24 spread points."""
    p = g.xy[mask]
    p = p[np.linspace(0, len(p) - 1, min(24, len(p))).astype(int)]
    return round(float(np.median(sun_hours(height, p[:, 0], p[:, 1], 45, dec, minutes=20)[0])), 1)


def place(row, thing):
    """A spot beside a building: front is the door's side, and along runs from 0 to 1 across it."""
    p, door = np.array(row["footprint_m"], float), np.array(row["door_m"], float)
    mid = p.mean(0)
    sides = [((p[k] + p[(k + 1) % 4]) / 2, p[(k + 1) % 4] - p[k]) for k in range(4)]
    k = min(range(4), key=lambda n: np.hypot(*(sides[n][0] - door)))
    k = (k + {"front": 0, "right": 1, "back": 2, "left": 3}[thing["side"]]) % 4
    centre, run = sides[k]
    out = (centre - mid) / np.hypot(*(centre - mid))
    return centre + run * (thing.get("along", 0.5) - 0.5) + out * thing["off_m"]


def smooth(line):
    """Round off the survey's square steps, keeping both ends."""
    p = np.array(line, float)[:, :2]
    if len(p) < 7:
        return p
    q = np.vstack([np.repeat(p[:1], 3, 0), p, np.repeat(p[-1:], 3, 0)])
    return np.column_stack([np.convolve(q[:, k], np.ones(7) / 7, "valid") for k in (0, 1)])


def run(city, look_for_more=False):
    g = Grid(city)
    out, drafts = g.land.data, g.land.drafts
    cfg = load_yaml(drafts / "ground.yaml")
    read = lambda n: json.loads((out / n).read_text(encoding="utf-8"))
    rows = load_yaml(drafts / "draft/S4.yaml")["buildings"]
    by = {r["id"]: r for r in rows}
    bounds = load_yaml(drafts / "draft/S5.yaml")["boundaries"]
    strips = {k["id"]: k for k in load_yaml(drafts / "draft/S3.yaml")["keep_clear"]}
    grading, infill, street = read("grading.json"), read("infill.json"), load_yaml(drafts / "street.yaml")
    rain, problems = grading["rain"], []

    solid = [r for r in rows if r["kind"] != "yard"]
    built, yards = g.empty(), g.empty()
    for r in rows:
        if r["kind"] == "yard":
            yards |= g.inside(r["footprint_m"])
        else:
            built |= g.inside(r["footprint_m"])
    channel = g.empty()
    for d in rain["drains"]:
        channel |= g.off_line(d["line_m"], 5) <= max(d["wide_m"] / 2 + 0.2, g.step / 2)
    spine = g.off_line(strips["KC-1"]["path_m"], 6)
    ways = [dict(w, line_m=smooth(w["line_m"]).tolist()) for w in infill["ways"] if len(w["line_m"]) > 1]
    off_channel = g.away(channel)

    # Gardens: the rule finds them, then each gets a gate and a way to it.
    gd = cfg["gardens"]
    old = [b for b in bounds if b["id"].startswith("FN-garden")]
    fenced = g.empty()
    for b in old:
        fenced |= g.inside(b["line_m"])
    used = g.empty()
    for w in ways:
        used |= np.isfinite(g.off_line(w["line_m"], 1.0))
    ok = (g.slope <= gd["slope_pct"]) & ~g.rock & ~g.wet & (g.flood > gd["flood_m"]) & ~fenced
    ok &= (g.away(built | yards) >= gd["clear_m"]["building"]) & (off_channel >= gd["clear_m"]["channel"]) & (g.away(used) >= gd["clear_m"]["path"])
    for b in bounds:
        if not b["id"].startswith("FN-garden"):
            ok &= g.off_line(b["line_m"], 3) >= 1.5
    if look_for_more:
        n = int(gd["across_m"] / g.step / 2)
        i, j = np.indices((2 * n + 1, 2 * n + 1)) - n
        parts, _ = label(binary_opening(ok, np.hypot(i, j) <= n))
        size = np.bincount(parts.ravel()) * g.step**2
        return [(round(float(size[k])), g.xy[parts == k].mean(0).round().tolist()) for k in np.argsort(-size) if k and size[k] > 150]
    gardens, beds, new_ways = [], fenced.copy(), []
    for row in gd["patches"]:
        mask, ring = find_garden(g, ok & ~beds, row, gd)
        beds |= mask
        gardens.append(dict({k: row[k] for k in ("id", "name", "grows", "why")}, mask=mask, ring=ring))
    shut = built | g.wet | g.rock | beds | (g.slope > 60)
    for q in gardens:
        ring = q["ring"]
        t = np.vstack([np.linspace(a, b, max(2, int(np.hypot(*(b - a))))) for a, b in zip(ring[:-1], ring[1:])])
        near_way = g.away(used)
        gate = min(t, key=lambda p: near_way[g.at(p)])
        way = join(g, gate, shut & ~(g.away(q["mask"]) < 0.1) | q["mask"], used)
        if way is None:
            problems.append(f"No way to {q['name']}")
        else:
            new_ways.append(dict(id=f"{q['id']} way", kind="garden work", passes_a_day=8, line_m=way))
        q |= dict(gate=gate, fence_m=float(np.hypot(*np.diff(ring, axis=0).T).sum()))
    ways += new_ways

    # Which ground is walked bare
    total = trips(g, ways, cfg["wear"]["beside_m"])
    faint, bare = worn(g, total, cfg["wear"])
    packed = spine <= cfg["wear"]["street_half_m"]
    road = read("helgen.json")  # The cart road runs in from the west, so nothing may grow or stand on it
    packed |= g.off_line(np.array(road["level_m"][0])[:, :2], 4) <= road["wide_m"] / 2
    walked = faint | bare | packed

    # Earth heaps for the roots, beside each gate
    c, clamps = cfg["clamps"], []
    each = 0.5 * np.prod(c["core_m"])  # A ridge of roots inside its cover
    count = int(np.ceil(c["kg"] / c["kg_per_m3"] / each))
    heap = g.empty()
    share = np.argsort([-q["mask"].sum() for q in gardens])
    for n in range(count):
        q = gardens[share[n % len(gardens)]]
        free = ~(built | yards | walked | beds | channel | g.rock | g.wet | heap) & (g.flood > gd["flood_m"]) & (g.slope <= 25)
        good = (g.away(~free) >= 1.7) & (g.away(q["mask"]) >= c["off_garden_m"])
        spot = g.flat[np.flatnonzero(good)]
        if not len(spot):
            problems.append(f"No room for a root heap by {q['name']}")
            continue
        p = spot[np.argmin(((spot - q["gate"]) ** 2).sum(1))]
        heap |= np.hypot(*(g.xy - p).transpose(2, 0, 1)) <= 1.7
        clamps.append(dict(at_m=p.round(1).tolist(), garden=q["id"], size_m=c["size_m"], from_gate_m=round(float(np.hypot(*(p - q["gate"]))), 1)))

    # Trees: the game's own first, then the woods filled in to a real spacing
    t, rng = cfg["trees"], np.random.default_rng(14)
    spec = load_yaml(g.land.out.parents[3] / "cities" / city / "city.yaml")
    unit = spec["terrain"]["game_units_per_m"]
    fac = spec["enlargement"]["linear_scale_multiplier"] / unit
    thatch = g.empty()
    for r in solid:
        if "thatch" in r.get("materials", "").lower():
            thatch |= g.inside(r["footprint_m"])
    room = ~(g.wet | g.rock | channel | walked | heap)
    room &= (g.away(built | yards) >= t["clear_m"]["building"]) & (g.away(thatch) >= t["clear_m"]["thatch"]) & (off_channel >= t["clear_m"]["channel"])
    room &= (g.away(walked) >= t["clear_m"]["path"]) & (g.away(beds) >= t["clear_m"]["garden"])
    for b in bounds:
        room &= g.off_line(b["line_m"], 3) >= 1.5
    room &= np.hypot(*(g.xy - np.array(read("mill.json")["wheel"]["at_m"])).transpose(2, 0, 1)) > t["clear_m"]["wheel"]
    mill = np.mean(by[t["keep_view"]]["footprint_m"], axis=0)
    seen = [np.array(v["at_m"]) for v in read("street.json")["buildings"][t["keep_view"]] if v["all_share"] >= 0.33]
    if seen:  # The wedge between the street and the sawmill stays open
        for p in seen:
            room &= g.off_line([p, mill], 5) > 4.5
    trees, felled = [], []
    for r in json.loads((g.land.out.parent / "base/refs.json").read_text(encoding="utf-8")):
        model = (r.get("model") or "").split("/")[-1]
        if r["disabled"] or not model.startswith(tuple(t["game_kinds"])) or "dead" in model:
            continue
        p = np.array(r["game_xyz"][:2]) * fac
        if not (g.x[0] < p[0] < g.x[-1] and g.y[-1] < p[1] < g.y[0]):
            continue
        kind = "maple" if "maple" in model else "pine"
        high = r["bounds_gu"][5] * r["scale"] / unit
        row = dict(at_m=p.round(1).tolist(), kind=kind, height_m=round(float(np.clip(high, 3, 32)), 1), origin="game")
        (trees if room[g.at(p)] else felled).append(row)
    away_home = g.away(built)
    wood = room & (g.slope >= cfg["near"]["forest_from_pct"]) & (away_home >= 15)
    edge = room & (g.away(wood) <= 6) & ~wood | room & (g.away(g.wet) <= 8) & (g.away(g.wet) > 2)
    lens = g.empty()  # Nothing we plant stands close in front of a camera. The game's own trees stay
    for v in load_yaml(drafts / "views.yaml")["shots"]:
        eye, look = np.array(v["eye_m"][:2], float), np.array(v["look_m"][:2], float)
        lens |= g.off_line([eye, eye + (look - eye) / np.hypot(*(look - eye)) * t["lens_m"][0]], t["lens_m"][1] + 1) <= t["lens_m"][1]
    for kind, where in (("maple", edge & ~lens), ("pine", wood & ~lens)):
        for p in scatter(g, where, t[f"{kind}_gap_m"], rng, [q["at_m"] for q in trees]):
            trees.append(dict(at_m=p.round(1).tolist(), kind=kind, height_m=round(float(rng.uniform(*t["height_m"][kind])), 1), origin="ours"))

    # Sun on the gardens. Trees that take too much of it are left out, nearest southern ones first
    high = [street["heights_m"].get(r["id"], street["heights_m"].get(r["kind"], 6.8)) for r in solid]
    plots = [(q["id"], q["mask"]) for q in gardens] + [(b["id"], g.inside(b["line_m"])) for b in old]
    sunny, thinned = {}, 0
    for name, mask in plots:
        mid = g.xy[mask].mean(0)
        june = sun_on(g, mask, tall(g, solid, high, trees, t["crown_m"]), 23.44)
        bare_june = sun_on(g, mask, tall(g, solid, high, [], t["crown_m"]), 23.44)
        gone = 0
        for reach in (10, 20, t["thin_for_sun_m"]):
            if june >= min(gd["least_sun_h"], bare_june - 0.3):
                break
            off = g.away(mask)
            keep = [q for q in trees if not (q["origin"] == "ours" and off[g.at(q["at_m"])] <= reach and q["at_m"][1] < mid[1] + 15)]
            gone += len(trees) - len(keep)
            trees = keep
            june = sun_on(g, mask, tall(g, solid, high, trees, t["crown_m"]), 23.44)
        thinned += gone
        sunny[name] = dict(june_h=june, june_no_trees_h=bare_june, left_out=gone)
        if june < gd["least_sun_h"]:
            problems.append(f"{name} gets only {june} h of sun in June")
    after = tall(g, solid, high, trees, t["crown_m"])
    for name, mask in plots:
        sunny[name]["early_may_h"] = sun_on(g, mask, after, 16.0)

    # Things people use
    things, stood = [], built | channel | beds | heap | g.wet | g.rock
    paths = np.min([g.off_line(w["line_m"], 4) for w in infill["ways"] if len(w["line_m"]) > 1], axis=0)
    for row in cfg["things"]:
        if "at_m" in row:  # A set spot, for things beside a fence
            owners = [dict(id=row["beside"])]
        else:
            owners = [r for r in rows if r["id"].startswith(row["beside"][:-1])] if row["beside"].endswith("*") else [by[row["beside"]]]
        for r in owners:
            p = np.array(row["at_m"], float) if "at_m" in row else place(r, row)
            taken = stood | packed | (paths < row.get("off_paths_m", cfg["off_paths_m"]))
            if taken[g.at(p)]:  # Slide to the nearest free cell within 4 m
                near = np.hypot(*(g.xy - p).transpose(2, 0, 1))
                near[taken] = 99
                if near.min() > 4:
                    problems.append(f"No room for {row['name']} at {r['id']}")
                    continue
                p = g.flat[near.argmin()]
            things.append(dict(id=row["id"], name=row["name"], at_m=np.round(p, 1).tolist(), beside=r["id"], why=row["why"]))

    # Paint
    names = [s["id"] for s in cfg["surfaces"]]
    look, n = np.zeros(g.z.shape, np.uint8), cfg["near"]
    homes = g.empty()
    for r in solid:
        homes |= g.inside(r["footprint_m"])
    from_wet = g.away(g.wet)
    hearth = next(m for m in g.land.sheet["landmarks"] if m["name"] == "Forge hearth")["at_m"]
    deck = g.empty()
    for w in ways:
        deck |= (g.off_line(w["line_m"], 1) <= 1) & (g.wet | channel)
    deck |= (g.off_line(strips["KC-2"]["path_m"], 3) <= 2.25) & (g.wet | (g.away(g.wet) < 2))
    stand = {k: g.empty() for k in ("chips", "straw", "gravel", "cobbles")}
    for r in rows:
        if r["kind"] == "yard":
            what = cfg["yards"].get(r["id"], cfg["yards"]["FW"] if r["id"].startswith("FW") else None)
            if what:
                stand[what] |= g.inside(r["footprint_m"])
            elif "garden" not in r["id"]:
                problems.append(f"{r['id']} has no surface")
    for b in bounds:
        if b["kind"] == "paddock":
            stand[n["corral"]] |= g.inside(b["line_m"])
    ramp = grading["horse_ramp"]
    stand["cobbles"] |= g.off_line([ramp["foot_m"], ramp["top_m"]], 3) <= ramp["wide_m"] / 2
    for m in [k for k in g.land.sheet["landmarks"] if k["name"] == "Horse trough"]:
        stand["cobbles"] |= np.hypot(*(g.xy - np.array(m["at_m"])).transpose(2, 0, 1)) <= 2.5
    water_at = read("services.json")["water"]["every_day"]["at_m"]
    stand["cobbles"] |= np.hypot(*(g.xy - np.array(water_at)).transpose(2, 0, 1)) <= 2.5
    mud = g.empty()
    for h in rain["hollows"]:
        mud |= np.hypot(*(g.xy - np.array(h["at_m"])).transpose(2, 0, 1)) <= np.sqrt(h["area_m2"] / np.pi)
    layers = dict(
        forest=(g.slope >= n["forest_from_pct"]) & (g.away(homes) >= 6), meadow=g.slope < n["forest_from_pct"], yard_grass=g.away(homes) <= n["yard_grass_m"],
        sedge=(from_wet <= n["sedge"]["water_m"]) & (g.slope <= n["sedge"]["slope_pct"]), shingle=from_wet <= n["shingle_m"], rock=g.rock, water=g.wet,
        faint=faint, bare=bare, street=packed, chips=stand["chips"], straw=stand["straw"],
        ash=(np.hypot(*(g.xy - np.array(hearth)).transpose(2, 0, 1)) <= 2 * n["ash_m"]) & (g.away(built) <= n["ash_m"]), gravel=stand["gravel"], mud=mud & walked,
        cobbles=stand["cobbles"], beds=beds, drip=(g.away(built) <= n["drip_m"]), channel=channel, planks=deck, building=built,
    )
    if set(layers) != set(names):
        raise ValueError(f"Surfaces and rules differ: {set(layers) ^ set(names)}")
    look[:] = 255
    for k, name in enumerate(names):
        look[layers[name] & ~(g.wet & (name in ("faint", "bare", "street", "drip")))] = k
    missing = int((look == 255).sum())
    if missing:
        problems.append(f"{missing} cells have no surface")
    Image.fromarray(look).save(out / "surface.png")

    # Tests against the other sheets
    for w in infill["ways"]:
        cut = g.empty()
        for p in w["line_m"]:
            if g.x[0] <= p[0] <= g.x[-1] and g.y[-1] <= p[1] <= g.y[0]:
                cut[g.at(p)] = True
        if (cut & (beds & ~fenced | heap)).any():
            problems.append(f"{w['id']} runs through a new garden or root heap")
    new = sum(float(q["mask"].sum()) for q in gardens) * g.step**2
    if new < gd["needed_m2"]:
        problems.append(f"New gardens are {gd['needed_m2'] - new:.0f} m2 short")
    m2 = {k: round(float((look == n_).sum()) * g.step**2) for n_, k in enumerate(names)}
    data = dict(
        note="Our own plan on the game's ground. Tree places tagged game come from the game's files, so this stays local.",
        frame=dict(file="surface.png", west=g.west, north=g.north, step_m=g.step, pixels=list(look.shape[::-1])),
        surfaces=[dict(s, code=k, area_m2=m2[s["id"]]) for k, s in enumerate(cfg["surfaces"])],
        gardens=[dict({k: q[k] for k in ("id", "name", "grows", "why")}, area_m2=round(float(q["mask"].sum()) * g.step**2), line_m=q["ring"].round(1).tolist(), gate_m=q["gate"].round(1).tolist(), fence_m=round(q["fence_m"], 1), corners=len(q["ring"]) - 1, sun=sunny[q["id"]]) for q in gardens],
        old_gardens={b["id"]: sunny[b["id"]] for b in old},
        clamps=clamps, new_ways=new_ways, trees=trees, felled=felled, things=things,
        totals=dict(new_garden_m2=round(new), needed_m2=gd["needed_m2"], new_fence_m=round(sum(q["fence_m"] for q in gardens)), fence_wood_m3=round(0.02 * sum(q["fence_m"] for q in gardens), 1),
                    trees_game=sum(q["origin"] == "game" for q in trees), trees_ours=sum(q["origin"] == "ours" for q in trees), felled=len(felled), left_out_for_sun=thinned, things=len(things), root_heaps=len(clamps)),
        problems=problems,
    )
    (out / "ground.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


if __name__ == "__main__":
    d = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    for q in d["gardens"]:
        print({k: v for k, v in q.items() if k not in ("line_m", "why", "grows")})
    print(d["old_gardens"], {s["id"]: s["area_m2"] for s in d["surfaces"]}, d["totals"], sep="\n")
    print("\n".join(d["problems"]) or "No problems")
    sys.exit(bool(d["problems"]))
