"""Visible water, using synthetic ground only."""

import unittest

import numpy as np

from engine import water as w


class WaterTests(unittest.TestCase):
    def slope(self):
        """A pool at 10 m, a ragged rock face and a pool at 0 m."""
        row = np.concatenate([np.full(10, 7.0), np.linspace(7, -3, 20), np.full(20, -3.0)])
        g = np.tile(row[:, None], (1, 30))
        g[:, [0, 1, 28, 29]] = 15
        return g, np.full(30, 9)

    def test_fall_joins_both_pools(self):
        g, lip = self.slope()
        top = w.pour(g, 10.0, 0.0, lip, 1.0, 4.0, 0.4)
        wet = top > g
        self.assertTrue((top[:10, 2:28] == 10).all())
        self.assertTrue((top[-5:, 2:28] == 0).all())
        ids, _ = w.label(wet)
        self.assertEqual(ids[0, 15], ids[-1, 15])
        self.assertGreater(ids[0, 15], 0)

    def test_fall_stays_between_pool_levels_and_off_dry_banks(self):
        g, lip = self.slope()
        top = w.pour(g, 10.0, 0.0, lip, 1.0, 4.0, 0.4)
        self.assertLessEqual(top.max(), 10)
        self.assertGreaterEqual(top.min(), 0)
        self.assertFalse((top > g)[:, [0, 29]].any())

    def test_flow_conserves_water_round_an_island(self):
        wet = np.ones((21, 60), bool)
        wet[8:13, 25:35] = False
        depth = np.where(wet, 2.0, 0)
        a, b = np.zeros_like(wet), np.zeros_like(wet)
        a[:, 0], b[:, -1] = True, True
        v, head = w.flow(depth, wet, a, b)
        through = (v[0] * depth).sum(axis=0)
        np.testing.assert_allclose(through[2:-2], through[10], rtol=1e-6)
        self.assertGreater(through[10], 0)
        # Mirror-image arms carry the same flow.
        q = (v[0] * depth)[:, 30]
        self.assertAlmostEqual(q[:8].sum(), q[13:].sum())
        self.assertTrue(np.all(np.diff(head[2]) <= 1e-9))

    def test_stream_hugs_the_ground(self):
        g = np.add.outer(np.zeros(20), np.linspace(30, 0, 40))
        top = w.ribbon([[0, 10], [39, 10]], g.shape, (0, 0), 1.0, 3.0, 0.4, g)
        on = np.isfinite(top)
        self.assertTrue(on[10].all())
        self.assertFalse(on[2].any())
        self.assertLessEqual((top - g)[on].max(), 0.4 + 1e-9)

    def test_quads_skip_unused_corners(self):
        use = np.ones((3, 3), bool)
        use[0, 0] = False
        self.assertEqual(len(w.quads(use)), 6)


if __name__ == "__main__":
    unittest.main()
