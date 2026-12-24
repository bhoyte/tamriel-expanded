"""Grey version of the Skeever film: one cellar, simple shapes, all 60 seconds of staging. Free.

Run: blender -b --factory-startup -P tools/skeever/graybox.py -- 1 1440        frames from and to; finished ones are skipped
     blender -b --factory-startup -P tools/skeever/graybox.py -- pick 1 300 ...    just these, made again
Writes pipeline/skeever/gray/. gray_cut.py adds the voice, sound and words.

One unit is one game unit, about a centimetre and a half. The nest mound, barrel and hay follow the arrangement in Honningbrew's
basement, read from the local game file, but every shape is ours. Pups are to their mother as ten-day-old rats are to theirs.

The den is a Norway rat's, scaled from a 20 to 25 cm body to hers: a way in of 5 to 7.6 cm becomes 25 to 45 cm, and a chamber of
10 to 22 cm becomes 45 to 125 cm. Ours are 43 and 120 cm. The game's own nest is an open heap, so the hollow is our reconstruction.
"""

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils import noise

ARGS = sys.argv[sys.argv.index("--") + 1 :]
OUT = Path(__file__).resolve().parents[2] / "pipeline/skeever/gray"
FPS, MUM, PUP = 24, 80.0, 21.0  # Body lengths without the tail
V, pi = Vector, math.pi
NEST = V((0, -22, 5))  # Middle of the pile
RIM = V((2, -107, 3.2))  # Where one pup ends up
rng = random.Random(6)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def ease(k):
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def track(keys, t):
    """A smooth value between (seconds, value) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * ease((t - a) / (b - a))
    return keys[-1][1]


def glide(keys, t):
    """Like track, but it keeps moving through the keys in between."""
    x, y = [k[0] for k in keys], [k[1] for k in keys]
    if t <= x[0] or t >= x[-1]:
        return y[0] if t <= x[0] else y[-1]
    d = [(b - a) / (q - p) for a, b, p, q in zip(y, y[1:], x, x[1:])]
    m = [0, *[2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(d, d[1:])], 0]
    i = max(k for k in range(len(d)) if x[k] <= t)
    h, u = x[i + 1] - x[i], (t - x[i]) / (x[i + 1] - x[i])
    return (2 * u**3 - 3 * u**2 + 1) * y[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (3 * u**2 - 2 * u**3) * y[i + 1] + (u**3 - u**2) * h * m[i + 1]


def paint(name, colour, glow=0.0, rough=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*colour, 1), rough
    if glow:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*colour, 1), glow
    return m


FUR, FACE, SKIN = paint("Mother", (0.085, 0.075, 0.068)), paint("Muzzle", (0.17, 0.14, 0.125)), paint("Skin", (0.36, 0.23, 0.20))
YOUNG, HERO = paint("Pup", (0.27, 0.215, 0.19)), paint("The one", (0.62, 0.53, 0.47))
STONE, HAY, STRAW, WOOD, IRON = paint("Stone", (0.10, 0.11, 0.118), rough=0.6), paint("Hay", (0.13, 0.095, 0.045)), paint("Straw", (0.33, 0.25, 0.115)), paint("Wood", (0.10, 0.067, 0.045)), paint("Iron", (0.06, 0.065, 0.07), rough=0.4)
DARK, WEB, LAMP = paint("Eye", (0.004, 0.004, 0.005), rough=0.1), paint("Web", (0.6, 0.65, 0.68)), paint("Lamp", (1, 0.55, 0.2), glow=9)


def mesh(name, verts, faces, m, smooth=True):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(q) for q in verts], [], faces)
    d.materials.append(m)
    if smooth:
        d.shade_smooth()
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    return o


def ball(n=20):
    v = [(math.sin(pi * i / n) * math.cos(2 * pi * j / n), math.sin(pi * i / n) * math.sin(2 * pi * j / n), math.cos(pi * i / n)) for i in range(n + 1) for j in range(n)]
    f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(n) for j in range(n)]
    return v, f


def pivot(parent, at):
    o = bpy.data.objects.new("Joint", None)
    scene.collection.objects.link(o)
    o.parent, o.location = parent, at
    return o


def lump(parent, at, size, m, turn=(0, 0, 0)):
    v, f = BALL
    o = mesh("Lump", v, f, m)
    o.parent, o.location, o.scale, o.rotation_euler = parent, at, size, turn
    return o


BALL = ball()


class Animal:
    """x is forward and z is up. Everything is in body lengths until the root scales it."""

    def __init__(self, size, coat, face, grown):
        self.size, self.grown = size, grown
        self.root = r = pivot(None, (0, 0, 0))
        r.rotation_mode, r.scale = "QUATERNION", (size,) * 3
        if grown:
            self.body = [lump(r, (-0.24, 0, 0.25), (0.29, 0.19, 0.21), coat), lump(r, (0.0, 0, 0.27), (0.30, 0.165, 0.19), coat), lump(r, (0.20, 0, 0.26), (0.22, 0.15, 0.17), coat)]
            self.neck = pivot(r, (0.30, 0, 0.29))
            lump(self.neck, (0.06, 0, 0.0), (0.16, 0.115, 0.12), coat)
            self.head = pivot(self.neck, (0.15, 0, 0.015))
            lump(self.head, (0.06, 0, 0), (0.15, 0.092, 0.09), coat), lump(self.head, (0.19, 0, -0.022), (0.105, 0.05, 0.047), face), lump(self.head, (0.285, 0, -0.012), (0.017, 0.02, 0.016), SKIN)
            ear, eye, legs, thin = (-0.01, 0.075, 0.075), (0.125, 0.062, 0.03), ((0.22, 0.12, 0.2), (-0.27, 0.14, 0.2)), 0.045
        else:
            self.body = [lump(r, (-0.16, 0, 0.21), (0.32, 0.225, 0.205), coat), lump(r, (0.12, 0, 0.20), (0.26, 0.19, 0.18), coat)]
            self.neck = pivot(r, (0.24, 0, 0.23))
            self.head = pivot(self.neck, (0.04, 0, 0))
            lump(self.head, (0.12, 0, 0), (0.20, 0.145, 0.135), coat), lump(self.head, (0.30, 0, -0.03), (0.09, 0.07, 0.06), SKIN)
            ear, eye, legs, thin = (0.03, 0.12, 0.085), (0.205, 0.105, 0.03), ((0.17, 0.15, 0.14), (-0.27, 0.17, 0.14)), 0.052
        self.ears = []
        for s in (1, -1):
            e = pivot(self.head, (ear[0], s * ear[1], ear[2]))
            k = 1 if grown else 0.62
            lump(e, (0, 0, 0.045 * k), (0.016, 0.052 * k, 0.06 * k), SKIN)
            self.ears.append((s, e))
            if grown:
                lump(self.head, (eye[0], s * eye[1], eye[2]), (0.017,) * 3, DARK)
            else:
                lump(self.head, (eye[0], s * eye[1], eye[2]), (0.035, 0.012, 0.006), DARK, (0, 0.25, -s * 0.5))  # Shut
        self.legs = []
        for front, (x, y, z) in zip((True, False), legs):
            for s in (1, -1):
                q = pivot(r, (x, s * y, z))
                lump(q, (0, 0, -z * 0.42), (thin * (1.1 if front else 1.7), thin, z * 0.55), coat), lump(q, (0.035, 0, -z * 0.93), (0.065, 0.035, 0.018), SKIN)
                self.legs.append((front, s, q))
        c = bpy.data.curves.new("Tail", "CURVE")
        c.dimensions, c.bevel_depth, c.use_fill_caps = "3D", 0.034 if grown else 0.03, True
        sp = c.splines.new("POLY")
        sp.points.add(11)
        c.materials.append(SKIN)
        self.tail = bpy.data.objects.new("Tail", c)
        scene.collection.objects.link(self.tail)
        self.tail.parent = r

    def place(self, at, yaw=0.0, pitch=0.0, roll=0.0):
        self.turn = Quaternion((0, 0, 1), yaw) @ Quaternion((0, 1, 0), -pitch) @ Quaternion((1, 0, 0), roll)  # Pitch lifts the nose
        self.root.location, self.root.rotation_quaternion = at, self.turn

    def pose(self, t, nod=0.0, look=0.0, stretch=0.0, walk=0.0, tuck=0.0, prick=0.0, seed=0.0, breath=0.02):
        self.neck.rotation_euler = (0, -stretch, look * 0.4)
        self.head.rotation_euler = (0, -nod, look * 0.6)
        for s, e in self.ears:
            e.rotation_euler = (0, -0.5 + 0.7 * prick, s * (0.7 - 0.6 * prick))
        for front, s, q in self.legs:
            step = math.sin(t * 9 + (0 if front == (s > 0) else pi) + seed) * 0.5 * walk
            q.rotation_euler = (0, step * (1 - tuck) + tuck * (0.95 if front else -1.45), 0)
            q.scale = (1, 1, 1 - 0.25 * tuck)
        k = 1 + breath * math.sin(t * (4 if self.grown else 9) + seed)
        for o, size in zip(self.body, self.sizes()):
            o.scale = (size[0], size[1] * k, size[2] * k)
        L, base = (0.85, (-0.5, 0, 0.2)) if self.grown else (0.52, (-0.46, 0, 0.16))
        for i, p in enumerate(self.tail.data.splines[0].points):
            k = i / 11
            sway = 0.10 * math.sin(t * 1.3 + k * 3 + seed) * k
            down = base[2] * (1 - (1 - k) ** 3) * 0.86
            loose = V((base[0] - L * k, sway, base[2] - down))
            under = V((base[0] - 0.05 * math.sin(k * pi) + 0.34 * k * k, 0, base[2] - 0.20 * math.sin(k * pi * 0.62)))
            p.co, p.radius = (*loose.lerp(under, tuck), 1), 1 - 0.8 * k

    def sizes(self):
        return [(0.29, 0.19, 0.21), (0.30, 0.165, 0.19), (0.22, 0.15, 0.17)] if self.grown else [(0.32, 0.225, 0.205), (0.26, 0.19, 0.18)]

    def mouth(self, nod, stretch, look=0.0):
        """Where the jaws are, from the root, in world directions."""
        head = Euler((0, -stretch, look * 0.4)).to_matrix() @ (V((0.15, 0, 0.015)) + Euler((0, -nod, look * 0.6)).to_matrix() @ V((0.255, 0, -0.055)))
        return self.turn @ ((V((0.30, 0, 0.29)) + head) * self.size)


# The set
def lumpy(p, size, amount, seed=0.0):
    return noise.fractal(V(p) / size + V((seed, 0, 0)), 0.9, 2.1, 4) * amount


slabs = []
for i in range(-9, 10):
    for j in range(-13, 8):
        x, y, w, h = i * 34 + 17 * (j % 2) + rng.uniform(-3, 3), j * 26 + rng.uniform(-2, 2), rng.uniform(30, 32.5), rng.uniform(22.5, 24.5)
        top = rng.uniform(-0.7, 0.4)
        slabs.append((x, y, w, h, top))
v, f = [], []
for x, y, w, h, top in slabs:
    n = len(v)
    v += [(x + a * w / 2, y + b * h / 2, z) for z in (-4, top - 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x + a * (w / 2 - 1), y + b * (h / 2 - 1), top + rng.uniform(-0.2, 0.2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f += [(n + k, n + (k + 1) % 4, n + 4 + (k + 1) % 4, n + 4 + k) for k in range(4)] + [(n + 4 + k, n + 4 + (k + 1) % 4, n + 8 + (k + 1) % 4, n + 8 + k) for k in range(4)] + [(n + 8, n + 9, n + 10, n + 11)]
mesh("Floor", v, f, STONE, False)
mesh("Under", [(-900, -900, -3), (900, -900, -3), (900, 900, -3), (-900, 900, -3)], [(0, 1, 2, 3)], paint("Gap", (0.02, 0.022, 0.025)))
n = 150
v = [(a, 235 + lumpy((a, 0, z), 34, 13) + 9 * round(noise.cell(V((a / 60 + 0.5 * (int(z / 34) % 2), z / 34, 0))), 1) - 0.18 * abs(a), z) for z in np.linspace(-10, 420, n) for a in np.linspace(-420, 420, n)]
mesh("Wall", v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], paint("Wall", (0.055, 0.06, 0.066), rough=0.95))


def barrel(at, turn=(0, 0, 0), high=82, wide=27):
    rows, around = 14, 28
    v = [(math.cos(2 * pi * j / around) * r, math.sin(2 * pi * j / around) * r, high * i / rows) for i in range(rows + 1) for r in [wide * (0.82 + 0.18 * math.sin(pi * i / rows))] for j in range(around)] + [(0, 0, high - 2)]
    f = [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(rows) for j in range(around)] + [(rows * around + j, rows * around + (j + 1) % around, len(v) - 1) for j in range(around)]
    o = mesh("Barrel", v, f, WOOD)
    o.location, o.rotation_euler = at, turn
    for z in (0.1, 0.3, 0.7, 0.9):
        r = wide * (0.82 + 0.18 * math.sin(pi * z)) + 0.5
        c = mesh("Hoop", [(math.cos(2 * pi * j / 32) * r, math.sin(2 * pi * j / 32) * r, high * z + q) for q in (-2, 2) for j in range(32)], [(j, (j + 1) % 32, 32 + (j + 1) % 32, 32 + j) for j in range(32)], IRON)
        c.parent = o


barrel((129, -60, 0)), barrel((-128, 62, 0)), barrel((-74, 118, 0)), barrel((186, -34, 0)), barrel((-172, -70, 27), (0, pi / 2, 0.5))
for at, turn in (((120, 120, 0), 0.4), ((26, 158, 0), -0.1), ((40, 150, 48), 0.2)):  # Bales
    o = mesh("Bale", [(a * 62, b * 30, c * 46) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], HAY, False)
    o.location, o.rotation_euler = at, (0, 0, turn)

# The nest: a heap of hay with a narrow way in, a short tunnel and one round chamber
SOFT, RAG = paint("Lining", (0.42, 0.34, 0.21)), [paint("Rag", c) for c in ((0.11, 0.07, 0.06), (0.08, 0.09, 0.11), (0.16, 0.14, 0.10))]


def without(o, tool):
    m = o.modifiers.new("Cut", "BOOLEAN")
    m.object, m.operation, m.solver = tool, "DIFFERENCE", "EXACT"
    d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = d
    bpy.data.objects.remove(tool)


def tunnel(half, high):
    around, long = 28, 24
    v = []
    for i in range(long + 1):
        y = -26 - 104 * i / long
        for j in range(around):
            a = 2 * pi * j / around
            r = 1 + 0.12 * lumpy((math.cos(a) * 2, y / 9, math.sin(a) * 2), 1.0, 1.0, 5)
            v.append((math.cos(a) * half * r + 1.5 * math.sin(y / 16), y, max(2.0, high * 0.42 + math.sin(a) * high * 0.58 * r)))
    f = [(i * around + j, i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j) for i in range(long) for j in range(around)]
    return mesh("Tunnel", v, f + [tuple(range(around))[::-1], tuple(long * around + j for j in range(around))], HAY)


def strand(v, f, at, along, up, long, wide):
    side = along.cross(up).normalized() * wide
    bend = up * long * rng.uniform(-0.05, 0.10)
    n = len(v)
    v.extend([at - along * long / 2 - side, at - along * long / 2 + side, at + bend + side, at + bend - side, at + along * long / 2 + side * 0.5, at + along * long / 2 - side * 0.5])
    f.extend([(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4, n + 5)])


def heap(name, opened):
    """The whole nest. Opened, its left front is sliced away like a wildlife film's cutaway, and she has pushed the tunnel wider."""
    v, f = ball(72)
    o = mesh(name, [(x * 132 * (1 + lumpy((x, y, z), 0.5, 0.05)), y * 112 + 12, max(-2, z * 62 * (1 + lumpy((x, y, z), 0.35, 0.10, 4)))) for x, y, z in v], f, HAY)
    v, f = ball(48)
    without(o, mesh("Chamber", [(x * 42 * (1 + 0.07 * lumpy((x, y, z), 0.4, 1, 9)), y * 42 - 22, z * (33 if z > 0 else 4) + 5.5) for x, y, z in v], f, HAY))
    without(o, tunnel(17, 37) if opened else tunnel(15, 26))
    if opened:
        sliced = lambda c: ((c.x + 66) / 62) ** 2 + ((c.y + 80) / 52) ** 2 < 1 and c.z > 1.5
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.delete(b, geom=[q for q in b.faces if sliced(q.calc_center_median())], context="FACES")
        b.to_mesh(o.data)
        b.free()
    faces = [(q.center.copy(), q.normal.copy(), q.area) for q in o.data.polygons if q.center.z > -1.5]
    inside = [math.hypot(c.x, c.y + 22) < 45 and c.z < 42 for c, _, _ in faces]
    way = [abs(c.x) < 21 and -112 < c.y < -58 and c.z < 40 for c, _, _ in faces]
    weight = np.array([a * (4.5 if i else 3.5 if w else 1) for (c, _, a), i, w in zip(faces, inside, way)])
    hay, soft = ([], []), ([], [])
    for i in np.random.default_rng(3).choice(len(faces), 17000, p=weight / weight.sum()):
        c, up, a = faces[i]
        tight = inside[i] or way[i]
        c = c + V([rng.gauss(0, 0.7 if tight else 1.6) for _ in range(3)])
        any_ = V([rng.gauss(0, 1) for _ in range(3)])
        along = (any_ - up * any_.dot(up) * rng.uniform(0.95 if tight else 0.86, 1.0)).normalized()
        if inside[i]:
            strand(*soft, c + up * rng.uniform(0, 0.8), along, up, rng.uniform(5, 13), rng.uniform(0.06, 0.14))
        else:
            strand(*hay, c + up * rng.uniform(0, 1.4), along, up, rng.uniform(6, 12) if way[i] else rng.uniform(9, 26), rng.uniform(0.10, 0.22))
    for k in range(34):  # Rags and scraps worked into it
        c, up, a = faces[int(rng.random() * len(faces))]
        x = up.orthogonal().normalized()
        y = up.cross(x)
        q = [c + up * 1.2 + (x * math.cos(b) + y * math.sin(b)) * rng.uniform(2.5, 6.5) for b in np.linspace(0, 2 * pi, 6)[:5]]
        mesh("Scrap", q, [(0, 1, 2, 3, 4)], RAG[k % 3], False).parent = o
    mesh("Hay strands", *hay, STRAW, False).parent = o
    mesh("Lining strands", *soft, SOFT, False).parent = o
    return [o, *o.children]


