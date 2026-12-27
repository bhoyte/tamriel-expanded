import unittest

import numpy as np

from engine.services import bucket_rate, line_people, pit_years, south_of


class Services(unittest.TestCase):
    fire = dict(buckets_each=2, bucket_l=10, walk_m_s=[1.0, 1.0], fill_s=10, rouse_s=60)

    def test_bucket_rate(self):
        r = bucket_rate(10, 25, self.fire)                        # 60 s a trip, 20 L each, 10 people
        self.assertEqual(r["litres_a_minute"], 200)
        self.assertEqual(r["first_water_min"], 2.0)

    def test_farther_is_slower(self):
        self.assertLess(bucket_rate(10, 100, self.fire)["litres_a_minute"], bucket_rate(10, 25, self.fire)["litres_a_minute"])

    def test_line_needs_both_ends(self):
        self.assertEqual(line_people(16, 1.6), 11)

    def test_pit(self):
        self.assertAlmostEqual(pit_years(10, dict(pit_m=[2, 1, 1], solids_m3_person_year=0.1, cover_share=0.0)), 2.0)

    def test_clean_water_is_upstream_of_every_mouth(self):
        self.assertEqual(south_of([(0, -10), (5, -40), (9, -20)], 15), -55)


if __name__ == "__main__":
    unittest.main()
