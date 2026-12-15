"""Fit working yards and short frontage rows against the locked plan and actual Flow04 roofs."""
import json,math
from pathlib import Path
import numpy as np
import cv2
from scipy.ndimage import distance_transform_edt as distance, map_coordinates
from set_index import tile

root=Path(__file__).resolve().parents[1]
D=root/'pipeline/set/art'
W=D/'street'
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
plan=read(D/'water/plan.json')
assert plan['revision']==read(root/'production/whiterun_routes.json')['plan_sha256']
plots=read(D/'plots.json')
with np.load(W/'survey.npz') as layer:
    offset=layer['origin']
    ground=layer['terrain']
    ids=layer['ids']
    classes=layer['names']
y,x=np.indices(ids.shape,dtype=float)
x+=offset[0];y+=offset[1]
with np.load(D/'water/reserve.npz') as layer:
    i,j=offset-layer['origin']
    reserved=layer['reserved'][j:j+len(x),i:i+x.shape[1]]
start=len(np.arange(-6800,-1100,32))+len(np.arange(-1100,-340,8))
height=map_coordinates(ground,[start+(y+340)/2,start+(x+340)/2],order=1)
assert abs(height[404,677]-77.44)<.01
np.savez_compressed(W/'ground.npz',height=height,origin=offset)
def sample(q):return map_coordinates(height,(q-offset).T[::-1],order=1,mode='nearest')
def disk(cx,cy,r):return (x-cx)**2+(y-cy)**2<=r*r
inner=np.zeros(ids.shape,'u1')
cv2.fillPoly(inner,[np.rint(np.array(plots['wall'])-offset).astype('i4')],1)
open_ground=np.array([k.startswith(('Valley |','Lanes |')) for k in classes])[ids]
solid=~open_ground
# The old market and stables shared a mesh, so protect both stable sites explicitly.
for xx,yy in [(107,-3),(816,27)]:
    solid|=(abs(x-xx)<28)&(abs(y-yy)<14)
free=(open_ground&(reserved==0)&(distance(~solid)>1.35))
free&=(x>-178)&(x<862)&(y>-190)&(y<424)&~disk(477,144,40)&~disk(485,327,63)
free&=~((x<198)&(y>36))&~((x>600)&(y>219))&~((x>425)&(y>366))
free&=~((x<355)&(x>232)&(y>90)&(y<130))
free&=~((x>381)&(x<443)&(y>108)&(y<144))
free&=~((x>506)&(x<540)&(y>130)&(y<166))
# Do not turn isolated rural roads into a continuous ring of houses.
housing=np.array(['frontages' in n for n in classes])[ids]
free&=(inner>0)|(distance(~housing)<23)
available=distance(free)
def inside(q):
    return np.all((q>offset+1)&(q<offset+np.array(height.shape[::-1])-2))
def index(q):return tuple(np.rint(q-offset).astype(int).T[::-1])
def axes(a):
    return np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
def corners(w,d):
    return np.array([[-w,-d],[w,-d],[w,d],[-w,d]])/2
def cells(poly):
    a=np.rint(poly-offset).astype('i4')
    i,j,w,h=cv2.boundingRect(a)
    im=np.zeros((h,w),'u1')
    cv2.fillConvexPoly(im,a-[i,j],1)
    r,c=np.nonzero(im)
    return r+j,c+i
def tile_id(pt):return tile(*pt)
def route_samples(r):
    p=np.array(r['points'])[:,:2]
    d=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    def at(t):return np.array([np.interp(t,d,u) for u in p.T])
    for t in np.arange(4,d[-1]-3,2.2):
        a=at(t);v=at(t+3)-at(t-3)
        if np.linalg.norm(v)<4.9:continue
        for side in [1,-1]:
            yield a,math.atan2(v[1]*side,v[0]*side)
