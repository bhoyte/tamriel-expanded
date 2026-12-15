"""Check the saved assembly including Flow04 probes, street headroom and walk profiles."""
from pathlib import Path
import json,runpy,math,bpy,numpy as np
root=Path(__file__).resolve().parent
s=bpy.context.scene
tag=Path(bpy.data.filepath).stem.split('-')[-1]
folder=Path(bpy.data.filepath).parent
D=folder/'street'
index=json.loads((D/(tag+'-index.json')).read_text())
routes=json.loads((folder/'water/plan.json').read_text())
assert all(o['object'] in s.objects for o in index['objects'])
assert routes['revision']==index['revision']
with np.load(D/'ground.npz') as f:g=f['height'];ox,oy=f['origin']
def at(x,y):
    u,v=x-ox,y-oy;i,j=int(u),int(v)
    u-=i;v-=j
    return float((1-v)*((1-u)*g[j,i]+u*g[j,i+1])+v*((1-u)*g[j+1,i]+u*g[j+1,i+1]))
dg=bpy.context.evaluated_depsgraph_get()
def hit(x,y,h):
    ok,p,n,i,ob,t=s.ray_cast(dg,(float(x),float(y),float(h+2.32)),(0,0,-1),distance=6)
    return (round(p.z,3),ob.name) if ok else (-199,'missing')
report={}
def test(name,points,tol=.36,step=.32):
    bad=[];last=None;delta=[]
    for x,y,h in points:
        z,obj=hit(x,y,h)
        if last is not None:delta.append(abs(z-last))
        if abs(z-h)>tol or (last is not None and abs(z-last)>step):
            bad.append([round(float(v),3) for v in [x,y,h,z]]+[obj])
        last=z
    print(name,len(points),len(bad),round(max(delta),3),bad[:1],bad[-1:],flush=True)
    report[name]=dict(count=len(points),bad=bad,max_delta=round(max(delta),3))
def path(points,step=.24):
    p=np.array(points)
    d=np.r_[0,np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1).cumsum()]
    return np.array([np.interp(np.arange(0,d[-1],step),d,a) for a in p.T]).T
axis=np.array(routes['routes'][0]['points'])
for v in [-3,-1.5,0,1.5,3]:
    p=[(x,np.interp(x,*axis.T)+v) for x in np.arange(231,463,.25)]
    test('gate lane '+str(v),[(x,y,at(x,y)+.14) for x,y in p])
for side in [-1,0,1]:
    q=path([[459,135],[468,137],[474,137],[482,138],[484,144],[484,162],[484,175],[484,179.8]])
    test('well '+str(side),[(x+side,y,at(x+side,y)+.1) for x,y in q])
    p=[[484,144+side,77.53],[506,144+side,77.53]]
    for i in range(3):
        for k in [5.18,6.61]:p.append([506+6.61*i+k,144+side,77.54+2.5*(i+1)])
    p.append([532.4,144+side,85.04])
    test('inn '+str(side),path(p,.19))
for j,y in enumerate((138.4,149.6,154.77,159.94)):
    test('receiving door '+str(j),path([[506.1,y,77.53],[516.51,y,77.58]],.2))
    ok,p,n,i,ob,_=s.ray_cast(dg,(512,y,78.65),(1,0,0),distance=6)
    print('door ray',y,p.x,ob,flush=True)
    assert ok and ob.get('role')=='inn' and 516.65<p.x<517.21,(y,p,ob)
lots=json.loads((D/'sites.json').read_text())['lots']
entries=[]
for r in lots:
    x,y=r['centre'];a=r['angle'];direction=np.array([-math.sin(a),math.cos(a)])
    v=np.array([x,y])-direction*r['depth']/2
    q=path([r['origin'],v+direction*.18],.22)
    heights=[hit(u,w,at(u,w)+.19) for u,w in q]
    biggest=float(np.max(np.abs(np.diff([t[0] for t in heights]))))
    entries.append(dict(id=r['id'],max_change=round(biggest,3),end=heights[-1]))
print('Entries needing closer work',[(r['id'],r['max_change']) for r in entries if r['max_change']>.32],flush=True)
(D/(tag+'-check.json')).write_text(json.dumps(dict(paths=report,entries=entries),indent=1))
runpy.run_path(str(root/'check_water.py'))
assert all(not v['bad'] for v in report.values())
assert all(row['max_change']<=.32 for row in entries)
print('Street checks',sum(r['count'] for r in report.values()),flush=True)
