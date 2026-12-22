"""Local Skyrim SE exterior survey. Keep all derived data under pipeline/."""

from __future__ import annotations

import hashlib
import json
import math
import mmap
import struct
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ESM = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Skyrim Special Edition\Data\Skyrim.esm"
)
sys.path.insert(0, str(ROOT))
from engine.schema import load_yaml  # noqa: E402

CELL = 4096
STEP = 128
QUADS = CELL // STEP
COMPRESSED = 0x40000
DELETED = 0x20
BASE_TYPES = set(
    b"STAT TREE DOOR MSTT ACTI TACT FLOR SCOL FURN CONT LIGH GRAS MISC ALCH BOOK WEAP "
    b"ARMO AMMO INGR SOUN SNDR HAZD EXPL IDLM ARMA PROJ KEYM LTEX TXST WATR ASPC APPA SLGM".split()
)


def _read_records(buf, start, end, parent_world=0, parent_cell=0):
    """Walk headers only. World and cell IDs come from nested GRUP labels."""
    pos = start
    while pos < end:
        if end - pos < 24:
            raise ValueError(f"Truncated record header at {pos}")
        tag, size, flags, fid = struct.unpack_from("<4sIII", buf, pos)
        payload = pos + 24
        stop = pos + size if tag == b"GRUP" else payload + size
        if not payload <= stop <= end:
            raise ValueError(f"Invalid {tag!r} size at {pos}")
        if tag == b"GRUP":
            # For groups, the flags and form ID slots hold the label and type.
            if fid != 0 or buf[pos + 8 : pos + 12] in BASE_TYPES | {b"WRLD"}:
                world = flags if fid == 1 else parent_world
                cell = flags if fid in (6, 8, 9, 10) else parent_cell
                yield from _read_records(buf, payload, stop, world, cell)
        elif not flags & DELETED:
            yield tag, fid, parent_world, parent_cell, payload, stop, flags
        pos = stop


def _payload(buf, start, end, flags):
    raw = buf[start:end]
    if not flags & COMPRESSED:
        return raw
    if len(raw) < 4:
        raise ValueError(f"Truncated compression header at {start}")
    expected = int.from_bytes(raw[:4], "little")
    try:
        raw = zlib.decompress(raw[4:])
    except zlib.error as exc:
        raise ValueError(f"Invalid compressed record at {start}") from exc
    if len(raw) != expected:
        raise ValueError(f"Decoded size mismatch at {start}: {len(raw)} != {expected}")
    return raw


def _fields(raw):
    pos = 0
    while pos < len(raw):
        if pos + 6 > len(raw):
            raise ValueError("Truncated field header")
        tag, size = struct.unpack_from("<4sH", raw, pos)
        pos += 6
        if tag == b"XXXX":
            if size != 4 or pos + 10 > len(raw):
                raise ValueError("Invalid extended field size")
            size, tag = struct.unpack_from("<I4s", raw, pos)
            pos += 10
        if pos + size > len(raw):
            raise ValueError(f"Truncated {tag!r} field")
        yield tag, raw[pos : pos + size]
        pos += size


def _text(fields, key=b"EDID"):
    return fields.get(key, b"").rstrip(b"\0").decode(errors="replace")


def _heights(v):
    if len(v) != 4 + 33 * 33 + 3:
        raise ValueError(f"Expected 1096 VHGT bytes, got {len(v)}")
    # First column accumulates northward. Each row then accumulates eastward.
    delta = (
        np.frombuffer(v, np.int8, 33 * 33, offset=4).reshape(33, 33).astype(np.float64)
    )
    delta[:, 0] = delta[:, 0].cumsum() + struct.unpack_from("<f", v)[0]
    h = delta.cumsum(axis=1) * 8
    if not np.isfinite(h).all():
        raise ValueError("Non-finite VHGT height")
    return h


def _ranges(terrain):
    for key in ("cell_range_x", "cell_range_y"):
        lo, hi = terrain[key]
        if type(lo) is not int or type(hi) is not int or hi < lo:
            raise ValueError(f"Expected inclusive integer limits for {key}")
        yield range(lo, hi + 1)


