"""In a disposable UE project, create and validate a native, tagged placement level.
This is the property envelope layer. Use the GLB for the designed geometry.
"""

from pathlib import Path
import json, math
import unreal as ue

folder = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
assert folder.name == "WhiterunTerraces" and folder.parent.name == "whiterun-terrain"
D = json.loads((folder.parent / "city.json").read_text(encoding="utf8"))
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
path = "/Game/City/WhiterunLots"
if ue.EditorAssetLibrary.does_asset_exist(path):
    raise RuntimeError("Preserving existing level. Use a fresh review folder.")
assert levels.new_level(path)
cube = ue.load_asset("/Engine/BasicShapes/Cube.Cube")
largest = 0
for b in D["buildings"]:
    w, d, h = b["w"], b["d"], b["eaves"]
    x, y, z = b["ue_cm"]
    a = actors.spawn_actor_from_class(
        ue.StaticMeshActor, ue.Vector(x, y, z + h * 50), ue.Rotator(roll=0, pitch=0, yaw=b["ue_yaw"])
    )
    a.static_mesh_component.set_static_mesh(cube)
    a.set_actor_scale3d(ue.Vector(w, d, h))
    a.set_actor_label(b["id"] + " " + b["title"])
    a.set_folder_path("Properties/" + b["ward"])
    a.set_editor_property(
        "tags", [ue.Name(b["id"]), ue.Name("Use_" + b["use"]), ue.Name("Node_" + str(b["node"]))]
    )
    # Door is local +Y after reflecting north to south. Confirm the engine agrees.
    door = a.get_actor_transform().transform_location(ue.Vector(0, 50, -50))
    largest = max(
        largest,
        math.dist((door.x, door.y, door.z), [v * k for v, k in zip(b["entrance"], [100, -100, 100])]),
    )
assert largest < 1, largest
assert levels.save_current_level()
(folder.parent / "ue_check.json").write_text(
    json.dumps(
        dict(
            version=ue.SystemLibrary.get_engine_version(),
            level=path,
            actors=len(D["buildings"]),
            maxDoorErrorCm=largest,
        ),
        indent=2,
    )
)
