"""Check summit profiles against measured orthographic sections, without saving meshes."""
from pathlib import Path
import json,sys
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from height_grid import raster

art=Path(__file__).resolve().parents[1]/'pipeline/set/art'
out=art/'reach'
def extract(ob):
    m=ob.data
    p=np.empty((len(m.vertices),3),dtype=np.float32)
    m.vertices.foreach_get('co',p.ravel())
    m.calc_loop_triangles()
    ids=np.empty((len(m.loop_triangles),3),dtype=np.int32)
    m.loop_triangles.foreach_get('vertices',ids.ravel())
    p=(p-[618,584,0])@np.array([[1,1,0],[-1,1,0],[0,0,2**.5]])/2**.5
    return p[ids]

def profile(tris,key):
    # Same projection and fixed measurement interval for both designs.
    front=key=='front'
    origin=-150 if front else -90
    grid=np.full((940,1200),np.nan,'f4')
    raster(grid,tris[:,:,[0,2,1] if front else [1,2,0]],[origin,155],.25)
    def upper(mask):
        return 155+.25*(939-np.argmax(mask[::-1],axis=0))
    with np.load(out/'sections.npz') as m:
        ref=np.isfinite(m[key])
    x=origin+np.arange(1200)*.25
    valid=(abs(x)<=75) if front else ((x>=-65)&(x<=194))
    return round(float(np.mean(np.abs(upper(ref)[valid]-upper(np.isfinite(grid))[valid]))),2)

def inspect(tag):
    bpy.ops.wm.open_mainfile(filepath=str(art/('Whiterun-'+tag+'.blend')))
    assert not any(lib.is_missing for lib in bpy.data.libraries)
    if tag=='Weather02':
        images=[im for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.library]
        assert len(images)>=18 and all(im.packed_file for im in images)
        assert '07 | Crags and waterline' in bpy.data.collections
        print('Packed textures',len(images))
        for k,transform in cameras.items():
            ob=bpy.data.objects[k]
            assert np.allclose(transform,[*ob.location,*ob.rotation_euler,ob.data.lens])
        assert (art/'Reach02-floors.json').read_bytes()==(art/'Weather02-floors.json').read_bytes()
        print('Compared camera poses and focal lengths',len(cameras))
    if tag=='Wide01':
        names=['I03 • Dragonsreach and H04 • ribbed bridge','Dragonsreach | screens and galleries','Gate galleries and high terraces']
        objs=[bpy.data.objects[name] for name in names]
    else:
        objs=list(bpy.data.collections['06 | Dragonsreach'].objects)
        assert 'Dragonsreach | screens and galleries' not in bpy.data.objects
        assert bpy.context.scene.camera.name=='PORTRAIT'
        assert all(x.name in bpy.data.objects for x in objs)
    t=np.concatenate([extract(o) for o in objs])
    c=t.mean(1)
    t=t[(abs(c[:,0])<90)&(c[:,1]>-84)&(c[:,1]<265)]
    return {k:profile(t,k) for k in ('front','side')}

tag=sys.argv[-1]
if tag=='Weather02':
    bpy.ops.wm.open_mainfile(filepath=str(art/'Whiterun-Reach02.blend'))
    cameras={o.name:[*o.location,*o.rotation_euler,o.data.lens] for o in bpy.context.scene.objects if o.type=='CAMERA'}
    assert 'PORTRAIT' in cameras and 'RIBS' in cameras
stats={t:inspect(t) for t in ('Wide01',tag)}
print(stats,flush=True)
assert (art/'Wide01-floors.json').read_bytes()==(art/(tag+'-floors.json')).read_bytes()
(out/(tag+'-profiles.json')).write_text(json.dumps(stats,indent=2))
for key in ('front','side'):assert stats[tag][key]<stats['Wide01'][key]
