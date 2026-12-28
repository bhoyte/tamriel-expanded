"""How the ground is shaped before anything stands on it, for sheet S6.

Run: python -m engine.grading riverwood        (about 20 seconds, after engine.infill)

Sets a floor for every shape on S4, works out its stone base, steps and the cut behind it, shapes the pads, the narrow
water path and the horse ramp, measures what undoing the rough study's roads means, and follows rain over the result.
Writes grading.json, finished_16bit.png and grade_change.png beside the atlas data.

Ground is the game's survey at our size, one height every 1.33 m. It has no soil, bedrock or loose stones in it.
"""

import heapq
import json
import math
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_closing, label, map_coordinates
from scipy.spatial import cKDTree

from engine import movement as mv
from engine import cliffs, plots, roads
from engine.schema import load_yaml


class Patch:
    """A fine grid over part of the survey. Row 0 is the north edge."""

    def __init__(self, land, box, step):
        west, east, south, north = box
        self.land, self.step, self.west, self.north = land, step, west, north
        self.x = np.arange(west, east + step / 2, step)
        self.y = np.arange(north, south - step / 2, -step)
        self.xy = np.stack(np.meshgrid(self.x, self.y), -1)
        self.old = self.sample(land.z, land, self.xy)
        self.wet = plots.read((land.wet, land.west, land.north, land.step), self.xy.reshape(-1, 2)).reshape(self.old.shape)
        self.rock = plots.read((land.rock, land.west, land.north, land.step), self.xy.reshape(-1, 2)).reshape(self.old.shape)
        self.z = self.old.copy()

    @staticmethod
    def sample(a, grid, p):
        p = np.asarray(p, float)
        at = [((grid.north - p[..., 1]) / grid.step).ravel(), ((p[..., 0] - grid.west) / grid.step).ravel()]
        return map_coordinates(a, at, order=1, mode="nearest").reshape(p.shape[:-1])

    def at(self, p, old=False):
        return self.sample(self.old if old else self.z, self, p)

    def off(self, corners):
        """Metres from every cell to a rectangle, zero inside it."""
        c = np.array(corners, float)
        mid, u, v = c.mean(0), c[1] - c[0], c[3] - c[0]
        a, b = np.linalg.norm(u) / 2, np.linalg.norm(v) / 2
        p = self.xy - mid
        return np.hypot(np.maximum(abs(p @ u) / (2 * a) - a, 0), np.maximum(abs(p @ v) / (2 * b) - b, 0))

    def moved(self, before):
        """Cubic metres dug and filled since `before`."""
        d = (self.z - before) * self.step**2
        return dict(cut_m3=round(float(-d[d < 0].sum()), 1), fill_m3=round(float(d[d > 0].sum()), 1), deepest_cut_m=round(float(-min(d.min(), 0)) / self.step**2, 2), highest_fill_m=round(float(max(d.max(), 0)) / self.step**2, 2))


def street_top(p, s, names, deep_m):
    """Raise the ground to the top of the game's own street pieces, which hide dips in the bare ground below them."""
    refs = [r for r in json.loads((s["out"].parent / "base/refs.json").read_text(encoding="utf-8")) if not r["disabled"] and not r["enable_parent"]]
    fac = s["spec"]["enlargement"]["linear_scale_multiplier"] / s["spec"]["terrain"]["game_units_per_m"]
    by, mark = {r["form_id"]: r for r in refs}, s["land"].sheet["landmarks"][0]
    datum = by[mark["id"]]["game_xyz"][2] - mark["level_m"] / fac
    street = [r for r in refs if r["name"].startswith(tuple(names))]
    gap = 0.75
    low, high = [p.x[0], p.y[-1]], [p.x[-1], p.y[0]]
    top, *_ = cliffs.rock_top(street, cliffs.library(), fac, datum, low, high, gap, ("landscape/roads/",))
    if not np.isfinite(top).any():
        raise ValueError("No street pieces were read")
    top = np.where(np.isfinite(top), top, -99.0)
    top = np.minimum(grey_closing(top, 3), np.where(top > -99, top, grey_closing(top, 3)))  # Close pinholes, never raise a sampled cell.
    i, j = ((p.xy[..., 1] - low[1]) / gap).astype(int), ((p.xy[..., 0] - low[0]) / gap).astype(int)
    lifted = np.maximum(p.old, top[np.clip(i, 0, top.shape[0] - 1), np.clip(j, 0, top.shape[1] - 1)])
    lifted = np.where(p.wet, p.old, lifted)
    lifted = np.where(lifted > p.old, np.maximum(gaussian_filter(lifted, 1.0), p.old), p.old)
    d = lifted - p.old
    p.old, p.z = lifted, lifted.copy()
    return dict(raised_m2=round(float((d > 0.1).sum() * p.step**2)), fill_m3=round(float(d.sum() * p.step**2)), most_m=round(float(d.max()), 2), most_at_m=p.xy[np.unravel_index(d.argmax(), d.shape)].round(1).tolist(), over_half_m_m2=round(float((d > deep_m).sum() * p.step**2)))


def plane(xy, z, most_pct):
    """The even slope that moves least earth, laid back if it is steeper than allowed. Returns a height function."""
    mid = xy.mean(0)
    (a, b, c), *_ = np.linalg.lstsq(np.column_stack([xy - mid, np.ones(len(xy))]), z, rcond=None)
    pct = 100 * math.hypot(a, b)
    k = min(1, most_pct / pct) if pct else 1
    return (lambda p: c + k * ((np.asarray(p, float) - mid) @ np.array([a, b]))), pct * k


def floor_level(high, at_door, step_up, cfg):
    """Keep the game's step at the door, unless the hill behind would then need too deep a cut."""
    return max(at_door + step_up, high + cfg["dry_sill_m"] - cfg["cut_most_m"])


