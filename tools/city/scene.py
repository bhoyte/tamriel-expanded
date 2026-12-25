"""Run in factory Blender. Each WR object has a door on local -Y. No game meshes."""

import bpy, math as m, json, numpy as np
from pathlib import Path
from mathutils import Vector

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nordic import details

root = Path(__file__).resolve().parents[2]
out = root / "pipeline/urban/whiterun-terrain"
D = json.loads((out / "city.json").read_text(encoding="utf8"))
s = D["scale"]
land = json.loads((out / "landscape.json").read_text(encoding="utf8"))
H = np.load(out / "grade.npy")
Z = 77.44 * s


def xyz(p, z):
    return ((p[0] - 477) * s, (p[1] - 144) * s, z - Z)


def terrain(p):
    return float(H[min(1419, max(0, round(859 - p[1]))), min(1499, max(0, round(240 + p[0])))])


def seg(ps):
    return zip(ps, ps[1:])


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
mats = {}
for name, rgb in dict(
    Earth="8b7951",
    Stone="998e7a",
    Ashlar="b5a993",
    Timber="5e3926",
    Plaster="c8ae82",
    Roof="ac7e43",
    Slate="47565c",
    Gold="d9a549",
    Clay="a05336",
    Water="357883",
    Foliage="405938",
    Birch="b4903d",
    Bloom="e39d9b",
    Road="bc9e71",
    Glass="3d4949",
    Cream="ead2a2",
    Pasture="8a944d",
).items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = tuple((n / 255) ** 2.2 for n in bytes.fromhex(rgb)) + (1,)
    mats[name] = mat
groups = {}


def emit(name, group, o=(0, 0, 0), a=0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v, [], faces)
    names = list(dict.fromkeys(cols))
    for c in names:
        mesh.materials.append(mats[c])
    mesh.polygons.foreach_set("material_index", np.array([names.index(c) for c in cols], dtype=np.int32))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if group not in groups:
        groups[group] = bpy.data.collections.new(group)
        scene.collection.children.link(groups[group])
    groups[group].objects.link(obj)
    obj.location = o
    obj.rotation_euler.z = a
    v.clear()
    faces.clear()
    cols.clear()
    return obj


v = []
faces = []
cols = []


def solid(nodes, fs, c):
    n = len(v)
    v.extend(nodes)
    for f in fs:
        faces.append(tuple(n + i for i in f))
        cols.append(c)


CUBE = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def box(x, y, z, w, d, h, c, a=0, rise=0):
    co, si = m.cos(a), m.sin(a)
    solid(
        [
            (x + co * i * w - si * j * d, y + si * i * w + co * j * d, z + h * k + rise * i)
            for k in [0, 1]
            for i, j in [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
        ],
        CUBE,
        c,
    )


def spire(x, y, z, r, t, h, c, n=10):
    ring = [(m.cos(i * 2 * m.pi / n), m.sin(i * 2 * m.pi / n)) for i in range(n)]
    solid(
        [(x + u * radius, y + j * radius, z + k) for radius, k in [(r, 0), (t, h)] for u, j in ring],
        [list(reversed(range(n))), list(range(n, 2 * n))]
        + [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)],
        c,
    )


def roof(x, y, z, w, d, h, c, curved=False):
    # Traverse sections along the ridge, including the upturned keel on the mead hall.
    flip = d > w
    l, t = max(w, d), min(w, d)
    prev = None
    for a in [-0.5, -0.37, 0, 0.37, 0.5] if curved else [-0.5, 0.5]:
        r = t * 0.5 * (1 - 2.25 * a * a if curved else 1)
        section = [
            (x + (-j if flip else a * l), y + (a * l if flip else j), z + k)
            for j, k in [(-r, 0), (r, 0), (0, h * (1 + a * a * 1.4 if curved else 1))]
        ]
        if prev:
            solid(prev + section, [[0, 2, 1], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]], c)
        prev = section
    if not curved:
        box(x, y, z + h - 0.12, l + 0.55, 0.22, 0.27, "Timber", m.pi / 2 if flip else 0)


