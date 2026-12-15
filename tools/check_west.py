"""Ray checks of the assembled Blender set. No geometry is exported."""
from pathlib import Path
import bpy,json,numpy as np
from mathutils import Vector
root=Path(bpy.data.filepath).parent
tag=Path(bpy.data.filepath).stem.split('-')[1]
west=root/'west'
s=bpy.context.scene
assert tag.startswith('West')
assert all(not l.is_missing for l in bpy.data.libraries)
assert len([im for im in bpy.data.images if im.packed_file])>=20
assert np.allclose(next(o for o in s.objects if 'spring crown' in o.name).dimensions,[118.3,123.6,80.58],atol=.01)
assert all(n in s.objects for n in ('CIRCUIT','EXTERIOR','PLATE','THRESHOLD','CROSSING'))
assert s.view_layers[0].layer_collection.children['Reference WR-01'].exclude
line=np.load(west/'measure.npz')['line']
dg=bpy.context.evaluated_depsgraph_get()
def cast(x,y,z):
    ok,p,n,i,ob,t=s.ray_cast(dg,(x,y,z),(0,0,-1),distance=200)
    return (round(p.z,2),ob.name) if ok else (-200,'missing')
hits=[]
for j in range(0,len(line)-8,4):
    x,y,z=line[j]
    if j<100:continue
    hit,ob=cast(x,y,z+4.5)
    hits.append([j/4,round(float(x),2),round(float(y),2),round(float(z),2),hit,ob])
decks=[cast(-9,224,32),cast(115.6,259,55),cast(115.6,259,44),cast(-9,224,24),cast(180,142,69)]
print('Deck and water hits',decks,flush=True)
miss=[r for r in hits if abs(r[4]-r[3])>1]
print('Outliers',len(miss),'of',len(hits),miss[::max(1,len(miss)//15)],flush=True)
(west/(tag+'-section.json')).write_text(json.dumps(dict(hits=hits,outliers=miss,vertical=decks),indent=1))
assert abs(decks[0][0]-28.05)<.4 and abs(decks[1][0]-49.05)<.1
assert all('two reaches' in r[1] for r in decks[2:4])
assert abs(decks[-1][0]-66)<.4

assert not miss, "Road height discrepancy over one survey unit"
