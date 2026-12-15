"""Original architectural study. Deliberately reads only the design dimensions."""
import bpy
from math import pi,atan2,hypot
from mathutils import Vector
from pathlib import Path
import random

out=Path(__file__).resolve().parents[1]/'pipeline/urban'
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(72)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.cycles.max_bounces=3
scene.render.resolution_x=1440
scene.render.resolution_y=990
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Softbox')
scene.world.color=(.6,.68,.76)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
palette=['#988371','#b2a28a','#ab927d','#756758','#51382b','#7b5039','#cfab76','#ecdbb8','#33484a','#516163','#8b4630','#273030','#ecba6e','#957950','#aaa08f','#62766c','#d8caa8']
mats=[]
for col in palette:
    m=bpy.data.materials.new(col)
    m.diffuse_color=[(int(col[i:i+2],16)/255)**2.2 for i in (1,3,5)]+[1]
    if m.node_tree is None:m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=.81
    mats.append(m)
def group(name):
    global coll
    coll=bpy.data.collections.new(name)
    scene.collection.children.link(coll)
def part(name,vs,fs,c,bevel=.015):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs)
    mesh.materials.append(mats[c])
    obj=bpy.data.objects.new(name,mesh)
    coll.objects.link(obj)
    if bevel:
        mod=obj.modifiers.new('Edge','BEVEL')
        mod.width=bevel
        mod.segments=1
    return obj
