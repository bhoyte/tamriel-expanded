"""Terrain first. Compare equally scaled landforms with fixed-size houses."""
from pathlib import Path
import json
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from whiterun_survey import DEST,GRID,ROOT,WORLDS
from check_study import load

OUT=ROOT/'pipeline/urban'
work=ROOT/'pipeline/survey/terrain-study'
work.mkdir(exist_ok=True)
plan=json.loads((OUT/'terraces.json').read_text())
case=load('urban_plan')['terrace_test']
items=json.loads((DEST/'inventory.json').read_text())
low=np.array([142,-90])
size=(904,704)
row,col=low[::-1]-GRID[::-1]
area=np.s_[row:row+size[0],col:col+size[1]]
with np.load(DEST/'terrain.npz') as t:
    nav=t['nav'][area]
    land=t['land'][area]
with np.load(DEST/'map.npz') as t:
    surface=t['base'][area]
    water=t['water'][area]
def mono(p):
    mask=np.zeros(size,'uint8')
    cv2.fillPoly(mask,[np.int32(p)-np.int32(low)],1)
    return mask.astype(bool)
inside=mono(plan['wall'])
ok=np.isfinite(nav)&inside
_,group,stats,_=cv2.connectedComponentsWithStats(ok.astype('uint8'),8)
path=group==(1+np.argmax(stats[1:,4]))
def connected(mask):
    # A detached level can share a raster edge with the main city.
    links=[]
    ids=np.arange(mask.size).reshape(mask.shape)
    for dy,dx in [(0,1),(1,-1),(1,0),(1,1)]:
        a,b=np.where(mask & np.roll(mask,(-dy,-dx),(0,1)))
        good=abs(nav[a,b]-nav[a+dy,b+dx])<=1.25*np.hypot(dx,dy)
        links.append((ids[a[good],b[good]],ids[a[good]+dy,b[good]+dx]))
    from scipy.sparse.csgraph import connected_components
    i,j=map(np.concatenate,zip(*links))
    graph=csr_matrix((np.ones(len(i)),(i,j)),shape=(mask.size,mask.size))
    _,labels=connected_components(graph,directed=False)
    return labels.reshape(size)==labels[ids[142-low[1],185-low[0]]]

path=connected(path)
def dist(mask):
    return cv2.distanceTransform(np.uint8(~mask.astype(bool)),cv2.DIST_L2,5)

# Group joined building parts at a single registration point.
P=plan['survey']['points']
def anchor(r):
    k=r['name']
    if k.startswith('WRCastle'):return [618,583]
    if k.startswith('WRJorvaskr'):return [632,325]
    if k.startswith('WRGuardHouse'):return P['barracks'][:2]
    if k.startswith('WRSky'):return [722,450]
    return r['pivot'][:2]

rigid=[]
wall=np.zeros(size,bool)
with np.load(DEST/'projections.npz') as stamps:
    for r in items:
        if r['world']!=WORLDS[0] or r['status']!='measured':continue
        if r['group'] not in ('wall','building') or r['pivot'][0]>900:continue
        a,b=np.array(r['offset'])-[col,row]
        yy,xx=np.where(np.isfinite(stamps[r['id']]))
        xx+=a
        yy+=b
        assert min(xx)>=0 and min(yy)>=0 and max(xx)<size[1] and max(yy)<size[0]
        if r['group']=='wall':
            wall[yy,xx]=True
        else:
            rigid.append((r['name'],np.array(anchor(r))-low,xx,yy))

def stamp(s):
    mask=np.zeros(np.rint(np.array(size)*s).astype(int),bool)
    centers=[]
    for name,pt,x,y in rigid:
        a,b=np.rint(pt*(s-1)).astype(int)
        mask[y+b,x+a]=True
        centers.append([name,int(np.median(x)+a),int(np.median(y)+b)])
    return mask,centers