def set_floor(p, row, step_up, cfg, raised, sunk, earth):
    """Choose a floor for one building and cut the hill back from its walls."""
    f, name = np.array(row["footprint_m"], float), row["id"]
    inside, wall, door = plots.filled(f), plots.ring(f), np.array(row["door_m"], float)
    high, low, before = float(p.at(inside).max()), float(p.at(inside).min()), p.z.copy()
    if name in raised:
        kind, floor = "raised", high + raised[name]
    elif name in sunk:
        kind, floor = "sunk", float(p.at(door)) - sunk[name]
    else:
        kind, floor = "stone base", floor_level(high, float(p.at(door)), step_up, cfg)
        off = p.off(f)
        near = off < 12
        roof = floor - cfg["dry_sill_m"] + np.maximum(off - cfg["shelf_m"], 0) / earth["cut_run"]
        p.z[near] = np.minimum(p.z, roof)[near]
    tall = floor - p.at(wall)
    rise = floor - float(p.at(door))
    out = dict(
        id=name, kind=kind, floor_m=round(floor, 2), ground_low_m=round(low, 2), ground_high_m=round(high, 2), fall_m=round(high - low, 2),
        base_least_m=round(float(tall.min()), 2), base_most_m=round(float(tall.max()), 2), door_rise_m=round(rise, 2), steps=max(0, math.ceil(round(abs(rise) / cfg["step_m"], 2))),
        corners_m=[round(floor - float(p.at(c)), 2) for c in f],
    )
    if kind == "stone base":
        out |= dict(stone_m3=round(float((tall + cfg["footing_m"]).mean()) * float(mv.chain(np.vstack([f, f[:1]]))[-1]) * cfg["wall_thick_m"], 1), game_step_m=round(step_up, 2), hill_above_game_floor_m=round(max(0.0, high - float(p.at(door, old=True)) - step_up), 2))
        out |= {k: v for k, v in p.moved(before).items() if "cut" in k}
        out |= dict(rock_in_cut_m2=round(float((p.rock & (before - p.z > 0.05)).sum() * p.step**2)))
    if kind == "sunk":
        dig = np.maximum(p.at(inside) - floor, 0).mean() * abs(np.cross(f[1] - f[0], f[3] - f[0]))
        out |= dict(cut_m3=round(float(dig), 1), back_wall_buried_m=round(high - floor, 2))
        d = np.linalg.norm(p.xy - door, axis=-1)
        lower = np.where((p.z < floor - 0.1) & (p.off(f) > 0), d, np.inf)
        k = np.unravel_index(lower.argmin(), lower.shape)
        out |= dict(drain_to_m=p.xy[k].round(1).tolist(), drain_length_m=round(float(lower[k]), 1))
    return out


def make_pad(p, corners, most_pct, earth):
    """One even slope over a yard, with banks back to the ground around it."""
    before, off = p.z.copy(), p.off(corners)
    on = off == 0
    level, pct = plane(p.xy[on], p.z[on], most_pct)
    near = off < 8
    want = level(p.xy)
    p.z[near] = np.clip(p.z, want - off / earth["fill_run"], want + off / earth["cut_run"])[near]
    return dict(p.moved(before), slope_pct=round(pct, 1), level_m=[round(float(level(c)), 2) for c in np.array(corners, float)])


def ease_road(p, line, cfg, half, roads_spec):
    """Shave the bumps and fill the dips on one stretch of road, so a loaded cart never meets anything steeper."""
    before, pts = p.z.copy(), mv.even(np.array(line, float))
    pts = pts[np.linalg.norm(pts - cfg["at_m"], axis=1) <= cfg["reach_m"]]
    z, run = p.at(pts), mv.chain(pts)
    slack = cfg["steepest_pct"] / 100 * abs(run[:, None] - run)
    level = ((z + slack).min(1) + (z - slack).max(1)) / 2  # Halfway between cutting everything and filling everything
    p.z = np.where(p.wet, p.z, roads.carve(p.z, p.xy[..., 0], p.xy[..., 1], [dict(xy=pts, z=level)], half, roads_spec))
    return dict(p.moved(before), strip=cfg["strip"], at_m=cfg["at_m"], length_m=round(float(run[-1])))


def line_frame(p, line):
    """Distance along a line and to its left, for every cell. Far cells get infinity."""
    pts = mv.even(np.array(line, float), 0.25)
    ahead = np.gradient(pts, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1)[:, None]
    gap, k = cKDTree(pts).query(p.xy.reshape(-1, 2))
    d = p.xy.reshape(-1, 2) - pts[k]
    side = ahead[k, 0] * d[:, 1] - ahead[k, 1] * d[:, 0]
    end = (k == 0) | (k == len(pts) - 1)
    return k.reshape(p.z.shape), np.where(end & (gap > p.step), np.inf, side).reshape(p.z.shape), pts, ahead


def clear_width(p, mid, across, steep_pct=30, reach=8):
    """How far a walker can go each way across a path before the ground is too steep."""
    t = np.arange(-reach, reach + 0.01, 0.25)
    q = np.asarray(mid) + t[:, None] * across
    gy, gx = np.gradient(p.z, p.step)
    ok = 100 * p.sample(np.hypot(gx, gy), p, q) <= steep_pct
    c = len(t) // 2
    a = b = c
    while a > 0 and ok[a - 1]:
        a -= 1
    while b < len(t) - 1 and ok[b + 1]:
        b += 1
    return round(float(t[b] - t[a]), 1) if ok[c] else 0.0


def cross_section(p, mid, across, reach=8):
    t = np.arange(-reach, reach + 0.01, 0.5)
    q = np.asarray(mid, float) + t[:, None] * across
    return dict(across_m=t.round(1).tolist(), line_m=q[[0, -1]].round(1).tolist(), before_m=p.at(q, old=True).round(2).tolist(), after_m=p.at(q).round(2).tolist())


def widen_path(p, strips, cfg, earth):
    """Grade the narrow water path to one even, wider tread where it climbs over the river ridge."""
    at, before = np.array(cfg["at_m"], float), p.z.copy()
    line = mv.even(np.array(next(s for s in strips if s["id"] == cfg["strip"])["path_m"], float), 0.25)
    line = line[np.linalg.norm(line - at, axis=1) < cfg["reach_m"]]
    k, side, pts, ahead = line_frame(p, line)
    edge, ends = (cfg["now_m"] + cfg["wider_m"]) / 2, p.at(pts[[0, -1]])
    tread = np.interp(np.arange(len(pts)), [0, len(pts) - 1], ends)
    off = np.maximum(abs(side) - edge, 0)
    on = np.isfinite(side) & (abs(side) < edge + 6)
    across = lambda q: np.array([-ahead[q][1], ahead[q][0]])
    spots = range(8, len(pts) - 8, 4)
    narrow = lambda: min(clear_width(p, pts[q], across(q)) for q in spots)
    climb = grades(p, pts, 3)["steepest_pct"]
    want = tread[k]
    p.z[on] = np.clip(p.z, want - off / earth["fill_run"], want + off / earth["cut_run"])[on]
    here = int((p.at(pts, old=True) - p.at(pts)).argmax())  # Where the cut is deepest, not at the marker
    return dict(p.moved(before), tread_m=2 * edge, length_m=round(float(mv.chain(pts)[-1]), 1), clear_after_m=narrow(), note="Clear width here means ground under 30 percent. S3 measured 3.3 m between obstacles, a different thing", climb_before_pct=climb, climb_after_pct=grades(p, pts, 3)["steepest_pct"], line_m=pts[::8].round(1).tolist(), section=cross_section(p, pts[here], across(here)), section_at_m=pts[here].round(1).tolist(),
                along=dict(along_m=mv.chain(pts)[::4].round(1).tolist(), before_m=p.at(pts, old=True)[::4].round(2).tolist(), after_m=p.at(pts)[::4].round(2).tolist()))