def box(x,y,z,w,d,h,c,name='Masonry',rot=0):
    vs=[(i*w/2,j*d/2,k*h/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    o=part(name,vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c)
    o.location=(x,y,z)
    o.rotation_euler[1]=rot
    return o
def beam(a,b,width,c=4,name='Timber'):
    a,b=Vector(a),Vector(b)
    o=box(*((a+b)/2),width,width,(a-b).length,c,name)
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=(a-b).to_track_quat('Z','Y')
def street(x):return 72.25+.082*(x-395)
def slab(x1,x2,y1,y2,low,hi,c,name):
    surface=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    return part(name,[(x,y,z(x)) for z in [low,hi] for x,y in surface],
                [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c)
group('01 • Street and stone plinth')
slab(398,434,121,132,lambda x:69,street,2,'Lower road')
for i in range(16):
    y=121.2+i*.685
    x=398
    while x<433.99:
        t=min(434,x+rng.uniform(1.1,2))
        slab(x,t,y,y+.67,street,lambda x:street(x)+.045,rng.choice([0,1,2,14,14]),'Paving')
        x=t
for y in [122.85,129.2]:
    slab(398,434,y,y+.23,street,lambda x:street(x)+.055,3,'Kerb channel')
# Face the podium with coursed masonry and stepped counterforts.
def wall(x1,x2,y,base,top,course):
    for i in range(round((top-base)/course)):
        x=x1
        while x<x2-.02:
            t=min(x2,x+rng.uniform(.75,1.75))
            box((x+t)/2,y,base+(i+.5)*course,t-x-.012,rng.uniform(.25,.38),course-.018,rng.choice([0,1,2,14]))
            x=t
    box((x1+x2)/2,y,top-.1,x2-x1,.56,.2,1,'Capstone')
box(413,143,75.95,30,22,13.9,3,'Bench')
wall(398,428,132,69.1,82.9,.46)
for x in [398.8,403,407.5,412,416.5,421,425.75]:
    for i in range(3):
        box(x,131.97,70.9+3*i,1.35-.24*i,3.3-.8*i,3,0,'Buttress')
        box(x,131.97,72.4+3*i,1.48-.24*i,3.45-.8*i,.18,1,'String course')
    box(x-.1,131.77,80.2,.42,.15,.26,11,'Drain opening')
for i in range(30):
    box(398.5+i,132,83.27,.98,.46,.74,1,'Parapet')
box(413,132,83.67,30,.57,.13,2,'Parapet cap')
for i in range(8):
    box(413,132.65+.68*i,82.925,29.9,.665,.05,rng.choice([1,14,2]),'High walk')
group('02 • Two public stairs')
def flight(x,y,z,dz,n,w):
    for j in range(n):
        level=z+(j+1)*dz/n
        box(x,y+(j+.5)*.29,(level+69)/2,w,.29,level-69,1 if j%2 else 14,'Tread')
    for s in [-1,1]:
        u=x+s*(w/2-.1)
        for j in range(0,n+1,4):
            box(u,y+j*.29,z+j*dz/n+.47,.14,.14,1.08,4,'Post')
        beam((u,y,z+1),(u,y+.29*n,z+dz+1),.14)
    return y+n*.29
def landing(x,y,w,d,z):
    box(x,y+d/2,(69+z)/2,w,d,z-69,14,'Landing')
z=street(430)
y=129
landing(430,y,3,.5,z)
y+=.5
for i in range(3):
    step=(82.9-street(430))/3
    y=flight(430,y,z,step,16,3)
    z+=step
    landing(430,y,3,1.5,z)
    y+=1.5
landing(428.25,y-1.5,1,1.5,82.9)
# Rear access connects the first upper storey to a common service court.
group('03 • Rear court and channel')
landing(413,150.5,30,5,86.2)
landing(409.25,149.5,9,1,86.2)
y=flight(430,y,z,3.3,20,3)
landing(429.75,y,3.5,155.5-y,86.2)
for x in [400,426]:
    box(x,150.45,84.55,3.7,.32,3.3,0,'Return')
box(412.9,151,86.22,29.8,.28,.06,8,'Interceptor channel')
for i in range(25):
    box(398.6+1.2*i,155,86.54,1.18,.44,.68,2,'Coping')
def merchant(x,front,hue):
    y=front+5.75
    base=82.9
    box(x,y,84.55,8.5,11.5,3.3,0,'Shop and store')
    box(x,y,89.14,8.5,11.5,5.88,7,'Upper rooms')
    for i in range(8):
        for end in [-1,1]:
            box(x,y+end*5.75,83.09+i*.405,8.5,.09,.386,rng.choice([0,1,2]),'Stone course')
    for z in [86.2,89.15,92.1]:
        box(x,y,z,8.9,11.84,.29,4,'Bressummer')
    for e in (-1,1):
        for t in range(-2,3):
            box(x+2.05*t,y+5.81*e,87.5,.24,.25,9.2,4,'Frame')
        for t in range(7):
            box(x+4.3*e,front+.15+t*1.86,87.5,.2,.2,9.2,4,'Frame')
        for z in [87.7,90.6]:
            for t in [-3,-1,1,3]:
                if e>0 and t==-1 and z==87.7:continue
                u=x+t
                face=y+5.84*e
                box(u,face,z,1.19,.12,1.65,4,'Jamb')
                box(u,face+.08*e,z,1,.05,1.43,8,'Glass')
                box(u,face+.11*e,z,.075,.05,1.5,6,'Mullion')
                box(u,face+.11*e,z+.24,1.1,.06,.1,6,'Transom')
                box(u,face+.12*e,z-.87,1.37,.27,.12,5,'Sill')
            for j in range(6):
                v=front+1.1+j*1.86
                if j in (0,5):
                    beam((x+e*4.32,v-.8,z-1.28),(x+e*4.32,v+.8,z+1.28),.15)
                else:
                    box(x+e*4.27,v,z,.13,.85,1.4,8,'Glass')
                    box(x+e*4.36,v,z,.13,.95,.09,5,'Transom')
        # Pitched plank gable with a vent and layered verge.
        face=y+e*5.78
        part('Gable',[(x-4.25,face,92.05),(x+4.25,face,92.05),(x,face,97.3)],[(0,1,2)],5,0)
        for j in range(-9,10):
            hh=5.1-abs(j)*.52
            box(x+j*.423,face+.04*e,92.08+hh/2,.395,.12,hh,5 if j%2 else 13,'Board')
        box(x,face+.13*e,94.15,1.05,.18,1.65,11,'Loft vent')
        for j in range(6):box(x,face+.27*e,93.47+j*.24,1.12,.12,.1,4,'Louvre')
        angle=atan2(5.52,4.83)
        for j in range(21):
            t=(j+.5)/21
            box(x+e*4.83*t,y,97.35-5.52*t,.41,13.1,.21,hue if j%4 else hue+1,'Roof course',e*angle)
        for q in (-1,1):
            beam((x+e*5,y+q*6.56,91.85),(x-e*.55,y+q*6.56,98.09),.32)
            beam((x+e*4.71,y+q*6.75,91.78),(x,y+q*6.75,97.12),.15,6)
            beam((x+e*5.4,y+q*6.6,92.6),(x+e*4.4,y+q*6.6,92.05),.23,5)
        box(x+e*4.65,y,91.9,.26,13.6,.26,4,'Eaves')
    for side in (-1,1):
        beam((x+side*4.5,front-.71,92),(x+side*3,front-.71,90.65),.18)
        for j in range(5):
            box(x+side*4.42,front+j*2.7,91.85,.58,.24,.21,4,'Rafter end')
    box(x,y,97.35,.42,13.56,.39,4,'Ridge')
    box(x-1.7,y+3.6,96.36,1.05,1.25,3.95,0,'Chimney')
    box(x-1.7,y+3.6,98.32,1.34,1.54,.28,3,'Chimney cap')
    for u,v,z in [(x-2.82,front-.16,82.9),(x-1,y+6,86.2)]:
        box(u,v,z+1.32,1.74,.24,2.64,4,'Door')
        for k in range(7):box(u-.6+.2*k,v,z+1.22,.178,.29,2.44,5,'Oak')
    box(x+1.12,front-.16,84.64,4.8,.14,1.96,11,'Shop opening')
    box(x+1.12,front-.4,83.7,5.12,.82,.17,5,'Counter')
    for j in range(9):
        o=box(x-.98+j*.535,front-1,85.6,.53,2.1,.1,10 if j%2 else 6,'Awning')
        o.rotation_euler[0]=.29
    for dx in [-1.28,3.52]:
        box(x+dx,front-1.7,84.11,.15,.15,2.5,4,'Awning post')
    for i in range(4):
        box(x+.1+i*.73,front-.43,84,.66,.54,.46,13,'Crate')
        for z in [83.88,84.13]:box(x+.1+i*.73,front-.44,z,.71,.59,.07,4,'Strap')
group('04 • West merchant')
merchant(409.25,138,8)
group('05 • East merchant')
merchant(419.25,139,5)
group('06 • Studio')
box(415,138,68.83,500,500,.25,16,'Backdrop')
sun=bpy.data.lights.new('Sun','SUN')
sun.energy=3.7
sun.angle=.16
obj=bpy.data.objects.new('Sun',sun)
coll.objects.link(obj)
obj.rotation_euler=Vector((.66,.65,-1.3)).to_track_quat('-Z','Y').to_euler()
def camera(name,eye,target,size):
    c=bpy.data.cameras.new(name)
    c.type='ORTHO'
    c.ortho_scale=size
    obj=bpy.data.objects.new(name,c)
    coll.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    return obj
camera('Rear service lane',(453,193,132),(416,144,85.5),49)
scene.camera=camera('Trade street',(452,68,126),(415,138,80.65),67)
scene.render.filepath=str(out/'Market-pair.png')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Market-pair.blend'))
bpy.ops.render.render(write_still=True)
scene.camera=bpy.data.objects['Rear service lane']
obj.rotation_euler=Vector((.4,-.8,-1.1)).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=str(out/'Market-court.png')
bpy.ops.render.render(write_still=True)
