"""Movement test: the furred mother walks in, lifts a pup by the scruff and leaves; or seven pups squirm in the nest. Free and local.

Run: blender -b --factory-startup -P tools/skeever/motion.py -- carry 50 24 1 156       clip, size %, samples, frames (first last)
     blender -b --factory-startup -P tools/skeever/motion.py -- pile 50 24 pick 1 40    chosen frames only
Writes pipeline/skeever/motion/<clip>/. The set is the grey film's; the animals come from rig.py.
"""

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve()
exec(compile((HERE.parent / "graybox.py").read_text(encoding="utf-8").split("# The family\n")[0], "graybox.py", "exec"))  # The cellar, den and lights
CLIP, SIZE, SAMPLES = ARGS[0], int(ARGS[1]), int(ARGS[2])
FRAMES = [int(q) for q in ARGS[4:]] if ARGS[3] == "pick" else list(range(int(ARGS[3]), int(ARGS[4]) + 1))
MODEL = HERE.parents[2] / "pipeline/skeever/model"
OUT = HERE.parents[2] / "pipeline/skeever/motion" / CLIP
OUT.mkdir(parents=True, exist_ok=True)
BIG, SMALL = 64.5, 16.4  # Model units to game units
DOWN = V((0, -1, 0))


class Beast:
    """A furred animal with its own skeleton. Model space: nose at the origin, body along +y."""

    def __init__(self, who):
        with bpy.data.libraries.load(str(MODEL / f"{who}_rig.blend")) as (there, got):
            got.objects = there.objects
        self.parts = [o for o in got.objects if o]
        for o in self.parts:
            scene.collection.objects.link(o)
        self.sort()

    def sort(self):
        self.arm = next(o for o in self.parts if o.type == "ARMATURE")
        self.skin = next(o for o in self.parts if o.type == "MESH" and not o.name.startswith("Eye"))
        self.coat = next(o for o in self.parts if o.type == "CURVES")
        self.bones = self.arm.pose.bones
        self.arm.rotation_mode = "QUATERNION"

    def twin(self):
        new = Beast.__new__(Beast)
        same = {o: o.copy() for o in self.parts}
        for o, k in same.items():
            scene.collection.objects.link(k)
            k.parent = same.get(o.parent)
            if o.parent:
                k.parent_type, k.parent_bone, k.matrix_parent_inverse = o.parent_type, o.parent_bone, o.matrix_parent_inverse
        new.parts = list(same.values())
        new.sort()
        new.skin.modifiers["Rig"].object = new.arm
        new.coat.data = self.coat.data.copy()
        new.coat.data.surface = new.skin
        return new

    def turn(self, name, x=0.0, y=0.0, z=0.0):
        self.bones[name].rotation_euler = (x, y, z)

    def shift(self, name, by):
        """Move a bone by a distance given in model directions."""
        q = self.bones[name]
        q.location = q.bone.matrix_local.to_3x3().inverted() @ V(by)

    def where(self, bone, point):
        """Where a point of the resting model ends up, worked out without redrawing the fur."""
        chain, q = [], self.bones[bone]
        while q:
            chain.append(q)
            q = q.parent
        m = Matrix()
        for q in reversed(chain):
            rest = q.bone.matrix_local if not q.parent else q.parent.bone.matrix_local.inverted() @ q.bone.matrix_local
            m = m @ rest @ Matrix.LocRotScale(q.location, q.rotation_euler, q.scale)
        return self.world() @ (m @ q_inverse(self.bones[bone]) @ V(point))

    def world(self):
        return Matrix.LocRotScale(self.arm.location, self.arm.rotation_quaternion, self.arm.scale)


def q_inverse(b):
    return b.bone.matrix_local.inverted()


