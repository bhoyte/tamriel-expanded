"""Run in Blender in background with -- [proof|cut|plates|detail]. Coordinates in metres."""
import json
import random
import sys
import math
from collections import defaultdict
from math import sin, cos, pi
from pathlib import Path

import bpy
from mathutils import Vector, Euler

root = Path(__file__).resolve().parent
out = root / "out"
out.mkdir(exist_ok=True)
shots = json.loads((root / "shots.json").read_text())
mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "proof"
assert mode in ("proof", "plates", "cut", "detail")
detail = mode == "detail"
if detail:
    out = out/"detail"
    out.mkdir(exist_ok=True)
fps = 24
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
if "OPTIX" in [d[0] for d in pref.get_device_types(bpy.context)]:
    pref.compute_device_type = "OPTIX"
    pref.refresh_devices()
    for d in pref.devices:
        d.use = d.type == "OPTIX"
    if any(d.use for d in pref.devices):
        sc.cycles.device = 'GPU'
sc.cycles.samples = {"proof": 5, "cut": 8, "plates": 32, "detail": 24}[mode]
sc.cycles.denoiser = "OPTIX" if sc.cycles.device == "GPU" else "OPENIMAGEDENOISE"
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3 if detail else 1
sc.cycles.use_adaptive_sampling = False
sc.render.use_persistent_data = True
sc.render.fps = fps
sc.render.resolution_percentage = 100
sc.render.resolution_x = {"plates": 1920, "proof": 768, "cut": 1280, "detail": 1280}[mode]
sc.render.resolution_y = sc.render.resolution_x * 9 // 16
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 15
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.05
sc.world = bpy.data.worlds.new("Skylight")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.64, 0.81, 1, 1)
bg.inputs[1].default_value = .79
bpy.ops.object.light_add(type="SUN", location=(-12,-7,15))
sun = bpy.context.object
sun.rotation_euler = Vector((1,0.52,-0.67)).to_track_quat('-Z','Y').to_euler()
sun.data.energy = 6.3
sun.data.angle = 0.075
sun.data.color = (1,0.68,0.36)
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object
cam.data.clip_end = 600
cam.data.sensor_width = 36

# Batch by element for an editable, lightweight scene. Face colours are linear RGB.
rng = random.Random(35)
r = rng.uniform
batches = defaultdict(lambda: ([],[],[]))
group = "Terrain"
stone = (.265,.243,.20)
wood = (.14,.067,.034)
oak = (.29,.145,.063)
iron = (.045,.052,.057)
straw = (.54,.292,.088)
slate = (.079,.107,.122)
flax = (.67,.46,.24)
red = (.42,.060,.025)
gold = (.94,.485,.055)
cream = (.9,.76,.48)
pine = (.036,.103,.070)
snow = (.79,.86,.93)

def tint(c, t):
    return tuple(a*t for a in c)

def shape(v, faces, color):
    verts, polys, colors = batches[group]
    n = len(verts)
    verts.extend(v)
    polys.extend(tuple(i+n for i in face) for face in faces)
    colors.extend([(*color,1)]*len(faces))

def box(p, size, c, rot=(0,0,0)):
    u,v,w = [i/2 for i in size]
    mat = Euler(rot).to_matrix()
    verts = [Vector(p) + mat @ Vector((x,y,z)) for z in (-w,w) for y in (-v,v) for x in (-u,u)]
    shape(verts, [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)], c)

def rod(a,b,radius,c,top=None,n=8):
    a,b = Vector(a),Vector(b)
    q = (b-a).to_track_quat('Z','Y')
    verts = [p + q @ Vector((rad*cos(i*2*pi/n),rad*sin(i*2*pi/n),0))
             for p,rad in [(a,radius),(b,top if top is not None else radius)] for i in range(n)]
    shape(verts,[tuple(reversed(range(n))),tuple(range(n,2*n))]+
          [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],c)

def beam(a,b,w,c):
    d = Vector(b)-Vector(a)
    box((Vector(a)+Vector(b))/2,(w,w,d.length),c,d.to_track_quat('Z','Y').to_euler())

