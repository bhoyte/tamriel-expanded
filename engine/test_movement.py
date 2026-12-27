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

    def test_a_path_leaves_a_steep_bank_for_level_ground_beside_it(self):
        g = ground(np.zeros((9, 30)))
        g.slope[:5] = 39
        cost, back = g.reach([0], FOOT)
        nodes = g.path(back[0], 29)
        self.assertGreater((g.slope.ravel()[nodes] == 0).sum(), 15)

    def test_width_counts_the_open_cells_across_a_way(self):
        g = ground(np.zeros((9, 20)))
        g.free[:3] = g.free[6:] = False  # Three open rows of 1 m.
        room = m.widths(g, 30)
        self.assertEqual(room[4, 10], 3)
        self.assertEqual(room[4, 0], 3)  # The edge of the map is not a wall.
        self.assertEqual(room[0].max(), 0)

    def test_the_widest_way_finds_the_neck_it_cannot_avoid(self):
        g = ground(np.zeros((21, 40)))
        g.free[:, 20] = False
        g.free[9:12, 20] = True  # A gap of 3 m
        g.free[2, 20] = True  # and one of 1 m.
        got = m.widest_way(g, m.widths(g, 30), 10 * 40 + 2, 10 * 40 + 37)
        self.assertEqual(got["clear_width_m"], 3)
        self.assertLess(abs(got["at_m"][0] - 20), 2)
        g.free[:, 20] = False
        self.assertIsNone(m.widest_way(g, m.widths(g, 30), 10 * 40 + 2, 10 * 40 + 37))

    def test_a_wide_patch_further_on_does_not_hide_a_neck(self):
        g = ground(np.zeros((21, 40)))
        g.free[:, 19:21] = False
        g.free[10, 19:21] = True  # A neck 1 m wide and 2 m long, open ground on both sides
        cfg = dict(meet_m=3, pinch_apart_m=25, clear_pct=30, ends_m=8)
        route = dict(start="A", end="B", kind="carts", passes_a_day=2, line_m=[[0, -10, 0], [39, -10, 0]])
        got = m.tight_spots(g, [route], cfg)
        self.assertAlmostEqual(got[0]["clear_width_m"], 1, delta=0.3)
        self.assertLess(abs(got[0]["at_m"][0] - 19.5), 2)
        kept = m.tight_spots(g, [route], cfg, named=[[36, -10]])  # Named first, at its own width, then anything narrower
        self.assertEqual(kept[0]["at_m"], [36, -10])
        g.free[:] = True  # In the open, a line beside one edge is not at a neck.
        g.free[:10] = False
        self.assertGreater(m.tight_spots(g, [route], cfg)[0]["clear_width_m"], 9)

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

    def test_the_bridge_floods_with_its_lowest_ramp_not_the_river_below(self):
        g = ground(np.full((6, 6), 1.0))
        g.flood[:] = 1
        g.deck[2] = True
        g.z[2] = [3.2, 5, 6, 6, 5, 4]
        g.tree = m.cKDTree(g.xy.reshape(-1, 2))
        marks = [dict(name="Stone bridge", at_m=[3, -2]), dict(name="Inn", at_m=[3, -5])]
        route = dict(id="R1", start="A", end="Inn", passes_a_day=2, line_m=[[0, -5, 1], [5, -5, 1]])
        got = m.at_buildings(g, [route], marks, dict(beside_m=1, bridge_north_of_m=-4))
        self.assertEqual(got["Stone bridge"]["ground_floods_at_m"], 4)
        self.assertEqual(got["Inn"], dict(at_m=[3, -5], comes_here=["R1"], walks_past=[], passes_a_day=2, ground_floods_at_m=1))

    def test_a_meeting_point_needs_three_kinds_of_traffic(self):
        g = ground(np.zeros((40, 40)))
        g.slope[:] = 0
        cfg = dict(meet_m=3, pinch_apart_m=25, clear_pct=30, bridge_width_m=4.5, walkway_width_m=2)
        line = lambda a, b, k: dict(kind=k, passes_a_day=2, line_m=[[*a, 0], [*b, 0]])
        two = [line((0, -20), (39, -20), "carts"), line((20, 0), (20, -39), "water")]
        self.assertEqual(m.pinches(g, two, cfg), [])
        three = two + [line((0, 0), (39, -39), "boards")]
        got = m.pinches(g, three, cfg)
        self.assertEqual(len(got), 1)
        self.assertLess(np.hypot(got[0]["at_m"][0] - 20, got[0]["at_m"][1] + 20), 6)
        self.assertEqual(m.pinches(g, three, cfg, edges=[got[0]["at_m"]]), [])  # The edge of the map is not a meeting point.
        kept = m.pinches(g, three, cfg, named=[[35, -20]])  # A named place stays first, and a busier one is added after it.
        self.assertEqual([q["at_m"] for q in kept], [[35, -20]] + ([got[0]["at_m"]] if np.hypot(got[0]["at_m"][0] - 35, got[0]["at_m"][1] + 20) >= 25 else []))


if __name__ == "__main__":
    unittest.main()