def road(p, q, w, kind, c):
    x, y, z = p
    dx, dy, dz = Vector(q) - Vector(p)
    L = m.hypot(dx, dy)
    if L < 0.01:
        return
    a = m.atan2(dy, dx)
    steps = kind == "steps" and abs(dz) > 0.17
    n = m.ceil(abs(dz) / 0.17) if steps else 1
    for i in range(n):
        f = (i + 0.5) / n
        box(
            x + dx * f,
            y + dy * f,
            z + dz * f - 0.36 + (0.5 * abs(dz) / n if steps else 0),
            L / n + (0.015 if steps else 0.08),
            w,
            0.38,
            c,
            a,
            0 if steps else dz / n,
        )
    if kind == "bridge":
        for i in (-1, 1):
            box(
                x + dx * 0.5 - i * m.sin(a) * w * 0.48,
                y + dy * 0.5 + i * m.cos(a) * w * 0.48,
                z + dz * 0.5,
                L,
                0.35,
                0.9,
                "Ashlar",
                a,
                dz,
            )


bluff = np.load(out / "bluff.npy")


def arch(x, y, z, length, width, height, angle, slope=0):
    # A barrel opening extruded across the roadway. The intrados follows a
    # half ellipse. The outer masonry follows the actual incline above it.
    co, si = m.cos(angle), m.sin(angle)

    def world(u, v, h):
        return (x + co * u - si * v, y + si * u + co * v, z + u * slope + h)

    thickness = min(1.55, length * 0.17)
    radius = (length - thickness) / 2
    rise = min(radius * 1.18, height * 0.7)
    for edge in [-1, 1]:
        u = edge * length / 2
        box(
            x + co * u,
            y + si * u,
            z - height + u * slope,
            thickness,
            width,
            height,
            "Stone",
            angle,
            thickness * slope,
        )
        if height > 6:
            box(
                x + co * u,
                y + si * u,
                z - rise - 0.8 + u * slope,
                thickness + 0.35,
                width + 0.45,
                0.42,
                "Ashlar",
                angle,
            )
    for j in range(12):
        a, b = [m.pi * (1 - k / 12) for k in (j, j + 1)]
        span = [(radius * m.cos(t), -0.48 - rise * (1 - m.sin(t))) for t in (a, b)]
        solid(
            [
                world(u, v, h)
                for top in [False, True]
                for (u, base), v in [
                    (span[0], -width / 2),
                    (span[1], -width / 2),
                    (span[1], width / 2),
                    (span[0], width / 2),
                ]
                for h in [0 if top else base]
            ],
            CUBE,
            "Stone",
        )
        # Radial voussoirs on the exposed sides.
        for side in [-1, 1]:
            solid(
                [
                    world(
                        radius * m.cos(t), side * (width * 0.5 + 0.04), -0.48 - rise * (1 - m.sin(t)) + h
                    )
                    for h in [0, 0.38]
                    for t in ([a, b] if h == 0 else [b, a])
                ],
                [[0, 1, 2, 3] if side < 0 else [3, 2, 1, 0]],
                "Ashlar" if j % 2 else "Stone",
            )


def civil():
    for index, b in enumerate(D["viaducts"]):
        name, k, w, p, q = D["streets"][b["edge"]]
        a = m.atan2(q[1] - p[1], q[0] - p[0])
        slope = (q[2] - p[2]) / m.dist(p[:2], q[:2])
        count = b["bays"]
        run = b["length"] / count
        for i in range(count):
            t = b["start"] + (b["end"] - b["start"]) * (i + 0.5) / count
            u = [j + (l - j) * t for j, l in zip(p, q)]
            x, y, z = xyz(u, u[2] * s)
            # Leave space below the retractable timber leaf of the drawbridge.
            if name == "Western ascent" and abs(u[0] - 115.6) < 2 and abs(u[1] - 257) < 8:
                box(x, y, z - 0.77, run + 0.12, w, 0.43, "Timber", a, slope * run)
                continue
            level = min(
                terrain(
                    (
                        u[0] + (dx * m.cos(a) - dy * m.sin(a)) / s,
                        u[1] + (dy * m.cos(a) + dx * m.sin(a)) / s,
                    )
                )
                for dx in (-run / 2, 0, run / 2)
                for dy in (-w / 2, 0, w / 2)
            )
            depth = max(2, b["depth"] + 1.5, u[2] * s - level + abs(run * slope / 2) + 2)
            if b["kind"] == "causeway" or run < 3:
                box(x, y, z - depth, run + 0.06, w * 0.94, depth - 0.3, "Stone", a, run * slope)
            else:
                arch(x, y, z - 0.28, run, w * 0.94, depth, a, slope)
                if depth > 17:
                    arch(x, y, z - 11, run, w, depth - 10, a, slope)
        if v:
            obj = emit("Pier run %03d " % index + name, "4B | Masonry")
            obj["deck_edge"] = b["edge"]
            obj["maximum_gap_m"] = b["depth"]


