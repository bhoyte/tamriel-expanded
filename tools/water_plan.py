"""Deterministic right-of-way reservations on the survey grid. Local data stays under pipeline."""
import json, hashlib, math, sys
from pathlib import Path
import numpy as np,cv2
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter1d

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'pipeline/set/art'
W=D/'water'
W.mkdir(exist_ok=True)
def load(p):return json.loads(p.read_text())
plots=load(D/'plots.json')
old=load(D/'west/West03-plots.json')
removed={r[0] for r in old['removed']}
src=ROOT/'pipeline/survey/terrain-study/streets.json'
paths=[np.array(a)+[142,-90] for a in load(src)]
with np.load(D/'base.npz') as f:
    base=f['height'];ox,oy=f['origin']
    oldk=f['kind']
def at(p):return base[np.rint(p[:,1]).astype(int)-oy,np.rint(p[:,0]).astype(int)-ox]
def sample(a,step=1):
    a=np.array(a)
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))]
    return np.column_stack([np.interp(np.linspace(0,t[-1],int(t[-1]/step)+2),t,row) for row in a.T])
routes=[]
def add(name,kind,width,p):
    routes.append(dict(id=name,kind=kind,width=width,points=np.array(p).round(3).tolist()))
for i,p in enumerate(paths):
    add('city-%02d'%i,'spine' if i<=2 else 'street',10 if i==0 else 7 if i<3 else 4,gaussian_filter1d(p.astype(float),2,axis=0,mode='nearest'))
for i,p in enumerate(load(ROOT/'production/valley_roads.json')):
    add('valley-%02d'%i,'valley',9 if i==0 else 5,gaussian_filter1d(sample(p,3),3.5,axis=0,mode='nearest'))
with np.load(D/'west/measure.npz') as f:
    add('west','spine',14,f['line'][::4])
    bank=np.arange(-92,172)
    dy=f['bed'][bank+100]
    half=f['half'][bank+100]
    banks=np.vstack([np.c_[bank,dy-half],np.c_[bank,dy+half][::-1]]).round(3).tolist()
    add('two-crossings','water',12,[[x,f['bed'][x+100],f['level'][x+100]] for x in range(-92,172)])
# Stair endpoints follow navigation heights. Tread, landing and step counts are trial design.
stairs=[
 ('market',[484,180,76.7],[484,229,98.7],23,128,8),
 ('wind',[485,394,98.7],[485,442,121],22,128,8),
 ('north',[485,467,121],[485,486.5,131.6],16,60,3),
 ('east',[493,495,131.6],[521,495,146.6],16,85,5),
 ('diagonal',[532,497,146.6],[559.8,524.8,167.88],16,120,6),
 ('hall',[548,324,98.7],[600,324,122],11,135,9),
 ('forge',[651,459,127],[694,459,146.7],9,114,6)]
for key,a,b,w,n,k in stairs:add(key,'stair',w,[a,b])
add('last-turn','terrace',17,[[485,440],[485,495],[530,495],[566,531],[618,584]])
add('forge-path','terrace',9,[[614,324],[614,372],[625,393],[632,413],[643,441],[651,459],[694,459],[704,444],[702,426]])
# Projected reaches run separately. Gaps through masonry are labeled as design connections.
add('west-race','water',14,[[252,430,112],[251,397,109],[236,362,106],[222,335,101],[216,310,99.5],[216,261,99.3],[216,251,75],[217,226,72.7],[217,201,65.6],[216,176,56.9],[217,151,52.6],[217,76,52.5]])
for x in (465,505):
    add('rill-%s'%x,'water',7.6,[[x,436,117.9],[x,430,98.8],[x,368,98.2]])
    add('market-rill-%s'%x,'water',7.6,[[x,285,98.1],[x,252,98],[x,233,95.1],[x,220,95],[x,180,74.9],[x,172,73.9]])
add('tree-ring','water',9,[[485+45.6*math.cos(t),327+45.6*math.sin(t),98.15] for t in np.linspace(0,math.tau,121)])
for name,points in [('west-fall',[[544,546,157.1],[538,534,150],[518,514,139],[483,511,135],[469,498,130],[468,474,117.9]]),
                    ('first-fall',[[581,511,157.1],[576,505,148],[567,501,143],[546,478,117.9]]),
                    ('second-fall',[[593,499,157.1],[588,492,147],[576,479,142],[547,462,117.9]])]:
    add(name,'water',7,points)
for x in [501,514,526]:add('spout-'+str(x),'water',5,[[x,488,128],[x,482,117.9]])
add('west-fork','water',6,[[532.794,558.898,157.1],[528,542,152],[518,514,139]])
polys=[[[436,435],[551,435],[551,486],[436,486]],[[527.49,569.86],[603.86,493.49],[649.11,538.75],[572.75,615.11]]]
# Local raster covers both the outer roads and fixed city survey.
off=np.array([ox,oy])
def blank():return np.zeros_like(oldk,'uint8')
def line(a,p,w=1):cv2.polylines(a,[np.rint(np.asarray(p)[:,:2]-off).astype('i4')],False,1,int(w))
def fill(a,p):cv2.fillPoly(a,[np.rint(np.array(p)-off).astype('i4')],1)
street=blank();water=blank();city=blank();edges=blank();block=blank();axis=blank()
fill(city,plots['wall'])
line(edges,plots['wall']+[plots['wall'][0]],15)
line(edges,[[186,257],[277,256],[395,244],[485,240],[620,221]],12)
for r in routes:
    line(water if r['kind']=='water' else street,r['points'],math.ceil(r['width']))
    if r['kind'] in ['spine','street'] and r['id']!='west':line(axis,r['points'])
