"""Local assembled-surface and camera tests. Blender background Python."""
import bpy,numpy as np,json,math
from mathutils import Vector
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
d=Path(bpy.data.filepath).parent/'water'
tag=Path(bpy.data.filepath).stem.split('-')[-1]
plan=json.loads((d/'plan.json').read_text())
assert all(not l.is_missing for l in bpy.data.libraries)
assert np.allclose(next(o for o in s.objects if 'spring crown' in o.name).dimensions,[118.3,123.6,80.58],atol=.01)
dg=bpy.context.evaluated_depsgraph_get()
def cast(x,y,z):
    ok,p,n,i,ob,t=s.ray_cast(dg,(float(x),float(y),float(z+3.5)),(0,0,-1),distance=36)
    return (round(p.z,3),ob.name) if ok else (-200,'missing')
tests={}
def route(k,p,n=1,tol=.49):
    points=np.array(p)
    t=np.r_[0,np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1).cumsum()]
    samples=np.array([np.interp(np.arange(.12,t[-1],n),t,a) for a in points.T]).T
    bad=[]
    for x,y,z in samples:
        h,name=cast(x,y,z)
        if abs(h-z)>tol:bad.append([round(float(x),2),round(float(y),2),round(float(z),2),h,name])
    tests[k]=dict(samples=len(samples),bad=bad)
    print(k,len(bad),len(samples),bad[:1],bad[-1:],flush=True)
for k,a,b,w,n,f in plan['stairs']:
    p=[a];a=np.array(a,float);b=np.array(b,float);length=np.linalg.norm((b-a)[:2])
    landing=min(1.62,(length-n*.273)/(f-1))
    run=(length-landing*(f-1))/f
    for j in range(f):
        for st in ([0,landing] if j<f-1 else [0]):
            u=a+(b-a)*((run*(j+1)+j*landing+st)/length)
            u[2]=a[2]+(b[2]-a[2])*(j+1)/f;p.append(u)
    route(k,p,.21,.245)
    direction=(b-a)/length
    lateral=np.array([-direction[1],direction[0],0])
    for side in (-1,1):
        route(f'{k} side {side}',np.array(p)+lateral*w*.31*side,.21,.245)
for side in (-1,1):
    loop=[[485+side*27*np.sin(t),327-27*np.cos(t),98.7] for t in np.linspace(0,math.pi,51)]
    route(f'court {side}',[[485,281,98.88],[485,289,98.88]]+loop+[[485,365,98.88],[485,366,98.88]],.5,.68)
route('gate',[[183,142,65.8],[208,141,64.8],[230,141,64.0],[252,141,64.1]],.5,.69)
route('terrace',[[484,229,98.7],[485,281,98.8]],.41)
route('tree north',[[485,366,98.7],[485,394,98.7]],.41)
route('pool',[[485,442,121],[485,467,121]],.23)
route('landing1',[[485,486.5,131.6],[485,495,131.6],[493,495,131.6]],.3)
route('landing2',[[521,495,146.6],[530,495,146.6],[532,497,146.6]],.24)
route('high bridge',[[559.8,524.8,167.88],[609,575,167.88],[612,578,168.6]],.39)
route('forge ledge',[[600,324,122],[614,324,122],[614,372,122],[625,393,122],[632,413,122.45],[643,441,125.42],[651,459,127]],.54)
route('forge access',[[694,459,146.7],[704,444,146.7],[702,426,146.7]],.41)
# Check the modeled clear strip, including first and last portions of every spur.
with np.load(d.parent/'base.npz') as file:
    g=file['height'];ox,oy=file['origin']
for r in plan['routes']:
    if r['kind']=='lane':
        a=np.array(r['points'])
        z=g[np.rint(a[:,1]).astype(int)-oy,np.rint(a[:,0]).astype(int)-ox]
        route(r['id'],np.c_[a,z],.55,.8)
def visibility(k,target):
    cam=s.objects[k]
    screen=world_to_camera_view(s,cam,Vector(target))
    v=Vector(target)-cam.location
    ok,p,n,i,ob,t=s.ray_cast(dg,cam.location,v.normalized(),distance=v.length+4)
    return [list(np.round(list(screen),3)),ob.name if ok else 'open',list(np.round(list(p),1))]
views={}
for k in ['EAGLE','RISE','UPLAND','TERRACES','CROWN','SOUTH','EXTERIOR','CARVING','RIDGELINE']:
    views[k]=[visibility(k,point) for point in [(723,433,184),(719.3,427.8,149.3)]]
    print(k,[e[1] for e in views[k]],flush=True)
water=[(465,398,98.5),(505,399,98.6),(465,210,90),(531,463,118),(458,458,118),(485,372,98.9),(217,140,52.6),(217,200,65.4),(575,574,157.1),(604,543,157.1),(-9,224,22.3),(115,259,35.1)]
hits=[(p,cast(*p)) for p in water]
print(hits,flush=True)
(d/(tag+'-check.json')).write_text(json.dumps(dict(paths=tests,views=views,water=hits),indent=1))


assert bpy.data.collections['WR | Crown and valley '+tag]['route_revision']==plan['revision']
assert all(not t['bad'] for t in tests.values()),'Found a route discontinuity'
for k in ['EAGLE','UPLAND','TERRACES','CROWN','SOUTH','CARVING','RIDGELINE']:
    for (x,y,z),name,_ in views[k]:
        assert 0<x<1 and 0<y<1 and z>0 and name.startswith('Skyforge |'),(k,name)
for (_,_,z),(h,name) in hits:
    assert abs(z-h)<.3 and name.startswith(('Cloud |','Races |','West | two reaches')),(z,h,name)
print('PASS',sum(t['samples'] for t in tests.values()),'surface probes',len(hits),'water corridor checks',flush=True)