def ramp_shape(p, foot, up, cfg, pct, earth):
    """Levels a straight ramp asks for, climbing from its foot in the direction `up`. Infinite where it asks nothing."""
    d = p.xy - foot
    along, side = d @ up, abs(d @ np.array([-up[1], up[0]]))
    want = cfg["water_m"] + along * pct / 100 + np.maximum(side - cfg["wide_m"] / 2, 0) / earth["cut_run"]
    return np.where((along > -1) & (along < 30) & (side < cfg["wide_m"] / 2 + 6), want, np.inf)


def find_ramp(p, corners, keep_off, cfg, earth, pct):
    """The straight ramp from the horse yard into the water that moves least earth and stays off the footpath."""
    c, yard = np.array(corners, float), plots.filled(corners)
    near = p.wet & (p.off(c) < cfg["reach_m"]) & (p.old <= cfg["water_m"]) & (p.old > cfg["water_m"] - 0.6)
    feet, tree = p.xy[near][::3], cKDTree(mv.even(np.array(keep_off, float)))
    rock = cKDTree(p.xy[p.rock] if p.rock.any() else [[np.inf, np.inf]])
    best = None
    for foot in feet:
        for turn in np.arange(0, 360, 10):
            up = np.array([math.cos(math.radians(turn)), math.sin(math.radians(turn))])
            t = np.arange(0, 30, 0.5)
            q = foot + t[:, None] * up
            ground, grade = p.at(q), cfg["water_m"] + t * pct / 100
            ahead = np.r_[ground[6:], np.full(6, np.inf)] - ground  # Three metres on, the ground must be no steeper than the ramp.
            out = np.flatnonzero((grade >= ground - 0.05) & (t > 4) & (ground > 1.5) & (ahead <= 3 * pct / 100 + 0.05))
            if not len(out):
                continue
            n = out[0] + 1
            edge = np.array([-up[1], up[0]]) * cfg["wide_m"] / 2
            sides = np.maximum(grade[:n] - p.at(q[:n] + edge), grade[:n] - p.at(q[:n] - edge))
            gap = np.minimum(grade[:n] - ground[:n], 0)
            if rock.query(np.vstack([q[:n], q[:n] + edge, q[:n] - edge]))[0].min() < p.step:
                continue
            # Every part stays off the path, never needs more than a low bank of fill, and passes through the yard.
            if tree.query(q[:n])[0].min() < cfg["path_gap_m"] or sides[2:].max() > cfg["fill_most_m"] or cKDTree(yard).query(q[:n])[0].min() > 0.5:
                continue
            cost = float((-gap * (cfg["wide_m"] - gap)).sum() * 0.5)
            if best is None or cost < best[0]:
                best = cost, foot, up, float(t[n - 1])
    return best


def cut_ramp(p, corners, keep_off, cfg, earth):
    """Try each slope, keep the gentlest that needs little digging, and shape it."""
    tried, before = [], p.z.copy()
    for pct in cfg["try_pct"]:
        found = find_ramp(p, corners, keep_off, cfg, earth, pct)
        tried.append(dict(slope_pct=pct, fits=found is not None) | (dict(length_m=round(found[3], 1), cut_about_m3=round(found[0])) if found else {}))
        if found:
            tried[-1]["found"] = found
    chosen = next((r for r in tried if r["fits"] and r["cut_about_m3"] <= cfg["dig_most_m3"]), None) or min((r for r in tried if r["fits"]), key=lambda r: r["cut_about_m3"])
    _, foot, up, length = chosen["found"]
    want = ramp_shape(p, foot, up, cfg, chosen["slope_pct"], earth)
    along, side = (p.xy - foot) @ up, abs((p.xy - foot) @ np.array([-up[1], up[0]]))
    on = np.isfinite(want) & (along <= length)
    p.z[on] = np.minimum(p.z, want)[on]
    low = on & (side <= cfg["wide_m"] / 2) & (along >= 0)
    p.z[low] = np.maximum(p.z, want)[low]
    t = np.arange(-2, length + 3, 0.5)
    line = foot + t[:, None] * up
    for r in tried:
        r.pop("found", None)
    return dict(p.moved(before), slope_pct=chosen["slope_pct"], length_m=round(length, 1), wide_m=cfg["wide_m"], foot_m=foot.round(1).tolist(), top_m=(foot + length * up).round(1).tolist(), off_path_m=round(float(cKDTree(mv.even(np.array(keep_off, float))).query(line[(t >= 0) & (t <= length)])[0].min()), 1), tried=tried,
                section=dict(along_m=t.tolist(), before_m=p.at(line, old=True).round(2).tolist(), after_m=p.at(line).round(2).tolist()))


