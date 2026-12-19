"""Headless Blender 5.3.1 Whole-Building 3D Studio Card Renderer for Whiterun Asset Dictionary.

Reads `state/asset_dictionary.json` and renders every single one of the 33 reusable
Whiterun building archetypes whole in 3D at true W x D x H meters onto a circular
cobblestone studio turntable plinth with:
  - Strict 3-tier Whiterun palette (MI_WR_TundraGranite, MI_WR_SilverOak,
    MI_WR_NordicCedarRoof for quiet Tier-1 vs MI_WR_GoldShingle_Hero for Tier-2/3)
  - Steep ~50-deg Nordic pitched roofs, dragon-prow bargeboard finials, Belethor/Arcadia
    4-dormer caps, stone fire party-walls, ridge-height jitter, chimneys, arcades,
    glowing forge hearths, spoked overshot waterwheels, geothermal wash-basins,
    dyed-cloth tenter-frames, striped market stall, & Great Conduit-Well
  - 1.8 m cyan-white human scale silhouette right beside every front doorway
  - Auto-framed 3/4 isometric studio camera + warm key / cool sky fill lighting

Usage (headless Blender 5.3.1):
  blender -b --python tools/render_asset_dictionary_blender.py
  blender -b --python tools/render_asset_dictionary_blender.py -- --only HERO_10_BelethorsGoods
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
DICT_PATH = ROOT / "state" / "asset_dictionary.json"
OUT_DIR = ROOT / "pipeline" / "urban" / "asset-dictionary-cards"


def parse_args() -> tuple[str | None, int, int]:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    only = None
    w, h = 800, 520
    i = 0
    while i < len(argv):
        if argv[i] == "--only" and i + 1 < len(argv):
            only = argv[i + 1]
            i += 2
        elif argv[i] == "--size" and i + 1 < len(argv):
            parts = argv[i + 1].lower().split("x")
            w, h = int(parts[0]), int(parts[1])
            i += 2
        else:
            i += 1
    return only, w, h


def hex_rgba(h: str, a: float = 1.0) -> tuple[float, float, float, float]:
    h = h.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    # sRGB to linear approximation for crisp EEVEE color fidelity
    lin = [pow(v, 2.2) for v in vals]
    return (lin[0], lin[1], lin[2], a)


def make_mat(name: str, hex_col: str, rough: float = 0.78, metal: float = 0.0, emit_hex: str | None = None, emit_strength: float = 0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = hex_rgba(hex_col)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emit_hex and emit_strength > 0:
            bsdf.inputs["Emission Color"].default_value = hex_rgba(emit_hex)
            bsdf.inputs["Emission Strength"].default_value = emit_strength
    return m


def build_palette() -> dict[str, bpy.types.Material]:
    return {
        "stone":      make_mat("MI_WR_TundraGranite",   "#6d726c", rough=0.88),
        "stone_dark": make_mat("MI_WR_GraniteDark",     "#4c514c", rough=0.92),
        "plaster":    make_mat("MI_WR_LimePlaster",     "#b8b09e", rough=0.84),
        "timber":     make_mat("MI_WR_SilverOak",       "#624f3c", rough=0.80),
        "timber_dk":  make_mat("MI_WR_OakDark",         "#3f3226", rough=0.85),
        "roof_cedar": make_mat("MI_WR_NordicCedarRoof", "#4b4946", rough=0.82),
        "roof_gold":  make_mat("MI_WR_GoldShingle_Hero","#c49a3a", rough=0.68),
        "roof_moss":  make_mat("MI_WR_CivicSlate",      "#59666e", rough=0.76),
        "iron":       make_mat("MI_WR_HammeredIron",    "#26292e", rough=0.45, metal=0.85),
        "bronze":     make_mat("MI_WR_Bronze",          "#b8823c", rough=0.35, metal=0.88),
        "gold":       make_mat("MI_WR_GoldBanner",      "#d1a23b", rough=0.65),
        "blue":       make_mat("MI_WR_WoadBlue",        "#2f6fa3", rough=0.70),
        "red":        make_mat("MI_WR_MadderRed",       "#8a343b", rough=0.72),
        "green":      make_mat("MI_WR_PineGreen",       "#3d6e4c", rough=0.74),
        "window":     make_mat("MI_WR_WindowGlow",      "#ffcf7a", rough=0.3, emit_hex="#ffba55", emit_strength=2.2),
        "water":      make_mat("MI_WR_GeothermalWater", "#2db6d6", rough=0.14, emit_hex="#239ab8", emit_strength=0.6),
        "forge_glow": make_mat("MI_WR_ForgeFire",       "#ff6e1f", rough=0.4, emit_hex="#ff5a14", emit_strength=6.5),
        "plinth":     make_mat("MI_Studio_CobblePlinth","#323a42", rough=0.92),
        "plinth_rim": make_mat("MI_Studio_Rim",         "#4d5863", rough=0.82),
        "leaf_gold":  make_mat("MI_WR_BirchGold",       "#d9a42e", rough=0.75),
        "leaf_rowan": make_mat("MI_WR_RowanGreen",      "#4a6b42", rough=0.78),
        "human":      make_mat("MI_Scale_Human",        "#7ef4ff", rough=0.35, emit_hex="#4ee3f5", emit_strength=1.4),
    }


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_mesh_obj(name: str, bm: bmesh.types.BMesh, mat, loc=(0, 0, 0), rot=(0, 0, 0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_box(name: str, sx: float, sy: float, sz: float, loc: tuple[float, float, float], mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
    return add_mesh_obj(name, bm, mat, loc=loc, rot=rot)


def add_cyl(name: str, radius: float, height: float, segs: int, loc: tuple[float, float, float], mat, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height)
    return add_mesh_obj(name, bm, mat, loc=loc, rot=rot)


def add_gable_roof(name: str, sx: float, sy: float, roof_h: float, base_z: float, cx: float, cy: float, mat, overhang: float = 0.55):
    """Creates a crisp Nordic triangular prism roof spanning X (length) with gable ends at -X/+X."""
    hx = sx * 0.5 + overhang
    hy = sy * 0.5 + overhang
    bm = bmesh.new()
    v0 = bm.verts.new((-hx, -hy, 0.0))
    v1 = bm.verts.new(( hx, -hy, 0.0))
    v2 = bm.verts.new(( hx,  hy, 0.0))
    v3 = bm.verts.new((-hx,  hy, 0.0))
    v4 = bm.verts.new((-hx,  0.0, roof_h))
    v5 = bm.verts.new(( hx,  0.0, roof_h))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v4, v5))
    bm.faces.new((v3, v0, v4))
    bm.faces.new((v1, v2, v5))
    bm.faces.new((v3, v2, v1, v0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add_mesh_obj(name, bm, mat, loc=(cx, cy, base_z))


def add_gable_roof_y(name: str, sx: float, sy: float, roof_h: float, base_z: float, cx: float, cy: float, mat, overhang: float = 0.45):
    """Creates a gable roof whose ridge runs along Y (cross-gable dormer / N-S block)."""
    hx = sx * 0.5 + overhang
    hy = sy * 0.5 + overhang
    bm = bmesh.new()
    v0 = bm.verts.new((-hx, -hy, 0.0))
    v1 = bm.verts.new(( hx, -hy, 0.0))
    v2 = bm.verts.new(( hx,  hy, 0.0))
    v3 = bm.verts.new((-hx,  hy, 0.0))
    v4 = bm.verts.new((0.0, -hy, roof_h))
    v5 = bm.verts.new((0.0,  hy, roof_h))
    bm.faces.new((v0, v4, v5, v3))
    bm.faces.new((v1, v2, v5, v4))
    bm.faces.new((v0, v1, v4))
    bm.faces.new((v2, v3, v5))
    bm.faces.new((v3, v2, v1, v0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add_mesh_obj(name, bm, mat, loc=(cx, cy, base_z))


def add_dragon_prow(x: float, y: float, z: float, dir_x: float, mat):
    """Carved flared Nordic dragon-head bargeboard finial."""
    add_box("ProwStem", 0.35, 0.25, 1.5, (x + dir_x * 0.25, y, z + 0.55), mat, rot=(0, math.radians(dir_x * 28), 0))
    add_box("ProwHead", 0.85, 0.28, 0.38, (x + dir_x * 0.72, y, z + 1.18), mat, rot=(0, math.radians(dir_x * -14), 0))


def add_chimney(cx: float, cy: float, base_z: float, h: float, pal, size: float = 1.05):
    add_box("Chimney", size, size, h, (cx, cy, base_z + h * 0.5), pal["stone_dark"])
    add_box("ChimCap", size + 0.28, size + 0.28, 0.28, (cx, cy, base_z + h + 0.14), pal["stone"])


def add_windows(sx: float, sy: float, z_lvl: float, face_y: float, count: int, pal, win_w: float = 0.85, win_h: float = 1.15):
    if count <= 0:
        return
    span = sx * 0.72
    step = span / max(1, count - 1) if count > 1 else 0
    for i in range(count):
        wx = (-span * 0.5 + i * step) if count > 1 else 0.0
        add_box("WinFrame", win_w + 0.22, 0.16, win_h + 0.22, (wx, face_y, z_lvl), pal["timber_dk"])
        add_box("WinPane", win_w, 0.20, win_h, (wx, face_y + (0.02 if face_y > 0 else -0.02), z_lvl), pal["window"])


def add_door(dx: float, dy: float, base_z: float, pal, w: float = 1.25, h: float = 2.2):
    add_box("DoorFrame", w + 0.32, 0.24, h + 0.22, (dx, dy, base_z + h * 0.5), pal["timber_dk"])
    add_box("DoorLeaf", w, 0.28, h, (dx, dy - 0.02, base_z + h * 0.5), pal["timber"])
    add_box("DoorStoop", w + 0.75, 0.95, 0.24, (dx, dy - 0.48, base_z + 0.12), pal["stone"])


def add_sign_bracket(x: float, y: float, z: float, pal, plate_mat=None):
    add_box("SignArm", 0.12, 1.15, 0.12, (x, y - 0.55, z), pal["iron"])
    add_box("SignPlate", 0.08, 0.75, 0.72, (x, y - 0.85, z - 0.48), plate_mat or pal["gold"])


def add_banner(x: float, y: float, z: float, w: float, h: float, mat, pal):
    add_box("BanPole", w + 0.25, 0.12, 0.12, (x, y, z), pal["timber_dk"])
    add_box("BanCloth", w, 0.08, h, (x, y, z - h * 0.5), mat)


def add_human_scale(x: float, y: float, pal):
    """Stylized 1.80 m glowing cyan-white human silhouette for instant true-scale legibility."""
    add_cyl("HumanLegs", 0.22, 0.92, 10, (x, y, 0.46), pal["human"])
    add_box("HumanTorso", 0.46, 0.26, 0.62, (x, y, 1.22), pal["human"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.14)
    add_mesh_obj("HumanHead", bm, pal["human"], loc=(x, y, 1.67))


def add_barrel_cluster(x: float, y: float, z: float, pal):
    for dx, dy in [(0, 0), (0.68, 0.15), (0.32, -0.58)]:
        add_cyl("Barrel", 0.31, 0.86, 12, (x + dx, y + dy, z + 0.43), pal["timber"])
        add_cyl("BarrelHoop", 0.325, 0.06, 12, (x + dx, y + dy, z + 0.68), pal["iron"])


def add_overshot_wheel(cx: float, cy: float, cz: float, radius: float, width: float, pal):
    """Spoked 4.5 m Ø oak overshot waterwheel + horizontal axle + sluice trough."""
    add_cyl("WheelAxle", 0.28, width + 1.0, 12, (cx, cy, cz), pal["timber_dk"], rot=(0, math.pi * 0.5, 0))
    segs = 14
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        by = cy + math.cos(ang) * radius
        bz = cz + math.sin(ang) * radius
        add_box("WheelRim", width, 0.52, 0.22, (cx, by, bz), pal["timber"], rot=(ang + math.pi * 0.5, 0, 0))
        if i % 2 == 0:
            add_box("WheelSpoke", 0.18, radius * 2.0, 0.18, (cx, cy, cz), pal["timber_dk"], rot=(ang, 0, 0))
    # Overhead sluice trough + water cascade
    add_box("Sluice", width + 0.15, radius * 1.4, 0.45, (cx, cy + radius * 0.65, cz + radius + 0.42), pal["timber"])
    add_box("SluiceWater", width - 0.15, radius * 1.38, 0.22, (cx, cy + radius * 0.65, cz + radius + 0.58), pal["water"])
    add_box("TailWater", width + 0.6, radius * 2.8, 0.18, (cx, cy, 0.09), pal["water"])


def add_arcade_columns(sx: float, front_y: float, depth: float, h: float, count: int, pal):
    add_box("ArcadeDeck", sx + 0.2, depth + 0.3, 0.28, (0, front_y - depth * 0.5, 0.14), pal["stone"])
    add_box("ArcadeBeam", sx + 0.3, 0.28, 0.28, (0, front_y - depth, h), pal["timber_dk"])
    span = sx - 0.6
    for i in range(count):
        cx = -span * 0.5 + (span * i / max(1, count - 1))
        add_box("ArcadePost", 0.24, 0.24, h, (cx, front_y - depth, h * 0.5), pal["timber"])
    # Sloped lean-to porch roof tucked cleanly below main eaves
    add_box("ArcadeRoof", sx + 0.5, depth + 0.55, 0.22, (0, front_y - depth * 0.5, h + 0.45), pal["roof_gold"], rot=(math.radians(20), 0, 0))


def add_timber_framing(sx: float, sy: float, z0: float, h: float, pal):
    hx, hy = sx * 0.5, sy * 0.5
    for dx in (-hx, hx):
        for dy in (-hy, hy):
            add_box("CornerPost", 0.28, 0.28, h, (dx, dy, z0 + h * 0.5), pal["timber_dk"])
    add_box("TieBeamF", sx + 0.22, 0.22, 0.22, (0, -hy, z0 + h), pal["timber_dk"])
    add_box("TieBeamB", sx + 0.22, 0.22, 0.22, (0,  hy, z0 + h), pal["timber_dk"])
    add_box("BeltCourseF", sx + 0.28, 0.22, 0.22, (0, -hy, z0), pal["timber_dk"])
    add_box("BeltCourseB", sx + 0.28, 0.22, 0.22, (0,  hy, z0), pal["timber_dk"])


def build_archetype_mesh(arch: dict, pal: dict[str, bpy.types.Material]) -> tuple[float, float, float]:
    sx, sy, sh = [float(v) for v in arch["dims_m"]]
    shape = arch["shape"]
    tier = arch["tier"]
    roof_mat = pal["roof_gold"] if tier == 3 else (pal["roof_gold"] if shape in ("guildhall", "hall_open", "chapel", "hero_arcade") else pal["roof_cedar"])

    if shape == "well":
        # #5 Grand Market Great Conduit-Well (8.4 m Ø octagonal podium + 4 bronze spouts + oak measure beam)
        add_cyl("WellStep1", 4.2, 0.28, 8, (0, 0, 0.14), pal["stone"])
        add_cyl("WellStep2", 3.6, 0.28, 8, (0, 0, 0.42), pal["stone_dark"])
        add_cyl("WellDrain", 3.3, 0.08, 16, (0, 0, 0.57), pal["iron"])
        add_cyl("WellCurb", 1.65, 1.05, 14, (0, 0, 1.08), pal["stone"])
        add_cyl("WellWater", 1.25, 0.96, 14, (0, 0, 1.15), pal["water"])
        for ang_deg in (0, 90, 180, 270):
            rad = math.radians(ang_deg)
            add_box("Spout", 0.72, 0.18, 0.18, (math.cos(rad) * 1.85, math.sin(rad) * 1.85, 1.22), pal["bronze"], rot=(0, 0, rad))
            add_box("Basin", 0.65, 0.65, 0.42, (math.cos(rad) * 2.35, math.sin(rad) * 2.35, 0.76), pal["stone_dark"])
            add_box("BasinW", 0.50, 0.50, 0.12, (math.cos(rad) * 2.35, math.sin(rad) * 2.35, 0.94), pal["water"])
        add_box("PostL", 0.30, 0.30, 2.3, (-1.65, 0, 1.7), pal["timber"])
        add_box("PostR", 0.30, 0.30, 2.3, ( 1.65, 0, 1.7), pal["timber"])
        add_box("MeasureBeam", 4.1, 0.34, 0.36, (0, 0, 2.86), pal["timber_dk"])
        add_human_scale(2.8, -2.9, pal)
        return (8.8, 8.8, 3.6)

    if shape == "gatehouse":
        # Twin flanking crenelated towers + recessed 4.8 m iron portcullis arch + guard gables
        tw_w, tw_d, tw_h = sx * 0.44, sy * 0.33, sh
        for sgn in (-1, 1):
            tx = sgn * (sx * 0.05)
            ty = sgn * (sy * 0.33)
            add_box("Tower", tw_w + 2.6, tw_d + 1.0, tw_h * 0.85, (0, ty, tw_h * 0.425), pal["stone"])
            add_box("TowerTrim", tw_w + 3.0, tw_d + 1.4, 0.45, (0, ty, tw_h * 0.85), pal["stone_dark"])
            for k in range(-2, 3):
                add_box("Merlon", 0.75, 0.65, 0.95, (k * 1.4, ty - tw_d * 0.45, tw_h * 0.85 + 0.65), pal["stone"])
                add_box("Merlon", 0.75, 0.65, 0.95, (k * 1.4, ty + tw_d * 0.45, tw_h * 0.85 + 0.65), pal["stone"])
            add_gable_roof("TowerCap", tw_w + 1.6, tw_d + 0.4, 2.6, tw_h * 0.85 + 0.25, 0, ty, pal["roof_gold"], overhang=0.35)
            add_banner(-tw_w * 0.6 - 0.9, ty, tw_h * 0.68, 1.3, 3.4, pal["gold"], pal)
        # Central gate bridge & recessed iron portcullis
        add_box("GateBridge", sx * 0.72, sy * 0.38, tw_h * 0.32, (0, 0, tw_h * 0.62), pal["stone"])
        add_box("Portcullis", 0.45, 5.2, 5.4, (-1.8, 0, 2.7), pal["iron"])
        add_box("ArchLintel", 1.2, 5.8, 1.1, (-2.0, 0, 5.8), pal["stone_dark"])
        add_human_scale(-4.8, -4.5, pal)
        return (sx + 2.0, sy + 1.0, sh + 1.5)

    if shape == "barracks":
        plinth_h = 2.8
        add_box("Plinth", sx, sy, plinth_h, (0, 0, plinth_h * 0.5), pal["stone"])
        body_h = sh * 0.40
        add_box("Body", sx - 0.6, sy - 0.8, body_h, (0, 0, plinth_h + body_h * 0.5), pal["plaster"])
        add_timber_framing(sx - 0.6, sy - 0.8, plinth_h, body_h, pal)
        roof_h = sh - plinth_h - body_h
        add_gable_roof("Roof", sx - 0.4, sy - 0.6, roof_h, plinth_h + body_h, 0, 0, pal["roof_gold"], overhang=0.7)
        add_dragon_prow(-sx * 0.5 - 0.4, 0, plinth_h + body_h + roof_h, -1, pal["timber_dk"])
        add_dragon_prow( sx * 0.5 + 0.4, 0, plinth_h + body_h + roof_h,  1, pal["timber_dk"])
        add_chimney(-sx * 0.28, sy * 0.22, plinth_h + body_h, roof_h + 1.6, pal, 1.2)
        add_chimney( sx * 0.28, sy * 0.22, plinth_h + body_h, roof_h + 1.6, pal, 1.2)
        add_windows(sx - 1.2, sy, plinth_h + body_h * 0.55, -(sy - 0.8) * 0.5 - 0.08, 5, pal)
        add_door(0, -(sy) * 0.5 - 0.06, 0.0, pal, w=2.0, h=2.5)
        add_banner(-sx * 0.32, -sy * 0.5 - 0.35, plinth_h + body_h * 0.75, 1.2, 3.0, pal["gold"], pal)
        add_banner( sx * 0.32, -sy * 0.5 - 0.35, plinth_h + body_h * 0.75, 1.2, 3.0, pal["gold"], pal)
        add_human_scale(2.8, -sy * 0.5 - 1.8, pal)
        return (sx + 2.0, sy + 2.0, sh + 2.0)

    if shape == "hero_arcade":
        # #10 Belethor's & #8 Arcadia's: stone base, 3 m front covered arcade, steep gold roof, 4 iconic cross-gable dormers!
        plinth_h, body_h, roof_h = 1.6, 3.6, sh - 4.2
        add_box("Plinth", sx, sy * 0.82, plinth_h, (0, 0.8, plinth_h * 0.5), pal["stone"])
        add_box("Body", sx - 0.3, sy * 0.80, body_h, (0, 0.8, plinth_h + body_h * 0.5), pal["plaster"])
        add_gable_roof("MainRoof", sx, sy * 0.84, roof_h, plinth_h + body_h, 0, 0.8, pal["roof_gold"], overhang=0.6)
        # Signature 4 steep triangular cross-gable dormers facing front (-Y)!
        for i in range(4):
            dx = -sx * 0.34 + i * (sx * 0.226)
            add_box("DormerBody", 1.85, 2.2, 1.7, (dx, -sy * 0.24, plinth_h + body_h + 0.85), pal["plaster"])
            add_gable_roof_y("DormerRoof", 1.95, 2.4, 1.95, plinth_h + body_h + 1.55, dx, -sy * 0.24, pal["roof_gold"], overhang=0.22)
            add_box("DormerWin", 0.65, 0.14, 0.78, (dx, -sy * 0.24 - 1.12, plinth_h + body_h + 0.9), pal["window"])
        add_arcade_columns(sx, 0.8 - sy * 0.40, 2.6, 3.0, 4, pal)
        add_dragon_prow(-sx * 0.5 - 0.4, 0.8, plinth_h + body_h + roof_h, -1, pal["timber_dk"])
        add_dragon_prow( sx * 0.5 + 0.4, 0.8, plinth_h + body_h + roof_h,  1, pal["timber_dk"])
        add_chimney(sx * 0.32, sy * 0.32, plinth_h + body_h, roof_h + 1.1, pal, 0.95)
        add_door(0, 0.8 - sy * 0.40 - 0.06, 0.28, pal)
        add_sign_bracket(sx * 0.34, 0.8 - sy * 0.40 - 2.6, 2.85, pal, pal["gold"])
        add_barrel_cluster(-sx * 0.42, -sy * 0.44, 0.28, pal)
        add_human_scale(2.4, -sy * 0.5 - 2.2, pal)
        return (sx + 1.8, sy + 2.8, sh + 2.0)

    if shape == "hero_inn":
        # #6 Bannered Mare: broad 2-story timber hall + central raised ridge smoke-louvre + twin dragon prows
        plinth_h, body_h, roof_h = 2.0, 3.8, sh - 4.8
        add_box("Plinth", sx, sy, plinth_h, (0, 0, plinth_h * 0.5), pal["stone"])
        add_box("Body", sx - 0.4, sy - 0.6, body_h, (0, 0, plinth_h + body_h * 0.5), pal["plaster"])
        add_timber_framing(sx - 0.4, sy - 0.6, plinth_h, body_h, pal)
        add_gable_roof("Roof", sx, sy - 0.4, roof_h, plinth_h + body_h, 0, 0, pal["roof_gold"], overhang=0.75)
        # Signature central raised smoke-louvre cross-gable
        add_box("Louvre", 6.2, 4.4, 2.1, (0, -2.6, plinth_h + body_h + 1.2), pal["timber"])
        add_gable_roof_y("LouvreRoof", 6.6, 4.8, 2.8, plinth_h + body_h + 2.2, 0, -2.6, pal["roof_gold"], overhang=0.45)
        add_windows(sx - 2.4, sy, plinth_h + body_h * 0.56, -(sy - 0.6) * 0.5 - 0.08, 6, pal)
        add_dragon_prow(-sx * 0.5 - 0.5, 0, plinth_h + body_h + roof_h, -1, pal["timber_dk"])
        add_dragon_prow( sx * 0.5 + 0.5, 0, plinth_h + body_h + roof_h,  1, pal["timber_dk"])
        add_chimney(-sx * 0.34, sy * 0.20, plinth_h + body_h, roof_h + 1.5, pal, 1.35)
        add_door(0, -sy * 0.5 - 0.06, 0.0, pal, w=2.2, h=2.6)
        add_sign_bracket(3.8, -sy * 0.5 - 0.2, 3.6, pal, pal["gold"])
        add_barrel_cluster(-sx * 0.38, -sy * 0.5 - 1.2, 0.0, pal)
        add_human_scale(2.8, -sy * 0.5 - 2.0, pal)
        return (sx + 2.2, sy + 2.8, sh + 2.2)

    if shape == "hero_forge":
        # #13 Warmaiden's: stone-and-timber hall + open exterior stone forge porch + glowing hearth + overshot wheel!
        hx, hy = sx * 0.72, sy * 0.85
        plinth_h, body_h, roof_h = 2.0, 3.0, sh - 4.5
        add_box("Plinth", hx, hy, plinth_h, (-1.8, 0.5, plinth_h * 0.5), pal["stone"])
        add_box("Body", hx - 0.4, hy - 0.4, body_h, (-1.8, 0.5, plinth_h + body_h * 0.5), pal["plaster"])
        add_gable_roof("Roof", hx, hy, roof_h, plinth_h + body_h, -1.8, 0.5, pal["roof_gold"], overhang=0.6)
        add_dragon_prow(-1.8 - hx * 0.5 - 0.4, 0.5, plinth_h + body_h + roof_h, -1, pal["timber_dk"])
        add_dragon_prow(-1.8 + hx * 0.5 + 0.4, 0.5, plinth_h + body_h + roof_h,  1, pal["timber_dk"])
        # Open exterior forge porch on +X side w/ glowing hearth & anvil
        add_box("ForgeDeck", 5.8, 8.6, 0.35, (sx * 0.32, 0.2, 0.175), pal["stone_dark"])
        add_box("ForgeRoof", 6.2, 9.0, 0.28, (sx * 0.32, 0.2, 3.8), pal["roof_cedar"], rot=(0, math.radians(16), 0))
        for py_ in (-3.6, 4.0):
            add_box("PorchPost", 0.30, 0.30, 3.6, (sx * 0.32 + 2.4, py_, 1.8), pal["timber"])
        add_box("Hearth", 2.0, 2.2, 1.35, (sx * 0.26, -1.0, 0.9), pal["stone"])
        add_box("ForgeEmbers", 1.2, 1.3, 0.45, (sx * 0.26, -1.0, 1.65), pal["forge_glow"])
        add_box("Anvil", 0.85, 0.42, 0.78, (sx * 0.38, -2.6, 0.72), pal["iron"])
        add_chimney(sx * 0.26, -1.0, 1.9, 6.2, pal, 1.25)
        add_overshot_wheel(-sx * 0.52 - 0.6, 0.6, 2.3, 2.2, 1.1, pal)
        add_door(-1.8, 0.5 - hy * 0.5 - 0.06, 0.0, pal)
        add_human_scale(sx * 0.32 + 1.0, -4.8, pal)
        return (sx + 3.0, sy + 2.0, sh + 1.8)

    if shape == "waterwheel":
        add_box("MillStone", sx * 0.72, sy * 0.86, sh * 0.60, (1.2, 0, sh * 0.30), pal["stone"])
        add_gable_roof("MillRoof", sx * 0.76, sy * 0.90, sh * 0.48, sh * 0.60, 1.2, 0, pal["roof_cedar"], overhang=0.5)
        add_overshot_wheel(-sx * 0.28 - 0.9, 0.0, 2.4, 2.3, 1.15, pal)
        add_door(1.2, -sy * 0.43 - 0.06, 0.0, pal)
        add_human_scale(3.6, -sy * 0.5 - 1.2, pal)
        return (sx + 2.8, sy + 3.0, sh + 1.5)

    if shape == "stall":
        add_box("Deck", sx, sy, 0.14, (0, 0, 0.07), pal["stone"])
        for dx in (-sx * 0.44, sx * 0.44):
            for dy in (-sy * 0.40, sy * 0.40):
                add_box("Post", 0.13, 0.13, sh - 0.35, (dx, dy, (sh - 0.35) * 0.5), pal["timber"])
        add_box("Counter", sx - 0.25, 0.75, 0.92, (0, -sy * 0.22, 0.53), pal["timber"])
        add_box("Crate1", 0.62, 0.52, 0.48, (-0.75, -sy * 0.22, 1.22), pal["timber_dk"])
        add_box("Crate2", 0.55, 0.48, 0.42, ( 0.68, -sy * 0.22, 1.19), pal["gold"])
        # Striped cloth awning (alternating woad blue & Whiterun gold!)
        stripes = 5
        sw_ = (sx + 0.35) / stripes
        for i in range(stripes):
            px_ = -(sx + 0.35) * 0.5 + sw_ * (i + 0.5)
            add_box("AwningStripe", sw_, sy + 0.55, 0.08, (px_, -0.05, sh - 0.18), pal["blue"] if i % 2 == 0 else pal["gold"], rot=(math.radians(18), 0, 0))
        add_human_scale(sx * 0.5 + 0.85, -0.8, pal)
        return (sx + 2.2, sy + 2.0, sh + 0.8)

    if shape == "lavoir":
        # Open timber-truss shelter over twin stepped cyan warm-water scrubbing basins!
        add_box("Floor", sx, sy, 0.28, (0, 0, 0.14), pal["stone"])
        for dx in (-sx * 0.44, sx * 0.44):
            for dy in (-sy * 0.40, sy * 0.40):
                add_box("Post", 0.32, 0.32, 3.1, (dx, dy, 1.65), pal["timber"])
        add_gable_roof("Roof", sx + 0.4, sy + 0.4, 2.0, 3.1, 0, 0, pal["roof_cedar"], overhang=0.6)
        # Upper clean-linen basin & lower workwear basin
        add_box("Basin1", sx * 0.34, sy * 0.48, 0.85, (-sx * 0.20, 0, 0.70), pal["stone_dark"])
        add_box("Water1", sx * 0.28, sy * 0.38, 0.16, (-sx * 0.20, 0, 1.08), pal["water"])
        add_box("Basin2", sx * 0.34, sy * 0.48, 0.65, ( sx * 0.20, 0, 0.60), pal["stone_dark"])
        add_box("Water2", sx * 0.28, sy * 0.38, 0.16, ( sx * 0.20, 0, 0.88), pal["water"])
        add_human_scale(sx * 0.5 + 1.0, -sy * 0.3, pal)
        return (sx + 2.2, sy + 1.8, sh + 1.2)

    if shape == "tenter":
        # Wooden tenter-frames stretching bright dyed wool lengths in the sun!
        add_box("Yard", sx, sy, 0.18, (0, 0, 0.09), pal["stone"])
        cols = [pal["blue"], pal["red"], pal["gold"]]
        for r_i, ry in enumerate((-sy * 0.28, 0.0, sy * 0.28)):
            for dx in (-sx * 0.40, 0.0, sx * 0.40):
                add_box("FramePost", 0.22, 0.22, 2.9, (dx, ry, 1.45), pal["timber"])
            add_box("TopRail", sx * 0.84, 0.18, 0.18, (0, ry, 2.75), pal["timber_dk"])
            add_box("ClothStrip", sx * 0.78, 0.12, 1.95, (0, ry, 1.72), cols[r_i])
        add_human_scale(sx * 0.5 + 0.9, -sy * 0.35, pal)
        return (sx + 2.4, sy + 2.0, 4.0)

    if shape == "chapel":
        add_box("Base", sx, sy, 2.2, (0, 0, 1.1), pal["stone"])
        add_box("Nave", sx - 0.5, sy - 0.6, sh * 0.42, (0, 0, 2.2 + sh * 0.21), pal["stone"])
        add_gable_roof("NaveRoof", sx - 0.2, sy - 0.2, sh * 0.45, 2.2 + sh * 0.42, 0, 0, pal["roof_gold"], overhang=0.55)
        add_box("BellCote", 2.0, 2.0, 3.0, (0, -sy * 0.22, sh + 0.5), pal["timber_dk"])
        add_gable_roof("BellCap", 2.4, 2.4, 1.4, sh + 2.0, 0, -sy * 0.22, pal["roof_gold"], overhang=0.2)
        add_door(0, -sy * 0.5 - 0.05, 0.0, pal, w=1.6, h=2.6)
        add_cyl("BirchTrunk", 0.18, 3.2, 8, (sx * 0.5 + 1.5, -2.0, 1.6), pal["plaster"])
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.7)
        add_mesh_obj("BirchCrown", bm, pal["leaf_gold"], loc=(sx * 0.5 + 1.5, -2.0, 4.0))
        add_human_scale(2.2, -sy * 0.5 - 1.5, pal)
        return (sx + 4.5, sy + 2.0, sh + 3.2)

    if shape == "hall_open":
        # Open-arcade Covered Winter Market Hall
        add_box("Floor", sx, sy, 0.4, (0, 0, 0.2), pal["stone"])
        for i in range(6):
            px_ = -sx * 0.45 + i * (sx * 0.18)
            for dy in (-sy * 0.42, sy * 0.42):
                add_box("Pier", 0.65, 0.65, 4.2, (px_, dy, 2.3), pal["stone_dark"])
        add_gable_roof("HallRoof", sx + 0.6, sy + 0.6, sh - 4.0, 4.4, 0, 0, pal["roof_gold"], overhang=0.7)
        add_dragon_prow(-sx * 0.5 - 0.6, 0, sh + 0.4, -1, pal["timber_dk"])
        add_dragon_prow( sx * 0.5 + 0.6, 0, sh + 0.4,  1, pal["timber_dk"])
        add_human_scale(0, -sy * 0.5 - 1.8, pal)
        return (sx + 2.5, sy + 2.5, sh + 1.8)

    if shape in ("res_narrow", "res_mid", "res_long", "res_ns", "res_cellar", "res_manor"):
        # Multi-bay burgage row w/ ±0.7 m ridge-height jitter & protruding granite fire party-walls ("Kill the Grid"!)
        bays = 2 if shape == "res_narrow" else (3 if shape == "res_mid" else (4 if shape in ("res_long", "res_cellar") else 3))
        if shape == "res_ns":
            bay_w = sy / bays
            for i in range(bays):
                cy_ = -sy * 0.5 + bay_w * (i + 0.5)
                dh = [0.0, 0.75, -0.55][i % 3]
                add_box(f"Base{i}", sx, bay_w - 0.35, 2.6, (0, cy_, 1.3), pal["stone"])
                add_box(f"Body{i}", sx - 0.25, bay_w - 0.45, sh * 0.42 + dh * 0.5, (0, cy_, 2.6 + (sh * 0.42 + dh * 0.5) * 0.5), pal["plaster"])
                add_gable_roof_y(f"Roof{i}", sx, bay_w - 0.2, sh * 0.36 + dh * 0.4, 2.6 + sh * 0.42 + dh * 0.5, 0, cy_, pal["roof_cedar"], overhang=0.45)
                if i < bays - 1:
                    add_box(f"FireWall{i}", sx + 0.35, 0.45, sh * 0.85, (0, cy_ + bay_w * 0.5, sh * 0.425), pal["stone_dark"])
                add_chimney(sx * 0.22, cy_, sh * 0.72 + dh * 0.4, 2.2 + (i % 2) * 0.6, pal, 0.88)
            add_human_scale(-sx * 0.5 - 1.5, -sy * 0.25, pal)
            return (sx + 2.5, sy + 2.0, sh + 2.0)

        if shape == "res_manor":
            # Walled Patrician Clan Estate (pre-staged for Wind D4!)
            add_box("GardenWallF", sx, 0.6, 2.0, (0, -sy * 0.48, 1.0), pal["stone"])
            add_box("GardenWallL", 0.6, sy, 2.0, (-sx * 0.48, 0, 1.0), pal["stone"])
            add_box("GardenWallR", 0.6, sy, 2.0, ( sx * 0.48, 0, 1.0), pal["stone"])
            mx, my = sx * 0.82, sy * 0.58
            add_box("Base", mx, my, 2.8, (0, sy * 0.14, 1.4), pal["stone"])
            add_box("Body", mx - 0.4, my - 0.4, 4.0, (0, sy * 0.14, 4.8), pal["plaster"])
            add_gable_roof("Roof", mx, my, sh - 6.0, 6.8, 0, sy * 0.14, pal["roof_gold"], overhang=0.65)
            add_dragon_prow(-mx * 0.5 - 0.4, sy * 0.14, sh + 0.8, -1, pal["timber_dk"])
            add_dragon_prow( mx * 0.5 + 0.4, sy * 0.14, sh + 0.8,  1, pal["timber_dk"])
            add_cyl("TreeT", 0.22, 3.6, 8, (-sx * 0.34, -sy * 0.28, 1.8), pal["timber_dk"])
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=2.1)
            add_mesh_obj("TreeC", bm, pal["leaf_gold"], loc=(-sx * 0.34, -sy * 0.28, 4.4))
            add_human_scale(2.5, -sy * 0.5 - 1.5, pal)
            return (sx + 2.0, sy + 2.0, sh + 2.0)

        bay_w = sx / bays
        for i in range(bays):
            cx_ = -sx * 0.5 + bay_w * (i + 0.5)
            dh = [0.0, 0.85, -0.5, 0.45][i % 4]
            setback = [0.0, -0.35, 0.28, -0.2][i % 4]
            pl_h = 3.1 if shape == "res_cellar" else 2.4
            add_box(f"Base{i}", bay_w - 0.22, sy, pl_h, (cx_, setback, pl_h * 0.5), pal["stone"])
            add_box(f"Body{i}", bay_w - 0.32, sy - 0.3, sh * 0.40 + dh * 0.5, (cx_, setback, pl_h + (sh * 0.40 + dh * 0.5) * 0.5), pal["plaster"])
            add_gable_roof(f"Roof{i}", bay_w - 0.12, sy, sh * 0.38 + dh * 0.45, pl_h + sh * 0.40 + dh * 0.5, cx_, setback, pal["roof_cedar"], overhang=0.45)
            if shape == "res_cellar":
                add_box(f"VaultArch{i}", 2.6, 0.35, 2.2, (cx_, setback - sy * 0.5 - 0.08, 1.1), pal["iron"])
            if i < bays - 1:
                add_box(f"FireWall{i}", 0.48, sy + 0.55, sh * 0.88, (cx_ + bay_w * 0.5, setback, sh * 0.44), pal["stone_dark"])
            add_chimney(cx_ + bay_w * 0.18, setback + sy * 0.24, pl_h + sh * 0.40 + dh * 0.4, 2.6 + (i % 2) * 0.7, pal, 0.92)
            add_box(f"Win{i}", 0.9, 0.18, 1.1, (cx_, setback - sy * 0.5 - 0.02, pl_h + 1.8), pal["window"])
        add_human_scale(0.0, -sy * 0.5 - 2.0, pal)
        return (sx + 2.0, sy + 2.6, sh + 2.4)

    # Generic richly detailed Nordic buildings (cottage_1f/2f, hero_shop, merchant_house, shop_1bay, bakehouse, guildhall, warehouse, forge, tavern, stable, vault_shed)
    plinth_h = 2.6 if shape in ("guildhall", "warehouse") else (1.8 if shape in ("bakehouse", "forge", "tavern") else (1.1 if shape in ("stable", "vault_shed") else 1.5))
    body_h = max(2.2, sh * 0.36)
    roof_h = max(2.1, sh - plinth_h - body_h + 0.6)
    add_box("Plinth", sx, sy, plinth_h, (0, 0, plinth_h * 0.5), pal["stone"])
    add_box("Body", sx - 0.35, sy - 0.45, body_h, (0, 0, plinth_h + body_h * 0.5), pal["stone"] if shape in ("forge", "vault_shed") else pal["plaster"])
    add_timber_framing(sx - 0.35, sy - 0.45, plinth_h, body_h, pal)
    add_gable_roof("Roof", sx, sy - 0.2, roof_h, plinth_h + body_h, 0, 0, roof_mat, overhang=0.6)
    if tier == 3 or shape in ("guildhall",):
        add_dragon_prow(-sx * 0.5 - 0.45, 0, plinth_h + body_h + roof_h, -1, pal["timber_dk"])
        add_dragon_prow( sx * 0.5 + 0.45, 0, plinth_h + body_h + roof_h,  1, pal["timber_dk"])
    if shape == "bakehouse":
        add_chimney(-sx * 0.24, sy * 0.22, plinth_h + body_h, roof_h + 2.5, pal, 1.25)
        add_chimney( sx * 0.24, sy * 0.22, plinth_h + body_h, roof_h + 2.5, pal, 1.25)
    elif shape == "guildhall":
        add_box("BellTurret", 2.2, 2.2, 2.8, (0, 0, plinth_h + body_h + roof_h + 0.6), pal["timber_dk"])
        add_gable_roof("BellCap", 2.6, 2.6, 1.3, plinth_h + body_h + roof_h + 2.0, 0, 0, pal["roof_gold"], overhang=0.2)
    elif shape == "forge":
        add_chimney(sx * 0.32, 0.0, plinth_h, body_h + roof_h + 2.2, pal, 1.25)
        add_box("GlowHearth", 1.3, 1.2, 0.85, (sx * 0.5 + 0.3, -1.0, 0.9), pal["forge_glow"])
    elif shape not in ("stable", "vault_shed"):
        add_chimney(sx * 0.28, sy * 0.22, plinth_h + body_h, roof_h + 1.2, pal, 1.0)
    if shape in ("hero_shop", "shop_1bay", "tavern"):
        add_sign_bracket(sx * 0.30, -sy * 0.5 - 0.1, plinth_h + 1.7, pal, pal["gold"] if shape != "shop_1bay" else pal["blue"])
    if shape in ("merchant_house", "warehouse", "tavern", "hero_shop"):
        add_barrel_cluster(-sx * 0.36, -sy * 0.5 - 0.95, 0.0, pal)
    add_windows(sx - 1.2, sy, plinth_h + body_h * 0.55, -(sy - 0.45) * 0.5 - 0.06, max(2, min(5, int(sx // 4))), pal)
    add_door(0, -sy * 0.5 - 0.05, 0.0, pal, w=1.45 if shape in ("warehouse", "guildhall") else 1.25, h=2.3)
    add_human_scale(2.4, -sy * 0.5 - 1.6, pal)
    return (sx + 2.2, sy + 2.4, sh + 2.4)


def setup_studio(bx: float, by: float, bz: float, pal: dict[str, bpy.types.Material], w: int, h: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0

    # Clean dark-slate architectural studio backdrop
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = hex_rgba("#121a24")
        bg.inputs["Strength"].default_value = 0.85

    # Circular cobblestone turntable plinth (clean non-overlapping rim to prevent Z-fighting)
    rad = max(bx, by) * 0.68
    add_cyl("Turntable", rad, 0.36, 48, (0, 0, -0.19), pal["plinth"])
    add_cyl("TurntableRim", rad + 0.24, 0.26, 48, (0, 0, -0.50), pal["plinth_rim"])

    # Warm 3-point key / Nordic sky fill / subtle rim lighting
    def add_sun(name: str, rot_deg: tuple[float, float, float], energy: float, col: str):
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.color = hex_rgba(col)[:3]
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_sun("KeySun",  (50, 0, -35), 2.8, "#fff1d6")
    add_sun("FillSky", (65, 0, 145), 1.15, "#a8d2ff")
    add_sun("RimBack", (38, 0, 215), 0.75, "#d6e8ff")

    # Auto-framed 3/4 isometric studio camera looking cleanly at whole building!
    target = Vector((0.0, 0.0, bz * 0.38))
    diag = math.sqrt(bx * bx + by * by + bz * bz)
    dist = max(13.5, diag * 1.78)
    az = math.radians(-34)   # Show front (-Y) and side (+X/-X) beautifully
    el = math.radians(20)
    cam_pos = target + Vector((
        dist * math.cos(el) * math.sin(az),
        -dist * math.cos(el) * math.cos(az),
        dist * math.sin(el),
    ))
    cdata = bpy.data.cameras.new("StudioCam")
    cdata.lens = 42.0
    cdata.clip_end = 500.0
    cobj = bpy.data.objects.new("StudioCam", cdata)
    bpy.context.collection.objects.link(cobj)
    cobj.location = cam_pos
    direction = (target - cam_pos).normalized()
    cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cobj


def main() -> None:
    only, w, h = parse_args()
    data = json.loads(DICT_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    archetypes = data["archetypes"]
    if only:
        archetypes = [a for a in archetypes if a["id"] == only]

    for idx, arch in enumerate(archetypes, 1):
        clear_scene()
        pal = build_palette()
        bx, by, bz = build_archetype_mesh(arch, pal)
        setup_studio(bx, by, bz, pal, w, h)
        out_png = OUT_DIR / f"{arch['id']}.png"
        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        sz_kb = out_png.stat().st_size / 1024.0 if out_png.exists() else 0.0
        print(f"[{idx:02d}/{len(archetypes):02d}] RENDERED {arch['id']}.png ({sz_kb:.1f} KB)")


if __name__ == "__main__":
    main()
