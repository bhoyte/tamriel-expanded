"""The Skeever film: all six shots with the furred animals in the real den. Free and local.

Run: blender -b --factory-startup -P tools/skeever/film.py -- 40 12 rough up          size %, samples, folder, first frame to last
     blender -b --factory-startup -P tools/skeever/film.py -- 40 12 rough down        last to first; run both and they meet
     blender -b --factory-startup -P tools/skeever/film.py -- 40 12 rough pick 1 240  chosen frames, drawn again
Writes pipeline/skeever/<folder>/<frame>.png, 24 a second for 60 seconds. Frames already there are skipped.
"""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "den.py").read_text(encoding="utf-8"), "den.py", "exec"))
HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "cast.py").read_text(encoding="utf-8"), "cast.py", "exec"))
exec(compile("#" + (HERE.parent / "graybox.py").read_text(encoding="utf-8").split("# Cameras.")[1].split("def piled")[0], "graybox.py", "exec"))  # The approved rails and cameras
SIZE, SAMPLES, OUT = int(ARGS[0]), int(ARGS[1]), HERE.parents[2] / "pipeline/skeever" / ARGS[2]
OUT.mkdir(parents=True, exist_ok=True)
FRAMES = {"up": list(range(1, 1441)), "down": list(range(1440, 0, -1))}.get(ARGS[3]) or [int(q) for q in ARGS[4:]]
CUTS = (21, 31, 43, 47.6, 52)
RIDE_OUT = [(52, 87), (53.4, 85.5), (55.2, 62), (56.5, 22), (57.4, -20), (60, -262)]  # A longer look at her face, and slower through the tunnel
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end, cam.data.dof.use_dof = 3000, True
sky = next(o for o in scene.objects if o.type == "LIGHT" and o.data.energy > 1e6).data
inside.color, inside.shadow_soft_size = (1.0, 0.80, 0.58), 12
WARM, COOL = (1.0, 0.80, 0.58), (0.66, 0.82, 1.0)
LAMPS = {  # Name: lamp, then its strength over time. Everything not listed at a time is off
    "her face at the hole": (light("AREA", (-9, 14, 17), (0, -40, 14), (0.90, 0.90, 1.0), 1, 5), [(39.4, 0), (41, 0.5e4), (42.99, 0.35e4), (43, 0)]),
    "nest warm": (light("AREA", (20, 100, 22), (1, 122, -6), WARM, 1, 8), [(5, 0), (7.5, 1.4e4), (9.5, 2.3e4), (20.99, 2.3e4), (21, 0), (47.59, 0), (47.6, 0.9e4), (51.99, 0.9e4), (52, 2.3e4), (57.4, 2.3e4), (58.2, 0)]),
    "nest cool": (light("AREA", (-26, 138, 16), (0, 124, -4), COOL, 1, 7), [(5, 0), (7.5, 0.8e4), (9.5, 2.0e4), (20.99, 2.0e4), (21, 0), (47.59, 0), (47.6, 2.4e4), (51.99, 2.4e4), (52, 0)]),
    "far wall": (light("AREA", (0, -300, 170), (0, -450, 60), (0.55, 0.75, 1.0), 1, 120), [(30.99, 0), (31, 1.5e6), (42.99, 1.5e6), (43, 4e5), (47.59, 4e5), (47.6, 0)]),
    "lantern on her": (light("AREA", (-58, -72, 46), (-2, -118, 28), (1.0, 0.76, 0.50), 1, 12), [(30.99, 0), (31, 2.8e4), (39, 2.8e4), (41, 1.6e4), (42.99, 1.6e4), (43, 0)]),
    "down the hole": (light("AREA", (1, 6, 20), (0, 60, -20), (0.62, 0.80, 1.0), 1, 14), [(20.99, 0), (21, 9e4), (30.99, 9e4), (31, 1.6e4), (41.5, 1.6e4), (43, 0.3e4), (43.01, 0)]),
    "bend": (light("AREA", (-7, 80, -4), (0, 58, -20), (0.75, 0.85, 1.0), 1, 6), [(20.99, 0), (21, 5e3), (30.99, 3e3), (31, 2.6e3), (42.99, 2.2e3), (43, 0)]),
    "her face below": (light("AREA", (13, 86, 5), (0, 54, -14), (0.86, 0.90, 1.0), 1, 7), [(42.99, 0), (43, 3.2e4), (47.59, 2.6e4), (47.6, 0)]),
    "eye": (light("AREA", (4, 152, 27), (0, 100, 6), (1.0, 0.86, 0.62), 1, 3), [(42.99, 0), (47.59, 0), (47.6, 0.9e4), (51.99, 0.9e4), (52, 0)]),
    "eye at rest": (light("AREA", (-2, 84, 15), (-14, 122, 2), (1.0, 0.86, 0.62), 1, 3), [(51.99, 0), (52, 1.4e4), (54.6, 1.4e4), (57, 0.5e4), (58.2, 0)]),
}

