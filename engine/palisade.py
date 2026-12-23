"""Riverwood's three gates and the roofed timber walkways beside them.

The game closes the gaps between river and cliff with a gate and a short raised
walkway at three places. There is no ring wall. This keeps those three lines at
the enlarged spacing and builds them from human-size bays. Points are metres east
and north. Levels are metres above the village water.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d

from engine import hydrology as hy


class Timber:
    """Collects squared beams, boards and round logs with their own tint."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.parts, self.count = [], 0
        self.volume = 0.0
        self.shade = 0.55

    def put(self, xyz, normal, uv, tri, pieces):
        """Add equal pieces: arrays shaped (piece, vertex, width), and triangles for one piece."""
        n, k = xyz.shape[:2]
        tint = np.repeat(np.column_stack([self.rng.normal(self.shade, 0.14, n).clip(0, 1), self.rng.uniform(0, 1, (n, 2))]), k, 0)
        uv = uv + self.rng.uniform(0, 20, (n, 1, 2))
        index = self.count + k * np.arange(n)[:, None, None] + np.asarray(tri)[None]
        self.parts.append((xyz.reshape(-1, 3), normal.reshape(-1, 3), uv.reshape(-1, 2), tint, index.reshape(-1, 3)))
        self.count += n * k

    def box(self, a, b, wide, high, up=(0, 0, 1)):
        """Squared timbers from `a` to `b`, centred on that line."""
        a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float))
        n = len(a)
        along = b - a
        length = np.linalg.norm(along, axis=1, keepdims=True)
        along = along / length
        up = np.broadcast_to(np.asarray(up, float), a.shape)
        side = np.cross(along, up)
        side = side / np.linalg.norm(side, axis=1, keepdims=True)
        up = np.cross(side, along)
        w = np.broadcast_to(np.asarray(wide, float).reshape(-1, 1), (n, 1)) / 2
        h = np.broadcast_to(np.asarray(high, float).reshape(-1, 1), (n, 1)) / 2
        self.volume += float((4 * w * h * length).sum())
        s, u = side * w, up * h
        faces = [(side, s, u, h), (-side, -s, u, h), (up, u, s, w), (-up, -u, s, w)]
        xyz, normal, uv, tri = [], [], [], []
        zero = np.zeros((n, 1))
        for k, (out, off, across, half) in enumerate(faces):
            xyz += [a + off - across, b + off - across, b + off + across, a + off + across]
            normal += [out] * 4
            uv += [np.hstack([-half, zero]), np.hstack([-half, length]), np.hstack([half, length]), np.hstack([half, zero])]
        for end, out in ((a, -along), (b, along)):
            xyz += [end - s - u, end + s - u, end + s + u, end - s + u]
            normal += [out] * 4
            uv += [np.hstack([-w, -h]), np.hstack([w, -h]), np.hstack([w, h]), np.hstack([-w, h])]
        for k in range(6):
            tri += [[4 * k, 4 * k + 1, 4 * k + 2], [4 * k, 4 * k + 2, 4 * k + 3]]
        self.put(np.stack(xyz, 1), np.stack(normal, 1), np.stack(uv, 1), tri, n)

    def log(self, a, b, radius, point=0.0, sides=9):
        """Round logs, with a cut or pointed top."""
        a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float))
        n = len(a)
        r = np.broadcast_to(np.asarray(radius, float).reshape(-1, 1), (n, 1))
        along = b - a
        length = np.linalg.norm(along, axis=1, keepdims=True)
        along = along / length
        self.volume += float((np.pi * r**2 * length).sum())
        ref = np.where(abs(along[:, 2:3]) > 0.9, [1.0, 0, 0], [0, 0, 1.0])
        s = np.cross(along, ref)
        s = s / np.linalg.norm(s, axis=1, keepdims=True)
        t = np.cross(along, s)
        turn = self.rng.uniform(0, 7, (n, 1))
        xyz, normal, uv, tri = [], [], [], []
        for k in range(sides + 1):
            q = turn + 2 * np.pi * k / sides
            out = s * np.cos(q) + t * np.sin(q)
            for end, v in ((a, 0 * length), (b, length)):
                xyz.append(end + out * r * (0.94 if v is length else 1.0))
                normal.append(out)
                uv.append(np.hstack([2 * np.pi * r * k / sides, v]))
        for k in range(sides):
            tri += [[2 * k, 2 * k + 2, 2 * k + 3], [2 * k, 2 * k + 3, 2 * k + 1]]
        base = len(xyz)
        for k in range(sides):
            q = turn + 2 * np.pi * k / sides
            out = s * np.cos(q) + t * np.sin(q)
            xyz.append(b + out * r * 0.94)
            normal.append(along if not point else (out + along * 0.4) / np.sqrt(1.16))
            uv.append(np.hstack([np.cos(q) * r, np.sin(q) * r]))
        xyz.append(b + along * point)
        normal.append(along)
        uv.append(np.zeros((n, 2)))
        for k in range(sides):
            tri.append([base + k, base + (k + 1) % sides, base + sides])
        self.put(np.stack(xyz, 1), np.stack(normal, 1), np.stack(uv, 1), tri, n)

    def mesh(self):
        xyz, normal, uv, tint, tri = (np.vstack(v) for v in zip(*self.parts))
        a, b, c = (xyz[tri[:, k]] for k in range(3))
        turned = (np.cross(b - a, c - a) * normal[tri].mean(1)).sum(1) < 0
        tri[turned] = tri[turned][:, ::-1]
        return dict(xyz=xyz, normal=normal, uv=uv, tint=tint, tri=tri)