base_mask=stamp(1)[0]
# Pathfinding uses the connected navigation surface only. Penalties prefer a
# central line, away from eaves. Waypoints express the documentary itinerary.
def streets():
    safe=path&~base_mask&~wall
    clear=dist(~safe)
    cost=1+6/(.4+clear)**1.35
    cost[~safe]+=12
    index=np.full(size,-1,'int32')
    index[path]=np.arange(path.sum())
    yy,xx=np.where(path)
    src=[];dst=[];weight=[]
    for dy,dx in [(0,1),(1,-1),(1,0),(1,1)]:
        a,b=np.where(path & np.roll(path,(-dy,-dx),(0,1)))
        # Raster adjacency can jump between levels, particularly under roofs.
        good=abs(nav[a,b]-nav[a+dy,b+dx])<=1.25*np.hypot(dx,dy)
        a,b=a[good],b[good]
        u,v=a+dy,b+dx
        length=np.hypot(dy,dx)
        src.extend([index[a,b],index[u,v]])
        dst.extend([index[u,v],index[a,b]])
        w=(cost[a,b]+cost[u,v])*.5*length+np.minimum(80,abs(nav[a,b]-nav[u,v])**2*1.8)
        weight.extend([w,w])
    graph=csr_matrix((np.concatenate(weight),(np.concatenate(src),np.concatenate(dst))))
    routes=[
      [(185,142),(258,140),(355,129),(477,144)],
      [(477,144),(484,220),(484,282),(451,318),(484,370),(485,410),(486,460),(553,518),(593,558),(618,583)],
      [(484,282),(521,320),(484,370)],
      [(258,140),(274,215),(277,258),(271,331),(288,389),(315,434),(386,406),(451,318)],
      [(271,331),(334,345),(391,340),(451,318)],
      [(277,258),(345,266),(388,256),(484,282)],
      [(274,215),(329,218),(403,218),(477,144)],
      [(355,129),(352,173),(329,218)],
      [(258,140),(278,64),(324,47),(372,62),(418,91),(477,144)],
      [(355,129),(372,62),(405,3),(473,-14),(541,40),(568,81),(577,150),(525,144),(477,144)],
      [(324,47),(364,12),(405,3)],
      [(418,91),(461,50),(541,40)],
      [(577,150),(574,194),(529,199),(477,144)],
      [(521,320),(573,318),(618,324)],
      [(521,320),(555,269),(608,268),(618,324),(604,372),(573,387),(521,320)],
      [(484,370),(563,410),(604,372)],
      [(288,389),(239,337),(277,258)],
      [(271,331),(326,289),(345,266)],
    ]
    # Additional service paths around rear courts. Each starts on a retained route.
    routes.extend([
      [(288,389),(234,369),(204,355),(202,295),(224,273)],
      [(234,369),(273,451),(324,460),(315,434)],
      [(277,258),(278,311),(271,331),(324,369),(386,406)],
      [(386,406),(398,439),(425,419),(451,318)],
      [(329,218),(386,170),(392,141),(355,129)],
      [(258,140),(251,163),(304,166),(311,134),(278,64)],
      [(278,64),(239,116),(202,130),(185,142)],
      [(277,258),(235,224),(213,200),(204,155),(185,142)],
      [(477,144),(495,112),(534,90),(568,81)],
      [(372,62),(404,41),(442,25),(472,40),(519,26),(541,40)],
      [(405,3),(426,-19),(485,-33),(473,-14)],
      [(477,144),(459,184),(440,215),(403,218)],
      [(608,268),(645,242),(700,261),(737,292),(742,340),(715,369),(674,395),(604,372)],
      [(645,242),(703,290),(742,340)],
      [(604,372),(630,409),(656,451),(674,395)],
      [(525,144),(517,184),(512,209)],
      [(484,370),(535,384),(574,435),(604,372)],
    ])
    lookup={}
    for p in {p for route in routes for p in route}:
        x,y=np.array(p)-low
        nearest=np.argmin((xx-x)**2+(yy-y)**2+np.minimum(cost[yy,xx],18))
        lookup[p]=int(nearest)
    paths=[]
    for j,route in enumerate(routes):
        line=[lookup[route[0]]]
        for p in route[1:]:
            _,prev=dijkstra(graph,indices=line[-1],return_predecessors=True)
            piece=[lookup[p]]
            while piece[-1]!=line[-1]:
                piece.append(prev[piece[-1]])
                assert piece[-1]>=0,(route,p)
            line+=piece[-2::-1]
        paths.append(np.column_stack((xx[line],yy[line])).astype('int32'))
    return paths

