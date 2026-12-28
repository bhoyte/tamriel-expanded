"""No tree, day or penny may be used twice while the village grows."""

import unittest
from copy import deepcopy

from engine import growth

LOG = dict(wood_m3=0.2, export_boards=5, days=1)
C = dict(homes=["A"], builders=2, board_price_d=4, build_days_m3=5, stone_days=0, guests=[[10, 2]], full_guests=[10, 2])


def size(**k):
    books = dict(loss_d=1000, paid=500, short=0, bill_d=5000) | k.pop("books", {})
    return dict(people=14, homes=6, workers=10, wage_d=3, maintenance_days=0, days_each=200, spare_m3=100, saw_room=500, logs_per_shift=1.5, own_shifts=30, good_logs=500, log_m3=0.25, saw_days=1, guests={10: books}) | k


class Growth(unittest.TestCase):
    def test_boards_cover_the_loss_and_the_builders_food(self):
        r = size()
        got = growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100)
        self.assertTrue(got["ok"])
        self.assertGreaterEqual(got["boards"] * C["board_price_d"], 1000 + 2 * 100)

    def test_wood_sold_built_and_mended_never_passes_what_is_spare(self):
        r = size()
        got = growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100)
        self.assertLessEqual(got["sold_m3"] + got["built_m3"] + got["upkeep_m3"], got["spare_m3"])
        self.assertEqual(growth.year(size(spare_m3=30), r["guests"][10], C, LOG, 10, 20, 100, 6, 100)["stops"], ["wood"])

    def test_boards_sold_are_whole_and_still_cover_the_year(self):
        for loss in range(900, 1100, 7):
            r = size(books=dict(loss_d=loss))
            got = growth.year(r, r["guests"][10], C, LOG | dict(export_boards=5.0961), 10, 0, 0, 6, 100)
            self.assertGreaterEqual(got["boards"] * C["board_price_d"], loss)

    def test_too_few_hands_stops_it(self):
        r = size(books=dict(paid=0, short=900))
        self.assertIn("hands", growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100)["stops"])

    def test_a_homes_own_planks_wait_their_turn_at_the_saw(self):
        r = size(saw_room=120)
        sell_only = growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100)
        self.assertTrue(sell_only["ok"])
        got = growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100, plank_m3=20)
        self.assertEqual(got["plank_logs"], 80)
        self.assertEqual(got["stops"], ["saw"])
        self.assertEqual(got["days_used"] - sell_only["days_used"], 80 + round((got["boards"] - sell_only["boards"]) / LOG["export_boards"]))

    def test_planks_need_trees_good_enough_to_saw(self):
        r = size(good_logs=100)
        self.assertIn("good_logs", growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100, plank_m3=20)["stops"])

    def test_sled_logs_fill_the_gap_but_cost_days_and_run_out(self):
        r = size(good_logs=5)
        near = growth.year(r, r["guests"][10], C, LOG, 10, 20, 100, 6, 100)
        self.assertIn("good_logs", near["stops"])
        got = growth.year(r, r["guests"][10], C | dict(sled=dict(logs=150, load=4, crew=2, trim_days=0)), LOG, 10, 20, 100, 6, 100)
        self.assertTrue(got["ok"])
        self.assertGreater(got["days_used"], near["days_used"])
        self.assertIn("good_logs", growth.year(r, r["guests"][10], C | dict(sled=dict(logs=1, load=4, crew=2, trim_days=0)), LOG, 10, 20, 100, 6, 100)["stops"])

    def test_a_full_village_that_cannot_pay_is_a_problem(self):
        rows = [size(), size(people=19, spare_m3=11)]
        _, settled, problems = growth.plan(rows, C, LOG, 10, {"A": 40}, 0, 100)
        self.assertFalse(settled["ok"])
        self.assertTrue(problems)
        good = deepcopy(rows)
        good[1]["spare_m3"] = 100
        self.assertEqual(growth.plan(good, C, LOG, 10, {"A": 40}, 0, 100)[2], [])


if __name__ == "__main__":
    unittest.main()