CLOSED, OPENED = heap("Heap", False), heap("Heap opened", True)
v, f = [], []
for _ in range(1500):  # Loose on the floor in front, thickest at the lip
    r, a = abs(rng.gauss(0, 34)), rng.uniform(0, 2 * pi)
    at = V((r * math.cos(a) * 1.5, -106 + r * math.sin(a) * 0.6, 0.8 + 2.6 * math.exp(-r / 22) * rng.random()))
    b = rng.uniform(0, 2 * pi)
    strand(v, f, at, V((math.cos(b), math.sin(b), rng.uniform(-0.08, 0.10))).normalized(), V((0, 0, 1)), rng.uniform(8, 24), rng.uniform(0.10, 0.22))
b = ball(24)
mesh("Drift", [(x * 24 + 80, y * 13 - 116, max(-1, z * 14 * (1 + lumpy((x, y, z), 0.4, 0.2)))) for x, y, z in b[0]], b[1], HAY)
for _ in range(700):  # A drift of loose hay that hides her feet
    q = V([rng.gauss(0, 1) for _ in range(3)]).normalized()
    q.z = abs(q.z)
    any_ = V([rng.gauss(0, 1) for _ in range(3)])
    strand(v, f, V((q.x * 25 + 80, q.y * 13.5 - 116, q.z * 14.5)), (any_ - q * any_.dot(q) * 0.93).normalized(), q, rng.uniform(7, 20), rng.uniform(0.10, 0.22))
