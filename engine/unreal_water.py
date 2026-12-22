"""Build the visible water in the open Unreal editor.

Run after `python -m engine.water riverwood`. It replaces only the actors in its
own outliner folder, plus the flat placeholder sheets from the terrain step.
"""

from __future__ import annotations

import sys

from engine.adapters.skyrim import ROOT
from engine.schema import load_yaml
from engine.unreal_terrain import LOOK, SAVE, Editor

FOLDER = "L2_Water"

CLEAR = """
here = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().split('.')[0]
if here != level:
    raise RuntimeError(f'Open {level} first. The editor has {here}')
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
gone = 0
for a in actors.get_all_level_actors():
    path = str(a.get_folder_path())
    if path.split('/')[0] == folder or path == 'L1_BaseTerrain/PreviewWater':
        actors.destroy_actor(a)
        gone += 1
gone
"""

# Two overlapping copies of the pattern slide along the flow and cross-fade, so
# the water moves without stretching.
RIPPLES = """
float2 at = P.xy / 100;
float2 move = Flow.xy * Speed * 6;
float life = 3;
float3 sum = 0;
for (int i = 0; i < 2; i++)
{
    float phase = frac(Clock / life + i * 0.5);
    float share = 1 - abs(1 - 2 * phase);
    float2 uv = at - move * life * (phase - 0.5) + i * 7.3;
    float2 a = Waves.SampleGrad(WavesSampler, uv / 9, ddx(at) / 9, ddy(at) / 9).rg * 2 - 1;
    float2 b = Waves.SampleGrad(WavesSampler, uv / 2.3, ddx(at) / 2.3, ddy(at) / 2.3).rg * 2 - 1;
    float c = Spots.SampleGrad(SpotsSampler, uv / 11, ddx(at) / 11, ddy(at) / 11).r;
    float d = Spots.SampleGrad(SpotsSampler, uv / 3.1, ddx(at) / 3.1, ddy(at) / 3.1).r;
    sum += share * float3(a * 0.6 + b * 0.5, c * 0.55 + d * 0.45);
}
return sum;
"""

MATERIAL = """
library = unreal.EditorAssetLibrary
edit = unreal.MaterialEditingLibrary
if library.does_asset_exist(path):
    m = unreal.load_asset(path)
    edit.delete_all_material_expressions(m)
else:
    where, name = path.rsplit('/', 1)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, where, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_OPAQUE)
m.set_editor_property('tangent_space_normal', False)
P = unreal.MaterialProperty
def node(kind, x, y, **values):
    e = edit.create_material_expression(m, getattr(unreal, 'MaterialExpression' + kind), x, y)
    for k, v in values.items():
        e.set_editor_property(k, v)
    return e
def link(a, b, pin='', out=''):
    if not edit.connect_material_expressions(a, out, b, pin):
        raise RuntimeError(f'Could not connect {a.get_name()} {out} to {b.get_name()} {pin}')
def end(a, slot, out=''):
    if not edit.connect_material_property(a, out, slot):
        raise RuntimeError(f'Could not connect {a.get_name()} to {slot}')
def number(name, x, y):
    return node('ScalarParameter', x, y, parameter_name=name, default_value=numbers[name])
def custom(code, pins, kind, x, y):
    e = node('Custom', x, y, code=code, output_type=kind)
    rows = []
    for p in pins:
        i = unreal.CustomInput()
        i.set_editor_property('input_name', p)
        rows.append(i)
    e.set_editor_property('inputs', rows)
    return e
F1, F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
colour = node('VertexColor', -1500, 200)
place, clock = node('WorldPosition', -1500, -300), node('Time', -1500, -200)
flow = node('TextureCoordinate', -1500, -100, coordinate_index=1)
waves = node('TextureObjectParameter', -1500, 0, parameter_name='Waves', texture=unreal.load_asset(textures['waves']), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
spots = node('TextureObjectParameter', -1500, 100, parameter_name='Spots', texture=unreal.load_asset(textures['spots']), sampler_type=getattr(unreal.MaterialSamplerType, 'SAMPLERTYPE_' + textures['spots_type']))
rip = custom(ripples, ['P', 'Flow', 'Speed', 'Clock', 'Waves', 'Spots'], F3, -1000, -100)
for a, pin, out in ((place, 'P', ''), (flow, 'Flow', ''), (colour, 'Speed', 'G'), (clock, 'Clock', ''), (waves, 'Waves', ''), (spots, 'Spots', '')):
    link(a, rip, pin, out)
foam = custom('float edge = 1 - Foam; return saturate(smoothstep(edge * 0.9, edge * 0.9 + 0.35, R.z + Foam * 0.25) * smoothstep(0.12, 0.4, Foam)) * Amount;', ['R', 'Foam', 'Amount'], F1, -600, 100)
link(rip, foam, 'R')
link(colour, foam, 'Foam', 'R')
link(number('FoamAmount', -900, 300), foam, 'Amount')
normal = custom('return normalize(N + float3(R.xy * Strength * (0.35 + 1.6 * Speed), 0));', ['N', 'R', 'Speed', 'Strength'], F3, -600, -200)
link(node('VertexNormalWS', -900, -300), normal, 'N')
link(rip, normal, 'R')
link(colour, normal, 'Speed', 'G')
link(number('RippleStrength', -900, -200), normal, 'Strength')
end(normal, P.MP_NORMAL)
tint = custom('return lerp(float3(0.01, 0.015, 0.015), float3(0.80, 0.84, 0.86) * (0.45 + 0.9 * R.z), Foam);', ['Foam', 'R'], F3, -300, 0)
link(foam, tint, 'Foam')
link(rip, tint, 'R')
end(tint, P.MP_BASE_COLOR)
rough = custom('return lerp(Clear, 0.65, Foam);', ['Foam', 'Clear'], F1, -300, 150)
link(foam, rough, 'Foam')
link(number('Roughness', -600, 250), rough, 'Clear')
end(rough, P.MP_ROUGHNESS)
end(foam, P.MP_OPACITY)
water = node('SingleLayerWaterMaterialOutput', 0, 400)
for pin, name, y in (('ScatteringCoefficients', 'Scatter', 400), ('AbsorptionCoefficients', 'Absorb', 550)):
    v = node('VectorParameter', -600, y, parameter_name=name, default_value=unreal.LinearColor(*[c / 100 for c in per_metre[name]], 1))
    link(v, water, pin)
edit.recompile_material(m)
library.save_loaded_asset(m)
[str(x) for x in edit.get_material_property_input_node(m, P.MP_NORMAL).get_editor_property('inputs')][:1]
"""

