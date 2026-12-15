"""Native Blender still study. Run after site_survey.py and fit_plots.py."""
import bpy
import json
import numpy as np
from collections import defaultdict
from math import sin,cos,pi,hypot,atan2,radians,sqrt
from mathutils import Vector, Euler
from pathlib import Path
import random,sys

ROOT=Path(__file__).resolve().parents[1]
dest=ROOT/'pipeline'/'survey'
survey=np.load(dest/'land.npz')
land=survey['land']
reserved=set()
for x,y,_ in np.vstack([survey['main'],survey['civic'],survey['outer']]):
    reserved.add((int(x//5),int(y//5)))
def in_road(x,y):
    return any((int(x//5)+i,int(y//5)+j) in reserved for i in (-1,0,1) for j in (-1,0,1))
city=json.loads((ROOT/'state'/'city_manifest.json').read_text())
lots=json.loads((dest/'plots.json').read_text())['plots']
dest=ROOT/'pipeline'/'entrance'
dest.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'tools'))
import landmarks, watercourse
rand=random.Random(734)
u=rand.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
if 'OPTIX' in [a[0] for a in prefs.get_device_types(bpy.context)]:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=='OPTIX'
    if any(dev.use for dev in prefs.devices):
        scene.cycles.device='GPU'
scene.cycles.max_bounces=3
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.use_persistent_data=True
scene.render.resolution_percentage=100
scene.render.resolution_x=1600
scene.render.resolution_y=900
scene.render.image_settings.file_format='PNG'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.42
world=scene.world=bpy.data.worlds.new('Pale northern sky')
world.use_nodes=True
sky=world.node_tree.nodes.new('ShaderNodeTexSky')
sky.sun_elevation=radians(20)
sky.sun_rotation=radians(-124)
sky.sun_disc=False
sky.altitude=500
world.node_tree.links.new(sky.outputs[0],world.node_tree.nodes['Background'].inputs[0])
world.node_tree.nodes['Background'].inputs[1].default_value=.23
bpy.ops.object.light_add(type='SUN',location=(0,0,800))
sun=bpy.context.object
sun.rotation_euler=Vector((.83,.29,-.49)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=5
sun.data.color=(1,.76,.48)
sun.data.angle=.038

def terrain(x,y):
    a,b=np.clip([(x+600)*.5,(y+600)*.5],0,999.99)
    i,j=int(a),int(b)
    return (land[j,i]*(1-a+i)+land[j,i+1]*(a-i))*(1-b+j)+(land[j+1,i]*(1-a+i)+land[j+1,i+1]*(a-i))*(b-j)

def material(name,col,grain,scale=(1,1,1)):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*col,1)
    mat.use_nodes=True
    nt=mat.node_tree
    nt.nodes.clear()
    def node(kind,x,y):
        a=nt.nodes.new('ShaderNode'+kind)
        a.location=(x,y)
        return a
    def link(a,b):nt.links.new(a,b)
    p=node('NewGeometry',-1300,200)
    vec=node('VectorMath',-1100,200)
    vec.operation='MULTIPLY'
    vec.inputs[1].default_value=scale
    link(p.outputs['Position'],vec.inputs[0])
    noise=node('TexNoise',-880,200)
    link(vec.outputs[0],noise.inputs[0])
    noise.inputs['Scale'].default_value=grain
    noise.inputs['Detail'].default_value=6
    noise.inputs['Roughness'].default_value=.69
    pigment=node('MixRGB',-630,200)
    link(noise.outputs[0],pigment.inputs[0])
    pigment.inputs[1].default_value=(*(c*.23 for c in col),1)
    pigment.inputs[2].default_value=(*(c*1.7 for c in col),1)
    multiply=None
    if name in ('Weathered grey','Mica','Greystone','Dressed stone','Cap','Aged oak','Chestnut','Brown oak'):
        # Weathering across courses. Add detail at the scale of individual chips.
        coarse=node('TexNoise',-1110,-510)
        link(p.outputs['Position'],coarse.inputs[0])
        coarse.inputs['Scale'].default_value=.51
        coarse.inputs['Detail'].default_value=7
        coarse.inputs['Roughness'].default_value=.73
        chips=node('TexNoise',-1100,-900)
        link(vec.outputs[0],chips.inputs[0])
        chips.inputs['Scale'].default_value=19
        chips.inputs['Detail'].default_value=4
        chipbump=node('Bump',-841,-820)
        chipbump.inputs['Distance'].default_value=.031
        chipbump.inputs['Strength'].default_value=.65
        link(chips.outputs[0],chipbump.inputs['Height'])
        wash=node('ValToRGB',-814,-502)
        link(coarse.outputs[0],wash.inputs[0])
        wash.color_ramp.elements[0].position=.31
        wash.color_ramp.elements[0].color=(.143,.156,.124,1)
        wash.color_ramp.elements[1].position=.65
        wash.color_ramp.elements[1].color=(1.14,1.13,1.1,1)
        multiply=node('MixRGB',-321,-490)
        multiply.blend_type='MULTIPLY'
        multiply.inputs[0].default_value=.95
        link(pigment.outputs[0],multiply.inputs[1])
        link(wash.outputs[0],multiply.inputs[2])
    if name=='Heather':
        pigment.inputs[1].default_value=(.031,.048,.025,1)
        pigment.inputs[2].default_value=(.39,.22,.073,1)
        grain2=node('TexNoise',-810,-240)
        link(p.outputs['Position'],grain2.inputs[0])
        grain2.inputs['Scale'].default_value=3.8
        grain2.inputs['Detail'].default_value=5
        mixnoise=node('Math',-585,-250)
        mixnoise.operation='MULTIPLY_ADD'
        link(grain2.outputs[0],mixnoise.inputs[0])
        mixnoise.inputs[1].default_value=.56
        link(noise.outputs[0],mixnoise.inputs[2])
        split=node('Math',-320,-250)
        split.operation='SUBTRACT'
        link(mixnoise.outputs[0],split.inputs[0])
        split.inputs[1].default_value=.31
        link(split.outputs[0],pigment.inputs[0])
    rough=node('Bump',-630,-50)
    rough.inputs['Distance'].default_value=.07
    rough.inputs['Strength'].default_value=.53
    link(noise.outputs[0],rough.inputs['Height'])
    surface=node('BsdfDiffuse',-385,200)
    link(pigment.outputs[0],surface.inputs[0])
    link(rough.outputs[0],surface.inputs['Normal'])
    if multiply is not None:
        link(multiply.outputs[0],surface.inputs[0])
        link(chipbump.outputs[0],rough.inputs['Normal'])
    if name in ('Granite','Ashlar','Shingle','Slate'):
        # Project the courses on both vertical axes, with staggered joints.
        axis=node('SeparateXYZ',-1550,-700)
        link(p.outputs['Position'],axis.inputs[0])
        add=node('Math',-1320,-670)
        add.operation='ADD'
        link(axis.outputs[0],add.inputs[0])
        link(axis.outputs[1],add.inputs[1])
        uv=node('CombineXYZ',-1090,-680)
        link(add.outputs[0],uv.inputs[0])
        link(axis.outputs[2],uv.inputs[1])
        stone=node('TexBrick',-855,-730)
        link(uv.outputs[0],stone.inputs[0])
        roof=name in ('Slate','Shingle')
        stone.inputs['Scale'].default_value=1.45 if roof else .39
        stone.inputs['Mortar Size'].default_value=.014
        stone.inputs['Mortar Smooth'].default_value=.8
        stone.inputs['Color1'].default_value=(.96,.9,.8,1)
        stone.inputs['Color2'].default_value=(.48,.5,.53,1)
        stone.inputs['Mortar'].default_value=(.12,.1,.08,1)
        blend=node('MixRGB',-565,-610)
        blend.blend_type='MULTIPLY'
        blend.inputs[0].default_value=.78
        link(pigment.outputs[0],blend.inputs[1])
        link(stone.outputs[0],blend.inputs[2])
        link(blend.outputs[0],surface.inputs[0])
        joints=node('Bump',-325,-620)
        joints.inputs['Distance'].default_value=.18
        joints.inputs['Strength'].default_value=.8
        link(rough.outputs[0],joints.inputs['Normal'])
        link(stone.outputs[0],joints.inputs['Height'])
        link(joints.outputs[0],surface.inputs['Normal'])
    mist=node('MapRange',-350,470)
    mist.inputs[1].default_value=340
    mist.inputs[2].default_value=7950
    mist.inputs[4].default_value=.89
    link(node('CameraData',-610,490).outputs['View Distance'],mist.inputs[0])
    blue=node('Emission',-370,-60)
    blue.inputs[0].default_value=(.46,.58,.74,1)
    mix=node('MixShader',-85,180)
    link(mist.outputs[0],mix.inputs[0])
    link(surface.outputs[0],mix.inputs[1])
    link(blue.outputs[0],mix.inputs[2])
    link(mix.outputs[0],node('OutputMaterial',120,180).inputs[0])
    return mat

palette=[
 ('Heather',(.215,.15,.04),.056),('Rock',(.19,.185,.162),1.1),
 ('Ashlar',(.32,.292,.23),2.5),('Granite',(.22,.215,.195),2),
 ('Oak',(.136,.081,.048),2,(3,3,.53)),('Tar',(.071,.036,.019),2,(2,2,.38)),
 ('Pine',(.27,.162,.091),2,(3,3,.6)),('Straw',(.50,.285,.068),2,(3,3,.6)),
 ('Reed',(.286,.166,.058),2,(3,3,.6)),('Shingle',(.105,.081,.057),2.3),
 ('Slate',(.077,.098,.103),1.8),('Pitch',(.025,.021,.016),3),
 ('Lime',(.535,.391,.212),1.6),('Dirt',(.36,.248,.142),1.5),
 ('Ochre',(.789,.316,.028),4),('Snow',(.85,.87,.9),.03),
 ('Schist',(.127,.143,.156),.07),('Needle',(.024,.062,.032),1),
 ('Thyme',(.228,.202,.045),1),('Hay',(.588,.337,.071),1),
 ('Furrow',(.163,.093,.048),1),('Glass',(.57,.258,.045),4)]
palette.extend([
 ('Weathered grey',(.236,.224,.201),4.6),('Mica',(.172,.173,.17),5),
 ('Greystone',(.211,.20,.186),3.7),('Dressed stone',(.312,.296,.267),5.3),
 ('Cap',(.246,.234,.207),5),('Chestnut',(.185,.122,.073),3.1,(5,5,.29)),
 ('Brown oak',(.106,.072,.046),4.2,(4,4,.25)),('Aged oak',(.229,.158,.091),3.2,(4,4,.27)),
 ('Coals',(.8,.18,.026),6),('Woad',(.112,.227,.31),5),('Flax',(.7,.48,.128),5)])
mats=[material(*p) for p in palette]
coal=mats[30].node_tree
glow=coal.nodes.new('ShaderNodeEmission')
glow.inputs[0].default_value=(1,.19,.022,1)
glow.inputs[1].default_value=4.5
coal.links.new(glow.outputs[0],next(n for n in coal.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
for x,y,z in [(115.28-5.95,254.43,32.98),(115.28+5.95,254.43,32.98),
              (180.47,141.68-6.91,43.93),(180.47,141.68+6.91,43.93)]:
    lamp=bpy.data.lights.new('Brazier','POINT')
    lamp.energy=235
    lamp.color=(1,.24,.051)
    lamp.shadow_soft_size=.49
    light=bpy.data.objects.new('Brazier',lamp)
    light.location=(x,y,z)
    scene.collection.objects.link(light)
batches=defaultdict(lambda:([],[],[]))
group='Landscape'
def shape(points,faces,m):
    v,f,c=batches[group]
    base=len(v)
    v.extend(points)
    f.extend(tuple(base+i for i in face) for face in faces)
    c.extend([m]*len(faces))
def quad(a,b,c,d,m):
    shape([a,b,c,d],[(0,1,2,3)],m)
boxfaces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
def block(p,s,m,a=0):
    x,y,z=p
    w,d,h=[t*.5 for t in s]
    c,b=cos(a),sin(a)
    shape([(x+i*c-j*b,y+i*b+j*c,z+k) for k in (-h,h) for j in (-d,d) for i in (-w,w)],boxfaces,m)
def beam(p,q,w,m,d=None):
    p,q=Vector(p),Vector(q)
    r=(q-p).to_track_quat('Z','Y')
    h=(d or w)/2
    axes=[r@Vector((i,j,0)) for j in (-h,h) for i in (-w/2,w/2)]
    shape([t+v for t in (p,q) for v in axes],boxfaces,m)
def barrel(x,y,z,r,h,m,top=None,n=12):
    pts=[(x+rad*cos(2*pi*i/n),y+rad*sin(2*pi*i/n),k) for k,rad in [(z,r),(z+h,r if top is None else top)] for i in range(n)]
    shape(pts,[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
def frame(x,y,z,a):
    c,s=cos(a),sin(a)
    return lambda i,j,k:(x+i*c-j*s,y+i*s+j*c,z+k)

def roof(F,w,d,rise,mat,ornate=False):
    # Steep, layered timber gables. Each bay projects beyond the wall.
    for s in (-1,1):
        for j in (-1,1):
            y=j*d/2
            shape([F(0,y,rise),F(s*w/2,y,0),F(0,y,0)],[(0,1,2)],4)
            beam(F(s*w*.52,y,-.15),F(-s*w*.053,y,rise*1.11),max(.14,w*.022),5)
            if ornate:
                beam(F(s*w*.48,y,.12),F(s*w*.59,y,rise*.14),w*.02,6)
                beam(F(-s*w*.052,y,rise*1.1),F(-s*w*.079,y,rise*1.22),w*.018,6)
                for k in range(1,6):
                    beam(F(s*k*w*.075,y+j*.08,0),F(s*k*w*.075,y+j*.08,rise*(1-.15*k)),.15,6)
        strips=9 if ornate else 1
        for k in range(strips):
            p,q=k/strips,(k+1)/strips
            quad(F(s*w*p/2,-d/2,rise*(1-p)+.09),F(s*w*q/2,-d/2,rise*(1-q)),
                 F(s*w*q/2,d/2,rise*(1-q)),F(s*w*p/2,d/2,rise*(1-p)+.09),mat)
        beam(F(s*w/2,-d/2,0),F(s*w/2,d/2,0),.32 if ornate else .22,5)
    beam(F(0,-d/2-.28,rise+.08),F(0,d/2+.28,rise+.08),max(.2,w*.025),4)

def dwelling(x,y,z,w,d,h,a,mat,fine=False):
    F=frame(x,y,z,a)
    block(F(0,0,-1.85),(w+.14,d+.14,5),rand.choice([2,3]),a)
    block(F(0,0,h/2+.25),(w,d,h-.5),rand.choice([4,4,6,12]),a)
    block(F(0,0,h-.18),(w+.35,d+.35,.37),5,a)
    for s in (-1,1):
        for j in (-1,1):
            block(F(s*w*.49,j*d*.49,h*.5),(.28,.28,h),5,a)
        block(F(0,s*d*.5,1.65),(1.36,.19,2.3),11,a)
        for j in (-1,1):
            block(F(w*.28*j,d*.5*s,h-.94),(.87,.17,1.05),11,a)
            block(F(w*.5*s,d*.23*j,h-.94),(.17,1.05,1.05),11,a)
        if h>5:
            block(F(0,0,3.2),(w+.25,d+.25,.28),5,a)
    roof(frame(x,y,z+h,a),w+1.15,d+1.36,w*u(.52,.72),mat,fine)
    if fine or (x-477)**2+(y-144)**2<120**2:
        for j in (-1,1):
            for s in (-1,1):
                P=frame(*F(s*w*.335,j*d*.22,h+w*.122),a+pi/2)
                block(P(0,0,0),(d*.255,w*.37,w*.24),27,a+pi/2)
                roof(P,d*.32,w*.44,w*.223,mat,True)
                block(P(0,-s*w*.19,-w*.08),(.84,.12,w*.13),11,a+pi/2)
    block(F(w*.24,d*.24,h+w*.39),(.75,.83,w*.59),3,a)

# Independently sculpted landscape from the local relief study
from mathutils import noise
noise.seed_set(45)
def mesh_object(name,verts,polys,material_indices):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],polys)
    mesh.update()
    for mat in mats:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.asarray(material_indices,dtype=np.int32))
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    return obj

def surface():
    yy,xx=np.mgrid[0:1001,0:1001]
    verts=np.stack((xx*2-600,yy*2-600,land),axis=-1).reshape(-1,3)
    indices=(xx+yy*1001)[:-1,:-1].ravel()
    faces=indices[:,None]+[0,1,1002,1001]
    mesh=bpy.data.meshes.new('Highland')
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co',verts.astype('f').ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index',faces.astype('i').ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(len(faces),dtype='i')*4)
    mesh.materials.append(mats[0])
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    mesh.update()
    scene.collection.objects.link(bpy.data.objects.new('Terrain | proposed grading',mesh))
surface()
group='Distant foothills'
for edge in range(4):
    for k in range(1000):
        def point(i,t):
            x,y=[(i,0),(i,1000),(0,i),(1000,i)][edge]
            return (400+(2*x-1000)*(1+2*t),400+(2*y-1000)*(1+2*t),
                    land[y,x]*(1-t)-42*t)
        quad(point(k,0),point(k+1,0),point(k+1,1),point(k,1),0)

# A distant original mountain skyline, beyond the footprint study.
group='Mountain horizon'
for i in range(115):
    a=u(-1,2.9)
    r=u(2150,4200)
    x,y=410+r*cos(a),270+r*sin(a)
    b=u(355,760)
    h=u(240,710)
    offset=u(-280,280)
    previous=None
    for j in range(22):
        t=j/21
        ring=[]
        for k in range(56):
            f=2*pi*k/56
            p=Vector((x+b*t*cos(f)+offset*(1-t),y+b*t*sin(f),h*(1-t)-25))
            p.z+=noise.fractal(p*.004,1,2,5)*155+noise.noise(p*.018)*28
            ring.append(p)
        if previous:
            for k in range(56):
                p,q,v=ring[k],ring[k-1],previous[k]
                normal=(p-q).cross(v-q).normalized()
                quad(q,p,v,previous[k-1],15 if p.z>315 and abs(normal.z)>.38 else 16)
        previous=ring

group='Roads and bridges'
for key,width in [('outer',6.4),('civic',8),('main',8.2)]:
    path=survey[key]
    prev=None
    for i,(x,y,z) in enumerate(path):
        dx,dy,dz=path[min(len(path)-1,i+1)]-path[max(i-1,0)]
        a=atan2(dy,dx)
        F=frame(x,y,z+.16,a)
        section=[F(0,r*width,0) for r in [-.5,-.38,-.34,.34,.38,.5]]
        on_deck=key=='main' and -5.5<survey['chain'][i]-survey['bridges'][1,0]<12.4
        if prev and not on_deck:
            for j in range(5):
                quad(prev[j],section[j],section[j+1],prev[j+1],20 if j in [1,3] else 13)
            for j,s in [(0,-1),(5,1)]:
                quad(prev[j],section[j],F(0,s*(width*.5+.45),-.61),
                     (prev[j][0],prev[j][1],prev[j][2]-.61),13)
        if key=='main':
            t=survey['chain'][i]
            for station,half in survey['bridges']:
                if station==survey['bridges'][1,0] and -5.5<t-station<12.4:continue
                if abs(t-station)<half+5:
                    block(F(0,0,-.04),(1.65,width+.6,.35),4,a)
                    for offset in [-.5,0,.5]:
                        block(F(offset,0,.155),(.46,width+.48,.1),6,a)
                    for s in (-1,1):
                        if i%2==0:
                            block(F(0,s*width*.5,-5),(.34,.34,13.3),5,a)
                        block(F(0,s*width*.5,1.36),(1.67,.22,.23),6,a)
        prev=section

group='Urban plots'
for i,x,y,deg,grade,w,d in lots:
    group='Homes | '+city['proposed_plan']['zones'][i]['name']
    a=radians(deg)
    depth=u(.46,.63)*d
    x,y,_=frame(x,y,0,a)(0,(d-depth)*.5-1.25,0)
    h=u(5.75,6.9) if i==2 or (i!=4 and rand.random()<.45) else u(3,4.25)
    dwelling(x,y,terrain(x,y),w*u(.71,.87),depth,h,a,rand.choice([7,7,8,8,9,10]),i==4)

# The lower road wraps around a timber bridge and a separate raised drawbridge.
group='Approach | gate and outer works'
def tower(x,y,z,r=7):
    barrel(x,y,z-18,r*1.23,25,3,r,16)
    for h in [5.7,7.15]:
        barrel(x,y,z+h,r*1.11,.5,2,n=16)
    for k in range(12):
        a=pi*k/6
        block((x+r*cos(a),y+r*sin(a),z+9.4),(.49,.49,4.6),5,a)
        block((x+r*cos(a),y+r*sin(a),z+8.15),(.27,r*.545,1.44),4,a)
    barrel(x,y,z+11.4,r*1.35,r*.69,9,.58,12)
    barrel(x,y,z+11.4+r*.69,.31,1.9,6,.1)

landmarks.entrance(mesh_object,survey['main'])
station=survey['bridges'][1,0]
bridge=survey['main'][np.abs(survey['chain']-station).argmin()].copy()
bridge[2]+=.13
landmarks.entrance(mesh_object,survey['main'],bridge=bridge)
watercourse.build(bridge,mesh_object)

group='City walls'
wall=[(176,111.76),(211,66),(275,11),(374,-14),(464,-54),(543,12),(595,86),
      (705,173),(745,270),(827,409),(778,536),(852,632),(805,724),(646,755),
      (494,698),(398,554),(314,504),(229,458),(198,299),(176,171.6)]
for j,((x,y),(x2,y2)) in enumerate(zip(wall,wall[1:])):
    length=hypot(x2-x,y2-y)
    count=round(length/4)
    a=atan2(y2-y,x2-x)
    for k in range(count):
        t=(k+.5)/count
        px,py=x+(x2-x)*t,y+(y2-y)*t
        z=round(terrain(px,py)*.5)*2
        F=frame(px,py,z,a)
        block(F(0,0,1),(length/count+.27,5.8,18),3,a)
        block(F(0,0,9.8),(length/count+.3,6.17,.62),2,a)
        block(F(0,0,10.5),(length/count+.25,4.6,1.1),5,a)
        for p in range(6):
            barrel(*F((p-2.5)*.67,-2.48,10),.36,u(2,2.6),4,.19,6)
    if j:
        tower(x2,y2,terrain(x2,y2)+1,7.6) if j<len(wall)-2 else None

group='Dragonsreach | summit'
def hall(x,y,z,w,d,h,a,mat=10):
    F=frame(x,y,z,a)
    block(F(0,0,-12),(w+3,d+3,25),3,a)
    block(F(0,0,h/2),(w,d,h),4,a)
    for s in (-1,1):
        for k in range(13):
            t=(k-6)*d/13
            block(F(s*w*.501,t,h*.55),(.21,d/18,h*.55),11,a)
            beam(F(s*w*.66,t,0),F(s*w*.5,t,h),w*.034,5)
            block(F(s*w*.502,t,h*.56),(.33,.4,h*.53),6,a)
        for k in range(9):
            block(F(w*(k-4)*.113,s*d*.505,h*.54),(w*.07,.52,h*.56),11,a)
            block(F(w*(k-4)*.113,s*d*.512,h*.54),(.39,.49,h*.54),6,a)
    roof(frame(x,y,z+h,a),w*1.22,d*1.16,w*.71,mat,True)
a=-pi/4
F=frame(677,645,115,a)
barrel(677,645,52,98,63,1,74,18)
barrel(677,645,111,77,5,3,77,32)
def crest(x,y,z,w,d,h,rise,eye=False):
    # Each stage is a separate hall. The projecting verge frames the wheel light.
    T=frame(*F(x,y,z),a)
    block(T(0,0,h/2),(w,d,h),28,a)
    for s in (-1,1):
        for j in range(-6,7):
            v=j*w/13
            block(T(v,s*d*.504,h*.515),(w*.057,.43,h*.64),11,a)
            for i in [-1,1]:
                block(T(v+i*w*.02,s*(d*.5+.23),h*.515),(.12,.17,h*.6),6,a)
            if j%2==0:
                beam(T(v,s*(d*.5+.24),0),T(v,s*(d*.5+.24),h),.46,4)
            v=j*d/13
            block(T(s*w*.504,v,h*.55),(.44,d*.055,h*.57),11,a)
            block(T(s*(w*.5+.25),v,h*.55),(.23,.18,h*.59),6,a)
            if j%2==0:beam(T(s*(w*.5+1.63),v,0),T(s*w*.5,v,h),.59,5)
        for k in [h*.17,h*.8,h*.96]:
            block(T(0,s*(d*.5+.2),k),(w+.6,.51,.54),4,a)
            block(T(s*(w*.5+.2),0,k),(.51,d+.6,.54),4,a)
    width=w*1.21
    roof(frame(*T(0,0,h),a),width,d+4,rise,10,True)
    for side in [-1,1]:
        t=side*(d*.5+2.33)
        for s in (-1,1):
            beam(T(s*width*.54,t,h-.55),T(0,t,h+rise+.37),.88,5)
            beam(T(s*width*.46,t,h+.15),T(0,t,h+rise*.9),.32,6)
            beam(T(s*width*.5,t,h),T(-s*width*.5,t,h),.72,5)
            # Swept and tapered timbers above the ridge.
            prev=T(0,t,h+rise)
            for i in range(1,11):
                v=i*.1
                p=T(s*width*(.182*v-.089*v*v),t+side*v*v*2.5,h+rise*(v*.28+1))
                beam(prev,p,width*(.048-.032*v),4)
                prev=p
            beam(prev,T(s*width*.082,t+side*3.7,h+rise*1.25),width*.022,6)
        if eye:
            radius=min(rise*.212,w*.139)
            for j in range(36):
                def spoke(i,r,dp):
                    theta=i*pi/18
                    return T(r*cos(theta),t+side*dp,h+rise*.408+r*sin(theta))
                shape([spoke(j,radius,.36),spoke(j+1,radius,.36),spoke(0,0,.36)],[(0,1,2)],11)
                for r,m,b in [(radius,6,.34),(radius*.84,4,.27),(radius*.38,6,.21)]:
                    beam(spoke(j,r,.51),spoke(j+1,r,.51),b,m)
                if j%3==0:beam(spoke(j,0,.44),spoke(j,radius,.44),.16,6)
        for i in (-1,1):
            for j in range(1,5):
                frac=j*.095
                beam(T(i*w*frac,t,h),T(i*w*frac,t,h+rise*(.91-1.63*frac)),.24,28)
# Stepped stone base, rear roof cluster, long lower galleries and lantern.
block(F(0,42,16),(67,54,33),3,a)
for s in [-1,1]:
    for j in range(6):
        block(F(s*33,20+j*9,15),(3,4,32),2,a)
    crest(s*20.3,42,32,18,45,12,20)
    crest(s*32,0,1,25,31,13,13)
    crest(s*30,-21,1,14,18,9,9)
    crest(s*18,-31,1,11,25,8,8)
crest(0,41,32,22,48,17,24,True)
crest(0,0,1,34,36,20,26,True)
crest(0,-34,1,22,32,11,13,True)
crest(0,0,41,17,19,17,14,True)
crest(0,0,69,13,14,12,11)
crest(0,0,89,8,10,6,7)
for s in [-1,1]:
    block(F(s*7.4,-55,5),(.89,.89,10),5,a)
    beam(F(s*7.4,-55,6),F(s*4,-55,10),.7,6)
    for j in range(15):
        block(F(s*(.14+j*.26),-50.47,4.75),(.25,.56,8),27,a)
    for z in (2,4,7.5):block(F(s*2,-50.81,z),(4,.16,.19),11,a)
roof(frame(*F(0,-54,10),a),17,8,8,10,True)
for k in range(56):
    block(F(0,-110+.55*k,-19+.36*k),(22,.62,1),2,a)
for s in [-1,1]:
    beam(F(s*11,-111,-17),F(s*11,-79,3),1.25,3)
group='Wind | temple and tree court'
hall(437,386,69,24,34,10,pi/4,9)
barrel(484,327,53,23,3.3,2,n=36)
barrel(484,327,56,2.1,13,4,1.1)
for k in range(55):
    a=u(0,2*pi)
    r=u(1,11)
    x,y,z=484+r*cos(a),327+r*sin(a),73-r*.36+u(-2,2)
    beam((484,327,63),(x,y,z),.48,5)
    barrel(x,y,z,3.4,3.6,18,.8,8)

group='Plains | market'
barrel(477,144,43,33,2.6,24,n=48)
market=random.Random(23)
for j in range(42):
    r0=j*.79
    r1=r0+.78
    n=max(6,round(5*r1))
    for k in range(n):
        def paving(r,delta):
            t=(k+delta+(j%2)*.5)*2*pi/n
            return (477+r*cos(t),144+r*sin(t),45.62)
        quad(paving(r0,.008),paving(r1,.008),paving(r1,.992),paving(r0,.992),market.choice([22,24,26]))
for j in range(4):
    for k in range(18):
        t=(k+j*.5)*pi/9
        block((477+1.59*cos(t),144+1.59*sin(t),45.79+j*.255),(.44 if j==3 else .36,.544,.25),market.choice([22,23,24,25]),t)
barrel(477,144,45.63,1.41,.34,11,n=32)
for s in [-1,1]:
    block((477,144+1.67*s,47.33),(.27,.31,3.46),28)
    beam((477,144+1.67*s,48.24),(477,144+.97*s,48.91),.19,27)
    for z in [46.62,48.41,48.81]:block((477,144+1.67*s,z),(.32,.36,.11),11)
block((477,144,48.95),(.42,4.13,.31),27)
beam((477,141.8,47.76),(477,146.1,47.76),.26,4)
beam((477,141.81,47.76),(477,141.81,47.24),.09,11)
beam((477,141.81,47.24),(477,141.47,47.24),.09,27)
for j in range(21):
    beam((477,143.68+.033*j,47.76),(477,143.71+.033*j,47.76),.34,8)
beam((477.13,144,47.76),(477.13,144,45.79),.036,8)
for x,y in [(461,155),(508,142),(502,164)]:
    a=atan2(477-x,y-144)
    F=frame(x,y,45.63,a)
    for i in [-1,1]:
        for s in [-1,1]:
            block(F(i*3.6,s*1.45,1.61),(.19,.19,3.42),28,a)
            beam(F(i*3.6,s*1.45,2.36),F(i*2.98,s*1.45,3.12),.14,27)
        block(F(0,i*1.45,3.16),(7.8,.18,.18),27,a)
        block(F(i*3.58,0,1),(.2,2.9,2.1),27,a)
    for i in range(32):
        block(F((i-15.5)*.22,-1,.55),(.216,.14,1.16),market.choice([27,28,29]),a)
    block(F(0,-1,1.14),(7.5,1.01,.14),29,a)
    for i in range(8):
        v=(i-3.5)*.86
        block(F(v,-1,1.26),(.79,.71,.19),4,a)
        for j in range(20):
            barrel(*F(v+market.uniform(-.31,.31),market.uniform(-1.26,-.74),market.uniform(1.3,1.4)),.083,.14,[14,18,19][i%3],.04,7)
    for i in range(14):
        for j in range(12):
            def cloth(k,l):
                v=(k-7)*.59
                return F(v,(l-6)*.39,3.96-abs(l-6)*.14-.36*cos(v*.37))
            m=31 if i%2 else 32
            quad(cloth(i,j),cloth(i+1,j),cloth(i+1,j+1),cloth(i,j+1),m)
        for j in (0,12):
            p,q=cloth(i,j),cloth(i+1,j)
            quad(p,q,(*q[:2],q[2]-.32),(*p[:2],p[2]-.32),m)
group='Stables | meadow'
for x,y,a in [(107,-4,radians(40)),(186,-72,0)]:
    z=terrain(x,y)
    F=frame(x,y,z,a)
    block(F(0,0,-2),(19,28,4.3),3,a)
    for k in range(-4,5):
        for s in (-1,1):
            block(F(s*8,k*3,3),(.6,.6,6),5,a)
            beam(F(s*8,k*3,4),F(s*5,k*3,6),.4,4)
            if k%2==0:
                block(F(s*5,k*3,1.2),(6,.2,2),4,a)
    roof(frame(x,y,z+6,a),21,30,8,7,True)
    roof(frame(x,y,z+8.5,a+pi/2),14,23,6.2,7,True)
    for k in range(20):
        block(F(u(-7,7),u(-12,12),1),(1.7,2.1,1.7),8,a)
# Fence lines and cultivated fields along the margins.
group='Crofts'
for x,y in [(276,-368),(405,-408),(568,-407),(-96,-328),(-165,-193),(769,-344),(965,-225)]:
    for j in range(38):
        start=None
        for k in range(32):
            a,b=x+j*2.1+.31*k,y+k*3
            z=terrain(a,b)
            if start:
                beam(start,(a,b,z),1.71,[18,19,20][int(x)%3],.35)
            start=(a,b,z)
            if j in (0,37):
                block((a,b,z+.54),(.23,.23,1.45),5)
                if k:
                    beam((a-.31,b-3,terrain(a-.31,b-3)+1),(a,b,z+1),.16,4)

group='Upland pasture'
for k in range(2800):
    a=u(-pi,pi)
    r=u(675,1030)
    x,y=410+r*cos(a),295+r*sin(a)
    if x<-590 or y<-590 or x>1390 or y>1390 or (x<340 and y<130):
        continue
    z=terrain(x,y)
    h=u(6,22)
    for j in range(3):
        barrel(x,y,z+h*(.06+j*.2),h*(.17-.03*j),h*.51,17,0,7)
for k in range(11500):
    x,y=u(-370,945),u(-470,860)
    if (x>90 and y>-290 and x<828 and y<722) or in_road(x,y):
        continue
    z=terrain(x,y)
    r=u(.14,1.15)
    if k%3==0:
        barrel(x,y,z-r*.25,r,r*.62,1,.45*r,7)
    else:
        barrel(x,y,z-.1,r*.37,r*.71,18,.01,5)

# Roadside fieldwork. Reserve both bridge decks and keep the carriageway clear.
group='Approach | vegetation and verges'
path=survey['main']
for i,(x,y,z) in enumerate(path[:670]):
    dx,dy,_=path[i+1]-path[i]
    a=atan2(dy,dx)
    if min(abs(survey['chain'][i]-st)-half for st,half in survey['bridges'])<6:
        continue
    for s in (-1,1):
        if i%2==0 and (200<i<291 or 338<i<394):
            f=frame(x,y,z,a)
            block(f(0,s*5,0.54),(.17,.17,1.7),5,a)
            for h in (.46,1.05):
                block(f(0,s*5,h),(3.14,.1,.12),6,a)
        if i>300 and i%3==0 and not (x>128 and y<160):
            f=frame(x,y,z,a)
            block(f(0,s*4.15,.06),(4.56,.32,.36),2,a)
        for _ in range(18 if i<290 else 5):
            off=s*u(4.6,17)
            X,Y=x-off*sin(a)+u(-.8,.8),y+off*cos(a)+u(-.8,.8)
            Z=terrain(X,Y)-.06
            if abs(X-107)<19 and abs(Y+4)<20 or X>150 and Y>101:
                continue
            r=u(.15,.67)
            for _ in range(7):
                t=u(-.19,.19)
                shape([(X+t-.065,Y,Z),(X+t+.065,Y+.06,Z),(X+t+u(-.35,.13),Y+u(-.24,.24),Z+r*u(.6,1.31))],
                      [(0,1,2)],rand.choice([7,18,19,18]))
# Dry grass groups and loose stones either side of the stone approach.
group='Gate | banks'
bank_rng=random.Random(470)
vary=bank_rng.uniform
for i in range(5800):
    x=vary(136,181)
    y=141.68+bank_rng.choice([-1,1])*vary(6.3,31)
    if abs(y-141.68)<(11.52 if x>165 else 7.68) or x>172:continue
    z=terrain(x,y)
    if i%5==0:
        r=vary(.05,.5)
        barrel(x,y,z-.1*r,r,r*.48,bank_rng.choice([1,23,24]),r*.52,6)
    if noise.noise(Vector((x*.24,y*.24,0)))<-.24:continue
    h=vary(.11,.61)
    for j in range(16):
        v=x+vary(-.32,.32)
        w=y+vary(-.32,.32)
        t=h*vary(.6,1.55)
        shape([(v,w-.023,z-.14),(v+.024,w+.023,z-.14),(v+vary(-.28,.18),w+vary(-.25,.3),z+t)],
              [(0,1,2)],bank_rng.choice([18,7,18,19,8,18]))
# Exposed broken rock clustered against steep ground
group='Outcrops'
steep=np.argwhere(np.hypot(*np.gradient(land))>.68)
for row,col in steep[::4]:
    x,y=col*2-600,row*2-600
    if not (-320<x<1150 and -250<y<920):
        continue
    if in_road(x,y):
        continue
    z=land[row,col]
    radius=u(1.25,4.3)
    pts=[]
    for v,r in [(-1,1),(.19,.92),(.59,.52)]:
        for j in range(7):
            a=j*2*pi/7
            pts.append((x+cos(a)*radius*r*u(.79,1.2),y+sin(a)*radius*r*u(.76,1.2),z+(v+u(-.15,.15))*radius))
    shape(pts,[(k+i,k+(i+1)%7,k+(i+1)%7+7,k+i+7) for k in (0,7) for i in range(7)]+[tuple(range(14,21))],rand.choice([1,1,3,16]))
group='Lower wall remnants'
for x,y,z,a,count in [(24,98,7.2,.2,16),(116,116,23.5,.38,12),(-68,65,7,1.23,15),(-35,277,23,.17,12)]:
    F=frame(x,y,z,a)
    for i in range(count):
        X,Y,_=F(3*i,0,0)
        h=u(2.7,6.6)
        block((X,Y,terrain(X,Y)+h*.5-1),(3.02,u(2.1,2.4),h+2),3,a)
    tower(x,y,terrain(x,y)-2,4.2)

for name,(v,f,mat) in batches.items():
    mesh_object(name,v,f,mat)
batches.clear()
cameras=[
 ('01 Approach',(-185,-117,72),(312,276,59),44),
 ('02 Terrace',(-460,-825,1045),(366,158,34),40),
 ('03 Gate',(140,144,37.1),(182,141.68,48.65),27),
 ('04 Climb',(-189,275,123),(85,202,24),33),
 ('05 Stable road',(72.8,-82.6,3.2),(90,21,16),25),
 ('06 Threshold',(163,141.45,40.37),(182,141.68,45.08),31),
 ('07 Dragonsreach',(459,506,127),(677,645,158),35),
 ('08 Market',(485,140,47.59),(468,146,47.31),29),
 ('09 Drawbridge',(112.4,239.94,40.85),(115.3,255.5,31.46),16.2),
 ('10 West elevation',(45,159,68),(182.16,141.68,50.33),65),
 ('11 Inbound',(116.53,271.85,32.5),(115.3,250.1,33.92),21),
 ('12 Channel',(121.9,236.7,44.36),(112.3,250.5,29.8),23.5),
 ('13 Waterline',(116.05,248.63,27.21),(105.37,249.68,25.1),22),
 ('14 Crossing',(121.9,236.7,44.36),(112.3,250.5,29.8),23.5)]
for name,eye,aim,lens in cameras:
    camera=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,camera)
    scene.collection.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    camera.lens=lens
    camera.clip_end=12000
    camera.clip_start=.1
scene.camera=bpy.data.objects[cameras[2][0]]
scene.render.filepath=str(dest/'still.png')
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.clip_end=12000
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.color_type='MATERIAL'
        area.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Whiterun.blend'))
draft='draft' in sys.argv
scene.cycles.samples=4 if draft else 24
scene.render.resolution_percentage=55 if draft else 100
for name,*_ in sorted(cameras,key=lambda c:c[0][:2] not in ('09','12','13','14')):
    if 'focus' in sys.argv and name[:2] not in ('09','12','13','14'): continue
    bpy.data.objects['Drawbridge | oak deck and chains'].hide_render=name.startswith('12 ')
    scene.camera=bpy.data.objects[name]
    scene.render.filepath=str(dest/(('draft-' if draft else '')+name+'.png'))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects['Drawbridge | oak deck and chains'].hide_render=False
