"""Reusable Skyrim SE terrain & reference adapter driven by city.yaml.

Reads Skyrim.esm directly on the user's machine (never uploads or commits game files).
Outputs a normalized 16-bit heightmap PNG + metadata JSON + reference placements JSON
under pipeline/cities/<slug>/base/.
"""
from __future__ import annotations

import json
import mmap
import struct
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ESM = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Skyrim Special Edition\Data\Skyrim.esm"
)
GAME_UNITS_TO_M_VANILLA = 1.0 / 70.0  # ~70 Skyrim units per metre (community convention)

sys.path.insert(0, str(ROOT))
from engine.schema import load_yaml  # noqa: E402


def _read_records(buf: mmap.mmap, start: int, end: int, parent_world: int = 0, parent_cell: int = 0):
    pos = start
    while pos + 24 <= end:
        tag = buf[pos : pos + 4]
        size = struct.unpack_from("<I", buf, pos + 4)[0]
        if tag == b"GRUP":
            gtype = struct.unpack_from("<I", buf, pos + 12)[0]
            label = buf[pos + 8 : pos + 12]
            nw, nc = parent_world, parent_cell
            if gtype == 1:
                nw = struct.unpack_from("<I", label, 0)[0]
            elif gtype in (6, 8, 9):
                nc = struct.unpack_from("<I", label, 0)[0]
            yield from _read_records(buf, pos + 24, pos + size, nw, nc)
            pos += size
            continue
        flags, form_id = struct.unpack_from("<II", buf, pos + 8)
        raw = buf[pos + 24 : pos + 24 + size]
        pos += 24 + size
        if tag in (b"WRLD", b"CELL", b"LAND", b"REFR", b"STAT", b"TREE", b"DOOR"):
            yield tag, form_id, parent_world, parent_cell, raw, flags


def _fields(raw: bytes):
    pos = 0
    end = len(raw)
    ext_len = 0
    while pos + 6 <= end:
        ftag = raw[pos : pos + 4]
        flen = struct.unpack_from("<H", raw, pos + 4)[0]
        pos += 6
        if ftag == b"XXXX":
            ext_len = struct.unpack_from("<I", raw, pos)[0]
            pos += flen
            continue
        if ext_len:
            flen = ext_len
            ext_len = 0
        yield ftag, raw[pos : pos + flen]
        pos += flen