def roof(x,y,z,w,d,h,c):
    # Paired rafters, layered shingles and upswept gable ends
    for s in (-1,1):
        for j in range(6):
            t = (j+.5)/6
            box((x+s*w*t/2,y,z+h*(1-t)),(math.hypot(w/2,h)/6+.07,d,.16),
                tint(c,r(.88,1.1)),(0,s*math.atan2(h,w/2),0))
        for side in (-1,1):
            yy = y+side*d/2
            beam((x+s*w*.53,yy,z-.04),(x-s*w*.086,yy,z+h*1.17),.22,oak)
            beam((x-s*w*.085,yy,z+h*1.16),(x-s*w*.11,yy,z+h*1.32),.13,wood)
            beam((x+s*w*.50,yy,z),(x+s*w*.61,yy,z+.34),.15,wood)
            shape([(x-w/2,yy-side*.24,z-.04),(x+w/2,yy-side*.24,z-.04),(x,yy-side*.24,z+h)],[(0,1,2)],wood)
        beam((x+s*w/2,y-d/2,z),(x+s*w/2,y+d/2,z),.21,wood)
    beam((x,y-d/2,z+h),(x,y+d/2,z+h),.24,oak)
    for j in range(-3,4):
        xx = x+w*j/10
        beam((xx,y-d/2+.16,z),(xx,y-d/2+.16,z+h*(1-abs(j)/5)),.11,oak)

def house(x,y,z,w,d,h,c=straw):
    box((x,y,z+h/2),(w,d,h),tint(flax,r(.5,1)))
    box((x,y,z+.48),(w+.16,d+.1,1),stone)
    for a in [-.5,0,.5]:
        box((x+a*w,y-d/2,z+h/2),(.22,.24,h),wood)
        for side in [-1,1]:
            box((x+side*w/2,y+a*d,z+h/2),(.22,.22,h),wood)
    for s in [-1,1]:
        box((x+s*w*.25,y-d/2-.04,z+h*.55),(w*.21,.075,h*.34),iron)
        box((x+s*w*.25,y-d/2-.1,z+h*.55),(.1,.09,h*.35),oak)
    box((x,y,z+h-.11),(w+.3,d+.27,.37),wood)
    roof(x,y,z+h,w+1,d+1.2,w*.5,c)
    box((x+w*.31,y+.24*d,z+h+w*.26),(.74,.76,w*.72),stone)

def banner(x,y,z,w,h,c):
    beam((x-w*.68,y,z),(x+w*.68,y,z),.095,oak)
    def patch(points, col, depth):
        if detail:
            # Clip each embroidered layer to the same vertical folds as its backing.
            def clip(poly, edge, sign):
                result = []
                for (a,b),(u,v) in zip(poly[-1:]+poly[:-1],poly):
                    if (a-edge)*(u-edge)<0:
                        result.append((edge,b+(v-b)*(edge-a)/(u-a)))
                    if (u-edge)*sign>=0:
                        result.append((u,v))
                return result
            for k in range(-24,24):
                strip = clip(clip(points,k/48,1),(k+1)/48,-1)
                if len(strip)>=3:
                    shape([(x+w*a,y-depth-.04-.035*cos(8*pi*a)-.012*sin(14*pi*a),
                            z-h*b) for a,b in strip],[tuple(range(len(strip)))],col)
            return
        shape([(x+w*a,y-depth,z-h*b) for a,b in points], [tuple(range(len(points)))],col)
    patch([(-.5,0),(.5,0),(.5,.85),(0,1),(-.5,.85)],c,.025)
    for s in (-1,1):
        patch([(s*.46,0),(s*.42,0),(s*.42,.827),(0,.957),(0,.978),(s*.46,.84)],cream,.035)
        patch([(0,.17),(s*.31,.41),(0,.67),(s*.18,.41)],cream,.04)
    patch([(0,.31),(.09,.41),(0,.53),(-.09,.41)],cream,.05)