def draw_network(scale,paths):
    shape=tuple(np.rint(np.array(size)*scale).astype(int))
    road=np.zeros(shape,'uint8')
    for i,p in enumerate(paths):
        cv2.polylines(road,[np.rint(p*scale).astype('int32')],False,1,8 if i==0 else 6 if i<=2 else 4)
    assert cv2.connectedComponents(road)[0]==2
    return road.astype(bool)

def routes_cache():
    file=work/'streets.json'
    routes=streets()
    file.write_text(json.dumps([p.tolist() for p in routes]))
    return routes

from scipy.ndimage import gaussian_filter1d
def source_xy(point):
    return tuple(np.rint(np.array(point)-low).astype(int))

def rectangle(w,d):
    return np.array([[-w/2,0],[w/2,0],[w/2,d],[-w/2,d]])

def coords(points):
    q=np.rint(points).astype('int32')
    corner=q.min(axis=0)
    mask=np.zeros(tuple((q.max(axis=0)-corner+1)[::-1]),'uint8')
    cv2.fillConvexPoly(mask,q-corner,1)
    yy,xx=np.nonzero(mask)
    return yy+corner[1],xx+corner[0]

def candidate_rows(s,paths):
    for i,pathline in enumerate(paths):
        if i in (1,2):continue  # Preserve the public climb and sacred court.
        p=pathline.astype(float)*s
        if len(p)<3:continue
        smooth=gaussian_filter1d(p,sigma=3/s,axis=0,mode='nearest')
        length=np.r_[0,np.cumsum(np.hypot(*np.diff(smooth,axis=0).T))]
        along=lambda rs: np.stack([np.interp(rs,length,a) for a in smooth.T],axis=-1)
        samples=np.arange(4,length[-1]-3,1.5)
        mid=along(samples)
        axis=along(samples+5)-along(samples-5)
        for m,dr in zip(mid,axis):
            run=np.hypot(*dr)
            if run<7:continue
            dr=dr/run
            for direction in [1,-1]:
                u=dr*direction
                v=np.array([-u[1],u[0]])
                setback=(4 if i==0 else 3 if i<=2 else 2)+2.5
                yield i,m,np.array([u,v]),setback

def scaled(a,s,method=cv2.INTER_NEAREST):
    # All stamps and route coordinates use a common origin at the study edge.
    h,w=np.rint(np.array(size)*s).astype(int)
    return cv2.warpAffine(a,np.float32([[s,0,0],[0,s,0]]),(w,h),flags=method,borderMode=cv2.BORDER_REPLICATE)

def terrain(s,z):
    distance,idx=edt(~path,return_indices=True)
    nearby=nav[tuple(idx)]
    # Use registered surfaces in order of evidence. Limit inferences near cliff edges.
    supported=path | ((distance<=10)&np.isfinite(surface)&(abs(surface-nearby)<=2.0))
    ground=np.where(path,nav,np.where(supported,surface,nearby))
    gate=nav[142-low[1],185-low[0]]
    height=gate+(scaled(ground,s,cv2.INTER_LINEAR)-gate)*z
    support=scaled(supported.astype('uint8'),s)>0
    reserve=mono([[142,486],[400,481],[466,441],[580,450],[680,477],[846,478],[846,820],[142,820]])
    # Preserve both market space and the summit, the Gildergreen and its radial walks.
    zone=np.zeros(size,'uint8')
    for name,r in [('tree',51),('market',34),('gate',20),('pool',52),('companions',43)]:
        cv2.circle(zone,source_xy(P[name][:2]),r,1,-1)
    blocked=scaled(np.uint8(zone|reserve|wall|~inside|np.isfinite(water)),s)>0
    rigid_mask,centers=stamp(s)
    free=support & (dist(blocked|rigid_mask)>2.1)
    return height,free,rigid_mask,centers,support