hang = []
for k in range(46):  # Fringe over the way in; it trembles in the draught
    x = rng.uniform(-17, 17)
    top = V((x, -101 + 0.02 * x * x + rng.uniform(-3, 2), 28 - 0.035 * x * x + rng.uniform(-1, 3)))
    hang.append((len(v), top, rng.uniform(0, 6.28)))
    down = V((rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.0), -1)).normalized()
    long = rng.uniform(5, 13)
    strand(v, f, top + down * long / 2, down, V((0, -1, 0)), long, rng.uniform(0.10, 0.2))
hay = mesh("Loose strands", v, f, STRAW, False)
still = [V(q) for q in v]

webs = []
for a, b, sag in ((V((106, -66, 74)), V((74, -72, 38)), 7), (V((104, -58, 58)), V((80, -58, 44)), 4), (V((-34, -106, 8)), V((-17, -100, 29)), 2), (V((-154, -60, 48)), V((-104, -44, 34)), 8)):
    c = bpy.data.curves.new("Web", "CURVE")
    c.dimensions, c.bevel_depth = "3D", 0.13
    c.splines.new("POLY").points.add(15)
    c.materials.append(WEB)
    o = bpy.data.objects.new("Web", c)
    scene.collection.objects.link(o)
    webs.append((c, a, b, sag))
