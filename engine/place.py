"""Put the homes, stores, yards and racks where there is room, and the kept-clear ways on the routes people walk.

python -m engine.place riverwood           (about 20 seconds, after engine.movement)
python -m engine.place riverwood --write   also writes the spots into the drafts of S3, S4 and S5

Reads atlas/place.yaml. Known buildings stand where engine.atlas puts them. This finds room. It does not judge the design.
"""

import json
import sys

import numpy as np
import yaml
from matplotlib.path import Path as Shape
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree

from engine import movement as mv
from engine.plots import box, filled, ring
from engine.schema import load_yaml


class Flow(yaml.SafeDumper):
    """Keeps short lists of numbers on one line and never uses anchors, so people can read and edit the drafts."""

    def ignore_aliases(self, data):
        return True


def flat(v):
    return isinstance(v, (int, float)) or (isinstance(v, list) and all(map(flat, v)))


Flow.add_representer(list, lambda d, v: d.represent_sequence("tag:yaml.org,2002:seq", v, flow_style=bool(v) and all(map(flat, v))))


def save(path, draft):
    head = [t for t in path.read_text(encoding="utf-8").splitlines()[:12] if t.startswith("#")]
    path.write_text("\n".join(head) + "\n" + yaml.dump(draft, Dumper=Flow, sort_keys=False, allow_unicode=True, width=10**6), encoding="utf-8", newline="\n")


def thin(line, slack=0.4):
    """The same way with fewer points (Douglas-Peucker)."""
    p = np.asarray(line, float)[:, :2]
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    d = b - a
    off = np.abs((p[:, 0] - a[0]) * d[1] - (p[:, 1] - a[1]) * d[0]) / (np.hypot(*d) or 1)
    k = int(off.argmax())
    return p[[0, -1]] if off[k] <= slack else np.vstack([thin(p[: k + 1], slack)[:-1], thin(p[k:], slack)])


def ways(c, routes):
    """The kept-clear ways: whole routes, or the part inside or outside the south gate."""
    out = {}
    for name, (route, part) in c["strips"].items():
        p = np.array(next(r for r in routes if r["id"] == route)["line_m"], float)[:, :2]
        cut = int(np.flatnonzero(p[:, 0] > c["gate_x_m"])[0]) if part != "all" and p[0, 0] < c["gate_x_m"] else None
        if part == "outside":
            p = p[: cut + 1]
        elif part == "village" and cut:
            p = p[cut:]
        p = mv.even(p)
        q = gaussian_filter1d(p, c["smooth_m"] / 0.5, axis=0, mode="nearest")
        out[name] = thin(np.vstack([p[:1], q[4:-4], p[-1:]]), 0.15)
    return out


class Room:
    """Half-metre map of the village, so a whole building can be tried at thousands of spots at once."""

    def __init__(self, g, box_m, step=0.5):
        west, east, south, north = box_m
        self.step, self.west, self.north = step, west, north
        self.xy = np.stack(np.meshgrid(np.arange(west, east, step), np.arange(north, south, -step)), -1)
        i, j = (g.y[0] - self.xy[..., 1]) / g.step, (self.xy[..., 0] - g.x[0]) / g.step
        near = lambda a: a[i.round().astype(int), j.round().astype(int)]
        self.bad, self.flood, self.slope = near(g.wet | g.rock), near(g.flood), near(g.slope)
        self.z = map_coordinates(g.z, [i, j], order=1)
        self.shore = self.away(near(g.wet))

    def away(self, mask):
        return distance_transform_edt(~mask) * self.step if mask.any() else np.full(mask.shape, np.inf)

    def off(self, points):
        return cKDTree(points).query(self.xy)[0]

    def off_shape(self, f):
        return np.where(Shape(f).contains_points(self.xy.reshape(-1, 2)).reshape(self.bad.shape), 0, self.off(ring(f)))

    def cells(self, q):
        i, j = ((self.north - q[..., 1]) / self.step).round().astype(int), ((q[..., 0] - self.west) / self.step).round().astype(int)
        return np.clip(i, 0, self.bad.shape[0] - 1), np.clip(j, 0, self.bad.shape[1] - 1)


