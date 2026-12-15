"""Run with UnrealEditor-Cmd -run=pythonscript on the GateStudy project."""
import json
from pathlib import Path
import unreal as u

out = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent / "out"
assets = u.EditorAssetLibrary
base = "/Game/Gate"
level = base+"/Market"
if assets.does_asset_exist(level):
    raise RuntimeError("Market exists. Preserve any edits and use another project for a rebuild.")
tools = u.AssetToolsHelpers.get_asset_tools()
task = u.AssetImportTask()
task.filename = str(out/"Gate.fbx")
task.destination_path = base
task.automated = True
task.replace_existing = True
task.save = True
options = u.FbxImportUI()
options.set_editor_property("automated_import_should_detect_type", False)
options.set_editor_property("mesh_type_to_import", u.FBXImportType.FBXIT_STATIC_MESH)
options.import_as_skeletal = False
options.import_materials = False
options.import_textures = False
opts = options.static_mesh_import_data
for key,value in dict(combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False,
                      vertex_color_import_option=u.VertexColorImportOption.REPLACE).items():
    opts.set_editor_property(key,value)
task.options = options
tools.import_asset_tasks([task])
meshes = [m for m in task.get_objects() if isinstance(m,u.StaticMesh)]
if len(meshes)!=1:
    raise RuntimeError("Expected a single combined mesh. Found "+str(len(meshes)))
mesh = meshes[0]
u.log("GATE_BOUNDS "+str(mesh.get_bounds()))
mat = assets.load_asset(base+"/M_Paint") if assets.does_asset_exist(base+"/M_Paint") else tools.create_asset(
    "M_Paint",base,u.Material,u.MaterialFactoryNew())
me = u.MaterialEditingLibrary
me.delete_all_material_expressions(mat)
node = me.create_material_expression(mat,u.MaterialExpressionVertexColor,-320,0)
me.connect_material_property(node,"",u.MaterialProperty.MP_BASE_COLOR)
mat.set_editor_property("two_sided",True)
# The editor compiles this graph on first rendered load. This commandlet uses NullRHI.
assets.save_loaded_asset(mat)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
if not world:
    raise RuntimeError("No editor world")
gate = actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,0))
gate.static_mesh_component.set_static_mesh(mesh)
gate.set_actor_label("Market blockout")
gate.static_mesh_component.set_material(0,mat)
for cls,rot in [(u.DirectionalLight,u.Rotator(0,-34,-27)),(u.SkyAtmosphere,u.Rotator()),(u.SkyLight,u.Rotator()),(u.ExponentialHeightFog,u.Rotator())]:
    obj = actors.spawn_actor_from_class(cls,u.Vector(0,0,1000),rot)
    if cls in (u.DirectionalLight,u.SkyLight):
        obj.get_component_by_class(u.LightComponentBase).set_mobility(u.ComponentMobility.MOVABLE)
for ref in json.loads((out/"cameras.json").read_text()):
    x,y,z = ref["xyz"]
    a,b,c = ref["direction"]
    p = u.Vector(100*x,-100*y,100*z)
    rot = u.MathLibrary.make_rot_from_x(u.Vector(a,-b,c))
    cam = actors.spawn_actor_from_class(u.CameraActor,p,rot)
    cam.set_actor_label("Frame %03d"%ref["frame"])
    cam.get_component_by_class(u.CameraComponent).set_field_of_view(ref["fov"])
if not u.EditorLoadingAndSavingUtils.save_map(world,level):
    raise RuntimeError("Map save failed")
u.log("MARKET_BUILT")