MESH = """
import numpy as np
def read(key, kind, width):
    return np.fromfile(f'{files}/{name}_{key}.bin', kind).reshape(-1, width)
xyz, tri = read('xyz', '<f4', 3).astype(float), read('tri', '<i4', 3)
flow, colour = read('flow', '<f4', 2).astype(float), read('colour', '<f4', 3).astype(float)
a, b, c = (xyz[tri[:, k]] for k in range(3))
face = np.cross(b - a, c - a)
face *= np.sign(face[:, 2:3])
normal = np.zeros_like(xyz)
for k in range(3):
    np.add.at(normal, tri[:, k], face)
normal /= np.linalg.norm(normal, axis=1, keepdims=True)
centre = np.array([*xyz[:, :2].mean(0).round(), 0])
buf = unreal.GeometryScriptSimpleMeshBuffers()
buf.set_editor_property('vertices', [unreal.Vector(*v) for v in (xyz - centre).tolist()])
buf.set_editor_property('normals', [unreal.Vector(*v) for v in normal.tolist()])
buf.set_editor_property('uv0', [unreal.Vector2D(v[0] / 1000, v[1] / 1000) for v in xyz.tolist()])
buf.set_editor_property('uv1', [unreal.Vector2D(*v) for v in flow.tolist()])
buf.set_editor_property('vertex_colors', [unreal.LinearColor(*v, 1) for v in colour.tolist()])
buf.set_editor_property('triangles', [unreal.IntVector(*v) for v in tri.tolist()])
shape = unreal.DynamicMesh()
unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(shape, buf, 0)
library = unreal.EditorAssetLibrary
path = f'{folder_path}/SM_RW_Water_{name}'
if library.does_asset_exist(path):
    asset = unreal.load_asset(path)
    options = unreal.GeometryScriptCopyMeshToAssetOptions()
    options.set_editor_property('enable_recompute_normals', False)
    options.set_editor_property('enable_recompute_tangents', False)
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(shape, asset, options, unreal.GeometryScriptMeshWriteLOD())
else:
    options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.set_editor_property('enable_recompute_normals', False)
    options.set_editor_property('enable_recompute_tangents', False)
    options.set_editor_property('enable_collision', False)
    unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(shape, path, options)
    asset = unreal.load_asset(path)
asset.set_material(0, unreal.load_asset(material))
library.save_loaded_asset(asset)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
m = actors.spawn_actor_from_object(asset, unreal.Vector(*centre.tolist()))
m.static_mesh_component.set_editor_property('cast_shadow', False)
m.set_actor_enable_collision(False)
m.set_actor_label('RW_Water_' + name)
m.set_folder_path(folder)
o, e = m.get_actor_bounds(False)
[asset.get_num_triangles(0), [round(v) for v in (o - e).to_tuple()], [round(v) for v in (o + e).to_tuple()]]
"""

CAMERA = """
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for name, v in views.items():
    eye, aim = (unreal.Vector(*[100 * q for q in v[k]]) for k in ('eye_m', 'aim_m'))
    a = actors.spawn_actor_from_class(unreal.CameraActor, eye, unreal.MathLibrary.find_look_at_rotation(eye, aim))
    a.set_actor_label('RW_Look_' + name)
    a.set_folder_path(folder)
    a.camera_component.set_editor_property('field_of_view', v['view_deg'])
    a.camera_component.set_editor_property('constrain_aspect_ratio', True)
len(views)
"""


def run(city):
    spec = load_yaml(ROOT / "cities" / city / "city.yaml")
    cfg, land = spec["water_surface"]["unreal"], spec["terrain"]["landscape"]["unreal"]
    files = (ROOT / "pipeline" / "cities" / city / "water").as_posix()
    editor = Editor()
    print("replaced", editor.python(CLEAR, level=land["level"], folder=FOLDER))
    editor.python(MATERIAL, path=cfg["material"], textures=cfg["textures"], numbers=cfg["numbers"], per_metre=cfg["per_metre"], ripples=RIPPLES)
    for name in ("pools", "falls", "distant"):
        print(name, editor.python(MESH, files=files, name=name, folder=FOLDER, folder_path=cfg["meshes"], material=cfg["material"]))
    editor.python(CAMERA, folder=FOLDER, views=cfg["looks"])
    print("unsaved", editor.python(SAVE))


def look(city, name):
    """Ask the editor for one lit frame. It writes the file shortly after."""
    file = (ROOT / "pipeline" / "cities" / city / "water" / f"L2_{name}.png").as_posix()
    Editor().python(LOOK.replace("'RW_LookCamera'", f"'RW_Look_{name}'"), file=file)
    return file


if __name__ == "__main__":
    if len(sys.argv) > 2:
        print(look(sys.argv[1], sys.argv[2]))
    else:
        run(sys.argv[1])
