"""Best answers for the open questions, using synthetic inputs only."""

import unittest

from engine import unknowns as u


class Unknowns(unittest.TestCase):
    def test_spoilage_counts_days_of_the_whole_winter_stock(self):
        got = u.spoilage(dict(closed_days=90, reserve_days=10, loss_share=dict(grain=[0.02, 0.05])))
        self.assertEqual(got, dict(held_days=100, reserve_days=10, grain_days=[2.0, 5.0]))

    def test_poor_reeds_need_more_ground(self):
        got = u.reeds(dict(shingle_log_m3_per_m2=0.05, shingle_years=10), dict(reed_years=10, reed_bundles_m2=[10, 20], reed_bundles_ha=[100, 1000]), 1000, 1.26)
        self.assertEqual(got["cut_ha_year"], [1.0, 20.0])
        self.assertEqual((got["bundles_year"], got["lake_shallow_ha"], got["shingle_logs_m3_year"]), ([1000, 2000], 1.3, 5.0))

    def test_hiring_turns_paid_days_into_land(self):
        cfg = dict(harvest_months=[8, 9], winter_months=[1], reap_days_acre=2 * u.ACRE, sown_share=0.5, nearby_farm_ha=10, region_farm_ha=50, felling_days_m3=[0.5, 1.0])
        got = u.hiring(cfg, [20, 0, 0, 0, 0, 0, 0, 60, 40, 5, 0, 0], 4)
        self.assertEqual((got["harvest_days"], got["winter_days"], got["other_days"]), (100, 20, 5))
        self.assertEqual((got["nearby_harvest_days"], got["farmland_needed_ha"], got["forest_needed_ha"]), (10, 100, [5, 10]))

    def test_cheap_boards_can_lose_money(self):
        got = u.sales(dict(board_prices_d_m3=dict(low=10, high=100)), dict(boards_m3=10, work_days=50), 3, 500)
        self.assertEqual((got["net_d"], got["loss_after_d"]), (dict(low=-50, high=850), dict(low=550, high=-350)))

    def test_distance_is_to_the_nearest_side(self):
        self.assertAlmostEqual(u.edge_distance([5, -3], [[0, 0], [10, 0], [10, 10], [0, 10]]), 3)
        self.assertAlmostEqual(u.edge_distance([-3, -4], [[0, 0], [10, 0], [10, 10], [0, 10]]), 5)


if __name__ == "__main__":
    unittest.main()
