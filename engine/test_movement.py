import unittest

import numpy as np

from engine import movement as m

FOOT = dict(steepest_pct=40, comfortable_pct=15)


def ground(z, wet=None):
    """A small patch with 1 m cells, without reading the survey."""
    g = object.__new__(m.Ground)
    g.step, g.z = 1.0, np.asarray(z, float)
    g.wet = np.zeros(g.z.shape, bool) if wet is None else wet
    g.free, g.deck, g.flood = ~g.wet, np.zeros(g.z.shape, bool), np.zeros(g.z.shape)
    g.slope = np.zeros(g.z.shape)
    g.xy = np.stack(np.meshgrid(np.arange(g.z.shape[1]), -np.arange(g.z.shape[0])), -1).astype(float)
    return g


class Movement(unittest.TestCase):
    def test_a_path_goes_round_water_and_over_a_deck(self):
        wet = np.zeros((9, 9), bool)
        wet[:8, 4] = True
        g = ground(np.full((9, 9), 2.0), wet)
        cost, back = g.reach([0], FOOT)
        round_ = m.describe(g, g.path(back[0], 8))
        self.assertGreater(round_["length_m"], 14)
        g = ground(np.full((9, 9), 2.0), wet)
        p = m.even([[3.0, 0.0], [5.0, 0.0]])
        g.lay(p, np.full(len(p), 2.0), 1)
        cost, back = g.reach([0], FOOT)
        over = m.describe(g, g.path(back[0], 8))
        self.assertEqual(over["length_m"], 8)
        self.assertGreater(over["on_deck_m"], 0)

    def test_no_path_up_ground_that_is_too_steep(self):
        z = np.zeros((3, 6))
        z[:, 3:] = 5
        cost, _ = ground(z).reach([0], FOOT)
        self.assertFalse(np.isfinite(cost[0, 5]))

    def test_the_steepest_ground_that_cannot_be_avoided(self):
        g = ground(np.zeros((30, 30)))
        g.slope[:, 15] = 20
        g.slope[25:, 15] = 9
        self.assertEqual(m.gentlest(g, 0, 29), 9)
        g.slope[25:, 15] = 25
        self.assertEqual(m.gentlest(g, 0, 29), 20)

    def test_flooding_uses_the_flood_map_on_ground_and_height_on_a_deck(self):
        g = ground(np.full((1, 4), 0.5))
        self.assertIsNone(m.cut_at(g, np.arange(4)))  # Low, but not joined to the river.
        g.flood[0, 2] = 3
        self.assertEqual(m.cut_at(g, np.arange(4)), 3)
        g.z[0, 1], g.deck[0, 1] = 1.4, True
        self.assertEqual(m.cut_at(g, np.arange(4)), 2)

    def test_places_on_two_sides_of_an_island_draw_from_different_arms(self):
        wet = np.zeros((12, 12), bool)
        wet[1:3] = wet[8:10] = True
        g = ground(np.zeros((12, 12)), wet)
        got = m.arms(g, [-1, 12, -12, 1], dict(marker=[5, -3], forge=[5, -11], mill=[5, -7]))
        self.assertNotEqual(got["marker"], got["forge"])
        self.assertEqual(got["mill"], got["forge"])
        wet[1:10, 0] = True
        with self.assertRaises(ValueError):
            m.arms(ground(np.zeros((12, 12)), wet), [-1, 12, -12, 1], dict(marker=[5, -3]))

    def test_a_meeting_point_needs_three_kinds_of_traffic(self):
        g = ground(np.zeros((40, 40)))
        g.slope[:] = 0
        cfg = dict(meet_m=3, pinch_apart_m=25, clear_pct=30)
        line = lambda a, b, k: dict(kind=k, passes_a_day=2, line_m=[[*a, 0], [*b, 0]])
        two = [line((0, -20), (39, -20), "carts"), line((20, 0), (20, -39), "water")]
        self.assertEqual(m.pinches(g, two, cfg), [])
        three = two + [line((0, 0), (39, -39), "boards")]
        got = m.pinches(g, three, cfg)
        self.assertEqual(len(got), 1)
        self.assertLess(np.hypot(got[0]["at_m"][0] - 20, got[0]["at_m"][1] + 20), 6)


if __name__ == "__main__":
    unittest.main()