mum, first = Beast("mother"), Beast("pup")
if SIZE < 60:  # A rough cut does with fewer, thicker hairs
    for b in (mum, first):
        d = b.coat.data
        d.remove_curves(indices=[i for i in range(len(d.curves)) if i % 5 > 1])
        thick = np.empty(len(d.points), "f4")
        d.attributes["radius"].data.foreach_get("value", thick)
        d.attributes["radius"].data.foreach_set("value", thick * 1.5)
pups = [first, *[first.twin() for _ in range(6)]]
JAWS = V((0, 0.050, 0.512)) * BIG  # Behind her front teeth, so the loose skin hides them
NAPE = V((0, 0.50, 0.425)) * SMALL
CORE = 0.62 * BIG  # From her nose to her middle
seen = {}
FOLD = -1.05  # Ears laid back as she ducks into the hole
TEETH = [o for o in mum.parts if o.name.startswith("Tooth")]
assert len(TEETH) == 4
for o in TEETH:  # Dull, not polished
    s = o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs
    s["Roughness"].default_value, s["Specular IOR Level"].default_value = 0.55, 0.33


def show(b, yes):
    if seen.get(id(b)) != yes:
        seen[id(b)] = yes
        for o in b.parts:
            o.hide_render = o.hide_viewport = not yes


# The litter. Middle of each pup from the middle of the heap, heading, height, tilt of nose, roll
HEAP = [(-1, -11.5, 2.95, 0.0, 0.00, 0.0), (-12.5, -3, 0.45, 0.3, 0.05, 0.10), (12.5, -4, 2.45, 0.3, 0.05, -0.10), (-8, 8.5, -0.75, 1.0, 0.08, 0.0), (9, 8.5, -2.35, 1.0, 0.08, 0.0), (0.5, 1.5, -1.25, 5.6, -0.10, 0.12), (3.5, 9.5, -1.9, 6.6, -0.16, -0.15)]
MIDDLE = V((0, ROOM.y - 6, 0))
TRADES = [(11.6, 15.6, 5, 1), (15.2, 19.4, 6, 2)]  # From, to, and which two change places: one burrows, the other climbs
REST = [(5, -13, 2.7, 0.0, 0.0, 0.0), (-9, -10, 0.55, 0.3, 0.0, 0.1), (15, -5, 2.2, 0.6, 0.0, 0.0), (-3, -3, -0.3, 3.4, -0.05, 0.1), (8, 0, 2.9, 3.8, 0.0, -0.1), (17, 5, 2.6, 1.6, 0.0, 0.0), (1, 5, 0.9, 3.0, 0.08, 0.0)]


def slot(i, t):
    """Where pup i belongs in the heap at a moment, trades included."""
    def blend(p, q, k):
        turn = (q[2] - p[2] + pi) % (2 * pi) - pi
        return tuple(a + (b - a) * k for a, b in zip(p[:2], q[:2])) + (p[2] + turn * k,) + tuple(a + (b - a) * k for a, b in zip(p[3:], q[3:]))
    here = HEAP[i]
    for a, b, high, low in TRADES:
        k = ease((t - a) / (b - a))
        if i == high:  # Nose first, down between the others
            x, y, h, up, nose, roll = blend(HEAP[high], HEAP[low], k)
            here = x, y, h, up - 1.6 * math.sin(pi * k), nose + 0.36 * math.sin(pi * k), roll
        elif i == low:
            x, y, h, up, nose, roll = blend(HEAP[low], HEAP[high], k)
            here = x, y, h, up + 3.2 * math.sin(pi * k), nose - 0.26 * math.sin(pi * k), roll
    return here