STRIDE, STANCE = 35.0, 0.64
FEET = {"hindL": 0.0, "foreL": 0.27, "hindR": 0.5, "foreR": 0.77}  # The order a rat puts them down
HEEL = {"fore": V((0.094, 0.545, 0.075)) * BIG, "hind": V((0.128, 1.15, 0.155)) * BIG}
BALL_OF = {"fore": V((0.116, 0.480, 0.0)) * BIG, "hind": V((0.169, 1.04, 0.0)) * BIG}


def walk(m, gone, speed, t):
    """Paws stay where they land. The body rides over them: one roll and one bend of the spine each stride."""
    k = min(1, speed / 26)
    for name, late in FEET.items():
        f = (gone / STRIDE - late) % 1
        side, end = (1 if name[-1] == "L" else -1), name[:4]
        if f < STANCE:
            u = f / STANCE
            along, up = 0.5 - u, 0.0
            tilt = 0.55 * ease((u - 0.62) / 0.38)  # The heel peels off before the toes
        else:
            u = (f - STANCE) / (1 - STANCE)
            along, up = -0.5 + ease(u), (6.2 if end == "hind" else 5.4) * math.sin(pi * u) ** 1.2
            tilt = 0.55 * (1 - ease(u * 1.4)) - 0.30 * math.sin(pi * u) * (u > 0.4)
        tilt, up = tilt * (0.35 + 0.65 * k), up * (0.12 + 0.88 * k)
        forward = along * STRIDE * STANCE
        lever = HEEL[end] - BALL_OF[end]
        lever.x = 0
        lifted = Matrix.Rotation(tilt, 3, "X") @ lever - lever
        m.shift("foot." + name, V((0, -forward, up)) + lifted)
        m.turn("foot." + name, *foot_turn(m, "foot." + name, tilt))
    w = 2 * pi * gone / STRIDE
    m.turn("spine", 0, 0, 0.055 * k * math.sin(w + 0.6)), m.turn("chest", 0.02 * k * math.sin(2 * w), 0, -0.06 * k * math.sin(w))
    for i in range(1, 7):
        m.turn(f"tail{i}", 0.02 * math.sin(2 * w - i * 0.5) * k + (0.10 if i == 2 else 0), 0, (0.05 * k * math.sin(w - 0.7 * i) + 0.03 * math.sin(t * 1.3 - 0.6 * i)))
    return V((0.7 * k * math.sin(w), 0, 0.75 * k * math.cos(2 * w + 0.4) - 1.0))


def foot_turn(m, name, tilt):
    rest = m.bones[name].bone.matrix_local.to_3x3()
    return (rest.inverted() @ Matrix.Rotation(tilt, 3, "X") @ rest).to_euler()


def breathe(m, name, t, much=0.012, rate=2.2):
    k = 1 + much * math.sin(2 * pi * rate * t)
    m.bones[name].scale = (k, 1, k)


def lay(p, at, heading, pitch=0.0, roll=0.0, pivot=(0, 0.62, 0)):
    """Put a pup's middle at a place, facing along a heading."""
    q = Quaternion((0, 0, 1), heading + pi / 2) @ Quaternion((1, 0, 0), pitch) @ Quaternion((0, 1, 0), roll)
    p.arm.rotation_quaternion = q
    p.arm.location = V(at) - q @ (V(pivot) * SMALL)


def squirm(p, t, seed, much=1.0):
    """Blind paddling: the head hunts from side to side, the legs row out of step."""
    a = lambda rate, late=0.0: math.sin(rate * t + seed * 2.399 + late)
    p.turn("hips", 0, 0, 0.10 * much * a(1.9)), p.turn("chest", 0.03 * a(2.7), 0, 0.15 * much * a(1.9, -0.7))
    p.turn("neck", 0.06 + 0.12 * much * a(2.3, 0.4), 0, 0.18 * much * a(1.6, -1.2)), p.turn("head", 0.05 + 0.13 * much * a(2.9), 0.08 * much * a(1.3), 0.20 * much * a(1.6, -1.7))
    for i in range(1, 5):
        p.turn(f"tail{i}", 0, 0, 0.13 * a(1.7, -0.8 * i) + 0.08 * math.sin(seed))
    for i, n in enumerate(("fore1L", "fore1R", "hind1L", "hind1R")):
        p.turn(n, 0.20 * much * a(4.1, i * 1.9), 0, 0.10 * much * a(4.1, i * 1.9 + 1))
    for i, n in enumerate(("fore3L", "fore3R", "hind3L", "hind3R")):
        p.turn(n, 0.25 * much * a(4.1, i * 1.9 - 0.8))
    breathe(p, "chest", t + seed, 0.018, 1.9)


