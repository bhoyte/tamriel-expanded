"""Export a static, painted gate and matching camera references from the animated Blender scene."""
from pathlib import Path
import bpy
import json
out = Path(__file__).resolve().parent / "out"
sc = bpy.context.scene
sc.frame_set(193)
bpy.ops.object.select_all(action='DESELECT')
for ob in sc.objects:
    if ob.type=='MESH':
        ob.select_set(True)
        ob.data.materials.clear()
        ob.data.color_attributes.active_color = ob.data.color_attributes["Paint"]
bpy.ops.export_scene.fbx(filepath=str(out/"Gate.fbx"),use_selection=True,object_types={'MESH'},
    bake_anim=False, axis_forward='-Y', axis_up='Z',colors_type='SRGB',use_triangles=True,
    apply_unit_scale=True, use_custom_props=False, mesh_smooth_type='FACE')
data=[]
for frame in (1,192,193,432,433,720):
    sc.frame_set(frame)
    c=sc.camera
    data.append(dict(frame=frame,xyz=list(c.location),direction=list(-c.matrix_world.col[2].xyz),
                     fov=c.data.angle_x*180/3.14159265359))
(out/"cameras.json").write_text(json.dumps(data,indent=2))
