"""python -m unittest engine.test_plots"""

import unittest
from types import SimpleNamespace

import numpy as np

from engine import plots

CFG = dict(new_homes=1, stay_dry_m=4, building_gap_m=4, rock_gap_m=1, fall_m=1.5, yard_steep_pct=20, yard_steep_share=0.2, yards_cut_level=[], hearth=dict(name="Forge hearth", goes_with="Forge", clear_m=11), strip_half_m={"KC-1": 4})


def field(n=60):
    x = np.arange(n, dtype=float)
    xy = np.stack(np.meshgrid(x, -x), -1)
    no = np.zeros((n, n), bool)
    return SimpleNamespace(step=1.0, xy=xy, z=np.zeros((n, n)), flood=np.zeros((n, n)), wet=no.copy(), deck=no.copy(), rock=no.copy(), house=no.copy())


class Sites(unittest.TestCase):
    def test_a_house_needs_its_whole_footprint_and_level_ground(self):
        g = field()
        g.z += g.xy[..., 0] * 0.05  # Five metres up in a hundred, rising east.
        ok = np.ones(g.z.shape, bool)
        self.assertTrue(plots.fits(g.z, ok, (12, 6), 90, 1, 0.5)[0][30, 30])  # Long side across the slope
        self.assertFalse(plots.fits(g.z, ok, (12, 6), 0, 1, 0.5)[0][30, 30])  # Long side up the slope
        ok[30, 35] = False
        self.assertFalse(plots.fits(g.z, ok, (12, 6), 0, 1, 9)[0][30, 30])
        self.assertTrue(plots.fits(g.z, ok, (12, 6), 90, 1, 9)[0][30, 30])

    def test_direction_runs_anticlockwise_from_east(self):
        up = plots.stamp((14, 2), 45, 1)
        mid = len(up) // 2
        self.assertTrue(up[mid - 4, mid + 4])
        self.assertFalse(up[mid + 4, mid + 4])
        corners = plots.box((14, 2), 45)
        self.assertGreater(corners[0] @ [1, 1], 9)

    def test_keeps_off_buildings_hearth_strip_and_flood(self):
        g = field()
        g.flood[:, 50:] = 4
        gap = plots.off_lines(g, [dict(id="KC-1", path_m=[[0, -50], [59, -50]])], CFG["strip_half_m"])
        house = np.array([[10, -10], [20, -10], [20, -20], [10, -20]], float)
        ok = plots.buildable(g, CFG, (40, -10), gap, [house])
        self.assertFalse(ok[15, 15])  # In the house
        self.assertFalse(ok[15, 23])  # 3 m from its wall
        self.assertTrue(ok[15, 25])
        self.assertFalse(ok[12, 45])  # Near the hearth
        self.assertFalse(ok[47, 30])  # On the strip
        self.assertTrue(ok[40, 30])
        self.assertFalse(ok[30, 55])  # Floods at +4 m

    def test_sites_are_kept_apart_and_best_comes_first(self):
        xy = np.array([[0, 0], [5, 0], [25, 0], [60, 0]], float)
        self.assertEqual(plots.choose(xy, np.array([2, 1, 3, np.inf]), 20, 9), [1, 2])


class Drawn(unittest.TestCase):
    marks = {"Forge": dict(footprint_m=[[0, 0], [10, 0], [10, -10], [0, -10]]), "Forge hearth": dict(at_m=[5, -5])}
    strips = [dict(id="KC-1", path_m=[[0, -50], [59, -50]])]

    def wrong(self, *rows, cards=None, height=None):
        known = dict(id="Forge", kind="work", known=True, footprint_m=self.marks["Forge"]["footprint_m"])
        rows = [known, *rows]
        items = [dict(shows=r["id"]) for r in rows] if cards is None else cards
        code, flood = np.zeros((60, 60)), np.zeros((60, 60))
        code[:, 55:] = 1
        flood[:, 45:] = 2
        return plots.drawn_wrong(rows, items, CFG, self.strips, self.marks, (code, 0, 0, 1), (flood, 0, 0, 1), height)

    def home(self, x, y, **more):
        return dict(id="H1", kind="home", burns_easily=True, footprint_m=plots.box((8, 6), 0, (x, y)).tolist()) | more

    def test_a_good_home_passes(self):
        self.assertEqual(self.wrong(self.home(30, -25)), [])

    def test_bad_places_are_named(self):
        self.assertIn("H1: stands on keep-clear strip KC-1", self.wrong(self.home(30, -45)))
        self.assertIn("H1: floods at +2 m", self.wrong(self.home(46, -25)))
        self.assertIn("H1: stands on water", self.wrong(self.home(55, -25)))
        self.assertIn("Forge and H1 overlap", self.wrong(self.home(12, -8)))
        self.assertIn("H1: closer than 11 m to the forge hearth", self.wrong(self.home(16, -5)))

    def test_steep_ground_and_narrow_gaps_fail(self):
        x = np.tile(np.arange(60.0), (60, 1))
        slope = lambda pct: (x * pct / 100, 0, 0, 1)
        yard = dict(id="Y", kind="yard", footprint_m=plots.box((8, 6), 0, (30, -30)).tolist())
        self.assertIn("Y: 100% of the yard is steeper than 20%", self.wrong(yard, height=slope(40)))
        self.assertFalse([b for b in self.wrong(yard, height=slope(10)) if b.startswith("Y")])
        self.assertTrue([b for b in self.wrong(self.home(30, -25), height=slope(40)) if "falls" in b])
        self.assertIn("Forge and H1 stand only 2.0 m apart", self.wrong(self.home(16, -13)))

    def test_words_must_match_the_drawing(self):
        corners = plots.box((8, 6), 0, (30, -30)).tolist()
        self.assertAlmostEqual(plots.door_side_deg(corners, (30, -27.2)), 0)
        self.assertAlmostEqual(plots.door_side_deg(corners, (33.8, -30)), 90)
        flood = np.zeros((60, 60))
        flood[:, 30:] = 2
        row = dict(id="H1", kind="home", footprint_m=corners, door_m=[30, -27], facing="South toward the yard")
        bad = plots.said_wrong([row], [dict(target_id="H1", flood="dry past +4 m")], (flood, 0, 0, 1), 4)
        self.assertEqual(bad, ["H1: the card says it faces south, but its door is on the north side", "H1: the ledger says 'dry past +4 m', but it floods at +2 m"])
        self.assertEqual(plots.said_wrong([row | dict(facing="North")], [dict(target_id="H1", flood="dry to +1 m")], (flood, 0, 0, 1), 4), [])

    def test_every_building_has_a_card_and_every_home_is_there(self):
        self.assertIn("H1: needs one card of its own (shows: H1), has 0", self.wrong(self.home(30, -25), cards=[dict(shows="Forge")]))
        self.assertIn("0 new homes drawn, the user chose 1", self.wrong())


if __name__ == "__main__":
    unittest.main()
