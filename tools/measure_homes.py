"""Read the main house boxes from the local Blender scene without saving it."""
import bpy
import json
import numpy as np
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=root/'pipeline'/'urban'
out.mkdir(exist_ok=True)
zones=json.loads((root/'state'/'city_manifest.json').read_text())['proposed_plan']['zones']
plots=np.array(json.loads((root/'pipeline/survey/plots.json').read_text())['plots'])
boxes=[]
for district,zone in enumerate(zones[1:],1):
    obj=bpy.context.scene.objects['Homes | '+zone['name']]
    vertices=np.array([tuple(p.co) for p in obj.data.vertices])
    # whiterun_scene.dwelling emits an eight-vertex, five-metre foundation,
    # followed by an eight-vertex wall box. Verify both against their parent plot.
    delta=vertices[4:]-vertices[:-4]
    ix=np.flatnonzero(np.max(abs(delta-[0,0,5]),axis=1)<.0002)
    first=ix[np.r_[True,np.diff(ix)!=1]]
    lots=plots[plots[:,0]==district]
    assert len(first)==len(lots) and len(ix)==4*len(first)
    for start,(_,x,y,angle,g,w,d) in zip(first,lots):
        base=vertices[start:start+8]
        box=vertices[start+8:start+16]
        assert np.allclose(box[4:,:2],box[:4,:2])
        a=np.radians(angle)
        along=np.array([np.cos(a),np.sin(a)])
        normal=np.array([-along[1],along[0]])
        delta=box[:4,:2].mean(0)-[x,y]
        width=(box[1,:2]-box[0,:2])@along
        depth=(box[2,:2]-box[0,:2])@normal
        assert 0<width<w and 0<depth<d
        assert abs(delta@along)<.001 and abs(delta@normal+depth/2-d/2+1.25)<.001
        assert np.allclose(box[:4,:2].mean(0),base[:4,:2].mean(0))
        boxes.append([district, *box[:4,:2].mean(0),angle,width,depth,box[4,2]-box[0,2]])
np.save(out/'houses.npy',np.array(boxes))
print('Verified',len(boxes),'main wall boxes against plots.')
