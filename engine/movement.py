"""How people, water, animals and logs move through Riverwood, for sheet S3.

Run: python -m engine.movement riverwood        (about 20 seconds, after engine.atlas, engine.people and engine.woodland)

Finds walking routes on the game's own ground at our size, counts who uses them each day and shows
where they share space. New homes have no place until S4, so only the six known homes are routed.
Writes movement.json and walkable.png beside the atlas data.

Widths are the least that surely fits. The survey has one height every step_m, so a way can be one step wider.
"""

import json
import math
import sys

import numpy as np
from matplotlib.path import Path as Shape
from PIL import Image
from scipy.ndimage import distance_transform_edt, label
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from engine import atlas
from engine import hydrology as hy
from engine.landfacts import Land
from engine.layout import Layout
from engine.schema import load_yaml


MAP_EDGES = "South road", "Far side of the bridge"  # Routes begin here because the drawing does. There is no door.


def chain(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def even(p, gap=0.5):
    d = chain(p)
    at = np.linspace(0, d[-1], max(2, math.ceil(d[-1] / gap) + 1))
    return np.column_stack([np.interp(at, d, v) for v in np.asarray(p, float).T])


class Ground:
    """The village part of the survey, with the crossings laid over it."""

    def __init__(self, land, cfg, study, points):
        west, east, south, north = np.array(cfg["window_m"], float) + np.array([-1, 1, -1, 1]) * cfg.get("margin_m", 0)
        i0, j0 = land.near(west, north)
        i1, j1 = land.near(east, south)
        cut = np.s_[i0:i1, j0:j1]
        self.step = land.step
        self.z, self.wet, self.slope, self.rock = (a[cut].copy() for a in (land.z, land.wet, land.slope, land.rock))
        self.flood = np.asarray(Image.open(land.data / "flood_m.png"))[cut] / 50.0  # Rise at which each cell floods, 0 if never
        self.x = land.west + (j0 + np.arange(self.z.shape[1])) * land.step
        self.y = land.north - (i0 + np.arange(self.z.shape[0])) * land.step
        self.xy = np.stack(np.meshgrid(self.x, self.y), -1)
        flat = self.xy.reshape(-1, 2)
        self.house = np.zeros(self.z.shape, bool)
        for mark in land.sheet["landmarks"]:
            if mark.get("footprint_m") and mark["name"] != "Sawmill":
                self.house |= Shape(mark["footprint_m"]).contains_points(flat).reshape(self.z.shape)
        self.free = ~(self.wet | self.rock | self.house)
        parts, _ = label(~self.wet)
        self.bank = parts == np.bincount(parts[parts > 0]).argmax()
        self.deck = np.zeros(self.z.shape, bool)
        self.tree = cKDTree(flat)
        for ends in points.values():  # Timber ways run level between the dry ground at each end.
            p = even(ends)
            near = [self.dry(q) for q in (p[0], p[-1])]
            p = even(np.vstack([near[0][:2], ends, near[1][:2]]))
            self.lay(p, np.interp(chain(p), [0, chain(p)[-1]], [near[0][2], near[1][2]]), cfg["walkway_width_m"])
        a, b = (np.array(study[k]) for k in ("bridge_village", "bridge_far"))
        p = even(np.vstack([a[0, :2], b[0, :2]]))
        t = chain(p) / chain(p)[-1]
        self.lay(p, a[0, 2] + (points_crown(a, b) - a[0, 2]) * 4 * t * (1 - t), cfg["bridge_width_m"])
        for r in (a, b):  # The bridge needs its ramps, so they come with it.
            r = r[(r[:, 0] >= self.x[0]) & (r[:, 0] <= self.x[-1]) & (r[:, 1] <= self.y[0]) & (r[:, 1] >= self.y[-1])]
            self.lay(r[:, :2], r[:, 2], cfg["bridge_width_m"])

    def lay(self, p, z, width):
        d, k = cKDTree(p).query(self.xy.reshape(-1, 2), distance_upper_bound=max(width / 2, self.step))
        on = np.isfinite(d)
        for grid, value in ((self.z, np.asarray(z)[np.minimum(k, len(p) - 1)]), (self.free, np.ones(len(d), bool)), (self.deck, np.ones(len(d), bool))):
            grid.ravel()[on] = value[on]

    def cell(self, p, ok=None):
        """Nearest cell to a place that someone can stand on."""
        ok = self.free if ok is None else ok & self.free
        ids = np.flatnonzero(ok)
        return int(ids[np.argmin(((self.xy.reshape(-1, 2)[ids] - np.asarray(p, float)) ** 2).sum(1))])

    def dry(self, p):
        k = self.cell(p)
        return np.r_[self.xy.reshape(-1, 2)[k], self.z.ravel()[k]]

    def graph(self, foot):
        g = hy.street_graph(self.free).tocoo()
        run = g.data * self.step
        pct = 100 * np.abs(self.z.ravel()[g.row] - self.z.ravel()[g.col]) / run
        side = np.where(self.deck, 0, self.slope).ravel()  # Walking along a steep bank is hard too, not only up it.
        felt = np.maximum(pct, (side[g.row] + side[g.col]) / 2)
        g.data = np.where(pct <= foot["steepest_pct"], run * (1 + (felt / foot["comfortable_pct"]) ** 2), np.inf)
        return g.tocsr()

    def reach(self, starts, foot):
        self._g = getattr(self, "_g", None)
        if self._g is None:
            self._g = self.graph(foot)
        return dijkstra(self._g, directed=False, indices=starts, return_predecessors=True)

    def path(self, back, goal):
        nodes = [int(goal)]
        while back[nodes[-1]] >= 0:
            nodes.append(back[nodes[-1]])
        return np.array(nodes[::-1])


def points_crown(a, b):
    return max(a[0, 2], b[0, 2]) + 2.2  # Deck rise at mid-span, crossing.md


def cut_at(g, nodes):
    """River rise that first covers a way, or None. A deck goes under when the water passes its own height."""
    deck, z, f = (a.ravel()[nodes] for a in (g.deck, g.z, g.flood))
    rise = np.where(deck, np.ceil(np.maximum(z, 0.01)), np.where(f > 0, f, np.inf))
    low = float(rise.min())
    return int(low) if low <= 4 else None


def arms(g, box, places):
    """Which of the river's arms beside the island each place stands on, as a number."""
    west, east, south, north = box
    x, y = g.xy[..., 0], g.xy[..., 1]
    ids, count = label(g.wet & (x > west) & (x < east) & (y > south) & (y < north))
    if count < 2:
        raise ValueError("The island no longer splits the river inside this box")
    p = g.xy[ids > 0]
    return {k: int(ids[ids > 0][np.hypot(*(p - np.asarray(v, float)).T).argmin()]) for k, v in places.items()}


def describe(g, nodes):
    p, z = g.xy.reshape(-1, 2)[nodes], g.z.ravel()[nodes]
    d = chain(p)
    every = max(1, round(4 / g.step))
    rise = np.diff(z[::every])
    run = np.maximum(np.diff(d[::every]), 1e-6)
    low = float(z.min())
    side = np.where(g.deck, 0, g.slope).ravel()[nodes]
    return dict(
        length_m=round(float(d[-1])), climb_m=round(float(np.clip(np.diff(z), 0, None).sum()), 1),
        steepest_pct=round(float(100 * np.abs(rise / run).max())) if len(rise) else 0,
        steepest_side_pct=round(float(side.max())), lowest_m=round(low, 1), floods_at_m=cut_at(g, nodes),
        on_deck_m=round(float(g.deck.ravel()[nodes].mean() * d[-1])),
        line_m=np.c_[p, z][:: max(1, every // 2)].round(1).tolist() + [np.r_[p[-1], z[-1]].round(1).tolist()],
    )


def gentlest(g, a, b):
    """The steepest ground you cannot avoid between two places, without digging."""
    ok = np.sort(np.unique(np.round(np.where(g.deck, 0, g.slope)[g.free], 1)))
    low, high = 0, len(ok) - 1
    slope = np.where(g.deck, 0, g.slope)

    def joined(limit):
        open_ = g.free & (slope <= limit)
        ids, _ = label(open_)
        disc = lambda k: {v for v in ids[np.hypot(*(g.xy - g.xy.reshape(-1, 2)[k]).transpose(2, 0, 1)) < 4] if v}
        return bool(disc(a) & disc(b))

    if not joined(ok[high]):
        return None
    while low < high:
        mid = (low + high) // 2
        low, high = (low, mid) if joined(ok[mid]) else (mid + 1, high)
    return round(float(ok[low]), 1)


def widths(g, clear_pct):
    """Clear width at each cell, taking the cell as the middle of the way. Water, rock, houses and steep ground block it."""
    open_ = g.free & (np.where(g.deck, 0, g.slope) <= clear_pct)
    return np.where(open_, (2 * distance_transform_edt(np.pad(open_, 1, mode="edge"))[1:-1, 1:-1] - 1) * g.step, 0.0)


def widest_way(g, room, a, b, reach_m=6):
    """The roomiest way between two places: its width at the tightest spot, and where that is. Decks count as open."""
    flat = g.xy.reshape(-1, 2)
    disc = lambda k: np.flatnonzero(np.hypot(*(flat - flat[k]).T) < reach_m)
    start, goal, best = disc(a), disc(b), None
    for w in np.unique(room[room > 0].round(3)):
        ids = label((room >= w - 1e-3) | g.deck)[0].ravel()
        if not ({v for v in ids[start] if v} & {v for v in ids[goal] if v}):
            break
        best = w
    if best is None:
        return None
    mask = (room >= best - 1e-3) | g.deck
    s = start[mask.ravel()[start]]
    cost, back, _ = dijkstra(hy.street_graph(mask), directed=False, indices=s, return_predecessors=True, min_only=True)
    ok = goal[np.isfinite(cost[goal])]
    nodes = g.path(back, ok[cost[ok].argmin()])
    nodes = nodes[~g.deck.ravel()[nodes]]
    k = nodes[room.ravel()[nodes].argmin()]
    return dict(clear_width_m=round(float(best), 1), at_m=flat[k].round(1).tolist())


def nearest_mark(p, marks):
    name = min(marks, key=lambda n: np.hypot(*(np.asarray(marks[n], float) - p)))
    return dict(near=name, near_m=round(float(np.hypot(*(np.asarray(marks[name], float) - p)))))


def along(g, route, cfg, far_m=20):
    """Points down a route off its decks and away from any door, with the open ground straight across each.

    Measured outward from the way until something blocks it. 0 means the way itself crosses ground steeper than clear_pct."""
    p = even(np.array(route["line_m"])[:, :2], g.step)
    d = chain(p)
    look = max(1, round(cfg["meet_m"] / g.step))
    k = np.arange(len(p))
    ahead = p[np.minimum(k + look, len(p) - 1)] - p[np.maximum(k - look, 0)]
    turn = np.arctan2(ahead[:, 1], ahead[:, 0]) + np.pi / 2
    first, last = (0 if route[e] in MAP_EDGES else cfg["ends_m"] for e in ("start", "end"))
    open_ = g.free & (np.where(g.deck, 0, g.slope) <= cfg["clear_pct"])
    x0, y0 = g.xy[0, 0]

    def at(q, grid):
        i, j = np.rint((y0 - q[..., 1]) / g.step).astype(int), np.rint((q[..., 0] - x0) / g.step).astype(int)
        inside = (i >= 0) & (j >= 0) & (i < grid.shape[0]) & (j < grid.shape[1])
        return inside & grid[np.clip(i, 0, grid.shape[0] - 1), np.clip(j, 0, grid.shape[1] - 1)]

    keep = (d >= first) & (d <= d[-1] - last) & ~at(p, g.deck)
    p, turn = p[keep], turn[keep]
    gap = g.step / 8
    out = np.arange(0, far_m + gap, gap)
    spans = []
    for lean in np.radians([-30, -15, 0, 15, 30]):  # The line steps from cell to cell, so its direction is rough.
        way = np.column_stack([np.cos(turn + lean), np.sin(turn + lean)])
        spans.append(sum(np.cumprod(at(p[:, None] + side * out[None, :, None] * way[:, None], open_), axis=1).sum(1) for side in (1, -1)) * gap)
    return p, np.min(spans, axis=0) if len(p) else np.zeros(0)


def tight_spots(g, routes, cfg, count=6, named=()):
    """The narrowest places on any route, however quiet, and who has to use them.

    Named places come first, where they were. A new one joins them if it is narrower than the widest of them."""
    rows = []
    for r in routes:
        p, w = along(g, r, cfg)
        r["narrowest"] = dict(clear_width_m=round(float(w.min()), 1), at_m=p[w.argmin()].round(1).tolist()) if len(p) else None
        rows += [(float(v), *q) for q, v in zip(p, w)]
    out = []
    narrow = sorted(rows)
    old = [(min((w for w, a, b in rows if math.dist((a, b), q) < 2), default=math.nan), *q) for q in named]
    for k, (w, x, y) in enumerate(old + narrow):
        if k >= len(old) and (w >= max(q[0] for q in old) if old else len(out) == count):
            break
        if k >= len(old) and any(np.hypot(x - q["at_m"][0], y - q["at_m"][1]) < cfg["pinch_apart_m"] for q in out):
            continue
        users = [r for r in routes if np.hypot(*(even(np.array(r["line_m"])[:, :2]) - [x, y]).T).min() <= cfg["meet_m"]]
        out.append(dict(at_m=[round(x, 1), round(y, 1)], clear_width_m=round(w, 1), kinds=sorted({r["kind"] for r in users}), passes_a_day=round(sum(r["passes_a_day"] for r in users))))
    return out


def pinches(g, routes, cfg, count=8, edges=(), named=()):
    """Spots where the most kinds of traffic share the ground, and how much room there is. Not a search for narrow places.

    Named places come first, where they were. A new one joins them if it is busier than half of them."""
    flat = g.xy.reshape(-1, 2)
    kinds, passes = {}, np.zeros(len(flat))
    for r in routes:
        near, _ = cKDTree(even(np.array(r["line_m"])[:, :2])).query(flat, distance_upper_bound=cfg["meet_m"])
        on = np.isfinite(near)
        kinds.setdefault(r["kind"], np.zeros(len(flat), bool))[:] |= on
        passes += on * r["passes_a_day"]
    n = sum(v.astype(int) for v in kinds.values())
    room = widths(g, cfg["clear_pct"]).ravel()
    deck_width = lambda p: cfg["bridge_width_m"] if p[1] > cfg.get("bridge_north_of_m", -np.inf) else cfg["walkway_width_m"]
    score = np.where(g.free.ravel(), n * 1e6 + passes, -1)
    for p in edges:  # Every line starts here because the map does, so it is not a meeting point.
        score[np.hypot(*(flat - np.asarray(p, float)).T) < cfg["pinch_apart_m"]] = -1
    out = []
    old = [g.cell(p) for p in named]
    least = np.median(score[old]) if old else -1
    while old or named or len(out) < count:
        k = old.pop(0) if old else int(score.argmax())
        if len(out) >= len(named) and (n[k] < 3 or score[k] <= least):
            break
        close = np.hypot(*(flat - flat[k]).T) < cfg["meet_m"]
        out.append(dict(
            at_m=flat[k].round(1).tolist(), kinds=sorted(q for q, v in kinds.items() if v[k]), passes_a_day=round(float(passes[k])),
            clear_width_m=deck_width(flat[k]) if g.deck.ravel()[k] else round(float(room[close].max()), 1), ground_m=round(float(g.z.ravel()[k]), 1), on_deck=bool(g.deck.ravel()[k]),
        ))
        score[np.hypot(*(flat - flat[k]).T) < cfg["pinch_apart_m"]] = -1
    return out


def at_buildings(g, routes, marks, cfg):
    """Who comes to each building, who only walks past it, and when its ground floods."""
    out = {}
    for m in marks:
        ring = even(np.vstack([m["footprint_m"], m["footprint_m"][:1]])) if m.get("footprint_m") else np.array([m["at_m"]], float)
        tree = cKDTree(ring)
        near = [r for r in routes if tree.query(even(np.array(r["line_m"])[:, :2]))[0].min() <= cfg["beside_m"]]
        ends = [r for r in routes if m["name"] in (r["start"], r["end"])]
        rise = g.flood.ravel()[g.tree.query(ring)[1]]
        if m["name"] == "Stone bridge":  # Water always runs under it. What matters is the lowest part of the deck and ramps.
            rise = np.ceil(g.z[g.deck & (g.xy[..., 1] > cfg["bridge_north_of_m"])].min(keepdims=True))
        out[m["name"]] = dict(
            at_m=m["at_m"], comes_here=[r["id"] for r in ends], walks_past=[r["id"] for r in near if r not in ends],
            passes_a_day=round(sum(r["passes_a_day"] for r in {r["id"]: r for r in near + ends}.values())),
            ground_floods_at_m=int(rise[rise > 0].min()) if (rise > 0).any() else None,
        )
    return out


def save_walkable(g, file):
    """What each cell is, so the checker can test a drawn strip: 0 clear, 1 water, 2 rock, 3 building, 4 deck."""
    code = np.zeros(g.z.shape, np.uint8)
    for value, mask in ((1, g.wet), (2, g.rock), (3, g.house), (4, g.deck)):
        code[mask] = value
    Image.fromarray(code).save(file)
    return dict(file=file.name, west=float(g.x[0]), north=float(g.y[0]), step_m=g.step)


def banks(g, cfg):
    """Dry cells on the village side where a bucket reaches the water."""
    shore = g.bank & g.free & ~g.deck & (distance_transform_edt(~g.wet) * g.step <= cfg["bank_reach_m"]) & (g.slope <= cfg["steep_bank_pct"]) & (g.z < 1.5)
    return shore, shore & (g.xy[..., 1] < cfg["upstream_of_m"])


def woods(spec, city, cfg):
    """In which direction from the village the working woods lie."""
    from engine import seasonal, woodland

    s = hy.Survey(spec, atlas.sk.ROOT / "pipeline/cities" / city / "base")
    seasonal.regional_grid(s, atlas.sk.DEFAULT_ESM, woodland=spec["woodland"]["region"])
    woodland.forest_map(s)
    z, o, *_ = s.plot["region"]
    masks = s.plot["wood"][1]
    step = atlas.sk.STEP * s.factor
    at = (np.array(cfg["centre_m"]) / s.factor - o) / [atlas.sk.STEP, -atlas.sk.STEP]
    i, j = np.nonzero(masks["working"])
    dx, dy = (j - at[0]) * step, -(i - at[1]) * step
    way = np.round(((np.degrees(np.arctan2(dx, dy)) + 360) % 360) / 45).astype(int) % 8
    ha = step**2 / 1e4
    names = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
    return dict(
        working_ha=round(len(i) * ha, 1),
        by_direction_ha={n: round(float((way == k).sum() * ha), 1) for k, n in enumerate(names)},
        middle_distance_m=round(float(np.median(np.hypot(dx, dy)))),
        note="Straight-line directions from the village. Which woods need the bridge is not worked out, because the survey shows no water on the falls.",
    )


def survey(city):
    """The ground of the village with its crossings, and where the known things stand. Sheets S3 and S4 share it."""
    out, drafts = atlas.paths(city)
    cfg = load_yaml(drafts / "movement.yaml")
    spec = load_yaml(atlas.sk.ROOT / "cities" / city / "city.yaml")
    land = Land(city)
    study = json.loads((out / "data/rough_study.json").read_text(encoding="utf-8"))["roads_xyz_m"]
    refs = {r["form_id"]: r for r in json.loads((out.parent / "base/refs.json").read_text(encoding="utf-8"))}
    fac = spec["enlargement"]["linear_scale_multiplier"] / spec["terrain"]["game_units_per_m"]
    at = lambda k: np.array(refs[k]["game_xyz"][:2]) * fac
    move = Layout(load_yaml(drafts / "next.yaml")["core"])
    g = Ground(land, cfg, study, {k: np.array([at(m) for m in v]) for k, v in cfg["walkways"].items()})
    return dict(out=out, drafts=drafts, cfg=cfg, spec=spec, land=land, study=study, at=at, move=move, g=g, marks={m["name"]: m for m in land.sheet["landmarks"]})


def run(city):
    s = survey(city)
    out, cfg, spec, land, study, at, move, g, marks = (s[k] for k in ("out", "cfg", "spec", "land", "study", "at", "move", "g", "marks"))
    people = json.loads((out / "data/people.json").read_text(encoding="utf-8"))
    door = lambda n: marks[n].get("door", {}).get("at_m", marks[n]["at_m"])
    levels = [1, 2, 3, 4]
    fill, pour = at(cfg["draw"]["fill"]), move(at(cfg["draw"]["pour"]))  # The bucket spot is on the river. The trough is in the village
    mill = g.cell(marks["Sawmill"]["at_m"])
    west, east, south, north = cfg["window_m"]
    inside = lambda k: [q[:2] for q in study[k] if west < q[0] < east and south < q[1] < north]
    place = {h["name"]: g.cell(door(h["name"])) for h in people["known_homes"]}
    place |= {
        "Sawmill": mill, "Forge hearth": g.cell(marks["Forge hearth"]["at_m"]), "Bucket marker": g.cell(fill), "Horse trough": g.cell(pour),
        "Far side of the bridge": g.cell(inside("bridge_far")[-1]), "South road": g.cell(inside("south")[0]), "East gate": g.cell(marks["East gate"]["at_m"]),
    }
    names = list(place)
    cost, back = g.reach([place[n] for n in names], cfg["foot"])

    def way(a, b, **row):
        i = names.index(a)
        goal = place[b] if isinstance(b, str) else b
        if not np.isfinite(cost[i, goal]):
            return None
        return dict(start=a, end=b if isinstance(b, str) else row.pop("end"), **row, **describe(g, g.path(back[i], goal)))

    water = spec["infrastructure"]["water"]["collection"]
    can, (out_v, back_v), fill_s = water["container_l"], water["speeds"]["clear"], water["river_service_s"]["clear"]
    minutes = lambda m: round((m / out_v + m / back_v + fill_s) / 60, 1)
    shore, clean = banks(g, cfg)
    homes = [h["name"] for h in people["known_homes"]]
    carry = {}
    ask = sum(cost[names.index(h)] * h_["residents"] for h, h_ in zip(homes, people["known_homes"]))
    shared = np.where(clean.ravel(), ask, np.inf)
    source = int(shared.argmin()) if np.isfinite(shared).any() else None
    for h, row in zip(homes, people["known_homes"]):
        i = names.index(h)
        near = int(np.where(shore.ravel(), cost[i], np.inf).argmin())
        opts = {"game_marker": place["Bucket marker"], "nearest_bank": near, "upstream_point": source}
        carry[h] = {}
        for k, goal in opts.items():
            r = way(h, goal, end=k.replace("_", " ")) if goal is not None else None
            if r:
                carry[h][k] = {q: r[q] for q in ("length_m", "climb_m", "steepest_pct", "lowest_m", "floods_at_m", "on_deck_m", "line_m")} | dict(trip_min=minutes(r["length_m"]))
    arm = arms(g, cfg["arms_box_m"], {"marker": fill, "Forge hearth": marks["Forge hearth"]["at_m"], "Waterwheel": marks["Waterwheel"]["at_m"], "nearest bank to the forge": carry["Alvor's house and forge"]["nearest_bank"]["line_m"][-1][:2]})
    n = {stage: people["stages"][stage] for stage in people["stages"]}
    now = n[people["now"]]
    res = {h["name"]: h["residents"] for h in people["known_homes"]}
    saw_days = sum(now["months"]["saw_shifts"])
    own, led = now["horses"]["resident"], now["horses"]["visitor_stalls"]  # A full stable, not the usual night
    trough_l = own * spec["infrastructure"]["water"]["provision"]["normal"]["litres_per_horse"]
    group = 4
    inn = names.index("Sleeping Giant Inn")
    drink = int(np.where(shore.ravel(), cost[inn], np.inf).argmin())
    routes = [
        *(way(h, "Bucket marker", kind="water for homes", load=f"{can} L buckets", passes_a_day=2 * res[h] * water["basic_l_person_day"] / can) for h in homes),
        way("Bucket marker", "Horse trough", kind="water for horses", load=f"{can} L buckets", passes_a_day=round(2 * trough_l / can)),
        way("Far side of the bridge", "Riverwood Trader", kind="pack animals", load=f"groups of {group}", passes_a_day=2 * group),
        way("Far side of the bridge", "Sleeping Giant Inn", kind="guests and horses", load="on foot or mounted", passes_a_day=10),
        way("South road", "Sleeping Giant Inn", kind="guests and horses", load="on foot or mounted", passes_a_day=10),
        way("South road", "Sawmill", kind="logs, if carried", load="one log", passes_a_day=2),
        way("Sawmill", "Riverwood Trader", kind="boards", load="by hand or handcart", passes_a_day=2),
        *(way(h, "Sawmill", kind="mill workers", load="none", passes_a_day=4) for h in ("Gerdur's house", "Sven's house", "Faendal's house")),
        way("South road", "Forge hearth", kind="charcoal and iron", load="handcart or pack", passes_a_day=2),
        way("South road", "Gerdur's house", kind="firewood and hay", load="handcart or pack", passes_a_day=4),
        way("Far side of the bridge", "South road", kind="outside workers", load="own tools", passes_a_day=2),
        way("Sleeping Giant Inn", drink, end="Horse bank", kind="horses led to water", load="led by hand", passes_a_day=round(2 * led * cfg["horses"]["led_times_a_day"])),
    ]
    lost = sum(r is None for r in routes)
    routes = [r for r in routes if r]
    for k, r in enumerate(routes, 1):
        r["id"] = f"R{k}"
    room = widths(g, cfg["clear_pct"])
    spots = tight_spots(g, routes, cfg, named=cfg["named"]["tight"].values())
    edges = [g.xy.reshape(-1, 2)[place[k]] for k in MAP_EDGES]
    meet = pinches(g, routes, cfg, edges=edges, named=list(cfg["named"]["meeting"].values()))
    named = {k: marks[k]["at_m"] for k in (*homes, "Sawmill", "Forge hearth", "Stone bridge", "South gate", "East gate")}
    for letter, rows in (("P", meet), ("T", spots)):
        for k, q in enumerate(rows, 1):
            q |= dict(id=f"{letter}{k}", **nearest_mark(q["at_m"], named))
    into = {}
    for a in MAP_EDGES:
        for b in ("Riverwood Trader", "Sleeping Giant Inn", "Forge hearth"):
            into[f"{a} to {b}"] = widest_way(g, room, place[a], place[b])
    pairs = {}
    ends = ["Far side of the bridge", "South road", "East gate", "Riverwood Trader", "Sleeping Giant Inn", "Forge hearth", "Gerdur's house", "Sawmill"]
    for i, a in enumerate(ends):
        for b in ends[i + 1 :]:
            pairs[f"{a} to {b}"] = gentlest(g, place[a], place[b])
    saw = spec["woodland"]["saw"]
    solid = math.pi * saw["log_diameter_m"] ** 2 / 4 * saw["log_length_m"]
    logs = now["year"]["wood_m3"]["sawlogs"]
    data = dict(
        note="Walking lines on the game's own ground at our size, before any digging. Passes count one person or animal going one way. Loads and trips are trials except where S2 has them. Widths are the least that surely fits, and can be one survey step wider. A tight spot of 0 crosses ground steeper than clear_pct.",
        places={k: dict(at_m=g.xy.reshape(-1, 2)[v].round(1).tolist(), ground_m=round(float(g.z.ravel()[v]), 1)) for k, v in place.items()},
        bucket_marker=dict(at_m=fill.round(1).tolist(), nearest_dry_side="village" if g.bank.ravel()[g.cell(fill, ~g.deck & ~g.wet)] else "island",
            shares_an_arm_with=[k for k, v in arm.items() if k != "marker" and v == arm["marker"]], on_the_other_arm=[k for k, v in arm.items() if v != arm["marker"]]),
        water=dict(
            homes=carry, container_l=can, max_trip_min=water["max_collection_min"],
            trips_a_day={k: dict(residents=round(v["carried_water_l_day"]["residents"] / can), guests=round(v["carried_water_l_day"]["guests_in_season"] / can)) for k, v in n.items()},
            horse_trips_a_day=round(trough_l / can), horses_at_trough=own, horses_led=led, horses_counted=own + led, led_times_a_day=cfg["horses"]["led_times_a_day"],
            upstream_point_m=None if source is None else np.r_[g.xy.reshape(-1, 2)[source], g.z.ravel()[source]].round(1).tolist(),
        ),
        routes=routes, routes_not_found=lost,
        steepest_ground_you_cannot_avoid_pct=pairs, wheels_pct=dict(zip(["loaded cart", "handcart or pack animal", "walker"], cfg["wheels_pct"])),
        pinch_points=meet, tight_spots=spots, widest_way_in=into, clear_pct=cfg["clear_pct"], survey_step_m=round(g.step, 2),
        deck_widths_m=dict(bridge=cfg["bridge_width_m"], walkways=cfg["walkway_width_m"]),
        buildings=at_buildings(g, routes, [marks[k] for k in (*homes, "Sawmill", "Stone bridge")], cfg),
        walkable=save_walkable(g, out / "data/walkable.png"),
        flood={f"+{k} m": sorted({f"{r['kind']}: {r['start']} to {r['end']}" for r in routes if (r["floods_at_m"] or 9) <= k}) for k in levels},
        logs=dict(a_year={k: v["year"]["wood_m3"]["sawlogs"] for k, v in n.items()}, each_kg=[round(solid * k) for k in cfg["log"]["green_kg_m3"]], length_m=saw["log_length_m"], saw_shifts_a_year=round(saw_days), a_shift=round(logs / saw_days, 1)),
        woods=woods(spec, city, cfg),
        year={k: dict(pack_loads=v["months"]["pack_loads"], guests=v["months"]["guests"], saw_shifts=v["months"]["saw_shifts"], days_paid_outside=v["months"]["days_paid_outside"]) for k, v in n.items()},
    )
    (out / "data/movement.json").write_text(json.dumps(data), encoding="utf-8")
    return data


if __name__ == "__main__":
    d = run(sys.argv[1])
    print(d["bucket_marker"], d["water"]["upstream_point_m"], d["water"]["trips_a_day"], d["water"]["horse_trips_a_day"])
    for h, v in d["water"]["homes"].items():
        print(h, {k: (q["length_m"], q["climb_m"], q["steepest_pct"], q["on_deck_m"], q["trip_min"]) for k, q in v.items()})
    for r in d["routes"]:
        print(r["kind"], "|", r["start"], "->", r["end"], {k: r[k] for k in ("passes_a_day", "length_m", "climb_m", "steepest_pct", "steepest_side_pct", "lowest_m", "floods_at_m", "on_deck_m", "narrowest")})
    for k in ("routes_not_found", "steepest_ground_you_cannot_avoid_pct", "pinch_points", "tight_spots", "widest_way_in", "buildings", "flood", "logs", "woods"):
        print(k, json.dumps(d[k], indent=None))
