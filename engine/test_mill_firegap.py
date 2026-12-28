"""Tests for the mill's river and the heat between buildings."""

import unittest

import numpy as np

from engine import firegap, helgen, mill


def wall(x, facing, wide=6.0, high=3.0, n=30):
    """A flat wall at x, centred on y = 0, split into small patches."""
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    spots = np.column_stack([np.full(n * n, x), (u.ravel() - 0.5) * wide, v.ravel() * high])
    return spots, np.tile([facing, 0.0], (n * n, 1)), np.full(n * n, wide * high / n**2), np.ones(n * n, bool)


SPOT = dict(out=[-1.0, 0.0], right=[0.0, 1.0])


class Heat(unittest.TestCase):
    def test_a_line_folded_back_on_itself_is_no_bend(self):
        turn = np.linspace(0, np.pi, 26)
        self.assertAlmostEqual(helgen.bends(8 * np.column_stack([np.cos(turn), np.sin(turn)])).min(), 8, places=1)
        out = np.column_stack([np.r_[np.arange(20.0), np.arange(19.0, 0, -1)], np.zeros(39)])
        self.assertEqual(helgen.bends(out).min(), 0)

    def test_rock_under_the_fill_does_not_block_the_road(self):
        stones = dict(box=[0, 0, 40, 40], step=0.5, rel=np.full((80, 80), 2.0), top=np.full((80, 80), 2.0))
        xy = np.column_stack([np.arange(5.0, 30), np.full(25, 20.0)])
        self.assertEqual(helgen.boulders(stones, xy, np.full(25, 3.0), 3.6).max(), 0)
        self.assertEqual(helgen.boulders(stones, xy, np.zeros(25), 3.6).max(), 2)

    def test_it_matches_the_textbook_figure_for_two_facing_walls(self):
        far = 5.0
        a, b = 3 / far, 1.5 / far
        f = 2 / np.pi * (a / np.hypot(1, a) * np.arctan(b / np.hypot(1, a)) + b / np.hypot(1, b) * np.arctan(a / np.hypot(1, b)))
        got = firegap.heat(wall(0, 1.0), wall(far, -1.0), 100, SPOT)["front"]
        self.assertAlmostEqual(got, 100 * f, delta=1)

    def test_farther_is_cooler_and_a_wall_facing_away_gets_nothing(self):
        near, away = (firegap.heat(wall(0, 1.0), wall(d, -1.0), 84, SPOT)["front"] for d in (5, 10))
        self.assertGreater(near, 2 * away)
        self.assertEqual(max(firegap.heat(wall(0, 1.0), wall(5, 1.0), 84, SPOT).values()), 0)


GAP = dict(wide_m=1.6, sill_m=-1.1)
MILL = dict(gap=GAP, boulders=dict(carry=1.35), speed_kept=0.9)


class Mill(unittest.TestCase):
    def test_the_level_it_finds_passes_the_whole_flow(self):
        flow, below = np.array([3.0, 24.0, 140.0]), np.array([-0.2, 0.0, 0.7])
        head = mill.held_back(flow, below, 0.2, 85, MILL)
        out = mill.over(head, below, 0.2, 85, 1.35) + mill.through(head, below, GAP, 0.9)[1]
        np.testing.assert_allclose(out, flow, rtol=1e-6)
        self.assertTrue((head > below).all())

    def test_a_drowned_ledge_passes_less_and_level_water_gives_no_speed(self):
        free, held = (mill.over(np.array([1.0]), np.array([b]), 0.0, 10, 1.35)[0] for b in (-1.0, 0.9))
        self.assertGreater(free, 1.5 * held)
        self.assertEqual(mill.through(np.array([0.5]), np.array([0.5]), GAP, 0.9)[1][0], 0)

    def test_power_goes_with_the_cube_of_speed(self):
        w = dict(rim_low_m=-0.9, across_m=6.11, wide_m=1.48, capture=0.25)
        slow, fast = (mill.power(np.array([v]), np.zeros(1), w)[0][0] for v in (1.2, 2.4))
        self.assertAlmostEqual(fast / slow, 8)


class HelgenRoad(unittest.TestCase):
    TEAM = dict(horse_kg=500, pair_efficiency=0.95, tare_kg=[356, 428, 500], driver_gear_kg=80, surface=dict(ordinary=0.05), short_effort=0.25)

    def test_steeper_means_lighter_and_a_second_pair_helps(self):
        flat, steep = (helgen.payload(s, 2, self.TEAM) for s in (0.05, 0.12))
        self.assertGreater(flat, 2 * steep)
        self.assertGreater(helgen.payload(0.12, 4, self.TEAM), 2 * steep)
        self.assertEqual(helgen.payload(0.4, 2, self.TEAM), 0)

    def test_it_sees_two_legs_that_touch(self):
        out = np.column_stack([np.arange(60.0), np.zeros(60)])
        near, far = (np.vstack([out, out[::-1] + [0, gap]]) for gap in (3, 30))
        self.assertGreater(helgen.crowded(near, np.zeros(120), 3.6), 0)
        self.assertEqual(helgen.crowded(far, np.zeros(120), 3.6), 0)

    def test_low_edges_need_no_wall(self):
        self.assertEqual(helgen.walls(np.full((5, 3), 1.0), np.ones(4), 1.2)[0], 0)
        self.assertAlmostEqual(helgen.walls(np.full((5, 3), 3.0), np.ones(4), 1.2)[1], 24)


if __name__ == "__main__":
    unittest.main()
