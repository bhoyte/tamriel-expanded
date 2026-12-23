import unittest

import numpy as np

from engine import landfacts as lf

flat = lambda x, y: np.zeros(np.broadcast(x, y).shape)
wall_south = lambda x, y: np.where(np.broadcast_to(y, np.broadcast(x, y).shape) < -100, 100.0, 0.0)
wall_north = lambda x, y: np.where(np.broadcast_to(y, np.broadcast(x, y).shape) > 100, 100.0, 0.0)
ONE = np.array([0.0]), np.array([0.0])


class Sun(unittest.TestCase):
    def test_noon_height_and_bearing(self):
        up, way = lf.sun(45, -23.44, 0)
        self.assertAlmostEqual(float(up), 21.56, 2)
        self.assertAlmostEqual(float(way) % 360, 180, 2)

    def test_morning_sun_is_in_the_east(self):
        self.assertAlmostEqual(float(lf.sun(45, 0, -6)[1]), 90, 1)

    def test_flat_ground_gets_the_whole_day(self):
        hours, plain = lf.sun_hours(flat, *ONE, 45, 0)
        self.assertAlmostEqual(float(hours[0]), plain)
        self.assertAlmostEqual(plain, 12, delta=0.2)

    def test_only_a_wall_on_the_sunny_side_shades(self):
        plain = lf.sun_hours(flat, *ONE, 45, -23.44)[1]
        self.assertLess(lf.sun_hours(wall_south, *ONE, 45, -23.44)[0][0], 2)
        self.assertAlmostEqual(lf.sun_hours(wall_north, *ONE, 45, -23.44)[0][0], plain)

    def test_shade_season(self):
        self.assertEqual(lf.shade_season(flat, *ONE, 45)[0][0], 0)
        days, run = lf.shade_season(wall_south, *ONE, 60)
        self.assertTrue(60 < days[0] < 200)
        self.assertEqual(days[0], run[0])


class Ground(unittest.TestCase):
    def test_flood_stays_out_of_a_hollow_behind_a_bank(self):
        z = np.array([[-2.0, 0.5, 3.0, 0.5, 3.0]])
        wet = z < 0
        self.assertEqual(lf.flooded(z, wet, 1, wet).tolist(), [[3.0, 0.5, 0.0, 0.0, 0.0]])

    def test_rise_in_a_pool_does_not_fill_the_canyon_below_its_fall(self):
        # Pool, its bank, then a rock face dropping to a lower pool with low ground beside it.
        z = np.array([[0.5, -2.0, -2.0, -9.0, -20.0, -30.0, -35.0, -30.0, 0.5]])
        wet = np.array([[False, True, True, False, False, False, True, False, False]])
        start = wet & (z > -5)
        self.assertEqual(lf.beside(z, wet, start).tolist(), [[True, True, True, False, False, False, False, False, False]])

    def test_way_out_follows_the_open_strip(self):
        y, x = np.meshgrid(np.arange(120, -121, -2.0), np.arange(-120, 121, 2.0), indexing="ij")
        ground = (np.hypot(x, y) < 45) | ((np.abs(y) < 6) & (x > 0))
        self.assertTrue(set(lf.way_out(ground, x, y, (0, 0), 100)) <= {80, 90})
        self.assertTrue(lf.way_out(ground, x, y, (0, 0), 100))

    def test_a_ridge_hides_what_is_behind_it(self):
        ridge = lambda x, y: np.where(np.abs(x - 50) < 5, 10.0, 0.0)
        eye = np.array([0, 0, 1.6])
        self.assertFalse(lf.seen(ridge, eye, np.array([100, 0, 5.0])))
        self.assertTrue(lf.seen(ridge, eye, np.array([100, 0, 40.0])))


if __name__ == "__main__":
    unittest.main()
