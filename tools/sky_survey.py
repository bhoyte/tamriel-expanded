"""Derive design surfaces and small infill lots from the fixed city survey."""
from hill import *
from scipy.ndimage import gaussian_filter1d
import math,random
from scipy.spatial import cKDTree

D=ROOT/'pipeline/set/art'
D.mkdir(exist_ok=True,parents=True)
rng=random.Random(483)
with np.load(DEST/'map.npz') as f:
    ground=f['land'].copy()
    bases=f['base']
    tops=f['top']
    cls=np.array(['']+[r['group'] for r in items])[f['cover']]
    wet=f['water']
off=np.array(GRID)
H,W=ground.shape
Y,X=np.indices(size,dtype='f4')
X+=low[0];Y+=low[1]
paths=[np.array(p)+low for p in json.loads((work/'streets.json').read_text())]
# Draw the original axis with a consistent ribbon across platforms.
def poly(a,p,w):
    cv2.polylines(a,[np.int32(np.rint(p))-off.astype('int32')],False,1,w)
def smooth(points,sigma=2):
    return gaussian_filter1d(np.asarray(points,dtype=float),sigma,axis=0,mode='nearest')
def resample(p,step=3):
    p=np.array(p)
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return np.column_stack([np.interp(np.linspace(0,t[-1],int(t[-1]/step)+2),t,x) for x in p.T])

def at(a,x,y):
    return float(a[round(y)-GRID[1],round(x)-GRID[0]])

# Respect city-only walking levels. No detached nav surfaces or roof heights.
valid=path&inside
near,ij=edt(~valid,return_indices=True)
z=nav[tuple(ij)]
z=np.where(np.isfinite(surface)&(abs(z-surface)<3),surface,z)
z=np.where(valid,nav,z)
# Summit and elevated bridge are treated separately from the bare rock beneath.
pad=np.clip((32-near)/23,0,1)
pad*=np.clip(dist(inside)/-7+1,0,1)
for x,y,r,h in [(650,325,65,122),(710,445,56,140),(682,647,95,169),(738,702,60,178),(545,149,41,85)]:
    k=np.clip((r-np.hypot(X-x,Y-y))/12,0,1)
    z=z*(1-k)+h*k
    pad=np.maximum(pad,k)
z=np.where(z>203,170,z)
# The road over the pool and the drawbridge are freestanding decks.
a=(X+Y-1148)*.7071;b=(X-Y-34)*.7071
pool=(np.abs(a)<44)&(np.abs(b)<60)
pad[pool]=0
g=ground[area]
g[:]=gaussian_filter(g*(1-pad)+z*pad,1.1)
# Walls, stair landings and court paving have distinct level controls.
def bench(mask,h,fade=4):
    k=np.clip(1-dist(mask)/fade,0,1)
    g[:]=g*(1-k)+k*h
bench((X-484)**2+(Y-327)**2<53**2,98.7)
bench((X-477)**2+(Y-144)**2<34**2,77.44)
bench((np.abs(X-484)<23)&(Y>=169)&(Y<271),np.clip((Y-185)/42,0,1)*22+76.7)
bench((np.abs(X-485)<22)&(Y>=378)&(Y<442),np.clip((Y-399)/42,0,1)*22.2+98.7)
bench((X>436)&(X<551)&(Y>=436)&(Y<486),116.4,3)
bench((np.abs(b)<13)&(a>=-124)&(a<-43),np.clip((a+124)/81,0,1)*46+121,4)
bench(pool,151,3)
bench((a>43)&(a<139)&(np.abs(b)<53),168.7,5)
# Keep Gildergreen court and named public spaces free of additions.
road=np.zeros((H,W),'uint8')
main=np.zeros_like(road)
for i,p in enumerate(paths):
    poly(main if i<3 else road,smooth(p),10 if i==0 else 7 if i<3 else 4)
