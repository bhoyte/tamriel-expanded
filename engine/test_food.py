"""Check conservation, timing and break-even without access to the master file."""

from pathlib import Path
import unittest

from engine.food import year, carts, LB, model
from engine.schema import load_yaml


class Provisioning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = load_yaml(
            Path(__file__).resolve().parents[1] / "cities/riverwood/city.yaml"
        )
        cls.cfg = cls.spec["provisioning"]
        cls.area = 0.30
        cls.base = year(cls.spec, cls.area)

    def test_roof_order_uses_slopes_and_excludes_the_mill(self):
        from engine.food import roofs

        rows = [
            dict(id=b["id"], walls_m=[10, 6], roof_deg=[50, 60, 70])
            for b in self.spec["atlas"]["landmarks"]
            if b.get("footprint")
        ]
        a, b = roofs(self.spec, rows).values()
        self.assertAlmostEqual(a["retained_m2"], 6 * 2 * 10 * (6 + 1))
        self.assertAlmostEqual(a["straw_t_year"] * 20, a["full_straw_t"])
        self.assertAlmostEqual(
            a["cut_ha_year"][0] * 1000 * 24, a["full_reed_bundles"][0]
        )
        self.assertAlmostEqual(b["new_straw_t"] / a["new_straw_t"], 8 / 6)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            roofs(self.spec, rows[1:])

    def test_seed_milling_and_storage(self):
        row = self.base
        meal = row["menu"]["edible_g"]["wheat"]
        self.assertAlmostEqual(row["menu"]["kcal"], 2500)
        self.assertAlmostEqual(
            row["kg"]["wheat"] * 900 / row["person_days"], meal / 0.9 + 15
        )
        self.assertAlmostEqual(row["wheat_sown_ha"] * 385, row["kg"]["wheat"])
        self.assertIsNone(year(self.spec, 0, harvest=0.1)["wheat_rotation_ha"])
        bought = year(self.spec, self.area, milled=True)
        self.assertAlmostEqual(bought["wheat_equivalent_kg"], row["kg"]["wheat"])
        self.assertEqual(bought["quern_days"], 0)
        self.assertGreater(bought["total_d"], row["total_d"])

    def test_buffer_is_once_and_peak_covers_last_lot(self):
        r = self.base
        annual = year(self.spec, self.area, road={"buffer_days": 0})
        for k, q in r["kg"].items():
            self.assertAlmostEqual(r["lot"]["kg"][k] * 7, q)
            self.assertAlmostEqual(r["winter_kg"][k], r["initial_buffer"]["kg"][k] * 5)
            self.assertGreater(r["peak_kg"][k], r["winter_kg"][k])
        self.assertAlmostEqual(r["total_d"], annual["total_d"])
        self.assertGreater(r["startup_d"], annual["startup_d"])

    def test_fodder_and_garden(self):
        r = year(self.spec, 1000, road={"guests": [0, 0]})
        self.assertEqual(r["kg"]["vegetables"], 0)
        self.assertAlmostEqual(r["kg"]["hay"] * 0.9, 365 * 2 * 7)
        self.assertEqual(r["receipts_d"]["inn"], 0)
        self.assertEqual(year(self.spec, 0)["local_kcal_pct"], 0)
        self.assertGreater(self.base["kg"]["oats"], r["kg"]["oats"])

    def test_cart_rounding_and_rate(self):
        t = self.cfg["traffic"]
        lot = carts({"wheat": 540, "hay": 250.01}, t, 0)
        self.assertEqual(lot["loads"], 3)
        self.assertAlmostEqual(lot["freight_d"], 790.01 * 0.317 * 10 / (424 * LB))
        self.assertEqual(carts({"hay": 1}, t, 3)["freight_d"], 6)

    def test_cash_and_capacity(self):
        for test in self.cfg["tests"].values():
            r = year(self.spec, self.area, **test)
            self.assertLessEqual(r["trial_days"], r["available_days"])
            self.assertAlmostEqual(
                sum(r["cost_d"].values()) + r["freight_d"], r["total_d"]
            )
            self.assertLess((r["paid_days_needed"] - 1) * r["net_day_d"], r["gap_d"])
            self.assertGreaterEqual(r["paid_days_needed"] * r["net_day_d"], r["gap_d"])
        self.assertLess(self.base["full_balance_d"], 0)
        for k in ["contract", "contract_lean", "contract_quiet"]:
            r = year(self.spec, self.area, **self.cfg["tests"][k])
            self.assertEqual(r["trial_balance_d"] > 0, k == "contract")

    def test_export_only_when_sold(self):
        wood = {
            "saw": {"board_m3": 0.02},
            "annual": {
                "c6": {
                    "observed_timing": {
                        "hewn": {"start_empty": [{"sold": 0}, {"sold": 100}]}
                    }
                }
            },
        }
        r = model(self.spec, {"garden_ha": self.area, "market_fields_ha": 0}, wood)[
            "cases"
        ]["base"]
        a, b = r["with_optional_boards_d"]
        self.assertEqual(a, r["trial_balance_d"])
        self.assertAlmostEqual(b - a, 2 * 10 * r["prices"]["craft"])
