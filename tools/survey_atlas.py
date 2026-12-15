"""Build a standalone, private survey atlas from measurements, with no raw game assets."""
import base64
import csv
import json
import zlib
from pathlib import Path
import cv2
import numpy as np
from whiterun_survey import DEST,SHAPE,GRID,ROOT
from market_survey import OUT


def encode(a):
    return base64.b64encode(a).decode('ascii')


def pack(g):
    # Delta-code each row independently. Reserve zero for gaps.
    values=np.where(np.isfinite(g),np.rint(g*10)+10000,0).astype('<u2') if g.dtype.kind=='f' else g.astype('<u2')
    return encode(zlib.compress(np.diff(values,axis=1,prepend=np.zeros((len(g),1),'<u2')).astype('<u2').tobytes(),6))


def terrain_map(land,top,ids,items,mode,platform,nav):
    colors=np.array([[82,113,109],[120,143,113],[172,169,118],[198,176,127],[201,183,145],[176,161,133],[221,206,177],[238,229,202]])
    gradients=[-70,0,26,60,90,125,175,260]
    rgb=np.stack([np.interp(land,gradients,c).astype('f4') for c in colors.T],axis=2)
    palette=dict(obstacle='#897056',building='#b3673b',wall='#686357',passage='#bf9261',road='#e4cb97',
                 platform='#c9b896',rock='#999383',tree='#63794a',water='#418d95',detail='#82634f',door='#533226')
    swatches=np.array([[0,0,0]]+[[int(palette[r['group']][i:i+2],16) for i in (1,3,5)] for r in items],'f4')
    z=land
    if mode!='bare':
        z=np.fmax(land,top)
        visible=(ids>0)&(top>land-.25)
        rgb[visible]=swatches[ids[visible]]
    # Two scales of relief, with a soft cast shadow from the northwest.
    light=np.ones_like(z)
    for radius,weight in [(0,.72),(2,.28)]:
        height=cv2.GaussianBlur(z,(0,0),radius) if radius else z
        dy,dx=np.gradient(height)
        light+=weight*((.62*dx-.56*dy+1.18)/np.sqrt(1+dx*dx+dy*dy)-1.15)*.64
    shade=np.zeros_like(z)
    for d in (1,2,3,5,8,13,21,34):
        shade[:-d,d:]=np.maximum(shade[:-d,d:],(z[d:,:-d]-z[:-d,d:])/(d*1.6)-.6)
    rgb*=np.clip(light-.29*np.minimum(shade,1),.35,1.32)[:,:,None]
    if mode=='bare':
        # Contours are a visual aid. Elevations use unsmoothed data.
        g=cv2.GaussianBlur(land,(0,0),1.05)
        delta=np.clip(np.hypot(*np.gradient(g)),.05,1.6)
        rgb*=1-.24*np.clip(1-abs((g+5)%10-5)/delta,0,1)[:,:,None]
    if mode=='walk':
        rgb=rgb*.41+np.array([142,136,119],dtype='f4')*.6
        rgb[np.isfinite(nav)]=[67,103,107]
        shared=np.isfinite(platform)&np.isfinite(nav)
        rgb[shared]=[50,152,132]
        rgb[shared&(abs(nav-platform)>1)]=[230,140,65]
    ok,raw=cv2.imencode('.jpg',np.uint8(np.clip(rgb[::-1,:,::-1],0,255)),[cv2.IMWRITE_JPEG_QUALITY,95])
    assert ok
    return 'data:image/jpeg;base64,'+encode(raw)


def build():
    items=json.loads((DEST/'inventory.json').read_text())
    result=json.loads((DEST/'findings.json').read_text())
    plan=json.loads((OUT/'terraces.json').read_text())
    packed={}
    with np.load(DEST/'map.npz') as src:
        maps={key:src[key] for key in src.files}
    for k,a in maps.items():
        if k!='water':packed[k]=pack(a)
    # An independent layer shows cell overrides for the entire registered window.
    with np.load(DEST/'terrain.npz') as src:
        packed['change']=pack(src['land']-src['exterior'])
    charts={k:terrain_map(maps['land'],maps['top'],maps['cover'],items,k,maps['base'],maps['nav'])
            for k in ('bare','city','walk')}
    sites={'broad':[],'stepped':[]}
    with (DEST/'site-review.csv').open() as f:
        for row in csv.DictReader(f):
            k=row['variant']
            p=plan['plans'][k]['buildings'][int(row['index'])]['p']
            sites[k].append([p,float(row['overlapPct']),row['objects']])
    objects=[None]+[[r['name'],r['group'],r['world'],r['conditional']] for r in items]
    data=dict(charts=charts,packed=packed,objects=objects,sites=sites,summary=result,
              wall=plan['wall'],shape=SHAPE,origin=GRID,points=plan['survey']['points'])
    content=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    path=OUT/'Whiterun-Survey.html'
    path.write_text(content.replace('@data@',json.dumps(data,separators=(',',':'),allow_nan=False)),encoding='utf8')
    print(path.name,round(path.stat().st_size/1e6,1),'MB')


if __name__=='__main__':
    build()