approach=np.array(plan['survey']['approach'])
road0=smooth(resample(approach[:,:2]),1.8)
poly(main,road0,10)
outer=json.loads((ROOT/'production/valley_roads.json').read_text())
outer=[smooth(resample(p),3.5) for p in outer]
for i,p in enumerate(outer):poly(main if i==0 else road,p,9 if i==0 else 5)
# Match the approach deck elevation and grade. Do not raise the channel bed.
p=approach
for x,y,h in resample(p,1):
    if 205<y<244 and x<20 or 241<y<273 and x>70:continue
    j,i=np.rint(np.array([x,y])-off).astype(int)[::-1]
    yy,xx=np.mgrid[-12:13,-12:13]
    mix=np.clip((12-np.hypot(xx,yy))/5,0,1)
    part=ground[j-12:j+13,i-12:i+13]
    part[:]=part*(1-mix)+mix*min(h,63.6)
# Overlay the visible segments of water in the survey. Exclude vertical FX sheets.
stream=np.zeros_like(road)
for p,w in [([[214,81],[214,118],[216,175],[216,238],[221,275],[223,336],[241,408]],7),
            ([[82,257],[127,255],[162,246],[206,246]],10),
            ([[-230,312],[-139,246],[-8,225],[54,238],[82,257]],9),
            ([[465,184],[465,226],[465,279]],6),([[505,184],[505,226],[505,279]],6),
            ([[465,376],[465,435]],7),([[505,376],[505,435]],7)]:
    poly(stream,smooth(resample(p),2),w)
stream[area][(np.abs(a)<43)&(np.abs(b)<56)]=1
stream[area][(X>436)&(X<550)&(Y>435)&(Y<485)]=1
stream[area][np.abs(np.hypot(X-484,Y-327)-47)<4]=1
# East-west paths bridge this channel, keeping the water beneath.
kind=np.zeros_like(road)
kind[area][inside]=1
kind[road>0]=2
kind[main>0]=3
kind[stream>0]=4
kind[area][(X-477)**2+(Y-144)**2<35**2]=3
kind[area][(X-484)**2+(Y-327)**2<43**2]=3
# Record landmark axes, roof spans and surveyed vertical limits.
landmarks=[]
used=np.zeros_like(road)
zone=np.zeros_like(road)
cv2.fillPoly(zone,[np.int32(plan['wall'])-np.int32(GRID)],1)
for name,x,y,rx,ry in [('gate',185,142,35,49),('market',477,144,42,40),('tree',484,327,57,57),('stairs',485,399,31,61),('stairs',485,226,31,62),('upper',706,598,239,159),('wall',610,450,81,34),('smith',705,438,90,76),('bridge',110,239,90,100),('stable',107,-3,52,43)]:
    cv2.ellipse(used,(x-GRID[0],y-GRID[1]),(rx,ry),0,0,360,1,-1)
for row in items:
    if row['world']=='Tamriel' and row['group']=='building' and row['pivot'][0]<1050:
        x0,y0,_,x1,y1,_=np.rint(row['bounds']).astype(int)
        cv2.rectangle(used,(x0-GRID[0],y0-GRID[1]),(x1-GRID[0],y1-GRID[1]),1,-1)
for name,pt,x,y in rigid:
    (cx,cy),(w,d),t=cv2.minAreaRect(np.column_stack((x,y)).astype('f4'))
    cx+=low[0];cy+=low[1]
    if w>d:w,d,t=d,w,t+90
    # Keep existing compounds and their main roof orientation.
    if name.startswith(('WRCastle','WRSky','WRScaf','WRMarket','WRJorvaskr','WRGuardHouse01Arch')):continue
    lo=np.median(g[y,x])
    h=max(k['bounds'][5] for k in items if k['world']==WORLDS[0] and k['name']==name)
    landmarks.append([name,round(cx,2),round(cy,2),round(float(lo),2),round(w,2),round(d,2),round(t,2),round(h,2)])
    cv2.fillConvexPoly(used,np.rint(cv2.boxPoints(((cx,cy),(w*.76,d*.84),t))-off).astype('int32'),1)
