"""Walk the approach centre and both edges of each landmark stair after loading the assembly."""
from math import cos, sin, radians
import bpy, json
from pathlib import Path

def approach_tests():
    folder=Path(bpy.data.filepath).parent
    _,x,y,_,_,depth,a,_=json.loads((folder/'plots.json').read_text())['landmarks'][7]
    c=cos(radians(a));s=sin(radians(a));d=depth*.83/2+.47
    dg=bpy.context.evaluated_depsgraph_get()
    report={}
    for key,fn,n,h in [
        ('smith',lambda u,v:(259+u,116.2+v),109,66.48),
        ('home',lambda u,v:(x+c*u-s*(d+v),y+s*u+c*(d+v)),81,70.75),
        ('inn',lambda u,v:(533-v,144+u),281,85.04)]:
        for off in [-.51,0,.51]:
            hits=[];errors=[];z=h
            for j in range(5,n):
                px,py=fn(off,j*.10)
                ok,p,_,_,ob,_=bpy.context.scene.ray_cast(dg,(px,py,z+2.04),(0,0,-1),distance=5)
                H=round(p.z,3) if ok else -500
                if abs(H-z)>.222:errors.append([j,H,z,ob.name if ok else 'none'])
                hits.append(H)
                z=H if abs(H-z)<.8 else z
            report[key+str(off)]=dict(count=len(hits),bad=errors)
            print(key,off,len(errors),errors[:2],hits[::10],flush=True)
    return report
if __name__=='__main__':approach_tests()