def _stitch(tiles, xs, ys):
    missing = sorted({(x, y) for x in xs for y in ys} - tiles.keys())
    if missing:
        raise ValueError(f"Missing LAND tiles: {missing}")
    grid = np.full((len(ys) * QUADS + 1, len(xs) * QUADS + 1), np.nan)
    for x in xs:
        for y in ys:
            i, j = (y - ys.start) * QUADS, (x - xs.start) * QUADS
            block = grid[i : i + 33, j : j + 33]
            tile = tiles[x, y]
            overlap = np.isfinite(block)
            if not np.array_equal(block[overlap], tile[overlap]):
                raise ValueError(f"LAND seam mismatch at {(x, y)}")
            block[:] = tile
    if not np.isfinite(grid).all():
        raise ValueError("Incomplete elevation grid")
    return np.flipud(grid).copy()


def _reference(d, fid, flags, xs, ys):
    x, y, z, *rot = struct.unpack("<6f", d[b"DATA"])
    coord = (math.floor(x / CELL), math.floor(y / CELL))
    if coord[0] not in xs or coord[1] not in ys:
        return None
    scale = struct.unpack("<f", d[b"XSCL"])[0] if b"XSCL" in d else 1.0
    if not all(map(math.isfinite, (x, y, z, *rot, scale))):
        raise ValueError(f"Non-finite reference {fid:08X}")
    base = struct.unpack("<I", d[b"NAME"])[0]
    return dict(
        form_id=f"{fid:08X}",
        base_id=f"{base:08X}",
        ref_name=_text(d),
        cell=coord,
        game_xyz=[x, y, z],
        rot_rad=rot,
        scale=scale,
        disabled=bool(flags & 0x800),
        persistent=bool(flags & 0x400),
        enable_parent=b"XESP" in d,
    )


def _survey(buf, terrain, *, regional_tiles=False, regional_refs=False):
    xs, ys = _ranges(terrain)
    world_name = terrain["worldspace"]
    world = None
    bases, cells, tiles = {}, {}, {}
    refs = []
    for tag, fid, w, c, start, end, flags in _read_records(buf, 0, len(buf)):
        if tag in BASE_TYPES:
            if not regional_tiles or regional_refs:
                bases[fid] = tag, start, end, flags
            continue
        if tag == b"WRLD":
            if _text(dict(_fields(_payload(buf, start, end, flags)))) == world_name:
                if world is not None:
                    raise ValueError(f"Ambiguous worldspace {world_name}")
                world = fid
            continue
        if w != world or tag not in (b"CELL", b"LAND", b"REFR"):
            continue
        if (tag == b"LAND" and c not in cells) or (regional_tiles and not regional_refs and tag == b"REFR"):
            continue
        d = dict(_fields(_payload(buf, start, end, flags)))
        # Tamriel's persistent reference container also carries XCLC (0, 0).
        # It has no LAND. Keep its children in the independent REFR pass.
        if tag == b"CELL" and b"XCLC" in d and not flags & 0x400:
            x, y = struct.unpack_from("<ii", d[b"XCLC"])
            if x in xs and y in ys:
                cell = dict(cell=[x, y], name=_text(d), form_id=f"{fid:08X}")
                if b"XCLW" in d:
                    level = struct.unpack("<f", d[b"XCLW"])[0]
                    # Preserve raw cell data, including sentinel values. This is
                    # not a channel boundary, water depth or flow measurement.
                    if math.isfinite(level):
                        cell["xclw_raw_gu"] = level
                cells[fid] = cell
        elif tag == b"LAND":
            coord = tuple(cells[c]["cell"])
            if coord in tiles or b"VHGT" not in d:
                raise ValueError(f"Duplicate or invalid LAND at {coord}")
            tiles[coord] = _heights(d[b"VHGT"])
            cells[c].update(land_id=f"{fid:08X}", compressed=bool(flags & COMPRESSED))
        elif tag == b"REFR" and b"DATA" in d and b"NAME" in d:
            # Persistent references can be stored in a world-level cell.
            ref = _reference(d, fid, flags, xs, ys)
            if ref is not None:
                refs.append(ref)
    if world is None:
        raise ValueError(f"Unknown worldspace {world_name}")
    if len(cells) != len(tiles):
        raise ValueError("Exterior cell missing LAND or duplicate coordinates")
    if regional_tiles:
        if len(tiles) != len(xs) * len(ys):
            raise ValueError("Incomplete regional survey")
        if not regional_refs:
            return tiles, list(cells.values())
    grid = tiles if regional_tiles else _stitch(tiles, xs, ys)
    resolved = {}
    for ref in refs:
        key = int(ref["base_id"], 16)
        if key not in resolved:
            info = dict(name="", model="", kind="UNKNOWN")
            if key in bases:
                tag, start, end, flags = bases[key]
                d = dict(_fields(_payload(buf, start, end, flags)))
                info.update(
                    name=_text(d),
                    model=_text(d, b"MODL").replace("\\", "/").lower(),
                    kind=tag.decode(),
                )
                if len(d.get(b"OBND", b"")) == 12:
                    info["bounds_gu"] = struct.unpack("<6h", d[b"OBND"])
            resolved[key] = info
        ref.update(resolved[key])
    return grid, refs, list(cells.values())


