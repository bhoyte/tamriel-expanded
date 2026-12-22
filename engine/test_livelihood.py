"""Offline calendar and food conservation tests using a synthetic saw year."""

import unittest
import numpy as np
from engine.livelihood import sk, compare, load_yaml, food, delivery, sources


class TestLivelihood(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = load_yaml(sk.ROOT / "cities/riverwood/city.yaml")
        cls.p = cls.spec["provisioning"]
        cls.land = {"ha": 20}
        wood = {
            "gauges": {
                "c6": {
                    "observed_timing": {
                        "monthly_shifts": [[0, 0, 0, 9, 20, 7, 5, 4, 4, 1, 3, 2]]
                    }
                }
            },
            "annual": {
                "c6": {
                    "observed_timing": {
                        "hewn": {"start_empty": [{"produced": 966, "unfilled": 0}]}
                    }
                }
            },
            "saw": {"log_m3": 0.29},
            "scenarios": {
                "hewn": {
                    "fire_m3": 282,
                    "kiln_m3": 26,
                    "other_round_m3": 55,
                    "available_m3": 500,
                }
            },
        }
        cls.cases = compare(cls.spec, wood, cls.land, 0.30)

    def test_labor_is_conserved(self):
        for case in self.cases.values():
            r = case["years"][0]
            self.assertEqual(r["total_paid"], sum(r["paid_days"]))
            self.assertLessEqual(r["total_paid"], 3600)
            self.assertTrue(
                np.all(np.array(r["paid_days"]) <= np.maximum(r["free_days"], 0))
            )
            self.assertEqual(sum(r["tasks"]["mill"]), 55)
            self.assertAlmostEqual(sum(r["horse_days"]), 0.2 * r["harvest_m3"])
            self.assertAlmostEqual(
                sum(r["month_income_d"]) - sum(r["month_outlay_d"]), r["net_d"]
            )

    def test_closed_road_and_hiring_windows(self):
        s = self.cases["seasonal"]["years"][0]
        road = self.cases["road"]["years"][0]
        self.assertEqual(road["paid_days"][:3], [0] * 3)
        self.assertLessEqual(road["paid_days"][11], 20)
        self.assertEqual(s["paid_days"][3:7], [0] * 4)
        self.assertLess(s["total_paid"], 20 * (48 + 36))
        self.assertLess(road["net_d"], 0)
        self.assertGreater(self.cases["flexible"]["years"][0]["net_d"], 0)
        self.assertLess(self.cases["add16_lean"]["years"][0]["net_d"], 0)

    def test_final_lot_and_buffer(self):
        contract = self.p["tests"]["contract"]
        row = food.year(self.spec, 0.3, **contract)
        ship = delivery(self.spec, row, {**self.p["traffic"], **contract["road"]})
        self.assertEqual(sum(ship["orders"]), 7)
        self.assertEqual(ship["prior_crop_lots"], 5)
        self.assertEqual(ship["first_short_if_lost"]["oats"], "12-26")
        for k, v in ship["month_end_kg"].items():
            self.assertAlmostEqual(v[2], row["initial_buffer"]["kg"][k])
            self.assertGreater(min(v), 0)
            self.assertAlmostEqual(
                ship["emergency_top_up"]["kg"][k], max(0, row["lot"]["kg"][k] - v[2])
            )

    def test_co_products_share_one_herd(self):
        b = self.cases["seasonal"]["source"]
        self.assertEqual(b["dairy_herd"], max(b["cow_equivalents"].values()))
        self.assertLess(self.cases["dairy"]["source"]["dairy_herd"], b["dairy_herd"])
        row = food.year(self.spec, 0.3)
        q = sources(self.spec, row, self.land)
        self.assertAlmostEqual(
            q["sown_ha"]["wheat"] * 515 / 3, row["kg"]["wheat"], places=4
        )
        self.assertAlmostEqual(q["missing_ha"] + 20, q["total_ha"])

    def test_fodder_charge_is_gross(self):
        a, b = self.cases["seasonal"], self.cases["ceiling"]
        self.assertEqual(a["kg"], b["kg"])
        self.assertEqual(a["total_d"], b["total_d"])
        self.assertAlmostEqual(b["years"][0]["net_d"] - a["years"][0]["net_d"], 2690)
