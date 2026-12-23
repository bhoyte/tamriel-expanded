import unittest

import numpy as np

from engine import roads

CFG = dict(fill_run=1.5, cut_run=1.0)
RULES = dict(rest_interval_m=5000, rest_length_m=14, rest_grade_pct=0.5, grade_change_pct_m=0.8, station_m=2)


def grid(n=121, step=0.5):
    y, x = np.mgrid[0:n, 0:n] * step
    return x, y


class Roads(unittest.TestCase):
    def straight(self, z):
        x = np.arange(5, 56, 1.0)
        return dict(xy=np.column_stack([x, x * 0 + 30]), z=x * 0 + z)

    def test_carve_fills_and_slopes_back(self):
        x, y = grid()
        new = roads.carve(np.zeros(x.shape), x, y, [self.straight(2.0)], 3, CFG)
        mid = new[:, 60]
        off = abs(y[:, 60] - 30)
        np.testing.assert_allclose(mid[off <= 3], 2, atol=0.01)  # Line samples are 0.5 m apart
        np.testing.assert_allclose(mid[off == 4.5], 1, atol=0.02)
        np.testing.assert_allclose(mid[off >= 6.5], 0, atol=1e-6)

    def test_carve_cuts_more_steeply_than_it_fills(self):
        x, y = grid()
        new = roads.carve(np.full(x.shape, 5.0), x, y, [self.straight(3.0)], 3, CFG)
        off = abs(y[:, 60] - 30)
        np.testing.assert_allclose(new[:, 60][off == 4], 4, atol=0.02)
        np.testing.assert_allclose(new[:, 60][off >= 5.5], 5, atol=1e-6)

    def test_joining_road_does_not_damage_the_street(self):
        x, y = grid()
        up = np.arange(30, 56, 1.0)
        side = dict(xy=np.column_stack([up * 0 + 30, up]), z=2 + (up - 30) * 0.3)
        new = roads.carve(np.zeros(x.shape), x, y, [self.straight(2.0), side], 3, CFG)
        np.testing.assert_allclose(new[60, 20:100], 2, atol=0.05)
        self.assertAlmostEqual(new[100, 60], 8, delta=0.2)

    def test_level_keeps_the_cart_grade(self):
        xy = np.column_stack([np.arange(0, 201, 1.0), np.zeros(201)])
        hill = lambda p: 6 * np.exp(-(((p[..., 0] - 100) / 25) ** 2))
        d, z, delta, step = roads.level(hill, xy, 4.8, (0.0, 0.0), 7.5, 2, RULES)
        self.assertLessEqual((abs(np.diff(z)) / step).max(), 0.075 + 1e-6)
        self.assertLess(abs(delta).max(), 3)
        with self.assertRaises(ValueError):
            roads.level(hill, xy, 4.8, (0.0, 30.0), 7.5, 2, RULES)

    def test_rounded_keeps_both_ends(self):
        corner = np.array([[0, 0], [40, 0], [40, 40]], float)
        p, wide = roads.rounded(corner, 4), roads.rounded(corner, 8)
        np.testing.assert_allclose(p[[0, -1]], [[0, 0], [40, 40]], atol=1e-6)
        self.assertGreater(roads.radius(wide)[3:-3].min(), 1.5 * roads.radius(p)[3:-3].min())


if __name__ == "__main__":
    unittest.main()