def settle(c, g, known, fixed, sizes, strips, half, limits, hearth):
    """The nearest good spot for each thing, in order. Returns footprints, and what found no room."""
    m = Room(g, c["box_m"])
    spine = np.vstack([mv.even(strips[k]) for k in c["homes_face"]])
    way = np.concatenate([np.degrees(np.arctan2(*np.gradient(mv.even(strips[k])[:, ::-1], axis=0).T)) for k in c["homes_face"]])
    clear = np.min([m.off(mv.even(p)) - half[k] - 0.3 for k, p in strips.items()], axis=0) >= 0
    fire, put, gaps, doors, failed = m.off(hearth[None]) >= limits["hearth_m"] + 0.3, {}, {}, np.full(m.bad.shape, np.inf), []

    def add(n, f, kind, door):
        nonlocal doors
        put[n], gaps[n] = dict(f=np.array(f, float), kind=kind, door=door), m.off_shape(np.array(f, float))
        if door is not None:
            doors = np.minimum(doors, m.off(np.array([door], float)))

    def need(t, n):
        """Least gap between a new thing and one already standing."""
        kind, other, pair = t["kind"], put[n]["kind"], {t["kind"], put[n]["kind"]}
        if t.get("smells") and other == "home":
            return c["smell_m"]
        if "rack" in pair:
            return c["gap_m"]["rack"] if t.get("beside") == n else c["gap_m"]["yard"]
        if "yard" in pair:
            return c["gap_m"]["yard"]
        if kind == other == "home":
            return c["to_inn_m"] if "Inn" in n else c["gap_m"]["home"]
        return c["gap_m"]["store"]

    for n, row in (known | fixed).items():
        add(n, *row)
    for t in c["things"]:
        n, kind, size, beside = t["id"], t["kind"], sizes[t["id"]], t.get("beside")
        if beside and beside not in put:
            failed.append(n)
            continue
        want = put[beside]["f"].mean(0) if beside else np.array(t["want"], float)
        ok = ~m.bad & clear & ((m.flood == 0) | (m.flood > c["dry_m"][kind])) & (doors >= c["door_clear_m"])
        ok &= np.all([gaps[o] >= need(t, o) for o in put], axis=0)
        if kind != "yard":
            ok &= fire
        if t.get("smells"):
            ok &= m.shore >= c["clean_m"]
        k = np.arange(-c["search_m"], c["search_m"] + 0.1, 1.0)
        spots = want + np.stack(np.meshgrid(k, k), -1).reshape(-1, 2)
        far = np.hypot(*(spots - want).T)
        keep = far <= c["search_m"]
        near = np.array([np.hypot(*(spine - q).T).argmin() for q in spots]) if t.get("street") else None
        if kind == "home":
            keep &= m.shore[m.cells(spots)] >= limits["from_water_m"]
        if near is not None:
            d = np.hypot(*(spine[near] - spots).T)
            keep &= (d >= limits["from_street_m"][0]) & (d <= limits["from_street_m"][1])
        spots, far, near = spots[keep], far[keep], near[keep] if near is not None else None
        along = way[near] if near is not None else None
        if beside:
            f = put[beside]["f"]
            side = np.degrees(np.arctan2(*(f[1] - f[0])[::-1]))
        best = None
        for turn in (side, side + 90) if beside else range(0, 180, 15):
            shape = filled(box(size, turn))
            i, j = m.cells(spots[:, None] + shape[None])
            good = ok[i, j].all(1)
            if along is not None:
                good &= np.abs((turn - along + 90) % 180 - 90) <= 15
            fall, slope = np.ptp(m.z[i, j], axis=1), m.slope[i, j]
            if kind in ("home", "store"):
                good &= fall <= limits["fall_m"]
            if kind == "yard":
                good &= (slope > limits["yard_steep_pct"]).mean(1) <= limits["yard_steep_share"] * 0.8
            cost = far + 4 * fall + 0.3 * slope.mean(1)
            if beside:
                gap = gaps[beside][i, j].min(1)
                good &= gap <= c["rack_reach_m"]
                cost = 3 * gap + fall
            if good.any():
                q = int(np.where(good, cost, np.inf).argmin())
                if best is None or cost[q] < best[0]:
                    best = (cost[q], box(size, turn, spots[q]))
        if best is None:
            failed.append(n)
            continue
        f = best[1]
        mids = (f + np.roll(f, -1, axis=0)) / 2
        goal = want if beside else spine[np.hypot(*(spine - f.mean(0)).T).argmin()]
        long = [q for q in range(4) if kind != "home" or np.hypot(*(f[(q + 1) % 4] - f[q])) >= max(size) - 0.1]
        door = min((mids[q] for q in long), key=lambda q: np.hypot(*(q - goal)))
        add(n, f, kind, None if kind in ("yard", "rack") else door)
        put[n]["way_in"] = door
    return put, failed


def fences(c, rows, put, strips, rates):
    """S5's gates and fences, redrawn round the things they belong to."""
    grown = lambda f, off: f.mean(0) + (f - f.mean(0)) * (1 + 2 * off / np.array([np.hypot(*(f[1] - f[0])), np.hypot(*(f[2] - f[1]))]).min()) if off else f
    out = []
    for r in rows:
        n, line, gate = r["id"], None, None
        if n in c["gates"]:
            t = c["gates"][n]
            if "strip" in t:
                p = mv.even(strips[t["strip"]])
                k = int(np.hypot(*(p - t["near"]).T).argmin())
                way, at = p[min(k + 5, len(p) - 1)] - p[max(k - 5, 0)], p[k]
                square = np.array([-way[1], way[0]]) / np.hypot(*way)
            else:
                at, square = np.array(t["at_m"], float), np.array([np.cos(np.radians(t["turn_deg"])), np.sin(np.radians(t["turn_deg"]))])
            line, gate = at + np.outer([-0.5, 0.5], square) * c["gate_wide_m"], (at, 6.0)
        elif n in c["fences"]:
            t = c["fences"][n]
            o = put[next(v for k, v in t.items() if k in ("round", "behind", "side"))]
            f = grown(o["f"], t.get("out_m", 0))
            k = int(np.hypot(*((f + np.roll(f, -1, axis=0)) / 2 - o.get("way_in", f[0])).T).argmin())  # The side people come in by
            if "round" in t:
                line, gate = np.vstack([f, f[:1]]), ((f[k] + f[(k + 1) % 4]) / 2, t["gate_m"])
            elif "behind" in t:
                line = f[[(k + 1) % 4, (k + 2) % 4, (k + 3) % 4]]
            else:
                line = o["f"][1:3]
        if line is not None:
            long = float(mv.chain(line)[-1])
            net = long - (gate[1] if gate else 0)
            r |= dict(line_m=line.round(1).tolist(), length_m=round(long, 1), net_built_m=round(net, 1), openings=[dict(at_m=gate[0].round(1).tolist(), width_m=gate[1])] if gate else [])
            if r.get("made_of") in rates:
                r["timber_m3"] = round(net * rates[r["made_of"]], 1)
        out.append(r)
    return out