def settle(p, place, t, i, much, stir=1.0):
    a = lambda rate, late=0.0: math.sin(rate * t + i * 2.399 + late)
    x, y, head, up, nose, roll = place
    at = MIDDLE + V((x + 0.7 * stir * a(1.4), y + 0.6 * stir * a(1.1, 1), 0))
    at.z = bowl_height(at.x, at.y) + 1.0 + up + 0.3 * stir * a(2.0, 2)
    lay(p, at, head + 0.12 * stir * a(1.2, 0.5), nose + 0.04 * stir * a(1.7), roll + 0.08 * stir * a(1.3, 2))
    squirm(p, t, i + 1.0, much)


def limp(p, k):
    """Carried pups curl up: hind feet to the belly, forelegs to the chest, tail under."""
    for n, x in (("chest", -0.32), ("neck", -0.32), ("head", -0.35), ("tail1", -0.7), ("tail2", -0.8), ("tail3", -0.7)):
        p.bones[n].rotation_euler.x += x * k
    for L, s in (("L", 1), ("R", -1)):
        for n, x, z in (("fore1", 0.25, -0.45), ("fore2", 0.9, 0), ("fore3", 0.5, 0), ("hind1", 0.70, -0.45), ("hind2", -0.9, 0), ("hind3", 0.4, 0)):
            q = p.bones[n + L].rotation_euler
            q.x, q.z = q.x + x * k, q.z + z * s * k


def hang(p, jaws, heading, droop, k):
    """Hold the pup by the loose skin of its neck, exactly between her jaws."""
    limp(p, k)
    p.shift("scruff", V((0, 0, 0.055 * SMALL * k)))
    p.arm.rotation_quaternion = Quaternion((0, 0, 1), heading + pi / 2) @ Quaternion((1, 0, 0), -droop)
    p.arm.location = (0, 0, 0)
    p.arm.location = jaws - p.where("scruff", NAPE)


def lost(t):
    """The one that slips: over the lip, down to the bend, and there it calls."""
    y = glide([(21, 98), (22.4, 90), (24.2, 69), (25.6, RIM.y)], t)
    going = 1 - ease((t - 24.8) / 0.9)
    call = track([(31, 0), (31.8, 1), (42.6, 1), (43.6, 0.1)], t) * (0.5 + 0.5 * math.sin(t * 3.4))
    tired = track([(25, 1.0), (30, 0.7), (43, 0.4), (44.6, 0.1)], t)
    at = V((1.0 * math.sin(y / 9), y, floor(y) + 0.5)).lerp(RIM + V((0.5, -1.5, 0.6)), 1 - going)
    one = pups[0]
    lay(one, at, -pi / 2 + 0.3 * math.sin(y / 6) * going - 0.55 * ease((t - 26) / 4.5), 0.9 * SLOPE(y) * going, 0.35 * math.sin(pi * min(1, max(0, (t - 21.8) / 3))) * going)
    squirm(one, t, 1.0, 1.15 * going + 0.8 * tired * (1 - going))
    one.bones["neck"].rotation_euler.x += (0.12 + 0.34 * call) * (1 - going)
    one.bones["head"].rotation_euler.x += (0.06 + 0.26 * call) * (1 - going)


lost(45.0)
NIPPED = pups[0].where("scruff", NAPE)
DOWN_AT = V((0, 106, 0))
DOWN_AT.z = bowl_height(0, 106) + 1.0


def set_down():
    lay(pups[0], DOWN_AT, 0.75)
    for b in pups[0].bones:
        b.rotation_euler, b.location = (0, 0, 0), (0, 0, 0)
    return pups[0].where("scruff", NAPE)


LANDED = set_down()

# Her way across the cellar and up to the hole, walked through once to know how far she has gone
WAY = np.linspace(31, 43, 481)
mids_x = [glide([(31, 142), (33.1, 31), (38.9, 31), (41.0, 7), (43, 0)], q) for q in WAY]
mids_y = [glide([(31, -130), (33.1, -128), (38.9, -128), (41.0, -84), (43, -39)], q) for q in WAY]
FAR = np.r_[0, np.cumsum(np.hypot(np.diff(mids_x), np.diff(mids_y)))]
FACES = lambda t: glide([(31, pi), (33.2, pi - 0.35), (38.9, pi - 0.35), (41.1, pi / 2), (43, pi / 2)], t)


def free():
    """Everything back to rest before a new pose."""
    for b in mum.bones:
        b.rotation_euler, b.location, b.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)


