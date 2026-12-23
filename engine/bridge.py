"""Riverwood's stone bridge: shape, waterway, arch check and stonework.

The game's bridge has three stone arches, solid ends, pointed piers and a humped
deck. This keeps that arrangement and stretches it to the enlarged river. The
width, parapets and stones stay at human size. Distances run along the bridge
from its centre. Levels are metres above the village water.
"""

from __future__ import annotations

import numpy as np


def deck(cfg, x):
    """Road level: a steady climb between a soft start and a rounded crown."""
    half, grade = cfg["opening_m"] / 2, cfg["deck_grade_pct"] / 100
    u = np.linspace(0, half, 4201)
    slope = np.interp(u, [0, cfg["sag_m"], half - cfg["crest_m"], half], [0, grade, grade, 0])
    rise = np.r_[0, np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(u))]
    return cfg["deck_level_m"] + np.interp(half - abs(np.asarray(x, float)), u, rise)


def arches(cfg):
    """Each arch as a circle: centre, span, crown level, circle level and radius."""
    out = []
    for a in cfg["arches"]:
        x, span = a["centre_m"], a["span_m"]
        crown = float(deck(cfg, x)) - cfg["fill_m"] - cfg["ring_m"]
        rise = crown - cfg["springing_m"]
        r = (span**2 / 4 + rise**2) / (2 * rise)
        out.append(dict(x=x, span=span, crown=crown, rise=rise, level=crown - r, r=r))
    return out


def soffit(cfg, x):
    """Underside of the arches. Not a number where the bridge is solid."""
    x = np.asarray(x, float)
    z = np.full(x.shape, np.nan)
    for a in arches(cfg):
        inside = abs(x - a["x"]) < a["span"] / 2
        z[inside] = a["level"] + np.sqrt(a["r"] ** 2 - (x[inside] - a["x"]) ** 2)
    return z


def waterway(cfg, d, ground, stage):
    """Area the river can use under the arches at one water level."""
    top = np.nan_to_num(soffit(cfg, d), nan=-np.inf)
    return float(np.maximum(0, np.minimum(top, stage) - ground).sum() * (d[1] - d[0]))


def strength(cfg, factors):
    """UK arch assessment formula (BA 16/97, 3.10) with stated modifying factors."""
    rows = []
    for a in arches(cfg):
        depth = cfg["ring_m"] + cfg["fill_m"]
        first = min(740 * depth**2 / a["span"] ** 1.3, 70)
        flat = a["span"] / a["rise"]
        if flat > 4 or a["span"] > 18:
            raise ValueError("Arch is outside the range used here")
        rows.append(dict(span_m=a["span"], rise_m=a["rise"], provisional_axle_t=first, allowed_axle_t=first * np.prod(list(factors.values()))))
    return rows


def stone_volume(cfg, d, ground):
    """Masonry, rubble fill and paving above the bed, without foundations."""
    base = np.minimum(ground, deck(cfg, d))
    solid = deck(cfg, d) - base - np.maximum(0, np.nan_to_num(soffit(cfg, d) - base, nan=0))
    width = cfg["clear_width_m"] + 2 * cfg["parapet_m"][0]
    inside = abs(d) <= cfg["opening_m"] / 2
    return float((solid * inside).sum() * (d[1] - d[0]) * width)


