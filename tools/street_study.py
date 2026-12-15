"""Test a different street frontage without editing the Blender file or the fitted city."""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'pipeline'/'urban'
houses=np.load(DEST/'houses.npy')
data=np.load(ROOT/'pipeline/survey/land.npz')
r=data['main']
r=r[(r[:,0]>=182)&(r[:,1]<155)]
assert np.all(np.diff(r[:,0])>0)
def road(x):return np.interp(x,r[:,0],r[:,1])
ground=data['land']
def elevation(x,y):
    return map_coordinates(ground,[(y+600)/2,(x+600)/2],order=1)
def corners(h):
    theta=np.radians(h[3])
    c,s=np.cos(theta),np.sin(theta)
    return np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*h[4:6]/2@np.array([[c,s],[-s,c]])+h[1:3]
def polygons(rows):return [corners(row) for row in rows]
def nearby(rows):
    return rows[(rows[:,1]>218)&(rows[:,1]<456)&(rows[:,2]>73)&(rows[:,2]<202)]
x,y=houses[:,1:3].T
inside=(x>=245)&(x<425)&(abs(y-road(x))<32)
old=houses[inside]
others=nearby(houses[~inside])
assert len(old)==28 and np.all(old[:,0]==2)

# Five short groups on each side. Pair frontages at a few crossings and open
# out smaller spaces for shared courts and goods to change hands.
trial=[]
for side in [1,-1]:
    clusters=([(246,277,3),(283,316,3),(326,346,2),(351,386,3),(393,424,3)] if side==1 else
              [(246,267,2),(273,316,4),(326,359,3),(365,387,2),(394,424,3)])
    rng=np.random.default_rng(480+side)
    for lo,hi,n in clusters:
        margin=rng.uniform(.85,1.32,n-1)
        weights=rng.uniform(.91,1.1,n)
        widths=weights*(hi-lo-sum(margin))/weights.sum()
        left=lo
        for j,w in enumerate(widths):
            mid=left+w/2
            a=np.arctan((road(left+w)-road(left))/w)
            depth=rng.uniform(8.4,10.2)
            offset=rng.uniform(5.72,7.48)
            dx,dy=side*np.array([-np.sin(a),np.cos(a)])
            z=rng.uniform(5.95,6.88)
            trial.append([2,mid+dx*(offset+depth/2),road(mid)+dy*(offset+depth/2),
                          np.degrees(a)+(180 if side<0 else 0),w,depth,z])
            left+=w+(margin[j] if j<n-1 else 0)
new=np.array(trial)
# Hold the combined enclosed ground area constant. Shorten from the rear.
factor=float((old[:,4]@old[:,5])/(new[:,4]@new[:,5]))
def move_back(h,distance):
    q=h.copy()
    a=np.radians(q[3])
    q[1:3]+=distance*np.array([-np.sin(a),np.cos(a)])
    return q
new=np.array([move_back(h,-h[5]*(1-factor)/2) for h in new])
new[:,5]*=factor
assert len(new)==len(old)
# The second option shifts clusters to the lower bench on steep ground.
# These are schematic design choices, in metres. Reserve three gaps for stair links.
stepped=new.copy()
for i,offset in enumerate([11.5]*6+[0]*8+[13.5]*6+[7.5]*3+[0]*5):
    stepped[i]=move_back(new[i],offset)
shops=[6,8,10,11,13,23,25,27]
def check(rows):
    outside=polygons(others)
    seen=[]
    for p in polygons(rows):
        for q in outside+seen:
            assert cv2.intersectConvexConvex(p.astype('f'),q.astype('f'))[0]<.001
        seen.append(p)
        edges=np.vstack([np.linspace(a,b,21) for a,b in zip(p,np.roll(p,1,axis=0))])
        assert np.min(abs(edges[:,1]-road(edges[:,0])))>5.45
check(new)
check(stepped)

def coverage(rows):
    return float(rows[:,4]@rows[:,5])
def edge(rows):
    # Trace every 10 cm of the 180 m east-west run, counting both road edges.
    xs=np.arange(245.05,425,.1)
    dist=np.full((2,len(xs)),np.inf)
    for p in polygons(rows):
        for a,b in zip(p,np.roll(p,1,axis=0)):
            ok=(xs>=min(a[0],b[0]))&(xs<max(a[0],b[0]))
            if not ok.any():continue
            delta=np.interp(xs[ok],*np.array(sorted([a.tolist(),b.tolist()])).T)-road(xs[ok])
            j=int(delta[0]<0)
            dist[j,ok]=np.minimum(dist[j,ok],abs(delta)-4.1)
    return float((dist<=4).mean()*100)
def terrain_test(rows):
    out=[]
    for h in rows:
        a,b,c,d=corners(h)
        sample=np.vstack([np.linspace(p,q,9) for p,q in zip(np.linspace(a,d,9),np.linspace(b,c,9))])
        levels=elevation(*sample.T)
        front=(a+b)/2
        rear=(c+d)/2
        out.append(dict(range=round(float(np.ptp(levels)),2),drop=round(float(
                 elevation(*front[:,None])[0]-elevation(*rear[:,None])[0]),2)))
    return out
