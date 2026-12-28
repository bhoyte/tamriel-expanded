"""What could be closed round Riverwood, and what it would cost, for sheet S5.

Run: python -m engine.bounds riverwood        (a few seconds, after engine.infill)

Finds the shortest line that would really shut the village off from outside, for carts, walkers and anyone
who will scramble, with the river too high to wade and low enough to wade. Then tests the game's three gate lines on their own.
Writes bounds.json beside the atlas data. It does not say that anything should be closed.
"""

import json
import math
import sys

import numpy as np
from matplotlib.path import Path as Shape
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components, dijkstra, maximum_flow
from scipy.spatial import cKDTree

from engine import movement as mv
from engine.landfacts import Land, seen
from engine.plots import ring
from engine.schema import load_yaml

SIDES = ((0, 1), (1, 0), (1, 1), (1, -1))


def links(ok, step):
    """Pairs of open neighbouring cells, and the length of wall each pair stands for (Cauchy-Crofton weights)."""
    n, m = ok.shape
    ids = np.arange(n * m).reshape(n, m)
    for di, dj in SIDES:
        a = np.s_[: n - di, max(0, -dj) : m - max(0, dj)]
        b = np.s_[di:, max(0, dj) : m + min(0, dj)]
        both = ok[a] & ok[b]
        yield ids[a][both], ids[b][both], step * math.pi / 8 / math.hypot(di, dj)


def shortest_wall(ok, inside, outside, step):
    """Least length of wall that parts inside from outside. Returns the length and the cut pairs of cells."""
    size = ok.size
    a, b, w = (np.concatenate(v) for v in zip(*((i, j, np.full(len(i), round(1000 * k))) for i, j, k in links(ok, step))))
    whole = coo_matrix((np.ones(len(a)), (a, b)), (size, size)).tocsr()
    part = connected_components(whole, directed=False)[1]
    inside, outside = inside.ravel() & ok.ravel(), outside.ravel() & ok.ravel()
    live = np.isin(part, np.intersect1d(part[inside], part[outside]))
    if not live[inside].any():
        return 0.0, np.zeros((0, 2), int)
    keep = live[a]
    a, b, w = a[keep], b[keep], w[keep]
    # Everything inside becomes one point, and so does everything outside.
    name = np.full(size, -1)
    name[inside], name[outside] = 0, 1
    rest = np.flatnonzero(live & (name < 0))
    name[rest] = np.arange(len(rest)) + 2
    i, j = name[a], name[b]
    far = i != j
    a, b, i, j, w = a[far], b[far], i[far], j[far], w[far]
    n = len(rest) + 2
    cap = coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr().astype(np.int32)
    got = maximum_flow(cap, 0, 1)
    left = cap - got.flow
    left.data[left.data < 0] = 0
    left.eliminate_zeros()
    near = np.zeros(n, bool)
    near[breadth_first_order(csr_matrix(left), 0, return_predecessors=False)] = True
    cut = near[i] != near[j]
    return got.flow_value / 1000, np.c_[a[cut], b[cut], w[cut]]


def gaps(cut, xy, centre, join):
    """Group the cut into separate gaps."""
    if not len(cut):
        return []
    mid = (xy[cut[:, 0]] + xy[cut[:, 1]]) / 2
    near = cKDTree(mid).query_pairs(join, output_type="ndarray")
    group = connected_components(coo_matrix((np.ones(len(near)), near.T), (len(mid),) * 2), directed=False)[1]
    out = []
    for k in range(group.max() + 1):
        p, metres = mid[group == k], cut[group == k, 2].sum() / 1000
        c = p.mean(0)
        axis = np.linalg.svd(p - c, full_matrices=False)[2][0] if len(p) > 1 else np.array([1.0, 0])
        u = (p - c) @ axis
        away = c - centre
        out.append(dict(length_m=round(float(metres), 1), at_m=c.round(1).tolist(), ends_m=[p[u.argmin()].round(1).tolist(), p[u.argmax()].round(1).tolist()],
                        bearing_deg=round(math.degrees(math.atan2(*away)) % 360), from_centre_m=round(float(np.hypot(*away)))))
    return sorted(out, key=lambda r: -r["length_m"])


def on_line(xy, ends, half):
    a, b = np.array(ends, float)
    d = cKDTree(mv.even(np.array([a, b]))).query(xy, distance_upper_bound=half)[0]
    return np.isfinite(d)


def watch(city, posts):
    """How much of the south road each lookout sees, over bare ground, and the farthest point."""
    land = Land(city)
    road = np.array(json.loads((land.data / "rough_study.json").read_text(encoding="utf-8"))["roads_xyz_m"]["south"], float)[:, :2]
    road = mv.even(road, 5)
    at = lambda x, y, up: np.array([x, y, float(land.height(x, y)) + up])
    out = []
    for name, (x, y, up) in posts.items():
        far = [float(np.hypot(*(p - (x, y)))) for p in road if seen(land.height, at(x, y, up), at(*p, 1.6))]
        out.append(dict(name=name, eye_m=up, sees_pct=round(100 * len(far) / len(road)), farthest_m=round(max(far, default=0))))
    return out


