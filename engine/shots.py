"""Draw what each planned shot would show, as flat pictures worked out from the sheets, for S15.

    python -m engine.shots riverwood            all shots
    python -m engine.shots riverwood S04 S05    only these
    python -m engine.shots riverwood --find S04 look for camera spots

This is a calculated drawing, not a 3D model: ground heights, S12's walls and roofs, and S14's surfaces and trees
are projected onto one picture. Upright lines stay upright. Pictures use game ground, so they stay out of Git.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt, map_coordinates

from engine import rooms
from engine.ground import Grid
from engine.landfacts import sun
from engine.schema import load_yaml

NEAR = 0.4


def rgb(code):
    return np.array([int(code[k : k + 2], 16) for k in (1, 3, 5)], float)


def noise(x, y, size, seed=0):
    """Smooth random numbers from 0 to 1 that stay put on the ground."""
    a, b = np.asarray(x) / size, np.asarray(y) / size
    i, j = np.floor(a), np.floor(b)
    f, g = a - i, b - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    h = lambda p, q: np.modf(np.abs(np.sin(p * 127.1 + q * 311.7 + seed * 74.7) * 43758.5453))[0]
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


def bridge_sizes(spec):
    """The crossing study's bridge, wherever its section sits in city.yaml."""
    b = spec["hydrology"]["bridge"]
    return dict(arches=b["arches"], deck_width_m=b["clear_width_m"], spring_m=b["springing_m"], cover_m=b["ring_m"] + b["fill_m"])


def outside(a, b, gaps, post=0.06):
    """The parts of a fence line from a to b that leave every opening its full width, posts included."""
    long = np.hypot(*(b - a))
    run, cuts = (b - a) / long, []
    for q in gaps:
        c = np.array(q["at_m"], float) - a
        along, off = c @ run, abs(c[0] * run[1] - c[1] * run[0])
        if off < 1:  # An opening belongs to the line it stands on
            half = q["width_m"] / 2
            half += post + (0.2 if along < half or along > long - half else 0)  # Round a corner the two sides close in on each other
            cuts.append((along - half, along + half))
    at, parts = 0.0, []
    for low, top in sorted(cuts):
        parts.append((at, min(low, long)))
        at = max(at, top)
    parts.append((at, long))
    return [(a + run * u, a + run * v) for u, v in parts if v - u > 0.15]