def sack(x,y,z,sz=1):
    c = tint(flax,r(.75,1.16))
    if detail:
        # Gathered fabric with a rounded foot and a twisted, tied mouth.
        levels = [(0,.16),(.04,.208),(.15,.251),(.31,.243),(.46,.207),
                  (.535,.148),(.58,.075),(.61,.068),(.66,.101),(.677,.092)]
        points = []
        for k,(h,rad) in enumerate(levels):
            for j in range(24):
                a = j*pi/12
                fold = cos(7*a+3*h+x)+.6*sin(4*a+y*3)
                u = sz*(rad+(.005+.014*(h/.68)**4)*fold)
                points.append((x+u*cos(a)+.04*h*sin(x*9),y+u*sin(a),
                               z+sz*h+(.014*fold if k==9 else 0)))
        shape(points,[(k*24+j,k*24+(j+1)%24,(k+1)*24+(j+1)%24,(k+1)*24+j)
                      for k in range(9) for j in range(24)],c)
        for t in [.58,.596,.612]:
            cx = x+.024*sin(x*9)
            rod((cx,y,z+t*sz),(cx,y,z+(t+.014)*sz),.087*sz,wood,n=16)
        return
    levels = [(0,.17),(.09,.25),(.44,.239),(.61,.083),(.68,.13)]
    for (a,u),(b,v) in zip(levels,levels[1:]):
        rod((x,y,z+a*sz),(x,y,z+b*sz),u*sz,c,v*sz,10)
    rod((x,y,z+.575*sz),(x,y,z+.61*sz),.115*sz,wood)

def cart(x,y):
    box((x,y,.76),(1.72,3.15,.19),wood)
    for s in (-1,1):
        for j in range(3):
            box((x+.84*s,y,.9+j*.16),(.096,3.14,.128),tint(oak,r(.7,1.25)))
        for j in [-1.38,0,1.38]:
            box((x+.89*s,y+j,1.01),(.1,.105,.8),wood)
        beam((x+s*.61,y,.69),(x+s*.61,y+3.8,.46),.105,oak)
        for j in [-.96,.96]:
            p = Vector((x+s*1.03,y+j,.665))
            rod(p-Vector((.18,0,0)),p+Vector((.18,0,0)),.15,iron)
            if detail:
                for offset,rad,depth,col in [(.11,.198,.06,oak),(.17,.126,.07,wood),(.24,.07,.036,iron)]:
                    rod(p+Vector((s*offset,0,0)),p+Vector((s*(offset+depth),0,0)),rad,col,n=16)
                for i in range(48):
                    def tyre(a):
                        return p+Vector((0,.666*cos(a),.666*sin(a)))
                    beam(tyre(i*pi/24),tyre((i+1)*pi/24),.036,iron)
                for i in range(10):
                    a = i*pi/5
                    bolt = p+Vector((s*.05,.62*cos(a),.62*sin(a)))
                    rod(bolt,bolt+Vector((s*.022,0,0)),.028,iron)
            def rim(i):
                return p+Vector((0,.62*cos(i*pi/10),.62*sin(i*pi/10)))
            for i in range(20):
                if not i%2:
                    beam(p,rim(i),.067,oak)
                beam(rim(i),rim(i+1),.11,wood)
    for a in range(3):
        for b in range(5):
            sack(x+(a-1)*.51,y+(b-2)*.535,.86,r(.95,1.21))

box((0,0,-.26),(250,220,.48),(.35,.242,.106))
box((0,-14,-.068),(6.4,66,.14),(.52,.385,.24))
for s in (-1,1):
    for j in range(120):
        x = s*r(3.24,21)
        y = r(-36,-1)
        rod((x,y,-.08),(x,y,r(.02,.28)),r(.1,.6),tint(stone,r(.64,1.5)),.08,6)
    for j in range(1350):
        x,y = s*r(3.24,25),r(-36,-1)
        if abs(x)<10 and y>-20:
            continue
        rod((x,y,-.04),(x+r(-.23,.23),y,r(.12,.6)),.09,tint(straw,r(.54,1.5)),.001,4)