def paint_floor():
    """Worn, damp stone for the test."""
    N = STONE.node_tree
    s = N.nodes["Principled BSDF"]
    n, r, b = N.nodes.new("ShaderNodeTexNoise"), N.nodes.new("ShaderNodeValToRGB"), N.nodes.new("ShaderNodeBump")
    at = N.nodes.new("ShaderNodeNewGeometry")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.06, 9, 0.5, 0.5
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (0.030, 0.031, 0.033, 1), (0.105, 0.100, 0.092, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.32, 0.70
    N.links.new(at.outputs["Position"], n.inputs["Vector"]), N.links.new(n.outputs["Fac"], r.inputs[0]), N.links.new(r.outputs[0], s.inputs["Base Color"]), N.links.new(n.outputs["Fac"], b.inputs["Height"]), N.links.new(b.outputs[0], s.inputs["Normal"])
    s.inputs["Roughness"].default_value = 0.55


cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start, cam.data.clip_end, cam.data.dof.use_dof = 1, 3000, True


def film(at, look, lens, focus, stop):
    at, look = V(at), V(look)
    cam.location, cam.rotation_euler = at, (look - at).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = lens, focus, stop


if CLIP == "carry":
    paint_floor()
    for o in [o for o in scene.objects if o.name.startswith("Barrel") and (o.location - V((-86, -96, 0))).length < 9]:
        for q in [*o.children, o]:
            bpy.data.objects.remove(q)
    mum, one = Beast("mother"), Beast("pup")
    HEAD_ON = math.radians(-52)  # She comes towards us and to the right
    AHEAD = V((math.cos(HEAD_ON), math.sin(HEAD_ON), 0))
    STOP = V((6, -232, 0))  # Her nose when she stops
    COME = 72.0
    GRIP, UP, OFF = 3.25, 4.45, 4.65
    mum.arm.rotation_quaternion = Quaternion((0, 0, 1), HEAD_ON + pi / 2)
    JAWS = V((0, 0.034, 0.455)) * BIG  # Just below her front teeth
    NAPE = V((0, 0.50, 0.425)) * SMALL

    def gone(t):
        if t < OFF:
            return COME * track([(-1.2, -0.55), (0.0, 0.0), (1.75, 1.0)], t) if t < 0 else glide([(-0.6, -30.0), (0, 0), (1.0, 47), (1.55, 67), (1.95, COME)], t)
        return COME + glide([(OFF, 0), (OFF + 0.5, 9), (OFF + 1.1, 34), (OFF + 1.8, 66), (OFF + 2.4, 94)], t)

    def stoop(t, extra):
        """Head down to the floor and up again; extra is solved so that her teeth meet the pup exactly."""
        low = track([(2.35, 0), (GRIP - 0.08, 1), (GRIP + 0.32, 1), (UP + 0.1, 0)], t)
        sniff = track([(1.7, 0), (2.0, 1), (2.45, 1), (2.8, 0)], t)
        held = ease((t - GRIP - 0.3) / 0.7)
        s = gone(t)
        speed = (gone(t + 0.04) - gone(t - 0.04)) / 0.08
        at = walk(mum, s, speed, t)
        nib = math.sin(t * 21) * (sniff * 0.022 + 0.03 * track([(2.8, 0), (3.0, 1), (GRIP, 1), (GRIP + 0.15, 0)], t))
        mum.shift("hips", at + V((0, -2.5 * low, -3.2 * low)))
        mum.bones["hips"].rotation_euler = (-0.10 * low * extra, 0, 0)
        c = mum.bones["chest"].rotation_euler
        c.x -= 0.27 * low * extra
        mum.turn("neck", -0.12 - 0.42 * low * extra + 0.16 * held + 0.03 * math.sin(4 * pi * s / STRIDE + 1) * min(1, speed / 26), 0, 0.05 * sniff * math.sin(t * 4))
        mum.turn("head", -0.05 - 0.20 * low * extra - 0.16 * sniff + 0.10 * held + nib, 0, 0)
        for L, q in (("L", 1), ("R", -1)):
            mum.turn("ear" + L, -0.10 * low + 0.14 * sniff * math.sin(t * 7 + q), 0, q * (0.10 * sniff - 0.18 * low))
        breathe(mum, "spine", t, 0.010, 1.6)
        mum.arm.location = STOP - AHEAD * (COME - s)
        return mum.where("head", JAWS)

    a, b = 0.2, 2.2  # How far she has to bend
    for _ in range(24):
        k = (a + b) / 2
        if stoop(GRIP, k).z > NAPE.z + 0.4:
            a = k
        else:
            b = k
    BEND = (a + b) / 2
    HELD_AT = stoop(GRIP, BEND)
    LIES = HEAD_ON - 1.95  # Across her path, its face towards us
    print("MOTION bend", round(BEND, 3), "grip", [round(q, 1) for q in HELD_AT], flush=True)

    def pose(t):
        jaws = stoop(t, BEND)
        k = ease((t - GRIP - 0.10) / 1.1)
        droop = min(1.05 * k, math.asin(min(1, max(0, (jaws.z - NAPE.z - 0.6) / 13))))  # Its rump leaves the floor last, and never sinks in
        k = min(k, droop / 0.8)
        cry = 1 - ease((t - GRIP + 0.25) / 0.5)
        squirm(one, t, 1.0, 0.25 + 0.75 * cry)
        if cry > 0:
            one.bones["neck"].rotation_euler.x += 0.22 * cry * (0.6 + 0.4 * math.sin(t * 5))
        sway = 0.07 * math.sin(2 * pi * gone(t) / STRIDE - 0.7) * k + 0.10 * math.exp(-max(0, t - UP) * 2.2) * math.sin((t - UP) * 8) * k
        for n, x in (("chest", -0.22), ("neck", -0.28), ("head", -0.30), ("tail1", -0.55), ("tail2", -0.60), ("tail3", -0.45)):  # Goes limp and curls, as real pups do; its weight hangs from the scruff
            one.bones[n].rotation_euler.x += x * k
        for L in "LR":
            one.bones["fore1" + L].rotation_euler.x -= 0.30 * k
            one.bones["hind1" + L].rotation_euler.x -= 0.28 * k
            one.bones["hind2" + L].rotation_euler.x += 0.18 * k
        pull = 0.055 * SMALL * track([(GRIP - 0.05, 0), (GRIP + 0.15, 0.7), (GRIP + 0.5, 1)], t)
        one.shift("scruff", V((0, 0, pull)))
        one.arm.rotation_quaternion = Quaternion((0, 0, 1), LIES + pi / 2 + 0.45 * k + sway) @ Quaternion((1, 0, 0), -droop + sway * 0.6)
        one.arm.location = (0, 0, 0)
        hang = one.where("scruff", NAPE)
        on_floor = V((HELD_AT.x, HELD_AT.y, 0.15)) - one.arm.rotation_quaternion @ V((NAPE.x, NAPE.y, 0))
        in_jaws = jaws - hang
        one.arm.location = in_jaws if t >= GRIP else on_floor
        if GRIP <= t < GRIP + 0.2:  # The last hair's breadth is taken up, not jumped
            one.arm.location = on_floor.lerp(in_jaws, ease((t - GRIP) / 0.2))
        if 2.75 <= t < 4.5:
            near_at = HELD_AT + V((-30, -58, 7))
            film(near_at, HELD_AT + (V((jaws.x, jaws.y, 0)) - V((HELD_AT.x, HELD_AT.y, 0))) * 0.8 + V((-1.5, 0, 3.5 + 11 * ease((t - GRIP - 0.2) / 1.15))), 50, (HELD_AT - near_at).length - 3, 0.35)
        else:
            c = V((-52, -424, 34))
            look = STOP + V((-26, 20, 25)) + V((12, 0, 0)) * ease((t - 0.3) / 1.6) + V((14, -8, 0)) * ease((t - OFF) / 1.6)
            film(c, look, 50, (STOP - c).length, 0.9)

    light("AREA", (-150, -400, 130), (0, -220, 18), (1.0, 0.84, 0.66), 2.0e5, 60)
    light("AREA", (120, -90, 120), (0, -215, 20), (0.62, 0.80, 1.0), 3.6e5, 50)
    light("AREA", (90, -420, 40), (0, -230, 10), (1.0, 0.9, 0.8), 0.14e5, 90)
    inside.energy = near.energy = shaft.energy = hush.energy = 0
    next(o for o in scene.objects if o.type == "LIGHT" and o.data.energy > 1e6).data.energy = 2.2e5  # The cellar stays gloomy
else:
    first = Beast("pup")
    PILE = [(3, 118, 0, 2.75, 0.0), (-14, 127, 0, -0.35, 0.0), (17, 128, 0, -2.6, 0.0), (0, 132, 5.8, -1.35, 0.08), (-10, 143, 0.6, -0.5, 0.0), (11, 144, 1.0, -2.5, 0.0), (10, 138, 6.5, -2.0, -0.10)]
    pups = [first, *[first.twin() for _ in PILE[1:]]]
    for q in [q for q in scene.objects if q.name.startswith("Scrap")]:
        bpy.data.objects.remove(q)
    for q, k in ((SOFT, 0.42), (STRAW, 0.45), (HAY, 0.7)):
        c = q.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
        c.default_value = (*[w * k for w in c.default_value[:3]], 1)

    def pose(t):
        for i, (p, (x, y, up, head, roll)) in enumerate(zip(pups, PILE)):
            a = lambda rate, late=0.0: math.sin(rate * t + i * 2.399 + late)
            at = V((x + 1.1 * a(1.4), y + 0.9 * a(1.1, 1), 0))
            at.z = bowl_height(at.x, at.y) + 0.9 + up + 0.45 * a(2.0, 2)
            lay(p, at, head + 0.16 * a(1.2, 0.5), 0.05 * a(1.7), roll + 0.10 * a(1.3, 2))
            squirm(p, t, i + 1.0)
        film((-5, 82, 14), (1.5, 123, -6), 30, 38, 0.30)

    inside.energy, near.energy, shaft.energy, hush.energy = 1.3e4, 0, 3e3, 0
    light("AREA", (22, 104, 20), (3, 118, -6), (1.0, 0.78, 0.55), 1.9e4, 7)
    light("AREA", (-24, 134, 14), (3, 120, -5), (0.62, 0.80, 1.0), 2.6e4, 6)

r, c = scene.render, scene.cycles
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps, r.use_persistent_data = "CYCLES", 1080, 1920, SIZE, FPS, True
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for q in prefs.devices:
    q.use = q.type == "OPTIX"
c.device, c.samples, c.use_denoising, c.denoiser, c.denoising_use_gpu, c.max_bounces = "GPU", SAMPLES, True, "OPENIMAGEDENOISE", True, 10
scene.cycles_curves.shape = "RIBBONS"
scene.view_settings.view_transform, scene.view_settings.exposure = "AgX", 0.4
for f in FRAMES:
    path = OUT / f"{f:04d}.png"
    if path.exists() and ARGS[3] != "pick":
        continue
    start = time.time()
    pose((f - 1) / FPS)
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f"MOTION {CLIP} {f} {time.time() - start:.1f} s", flush=True)