class Scene:
    """Everything the layers say stands in the village, as faces and trees in metres."""

    def __init__(self, city):
        self.g = g = Grid(city)
        read = lambda n: json.loads((g.land.data / n).read_text(encoding="utf-8"))
        self.ground, self.cfg = read("ground.json"), load_yaml(g.land.drafts / "views.yaml")
        self.look = np.asarray(Image.open(g.land.data / "surface.png"))
        self.names = [s["id"] for s in self.ground["surfaces"]]
        look = load_yaml(g.land.drafts / "draft/S13.yaml")
        self.colour = {}
        for season, field in (("autumn", "weathered_hex"), ("winter", "snow_hex")):
            self.colour[season] = {s["id"]: rgb(s[field]) for s in look["surfaces"]}
        self.surface = np.array([rgb(s["colour"]) for s in self.ground["surfaces"]])
        self.water = np.where(g.wet, np.maximum(g.z, g.level), g.z)  # Two levels, parted by the weirs. The falls lie outside this window
        self.white = np.zeros(g.z.shape)  # White water below the weirs, thinning downstream
        for line in g.ledges:
            gap = g.off_line(line, 26)
            below = np.where(g.level > 0, gap * 6, gap)
            self.white = np.maximum(self.white, np.where(g.wet, np.exp(-np.minimum(below, 99) / 7), 0))
        self.faces, self.lines = [], []
        plan = {b["id"]: b for b in read("rooms.json")["buildings"]}
        cfg = load_yaml(g.land.drafts / "buildings.yaml")
        self.smoke, self.known = [], set(plan)
        for name, spot in plan.items():
            self.add_building(rooms.build(name, cfg), spot)
        self.add_fences(load_yaml(g.land.drafts / "draft/S5.yaml")["boundaries"])
        spec = load_yaml(g.land.out.parents[3] / "cities" / city / "city.yaml")
        self.add_bridge(read("rough_study.json")["roads_xyz_m"], self.cfg["bridge"] | bridge_sizes(spec))
        self.walks = read("infill.json")["ways"]
        self.add_walkways(self.cfg["walkway_wide_m"])
        self.add_yards(load_yaml(g.land.drafts / "draft/S4.yaml")["buildings"])
        self.add_things()
        self.add_wheel(plan["Sawmill"], self.cfg["wheel"])
        self.mill = read("mill.json")
        self.add_weirs()
        self.trees = [dict(t, z=float(self.high(*t["at_m"]))) for t in self.ground["trees"]] + self.far_trees()

    # ---- ground
    def high(self, x, y):
        """Height of the ground or the water, from S6 in the village and the survey beyond it."""
        g = self.g
        i, j = (g.north - np.asarray(y, float)) / g.step, (np.asarray(x, float) - g.west) / g.step
        here = (i >= 0) & (i <= g.z.shape[0] - 1) & (j >= 0) & (j <= g.z.shape[1] - 1)
        fine = map_coordinates(self.water, [np.atleast_1d(i), np.atleast_1d(j)], order=1, mode="nearest").reshape(np.shape(i))
        wide = g.land.height(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))).reshape(np.shape(i))
        wide = np.where((wide < 0) & (np.asarray(x) < 920), 0, wide)  # The lower fall starts east of here
        return np.where(here, fine, wide)

    def paint(self, x, y, season):
        """Colour of the ground at many points, and whether each is water."""
        g, land = self.g, self.g.land
        rx, ry = (x + (noise(x, y, 0.5, k) - 0.5) * 0.6 + (noise(x, y, 0.13, k + 5) - 0.5) * 0.3 for k in (11, 12))  # Ragged edges, not squares
        ry = ry - x + y
        i, j = ((g.north - ry) / g.step).round().astype(int), ((rx - g.west) / g.step).round().astype(int)
        here = (i >= 0) & (i < g.z.shape[0]) & (j >= 0) & (j < g.z.shape[1])
        code = np.zeros(x.shape, int)
        code[here] = self.look[i[here], j[here]]
        a, b = (np.round(v).astype(int) for v in land.cell(x, y))
        mid = ~here & (a >= 0) & (a < land.z.shape[0]) & (b >= 0) & (b < land.z.shape[1])
        s, n = land.slope[a[mid], b[mid]], self.names.index
        code[mid] = np.where(land.wet[a[mid], b[mid]], n("water"), np.where(land.rock[a[mid], b[mid]] | (s > 95), n("rock"), np.where(s > 30, n("forest"), n("meadow"))))
        code[~here & ~mid] = n("forest")
        code[here & (code == n("planks")) & self.g.wet[np.clip(i, 0, g.z.shape[0] - 1), np.clip(j, 0, g.z.shape[1] - 1)]] = n("water")  # Decks are drawn as faces
        under = code == n("building")  # The house itself is drawn as faces
        code[under] = n("drip")
        c = self.surface[code].copy()
        up = self.high(x, y)  # Height goes into the grain, so cliffs don't streak
        grain = 0.56 + 0.2 * noise(x, y, 0.07, 4) + 0.24 * noise(x + up, y - up, 0.35) + 0.22 * noise(x + up, y - up, 2.3, 1) + 0.2 * noise(x + up, y - up, 11, 2)
        wet = code == n("water")
        if season == "winter":
            swept = np.isin(code, [n(k) for k in ("street", "bare", "channel", "planks", "straw", "ash")])
            snow = np.array([222, 230, 240.0])
            keep = np.where(swept, 0.45, np.where(code == n("rock"), 0.55, 0.92))[..., None]
            c = np.where(wet[..., None], c * 0.75, c * (1 - keep) + snow * keep)
            grain = 0.9 + 0.12 * noise(x, y, 1.7, 1)
        rows = code == n("beds")
        if rows.any() and season != "winter":
            c[rows] = np.where((np.modf(np.abs(x[rows] + y[rows]) / 1.2)[0] < 0.5)[:, None], c[rows] * 0.8, np.array([92, 104, 52.0]))
        near = here & wet
        if near.any():
            f = np.zeros(x.shape)
            f[near] = self.white[i[near], j[near]]
            streak = noise(x * 0.6, y * 0.6, 1.1, 21) * 0.6 + noise(x, y, 3.1, 22) * 0.6
            f = np.clip(f * 1.5 - streak * 0.75, 0, 0.95)[..., None]
            c = c * (1 - f) + np.array([226, 236, 240.0]) * f
        return c * np.where(wet, 1, grain)[..., None], wet

    # ---- things with faces
    def add(self, pts, kind, owner=None, colour=None):
        self.faces.append(dict(p=np.array(pts, float), kind=kind, owner=owner, colour=colour))

    def add_building(self, b, spot):
        mid, right, out = (np.array(spot[k]) for k in ("middle_m", "right", "out"))
        wide, deep = b["size"]
        zero, name = spot["floor_m"], spot["id"]
        if zero is None:  # S6 gives it no floor, so it stands on the ground
            zero = float(self.high(*mid)) + 0.1
        at = lambda x, y, z: [*(mid + right * (x - wide / 2) + out * (deep / 2 - y)), zero + z]
        wood = {"plank": "tarred_plank", "tarred plank": "tarred_plank", "log and plank": "horizontal_log", "slats": "tarred_plank", "stone": "fieldstone_plinth"}
        roof = {"thatch": "reed_thatch", "shingle": "pine_shingle", "turf": "turf"}
        for s in b["shells"]:
            (x0, x1), (y0, y1) = s["x"], s["y"]
            cover, wall = roof[s["cover"]], wood.get(s["walls"])
            face = lambda side: "lime_plaster" if side in b.get("plaster", []) else wall
            over = 0.45
            if "lean" in s:
                front = s["lean"] == "front"
                low, high = (y0, y1) if front else (y1, y0)
                away = -over if front else over
                self.add([at(x0 - over, low + away, s["low"] - 0.25), at(x1 + over, low + away, s["low"] - 0.25), at(x1 + over, high, s["top"]), at(x0 - over, high, s["top"])], cover, name)
                tops = {"front": s["low"] if front else s["top"], "back": s["top"] if front else s["low"]}
                ends = [[(y0, tops["front"]), (y1, tops["back"])]] * 2
            elif "ridge" in s:
                along = s["ridge_dir"] == "x"
                a0, a1, c0, c1 = (x0, x1, y0, y1) if along else (y0, y1, x0, x1)
                c, t = (c0 + c1) / 2, np.linspace(0, 1, 9)
                drop = 4 * s.get("sag", 0) * t * (1 - t)
                fall = (s["ridge"] - s["top"]) / (c1 - c)
                p = lambda a, q, z: at(a, q, z) if along else at(q, a, z)
                aa = a0 - over + t * (a1 - a0 + 2 * over)
                for side, e in ((-1, c0), (1, c1)):
                    for k in range(8):
                        self.add([p(aa[k], e + side * over, s["top"] - over * fall), p(aa[k + 1], e + side * over, s["top"] - over * fall), p(aa[k + 1], c, s["ridge"] - drop[k + 1]), p(aa[k], c, s["ridge"] - drop[k])], cover, name)
                if s["id"] in ("body", "hall", "porch", "front_wing"):
                    for a in (a0 - over, a1 + over):  # Crossed gable ends
                        for side in (-1, 1):
                            self.add([p(a, c - side * 0.1, s["ridge"] - 0.2), p(a, c + side * 0.12, s["ridge"] - 0.2), p(a, c + side * 0.75, s["ridge"] + 0.8), p(a, c + side * 0.6, s["ridge"] + 0.85)], "horizontal_log", name)
                peak = [(c0, s["top"]), (c, s["ridge"]), (c1, s["top"])]
                tops = {"front": s["top"], "back": s["top"]}
                ends = [peak, peak]
                if not along:
                    gables = peak
            else:
                continue
            low = -0.0
            if wall:
                lean = "lean" in s
                if lean or along:
                    self.add([at(x0, y0, low), at(x1, y0, low), at(x1, y0, tops["front"]), at(x0, y0, tops["front"])], face("front"), name)
                    self.add([at(x0, y1, low), at(x1, y1, low), at(x1, y1, tops["back"]), at(x0, y1, tops["back"])], face("back"), name)
                    for x, e in zip((x0, x1), ends):
                        self.add([at(x, y0, low), *[at(x, q, z) for q, z in e], at(x, y1, low)], wall, name)
                else:
                    for x in (x0, x1):
                        self.add([at(x, y0, low), at(x, y1, low), at(x, y1, s["top"]), at(x, y0, s["top"])], wall, name)
                    for y in (y0, y1):
                        self.add([at(x0, y, low), *[at(q, y, z) for q, z in gables], at(x1, y, low)], face("front" if y == y0 else "back"), name)
                base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                for (xa, ya), (xb, yb) in zip(base, base[1:] + base[:1]):
                    self.add([at(xa, ya, -2), at(xb, yb, -2), at(xb, yb, 0.05), at(xa, ya, 0.05)], "fieldstone_plinth", name)
            else:
                for x in np.linspace(x0 + 0.1, x1 - 0.1, max(2, round((x1 - x0) / 3) + 1)):
                    for y, h in ((y0, s.get("low", s["top"]) if s.get("lean") != "back" else s["top"]), (y1, s["top"])):
                        for d in ((0.11, 0), (0, 0.11)):
                            self.add([at(x - d[0], y - d[1], -1.5), at(x + d[0], y + d[1], -1.5), at(x + d[0], y + d[1], h), at(x - d[0], y - d[1], h)], "horizontal_log", name)
        walled = [s for s in b["shells"] if s["walls"] != "none"]
        for o in b["openings"]:
            s = next((s for s in walled if s["id"] == o.get("shell")), walled[0] if walled else None)
            if s is None:
                continue
            z0, z1, w = o["z"][0], o["z"][1], o["w"] / 2
            kind = {"door": "door", "window": "window"}.get(o["kind"], "gap")
            if o["wall"] in ("front", "back"):
                y = s["y"][0] - 0.04 if o["wall"] == "front" else s["y"][1] + 0.04
                quad = lambda a, c, d=0: [at(o["at"] - a, y - np.sign(deep / 2 - y) * d, z0 - c), at(o["at"] + a, y - np.sign(deep / 2 - y) * d, z0 - c), at(o["at"] + a, y - np.sign(deep / 2 - y) * d, z1 + c), at(o["at"] - a, y - np.sign(deep / 2 - y) * d, z1 + c)]
            else:
                x = s["x"][0] - 0.04 if o["wall"] == "left" else s["x"][1] + 0.04
                quad = lambda a, c, d=0: [at(x - np.sign(wide / 2 - x) * d, o["at"] - a, z0 - c), at(x - np.sign(wide / 2 - x) * d, o["at"] + a, z0 - c), at(x - np.sign(wide / 2 - x) * d, o["at"] + a, z1 + c), at(x - np.sign(wide / 2 - x) * d, o["at"] - a, z1 + c)]
            self.add(quad(w + 0.12, 0.12 if kind == "window" else 0), "horizontal_log", name)
            self.add(quad(w, 0, 0.03), kind, name)
        look = dict(forgehearth="fieldstone_plinth", anvil="wrought_iron", grindstone="fieldstone_plinth", rack="wrought_iron", trough="horizontal_log", carriage="cut_lumber", sawframe="cut_lumber")
        for r_ in b["rooms"]:
            if r_.get("outside") and r_["z"] == 0 and not any(d["z"] == 0 and d["x"][0] <= r_["x"][0] + 0.5 and d["x"][1] >= r_["x"][1] - 0.5 for d in b.get("decks", [])):  # S6's stone floor
                (x0, x1), (y0, y1) = r_["x"], r_["y"]
                ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                self.add([at(*q, 0) for q in ring], "fieldstone_plinth", name)
                for p, q in zip(ring, ring[1:] + ring[:1]):
                    self.add([at(*p, -2), at(*q, -2), at(*q, 0), at(*p, 0)], "fieldstone_plinth", name)
            for i in r_["items"] if r_.get("outside") else []:
                (x0, x1), (y0, y1) = i["x"], i["y"]
                self.box(at((x0 + x1) / 2, (y0 + y1) / 2, 0)[:2], right, (x1 - x0, y1 - y0, i["h"]), zero + r_["z"], look.get(i["k"], "tarred_plank"), name)
                if i["k"] == "forgehearth":  # Coals, and the clay hood above
                    self.box(at((x0 + x1) / 2, (y0 + y1) / 2, 0)[:2], right, (0.9, 0.7, 0.08), zero + i["h"], "coals", name)
                    self.box(at((x0 + x1) / 2, (y0 + y1) / 2, 0)[:2], right, (x1 - x0, y1 - y0, 0.9), zero + 1.95, "lime_plaster", name)
                    self.box(at((x0 + x1) / 2, (y0 + y1) / 2, 0)[:2], right, (0.8, 0.7, 2.6), zero + 2.8, "lime_plaster", name)
        for d in b.get("decks", []):
            (x0, x1), (y0, y1), z = d["x"], d["y"], d["z"]
            self.add([at(x0, y0, z), at(x1, y0, z), at(x1, y1, z), at(x0, y1, z)], "cut_lumber", name)
            sides = [((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))]
            door = [o["at"] for o in b["openings"] if o["kind"] == "door" and o["wall"] == "front"]
            for n, (p, q) in enumerate(sides):
                self.add([at(*p, z - 0.25), at(*q, z - 0.25), at(*q, z), at(*p, z)], "horizontal_log", name)
                if d.get("rail"):
                    runs = [(p, q)]
                    if n == 0 and door and z < 1:
                        runs = [(p, (door[0] - 0.9, y0)), ((door[0] + 0.9, y0), q)]
                    for u, v in runs:
                        for h in (0.5, 0.95):
                            self.add([at(*u, z + h), at(*v, z + h), at(*v, z + h + 0.09), at(*u, z + h + 0.09)], "horizontal_log", name)
        if spot.get("steps") and spot.get("door_rise_m", 0) > 0:
            x, y, n, rise = spot["door_m"][0], min([d["y"][0] for d in b.get("decks", []) if d["z"] == 0], default=spot["door_m"][1]), spot["steps"], spot["door_rise_m"]
            foot = lambda k: at(x, y - 0.28 * (k + 1), -rise * (k + 1) / n)
            while n < 14 and foot(n - 1)[2] - float(self.high(*foot(n - 1)[:2])) > 0.2:  # A porch can stand out over lower ground than its door
                n, rise = n + 1, rise * (n + 1) / n
            for k in range(n):
                z, q = -rise * (k + 1) / n, y - 0.28 * (k + 1)
                self.add([at(x - 0.7, q, z), at(x + 0.7, q, z), at(x + 0.7, q + 0.28, z), at(x - 0.7, q + 0.28, z)], "cut_lumber", name)
                self.add([at(x - 0.7, q, z - rise / n), at(x + 0.7, q, z - rise / n), at(x + 0.7, q, z), at(x - 0.7, q, z)], "horizontal_log", name)
        if isinstance(b.get("smoke"), dict) and b.get("people"):
            s = b["shells"][0]
            self.smoke.append(dict(p=at(b["smoke"]["x"], sum(s["y"]) / 2, s["ridge"] + 0.3), owner=name))

    def box(self, mid, run, size, low, kind, owner=None, tip=0.0):
        """A plain box: middle on the ground, direction of its long side, length, width and height."""
        run = np.array(run, float) / np.hypot(*run)
        out, (a, b, h) = np.array([-run[1], run[0]]), np.array(size, float) / [2, 2, 1]
        c = [np.array(mid) + run * u * a + out * v * b for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        z = [low + h, low + h, low + h + tip, low + h + tip]
        self.add([[*q, k] for q, k in zip(c, z)], kind, owner)
        for m in range(4):
            n = (m + 1) % 4
            self.add([[*c[m], low], [*c[n], low], [*c[n], z[n]], [*c[m], z[m]]], kind, owner)

    def add_yards(self, rows):
        """Stacks and heaps on S4's yards."""
        for r in rows:
            name = r["id"]
            p = np.array(r["footprint_m"], float)
            mid, a, b = p.mean(0), p[1] - p[0], p[2] - p[1]
            if np.hypot(*a) < np.hypot(*b):
                a, b = b, a
            long, wide = np.hypot(*a), np.hypot(*b)
            a, b, low = a / long, b / wide, float(self.high(*mid))
            if name.startswith("FW-") or name == "YD-firewood":
                rows_, high = max(2, round(wide / 1.5)), 1.5
                for k in range(rows_):
                    self.box(mid + b * wide * ((k + 0.5) / rows_ - 0.5), a, (long - 0.5, 0.75, high), low - 0.2, "firewood", name)
                self.box(mid, a, (long + 0.4, wide + 0.4, 0.08), low + 2.0, "pine_shingle", name, tip=0.55)
                for u in (-0.48, 0, 0.48):
                    for v in (-0.48, 0.48):
                        self.box(mid + a * long * u + b * wide * v, a, (0.14, 0.14, 2.25), low - 0.2, "horizontal_log", name)
            elif name == "YD-log-bank":
                line = np.vstack([np.array(w["line_m"], float)[:, :2] for w in self.walks])
                spots = [mid + a * u + b * v for u in np.arange(-0.5, 0.51, 0.25) * max(long - 7.5, 0) for v in np.arange(-0.5, 0.51, 0.25) * max(wide - 3, 0)]
                clear = lambda q: min(np.hypot(*(line - q - a * u).T).min() for u in (-3.5, 0, 3.5))
                pile = next((q for q in sorted(spots, key=lambda q: np.hypot(*(q - mid))) if clear(q) > 2.4), max(spots, key=clear))  # Off the path through the yard
                for tier, n in enumerate((6, 5, 4)):
                    for k in range(n):
                        self.box(pile + b * 0.45 * (k - (n - 1) / 2), a, (7.5, 0.42, 0.4), low + 0.38 * tier - 0.1, "horizontal_log", name)
            elif name == "YD-manure":
                self.box(mid, a, (long * 0.8, wide * 0.7, 0.8), low - 0.2, "turf", name, tip=0.3)
            elif name == "YD-pack-apron":
                for u, v, h in ((-0.3, 0.2, 0.7), (-0.18, 0.22, 0.6), (0.25, -0.2, 0.7), (0.33, 0.1, 1.1)):
                    self.box(mid + a * long * u + b * wide * v, a, (0.9, 0.6, h), low, "cut_lumber", name)
        for c in self.ground["clamps"]:
            self.box(c["at_m"], (1, 0), (*c["size_m"], 0.9), float(self.high(*c["at_m"])) - 0.1, "turf", "root heap")

    def add_things(self):
        """S14's outdoor things, as the plainest shape that reads."""
        wood, sawn, stone = "horizontal_log", "cut_lumber", "fieldstone_plinth"
        shape = dict(  # Along, across, length, width, height, lift, kind
            chop=[(0, 0, 0.5, 0.5, 0.5, 0, wood)], rail=[(-1.5, 0, 0.14, 0.14, 1.1, 0, wood), (1.5, 0, 0.14, 0.14, 1.1, 0, wood), (0, 0, 3.4, 0.12, 0.12, 0.95, wood)],
            linen=[(-3, 0, 0.12, 0.12, 2, 0, wood), (3, 0, 0.12, 0.12, 2, 0, wood), (-1.4, 0, 1.6, 0.03, 1.3, 0.6, "linen"), (0.9, 0, 1.9, 0.03, 1.2, 0.7, "linen")],
            grindstone=[(0, 0, 0.7, 0.15, 0.7, 0.35, stone), (0, 0, 0.9, 0.4, 0.4, 0, wood)], hens=[(0, 0, 1.6, 1.1, 1.0, 0.4, "tarred_plank"), (0, 0, 1.9, 1.4, 0.1, 1.4, "pine_shingle")],
            bow=[(0, 0, 1.0, 0.3, 1.0, 0.4, "reed_thatch"), (0, 0, 0.1, 0.1, 0.4, 0, wood)], tally=[(0, 0, 0.2, 0.2, 1.7, 0, wood)], stakes=[(0, 0, 2, 0.7, 0.6, 0, "wattle_fence")],
            nets=[(-1, 0, 0.1, 0.1, 1.7, 0, wood), (1, 0, 0.1, 0.1, 1.7, 0, wood), (0, 0, 2, 0.04, 0.9, 0.7, "wattle_fence")], sawhorse=[(0, 0, 1.6, 0.2, 0.2, 0.7, sawn), (-0.6, 0, 0.1, 0.7, 0.7, 0, wood), (0.6, 0, 0.1, 0.7, 0.7, 0, wood)],
            sand=[(0, 0, 0.9, 0.5, 0.5, 0, sawn), (0.8, 0, 0.3, 0.3, 0.35, 0, wood)], snowrack=[(0, 0, 1.2, 0.15, 1.3, 0, sawn)],
        )
        shape["inn-bench"] = [(0, 0, 1.8, 0.4, 0.45, 0, sawn), (2.2, 0, 1.8, 0.4, 0.45, 0, sawn)]
        shape["lute"] = [(0, 0, 1.6, 0.4, 0.45, 0, sawn)]
        shape["trader-scale"] = [(0, 0, 0.16, 0.16, 1.9, 0, wood), (0, 0, 1.5, 0.1, 0.1, 1.75, sawn), (-0.7, 0, 0.5, 0.5, 0.06, 0.8, wood), (0.7, 0, 0.5, 0.5, 0.06, 0.8, wood)]
        shape["drying-reed"] = [(0, 0, 3, 0.8, 1.6, 0, "reed_thatch")]
        shape["haystack"] = [(0, 0, 3.6, 3.6, 1.6, 0, "reed_thatch"), (0, 0, 2.6, 2.6, 0.6, 1.6, "reed_thatch"), (0, 0, 1.3, 1.3, 0.6, 2.2, "reed_thatch")]
        shape["ashtub"] = shape["ashtub-south"] = [(0, 0, 0.5, 0.5, 0.5, 0, sawn)]
        middle = {}
        for f in self.faces:
            if f["owner"]:
                middle.setdefault(f["owner"], []).append(f["p"].mean(0)[:2])
        for t in self.ground["things"]:
            p = np.array(t["at_m"])
            away = p - np.mean(middle.get(t["beside"], [p + 1]), axis=0)
            run = np.array([-away[1], away[0]]) + 1e-6
            out, low = away / max(np.hypot(*away), 1e-6), float(self.high(*p))
            run = run / np.hypot(*run)
            for a, b, l, w, h, lift, kind in shape[t["id"]]:
                self.box(p + run * a + out * b, run, (l, w, h), low + lift, kind, t["name"])

    def add_wheel(self, spot, cfg):
        """The game's wheel at its own size, hung beside the mill in the river."""
        mid, right, out = (np.array(spot[k]) for k in ("middle_m", "right", "out"))
        wide, deep = spot["size_m"]
        at = lambda x, y: mid + right * (x - wide / 2) + out * (deep / 2 - y)
        c, half, rad = at(*cfg["middle_m"]), cfg["wide_m"] / 2, cfg["across_m"] / 2
        mid_z = cfg["rim_low_m"] + rad
        t = np.linspace(0, 2 * np.pi, 17)
        pt = lambda s, r_, k: [*(c + right * s * half + out * r_ * np.cos(k)), mid_z + r_ * np.sin(k)]
        for k, m in zip(t[:-1], t[1:]):
            for s in (-1, 1):
                self.add([pt(s, rad, k), pt(s, rad, m), pt(s, rad - 0.3, m), pt(s, rad - 0.3, k)], "horizontal_log", "Waterwheel")
            self.add([pt(-1, rad, k), pt(1, rad, k), pt(1, rad - 0.8, k), pt(-1, rad - 0.8, k)], "tarred_plank", "Waterwheel")
        for k in t[:-1:2]:
            for s in (-1, 1):
                d = np.pi / 2
                e = [np.array(pt(s, 0.15, k + d)), np.array(pt(s, 0.15, k - d))]
                tip = np.array(pt(s, rad - 0.2, k)) - np.array(pt(s, 0, k))
                self.add([e[0], e[1], e[1] + tip, e[0] + tip], "horizontal_log", "Waterwheel")
        self.box(c - right * 1.0, right, (cfg["wide_m"] + 2.6, 0.35, 0.35), mid_z - 0.17, "horizontal_log", "Waterwheel")

    def add_weirs(self):
        """Two low weirs of stone-filled timber cribs, with the river let through beside the wheel and down the far arm."""
        rng, depth = np.random.default_rng(7), self.mill["river"]["depth_m"]
        for w in self.mill["weirs"]:
            a, b = (np.array(p, float) for p in w["line_m"])
            long = np.hypot(*(b - a))
            run = (b - a) / long
            out, top = np.array([-run[1], run[0]]), w["high_m"] - depth
            gap = (0.0, w["open_m"] - w["beside_wheel_m"]) if w["arm"] == "mill" else ((long - w["open_m"]) / 2, (long + w["open_m"]) / 2)
            for start, end in ((0.0, gap[0]), (gap[1], long)):
                if end - start < 0.5:
                    continue
                n = max(1, round((end - start) / 3))
                wide = (end - start) / n
                for k in range(n):
                    q = a + run * (start + (k + 0.5) * wide)
                    self.box(q, run, (wide, 1.5, top + 1.85), -2, "fieldstone_plinth", "Weir")
                    for side in (-0.85, 0.85):
                        self.box(q + out * side, run, (wide, 0.28, top + 2), -2, "horizontal_log", "Weir")
                    self.box(q - run * wide / 2, out, (2.1, 0.26, 0.26), top - 0.06 + rng.uniform(0, 0.06), "horizontal_log", "Weir")
            for k in gap if w["arm"] == "mill" else ():
                self.box(a + run * k, run, (0.35, 0.35, 4.2), -1.4, "horizontal_log", "Weir")

    def add_fences(self, bounds):
        rings = [(b["line_m"], b["kind"], b.get("height_m") or 1.2, b.get("openings") or [], b["id"]) for b in bounds]
        rings += [(q["line_m"], "fence", 1.2, [dict(at_m=q["gate_m"], width_m=1.2)], q["id"]) for q in self.ground["gardens"]]
        self.openings = [dict(id=name, line_m=line, **q) for line, _, _, gaps, name in rings for q in gaps]
        for line, kind, high, gaps, name in rings:
            p = np.array(line, float)
            if kind == "gate":
                self.add_gate(p, name)
                continue
            for a, b in [part for pair in zip(p[:-1], p[1:]) for part in outside(*pair, gaps)]:
                t = np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 1.0) + 1))
                for u, v in zip(t[:-1], t[1:]):
                    zu, zv = float(self.high(*u)), float(self.high(*v))
                    if kind in ("rail", "bar"):
                        for h in (0.5, 1.0):
                            self.add([[*u, zu + h], [*v, zv + h], [*v, zv + h + 0.1], [*u, zu + h + 0.1]], "horizontal_log", name)
                    elif kind == "kerb":
                        self.add([[*u, zu], [*v, zv], [*v, zv + 0.4], [*u, zu + 0.4]], "fieldstone_plinth", name)
                    else:
                        self.add([[*u, zu], [*v, zv], [*v, zv + high * 0.92], [*u, zu + high * 0.92]], "wattle_fence", name)
                    d = (v - u) / np.hypot(*(v - u)) * 0.06
                    self.add([[*(u - d), zu], [*(u + d), zu], [*(u + d), zu + high], [*(u - d), zu + high]], "horizontal_log", name)

    def add_gate(self, p, name):
        """S5's plain frame: four posts, two beams and a small sagging shingle roof with crossed ends."""
        a, b = p[0], p[-1]
        run = (b - a) / np.hypot(*(b - a))
        out = np.array([-run[1], run[0]])
        base = max(float(self.high(*a)), float(self.high(*b)))
        for q in (a, b):
            for side in (-0.7, 0.7):
                c = q + out * side
                for d in (run, out):
                    self.add([[*(c - d * 0.15), base - 1.5], [*(c + d * 0.15), base - 1.5], [*(c + d * 0.15), base + 4.2], [*(c - d * 0.15), base + 4.2]], "horizontal_log", name)
        for side in (-0.7, 0.7):
            u, v = a + out * side - run * 0.5, b + out * side + run * 0.5
            self.add([[*u, base + 3.9], [*v, base + 3.9], [*v, base + 4.25], [*u, base + 4.25]], "horizontal_log", name)
            e = np.linspace(a - run * 0.8, b + run * 0.8, 7)
            sag = 0.25 * (1 - np.linspace(-1, 1, 7) ** 2)
            for k in range(6):
                self.add([[*(e[k] + out * side * 1.7), base + 4.2], [*(e[k + 1] + out * side * 1.7), base + 4.2], [*e[k + 1], base + 5.5 - sag[k + 1]], [*e[k], base + 5.5 - sag[k]]], "pine_shingle", name)
        for q in (a - run * 0.8, b + run * 0.8):
            for side in (-1, 1):
                self.add([[*(q - out * side * 0.1), base + 5.3], [*(q + out * side * 0.1), base + 5.3], [*(q + out * side * 0.7), base + 6.2], [*(q + out * side * 0.55), base + 6.25]], "horizontal_log", name)

    def add_bridge(self, roads, cfg):
        """The three-arched stone bridge from crossing.md, with its ramps and low walls. Sizes come from city.yaml."""
        a, b = np.array(roads["bridge_village"]), np.array(roads["bridge_far"])
        long = np.hypot(*(b[0, :2] - a[0, :2]))
        run = (b[0, :2] - a[0, :2]) / long
        out, mid, half = np.array([-run[1], run[0]]), (a[0, :2] + b[0, :2]) / 2, cfg["deck_width_m"] / 2
        end = (a[0, 2] + b[0, 2]) / 2
        deck = lambda q: end + (cfg["crown_m"] - end) * (1 - (2 * q / long) ** 2)
        q = np.linspace(-long / 2, long / 2, 121)

        def under(x):  # Lowest stone at this point: the arch, or the river bed
            for arch in cfg["arches"]:
                r = 2 * (x - arch["centre_m"]) / arch["span_m"]
                if abs(r) < 1:
                    top = deck(arch["centre_m"]) - cfg["cover_m"]
                    return cfg["spring_m"] + (top - cfg["spring_m"]) * np.sqrt(1 - r * r)
            return -4.0

        at = lambda x, side, z, more=0.0: [*(mid + run * x + out * side * (half + more)), z]
        for u, v in zip(q[:-1], q[1:]):
            m, lo = (u + v) / 2, under((u + v) / 2)
            x, y = (max(under(w), cfg["spring_m"]) for w in (u, v)) if lo > -4 else (lo, lo)
            self.add([at(u, -1, deck(u)), at(v, -1, deck(v)), at(v, 1, deck(v)), at(u, 1, deck(u))], "packed_earth", "Stone bridge")
            for s in (-1, 1):
                self.add([at(u, s, x, 0.3), at(v, s, y, 0.3), at(v, s, deck(v) + 0.8, 0.3), at(u, s, deck(u) + 0.8, 0.3)], "fieldstone_plinth", "Stone bridge")
                self.add([at(u, s, deck(u)), at(v, s, deck(v)), at(v, s, deck(v) + 0.8), at(u, s, deck(u) + 0.8)], "fieldstone_plinth", "Stone bridge")
                self.add([at(u, s, deck(u) + 0.8), at(v, s, deck(v) + 0.8), at(v, s, deck(v) + 0.8, 0.3), at(u, s, deck(u) + 0.8, 0.3)], "fieldstone_plinth", "Stone bridge")
            if lo > -4:  # The curved underside
                self.add([at(u, -1, x, 0.3), at(v, -1, y, 0.3), at(v, 1, y, 0.3), at(u, 1, x, 0.3)], "fieldstone_plinth", "Stone bridge")
        self.deck = np.array([[*(mid + run * x), deck(x)] for x in q])
        for road in (a[::6], b[::6]):
            d = np.gradient(road[:, :2], axis=0)
            n = np.column_stack([-d[:, 1], d[:, 0]]) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
            for k in range(len(road) - 1):
                e = lambda i, s, z: [*(road[i, :2] + n[i] * s * half), road[i, 2] + z]
                self.add([e(k, -1, 0.06), e(k + 1, -1, 0.06), e(k + 1, 1, 0.06), e(k, 1, 0.06)], "packed_earth", "Bridge ramps")
                for s in (-1, 1):
                    self.add([e(k, s, -4), e(k + 1, s, -4), e(k + 1, s, 0.06), e(k, s, 0.06)], "fieldstone_plinth", "Bridge ramps")

    def add_walkways(self, wide):
        """S3's two plank ways over the mill arm, level between their banks, on posts."""
        g, done = self.g, []
        for w in self.walks:
            p = np.array(w["line_m"], float)[:, :2]
            wet = np.array([g.x[0] < q[0] < g.x[-1] and g.y[-1] < q[1] < g.y[0] and g.wet[g.at(q)] for q in p])
            k = 0
            while k < len(p):
                if not wet[k]:
                    k += 1
                    continue
                m = k
                while m < len(p) and wet[m]:
                    m += 1
                u, v = p[max(k - 2, 0)], p[min(m + 1, len(p) - 1)]
                k = m
                c = (u + v) / 2
                if np.hypot(*(v - u)) < 6 or np.hypot(*(self.deck[:, :2] - c).T).min() < 45 or any(np.hypot(*(c - q)) < 14 for q in done):
                    continue
                done.append(c)
                zu, zv = (max(float(self.high(*q)), 1.0) + 0.1 for q in (u, v))
                n = max(2, int(np.hypot(*(v - u)) / 3))
                run = (v - u) / np.hypot(*(v - u))
                out = np.array([-run[1], run[0]]) * wide / 2
                self.add([[*(u - out), zu], [*(v - out), zv], [*(v + out), zv], [*(u + out), zu]], "cut_lumber", "Walkway")
                for s in (-1, 1):
                    self.add([[*(u + s * out), zu - 0.3], [*(v + s * out), zv - 0.3], [*(v + s * out), zv], [*(u + s * out), zu]], "horizontal_log", "Walkway")
                    self.add([[*(u + s * out), zu + 0.9], [*(v + s * out), zv + 0.9], [*(v + s * out), zv + 1.0], [*(u + s * out), zu + 1.0]], "horizontal_log", "Walkway")
                    for t in np.linspace(0, 1, n):
                        q, z = u + (v - u) * t + s * out, zu + (zv - zu) * t
                        self.add([[*(q - run * 0.1), -2.5], [*(q + run * 0.1), -2.5], [*(q + run * 0.1), z + 1.0], [*(q - run * 0.1), z + 1.0]], "horizontal_log", "Walkway")

    def far_trees(self):
        """Pines on the slopes round the village, outside S14's plan, spaced by the same rule."""
        land, g = self.g.land, self.g
        rng, gap = np.random.default_rng(7), self.cfg["far_tree_gap_m"]
        h, w = land.z.shape
        x, y = np.meshgrid(np.arange(land.west, land.west + w * land.step, gap), np.arange(land.north, land.north - h * land.step, -gap))
        x, y = (v.ravel() + rng.uniform(-0.45, 0.45, v.size) * gap for v in (x, y))
        i, j = (np.clip(np.round(v).astype(int), 0, n - 1) for v, n in zip(land.cell(x, y), (h, w)))
        ok = (land.slope[i, j] > 26) & (land.slope[i, j] < 100) & ~land.wet[i, j] & ~land.rock[i, j]
        ok &= ~((x > g.x[0]) & (x < g.x[-1]) & (y > g.y[-1]) & (y < g.y[0]))
        ok &= distance_transform_edt(~land.wet)[i, j] * land.step > 3
        z = self.high(x[ok], y[ok])
        high = rng.uniform(14, 24, ok.sum())
        return [dict(at_m=[a, b], kind="pine", height_m=round(c, 1), origin="ours", z=float(d)) for a, b, c, d in zip(x[ok], y[ok], high, z)]