def outside(t):
    free()
    gone = float(np.interp(t, WAY, FAR))
    speed = float(np.interp(t + 0.05, WAY, FAR) - np.interp(t - 0.05, WAY, FAR)) / 0.1
    nose, low = track([(35.0, 0), (36.2, 1), (38.6, 1), (39.4, 0)], t), ease((t - 39.6) / 2.4)
    listen = track([(32.8, 0), (33.3, 1), (39.0, 1), (40, 0.4)], t)
    at = walk(mum, gone, speed, t)
    mum.shift("hips", at + V((0, -2 * low, -11 * low)))
    mum.turn("chest", -0.10 - 0.28 * low, 0, 0.05 * math.sin(t * 1.3))
    mum.turn("neck", -0.34 + 0.10 * nose - 0.30 * low, 0, 0.10 * nose * math.sin(t * 2.2) - 0.16 * listen * (1 - nose))
    mum.turn("head", 0.10 + 0.20 * nose + 0.025 * nose * math.sin(t * 21) - 0.05 * low, 0, 0)
    for L, q in (("L", 1), ("R", -1)):
        mum.turn("ear" + L, 0.12 * listen + 0.05 * math.sin(t * 6 + q) + FOLD * low, 0, (-0.10 * listen + 0.35 * low) * q)
    breathe(mum, "spine", t, 0.010, 1.6)
    way = FACES(t)
    mum.arm.scale = (1 - 0.14 * low, 1, 1 - 0.18 * low)
    mum.arm.rotation_quaternion = Quaternion((0, 0, 1), way + pi / 2)
    mum.arm.location = V((np.interp(t, WAY, mids_x), np.interp(t, WAY, mids_y), 0)) + V((math.cos(way), math.sin(way), 0)) * CORE


def reach(goal, pitch, bend, neck, head, look, t, step):
    """Squeezed into the tunnel, her jaws exactly on the goal."""
    free()
    at = walk(mum, step, 14 if step else 0, t)
    mum.shift("hips", at + V((0, -2.5 * bend, -6 - 2 * bend)))
    mum.turn("chest", -0.14 * bend), mum.turn("neck", neck, 0, look), mum.turn("head", head, 0, 0.5 * look)
    for L, q in (("L", 1), ("R", -1)):
        mum.turn("ear" + L, (0.36 if t >= 47.6 else -0.36) + 0.05 * math.sin(t * 5 + q), 0, -0.10 * q)
    breathe(mum, "spine", t, 0.010, 1.8)
    mum.arm.scale = (0.84, 1, 0.80)
    mum.arm.rotation_quaternion = Quaternion((0, 0, 1), pi) @ Quaternion((1, 0, 0), pitch)
    mum.arm.location = (0, 0, 0)
    mum.arm.location = goal - mum.where("head", JAWS)


def fetch(t):
    """Down the tunnel to it, then up past us with it."""
    k, climb = ease((t - 41.4) / 3.3), ease((t - 45.8) / 2.0)
    lift = ease((t - 45.05) / 0.9)
    goal = NIPPED + V((1.5, -52, 27)) * (1 - k) + V((0, 0, 3.5 * math.sin(pi * k))) + V((-1.5 * climb, 17 * climb, 6.5 * lift + 11 * climb))
    nib = 0.03 * math.sin(t * 21) * track([(44.2, 0), (44.5, 1), (44.9, 1), (45.05, 0)], t)
    reach(goal, -0.42 + 0.36 * climb, k * (1 - 0.5 * lift), -0.12 - 0.30 * k + 0.16 * lift, -0.05 - 0.12 * k + 0.08 * lift + nib, 0.10 * math.sin(t * 1.4) * (1 - k), t, 40 * k + 26 * climb)
    lost(min(t, 45.0))
    if t >= 45.0:
        held = ease((t - 45.0) / 0.9)
        for b in pups[0].bones:  # It goes still the moment she has it
            b.rotation_euler = [q * (1 - held) for q in b.rotation_euler]
        sway = held * math.sin((t - 45.6) * 5.2)  # It swings a little with each step she takes
        hang(pups[0], goal, -pi / 2 - 0.55 - 0.85 * held + 0.10 * sway, 1.05 * held + 0.05 * held * math.sin((t - 45.3) * 5.2), held)
        pups[0].bones["hips"].rotation_euler.z += 0.07 * held * math.sin((t - 45.9) * 5.2)
        breathe(pups[0], "chest", t, 0.02, 1.9)


