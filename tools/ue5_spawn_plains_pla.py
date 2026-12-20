"""Build a fresh local Plains review in UE 5.9. Run via build_plains_review.ps1."""

import json
import math
import os
from pathlib import Path
import sys
import unreal as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plains_placements import ROOT, OUT, SPEC, placements, read, require

project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
require(project == ROOT / "pipeline/unreal/Whiterun", "Wrong project")
revision = os.getenv("WR_PLAINS_REVISION", "R01")
require(revision.isalnum(), "Invalid revision")
base = "/Game/WR_Plains/" + revision
level_path = base + "/PlainsReview"
assets = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
edit = u.MaterialEditingLibrary
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
designs, rows = placements()
register = read(OUT / "placements.json")
checks = read(OUT / "trims/checks.json")
for key, row in rows.items():
    require(
        all(register["rows"][key][k] == v for k, v in row.items()), "Restage " + key
    )
rows = register["rows"]
mpc_path = "/Game/Frostscape/WorldSettings/MPC_Season"
mpc = u.load_asset(mpc_path)
require(
    mpc and "WinterAmount" in map(str, mpc.get_scalar_parameter_names()),
    "Frostscape season parameter",
)
log_path = OUT / (revision + ".json")
report = dict(level=level_path, meshes={}, actors={}, recipes={}, issues=[])


def record(stage):
    report["stage"] = stage
    log_path.write_text(json.dumps(report, indent=2), encoding="utf8")
    u.log("PLAINS " + stage)


def save(obj):
    require(assets.save_loaded_asset(obj, False), "Save failed " + obj.get_name())


def make(name, cls, factory):
    dest = base + "/Palette"
    require(not assets.does_asset_exist(dest + "/" + name), "Existing " + name)
    obj = tools.create_asset(name, dest, cls, factory)
    require(obj, "Failed to create " + name)
    return obj