def shadow_map(sc, up, way):
    """Which ground cells the sun can't reach, past roofs, trees and hills within 160 m."""
    g = sc.g
    top = sc.water.copy()
    for f in sc.faces:
        if f["kind"] in ("reed_thatch", "pine_shingle", "turf"):
            p = f["p"]
            lo, hi = p[:, :2].min(0), p[:, :2].max(0)
            a, b = g.at((lo[0], hi[1])), g.at((hi[0], lo[1]))
            cut = np.s_[a[0] : b[0] + 1, a[1] : b[1] + 1]
            if top[cut].size:
                mask = Image.new("1", top[cut].shape[::-1])
                ImageDraw.Draw(mask).polygon([((q[0] - g.x[a[1]]) / g.step, (g.y[a[0]] - q[1]) / g.step) for q in p], fill=1)
                top[cut] = np.where(np.asarray(mask), np.maximum(top[cut], p[:, 2].mean()), top[cut])
    for t in sc.trees:
        if g.x[0] < t["at_m"][0] < g.x[-1] and g.y[-1] < t["at_m"][1] < g.y[0]:
            i, j = g.at(t["at_m"])
            cut = np.s_[max(i - 5, 0) : i + 6, max(j - 5, 0) : j + 6]
            d = np.hypot(*(g.xy[cut] - np.array(t["at_m"])).transpose(2, 0, 1)) / 2.4
            top[cut] = np.where(d < 1, np.maximum(top[cut], t["z"] + t["height_m"] * (1 - 0.8 * d)), top[cut])
    dark, rise = np.zeros(top.shape, bool), np.tan(np.radians(up))
    dx, dy = np.sin(np.radians(way)), np.cos(np.radians(way))
    for d in np.r_[np.arange(1, 40, 1.0), np.arange(40, 160, 2.5)]:
        x, y = g.xy[..., 0] + dx * d, g.xy[..., 1] + dy * d
        i, j = ((g.north - y) / g.step).round().astype(int), ((x - g.west) / g.step).round().astype(int)
        ok = (i >= 0) & (i < top.shape[0]) & (j >= 0) & (j < top.shape[1])
        dark[ok] |= top[i[ok], j[ok]] > sc.water[ok] + 0.3 + d * rise
    return dark