class Stones:
    """Collects single stones as small bevelled blocks with their own tint and texture offset."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.xyz, self.normal, self.uv, self.tint, self.tri = [], [], [], [], []
        self.count = 0

    def add(self, corners, out, depth, bevel=0.03, joint=0.012, proud=0.015):
        """Add stones from their front corners (n, 4, 3), in order round the face, and outward normals (n, 3)."""
        c, out = np.asarray(corners, float), np.asarray(out, float)
        n = len(c)
        if not n:
            return
        rng = self.rng
        mid = c.mean(1, keepdims=True)
        arm = c - mid
        size = np.linalg.norm(arm, axis=2, keepdims=True)
        arm /= size
        o = out[:, None]
        edge = mid + arm * np.maximum(size - joint, 0.02)
        push = rng.normal(0, proud, (n, 1, 1)).clip(-2 * proud, 2 * proud)
        face = mid + arm * np.maximum(size - joint - bevel * 1.4 * rng.uniform(0.6, 1.5, (n, 4, 1)), 0.015)
        face = face + o * (push + rng.normal(0, proud / 3, (n, 4, 1)))
        lip = edge + o * (push - bevel)
        back = edge - o * depth
        across = c[:, 1] - c[:, 0]
        wide = np.linalg.norm(across, axis=1, keepdims=True)
        across = across / np.maximum(wide, 1e-6)
        up = np.cross(out, across)
        shift = rng.uniform(0, 50, (n, 1, 2))

        def flat(p):
            return np.stack([((p - mid) * across[:, None]).sum(2), ((p - mid) * up[:, None]).sum(2)], 2) + shift

        verts, norms, uvs, tris = [face], [np.repeat(o, 4, 1)], [flat(face)], [[0, 1, 2], [0, 2, 3]]
        for k in range(4):
            m = (k + 1) % 4
            quad = np.stack([lip[:, k], lip[:, m], back[:, m], back[:, k]], 1)
            along = lip[:, m] - lip[:, k]
            side = np.cross(along, out)
            side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
            side *= np.sign((side * (lip[:, k] - mid[:, 0])).sum(1, keepdims=True))
            verts.append(quad)
            norms.append(np.repeat(side[:, None], 4, 1))
            run = np.linalg.norm(along, axis=1)
            zero, deep = np.zeros(n), np.full(n, depth)
            uvs.append(np.stack([np.stack([zero, run, run, zero], 1), np.stack([zero, zero, deep, deep], 1)], 2) + shift)
            b = 4 + 4 * k
            tris += [[b, b + 1, b + 2], [b, b + 2, b + 3], [k, m, b + 1], [k, b + 1, b]]
        verts, norms, uvs = (np.concatenate(v, 1) for v in (verts, norms, uvs))
        tris = np.asarray(tris)
        start = self.count + 20 * np.arange(n)[:, None, None]
        self.xyz.append(verts.reshape(-1, 3))
        self.normal.append(norms.reshape(-1, 3))
        self.uv.append(uvs.reshape(-1, 2))
        self.tint.append(np.repeat(np.column_stack([rng.normal(0.5, 0.17, n).clip(0, 1), rng.uniform(0, 1, n), rng.uniform(0, 1, n)]), 20, 0))
        self.tri.append((start + tris[None]).reshape(-1, 3))
        self.count += 20 * n

    def solid(self, corners, out):
        """Add plain quads behind the stones, where mortar shows."""
        c, out = np.asarray(corners, float), np.asarray(out, float)
        n = len(c)
        self.xyz.append(c.reshape(-1, 3))
        self.normal.append(np.repeat(out[:, None], 4, 1).reshape(-1, 3))
        side = np.cross(np.where(abs(out[:, 2:3]) > 0.9, [1.0, 0, 0], [0, 0, 1.0]), out)
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        up = np.cross(out, side)
        self.uv.append(np.stack([(c * side[:, None]).sum(2), (c * up[:, None]).sum(2)], 2).reshape(-1, 2))
        self.tint.append(np.tile([0.4, 0.5, 0.7], (4 * n, 1)))
        self.tri.append((self.count + 4 * np.arange(n)[:, None, None] + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3))
        self.count += 4 * n

    def mesh(self):
        xyz, normal, tri = np.vstack(self.xyz), np.vstack(self.normal), np.vstack(self.tri)
        a, b, c = (xyz[tri[:, k]] for k in range(3))
        turned = (np.cross(b - a, c - a) * normal[tri].mean(1)).sum(1) < 0
        tri[turned] = tri[turned][:, ::-1]
        return dict(xyz=xyz, normal=normal, uv=np.vstack(self.uv), tint=np.vstack(self.tint), tri=tri)


def rows(rng, low, high, height):
    """Course levels with small variation."""
    z = [low]
    while z[-1] < high - 0.6 * height:
        z.append(z[-1] + height * rng.uniform(0.82, 1.2))
    z[-1] = high
    return np.array(z)


def cuts(rng, length, size):
    """Joints along one course."""
    if length < 1.2 * size:
        return np.array([0, length])
    x = [0.0, size * rng.uniform(0.4, 1.0)]
    while x[-1] < length - 0.75 * size:
        x.append(x[-1] + size * rng.uniform(0.7, 1.4))
    x[-1] = length
    return np.array(x)


def wall(stones, line, out, low, high, size, keep=None, depth=0.35):
    """Stones on one upright face along a straight line. `low` and `high` give levels by distance."""
    a, b = np.asarray(line, float)
    length = np.linalg.norm(b - a)
    along = (b - a) / length
    u = np.linspace(0, length, max(int(length / 0.5), 1) + 1)
    lo, hi = low(u), high(u)
    faces = []
    z = rows(stones.rng, float(lo.min()), float(hi.max()), size[1])
    for z0, z1 in zip(z, z[1:]):
        x = cuts(stones.rng, length, size[0])
        for x0, x1 in zip(x, x[1:]):
            top = np.minimum(z1, np.interp([x0, x1], u, hi))
            bed = np.maximum(z0, np.interp([x0, x1], u, lo))
            if (top - bed).max() < 0.04 or (top < bed).any() or (keep and not keep(x0, x1, z0, z1)):
                continue
            p, q = a + along * x0, a + along * x1
            faces.append([[*p, bed[0]], [*q, bed[1]], [*q, top[1]], [*p, top[0]]])
    n = np.tile([*out, 0.0], (len(faces), 1))
    if faces:
        stones.add(faces, n, depth)


def build(cfg, ground, seed=11):
    """All stonework in bridge coordinates: x along, y across, z up. `ground(x, y)` gives the bed."""
    st = Stones(seed)
    rng = st.rng
    half = cfg["opening_m"] / 2
    thick, tall = cfg["parapet_m"]
    side = cfg["clear_width_m"] / 2 + thick
    size = cfg["stone_m"]
    ring = arches(cfg)
    foot = cfg["footing_m"]

    def road(x):
        return deck(cfg, x)

    # Mortar core, set just behind the stones, in thin upright slices.
    cut = sorted({-half, half, *np.linspace(-half, half, 337), *[a["x"] + s * a["span"] / 2 for a in ring for s in (-1, 1)]})
    x0, x1 = np.array(cut[:-1]), np.array(cut[1:])
    mid = (x0 + x1) / 2
    under = np.isfinite(soffit(cfg, mid))
    bed = np.minimum(ground(mid, 0 * mid - side), ground(mid, 0 * mid + side)) - foot
    lift = 0.03

    def low_at(x):
        z = bed.copy()
        for a in ring:
            t = abs(mid - a["x"]) < a["span"] / 2
            z[t] = a["level"] + np.sqrt(np.maximum((a["r"] + lift) ** 2 - (x[t] - a["x"]) ** 2, 0))
        return z

    l0, l1, h0, h1 = low_at(x0), low_at(x1), road(x0) - lift, road(x1) - lift
    for s in (-1, 1):
        y = np.full(len(mid), s * (side - lift))
        st.solid(np.stack([np.column_stack(v) for v in ((x0, y, l0), (x1, y, l1), (x1, y, h1), (x0, y, h0))], 1), np.tile([0, s, 0.0], (len(mid), 1)))
    w = np.full(len(mid), side - lift)
    st.solid(np.stack([np.column_stack(v) for v in ((x0, -w, h0), (x1, -w, h1), (x1, w, h1), (x0, w, h0))], 1), np.tile([0, 0, 1.0], (len(mid), 1)))
    a0, a1, b0, b1, c = x0[under], x1[under], l0[under], l1[under], w[under]
    st.solid(np.stack([np.column_stack(v) for v in ((a0, -c, b0), (a1, -c, b1), (a1, c, b1), (a0, c, b0))], 1), np.tile([0, 0, -1.0], (under.sum(), 1)))

    # Coursed faces above and between the arches.
    def free(p0, p1, z0, z1):
        for a in ring:
            r = np.hypot(np.array([p0, p1, p1, p0]) - half - a["x"], np.array([z0, z0, z1, z1]) - a["level"])
            inside = np.array([z0, z0, z1, z1]) >= cfg["springing_m"] - 0.02
            if ((r < a["r"] + cfg["ring_m"] - 0.02) & inside).all():
                return False
            if abs((p0 + p1) / 2 - half - a["x"]) < a["span"] / 2 and z0 < cfg["springing_m"]:
                return False
        return True

    spans = sorted([-half, half] + [a["x"] + s * a["span"] / 2 for a in ring for s in (-1, 1)])
    for s in (-1, 1):
        wall(st, [[-half, s * side], [half, s * side]], [0, s], lambda u: 0 * u + cfg["springing_m"], lambda u: road(u - half), size, free)
        # Solid ends below the springing.
        for p, q in ((spans[0], spans[1]), (spans[-2], spans[-1])):
            wall(st, [[p, s * side], [q, s * side]], [0, s], lambda u, p=p: np.minimum(ground(p + u, 0 * u + s * side) - foot, cfg["springing_m"]), lambda u: 0 * u + cfg["springing_m"], size)

    # Arch rings: stones cut to the curve, laid across the whole width.
    for a in ring:
        end = np.arcsin(a["span"] / 2 / a["r"])
        n = int(round(2 * end * a["r"] / cfg["voussoir_m"])) | 1
        t = np.linspace(-end, end, n + 1)
        for i in range(n):
            y = np.r_[0, cuts(rng, 2 * side, 0.9)[1:]] - side
            p = [np.array([a["x"] + a["r"] * np.sin(q), a["level"] + a["r"] * np.cos(q)]) for q in t[i : i + 2]]
            m = t[i : i + 2].mean()
            quads = [[[p[0][0], u, p[0][1]], [p[1][0], u, p[1][1]], [p[1][0], v, p[1][1]], [p[0][0], v, p[0][1]]] for u, v in zip(y, y[1:])]
            st.add(quads, np.tile([-np.sin(m), 0, -np.cos(m)], (len(quads), 1)), 0.3)
            far = [np.array([a["x"] + (a["r"] + cfg["ring_m"]) * np.sin(q), a["level"] + (a["r"] + cfg["ring_m"]) * np.cos(q)]) for q in t[i : i + 2]]
            for s in (-1, 1):
                f = s * (side + 0.07)
                st.add([[[p[0][0], f, p[0][1]], [p[1][0], f, p[1][1]], [far[1][0], f, far[1][1]], [far[0][0], f, far[0][1]]]], [[0, s, 0]], 0.4)

    # Piers: pointed on both sides so ice and logs slide past.
    nose, cap = cfg["cutwater_m"]
    for p, q in zip(spans[2:-2:2], spans[3:-2:2]):
        m, base = (p + q) / 2, float(ground(np.linspace(p, q, 5), np.zeros(5)).min()) - foot
        for u, o in ((p, -1), (q, 1)):
            wall(st, [[u, -side], [u, side]], [o, 0], lambda v: 0 * v + base, lambda v: 0 * v + cfg["springing_m"], size)
        for s in (-1, 1):
            tip = [m, s * (side + nose)]
            for u, o in ((p, -1), (q, 1)):
                normal = np.array([o * nose, s * (q - p) / 2]) / np.hypot(nose, (q - p) / 2)
                wall(st, [[u, s * side], tip], normal, lambda v: 0 * v + base, lambda v: 0 * v + cap, size)
                # Sloping stone cap back to the wall.
                peak = [m, s * side, cap + 0.9 * nose]
                corner = np.array([[u, s * side, cap], [*tip, cap], peak])
                up = np.cross(corner[1] - corner[0], corner[2] - corner[0])
                up *= np.sign(up[2]) / np.linalg.norm(up)
                steps = np.linspace(0, 1, 5)
                quads = []
                for g, h in zip(steps, steps[1:]):
                    l, r = (corner[k][None] + (corner[2] - corner[k])[None] * np.array([[g], [h]]) for k in (0, 1))
                    quads.append([l[0], r[0], r[1], l[1] + (r[1] - l[1]) * 1e-3])
                st.add(quads, np.tile(up, (4, 1)), 0.4)

    # Solid ends under the outer arches.
    for u, o in ((spans[1], 1), (spans[-2], -1)):
        wall(st, [[u, -side], [u, side]], [o, 0], lambda v, u=u: ground(0 * v + u, v - side) - foot, lambda v: 0 * v + cfg["springing_m"], size)

    # Low walls each side of the road, with flat coping stones.
    x = np.linspace(-half, half, 57)
    for s in (-1, 1):
        # Mortar behind both faces, so no daylight shows through the joints.
        for y, o in ((s * (side - lift), s), (s * (side - thick + lift), -s)):
            p, q, w0 = x[:-1], x[1:], np.full(56, y)
            st.solid(np.stack([np.column_stack(v) for v in ((p, w0, road(p) - 0.1), (q, w0, road(q) - 0.1), (q, w0, road(q) + tall + 0.1), (p, w0, road(p) + tall + 0.1))], 1), np.tile([0, o, 0.0], (56, 1)))
        for y, o in ((s * side, s), (s * (side - thick), -s)):
            wall(st, [[-half, y], [half, y]], [0, o], lambda u: road(u - half) - 0.02, lambda u: road(u - half) + tall, size, depth=thick / 2)
        joints = cuts(rng, 2 * half, 1.1) - half
        for p, q in zip(joints, joints[1:]):
            z0, z1 = road(p) + tall + 0.16, road(q) + tall + 0.16
            y0, y1 = s * (side + 0.07), s * (side - thick - 0.07)
            st.add([[[p, y0, z0], [q, y0, z1], [q, y1, z1], [p, y1, z0]]], [[0, 0, 1]], 0.16)
        # End posts, as on the game's bridge.
        for e in (-1, 1):
            pillar(st, e * (half - 0.45), s * (side - thick / 2), 1.05, float(ground(e * half, s * side)) - 0.5, float(road(half)) + tall + 0.45, size)

    paving(st, x, road, cfg["clear_width_m"] / 2, rng)
    return st


def pillar(st, x, y, width, low, high, size):
    h = width / 2
    for a, b, o in (((-h, -h), (h, -h), (0, -1)), ((h, -h), (h, h), (1, 0)), ((h, h), (-h, h), (0, 1)), ((-h, h), (-h, -h), (-1, 0))):
        wall(st, [[x + a[0], y + a[1]], [x + b[0], y + b[1]]], o, lambda u: 0 * u + low, lambda u: 0 * u + high, size)
    c = h + 0.08
    st.add([[[x - c, y - c, high + 0.18], [x + c, y - c, high + 0.18], [x + c, y + c, high + 0.18], [x - c, y + c, high + 0.18]]], [[0, 0, 1]], 0.18)


def paving(st, x, road, half, rng):
    """Worn setts laid across the deck."""
    quads = []
    at, end = x[0], x[-1]
    while at < end:
        nxt = min(at + rng.uniform(0.28, 0.42), end)
        y = cuts(rng, 2 * half, 0.5) - half
        z = [float(road(at)), float(road(nxt))]
        quads += [[[at, a, z[0]], [nxt, a, z[1]], [nxt, b, z[1]], [at, b, z[0]]] for a, b in zip(y, y[1:])]
        at = nxt
    st.add(quads, np.tile([0, 0, 1.0], (len(quads), 1)), 0.15, bevel=0.035, joint=0.015, proud=0.01)


def wings(st, cfg, ground):
    """Splayed walls that hold the road bank back from the river at all four corners."""
    size, thick = cfg["stone_m"], 0.7
    side = cfg["clear_width_m"] / 2 + cfg["parapet_m"][0]
    first, reach, spread, top0, top1 = cfg["wing_m"]
    for e in (-1, 1):
        for s in (-1, 1):
            a = np.array([e * first, s * side])
            b = a + [e * reach, s * spread]
            length = np.hypot(reach, spread)
            along = (b - a) / length
            out = np.array([-e * spread, s * reach]) / length  # towards the river
            u = np.linspace(0, length, 25)
            line = a + along * u[:, None]
            bed = np.minimum(ground(*line.T), ground(*(line + out * 0.4).T)) - cfg["footing_m"]
            low, high = lambda v, bed=bed, u=u: np.interp(v, u, bed), lambda v: np.interp(v, [0, length], [top0, top1])
            wall(st, [a, b], out, low, high, size)
            wall(st, [a - out * thick, b - out * thick], -out, low, high, size)
            wall(st, [b, b - out * thick], along, lambda v, z=bed[-1]: 0 * v + z, lambda v: 0 * v + top1, size)
            joints = cuts(st.rng, length, 1.0)
            quads = []
            for p, q in zip(joints, joints[1:]):
                f = [a + along * p + out * 0.08, a + along * q + out * 0.08, a + along * q - out * (thick + 0.08), a + along * p - out * (thick + 0.08)]
                z = high(np.array([p, q, q, p])) + 0.15
                quads.append([[*v, w] for v, w in zip(f, z)])
            st.add(quads, np.tile([0, 0, 1.0], (len(quads), 1)), 0.2)


def culvert(cfg, ground, seed=5):
    """Two stone headwalls for the drain under the road. Points are metres east and north."""
    st = Stones(seed)
    a, b = np.array(cfg["inlet_m"], float), np.array(cfg["outlet_m"], float)
    way = (b[:2] - a[:2]) / np.linalg.norm(b[:2] - a[:2])
    w, h = cfg["opening_m"]
    for p, out in ((a, -way), (b, way)):
        cross = np.array([-out[1], out[0]])
        half = cfg["headwall_m"][0] / 2
        l, r = p[:2] - cross * half, p[:2] + cross * half
        low = float(ground(np.array([p[:2], l, r])).min()) - 0.4
        top = p[2] + h + cfg["headwall_m"][1]

        def keep(x0, x1, z0, z1, floor=p[2]):
            return not (x1 > half - w / 2 + 0.02 and x0 < half + w / 2 - 0.02 and z1 > floor + 0.02 and z0 < floor + h - 0.02)

        # Stones either side of the opening, then a lintel and the courses above it.
        q0, q1 = p[:2] - cross * w / 2, p[:2] + cross * w / 2
        level = lambda z: lambda v: 0 * v + z
        size = [0.5, 0.3]
        for m, n in ((l, q0), (q1, r)):
            wall(st, [m, n], out, level(low), level(p[2] + h), size, depth=0.6)
        wall(st, [q0, q1], out, level(low), level(p[2]), size, depth=0.6)
        st.add([[[*(p[:2] - cross * (w / 2 + 0.3)), p[2] + h], [*(p[:2] + cross * (w / 2 + 0.3)), p[2] + h], [*(p[:2] + cross * (w / 2 + 0.3)), p[2] + h + 0.28], [*(p[:2] - cross * (w / 2 + 0.3)), p[2] + h + 0.28]]], [[*out, 0]], 0.6, proud=0.03)
        for m, n in ((l, p[:2] - cross * (w / 2 + 0.3)), (p[:2] + cross * (w / 2 + 0.3), r)):
            wall(st, [m, n], out, level(p[2] + h), level(p[2] + h + 0.28), size, depth=0.6)
        if top > p[2] + h + 0.3:
            wall(st, [l, r], out, level(p[2] + h + 0.28), level(top), size, depth=0.6)
        # The sides and top run back into the bank.
        deep = cfg["headwall_m"][2]
        for m, o in ((l, -cross), (r, cross)):
            wall(st, [m, m - out * deep], o, level(low), level(top), size, depth=0.3)
        c = [l + out * 0.06 - cross * 0.06, r + out * 0.06 + cross * 0.06, r - out * deep + cross * 0.06, l - out * deep - cross * 0.06]
        st.add([[[*v, top + 0.12] for v in c]], [[0, 0, 1]], 0.14)
        # Dark passage behind the opening.
        back = [q - out * 1.6 for q in (q0, q1)]
        z0, z1 = p[2], p[2] + h
        st.solid(
            [
                [[*q0, z0], [*back[0], z0], [*back[0], z1], [*q0, z1]],
                [[*q1, z0], [*back[1], z0], [*back[1], z1], [*q1, z1]],
                [[*back[0], z0], [*back[1], z0], [*back[1], z1], [*back[0], z1]],
                [[*q0, z1], [*q1, z1], [*back[1], z1], [*back[0], z1]],
                [[*q0, z0], [*q1, z0], [*back[1], z0], [*back[0], z0]],
            ],
            [[*cross, 0], [*-cross, 0], [*out, 0], [0, 0, -1], [0, 0, 1]],
        )
    return st


def culvert_flow(cfg, catchment_m2, rain_mm_h, runoff):
    """Storm flow against what the half-blocked stone drain can carry (Manning)."""
    a, b = np.array(cfg["inlet_m"], float), np.array(cfg["outlet_m"], float)
    length = float(np.linalg.norm(b[:2] - a[:2]))
    fall = float((a[2] - b[2]) / length)
    w, h = cfg["opening_m"]
    h = h * (1 - cfg["blockage"])
    area = w * h
    carry = area * (area / (w + 2 * h)) ** (2 / 3) * fall**0.5 / cfg["manning_n"]
    return dict(length_m=length, fall_pct=100 * fall, storm_ls=rain_mm_h / 3600 * runoff * catchment_m2, capacity_ls=1000 * carry, storm_hour_m3=rain_mm_h / 1000 * runoff * catchment_m2)
