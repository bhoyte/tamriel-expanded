"""Hydraulic scenarios and release checks that need no local game files."""

import unittest

import numpy as np
from scipy.sparse.csgraph import dijkstra

from engine.hydrology import ROOT, run, intersects_box, recovery, street_graph, wetted
from engine.layers.checks import check_infrastructure, water_demand
from engine.schema import load_yaml


class HydrologyTests(unittest.TestCase):
    def setUp(self):
        self.spec = load_yaml(ROOT / "cities/riverwood/city.yaml")
        self.water = self.spec["infrastructure"]["water"]

    def test_isolated_section_and_interpolated_banks(self):
        x = np.arange(-2, 5)
        z = np.array([2, 0, -2, 0, 2, -1, 2])
        self.assertEqual(wetted(x, z, 0), (2, 2))
        self.assertEqual(wetted(x, z, 1), (3, 4.5))
        self.assertEqual(wetted(x, z, -2), (0, 0))
        self.assertEqual(wetted(x, z, 3), (None, None))

    def test_crossing_between_samples_and_grazing_contact(self):
        for y, hit in [(0, True), (1, True), (1.1, False)]:
            self.assertEqual(
                intersects_box(np.array([[-4, y], [4, y]]), [-1, -1], [1, 1]), hit
            )

    def test_no_diagonal_shortcut(self):
        free = np.eye(2, dtype=bool)
        self.assertTrue(
            np.isinf(dijkstra(street_graph(free), directed=False, indices=0)[3])
        )
        free[0, 1] = True
        self.assertEqual(dijkstra(street_graph(free), directed=False, indices=0)[3], 2)

    def test_storage_cannot_fix_a_repeating_deficit(self):
        budgets = water_demand(self.spec)
        busy = budgets["busy"]
        self.assertEqual(busy["delivered_l_day"], 5980)
        self.assertAlmostEqual(busy["gross_l_day"] * 0.85, 5980)
        self.assertAlmostEqual(
            busy["storage_hours"] * busy["min_source_lps"] * 3600, 12000
        )
        bad, marginal, sufficient = recovery([0.05, 0.07, 0.09], budgets)
        self.assertIsNone(bad["normal_days_to_refill_after_busy_day"])
        self.assertGreater(marginal["one_busy_six_normal_balance_l"], 0)
        self.assertLess(marginal["two_busy_five_normal_balance_l"], 0)
        self.assertEqual(sufficient["normal_days_to_refill_after_busy_day"], 0)

    def test_gate_uses_all_loads_and_evidence(self):
        self.assertFalse(check_infrastructure(self.spec))
        self.spec["gates"]["L2_water_and_resources"]["check_ok"] = True
        self.water["seasonal_source_lps"] = dict(
            spring=0.09, summer=0.07, autumn=0.09, winter=None
        )
        issues = " ".join(check_infrastructure(self.spec))
        self.assertIn("deficit in summer", issues)
        self.assertIn("unknown in winter", issues)
        self.assertIn("Water collection", issues)
        self.assertIn("crossing_scour_and_loads", issues)
        self.assertNotIn("deficit in spring", issues)

    def test_invalid_losses(self):
        self.water["losses_fraction"] = 1
        with self.assertRaises(ValueError):
            water_demand(self.spec)

    @unittest.skipUnless(
        (ROOT / "pipeline/cities/riverwood/base/height_gu.npy").is_file(),
        "local survey unavailable",
    )
    def test_local_reference_scenario(self):
        _, report, _ = run("riverwood")
        self.assertFalse(report["cascade"]["raw_connected"])
        self.assertTrue(report["cascade"]["trial_connected"])
        mill = report["mill"]
        self.assertTrue(
            all(row["main_path"] and row["mill_path"] for row in mill["stages"])
        )
        self.assertGreater(mill["naive_rim_m"][0], 0)
        self.assertLess(mill["reset_rim_m"][0], 0)
        self.assertGreater(mill["min_bed_gap_m"], 0)
        self.assertFalse(
            any(r["intersects_mill_bounds"] for r in mill["races"].values())
        )
        stages = {r["stage_m"]: r for r in report["bridge"]["stages"]}
        self.assertTrue(stages[2]["margin_ok"])
        self.assertTrue(stages[4]["margin_ok"])
        self.assertLess(stages[4]["open_m2"], stages[4]["unobstructed_m2"])
        service = report["distribution"]
        self.assertEqual(len(service["walks_m"]), 18)
        self.assertTrue(service["within_limit"])
        self.assertGreater(service["min_residual_head_m"], 0)
        for feed in service["feeds"]:
            self.assertGreater(feed["min_head_over_ground_m"], 0)
            self.assertLess(
                feed["peak_static_bar"], self.water["max_static_pressure_bar"]
            )
            self.assertLess(
                feed["length_m"], self.water["distribution"]["allowance_length_m"]
            )
