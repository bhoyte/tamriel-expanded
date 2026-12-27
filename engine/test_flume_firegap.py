"""Tests for the mill's channel and the heat between buildings."""

import unittest

import numpy as np

from engine import firegap, flume


def wall(x, facing, wide=6.0, high=3.0, n=30):
    """A flat wall at x, centred on y = 0, split into small patches."""
    u, v = np.meshgrid((np.arange(n) + 0.5) / n, (np.arange(n) + 0.5) / n)
    spots = np.column_stack([np.full(n * n, x), (u.ravel() - 0.5) * wide, v.ravel() * high])
    return spots, np.tile([facing, 0.0], (n * n, 1)), np.full(n * n, wide * high / n**2), np.ones(n * n, bool)


SPOT = dict(out=[-1.0, 0.0], right=[0.0, 1.0])


class Heat(unittest.TestCase):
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


class Channel(unittest.TestCase):
    def test_a_steeper_channel_carries_more(self):
        self.assertAlmostEqual(flume.flow_l_s(0.45, 0.35, 0.02, 0.018) / flume.flow_l_s(0.45, 0.35, 0.005, 0.018), 2, places=6)

    def test_taller_frames_take_more_wood(self):
        c = dict(inside_m=[0.45, 0.35], side_m=0.5, board_m=0.04, leg_m=0.16, splay=0.15)
        low, high = (flume.wood(c, 10, [h, h]) for h in (1, 8))
        self.assertEqual(low[0], high[0])
        self.assertGreater(high[1], 3 * low[1])


if __name__ == "__main__":
    unittest.main()