def run(city, write=False):
    s = mv.survey(city)
    src, data, g, marks = s["drafts"], s["out"] / "data", s["g"], s["marks"]
    c, cfg, core = load_yaml(src / "place.yaml"), load_yaml(src / "plots.yaml"), load_yaml(src / "next.yaml")["core"]
    routes = json.loads((data / "movement.json").read_text(encoding="utf-8"))["routes"]
    s4 = load_yaml(src / "draft/S4.yaml")
    rows = {b["id"]: b for b in s4["buildings"]}
    strips = ways(c, routes)
    kind = lambda n: "store" if n == "Sawmill" else "home"
    known = {n: (m["footprint_m"], kind(n), np.array(m["door"]["at_m"]) if m.get("door") else None) for n, m in marks.items() if m.get("footprint_m")}
    fixed = {n: (rows[n]["footprint_m"], "store", np.array(rows[n]["door_m"])) for n in c["fixed"]}
    bank = np.array(next(r for r in routes if r["id"] == c["horse_bank"]["route"])["line_m"], float)[:, :2]
    away = bank[max(0, len(bank) - 7)] - bank[-1]
    size = rows[c["horse_bank"]["id"]]["size_m"]
    ramp = box(size, np.degrees(np.arctan2(away[1], away[0])), bank[-1] + away / np.hypot(*away) * (size[0] / 2 - 0.5))
    fixed[c["horse_bank"]["id"]] = (ramp, "yard", None)
    limits = dict(from_water_m=core["from_water_m"], from_street_m=core["from_street_m"], fall_m=cfg["fall_m"], yard_steep_pct=cfg["yard_steep_pct"], yard_steep_share=cfg["yard_steep_share"], hearth_m=cfg["hearth"]["clear_m"])
    c["things"] = c["things"] + c["pens"]
    put, failed = settle(c, g, known, fixed, {t["id"]: t.get("size_m") or rows[t["id"]]["size_m"] for t in c["things"]}, strips, cfg["strip_half_m"], limits, np.array(marks[cfg["hearth"]["name"]]["at_m"]))
    if write and not failed:
        keep = []
        for n, r in rows.items():
            if n not in put:
                continue
            f = put[n]["f"]
            r["footprint_m"] = f.round(2).tolist()
            door = marks[n]["door"]["at_m"] if n in marks and marks[n].get("door") else put[n].get("way_in")
            if door is None and (n in c["fixed"] or r.get("known")):  # Only what we placed gets a new door
                door = r["door_m"]
            r["door_m"] = np.round(f[1:3].mean(0) if door is None else door, 2).tolist()
            keep.append(r)
        s4["buildings"] = keep
        s4["items"] = [i | (dict(at_m=np.round(put[i["shows"]]["f"].mean(0), 2).tolist()) if i.get("shows") in put else {}) for i in s4["items"] if not i.get("shows") or i["shows"] in put]
        save(src / "draft/S4.yaml", s4)
        s3 = load_yaml(src / "draft/S3.yaml")
        for k in s3["keep_clear"]:
            k["path_m"] = strips[k["id"]].round(1).tolist()
        save(src / "draft/S3.yaml", s3)
        s5, rates = load_yaml(src / "draft/S5.yaml"), load_yaml(src / "bounds.yaml")
        s5["boundaries"] = fences(c, s5["boundaries"], put, strips, rates["timber_m3_per_m"])
        lines = {b["id"]: np.array(b["line_m"], float) for b in s5["boundaries"]}
        s5["items"] = [i | (dict(at_m=lines[i["shows"]][:4].mean(0).round(1).tolist()) if i.get("shows") in lines else {}) for i in s5["items"]]
        save(src / "draft/S5.yaml", s5)
    return put, strips, failed


if __name__ == "__main__":
    put_, strips_, failed_ = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood", "--write" in sys.argv)
    for n_, o_ in put_.items():
        print(n_, o_["f"].mean(0).round(1).tolist())
    print("no room for:", ", ".join(failed_) or "nothing")
    sys.exit(bool(failed_))
