"""Build the Layer 1 landscape in the open Unreal editor, through its local MCP server.

Run after `python -m engine.terrain riverwood`. It works in its own level and
replaces only the actors it made, which sit in the outliner folder named below.
"""

from __future__ import annotations

import json
import sys
import urllib.request

from engine.adapters.skyrim import ROOT

URL = "http://localhost:8000/mcp"
SCRIPTING = "editor_toolset.toolsets.python_scripting.PythonScriptingTools"
FOLDER = "L1_BaseTerrain"


class Editor:
    def __init__(self, timeout=110):
        self.session, self.count, self.timeout = None, 0, timeout
        hello = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "local-client", "version": "1"}}
        self.call("initialize", hello)
        self.post({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def post(self, message):
        head = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session:
            head["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(URL, json.dumps(message).encode(), head)
        with urllib.request.urlopen(request, timeout=self.timeout) as reply:
            self.session = reply.headers.get("Mcp-Session-Id") or self.session
            if "event-stream" in (reply.headers.get("Content-Type") or ""):
                for line in reply:
                    if line.startswith(b"data:"):
                        data = json.loads(line[5:])
                        if data.get("id") == message.get("id"):
                            return data
                return None
            body = reply.read()
            return json.loads(body) if body.strip() else None

    def call(self, method, params):
        self.count += 1
        data = self.post({"jsonrpc": "2.0", "id": self.count, "method": method, "params": params})
        if "error" in data:
            raise RuntimeError(data["error"])
        return data["result"]

    def tool(self, toolset, name, **arguments):
        """Content blocks of a toolset call. Raises if the editor reports an error."""
        result = self.call("tools/call", {"name": "call_tool", "arguments": {"toolset_name": toolset, "tool_name": name, "arguments": arguments}})
        if result.get("isError"):
            raise RuntimeError(result["content"][0].get("text", "")[:3000])
        return result["content"]

    def python(self, code, **values):
        """Run a script in the editor. Keyword values become its variables."""
        head = f"import json\nglobals().update(json.loads({json.dumps(json.dumps(values))}))\n"
        content = self.tool(SCRIPTING, "execute_python", script={"content": head + code, "language": "Python"})
        text = json.loads(content[0]["text"]).get("returnValue")
        try:
            return json.loads(text)
        except (TypeError, ValueError):
            return text


OPEN = """
maps = unreal.EditorAssetLibrary
dirty = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
here = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().split('.')[0]
if here != level:
    if dirty:
        raise RuntimeError(f'Unsaved levels are open: {dirty}')
    done = levels.load_level(level) if maps.does_asset_exist(level) else levels.new_level(level)
    if not done:
        raise RuntimeError('Could not open the level')
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lands = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
for a in actors.get_all_level_actors():
    if str(a.get_folder_path()).split('/')[0] == folder and not isinstance(a, unreal.Landscape):
        actors.destroy_actor(a)
for a in list(lands.get_landscapes()):
    if str(a.get_folder_path()).split('/')[0] == folder:
        lands.delete_landscape(a)
len(actors.get_all_level_actors())
"""

LAND = """
lands = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem)
stuff = unreal.load_asset(material)
a = lands.create_landscape(unreal.Vector(*centre), unreal.Rotator(0, 0, 0), unreal.Vector(*scale), unreal.IntPoint(*components), 1, 63, stuff)
a.set_actor_label(label)
a.set_folder_path(folder)
lands.import_heightmap_from_file(a, 'Layer', files + '/' + height)
await asyncio.sleep(0)
for name, path in paints.items():
    a.set_target_layer_info(name, unreal.load_asset(infos + name + '_LayerInfo'))
    lands.import_weightmap_from_file(a, 'Layer', name, files + '/' + path)
    await asyncio.sleep(0)
origin, extent = a.get_actor_bounds(False)
[str(lands.get_landscape_resolution(a)), origin.to_tuple(), extent.to_tuple()]
"""

MATERIAL = """
library = unreal.EditorAssetLibrary
if library.does_asset_exist(copy):
    own = unreal.load_asset(copy)
else:
    path, name = copy.rsplit('/', 1)
    own = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
edit = unreal.MaterialEditingLibrary
edit.set_material_instance_parent(own, unreal.load_asset(parent))
for name, value in colours.items():
    edit.set_material_instance_vector_parameter_value(own, name, unreal.LinearColor(*value))
for name, value in numbers.items():
    edit.set_material_instance_scalar_parameter_value(own, name, value)
edit.update_material_instance(own)
library.save_loaded_asset(own)
"""

SKY = """
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
sky = actors.spawn_actor_from_object(unreal.load_asset(blueprint), unreal.Vector(0, 0, 0))
sky.set_actor_label('RW_Sky')
sky.set_folder_path(folder)
report = {}
for name, value in settings.items():
    try:
        sky.set_editor_property(name, value)
        report[name] = str(sky.get_editor_property(name))
    except Exception as error:
        report[name] = 'failed: ' + str(error)[:200]
report
"""

WATER = """
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
plane = unreal.load_asset('/Engine/BasicShapes/Plane')
stuff = unreal.load_asset(material)
for x, y, level in cells:
    a = actors.spawn_actor_from_object(plane, unreal.Vector((x + size / 2) * 100, (y + size / 2) * 100, level * 100))
    a.set_actor_scale3d(unreal.Vector(size, size, 1))
    a.static_mesh_component.set_material(0, stuff)
    a.static_mesh_component.set_editor_property('cast_shadow', False)
    a.set_actor_enable_collision(False)
    a.set_actor_label('RW_PreviewWater')
    a.set_folder_path(folder + '/PreviewWater')
len(cells)
"""

CAMERA = """
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eye, aim = unreal.Vector(*eye), unreal.Vector(*aim)
a = actors.spawn_actor_from_class(unreal.CameraActor, eye, unreal.MathLibrary.find_look_at_rotation(eye, aim))
a.set_actor_label('RW_LookCamera')
a.set_folder_path(folder)
a.camera_component.set_editor_property('field_of_view', view_deg)
a.camera_component.set_editor_property('constrain_aspect_ratio', True)
"""

LOOK = """
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
(a,) = [x for x in actors.get_all_level_actors() if x.get_actor_label() == 'RW_LookCamera']
unreal.AutomationLibrary.take_high_res_screenshot(1920, 1080, file, a)
"""

SAVE = """
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
[p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
"""


def run(city, parts=("land", "far", "sky", "water")):
    from engine.schema import load_yaml

    spec = load_yaml(ROOT / "cities" / city / "city.yaml")
    cfg = spec["terrain"]["landscape"]["unreal"]
    files = (ROOT / "pipeline" / "cities" / city / "landscape").as_posix()
    plan = json.loads(open(files + "/report.json", encoding="utf-8").read())
    editor = Editor()
    print("actors kept", editor.python(OPEN, level=cfg["level"], folder=FOLDER))
    print("material", editor.python(MATERIAL, copy=cfg["material_copy"], parent=cfg["material"], colours=cfg["material_colours"], numbers=cfg["material_numbers"]))
    editor.python(MATERIAL, copy=cfg["water_copy"], parent=cfg["preview_water"], colours={}, numbers=cfg["water_settings"])
    main, far = plan["main"], plan["far"]
    quads = main["vertices"] - 1
    shared = dict(files=files, folder=FOLDER, material=cfg["material_copy"], infos=cfg["layer_infos"])
    if "land" in parts:
        print("main", editor.python(LAND, **shared,
            label="RW_Landscape", height="height.png", components=[quads // 63] * 2,
            centre=[100 * (main["west_m"] + main["size_m"] / 2), 100 * (main["north_m"] + main["size_m"] / 2), 100 * main["centre_z_m"]],
            scale=[100 * main["size_m"] / quads] * 2 + [main["scale_z"]],
            paints={k: k + ".png" for k in ("Grass", "ground", "Mud", "Rock")}))
    if "far" in parts:
        print("backdrop", editor.python(LAND, **shared,
            label="RW_Backdrop", height="far_height.png", components=far["components"],
            centre=[100 * (far["west_m"] + far["size_m"][0] / 2), 100 * (far["north_m"] + far["size_m"][1] / 2), 100 * far["centre_z_m"]],
            scale=[100 * v for v in far["quad_m"]] + [far["scale_z"]],
            paints={"Grass": "far_Grass.png", "Rock": "far_Rock.png"}))
    if "water" in parts:
        print("water", editor.python(WATER, folder=FOLDER, material=cfg["water_copy"], size=plan["water"]["size_m"], cells=plan["water"]["cells"]))
    if "sky" in parts:
        print("sky", editor.python(SKY, folder=FOLDER, blueprint=cfg["sky"], settings=cfg["sky_settings"]))
    look = cfg["look"]
    editor.python(CAMERA, folder=FOLDER, eye=[100 * v for v in look["eye_m"]], aim=[100 * v for v in look["aim_m"]], view_deg=look["view_deg"])
    print("unsaved", editor.python(SAVE))
    editor.python(LOOK, file=files + "/L1_look.png")
    print("frame requested", files + "/L1_look.png")


if __name__ == "__main__":
    run(sys.argv[1])