def calculate(s,z,paths):
    height,free,historic,centers,support=terrain(s,z)
    roads=draw_network(s,paths)
    clear=free & ~roads
    # A 10 m diameter circle is a proxy for a piece of ground wide enough to use.
    # Keep 3.5 m relief from the previous atlas. The house-by-house test below is separate.
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))
    relief=cv2.dilate(height,kernel)-cv2.erode(height,kernel)
    centers_ok=(dist(~clear)>5)&(relief<=3.5)
    used=np.zeros_like(height,'uint8')
    approach=free|(roads&support&~historic)
    sites=[]
    test=rectangle(8,12)
    candidates=list(candidate_rows(s,paths))
    for offset in (0,14):
        for i,m,uv,setback in candidates:
            frontage=m+uv[1]*(setback+offset)
            q=(test@uv+frontage).round(2)
            start=(np.rint(frontage+uv[1]*6)).astype(int)
            if not clear[start[1],start[0]] or used[start[1],start[0]]:continue
            key=coords(q)
            if not clear[key].all() or used[key].any():continue
            ground=height[key]
            if np.ptp(ground)>3.5:continue
            # 2 m path to a connected street. Access paths may be shared.
            access=rectangle(2,setback+offset)@uv+m
            if not roads[tuple(np.rint(m).astype(int)[::-1])]:continue
            idx=coords(access)
            if not approach[idx].all() or (used[idx]==1).any():continue
            if np.ptp(height[idx])>2.0:continue
            if abs(np.median(ground)-height[tuple(np.rint(m).astype(int)[::-1])])>2.0:continue
            cv2.fillConvexPoly(used,np.rint(access).astype('int32'),2)
            cv2.fillConvexPoly(used,np.rint(rectangle(10,14)@uv+frontage-uv[1]).astype('int32'),1)
            sites.append([q.round(2).tolist(),m.round(2).tolist(),i,bool(offset)])
    grade=[]
    for p in paths[:2]:
        elevation=nav[p[:,1],p[:,0]]*z
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]*s
        grade.append([round(d[-1],2),round(float(elevation[-1]-elevation[0]),2)])
    result=dict(s=s,z=z,candidates=len(sites),rear=sum(b[3] for b in sites),
                search_ha=round(float(clear.sum())/1e4,2),
                patches_ha=round(float(centers_ok.sum())/1e4,2),
                enclosed_ha=round(cv2.contourArea(np.int32(plan['wall']))*s*s/1e4,2),
                streets=grade)
    print(result,flush=True)
    return result,sites,(height,free,historic,roads,centers_ok,support)

def old_conflicts(s,mask):
    # Isolate scale alone. Keep the same 336 lots, angles and sizes.
    total=0
    severe=0
    overlaps=[]
    for b in plan['plans']['stepped']['buildings']:
        if b['d']=='Outskirts':continue
        q=np.array(b['p'])-low
        q+=q.mean(0)*(s-1)
        x0,y0=np.floor(q.min(0)).astype(int)
        x1,y1=np.ceil(q.max(0)).astype(int)
        y,x=np.mgrid[y0:y1+1,x0:x1+1]
        keep=np.logical_and.reduce([dx*(y-b0)-dy*(x-a)>=-1e-7
                  for (a,b0),(dx,dy) in zip(q,np.roll(q,-1,axis=0)-q)])
        hit=mask[y[keep],x[keep]]
        total+=int(hit.any())
        severe+=int(2*hit.sum()>=hit.size)
        overlaps.append(round(100*float(hit.mean()),2))
    return total,severe,overlaps

def scenario(s,z,paths):
    result,sites,(height,free,historic,roads,centers_ok,support)=calculate(s,z,paths)
    walls=scaled(wall.astype('uint8'),s)>0
    a,b,overlaps=old_conflicts(s,historic|walls)
    result.update(sites=sites,touched=a,severe=b,overlaps=overlaps)
    print('earlier',a,b)
    return result

if __name__=='__main__':
    routes=routes_cache()
    scenarios=[scenario(s,z,routes) for s,z in [(1,1)]+[(s,z) for s in (1.25,1.5,1.75,2,2.25) for z in (s,1)]]
    (work/'tests.json').write_text(json.dumps(scenarios,separators=(',',':'),allow_nan=False))
