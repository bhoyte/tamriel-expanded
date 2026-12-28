"""Would someone glancing at a phone know this place? The game's best-known views in a 9:16 frame, against ours.

python -m engine.recognise riverwood        About ten seconds

A flat test: walls block sight, hills don't. For each known view it stands where a player stands and measures how much of the picture's width
each landmark fills. Then it looks for the best nearby spot in our layout that shows the same landmarks in the same order.
Settings: atlas/recognise.yaml. Writes atlas/data/recognise.json (local only).
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from engine.ground import Grid
from engine.schema import load_yaml


def seen(eye, look, shapes, view_deg, rays=241):
    """Share of the picture's width each building fills, and where in it from left (0) to right (1)."""
    d = np.asarray(look, float) - eye
    turn = np.arctan(np.linspace(-1, 1, rays) * np.tan(np.radians(view_deg) / 2))
    a = np.arctan2(d[1], d[0]) - turn  # Left to right
    ray = np.column_stack([np.cos(a), np.sin(a)])
    near, who = np.full(rays, np.inf), np.full(rays, -1)
    for k, p in enumerate(shapes.values()):
        for s, e in zip(p, np.roll(p, -1, axis=0)):
            w = e - s
            cross = ray[:, 0] * w[1] - ray[:, 1] * w[0]
            q = s - eye
            with np.errstate(divide="ignore", invalid="ignore"):
                t = (q[0] * w[1] - q[1] * w[0]) / cross
                u = (q[0] * ray[:, 1] - q[1] * ray[:, 0]) / cross
            hit = (t > 0) & (u >= 0) & (u <= 1) & (t < near)
            near[hit], who[hit] = t[hit], k
    out = {}
    for k, n in enumerate(shapes):
        at = np.flatnonzero(who == k)
        if len(at):
            out[n] = dict(fills=round(len(at) / rays, 3), at=round(float(at.mean() / (rays - 1)), 2), far_m=round(float(near[at].min()), 1))
    return out


def inside(p, shapes, gap=1.0):
    for q in shapes.values():
        c = q.mean(0)
        e = q - c
        x, y = e[1] - e[0], e[2] - e[1]
        lx, ly = np.hypot(*x), np.hypot(*y)
        r = p - c
        if abs(r @ x) / lx < lx / 2 + gap and abs(r @ y) / ly < ly / 2 + gap:
            return True
    return False


def score(got, want, order):
    """How much of the game's picture is there: each landmark counts up to its size in the game, and only in the right order."""
    if not all(n in got for n in order):
        return 0.0
    if any(got[a]["at"] >= got[b]["at"] for a, b in zip(order, order[1:])):
        return 0.0
    return min(min(got[n]["fills"] / want[n]["fills"], 1) for n in order)


def layouts(city):
    g = Grid(city)
    src, k = g.land.drafts, 1 / g.land.sheet["enlargement"]
    marks = {m["name"]: np.array(m["footprint_m"], float) for m in g.land.sheet["landmarks"] if m.get("footprint_m")}
    a = marks["Alvor's house and forge"].mean(0)
    game = {n: p + (p.mean(0) - a) * (k - 1) for n, p in marks.items()}
    solid = lambda rows: {b["id"]: np.array(b["footprint_m"], float) for b in rows if b["kind"] != "yard"}
    return a, k, game, dict(drawn=solid(load_yaml(src / "draft/S4.yaml")["buildings"]), plan={n: np.array(p) for n, p in json.loads((g.land.data / "core_plan.json").read_text(encoding="utf-8"))["shapes"].items()})


def best_spot(job):
    """The spot in one layout that comes closest to the game's picture."""
    shapes, want, order, dry, view_deg = job
    best = (0.0, None, None, {})
    for p in dry:
        way = [shapes[n].mean(0) - p for n in order]
        at = np.sum([w / np.hypot(*w) for w in way], axis=0)
        for swing in (-10, 0, 10):
            c, s = np.cos(np.radians(swing)), np.sin(np.radians(swing))
            t = p + np.array([c * at[0] - s * at[1], s * at[0] + c * at[1]])
            got = seen(p, t, shapes, view_deg, 61)
            if (f := score(got, want, order)) > best[0]:
                best = (f, p, t, got)
    f, p, t, got = best
    spot = lambda q: None if q is None else q.round(1).tolist()
    return dict(match=round(f, 2), eye_m=spot(p), look_m=spot(t), shows={n: got[n]["fills"] for n in order if n in got})


def run(city):
    a, k, game, ours = layouts(city)
    g = Grid(city)
    cfg = load_yaml(g.land.drafts / "recognise.yaml")
    result, jobs, where = {}, [], []
    for v in cfg["views"]:
        eye, look = (a + (np.array(v[n], float) - a) * k for n in ("eye_m", "look_m"))
        want = seen(eye, look, game, cfg["view_deg"])
        order = sorted((n for n in want if want[n]["fills"] >= cfg["counts_from"]), key=lambda n: want[n]["at"])
        result[v["name"]] = dict(game=want, landmarks=order)
        for name, shapes in ours.items():
            mid, reach = np.mean([shapes[n].mean(0) for n in order], axis=0), cfg["search_m"]
            around = [mid + (x, y) for x in np.arange(-reach, reach + 1, 4.0) for y in np.arange(-reach, reach + 1, 4.0) if np.hypot(x, y) <= reach]
            jobs.append((shapes, want, order, [p for p in around if not g.wet[g.at(p)] and not inside(p, shapes)], cfg["view_deg"]))
            where.append((v["name"], name))
    with ProcessPoolExecutor(4) as pool:
        for (view, name), got in zip(where, pool.map(best_spot, jobs)):
            result[view][name] = got
    (g.land.data / "recognise.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    for name_, r in run(sys.argv[1] if len(sys.argv) > 1 else "riverwood").items():
        print(name_, "|", {n: r["game"][n]["fills"] for n in r["landmarks"]})
        for n in ("drawn", "plan"):
            print("   ", n, r[n])