for j in range(1000):
    x,y = r(-3,3),r(-27,2)
    box((x,y,.011),(r(.04,.32),r(.03,.15),.014),tint(flax,r(.49,.92)),(0,0,r(-.4,.4)))
for x in (-1.04,1.04):
    box((x,-15,.012),(.145,29,.008),(.353,.246,.15))

group = "Mountain pass"
for j in range(55):
    x,y,h = r(-175,175), r(68,120), r(23,60)
    apex = Vector((x+r(-11,11),y,h))
    base = [Vector((x+r(18,40)*cos(a*pi/6),y+r(18,38)*sin(a*pi/6),-4)) for a in range(12)]
    line = [apex.lerp(p,r(.16,.44)) for p in base]
    for k in range(12):
        shape([base[k-1],base[k],line[k],line[k-1]],[(0,1,2,3)],tint(slate,r(.6,1.9)))
        shape([line[k-1],line[k],apex],[(0,1,2)],snow)
group = "Hill and hall"
for i in range(3):
    # Keep the terraced hillside behind the landing and its door.
    hill_y = 42 if detail else 33
    rod((3,hill_y,-2),(3,hill_y,3.6*(i+1)),28-i*5,stone,26-i*5,18)
    for k in range(60):
        a = k*pi/30
        x,y = 3+(26-i*5)*sin(a),hill_y-(26-i*5)*cos(a)
        if abs(x)>3.6:
            box((x,y,3.6*(i+1)),(1.32,.76,1.05),tint(stone,r(.82,1.23)),(0,0,a))
house(3,31,10.8,14,17,7,straw)
house(3,23,10.8,8,6,5,straw)
for j in range(11):
    x = (j-5)*6.35
    if j!=5:
        house(x,10+r(-2,1),2 if abs(x)<21 else 0,5.4,6,r(3.5,6.3),rng.choice([straw,slate]))
group = "Steps to the inner ward"
if detail:
    box((0,16.4,1.7),(6,4.9,3.4),stone)
house(0,15.9,3.6,5.4,4,4.2,slate)
box((0,13.78,5.46),(2.47,.24,3.72),iron)
for i in range(12):
    box(((i-5.5)*.18,13.61,5.42),(.169,.12,3.42),tint(oak,r(.63,1.04)))
for z in (4.2,6.6):
    box((0,13.51,z),(2.38,.12,.17),iron)
for s in (-1,1):
    banner(s*1.86,13.45,7.62,.85,2.82,red)
for i in range(26):
    box((0,3+i*.44,.134*i),(5.7,.46,.29),tint(stone,r(.97,1.23)))
for s in (-1,1):
    beam((s*2.7,2.84,.45),(s*2.7,13.96,3.93),.51,stone)
    for i in range(4):
        y = 3+i*3.42
        z = .32+i*1.04
        box((s*2.7,y,z),(.68,.68,1.48),wood)
        box((s*2.7,y,z+.81),(.79,.79,.18),oak)
        rod((s*2.7,y,z+.91),(s*2.7,y,z+1.31),.31,gold,.01,4)
for j in range(170):
    x,y = rng.choice([-1,1])*r(21,69),r(-12,53)
    h = r(3,13)
    rod((x,y,0),(x,y,h*.84),h*.025,wood,.06,6)
    for a in range(4):
        rod((x,y,h*(.17+a*.16)),(x,y,h*(.60+a*.14)),h*(.20-.029*a),tint(pine,r(.52,1.54)),.01,8)