def stats(rows):
    tests=terrain_test(rows)
    return dict(houses=len(rows),coverage=round(coverage(rows)),edge=round(edge(np.vstack([others,rows])),1),
                relief_over_3m=sum(t['range']>3 for t in tests),max_relief=round(max(t['range'] for t in tests),1))
dist=cKDTree(np.vstack([data[k][:,:2] for k in ('main','civic','outer')])).query(houses[:,1:3])[0]
totals=dict(houses=len(houses),median_main_route_m=round(float(np.median(dist)),1),
    lower_town_min_m=round(float(dist[houses[:,0]==3].min()),1),
    lower_town_median_m=round(float(np.median(dist[houses[:,0]==3])),1),
    core_houses=int((houses[:,0]<=2).sum()),core_footprint_m2=round(coverage(houses[houses[:,0]<=2])),
    current=stats(old),trial=stats(new),stepped=stats(stepped),
    trial_gross_floor_m2=round(2*coverage(new)),shop_ground_floor_m2=round(.5*coverage(new[shops])),
    trial_residential_envelope_m2=round(2*coverage(new)-.5*coverage(new[shops])))


# Terrain contours, current road and measured wall faces are shared across views.
def coords(path):
    return ' '.join(f'{x:.2f},{y:.2f}' for x,y in path)
def fmt(poly):
    return np.round(poly,3).tolist()
def footprints(rows):
    return [dict(p=fmt(corners(h)),h=round(float(h[6]+.5),2),relief=t['range'])
            for h,t in zip(rows,terrain_test(rows))]
def strip():
    xx,yy=np.meshgrid(np.linspace(227,443,865),np.linspace(87,183,385))
    terrain=elevation(xx,yy)
    lines=[]
    for z in range(32,48):
        mask=np.uint8(terrain>z)
        rings=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
        path=''
        for ring in rings:
            if cv2.contourArea(ring)<10:continue
            approx=cv2.approxPolyDP(ring,1.05,True).reshape(-1,2)/4+[227,87]
            path+='M'+coords(approx)+'Z'
        lines.append(f'<path d="{path}" fill-rule="evenodd" fill="#fff5d7" fill-opacity=".103" stroke="#536858" stroke-opacity=".34" stroke-width=".10"/>')
    return ''.join(lines)
X=np.arange(227,444)
centers=np.arange(245,426)
off=np.linspace(-36,36,145)
xx,yy=np.meshgrid(centers,off,indexing='ij')
sections=elevation(xx,yy+road(xx))
# Check the sketched secondary footways in plan against the main wall footprints.
walks=[[[246,15.4],[280,15.5],[314,16.3],[321,16],[321,4]],
       [[246,-17.4],[307,-17.3],[316,-17.3],[323,-12.1],[360,-12.1],[362,-4]],
       [[269,-17.4],[269,-4]],[[280,15.5],[280,4]],[[320,-14],[320,-4]]]
def path_points(points):
    result=[]
    for (a,b),(c,d) in zip(points,points[1:]):
        t=np.linspace(0,1,int(np.ceil(np.hypot(c-a,d-b)*4))+1)
        x=a+(c-a)*t
        result.extend(np.column_stack([x,road(x)+b+(d-b)*t]))
    return np.array(result)
def clearance(points,rows):
    distance=np.full(len(points),np.inf)
    for h in rows:
        theta=np.radians(h[3])
        c,s=np.cos(theta),np.sin(theta)
        delta=np.abs((points-h[1:3])@np.array([[c,-s],[s,c]]))-h[4:6]/2
        distance=np.minimum(distance,np.linalg.norm(delta.clip(min=0),axis=1))
    return distance
paths=[path_points(w) for w in walks]
clear=clearance(np.vstack(paths),np.vstack([stepped,others]))
assert clear.min()>1.1,clear.min()
totals['stepped']['paths_min_center_to_wall_m']=round(float(clear.min()),2)
stairs=[]
for lane in walks:
    link=path_points(lane[-2:])
    rise=np.ptp(elevation(*link.T))
    stairs.append(dict(start=fmt(link[0]),end=fmt(link[-1]),rise=round(float(rise),2),
                       run=round(float(np.linalg.norm(link[-1]-link[0])),2)))
assert abs(coverage(stepped)-coverage(old))<.001 and totals['stepped']['relief_over_3m']==0
print(json.dumps(totals,indent=2))
design=dict(stats=totals,shops=shops,stairs=stairs,
            houses=[footprints(rows) for rows in (old,new,stepped)],
            context=footprints(others),road=fmt(np.c_[X,road(X)]),
            sections=fmt(sections),lanes=[fmt(w) for w in paths])
(DEST/'street.json').write_text(json.dumps(design,separators=(',',':')))
html=Path(__file__).with_name('street_study.html').read_text(encoding='utf8')
html=html.replace('@data@',json.dumps(design,separators=(',',':'))).replace('@contours@',strip())
(DEST/'Market-Street.html').write_text(html,encoding='utf8')