lump(None, (70, 170, 190), (6, 6, 9), LAMP)


# Light: cold from high on the left, a little warmth kept inside the hay
def light(kind, at, to, colour, power, size=1.0, spread=None):
    d = bpy.data.lights.new("Light", kind)
    d.color, d.energy = colour, power
    if kind == "AREA":
        d.size = size
    elif kind != "SUN":
        d.shadow_soft_size = size
    o = bpy.data.objects.new("Light", d)
    scene.collection.objects.link(o)
    o.location, o.rotation_euler = at, (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()
    return d


light("AREA", (-190, -230, 250), (0, -80, 0), (0.55, 0.75, 1.0), 1.05e6, 110)
fill = light("POINT", (-52, -84, 34), (0, 0, 0), (1.0, 0.72, 0.42), 1, 7)
light("AREA", (240, 120, 230), (90, -60, 20), (0.60, 0.78, 1.0), 1.0e6, 80)
light("POINT", (70, 160, 186), (0, 0, 0), (1.0, 0.55, 0.22), 2.4e5, 8)
inside = light("POINT", (2, -24, 33), (0, 0, 0), (1.0, 0.72, 0.42), 1, 9)
near = light("POINT", (3, -68, 25), (0, 0, 0), (1.0, 0.74, 0.46), 1, 8)
world = bpy.data.worlds.new("Air")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.022, 0.030, 0.040, 1)

