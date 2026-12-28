"""The whole settlement as one plain gray model, straight from the sheets, to walk through before any finished building.

    python -m engine.graybox riverwood

Every wall, roof, step, fence, tree and height comes from the same data as the S15 drawings. Nothing is placed by hand,
so a change on a sheet changes this model. It also looks for faults a flat sheet can hide: floors in the air, doors over
a drop, paths through walls, trees through roofs. The page holds the game's ground, so it stays out of Git.
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.path import Path as Shape
from scipy.spatial import cKDTree

from engine import atlas
from engine.schema import load_yaml
from engine.shots import Scene

ROOT = Path(__file__).resolve().parents[1]
FINE, WIDE = 1.0, 2.5  # Metres between ground points, in the village and round it
ROOFS = ("reed_thatch", "pine_shingle", "turf")
STEP_M = 0.45  # Tallest single step a person takes without thinking
HEAD_M = 1.9


def flat_area(p):
    """Area a face covers when seen from above."""
    x, y = p[:, 0], p[:, 1]
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


def decks(sc):
    """Level faces people walk on: the bridge, its ramps and the two walkways."""
    return [f["p"] for f in sc.faces if f["owner"] in ("Stone bridge", "Bridge ramps", "Walkway") and f["kind"] in ("packed_earth", "cut_lumber") and flat_area(f["p"]) > 0.3]


def stand_on(sc, pts, raised):
    """Height underfoot at each point: ground, or a deck above it."""
    pts = np.asarray(pts, float)
    z = sc.high(pts[:, 0], pts[:, 1]).astype(float)
    for p in raised:
        near = ((pts > p[:, :2].min(0) - 0.05) & (pts < p[:, :2].max(0) + 0.05)).all(1)
        if near.any():
            hit = np.flatnonzero(near)[Shape(p[:, :2]).contains_points(pts[near], radius=1e-6) | Shape(p[::-1, :2]).contains_points(pts[near], radius=1e-6)]
            if len(hit):
                fit = np.linalg.lstsq(np.column_stack([p[:, :2] - p[0, :2], np.ones(len(p))]), p[:, 2], rcond=None)[0]
                z[hit] = np.maximum(z[hit], (pts[hit] - p[0, :2]) @ fit[:2] + fit[2])
    return z


def walls(sc, names):
    """Upright faces of the named owners as plan lines with their lowest and highest point."""
    out = []
    for f in sc.faces:
        p = f["p"]
        if f["owner"] not in names or flat_area(p) > 0.02:
            continue
        d = p[:, None, :2] - p[None, :, :2]
        a, b = np.unravel_index(np.hypot(d[..., 0], d[..., 1]).argmax(), (len(p), len(p)))
        out.append((p[a, :2], p[b, :2], p[:, 2].min(), p[:, 2].max(), f["owner"]))
    return out


def crossed(line, z, upright):
    """Upright faces that a walking line goes through at body height."""
    hits = {}
    a, b = np.array([w[0] for w in upright]), np.array([w[1] for w in upright])
    low, top = np.array([w[2] for w in upright]), np.array([w[3] for w in upright])
    cross = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
    for p, q, h in zip(line[:-1], line[1:], z):
        r, s = q - p, b - a
        den = cross(r[None], s)
        with np.errstate(divide="ignore", invalid="ignore"):
            t, u = cross(a - p, s) / den, cross(a - p, r[None]) / den
        for k in np.flatnonzero((np.abs(den) > 1e-9) & (t >= 0) & (t < 1) & (u >= 0) & (u <= 1) & (low < h + HEAD_M) & (top > h + STEP_M)):
            hits.setdefault(upright[k][4], (p + r * t[k]).round(1).tolist())
    return hits


def faults(sc, plan, road):
    """What a person would notice on a first walk."""
    found, raised = [], decks(sc)
    add = lambda kind, what, at, size, note: found.append(dict(kind=kind, what=what, at_m=[round(float(v), 1) for v in at[:2]], size_m=None if size is None else round(float(size), 2), note=note))
    roofs, rings = {}, {}
    for f in sc.faces:
        if f["owner"] in plan and f["kind"] in ROOFS and flat_area(f["p"]) > 0.05:
            roofs.setdefault(f["owner"], []).append(f["p"])
        base = plan.get(f["owner"], {}).get("floor_m")
        if base is not None and f["kind"] == "fieldstone_plinth" and flat_area(f["p"]) < 0.02 and f["p"][:, 2].min() < base - 1.5:
            rings.setdefault(f["owner"], []).append(f["p"])
    for name, faces in rings.items():  # Stone bases go 2 m below the floor
        p = np.vstack([np.linspace(q[0], q[1], 9) for q in faces])
        gap = p[:, 2] - sc.high(p[:, 0], p[:, 1])
        if gap.max() > 0.02:
            add("floating", name, p[gap.argmax()], gap.max(), "The stone base ends above the ground")
    for name, b in plan.items():
        if b.get("door_m") is None or b["floor_m"] is None:
            continue
        mid, right, out = (np.array(b[k]) for k in ("middle_m", "right", "out"))
        wide, deep = b["size_m"]
        steps = [f["p"] for f in sc.faces if f["owner"] == name and f["kind"] == "cut_lumber" and flat_area(f["p"]) > 0.2 and f["p"][:, 2].max() < b["floor_m"] + 0.05]
        x, y = b["door_m"]
        foot = min(steps, key=lambda q: q[:, 2].mean()) if steps else None
        if foot is not None:
            at, level = foot[:, :2].mean(0) + out * 0.3, foot[:, 2].mean()
        else:
            at, level = mid + right * (x - wide / 2) + out * (deep / 2 - y + 0.4), b["floor_m"]
        drop = level - stand_on(sc, [at], raised)[0]
        if abs(drop) > STEP_M:
            add("door", name, at, drop, "Step down from the door" if drop > 0 else "The ground is higher than the doorstep")
    names = list(roofs)
    for f in range(len(names)):
        for g in range(f + 1, len(names)):
            a, b = np.vstack(roofs[names[f]])[:, :2], np.vstack(roofs[names[g]])[:, :2]
            if (a.max(0) < b.min(0)).any() or (b.max(0) < a.min(0)).any():
                continue
            low, top = np.maximum(a.min(0), b.min(0)), np.minimum(a.max(0), b.max(0))
            pts = np.stack(np.meshgrid(np.arange(low[0], top[0], 0.2) + 0.1, np.arange(low[1], top[1], 0.2) + 0.1), -1).reshape(-1, 2)
            covers = lambda faces: np.any([Shape(q[:, :2]).contains_points(pts) for q in faces], axis=0)
            both = covers(roofs[names[f]]) & covers(roofs[names[g]]) if len(pts) else np.zeros(0, bool)
            if both.any():
                add("overlap", f"{names[f]} and {names[g]}", pts[both].mean(0), both.sum() * 0.04, "The two roofs cover the same ground, in m²")
    stems = np.array([t["at_m"] for t in sc.trees], float).reshape(-1, 2)
    for name, faces in roofs.items():
        for k in sorted({k for q in faces for k in np.flatnonzero(Shape(q[:, :2]).contains_points(stems)) if q[:, 2].min() < sc.trees[k]["z"] + sc.trees[k]["height_m"]}):
            add("tree", name, stems[k], sc.trees[k]["height_m"], f"A {sc.trees[k]['kind']} grows through the roof")
    solid = walls(sc, {f["owner"] for f in sc.faces if f["owner"]} - {"Stone bridge", "Bridge ramps", "Walkway", "Rock ledge", "Waterwheel"})
    lines = [(f"{w['start']} to {w['end']}", w["start"], w["end"], np.array(w["line_m"], float)[:, :2]) for w in sc.walks]
    lines.append(("Helgen cart road", "", "", road[:, :2]))
    seen = {}
    for name, start, end, p in lines:
        n = max(2, int(np.hypot(*np.diff(p, axis=0).T).sum() / 0.7))
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        p = np.column_stack([np.interp(np.linspace(0, t[-1], n), t, p[:, k]) for k in (0, 1)])
        keep = [w for w in solid if w[4] not in (start, end)]
        v = np.gradient(p, axis=0)
        aside = np.column_stack([-v[:, 1], v[:, 0]]) / np.maximum(np.hypot(*v.T), 1e-6)[:, None] * 0.5
        tries = [crossed(q, stand_on(sc, q, raised), keep) for q in (p, p + aside, p - aside)]
        for owner in set.intersection(*(set(t) for t in tries)):  # Half a step to one side doesn't count as blocked
            at = tries[0][owner]
            seen.setdefault((owner, tuple(np.round(np.array(at) / 4))), []).append((name, at))
    for (owner, _), rows in seen.items():
        add("path", owner, rows[0][1], None, "Stands in the way of " + "; ".join(sorted({r[0] for r in rows})[:4]))
    for q in sc.openings:  # Measured on the drawn posts and rails, not on the plan
        c, line = np.array(q["at_m"], float), np.array(q["line_m"], float)
        pairs = list(zip(line[:-1], line[1:]))
        ends = min(pairs, key=lambda s: np.hypot(*(s[0] + (s[1] - s[0]) * np.clip((c - s[0]) @ (s[1] - s[0]) / ((s[1] - s[0]) @ (s[1] - s[0])), 0, 1) - c)))
        run = (ends[1] - ends[0]) / np.hypot(*(ends[1] - ends[0]))
        floor, low, top = float(sc.high(*c)), -np.inf, np.inf
        for f in sc.faces:
            d = f["p"][:, :2] - c
            if f["owner"] != q["id"] or np.abs(d @ [-run[1], run[0]]).min() > 1 or f["p"][:, 2].min() > floor + 2.2:
                continue
            u, v = (d @ run).min(), (d @ run).max()
            low, top = max(low, 0 if u < 0 < v else v if v <= 0 else low), min(top, 0 if u < 0 < v else u if u >= 0 else top)
        if top - low < q["width_m"] - 0.02:
            add("opening", q["id"], c, top - low, f"Drawn narrower than its {q['width_m']} m")
    under = stand_on(sc, road[:, :2], [])
    inside = (road[:, 0] > sc.g.x[0]) & (road[:, 0] < sc.g.x[-1])
    if inside.any():
        gap = np.abs(road[:, 2] - under)[inside]
        if gap.max() > 0.5:
            add("road", "Helgen cart road", road[inside][gap.argmax()], gap.max(), "The road's level and S6's ground differ here")
    return found


def pack(a, kind):
    return base64.b64encode(np.ascontiguousarray(a).astype(kind).tobytes()).decode()


def level_with(sc, road):
    """Where S6's finished ground already carries the road, so it needs no strip of its own."""
    x, y = road[:, 0], road[:, 1]
    here = (x > sc.g.x[0] + 1) & (x < sc.g.x[-1] - 1) & (y > sc.g.y[-1] + 1) & (y < sc.g.y[0] - 1)
    return here & (np.abs(sc.high(x, y) - road[:, 2]) < 0.4)


