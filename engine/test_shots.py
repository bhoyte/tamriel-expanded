"""Tests for the drawn shots on sheet S15."""

import json
import unittest

import numpy as np

from engine import atlas, shots
from engine.schema import load_yaml

OUT, DRAFTS = atlas.paths("riverwood")[:2]
CFG = load_yaml(DRAFTS / "views.yaml")
LIGHT = dict(sky=np.ones(3), direct=0, warm=np.ones(3), sun=np.array([0, 0, 1.0]), glow=0)


class Drawing(unittest.TestCase):
    def setUp(self):
        self.v = shots.View(None, [0, 0, 1.6], [0, 10], 90, (200, 100))

    def wall(self, y, code, x=1.0):
        return self.v.face(dict(p=np.array([[-x, y, 0], [x, y, 0], [x, y, 3], [-x, y, 3]], float), kind="plain"), np.ones(3), LIGHT, code)

    def test_eye_height_sits_on_the_horizon(self):
        p, t = self.v.flat([[0, 5, 1.6], [0, 50, 1.6], [5, 5, 1.6]])
        np.testing.assert_allclose(p, [[100, 50], [100, 50], [200, 50]])

    def test_the_nearer_wall_hides_the_farther_one_in_any_order(self):
        self.wall(5, 1), self.wall(10, 2)
        self.assertEqual(self.v.ids[50, 100], 1)
        self.setUp()
        self.wall(10, 2), self.wall(5, 1)
        self.assertEqual(self.v.ids[50, 100], 1)

    def test_twice_as_far_is_half_as_wide(self):
        self.wall(5, 1)
        near = (self.v.ids[50] == 1).sum()
        self.setUp()
        self.wall(10, 1)
        self.assertAlmostEqual(near / (self.v.ids[50] == 1).sum(), 2, delta=0.15)

    def test_what_is_behind_the_eye_is_not_drawn(self):
        self.assertEqual(self.wall(-5, 1), 0)

    def test_upright_cut_keeps_a_narrow_subject(self):
        self.wall(12, 1, 0.5)
        self.v.owners = {"house": 1}
        self.assertEqual(shots.upright(self.v, ["house"], ["house"])["keeps_least"], 1)


class Settings(unittest.TestCase):
    def test_every_planned_shot_is_drawn_and_teaches_something(self):
        plan = load_yaml(DRAFTS.parent / "shots.yaml")["shots"]
        self.assertEqual([s["id"] for s in plan], [s["shot"] for s in CFG["shots"]])
        for s in CFG["shots"]:
            for k in ("teaches", "differs", "caption", "notice", "subjects"):
                self.assertTrue(s.get(k), f"{s['id']} {k}")

    @unittest.skipUnless((OUT / "data/shots.json").exists(), "run python -m engine.shots riverwood first")
    def test_every_shot_shows_its_subject(self):
        d = json.loads((OUT / "data/shots.json").read_text(encoding="utf-8"))
        self.assertEqual((d["problems"], len(d["shots"])), ([], 7))


if __name__ == "__main__":
    unittest.main()
