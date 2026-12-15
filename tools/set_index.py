"""Private set index. Back-project sampled camera depths onto a stable tile grid."""
from pathlib import Path
import json
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter
from court_view import perspective,pack,rgb
from sight_grid import W,H,project
from whiterun_survey import GRID,ROOT,DEST

PROD=ROOT/'production/whiterun.json'
SET=ROOT/'pipeline/set'
SET.mkdir(exist_ok=True)
SUR=ROOT/'pipeline/survey/recognition'
CFG=json.loads(PROD.read_text(encoding='utf8'))
assert CFG['grid']==dict(west=-200,south=-200,count=11,step=100)
TILES=[f'{c}{n:02}' for n in range(1,12) for c in 'ABCDEFGHIJK']


def tile(x,y):
    assert -200<=x<900 and -200<=y<900
    return TILES[(10-int((y+200)//100))*11+int((x+200)//100)]


def surface():
    region=np.s_[601:1702,229:1330]
    inventory=json.loads((DEST/'inventory.json').read_text())
    with np.load(DEST/'map.npz') as f:
        land=f['land'][region]
        h=np.fmax(f['top'][region],land)
        cover=f['cover'][region]
    groups=['land','rock','building','wall','obstacle','platform','passage','door','detail','road','water','tree']
    palette=['989865','9e9784','a4532e','74624c','715a3e','dfc999','cfad72','855132','816644','ead6aa','388c99','a6ad3a']
    key=np.array([0]+[groups.index(r['group']) for r in inventory],dtype='uint8')[cover]
    key[h<=land]=0
    # Display heights are the top survey envelopes, including overhangs.
    colors=np.stack([rgb(s) for s in palette])
    np.savez_compressed(SET/'relief.npz',height=h,classes=key,colors=colors,land=land)
    y,x=np.gradient(gaussian_filter(h,.86))
    light=.72+.48*(.95+x*.7-y*.64)/np.sqrt(1+x*x+y*y)
    cast=h.copy()
    for j in range(1,49):
        cast[:-j,j:]=np.maximum(cast[:-j,j:],h[j:,:-j]-j*1.05)
    light*=1-np.clip((cast-h)*.06,0,.32)
    paint=colors[key]*light[:,:,None]
    return h,key,colors,pack(np.clip(paint[::-1],0,255).astype('uint8'))


def wide(name,eye):
    v=np.array([390,290,98])-eye
    v=v/np.linalg.norm(v)
    right=np.cross(v,[0,0,1])
    right/=np.linalg.norm(right)
    return dict(name=name,eye=eye,matrix=np.stack([right,np.cross(v,right),v],1).tolist(),
                focal=715.,outer=True)


def backproject(d,cam):
    y,x=np.indices(d.shape)
    p=np.stack(((x-W/2)/cam['focal'],(y-H/2)/cam['focal'],np.ones_like(x)),axis=2)
    return np.array(cam['eye'])+(p@np.array(cam['matrix']).T)/np.where(d>0,d,np.nan)[:,:,None]


def aerial(cam,h,key,colors):
    y,x=np.mgrid[0:1101:2,0:1101:2]
    p=np.stack((x-200,y-200,h[y,x]),axis=2)
    a,b,c,d=p[:-1,:-1],p[:-1,1:],p[1:,:-1],p[1:,1:]
    z=np.full((H,W),np.nan,'f4')
    for tri in ((a,b,d),(a,d,c)):
        project(z,cam,np.stack(tri,axis=2).reshape(-1,3,3))
    world=backproject(z,cam)
    ix,iy=np.clip(np.nan_to_num(world[:,:,:2]+200).round().astype('i4'),0,1100).transpose(2,0,1)
    far=~np.isfinite(z)
    v=np.nan_to_num(1/z,nan=2500)
    dy,dx=np.gradient(v)
    shade=.70+.43*(1+dx*.41+dy*.24)/np.sqrt(1+.25*(dx**2+dy**2))
    color=colors[key[iy,ix]]*shade[:,:,None]
    fog=np.clip((v-900)/3800,0,.45)[:,:,None]
    color=color*(1-fog)+rgb('daebe8')*fog
    color[far]=rgb('d5ddd6')
    return z,np.clip(color,0,255).astype('uint8')


def pixels(z,cam):
    p=backproject(z,cam)
    x,y=p[:,:,0],p[:,:,1]
    valid=(x>=-200)&(x<900)&(y>=-200)&(y<900)
    keys=(10-((y[valid]+200)//100).astype(int))*11+((x[valid]+200)//100).astype(int)
    hits={TILES[i]:int(n) for i,n in enumerate(np.bincount(keys)) if n}
    return dict(pixels=hits,offGrid=int(np.isfinite(z).sum()-len(keys)),empty=int(np.isnan(z).sum()))


def build():
    h,key,colors,background=surface()
    plan=json.loads((ROOT/'pipeline/urban/terraces.json').read_text())
    sites={}
    for k,(name,district,note) in CFG['locations'].items():
        x,y,z=plan['survey']['points'][k]
        sites[k]=dict(name=name,district=district,note=note,xyz=[x,y,z],tile=tile(x,y))
    paths=json.loads((SUR/'cameras.json').read_text())
    cams=[wide('Southwest wide',[-410,-670,653]),wide('Eastern wide',[1280,-400,680])]+paths
    rows={}
    with np.load(SUR/'views.npz') as f:
        for i,cam in enumerate(cams):
            code=next(k for k,v in CFG['cameras'].items() if v[0]==cam['name'])
            if i<2:z,image=aerial(cam,h,key,colors)
            else:
                z=f[f'd{i-2}_0']
                image=perspective(f,i-2,0)
            rows[code]=dict(**cam,target=CFG['cameras'][code][1],**pixels(z,cam))
            cv2.imwrite(str(SET/(code+'.png')),image[:,:,::-1])
            print(code,len(rows[code]['pixels']),rows[code]['offGrid'],flush=True)
    index=dict(sites=sites,views=rows,tiles=TILES,revision=CFG['revision'])
    (SET/'coverage.json').write_text(json.dumps(index,indent=2),encoding='utf8')
    (SET/'plan.txt').write_text(background)


if __name__=='__main__':
    build()