candidates=[]
for r in plan['routes']:
    if r['kind'] not in ('lane','street','valley','spine') or r['id'] in ['city-01','city-02','west']:continue
    for origin,a in route_samples(r):
        frame=axes(a)
        for typ,w,d in [('court',12,13),('court',8.4,8.4),('row',8,10),('shop',6.2,6.8),('court',6.6,7),('store',5,4.6)]:
            edge=origin+frame[1]*(r['width']/2+2.3)
            mid=edge+frame[1]*d/2
            if typ=='court' and w<10 and (not inside(mid) or not inner[index(mid)]):continue
            if not inside(mid) or available[index(mid)]<min(w,d)*.45:continue
            poly=corners(w,d)@frame+mid
            if not inside(poly):continue
            ij=cells(poly)
            if not free[ij].all():continue
            q=np.linspace(origin,edge,9)
            if solid[index(q)].any() or (reserved[index(q)]&2).any():continue
            front=sample(edge+np.array([[-w*.4,0],[0,0],[w*.4,0]])@frame)
            h=height[ij]
            if np.ptp(h)>2.35 or np.ptp(front)>.9 or np.ptp(sample(q))>.74:continue
            if max(h)-front[1]>1.66 or front[1]-min(h)>1.5:continue
            score=(1.1 if typ=='court' else 0)+w*d*.14-2.8*np.ptp(h)+int(inner[index(mid)])*5
            score+=6*(r['kind']=='lane')+9*(r['id']=='city-00')
            candidates.append((float(score),r,typ,w,d,a,mid,origin,edge,front))
busy=np.zeros_like(ids,'u1')
lots=[]
for _,r,typ,w,d,a,mid,origin,edge,front in sorted(candidates,key=lambda v:-v[0]):
    frame=axes(a)
    poly=corners(w,d)@frame+mid
    ij=cells(poly)
    if busy[ij].any() or busy[index(np.linspace(origin,edge,12))].any():continue
    core=bool(inner[index(mid)])
    if not core and typ=='store' and len(lots)%3:continue
    if typ=='store' and len(lots)%2:continue
    if typ=='court' and w<7 and sum(l['kind']=='court' for l in lots)>=10:continue
    cv2.fillConvexPoly(busy,np.rint(corners(w+2,d+2)@frame+mid-offset).astype('i4'),1)
    cv2.line(busy,tuple(np.rint(origin-offset).astype('i4')),tuple(np.rint(edge-offset).astype('i4')),1,4)
    key=tile_id(mid)
    use=({'court':['wood','delivery','laundry','garden'],'row':['tenement','lodging'],'shop':['merchant','workshop'],'store':['covered store']}[typ])
    item=dict(tile=key,kind=typ,route=r['id'],use=use[len(lots)%len(use)],inner=core,angle=round(a,6),
              origin=origin.round(3).tolist(),centre=mid.round(3).tolist(),width=w,depth=d,grade=round(float(front[1]),3),
              floor=round(float(max(front)+.12),3),relief=round(float(np.ptp(height[ij])),2))
    lots.append(item)
# Stable IDs use coordinates so adding another court never renumbers the rest.
for v in lots:v['id']=v['tile']+'-'+('%d_%d'%tuple(np.rint(v['centre'])))
assert len({v['id'] for v in lots})==len(lots)
removed={row[0] for key in ['west/West03-plots.json','water/Flow04-plots.json'] for row in read(D/key)['removed']}
homes=[]
for i,(xx,yy,z,w,d,a,core,rear) in enumerate(plots['plots']):
    if i in removed:continue
    mid=np.array([xx,yy])
    edge=mid-axes(a)[1]*d*.45
    homes.append(dict(id='lot-%03d'%i,tile=tile_id(mid) if -200<=xx<900 and -200<=yy<900 else 'Fringe',
                     centre=[xx,yy],width=w*.88,depth=d*.90,angle=a,grade=z,inner=bool(core),rear=bool(rear)))
assert len(homes)==433
doc=dict(source='Flow04',revision=plan['revision'],lots=lots,homes=homes)
(W/'sites.json').write_text(json.dumps(doc,indent=1))
from collections import Counter
print(len(lots),Counter((v['inner'],v['kind']) for v in lots),Counter(v['use'] for v in lots))
print([(v['id'],v['kind']) for v in lots if v['route']=='city-00'])
