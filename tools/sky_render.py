"""Batch local Cycles stills. No updates to the artist file."""
import bpy,sys
from pathlib import Path
import json
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root=Path(bpy.data.filepath).parent
s=bpy.context.scene
assert not any(l.is_missing for l in bpy.data.libraries)
if 'Reference WR-01' in s.collection.children:
    s.view_layers[0].layer_collection.children['Reference WR-01'].exclude=True
tree=next(o for o in s.objects if 'spring crown' in o.name)
assert max(abs(u-v) for u,v in zip(tree.dimensions,(118.3,123.6,80.58)))<.01
assert abs(min(v.co.z for v in tree.data.vertices)-98.7)<.01
print('Mature tree',list(tree.dimensions),'base',min(v.co.z for v in tree.data.vertices),flush=True)
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:d.use=(d.type=='OPTIX')
    if any(d.use for d in prefs.devices):s.cycles.device='GPU'
except Exception as e:print(e)
s.render.resolution_x=int(args[1]);s.render.resolution_y=round(int(args[1])*9/16)
s.cycles.samples=int(args[2])
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.render.use_persistent_data=True
for mark in list(s.timeline_markers):s.timeline_markers.remove(mark)
for key in args[3:]:
    s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.split(' ')[0]==key)
    if key in ('PORTRAIT','QUARTER','ASCENT','RIBS','CITY','WATERSTAIR'):
        s.render.resolution_x=round(int(args[1])*9/16)
        s.render.resolution_y=int(args[1])
    else:
        s.render.resolution_x=int(args[1])
        s.render.resolution_y=round(int(args[1])*9/16)
    s.render.filepath=str(root/(args[0]+'-'+key+'.png'))
    bpy.ops.render.render(write_still=True)
