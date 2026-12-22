"""River size, lore distances and lake routing, using synthetic inputs only."""

import unittest

import numpy as np

from engine import hinterland as h

CURVE = dict(coefficient=7.67, exponent=0.52)


class HinterlandTests(unittest.TestCase):
    def test_width_curve_inverts(self):
        self.assertAlmostEqual(h.bankfull_width(h.SQ_MILE, CURVE), 7.67 * 0.3048)
        self.assertAlmostEqual(h.bankfull_width(h.area_for_width(35, CURVE), CURVE), 35)

    def test_journey_range(self):
        low, high = h.journey(dict(hours=[3, 5], speed_km_h=[4, 6], straight_game_m=300, winding=1.5))
        self.assertAlmostEqual(low, 12 / 0.45)
        self.assertAlmostEqual(high, 100)

    def test_crest_depth_matches_critical_flow(self):
        depth = float(h.crest_depth(17.05, 10))
        self.assertAlmostEqual(h.CREST, 1.705, 3)
        self.assertAlmostEqual(h.CREST * 10 * depth**1.5, 17.05)

    def test_lake_keeps_steady_flow_steady(self):
        np.testing.assert_allclose(h.lake(np.full(30, 5.0), 1e7, 50), 5, rtol=1e-6)

    def test_lake_conserves_water_and_softens_floods(self):
        q = np.full(730, 4.0)
        q[100:110] = q[465:475] = 60
        out = h.lake(q, 1e8, 70)
        self.assertAlmostEqual(out.mean(), q.mean(), 3)
        self.assertLess(out.max(), 60)
        self.assertGreater(out.min(), 3)


if __name__ == "__main__":
    unittest.main()
