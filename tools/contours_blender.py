"""Local planning terrain only. Run with Blender --background --factory-startup."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector, Matrix

root=Path(__file__).resolve().parents[1]/'pipeline'
folder=root/'survey/recognition'
file=root/'urban/Whiterun-Contours.blend'
data=json.loads((folder/'study.json').read_text())
factor=data['factor']
cameras=json.loads((folder/'cameras.json').read_text())
with np.load(folder/'surface.npz') as src:
    before=src['before']
    after=src['after']
    mask=src['area']
rows,cols=mask.shape
index=np.arange(rows*cols,dtype='i4').reshape(rows,cols)
a,b,c,d=[x.ravel() for x in (index[:-1,:-1],index[:-1,1:],index[1:,:-1],index[1:,1:])]
tri=np.concatenate([np.stack(f,axis=1) for f in ((a,b,d),(a,d,c))])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
mesh=bpy.data.meshes.new('Survey relief • east and south')
mesh.vertices.add(rows*cols)
mesh.vertices.foreach_set('co',before.ravel())
mesh.loops.add(tri.size)
mesh.loops.foreach_set('vertex_index',tri.ravel())
mesh.polygons.add(len(tri))
mesh.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype='i4'))
mesh.update(calc_edges=True)
obj=bpy.data.objects.new('Whiterun • terrain only',mesh)
scene.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
obj.shape_key_add(name='Survey')
key=obj.shape_key_add(name='South and east')
key.data.foreach_set('co',after.ravel())
key.value=1.
obj.active_shape_key_index=1
obj['Guide']='Shape key South and east. Set 0 for survey or 1 for proposal. Protected ridge in ochre. No buildings or water meshes.'
obj['Assumed entrance height in m']=2.10
for name,color in [('Landscape',(.38,.40,.24)),('East',(.13,.44,.39)),('South',(.22,.54,.46)),('Historic centre',(.85,.55,.23))]:
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mesh.materials.append(mat)
mesh.polygons.foreach_set('material_index',np.tile(mask[:-1,:-1].ravel(),2).astype('i4'))
mesh.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
for n,which in [('Fixed land',np.all(before==after,axis=2)),('East study',mask==1),('South study',mask==2)]:
    group=obj.vertex_groups.new(name=n)
    group.add(index[which].tolist(),1,'REPLACE')
collection=bpy.data.collections.new('Survey cameras • reference positions only')
scene.collection.children.link(collection)
for cam in cameras:
    lens=bpy.data.cameras.new(cam['name'])
    lens.lens=cam['focal']*36/864
    lens.clip_end=1500
    ob=bpy.data.objects.new(cam['name'],lens)
    collection.objects.link(ob)
    ob.matrix_world=Matrix(np.array(cam['matrix'])@np.diag([1,-1,-1])).to_4x4()
    ob.location=Vector(cam['eye'])*factor
scene.render.resolution_x=1728
scene.render.resolution_y=972
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.shading.cavity_type='BOTH'
        space.region_3d.view_distance=465
        space.region_3d.view_location=(139,25,12)
        space.region_3d.view_rotation=Vector((.35,.8,-.78)).to_track_quat('-Z','Y')
        space.region_3d.view_perspective='ORTHO'
    if area.type=='PROPERTIES':
        area.spaces.active.context='DATA'
obj.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(file))
loaded=bpy.data.objects['Whiterun • terrain only']
assert len(loaded.data.polygons)==len(tri) and len(bpy.context.scene.objects)==7
assert len(loaded.data.shape_keys.key_blocks)==2
for i,reference in enumerate([before,after]):
    block=loaded.data.shape_keys.key_blocks[i]
    points=np.empty(reference.size,dtype='f4')
    block.data.foreach_get('co',points)
    assert np.array_equal(points,reference.ravel())
print('Verified terrain keys,',len(tri),'faces and six camera positions.')