def run(city):
    s = mv.survey(city)
    out, drafts, g = s["out"], s["drafts"], s["g"]
    cfg = load_yaml(drafts / "bounds.yaml")
    rows = load_yaml(drafts / "draft/S4.yaml")["buildings"]
    report = json.loads((out.parent / "palisade/report.json").read_text(encoding="utf-8"))
    centre = np.array(cfg["centre_m"], float)
    xy = g.xy.reshape(-1, 2)
    shape = g.z.shape
    outside = (np.hypot(*(xy - centre).T) >= cfg["ring_m"]).reshape(shape)
    village = [r for r in rows if r["kind"] != "yard" and r["id"] not in cfg["leave_out"]]
    walls = np.vstack([ring(np.array(r["footprint_m"], float)) for r in village])
    inside = np.isfinite(cKDTree(walls).query(xy, distance_upper_bound=2 * g.step)[0]).reshape(shape) & ~g.wet
    slope = np.where(g.deck, 0, g.slope)

    shut = []
    for river in ("open", "waded"):
        for who, steep in cfg["steepest_pct"].items():
            stopped = g.rock if who in cfg["rocks_stop"] else np.zeros(shape, bool)
            ok = ~stopped & (slope <= steep) & (g.deck | ~g.wet if river == "open" else True)
            ok = ok | (inside & ~g.wet)  # Doors and yards count as inside even on a steep patch
            metres, cut = shortest_wall(ok, inside, outside, g.step)
            found = gaps(cut, xy, centre, cfg["join_m"])
            shut.append(dict(who=who, steepest_pct=steep, rocks_stop=who in cfg["rocks_stop"], river=river, wall_m=round(metres), gaps=found,
                             timber_m3={k: round(metres * v) for k, v in cfg["timber_m3_per_m"].items()}))

    # The game's lines, shut tight from end to end. Can people still walk round?
    foot = s["cfg"]["foot"]
    routes = json.loads((out / "data/movement.json").read_text(encoding="utf-8"))["routes"]
    ends = {r[k]: r["line_m"][0 if k == "start" else -1][:2] for r in routes for k in ("start", "end") if r[k] in cfg["walks"].values()}
    trader = s["marks"]["Riverwood Trader"]["door"]["at_m"]
    full = g.graph(foot).tocoo()
    open_ = np.isfinite(full.data)
    way = full.row[open_], full.col[open_], full.data[open_]
    lines = []
    blocked = {k: on_line(xy, report[k]["ends_m"], g.step * 1.1) for k in cfg["old_lines"]}

    def walk(stop):
        keep = ~stop[way[0]] & ~stop[way[1]]
        graph = csr_matrix((way[2][keep], (way[0][keep], way[1][keep])), full.shape)
        free = g.free.ravel() & ~stop
        ok = free.reshape(shape)
        start = g.cell(trader, ok)
        far, back = dijkstra(graph, directed=False, indices=start, return_predecessors=True)
        got = {}
        for name, goal in cfg["walks"].items():
            k = g.cell(ends[goal], ok)
            got[name] = round(float(mv.chain(xy[g.path(back, k)])[-1])) if np.isfinite(far[k]) else None
        return got

    none = walk(np.zeros(len(xy), bool))
    for name, gate in cfg["old_lines"].items():
        e = np.array(report[name]["ends_m"], float)
        wall = mv.even(e)
        near = sorted((round(float(cKDTree(wall).query(ring(np.array(r["footprint_m"], float)))[0].min()), 1), r["id"]) for r in rows)
        lines.append(dict(name=name, gate=gate, ends_m=e.round(1).tolist(), length_m=report[name]["length_m"], timber_m3=round(report[name]["timber_m3"]),
                          nearest=[dict(id=i, m=m) for m, i in near[:4]], walk_if_shut_m=walk(blocked[name])))
    every = walk(np.any(list(blocked.values()), axis=0))

    fences = []
    for r in rows:
        if r["id"].startswith("YD-gardens"):
            f = np.array(r["footprint_m"], float)
            metres = float(np.hypot(*(np.roll(f, -1, 0) - f).T).sum())
            fences.append(dict(id=r["id"], fence_m=round(metres), wattle_m3=round(metres * cfg["timber_m3_per_m"]["wattle_fence"], 1)))
    got = dict(
        note="Shortest walls and walks on the game's ground at our size. Heights are 1.33 m apart. Wall lengths read about 5% short, and more in gaps under 6 m: the 4.5 m bridge deck reads 3.1. Trees, snow, fences and people climbing or cutting through are not counted. Nothing here says a wall is needed.",
        ring_m=cfg["ring_m"], spare_wood_m3_year=cfg["spare_wood_m3_year"], timber_m3_per_m=cfg["timber_m3_per_m"], shut=shut,
        walk_today_m=none, old_lines=lines, walk_if_all_shut_m=every, garden_fences=fences,
        gate_frame_m3=cfg["gate_frame_m3"], south_road_seen_from=watch(city, cfg["lookouts"]),
    )
    (out / "data/bounds.json").write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
    return got


