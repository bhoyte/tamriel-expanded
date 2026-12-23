"""Design Riverwood's cart roads and shape the ground to carry them.

Levels keep each road under the cart grade with the least digging. The descent
from Helgen climbs up to 46% and stays as surveyed.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from engine import fieldwork as fw
from engine import freight as f
from engine import hydrology as hy


def even(xy, gap):
    """Points at an equal spacing along a line."""
    d = f.chain(xy)
    u = np.linspace(0, d[-1], int(np.ceil(d[-1] / gap)) + 1)
    return np.column_stack([np.interp(u, d, a) for a in xy.T])


def rounded(xy, sigma):
    """Smooth a line without moving its two ends."""
    p = even(xy, 1.0)
    ends = np.minimum(np.arange(len(p)), np.arange(len(p))[::-1])
    soft = np.column_stack([gaussian_filter1d(a, sigma, mode="nearest") for a in p.T])
    share = np.clip(ends / (2 * sigma), 0, 1)[:, None]
    return even(p + (soft - p) * share, 1.0)


def radius(xy):
    v = np.gradient(xy, axis=0)
    a = np.gradient(v, axis=0)
    turn = abs(v[:, 0] * a[:, 1] - v[:, 1] * a[:, 0])
    return f.norm(v) ** 3 / np.maximum(turn, 1e-9)


def level(ground, xy, width, ends, cap, crown, cfg, ties=None):
    """Road level along a centreline, and its departure from the ground across the width."""
    d = f.chain(xy)
    v = np.gradient(xy, axis=0)
    side = v[:, ::-1] * [-1, 1] / f.norm(v)[:, None]
    span = np.linspace(-0.5, 0.5, 11) * width
    strip = xy[:, None] + side[:, None] * span[None, :, None]
    earth = ground(strip)
    fall = -abs(span)[None] * crown / 100
    step = f.norm(np.diff(strip, axis=0)).min(axis=1)
    z, _, reach = f.profile(d, step, earth - fall, ends, cap, cfg, tie_grades=ties)
    if z is None:
        raise ValueError(f"Road can only climb {reach:.1f} m at this grade")
    return d, z, z[:, None] + fall - earth, step


def summary(name, xy, d, z, delta, step, limit):
    worst = abs(delta).max(1)
    return dict(
        name=name,
        length_m=float(d[-1]),
        grade_pct=float((abs(np.diff(z)) / step).max() * 100),
        cut_m=float(-delta.min()),
        fill_m=float(delta.max()),
        over_limit_m=float((worst > limit).sum()),
        worst_at_m=xy[worst.argmax()].tolist(),
        min_radius_m=float(radius(xy)[3:-3].min()),
    )


def design(s, wander):
    """Centreline, level and check for every cart road. `wander` follows surveyed road pieces."""
    cfg, road = s.spec["roads"], s.spec["infrastructure"]["freight"]
    width, cap = road["road_width_primary_m"], road["max_cart_grade_pct"]
    crown = s.spec["fieldwork"]["bridge_crown_pct"]
    limit = s.spec["enlargement"]["human_scale_caps_m"]["retaining_wall_tier_max_m"]
    rules = {**s.spec["northern_freight"], "rest_interval_m": cfg["rest_interval_m"]}
    if "approaches" not in s.plot:
        hy.bridge(s)
    fw.street_line(s, s.spec["fieldwork"])
    out = {}

    def ground(p):
        return s.ground(p / s.factor)

    def add(name, xy, z=None, ends=None, ties=None):
        if z is None:
            d, z, delta, step = level(ground, xy, width, ends, cap, crown, rules, ties)
        else:
            d = f.chain(xy)
            v = np.gradient(xy, axis=0)
            side = v[:, ::-1] * [-1, 1] / f.norm(v)[:, None]
            span = np.linspace(-0.5, 0.5, 11) * width
            strip = xy[:, None] + side[:, None] * span[None, :, None]
            delta = z[:, None] - abs(span)[None] * crown / 100 - ground(strip)
            step = f.norm(np.diff(strip, axis=0)).min(axis=1)
        out[name] = dict(xy=xy, z=z, report=summary(name, xy, d, z, delta, step, limit))

    for side, (_, path, _, deck) in s.plot["approaches"].items():
        add(f"bridge_{side}", path * s.factor, deck)
    street, high = s.plot["street_link"][::-1], s.plot["street_level"][::-1]
    add("street", street, high)
    # The southern road ends where the street begins, at the same level and slope.
    south = rounded(np.array(cfg["south_m"], float), cfg["bend_smooth_m"])
    south[-1] = street[0]
    slope = (high[1] - high[0]) / f.norm(street[1] - street[0])
    first = float(np.clip((ground(south[8:9]) - ground(south[:1]))[0] / 8, -cap / 100, cap / 100))
    add("south", south, ends=(float(ground(south[:1])[0]), float(high[0])), ties=(first, slope))
    # The east road starts on the centre of the street, at its level.
    main = np.vstack([south, street])
    levels = np.r_[out["south"]["z"], high]
    path = wander(cfg["east"])
    _, near = cKDTree(main).query(path[0])
    east = rounded(np.vstack([main[near], path[f.norm(path - main[near]) > 2 * width]]), cfg["bend_smooth_m"])
    add("east", east, ends=(float(levels[near]), float(ground(east[-1:])[0])))
    return out


def carve(z, x, y, roads, half, cfg, crown=0):
    """Cut and fill a height grid to each road's width, then slope back to the ground."""
    new = z.copy()
    grid = np.column_stack([x.ravel(), y.ravel()])
    top = np.full(z.shape, np.inf)
    for road in roads:
        d = f.chain(road["xy"])
        u = np.linspace(0, d[-1], int(d[-1] / 0.5) + 2)
        line = np.column_stack([np.interp(u, d, a) for a in (*road["xy"].T, road["z"])])
        low, high = line[:, :2].min(0) - 30, line[:, :2].max(0) + 30
        near = np.flatnonzero(((grid > low) & (grid < high)).all(1))
        gap, at = cKDTree(line[:, :2]).query(grid[near], distance_upper_bound=30)
        ok = np.isfinite(gap)
        near, gap = near[ok], gap[ok]
        want = line[at[ok], 2] - np.minimum(gap, half) * crown / 100
        off = np.maximum(gap - half, 0)
        flat = np.clip(new.ravel()[near], want - off / cfg["fill_run"], want + off / cfg["cut_run"])
        # Where two roads meet, the one whose centre is closer sets the level.
        owner = gap < top.ravel()[near]
        inside = top.ravel()[near] <= half
        take = owner | ~inside
        new.ravel()[near[take]] = flat[take]
        top.ravel()[near] = np.minimum(top.ravel()[near], gap)
    return new
