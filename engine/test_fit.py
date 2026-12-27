"""Tests for the final cross-check on sheet S16."""

import copy
import unittest

from engine import atlas, fit

READY = (atlas.paths("riverwood")[0] / "data/shots.json").exists()


@unittest.skipUnless(READY, "run every layer first")
class Fit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layers = fit.Layers("riverwood")

    def result(self, L, part, question):
        return next(ok for q, ok, *_ in part(L) if question in q)

    def changed(self, **new):
        L = copy.copy(self.layers)
        for k, v in new.items():
            setattr(L, k, v)
        return L

    def test_a_missing_person_is_noticed(self):
        self.assertTrue(self.result(self.layers, fit.people, "How many people"))
        lives = copy.deepcopy(self.layers.services)
        lives["lives"]["NH-3"] -= 1
        L = self.changed(services=lives)
        self.assertFalse(self.result(L, fit.people, "How many people"))
        self.assertFalse(self.result(L, fit.people, "each home"))

    def test_too_small_a_garden_is_noticed(self):
        ground = copy.deepcopy(self.layers.ground)
        ground["totals"]["new_garden_m2"] = 1000
        self.assertFalse(self.result(self.changed(ground=ground), fit.food, "enough garden"))

    def test_an_unanswered_need_is_noticed(self):
        s = copy.deepcopy(self.layers.services_y)
        next(a for a in s["answers"] if a["id"] == "SV-sick")["where"] = "open"
        self.assertFalse(self.result(self.changed(services_y=s), fit.health, "daily need"))

    def test_a_wrong_caption_is_noticed(self):
        v = copy.deepcopy(self.layers.views_y)
        v["shots"][3]["caption"] = "20 guest beds."
        self.assertFalse(self.result(self.changed(views_y=v), fit.words, "captions"))

    def test_booking_the_new_fences_stops_counting_them_twice(self):
        g = copy.deepcopy(self.layers.goods_y)
        before = {q: v for q, _, v, _ in fit.work_and_wood(self.layers)}["Does the yearly upkeep fit the days set aside?"]
        next(j for j in g["upkeep"]["jobs"] if j["name"] == "Wattle")["where"].append("GD-north")
        after = {q: v for q, _, v, _ in fit.work_and_wood(self.changed(goods_y=g))}["Does the yearly upkeep fit the days set aside?"]
        self.assertGreater(before["new garden fences"], 0)
        self.assertEqual(after["new garden fences"], 0)


if __name__ == "__main__":
    unittest.main()
