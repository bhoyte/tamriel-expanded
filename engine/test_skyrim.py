"""Synthetic Skyrim SE survey tests. No installed game or project data required."""

import json
import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import Image

from engine.adapters import skyrim as sk


def field(tag, data):
    return struct.pack("<4sH", tag, len(data)) + data


def record(tag, fid, data, flags=0):
    if flags & sk.COMPRESSED:
        data = struct.pack("<I", len(data)) + zlib.compress(data)
    return struct.pack("<4sIII8x", tag, len(data), flags, fid) + data


def group(kind, label, children):
    return struct.pack("<4sIII8x", b"GRUP", 24 + len(children), label, kind) + children


def fixture():
    # Two cells west and east of x=0. The plane rises north and falls east.
    children = b""
    for x in [-1, 0]:
        cell = x + 4
        children += record(b"CELL", cell, field(b"XCLC", struct.pack("<ii", x, -1)))
        data = np.full((33, 33), -1, dtype=np.int8)
        data[:, 0] = 2
        data[0, 0] = -1
        vhgt = struct.pack("<f", 1.25 - x * 32) + data.tobytes() + bytes(3)
        land = record(
            b"LAND", cell + 10, field(b"VHGT", vhgt), sk.COMPRESSED if x else 0
        )
        children += group(6, cell, group(9, cell, land))

    def ref(fid, x, flags):
        fields = field(b"NAME", struct.pack("<I", 33)) + field(
            b"DATA", struct.pack("<6f", x, -128, 20, 0, 0, 0)
        )
        return record(b"REFR", fid, fields, flags)

    # Persistent container shares XCLC with a real exterior but has no LAND.
    children += record(b"CELL", 90, field(b"XCLC", struct.pack("<ii", 0, -1)), 0x400)
    children += group(
        6,
        90,
        group(
            8,
            90,
            ref(50, -1, 0x400 | sk.COMPRESSED)
            + ref(51, 4096, 0)
            + ref(52, 0, sk.DELETED),
        ),
    )
    world = record(b"WRLD", 1, field(b"EDID", b"Test\0")) + group(1, 1, children)
    other = record(b"WRLD", 2, field(b"EDID", b"Other\0")) + group(1, 2, ref(53, 0, 0))
    return world + other + record(b"STAT", 33, field(b"EDID", b"Bridge\0"))


class SurveyTest(unittest.TestCase):
    def setUp(self):
        self.terrain = dict(
            worldspace="Test",
            cell_range_x=[-1, 0],
            cell_range_y=[-1, -1],
            required_refs=[dict(id="00000032", base="Bridge", label="Crossing")],
        )

    def test_compressed_and_plain_orientation_and_persistence(self):
        grid, refs, cells = sk._survey(fixture(), self.terrain)
        y, x = np.indices((33, 65))
        np.testing.assert_array_equal(grid, (32.25 + 2 * (32 - y) - x) * 8)
        self.assertEqual(len(cells), 2)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["cell"], (-1, -1))
        self.assertTrue(refs[0]["persistent"])
        self.assertEqual(refs[0]["name"], "Bridge")

    def test_missing_and_mismatched_edges(self):
        tile = np.zeros((33, 33))
        with self.assertRaisesRegex(ValueError, "Missing LAND"):
            sk._stitch({(0, 0): tile}, range(2), range(1))
        for x, y in [(1, 0), (0, 1)]:
            with self.assertRaisesRegex(ValueError, "seam"):
                sk._stitch({(0, 0): tile, (x, y): tile + 8}, range(x + 1), range(y + 1))

    def test_bad_payloads(self):
        for raw in (b"", bytes(5), bytes(4) + zlib.compress(b"X")):
            with self.assertRaises(ValueError):
                sk._payload(raw, 0, len(raw), sk.COMPRESSED)
        with self.assertRaises(ValueError):
            sk._heights(bytes(1095))
        with self.assertRaises(ValueError):
            list(sk._read_records(b"GRUP" + bytes(20), 0, 24))
        ext = field(b"XXXX", struct.pack("<I", 3)) + b"EDID\0\0abc"
        self.assertEqual(dict(sk._fields(ext)), {b"EDID": b"abc"})
        with self.assertRaises(ValueError):
            list(sk._fields(ext[:-1]))

    def test_coverage(self):
        _, refs, _ = sk._survey(fixture(), self.terrain)
        with self.assertRaisesRegex(ValueError, "landmark"):
            sk._coverage(self.terrain, [])
        for change in (dict(disabled=True), dict(name="Other")):
            with self.assertRaisesRegex(ValueError, "landmark"):
                sk._coverage(self.terrain, [refs[0] | change])
        with self.assertRaisesRegex(ValueError, "margin"):
            sk._coverage(self.terrain | dict(min_margin_cells=0.1), refs)
        bounded = self.terrain | dict(check_object_bounds=True)
        with self.assertRaisesRegex(ValueError, "Missing object bounds"):
            sk._coverage(bounded, refs)
        refs[0].update(bounds_gu=[-32, -32, -1, 32, 32, 1], scale=3)
        with self.assertRaisesRegex(ValueError, "margin"):
            sk._coverage(bounded, refs)

    def test_saved_survey_and_stale_files(self):
        spec = dict(
            meta=dict(slug="test"),
            terrain=self.terrain,
            enlargement=dict(linear_scale_multiplier=2, uniform_xyz_scale=True),
        )
        with TemporaryDirectory() as tmp, patch.object(sk, "ROOT", Path(tmp)):
            path = Path(tmp) / "city.yaml"
            path.write_text(json.dumps(spec), encoding="utf-8")
            source = Path(tmp) / "synthetic.bin"
            source.write_bytes(fixture())
            out = sk.extract_city_base(path, source)
            meta = sk.validate_base(out, spec)
            with Image.open(out / "heightmap_16bit.png") as im:
                self.assertEqual(im.getextrema(), (0, 65535))
                self.assertEqual(im.getpixel((0, 0)), 65535)
            self.assertEqual(meta["origin_nw_game_xy"], [-4096, 0])
            self.terrain["cell_range_y"] = [-2, -1]
            with self.assertRaisesRegex(ValueError, "Stale"):
                sk.validate_base(out, spec)
            self.terrain["cell_range_y"] = [-1, -1]
            (out / "refs.json").write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "changed"):
                sk.validate_base(out, spec)