def _coverage(terrain, refs):
    xs, ys = _ranges(terrain)
    margin = float(terrain.get("min_margin_cells", 0))
    if not math.isfinite(margin) or margin < 0:
        raise ValueError("Invalid terrain.min_margin_cells")
    by_id = {r["form_id"]: r for r in refs}
    if len(by_id) != len(refs):
        raise ValueError("Duplicate REFR form ID")
    checked = {}
    for anchor in terrain.get("required_refs", []):
        fid = anchor["id"]
        ref = by_id.get(fid)
        if (
            fid in checked
            or ref is None
            or ref["name"] != anchor["base"]
            or ref["disabled"]
        ):
            raise ValueError(
                f"Missing, disabled, duplicate or mismatched landmark: {anchor}"
            )
        x, y, _ = ref["game_xyz"]
        distance = min(
            x / CELL - xs.start,
            xs.stop - x / CELL,
            y / CELL - ys.start,
            ys.stop - y / CELL,
        )
        # A sphere enclosing all OBND corners covers every possible rotation.
        clearance = distance
        if terrain.get("check_object_bounds"):
            if not ref.get("bounds_gu"):
                raise ValueError(f"Missing object bounds for {anchor['label']}")
            bounds = np.array(ref["bounds_gu"]).reshape(2, 3)
            radius = math.hypot(*np.abs(bounds).max(axis=0)) * abs(ref["scale"])
            clearance -= radius / CELL
        if clearance < margin:
            raise ValueError(
                f"{anchor['label']} has only {clearance:.3f} cells of margin"
            )
        checked[fid] = dict(
            label=anchor["label"],
            base=ref["name"],
            cell=ref["cell"],
            margin_cells=distance,
            clearance_cells=clearance,
            game_xyz=ref["game_xyz"],
        )
    return checked


def _digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def validate_base(out, spec):
    """Check stored survey integrity and binding to the current city spec."""
    terrain = spec["terrain"]
    meta = json.loads((out / "metadata.json").read_text(encoding="utf-8"))
    xs, ys = _ranges(terrain)
    expected = dict(
        city=spec["meta"]["slug"],
        worldspace=terrain["worldspace"],
        cell_range_x=terrain["cell_range_x"],
        cell_range_y=terrain["cell_range_y"],
        game_units_per_m=float(terrain.get("game_units_per_m", 70)),
        linear_scale_multiplier=float(spec["enlargement"]["linear_scale_multiplier"]),
        grid_shape_yx=[len(ys) * QUADS + 1, len(xs) * QUADS + 1],
        tiles_extracted=len(xs) * len(ys),
        origin_nw_game_xy=[xs.start * CELL, ys.stop * CELL],
        pixel_step_game_xy=[STEP, -STEP],
    )
    for key, value in expected.items():
        if meta.get(key) != value:
            raise ValueError(f"Stale or invalid terrain metadata: {key}")
    for name in ("height_gu.npy", "heightmap_16bit.png", "refs.json", "cells.json"):
        if _digest(out / name) != meta["sha256"][name]:
            raise ValueError(f"Survey file changed: {name}")
    refs = json.loads((out / "refs.json").read_text(encoding="utf-8"))
    if len(refs) != meta["refs_count"] or _coverage(terrain, refs) != meta["landmarks"]:
        raise ValueError("Stored landmarks do not match current specification")
    return meta


