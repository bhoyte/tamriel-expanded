"""Package a private, offline relief diagram. No mesh assets are exported."""
import base64
from hill import *


def pack(height,classes):
    # Height in decimetres, with a class byte. Row zero is south.
    v=np.rint(height*10+3000).clip(0,65535).astype('uint16')
    channels=np.stack([classes,v>>8,v%256],axis=-1).astype('uint8')
    success,data=cv2.imencode('.png',channels,[cv2.IMWRITE_PNG_COMPRESSION,7])
    assert success
    return 'data:image/png;base64,'+base64.b64encode(data).decode()


def display(paths):
    # The relief is a continuous visual approximation. Never site houses on the
    # interpolated skirt. The numerical test uses the supported mask in hill.py.
    offset=np.array([208,74])
    y0,x0=np.subtract(low-GRID,offset)[::-1]
    window=np.s_[y0:y0+1041,x0:x0+1009]
    sel=np.s_[74:74+size[0],208:208+size[1]]
    with np.load(DEST/'map.npz') as f:
        g=f['land'][window].copy()
        n=f['nav'][window]
        b=f['base'][window]
        w=f['water'][window]
        top=f['top'][window]
        ix=f['cover'][window]
    names=np.array(['']+[r['group'] for r in items])
    rock=(names[ix]=='rock')&np.isfinite(top)
    g=np.where(rock,np.fmax(g,top),g)
    inn=np.zeros_like(g,bool)
    inn[sel]=inside
    g=np.where(inn&np.isfinite(b),b,g)
    # Blend approach and civic platforms through short gaps left by roofs.
    valid=np.isfinite(n)&(n>=0)&(n<225)
    valid[sel]&=~inside|path
    d,nearest=edt(~valid,return_indices=True)
    weight=np.clip((19-d)/15,0,1)
    g=(g*(1-weight)+n[tuple(nearest)]*weight).astype('float32')
    stream=np.isfinite(w)&(w>g-3)&(w<g+4)
    g=np.where(stream,w,g)
    g=gaussian_filter(g,1.25)
    cover=np.zeros_like(g,'uint8')
    cover[rock]=1
    cover[inn]=2
    cover[inn&~valid]=3
    cover[stream]=4
    ramp=np.zeros(size,'uint8')
    for i,p in enumerate(paths):
        cv2.polylines(ramp,[p],False,5,7 if i==0 else 5 if i<3 else 3)
    cover[sel][ramp>0]=5
    cover[sel][wall]=6
    # Separate fixed-size assemblies. Use registered silhouette heights over a
    # local datum. Outside the study boundary only terrain context is shown.
    stamps=[]
    with np.load(DEST/'projections.npz') as hits:
        for r in items:
            if r['world']!=WORLDS[0] or r['status']!='measured':continue
            is_tree=r['name']=='TreeWRTemple02'
            if (r['group']!='building' and not is_tree) or r['pivot'][0]>900:continue
            a,b=np.array(r['offset'])-[col,row]
            h=hits[r['id']]
            y,x=np.where(np.isfinite(h))
            z0=float(np.median(g[y+b+offset[1],x+a+offset[0]]))
            # Single ground level for joined parts.
            if r['name'].startswith('WRCastle'):z0=168.7
            if r['name'].startswith('WRJorvaskr'):z0=124.
            if r['name'].startswith('WRSky'):z0=134.
            if r['name'].startswith('WRGuardHouse'):z0=64.
            if is_tree:z0=98.8
            if r['name']=='WRHouseGreyMane01':z0=89
            h=np.where(np.isfinite(h),np.maximum(h,z0+1.5),z0)
            stamps.append(dict(anchor=(np.array(anchor(r))-low).round(2).tolist(),x=int(a),y=int(b),
                z=z0,data=pack(h,np.where(h>z0,8 if is_tree else 7,0))))
    return dict(terrain=pack(g,cover),stamps=stamps,offset=offset.tolist())


def calibration():
    # Extents include porches and trim. Neither measure is a clear opening.
    _,_,x,y=next(r for r in rigid if r[0]=='WRBreezehome01')
    sides=sorted(cv2.minAreaRect(np.column_stack((x,y)).astype('int32'))[1])
    doors=[r['bounds'][5]-r['bounds'][2] for r in items
           if r['world']==WORLDS[0] and r['name']=='WRDragonDoor01']
    return dict(breeze=[round(v,1) for v in sides],doors=len(doors),height=round(float(np.median(doors)),2))


def make():
    cases=json.loads((work/'tests.json').read_text())
    paths=[np.array(p) for p in json.loads((work/'streets.json').read_text())]
    old=[(np.array(b['p'])-low).round(2).tolist() for b in plan['plans']['stepped']['buildings'] if b['d']!='Outskirts']
    for test in cases:
        test['sites']=[p for p,_,_,_ in test['sites']]
    route=[]
    for pathline in paths[:2]:
        for x,y in pathline:
            route.append([int(x),int(y),round(float(nav[y,x]),2)])
    data=dict(**display(paths),calibration=calibration(),cases=cases,old=old,route=route,
              target=case['people_inside'],reserve=case['vacancy_pct'],people=case['people_per_household'])
    tmpl=Path(__file__).with_suffix('.html.in').read_text(encoding='utf8')
    viewer=OUT/'Whiterun-Hill.html'
    viewer.write_text(tmpl.replace('@data@',json.dumps(data,separators=(',',':'),allow_nan=False)),encoding='utf8')
    print(viewer.name,viewer.stat().st_size)


if __name__=='__main__':
    make()