for poly in polys+[banks]:fill(water,poly)
lock=load(ROOT/'production/whiterun_routes.json')
if hashlib.sha256(src.read_bytes()).hexdigest()!=lock['survey_sha256']:
    raise ValueError('Street source changed. Review the original survey before regenerating.')
if '--propose' in sys.argv:
    for name,x,y,z,w,d,a,h in plots['landmarks']:
        fill(block,cv2.boxPoints(((x,y),(w*.86,d*.94),a)))
    for i,(x,y,z,w,d,a,*_) in enumerate(plots['plots']):
        if i not in removed:fill(block,cv2.boxPoints(((x,y),(w+1,d+1),math.degrees(a))))
    line(block,[[650,257],[650,394]],76)
    for x,y,r in [(485,327,60),(477,144,37),(620,530,154),(720,440,76),(194,140,28)]:
        cv2.circle(edges,(x-ox,y-oy),r,1,-1)
    # Branches begin on a fixed street. Prefer through alleys and back access to multiple frontages.
    # Never move a building or bridge a water reservation to make a branch fit.
    Y,X=np.s_[55-oy:421-oy,200-ox:763-ox]
    crop=np.s_[Y,X]
    private=(block|water|edges)[crop]>0
    clear=edt(~private)
    road=axis[crop].astype(bool)
    near,nearest=edt(~road,return_indices=True)
    neigh=edt(~(block[crop]>0))
    local=base[crop]
    possible=(clear>=3.15)&(city[crop]>0)
    P=np.argwhere(road&possible)
    candidates=[]
    for angle in np.arange(0,360,15):
        dy,dx=np.sin(np.deg2rad(angle)),np.cos(np.deg2rad(angle))
        t=np.arange(62)
        yy=np.rint(P[:,0,None]+dy*t).astype(int);xx=np.rint(P[:,1,None]+dx*t).astype(int)
        ok=(yy>=0)&(yy<local.shape[0])&(xx>=0)&(xx<local.shape[1])
        yy=yy.clip(0,local.shape[0]-1);xx=xx.clip(0,local.shape[1]-1)
        ok &= possible[yy,xx]
        z=local[yy,xx]
        ok[:,3:] &= abs(z[:,3:]-z[:,:-3])<.91
        dist=near[yy,xx]
        reach=np.sum(np.logical_and.accumulate(ok,axis=1),axis=1)
        for i in np.where((reach>21)&(dist[:,10]>=7)&(dist[:,14]>=9))[0]:
            n=reach[i]-1
            j=np.where(dist[i,18:n+1]<1.15)[0]
            through=bool(len(j))
            if through:n=j[0]+18
            elif n>44 or dist[i,n]<14:continue
            y=yy[i,:n+1];x=xx[i,:n+1]
            adjacent=np.mean(neigh[y[6:],x[6:]]<10)
            if adjacent<.38:continue
            score=adjacent*15+through*14+n*.24-np.ptp(local[y,x])*.7
            candidates.append((score,i,n,dy,dx,through))
    used=blank()[crop].copy()
    for score,i,n,dy,dx,through in sorted(candidates,reverse=True):
        t=np.arange(n+1)
        y,x=np.rint(P[i,:,None]+np.array([dy,dx])[:,None]*t).astype(int)
        if np.any(used[y,x]):continue
        p=np.array([x,y]).T
        if through:p[-1]=nearest[:,y[-1],x[-1]][::-1]
        cv2.polylines(used,[p.astype('i4')],False,1,36)
        a=p[[0,-1]]+[200,55]
        q=sample(a)
        ij=np.rint(q-[200,55]).astype(int)
        if np.min(clear[ij[:,1],ij[:,0]])<3:continue
        name='lane-%02d'%(1+sum(r['kind']=='lane' for r in routes))
        add(name,'lane',3.2,q)
        routes[-1].update(through=through,rise=round(float(at(q)[-1]-at(q)[0]),2))
        line(street,q,4)
        if name=='lane-24':break
    (W/'proposals.json').write_text(json.dumps([r for r in routes if r['kind']=='lane']))
    sys.exit(0)
for lane in lock['lanes']:
    q=sample(lane['ends'])
    add(lane['id'],'lane',3.2,q)
    routes[-1].update(through=lane['through'],rise=round(float(at(q)[-1]-at(q)[0]),2))
    line(street,q,4)
reserved=(street>0).astype('u1')+2*(water>0).astype('u1')

data=dict(routes=routes,stairs=stairs,pools=polys,banks=banks,original_sha256=hashlib.sha256(src.read_bytes()).hexdigest())
digest=hashlib.sha256(json.dumps(data,sort_keys=True).encode()+reserved.tobytes()).hexdigest()
if digest!=lock.get('plan_sha256'):
    raise ValueError('Review route and reservation changes before updating plan_sha256 to '+digest)
data['revision']=digest
np.savez_compressed(W/'reserve.npz',origin=off,reserved=reserved,clearance=edt(reserved==0).astype('f4'))
(W/'plan.json').write_text(json.dumps(data,separators=(',',':')))
print('Branches',[(r['id'],r['through'],np.rint(r['points'][0]).astype(int).tolist(),np.rint(r['points'][-1]).astype(int).tolist()) for r in routes if r['kind']=='lane'])

