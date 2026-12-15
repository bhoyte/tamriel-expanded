"""Design metres. X and Y mark the centre of the street facade. Local +Y goes indoors."""
import math,json,cv2
from pathlib import Path
import numpy as np
from route_check import Reserves
root=Path(__file__).resolve().parents[1]
art=root/'pipeline/set/art'
plan=json.loads((root/'production/gate_market.json').read_text())
with np.load(art/'street/ground.npz') as f:g=f['height'];ox,oy=f['origin']
def grade(x,y):return float(g[round(y)-oy,round(x)-ox])
def points(x,y,a):
    a=math.radians(a);c=math.cos(a);s=math.sin(a)
    return lambda u,v:(x+u*c-v*s,y+u*s+v*c)
def check(fit=False):
    grid=Reserves();pads=[];errors=[]
    def pad(name,x,y,w,d,a):
        poly=cv2.boxPoints(((x,y),(w,d),a))
        for tag,r in pads:
            if tag.startswith('lot-') and name.startswith('lot-'):continue
            if cv2.intersectConvexConvex(poly,r)[0]>.02:errors.append((name,tag))
        pads.append((name,poly))
    for r in json.loads((art/'facade/candidates.json').read_text()):
        x,y=r['centre']
        if 190<x<610 and 45<y<220:pad(r['id'],x,y,r['width'],r['depth'],math.degrees(r['angle']))
    for row in plan['buildings']:
        k,name,x,y,a,w,d,z,n,h=row
        if fit and not z:
            opts=[]
            for dx in range(-12,13):
                for dy in range(-12,13):
                    if dx*dx+dy*dy>144:continue
                    X=x+dx;Y=y+dy;fn=points(X,Y,a);cx,cy=fn(0,d/2)
                    if grid.check(cx,cy,w+.8,d+.8,a)['status']!='clear of routes':continue
                    poly=cv2.boxPoints(((cx,cy),(w+1.3,d+1.3),a))
                    if any(cv2.intersectConvexConvex(poly,r)[0]>.01 for tag,r in pads if math.dist(r[0],(cx,cy))<45):continue
                    heights=[grade(*fn(i*w,j*d)) for i in [-.5,0,.5] for j in [0,.5,1]]
                    toe=grade(*fn(0,-.8))
                    score=dx*dx+dy*dy+12*(max(heights)-min(heights))**2+20*max(0,max(heights)-toe-.3)**2
                    opts.append((score,X,Y))
            if opts:
                _,x,y=min(opts);row[2:4]=x,y
            else:print('no option',name)
        fn=points(x,y,a);cx,cy=fn(0,d/2)
        pad(name,cx,cy,w+1,d+1,a)
        r=grid.check(cx,cy,w,d,a)
        if r['status']!='clear of routes':errors.append((name,r))
        z=z or grade(x,y)+.18
        dz=[round(grade(*fn(i*w,j*d))-z,1) for i in [-.5,.5] for j in [0,1]]
        print(name,round(z,2),dz)
    print('Conflicts',errors)
    if fit and not errors:(root/"production/gate_market.json").write_text(json.dumps(plan,indent=2),encoding="utf8")
    return errors
if __name__=='__main__':assert not check()