def hits(line, other):
    """Where two lines cross."""
    out = []
    a, b = np.array(line, float)[:, :2], np.array(other, float)[:, :2]
    for p, q in zip(a[:-1], a[1:]):
        d = q - p
        e = b[1:] - b[:-1]
        cross = d[0] * e[:, 1] - d[1] * e[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            w = b[:-1] - p
            s = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / cross
            u = (w[:, 0] * d[1] - w[:, 1] * d[0]) / cross
        ok = (cross != 0) & (s >= 0) & (s <= 1) & (u >= 0) & (u <= 1)
        out += [p + d * k for k in s[ok]]
    return out


def drawn_wrong(rows, items, cfg, strips, half, ways, buildings, gates):
    """What is wrong with the boundaries drawn on S5, as text."""
    bad = []
    shown = [str(i["shows"]) for i in items if i.get("shows")]
    refs = {i.get("game_ref") for i in items}
    bad += [f"{name} gate ({ref}): needs a card that says what happens to it" for name, ref in gates.items() if ref not in refs]
    for r in rows:
        n = r["id"]
        if shown.count(n) != 1:
            bad.append(f"{n}: needs one card of its own (shows: {n}), has {shown.count(n)}")
        if not r.get("stops") or not r.get("does_not_stop"):
            bad.append(f"{n}: say what it stops and what it does not stop")
        line = np.array(r["line_m"], float)
        doors = [(np.array(o["at_m"], float), float(o["width_m"])) for o in r.get("openings") or []]
        for what, path, need in [(s["id"], s["path_m"], min(2 * half[s["id"]], cfg["gate_opening_m"])) for s in strips] + [(w["id"], w["line_m"], 1.0) for w in ways]:
            for x in hits(line, path):
                if not any(np.hypot(*(x - at)) <= wide / 2 + 0.7 and wide >= need - 0.25 for at, wide in doors):
                    bad.append(f"{n}: crosses {what} at {x.round(1).tolist()} without an opening {need:g} m wide")
        p = mv.even(line)
        for b in buildings:
            if b["kind"] != "yard" and (Shape(b["footprint_m"]).contains_points(p, radius=-0.3) | Shape(b["footprint_m"]).contains_points(p, radius=0.3)).mean() > 0.02:
                bad.append(f"{n}: runs through {b['id']}")
        rates = cfg["timber_m3_per_m"] | {"gate_frame": cfg["gate_frame_m3"]}
        rate = rates.get(r.get("made_of"))
        if rate is None:
            if r.get("timber_m3") is None:
                bad.append(f"{n}: give timber_m3, or made_of as one of {', '.join(rates)}")
            continue
        if r["made_of"] == "gate_frame":  # Counted by the piece
            if abs(float(r.get("timber_m3", -1)) - rate) > 0.25 * rate:
                bad.append(f"{n}: one gate_frame takes about {rate:g} m3, the sheet says {r.get('timber_m3')}")
            continue
        metres = float(mv.chain(line)[-1])
        if r["made_of"] != "roofed_walkway":  # A walkway carries on over its gate, so the opening saves no timber
            metres -= sum(w for _, w in doors)
        if abs(float(r.get("timber_m3", -1)) - metres * rate) > 0.25 * metres * rate + 0.5:
            bad.append(f"{n}: {metres:.0f} m of {r['made_of']} takes about {metres * rate:.1f} m3, the sheet says {r.get('timber_m3')}")
    return bad


def problems(draft, city):
    """The sheet checker calls this for S5."""
    out, drafts = mv.atlas.paths(city)
    cfg = load_yaml(drafts / "bounds.yaml")
    rows = draft.get("boundaries") or []
    if not rows:
        return ["no boundaries drawn"]
    ways = json.loads((out / "data/infill.json").read_text(encoding="utf-8"))["ways"]
    return drawn_wrong(rows, draft.get("items") or [], cfg, load_yaml(drafts / "draft/S3.yaml")["keep_clear"], load_yaml(drafts / "plots.yaml")["strip_half_m"],
                       ways, load_yaml(drafts / "draft/S4.yaml")["buildings"], cfg["old_lines"])


if __name__ == "__main__":
    d = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    for r in d["shut"]:
        print(r["who"], r["river"], r["wall_m"], "m", r["timber_m3"])
        for q in r["gaps"][:7]:
            print("   ", q)
    print("today", d["walk_today_m"], "all three shut", d["walk_if_all_shut_m"])
    print(*d["old_lines"], sep="\n")
    print(d["garden_fences"])
