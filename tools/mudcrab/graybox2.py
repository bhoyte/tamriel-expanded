"""Second grey box: she starts beside the male, crawls in, and never leaves that spot. One take goes from the bank to the hatch.

Run: blender -b --factory-startup -P tools/mudcrab/graybox2.py -- river [frames...]
Writes pipeline/mudcrab/gray2_river/. gray_cut2.py puts it together; the male's close view is reused from gray_him/.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

WHAT = sys.argv[sys.argv.index("--") + 1]
ONLY = [int(q) for q in sys.argv[sys.argv.index("--") + 2 :]]
code = (Path(__file__).parent / "brood.py").read_text(encoding="utf-8").replace("Path(__file__)", f"Path(r'{Path(__file__).parent / 'brood.py'}')")
code = code[: code.rindex('{"eggs": eggs')].replace('SHOT = sys.argv[sys.argv.index("--") + 1]', 'SHOT = "gray"')
if WHAT == "him":
    code = code.replace("bpy.ops.wm.read_factory_settings", "(lambda **k: None)")
FPS, W, DEEP = 24, 5.0, -40.0  # W: the river's surface, in centimetres above the ledge


def ease(k):
    k = min(1, max(0, k))
    return k * k * (3 - 2 * k)


def track(keys, t):
    """A smooth value between (seconds, value) keys."""
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            k = ease((t - a) / (b - a))
            return x + (y - x) * k
    return keys[-1][1]


def paint(o, colour):
    o.color = (*colour, 1) if len(colour) == 3 else colour


def shoot(seconds, out, before=None):
    scene = bpy.context.scene
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = "BLENDER_WORKBENCH", 1080, 1920, 50, FPS
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    s = scene.display.shading
    s.light, s.color_type, s.show_shadows, s.shadow_intensity, s.show_cavity = "STUDIO", "OBJECT", True, 0.35, True
    s.show_object_outline = False
    scene.display.render_aa = "8"
    out.mkdir(exist_ok=True)
    for f in ONLY or range(1, int(seconds * FPS) + 1):
        scene.frame_set(f)
        if before:
            before((f - 1) / FPS)
        r.filepath = str(out / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    print("GRAY", out.name, "done", flush=True)


def ground(x, y):
    """A dry bank, a slope into the water, and the flat bed where she stops."""
    return DEEP + (W + 5 - DEEP) * ease((y + 52) / 92) + 0.16 * max(0, y - 40) + 0.8 * math.sin(x * 0.11) * math.sin(y * 0.09)


def river():
    exec(code, globals())
    scene = bpy.context.scene
    rig, body = crab()
    hollow = chest()
    pivot = flap([(0, 0), (13.7, 0), (14.2, 7), (14.7, 3), (16.2, 57), (22.9, 57), (24.6, 3), (38, 3)], hollow)
    pile = np.array(pivot["pile"]).reshape(-1, 3)
    # One baby, made solid once and then copied
    old = set(scene.objects)
    newborn(lambda t: Matrix.Identity(4), lambda k, side, t: (1.0, Vector((1.2 * side, -0.55 + 0.5 * k, -0.6)) if k < 3 else Vector((0.62 * side, -1.05, -0.1))), [0], 1.05, True)
    bpy.context.view_layer.update()
    view = bpy.context.evaluated_depsgraph_get()
    parts = {True: ([], []), False: ([], [])}
    for o in [o for o in scene.objects if o not in old]:
        if o.type in ("MESH", "CURVE"):
            m = o.evaluated_get(view).to_mesh()
            v, f = parts[o.name.startswith("Newborn eye")]
            n = len(v)
            v += [tuple(o.matrix_world @ q.co) for q in m.vertices]
            f += [[n + i for i in q.vertices] for q in m.polygons]
    for o in [o for o in scene.objects if o not in old]:
        bpy.data.objects.remove(o, do_unlink=True)
    solid = []
    for eye, (v, f) in parts.items():
        m = bpy.data.meshes.new("Young eyes" if eye else "Young body")
        m.from_pydata(v, [], f)
        m.shade_smooth()
        solid.append((m, (0.03,) * 3 if eye else (0.97, 0.90, 0.72)))
    pick, young = random.Random(4), []
    for n in range(64):
        p = Vector(pile[pick.randrange(len(pile))]) + Vector((0, 1.7, 0))
        side, away = pick.uniform(-1, 1), pick.uniform(14, 62)
        young.append(dict(on=p, turn=pick.uniform(0, 6.28), go=19.7 + 2.4 * n / 64 + pick.uniform(0, 0.2), edge=Vector((side * 4.5, 1.2, LONG + 0.4)),
                          land=Vector((side * 7, pick.uniform(-31, -17), 0)), end=Vector((side * 62 + pick.uniform(-6, 6), pick.uniform(-88, -20), 0)), pace=pick.uniform(12, 19)))

    # Her body: a standing pose, eight moments of a walk, and the crouch over her brood
    names = {g.index: g.name for g in body.vertex_groups}
    claws = np.array([any(names[g.group][:3] in ("arm", "han", "fin") and g.weight > 0.01 for g in v.groups) for v in body.data.vertices])
    rest = np.empty(len(claws) * 3, "f4")
    body.data.vertices.foreach_get("co", rest)
    poses = {}
    UP = {"arm.L": (-45, 0, 14), "hand.L": (0, 75, 0), "finger.L": (0, 14, 0), "arm.R": (-42, 0, -14), "hand.R": (0, -70, 0), "finger.R": (0, -10, 0)}
    for key_, pose in (("shield", SHIELD), ("easy", EASED), ("raised", UP), ("snap", UP | {"finger.L": (0, -8, 0)})):
        for b in rig.pose.bones:
            b.rotation_mode, b.rotation_euler = "XYZ", (0, 0, 0)
        for n, turn in pose.items():
            rig.pose.bones[n].rotation_euler = [math.radians(q) for q in turn]
        bpy.context.view_layer.update()
        view = bpy.context.evaluated_depsgraph_get()
        posed = bpy.data.meshes.new_from_object(body.evaluated_get(view), preserve_all_data_layers=True, depsgraph=view)
        co = np.empty(len(claws) * 3, "f4")
        posed.vertices.foreach_get("co", co)
        poses[key_] = co.reshape(-1, 3).astype(float)
    body.modifiers.clear()
    body.vertex_groups.clear()
    legs = leg_parts(rest.reshape(-1, 3), body.data, claws)
    body.data = posed
    gone_faces = np.array([ring_of(q[0] * BIG, -q[1] * BIG) < 1.045 and q[2] * BIG < 3 for q in rest.reshape(-1, 3)])
    import bmesh
    b = bmesh.new()  # The finished film hides her flat chest with a see-through material; here it has to be cut away
    b.from_mesh(body.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if all(gone_faces[v.index] for v in f.verts)], context="FACES_ONLY")
    b.to_mesh(body.data)
    b.free()
    lean = math.radians(84)
    foot = {n: np.array(q[2]) for n, q in LEGS.items()}
    high = -float(np.mean([to_world(f[None], lean, 0)[0][2] for f in foot.values()]))
    STRIDE = np.array([-4.6, -29.6])  # How far she goes in one walking cycle, over the ground

    def feet(phase):
        got = {}
        for i, n in enumerate(foot):
            for s in (1, -1):
                p = to_world((foot[n] * [s, 1, 1])[None], lean, high)[0]
                q = (phase + (0.5 if (i + (s > 0)) % 2 else 0)) % 1  # Three feet down while three swing
                along, lift = (0.5 - q / 0.6, 0) if q < 0.6 else ((q - 0.6) / 0.4 - 0.5, 7 * math.sin(math.pi * (q - 0.6) / 0.4))
                got[n, s] = (p[0] + STRIDE[0] * along * 0.6, p[1] + STRIDE[1] * along * 0.6, lift)
        return got

    def bent(co, goals):
        """Like crouched(), with any foot places."""
        global LEGS, bed_height
        keep, bed, out = LEGS, bed_height, co.copy()
        for (n, s), who in legs.items():
            x, y, z = goals[n, s]
            LEGS = {n: (*keep[n][:3], (x * s, y))}
            bed_height = lambda a, b, z=z: z
            out[who] = crouched(co, {(n, s): who}, lean, high)[who]
        LEGS, bed_height = keep, bed
        return out

    body.shape_key_add(name="Stand").data.foreach_set("co", bent(poses["easy"], {k: (*v[:2], 0) for k, v in feet(0.05).items()} | {(n, s): (*to_world((foot[n] * [s, 1, 1])[None], lean, high)[0][:2], 0) for n in foot for s in (1, -1)}).ravel())
    still = {(n, s): (*to_world((foot[n] * [s, 1, 1])[None], lean, high)[0][:2], 0) for n in foot for s in (1, -1)}
    walk = []
    for i in range(8):
        k = body.shape_key_add(name=f"Walk {i}")
        k.data.foreach_set("co", bent(poses["easy"], feet(i / 8)).ravel())
        walk.append(k)
    crouch, trust = body.shape_key_add(name="Crouch"), body.shape_key_add(name="Eased")
    raised, snap = body.shape_key_add(name="Raised"), body.shape_key_add(name="Snap")
    up = (math.radians(LEAN[0]), HIGH[0])
    flat = bed_height
    globals()["bed_height"] = lambda x, y: 0.0
    crouch.data.foreach_set("co", crouched(poses["shield"], legs, *up).ravel())
    trust.data.foreach_set("co", crouched(poses["easy"], legs, *up).ravel())
    raised.data.foreach_set("co", crouched(poses["raised"], legs, *up).ravel())
    snap.data.foreach_set("co", crouched(poses["snap"], legs, *up).ravel())
    globals()["bed_height"] = flat
    global DEEP
    top = float(np.percentile(to_world(crouched(poses["shield"], {}, *up), *up)[~claws, 2], 99.9))
    DEEP = W + 6 - top  # Just her back breaks the surface when she settles
    print("TOP", round(top, 1), "bed", round(DEEP, 1))
    root = bpy.data.objects.new("Mother", None)
    scene.collection.objects.link(root)
    for o in list(scene.objects):
        if o.parent is None and o is not root:
            o.parent, o.matrix_parent_inverse = root, Matrix.Translation(-HINGE)

    for k in body.data.shape_keys.key_blocks:
        k.value = 0
    # The male: a still copy of her standing, a little smaller and darker
    bpy.context.view_layer.update()
    view = bpy.context.evaluated_depsgraph_get()
    him_ = bpy.data.objects.new("Him", None)
    scene.collection.objects.link(him_)
    for o in [o for o in scene.objects if o.name.startswith(("Mudcrab", "Eye L", "Eye R", "Shell moss")) and o.type in ("MESH", "CURVE")]:
        c = bpy.data.objects.new("Male " + o.name, bpy.data.meshes.new_from_object(o.evaluated_get(view), depsgraph=view))
        c.matrix_world = root.matrix_world.inverted() @ o.matrix_world
        c.parent = him_
        scene.collection.objects.link(c)

    shore, deep = Vector((30, 64)), Vector((8, -80))
    P = Vector((*deep, ground(*deep)))
    gone = [(0, 0), (1.2, 0), (7.0, 1), (38, 1)]
    down = [(0, 0), (6.4, 0), (8.2, 1), (38, 1)]
    him_.location, him_.scale = (-66, 74, ground(-66, 74) + high * 0.9), (0.9,) * 3
    for o in scene.objects:
        if o.name.split(".")[0] == "Egg":
            o["shed"] = random.random() < 0.35  # The skins that still hang there afterwards
    crowd = []
    for y in young:
        crowd.append([])
        for m, c in solid:
            o = bpy.data.objects.new("Young", m)
            scene.collection.objects.link(o)
            o.rotation_mode = "QUATERNION"
            o["colour"] = c
            crowd[-1].append(o)

    # River, bank and stones
    grid("Bed", 160, 220, lambda u, v: ((u - 0.5) * 900, -520 + 900 * v, ground((u - 0.5) * 900, -520 + 900 * v)), [None])
    paint(bpy.data.objects["Bed"], (0.50, 0.50, 0.48))
    water = grid("Water", 90, 90, lambda u, v: ((u - 0.5) * 900, -520 + 640 * v, W + 0.7 * math.sin(u * 60 + 9 * math.sin(v * 14)) * math.sin(v * 47)), [None])
    random.seed(5)
    lump = ball("Stone", (1, 0.85, 0.6), (0, 0, 0), None, 3, 0.25, 2)
    lump.location.z, lump = -900, lump.data
    for _ in range(420):
        x, y = random.gauss(-15, 95), random.uniform(-300, 130)
        size = min(random.lognormvariate(1.0, 0.7), 14)
        if math.hypot(x - deep.x, (y - deep.y + 8) * 0.8) < 34 and size > 1.5 or abs(x - deep.x - 24) < 30 and -260 < y < deep.y and size > 3:
            continue
        o = bpy.data.objects.new("Stone", lump)
        o.location, o.scale, o.rotation_euler.z = (x, y, ground(x, y) + size * 0.2), (size,) * 3, random.uniform(0, 6)
        scene.collection.objects.link(o)
        paint(o, (random.uniform(0.52, 0.68),) * 3)
    for o in scene.objects:
        n = o.name
        if o.type != "MESH" or n.startswith(("Bed", "Water", "Stone")):
            continue
        paint(o, (0.80, 0.80, 0.77))
        if n.startswith("Egg"):
            paint(o, (0.90, 0.52, 0.16))
        elif n.startswith(("Eye", "Newborn eye")):
            paint(o, (0.03, 0.03, 0.03))
        elif n.split(".")[0] == "Young":
            paint(o, tuple(o["colour"]))
        elif n.startswith(("Chest", "Flap inside", "Hinge")):
            paint(o, (0.80, 0.68, 0.63))
        elif n.startswith("Shell moss"):
            paint(o, (0.45, 0.52, 0.38))
        elif n.startswith("Male"):
            paint(o, (0.03, 0.03, 0.03) if "Eye" in n else (0.58, 0.55, 0.50))
    hearts_ = [o for o in scene.objects if o.name.startswith("Heart")]
    eggs_ = [o for o in scene.objects if o.type == "MESH" and "shed" in o]
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.sensor_fit, cam.data.clip_start, cam.data.clip_end = "VERTICAL", 0.5, 5000
    scene.world = bpy.data.worlds.new("Sky")
    V = Vector
    # From, to, then (seconds, camera, looks at, lens). "her" places move with her; the others stay put.
    her = lambda x, y, z: ("her", V((x, y, z)))
    wide = V((-14, -430, W + 62)), V((-16, 40, W + 14)), 33
    top = lambda y, z: P + V((0, y, W + z - P.z))  # Places measured from the surface above her
    shots = [
        (0, 19.5, [(0, *wide), (1.2, *wide), (6.8, top(-300, 26), top(0, 2), 40), (9.3, top(-270, 20), top(0, 1), 42),
                   (11.2, top(-165, 8), top(0, 0), 38), (13.0, P + V((14, -140, 13)), P + V((0, -8, 21)), 38), (15.8, P + V((4, -54, 5)), P + V((0, -10, 21)), 38), (17.0, P + V((2.5, -47, 7)), P + V((0, -8, 20.5)), 38), (19.5, P + V((2, -42, 7.5)), P + V((0, -8, 21.5)), 38)]),
        (19.5, 38, [(19.5, P + V((8, -62, 15)), P + V((0, -16, 11)), 38), (20.6, P + V((9, -66, 15)), P + V((0, -17, 10)), 38), (23.6, P + V((14, -140, 34)), P + V((0, -22, 11)), 36), (24.6, P + V((12, -165, 26)), P + V((0, -10, 22)), 36), (26.2, top(-250, 12), top(0, 7), 36),
                    (31.5, top(-262, 12), top(0, 7), 36), (37.5, *wide)])]
    notes = {}

    def before(t):
        k, d = track(gone, t), track(down, t)
        after = t >= 19.5  # Days later: only shed skins are left on the bristles
        for o in hearts_:
            o.hide_render = after
        for o in eggs_:
            o.hide_render = after and not o["shed"]
            o.color = (0.93, 0.93, 0.88, 0.30) if after else (0.90, 0.52, 0.16, 1)
        at = shore.lerp(deep, (t - 1.2) / 5.8 if 1.2 < t < 7 else k)
        steps = (at - shore).length / 30.0
        moving = max(0, min(1, (t - 1.2) / 0.3, (7.0 - t) / 0.4))
        body.data.shape_keys.key_blocks["Stand"].value = 1
        for i, w in enumerate(walk):
            gap = abs((steps * 8 - i + 4) % 8 - 4)
            w.value = max(0, 1 - gap) * moving * (1 - d)
        yes = track([(0, 0), (14.2, 0), (16.2, 1), (23.0, 1), (24.4, 0), (38, 0)], t)
        lifted = track([(0, 0), (26.0, 0), (27.2, 1), (30.7, 1), (32.0, 0), (38, 0)], t)
        bite = max([0] + [track([(0, 0), (0.1, 1), (0.25, 1), (0.6, 0)], t - q) if 0 <= t - q < 0.6 else 0 for q in (27.7, 28.9)])
        raised.value, snap.value = lifted * (1 - bite), lifted * bite
        crouch.value, trust.value = d * (1 - yes) * (1 - lifted), d * yes
        breath = 0.25 * math.sin(t * 2.4)
        root.location = (at.x, at.y, ground(at.x, at.y) + high + (up[1] - high) * d + breath)
        tilt = math.atan((ground(at.x, at.y + 12) - ground(at.x, at.y - 12)) / 24) * (1 - d)
        root.rotation_euler = (lean + (up[0] - lean) * d + tilt, 0, 0)
        him_.rotation_euler = (lean + 0.02 * math.sin(t * 1.3), 0, 0.12)
        bpy.context.view_layer.update()
        hold = pivot.matrix_world.copy()
        for y, pair in zip(young, crowd):
            q = t - y["go"]
            on, edge = hold @ y["on"], hold @ y["edge"]
            upward = hold.to_3x3() @ V((0, 1, 0))
            land = P + y["land"]
            land.z = ground(land.x, land.y) + 0.9
            if q < 0.8:
                place_ = on.lerp(edge + upward * 0.6, ease(q / 0.8))
                go = edge - on
            elif q < 1.4:
                place_ = (edge + upward * 0.6).lerp(land, ease((q - 0.8) / 0.6))
                go, upward = land - edge, upward.lerp(V((0, 0, 1)), ease((q - 0.8) / 0.6))
            else:
                go = y["end"] - y["land"]
                place_ = land + go * min(1, (q - 1.4) * y["pace"] / go.length)
                place_.z = ground(place_.x, place_.y) + 0.9 + 0.12 * abs(math.sin(q * 18)) * ((q - 1.4) * y["pace"] < go.length)
                upward = V((0, 0, 1))
            upward = upward.normalized()
            ahead = go - upward * go.dot(upward)
            ahead = ahead.normalized() if ahead.length > 0.01 else V((0, -1, 0))
            if q < 0:
                ahead = Matrix.Rotation(y["turn"], 3, upward) @ ahead
            turn = Matrix((upward.cross(-ahead) * -1, -ahead, upward)).transposed()
            for o in pair:
                o.hide_render = not after
                o.location, o.rotation_quaternion, o.scale = place_, turn.to_quaternion(), (1.0,) * 3
        keys = next(q for a, b, q in shots if t < b or q is shots[-1][2])
        now = V((at.x, at.y, ground(at.x, at.y)))
        put = lambda q: now + q[1] if q[0] == "her" else q
        path = lambda j: V([track([(q[0], put(q[j])[i]) for q in keys], t) for i in range(3)])
        cam.location = path(1)
        cam.rotation_euler = (path(2) - path(1)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = track([(q[0], q[3]) for q in keys], t)
        under = cam.location.z < W
        scene.world.color = (0.40, 0.50, 0.50) if under else (0.80, 0.82, 0.83)
        water.color = (0.86, 0.95, 0.95, 0.88) if under else (0.50, 0.58, 0.60, 0.88)
        if ONLY and t > 25:
            view = bpy.context.evaluated_depsgraph_get()
            tall = {n: [(o.evaluated_get(view).matrix_world @ v.co).z - W for o in scene.objects if o.type == "MESH" and o.name.startswith(n) for v in o.evaluated_get(view).data.vertices] for n in ("Mudcrab", "Egg", "Flap")}
            print("HEIGHT", round(t, 1), {n: (round(min(q), 1), round(max(q), 1)) for n, q in tall.items() if q}, flush=True)
        notes[round(t * FPS) + 1] = cam.location.z - W

    out = OUT / "gray2_river"
    shoot(37.5, out, before)
    if notes:
        (out / f"depth_{min(notes)}.json").write_text(json.dumps(notes))


{"river": river}[WHAT]()
