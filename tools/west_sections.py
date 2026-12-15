"""Private elevation checks. Run with Blender's bundled python and local readers."""
from market_mesh import ROOT,TOOLS,model,BSAArchive,raster,TemporaryDirectory,Path,json,np
import sys

def sections(data):
    rows=json.loads((ROOT/'pipeline/survey/city/inventory.json').read_text())
    lookup={}
    for path in sorted(data.glob('Skyrim - Meshes*.bsa')):
        lib=BSAArchive(path)
        lookup.update({k.as_posix().lower():(lib,k) for k in lib.files})
    with TemporaryDirectory(dir=TOOLS,prefix='west-') as folder:
        result={}
        for suffix,key,axes,x,z,w,h in [
          ('42516','south',[0,2,1],-60,10,145,55),
          ('424E7','end',[1,2,0],184,28,115,63),
          ('424E7','span',[0,2,1],55,30,125,65),
          ('5D2B9','gate',[1,2,0],96,60,90,60)]:
            r=next(r for r in rows if r['id'].endswith(suffix))
            lib,k=lookup[r['model']]
            f=Path(folder)/'section.nif'
            f.write_bytes(lib.get_file_stream(k).read())
            t=np.concatenate(list(model(f,r)))[:,:,axes].copy()
            if key=='span':
                t=t[t[:,:,2].mean(1)<252]
            else:
                t[:,:,2]*=-1
            grid=np.full((h*4,w*4),np.nan,np.float32)
            raster(grid,t,[x,z],.25)
            result[key]=grid
            result[key+'_origin']=np.array([x,z])
        out=ROOT/'pipeline/set/art/west'
        out.mkdir(exist_ok=True)
        np.savez_compressed(out/'sections.npz',**result)

if __name__=='__main__':sections(Path(sys.argv[1]))
