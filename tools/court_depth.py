"""Private perspective depth samples for fixed approach and civic views."""
from frame_scan import *
from collections import defaultdict

from sight_grid import W,H,focal,project
with np.load(ROOT/'pipeline/survey/city/terrain.npz') as f:
    outside=f['outsideNav']

def camera(name,x,y,tx,ty,pitch,outer=False):
    g=outside if outer else nav
    eye=g[y+801,x+429]+1.65/factor
    p=np.deg2rad(pitch)
    a=np.arctan2(ty-y,tx-x)
    direction=np.array([np.cos(a)*np.cos(p),np.sin(a)*np.cos(p),np.sin(p)])
    right=np.array([np.sin(a),-np.cos(a),0])
    down=np.cross(direction,right)
    return dict(name=name,eye=[x,y,float(eye)],matrix=np.array([right,down,direction]).T.tolist(),
                outer=outer,focal=float(focal))





def survey():
    cams=[camera('West gate',100,142,184,142,14,True),
          camera('Breezehome',283,140,330,107,11),
          camera('Market',420,135,533,138,8),
          camera('Gildergreen',585,322,485,327,11),
          camera('Upper steps',484,390,555,560,24),
          camera('Dragonsreach',485,447,675,645,21)]
    layers=defaultdict(lambda:np.full((len(cams),H,W),np.nan,'f4'))
    groups=defaultdict(list)
    for r in items:
        if r['disabled'] or (r['group']=='tree' and r['name']!='TreeWRTemple02'):continue
        if r['world']=='Tamriel':
            x,y,_=r['pivot']
            if not (60<x<370 and -100<y<350):continue
        if r['pivot'][0]>900:continue
        if r['name'] in ('WRHouseShack02','WRStableStr01'):continue
        groups[r['model']].append(r)
    with TemporaryDirectory(dir=TOOLS,prefix='measure-') as tmp:
        p=Path(tmp)/'sample.nif'
        for path,rows in sorted(groups.items()):
            arc,f=files[path]
            p.write_bytes(arc.get_file_stream(f).read())
            tris=np.concatenate(list(model(p,dict(matrix=np.eye(3),pivot=[0,0,0]))))
            for r in rows:
                world=tris@np.asarray(r['matrix']).T+r['pivot']
                kind=r['group']
                if r['name'].startswith('WRCastle') and kind=='building':kind='hall'
                if r['name'].startswith('WRMarketStand'):kind='stand'
                if r['name']=='WRBreezehome01':kind='home'
                if r['name'].startswith('WRWallMainGate'):kind='gate'
                for i,c in enumerate(cams):
                    if c['outer']==(r['world']=='Tamriel'):
                        project(layers[kind][i],c,world)
            p.unlink()
    (dest/'cameras.json').write_text(json.dumps(cams,allow_nan=False))
    np.savez_compressed(dest/'depth.npz',**layers)
    print('Measured',len(cams),'views from',len(groups),'models')


if __name__=='__main__':
    factor=2.1/np.median([d['height'] for d in json.loads((dest/'scans.json').read_text())['entries'][:4]])
    survey()
