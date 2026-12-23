"""How people, water, animals and logs move through Riverwood, for sheet S3.

Run: python -m engine.movement riverwood        (about 20 seconds, after engine.atlas, engine.people and engine.woodland)

Finds walking routes on the game's own ground at our size, counts who uses them each day and shows
where they share space. New homes have no place until S4, so only the six known homes are routed.
Writes movement.json beside the atlas data.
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
from engine.schema import load_yaml


def chain(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def even(p, gap=0.5):
    d = chain(p)
    at = np.linspace(0, d[-1], max(2, math.ceil(d[-1] / gap) + 1))
    return np.column_stack([np.interp(at, d, v) for v in np.asarray(p, float).T])


class Ground:
    """The village part of the survey, with the crossings laid over it."""

    def __init__(self, land, cfg, study, points):
        west, east, south, north = cfg["window_m"]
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
        g.data = np.where(pct <= foot["steepest_pct"], run * (1 + (pct / foot["comfortable_pct"]) ** 2), np.inf)
        return g.tocsr()

    def reach(self, starts, foot):
        self._g = getattr(self, "_g", None)
        if self._g is None:
            self._g = self.graph(foot)
        return dijkstra(self._g, directed=False, indices=starts, return_predecessors=True)

    def path(self, back, goal):
        nodes = [goal]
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
    return dict(
        length_m=round(float(d[-1])), climb_m=round(float(np.clip(np.diff(z), 0, None).sum()), 1),
        steepest_pct=round(float(100 * np.abs(rise / run).max())) if len(rise) else 0,
        lowest_m=round(low, 1), floods_at_m=cut_at(g, nodes),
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


def pinches(g, routes, cfg, count=8):
    """Spots where the most kinds of traffic share the ground, and how much room there is."""
    flat = g.xy.reshape(-1, 2)
    kinds, passes = {}, np.zeros(len(flat))
    for r in routes:
        near, _ = cKDTree(even(np.array(r["line_m"])[:, :2])).query(flat, distance_upper_bound=cfg["meet_m"])
        on = np.isfinite(near)
        kinds.setdefault(r["kind"], np.zeros(len(flat), bool))[:] |= on
        passes += on * r["passes_a_day"]
    n = sum(v.astype(int) for v in kinds.values())
    blocked = ~g.free | (np.where(g.deck, 0, g.slope) > cfg["clear_pct"])
    room = 2 * distance_transform_edt(~blocked).ravel() * g.step
    score = np.where(g.free.ravel(), n * 1e6 + passes, -1)
    out = []
    while len(out) < count:
        k = int(score.argmax())
        if n[k] < 3 or score[k] < 0:
            break
        close = np.hypot(*(flat - flat[k]).T) < cfg["meet_m"]
        out.append(dict(
            at_m=flat[k].round(1).tolist(), kinds=sorted(q for q, v in kinds.items() if v[k]), passes_a_day=round(float(passes[k])),
            clear_width_m=round(float(room[close].max()), 1), ground_m=round(float(g.z.ravel()[k]), 1), on_deck=bool(g.deck.ravel()[k]),
        ))
        score[np.hypot(*(flat - flat[k]).T) < cfg["pinch_apart_m"]] = -1
    return out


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


def run(city):
    out, drafts = atlas.paths(city)
    cfg = load_yaml(drafts / "movement.yaml")
    spec = load_yaml(atlas.sk.ROOT / "cities" / city / "city.yaml")
    land = Land(city)
    read = lambda n: json.loads((out / "data" / n).read_text(encoding="utf-8"))
    people, study = read("people.json"), read("rough_study.json")["roads_xyz_m"]
    refs = {r["form_id"]: r for r in json.loads((out.parent / "base/refs.json").read_text(encoding="utf-8"))}
    fac = spec["enlargement"]["linear_scale_multiplier"] / spec["terrain"]["game_units_per_m"]
    at = lambda k: np.array(refs[k]["game_xyz"][:2]) * fac
    marks = {m["name"]: m for m in land.sheet["landmarks"]}
    door = lambda n: marks[n].get("door", {}).get("at_m", marks[n]["at_m"])
    g = Ground(land, cfg, study, {k: np.array([at(m) for m in v]) for k, v in cfg["walkways"].items()})
    levels = [1, 2, 3, 4]
    fill, pour = at(cfg["draw"]["fill"]), at(cfg["draw"]["pour"])
    mill = g.cell(marks["Sawmill"]["at_m"])
    inside = lambda k: [q[:2] for q in study[k] if g.x[0] < q[0] < g.x[-1] and g.y[-1] < q[1] < g.y[0]]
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
    now = n["44"]
    res = {h["name"]: h["residents"] for h in people["known_homes"]}
    saw_days = sum(now["months"]["saw_shifts"])
    horses = now["horses"]["resident"] + now["horses"]["visiting_in_season"]
    trough_l = horses * spec["infrastructure"]["water"]["provision"]["normal"]["litres_per_horse"]
    group = 4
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
    ]
    lost = sum(r is None for r in routes)
    routes = [r for r in routes if r]
    pairs = {}
    ends = ["Far side of the bridge", "South road", "East gate", "Riverwood Trader", "Sleeping Giant Inn", "Forge hearth", "Gerdur's house", "Sawmill"]
    for i, a in enumerate(ends):
        for b in ends[i + 1 :]:
            pairs[f"{a} to {b}"] = gentlest(g, place[a], place[b])
    saw = spec["woodland"]["saw"]
    solid = math.pi * saw["log_diameter_m"] ** 2 / 4 * saw["log_length_m"]
    logs = now["year"]["wood_m3"]["sawlogs"]
    data = dict(
        note="Walking lines on the game's own ground at our size, before any digging. Passes count one person or animal going one way. Loads and trips are trials except where S2 has them.",
        places={k: dict(at_m=g.xy.reshape(-1, 2)[v].round(1).tolist(), ground_m=round(float(g.z.ravel()[v]), 1)) for k, v in place.items()},
        bucket_marker=dict(at_m=fill.round(1).tolist(), nearest_dry_side="village" if g.bank.ravel()[g.cell(fill, ~g.deck & ~g.wet)] else "island",
            shares_an_arm_with=[k for k, v in arm.items() if k != "marker" and v == arm["marker"]], on_the_other_arm=[k for k, v in arm.items() if v != arm["marker"]]),
        water=dict(
            homes=carry, container_l=can, max_trip_min=water["max_collection_min"],
            trips_a_day={k: dict(residents=round(v["carried_water_l_day"]["residents"] / can), guests=round(v["carried_water_l_day"]["guests_in_season"] / can)) for k, v in n.items()},
            horse_trips_a_day=round(trough_l / can), horses_counted=horses,
            upstream_point_m=None if source is None else np.r_[g.xy.reshape(-1, 2)[source], g.z.ravel()[source]].round(1).tolist(),
        ),
        routes=routes, routes_not_found=lost,
        steepest_ground_you_cannot_avoid_pct=pairs, wheels_pct=dict(zip(["loaded cart", "handcart or pack animal", "walker"], cfg["wheels_pct"])),
        pinch_points=pinches(g, routes, cfg),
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
        print(r["kind"], "|", r["start"], "->", r["end"], {k: r[k] for k in ("passes_a_day", "length_m", "climb_m", "steepest_pct", "lowest_m", "floods_at_m", "on_deck_m")})
    for k in ("routes_not_found", "steepest_ground_you_cannot_avoid_pct", "pinch_points", "flood", "logs", "woods"):
        print(k, json.dumps(d[k], indent=None))