def land(t):
    """Up through the floor of the nest: she sets it down, and it digs back in."""
    off = V([track([(47.6, q[0]), (48.7, q[1]), (49.5, 0), (49.62, 0), (50.8, q[2]), (52, q[3])], t) for q in ((1, 0, -1, 2), (-22, -4, -3, -1), (3, 9, 7, 6))])
    low = track([(47.9, 0), (49.5, 1), (49.7, 1), (50.8, 0.35), (52, 0.5)], t)
    lick = track([(50.6, 0), (50.9, 1), (51.8, 1)], t)
    goal = LANDED + off
    reach(goal, 0.30 - 0.22 * low, low, 0.02 - 0.34 * low, 0.02 - 0.16 * low + 0.05 * lick * math.sin(t * 9), 0.06 * math.sin(t * 1.7), t, 18 * ease((t - 47.6) / 1.4))
    one = pups[0]
    held = 1 - ease((t - 48.8) / 0.7)
    if t < 49.55:
        for b in one.bones:
            b.rotation_euler, b.location = (0, 0, 0), (0, 0, 0)
        hang(one, goal, 0.75, 1.05 * held, held)
        return
    k, shake = ease((t - 50.0) / 1.9), math.exp(-(t - 49.55) * 2.4) * ease((t - 49.55) / 0.15)
    x, y, head, up, nose, roll = HEAP[0]
    end = MIDDLE + V((x, y, 0))
    at = DOWN_AT.lerp(V((end.x, end.y, bowl_height(end.x, end.y) + 1.0)), k)
    lay(one, at + V((0, 0, 0.35 * shake * math.sin(t * 34))), 0.75 + (1.35 - 0.75) * k, -0.10 * k, 0.12 * math.sin(t * 7) * (1 - k))
    squirm(one, t, 1.0, 1.2 * ease((t - 49.55) / 0.5))


SUNK = [0.0]


def rest(t):
    """Curled round them, her chin on the straw beside them."""
    free()
    mum.arm.scale = (1, 1, 1)
    mum.shift("hips", V((0, 0, -24)))
    for n, k in (("spine", 1), ("chest", 1.05), ("neck", 1.0), ("head", 0.8)):
        mum.turn(n, {"neck": -0.42, "head": 0.12}.get(n, -0.08), 0, 0.62 * k)
    for j in range(1, 7):
        mum.turn(f"tail{j}", 0.25 if j < 3 else 0, 0, -0.32)
    for L in "LR":
        mum.shift("foot.fore" + L, V((0, -6, 0))), mum.shift("foot.hind" + L, V((0, -10, 0)))
        mum.turn("ear" + L, 0.06 * math.sin(t * 1.9), 0, 0)
    breathe(mum, "spine", t, 0.022, 0.42), breathe(mum, "chest", t - 0.1, 0.016, 0.42)
    mum.arm.rotation_quaternion = Quaternion((0, 0, 1), -pi / 2)
    mum.arm.location = (0, 0, 0)
    middle = mum.where("chest", V((0, 0.55, 0.25)) * BIG)
    mum.arm.location = V((-9, 160, bowl_height(-9, 150) + 5 - SUNK[0])) - middle
    return mum.where("head", V((0, 0.10, 0.44)) * BIG)


while SUNK[0] < 16:  # Let her down into the straw until her chin rests on it
    chin = rest(52)
    if chin.z < bowl_height(chin.x, chin.y) + 1.5:
        break
    SUNK[0] += 0.5
print("FILM chin", [round(q, 1) for q in chin], "sunk", SUNK[0], flush=True)