def extract_city_base(city_yaml: Path, esm_path: Path = DEFAULT_ESM) -> Path:
    spec = load_yaml(city_yaml)
    slug = spec["meta"]["slug"]
    terrain = spec["terrain"]
    xs, ys = _ranges(terrain)
    multiplier = float(spec["enlargement"]["linear_scale_multiplier"])
    units = float(terrain.get("game_units_per_m", 70))
    if not (
        math.isfinite(multiplier)
        and math.isfinite(units)
        and multiplier > 0
        and units > 0
        and spec["enlargement"]["uniform_xyz_scale"] is True
    ):
        raise ValueError("Need a positive, uniform XYZ scale")
    with (
        esm_path.open("rb") as f,
        mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as buf,
    ):
        grid, refs, cells = _survey(buf, terrain)
    landmarks = _coverage(terrain, refs)
    zmin, zmax = float(grid.min()), float(grid.max())
    span = zmax - zmin
    h16 = np.rint((grid - zmin) * (65535 / (span or 1))).astype(np.uint16)
    meta = dict(
        city=slug,
        worldspace=terrain["worldspace"],
        source=esm_path.name,
        cell_range_x=terrain["cell_range_x"],
        cell_range_y=terrain["cell_range_y"],
        tiles_extracted=len(xs) * len(ys),
        shared_edges_checked=2 * len(xs) * len(ys) - len(xs) - len(ys),
        grid_shape_yx=list(grid.shape),
        origin_nw_game_xy=[xs.start * CELL, ys.stop * CELL],
        pixel_step_game_xy=[STEP, -STEP],
        game_units_per_m=units,
        vanilla_cell_size_m=CELL / units,
        linear_scale_multiplier=multiplier,
        expanded_width_m=len(xs) * CELL * multiplier / units,
        expanded_height_m=len(ys) * CELL * multiplier / units,
        z_min_game_units=zmin,
        z_max_game_units=zmax,
        z_span_expanded_m=span * multiplier / units,
        refs_count=len(refs),
        unknown_bases=sum(r["kind"] == "UNKNOWN" for r in refs),
        landmarks=landmarks,
    )
    out = ROOT / "pipeline" / "cities" / slug / "base"
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        np.save(stage / "height_gu.npy", grid)
        png = stage / "heightmap_16bit.png"
        Image.fromarray(h16).save(png)
        with Image.open(png) as image:
            decoded = np.array(image, dtype=float) * span / 65535 + zmin
        error = float(np.max(np.abs(decoded - grid)))
        if error > span / 131070 + 1e-8:
            raise ValueError("PNG quantization exceeds half a level")
        meta["png_max_error_gu"] = error
        for name, data in (("refs", refs), ("cells", cells)):
            (stage / f"{name}.json").write_text(
                json.dumps(data, allow_nan=False, indent=2 if name != "refs" else None)
                + "\n",
                encoding="utf-8",
            )
        meta["sha256"] = {file.name: _digest(file) for file in sorted(stage.iterdir())}
        (stage / "metadata.json").write_text(
            json.dumps(meta, allow_nan=False, indent=2) + "\n", encoding="utf-8"
        )
        validate_base(stage, spec)
        for file in sorted(stage.iterdir(), key=lambda p: p.name == "metadata.json"):
            file.replace(out / file.name)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python engine/adapters/skyrim.py cities/<slug>/city.yaml"
        )
    print("Extracted Skyrim base to", extract_city_base(Path(sys.argv[1])))