group = "Outer wall"
for s in (-1,1):
    for row in range(10):
        for j in range(17):
            x = s*(4.9+1.72*(j+.5*(row%2)))
            box((x,0,.26+row*.54),(1.69,r(1.7,2.1),.525),tint(stone,r(.66,1.31)))
    for j in range(86):
        x = s*(5.1+j*.33)
        h = r(6.4,6.8)
        rod((x,-.52,5.3),(x,-.52,h),.18,tint(oak,r(.53,1)),.16)
        rod((x,-.52,h),(x,-.52,h+.29),.16,wood,.001)
    box((s*19,-.72,5.7),(29,.19,.21),wood)
    group = "West bastion" if s<0 else "East bastion"
    x = s*5.5
    for k in range(13):
        for j in range(16):
            a = pi*(j+.5*(k%2))/8
            radius = 2.53-.032*k
            box((x+radius*sin(a),-radius*cos(a),.26+.54*k),(radius*.391,.77,.512),
                tint(stone,r(.61,1.33)),(0,0,a))
    rod((x,0,0),(x,0,7.05),2.875,tint(stone,.68),2.47,32)
    house(x,0,7.02,4.66,4.9,2.3,slate)
    banner(x,-3.02,7.19,1.56,4.6,gold)
    group = "Outer wall"
group = "Gate"
for s in (-1,1):
    x = 2.62*s
    box((x,0,3.19),(.68,3.46,6.38),wood)
    beam((s*2.38,-1.53,3.27),(s*.94,-1.53,5.26),.42,oak)
    for j in range(4):
        box((x,-1.79,.48+j*1.49),(.72,.13,.17),iron)
    for j in range(11):
        box((s*2.22,-1.47+j*.24,2.49),(.19,.228,4.94),tint(oak,r(.7,1.14)))
box((0,0,5.33),(6.9,3.6,.66),wood)
box((0,0,6.21),(7.8,3.13,1.32),oak)
for i in range(-5,6):
    box((i*.63,-1.59,6.27),(.39,.09,.72),iron)
roof(0,0,6.8,8.2,4.63,2.46,slate)
banner(0,-2.43,8.42,1.24,2.92,red)
group = "Grain yard"
cart(-3.35,-9.3)
for j in range(18):
    sack(r(-6.6,-4.94),r(-8,-4.3),.02,r(.84,1.19))
for s in (-1,1):
    for j in range(2):
        x,y = s*(7.9+1.2*j),-6.1-6.9*j
        for a in (-1,1):
            for b in (-1,1):
                rod((x+a*1.56,y+b*2.34,0),(x+a*1.56,y+b*2.34,2.84),.079,oak)
            beam((x-1.6,y+2.34*a,2.7),(x+1.6,y+2.34*a,2.7),.092,wood)
            box((x+.86*a,y,2.94),(1.94,5.24,.078),red if s<0 else gold,(0,.33*a,0))
            for k in range(9):
                box((x+1.76*a,y+(k-4)*.58,2.495),(.08,.57,.34),cream if k%2 else red)
        box((x,y,.49),(2.7,4.34,.98),wood)
        for k in range(6):
            sack(x-s*.85,y+(k-2.5)*.62,1,r(.6,.95))
    for j in range(3):
        house(s*(14+j*.94),-6-8*j,0,6.7,6,r(3,4.6))

