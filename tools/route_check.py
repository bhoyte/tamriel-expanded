"""Screen a proposed pad, or audit the existing infill against street and water reserves."""
import argparse
import json
import math
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'pipeline/set/art'
W=D/'water'

def load(p):
    return json.loads(p.read_text())

class Reserves:
    def __init__(self):
        with np.load(W/'reserve.npz') as grid:
            self.mask=grid['reserved']
            self.origin=grid['origin']
            self.distance=grid['clearance']

    def check(self,x,y,width,depth,angle=0):
        if min(width,depth)<=0 or not all(map(math.isfinite,[x,y,width,depth,angle])):
            raise ValueError('Supply finite numbers and positive dimensions')
        pts=cv2.boxPoints(((x,y),(width,depth),angle))-self.origin
        if (pts<0).any() or (pts>np.array(self.mask.shape[::-1])-1).any():
            return dict(status='outside grid')
        u,v,w,h=cv2.boundingRect(np.rint(pts).astype('i4'))
        pad=np.zeros((h,w),'u1')
        cv2.fillConvexPoly(pad,np.rint(pts-[u,v]).astype('i4'),1)
        i,j=pad.nonzero()
        values=self.mask[v+i,u+j]
        return dict(status='reserved' if values.any() else 'clear of routes',
                    road=int(np.count_nonzero(values&1)),water=int(np.count_nonzero(values&2)),
                    nearest=round(float(self.distance[v+i,u+j].min()),1))

def audit(grid):
    lock=load(ROOT/'production/whiterun_routes.json')
    assert load(W/'plan.json')['revision']==lock['plan_sha256']
    prior={r[0] for r in load(D/'west/West03-plots.json')['removed']}
    plots=load(D/'plots.json')['plots']
    conflicts={}
    for i,(x,y,z,w,d,a,*_) in enumerate(plots):
        if i in prior:continue
        result=grid.check(x,y,w*.88,d*.90,math.degrees(a))
        if result['status']!='clear of routes':conflicts[i]=result
    if sorted(conflicts)!=lock['setbacks']:
        raise ValueError(f'Review setbacks before changing the layer. {conflicts}')
    report=dict(revision=lock['plan_sha256'],clear=len(plots)-len(prior)-len(conflicts),setbacks=conflicts)
    (W/'placement.json').write_text(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('box',nargs='*',type=float,help='east north width depth in design units')
    cli.add_argument('--angle',type=float,default=0,help='counterclockwise degrees')
    args=cli.parse_args()
    if len(args.box) not in (0,4):cli.error('Expected east north width depth')
    grid=Reserves()
    print(json.dumps(grid.check(*args.box,args.angle) if args.box else audit(grid),indent=2))