def crosses(a, along, road):
    """Distance along the line where a road passes through, and the index on that road."""
    rel = road[:, :2] - a
    across = rel @ np.array([-along[1], along[0]])
    hit = np.flatnonzero(np.sign(across[1:]) != np.sign(across[:-1]))
    if not len(hit):
        k = int(abs(across).argmin())
        return float(rel[k] @ along), k
    u = rel[hit] @ along
    k = hit[abs(u - np.median(u)).argmin()]
    return float(rel[k] @ along), int(k)


def layout(s, cfg, ground, roads):
    """Where each line runs, where its road passes and how high its deck sits."""
    out = {}
    for name, row in cfg["lines"].items():
        gate = s.refs[row["gate"]]
        turn = gate["rot_rad"][2]
        along = np.array([np.cos(turn), -np.sin(turn)])
        centre = hy.xy(gate) * s.factor
        reach = []
        for key in [row["gate"], *row["walls"]]:
            r = s.refs[key]
            lo, hi = r["bounds_gu"][0] * r["scale"] * s.factor, r["bounds_gu"][3] * r["scale"] * s.factor
            q = r["rot_rad"][2]
            axis = np.array([np.cos(q), -np.sin(q)])
            p = hy.xy(r) * s.factor - centre
            reach += [(p + axis * lo) @ along, (p + axis * hi) @ along]
        first, last = min(reach), max(reach)
        a = centre + along * first
        length = last - first
        u = np.arange(0, length, 0.5)
        # Stop at the water's edge.
        dry = np.flatnonzero(ground(a + along * u[:, None]) > cfg["dry_m"])
        a, length = a + along * u[dry[0]], float(u[dry[-1]] - u[dry[0]])
        road = roads[row["road"]]
        at, k = crosses(a, along, road)
        half = cfg["opening_m"] / 2
        bays = []
        for start, end in ((at - half, 0.0), (at + half, length)):
            n = max(int(round(abs(end - start) / cfg["bay_m"])), 1)
            bays.append(np.linspace(start, end, n + 1))
        posts = np.r_[bays[0][::-1], bays[1]]
        fine = np.linspace(0, length, int(length / 0.25) + 1)
        both = np.array([-1, 0, 1]) * cfg["width_m"] / 2
        normal = np.array([-along[1], along[0]])
        earth = ground(a + along * fine[:, None, None] + normal * both[None, :, None]).max(1)
        deck = gaussian_filter1d(earth, cfg["smooth_m"] / 0.25, mode="nearest") + cfg["deck_m"]
        # Level over the road, then ease back to the deck beyond the gate.
        over = float(road[k, 2]) + cfg["deck_m"]
        share = np.clip((abs(fine - at) - half - 0.4) / 8, 0, 1)
        deck = over + (deck - over) * share * share * (3 - 2 * share)
        inside = np.asarray(row["inside_m"], float) - (a + along * at)
        out[name] = dict(a=a, along=along, out=normal * (-1 if inside @ normal > 0 else 1), length=length, at=at, posts=posts, fine=fine, deck=deck, road_z=float(road[k, 2]), row=row)
    return out


