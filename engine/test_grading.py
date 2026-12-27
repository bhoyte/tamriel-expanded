"""python -m unittest engine.test_grading"""

import unittest
from types import SimpleNamespace

import numpy as np

from engine import grading as gr

EARTH = dict(cut_run=1.0, fill_run=1.5)


def land(z, wet=None, step=1.0):
    z = np.asarray(z, float)
    no = np.zeros(z.shape, bool)
    return SimpleNamespace(z=z, wet=no.copy() if wet is None else wet, rock=no.copy(), step=step, west=0.0, north=0.0, near=lambda x, y: (int(np.clip(round(-y / step), 0, z.shape[0] - 1)), int(np.clip(round(x / step), 0, z.shape[1] - 1))))


def slope(n=61, pct=10):
    """Falls toward the east, with water along the east edge."""
    z = np.tile((n - 1 - np.arange(n)) * pct / 100, (n, 1))
    wet = np.zeros((n, n), bool)
    wet[:, -1] = True
    return land(z, wet)


def patch(ground):
    n = ground.z.shape[0] - 1
    return gr.Patch(ground, [0, n, -n, 0], 0.5)


class HorseRamp(unittest.TestCase):
    CFG = dict(reach_m=18, water_m=-0.3, wide_m=3, path_gap_m=3, fill_most_m=1)

    def bank(self):
        """River on the east side, a gentle bank, then a short steep rise and level ground."""
        t = np.maximum(56 - np.arange(61.0), 0)
        z = np.interp(t, [0, 12, 17, 60], [0, 1.68, 3.38, 3.5])
        z[57:] = -0.5
        wet = np.zeros((61, 61), bool)
        wet[:, 57:] = True
        return land(np.tile(z, (61, 1)), wet)

    def test_ramp_does_not_stop_at_the_foot_of_a_steeper_rise(self):
        p = patch(self.bank())
        yard = [[44, -28], [50, -28], [50, -32], [44, -32]]
        _, foot, up, long = gr.find_ramp(p, yard, [[0, 0], [5, 0]], self.CFG, EARTH, 16.7)
        top = foot + up * long
        self.assertLessEqual(p.at(top + 3 * up) - p.at(top), 3 * 0.167 + 0.06)
        self.assertGreater(p.at(top), 2.5)  # The rise starts at 1.68

    def test_ramp_stays_off_rock(self):
        g = self.bank()
        g.rock[:31, 30:] = True
        p = patch(g)
        _, foot, up, long = gr.find_ramp(p, [[44, -26], [50, -26], [50, -36], [44, -36]], [[0, 0], [5, 0]], self.CFG, EARTH, 16.7)
        q = foot + np.arange(0, long, 0.5)[:, None] * up
        self.assertLess((q[:, 1] + 1.5).max(), -30)


