"""Draw quantitative relief and perspective diagrams from survey depth samples."""
import base64
import json
import numpy as np
import cv2
from selective import dest, out, DEST, origin, GRID, X, Y, extent
from scipy.ndimage import gaussian_filter
from pathlib import Path


def pack(rgb):
    ok,buf=cv2.imencode('.png',np.ascontiguousarray(rgb[:,:,::-1]),[cv2.IMWRITE_PNG_COMPRESSION,7])
    assert ok
    return 'data:image/png;base64,'+base64.b64encode(buf).decode()


def rgb(code):
    return np.array(list(bytes.fromhex(code)),dtype='f4')


def perspective(f,i,level):
    classes=['sky',*f['keys']]
    colors=dict(sky='dbe6e2',home='b5835d',stand='c98453',building='bc9671',hall='a46a41',door='926345',
         platform='c5b89f',road='bcb49e',gate='b8aa91',obstacle='836348',detail='99704a',
         rock='b8af98',wall='bbae97',water='5599a0',passage='cdb996',tree='aca446',terrain='a4a073')
    d=f[f'd{i}_{level}']
    k=f[f'k{i}_{level}']
    sky=k==0
    z=np.where(sky,800,1/np.maximum(d,.0001))
    h,w=z.shape
    y,x=np.indices(z.shape,dtype='f4')
    slope=np.log(z)
    # Use same-depth neighbours for a screen-space normal at edges.
    diff=[]
    for axis in [1,0]:
        u=slope-np.roll(slope,1,axis)
        v=np.roll(slope,-1,axis)-slope
        diff.append(np.where(abs(u)<abs(v),u,v))
    a,b=diff
    n=np.stack((a*553,b*553,1-(x-w/2)*a-(y-h/2)*b),axis=2)
    n/=np.maximum(.001,np.linalg.norm(n,axis=2))[:,:,None]
    light=np.maximum(0,n@np.float32([-.56,-.74,.37]))
    shadow=np.zeros_like(slope)
    for r in [2,5,10,18]:
        shadow+=np.clip((slope-gaussian_filter(slope,r))*.7,0,.125)
    intensity=(.68+.62*light)*(1-shadow)
    col=np.stack([rgb(colors[j]) for j in classes])[k]*intensity[:,:,None]
    fog=np.minimum(.55,z/1150)[:,:,None]
    col=col*(1-fog)+fog*rgb('d9e1d9')
    col[sky]=(rgb('c0d5d5')+(y[sky,None]/h)*53)
    return np.clip(col,0,255).astype('uint8')


def proof():
    with np.load(dest/'views.npz') as f:
        charts=[perspective(f,i,1) for i in range(6)]
        sheet=np.vstack([np.hstack(charts[i:i+2]) for i in (0,2,4)])
        cv2.imwrite(str(dest/'checks.png'),cv2.resize(sheet,(1152,972),interpolation=cv2.INTER_AREA)[:,:,::-1])



def relief(level,inventory,factor):
    with np.load(dest/f'ground-{level}.npz') as g:
        h=g['height_m']
        labels=g['zones']
        a=g['source_e']
        b=g['source_n']
    no_data=~np.isfinite(h)
    h=np.nan_to_num(h)
    with np.load(DEST/'map.npz') as f:
        # Outside the protected core show the land and sampled water only.
        # Suppress farm buildings and roads pending individual relocation.
        ix=np.rint(a-GRID[0]).astype(int).clip(0,f['land'].shape[1]-1)
        iy=np.rint(b-GRID[1]).astype(int).clip(0,f['land'].shape[0]-1)
        keys=np.array(['']+[r['group'] for r in inventory])
        cover=keys[f['cover'][iy,ix]]
        top=f['top'][iy,ix]*factor
        wet=np.isfinite(f['water'][iy,ix])
        base=f['base'][iy,ix]*factor
    core=(X<851)&(X>-110)&(Y>-82)&(Y<826)&(X+Y>24)
    # Fade the peripheral rock layer where coverage ends.
    fade=np.clip(cv2.distanceTransform(core.astype('uint8'),cv2.DIST_L2,5)/55,0,1)
    cover[~core]=''
    road=core&np.isfinite(base)
    building=(cover=='building')|(cover=='door')
    wall=(cover=='wall')|(cover=='obstacle')
    tree=cover=='tree'
    rock=cover=='rock'
    z=np.where(road,base,h)
    k=(building|tree|wall|rock)&np.isfinite(top)
    z[k]=np.maximum(z[k],top[k])
    z[rock]=h[rock]+fade[rock]*(z[rock]-h[rock])
    terrain=np.clip((h+4)/39,0,1)[:,:,None]
    col=(1-terrain)*rgb('979c73')+terrain*rgb('e1cca2')
    col[road]=rgb('e8d6af')
    col[rock]+=(rgb('a39c87')-col[rock])*fade[rock,None]
    col[wet&~k&~(cover=='passage')]=rgb('44868a')
    col[wall]=rgb('635746')
    col[building]=rgb('a15832')
    col[tree]=rgb('94a635')
    dz,dx=np.gradient(gaussian_filter(z,.66)/(factor*2))
    shade=.65+.56*(.89+.72*dx-.66*dz)/np.sqrt(1+dx**2+dz**2)
    cast=z.copy()
    for j in range(1,30):
        np.maximum(cast,np.roll(z,(-j,j),(0,1))-j*.67,out=cast)
    shade*=1-np.clip((cast-z)*.20,0,.32)
    col*=np.clip(shade,.43,1.4)[:,:,None]
    # 2 metre contours and measured area boundaries.
    line=(np.floor(h/2)!=np.floor(np.roll(h,1,0)/2))|(np.floor(h/2)!=np.floor(np.roll(h,1,1)/2))
    col[line&~core]*=.83
    for j in (2,3):
        region=(labels%4)==j
        ok=labels==j+4
        col[region]=col[region]*.69+rgb('eeca7e')*.31
        col[ok]=col[ok]*.29+rgb('187f75')*.71
        edge=cv2.morphologyEx(region.astype('uint8'),cv2.MORPH_GRADIENT,np.ones((3,3),'uint8')).astype(bool)
        col[edge]=rgb('fff1cf')
    col[cv2.dilate(no_data.astype('uint8'),np.ones((5,5),'uint8'))>0]=rgb('e6e2d3')
    # Fixed crop for both states. Coordinates used by HTML for scale and pins.
    return np.clip(col[::-1,137:1152],0,255).astype('uint8')


def make():
    study=json.loads((dest/'study.json').read_text())
    inventory=json.loads((DEST/'inventory.json').read_text())
    study['maps']=[]
    for level in [0,1]:
        image=relief(level,inventory,study['factor'])
        study['maps'].append(pack(image))
    with np.load(dest/'views.npz') as f:
        for i,v in enumerate(study['views']):
            v['first']=pack(perspective(f,i,0))
            v['second']=pack(perspective(f,i,1)) if v['changed'] else None
    template=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    viewer=out/'Whiterun-Contours.html'
    viewer.write_text(template.replace('@data@',json.dumps(study,separators=(',',':'),allow_nan=False)),encoding='utf8')
    print(viewer.name,viewer.stat().st_size)


if __name__=='__main__':
    proof()
    make()