def palette():
    mat = make("M_WR_Season", u.Material, u.MaterialFactoryNew())

    def node(cls, x, y, **props):
        obj = edit.create_material_expression(mat, cls, x, y)
        for k, v in props.items():
            obj.set_editor_property(k, v)
        return obj

    def connect(a, b, pin, out=""):
        require(edit.connect_material_expressions(a, out, b, pin), pin)

    tint = node(
        u.MaterialExpressionVectorParameter,
        -900,
        0,
        parameter_name="Tint",
        default_value=u.LinearColor(0.24, 0.2, 0.15, 1),
    )
    winter = node(
        u.MaterialExpressionCollectionParameter,
        -950,
        390,
        collection=mpc,
        parameter_name="WinterAmount",
    )
    # Restrict snow to upward-facing surfaces.
    normal = node(u.MaterialExpressionPixelNormalWS, -950, 630)
    mask = node(
        u.MaterialExpressionComponentMask, -700, 630, r=False, g=False, b=True, a=False
    )
    connect(normal, mask, "")
    up = node(u.MaterialExpressionSaturate, -500, 630)
    connect(mask, up, "")
    amount = node(u.MaterialExpressionMultiply, -330, 420)
    connect(winter, amount, "A")
    connect(up, amount, "B")
    snow = node(
        u.MaterialExpressionConstant3Vector,
        -520,
        175,
        constant=u.LinearColor(0.77, 0.83, 0.9, 1),
    )
    mix = node(u.MaterialExpressionLinearInterpolate, -130, 0)
    connect(tint, mix, "A")
    connect(snow, mix, "B")
    connect(amount, mix, "Alpha")
    require(
        edit.connect_material_property(mix, "", u.MaterialProperty.MP_BASE_COLOR),
        "base color",
    )
    # Compile on first rendered load. NullRHI only serializes the graph.
    save(mat)
    colors = {
        m["id"][6:]: m["hex_preview"] for m in read(SPEC)["whiterun_material_overrides"]
    }
    colors.update(
        ForgedIron="#373c42",
        AgedBronze="#b07a40",
        Woad="#325474",
        Heartwood="#493423",
        CutStone="#585c58",
        Ground="#87816c",
    )
    colors.update(
        {
            i["quadrant"].replace("-", ""): i["tint"]
            for i in rows.values()
            if "tint" in i
        }
    )
    result = {}
    for key, rgb in colors.items():
        mi = make(
            "MI_WR_" + key,
            u.MaterialInstanceConstant,
            u.MaterialInstanceConstantFactoryNew(),
        )
        edit.set_material_instance_parent(mi, mat)
        rgb = [(int(rgb[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
        require(
            edit.set_material_instance_vector_parameter_value(
                mi, "Tint", u.LinearColor(*rgb, 1)
            ),
            key,
        )
        save(mi)
        result[key] = mi
    return result


def xyz(v):
    return [v.x, v.y, v.z]


def import_mesh(path, dims=None):
    dest = base + "/Meshes"
    task = u.AssetImportTask()
    task.filename = str(path)
    task.destination_path = dest
    task.destination_name = path.stem
    task.automated = True
    task.replace_existing = False
    task.save = False
    options = u.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    options.import_mesh = True
    options.import_materials = options.import_textures = options.import_animations = (
        False
    )
    data = options.static_mesh_import_data
    data.combine_meshes = True
    data.build_nanite = True
    data.auto_generate_collision = False
    data.generate_lightmap_u_vs = False
    data.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task.options = options
    tools.import_asset_tasks([task])
    (mesh,) = [m for m in task.get_objects() if isinstance(m, u.StaticMesh)]
    require(mesh.get_name() == path.stem, mesh.get_name())
    bounds = mesh.get_bounding_box()
    size = xyz(bounds.max - bounds.min)
    log = dict(
        size_cm=size,
        min_cm=xyz(bounds.min),
        slots=[str(m.material_slot_name) for m in mesh.static_materials],
    )
    report["meshes"][path.stem] = log
    nanite = mesh.get_editor_property("nanite_settings")
    if not nanite.enabled:
        nanite.enabled = True
        mesh.set_editor_property("nanite_settings", nanite)
    log["nanite"] = mesh.get_editor_property("nanite_settings").enabled
    record("Import " + path.stem)
    if dims:
        require(max(abs(s - d * 100) for s, d in zip(size, dims)) < 0.2, str(log))
    else:
        require(
            abs(bounds.min.x) < 0.1
            and abs(bounds.max.y) < 0.1
            and abs(size[0] - 62400) < 0.1
            and abs(size[1] - 48000) < 0.1,
            "Terrain axes " + str(log),
        )
    for j, slot in enumerate(log["slots"]):
        key = slot.split(".")[0]
        if key == "GoldShingle":
            key = "GoldShingle_Hero"
        require(key in materials, "Unknown imported material " + key)
        mesh.set_material(j, materials[key])
    save(mesh)
    return mesh


def stage():
    global materials
    require(not assets.does_directory_exist(base), "Choose a fresh review revision")
    record("Preparing")
    materials = palette()
    for item in checks:
        import_mesh(OUT / "trims" / (item["id"] + ".fbx"), item["dimensions_m"])
    import_mesh(OUT / "SM_WR_PlainsGround.fbx")
    record("Staged")


def load(path):
    obj = u.load_asset(path)
    require(obj, "Missing " + path)
    return obj


def spawn(cls, position=(0, 0, 0), yaw=0):
    actor = actors.spawn_actor_from_class(cls, u.Vector(*position), u.Rotator(yaw=yaw))
    require(actor, "Cannot spawn " + str(cls))
    return actor


def material_key(slot, tier):
    name = slot.lower()
    if "roof" in name or "shingle" in name:
        return "NordicCedarRoof" if tier == 1 else "GoldShingle_Hero"
    if any(p in name for p in ("fabric", "cloth", "flag", "tent", "awning")):
        return "Cloth_Palette"
    if any(p in name for p in ("wall", "brick", "stone")):
        return "TundraGranite"
    if any(p in name for p in ("wood", "plank", "timber")):
        return "SilverOak"


def piece(spec, tier, cloth="Cloth_Palette"):
    path = spec["asset"]
    trim = path.startswith("TRIM_")
    mesh = load(base + "/Meshes/" + path if trim else path)
    require(isinstance(mesh, u.StaticMesh), path)
    b = mesh.get_bounding_box()
    x, y, z = [v * 100 for v in spec["center"]]
    w, d, h = [v * 100 for v in spec["dims"]]
    angle = spec["yaw"]
    if angle % 180:
        w, d = d, w
    size = xyz(b.max - b.min)
    # Some stock surfaces are single planes.
    scale = [
        target / source if source > 0.01 else 1
        for target, source in zip((w, d, h), size)
    ]
    center = (b.max + b.min) * 0.5
    cx, cy = center.x * scale[0], center.y * scale[1]
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    actor = spawn(
        u.StaticMeshActor,
        (x - cx * c + cy * s, y - cx * s - cy * c, z - b.min.z * scale[2]),
        angle,
    )
    comp = actor.static_mesh_component
    require(comp.set_static_mesh(mesh), path)
    actor.set_actor_scale3d(u.Vector(*scale))
    if not trim:
        for index, slot in enumerate(mesh.static_materials):
            name = str(slot.material_slot_name)
            if slot.material_interface:
                name += " " + slot.material_interface.get_name()
            key = spec["finish"] or material_key(name, tier)
            if key == "Cloth_Palette":
                key = cloth
            if key:
                comp.set_material(index, materials[key])
    return actor


def components(actor):
    return actor.get_components_by_class(u.StaticMeshComponent)


def audit(actor):
    return sum(
        c.get_instance_count() if isinstance(c, u.InstancedStaticMeshComponent) else 1
        for c in components(actor)
        if c.static_mesh
    )


def styles():
    return {
        s.split("/")[-1].split(".")[0][6:]: load(s)
        for s in assets.list_assets(base + "/Palette")
        if "/MI_WR_" in s
    }


def pack():
    from plains_kit import recipe

    global materials, report
    report = read(log_path)
    require(report["stage"] == "Staged", "Use a freshly staged package")
    require(not assets.does_asset_exist(level_path), "Review already exists")
    report.update(level=level_path, variants={}, actors={})
    materials = styles()
    require(levels.new_level(level_path), level_path)
    world = editor.get_editor_world()
    subsystem = u.get_world_subsystem(world, u.LevelInstanceSubsystem)
    classes = {}
    # Packed components are reconstructed at load, so cloth must be set in the source.
    (stall,) = [a for a in designs.values() if a["shape"] == "stall"]
    variants = {
        q: dict(stall, pla_name=stall["pla_name"] + "_" + q)
        for q in ("QNE", "QNW", "QSE", "QSW")
    }
    for key, a in {**designs, **variants}.items():
        source = base + "/Kits/" + a["pla_name"]
        parts = recipe(a)
        record("Packing " + key)
        group = [
            piece(spec, a["tier"], key if key in variants else "Cloth_Palette")
            for spec in parts
        ]
        packed = subsystem.create_level_instance_from_actors(
            group,
            source,
            u.LevelInstanceCreationType.PACKED_LEVEL_ACTOR,
            u.LevelInstancePivotType.WORLD_ORIGIN,
        )
        require(isinstance(packed, u.PackedLevelActor), "Native packing failed " + key)
        cls = packed.get_class()
        report["variants" if key in variants else "recipes"][key] = dict(
            source=source,
            blueprint=cls.get_path_name(),
            part_count=len(parts),
            packed=audit(packed),
        )
        record("Packed " + key)
        require(
            cls.get_path_name().startswith(base + "/") and audit(packed) == len(parts),
            "Packing mismatch " + key,
        )
        classes[key] = cls
        require(actors.destroy_actor(packed), key)
    require(assets.save_directory(base + "/Kits", False, True), "Save kits")
    place(classes)


def place(classes):
    ground = spawn(u.StaticMeshActor, register["origin_cm"])
    ground.static_mesh_component.set_static_mesh(
        load(base + "/Meshes/SM_WR_PlainsGround")
    )
    ground.static_mesh_component.set_material(0, materials["Ground"])
    ground.set_actor_label("L3 | Plains graded ground")
    ground.set_folder_path("Site")
    for key, item in rows.items():
        design = item["design"]
        a = designs[design]
        pos = item["ue5_cm"][:2] + [item["ground_cm"]]
        klass = item["quadrant"].replace("-", "") if "quadrant" in item else design
        actor = spawn(classes[klass], pos, item["yaw"])
        scale = [s / d for s, d in zip(item["dims_m"], a["dims_m"])]
        actor.set_actor_scale3d(u.Vector(*scale))
        actor.set_actor_label(key + " | " + item["name"])
        flag = item["corner_range_cm"] > 50
        actor.set_folder_path(
            "Plains/"
            + item["district"]
            + ("/Foundation review" if flag else "/" + a["group"].replace("/", "-"))
        )
        tags = [key, design, "L4_Z_cm_" + str(item["ue5_cm"][2])]
        if flag:
            tags.append("FoundationReview")
        actor.set_editor_property("tags", [u.Name(t) for t in tags])
        report["actors"][key] = dict(
            position=pos, yaw=item["yaw"], scale=scale, parts=audit(actor)
        )
        require(audit(actor) == report["recipes"][design]["part_count"], key)
    sun = spawn(u.DirectionalLight, (52000, 13000, 31000))
    sun.set_actor_rotation(u.Rotator(pitch=-36, yaw=152), False)
    sun.light_component.set_mobility(u.ComponentMobility.MOVABLE)
    sun.light_component.set_intensity(4.5)
    sun.set_actor_label("Afternoon | Plains")
    sky = spawn(u.SkyLight, (50000, 16000, 24400))
    sky.light_component.set_mobility(u.ComponentMobility.MOVABLE)
    spawn(u.SkyAtmosphere)
    for name, position, target in [
        ("Plains overview", (35400, -33200, 53000), (46300, 13800, 7400)),
        ("Market", (53300, 13900, 10600), (57260, 17220, 7850)),
        ("Gate", (15900, 16944, 8860), (22224, 16944, 8350)),
    ]:
        camera = spawn(u.CameraActor, position)
        camera.set_actor_label(name)
        camera.set_actor_rotation(
            u.MathLibrary.find_look_at_rotation(u.Vector(*position), u.Vector(*target)),
            False,
        )
    require(levels.save_current_level(), level_path)
    record("Saved")


def verify():
    global report
    report = read(log_path)
    require(report["stage"] in ("Saved", "Verified"), "No saved build")
    require(levels.load_level(level_path), level_path)
    found = {}
    palette_used = set()
    packs = set()
    cloth = 0
    for actor in actors.get_all_level_actors():
        if isinstance(actor, u.PackedLevelActor):
            tags = [str(t) for t in actor.get_editor_property("tags")]
            key = tags[0]
            require(key in rows and key not in found, key)
            data = report["actors"][key]
            require(
                math.dist(xyz(actor.get_actor_location()), data["position"]) < 0.1, key
            )
            require(
                math.dist(xyz(actor.get_actor_scale3d()), data["scale"]) < 0.001, key
            )
            require(
                abs(math.remainder(actor.get_actor_rotation().yaw - data["yaw"], 360))
                < 0.01,
                key,
            )
            require(audit(actor) == data["parts"] > 0, key)
            kit = (
                report["variants"][rows[key]["quadrant"].replace("-", "")]
                if "quadrant" in rows[key]
                else report["recipes"][rows[key]["design"]]
            )
            require(actor.get_class().get_path_name() == kit["blueprint"], key)
            materials_here = set()
            for comp in components(actor):
                path = comp.static_mesh.get_path_name()
                if path.startswith("/Game/") and not path.startswith(base + "/"):
                    packs.add(path.split("/")[2])
                for index in range(comp.get_num_materials()):
                    mat = comp.get_material(index)
                    if mat and mat.get_path_name().startswith(base + "/Palette/"):
                        materials_here.add(mat.get_name())
            palette_used.update(materials_here)
            if "quadrant" in rows[key]:
                require(
                    "MI_WR_" + rows[key]["quadrant"].replace("-", "") in materials_here,
                    "Awning " + key,
                )
                cloth += 1
            found[key] = audit(actor)
    require(found.keys() == rows.keys(), "Missing instances")
    for data in {**report["recipes"], **report["variants"]}.values():
        require(assets.does_asset_exist(data["source"]), data["source"])
        require(
            assets.load_blueprint_class(data["blueprint"].split(".")[0]),
            data["blueprint"],
        )
    require(len(packs) == 9 and cloth == 36, "Review source packs and awnings")
    require(
        all(m["id"] in palette_used for m in read(SPEC)["whiterun_material_overrides"]),
        str(palette_used),
    )
    report.update(
        packs=sorted(packs), verified_awnings=cloth, palette=sorted(palette_used)
    )
    for name in report["meshes"]:
        require(
            load(base + "/Meshes/" + name)
            .get_editor_property("nanite_settings")
            .enabled,
            name,
        )
    from plains_season import PRESETS, set_season

    for season in PRESETS:
        set_season(season)
    report.update(
        instances=len(found), pieces=sum(found.values()), season_controls=list(PRESETS)
    )
    record("Verified")


if __name__ == "__main__":
    mode = os.getenv("WR_PLAINS_MODE", "stage")
    if mode == "stage":
        stage()
    elif mode == "pack":
        pack()
    elif mode == "verify":
        verify()
