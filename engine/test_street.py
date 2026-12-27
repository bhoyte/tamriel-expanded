"""python -m unittest engine.test_street"""

import unittest

import numpy as np

from engine import grading as gr, street, vernacular
from engine.test_grading import land


class Parts(unittest.TestCase):
    def test_size_tag_is_read_in_metres_and_nonsense_is_refused(self):
        tag = b"597x8x214\0"
        self.assertEqual(street.box_of(b"..ApproxSize\0" + len(tag).to_bytes(4, "little") + tag + b".."), [5.97, 0.08, 2.14])
        self.assertIsNone(street.box_of(b"no tag"))
        self.assertIsNone(street.box_of(b"ApproxSize\0\xff\xff\xff\x7f"))

    def test_pitch_and_bays(self):
        self.assertAlmostEqual(street.pitch(6, 3), 45)
        got = street.fit(dict(id="A", size_m=[9.3, 12.6], roof_deg=48), dict(bay_m=2, gables=[dict(name="low", deg=36, span_m=6), dict(name="tall", deg=49, span_m=6)]))
        self.assertEqual((got["bays"], got["gable"]), (6, "tall"))
        self.assertAlmostEqual(got["length_left_over_m"], 0.6)
        self.assertFalse(got["fits"])  # The angle is close, but the gable is 3.3 m too narrow.

    def test_a_gable_fits_only_when_width_and_angle_both_match(self):
        cfg = dict(bay_m=2, gables=[dict(name="tall", deg=49, span_m=6)])
        look = lambda deep, deg: street.fit(dict(id="A", size_m=[10, deep], roof_deg=deg), cfg)["fits"]
        self.assertEqual([look(6, 48), look(6, 42), look(9, 49)], [True, False, False])
        self.assertTrue(street.fit(dict(id="A", size_m=[10, 9], roof_deg=49), cfg | dict(main_roof_m=dict(A=6)))["fits"])  # Six metres of house and three of gallery

    def test_skyline_keeps_the_highest_point(self):
        gable = np.array([[[0, 0, 0], [4, 0, 0], [2, 0, 3]], [[0, 5, 0], [4, 5, 0], [2, 5, 1]]], float)
        line = dict(map(tuple, vernacular.skyline(gable, 0)))
        self.assertEqual(line[2.0], 3)
        self.assertLess(max(line[0.0], line[4.0]), 0.25)  # The highest point of a 0.25 m strip, so a little up the slope


class Views(unittest.TestCase):
    def test_a_new_house_hides_the_river_and_only_counts_as_new(self):
        z = np.full((61, 61), 0.2)  # A higher bank would hide the water by itself.
        wet = np.zeros((61, 61), bool)
        wet[:, 50:] = True
        z[wet] = 0
        p = gr.Patch(land(z, wet), [0, 60, -60, 0], 0.5)
        cfg = dict(eye_m=1.6, far_m=58, turn_deg=2)
        wall = dict(corners=np.array([[30, -5], [32, -5], [32, -55], [30, -55]], float), known=False, top_m=9)
        row = street.river_views(p, np.array([[20.0, -30.0]]), [wall], cfg)[0]
        self.assertGreater(row["known_deg"], 60)
        self.assertLess(row["all_deg"], 20)
        open_row = street.river_views(p, np.array([[20.0, -30.0]]), [], cfg)[0]
        self.assertLess(min(open_row["middle_deg"], 360 - open_row["middle_deg"]), 5)  # East

    def test_a_building_shows_over_a_low_house_but_not_a_tall_one(self):
        p = gr.Patch(land(np.zeros((61, 61))), [0, 60, -60, 0], 0.5)
        mill = dict(id="mill", corners=np.array([[50, -28], [54, -28], [54, -32], [50, -32]], float), known=True, floor_m=0.0, top_m=6)
        house = lambda top: dict(id="house", corners=np.array([[30, -10], [32, -10], [32, -50], [30, -50]], float), known=False, floor_m=0.0, top_m=top)
        look = lambda top: street.building_views(p, np.array([[20.0, -30.0]]), [mill, house(top)], "mill", dict(eye_m=1.6))[0]
        self.assertEqual(look(9)["all_share"], 0)
        self.assertGreater(look(1)["all_share"], 0.5)
        self.assertEqual(look(9)["known_share"], 1)


if __name__ == "__main__":
    unittest.main()
