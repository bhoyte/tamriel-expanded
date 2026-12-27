"""python -m unittest engine.test_infill"""

import unittest

import numpy as np

from engine import infill
from engine.landfacts import sun_hours
from engine.plots import box
from engine.test_plots import field


class Infill(unittest.TestCase):
    def test_a_building_closes_the_ground_but_not_a_deck(self):
        g = field()
        g.free = np.ones(g.z.shape, bool)
        g.deck[20, 20] = True
        infill.stand(g, [box((10, 10), 0, (20, -20))])
        self.assertFalse(g.free[22, 22])
        self.assertTrue(g.free[20, 20])
        self.assertTrue(g.free[40, 40])

    def test_wall_gaps(self):
        a, b = (dict(id=n, burns_easily=True, footprint_m=box((10, 10), 0, (x, 0)).tolist()) for n, x in (("a", 0), ("b", 16)))
        self.assertEqual(infill.walls([a, b]), [dict(a="a", b="b", gap_m=6.0, both_burn=True)])

    def test_a_neighbour_to_the_south_takes_the_winter_sun(self):
        flat = lambda x, y: np.zeros(np.shape(x))
        south = dict(id="n", kind="home", footprint_m=box((40, 8), 0, (0, -14)).tolist())
        at = np.array([0.0]), np.array([0.0])
        hours = lambda skip: sun_hours(infill.with_roofs(flat, [south], dict(home=9, store=4), skip), *at, 45, -23.44)[0][0]
        self.assertLess(hours("other"), hours("n") - 2)  # A building does not shade itself.


if __name__ == "__main__":
    unittest.main()
