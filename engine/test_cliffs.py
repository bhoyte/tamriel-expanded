"""Rock shapes, archive reading and route search, using synthetic inputs only."""

import unittest

import numpy as np

from engine import cliffs
from engine.adapters import meshes


class CliffTests(unittest.TestCase):
    def test_lz4_block_with_overlap(self):
        out = bytearray()
        meshes.lz4_block(bytes([0x35]) + b"abc" + bytes([3, 0, 0x10]) + b"z", out)
        self.assertEqual(bytes(out), b"abcabcabcabcz")

    def test_heading_is_clockwise(self):
        north = cliffs.turn(np.array([0, 0, np.pi / 2])) @ [0, 1, 0]
        np.testing.assert_allclose(north, [1, 0, 0], atol=1e-12)

    def test_heading_applies_before_tilt(self):
        r = cliffs.turn(np.array([np.pi / 2, 0, np.pi / 2]))
        np.testing.assert_allclose(r @ [1, 0, 0], [0, 0, 1], atol=1e-12)

    def test_speckle_covers_triangle(self):
        p = cliffs.speckle(np.array([[[0, 0, 0], [4, 0, 0], [0, 4, 4.0]]]), 0.5)
        q = np.array([1.1, 1.3, 1.3])
        self.assertLess(np.linalg.norm(p - q, axis=1).min(), 0.5)
        np.testing.assert_allclose(p[:, 2], p[:, 1])

    def block(self):
        rel = np.full((120, 160), -np.inf)
        rel[0:90, 76:84] = 5  # A wall with a gap at the north end
        return dict(rel=rel, ground=np.zeros(rel.shape), owner=np.where(rel > 0, 0, -1),
                    names=[["Wall", "1"]], low=np.zeros(2), step=0.5)

    def test_clearance_reports_rock(self):
        x = np.linspace(5, 75, 141)
        got = cliffs.clearance(self.block(), x - 5, np.column_stack([x, x * 0 + 20]), 3, 0.5)
        self.assertAlmostEqual(got["blocked_m"], 4, delta=1)
        self.assertEqual(got["pieces"], [["Wall", "1"]])

    def test_footprint_reports_share_and_piece(self):
        x, y = np.meshgrid(np.linspace(30, 50, 41), np.linspace(10, 20, 41))
        got = cliffs.footprint(self.block(), np.stack([x, y], -1), 0.5)
        self.assertAlmostEqual(got["covered_pct"], 20, delta=3)
        self.assertEqual((got["tallest_m"], got["pieces"]), (5, [["Wall", "1"]]))
        clear = cliffs.footprint(self.block(), np.stack([x - 25, y], -1), 0.5)
        self.assertEqual((clear["covered_pct"], clear["pieces"]), (0, []))

    def test_search_goes_round_the_wall(self):
        c = dict(cell_m=4, grade=0.13, clear_m=2, rock_m=0.5, turn_cost=20)
        start, stop, east = [10, 14, 0], [70, 14, 0], [1, 0]
        p = cliffs.search(self.block(), lambda q: q[:, 0] > 0, start, stop, east, c)
        self.assertGreater(p[:, 1].max(), 46)
        line = cliffs.ease(p, start, stop, east, 2, 0.6)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        self.assertEqual(cliffs.clearance(self.block(), d, line, 1.5, 0.5)["blocked_m"], 0)

    def test_search_refuses_a_closed_wall(self):
        r = self.block()
        r["rel"][:, 76:84] = 5
        c = dict(cell_m=4, grade=0.13, clear_m=2, rock_m=0.5, turn_cost=20)
        with self.assertRaises(ValueError):
            cliffs.search(r, lambda q: q[:, 0] > 0, [10, 14, 0], [70, 14, 0], [1, 0], c)


if __name__ == "__main__":
    unittest.main()