if detail:
    group = "Road setts"
    for row in range(58):
        y = -19+row*.385
        x = -3.28-.32*(row%2)
        while x<3.2:
            width = r(.4,.79)
            box((x+width/2,y,-.065),(width-.018,.365,r(.182,.213)),
                tint((.34,.28,.21),r(.62,1.31)),(r(-.016,.016),r(-.015,.015),r(-.015,.015)))
            x += width
    group = "Gate joinery"
    for s in (-1,1):
        x = s*2.62
        for z,w,h in [(.27,.86,.54),(.6,.98,.13),(4.95,.86,.15)]:
            box((x,-1.52,z),(w,.76,h),stone if z<1 else oak)
        for j in range(1,4):
            for a in (-.22,0,.22):
                z = .48+j*1.49
                rod((x+a,-1.85,z),(x+a,-1.91,z),.049,oak,.029)
        for j in range(12):
            p = s*(.15+j*.30)
            box((p,-1.62,6.21),(.286,.09,1.28),tint(wood,r(.8,1.35)))
        for j in range(1,6):
            x = s*j*.63
            box((x,-1.68,6.27),(.37,.09,.69),iron)
            for a in (-.2,0,.2):
                box((x+a,-1.75,6.27),(.034,.06,.79),oak)
            box((x,-1.77,5.875),(.55,.21,.075),oak)
        if s<0:
            for z in [5.11,5.49,6.75]:
                box((0,-1.85,z),(7.05,.18,.092),oak)
        for j in (-1,1):
            cx = 5.5*s+1.165*j
            for z in [7.85,8.695]:
                box((cx,-2.565,z),(1.21,.23,.09),oak)
            for a in (-.51,.51):
                box((cx+a,-2.56,8.28),(.072,.12,.84),wood)
            for a in (-.32,.32):
                for z in (8.12,8.42):
                    box((cx+a,-2.535,z),(.36,.028,.27),(.34,.204,.084))
        # Wall-mounted lanterns, lit using the same sun and sky as the control.
        x = s*2.64
        beam((x,-1.8,3.36),(x,-2.34,3.36),.088,iron)
        beam((x,-1.8,3.08),(x,-2.23,3.36),.052,iron)
        rod((x,-2.28,3.36),(x,-2.28,3.15),.022,iron)
        rod((x,-2.28,2.57),(x,-2.28,3),.18,gold,n=6)
        rod((x,-2.28,3),(x,-2.28,3.19),.254,iron,.04,6)
        rod((x,-2.28,2.49),(x,-2.28,2.59),.1,iron,.216,6)
        for j in range(6):
            a = x+.18*sin(j*pi/3)
            b = -2.28+.18*cos(j*pi/3)
            rod((a,b,2.55),(a,b,3.04),.022,iron)
    group = "Roof slates"
    for x,z,width,depth,rise in [(0,6.8,8.2,4.63,2.46),(-5.5,9.32,5.66,6.1,2.33),(5.5,9.32,5.66,6.1,2.33)]:
        angle = math.atan2(rise,width/2)
        step = math.hypot(width/2,rise)/12
        for s in (-1,1):
            for j in range(12):
                t = (j+.55)/12
                for k in range(18):
                    box((x+s*(width*t/2+.081*sin(angle)),depth*((k+.5+.28*(j%2))/18-.5),
                         z+rise*(1-t)+.128*cos(angle)),(step+.06,depth/18-.009,.058),
                        tint(slate,r(.55,1.52)),(0,s*(angle-.075),0))

# One material reads the face palette, adds atmospheric perspective and slope-based snow.
mat = bpy.data.materials.new("Paint • weather")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()

def node(kind, x, y):
    obj = nt.nodes.new("ShaderNode"+kind)
    obj.location = (x,y)
    return obj

def link(source, target):
    nt.links.new(source,target)

