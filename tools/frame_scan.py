"""Read local mesh sections in Blender's Python. Only derived measurements persist."""
from market_mesh import BSAArchive, TOOLS, ROOT, model, raster
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, json, gc
import numpy as np

dest=ROOT/'pipeline/survey/recognition'
dest.mkdir(exist_ok=True)
src=Path(sys.argv[1])
items=json.loads((ROOT/'pipeline/survey/city/inventory.json').read_text())
rec={r['id']:r for r in items}
files={}
for path in sorted(src.glob('Skyrim - Meshes*.bsa')):
    arch=BSAArchive(path)
    for key in arch.files:
        files[key.as_posix().lower()]=(arch,key)


def read(key):
    r=rec[key]
    arc,f=files[r['model']]
    with TemporaryDirectory(dir=TOOLS,prefix='measure-') as tmp:
        p=Path(tmp)/'piece.nif'
        p.write_bytes(arc.get_file_stream(f).read())
        m=np.concatenate(list(model(p,r)))
        gc.collect()
    return m


pairs=[('Breezehome','0001A6F9','0002AC8C'),('West shop','0001A6F5','0001BF79'),
       ('East shop','0001A6F3','0004CC29'),('Bannered Mare','0001A6F4','0002CC60'),
       ('Inner gate','0001B1F3','000383C9'),('Outer gate','0001B1F1','0005D2B9')]


def span(line,centre):
    assert line[centre]
    a=np.flatnonzero(~line[:centre])
    b=np.flatnonzero(~line[centre:])
    return (int(a[-1]+1) if len(a) else 0, int(centre+b[0]-1) if len(b) else len(line)-1)


def scan(label,door,body,step=.025):
    r=rec[door]
    gate=label.endswith('gate')
    outer=label=='Outer gate'
    m=np.array(r['matrix'])
    rot=m/np.linalg.norm(m[:,0])
    if outer:rot=np.eye(3)
    tri=(read(body)-r['pivot'])@rot
    # Project normal to the doorway, positive y to the right in local coordinates.
    # Exclude distant canopies in front of the facade. A gate requires through rays.
    side=21 if gate else 6
    d=round(side/step)
    zero=round(9/step)
    face=np.full((round((30 if gate else 19)/step)+1,2*d+1),np.nan)
    local=tri if gate else tri[tri[:,:,0].max(1)>-4]
    raster(face,local[:,:,[1,2,0]]*[1,1,-1],[-side,-9],step)
    void=np.isnan(face) if gate else (face < -1)&(face > -5)
    bottom,top=span(void[:,d],zero)
    if gate:
        # Main gate is open to the ground. Use the registered navigation plane.
        floor=float(exterior[142+801,181+429]) if outer else ground(*r['pivot'][:2])
        bottom=zero+round((floor-r['pivot'][2])/step)
    assert bottom>0 and top<len(face)-1
    left,right=span(void[zero],d)
    heights=[]
    for a in np.linspace(.02,.99,50):
        line=void[round(bottom+(top-bottom)*a)]
        l,h=span(line,d)
        heights.append([round((l-d)*step,3),round((h-d)*step,3)])
    # Compare the registered panel bottom with the measured sill.
    leaf=(read(door)-r['pivot'])@rot
    lo=leaf.min((0,1))
    hi=leaf.max((0,1))
    sill=r['pivot'][2]+(bottom-zero)*step
    # Find a walkable sample on the street side in a narrow strip.
    x,y=np.round(r['pivot'][:2]).astype(int)
    yy,xx=np.mgrid[y-17:y+18,x-17:x+18]
    walk=(exterior if outer else nav)[yy+801,xx+429]
    ray=(np.stack((xx,yy),axis=-1)-r['pivot'][:2])@rot[:2,:2]
    valid=(ray[:,:,0]<-.5)&(abs(ray[:,:,1])<2)&np.isfinite(walk)
    dist=np.hypot(*ray.transpose(2,0,1))
    idx=np.unravel_index(np.argmin(np.where(valid,dist,np.inf)),dist.shape)
    assert valid[idx]
    return dict(name=label,door=door,body=body,height=round((top-bottom)*step,4),
        width=round((right-left)*step,4),sill=round(sill,4),profile=heights,
        leafHeight=round(hi[2]-lo[2],4),leafOffset=round(r['pivot'][2]+lo[2]-sill,4),
        walk=round(float(walk[idx]),4),walkDist=round(dist[idx],3),walkXY=[int(xx[idx]),int(yy[idx])])


def stair(label,key,start,end):
    tri=read(key)
    z=np.full((round((end-start)*50)+1,1),np.nan)
    raster(z,tri,[484,start],.02)
    z=z[:,0]
    assert np.isfinite(z).all()
    jumps=np.where(np.diff(z)>.055)[0]
    clusters=np.split(jumps,np.where(np.diff(jumps)>20)[0]+1)
    centres=np.array([int(np.mean(c)) for c in clusters])
    centres=centres[(centres>30)&(centres<len(z)-30)]
    rise=z[centres+25]-z[centres-25]
    centres=centres[(rise>.6)&(rise<1.4)]
    levels=z[centres+25]-z[centres-25]
    return dict(name=label,id=key,start=start,end=end,count=len(levels),
        rise=round(float(np.median(levels)),4),run=round(float(np.median(np.diff(centres))*.02),4),
        section=np.round(z[::4]-z[0],3).tolist())


with np.load(ROOT/'pipeline/survey/city/terrain.npz') as f:
    nav=f['nav']
    exterior=f['outsideNav']
def ground(x,y):
    return float(nav[round(y)+801,round(x)+429])


if __name__=='__main__':
    rows=[scan(*args) for args in pairs]
    for args,row in zip(pairs,rows):
        check=scan(*args,step=.05)
        row['samplingDelta']=round(max(abs(row[k]-check[k]) for k in ['height','width','sill']),4)
        print({k:v for k,v in row.items() if k!='profile'})
    flights=[stair('Market steps','0001A4C6',185,226),stair('Upper steps','000B9BAE',399,436)]
    print([{k:v for k,v in s.items() if k!='section'} for s in flights])
    (dest/'scans.json').write_text(json.dumps(dict(entries=rows,stairs=flights),allow_nan=False))