# The family
mother = Animal(MUM, FUR, FACE, True)
pups = [Animal(PUP * (0.93 if i == 0 else rng.uniform(0.97, 1.05)), HERO if i == 0 else YOUNG, SKIN, False) for i in range(7)]
curl = pivot(None, (0, 0, 0))  # The mother lying round her litter
ring = []
for i in range(13):
    k = i / 12
    a = -0.20 * pi + k * 1.18 * pi
    fat = 0.60 + 0.40 * math.sin(pi * min(1, 0.12 + k * 0.80)) ** 0.8
    ring.append((lump(curl, (math.cos(a) * 28, math.sin(a) * 25, 11 * fat), (12.5 * fat, 11 * fat, 13 * fat), FUR, (0, 0, a)), (12.5 * fat, 11 * fat, 13 * fat)))
rest = pivot(curl, (-21, -13, 10.5))
rest.rotation_euler = (0, 0.14, -0.17 * pi)
lump(rest, (4, 0, 0), (12, 7.6, 7.4), FUR), lump(rest, (15, 0, -1.6), (8.6, 4.2, 3.9), FACE), lump(rest, (22.8, 0, -0.8), (1.4, 1.6, 1.3), SKIN)
for s in (1, -1):
    lump(rest, (-1, s * 6.2, 8.5), (1.3, 4.2, 4.8), SKIN, (0, -0.3, s * 0.5)), lump(rest, (9.5, s * 5.6, 2.2), (2.6, 0.8, 0.5), DARK, (0, 0.2, -s * 0.35))