class Water(unittest.TestCase):
    def test_a_pit_fills_to_its_lip_and_every_cell_drains(self):
        z = np.tile(np.arange(9.0)[::-1], (9, 1))
        z[4, 4] = 0
        sink = np.zeros((9, 9), bool)
        sink[:, -1] = True
        full, aim, order = gr.settle(z, sink)
        self.assertAlmostEqual(full[4, 4], 3, places=2)
        self.assertEqual(gr.gather(aim, order)[aim < 0].sum(), 81)  # Nothing is lost on the way.

    def test_water_goes_round_a_house(self):
        g = slope()
        box = [[28, -28], [32, -28], [32, -32], [28, -32]]
        rain = gr.Rain(g, patch(g), 0, solid=[box])
        inside = (abs(rain.xy[..., 0] - 30) < 2) & (abs(rain.xy[..., 1] + 30) < 2)
        self.assertLessEqual(rain.area.reshape(inside.shape)[inside].max(), 25)

    def test_a_trench_keeps_falling_and_avoids_what_is_blocked(self):
        g = slope(pct=0.1)
        rain = gr.Rain(g, patch(g), 0)
        blocked = np.zeros(g.z.shape, bool)
        blocked[20:41, 30] = True
        cfg = dict(fall_pct=1, deep_m=0.5, wide_m=1, side_run=0.3)
        start = 30 * 61 + 10
        line, bed = gr.dig_line(rain, start, g.z[30, 10] - 0.5, lambda k, b: g.wet.ravel()[k], cfg, blocked)
        self.assertTrue((np.diff(bed) < 0).all())
        self.assertFalse(blocked.ravel()[line].any())
        self.assertGreater(gr.dug_line(rain, line, bed, cfg)["dig_m3"], 0)

    def test_a_channel_takes_the_water_off_a_house(self):
        g = slope()
        g.z += abs(np.arange(61) - 30)[:, None] * 0.05  # A shallow valley leading at the house.
        house = [[40, -28], [44, -28], [44, -32], [40, -32]]
        p = patch(g)
        rain = gr.Rain(g, p, 0, solid=[house])
        cfg = dict(fall_pct=1, deep_m=0.6, wide_m=1, side_run=0.3, heads=[dict(name="A", at_m=[20, -30], to="sea")], outfalls_m=dict(sea=[59, 61, -20, 0]), waste=[], off_waste_m=8, off_walls_m=2.5)
        _, beds = gr.design_channels(rain, cfg, {"house": house})
        after = gr.Rain(g, p, 0, solid=[house], beds=beds)
        self.assertLess(after.beside(house)[0], 0.6 * rain.beside(house)[0])

    def test_a_lane_is_as_wide_as_asked_and_joins_its_ends(self):
        c = np.array(gr.lane([0, 0], [10, 0], 4))
        self.assertTrue(np.allclose([c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max()], [0, 10, -2, 2]))

    def test_channel_flow_matches_manning_by_hand(self):
        # 1 m wide, 0.5 m deep, 1%, n 0.04: area 0.5, radius 0.25, speed 0.992 m/s
        self.assertAlmostEqual(gr.channel_flow(1, 0.5, 1, 0.04), 496, delta=2)


class Earth(unittest.TestCase):
    def test_path_is_cut_through_a_knob_to_its_full_width(self):
        y, x = np.mgrid[0:61, 0:61]
        g = land(3 * np.exp(-((x - 30) ** 2 + (y - 30) ** 2) / 20))
        p = patch(g)
        strips = [dict(id="P", path_m=[[10, -30], [50, -30]])]
        got = gr.widen_path(p, strips, dict(at_m=[30, -30], strip="P", reach_m=10, now_m=3.3, wider_m=1.5), EARTH)
        self.assertAlmostEqual(got["tread_m"], 4.8)
        self.assertLess(np.ptp(p.at(np.array([[30, -28], [30, -30], [30, -32]]))), 0.1)
        self.assertGreater(got["cut_m3"], 10)
        self.assertLess(got["climb_after_pct"], got["climb_before_pct"])

    def test_steepness_leaves_out_decks(self):
        g = land(np.where(np.arange(61) < 30, 0.0, 3.0) * np.ones((61, 1)))
        p = patch(g)
        line = [[5, -30], [55, -30]]
        self.assertGreater(gr.grades(p, line)["steepest_pct"], 50)
        self.assertEqual(gr.grades(p, line, deck=lambda q: abs(q[:, 0] - 29.5) < 2)["steepest_pct"], 0)


class Sheet(unittest.TestCase):
    MADE = {"A": dict(id="A", kind="stone base", floor_m=5.0, base_most_m=1.0, door_rise_m=0.3, steps=2)}

    def test_right_numbers_pass(self):
        row = dict(id="A", floor_m=5.0, base_most_m=1.0, door_rise_m=0.3, steps=2)
        self.assertEqual(gr.misread([row], [dict(shows="A")], self.MADE), [])

    def test_wrong_missing_and_invented_rows_are_caught(self):
        self.assertEqual(len(gr.misread([], [dict(shows="A")], self.MADE)), 1)
        row = dict(id="A", floor_m=5.2, base_most_m=1.0, door_rise_m=0.3, steps=3)
        self.assertEqual(len(gr.misread([row, dict(id="B")], [], self.MADE)), 4)


if __name__ == "__main__":
    unittest.main()