class View:
    """One flat picture from one spot. Upright lines stay upright, as in an architect's drawing."""

    def __init__(self, sc, eye, look, view_deg, size, shift=0.0):
        self.sc, self.size = sc, size
        self.eye = np.array(eye, float)
        d = np.array(look, float)[:2] - self.eye[:2]
        self.f = d / np.hypot(*d)
        self.r = np.array([self.f[1], -self.f[0]])
        self.half = np.tan(np.radians(view_deg) / 2)
        w, h = size
        self.scale = w / 2 / self.half
        self.mid = h / 2 + shift * h  # Row of the horizon
        self.depth = np.full((h, w), np.inf)
        self.ids = np.zeros((h, w), np.int16)
        self.img = np.zeros((h, w, 3))
        self.names = [""]

    def flat(self, p):
        """Metres to columns, rows and distance ahead."""
        q = np.asarray(p, float) - self.eye
        t = q[:, :2] @ self.f
        u = q[:, :2] @ self.r
        return np.column_stack([self.size[0] / 2 + self.scale * u / t, self.mid - self.scale * q[:, 2] / t]), t

    def ground(self, season, light, dark):
        w, h = self.size
        u = (np.arange(w) + 0.5 - w / 2) / self.scale
        t = np.geomspace(0.6, self.sc.cfg["far_m"], 1500)
        x = self.eye[0] + (self.f[0] + u[:, None] * self.r[0]) * t
        y = self.eye[1] + (self.f[1] + u[:, None] * self.r[1]) * t
        z = self.sc.high(x, y)
        row = self.mid - self.scale * (z - self.eye[2]) / t
        best = np.minimum.accumulate(row, axis=1)  # Highest ground so far in each column
        rows = np.arange(h) + 0.5
        for c in range(w):
            k = np.searchsorted(-best[c], -rows, side="left")  # First sample at or above each row
            ok = k < len(t)
            self.depth[ok, c] = t[k[ok]]
        ok = np.isfinite(self.depth)
        d, v = self.depth[ok], (np.nonzero(ok)[1] + 0.5 - w / 2) / self.scale
        px, py = self.eye[0] + (self.f[0] + v * self.r[0]) * d, self.eye[1] + (self.f[1] + v * self.r[1]) * d
        colour, wet = self.sc.paint(px, py, season)
        e = np.maximum(0.5, d * 0.004)
        nx, ny = (self.sc.high(px - e, py) - self.sc.high(px + e, py)) / (2 * e), (self.sc.high(px, py - e) - self.sc.high(px, py + e)) / (2 * e)
        n = np.column_stack([nx, ny, np.ones(len(nx))])
        lit = np.clip((n / np.linalg.norm(n, axis=1)[:, None]) @ light["sun"], 0, 1)
        g = self.sc.g
        i, j = ((g.north - py) / g.step).round().astype(int), ((px - g.west) / g.step).round().astype(int)
        here = (i >= 0) & (i < g.z.shape[0]) & (j >= 0) & (j < g.z.shape[1])
        lit[here] *= np.where(dark[i[here], j[here]], 0.12, 1)
        shade = light["sky"] + light["direct"] * lit[:, None] * light["warm"]
        out = colour * shade
        gleam = 0.35 + 0.3 * noise(px * 0.6, py * 2.2, 1.4, 3)
        out[wet] = (colour * 0.55 + light["low"] * gleam[:, None] * 0.6)[wet]
        self.img[ok] = out

    def face(self, f, colour, light, code):
        p = f["p"]
        t = (p[:, :2] - self.eye[:2]) @ self.f
        if (t < NEAR).all():
            return 0
        if (t < NEAR).any():  # Cut off whatever is behind the eye
            out = []
            for k in range(len(p)):
                a, b, ta, tb = p[k], p[(k + 1) % len(p)], t[k], t[(k + 1) % len(p)]
                if ta >= NEAR:
                    out.append(a)
                if (ta >= NEAR) != (tb >= NEAR):
                    out.append(a + (b - a) * (NEAR - ta) / (tb - ta))
            p = np.array(out)
            if len(p) < 3:
                return 0
        s, t = self.flat(p)
        w, h = self.size
        x0, y0 = np.floor(np.maximum(s.min(0), 0)).astype(int)
        x1, y1 = np.ceil(np.minimum(s.max(0), [w, h])).astype(int)
        if x1 <= x0 or y1 <= y0:
            return 0
        mask = Image.new("1", (x1 - x0, y1 - y0))
        ImageDraw.Draw(mask).polygon([(float(np.clip(a - x0, -1e5, 1e5)), float(np.clip(b - y0, -1e5, 1e5))) for a, b in s], fill=1)
        mask = np.asarray(mask)
        fit = np.linalg.lstsq(np.column_stack([s, np.ones(len(s))]), 1 / t, rcond=None)[0]  # One over distance is flat across a face
        xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        far = 1 / np.maximum(fit[0] * xs + fit[1] * ys + fit[2], 1e-6)
        cut = np.s_[y0:y1, x0:x1]
        show = mask & (far < self.depth[cut] + 0.02)
        if show.any():
            a, b = p[1] - p[0], p[-1] - p[0]
            n = np.cross(a, b)
            n = n / max(np.linalg.norm(n), 1e-9)
            if n @ (self.eye - p[0]) < 0:
                n = -n
            lit = max(0, float(n @ light["sun"]))
            c = colour * (light["sky"] * (0.75 + 0.25 * abs(n[2])) + light["direct"] * lit * light["warm"])
            u = (xs[show] - w / 2) / self.scale
            d = far[show]
            px, py = self.eye[0] + (self.f[0] + u * self.r[0]) * d, self.eye[1] + (self.f[1] + u * self.r[1]) * d
            pz = self.eye[2] + (self.mid - ys[show]) / self.scale * d
            along = px * a[0] + py * a[1]
            along = along / max(np.hypot(*a[:2]), 1e-6)
            kind = f["kind"]
            fine = np.clip(1.6 - d / 45, 0.15, 1)
            if kind in ("tarred_plank", "horizontal_log", "cut_lumber"):
                board = np.modf(np.abs(along if kind != "horizontal_log" else pz) / 0.22)[0]
                grain = 1 - 0.35 * fine * (board < 0.14) + 0.25 * fine * (noise(np.floor(along / 0.22), 0, 1, 5) - 0.5)
            elif kind in ("pine_shingle",):
                course = np.modf(np.abs(pz) / 0.24)
                grain = 1 - 0.35 * fine * (course[0] < 0.2) + 0.3 * fine * (noise(np.floor(along / 0.18), course[1], 1, 6) - 0.5)
            elif kind in ("reed_thatch", "turf"):
                grain = 0.86 + 0.28 * noise(along, pz * 0.25, 0.12, 7) * fine + 0.12 * noise(along, pz, 2, 8)
            elif kind == "firewood":
                grain = 0.45 + 0.9 * noise(along, pz, 0.13, 10)
            elif kind == "fieldstone_plinth":
                grain = 0.75 + 0.5 * noise(along, pz, 0.38, 9)
            elif kind == "wattle_fence":
                grain = 0.75 + 0.4 * (np.modf(np.abs(pz) / 0.12)[0] > 0.4)
            else:
                grain = np.ones(len(d))
            if kind == "coals":
                self.img[cut][show] = colour
            elif kind == "window":  # Lit from inside in winter, dark by day
                self.img[cut][show] = colour * light["glow"] if light["glow"] else rgb("#3a3026") * 0.9
            else:
                self.img[cut][show] = c * grain[:, None]
            self.depth[cut][show] = far[show]
            self.ids[cut][show] = code
        return int(show.sum())

    def tree(self, t, colour, light, snow):
        s, d = self.flat([[*t["at_m"], t["z"]]])
        d = float(d[0])
        w, h = self.size
        if d < 3 or not -200 < s[0, 0] < w + 200:
            return
        k = self.scale / d
        tall = t["height_m"] * k
        pine = t["kind"] == "pine"
        half = (0.17 * t["height_m"] if pine else 0.42 * t["height_m"]) * k
        x0, x1 = int(max(s[0, 0] - half - 1, 0)), int(min(s[0, 0] + half + 2, w))
        y0, y1 = int(max(s[0, 1] - tall, 0)), int(min(s[0, 1] + 1, h))
        if x1 <= x0 or y1 <= y0:
            return
        xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        up = (s[0, 1] - ys) / max(tall, 1e-6)  # 0 at the foot, 1 at the top
        side = (xs - s[0, 0]) / max(half, 1e-6)
        seed = t["at_m"][0] * 7.3 + t["at_m"][1]
        if pine:
            tier = np.modf(up * 9 + 0.3 * np.modf(abs(seed))[0])[0]
            edge = np.clip(1.06 - up, 0, 1) * (0.62 + 0.38 * (1 - tier)) * (0.8 + 0.4 * noise(ys, seed, max(tall / 28, 1), 2))
            leaf = (up > 0.13) & (np.abs(side) < edge)
        else:
            leaf = np.zeros(xs.shape, bool)
            for n, (cx, cy, cr) in enumerate(((0, 0.76, 0.24), (-0.45, 0.56, 0.2), (0.42, 0.6, 0.21), (-0.2, 0.36, 0.17), (0.32, 0.38, 0.16), (0.05, 0.55, 0.24))):
                wob = np.modf(abs(np.sin(seed + n * 1.7) * 43.1))[0] - 0.5
                leaf |= ((up - cy - wob * 0.08) / cr) ** 2 + ((side - cx - wob * 0.2) / (cr * 2.3)) ** 2 < 0.55 + 0.75 * noise(xs, ys, max(tall / 16, 1), seed % 9)
            if snow:
                leaf &= noise(xs, ys, max(tall / 40, 1), 4) > 0.72
        trunk = (np.abs(side) < (0.06 if pine else 0.05)) & (up < 0.6)
        cut = np.s_[y0:y1, x0:x1]
        show = (leaf | trunk) & (d < self.depth[cut])
        if not show.any():
            return
        sun = 0.5 + 0.5 * np.clip(side * float(self.r @ light["sun"][:2]) * 1.6 + 0.15, -1, 1)
        c = np.where(leaf[..., None], colour, np.array([58, 44, 34.0]))
        if snow and pine:
            cap = (tier > 0.62) & leaf & (noise(xs, ys, max(tall / 20, 1), 3) > 0.35)
            c = np.where(cap[..., None], np.array([205, 216, 230.0]), c)
        tint = 0.82 + 0.36 * np.modf(abs(np.sin(seed) * 91.7))[0]
        c = c * tint * (light["sky"] + light["direct"] * sun[..., None] * 0.8 * light["warm"]) * (0.75 + 0.4 * noise(xs, ys, max(tall / 24, 1), 1))[..., None]
        self.img[cut][show] = c[show]
        self.depth[cut][show] = d
        self.ids[cut][show] = -1

    def air(self, light):
        """Sky, then haze that thickens with distance."""
        h, w = self.depth.shape
        up = np.clip((self.mid - np.arange(h)) / max(self.mid, 1), 0, 1)[:, None, None]
        sky = light["low"] * (1 - up) ** 1.5 + light["high"] * (1 - (1 - up) ** 1.5)
        xs, ys = np.meshgrid(np.arange(w), np.arange(h))
        cloud = noise(xs, ys * 3.2, w / 5, 1) * 0.6 + noise(xs, ys * 3.5, w / 14, 2) * 0.4
        sky = sky + (np.clip(cloud - 0.45, 0, 1) * light["cloud"])[..., None]
        far = np.where(np.isfinite(self.depth), 1 - np.exp(-self.depth / light["haze_m"]), 1)[..., None]
        base = np.where(np.isfinite(self.depth)[..., None], light["low"], sky)
        self.img = self.img * (1 - far) + base * far

    def plume(self, p, light, wind):
        """Smoke rising from a roof and bending with the wind."""
        s, d = self.flat([p])
        if d[0] < 5:
            return
        k = self.scale / d[0]
        h, w = self.depth.shape
        for n in range(26):
            q = n / 25
            x, y, r = s[0, 0] + wind * k * 9 * q**1.6, s[0, 1] - k * 11 * q, k * (0.35 + 1.7 * q)
            x0, x1, y0, y1 = int(max(x - r, 0)), int(min(x + r + 1, w)), int(max(y - r, 0)), int(min(y + r + 1, h))
            if x1 <= x0 or y1 <= y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            a = np.clip(1 - ((xs - x) ** 2 + (ys - y) ** 2) / r**2, 0, 1) * 0.16 * (1 - q) ** 0.8
            a = a * (self.depth[y0:y1, x0:x1] > d[0] - 1)
            self.img[y0:y1, x0:x1] = self.img[y0:y1, x0:x1] * (1 - a[..., None]) + light["smoke"] * a[..., None]