def build(plan, cfg, ground, seed=3):
    """Timber for one line."""
    st = Timber(seed)
    rng = st.rng
    a, along, out = plan["a"], plan["along"], plan["out"]
    half, open_half = cfg["width_m"] / 2, cfg["opening_m"] / 2
    at, posts = plan["at"], plan["posts"]

    def level(u):
        return np.interp(u, plan["fine"], plan["deck"])

    def p(u, y, z):
        u, y, z = np.broadcast_arrays(np.asarray(u, float), y, z)
        return np.column_stack([a + along * u.reshape(-1, 1) + out * y.reshape(-1, 1), z.ravel()])

    def earth(u, y):
        return ground(p(u, y, 0)[:, :2])

    up = level(posts)
    eave, ridge = cfg["eave_m"], cfg["ridge_m"]
    for s in (-1, 1):
        y = s * half
        st.log(p(posts, y, earth(posts, y) - 0.9), p(posts, y, up + eave), 0.17)
        for low, w, h in ((-0.19, 0.16, 0.22), (eave - 0.02, 0.17, 0.2)):
            st.box(p(posts[:-1] - 0.12, y, up[:-1] + low), p(posts[1:] + 0.12, y, up[1:] + low), w, h)
        for r in (0.5, 0.95):
            st.log(p(posts[:-1], y, up[:-1] + r), p(posts[1:], y, up[1:] + r), 0.05, sides=6)
        # Knee braces under the roof, and larger ones in the gate.
        for q, sign in ((posts[:-1], 1), (posts[1:], -1)):
            st.box(p(q, y, level(q) + eave - 0.75), p(q + sign * 0.65, y, level(q) + eave - 0.1), 0.1, 0.12)
        for sign in (-1, 1):
            q = at + sign * open_half
            st.box(p(q, y, level(q) - 1.15), p(q - sign * 1.0, y, level(q) - 0.28), 0.14, 0.18)
            st.box(p(q, y, earth(q, y) - 0.5), p(q, y, level(q) - 0.2), 0.34, 0.34, up=[*along, 0])
        st.box(p(at - open_half - 0.3, y, level(at) - 0.36), p(at + open_half + 0.3, y, level(at) - 0.36), 0.24, 0.3)
    # Cross beams, rafters and ridge.
    st.box(p(posts, -half - 0.25, up - 0.3), p(posts, half + 0.25, up - 0.3), 0.16, 0.18)
    st.box(p(posts, -half - 0.05, up + eave), p(posts, half + 0.05, up + eave), 0.16, 0.18)
    st.box(p(posts, 0, up + eave), p(posts, 0, up + ridge), 0.14, 0.14, up=[*along, 0])
    st.box(p(posts[:-1] - 0.3, 0, up[:-1] + ridge - 0.06), p(posts[1:] + 0.3, 0, up[1:] + ridge - 0.06), 0.14, 0.18)
    wide = half + cfg["overhang_m"]
    low = eave - (ridge - eave) * cfg["overhang_m"] / half
    for s in (-1, 1):
        st.box(p(posts, 0, up + ridge + 0.1), p(posts, s * wide, up + low + 0.1), 0.12, 0.14)

    # Deck boards laid across.
    u = np.arange(0.1, plan["length"], 0.27)
    st.box(p(u, -half - rng.uniform(0.15, 0.4, len(u)), level(u) - 0.05), p(u, half + rng.uniform(0.15, 0.4, len(u)), level(u) - 0.05), 0.255, 0.07)

    # Roof boards in overlapping rows, from the eaves to the ridge.
    rowsn = 5
    st.shade = 0.25
    slope = np.array([wide, ridge - low])
    for s in (-1, 1):
        for k in range(rowsn):
            u = np.arange(-0.35 + rng.uniform(0, 0.2), plan["length"] + 0.35, 0.24)
            f0, f1 = k / rowsn - 0.035, min((k + 1) / rowsn + 0.05, 1.01)
            f0 = f0 - rng.uniform(0, 0.03, len(u))
            tilt = np.hypot(*slope)
            lean = np.array([*(out * s * slope[1] / tilt), slope[0] / tilt])
            z = level(np.clip(u, 0, plan["length"]))
            lift = 0.2
            st.box(p(u, s * wide * (1 - f0), z + low + slope[1] * f0 + lift + 0.035), p(u, s * wide * (1 - f1), z + low + slope[1] * f1 + lift), rng.uniform(0.2, 0.235, len(u)), 0.035, up=lean)

    # Upright logs close the outer side below the deck, except in the gate.
    st.shade = 0.55
    u = np.arange(0.1, plan["length"], 0.2)
    u = u[abs(u - at) > open_half + 0.25]
    y = half - 0.02 + rng.normal(0, 0.015, len(u))
    st.log(p(u, y, earth(u, half) - 0.7), p(u, y, level(u) - 0.32 + rng.uniform(-0.05, 0.02, len(u))), rng.uniform(0.105, 0.125, len(u)), sides=7)
    stairs(st, plan, cfg, p, level, earth, half)
    return st


