"""Tests for what covers the ground on sheet S14."""

import json
import unittest

import numpy as np

from engine import atlas, ground
from engine.schema import load_yaml, yes_no_keys

OUT, DRAFTS = atlas.paths("riverwood")[:2]
CFG = load_yaml(DRAFTS / "ground.yaml")


class Bench(ground.Grid):
    """A flat 40 by 40 m field."""

    def __init__(self):
        self.step, self.west, self.north = 0.5, 0.0, 40.0
        self.z = np.zeros((81, 81))
        self.x, self.y = np.arange(81) * 0.5, 40 - np.arange(81) * 0.5
        self.xy = np.stack(np.meshgrid(self.x, self.y), -1)
        self.flat = self.xy.reshape(-1, 2)
        self.slope, self.wet, self.rock = np.zeros((81, 81)), self.empty(), self.empty()


class Shapes(unittest.TestCase):
    def test_a_garden_stays_on_allowed_ground(self):
        g = Bench()
        ok = g.inside([(5, 5), (35, 5), (35, 25), (5, 25)])
        ok &= ~g.inside([(18, 5), (22, 5), (22, 25), (18, 25)])
        mask, ring = ground.find_garden(g, ok, dict(id="x", seed_m=[10, 15], reach_m=30), dict(across_m=6, simplify_m=1))
        self.assertFalse((mask & ~ok).any())
        self.assertLess(ring[:, 0].max(), 18.6)
        self.assertGreater(ground.area(ring), 200)

    def test_a_strip_too_narrow_to_dig_is_no_garden(self):
        g = Bench()
        with self.assertRaises(ValueError):
            ground.find_garden(g, g.inside([(5, 5), (35, 5), (35, 9), (5, 9)]), dict(id="x", seed_m=[20, 7], reach_m=30), dict(across_m=6, simplify_m=1))

    def test_side_by_side_ways_add_up_and_busier_is_wider(self):
        g = Bench()
        ways = [dict(line_m=[[0, 20], [40, 20]], passes_a_day=6), dict(line_m=[[0, 20.5], [40, 20.5]], passes_a_day=6)]
        total = ground.trips(g, ways, 1.0)
        self.assertEqual(total[g.at((20, 20))], 12)
        faint, bare = ground.worn(g, total, CFG["wear"])
        self.assertTrue(bare[g.at((20, 20))])
        faint, bare = ground.worn(g, ground.trips(g, ways[:1], 1.0), CFG["wear"])
        self.assertTrue(faint[g.at((20, 20))] and not bare.any())

    def test_trees_keep_their_distance(self):
        g = Bench()
        p = ground.scatter(g, ~g.empty(), 5, np.random.default_rng(1), [[20, 20]])
        p = np.vstack([p, [[20, 20]]])
        gap = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)) + 99 * np.eye(len(p))
        self.assertGreaterEqual(gap.min(), 5)

    def test_front_is_the_side_with_the_door(self):
        row = dict(footprint_m=[[0, 0], [10, 0], [10, 6], [0, 6]], door_m=[5, 0])
        np.testing.assert_allclose(ground.place(row, dict(side="front", off_m=2)), [5, -2])
        np.testing.assert_allclose(ground.place(row, dict(side="back", off_m=2)), [5, 8])

    def test_a_key_yaml_turned_into_no_is_found(self):
        self.assertEqual(yes_no_keys({"a": [{False: 1}]}), ["/a[0]/False"])


@unittest.skipUnless((OUT / "data/ground.json").exists(), "run python -m engine.ground riverwood first")
class Village(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((OUT / "data/ground.json").read_text(encoding="utf-8"))

    def test_nothing_is_left_wrong(self):
        self.assertEqual(self.d["problems"], [])
        self.assertGreaterEqual(self.d["totals"]["new_garden_m2"], CFG["gardens"]["needed_m2"])

    def test_no_walk_goes_through_a_wall(self):
        g = ground.Grid("riverwood")
        rows = [r for r in load_yaml(DRAFTS / "draft/S4.yaml")["buildings"] if r["kind"] != "yard"]
        shut = g.empty()
        for r in rows:
            shut |= g.inside(r["footprint_m"])
        core = g.away(~shut) > 1.5  # Ways end at doors, so only the inside counts
        for w in self.d["new_ways"]:
            self.assertFalse(any(core[g.at(p)] for p in w["line_m"]), w["id"])

    def test_trees_are_clear_of_thatch(self):
        rows = [r for r in load_yaml(DRAFTS / "draft/S4.yaml")["buildings"] if "thatch" in r.get("materials", "").lower() and r["kind"] != "yard"]
        walls = np.vstack([np.linspace(a, b, 60) for r in rows for a, b in zip(r["footprint_m"], r["footprint_m"][1:] + r["footprint_m"][:1])])
        for t in self.d["trees"]:
            self.assertGreater(np.hypot(*(walls - np.array(t["at_m"])).T).min(), CFG["trees"]["clear_m"]["thatch"] - 1)


if __name__ == "__main__":
    unittest.main()