def light_for(cfg):
    """Sun direction and colours for one season and hour."""
    up, way = (float(v) for v in sun(45, cfg["sun_dec_deg"], cfg["hour"] - 12))
    a, b = np.radians(up), np.radians(way)
    v = {k: rgb(cfg[k]) for k in ("low", "high", "smoke")}
    return dict(v, up=up, way=way, sun=np.array([np.cos(a) * np.sin(b), np.cos(a) * np.cos(b), np.sin(a)]), warm=np.array(cfg["warm"]), sky=np.array(cfg["sky"]), direct=cfg["direct"], cloud=cfg["cloud"], haze_m=cfg["haze_m"], glow=cfg["glow"])


COLOURS = dict(firewood=rgb("#8a6a45"), linen=rgb("#c9c0aa"), coals=rgb("#ff8a2a"), window=rgb("#e8a64a"), door=rgb("#5a3a24"), gap=rgb("#17120e"), turf=rgb("#5f6b3a"))


def draw(sc, shot, season, size, dark, light, people=True):
    eye = [*shot["eye_m"], float(sc.high(*shot["eye_m"])) + shot["eye_high_m"]]
    if shot.get("on_bridge"):
        eye[2] = float(sc.deck[np.argmin(np.hypot(*(sc.deck[:, :2] - eye[:2]).T)), 2]) + shot["eye_high_m"]
    v = View(sc, eye, shot["look_m"], shot["view_deg"], size, shot.get("shift", 0))
    v.ground(season, light, dark)
    skins = sc.colour["autumn"]
    owners = {}
    for f in sc.faces:
        code = owners.setdefault(f["owner"], len(owners) + 1)
        c = COLOURS.get(f["kind"])
        if c is None:
            c = skins[f["kind"]]
            a, b = f["p"][1] - f["p"][0], f["p"][-1] - f["p"][0]
            n = np.cross(a, b)
            if season == "winter" and abs(n[2]) > 0.35 * np.linalg.norm(n):
                c = sc.colour["winter"].get(f["kind"], rgb("#dfe6ee"))
        v.face(f, c, light, code)
    tints = {k: rgb(sc.cfg["trees"][season][k]) for k in ("pine", "maple")}
    for t in sc.trees:
        v.tree(t, tints[t["kind"]], light, season == "winter")
    v.air(light)
    ahead = np.array(shot["look_m"][:2], float) - shot["eye_m"][:2]
    blows = np.array(sc.cfg["light"][season]["wind_to"])  # East and north. How much of it runs across the picture
    breeze = float(blows @ [ahead[1], -ahead[0]] / np.hypot(*ahead))
    for s in sc.smoke:
        v.plume(s["p"], light, breeze)
    v.owners = owners
    return v


