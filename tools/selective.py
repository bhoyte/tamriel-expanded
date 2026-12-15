"""Selective growth outside the calibrated core. All outputs private under pipeline."""
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
import cv2
from market_survey import PY,MASTER,UNIT,ROOT
from whiterun_survey import DEST,GRID
from sight_grid import project,W,H

dest=ROOT/'pipeline/survey/recognition'
dest.mkdir(exist_ok=True)
out=ROOT/'pipeline/urban'
# Edge of each strip in reference coordinates. The centre stays rigid.
def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3-2*t)


def shoulders(y):
    east=850.
    b=smooth((y+20)/260)*smooth((680-y)/305)
    return east,b


def apron(x):
    return smooth((x-178)/195)*smooth((890-x)/325)


def warp(x,y,level):
    # Horizontal expansion first. Use the resulting easting for the southward pass.
    east,b=shoulders(y)
    x1=x+level*(535*b*smooth((x-east)/280))
    y1=y-level*515*apron(x1)*smooth((-82-y-104*smooth((x1-570)/115))/245)
    return x1,y1


def inverse(x1,y1,level):
    # Both 1D maps are strictly increasing. Invert in the reverse order.
    lo=y1.copy()
    hi=y1+515*level
    rate=level*515*apron(x1)
    bend=104*smooth((x1-570)/115)
    for _ in range(21):
        y=(lo+hi)*.5
        gt=y-rate*smooth((-82-y-bend)/245)>y1
        hi=np.where(gt,y,hi)
        lo=np.where(gt,lo,y)
    y=(lo+hi)*.5
    east,b=shoulders(y)
    lo=x1-535*level
    hi=x1.copy()
    for _ in range(21):
        x=(lo+hi)*.5
        gt=x+level*(535*b*smooth((x-east)/280))>x1
        hi=np.where(gt,x,hi)
        lo=np.where(gt,lo,x)
    return (lo+hi)*.5,y


zones=[
    ('West of Wind',[[164,368],[165,460],[226,501],[293,537],[230,600],[81,654],[-43,601],[-96,533],[-87,450],[4,402],[107,377]]),
    ('Eastern slope',[[648,102],[685,86],[857,51],[929,100],[957,167],[1034,236],[1092,296],[1118,382],[1075,474],[1008,535],[875,544],[833,463],[818,315],[788,236],[705,200],[651,171]]),
    ('South apron',[[213,-5],[286,-37],[393,-68],[524,-88],[590,-6],[625,26],[715,-34],[783,-143],[732,-237],[574,-301],[450,-315],[360,-295],[283,-246],[233,-178],[197,-96]])]
# Grid at two reference metres per sample. Share the extent for matched views.
gx=np.arange(-605,1772,2,dtype='f4')
gy=np.arange(-915,949,2,dtype='f4')
origin=np.array([gx[0],gy[0]])
X,Y=np.meshgrid(gx,gy)
extent=X.shape


def ring(polygon,level):
    p=np.array(polygon)
    points=np.concatenate([np.linspace(a,b,int(np.linalg.norm(a-b)/2)+1,endpoint=False)
                           for a,b in zip(p,np.roll(p,-1,axis=0))])
    return np.stack(warp(*points.T,level),axis=1)


def screen(raw,water,level,factor):
    x,y=inverse(X,Y,level)
    mx,my=(x-GRID[0]).astype('f4'),(y-GRID[1]).astype('f4')
    def sample(a,mode=cv2.INTER_LINEAR):
        return cv2.remap(a,mx,my,mode,borderMode=cv2.BORDER_CONSTANT,borderValue=np.nan)
    h=sample(raw)
    wet=sample(water,cv2.INTER_NEAREST)>0
    labels=np.zeros(extent,'uint8')
    bands=[]
    for i,(title,polygon) in enumerate(zones,1):
        edge=ring(polygon,level)
        pix=np.rint((edge-origin)/2).astype('int32')
        mask=np.zeros_like(labels)
        cv2.fillPoly(mask,[pix],1)
        assert np.isfinite(h[mask>0]).all() and not labels[mask>0].any()
        labels[mask>0]=i
        bands.append(dict(name=title,area=round(cv2.contourArea(edge.astype('f4'))*factor**2/1e4,3)))
    # Diameter 14 m with <= 2 m relief. Represents local terrain only.
    rad=int(np.ceil(7/(2*factor)))
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*rad+1,2*rad+1))
    height=np.nan_to_num(h,nan=-999)
    relief=(cv2.dilate(height,k)-cv2.erode(height,k))*factor
    usable=(relief<=2)&(cv2.dilate(wet.astype('uint8'),k)==0)
    for i,b in enumerate(bands,1):
        ok=usable&(cv2.erode((labels==i).astype('uint8'),k)>0)
        b['gentle']=round(float(ok.sum()*(2*factor)**2/1e4),3)
        labels[ok]+=4
    return h,labels,bands,x,y


def terrain_view(land,cam,level):
    # Matched triangulation of the same source samples in both cases.
    # Keep fine spacing near the eye and simplify the distant terrain.
    step=5
    y,x=np.mgrid[:land.shape[0]:step,:land.shape[1]:step]
    z=land[y,x]
    a,b=warp(x+GRID[0],y+GRID[1],level)
    p=np.stack((a,b,z),axis=2)
    tl,tr,bl,br=p[:-1,:-1],p[:-1,1:],p[1:,:-1],p[1:,1:]
    grid=np.full((H,W),np.nan,'f4')
    for tri in ((tl,tr,br),(tl,br,bl)):
        project(grid,cam,np.stack(tri,axis=2).reshape(-1,3,3))
    return grid