CURLED = [curl, *[o for o in curl.children_recursive]]

cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start, cam.data.clip_end, cam.data.dof.use_dof = 1, 3000, True


def piled(i, t):
    """Each pup dives through the middle of the pile, comes out low at the side and climbs back: they trade places."""
    a = 2 * pi * (i * 3 % 7 / 7 + 0.055 * t + 0.010 * math.sin(t * 1.7 + i * 2))
    way = 2 * pi * i / 7 + 0.35 * math.sin(t * 0.31 + i)
    out, up = 10 + 5.6 * math.cos(a) - 5 * max(0, math.sin(a)), 4.4 + 5.0 * math.sin(a)
    at = NEST + V((math.cos(way) * out * 1.15, math.sin(way) * out * 0.85, up))
    dive = 0.42 * math.cos(a) if math.cos(a) < 0 else 0.10 * math.cos(a)  # Nose down on the way in
    return at, way + pi + 0.55 * math.sin(a * 0.5 + i), dive, 0.25 * math.sin(t * 1.3 + i * 1.9)


SHOTS = [  # Until, then camera keys: seconds, where it is, what it looks at, lens, distance in focus
    (21, [(0, (6, -300, 15), (16, -40, 42), 26, 235), (4.5, (3, -206, 14), (4, -60, 21), 27, 105), (8.4, (0, -119, 13), (0, -40, 13), 27, 60), (10.8, (0.5, -79, 14.5), (0, -24, 9), 22, 48), (21, (-2, -71, 15), (0, -22, 8), 23, 42)]),
    (31, [(21, (-14, -158, 12), (2, -96, 11), 40, 62), (25, (-15, -155, 10), (2, -102, 9.5), 40, 50), (31, (-14, -150, 8), (1, -107, 8), 42, 42)]),
    (43, [(31, (-54, -124, 9), (40, -103, 15), 38, 58), (36.5, (-53, -124, 9.5), (42, -103, 16), 38, 58), (38, (-53, -124, 10), (44, -103, 17), 38, 160), (43, (-52, -126, 11), (30, -104, 16), 36, 74)]),
    (47.6, [(43, (4, -178, 14), (11, -100, 13), 44, 78), (47.6, (-6, -186, 18), (6, -98, 18), 40, 86)]),
    (53, [(47.6, (-51, -84, 20), (2, -50, 21), 31, 62), (49.6, (-49, -82, 18), (2, -47, 18), 34, 60), (53, (-44, -76, 16), (1, -36, 15), 34, 58)]),
    (60, [(53, (-1, -72, 17), (-4, -22, 9), 20, 44), (54.4, (0, -76, 15.5), (-2, -22, 9.5), 21, 48), (56.2, (0.5, -119, 13.5), (0, -40, 12), 25, 70), (58.2, (4, -235, 14.5), (9, -48, 30), 26, 150), (60, (6, -300, 15), (16, -40, 42), 26, 235)])]