def ground(sc, road, box, step):
    """Heights and surface codes on an even grid. The ground is trimmed where the Helgen road cuts into it."""
    west, east, south, north = box
    x, y = np.arange(west, east + step / 2, step), np.arange(north, south - step / 2, -step)
    gx, gy = np.meshgrid(x, y)
    z = sc.high(gx, gy)
    code = np.zeros(gx.shape, int)
    g, land, n = sc.g, sc.g.land, sc.names.index
    i, j = np.round((g.north - gy) / g.step).astype(int), np.round((gx - g.west) / g.step).astype(int)
    here = (i >= 0) & (i < g.z.shape[0]) & (j >= 0) & (j < g.z.shape[1])
    code[here] = sc.look[i[here], j[here]]
    wet = np.zeros(gx.shape, bool)
    wet[here] = g.wet[i[here], j[here]]
    code[here & wet] = n("water")
    a, b = (np.clip(np.round(v).astype(int), 0, s - 1) for v, s in zip(land.cell(gx, gy), land.z.shape))
    s = land.slope[a, b]
    far = np.where(land.wet[a, b], n("water"), np.where(land.rock[a, b] | (s > 95), n("rock"), np.where(s > 30, n("forest"), n("meadow"))))
    code[~here] = far[~here]
    road = road[~level_with(sc, road)]
    gap, k = cKDTree(road[:, :2]).query(np.column_stack([gx.ravel(), gy.ravel()]), distance_upper_bound=1.8 + step)
    near = np.isfinite(gap)
    flat = z.ravel()
    flat[near] = np.minimum(flat[near], road[k[near], 2] - 0.12)
    return dict(west=west, north=north, step=step, cols=len(x), rows=len(y), z=flat.reshape(z.shape), code=code)