def stairs(st, plan, cfg, p, level, earth, half):
    """One open flight down to the village side."""
    u0 = plan["row"]["stairs_at"] * plan["length"]
    rise, run = cfg["stair_m"]
    top = float(level(u0))
    w = 0.65
    y = -half - 0.2
    n = 1
    while n < 40 and top - rise * n > float(earth(u0, y - run * n)[0]) + 0.05:
        n += 1
    k = np.arange(1, n + 1)
    st.box(p(u0 - w, y - run * (k - 0.5), top - rise * k), p(u0 + w, y - run * (k - 0.5), top - rise * k), run + 0.03, 0.07)
    for s in (-1, 1):
        st.box(p(u0 + s * w * 0.9, y, top - 0.15), p(u0 + s * w * 0.9, y - run * n, top - rise * n - 0.15), 0.09, 0.26)
        q = np.array([n // 2, n])
        st.log(p(u0 + s * w, y - run * q, earth(u0 + s * w, y - run * q) - 0.5), p(u0 + s * w, y - run * q, top - rise * q + 0.95), 0.08, sides=7)
        st.log(p(u0 + s * w, y + 0.1, top + 0.95), p(u0 + s * w, y - run * n, top - rise * n + 0.9), 0.045, sides=6)


def report(plan, cfg, st, ground):
    """The checks that matter for a cart gate and a walkway."""
    a, along, out = plan["a"], plan["along"], plan["out"]
    at, half = plan["at"], cfg["opening_m"] / 2
    u = np.linspace(at - half + 0.2, at + half - 0.2, 21)
    y = np.linspace(-1, 1, 5) * cfg["width_m"] / 2
    floor = ground(a + along * u[:, None, None] + out * y[None, :, None])
    head = float(np.interp(at, plan["fine"], plan["deck"]) - 0.51 - floor.max())
    earth = ground(a + along * plan["fine"][:, None])
    ends = []
    for u0, sign in ((0, -1), (plan["length"], 1)):
        d = np.arange(0, 60, 0.5)
        z = ground(a + along * (u0 + sign * d)[:, None])
        steep = np.flatnonzero((abs(np.gradient(z, d)) > 0.7) | (z < 0))
        ends.append(float(d[steep[0]]) if len(steep) else None)
    return dict(
        length_m=plan["length"],
        opening_m=cfg["opening_m"],
        headroom_m=head,
        deck_grade_pct=float(100 * abs(np.gradient(plan["deck"], plan["fine"])).max()),
        deck_over_ground_m=[float((plan["deck"] - earth).min()), float((plan["deck"] - earth).max())],
        gap_to_water_or_steep_ground_m=ends,
        timber_m3=st.volume,
        ends_m=[a.tolist(), (a + along * plan["length"]).tolist()],
    )