def before(t):
    now = scene.objects
    cold = 1.0
    # The pups
    for i, p in enumerate(pups):
        at, yaw, pitch, roll = piled(i, t)
        busy = 0.55
        if t > 53:  # Settled against her
            a = 2 * pi * i / 7
            at, yaw, pitch, roll = NEST + V((math.cos(a) * 9.5, math.sin(a) * 7 + 2, 4.2 + (i % 3) * 1.6)), a + pi / 2 + 0.4, 0.05, 0.2 * math.sin(i)
            busy = 0.04
        p.place(at, yaw, pitch, roll)
        p.pose(t, nod=0.15 * math.sin(t * 1.9 + i), look=0.35 * math.sin(t * 1.1 + i * 2), walk=busy, seed=i * 1.7)
    # The one that slips
    one = pups[0]
    lying = RIM + V((0, 0, 0))
    if 21 <= t < 45:
        k = (t - 21) / 4.5
        from_ = V((3, -76, 4.5))
        if k < 1:
            at = from_.lerp(lying, ease(k))
            at.z += 1.5 * math.sin(pi * min(1, k * 1.2)) * (1 - k)
            one.place(at, -pi / 2 + 0.25 * math.sin(pi * k), -0.45 * math.sin(pi * k), 0.35 * math.sin(pi * k) ** 2)
            one.pose(t, nod=0.2, walk=0.9, seed=1)
        else:
            tired = track([(25, 1.0), (30, 0.7), (43, 0.45)], t)
            call = track([(31, 0), (31.8, 1), (42.6, 1), (43.6, 0.2)], t) * (0.5 + 0.5 * math.sin(t * 3.4))
            one.place(lying + V((0, 0, 0.12 * math.sin(t * 9))), -pi / 2 - 0.62 * ease((t - 25.5) / 4.5) + 0.06 * math.sin(t * 1.4), 0.03 + 0.05 * call, 0)
            one.pose(t, nod=tired * 0.30 * math.sin(t * 2.3) + 0.42 * call, look=tired * 0.7 * math.sin(t * 1.25), walk=0.22 * tired, breath=0.045, seed=1)
    # Their mother
    mum = 30.9 < t < 53
    for o in [mother.root, *mother.root.children_recursive]:
        o.hide_render = not mum
    for o in CURLED:
        o.hide_render = t < 53
    if mum and t < 47.6:
        if t < 39.2:
            root = V((track([(31, 188), (33.1, 141)], t), track([(31, -100), (33.1, -99)], t), 0))
            yaw = track([(31, pi), (33.1, pi - 0.25), (35.2, pi - 0.25), (36.4, pi + 0.12)], t)
            going = 1 - ease((t - 32.6) / 0.6)
            nose = track([(35.4, 0), (36.6, 1), (39.2, 1)], t)
            mother.place(root, yaw)
            mother.pose(t, nod=-0.30 + 0.46 * nose + 0.05 * nose * math.sin(t * 11), stretch=0.12 + 0.12 * nose, look=0.25 * nose * math.sin(t * 2.2), walk=0.8 * going, prick=track([(33.0, 0.1), (33.4, 1)], t))
        else:
            grip = lying + V((3.6, -0.4, 9.4))  # The loose skin behind its neck
            lift = ease((t - 45.0) / 0.9)
            turn = ease((t - 46.0) / 1.7)
            goal = grip + V((26 * (1 - ease((t - 39.2) / 4.0)), 0, 12 * (1 - ease((t - 43.2) / 1.0)))) + V((1 * turn, 25 * turn, 14 * lift - 1.5 * turn))
            yaw = track([(39.2, pi + 0.12), (42.4, pi - 0.06)], t) - 1.35 * turn
            mother.place(V((0, 0, 0)), yaw)
            low, high = -1.5, 0.6
            for _ in range(24):  # Tip the head until the jaws are at the right height
                nod = (low + high) / 2
                low, high = (nod, high) if mother.mouth(nod, nod * 0.55).z < goal.z else (low, nod)
            root = goal - mother.mouth(nod, nod * 0.55)
            if t < 43.0:
                root = V((141, -99, 0)).lerp(root, ease((t - 39.2) / 3.8))
            mother.place(V((root.x, root.y, 0)), yaw)
            mother.pose(t, nod=nod, stretch=nod * 0.55, walk=0.85 * (1 - ease((t - 42.2) / 0.8)) + 0.5 * math.sin(pi * turn), prick=0.55)
            if t >= 45.0:
                carry(one, V((root.x, root.y, 0)) + mother.mouth(nod, nod * 0.55), yaw + pi / 2 * 0.9 - (pi / 2 * 0.9 + yaw - (-pi / 2 - 0.62)) * (1 - ease((t - 45.05) / 1.2)), ease((t - 45.05) / 0.55), t)
    elif mum:
        goal = V((track([(47.6, 2), (49.4, 1), (51, 2), (53, 7)], t), track([(47.6, -72), (49.4, -50), (50.6, -51), (53, -43)], t), track([(47.6, 24), (48.6, 23), (49.5, 19.6), (50.6, 21.5), (53, 19.5)], t)))
        yaw = pi / 2  # Straight in through the tunnel
        mother.place(V((0, 0, 0)), yaw)
        low, high = -1.5, 0.6
        for _ in range(24):
            nod = (low + high) / 2
            low, high = (nod, high) if mother.mouth(nod, nod * 0.55).z < goal.z else (low, nod)
        root = goal - mother.mouth(nod, nod * 0.55)
        root.z = 0
        mother.place(root, yaw)
        mother.pose(t, nod=nod, stretch=nod * 0.55, walk=0.5 * (1 - ease((t - 49) / 0.4)), prick=0.5)
        jaws = root + mother.mouth(nod, nod * 0.55)
        if t < 49.62:
            carry(one, jaws, pi / 2 + 0.75, 1 - ease((t - 49.5) / 0.12), t)
        else:
            k = ease((t - 50.4) / 2.4)
            jaws_down = V((0.5, -50, 6.2))
            down = jaws_down
            to, y2, p2, r2 = piled(0, 53)
            at = down.lerp(NEST + V((0, 3, 7)), k)
            shake = math.exp(-(t - 49.62) * 2.2)
            one.place(at + V((0, 0, 0.5 * shake * math.sin(t * 34))), pi / 2 + 0.75 * (1 - ease((t - 49.9) / 1.4)), track([(49.62, 0.35), (50.1, 0.0), (51, -0.35), (53, -0.1)], t), 0.12 * math.sin(t * 7) * (1 - k))
            one.pose(t, nod=0.5 * shake, look=0.5 * math.sin(t * 5) * (1 - k), walk=1.0 - 0.5 * k, tuck=0.35 * shake, seed=1)
    if t >= 53:
        sigh = 1 + 0.022 * math.sin((t - 53) * 2.4)
        for o, size in ring:
            o.scale = (size[0] * sigh, size[1] * sigh, size[2] * sigh)
        curl.location = NEST + V((0, 2, -5.5))
    # Which nest: whole, or opened for the landing
    for o in CLOSED:
        o.hide_render = 47.6 <= t < 53
    for o in OPENED:
        o.hide_render = not 47.6 <= t < 53
    # The draught
    d = hay.data
    for n, top, seed in hang:
        for q in range(n, n + 6):
            far = min(1, (top - still[q]).length / 12)
            d.vertices[q].co = still[q] + V((0.9 * math.sin(t * 5.1 + seed) + 0.7 * math.sin(t * 2.2 + seed * 2), 0.8 * math.sin(t * 3.7 + seed), 0)) * far
    d.update()
    for k, (c, a, b, sag) in enumerate(webs):
        for q, p in enumerate(c.splines[0].points):
            s = q / 15
            p.co = (*(a.lerp(b, s) + V((1.8 * math.sin(t * 2.9 + k), 1.4 * math.sin(t * 4.3 + k * 2), -sag + 0.8 * math.sin(t * 3.6 + k))) * 4 * s * (1 - s)), 1)
    inside.energy = 3.0e4 * track([(0, 0), (6.5, 0.02), (9.8, 1), (21, 1), (21.01, 0.45), (47.5, 0.45), (47.6, 0.6), (52.9, 0.6), (53, 1), (55, 0.9), (57.5, 0)], t)
    fill.energy = 2.2e4 * (47.6 <= t < 53)
    near.energy = 0.9e4 * track([(0, 0), (7.5, 0), (10, 1), (20.9, 1), (21, 0), (52.9, 0), (53, 1), (54.6, 1), (56.6, 0)], t)
    # The camera
    keys = next(k for until, k in SHOTS if t < until or until == 60)
    path = lambda j: V([glide([(q[0], q[j][i]) for q in keys], t) for i in range(3)])
    shake = V((math.sin(t * 1.1) * 0.25, 0, math.sin(t * 0.83 + 1) * 0.18)) * ease(t / 2) * ease((60 - t) / 2)
    cam.location = path(1) + shake
    cam.rotation_euler = (path(2) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = glide([(q[0], q[3]) for q in keys], t)
    cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = glide([(q[0], q[4]) for q in keys], t), 0.028


def carry(one, jaws, yaw, k, t):
    """Hang the pup from its neck: hind feet up, forelegs in."""
    one.place(V((0, 0, 0)), yaw, 0.62 * k, 0)
    nape = one.turn @ (V((0.20, 0, 0.40)) * one.size)
    at = jaws - nape + V((0, 0, 0.35 * math.sin(t * 7) * k))
    one.place(at if k > 0.02 else RIM, yaw, 0.62 * k, 0)
    one.pose(t, nod=-0.25 * k, tuck=k, walk=0, breath=0.02, seed=1)


r = scene.render
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = "BLENDER_EEVEE", 720, 1280, 100, FPS
scene.eevee.taa_render_samples = 16
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.6
OUT.mkdir(parents=True, exist_ok=True)
picked = ARGS[0] == "pick"
for f in [int(q) for q in ARGS[1:]] if picked else range(int(ARGS[0]), int(ARGS[1]) + 1):
    path = OUT / f"{f:04d}.png"
    if path.exists() and not picked:
        continue
    before((f - 1) / FPS)
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)
print("GRAY done", flush=True)