used[area][wall]=1
used[area][(X>604)&(X<696)&(Y>252)&(Y<395)]=1
walls=np.zeros_like(used)
cv2.polylines(walls,[np.int32(plan['wall'])-np.int32(GRID)],True,1,14)
poly(walls,[[185,256],[277,256],[395,244],[485,240],[620,221]],9)
used[area][Y>481]=1
blocked=(used>0)|(walls>0)|(stream>0)|(main>0)|(road>0)|np.isfinite(wet)
clear=dist(blocked)
busy=np.zeros_like(used)
sites=[]
def fit(line,inner,deep,first):
    p=smooth(resample(line,1.7),2.7)
    for j in range(4,len(p)-4,1):
        if not inner and (p[j,0]>885 or p[j,0]<-230 or p[j,1]<-246):continue
        dr=p[j+4]-p[j-4]
        if np.linalg.norm(dr)<10:continue
        dr=dr/np.linalg.norm(dr)
        for k in [-1,1]:
            u=dr*k;v=np.array([-u[1],u[0]])
            w=rng.uniform(8,12.8) if first else rng.uniform(6.4,9.4)
            d=rng.uniform(11,17) if first else rng.uniform(8.1,12.2)
            centre=p[j]+v*((7 if first and len(line)>220 else 5.4)+d/2+deep)
            x,y=np.rint(centre-off).astype(int)
            if x<18 or y<18 or x>W-18 or y>H-18:continue
            if bool(zone[y,x])!=inner or busy[y,x] or clear[y,x]<min(w,d)/2-.2:continue
            if not inner and (centre[1]>356 or 215<centre[0]<695 and centre[1]<-55 and rng.random()<.70):continue
            q=np.array([[-w,-d],[w,-d],[w,d],[-w,d]])/2@np.array([u,v])+centre-off
            idx=coords(q)
            if (clear[idx]<1.15).any() or busy[idx].any():continue
            heights=ground[idx]
            if np.ptp(heights)>(5 if inner else 3.1):continue
            if not inner and rng.random()>.36:continue
            base=float(np.median(heights))
            extra=(1.45 if inner else rng.uniform(2.5,5))
            cv2.fillConvexPoly(busy,np.rint((q-centre+off)*(1+extra/min(w,d))+centre-off).astype('int32'),1)
            sites.append([*centre,base,w,d,math.atan2(u[1],u[0]),int(inner),deep])
for first,deep in [(True,0),(False,0),(True,16),(False,13)]:
    for i,p in enumerate(paths):
        if i not in (1,2):fit(p,True,deep,first)
    if deep==0:
        for p in [road0,*outer]:fit(p,False,deep,first)
# Smaller back lanes align their ridges to the nearest path, staying near a road.
dy,indices=edt((road+main)==0,return_indices=True)
jy,jx=np.where((zone>0)&(clear>5)&(dy<26)&(busy==0))
for idx in rng.sample(range(len(jx)),min(len(jx),14000)):
    x,y=jx[idx],jy[idx]
    if busy[y,x] or dy[y,x]<7 or y+GRID[1]>465:continue
    py,px=indices[:,y,x]
    angle=math.atan2(x-px,py-y)
    u=np.array([math.cos(angle),math.sin(angle)])
    v=np.array([-u[1],u[0]])
    w,d=rng.uniform(7.5,11),rng.uniform(9,13)
    q=np.array([[-w,-d],[w,-d],[w,d],[-w,d]])/2@np.array([u,v])+[x,y]
    key=coords(q)
    if busy[key].any() or (clear[key]<1.0).any() or np.ptp(ground[key])>4.8:continue
    cv2.fillConvexPoly(busy,np.int32(np.rint((q-[x,y])*1.2+[x,y])),1)
    sites.append([x+GRID[0],y+GRID[1],float(np.median(ground[key])),w,d,angle,1,25])
print('Frontage',len(sites),sum(k[-2] for k in sites),len(landmarks))
# Ground plan for consistency checks.
doc=dict(plots=np.round(sites,3).tolist(),landmarks=landmarks,wall=plan['wall'],approach=approach.tolist())
(D/'plots.json').write_text(json.dumps(doc))
np.savez_compressed(D/'base.npz',height=ground,kind=kind,blocks=busy,origin=off)
