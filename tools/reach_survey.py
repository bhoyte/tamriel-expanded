"""Local elevation checks in the coordinate frame of the high bridge."""
from market_mesh import BSAArchive,TOOLS,ROOT,model,raster,TemporaryDirectory,Path,json,np
import sys

out=ROOT/'pipeline/set/art/reach'
out.mkdir(exist_ok=True)
rows=json.loads((ROOT/'pipeline/survey/city/inventory.json').read_text())
lookup={}
for path in sorted(Path(sys.argv[1]).glob('Skyrim - Meshes*.bsa')):
    lib=BSAArchive(path)
    lookup.update({k.as_posix().lower():(lib,k) for k in lib.files})
planes={k:np.full((940,1200),np.nan,np.float32) for k in ['front','side','roof']}
with TemporaryDirectory(dir=TOOLS,prefix='elevation-') as folder:
    for r in rows:
        if r['world']!='WhiterunWorld' or not r['name'].startswith('WRCastle') or r['bounds'][1]<470:continue
        lib,k=lookup[r['model']]
        f=Path(folder)/'local.nif'
        f.write_bytes(lib.get_file_stream(k).read())
        t=np.concatenate(list(model(f,r)))
        # Rotate around doorway. Across, along and above the bridge.
        p=(t-[618,584,0])@np.array([[1,1,0],[-1,1,0],[0,0,2**.5]])/2**.5
        print(r['name'],p.min((0,1)).round(1),p.max((0,1)).round(1))
        for key,order,sign,org in [('front',[0,2,1],-1,[-150,155]),('side',[1,2,0],1,[-90,155]),('roof',[1,0,2],1,[-90,-117.5])]:
            q=p[:,:,order].copy()
            q[:,:,2]*=sign
            raster(planes[key],q,org,.25)
np.savez_compressed(out/'sections.npz',**planes)
