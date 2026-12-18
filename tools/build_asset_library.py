"""Build Whiterun Reusable 3D Asset Library (Blender/UE5 .obj + .mtl) & Architectural Preview Sheets.

Starts with Asset #1 inside #5 Marketplace:
  - WR_MKT_01_GreatConduitWell (The Great Conduit-Well of Whiterun)
    - 8.4 m dia. 2-step raised circular granite flagstone podium + 0.35 m perimeter iron drain grate
    - 3.2 m dia. x 1.05 m coursed ashlar drum (2.2 m inner shaft) + beveled stone coping
    - 4 curved granite dipping basins + 4 bronze horse-head continuous gravity spouts
    - Iconic barred iron fire-bucket / cistern inspection grate + carved Nordic oak cross-beam frame
    - Sub-surface 4.5 m dia. x 2.5 m vaulted balancing cistern (25,000 L) fed by Layer 2 Castellum C3

Produces:
  - state/asset_library.json
  - pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell.obj
  - pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell.mtl
  - pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell_Preview.html
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "state" / "asset_library.json"
LIB_DIR = ROOT / "pipeline" / "urban" / "asset-library"


class MeshBuilder:
    """Clean procedural Z-up meter mesh builder exporting multi-material OBJ + MTL + 3D preview faces."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[str, str, list[int]]] = []  # (group, mat, [1-based vertex indices])

    def _add_v(self, x: float, y: float, z: float) -> int:
        self.verts.append((round(x, 4), round(y, 4), round(z, 4)))
        return len(self.verts)

    def add_box(self, grp: str, mat: str, cx: float, cy: float, z0: float, sx: float, sy: float, sz: float, rot_z: float = 0.0) -> None:
        hx, hy = sx / 2.0, sy / 2.0
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        local = [
            (-hx, -hy, z0), (hx, -hy, z0), (hx, hy, z0), (-hx, hy, z0),
            (-hx, -hy, z0 + sz), (hx, -hy, z0 + sz), (hx, hy, z0 + sz), (-hx, hy, z0 + sz),
        ]
        idx = [self._add_v(cx + x * ca - y * sa, cy + x * sa + y * ca, z) for (x, y, z) in local]
        quads = [
            [0, 3, 2, 1], [4, 5, 6, 7],
            [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
        ]
        for q in quads:
            self.faces.append((grp, mat, [idx[i] for i in q]))

    def add_cylinder(self, grp: str, mat: str, cx: float, cy: float, z0: float, r_bot: float, r_top: float, h: float, segs: int = 24, cap_top: bool = True, cap_bot: bool = True) -> None:
        b_idx, t_idx = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            b_idx.append(self._add_v(cx + r_bot * math.cos(a), cy + r_bot * math.sin(a), z0))
            t_idx.append(self._add_v(cx + r_top * math.cos(a), cy + r_top * math.sin(a), z0 + h))
        for i in range(segs):
            j = (i + 1) % segs
            self.faces.append((grp, mat, [b_idx[i], b_idx[j], t_idx[j], t_idx[i]]))
        if cap_top:
            tc = self._add_v(cx, cy, z0 + h)
            for i in range(segs):
                j = (i + 1) % segs
                self.faces.append((grp, mat, [tc, t_idx[i], t_idx[j]]))
        if cap_bot:
            bc = self._add_v(cx, cy, z0)
            for i in range(segs):
                j = (i + 1) % segs
                self.faces.append((grp, mat, [bc, b_idx[j], b_idx[i]]))

    def add_hollow_ring(self, grp: str, mat: str, cx: float, cy: float, z0: float, r_in: float, r_out: float, h: float, segs: int = 24) -> None:
        bo, to, bi, ti = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            bo.append(self._add_v(cx + r_out * ca, cy + r_out * sa, z0))
            to.append(self._add_v(cx + r_out * ca, cy + r_out * sa, z0 + h))
            bi.append(self._add_v(cx + r_in * ca, cy + r_in * sa, z0))
            ti.append(self._add_v(cx + r_in * ca, cy + r_in * sa, z0 + h))
        for i in range(segs):
            j = (i + 1) % segs
            # Outer wall, inner wall, top lip, bottom lip
            self.faces.append((grp, mat, [bo[i], bo[j], to[j], to[i]]))
            self.faces.append((grp, mat, [bi[j], bi[i], ti[i], ti[j]]))
            self.faces.append((grp, mat, [to[i], to[j], ti[j], ti[i]]))
            self.faces.append((grp, mat, [bi[i], bi[j], bo[j], bo[i]]))

    def export_obj_mtl(self, obj_path: Path, mtl_path: Path, materials: dict[str, tuple[float, float, float]]) -> dict:
        mtl_lines = ["# Whiterun Asset Library Material Definitions\n"]
        for mname, (r, g, b) in materials.items():
            mtl_lines.append(f"newmtl {mname}\nKd {r:.3f} {g:.3f} {b:.3f}\nKa {r*0.2:.3f} {g*0.2:.3f} {b*0.2:.3f}\nKs 0.12 0.12 0.12\nNs 32\n\n")
        mtl_path.write_text("".join(mtl_lines), encoding="utf-8")

        obj_lines = [
            f"# Whiterun Asset Library · {obj_path.stem}\n",
            "# Units: Meters | Up-Axis: Z-Up | Pivot: (0,0,0) Ground Center\n",
            f"mtllib {mtl_path.name}\n\n",
        ]
        for (x, y, z) in self.verts:
            obj_lines.append(f"v {x:.4f} {y:.4f} {z:.4f}\n")
        cur_grp, cur_mat = None, None
        tri_count = 0
        for grp, mat, idx in self.faces:
            if grp != cur_grp:
                obj_lines.append(f"\ng {grp}\n")
                cur_grp = grp
            if mat != cur_mat:
                obj_lines.append(f"usemtl {mat}\n")
                cur_mat = mat
            obj_lines.append("f " + " ".join(str(i) for i in idx) + "\n")
            tri_count += max(1, len(idx) - 2)
        obj_path.write_text("".join(obj_lines), encoding="utf-8")
        return {"vertices": len(self.verts), "polygons": len(self.faces), "triangles": tri_count}

    def above_ground_preview_faces(self) -> list[dict]:
        """Export lightweight above-ground faces (z >= -0.05) for interactive Web/SVG 3D shading preview."""
        out = []
        for grp, mat, idx in self.faces:
            if grp.startswith("SubSurface"):
                continue
            pts = [self.verts[i - 1] for i in idx]
            if grp.startswith("Podium_Step1"):
                layer = 0
            elif grp.startswith("Podium_Step2"):
                layer = 1
            elif grp.startswith("Podium_Drain"):
                layer = 2
            elif grp.startswith(("WellCurb", "Basin_")):
                layer = 3
            elif grp.startswith(("WellShaft", "BasinWater", "Spout_", "WaterJet")):
                layer = 4
            elif grp.startswith("IronGrate"):
                layer = 5
            else:
                layer = 6
            out.append({"m": mat, "l": layer, "p": [[round(p[0], 3), round(p[1], 3), round(p[2], 3)] for p in pts]})
        return out


def build_great_conduit_well() -> dict:
    mb = MeshBuilder()

    # 1. Raised 2-Step Circular Flagstone Podium (8.4 m outer dia., 0.30 m total height)
    mb.add_cylinder("Podium_Step1_8m4", "M_WR_Flagstone_Podium", 0, 0, 0.00, 4.20, 4.18, 0.15, segs=32)
    mb.add_cylinder("Podium_Step2_7m4", "M_WR_Flagstone_Podium", 0, 0, 0.15, 3.70, 3.68, 0.15, segs=32)

    # 2. Recessed Circular Perimeter Iron Drainage Grate (6.4-7.0 m dia. catching splash & washdown!)
    mb.add_hollow_ring("Podium_DrainGrate", "M_WR_Drain_IronGrate", 0, 0, 0.295, 3.16, 3.52, 0.025, segs=32)

    # 3. Coursed Ashlar Well-Curb Drum (3.2 m outer dia., 2.2 m inner shaft, 1.05 m tall above podium)
    mb.add_hollow_ring("WellCurb_Plinth", "M_WR_Granite_Ashlar", 0, 0, 0.30, 1.10, 1.72, 0.18, segs=24)
    mb.add_hollow_ring("WellCurb_Drum", "M_WR_Granite_Ashlar", 0, 0, 0.48, 1.10, 1.60, 0.72, segs=24)
    mb.add_hollow_ring("WellCurb_Coping", "M_WR_Granite_Cap", 0, 0, 1.20, 1.06, 1.70, 0.15, segs=24)

    # 4. Warm Geothermal Water Surface inside Shaft + Barred Iron Fire-Bucket / Inspection Grate
    mb.add_cylinder("WellShaft_Water", "M_WR_Water_Geothermal", 0, 0, 0.96, 1.09, 1.09, 0.04, segs=20)
    mb.add_hollow_ring("IronGrate_Rim", "M_WR_Drain_IronGrate", 0, 0, 1.25, 0.98, 1.08, 0.06, segs=20)
    for k in range(-3, 4):
        off = k * 0.28
        span = 2.0 * math.sqrt(max(0.04, 1.02 ** 2 - off ** 2))
        mb.add_box("IronGrate_Bars", "M_WR_Drain_IronGrate", off, 0, 1.26, 0.045, span, 0.045)
        mb.add_box("IronGrate_Bars", "M_WR_Drain_IronGrate", 0, off, 1.26, span, 0.045, 0.045)

    # 5. Four Curved Granite Dipping Basins + Four Bronze Horse-Head Gravity Spouts (N, S, E, W)
    for ang_deg in (0, 90, 180, 270):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        # Granite dipping basin resting on podium against drum (r = 1.98 m)
        bx, by = 1.98 * ca, 1.98 * sa
        mb.add_box(f"Basin_{ang_deg}", "M_WR_Granite_Ashlar", bx, by, 0.30, 0.78, 1.08, 0.56, rot_z=a)
        # Water pool inside top of basin
        mb.add_box(f"BasinWater_{ang_deg}", "M_WR_Water_Geothermal", bx, by, 0.78, 0.56, 0.84, 0.10, rot_z=a)
        # Bronze spout escutcheon + projecting nozzle at z = 1.08 m
        sx, sy = 1.72 * ca, 1.72 * sa
        mb.add_box(f"Spout_{ang_deg}", "M_WR_Bronze_Spout", sx, sy, 1.02, 0.42, 0.16, 0.16, rot_z=a)
        # Flowing water jet from spout down into dipping basin
        wx, wy = 1.94 * ca, 1.94 * sa
        mb.add_box(f"WaterJet_{ang_deg}", "M_WR_Water_Geothermal", wx, wy, 0.84, 0.08, 0.08, 0.24, rot_z=a)

    # 6. Iconic Nordic Carved Oak Timber Cross-Beam & Twin Uprights (Preserving Skyrim Ref #1 Silhouette!)
    for side in (-1.0, 1.0):
        mb.add_box("TimberFrame_Post", "M_WR_Oak_CarvedBeam", 0.0, side * 1.38, 1.35, 0.22, 0.22, 1.28)
        # Diagonal knee braces
        mb.add_box("TimberFrame_Brace", "M_WR_Oak_CarvedBeam", 0.0, side * 1.12, 2.22, 0.16, 0.42, 0.16)
    # Main horizontal carved oak cross-beam + windlass/inspection roller + bronze standard weights
    mb.add_box("TimberFrame_Beam", "M_WR_Oak_CarvedBeam", 0.0, 0.0, 2.48, 0.26, 3.26, 0.24)
    mb.add_box("TimberFrame_RidgeCap", "M_WR_Oak_CarvedBeam", 0.0, 0.0, 2.72, 0.34, 3.38, 0.10)
    mb.add_box("TimberFrame_InspectionPulley", "M_WR_Bronze_Spout", 0.0, 0.0, 2.24, 0.28, 0.28, 0.24)
    # Hanging Jarl's Bronze Standard Measure Ring on east upright
    mb.add_box("Standard_Measures", "M_WR_Bronze_Spout", 0.18, 1.38, 1.72, 0.12, 0.28, 0.24)

    # 7. Sub-Surface 25,000 L Vaulted Balancing Cistern (Separate OBJ group for cutaway/UE5 toggle!)
    mb.add_hollow_ring("SubSurface_BalancingCistern_25kL", "M_WR_Granite_Ashlar", 0, 0, -2.50, 2.00, 2.35, 2.40, segs=24)
    mb.add_cylinder("SubSurface_CisternFloor", "M_WR_Granite_Ashlar", 0, 0, -2.75, 2.35, 2.35, 0.25, segs=24)
    mb.add_cylinder("SubSurface_Water25kL", "M_WR_Water_Geothermal", 0, 0, -2.48, 1.98, 1.98, 2.05, segs=24)
    # Castellum C3 supply conduit pipe coming from North (+Y)
    mb.add_box("SubSurface_C3_FeedPipe", "M_WR_Bronze_Spout", 0.0, 3.20, -0.85, 0.30, 2.20, 0.30)

    materials = {
        "M_WR_Flagstone_Podium": (0.76, 0.72, 0.64),
        "M_WR_Granite_Ashlar":   (0.60, 0.58, 0.54),
        "M_WR_Granite_Cap":      (0.72, 0.69, 0.63),
        "M_WR_Drain_IronGrate":  (0.22, 0.24, 0.26),
        "M_WR_Bronze_Spout":     (0.78, 0.58, 0.26),
        "M_WR_Oak_CarvedBeam":   (0.45, 0.31, 0.18),
        "M_WR_Water_Geothermal": (0.18, 0.68, 0.82),
    }

    LIB_DIR.mkdir(parents=True, exist_ok=True)
    obj_path = LIB_DIR / "WR_MKT_01_GreatConduitWell.obj"
    mtl_path = LIB_DIR / "WR_MKT_01_GreatConduitWell.mtl"
    stats = mb.export_obj_mtl(obj_path, mtl_path, materials)

    asset_spec = {
        "id": "WR_MKT_01_GreatConduitWell",
        "name": "The Great Conduit-Well of Whiterun (SP-06)",
        "landmark_anchor": "#5 · Grand Market Square (Centerpiece)",
        "status": "preview_pending_approval",
        "placed_on_layer4": False,
        "target_world_su": [477.2, 143.5],
        "target_world_m": [572.6, 172.2, 76.5],
        "target_ue5_cm": [57260, 17220, 7650],
        "bounding_box_m": {"x": 8.4, "y": 8.4, "z_above": 2.82, "z_below": 2.75},
        "mesh_files": {
            "obj": "pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell.obj",
            "mtl": "pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell.mtl",
            "preview_html": "pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell_Preview.html",
        },
        "mesh_stats": stats,
        "materials": list(materials.keys()),
        "hydrology_and_lore": {
            "source": "Layer 2 Castellum C3 (+102 m Gildergreen) gravity-fed pressurized conduit (~2.4 bar, +6-8C geothermal water)",
            "capacity_l_per_day": 80000,
            "simultaneous_users": "4-6 people filling buckets in 10 seconds at 4 bronze horse-head spouts",
            "underground_reserve_l": 25000,
            "fire_fighting_role": "Central barred iron grate unlocks to dip 40 L leather fire-buckets directly from the 25,000 L balancing vault",
            "winter_behavior": "Continuous +6-8C geothermal flow prevents freeze-up at -15C, creating a steaming winter market beacon",
            "cultural_meaning": "Preserves the First-Era Founding Well ('the Market Stone') where trade oaths are sworn + carries the Jarl's bronze standard bushel & weight measures",
        },
    }

    library = {
        "version": "1.0-whiterun-asset-library",
        "updated": "2026-12-16",
        "coordinate_standard": "Meters (1.0 unit = 1.0 m in Blender; scale 100x on UE5 FBX/OBJ import), Z-Up, Pivot at Ground Center (0,0,0)",
        "assets": [asset_spec],
    }
    OUT_JSON.write_text(json.dumps(library, indent=2), encoding="utf-8")

    # Build the 4-Panel Architectural & 3D Preview HTML Sheet
    preview_data = {
        "spec": asset_spec,
        "faces": mb.above_ground_preview_faces(),
        "mat_hex": {
            "M_WR_Flagstone_Podium": [196, 185, 164],
            "M_WR_Granite_Ashlar":   [152, 146, 136],
            "M_WR_Granite_Cap":      [184, 176, 160],
            "M_WR_Drain_IronGrate":  [54, 60, 68],
            "M_WR_Bronze_Spout":     [208, 152, 68],
            "M_WR_Oak_CarvedBeam":   [128, 86, 48],
            "M_WR_Water_Geothermal": [52, 188, 220],
        },
    }
    html = PREVIEW_HTML.replace("__PREVIEW_JSON__", json.dumps(preview_data, separators=(",", ":")))
    prev_html = LIB_DIR / "WR_MKT_01_GreatConduitWell_Preview.html"
    prev_html.write_text(html, encoding="utf-8")
    print(f"Exported {obj_path} ({stats['vertices']} verts, {stats['triangles']} tris)")
    print(f"Wrote {OUT_JSON} & {prev_html}")
    return asset_spec


PREVIEW_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Asset #1 Preview · WR_MKT_01_GreatConduitWell</title>
<style>
  :root { --bg: #0e1317; --panel: #151c22; --panel2: #1c252d; --border: #2c3a46; --ink: #eef2f0; --muted: #98a8b2; --accent: #f0b84a; --cyan: #35d4e8; --green: #58b882; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); font-family: "Segoe UI", system-ui, sans-serif; }
  .wrap { display: grid; grid-template-rows: 52px 1fr 1fr; grid-template-columns: 1fr 1.15fr; gap: 10px; padding: 10px; height: 100vh; width: 100vw; }
  .hdr {
    grid-column: 1 / 3; background: #0b1014; border: 1px solid var(--border); border-radius: 7px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
  }
  .hdr .tag { font-size: 10.5px; font-weight: 800; color: var(--accent); letter-spacing: 0.14em; text-transform: uppercase; }
  .hdr h1 { font-size: 16px; font-weight: 700; color: #fff8ea; margin-left: 10px; }
  .hdr .badge { background: #262012; border: 1px solid var(--accent); color: #ffe39e; padding: 4px 10px; border-radius: 5px; font-size: 10.5px; font-weight: 700; }
  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 7px;
    display: flex; flex-direction: column; overflow: hidden; position: relative;
  }
  .chdr {
    background: #11181e; border-bottom: 1px solid var(--border); padding: 6px 12px;
    display: flex; justify-content: space-between; align-items: center;
  }
  .chdr .t { font-size: 10.5px; font-weight: 800; color: var(--cyan); letter-spacing: 0.1em; text-transform: uppercase; }
  .chdr .s { font-size: 10px; color: var(--muted); }
  .cbody { flex: 1; position: relative; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .spec-pad { padding: 10px 14px; overflow-y: auto; align-items: stretch; justify-content: flex-start; flex-direction: column; gap: 7px; }
  .kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
  .kpi { background: var(--panel2); border: 1px solid var(--border); border-radius: 5px; padding: 6px 8px; }
  .kpi .v { font-size: 13.5px; font-weight: 800; color: #fff5dd; }
  .kpi .l { font-size: 9.2px; color: var(--muted); margin-top: 1px; }
  .tbl { width: 100%; border-collapse: collapse; font-size: 10.5px; }
  .tbl th { text-align: left; padding: 4.5px 7px; background: #18232c; color: var(--accent); font-size: 9.2px; text-transform: uppercase; border-bottom: 1px solid var(--border); }
  .tbl td { padding: 4.5px 7px; border-bottom: 1px solid #22303a; color: #d8e6ed; line-height: 1.32; }
  .pill { display: inline-block; padding: 2px 6px; border-radius: 4px; background: #1a2730; border: 1px solid #304758; color: #9df0be; font-family: Consolas, monospace; font-size: 9.5px; margin: 2px 3px 2px 0; }
  .hint { position: absolute; bottom: 8px; right: 10px; font-size: 9.5px; color: #98aeb8; background: rgba(11,16,20,0.85); padding: 3px 7px; border-radius: 4px; border: 1px solid var(--border); }
</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    <div style="display:flex;align-items:baseline">
      <span class="tag">Asset Library · #01</span>
      <h1>WR_MKT_01_GreatConduitWell — Grand Market Conduit-Well (SP-06)</h1>
    </div>
    <span class="badge">PREVIEW PENDING APPROVAL · #5 MARKET SQUARE CENTERPIECE</span>
  </header>

  <!-- PANEL 1: TRUE-SCALE OVERHEAD PLANIMETRY (1:50) -->
  <section class="card">
    <div class="chdr">
      <span class="t">1 · Overhead Planimetry (How It Reads on Layer 4)</span>
      <span class="s">8.4 m Ø Podium · 3.2 m Ø Ashlar Curb · 4 Bronze Spouts</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="-260 -175 520 350">
        <defs>
          <radialGradient id="podiumGrad" cx="42%" cy="38%" r="65%">
            <stop offset="0%" stop-color="#ded4be"/><stop offset="100%" stop-color="#afa48e"/>
          </radialGradient>
        </defs>
        <!-- Subtle cobbled market ground grid -->
        <rect x="-260" y="-175" width="520" height="350" fill="#171f26"/>
        <circle cx="0" cy="0" r="142" fill="#232c33" stroke="#34424d" stroke-dasharray="4 4"/>
        <!-- Dashed Underground 4.5 m dia. 25,000 L Vaulted Cistern footprint -->
        <circle cx="0" cy="0" r="76" fill="none" stroke="#35d4e8" stroke-width="1.6" stroke-dasharray="6 4" opacity="0.72"/>
        <!-- Castellum C3 Incoming Underground Supply Conduit from North -->
        <line x1="0" y1="-165" x2="0" y2="-76" stroke="#35d4e8" stroke-width="4" stroke-dasharray="6 3"/>
        <text x="8" y="-150" fill="#7ef4ff" font-size="9.5" font-weight="700">L2 C3 GRAVITY FEED (+6–8°C, 2.4 bar)</text>
        <!-- Raised 2-Step Circular Flagstone Podium (8.4 m dia -> r=126 px, 30 px/m!) -->
        <circle cx="0" cy="0" r="126" fill="url(#podiumGrad)" stroke="#1b1812" stroke-width="2.4"/>
        <circle cx="0" cy="0" r="111" fill="none" stroke="#453f34" stroke-width="1.4"/>
        <!-- Radial flagstone joints -->
        <g stroke="#595244" stroke-width="0.9" opacity="0.55">
          <line x1="-126" y1="0" x2="126" y2="0"/><line x1="0" y1="-126" x2="0" y2="126"/>
          <line x1="-89" y1="-89" x2="89" y2="89"/><line x1="-89" y1="89" x2="89" y2="-89"/>
        </g>
        <!-- Recessed Circular Iron Drainage Grate (r=95..105 px) -->
        <circle cx="0" cy="0" r="100" fill="none" stroke="#2c333a" stroke-width="10"/>
        <circle cx="0" cy="0" r="100" fill="none" stroke="#7d8a96" stroke-width="7" stroke-dasharray="2.5 3.5"/>
        <!-- 4 Curved Granite Dipping Basins + Bronze Horse-Head Spouts (N/S/E/W) -->
        <g>
          <!-- East & West -->
          <rect x="48" y="-16" width="24" height="32" rx="4" fill="#9c9486" stroke="#1e1c18" stroke-width="1.6"/>
          <rect x="52" y="-12" width="16" height="24" rx="2" fill="#35c4e0"/>
          <rect x="44" y="-3" width="14" height="6" fill="#d99d43" stroke="#3d2808"/>
          <rect x="-72" y="-16" width="24" height="32" rx="4" fill="#9c9486" stroke="#1e1c18" stroke-width="1.6"/>
          <rect x="-68" y="-12" width="16" height="24" rx="2" fill="#35c4e0"/>
          <rect x="-58" y="-3" width="14" height="6" fill="#d99d43" stroke="#3d2808"/>
          <!-- North & South -->
          <rect x="-16" y="-72" width="32" height="24" rx="4" fill="#9c9486" stroke="#1e1c18" stroke-width="1.6"/>
          <rect x="-12" y="-68" width="24" height="16" rx="2" fill="#35c4e0"/>
          <rect x="-3" y="-58" width="6" height="14" fill="#d99d43" stroke="#3d2808"/>
          <rect x="-16" y="48" width="32" height="24" rx="4" fill="#9c9486" stroke="#1e1c18" stroke-width="1.6"/>
          <rect x="-12" y="52" width="24" height="16" rx="2" fill="#35c4e0"/>
          <rect x="-3" y="44" width="6" height="14" fill="#d99d43" stroke="#3d2808"/>
        </g>
        <!-- 3.2 m dia. Dressed Granite Well-Curb Drum (r=48 px) -->
        <circle cx="0" cy="0" r="50" fill="#b8b0a0" stroke="#1a1814" stroke-width="2.2"/>
        <circle cx="0" cy="0" r="33" fill="#183f54" stroke="#2c2922" stroke-width="1.8"/>
        <!-- Iconic Barred Iron Fire-Bucket & Inspection Grate -->
        <g stroke="#8e9aa6" stroke-width="1.8">
          <line x1="-32" y1="-16" x2="32" y2="-16"/><line x1="-33" y1="0" x2="33" y2="0"/><line x1="-32" y1="16" x2="32" y2="16"/>
          <line x1="-16" y1="-32" x2="-16" y2="32"/><line x1="0" y1="-33" x2="0" y2="33"/><line x1="16" y1="-32" x2="16" y2="32"/>
        </g>
        <!-- Carved Nordic Oak Cross-Beam overhead -->
        <rect x="-5" y="-52" width="10" height="104" rx="2" fill="#7c522c" stroke="#f0c888" stroke-width="1.4"/>
        <circle cx="0" cy="0" r="6" fill="#d99d43" stroke="#2e1d06" stroke-width="1.2"/>
        <!-- Clean Engineering Dimensions -->
        <line x1="-126" y1="146" x2="126" y2="146" stroke="#ffd875" stroke-width="1.3"/>
        <line x1="-126" y1="138" x2="-126" y2="154" stroke="#ffd875" stroke-width="1.3"/>
        <line x1="126" y1="138" x2="126" y2="154" stroke="#ffd875" stroke-width="1.3"/>
        <text x="0" y="162" fill="#ffd875" font-size="10.5" font-weight="800" text-anchor="middle">8.40 m Ø STEPPED FLAGSTONE PODIUM (2 STEPS)</text>
        <text x="142" y="-55" fill="#d8e6ed" font-size="9.5" font-weight="700">← 0.35 m Iron Drain Grate</text>
        <text x="142" y="-12" fill="#f0c251" font-size="9.5" font-weight="700">← 4× Bronze Spouts &amp; Basins</text>
        <text x="142" y="28" fill="#9df0be" font-size="9.5" font-weight="700">← 3.20 m Ø Ashlar Well-Curb</text>
        <text x="142" y="68" fill="#7ef4ff" font-size="9.5" font-weight="700">← 4.50 m Ø Vault (Below)</text>
      </svg>
    </div>
  </section>

  <!-- PANEL 2: TRUE 3D SHADED MESH PREVIEW (PROJECTED DIRECTLY FROM EXPORTED .OBJ!) -->
  <section class="card">
    <div class="chdr">
      <span class="t">2 · True 3D Mesh Preview (Rendered Directly From Exported .OBJ)</span>
      <span class="s">Includes 1.75 m Human Scale Figure · Drag to Orbit in Browser</span>
    </div>
    <div class="cbody" id="box3d" style="cursor:grab">
      <canvas id="c3d" width="760" height="410" style="width:100%;height:100%;display:block"></canvas>
      <div class="hint">Real exported OBJ geometry · 1.75 m Nord scale silhouette on right</div>
    </div>
  </section>

  <!-- PANEL 3: ARCHITECTURAL & HYDROLOGICAL CROSS-SECTION (1:50) -->
  <section class="card">
    <div class="chdr">
      <span class="t">3 · Architectural &amp; Hydrological Section Cutaway (Above + Below Ground)</span>
      <span class="s">Shows Gravity Feed From Layer 2 Castellum C3 &amp; 25,000 L Fire Reserve</span>
    </div>
    <div class="cbody">
      <svg width="100%" height="100%" viewBox="0 0 680 350">
        <rect x="0" y="0" width="680" height="350" fill="#13191f"/>
        <!-- Underground bedrock / market sub-base -->
        <rect x="0" y="196" width="680" height="154" fill="#2a3138"/>
        <line x1="0" y1="196" x2="680" y2="196" stroke="#857c6a" stroke-width="2"/>
        <!-- Layer 2 Castellum C3 Pressurized Gravity Pipe from Left/North -->
        <rect x="10" y="226" width="215" height="16" fill="#3a4c59" stroke="#7ef4ff" stroke-width="1.4"/>
        <rect x="10" y="230" width="215" height="8" fill="#279cc0"/>
        <text x="115" y="218" fill="#7ef4ff" font-size="9.2" font-weight="800" text-anchor="middle">L2 CASTELLUM C3 FEED (+6–8°C, 2.4 bar)</text>
        <!-- Sub-surface 25,000 L Vaulted Stone Balancing Cistern -->
        <rect x="218" y="204" width="244" height="126" rx="6" fill="#4f4d47" stroke="#c8bfb0" stroke-width="2"/>
        <rect x="236" y="222" width="208" height="94" fill="#1a4e6b"/>
        <rect x="236" y="234" width="208" height="82" fill="#2689ad"/>
        <text x="340" y="268" fill="#e6fbff" font-size="11.5" font-weight="800" text-anchor="middle">25,000 L BALANCING &amp; FIRE VAULT</text>
        <text x="340" y="284" fill="#b8f2ff" font-size="9.5" text-anchor="middle">4.5 m Ø × 2.5 m deep · Steams softly in −15°C winter</text>
        <!-- Perimeter Drain Pipes -> Layer 2 Vaulted Storm Sewer on right -->
        <polyline points="502,188 502,256 595,256" fill="none" stroke="#45b5cc" stroke-width="5"/>
        <path d="M 592 288 L 592 252 A 28 24 0 0 1 648 252 L 648 288 Z" fill="#14232c" stroke="#35d4e8" stroke-width="1.8"/>
        <text x="620" y="274" fill="#7ef4ff" font-size="8.2" font-weight="800" text-anchor="middle">L2 STORM</text>
        <text x="620" y="284" fill="#7ef4ff" font-size="8.2" font-weight="800" text-anchor="middle">SEWER</text>
        <!-- Raised 2-Step Circular Granite Podium (8.4 m dia) -->
        <rect x="130" y="188" width="420" height="8" fill="#b8ae99" stroke="#1e1b16" stroke-width="1.2"/>
        <rect x="155" y="180" width="370" height="8" fill="#d4cab4" stroke="#1e1b16" stroke-width="1.2"/>
        <!-- Perimeter iron drain grates -->
        <rect x="172" y="178" width="18" height="5" fill="#4d5761" stroke="#c8d4de"/>
        <rect x="490" y="178" width="18" height="5" fill="#4d5761" stroke="#c8d4de"/>
        <!-- 3.2 m Ashlar Well-Curb Drum + Central Shaft -->
        <rect x="256" y="128" width="168" height="52" fill="#9c968b" stroke="#1c1914" stroke-width="1.8"/>
        <rect x="282" y="128" width="116" height="94" fill="#183e54" stroke="#2c2822" stroke-width="1.4"/>
        <!-- Rising pressure standpipe inside vault feeding the 4 bronze spouts -->
        <rect x="334" y="142" width="12" height="130" fill="#d99d43" stroke="#3a2608"/>
        <line x1="250" y1="146" x2="430" y2="146" stroke="#d99d43" stroke-width="7"/>
        <!-- 2 Side Dipping Basins + Pouring Water Jets -->
        <rect x="218" y="152" width="38" height="28" fill="#8f897e" stroke="#1e1c18" stroke-width="1.4"/>
        <rect x="424" y="152" width="38" height="28" fill="#8f897e" stroke="#1e1c18" stroke-width="1.4"/>
        <line x1="238" y1="146" x2="238" y2="162" stroke="#35d4e8" stroke-width="4"/>
        <line x1="442" y1="146" x2="442" y2="162" stroke="#35d4e8" stroke-width="4"/>
        <!-- Iconic Barred Iron Fire-Bucket / Inspection Grate -->
        <rect x="278" y="124" width="124" height="6" fill="#3a424a" stroke="#b8c4cf" stroke-width="1.2"/>
        <!-- Carved Nordic Oak Timber Frame + Pulley + Standard Measures -->
        <rect x="266" y="56" width="12" height="72" fill="#7c522c" stroke="#e8c488" stroke-width="1.2"/>
        <rect x="402" y="56" width="12" height="72" fill="#7c522c" stroke="#e8c488" stroke-width="1.2"/>
        <rect x="252" y="44" width="176" height="14" rx="2" fill="#6b4422" stroke="#f0cc8c" stroke-width="1.4"/>
        <circle cx="340" cy="64" r="8" fill="#d99d43" stroke="#2c1d07" stroke-width="1.4"/>
        <!-- Soft Geothermal Winter Steam Wisps -->
        <path d="M 310 116 Q 302 98 312 82 M 340 112 Q 348 94 338 78 M 370 116 Q 362 98 372 82" fill="none" stroke="#9df0ff" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.72"/>
        <!-- Scale 1.75 m Human Silhouette standing at right dipping basin -->
        <g fill="#f0b84a" opacity="0.92">
          <circle cx="484" cy="108" r="7"/>
          <path d="M 476 117 L 492 117 L 495 148 L 489 148 L 489 180 L 484 180 L 484 152 L 480 180 L 475 180 L 477 148 L 464 146 L 464 140 L 476 138 Z"/>
        </g>
        <text x="530" y="114" fill="#ffd875" font-size="9.2" font-weight="800">1.75 m NORD</text>
        <text x="530" y="126" fill="#d4e4ec" font-size="8.6">Fills bucket in 10 s</text>
        <!-- Annotations -->
        <text x="340" y="28" fill="#fff5de" font-size="10.2" font-weight="800" text-anchor="middle">CARVED OAK INSPECTION BEAM + JARL'S STANDARD MEASURES (+2.82 m)</text>
        <text x="122" y="112" fill="#ffe099" font-size="9.2" font-weight="800" text-anchor="middle">IRON FIRE-BUCKET</text>
        <text x="122" y="124" fill="#d4e4ec" font-size="8.6" text-anchor="middle">&amp; SILT-CLEAN HATCH</text>
        <line x1="172" y1="118" x2="275" y2="127" stroke="#ffd875" stroke-width="1.1"/>
        <text x="122" y="154" fill="#ffbb73" font-size="9.2" font-weight="800" text-anchor="middle">4× BRONZE SPOUTS</text>
        <text x="122" y="166" fill="#d4e4ec" font-size="8.6" text-anchor="middle">&amp; GRANITE BASINS</text>
      </svg>
    </div>
  </section>

  <!-- PANEL 4: ENGINEERING SPEC, LORE PROOF & UE5/BLENDER ASSET CARD -->
  <section class="card">
    <div class="chdr">
      <span class="t">4 · Engineering Proof, Lore Continuity &amp; Blender/UE5 Export Spec</span>
      <span class="s">Zero-Guesswork Modular Asset Library Card</span>
    </div>
    <div class="cbody spec-pad">
      <div class="kpi-row">
        <div class="kpi"><div class="v" style="color:#ffd875">8.4 × 8.4 m</div><div class="l">Podium Footprint (2.82 m H)</div></div>
        <div class="kpi"><div class="v" style="color:#7ef4ff">80,000 L/d</div><div class="l">4 Gravity Spouts (4–6 Users)</div></div>
        <div class="kpi"><div class="v" style="color:#58b882">25,000 L</div><div class="l">Underground Fire Vault</div></div>
        <div class="kpi"><div class="v" style="color:#ffaa6e" id="kTris">—</div><div class="l">Exported OBJ Triangles</div></div>
      </div>
      <table class="tbl">
        <thead><tr><th style="width:28%">Design Dimension</th><th>Lore Brick + Engineering Mortar</th></tr></thead>
        <tbody>
          <tr><td><b>Why Not a Dug Well?</b></td><td>One rope-well serves ~450 people &amp; fails sanitation on a granite bluff. Here, <b>12 other standpipes</b> serve the residential wards while <b>SP-06</b> serves Market Square via pressurized gravity flow from Layer 2 <b>Castellum C3 (+102 m)</b>.</td></tr>
          <tr><td><b>Why Keep Skyrim's Shape?</b></td><td>Preserves the First-Era Founding Well ("the Market Stone") in Ref #1's exact silhouette—central iron grate becomes the <b>40 L fire-bucket &amp; desilting hatch</b>; oak cross-beam holds the <b>Jarl's standard measures</b>.</td></tr>
          <tr><td><b>−15°C Winter Behavior</b></td><td>Fed by warm geothermal artesian water (<b>+6–8°C</b> at Market Square) flowing continuously through 4 bronze spouts—<b>never freezes solid</b>, creating a steaming winter landmark on camera!</td></tr>
          <tr><td><b>Target Placement (#5)</b></td><td><code>E 572.6 m · N 172.2 m · Z +76.5 m</code> (UE5 cm: <code>[57260, 17220, 7650]</code>) · Pivot at ground center <code>(0,0,0)</code>, Z-Up.</td></tr>
        </tbody>
      </table>
      <div>
        <div style="font-size:9.3px;font-weight:800;color:var(--accent);text-transform:uppercase;letter-spacing:0.1em;margin-bottom:3px">Ready-to-Import Blender / UE5 Files &amp; 7 Material Slots</div>
        <div style="font-size:10px;color:#cfe2ea;font-family:Consolas,monospace;margin-bottom:4px">
          • pipeline/urban/asset-library/WR_MKT_01_GreatConduitWell.obj + .mtl
        </div>
        <div id="matPills"></div>
      </div>
    </div>
  </section>
</div>

<script>
const P = __PREVIEW_JSON__;
document.getElementById('kTris').textContent = P.spec.mesh_stats.triangles.toLocaleString() + ' tris';
document.getElementById('matPills').innerHTML = P.spec.materials.map(m => `<span class="pill">${m}</span>`).join('');

// Real software Z-sorted Phong 3D Renderer projecting our ACTUAL exported .OBJ geometry!
const canvas = document.getElementById('c3d');
const ctx = canvas.getContext('2d');
let yaw = 0.62, pitch = 0.44;

function render3D() {
  const W = canvas.width, H = canvas.height;
  const grad = ctx.createLinearGradient(0, 0, 0, H);
  grad.addColorStop(0, '#18242e'); grad.addColorStop(1, '#0e1419');
  ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);

  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const scale = 72, cx0 = W * 0.47, cy0 = H * 0.66;

  // Light direction (warm sunlight from upper front-left)
  const lx = -0.52, ly = -0.46, lz = 0.72;

  function xform(p) {
    const x1 = p[0] * cy - p[1] * sy;
    const y1 = p[0] * sy + p[1] * cy;
    const z1 = p[2];
    const y2 = y1 * cp - z1 * sp;
    const z2 = y1 * sp + z1 * cp;
    const persp = 14.0 / (14.0 - y2 * 0.35);
    return [cx0 + x1 * scale * persp, cy0 - z2 * scale * persp, y2];
  }

  // Ground reference grid ring (10 m)
  ctx.strokeStyle = 'rgba(130,150,165,0.22)'; ctx.lineWidth = 1;
  ctx.beginPath();
  for (let i = 0; i <= 48; i++) {
    const a = 2 * Math.PI * i / 48;
    const [px, py] = xform([5.0 * Math.cos(a), 5.0 * Math.sin(a), 0]);
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.stroke();

  // Add a simple true-scale 1.75 m human silhouette prism on the east podium step (x=2.85, y=0.35, z=0.30..2.05)
  const humanFaces = [
    { m: '__HUMAN__', l: 5, p: [[2.65,0.35,0.30],[3.05,0.35,0.30],[3.05,0.35,1.72],[2.65,0.35,1.72]] },
    { m: '__HUMAN__', l: 5, p: [[2.75,0.35,1.74],[2.95,0.35,1.74],[2.95,0.35,2.04],[2.75,0.35,2.04]] },
  ];

  const drawList = [];
  const allFaces = P.faces.concat(humanFaces);
  for (const f of allFaces) {
    const pts = f.p;
    const tpts = pts.map(xform);
    const depth = tpts.reduce((a, b) => a + b[2], 0) / tpts.length;
    // Compute face normal in world space for real directional shading
    const u = [pts[1][0]-pts[0][0], pts[1][1]-pts[0][1], pts[1][2]-pts[0][2]];
    const v = [pts[2][0]-pts[0][0], pts[2][1]-pts[0][1], pts[2][2]-pts[0][2]];
    let nx = u[1]*v[2] - u[2]*v[1], ny = u[2]*v[0] - u[0]*v[2], nz = u[0]*v[1] - u[1]*v[0];
    const nl = Math.hypot(nx, ny, nz) || 1;
    nx /= nl; ny /= nl; nz /= nl;
    const ndotl = Math.max(0.0, nx*lx + ny*ly + nz*lz);
    const shade = 0.44 + 0.58 * ndotl + (nz > 0.5 ? 0.08 : 0);
    drawList.push({ tpts, layer: f.l ?? 3, depth, mat: f.m, shade });
  }
  drawList.sort((a, b) => (a.layer !== b.layer ? a.layer - b.layer : a.depth - b.depth));

  for (const item of drawList) {
    const col = item.mat === '__HUMAN__' ? [245, 186, 72] : (P.mat_hex[item.mat] || [180, 175, 165]);
    const r = Math.min(255, Math.round(col[0] * item.shade));
    const g = Math.min(255, Math.round(col[1] * item.shade));
    const b = Math.min(255, Math.round(col[2] * item.shade));
    ctx.beginPath();
    item.tpts.forEach((pt, i) => { if (i === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]); });
    ctx.closePath();
    ctx.fillStyle = `rgb(${r},${g},${b})`;
    ctx.fill();
    ctx.strokeStyle = item.mat === '__HUMAN__' ? '#fff0bd' : 'rgba(18,22,26,0.34)';
    ctx.lineWidth = item.mat === '__HUMAN__' ? 1.4 : 0.6;
    ctx.stroke();
  }

  // Floating 3D Callout Tags
  const tags = [
    { p: [-0.4, 0, 3.22], txt: 'Carved Oak Frame (+2.82 m)', col: '#ffe2a6' },
    { p: [1.5, -2.5, 0.95], txt: '4× Bronze Spouts & Basins', col: '#7ef4ff' },
    { p: [3.15, 0.35, 2.38], txt: '1.75 m Human Scale', col: '#ffd875' },
    { p: [-4.1, 1.4, 0.25], txt: '8.4 m Ø Stepped Podium', col: '#d8e6ed' },
  ];
  ctx.font = '700 11px "Segoe UI", sans-serif';
  ctx.textAlign = 'center';
  for (const tg of tags) {
    const [tx, ty] = xform(tg.p);
    ctx.fillStyle = 'rgba(10,15,20,0.84)';
    const tw = ctx.measureText(tg.txt).width + 12;
    ctx.fillRect(tx - tw/2, ty - 11, tw, 16);
    ctx.fillStyle = tg.col;
    ctx.fillText(tg.txt, tx, ty + 1);
  }
}

let dragging = false, lx = 0, ly = 0;
const box3d = document.getElementById('box3d');
box3d.addEventListener('mousedown', e => { dragging = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('mouseup', () => dragging = false);
window.addEventListener('mousemove', e => {
  if (!dragging) return;
  yaw += (e.clientX - lx) * 0.01;
  pitch = Math.max(0.15, Math.min(1.25, pitch + (e.clientY - ly) * 0.01));
  lx = e.clientX; ly = e.clientY;
  render3D();
});
render3D();
</script>
</body>
</html>
"""


def main() -> None:
    build_great_conduit_well()


if __name__ == "__main__":
    main()
