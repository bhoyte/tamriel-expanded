"""Recover actual street ridges, then site thresholds on the exposed, built street surfaces."""
import bpy,sys,math,json
from math import cos,sin,pi,hypot
from pathlib import Path
import numpy as np
s=bpy.context.scene
D=Path(bpy.data.filepath).parent
assert Path(bpy.data.filepath).stem=='Whiterun-Street05'
read=lambda p:json.loads(p.read_text())
F=D/'facade'
F.mkdir(exist_ok=True)
registry=read(D/'street/Street05-index.json')
homes=read(D/'street/sites.json')['homes']
rows=read(D/'Flow04-floors.json')[17:]
lots=read(D/'plots.json')['landmarks']
with np.load(D/'water/reserve.npz') as f:
    mask=f['reserved'];rx,ry=f['origin']
def tile(r):
    x,y=r['centre']
    return chr(65+min(10,max(0,int((x+200)//100))))+str(min(11,max(1,9-math.floor(y/100)))).zfill(2)
def original(s):
    return [o for o in s.objects if o.name.endswith('frontages') and o.name[1:3].isdigit()]
def analyse():
    old={}
    for ob in original(s):
        vs=np.empty((len(ob.data.vertices),3),'f4')
        ob.data.vertices.foreach_get('co',vs.ravel())
        old[ob.name[:3]]=vs
    for r,row in zip(sorted(homes,key=tile),rows):
        x,y=r['centre'];a=r['angle'];b=r['grade']
        assert tile(r)==row[0] and abs(r['width']*r['depth']-row[1])<.14
        r['levels']=row[2]
        vs=old[row[0]]
        high=[]
        for k in [-1,1]:
            u=x-k*.5*r['depth']*sin(a);v=y+k*.5*r['depth']*cos(a)
            z=vs[(abs(vs[:,0]-u)<.001)&(abs(vs[:,1]-v)<.001),2]
            if len(z):high.append(float(z.max()))
        assert high and min(high)>b+3.15*r['levels']+1.3,(r,high)
        r['crest']=round(max(high),4)
    print('Ridges',len(homes),flush=True)
    # Omit facades scheduled for replacement, keep streets, service objects and walls.
    for ob in original(s):ob.hide_set(True)
    for o in registry['objects']:
        if o['kind'] in ('compound','frontage','stoop','workshop'):s.objects[o['object']].hide_set(True)
    for name,x,*_ in lots:s.objects[name+' | '+str(round(x))+' east'].hide_set(True)
    # Stand-ins for other properties stop proposed entries in occupied space.
    vertices=[];faces=[]
    for h in homes+[dict(centre=[x,y],angle=math.radians(a),width=w*(.82 if 'Shack' in name else .67),depth=d*.83,grade=b) for name,x,y,b,w,d,a,_ in lots]:
        x,y=h['centre'];a=h['angle'];c=cos(a);t=sin(a)
        n=len(vertices)
        for z in (h['grade']-12,h['grade']+29):
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                u=i*h['width']/2;v=j*h['depth']/2
                vertices.append((x+c*u-t*v,y+t*u+c*v,z))
        for i in range(4):faces.append((n+i,n+(i+1)%4,n+4+(i+1)%4,n+4+i))
        faces.append(tuple(n+j for j in range(4,8)))
    mesh=bpy.data.meshes.new('Occupied pads');mesh.from_pydata(vertices,[],faces);mesh.update()
    o=bpy.data.objects.new('Occupied pads',mesh);s.collection.objects.link(o)
    s.view_layers[0].update()
    dg=bpy.context.evaluated_depsgraph_get()
    terrain=s.objects['Valley | registered hill and distant ranges']
    def grade(x,y):
        hit,p,_,_=terrain.ray_cast((x,y,350),(0,0,-1),distance=600)
        if not hit:return None
        z=p.z
        ok,b,_,_,ob,_=s.ray_cast(dg,(x,y,z+2.42),(0,0,-1),distance=4)
        if not ok or not ob.name.startswith(('Valley |','Lanes |','West | worn','Races |','G08 / Market paving','F08 / Gate road','G08 / Gate road','E08 / Gate road')):return None
        return b.z
    def candidate(a,w,d,du,x,y,b,facing):
        c=cos(a);t=sin(a)
        X=x+du*c+d/2*t;Y=y+du*t-d/2*c
        def xy(u,v):return X+u*c+v*t,Y+u*t-v*c
        for length in [1.63,1.12,.76]:
            good=True
            for u in [0,-.83,.83]:
                for v in [.32,length*.5,length]:
                    px,py=xy(u,v)
                    if mask[round(py)-ry,round(px)-rx]:
                        good=False;break
                if not good:break
            if good:break
        if not good:return
        # The landing can be flush with a lane. A step must stay on the lot side.
        z=[]
        for u in [0,-.53,.53]:
            for v in [length+.36,length,length*.52,.21]:
                q=grade(*xy(u,v))
                if q is None:return
                z.append(q)
        end=max(z[1],z[5],z[9])
        sill=max(z[1:4]+z[5:8]+z[9:])+.062
        spread=sill-min(z[1],z[5],z[9])
        if spread>.72 or max(z)-min(z)>.99 or abs(b-sill)>3.0:return
        for u in [0,-.52,.52]:
            for lev in [.18,1.2,2.06]:
                ok,*_=s.ray_cast(dg,(*xy(u,.1),sill+lev),(t,-c,0),distance=length+.29)
                if ok:return
        cost=abs(sill-b)*.58+spread*3+abs(du)*.23+(.64 if facing else 0)+(.22 if facing==2 else 0)+(1.63-length)*.27
        return dict(x=round(X,4),y=round(Y,4),a=round(a,7),offset=round(du,3),face=facing,depth=length,sill=round(sill,4),foot=round(end,4),edge=[round(z[i],4) for i in [5,1,9]],cost=round(cost,4))
    previous={o['object'].split(' / ')[1]:o['apron'] for o in registry['objects'] if o['kind']=='frontage'}
    for r in homes:
        a=r['angle'];x,y=r['centre'];b=r['grade'];choices=[]
        for side in [0,1,3,2]:
            w,d=r['width'],r['depth']
            if side%2:w,d=d,w
            for m in [0,-1,1]:
                du=m*min(w*.23,w/2-1.45)
                option=candidate(a+side*pi/2,w,d,du,x,y,b,side)
                if option:choices.append(option)
                if option and option['cost']<.58:break
            if choices and min(e['cost'] for e in choices)<.85:break
        r['old_apron']=previous[r['id']]
        r['choices']=sorted(choices,key=lambda e:e['cost'])
    (F/'candidates.json').write_text(json.dumps(homes))
    print('Blocked',[(r['id'],r['centre']) for r in homes if not r['choices']],flush=True)
if __name__=='__main__':analyse()