def foundations(b):
    w, d = b["w"], b["d"]
    fit = b["foundation"]
    depth = max(1.25, fit["fill"] + 0.65)
    if fit["method"] == "vaulted undercroft":
        count = max(1, round(w / 5))
        for j in range(count):
            arch((j + 0.5) * w / count - w * 0.5, 0, -0.25, w / count, d - 0.42, depth, 0)
        box(0, 0, -0.32, w, d, 0.43, "Ashlar")
    else:
        box(0, 0, -depth, w, d, depth + 0.1, "Stone")
    if fit["cut"] > 2.8:
        # Retain the uphill edge only, with an opening at the threshold.
        a = m.radians(b["yaw"])
        for side in [-1, 1]:
            for j in range(round(d / 2)):
                x = side * (w / 2 + 0.18)
                y = d * ((j + 0.5) / round(d / 2) - 0.5)
                X = b["xy"][0] + (x * m.cos(a) - y * m.sin(a)) / s
                Y = b["xy"][1] + (x * m.sin(a) + y * m.cos(a)) / s
                h = float(bluff[859 - round(Y), 240 + round(X)]) - b["z"]
                if h > 1.15:
                    box(x, y, -0.6, 0.32, d / round(d / 2) + 0.03, h + 0.85, "Stone")
    steps = fit["steps"]
    L = b["run"] - 0.3 * steps
    bottom = -steps * 0.17
    box(0, -d / 2 - 0.30 * steps - L / 2, bottom - 0.32, 1.55, L, 0.35, "Ashlar")
    for i in range(steps):
        box(0, -d / 2 - (i + 0.5) * 0.30, bottom - 0.34, 1.55, 0.30, (steps - i) * 0.17 + 0.34, "Ashlar")


def house(b):
    w, d, h = b["w"], b["d"], b["eaves"]
    u = b["use"]
    n = b["num"]
    c = (
        "Slate"
        if u in ("temple", "watch", "chapel", "bakehouse", "granary", "cistern")
        else "Clay"
        if b.get("mixed")
        else "Roof"
    )
    foundations(b)
    if n in (18, 19, 26):
        details(b, box, spire, roof)
    elif u == "windmill":
        spire(0, 0, 0, 4.8, 3, h, "Plaster")
        spire(0, 0, h, 3.65, 0.2, 4, "Slate")
        for j in range(4):
            a = j * m.pi / 2 + 0.47
            start = len(v)
            box(3.7, 0, 0, 7.4, 0.32, 0.27, "Timber")
            box(4.8, 0.7, 0, 4.8, 1.08, 0.12, "Cream")
            for k in range(start, len(v)):
                x, y, z = v[k]
                v[k] = (x * m.cos(a) - y * m.sin(a), -4.95 + z, 11.6 + x * m.sin(a) + y * m.cos(a))
    elif u in ("shrine", "forge"):
        spire(0, 0, 0, w * 0.44, w * 0.31, 1.8, "Ashlar")
        spire(
            0, 0, 1.8, w * 0.25, w * 0.14, 1 if u == "forge" else 4, "Clay" if u == "forge" else "Gold"
        )
    elif u in ("collection court", "stock pens", "timber yard"):
        box(0, d * 0.27, 0, w, d * 0.4, 3, "Timber")
        roof(0, d * 0.27, 3, w, d * 0.4, 2, c)
        for j in (-1, 1):
            box(j * w * 0.48, 0, 0, 0.24, d, 1.7, "Timber")
    else:
        box(0, 0, 0, w, d, h, "Stone" if n in [15, 25, 26] or u == "cistern" else "Plaster")
        for j in (-1, 1):
            for i in (-1, 1):
                box(i * (w * 0.5 - 0.16), j * d * 0.5, 0, 0.34, 0.35, h, "Timber")
            for i in range(b["f"]):
                z = i * 3
                box(0, j * d * 0.5, z + 0.36, w, 0.25, 0.28, "Timber")
                for k in [-0.29, 0.29]:
                    box(k * w, j * d * 0.5, z + 1.33, 1.05, 0.26, 1.2, "Glass")
                    box(k * w, j * d * 0.5, z + 1.33, 0.1, 0.29, 1.2, "Timber")
        roof(0, 0, h, w + 0.65, d + 0.65, b["ridge"] - h, c, n == 18)
        if n in (15, 25):
            spire(w * 0.24, d * 0.21, 0, w * 0.18, w * 0.18, h + 6, "Ashlar")
            spire(w * 0.24, d * 0.21, h + 6, w * 0.21, 0.25, 7, "Slate")
        if u == "bakehouse" or u == "house" or b.get("mixed"):
            box(w * 0.21, d * 0.23, h, 0.85, 0.8, min(w, d) * 0.44, "Stone")
        if b.get("mixed"):
            box(0, -d / 2 - 0.5, 2.32, w * 0.62, 1.12, 0.19, "Gold")
    if u not in ("shrine", "forge", "collection court", "stock pens", "timber yard"):
        box(0, -d * 0.5 - 0.08, 0, 1.45, 0.28, 2.3, "Timber")
        box(0, -d * 0.5 - 0.23, 0, 1.08, 0.08, 2.1, "Glass")

    obj = emit(
        b["id"] + " " + b["title"], str(b["phase"]) + " | " + b["ward"], b["xyz"], m.radians(b["yaw"])
    )
    for k in (
        "id",
        "title",
        "street",
        "ward",
        "use",
        "node",
        "homes",
        "residents",
        "capacity",
        "delta",
        "entrance",
        "ue_cm",
        "ue_yaw",
    ):
        obj[k] = b[k]
    for k, value in b["foundation"].items():
        obj["pad_" + k] = value
    for k in ("water", "bread", "waste"):
        obj[k] = b[k]["id"]
    return obj


