"""Fit non-overlapping test plots in each proposed district before rendering."""
import json
import math
from site_survey import CITY, DEST, height, zone_poly, district_model, load
from scipy.spatial import cKDTree
import cv2
import numpy as np


def fit(district, zone, land, obstacles):
    # Two back-to-back strips per block, with lanes along both outer frontages.
    rng = np.random.default_rng(district)
    boundary = zone_poly(zone)
    offset = np.floor(boundary.min(0))-20
    unit = 2
    mask = np.zeros(tuple(np.ceil((boundary.max(0)-offset+20)*unit).astype(int)[::-1]),np.uint8)
    cv2.fillPoly(mask,[np.rint((boundary-offset)*unit).astype(np.int32)],1)
    dist = cv2.distanceTransform(mask,cv2.DIST_L2,5)/unit
    w,d = zone['plot_m']
    best=[]
    half=np.array([w,d])/2
    corners=np.array([[x,y] for x in [-1,0,1] for y in [-1,-.5,0,.5,1]])*half
    for angle in range(-85,91,10):
        c,s=np.cos(np.radians(angle)),np.sin(np.radians(angle))
        rot=np.array([[c,s],[-s,c]])
        lo,hi=(boundary@rot.T).min(0),(boundary@rot.T).max(0)
        for _ in range(2):
            xs=np.arange(lo[0]+rng.uniform(0,w),hi[0],w)
            xs+=np.arange(len(xs))//10*5
            ys=np.arange(lo[1]+rng.uniform(0,2*d+6),hi[1],2*d+6)
            u,v=np.meshgrid(xs,np.r_[ys,ys+d])
            sign=np.where(np.arange(len(v))[:,None]<len(ys),-1,1)
            centers=np.c_[u.ravel(),v.ravel()]@rot
            signs=np.broadcast_to(sign,u.shape).ravel()
            pts=centers[:,None,:]+corners@rot
            xy=np.rint((pts-offset)*unit).astype(int)
            valid=((xy>=0)&(xy<np.array(mask.shape[::-1]))).all(axis=(1,2))
            centers,signs,pts,xy=[a[valid] for a in (centers,signs,pts,xy)]
            valid=(dist[xy[:,:,1],xy[:,:,0]]> (6 if district<=2 else 3.8)).all(axis=1)
            centers,signs,pts=[a[valid] for a in (centers,signs,pts)]
            if len(pts)<=len(best):
                continue
            valid=(obstacles.query(pts)[0]>8.0).all(axis=1)
            centers,signs,pts=[a[valid] for a in (centers,signs,pts)]
            if not len(pts):
                continue
            levels=height(land,pts.reshape(-1,2)).reshape(len(pts),3,5)
            # Reject sites above 25% mean axial fall or with a 6 m internal step.
            gradient=np.hypot((levels[:,2].mean(1)-levels[:,0].mean(1))/w,
                              (levels[:,:,4].mean(1)-levels[:,:,0].mean(1))/d)
            valid=(gradient<.25)&(np.ptp(levels,axis=(1,2))<6)
            if valid.sum()>len(best):
                best=np.c_[centers[valid],np.where(signs[valid]>0,angle,angle+180),gradient[valid]]
    target=math.ceil(zone['allocated_households']/zone['households_per_plot'])
    if len(best)>target:
        best=best[np.argsort(best[:,3]+rng.uniform(0,.12,len(best)))[:target]]
    return best


def main():
    data=np.load(DEST/'land.npz')
    land=data['land']
    zones=district_model(CITY,load('urban_plan'))
    protected=[data[k][:,:2] for k in ('main','outer','civic')]
    for x,y,r in [(107,-4,26),(198,-67,30),(477,144,36),(437,386,35),(484,327,28),(203,142,28)]:
        p=np.mgrid[-r:r+1:3,-r:r+1:3].reshape(2,-1).T
        protected.append(p[np.linalg.norm(p,axis=1)<=r]+[x,y])
    exclusions=cKDTree(np.vstack(protected))
    plots=[]
    totals=[]
    for i,z in enumerate(zones[1:],1):
        best=fit(i,z,land,exclusions)
        w,d=z['plot_m']
        plots.extend([[i,*np.round(row,4),w,d] for row in best])
        cap=math.floor(len(best)*z['households_per_plot']+1e-6)
        totals.append(dict(name=z['name'],plots=len(best),capacity=cap,target=z['allocated_households']))
    # Independent corner intersection check, allowing only roundoff along shared edges.
    boxes=[((x,y),(w,d),angle) for _,x,y,angle,_,w,d in plots]
    for a,b in cKDTree(np.array(plots)[:,1:3]).query_pairs(max(math.hypot(*box[1]) for box in boxes)):
        overlap,points=cv2.rotatedRectangleIntersection(boxes[a],boxes[b])
        if overlap and cv2.contourArea(points)>.1:
            raise ValueError(f"Plot overlap between {a} and {b}")
    scenario=load('urban_plan')
    revised=scenario['fitted_case']['households_by_district']
    if sum(revised.values())*scenario['design_case']['residents_per_household']!=scenario['population']['residents']:
        raise ValueError("Check fitted population")
    for t in totals:
        if not t['plots']<=revised[t['name']]<=2*t['plots']:
            raise ValueError("Check household allocation for "+t['name'])
    print(totals)
    print("Households in prior occupancy model",sum(t['capacity'] for t in totals))
    (DEST/'plots.json').write_text(json.dumps(dict(totals=totals,plots=plots)))


if __name__=='__main__':
    main()
