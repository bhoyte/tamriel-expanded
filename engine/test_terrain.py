"""Landscape preparation, using synthetic ground only."""

import unittest

import numpy as np

from engine import terrain as t
from engine.adapters import skyrim as sk
from engine.schema import load_yaml


class TerrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = load_yaml(sk.ROOT / "cities/riverwood/city.yaml")["terrain"]["landscape"]

    def test_upsample_keeps_survey_points(self):
        z = np.random.default_rng(1).normal(size=(9, 9)).cumsum(0)
        np.testing.assert_allclose(t.upsample(z, 33)[::4, ::4], z, atol=1e-9)

    def test_water_gathers_downhill(self):
        z = np.tile(np.arange(6.0)[:, None], (1, 5))
        to, slope = t.receivers(z, 2.0)
        total = t.drainage(to, 4.0).reshape(z.shape)
        self.assertAlmostEqual(slope[3, 2], 0.5)
        np.testing.assert_allclose(total[0], 24)
        np.testing.assert_allclose(total.sum(axis=1)[-1], 20)

    def test_varied_channels_still_run_downhill(self):
        rng = np.random.default_rng(3)
        z = rng.random((40, 40)) + np.arange(40)[:, None] * 0.3
        to, _ = t.receivers(z, 1.0, rng)
        moved = to != np.arange(z.size)
        self.assertTrue(np.all(z.ravel()[to[moved]] < z.ravel()[moved]))
        roots = ~moved
        self.assertAlmostEqual(t.drainage(to, 1.0)[roots].sum(), z.size)

    def test_loops_fail(self):
        with self.assertRaises(ValueError):
            t.drainage(np.array([1, 0]), 1.0)

    def test_erosion_leaves_water_level_and_repeats(self):
        i, j = np.mgrid[:61, :61]
        z = 0.6 * i + 2 * np.sin(j / 7)
        water = i < 4
        cfg = {**self.cfg["erosion"], "noise_cells": 6}
        a, _ = t.erode(z, 1.3, water, cfg)
        b, _ = t.erode(z, 1.3, water, cfg)
        np.testing.assert_array_equal(a, b)
        self.assertLess((a - z)[~water].mean(), 0)

    def test_height_encoding(self):
        code = t.stored(np.array([193.0, 194.0, 192.99]), 193, 128)
        self.assertEqual(code.tolist(), [32768, 32868, 32767])
        with self.assertRaises(ValueError):
            t.stored(np.array([600.0]), 193, 128)

    def test_paint_weights_fill_every_cell(self):
        n = 40
        z = np.add.outer(np.linspace(0, 60, n), np.zeros(n))
        road = np.zeros((n, n))
        road[:, 20] = 1
        wet = np.zeros((n, n), bool)
        wet[0] = True
        bank = np.arange(n)[:, None] * np.ones(n)
        paint = t.surfaces(z, z, 1.3, np.ones((n, n)), road, wet, bank, {**self.cfg["paint"], "patch_cells": 8})
        self.assertTrue((sum(v.astype(int) for v in paint.values()) == 255).all())
        self.assertTrue((paint["Mud"][0] == 255).all())

    def test_turned_footprint(self):
        ref = dict(bounds_gu=[-10, -2, 0, 10, 2, 5], scale=1.0, rot_rad=[0, 0, np.pi / 2], game_xyz=[20, -20, 0])
        mask = t.rasterise([ref], (41, 41), np.zeros(2), 1.0, 1.0)
        self.assertTrue(mask[29, 20] and mask[11, 20])
        self.assertFalse(mask[20, 26])


if __name__ == "__main__":
    unittest.main()
