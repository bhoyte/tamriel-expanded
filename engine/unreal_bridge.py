"""Build the stone bridge and road culvert in the open Unreal editor.

Run after the terrain and water steps: `python -m engine.unreal_bridge riverwood`,
then the same command with a camera name for a lit frame.
"""

from __future__ import annotations

import sys

import numpy as np

from engine import bridge as br
from engine import hydrology as hy
from engine.adapters.skyrim import ROOT

from engine.site import Site
from engine.unreal_terrain import LOOK, SAVE, Editor
from engine.unreal_water import CAMERA, CLEAR

FOLDER = "L3_Bridge"

# Vertex colour: R is each stone's shade, G and B vary its hue and roughness.
MATERIAL = """
library = unreal.EditorAssetLibrary
edit = unreal.MaterialEditingLibrary
if library.does_asset_exist(path):
    m = unreal.load_asset(path)
    edit.delete_all_material_expressions(m)
else:
    where, name = path.rsplit('/', 1)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, where, unreal.Material, unreal.MaterialFactoryNew())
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
uv = node('TextureCoordinate', -1400, 0, u_tiling=0.45, v_tiling=0.45)
tex = {}
for k, (name, y) in enumerate((('colour', -200), ('normal', 100), ('packed', 400))):
    t = unreal.load_asset(textures[name])
    kind = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if name == 'normal' else (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    if name == 'packed' and t.get_editor_property('compression_settings') == unreal.TextureCompressionSettings.TC_MASKS:
        kind = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    tex[name] = node('TextureSample', -1100, y, texture=t, sampler_type=kind)
    link(uv, tex[name], 'UVs')
shade, place, up = node('VertexColor', -1100, 700), node('WorldPosition', -1100, 850), node('VertexNormalWS', -1100, 950)
wet = custom('return saturate((60 - P.z) / 50 + (N1.x - 0.5) * 0.6);', ['P', 'N1'], F1, -800, 800)
link(place, wet, 'P'); link(tex['colour'], wet, 'N1', 'RGB')
moss = custom('float patchy = frac(sin(dot(floor(P.xy / 35), float2(12.9, 78.2))) * 43758.5); float g = saturate(U.z * 0.75 + saturate((160 - P.z) / 260) * 0.6 - 0.35); return saturate(g * (0.4 + S.g) - (1 - C.r * 2.2) * 0.5) * Moss;', ['P', 'U', 'S', 'C', 'Moss'], F1, -800, 950)
amount = node('ScalarParameter', -1100, 1050, parameter_name='Moss', default_value=numbers['Moss'])
for a, pin, out in ((place, 'P', ''), (up, 'U', ''), (shade, 'S', ''), (tex['colour'], 'C', 'RGB'), (amount, 'Moss', '')):
    link(a, moss, pin, out)
bright = node('ScalarParameter', -1100, -350, parameter_name='Brightness', default_value=numbers['Brightness'])
tint = custom('float3 warm = lerp(float3(0.92, 0.97, 1.04), float3(1.10, 1.0, 0.86), B); float3 c = C * Bright * warm * lerp(0.55, 1.45, S); c = lerp(c, float3(0.055, 0.07, 0.025) * (0.6 + 2 * C.g), M); return c * lerp(1, 0.45, W);', ['C', 'Bright', 'S', 'B', 'M', 'W'], F3, -400, -200)
for a, pin, out in ((tex['colour'], 'C', 'RGB'), (bright, 'Bright', ''), (shade, 'S', 'R'), (shade, 'B', 'B'), (moss, 'M', ''), (wet, 'W', '')):
    link(a, tint, pin, out)
end(tint, P.MP_BASE_COLOR)
end(tex['normal'], P.MP_NORMAL, 'RGB')
rough = custom('return lerp(clamp(R.g, 0.6, 1), 0.25, W * 0.8);', ['R', 'W'], F1, -400, 400)
link(tex['packed'], rough, 'R', 'RGB'); link(wet, rough, 'W')
end(rough, P.MP_ROUGHNESS)
end(tex['packed'], P.MP_AMBIENT_OCCLUSION, 'R')
edit.recompile_material(m)
library.save_loaded_asset(m)
m.get_name()
"""

