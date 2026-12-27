"""python -m unittest engine.test_bounds"""

import unittest

import numpy as np

from engine import bounds


def field(ok, step=1.0):
    n, m = ok.shape
    inside, outside = np.zeros(ok.shape, bool), np.zeros(ok.shape, bool)
    inside[:, :3], outside[:, -3:] = True, True
    return bounds.shortest_wall(ok, inside, outside, step)


class Wall(unittest.TestCase):
    def test_straight_and_slanting_corridors(self):
        ok = np.zeros((90, 120), bool)
        ok[20:60] = True
        self.assertAlmostEqual(field(ok)[0], 40, delta=3)  # Reads up to 7% short
        self.assertAlmostEqual(field(ok, 0.5)[0], 20, delta=1.5)
        y, x = np.mgrid[:160, :160]
        slant = bounds.shortest_wall(abs(y - x) < 20, x + y < 90, x + y > 230, 1.0)[0]
        self.assertAlmostEqual(slant, 27.6, delta=2)  # 39 cells across a 45 degree corridor

    def test_narrowest_place_and_separate_gaps(self):
        ok = np.ones((80, 100), bool)
        ok[:, 50] = False
        ok[10:20, 50] = ok[60:66, 50] = True
        metres, cut = field(ok)
        self.assertAlmostEqual(metres, 16, delta=3)
        xy = np.stack(np.meshgrid(np.arange(100.0), -np.arange(80.0)), -1).reshape(-1, 2)
        self.assertEqual(len(bounds.gaps(cut, xy, np.zeros(2), 5)), 2)

    def test_nothing_to_close(self):
        ok = np.ones((20, 40), bool)
        ok[:, 20] = False
        self.assertEqual(field(ok)[0], 0)


class Drawing(unittest.TestCase):
    cfg = dict(timber_m3_per_m=dict(wattle_fence=0.02, roofed_walkway=2), gate_frame_m3=4.5, gate_opening_m=6)
    strip = [dict(id="K", path_m=[[5, -5], [5, 5]])]

    def wrong(self, **more):
        row = dict(id="F", line_m=[[0, 0], [10, 0]], made_of="wattle_fence", timber_m3=0.1, stops=["cow"], does_not_stop=["wolf"]) | more
        house = [dict(id="H", kind="home", footprint_m=[[20, 0], [24, 0], [24, 4], [20, 4]])]
        return bounds.drawn_wrong([row], [dict(shows="F", game_ref="G")], self.cfg, self.strip, dict(K=2), [], house, dict(south="G"))

    def test_strip_needs_a_wide_opening(self):
        self.assertIn("crosses K", self.wrong()[0])
        self.assertIn("crosses K", self.wrong(openings=[dict(at_m=[5, 0], width_m=2)])[0])
        self.assertEqual(self.wrong(openings=[dict(at_m=[5, 0], width_m=4)]), [])

    def test_walkway_runs_over_its_gate(self):
        way = dict(made_of="roofed_walkway", openings=[dict(at_m=[5, 0], width_m=6)])
        self.assertEqual(self.wrong(**way, timber_m3=20), [])
        self.assertTrue(any("takes about 20.0" in b for b in self.wrong(**way, timber_m3=8)))
        self.assertEqual(self.wrong(**way | dict(made_of="gate_frame"), timber_m3=4.5), [])

    def test_house_timber_and_purpose(self):
        far = dict(line_m=[[15, 2], [30, 2]])
        self.assertTrue(any("runs through H" in b for b in self.wrong(**far)))
        clear = dict(line_m=[[0, 9], [100, 9]])
        self.assertTrue(any("takes about 2.0" in b for b in self.wrong(**clear, timber_m3=40)))
        self.assertTrue(any("does not stop" in b for b in self.wrong(**clear, timber_m3=2, does_not_stop=[])))


if __name__ == "__main__":
    unittest.main()