def roll(p, land, cfg):
    """The bank where logs roll into the river: its slope, how wide it is between rocks, and better spots nearby."""
    cells = p.xy[p.wet]
    tree = cKDTree(cells)
    rock = lambda q: plots.read((land.rock, land.west, land.north, land.step), np.atleast_2d(q)).astype(bool)

    def look(at):
        down = cells[tree.query(at)[1]] - at
        down = down / np.linalg.norm(down)
        side = np.array([-down[1], down[0]])
        free = {float(w) for w in np.arange(-12, 12.1, 0.5) if not rock(at + np.arange(-3, 3.1, 0.5)[:, None] * down + w * side).any()}
        a = b = 0.0
        while a - 0.5 in free:
            a -= 0.5
        while b + 0.5 in free:
            b += 0.5
        t = np.arange(-cfg["back_m"], cfg["on_m"] + 0.01, 0.5)
        line = at + t[:, None] * down
        z = p.at(line)
        shore = next((k for k, q in enumerate(z) if q <= 0), len(z) - 1)
        back = max(0, shore - 8)
        return dict(at_m=np.round(at, 1).tolist(), rock_free_width_m=round(b - a, 1) if 0.0 in free else 0.0, last_4_m_slope_pct=round(100 * float(z[back] - z[shore]) / max(0.5, (shore - back) * 0.5)),
                    section=dict(along_m=t.tolist(), before_m=z.round(2).tolist()))

    here = look(np.array(cfg["at_m"], float))
    west, east, south, north = cfg["look_box_m"]
    x, y = p.xy[..., 0], p.xy[..., 1]
    bank = ~p.wet & (x > west) & (x < east) & (y > south) & (y < north) & (p.z > 0.5)
    spots = p.xy[bank]
    spots = spots[(tree.query(spots)[0] > 1.5) & (tree.query(spots)[0] < 3.5)][::4]
    yard = np.array(cfg["yard_m"], float)
    good = [r for r in (look(q) for q in spots) if r["rock_free_width_m"] >= cfg["wide_m"] and r["last_4_m_slope_pct"] >= cfg["least_pct"]]
    good.sort(key=lambda r: math.dist(r["at_m"], yard))
    return dict(here, wide_enough=here["rock_free_width_m"] >= cfg["wide_m"], from_yard_m=round(math.dist(cfg["at_m"], yard)), better=dict(good[0], from_yard_m=round(math.dist(good[0]["at_m"], yard))) if good else None, spots_that_work=len(good), spots_tried=len(spots))


def undo(land, study, name, spec):
    """What the rough study dug and filled for one road, all of which goes back."""
    xyz = np.array(study[name], float)
    box = xyz[:, 0].min() - 25, xyz[:, 0].max() + 25, xyz[:, 1].min() - 25, xyz[:, 1].max() + 25
    p = Patch(land, box, 0.5)
    half = spec["infrastructure"]["freight"]["road_width_primary_m"] / 2 + spec["roads"]["shoulder_m"]
    z = roads.carve(p.old, p.xy[..., 0], p.xy[..., 1], [dict(xy=xyz[:, :2], z=xyz[:, 2])], half, spec["roads"], spec["fieldwork"]["bridge_crown_pct"])
    p.z = np.where(p.wet, p.old, z)
    d = abs(p.z - p.old)
    return dict(name=name, length_m=round(float(mv.chain(xyz[:, :2])[-1])), **p.moved(p.old), ground_changed_m2=round(float((d > 0.1).sum() * p.step**2)))