color = node("VertexColor",-840,430)
color.layer_name = "Paint"
geo = node("NewGeometry",-1260,140)
sep = node("SeparateXYZ",-1050,140)
link(geo.outputs["Normal"],sep.inputs[0])
cover = node("Math",-840,155)
cover.operation = "GREATER_THAN"
cover.inputs[1].default_value = 1.1
link(sep.outputs["Z"],cover.inputs[0])
paint = node("MixRGB",-610,320)
link(cover.outputs[0],paint.inputs[0])
link(color.outputs[0],paint.inputs[1])
paint.inputs[2].default_value = (*snow,1)
diffuse = node("BsdfDiffuse",-355,320)
link(paint.outputs[0],diffuse.inputs[0])
if detail:
    # World-space surface grain stays fixed during the dolly.
    noise = node("TexNoise",-900,-240)
    link(geo.outputs["Position"],noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 16
    noise.inputs["Detail"].default_value = 6
    rough = node("Bump",-340,-340)
    rough.inputs["Strength"].default_value = .4
    rough.inputs["Distance"].default_value = .014
    link(noise.outputs["Fac"],rough.inputs["Height"])
    link(rough.outputs["Normal"],diffuse.inputs["Normal"])
    variation = node("MapRange",-620,-130)
    variation.inputs[1].default_value = .22
    variation.inputs[2].default_value = .78
    variation.inputs[3].default_value = .66
    variation.inputs[4].default_value = 1.18
    link(noise.outputs["Fac"],variation.inputs[0])
    patina = node("MixRGB",-411,156)
    patina.blend_type = 'MULTIPLY'
    patina.inputs[0].default_value = 1
    link(paint.outputs[0],patina.inputs[1])
    link(variation.outputs[0],patina.inputs[2])
    link(patina.outputs[0],diffuse.inputs[0])
mist = node("MapRange",-355,590)
mist.inputs[1].default_value = 6
mist.inputs[2].default_value = 115
mist.inputs[4].default_value = .84
link(node("CameraData",-575,590).outputs["View Distance"],mist.inputs[0])
air = node("Emission",-350,40)
air.inputs[0].default_value = (.74,.82,.89,1)
mix = node("MixShader",-98,380)
link(mist.outputs[0],mix.inputs[0])
link(diffuse.outputs[0],mix.inputs[1])
link(air.outputs[0],mix.inputs[2])
link(mix.outputs[0],node("OutputMaterial",115,385).inputs[0])

for name,(verts,faces,colors) in batches.items():
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    attr = mesh.color_attributes.new(name="Paint",type='FLOAT_COLOR',domain='CORNER')
    attr.data.foreach_set("color",[a for f,c in zip(faces,colors) for _ in f for a in c])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    sc.collection.objects.link(obj)
    if detail and name in ("Road setts","West bastion","East bastion","Gate","Gate joinery","Grain yard","Outer wall"):
        bevel = obj.modifiers.new("Worn edges","BEVEL")
        bevel.width = .009 if name=="Grain yard" else .023
        bevel.angle_limit = .86
        bevel.segments = 2
        bevel.use_clamp_overlap = False
        bevel.harden_normals = True

start = 1
frames = []
for shot in shots:
    end = start+shot["seconds"]*fps-1
    sc.timeline_markers.new(shot["name"],frame=start)
    frames.extend([start,end])
    for f, pos in [(start,shot["from"]),(end,shot["to"])]:
        cam.location = Vector(pos)
        cam.rotation_euler = (Vector(shot["aim"])-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = shot["lens"]
        cam.keyframe_insert(data_path="location",frame=f)
        cam.keyframe_insert(data_path="rotation_euler",frame=f)
        cam.data.keyframe_insert(data_path="lens",frame=f)
        winter = shot["id"]=="03"
        cover.inputs[1].default_value = .52 if winter else 1.1
        cover.inputs[1].keyframe_insert("default_value",frame=f)
        sun.data.energy = 1.6 if winter else 6.3
        sun.data.color = (.84,.89,1) if winter else (1,.68,.36)
        sun.data.keyframe_insert("energy",frame=f)
        sun.data.keyframe_insert("color",frame=f)
        mist.inputs[2].default_value = 61 if winter else 188
        mist.inputs[2].keyframe_insert("default_value",frame=f)
    start = end+1
sc.frame_end = start-1
for action in bpy.data.actions:
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
sc.frame_set(1)
sc.render.filepath = str(out/"frames"/"f_")
if detail:
    sc.frame_start,sc.frame_end = 193,432
    sc.frame_set(313)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"Gate-detail.blend"))
    for f in (313,193,432):
        sc.frame_set(f)
        sc.render.filepath = str(out/f"proof-{f}.png")
        bpy.ops.render.render(write_still=True)
    if sys.argv[-1]=="motion":
        sc.cycles.samples = 10
        sc.render.filepath = str(out/"frames"/"f_")
        bpy.ops.render.render(animation=True)
elif mode == "cut":
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"Gate.blend"))
    bpy.ops.render.render(animation=True)
else:
    for i,f in enumerate(frames):
        if mode == "plates" and i not in (2,3):
            continue
        sc.frame_set(f)
        stem = ("start" if i==2 else "end") if mode=="plates" else f"check{i}"
        sc.render.filepath = str(out/(stem+".png"))
        bpy.ops.render.render(write_still=True)
