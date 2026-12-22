"""Synthetic tests of geometry, traction and inventory. No game files needed."""

import unittest
import numpy as np
from engine import freight as f


class WagonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = f.load_yaml(f.sk.ROOT / "cities/riverwood/city.yaml")
        cls.cfg = cls.spec["northern_freight"]

    def test_bilinear_and_southward_rows(self):
        z, g = f.sample(
            np.array([[1.0, 3.0], [5.0, 7.0]]),
            np.array([0.0, 0.0]),
            2,
            np.array([[1.0, -1.0]]),
        )
        np.testing.assert_allclose(z, [4])
        np.testing.assert_allclose(g, [[1, -2]])
        with self.assertRaises(ValueError):
            f.sample(np.zeros((3, 3)), np.zeros(2), 2, np.array([[-0.1, -1]]))

    def test_road_rests_and_short_edge(self):
        d = np.arange(0, 401, 2)
        edge = np.full(len(d) - 1, 1.8)
        g = np.repeat((-d * 0.05)[:, None], 11, axis=1)
        h, centres, _ = f.profile(d, edge, g, [0, -20], 7.5, self.cfg)
        self.assertAlmostEqual(h[-1], -20)
        grade = abs(np.diff(h)) / edge
        self.assertLessEqual(grade.max(), 0.0750001)
        for c in centres:
            self.assertLessEqual(grade[abs(d[:-1] + 1 - c) <= 7].max(), 0.005001)
        self.assertIsNone(f.profile(d, edge, g, [0, -20], 5, self.cfg)[0])

    def test_peak_only_includes_both_edges(self):
        d = np.arange(0, 100, 2)
        g = np.repeat([[-3.0, 0.0, 5.0]], len(d), axis=0)
        h, _, _ = f.profile(d, np.diff(d), g, [1, 1], 7.5, self.cfg, peak_only=True)
        self.assertAlmostEqual(np.max(abs(h[:, None] - g)), 4)

    def test_horse_self_lift_and_resistance(self):
        team = self.cfg["team"]
        self.assertAlmostEqual(f.effort(0.075, 0.05, 1, 890, team), 0.2975)
        rows = f.traction(self.spec, dict(run_m=2800, rest_count=21))["results"]
        pair = {
            r["surface"]: r
            for r in rows
            if (r["team"], r["tare_kg"], r["payload_kg"]) == (2, 356, 540)
        }
        self.assertTrue(pair["ordinary"]["short_ok"])
        self.assertFalse(pair["ordinary"]["sustained_ok"])
        self.assertFalse(pair["mud"]["short_ok"])
        self.assertGreater(pair["ordinary"]["restart_stress"], 0.25)
        self.assertGreater(
            pair["ordinary"]["loaded_brake_N"], pair["ordinary"]["empty_brake_N"]
        )

    def test_deliveries_preserve_buffer(self):
        p = self.spec["provisioning"]
        case = p["tests"]["contract"]
        annual = f.food.year(self.spec, 0.307, **case)
        t = {**p["traffic"], **case["road"]}
        result = f.delivery_window(self.spec, annual, t)
        self.assertEqual(
            (result["mixed"], result["hay"], result["free_slots"]), (11, 9, 15)
        )
        self.assertTrue(result["food_pass"])
        with self.assertRaises(ValueError):
            f.delivery_window(self.spec, annual, {**t, "bulk_closed_days": 250})