def setup():
    # Preserve every survey sample, including the approaches in the lower valley.
    xs = range(H.shape[1])
    ys = range(H.shape[0])
    # Tiled grid with consistent joins and outward normals.
    for j in range(0, len(ys) - 1, 180):
        band = ys[j : j + 181]
        n = len(xs)
        v.extend(xyz((x - 240, 859 - y), float(H[y, x])) for y in band for x in xs)
        for y in range(len(band) - 1):
            for x in range(n - 1):
                a = y * n + x
                faces.append((a, a + n, a + n + 1, a + 1))
                cols.append("Earth")
        emit("Bluff " + str(j), "1 | Terrain")
    for name, w, ps in D["water"]:
        for p, q in seg(ps):
            road(xyz(p, p[2] * s), xyz(q, q[2] * s), w, "water", "Water")
        emit(name, "2 | Water")
    for i, wall in enumerate(D["walls"]):
        for p, q in seg(wall["ps"]):
            x, y, z = xyz(p, p[2])
            u, t, l = xyz(q, q[2])
            a = m.atan2(t - y, u - x)
            L = m.hypot(t - y, u - x)
            box(
                (x + u) * 0.5,
                (y + t) * 0.5,
                min(z, l) - 2,
                L + 0.22,
                wall["w"],
                abs(l - z) + wall["h"] + 2,
                "Stone",
                a,
            )
            box(
                (x + u) * 0.5,
                (y + t) * 0.5,
                max(z, l) + wall["h"],
                L + 0.25,
                wall["w"] + 0.24,
                0.4,
                "Ashlar",
                a,
            )
        emit(wall["name"] + " " + str(i), "3 | Walls")
    for i, (name, k, w, p, q) in enumerate(D["streets"]):
        road(xyz(p, p[2] * s), xyz(q, q[2] * s), w, k, "Ashlar" if k in ("steps", "bridge") else "Road")
        if v:
            emit("%03d " % i + name, "4 | Roads")
    civil()
    for i, b in enumerate(D["crossings"]):
        x, y, z = xyz(b["xy"], b["z"])
        a = b["angle"]
        L = b["length"]
        w = b["w"]
        _, _, _, p, q = D["streets"][b["edge"]]
        slope = (q[2] - p[2]) / m.dist(p[:2], q[:2])
        for j in (-1, 1):
            box(
                x - j * m.sin(a) * w * 0.5,
                y + j * m.cos(a) * w * 0.5,
                z - 0.6,
                L,
                0.32,
                1.45,
                "Timber",
                a,
                L * slope,
            )
        box(x, y, z - 0.62, L, w, 0.24, "Timber", a, L * slope)
        emit("Span %02d " % i + b["water"], "4 | Crossings")
    for p, a, h in [
        ((185, 142), 0, 66.25),
        ((464, -53), m.pi / 2, 56),
        ((115.6, 257), m.pi / 2, 48.73),
        ((-9, 224), m.pi / 2, 28.05),
    ]:
        for j in (-1, 1):
            base = 68 if p[0] == 115.6 else 24
            spire(0, j * 7.25, -base, 4.4, 3.65, base + 11, "Stone")
            spire(0, j * 7.25, 11, 4, 0.18, 5, "Slate")
        box(0, 0, 5, 4, 10, 3, "Timber")
        roof(0, 0, 8, 4.6, 11, 3, "Roof")
        if p[0] == 115.6:
            # Timber leaf and paired cables below the southern gatehouse.
            for side in [-1, 1]:
                for j in range(24):
                    box(j, side * 2.8, 6 - j * 0.245, 1.1, 0.18, 0.18, "Timber", 0, -0.245)
                    box(j, side * 2.8, 0, 0.12, 0.18, 0.92, "Timber")
                box(12, side * 2.8, 0.88, 24, 0.19, 0.18, "Timber")
            for j in range(46):
                box(j * 0.52, 0, 0.06, 0.49, 5.6, 0.18, "Timber" if j % 3 else "Roof")
            for z0 in [-36, -25, -14, -4]:
                box(0, 0, z0, 4.9, 15, 1.8, "Stone")
                for side in [-1, 1]:
                    spire(0, side * 7.25, z0 - 0.6, 4.65, 4.65, 0.92, "Ashlar")
            p = (115.6, 247)
        emit("Gate " + str(p), "3 | Gates", xyz(p, h * s), a)
    # Service alignment below pavement. Turn off Terrain and Roads for a cutaway.
    N = D["nodes"]
    done = set()
    for b in D["buildings"]:
        house(b)
        if "feed" in b:
            for i, j in seg(b["feed"]["via"]):
                if (i, j) in done:
                    continue
                done.add((i, j))
                road(xyz(N[i], N[i][2] - 1.82), xyz(N[j], N[j][2] - 1.82), 0.38, "feed", "Water")
            if v:
                emit("Feed " + b["id"], "2B | Covered supply")
    for r in D["supply"]["drops"]:
        box(0, 0, -2, 1.65, 1.65, 2.21, "Stone")
        box(0, 0, 0.21, 1.32, 1.32, 0.1, "Timber")
        obj = emit(r["id"], "2B | Covered supply", xyz(r["xy"], r["waterLevel"]))
        obj["daily_litres"] = r["litresPerDay"]
        obj["incoming_head_m"] = r["incoming"]
    x, y, z = xyz((484, 327), terrain((484, 327)))
    spire(x, y, z - 9, 2.1, 0.85, 20, "Timber")
    for i in range(11):
        a = i * 2.4
        spire(x + 6 * m.cos(a), y + 6 * m.sin(a), z + 6 + i * 0.7, 6, 1, 6, "Bloom", 7)
    emit("Gildergreen", "5 | Sacred court")
    p = D["market"]["well"]
    spire(0, 0, -1, 1.5, 1.5, 2, "Stone")
    spire(0, 0, 0.99, 1.12, 1.12, 0.02, "Water")
    emit("Market well", "5 | Market", xyz(p, terrain(p)))
    for j, stall in enumerate(D["market"]["stalls"]):
        p, a = stall["xy"], stall["a"]
        box(0, 0, -1.3, 2.5, 3.25, 2.3, "Timber")
        for k in range(5):
            box(0, (k - 2) * 0.67, 2.3, stall["w"], 0.67, 0.21, "Cream" if k % 2 else "Clay")
        for k in (-1, 1):
            box(0, k * 1.5, 0, 0.22, 0.22, 2.4, "Timber")
        emit("Market stall " + str(j), "5 | Market", xyz(p, terrain(p)), a)
    for b in land["yards"]:
        x, y, z = xyz(b["xy"], terrain(b["xy"]))
        box(
            x,
            y,
            z - 0.35,
            b["w"] * s,
            b["d"] * s,
            0.68,
            "Pasture" if b["kind"] != "wood" else "Timber",
            b["a"],
        )
    emit("Kitchen gardens", "8 | Hold")
    for field in land["fields"]:
        ps = np.array(field["ps"])
        lo = np.min(ps, axis=0)
        hi = np.max(ps, axis=0)
        y, x = np.mgrid[lo[1] : hi[1] : 4, lo[0] : hi[0] : 4]
        mask = np.zeros(x.shape, dtype=bool)
        for (a, b), (c, d) in seg(ps):
            if d != b:
                mask ^= ((b > y) != (d > y)) & (x < ((c - a) * (y - b) / (d - b) + a))
        for X, Y in zip(x[mask], y[mask]):
            points = [(X + dx, Y + dy) for dx, dy in [(-2, -2), (2, -2), (2, 2), (-2, 2)]]
            solid(
                [xyz(p, terrain(p) + 0.28) for p in points],
                [[0, 1, 2, 3]],
                {
                    "rye": "Roof",
                    "pasture": "Pasture",
                    "oats": "Birch",
                    "fallow": "Earth",
                    "barley": "Gold",
                }[field["crop"]],
            )
    emit("Valley fields", "8 | Hold")
    for x, y, r, k in land["trees"]:
        X, Y, z = xyz((x, y), terrain((x, y)))
        spire(X, Y, z - 1, 0.41, 0.23, 4, "Timber", 5)
        spire(X, Y, z + 1, r, 0.14, r * 2.9, "Birch" if k else "Foliage", 6)
        if not k:
            spire(X, Y, z + 1 + r, 0.78 * r, 0.1, r * 2.5, "Foliage", 7)
            spire(X, Y, z + 1 + 1.94 * r, 0.53 * r, 0.05, r * 1.95, "Foliage", 6)
        else:
            spire(X, Y, z + 1 + r, 0.83 * r, 0.35 * r, r * 1.7, "Birch", 7)
    emit("Valley groves", "8 | Hold")
    # Talus catches the light in the bare cuts. Keep road and water terraces clear.
    rng = np.random.default_rng(407)
    dy, dx = np.gradient(bluff)
    rawrock = (np.hypot(dx, dy) > s * 0.55) & (abs(bluff - H) < 1.2) & (np.load(out / "wet.npy") == 0)
    for j, i in np.argwhere(rawrock & (rng.random(H.shape) < 0.042)):
        if abs(i - 240 - 115.6) < 6 and abs(859 - j - 257) < 18:
            continue
        X, Y, z = xyz((i - 240, 859 - j), float(H[j, i]))
        radius = rng.uniform(0.44, 2.1)
        spire(X, Y, z - radius * 0.67, radius, 0.4 * radius, radius * 1.17, "Stone", 5)
    if v:
        emit("Talus", "8 | Hold")
    # Independent rough-massing export. Preserve materials, object IDs and custom properties.
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.show_object_outline = False
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.light = "STUDIO"
    for a in bpy.context.screen.areas:
        if a.type == "VIEW_3D":
            space = a.spaces.active
            space.clip_end = 10000
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
            space.overlay.show_overlays = False
            r = space.region_3d
            r.view_distance = 790
            r.view_location = (0, 74, -5)
            r.view_rotation = Vector((-0.34, 0.76, -0.72)).to_track_quat("-Z", "Y")
            r.view_perspective = "ORTHO"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1280
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    camera = bpy.data.cameras.new("Terraces")
    camera.type = "ORTHO"
    scene.view_settings.exposure = 1.22
    camera.ortho_scale = 1420
    camera.clip_end = 5000
    cam = bpy.data.objects.new("Terraces", camera)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (485, -1100, 925)
    cam.rotation_euler = (Vector((0, 178, 48)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(out / "terraces.jpg")
    # Separate editorial cameras survive in the editable file.
    studies = []
    for label, p, aim, offset, width in [
        ("ravine", (115.6, 257), 42, (-160, -53, 76), 155),
        ("understreet", (219, 142), 56, (28, -130, 56), 155),
        ("hearth", (658, 370), 109, (-190, -231, 132), 302),
        ("crown", (628, 579), 149, (-260, -230, 157), 344),
    ]:
        lens = bpy.data.cameras.new(label)
        lens.type = "ORTHO"
        lens.ortho_scale = width
        lens.clip_end = 5000
        view = bpy.data.objects.new(label, lens)
        scene.collection.objects.link(view)
        target = Vector(xyz(p, aim * s))
        view.location = target + Vector(offset)
        view.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
        studies.append(view)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Whiterun.blend"), compress=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out / "Whiterun.glb"), export_format="GLB", export_extras=True, export_yup=True
    )
    bpy.ops.render.render(write_still=True)
    scene.render.resolution_y = 1080
    for view in studies:
        scene.camera = view
        scene.render.filepath = str(out / (view.name + ".jpg"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    setup()
