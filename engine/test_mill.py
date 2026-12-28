import copy
import unittest

import numpy as np

from engine.mill import depth, flood_rise, mill

RIVER = dict(width_m=45, slope=0.002, roughness=0.035)
MILL = dict(arms_m=dict(mill=30, far=28), island_m=217, below_head_m=78, mill_weir_m=1.35, far_weir=dict(high_m=0.4, open_m=9), wheel=dict(across_m=5, wide_m=2.4, paddle_m=0.6, efficiency=0.2))


class ArmMill(unittest.TestCase):
    def test_a_real_river_comes_out_right(self):
        """The St. Croix at Vanceboro: 21.3 m3/s, 40 m wide, 0.58 m deep."""
        self.assertAlmostEqual(float(depth(21.3, 40, RIVER)), 0.58, delta=0.06)

    def test_the_arm_never_takes_more_than_the_river(self):
        flow = np.array([2.0, 6, 16, 70, 140])
        arm = mill(flow, RIVER, MILL)["arm"]
        self.assertTrue(((arm > 0) & (arm < flow)).all())

    def test_the_far_weir_adds_fall(self):
        bare = copy.deepcopy(MILL)
        bare["far_weir"]["high_m"] = 0
        flow = np.array([16.0])
        self.assertGreater(mill(flow, RIVER, MILL)["drop"][0], mill(flow, RIVER, bare)["drop"][0])

    def test_the_drop_is_spent_once(self):
        """What the water keeps as depth on the paddles, plus what it spends on speed, can't be more than it had."""
        for wide in (2.4, 3.6):
            m = copy.deepcopy(MILL)
            m["wheel"]["wide_m"] = wide
            x = mill(np.array([4.0, 9, 16.39, 40, 90]), RIVER, m)
            self.assertTrue((x["sheet"] + x["speed"] ** 2 / 19.62 <= x["level"] + 1e-6).all())

    def test_a_flood_that_only_fills_the_channel_matches_the_plain_sum(self):
        wet = np.ones(90, bool)  # 45 m of river, no banks
        rise = flood_rise(100.0, np.full(90, -1.0), wet, 0.6, RIVER, 0.06)
        self.assertAlmostEqual(rise + 0.6, float(depth(100.0, 45, RIVER)), delta=0.01)


if __name__ == "__main__":
    unittest.main()