def grades(p, line, span=4.0, deck=None):
    """Steepest climb over a few metres on the finished ground, leaving out water and timber or stone decks."""
    q = mv.even(np.array(line, float))
    inside = (q[:, 0] > p.x[0]) & (q[:, 0] < p.x[-1]) & (q[:, 1] < p.y[0]) & (q[:, 1] > p.y[-1])
    q = q[inside]
    n, z = int(span / 0.5), p.at(q)
    climb = 100 * abs(z[n:] - z[:-n]) / span
    if deck is not None:
        off = deck(q)
        climb = np.where([off[a : a + n + 1].any() for a in range(len(climb))], 0, climb)
    k = int(climb.argmax())
    return dict(length_m=round(float(mv.chain(q)[-1])), steepest_pct=round(float(climb[k]), 1), at_m=q[k + n // 2].round(1).tolist(), over_15_pct_m=round(float((climb > 15).sum() * 0.5)))


def settle(z, sink):
    """Fill every hollow to its lip, and point each cell downhill. Returns levels, the cell each drains to, and the order."""
    n, m = z.shape
    full, to, order = np.full(z.shape, np.inf), np.full(z.size, -1), []
    heap = [(float(z[i, j]), i * m + j) for i, j in zip(*np.nonzero(sink))]
    for level, k in heap:
        full.ravel()[k] = level
    heapq.heapify(heap)
    flat, raw = full.ravel(), z.ravel()
    ring = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    done = np.zeros(z.size, bool)
    while heap:
        level, k = heapq.heappop(heap)
        if done[k]:
            continue
        done[k] = True
        order.append(k)
        i, j = divmod(k, m)
        for di, dj in ring:
            a, b = i + di, j + dj
            if 0 <= a < n and 0 <= b < m:
                q = a * m + b
                if flat[q] == np.inf:
                    flat[q] = max(raw[q], level + 1e-5)
                    to[q] = k
                    heapq.heappush(heap, (float(flat[q]), q))
    best = np.zeros(z.shape)
    pad = np.pad(full, 1, constant_values=np.inf)
    ids = np.pad(np.arange(z.size).reshape(z.shape), 1, constant_values=-1)
    aim = to.reshape(z.shape).copy()
    for di, dj in ring:
        fall = (full - pad[1 + di : 1 + di + n, 1 + dj : 1 + dj + m]) / math.hypot(di, dj)
        take = fall > best
        best[take] = fall[take]
        aim[take] = ids[1 + di : 1 + di + n, 1 + dj : 1 + dj + m][take]
    aim[sink] = -1
    return full, aim.ravel(), np.array(order)


def gather(aim, order):
    """How many cells drain through each cell, itself included."""
    n = np.ones(len(aim))
    for k in order[::-1]:
        if aim[k] >= 0:
            n[aim[k]] += n[k]
    return n


class Rain:
    """Water running over the finished ground, on the survey's own grid."""

    def __init__(self, land, patch, margin, old=False, solid=(), beds=None):
        i0, j0 = land.near(patch.x[0] - margin, patch.y[0] + margin)
        i1, j1 = land.near(patch.x[-1] + margin, patch.y[-1] - margin)
        cut = np.s_[i0 : i1 + 1, j0 : j1 + 1]
        self.step, self.west, self.north = land.step, land.west + j0 * land.step, land.north - i0 * land.step
        self.z, self.wet = land.z[cut].copy(), land.wet[cut]
        i, j = np.indices(self.z.shape)
        self.xy = np.stack([self.west + j * self.step, self.north - i * self.step], -1)
        inside = (self.xy[..., 0] >= patch.x[0]) & (self.xy[..., 0] <= patch.x[-1]) & (self.xy[..., 1] <= patch.y[0]) & (self.xy[..., 1] >= patch.y[-1])
        self.z[inside] = patch.at(self.xy[inside], old=old)
        for f in solid:  # Water goes round a wall, never through it.
            grown = np.array(f, float)
            grown = grown + (grown - grown.mean(0)) / np.linalg.norm(grown - grown.mean(0), axis=1)[:, None] * 1.0
            self.z[plots.Shape(grown).contains_points(self.xy.reshape(-1, 2)).reshape(self.z.shape)] += 5
        self.inside = inside
        self.rock = land.rock[cut]
        for k, bed in (beds or {}).items():
            self.z.ravel()[k] = bed
        edge = np.ones(self.z.shape, bool)
        edge[1:-1, 1:-1] = False
        self.full, self.aim, self.order = settle(self.z, self.wet | edge)
        self.area = gather(self.aim, self.order) * self.step**2

    def hollows(self, cfg):
        deep = self.full - self.z
        ids, n = label((deep > cfg["deep_m"]) & self.inside & ~self.wet, np.ones((3, 3)))
        out = []
        for k in range(1, n + 1):
            on = ids == k
            area = float(on.sum() * self.step**2)
            if area >= cfg["area_m2"]:
                low = np.unravel_index(np.where(on, deep, 0).argmax(), deep.shape)
                out.append(dict(at_m=self.xy[low].round(1).tolist(), deep_m=round(float(deep[low]), 2), area_m2=round(area), holds_m3=round(float(deep[on].sum() * self.step**2), 1), drains_to_it_m2=round(float(self.area.reshape(deep.shape)[on].max()))))
        return sorted(out, key=lambda h: -h["holds_m3"])

    def beside(self, corners, within=2.5):
        """The most hillside draining past any one point close to a shape, in square metres."""
        c, flat = np.array(corners, float), self.xy.reshape(-1, 2)
        near = np.flatnonzero(((flat > c.min(0) - within) & (flat < c.max(0) + within)).all(1) & (self.aim >= 0))
        d = cKDTree(plots.ring(c)).query(flat[near])[0]
        k = near[(d < within) | plots.Shape(c).contains_points(flat[near])]
        k = k[self.area[k].argmax()]
        return float(self.area[k]), self.xy.reshape(-1, 2)[k].round(1).tolist()

    def ends(self, corners):
        """Where rain that falls on a shape reaches the river or the edge of the map, and the way it takes."""
        flat = self.xy.reshape(-1, 2)
        k = int(np.linalg.norm(flat - np.array(corners, float).mean(0), axis=1).argmin())
        way = [k]
        while self.aim[k] >= 0:
            k = int(self.aim[k])
            way.append(k)
        return flat[way], bool(self.wet.ravel()[k])

    def streams(self, least_m2):
        """Lines where rain gathers, each traced down to the river or a bigger line."""
        big = (self.area >= least_m2) & ~self.wet.ravel()
        fed = np.zeros(len(big), bool)
        k = np.flatnonzero(big & (self.aim >= 0))
        fed[self.aim[k]] = True
        flat, seen, out = self.xy.reshape(-1, 2), set(), []
        for start in sorted(np.flatnonzero(big & ~fed), key=lambda q: -self.area[q]):
            line, q, joins = [], start, False
            while q >= 0 and big[q]:
                line.append(q)
                if q in seen:
                    joins = True
                    break
                seen.add(q)
                q = self.aim[q]
            keep = [q for q in line if self.inside.ravel()[q]]
            if len(keep) > 5:
                out.append(dict(area_m2=round(float(self.area[keep[-2 if joins and keep[-1] == line[-1] else -1]])), line_m=flat[np.r_[keep[::3], keep[-1]]].round(1).tolist(), cells=keep))
        return out


def dig_line(rain, start, invert, goal, cfg, blocked=None):
    """The line from a cell that moves least earth while its bed keeps falling. Returns cells and bed levels, or None.

    Each cell keeps the bed of its cheapest way in, so the answer is a good line, not proof of the best one."""
    z = rain.z
    n, m = z.shape
    cost, back, bed, heap, done = {start: 0.0}, {start: -1}, {start: invert}, [(0.0, start)], set()
    while heap:
        c, k = heapq.heappop(heap)
        if k in done:
            continue
        done.add(k)
        if goal(k, bed[k]):
            line = [k]
            while back[line[-1]] >= 0:
                line.append(back[line[-1]])
            line = line[::-1]
            return line, np.array([bed[q] for q in line])
        i, j = divmod(k, m)
        for di, dj in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            a, b = i + di, j + dj
            q = a * m + b
            if not (0 <= a < n and 0 <= b < m) or q in done or (blocked is not None and blocked[a, b]):
                continue
            far = math.hypot(di, dj) * rain.step
            low = min(bed[k] - far * cfg["fall_pct"] / 100, float(z[a, b]) - cfg["deep_m"])
            dig = max(float(z[a, b]) - low, 0)
            new = c + far * (0.3 + dig * (cfg["wide_m"] + dig * cfg["side_run"])) * (cfg.get("rock_times", 1) if rain.rock[a, b] else 1)
            if new < cost.get(q, np.inf):
                cost[q], back[q], bed[q] = new, k, low
                heapq.heappush(heap, (new, q))
    return None


def dug_line(rain, line, bed, cfg):
    """Length, depth and earth moved for a trench."""
    q = rain.xy.reshape(-1, 2)[line]
    depth, run = np.maximum(rain.z.ravel()[line] - bed, 0), mv.chain(q)
    area = depth * (cfg["wide_m"] + depth * cfg["side_run"])
    return dict(line_m=np.vstack([q[::3], q[-1:]]).round(1).tolist(), bed_m=np.r_[bed[::3], bed[-1]].round(2).tolist(), length_m=round(float(run[-1])), deepest_m=round(float(depth.max()), 1), dig_m3=round(float(((area[1:] + area[:-1]) / 2 * np.diff(run)).sum())), ends_at_m=q[-1].round(1).tolist())


def outlet(rain, hollow, cfg):
    """The least trench that would let a hollow drain to lower ground."""
    z, wet = rain.z.ravel(), rain.wet.ravel()
    start = int(np.linalg.norm(rain.xy.reshape(-1, 2) - hollow["at_m"], axis=1).argmin())
    found = dig_line(rain, start, float(z[start]) - 0.1, lambda k, bed: z[k] < bed or wet[k], dict(cfg, fall_pct=0, deep_m=0))
    return dug_line(rain, *found, cfg) if found else None


def lane(a, b, wide):
    """Corners of a straight strip between two points."""
    a, b = np.array(a, float), np.array(b, float)
    side = np.array([a[1] - b[1], b[0] - a[0]]) / np.linalg.norm(b - a) * wide / 2
    return [a + side, b + side, b - side, a - side]


def design_channels(rain, cfg, shapes):
    """Stone-lined channels from where the hillside water arrives to the river below the places people and horses drink."""
    flat, wet = rain.xy.reshape(-1, 2), rain.wet.ravel()
    mouths = {}
    for n, (west, east, south, north) in cfg["outfalls_m"].items():
        mouths[n] = wet & (flat[:, 0] > west) & (flat[:, 0] < east) & (flat[:, 1] > south) & (flat[:, 1] < north)
    blocked = np.zeros(len(flat), bool)
    for n, f in shapes.items():
        c, clear = np.array(f, float), cfg["off_waste_m"] if n in cfg["waste"] else cfg["off_walls_m"]
        near = np.flatnonzero(((flat > c.min(0) - clear) & (flat < c.max(0) + clear)).all(1))
        d = cKDTree(plots.ring(c)).query(flat[near])[0]
        blocked[near[(d < clear) | plots.Shape(c).contains_points(flat[near])]] = True
    beds, out = {}, []
    for h in cfg["heads"]:
        start, mouth = int(np.linalg.norm(flat - h["at_m"], axis=1).argmin()), mouths[h["to"]]
        shut = (blocked | (wet & ~mouth)).reshape(rain.wet.shape)
        found = dig_line(rain, start, float(rain.z.ravel()[start]) - cfg["deep_m"], lambda k, bed: mouth[k] or beds.get(k, 99) <= bed, cfg, shut)
        if not found:
            raise ValueError(f"No channel line from {h['name']}")
        line, bed = found
        joins = next((o["name"] for o in out if line[-1] in o["cells"]), None)
        beds |= {k: b for k, b in zip(line, bed) if k not in beds}
        out.append(dict(name=h["name"], joins=joins, cells=line, beds=bed, **dug_line(rain, line, bed, cfg)))
    return out, beds


def channel_flow(wide, deep, pct, rough):
    """Litres a second in a stone-lined channel running full, by Manning."""
    area = wide * deep
    return 1000 * area / rough * (area / (wide + 2 * deep)) ** (2 / 3) * math.sqrt(max(pct, 0.1) / 100)


def move_bank(p, cfg):
    """Lower the island's edge so the river runs past the wheel, as it does in the game. This is the lie of our land, not anyone's digging."""
    c, along, b = np.array(cfg["wheel_m"], float), np.array(cfg["along"], float), cfg["bank"]
    across = np.array([along[1], -along[0]])  # Towards the village
    q = p.xy - c
    s, t = q @ along, q @ across
    beyond = np.maximum(np.maximum(-b["before_m"] - s, s - b["after_m"]), 0)
    inland = np.maximum(-b["inside_m"] - t, 0)
    want = b["bed_m"] + beyond / b["end_run"] + inland / b["side_run"]
    reach = (t < 22) & (inland < 3) & ~p.wet
    new = np.where(reach, np.minimum(p.z, want), p.z)
    moved = p.z - new
    now_wet = reach & (new < 0)
    p.z = new
    p.wet = p.wet | now_wet
    line = [c + across * 1.0]  # From the gap to the village bank
    while p.at(line[-1]) < cfg["raise_m"] + 0.1 and len(line) < 160:
        line.append(line[-1] + across * 0.5)
    far = np.array(cfg["far_ledge_m"], float)  # Tie the low weir into both banks
    for k, step in ((0, far[0] - far[1]), (1, far[1] - far[0])):
        for _ in range(60):
            if p.at(far[k]) >= cfg["raise_m"] + 0.1:
                break
            far[k] += step / np.hypot(*step) * 0.5
    return dict(cfg, far_ledge_m=far.round(1).tolist(), mill_ledge_m=[line[0].round(1).tolist(), line[-1].round(1).tolist()], new_water_m2=round(float(now_wet.sum() * p.step**2)), lowered_m3=round(float(moved.sum() * p.step**2)), most_m=round(float(moved.max()), 1), bank_moves_m=round(float(np.hypot(*(p.xy[p.wet & ~now_wet] - c).T).min()), 1))


def raise_bed(z, wet, times):
    """The riverbed at its real depth. The enlarged map also stretched the river downwards, which no river this wide does. Water level is 0."""
    return np.where(wet & (z < 0), z * times, z)


def run(city):
    s = mv.survey(city)
    land, spec, study, drafts, data = s["land"], s["spec"], s["study"], s["drafts"], s["out"] / "data"
    cfg = load_yaml(drafts / "grading.yaml")
    s4, strips = load_yaml(drafts / "draft/S4.yaml")["buildings"], load_yaml(drafts / "draft/S3.yaml")["keep_clear"]
    game = {b["name"]: b["door_above_ground_m"] for b in json.loads((data / "buildings.json").read_text(encoding="utf-8"))["buildings"] if b.get("door_above_ground_m") is not None}
    by, earth = {b["id"]: b for b in s4}, cfg["earth"]
    p = Patch(land, cfg["box_m"], cfg["grid_m"])
    hidden = street_top(p, s, cfg["street_pieces"], 0.5)
    natural = p.z.copy()

    # The bridge keeps its ramps, as on S3 to S5.
    half = spec["infrastructure"]["freight"]["road_width_primary_m"] / 2 + spec["roads"]["shoulder_m"]
    ramps = [dict(xy=np.array(study[k])[:, :2], z=np.array(study[k])[:, 2]) for k in cfg["keep_study"]]
    lifted = roads.carve(p.z, p.xy[..., 0], p.xy[..., 1], ramps, half, spec["roads"], spec["fieldwork"]["bridge_crown_pct"])
    p.z = np.where(p.wet, p.z, lifted)
    was_wet = p.wet.copy()
    stream = move_bank(p, cfg["river"])
    bridge = p.moved(natural)
    # The old cart road from Helgen. It was here before the village, so it is ground, not digging.
    lines = [np.array(q) for q in json.loads((data / "helgen.json").read_text(encoding="utf-8"))["level_m"]]
    helgen = load_yaml(drafts / "helgen.yaml")
    laid = roads.carve(p.z, p.xy[..., 0], p.xy[..., 1], [dict(xy=q[:, :2], z=q[:, 2]) for q in lines], helgen["wide_m"] / 2 + helgen["verge_m"], spec["roads"])
    p.z = np.where(p.wet, p.z, laid)
    end = np.array(study["bridge_village"][-1])
    bridge |= dict(ends_at_m=end[:2].round(1).tolist(), end_level_m=round(float(end[2]), 2), ground_there_m=round(float(p.at(end[:2], old=True)), 2))

    eased = [ease_road(p, next(k for k in strips if k["id"] == e["strip"])["path_m"], e, helgen["wide_m"] / 2 + helgen["verge_m"], spec["roads"]) for e in cfg["ease"]]
    pads = {n: make_pad(p, by[n]["footprint_m"], pct, earth) for n, pct in cfg["pads"].items()}
    ramp = cfg["horse_ramp"]
    path = next(k for k in strips if k["id"] == ramp["keep_off"])["path_m"]
    horse = cut_ramp(p, by[ramp["box"]]["footprint_m"], path, ramp, earth)
    t5 = widen_path(p, strips, cfg["path_t5"], earth)

    levels = []
    for b in s4:
        n = b["id"]
        if n in cfg["pads"] or b["kind"] == "yard":
            z = p.at(plots.filled(b["footprint_m"]))
            row = dict(id=n, kind="pad" if n in cfg["pads"] else "ramp" if n == ramp["box"] else "ground as it is", fall_m=round(float(np.ptp(z)), 2), ground_low_m=round(float(z.min()), 2), ground_high_m=round(float(z.max()), 2))
            levels.append(row | {k: v for k, v in pads.get(n, {}).items() if k != "level_m"})
        else:
            levels.append(set_floor(p, b, game.get(n, cfg["floors"]["new_door_step_m"]), cfg["floors"], cfg["raised"], cfg["sunk"], earth))

    solid = [b["footprint_m"] for b in s4 if b["kind"] != "yard" or b["id"] in cfg["pads"] or b["id"].startswith("FW-")]
    rain = Rain(land, p, cfg["catchment_m"], solid=solid)
    before = Rain(land, p, 40, old=True)  # Only its hollows are used, so the far hillside can stay out.
    c = cfg["ditch"]
    carries = c["wide_m"] * c["deep_m"] * c["speed_m_s"] * c["blocked"] * 1000
    flow = lambda m2: {f"litres_s_at_{mm}_mm_h": round(m2 * mm / 3600 * cfg["rain"]["runs_off"], 1) for mm in cfg["rain"]["trial_mm_h"]}
    worst = max(cfg["rain"]["trial_mm_h"]) / 3600 * cfg["rain"]["runs_off"]
    serves = carries / worst
    logs = roll(p, land, cfg["log_roll"])
    plan, beds = design_channels(rain, cfg["channel"], {"log way": lane(cfg["log_roll"]["yard_m"], (logs["better"] or logs)["at_m"], cfg["log_roll"]["wide_m"]), "horse ramp": lane(horse["foot_m"], horse["top_m"], ramp["wide_m"])} | {b["id"]: b["footprint_m"] for b in s4 if b["footprint_m"] in solid or b["id"] in cfg["channel"]["also_off"]})
    with_it = Rain(land, p, cfg["catchment_m"], solid=solid, beds=beds)
    for row in levels:
        natural_m2, where = rain.beside(by[row["id"]]["footprint_m"])
        area, _ = with_it.beside(by[row["id"]]["footprint_m"])
        row |= dict(rain_before_channel_m2=round(natural_m2), rain_past_m2=round(area), rain_at_m=where, drain="needs its own channel" if area > serves else "one ditch" if area >= 100 else "none needed")
    drains, spare = [], 1 + cfg["channel"]["spare_pct"] / 100
    for o in plan:
        cells, bed = o.pop("cells"), o.pop("beds")
        q = rain.xy.reshape(-1, 2)[cells]
        area = float(with_it.area[cells[:-1]].max())
        run = mv.chain(q)
        falls = [100 * (bed[k] - bed[np.searchsorted(run, run[k] + 8)]) / (run[np.searchsorted(run, run[k] + 8)] - run[k]) for k in range(len(run)) if run[k] + 8 <= run[-1]]
        need = flow(area)
        size = next((w for w in cfg["channel"]["widths_m"] if channel_flow(w, cfg["channel"]["deep_m"], min(falls), cfg["channel"]["rough"]) >= spare * min(need.values())), None)
        o |= dug_line(rain, cells, bed, dict(cfg["channel"], wide_m=size or cfg["channel"]["widths_m"][-1]))
        drains.append(o | dict(serves_m2=round(area), **need, least_fall_pct=round(min(falls), 1), deep_m=cfg["channel"]["deep_m"], wide_m=size or cfg["channel"]["widths_m"][-1], big_enough=size is not None, full_litres_s=round(channel_flow(size or cfg["channel"]["widths_m"][-1], cfg["channel"]["deep_m"], min(falls), cfg["channel"]["rough"])),
                           bridges=[dict(strip=k["id"], at_m=q[d.argmin()].round(1).tolist()) for k in strips for d in [cKDTree(mv.even(np.array(k["path_m"], float))).query(q)[0]] if d.min() < 1.5]))
    for o in drains:  # A branch that meets the channel at the water's edge never shows in the channel's own count.
        o["branches"] = [b["name"] for b in drains if b["joins"] == o["name"]]
    unplanned, rain = rain, with_it
    dirty, clean = [], {n: np.array(q, float) for n, q in cfg["keep_clean_m"].items()} | {"horse ramp foot": np.array(horse["foot_m"], float)}
    for n in cfg["dirty"]:
        way, river = rain.ends(by[n]["footprint_m"])
        dirty.append(dict(id=n, ends_at_m=way[-1].round(1).tolist(), into_river=river, length_m=round(float(mv.chain(way)[-1])), line_m=np.vstack([way[::4], way[-1:]]).round(1).tolist(), nearest_m={c: round(float(np.linalg.norm(way - q, axis=1).min()), 1) for c, q in clean.items()}, outfall_m={c: round(float(np.linalg.norm(way[-1] - q)), 1) for c, q in clean.items()}))
    streams = rain.streams(cfg["stream_m2"])
    crossings = []
    for k in strips:
        tree = cKDTree(mv.even(np.array(k["path_m"], float)))
        for line in streams:
            q = rain.xy.reshape(-1, 2)[line["cells"]]
            d = tree.query(q)[0]
            if d.min() < 1.5 and not any(math.dist(q[d.argmin()], c_["at_m"]) < 8 for c_ in crossings):
                area = float(rain.area[line["cells"][d.argmin()]])
                crossings.append(dict(strip=k["id"], at_m=q[d.argmin()].round(1).tolist(), area_m2=round(area), needs="planks over a channel" if area > serves else "stone-lined dip"))
    for line in streams:
        z = rain.full.ravel()[line["cells"]]
        long = mv.chain(rain.xy.reshape(-1, 2)[line["cells"]])[-1]
        line |= dict(length_m=round(float(long)), slope_pct=round(100 * float(z[0] - z[-1]) / float(long), 1), kind="channel" if line["area_m2"] > serves else "ditch")
        line.pop("cells")
    hollows, old_hollows = rain.hollows(cfg["hollow"]), before.hollows(cfg["hollow"])
    walls = {b["id"]: cKDTree(plots.ring(np.array(b["footprint_m"], float))) for b in s4}
    for h in hollows:
        near = min(walls, key=lambda n: walls[n].query(h["at_m"])[0])
        h |= dict(ours=not any(math.dist(h["at_m"], o["at_m"]) < 8 for o in old_hollows), nearest=near, nearest_m=round(float(walls[near].query(h["at_m"])[0]), 1), fills_after_mm=round(1000 * h["holds_m3"] / (h["drains_to_it_m2"] * cfg["rain"]["runs_off"]), 1))
        if h["nearest_m"] < cfg["hollow"]["near_m"] and h["holds_m3"] > cfg["hollow"]["matters_m3"]:
            h["outlet"] = outlet(rain, h, cfg["trench"])

    g = s["g"]
    built = distance_transform_edt(~(g.deck | g.wet)) * g.step
    deck = lambda q: plots.read((built, g.x[0], g.y[0], g.step), q) < 2.5
    dropped = [undo(land, study, n, spec) for n in cfg["drop_study"]]
    change = p.z - natural
    drawn_deep = -float(p.z[was_wet].mean())
    p.z = raise_bed(p.z, was_wet, cfg["river"]["bed_times_game"] / spec["enlargement"]["linear_scale_multiplier"])  # Our own stretching undone, so nobody dug it
    stream |= dict(depth_m=round(-float(p.z[was_wet].mean()), 2), deepest_m=round(-float(p.z[was_wet].min()), 1), stretched_depth_m=round(drawn_deep, 2))
    dug = {k: round(sum(r.get(k, 0) for r in levels) + horse[k] + t5[k] + sum(e[k] for e in eased), 1) for k in ("cut_m3", "fill_m3")}
    move = max(dug.values())
    result = dict(
        note="Design trials on the game's survey ground. No soil, bedrock or loose stone is known. Rain is a trial, not Riverwood's climate.",
        levels=levels, street_surface=hidden, bridge_ramps=bridge, horse_ramp=horse, path_t5=t5, eased=eased, log_roll=logs, pads=pads, river=stream,
        undone=dropped, ways=[dict(id=k["id"], **grades(p, k["path_m"], deck=deck)) for k in strips],
        rain=dict(dirty_water=dirty, ditch_carries_litres_s=round(carries, 1), ditch_serves_m2=round(serves), drains=drains, before_channel=[dict(area_m2=k["area_m2"], line_m=k["line_m"]) for k in unplanned.streams(cfg["ditch_joins_m2"])], streams=streams, crossings=crossings, hollows=hollows, hollows_before=len(old_hollows), litres_s_per_1000_m2=flow(1000)),
        totals=dict(dug, stone_m3=round(sum(r.get("stone_m3", 0) for r in levels), 1), person_days=round(move / cfg["dig_m3_day"]), channels_m3=sum(o["dig_m3"] for o in drains), channels_person_days=round(sum(o["dig_m3"] for o in drains) / cfg["dig_m3_day"]), without="The bridge ramps, garden soil, privy pits, ditches, outlets from hollows, channel stone and the stone itself"),
        wet_ground_changed_m3=round(float(abs(change[was_wet & (np.linalg.norm(p.xy - horse["foot_m"], axis=-1) > 5)]).sum() * p.step**2), 1),
        finished=dict(file="finished_16bit.png", change_file="grade_change.png", change_formula="metres = (pixel - 128) / 25, clipped at 5 m", west=float(p.x[0]), north=float(p.y[0]), step_m=p.step, low=float(p.z.min()), high=float(p.z.max()), formula="z = low + pixel / 65535 * (high - low)"),
    )
    f = result["finished"]
    Image.fromarray(np.round((p.z - f["low"]) / (f["high"] - f["low"]) * 65535).astype(np.uint16)).save(data / f["file"])
    Image.fromarray(np.clip(np.round(change * 25) + 128, 0, 255).astype(np.uint8)).save(data / f["change_file"])
    (data / "grading.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def problems(draft, city):
    """What is wrong with the floors written on S6, as text. The sheet checker calls this."""
    out, _ = mv.atlas.paths(city)
    made = {r["id"]: r for r in json.loads((out / "data/grading.json").read_text(encoding="utf-8"))["levels"]}
    return misread(draft.get("levels") or [], draft.get("items") or [], made)


def misread(rows, items, made):
    bad, shown = [], [str(i["shows"]) for i in items if i.get("shows")]
    drawn = {r.get("id"): r for r in rows}
    bad += [f"{n}: missing from levels" for n in made if n not in drawn]
    for n, r in drawn.items():
        if n not in made:
            bad.append(f"{n}: is not on S4")
            continue
        for key, slack in (("floor_m", 0.05), ("base_most_m", 0.05), ("door_rise_m", 0.05), ("steps", 0)):
            if key in made[n] and (r.get(key) is None or abs(float(r[key]) - made[n][key]) > slack + 1e-9):
                bad.append(f"{n}: {key} is {r.get(key)}, but the ground gives {made[n][key]}")
        if made[n]["kind"] == "stone base" and shown.count(n) != 1:
            bad.append(f"{n}: needs one card of its own (shows: {n}), has {shown.count(n)}")
    return bad


if __name__ == "__main__":
    d = run(sys.argv[1] if len(sys.argv) > 1 else "riverwood")
    for r in d["levels"]:
        print({k: v for k, v in r.items() if k not in ("corners_m", "rain_at_m", "ground_low_m", "ground_high_m", "game_step_m")})
    short = lambda r: {k: v for k, v in r.items() if k not in ("section", "line_m", "along")}
    print("bridge", d["bridge_ramps"], "horse", short(d["horse_ramp"]), "t5", short(d["path_t5"]), "roll", short(d["log_roll"]), *d["undone"], *d["ways"], sep="\n")
    print({k: v for k, v in d["rain"].items() if k != "streams"}, len(d["rain"]["streams"]), "streams", d["totals"], "wet changed", d["wet_ground_changed_m3"], sep="\n")