def ribbon(sc, road, wide):
    """The cart road as a strip with a stone edge that reaches down to the ground."""
    v = np.gradient(road[:, :2], axis=0)
    side = np.column_stack([-v[:, 1], v[:, 0]]) / np.hypot(*v.T)[:, None] * wide / 2
    l, r, out = road[:, :2] + side, road[:, :2] - side, []
    pt = lambda p, k, dz=0.0: [*p[k], road[k, 2] + dz]
    for k in np.flatnonzero(~level_with(sc, road)[:-1]):
        out.append(("packed_earth", [pt(l, k), pt(l, k + 1), pt(r, k + 1), pt(r, k)]))
        for e in (l, r):
            out.append(("fieldstone_plinth", [pt(e, k, -4), pt(e, k + 1, -4), pt(e, k + 1), pt(e, k)]))
    return out


def model(sc, plan, helgen, people, names, street):
    """Everything the page needs, in centimetres from the middle of the village."""
    g = sc.g
    road = np.array(helgen["level_m"][0], float)
    mid = np.array([(g.x[0] + g.x[-1]) / 2, (g.y[0] + g.y[-1]) / 2])
    owners, kinds = [""], sorted({f["kind"] for f in sc.faces} | {"packed_earth", "fieldstone_plinth"})
    pos, idx, who, what = [], [], [], []
    strips = [dict(p=np.array(p), kind=k, owner="Helgen cart road") for k, p in ribbon(sc, road, helgen["wide_m"])]
    for f in sc.faces + strips:
        name = f["owner"] or ""
        if name not in owners:
            owners.append(name)
        base = len(pos)
        pos += [[(p[0] - mid[0]), (p[1] - mid[1]), p[2]] for p in f["p"]]
        idx += [v for k in range(1, len(f["p"]) - 1) for v in (base, base + k, base + k + 1)]
        who += [owners.index(name)] * len(f["p"])
        what += [kinds.index(f["kind"])] * len(f["p"])
    fine = ground(sc, road, (g.x[0], g.x[-1], g.y[-1], g.y[0]), FINE)
    land, reach = g.land, []
    h, w = land.z.shape
    for edge, limit, way in ((g.x[0], land.west, -1), (g.x[-1], land.west + (w - 1) * land.step, 1), (g.y[-1], land.north - (h - 1) * land.step, -1), (g.y[0], land.north, 1)):
        reach.append(edge + way * np.floor(abs(limit - edge) / WIDE) * WIDE)
    wide = ground(sc, road, reach, WIDE)
    raised = decks(sc)
    gx, gy = np.meshgrid(fine["west"] + np.arange(fine["cols"]) * FINE, fine["north"] - np.arange(fine["rows"]) * FINE)
    walk = stand_on(sc, np.column_stack([gx.ravel(), gy.ravel()]), raised)
    block = np.zeros(gx.shape, np.uint8)
    for a, b, low, top, _ in walls(sc, set(plan)):
        t = np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 0.4)))[:, None]
        for p in a + (b - a) * t:
            i, j = int(round((fine["north"] - p[1]) / FINE)), int(round((p[0] - fine["west"]) / FINE))
            if 0 <= i < block.shape[0] and 0 <= j < block.shape[1] and top > walk[i * block.shape[1] + j] + 1.0 and low < walk[i * block.shape[1] + j] + 1.5:
                block[i, j] = 1
    far = np.r_[0, np.cumsum(np.hypot(*np.diff(street, axis=0).T))]
    here, ahead = (np.array([np.interp(d, far, street[:, k]) for k in (0, 1)]) for d in (6, 45))  # Just inside the gate, facing up the street
    tr = np.array([[t["at_m"][0] - mid[0], t["at_m"][1] - mid[1], t["z"], t["height_m"], t["kind"] == "maple"] for t in sc.trees], float)
    views = []
    for s in sc.cfg["shots"]:
        if any(v["at"] == (s["eye_m"], s["look_m"]) for v in views):  # The winter shot of a view looks the same in gray
            continue
        z = float(sc.high(*s["eye_m"]))
        if s.get("on_bridge"):
            z = float(sc.deck[np.argmin(np.hypot(*(sc.deck[:, :2] - np.array(s["eye_m"])).T)), 2])
        views.append(dict(at=(s["eye_m"], s["look_m"]), id=s["id"], name=s["name"], eye=[s["eye_m"][0] - mid[0], s["eye_m"][1] - mid[1], z + s["eye_high_m"]], look=[s["look_m"][0] - mid[0], s["look_m"][1] - mid[1]], deg=s["view_deg"], shift=s.get("shift", 0)))
    up, way = np.radians(48), np.radians(225)  # A high sun, so shape reads better than it would at the shots' own hour
    grid = lambda q: dict(west=round(q["west"] - mid[0], 3), north=round(q["north"] - mid[1], 3), step=q["step"], cols=q["cols"], rows=q["rows"], z=pack(np.round(q["z"] * 50), "<i2"), code=pack(q["code"], "u1"))
    info = {n: dict(name=names.get(n, n), people=int(people.get(n, 0)), size=[round(v, 1) for v in b["size_m"]], ridge=b["ridge_m"], mid=[b["middle_m"][0] - mid[0], b["middle_m"][1] - mid[1], (b["floor_m"] if b["floor_m"] is not None else float(sc.high(*b["middle_m"]))) + b["ridge_m"]]) for n, b in plan.items()}
    return dict(
        fine=grid(fine) | dict(walk=pack(np.round(walk * 50), "<i2"), block=pack(block, "u1")), wide=grid(wide), surfaces=sc.names,
        pos=pack(np.round(np.array(pos) * 100), "<i4"), idx=pack(idx, "<u4"), who=pack(who, "<u2"), what=pack(what, "u1"), owners=owners, kinds=kinds,
        trees=pack(tr, "<f4"), views=views, start=[*(here - mid).round(2).tolist(), round(float(np.arctan2(*(ahead - here))), 3)], sun=[float(np.cos(up) * np.sin(way)), float(np.cos(up) * np.cos(way)), float(np.sin(up))], buildings=info,
    )


