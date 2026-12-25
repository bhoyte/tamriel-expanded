"""Grey version of the Skeever film: one cellar, simple shapes, all 60 seconds of staging. Free.

Run: blender -b --factory-startup -P tools/skeever/graybox.py -- 1 1440        frames from and to; finished ones are skipped
     blender -b --factory-startup -P tools/skeever/graybox.py -- pick 1 300 ...    just these, made again
Writes pipeline/skeever/gray/. gray_cut.py adds the voice, sound and words.

One unit is one game unit, about 1.43 cm. The den is dug in under the cellar wall behind the barrels: reviews/skeever_den_v3.md has the
design, its sources and what is our own reconstruction. Every shape here is ours. Pups are to their mother as ten-day-old rats are to theirs.

Sizes: the way in is 36 cm, the tunnel 42 cm and the nest 120 cm, a Norway rat's burrow scaled up to her 114 cm body.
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
NEST = V((0, 130, -7.0))  # Middle of the pile
RIM = V((0, 60, -23.7))  # The low bend, where one pup ends up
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


FUR, FACE, SKIN = paint("Mother", (0.17, 0.165, 0.16)), paint("Muzzle", (0.27, 0.25, 0.235)), paint("Skin", (0.36, 0.23, 0.20))
PALE = paint("Pale back", (0.50, 0.49, 0.47))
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
            self.body = [lump(r, (-0.24, 0, 0.25), (0.29, 0.19, 0.21), coat), lump(r, (0.0, 0, 0.27), (0.30, 0.165, 0.19), coat), lump(r, (0.20, 0, 0.29), (0.22, 0.15, 0.175), coat), lump(r, (-0.10, 0, 0.345), (0.40, 0.10, 0.125), PALE)]
            self.neck = pivot(r, (0.30, 0, 0.29))
            lump(self.neck, (0.06, 0, 0.0), (0.16, 0.115, 0.12), coat)
            self.head = pivot(self.neck, (0.15, 0, 0.015))
            lump(self.head, (0.06, 0, 0), (0.15, 0.092, 0.09), coat), lump(self.head, (0.20, 0, -0.024), (0.14, 0.046, 0.043), face), lump(self.head, (0.335, 0, -0.018), (0.018, 0.02, 0.016), SKIN)
            ear, eye, legs, thin = (-0.01, 0.075, 0.075), (0.125, 0.062, 0.03), ((0.22, 0.12, 0.2), (-0.27, 0.14, 0.2)), 0.045
        else:
            self.body = [lump(r, (-0.16, 0, 0.21), (0.32, 0.225, 0.205), coat), lump(r, (0.12, 0, 0.20), (0.26, 0.19, 0.18), coat)]
            self.neck = pivot(r, (0.24, 0, 0.23))
            self.head = pivot(self.neck, (0.04, 0, 0))
            lump(self.head, (0.12, 0, 0), (0.20, 0.145, 0.135), coat), lump(self.head, (0.31, 0, -0.03), (0.12, 0.066, 0.056), SKIN)
            ear, eye, legs, thin = (0.03, 0.12, 0.085), (0.205, 0.105, 0.03), ((0.17, 0.15, 0.14), (-0.27, 0.17, 0.14)), 0.052
        self.ears = []
        for s in (1, -1):
            e = pivot(self.head, (ear[0], s * ear[1], ear[2]))
            k = 1.4 if grown else 0.62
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

    def pose(self, t, nod=0.0, look=0.0, stretch=0.0, walk=0.0, tuck=0.0, prick=0.0, seed=0.0, breath=0.02, slim=1.0, crouch=0.0):
        self.neck.rotation_euler = (0, -stretch, look * 0.4)
        self.head.rotation_euler = (0, -nod, look * 0.6)
        for s, e in self.ears:
            e.rotation_euler = (0, -0.5 + 0.7 * prick, s * (0.7 - 0.6 * prick))
        for front, s, q in self.legs:
            step = math.sin(t * 9 + (0 if front == (s > 0) else pi) + seed) * 0.5 * walk
            q.rotation_euler = (0, step * (1 - tuck) + tuck * (0.95 if front else -1.45), 0)
            q.scale = (1, 1, 1 - 0.25 * tuck - crouch)
        k = 1 + breath * math.sin(t * (4 if self.grown else 9) + seed)
        for o, size in zip(self.body, self.sizes()):
            o.scale = (size[0], size[1] * k * slim, size[2] * k * slim)
        L, base = (0.85, (-0.5, 0, 0.2)) if self.grown else (0.52, (-0.46, 0, 0.16))
        for i, p in enumerate(self.tail.data.splines[0].points):
            k = i / 11
            sway = 0.10 * math.sin(t * 1.3 + k * 3 + seed) * k
            down = base[2] * (1 - (1 - k) ** 3) * 0.86
            loose = V((base[0] - L * k, sway, base[2] - down))
            under = V((base[0] - 0.05 * math.sin(k * pi) + 0.34 * k * k, 0, base[2] - 0.20 * math.sin(k * pi * 0.62)))
            p.co, p.radius = (*loose.lerp(under, tuck), 1), 1 - 0.8 * k

    def sizes(self):
        return [(0.29, 0.19, 0.21), (0.30, 0.165, 0.19), (0.22, 0.15, 0.175), (0.40, 0.10, 0.125)] if self.grown else [(0.32, 0.225, 0.205), (0.26, 0.19, 0.18)]

    def mouth(self, nod, stretch, look=0.0):
        """Where the jaws are, from the root, in world directions."""
        head = Euler((0, -stretch, look * 0.4)).to_matrix() @ (V((0.15, 0, 0.015)) + Euler((0, -nod, look * 0.6)).to_matrix() @ V((0.30, 0, -0.055)))
        return self.turn @ ((V((0.30, 0, 0.29)) + head) * self.size)


# The set. The cellar is at minus y, its wall stands at zero and the den lies behind it.
def lumpy(p, size, amount, seed=0.0):
    return noise.fractal(V(p) / size + V((seed, 0, 0)), 0.9, 2.1, 4) * amount


def block(v, f, at, half, square=0.35, rough=0.9, turn=0.0):
    """A worn stone: a ball pushed out towards a box."""
    n = len(v)
    push = lambda q: math.copysign(abs(q) ** square, q)
    for x, y, z in STUB[0]:
        flat = math.hypot(x, y) or 1
        q = V((push(x / flat) * flat**square * half[0], push(y / flat) * flat**square * half[1], push(z) * half[2]))
        q += q.normalized() * lumpy(q + V(at), 9, rough)
        v.append(V(at) + (q @ Matrix.Rotation(turn, 3, "Y")))
    f += [tuple(n + k for k in face) for face in STUB[1]]


STUB = ball(12)
v, f = [], []
y = 2.0
while y > -470:  # Flagstones, no two courses alike
    deep, x = rng.uniform(24, 40), -330 + rng.uniform(-30, 0)
    while x < 330:
        wide = rng.uniform(26, 62)
        block(v, f, (x + wide / 2, y - deep / 2, -4 + rng.uniform(-0.6, 0.5)), (wide / 2 - 0.9, deep / 2 - 0.9, 4), 0.16, 0.7)
        x += wide
    y -= deep
mesh("Floor", v, f, STONE)
mesh("Under", [(-900, -900, -2), (900, -900, -2), (900, 6, -2), (-900, 6, -2)], [(0, 1, 2, 3)], paint("Gap", (0.02, 0.022, 0.025)))

HOLE = 12.6  # Half the way in: 36 cm across
v, f, dark = [], [], ([], [])
z, row = 0.0, 0
while z < 330:
    high = (13, 14.5)[row] if row < 2 else 17 if row == 2 else rng.uniform(19, 30)
    for side in (1, -1):
        x = HOLE + 0.4 if row < 2 else 27 if row == 2 else 0 if side > 0 else rng.uniform(0, 20)
        if row > 2 and side < 0:
            x = 0
        while x < 340:
            wide = rng.uniform(24, 48)
            spot = side * (x + wide / 2), 9 + rng.uniform(-2, 1.6), z + high / 2
            to = dark if row < 3 and x < 30 else (v, f)  # Rubbed dark where she squeezes by
            block(*to, spot, (wide / 2 - 0.7, 9, high / 2 - 0.7), 0.30, 1.3)
            x += wide
    z += high
    row += 1
WALL = paint("Wall", (0.095, 0.098, 0.10), rough=0.8)
mesh("Wall", v, f, WALL)
mesh("Smeared stones", *dark, paint("Smeared", (0.04, 0.038, 0.036), rough=0.45))
v, f = [], []
block(v, f, (1, 5.5, 32.0), (27, 11, 5.6), 0.28, 1.2, 0.14)  # The slipped one
mesh("Slipped stone", v, f, paint("Slipped", (0.15, 0.155, 0.165), rough=0.75))
EARTH, PEBBLE = paint("Earth", (0.085, 0.056, 0.037), rough=0.95), paint("Pebble", (0.070, 0.058, 0.048), rough=0.85)
n, v = 72, []
for k in range(40):
    for j in range(n):
        a = 2 * pi * j / n
        x, z = 14 * math.cos(a), 11.5 + 14 * math.sin(a)
        r = 1 + (k / 39) ** 3 * 30 + 0.05 * lumpy((x, z, k), 5, 1)
        v.append((x * r, 11 - min(3, k * 0.6), 11.5 + (z - 11.5) * r))
mesh("Mortar", v, [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j) for k in range(39) for j in range(n)], EARTH)
COLLAR = [(11 + 1.2 * k, 14 + 0.45 * k) for k in range(12)]


far = mesh("Far end", [(-420, -470, -5), (420, -470, -5), (420, -470, 420), (-420, -470, 420)], [(0, 1, 2, 3)], paint("Far wall", (0.07, 0.12, 0.18), 1.0))

# The den, one hollow in the earth: a way in, a dip, a climb to the round nest, a larder and a plugged way out
PATH = [(-2, 11), (12, 9), (28, 1), (44, -9), (57, -13.4), (66, -13.4), (76, -7), (86, 2), (94, 5.6), (104, 7)]
mid = lambda y: glide(PATH, y)
wide_at = lambda y: track([(4, 12.6), (26, 14.7)], y)
floor = lambda y: mid(y) - 0.72 * wide_at(y)
ROOM = V((0, 130, 6))


def hollow():
    v, f = [], []

    def bubble(at, r):
        n = len(v)
        v.extend([V(at) + V((x * r[0], y * r[1], z * (r[2] if z > 0 else r[3]))) for x, y, z in BALL[0]])
        f.extend([tuple(n + k for k in q) for q in BALL[1]])

    for y in np.arange(0, 106, 1.5):
        bubble((1.2 * math.sin(y / 17), y, mid(y)), (wide_at(y),) * 4)
    for y in range(58, 86, 3):
        bubble((0, y, mid(y) + 6), (13.5,) * 4)
    bubble(ROOM, (42, 42, 28, 21))
    for k in np.linspace(0, 1, 12):
        bubble(V((-8, 40, -4)).lerp(V((-29, 43, 7)), k), ((7 + 6 * k),) * 4)
        bubble(V((14, 158, 17)).lerp(V((34, 194, 63)), k), (8.5,) * 4)
    o = mesh("Den", v, f, EARTH)
    m = o.modifiers.new("One skin", "REMESH")
    m.mode, m.voxel_size = "VOXEL", 1.3
    d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = d
    b = bmesh.new()
    b.from_mesh(d)
    for _ in range(3):
        bmesh.ops.smooth_vert(b, verts=b.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.normal_update()
    for q in b.verts:
        c = q.co
        c += q.normal * (lumpy(c, 13, 1.1) + lumpy(c, 3.5, 0.45, 7))
        if c.y < 92 and abs(c.x) < 15:
            c.z = max(c.z, floor(c.y) + lumpy((c.x, c.y, 0), 6, 0.7))
    bmesh.ops.delete(b, geom=[q for q in b.faces if q.calc_center_median().y < 8], context="FACES")
    b.to_mesh(d)
    b.free()
    d.shade_smooth()
    d.materials.clear()
    d.materials.append(EARTH)
    return o


den = hollow()
v = [(r * math.cos(a), y, (11.5 if k == 0 else mid(y)) + r * math.sin(a)) for k, (y, r) in enumerate(COLLAR) for a in np.linspace(0, 2 * pi, 48, endpoint=False)]
mesh("Collar", v, [(k * 48 + j, k * 48 + (j + 1) % 48, (k + 1) * 48 + (j + 1) % 48, (k + 1) * 48 + j) for k in range(11) for j in range(48)], EARTH)
SOFT, RAG = paint("Lining", (0.42, 0.34, 0.21)), [paint("Rag", c) for c in ((0.13, 0.07, 0.06), (0.08, 0.10, 0.13), (0.19, 0.16, 0.11))]


def strand(v, f, at, along, up, long, wide):
    side = along.cross(up).normalized() * wide
    bend = up * long * rng.uniform(-0.05, 0.10)
    n = len(v)
    v.extend([at - along * long / 2 - side, at - along * long / 2 + side, at + bend + side, at + bend - side, at + along * long / 2 + side * 0.5, at + along * long / 2 - side * 0.5])
    f.extend([(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4, n + 5)])


def strew(o, count, long, material, weigh, sink=0.5):
    faces = [(q.center.copy(), q.normal.copy(), q.area) for q in o.data.polygons]
    w = np.array([a * weigh(c) for c, _, a in faces])
    v, f = [], []
    for i in np.random.default_rng(3).choice(len(faces), count, p=w / w.sum()):
        c, up, _ = faces[i]
        if up.dot(c - (ROOM if c.y > 90 else V((0, c.y, mid(c.y))))) > 0:
            up = -up  # We only ever see the inside
        a = V([rng.gauss(0, 1) for _ in range(3)])
        strand(v, f, c + up * rng.uniform(0, sink) + V([rng.gauss(0, 0.5) for _ in range(3)]), (a - up * a.dot(up) * rng.uniform(0.92, 1)).normalized(), up, rng.uniform(*long), rng.uniform(0.07, 0.17))
    return mesh("Strands", v, f, material, False)


def bowl_height(x, y):
    r, front = math.hypot(x, y - ROOM.y), max(0, (ROOM.y - y) / 42)
    return -13.5 + (11.5 - 3.5 * front**4) * min(1, r / 31) ** 2.2 - 0.12 * max(0, r - 31) ** 1.6


n = 70
v = [(r * math.cos(a), ROOM.y + r * math.sin(a), 0) for r in np.linspace(0, 41, n) for a in np.linspace(0, 2 * pi, n, endpoint=False)]
v = [(x, y, bowl_height(x, y) + lumpy((x, y, 0), 7, 1.0)) for x, y, _ in v]
bowl = mesh("Bowl", v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(n - 1) for j in range(n)], HAY)
strew(bowl, 9500, (4, 12), SOFT, lambda c: 0.35 if c.y < 128 else 1, 1.0)
strew(den, 2600, (6, 16), STRAW, lambda c: 1.0 if c.y > 92 and c.z < 13 else 0, 0.8)
strew(den, 230, (5, 13), STRAW, lambda c: 1.0 if 12 < c.y < 92 and c.z < mid(c.y) - 9 and abs(c.x) < 12 else 0, 0.8)
v, f = [], []
for q in np.random.default_rng(8).choice(len(den.data.polygons), 330):  # Stones in the earth
    q = den.data.polygons[q]
    low = q.center.z < mid(q.center.y) + 5 or abs(q.center.x) > 9  # None hanging in front of a camera
    if (q.center.y < 88 and low) or (q.center.y > 100 and q.center.z > 12):
        s = 0.4 + 1.9 * rng.random() ** 2.5
        block(v, f, q.center, (s, s * rng.uniform(0.6, 1), s * rng.uniform(0.5, 0.9)), 0.7, 0.3, rng.uniform(0, 3))
mesh("Stones in the earth", v, f, PEBBLE)
for k in range(26):  # Sacking and wool worked into the bowl
    a, r = rng.uniform(0, 2 * pi), rng.uniform(17, 33)
    x, y = r * math.cos(a), ROOM.y + r * math.sin(a)
    q = [V((x + math.cos(b) * rng.uniform(2, 6), y + math.sin(b) * rng.uniform(2, 6), 0)) for b in np.linspace(0, 2 * pi, 7)[:6]]
    mesh("Scrap", [(*c.xy, bowl_height(*c.xy) + 1.7) for c in q], [tuple(range(6))], RAG[k % 3], False)
for k in range(9):  # Larder: roots, grain and bones
    lump(None, (-28 + rng.uniform(-5, 5), 43 + rng.uniform(-5, 5), -3 + rng.uniform(0, 3)), [rng.uniform(1.6, 3.4) for _ in range(3)], paint("Hoard", rng.choice(((0.30, 0.13, 0.05), (0.32, 0.27, 0.18), (0.22, 0.07, 0.06)))))
for k in range(7):  # Rootlets
    y = rng.uniform(16, 26) if k < 4 else rng.uniform(60, 74)
    c = bpy.data.curves.new("Root", "CURVE")
    c.dimensions, c.bevel_depth = "3D", rng.uniform(0.10, 0.28)
    sp = c.splines.new("POLY")
    sp.points.add(7)
    x, long = rng.choice((-1, 1)) * rng.uniform(7, 10), rng.uniform(2, 4)
    for i, p in enumerate(sp.points):
        p.co = (x + 1.2 * math.sin(i + k), y + 0.9 * math.sin(i * 0.8 + k * 2), mid(y) + math.sqrt(max(0, wide_at(y) ** 2 - x * x)) + 0.6 - long * i / 7, 1)
    c.materials.append(HAY)
    scene.collection.objects.link(bpy.data.objects.new("Root", c))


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


barrel((-58, -34, 0)), barrel((57, -31, 0), high=92, wide=28), barrel((-112, -42, 0), high=74), barrel((116, -36, 0)), barrel((-86, -96, 0), high=70, wide=24)
# What she has thrown out: a fan of earth with straw in it
fan = lambda x, y: 7.0 * math.exp(-((x / 24) ** 2) - ((y + 17) / 16) ** 2) + 1.2 * math.exp(-((x / 40) ** 2) - ((y + 20) / 26) ** 2)
n = 90
v = [(x, y, 0) for y in np.linspace(-78, 13, n) for x in np.linspace(-62, 62, n)]
v = [(x, y, -1.2 + fan(x, y) * (1 - 0.75 * math.exp(-((x / 11) ** 2))) * (1 + lumpy((x, y, 0), 5, 0.35)) + lumpy((x, y, 3), 2.5, 0.3)) for x, y, _ in v]
mesh("Thrown earth", v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], EARTH)
v, f = [], []
for _ in range(260):
    x, y = rng.gauss(0, 24), -10 - abs(rng.gauss(0, 22))
    s = 0.35 + 1.1 * rng.random() ** 3
    block(v, f, (x, y, max(0, fan(x, y) * (1 - 0.75 * math.exp(-((x / 11) ** 2))) - 1) + s * 0.4), (s, s * 0.8, s * 0.7), 0.7, 0.3)
mesh("Clods", v, f, EARTH)
v, f = [], []
for _ in range(260):
    x, y = rng.gauss(0, 20), -4 - abs(rng.gauss(0, 24))
    b = rng.uniform(0, 2 * pi)
    strand(v, f, V((x, y, max(0, fan(x, y) * (1 - 0.75 * math.exp(-((x / 11) ** 2))) - 0.9) + 0.6)), V((math.cos(b), math.sin(b), rng.uniform(-0.06, 0.12))).normalized(), V((0, 0, 1)), rng.uniform(7, 20), rng.uniform(0.10, 0.22))
hang = []
for k in range(20):  # A few stalks caught on the slipped stone; they tremble in the draught
    x = rng.choice((-1, 1)) * rng.uniform(3, 12)
    top = V((x, -1 + rng.uniform(-3, 3), 27.5 - 0.02 * x * x + 0.14 * x))
    hang.append((len(v), top, rng.uniform(0, 6.28)))
    down = V((rng.uniform(-0.7, 0.7), rng.uniform(-0.5, 0.1), -1)).normalized()
    long = rng.uniform(4, 9)
    strand(v, f, top + down * long / 2, down, V((0, -1, 0)), long, rng.uniform(0.10, 0.2))
hay = mesh("Loose strands", v, f, STRAW, False)
still = [V(q) for q in v]

webs = []
for a, b, sag in ((V((-34, -28, 76)), V((-12, 0, 46)), 5), (V((-33, -30, 60)), V((-6, 0, 58)), 6), (V((-32, -26, 44)), V((-18, 0, 30)), 3), (V((31, -30, 82)), V((16, 0, 60)), 4)):
    c = bpy.data.curves.new("Web", "CURVE")
    c.dimensions, c.bevel_depth = "3D", 0.13
    c.splines.new("POLY").points.add(15)
    c.materials.append(WEB)
    o = bpy.data.objects.new("Web", c)
    scene.collection.objects.link(o)
    webs.append((c, a, b, sag))


def rod(points, thick):
    c = bpy.data.curves.new("Rod", "CURVE")
    c.dimensions, c.bevel_depth = "3D", thick
    sp = c.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*q, 1)
    c.materials.append(IRON)
    scene.collection.objects.link(bpy.data.objects.new("Rod", c))


L = V((74, -16, 148))  # A caged lantern on a bracket
lump(None, L, (3.2, 3.2, 5), LAMP)
rod([L + V((0, 18, 26)), L + V((0, 0, 26)), L + V((0, 0, 13))], 1.1), rod([L + V((0, 18, 8)), L + V((0, 2, 26))], 0.8)
for k in range(6):
    a = 2 * pi * k / 6
    rod([L + V((math.cos(a) * 3, math.sin(a) * 3, 13)), L + V((math.cos(a) * 8, math.sin(a) * 8, 8)), L + V((math.cos(a) * 8, math.sin(a) * 8, -9))], 0.55)
for z, r in ((8, 8), (-9, 8), (13, 3)):
    rod([L + V((math.cos(2 * pi * k / 16) * r, math.sin(2 * pi * k / 16) * r, z)) for k in range(17)], 0.9)


# Light: cold in the cellar, a little warmth kept in the nest
def light(kind, at, to, colour, power, size=1.0):
    d = bpy.data.lights.new("Light", kind)
    d.color, d.energy = colour, power
    if kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new("Light", d)
    scene.collection.objects.link(o)
    o.location, o.rotation_euler = at, (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()
    return d


COLD, WARM = (0.55, 0.75, 1.0), (1.0, 0.72, 0.42)
light("AREA", (-170, -260, 230), (0, -20, 10), COLD, 1.1e6, 110)
light("POINT", L - V((0, 6, 0)), (0, 0, 0), (1.0, 0.55, 0.22), 1.6e5, 6)
shaft = light("AREA", (2, -26, 25), (0, 56, -16), COLD, 1, 16)
hush = light("POINT", (6, 72, 2), (0, 0, 0), COLD, 1, 5)
inside = light("POINT", (8, 128, 27), (0, 0, 0), WARM, 1, 9)
near = light("POINT", (6, 95, 14), (0, 0, 0), (1.0, 0.74, 0.46), 1, 6)
world = bpy.data.worlds.new("Air")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.016, 0.022, 0.030, 1)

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
rest = pivot(curl, (-13, -2, 14.5))
rest.rotation_euler = (0, 0.20, -0.27 * pi)
lump(curl, (-23, 0, 11.5), (12, 9, 9.5), FUR, (0, 0, -0.5))
lump(rest, (4, 0, 0), (12, 7.6, 7.4), FUR), lump(rest, (16, 0, -1.7), (11, 3.9, 3.6), FACE), lump(rest, (26.4, 0, -1.2), (1.4, 1.6, 1.3), SKIN)
for s in (1, -1):
    lump(rest, (-1, s * 6.4, 9.6), (1.3, 5.4, 6.4), SKIN, (0, -0.3, s * 0.5)), lump(rest, (9.5, s * 5.6, 2.2), (2.6, 0.8, 0.5), DARK, (0, 0.2, -s * 0.35))
CURLED = [curl, *[o for o in curl.children_recursive]]

cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start, cam.data.clip_end, cam.data.dof.use_dof = 1, 3000, True


# Cameras. The first and last shots ride one rail: over the flagstones, in at the hole, down the dip and up to the nest.
RIDE_IN = [(0, -262), (4.2, -120), (7.6, -8), (9.0, 42), (10.6, 78), (21, 90)]
RIDE_OUT = [(53, 87), (54.3, 85), (55.6, 62), (56.6, 22), (57.4, -20), (60, -262)]
SHOTS = [  # Until, then camera keys: seconds, where it is, what it looks at, lens, distance in focus
    (31, [(21, (-4, 27, -2), (1, 82, -6), 27, 52), (25, (-5, 29, -4), (1, 66, -14), 28, 34), (31, (-5, 31, -6), (0, 61, -17), 30, 30)]),
    (43, [(31, (-3, 84, -7), (1, 40, -8.5), 29, 26), (37, (-3, 84, -7), (1, 40, -8), 29, 26), (38.2, (-3, 84, -6.8), (1, 40, -7.5), 29, 120), (43, (-3, 85, -6), (0, 40, -7.5), 29, 50)]),
    (47.6, [(43, (-6, 84, -6), (1, 48, -11), 27, 27), (45.6, (-6, 87, -2), (1, 52, -9), 27, 28), (47.6, (-5, 95, 6), (1, 62, -3), 26, 28)]),
    (53, [(47.6, (13, 156, 22), (0, 100, -1), 24, 62), (49.8, (12, 154, 21), (0, 102, -2), 25, 56), (53, (10, 152, 19), (0, 108, -3), 26, 46)]),
]


def ride(t):
    """Where the rail camera is, what it looks at, lens and focus."""
    y = glide(RIDE_IN if t < 21 else RIDE_OUT, t)
    settle = ease((y - 64) / 22)
    height = 13.5 if y < 0 else mid(y) + 1.0 + 6.5 * ease((y - 42) / 26)
    if t < 21:
        settle_x = 1.2 * math.sin(t * 0.5) * settle
    else:
        settle_x = -7 * settle
    ahead = V((0, y + 34, mid(max(-2, y + 34)) - 1))
    wide = V((4, 0, 52)).lerp(V((0, 0, 14)), ease((y + 250) / 205))
    look = wide if y < -40 else wide.lerp(ahead, ease((y + 40) / 44))
    look = look.lerp(V((0 if t < 21 else -3, 130, -5)), ease((y - 46) / 30))
    return V((settle_x, y, height)), look, glide([(-262, 25), (-20, 24), (44, 20), (90, 22)], y), glide([(-262, 262), (-60, 62), (0, 34), (54, 40), (90, 40)], y)


SLOPE = lambda y: math.atan2(floor(y + 5) - floor(y - 5), 10)


def piled(i, t):
    """Each pup dives through the middle of the pile, comes out low at the side and climbs back: they trade places."""
    a = 2 * pi * (i * 3 % 7 / 7 + 0.055 * t + 0.010 * math.sin(t * 1.7 + i * 2))
    way = 2 * pi * i / 7 + 0.35 * math.sin(t * 0.31 + i)
    out, up = 9.5 + 5.6 * math.cos(a) - 5 * max(0, math.sin(a)), 3.6 + 5.0 * math.sin(a)
    at = NEST + V((math.cos(way) * out * 1.1, math.sin(way) * out * 0.9, up))
    dive = 0.42 * math.cos(a) if math.cos(a) < 0 else 0.10 * math.cos(a)  # Nose down on the way in
    return at, way + pi + 0.55 * math.sin(a * 0.5 + i), dive, 0.25 * math.sin(t * 1.3 + i * 1.9)


def reach(goal, yaw, pitch, nod, stretch):
    """Put her where her jaws meet the goal."""
    mother.place(V((0, 0, 0)), yaw, pitch)
    root = goal - mother.mouth(nod, stretch)
    mother.place(root, yaw, pitch)
    return root


def before(t):
    # The pups
    for i, p in enumerate(pups):
        at, yaw, pitch, roll = piled(i, t)
        busy = 0.55
        if t > 53:  # Settled against her
            a = 2 * pi * i / 7
            at, yaw, pitch, roll = NEST + V((math.cos(a) * 9.5, math.sin(a) * 7 + 2, 3.4 + (i % 3) * 1.6)), a + pi / 2 + 0.4, 0.05, 0.2 * math.sin(i)
            busy = 0.04
        p.place(at, yaw, pitch, roll)
        p.pose(t, nod=0.15 * math.sin(t * 1.9 + i), look=0.35 * math.sin(t * 1.1 + i * 2), walk=busy, seed=i * 1.7)
    # The one that slips: over the lip of the bowl and down to the bend
    one = pups[0]
    if 21 <= t < 45:
        y = glide([(21, 98), (22.4, 90), (24.2, 69), (25.6, RIM.y)], t)
        going = 1 - ease((t - 24.8) / 0.9)
        call = track([(31, 0), (31.8, 1), (42.6, 1), (43.6, 0.2)], t) * (0.5 + 0.5 * math.sin(t * 3.4))
        tired = track([(25, 1.0), (30, 0.7), (43, 0.45)], t)
        slide = V((1.0 * math.sin(y / 9), y, floor(y) + 0.4)).lerp(RIM, 1 - going)
        one.place(slide + V((0, 0, 0.12 * math.sin(t * 9))), -pi / 2 + 0.3 * math.sin(y / 6) * going - 0.55 * ease((t - 26.0) / 4.5) + 0.06 * math.sin(t * 1.4) * (1 - going), -SLOPE(y) * going + (0.03 + 0.05 * call) * (1 - going), 0.4 * math.sin(pi * min(1, max(0, (t - 21.8) / 3))) * going)
        one.pose(t, nod=0.2 * going + (tired * 0.30 * math.sin(t * 2.3) + 0.42 * call) * (1 - going), look=tired * 0.7 * math.sin(t * 1.25) * (1 - going), walk=0.9 * going + 0.22 * tired * (1 - going), breath=0.045, seed=1)
    # Their mother
    mum = 30.9 < t < 53
    for o in [mother.root, *mother.root.children_recursive]:
        o.hide_render = not mum
    for o in CURLED:
        o.hide_render = t < 53
    if mum and t < 43:  # Out in the cellar, framed by the hole
        coming = ease((t - 39.4) / 3.5)
        nose = track([(35.4, 0), (36.6, 1), (39.0, 1), (40.2, 0.2)], t)
        x = track([(31, 135), (33.1, 40), (38.9, 38), (40.8, 4), (42, 1)], t)
        y = track([(39.2, -96), (40.6, -92), (43, -40)], t)
        yaw = track([(31, pi), (33.4, pi - 0.12), (38.9, pi - 0.2), (40.9, pi / 2)], t)
        mother.place(V((x, y, 0)), yaw)
        mother.pose(t, nod=-0.22 + 0.55 * nose + 0.05 * nose * math.sin(t * 11) - 0.30 * coming, stretch=0.10 + 0.16 * nose - 0.45 * coming, look=0.30 * nose * math.sin(t * 2.2), walk=0.8 * (1 - ease((t - 32.6) / 0.6)) + 0.8 * ease((t - 39) / 0.4), prick=track([(33.0, 0.1), (33.4, 1)], t))
    elif mum and t < 47.6:  # Down the tunnel to it, then up past us
        lift, climb = ease((t - 45.0) / 0.8), ease((t - 45.9) / 1.9)
        k = ease((t - 41.5) / 3.2)
        grip = RIM + V((-2.1, -3.4, 8.2))  # The loose skin behind its neck
        goal = V((0, 8, 8)).lerp(grip, k) + V((0, 0, 5 * math.sin(pi * k))) + V((-1.0 * climb, 16 * climb, 5.0 * lift + 9 * climb))
        pitch, nod, stretch = -0.42 + 0.34 * climb, -0.18 * k + 0.10 * lift, -0.10
        reach(goal, pi / 2, pitch, nod, stretch)
        mother.pose(t, nod=nod, stretch=stretch, walk=0.5 * (1 - ease((t - 44.4) / 0.4)) + 0.5 * climb, prick=0.45, slim=0.80, crouch=0.5)
        if t >= 45.0:
            held = ease((t - 45.05) / 0.55)
            carry(one, goal, -pi / 2 - 0.55 - 0.75 * climb, held, t)
    elif mum:  # Up through the floor of the nest, seen from inside
        goal = V((track([(47.6, 0), (49.4, -1), (53, 4)], t), track([(47.6, 84), (49.3, 103), (50.8, 101), (53, 106)], t), track([(47.6, 6), (48.7, 13), (49.5, 6.0), (50.6, 10), (53, 6)], t)))
        nod, stretch = track([(47.6, 0.1), (48.6, 0.0), (49.5, -0.62), (50.8, -0.35), (53, -0.45)], t), 0.05
        reach(goal, pi / 2, 0.34, nod, stretch)
        mother.pose(t, nod=nod, stretch=stretch, walk=0.5 * (1 - ease((t - 49) / 0.4)), prick=0.6, slim=0.80, crouch=0.5)
        if t < 49.62:
            carry(one, goal, 0.75, 1 - ease((t - 49.5) / 0.12), t)
        else:
            k = ease((t - 50.4) / 2.4)
            down = V((0, 105, bowl_height(0, 105) + 1.2))
            shake = math.exp(-(t - 49.62) * 2.2)
            at = down.lerp(NEST + V((0, -3, 6)), k)
            at.z += 3 * math.sin(pi * k)
            one.place(at + V((0, 0, 0.5 * shake * math.sin(t * 34))), track([(49.62, 0.75), (50.9, 1.45)], t), track([(49.62, 0.3), (50.1, 0.0), (51, 0.15), (53, -0.25)], t), 0.12 * math.sin(t * 7) * (1 - k))
            one.pose(t, nod=0.5 * shake, look=0.5 * math.sin(t * 5) * (1 - k), walk=1.0 - 0.5 * k, tuck=0.35 * shake, seed=1)
    if t >= 53:
        sigh = 1 + 0.022 * math.sin((t - 53) * 2.4)
        for o, size in ring:
            o.scale = (size[0] * sigh, size[1] * sigh, size[2] * sigh)
        curl.location = NEST + V((0, 2, -3.5))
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
    inside.energy = 3.0e4 * track([(0, 0.15), (6, 0.35), (9.5, 1), (20.99, 1), (21, 0.10), (43, 0.10), (47.59, 0.35), (47.6, 0.9), (55, 0.9), (57, 0.12), (60, 0.06)], t)
    near.energy = 0.7e4 * track([(0, 0.10), (5, 0.3), (8.4, 0.6), (10.6, 1), (20.99, 1), (21, 0), (43, 0), (43.1, 0.12), (46, 0.25), (47.6, 0.5), (52.99, 0.5), (53, 1), (54.6, 1), (56, 0)], t)
    shaft.energy = 1.5e4 * track([(0, 0.2), (6, 1.0), (10, 1.0), (20.9, 0.4), (21, 4.5), (31, 4.5), (31.01, 1.8), (43, 1.5), (44, 0.3), (47.6, 0.3), (56, 0.8), (60, 0.2)], t)
    hush.energy = 2.2e3 * track([(5, 0), (7.5, 1.4), (9.5, 1.2), (10.5, 0), (30.99, 0), (31, 1), (43, 1.2), (44.5, 2.4), (47.59, 2.4), (47.6, 0), (54.5, 0), (55.5, 3), (56.4, 5.5), (57, 5.5), (57.8, 0)], t)
    # The camera
    if t < 21 or t >= 53:
        at, look, lens, focus = ride(t)
        stop = 0.05
        shake = V((math.sin(t * 1.1) * 0.25, 0, math.sin(t * 0.83 + 1) * 0.18)) * ease(t / 2) * ease((60 - t) / 2)
    else:
        keys = next(k for until, k in SHOTS if t < until)
        path = lambda j: V([glide([(q[0], q[j][i]) for q in keys], t) for i in range(3)])
        at, look, lens, focus, stop = path(1), path(2), glide([(q[0], q[3]) for q in keys], t), glide([(q[0], q[4]) for q in keys], t), 0.07
        shake = V((math.sin(t * 1.1) * 0.15, 0, math.sin(t * 0.83 + 1) * 0.12))
    cam.location = at + shake
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = lens, focus, stop


def carry(one, jaws, yaw, k, t):
    """Hang the pup from its neck: hind feet up, forelegs in."""
    one.place(V((0, 0, 0)), yaw, 0.62 * k, 0)
    nape = one.turn @ (V((0.20, 0, 0.40)) * one.size)
    at = jaws - nape + V((0, 0, 0.35 * math.sin(t * 7) * k))
    one.place(at if t > 47 else RIM.lerp(at, min(1, k * 2.5)), yaw, 0.62 * k, 0)  # Taken up smoothly from where it lay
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