def shown(sc, shot, v, names):
    """How much of each subject the picture shows, against the same picture with nothing in the way."""
    out = {}
    w, h = v.size
    for name in names:
        alone = View(sc, v.eye, shot["look_m"], shot["view_deg"], v.size, shot.get("shift", 0))
        full = View(sc, v.eye, shot["look_m"], shot["view_deg"], (w * 3 // 2, h * 3 // 2), 0)  # Half the size with a wide margin, to count what falls outside the frame
        full.scale, full.mid = v.scale / 2, h / 2 + v.mid / 2
        light = dict(sky=np.ones(3), direct=0, warm=np.ones(3), sun=np.array([0, 0, 1.0]), glow=0)
        for f in sc.faces:
            if f["owner"] == name:
                alone.face(f, np.ones(3), light, 1)
                full.face(f, np.ones(3), light, 1)
        see = v.ids == v.owners.get(name, -9)
        frame, whole = (alone.ids == 1).sum(), (full.ids == 1).sum() * 4
        cols = np.flatnonzero(see.any(0))
        out[name] = dict(seen=round(float(see.sum() / max(frame, 1)), 2), in_frame=round(float(min(frame / max(whole, 1), 1)), 2), of_picture_pct=round(float(100 * see.mean()), 1), columns=[int(cols[0]), int(cols[-1])] if len(cols) else None)
    return out


def upright(v, names, subjects):
    """Best 9:16 cut of the wide picture, as its left edge, and how much of the subjects it keeps."""
    h, w = v.depth.shape
    cut = int(h * 9 / 16)
    parts = [(v.ids == v.owners[n]).sum(0) for n in names if n in v.owners]
    parts = [np.cumsum(np.r_[0, p]) / p.sum() for p in parts if p.sum()]
    if not parts:
        return None
    keep = np.min([p[cut:] - p[:-cut] for p in parts], axis=0)
    k = int(np.argmax(keep))
    return dict(left=round(k / w, 3), wide=round(cut / w, 3), keeps_least=round(float(keep[k]), 2))


def find(sc, shot, count=8):
    """Try spots on open ground and rank them by how well they show every subject."""
    q, g = shot["search"], sc.g
    rng = np.random.default_rng(3)
    mids = {n: np.mean([f["p"].mean(0)[:2] for f in sc.faces if f["owner"] == n], axis=0) for n in shot["subjects"]}
    best = []
    code = {n: sc.names.index(n) for n in ("water", "rock", "building", "beds", "channel")}
    dark, light = np.zeros(g.z.shape, bool), light_for(sc.cfg["light"]["autumn"])
    shore = g.away(g.wet)
    x0, x1, y0, y1 = q["window_m"]
    tried = 0
    while tried < q.get("tries", 60):
        p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        inside = g.x[0] < p[0] < g.x[-1] and g.y[-1] < p[1] < g.y[0]
        if inside and (sc.look[g.at(p)] in code.values() or shore[g.at(p)] < 2):
            continue
        tried += 1
        way = {n: np.degrees(np.arctan2(*(m - p))) for n, m in mids.items()}
        base = next(iter(way.values()))
        turn = np.array([(a - base + 180) % 360 - 180 for a in way.values()])
        if np.ptp(turn) > shot["view_deg"] - 12:
            continue
        a = np.radians(base + (turn.max() + turn.min()) / 2)
        s = dict(shot, eye_m=p.round(1).tolist(), look_m=(p + 50 * np.array([np.sin(a), np.cos(a)])).round(1).tolist())
        v = draw(sc, s, "autumn", (320, 180), dark, light)
        see = shown(sc, s, v, shot["subjects"])
        score = min(r["seen"] * r["in_frame"] for r in see.values()) + 0.01 * sum(min(r["of_picture_pct"], 15) for r in see.values())
        best.append((round(score, 3), s["eye_m"], s["look_m"], {n: (r["seen"], r["in_frame"], r["of_picture_pct"]) for n, r in see.items()}))
    return sorted(best, key=lambda r: -r[0])[:count]


WORK = {}  # Each worker keeps its own scene


def get_ready(city):
    sc = Scene(city)
    lights = {k: light_for(c) for k, c in sc.cfg["light"].items()}
    WORK.update(sc=sc, lights=lights, dark={k: shadow_map(sc, l["up"], l["way"]) for k, l in lights.items()})


def picture(job):
    """Draw one shot in one season. The last season also measures what it shows."""
    k, season, measure = job
    sc, shot = WORK["sc"], WORK["sc"].cfg["shots"][k]
    big = draw(sc, shot, season, (1920, 1080), WORK["dark"][season], WORK["lights"][season])
    name = f"{shot['id']}_{season}.jpg"
    Image.fromarray(np.clip(big.img, 0, 255).astype(np.uint8)).resize((1280, 720), Image.LANCZOS).save(sc.g.land.data / "shots" / name, quality=90)
    if not measure:
        return k, season, name, None
    skip = ("FN", "GT", "GD", "BR", "Stone", "FW", "YD", "Water", "root", "Bridge", "Walk", "Mill channel")
    return k, season, name, dict(
        sees=shown(sc, shot, big, shot["subjects"]),
        upright=upright(big, shot.get("upright_subjects", shot["subjects"][:1]), shot["subjects"]),
        buildings_seen=int(sum((big.ids == c).mean() > 0.0003 for n, c in big.owners.items() if n and not n.startswith(skip) and n in sc.known)),
    )


def phone(job):
    """The same subject filmed upright, the way a Short is. Its own lens and spot, not a cut from the wide picture."""
    k, season = job
    sc, shot = WORK["sc"], WORK["sc"].cfg["shots"][k]
    own = shot | shot["phone"]
    big = draw(sc, own, season, (1080, 1920), WORK["dark"][season], WORK["lights"][season])
    name = f"{shot['id']}_phone.jpg"
    Image.fromarray(np.clip(big.img, 0, 255).astype(np.uint8)).resize((720, 1280), Image.LANCZOS).save(sc.g.land.data / "shots" / name, quality=88)
    see = shown(sc, own, big, own["subjects"])
    return k, dict(file=f"shots/{name}", season=season, eye_m=own["eye_m"], look_m=own["look_m"], view_deg=own["view_deg"], sees=see)


def run(city, only=(), workers=4):
    get_ready(city)
    sc = WORK["sc"]
    (sc.g.land.data / "shots").mkdir(exist_ok=True)
    plan = [(k, s) for k, s in enumerate(sc.cfg["shots"]) if not only or s["id"] in only]
    jobs = [(k, season, season == s["seasons"][-1]) for k, s in plan for season in s["seasons"]]
    if len(jobs) > 1:
        with ProcessPoolExecutor(min(workers, len(jobs)), initializer=get_ready, initargs=(city,)) as pool:
            done, tall = pool.map(picture, jobs), pool.map(phone, [(k, s["seasons"][0]) for k, s in plan])
            done, tall = list(done), dict(tall)
    else:
        done, tall = [picture(j) for j in jobs], dict(phone((k, s["seasons"][0])) for k, s in plan)
    result, problems, need = [], [], sc.cfg["need"]
    for k, shot in plan:
        row = {n: shot[n] for n in ("id", "name", "shot", "eye_m", "look_m", "eye_high_m", "view_deg", "subjects", "teaches", "differs", "caption", "notice", "upright_note") if n in shot}
        row["pictures"] = {season: f"shots/{name}" for i, season, name, _ in done if i == k}
        row.update(next(m for i, _, _, m in done if i == k and m))
        row["phone"] = tall[k]
        for n, r in tall[k]["sees"].items():
            if r["seen"] < need["seen"] or r["in_frame"] < need["in_frame"]:
                problems.append(f"{shot['id']} shows {n} poorly on a phone: {r}")
        for n, r in row["sees"].items():
            if r["seen"] < need["seen"] or r["in_frame"] < need["in_frame"] or r["of_picture_pct"] < shot.get("least_pct", need["of_picture_pct"]):
                problems.append(f"{shot['id']} shows {n} poorly: {r}")
        if row["upright"] is None or row["upright"]["keeps_least"] < shot.get("upright_least", need["upright"]):
            problems.append(f"{shot['id']} loses its subject in the 9:16 cut: {row['upright']}")
        result.append(row)
    if not only:
        note = "Flat pictures worked out from S4 to S14. Light, haze and plants between the measured trees are drawn by rule, not measured."
        (sc.g.land.data / "shots.json").write_text(json.dumps(dict(note=note, shots=result, problems=problems), ensure_ascii=False), encoding="utf-8")
    return result, problems


if __name__ == "__main__":
    args = sys.argv[2:]
    if "--find" in args:
        scene = Scene(sys.argv[1])
        for s_ in scene.cfg["shots"]:
            if s_["id"] in args:
                print(s_["id"], *find(scene, s_), sep="\n  ")
    else:
        rows, bad = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood", args)
        for r_ in rows:
            print(r_["id"], r_["sees"], r_["upright"], r_["buildings_seen"])
        print("\n".join(bad) or "No problems")
        sys.exit(bool(bad))