def run(city):
    out, _ = atlas.paths(city)
    read = lambda n: json.loads((out / "data" / f"{n}.json").read_text(encoding="utf-8"))
    sc, helgen = Scene(city), read("helgen")
    plan = {b["id"]: b for b in read("rooms")["buildings"]}
    road = np.array(helgen["level_m"][0], float)
    found = faults(sc, plan, road)
    folder = out.parent / "graybox"
    folder.mkdir(exist_ok=True)
    street = next(k["path_m"] for k in load_yaml(ROOT / "cities" / city / "atlas/draft/S3.yaml")["keep_clear"] if k["id"] == "KC-1")
    data = model(sc, plan, helgen, {n: b.get("people", 0) for n, b in plan.items()}, load_yaml(ROOT / "cities" / city / "atlas/graybox.yaml")["plain_names"], np.array(street, float))
    page = (ROOT / "tools/graybox/view.html").read_text(encoding="utf-8")
    name = load_yaml(ROOT / "cities" / city / "city.yaml").get("name") or city.title()
    (folder / "index.html").write_text(page.replace("__NAME__", str(name)).replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8", newline="\n")
    report = dict(note="A plain model made from the sheets. Faults are places to look at. They are not proof that a design is wrong.", buildings=len(plan), objects=len({f["owner"] for f in sc.faces if f["owner"]}), shapes=len(sc.faces), trees=len(sc.trees), faults=found)
    (folder / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    r = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    print({k: v for k, v in r.items() if k not in ("faults", "note")})
    for f in r["faults"]:
        print(f["kind"], "|", f["what"], "|", f["at_m"], "|", f["size_m"], "|", f["note"])
    print(len(r["faults"]), "places to look at")