def before(t):
    show(mum, 31 <= t and t < 58)
    for o in TEETH:  # Her lips close over the loose skin while she carries
        o.hide_render = not 31 <= t < 58 or 45.0 <= t < 49.6
    for i, p in enumerate(pups):
        show(p, (5 < t < 58) and (i == 0 or not 31 <= t < 47.6))
    if 4.5 < t < 58.5:
        for i, p in enumerate(pups):
            if t >= 52:
                settle(p, REST[i], t, i, 0.18, 0.25)
            elif i or not 21 <= t:
                settle(p, slot(i, min(t, 21)), t, i, 0.7)
    if 21 <= t < 43:
        lost(t)
    if 31 <= t < 43:
        outside(t)
    elif 43 <= t < 47.6:
        fetch(t)
    elif 47.6 <= t < 52:
        land(t)
    elif 52 <= t < 58:
        rest(t)
    for lamp, keys in LAMPS.values():
        lamp.energy = track(keys, t)
    sky.energy = 1.1e6 * track([(0, 0.8), (7, 0.8), (10, 0.5), (20.99, 0.5), (21, 0.4), (30.99, 0.4), (31, 0.5), (56, 0.5), (57.4, 0.8)], t)
    inside.energy = track([(0, 2e3), (5, 3e3), (7.5, 2.6e4), (9.5, 3.2e4), (20.99, 3.2e4), (21, 7e3), (23, 7e3), (25, 2.5e3), (47.59, 1.5e3), (47.6, 1.6e4), (51.99, 1.6e4), (52, 2.8e4), (57, 2.8e4), (58.2, 5e3), (60, 2e3)], t)
    shaft.energy = track([(0, 1.8e4), (6, 1.8e4), (9, 2e3), (20.99, 2e3), (21, 4e3), (30.99, 4e3), (31, 0), (55, 0), (57.4, 1.8e4)], t)
    near.energy, hush.energy = 0, 2.2e3 * track([(5, 0), (7.2, 3.2), (8.6, 2.6), (10.3, 0), (53.8, 0), (55.2, 2.2), (56.6, 2.2), (57.4, 0)], t)
    if t < 21 or t >= 52:
        at, look, lens, focus = ride(t)
        k = ease((at.y - 74) / 12)  # Settle into the framing of the nest
        at, lens = at.lerp(V((-6 if t < 21 else -3, at.y, 14)), k), lens + (7 if t < 21 else 3) * k
        look = look.lerp(V((0.5, 123, -7)) if t < 21 else V((-2, 128, -3)), k)
        focus, stop = focus + (36 - focus) * k, 0.06 + 0.24 * k
        shake = V((math.sin(t * 1.1) * 0.25, 0, math.sin(t * 0.83 + 1) * 0.18)) * ease(t / 2) * ease((60 - t) / 2)
        cam.data.clip_start = 5 + 9 * k
    else:
        if t < 31:
            keys = [(21, (-4, 27, -2), (1, 82, -6), 27, 52), (25, (-5, 29, -4), (1, 66, -14), 28, 34), (31, (-5, 31, -6), (0, 61, -17), 30, 30)]
            stop, cam.data.clip_start = 0.35, 8
        elif t < 43:
            keys = [(31, (-4.5, 87, -5.5), (0.2, 40, -7.6), 31, 32), (43, (-4.0, 86, -5.2), (0.2, 40, -7.4), 32, 36)]
            stop, cam.data.clip_start = 0.75, 13
        elif t < 47.6:
            keys = [(43, (-7, 88, -5), (0, 48, -11), 29, 40), (45.6, (-7, 89, -2), (0, 52, -9), 30, 30), (47.6, (-7, 98, 8), (0, 64, -1), 28, 28)]
            stop, cam.data.clip_start = 0.4, 10
        else:
            keys = [(47.6, (16, 153, 24), (0, 101, 1), 29, 58), (49.6, (15, 151, 18.5), (0, 105, 3), 31, 50), (52, (13, 150, 21), (0, 109, -1), 32, 46)]
            stop, cam.data.clip_start = 0.4, 9
        path = lambda j: V([glide([(q[0], q[j][i]) for q in keys], t) for i in range(3)])
        at, look, lens, focus = path(1), path(2), glide([(q[0], q[3]) for q in keys], t), glide([(q[0], q[4]) for q in keys], t)
        shake = V((math.sin(t * 1.1) * 0.15, 0, math.sin(t * 0.83 + 1) * 0.12))
    cam.location = at + shake
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = lens, focus, stop


r, c = scene.render, scene.cycles
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.use_persistent_data = "CYCLES", 1080, 1920, SIZE, FPS, True
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for q in prefs.devices:
    q.use = q.type == "OPTIX"
c.device, c.samples, c.use_denoising, c.denoiser, c.denoising_use_gpu, c.max_bounces = "GPU", SAMPLES, True, "OPENIMAGEDENOISE", True, 8
scene.cycles_curves.shape = "RIBBONS"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.4
if __name__ == "__main__":
    for f in FRAMES:
        path = OUT / f"{f:04d}.png"
        if path.exists() and ARGS[3] != "pick":
            continue
        start = time.time()
        before((f - 1) / FPS)
        r.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print(f"FILM {f} {time.time() - start:.1f} s", flush=True)