def extract_city_base(city_yaml: Path, esm_path: Path = DEFAULT_ESM) -> Path:
    spec = load_yaml(city_yaml)
    slug = spec["meta"]["slug"]
    terr = spec["terrain"]
    world_name = terr["worldspace"]
    cx0, cx1 = terr["cell_range_x"]
    cy0, cy1 = terr["cell_range_y"]
    scale_mult = float(spec["enlargement"]["linear_scale_multiplier"])

    if not esm_path.exists():
        raise FileNotFoundError(f"Skyrim.esm not found at {esm_path}")

    out_dir = ROOT / "pipeline" / "cities" / slug / "base"
    out_dir.mkdir(parents=True, exist_ok=True)

    wanted_cells = {(x, y) for x in range(cx0, cx1 + 1) for y in range(cy0, cy1 + 1)}
    bases: dict[int, tuple[str, str]] = {}
    cells: dict[int, tuple[int, int]] = {}
    world_ids: set[int] = set()
    tiles: dict[tuple[int, int], np.ndarray] = {}
    refs: list[dict[str, Any]] = []

    with esm_path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        for tag, form_id, w, c, raw, flags in _read_records(data, 0, len(data)):
            if flags & 0x20:  # deleted
                continue
            d = dict(_fields(raw))
            if tag == b"WRLD":
                edid = d.get(b"EDID", b"").rstrip(b"\x00").decode(errors="replace")
                if edid == world_name:
                    world_ids.add(form_id)
            elif tag in (b"STAT", b"TREE", b"DOOR"):
                edid = d.get(b"EDID", b"").rstrip(b"\x00").decode(errors="replace")
                modl = d.get(b"MODL", b"").rstrip(b"\x00").decode(errors="replace").replace("\\", "/").lower()
                bases[form_id] = (edid, modl)
            elif tag == b"CELL" and w in world_ids and b"XCLC" in d:
                ij = struct.unpack_from("<ii", d[b"XCLC"])
                if ij in wanted_cells:
                    cells[form_id] = ij
            elif tag == b"LAND" and c in cells and b"VHGT" in d:
                v = d[b"VHGT"]
                arr = np.frombuffer(v[4:1093], dtype=np.int8).reshape(33, 33).astype(np.float32)
                arr[:, 0] = arr[:, 0].cumsum() + struct.unpack_from("<f", v)[0]
                tiles[cells[c]] = arr.cumsum(axis=1) * 8.0
            elif tag == b"REFR" and c in cells and b"DATA" in d:
                base_id = int.from_bytes(d.get(b"NAME", b"\x00\x00\x00\x00"), "little")
                if base_id not in bases:
                    continue
                edid, modl = bases[base_id]
                pos_rot = struct.unpack("<6f", d[b"DATA"])
                refs.append(
                    {
                        "form_id": f"{form_id:08X}",
                        "cell": list(cells[c]),
                        "name": edid,
                        "model": modl,
                        "game_xyz": [round(pos_rot[0], 2), round(pos_rot[1], 2), round(pos_rot[2], 2)],
                        "rot_rad": [round(pos_rot[3], 4), round(pos_rot[4], 4), round(pos_rot[5], 4)],
                        "disabled": bool(flags & 0x800),
                    }
                )

    if not tiles:
        raise RuntimeError(f"No LAND tiles found for {world_name} in cells X={cx0}..{cx1}, Y={cy0}..{cy1}")

    nx, ny = (cx1 - cx0 + 1) * 32 + 1, (cy1 - cy0 + 1) * 32 + 1
    grid = np.full((ny, nx), np.nan, dtype=np.float32)
    for (cx, cy), tile in tiles.items():
        ox, oy = (cx - cx0) * 32, (cy - cy0) * 32
        grid[oy : oy + 33, ox : ox + 33] = tile

    valid = np.isfinite(grid)
    zmin_gu, zmax_gu = float(grid[valid].min()), float(grid[valid].max())
    zspan_gu = max(zmax_gu - zmin_gu, 1.0)
    grid_filled = np.where(valid, grid, zmin_gu)
    # Flip Y so PNG is north-up for Gaea 3 / UE5 Landscape
    h16 = np.clip((np.flipud(grid_filled) - zmin_gu) / zspan_gu * 65535.0, 0, 65535).astype(np.uint16)
    Image.fromarray(h16, mode="I;16").save(out_dir / "heightmap_16bit.png")

    cell_m_vanilla = 4096.0 * GAME_UNITS_TO_M_VANILLA
    meta = {
        "city": slug,
        "worldspace": world_name,
        "cell_range_x": [cx0, cx1],
        "cell_range_y": [cy0, cy1],
        "tiles_extracted": len(tiles),
        "grid_shape_yx": list(grid.shape),
        "vanilla_cell_size_m": round(cell_m_vanilla, 3),
        "linear_scale_multiplier": scale_mult,
        "expanded_width_m": round((cx1 - cx0 + 1) * cell_m_vanilla * scale_mult, 2),
        "expanded_height_m": round((cy1 - cy0 + 1) * cell_m_vanilla * scale_mult, 2),
        "z_min_game_units": round(zmin_gu, 2),
        "z_max_game_units": round(zmax_gu, 2),
        "z_span_expanded_m": round(zspan_gu * GAME_UNITS_TO_M_VANILLA * scale_mult, 2),
        "refs_count": len(refs),
    }
    (out_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (out_dir / "refs.json").write_text(json.dumps(refs, indent=2), encoding="utf-8")
    return out_dir


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python engine/adapters/skyrim.py cities/<slug>/city.yaml")
    out = extract_city_base(Path(sys.argv[1]))
    print(f"Extracted Skyrim base to {out}")