MESH = """
import numpy as np
def read(key, kind, width):
    return np.fromfile(f'{files}/{name}_{key}.bin', kind).reshape(-1, width)
xyz, normal, tri = read('xyz', '<f4', 3), read('normal', '<f4', 3), read('tri', '<i4', 3)
uv, tint = read('uv', '<f4', 2), read('tint', '<f4', 3)
buf = unreal.GeometryScriptSimpleMeshBuffers()
buf.set_editor_property('vertices', [unreal.Vector(*v) for v in xyz.tolist()])
buf.set_editor_property('normals', [unreal.Vector(*v) for v in normal.tolist()])
buf.set_editor_property('uv0', [unreal.Vector2D(*v) for v in uv.tolist()])
buf.set_editor_property('vertex_colors', [unreal.LinearColor(*v, 1) for v in tint.tolist()])
buf.set_editor_property('triangles', [unreal.IntVector(*v) for v in tri.tolist()])
shape = unreal.DynamicMesh()
unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(shape, buf, 0)
library = unreal.EditorAssetLibrary
path = f'{folder_path}/SM_RW_{name}'
fresh = not library.does_asset_exist(path)
options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions() if fresh else unreal.GeometryScriptCopyMeshToAssetOptions()
options.set_editor_property('enable_recompute_normals', False)
options.set_editor_property('enable_recompute_tangents', True)
if fresh:
    options.set_editor_property('enable_collision', False)
    unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(shape, path, options)
    asset = unreal.load_asset(path)
else:
    asset = unreal.load_asset(path)
    unreal.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(shape, asset, options, unreal.GeometryScriptMeshWriteLOD())
asset.set_material(0, unreal.load_asset(material))
library.save_loaded_asset(asset)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
m = actors.spawn_actor_from_object(asset, unreal.Vector(*centre))
m.set_actor_label('RW_' + name)
m.set_folder_path(folder)
o, e = m.get_actor_bounds(False)
[asset.get_num_triangles(0), [round(v / 100, 1) for v in (o - e).to_tuple()], [round(v / 100, 1) for v in (o + e).to_tuple()]]
"""


def turned(mesh, centre, axis):
    """Bridge coordinates to metres east and north."""
    side = np.array([-axis[1], axis[0]])
    out = dict(mesh)
    for key in ("xyz", "normal"):
        v = mesh[key]
        flat = v[:, :1] * axis + v[:, 1:2] * side
        out[key] = np.column_stack([flat + (centre if key == "xyz" else 0), v[:, 2]])
    return out


def write(folder, name, mesh):
    """Save one mesh for Unreal: y points south and lengths are centimetres."""
    flip = np.array([1, -1, 1])
    at = np.append((mesh["xyz"][:, :2].mean(0)).round(), 0)
    folder.mkdir(exist_ok=True)
    data = dict(xyz=(mesh["xyz"] - at) * flip * 100, normal=mesh["normal"] * flip, uv=mesh["uv"], tint=mesh["tint"], tri=mesh["tri"])
    for key, a in data.items():
        np.asarray(a).astype("<i4" if key == "tri" else "<f4").tofile(folder / f"{name}_{key}.bin")
    return (at * flip * 100).tolist()


def shapes(site):
    """Every bridge and culvert mesh in metres east and north."""
    s = hy.Survey(site.spec, site.folder / "base")
    ref = s.refs[s.cal["bridge"]]
    axis = np.asarray(hy.axes(ref)[1], float)
    centre = np.asarray(hy.xy(ref)) * s.factor
    cfg = site.spec["hydrology"]["bridge"]

    def ground(x, y):
        x, y = np.asarray(x, float)[..., None], np.asarray(y, float)[..., None]
        return site.ground(centre + x * axis + y * np.array([-axis[1], axis[0]]))

    main = br.build(cfg, ground)
    ends = br.Stones(7)
    br.wings(ends, cfg, ground)
    drain = br.culvert(site.spec["crossing"]["culvert"], site.ground)
    return dict(Bridge=turned(main.mesh(), centre, axis), BridgeWings=turned(ends.mesh(), centre, axis), Culvert=drain.mesh())


def run(city):
    site = Site(city)
    cfg, land = site.spec["crossing"]["unreal"], site.spec["terrain"]["landscape"]["unreal"]
    meshes = site.spec["water_surface"]["unreal"]["meshes"]
    editor = Editor()
    print("replaced", editor.python(CLEAR, level=land["level"], folder=FOLDER))
    print(editor.python(MATERIAL, path=cfg["material"], textures=cfg["textures"], numbers=cfg["numbers"]))
    folder = site.folder / "crossing"
    for name, mesh in shapes(site).items():
        at = write(folder, name, mesh)
        print(name, editor.python(MESH, files=folder.as_posix(), name=name, folder=FOLDER, folder_path=meshes, material=cfg["material"], centre=at))
    editor.python(CAMERA, folder=FOLDER, views=site.spec["crossing"]["looks"])
    print("unsaved", editor.python(SAVE))


def look(city, name):
    """Ask the editor for one lit frame. It writes the file shortly after."""
    file = (ROOT / "pipeline" / "cities" / city / "crossing" / f"L3_{name}.png").as_posix()
    Editor().python(LOOK.replace("'RW_LookCamera'", f"'RW_Look_{name}'"), file=file)
    return file


if __name__ == "__main__":
    print(look(sys.argv[1], sys.argv[2])) if len(sys.argv) > 2 else run(sys.argv[1])
