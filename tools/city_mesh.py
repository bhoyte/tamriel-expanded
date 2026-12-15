"""Run in Blender's bundled Python. Read each model once, retain only local measurements."""
import sys
import json
import gc
from collections import defaultdict
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from market_mesh import BSAArchive,TOOLS,ROOT,model
from height_grid import raster

def run():
    job=json.load(sys.stdin)
    dest=ROOT/'pipeline/survey/city'
    lookup={}
    for path in sorted(Path(job['data']).glob('Skyrim - Meshes*.bsa')):
        bsa=BSAArchive(path)
        lookup.update({f.as_posix().lower():(bsa,f) for f in bsa.files})
    groups=defaultdict(list)
    for r in job['items']:
        groups[r['model']].append(r)
    origin=np.array(job['origin'])
    extent=np.array(job['shape'][::-1])
    hits={}
    with TemporaryDirectory(dir=TOOLS,prefix='city-') as tmp:
        for i,(key,rows) in enumerate(sorted(groups.items())):
            path=Path(tmp)/'sample.nif'
            try:
                archive,name=lookup[key]
                path.write_bytes(archive.get_file_stream(name).read())
                identity=dict(matrix=np.eye(3),pivot=[0,0,0])
                faces=np.concatenate(list(model(path,identity)))
                deck=None
                family=rows[0]['name']
                # Isolate the floor below the canopy, independently of navigation.
                if family=='WRDrawBridge01':
                    deck=np.concatenate(list(model(path,identity,'WoodBridge01')))
                elif family=='WRCastleBridge01':
                    deck=np.concatenate(list(model(path,identity,('L2_WRCastleBridge01','WRCastleBridge01:2'))))
                elif family=='WRCastleEntrance01':
                    deck=np.concatenate(list(model(path,identity,'WRCastleEntrance01:31')))
                assert np.isfinite(faces).all()
            except Exception as exc:
                print(key,type(exc).__name__,str(exc)[:100],flush=True)
                for r in rows:r['status']='unreadable'
                continue
            finally:
                if path.exists():path.unlink()
            for r in rows:
                world=faces@np.array(r['matrix']).T+r['pivot']
                lo,hi=world.min((0,1)),world.max((0,1))
                r['bounds']=[*lo.round(3).tolist(),*hi.round(3).tolist()]
                r['triangles']=len(faces)
                x0,y0=np.maximum(np.floor(lo[:2]-origin).astype(int),0)
                x1,y1=np.minimum(np.ceil(hi[:2]-origin).astype(int)+1,extent)
                if (hi[:2]<origin).any() or (lo[:2]>origin+extent-1).any():
                    r['status']='outside'
                    continue
                grid=np.full((y1-y0,x1-x0),np.nan,dtype='f4')
                raster(grid,world,origin+[x0,y0],1.)
                r['samples']=int(np.isfinite(grid).sum())
                r['offset']=[int(x0),int(y0)]
                r['status']='measured' if r['samples'] else 'subgrid'
                if r['samples']:
                    hits[r['id']]=grid
                else:
                    # Preserve bounds and audit narrow vertical objects at 1/16 metre.
                    fine=np.full(((y1-y0)*16,(x1-x0)*16),np.nan,dtype='f4')
                    raster(fine,world,origin+[x0,y0],1/16)
                    r['fineSamples']=int(np.isfinite(fine).sum())
                if deck is not None:
                    timber=np.full_like(grid,np.nan)
                    sheet=deck@np.array(r['matrix']).T+r['pivot']
                    if family=='WRCastleBridge01':
                        a,b,c=sheet.transpose(1,0,2)
                        normal=np.cross(b-a,c-a)
                        sheet=sheet[(sheet[:,:,2].max(1)<172)&(abs(normal[:,2])>.85*np.linalg.norm(normal,axis=1))]
                    raster(timber,sheet,origin+[x0,y0],1.)
                    hits[r['id']+'-floor']=timber
            if i%50==0:
                print('Models',i+1,'of',len(groups),'placements sampled',len(hits),flush=True)
                gc.collect()
    np.savez_compressed(dest/'projections.npz',**hits)
    (dest/'inventory.json').write_text(json.dumps(job['items'],separators=(',',':')))

if __name__=='__main__':
    run()