def checks(land,factor):
    cameras=json.loads((dest/'cameras.json').read_text())
    with np.load(dest/'depth.npz') as f:
        keys=f.files
        depths=np.stack([f[k] for k in keys])
    target=['gate','home','stand','tree','hall','hall']
    results=[]
    frames={}
    for i,cam in enumerate(cameras):
        samples=depths[:,i]
        closest=np.fmax.reduce(samples)
        groups=np.nan_to_num(samples).argmax(0)+1
        groups[~np.isfinite(closest)]=0
        compare=[]
        for level in (0,1):
            g=terrain_view(land,cam,level)
            owner=groups.copy()
            owner[np.nan_to_num(g)>np.nan_to_num(closest)]=len(keys)+1
            compare.append(owner)
            frames[f'd{i}_{level}']=np.fmax(g,closest)
            frames[f'k{i}_{level}']=owner.astype('uint8')
        a,b=compare
        k=keys.index(target[i])+1
        count=int((a==k).sum())
        assert count>0
        row=dict(name=cam['name'],group=target[i],original=count,
                 obscured=int(((a==k)&(b!=k)).sum()),changed=int((a!=b).sum()))
        print(row,flush=True)
        results.append(row)
    np.savez_compressed(dest/'views.npz',**frames,keys=keys+['terrain'])
    return results


def run():
    scans=json.loads((dest/'scans.json').read_text())
    factor=float(2.10/np.median([entry['height'] for entry in scans['entries'][:4]]))
    inventory=json.loads((DEST/'inventory.json').read_text())
    lookup={r['id']:r for r in inventory}
    with np.load(DEST/'projections.npz') as hits:
        for d in scans['entries']:
            r=lookup[d['body']]
            y,x=np.where(np.isfinite(hits[d['body']]))
            extents=sorted(cv2.minAreaRect(np.column_stack((x,y)).astype('f4'))[1])
            d['span']=[round(v,3) for v in extents]
    fixed=[r for r in inventory if (r['world']=='WhiterunWorld' and r['group'] in
          ('building','door','tree','passage','platform','wall','water','road') and r['pivot'][0]<900)
          or r['id'] in ('0006A167','000424E7','0005D2B9','00069822','00069823')]
    fixed.extend(r for r in inventory if r['world']=='Tamriel' and r['name'] in
                 ('WRHouseStables01','WRWoodBridge01') and r['pivot'][0]<180)
    fixed.extend(r for r in inventory if r['world']=='Tamriel' and r['name'] in ('WRScafGuardTower01','WRScafGuardTowerSpikes01') and r['pivot'][0]<150 and 300<r['pivot'][1]<400)
    errors=[]
    for r in fixed:
        bounds=np.array(r['bounds']).reshape(2,3)
        x,y=np.meshgrid(*np.linspace(bounds[0,:2],bounds[1,:2],9).T)
        u,v=warp(x,y,1)
        error=float(np.hypot(u-x,v-y).max())
        if error>.001:errors.append((r['name'],r['id'],round(error,3)))
    print('anchors',len(fixed),'moved',errors,flush=True)
    with np.load(DEST/'map.npz') as f:
        land=f['land']
        water=np.isfinite(f['water']).astype('f4')
    assert np.isfinite(land).all() and not errors
    summary=dict(**scans,factor=factor,unit=UNIT*factor,anchorCount=len(fixed),
                 moved=errors,options=[])
    for level in (0,1):
        h,labels,bands,x,y=screen(land,water,level,factor)
        summary['options'].append(bands)
        print(bands,flush=True)
        np.savez_compressed(dest/f'ground-{level}.npz',height_m=h*factor,zones=labels,
            east_m=gx*factor,north_m=gy*factor,source_e=x,source_n=y)
    # Regularly sampled planning surface. Keep matching source vertices for the
    # Blender shape key, with the same sample spacing as the visibility test.
    y,x=np.mgrid[:land.shape[0]:5,:land.shape[1]:5]
    a,b=x+GRID[0],y+GRID[1]
    before=np.stack((a,b,land[y,x]),axis=2)*factor
    after=np.stack((*warp(a,b,1),land[y,x]),axis=2)*factor
    mask=np.zeros(land.shape,'uint8')
    for i,(_,polygon) in enumerate(zones[1:],1):
        cv2.fillPoly(mask,[np.int32(polygon)-np.int32(GRID)],i)
    cv2.fillPoly(mask,[np.int32(json.loads((out/'terraces.json').read_text())['wall'])-np.int32(GRID)],3)
    np.savez_compressed(dest/'surface.npz',before=before.astype('f4'),after=after.astype('f4'),area=mask[y,x])
    summary['views']=checks(land,factor)
    (dest/'study.json').write_text(json.dumps(summary,indent=2,allow_nan=False))


if __name__=='__main__':
    if '--scan' in sys.argv:
        for script in ('frame_scan.py','court_depth.py'):
            subprocess.run([PY,Path(__file__).with_name(script),MASTER.parent],check=True)
    run()
