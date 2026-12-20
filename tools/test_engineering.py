"""Fault injections for the current proposal. No files are modified."""

from copy import deepcopy
import unittest
from build_engineering import design, verify
from plan_geometry import sites, terrain
from plan_streets import body_clearance


class EngineeringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.master = design()
        verify(cls.master)

    def setUp(self):
        self.d = deepcopy(self.master)

    def test_full_footprint_intersections(self):
        low, high = terrain(sites["D6-RES-S4"])
        self.assertGreater(high - low, 0.5)
        self.assertEqual(14, len(self.d["streets"]["prior_conflicts"]))

    def test_unsupported_site(self):
        self.d["pads"]["D6-RES-S5"]["cells"].clear()
        with self.assertRaisesRegex(ValueError, "Missing support"):
            verify(self.d)

    def test_grade(self):
        s = self.d["streets"]
        s["nodes"][s["routes"]["AV-2"]["nodes"][3]][2] += 8
        with self.assertRaisesRegex(ValueError, "Deck grade"):
            verify(self.d)

    def test_wide_road(self):
        s = self.d["streets"]
        s["edges"][0]["width_m"] = 400
        with self.assertRaisesRegex(ValueError, "Carriageway blocked"):
            verify(self.d)

    def test_cart(self):
        s = self.d["streets"]
        p = [s["nodes"][i] for i in s["trips"]["South"]]
        self.assertLess(
            body_clearance(p, dict(vehicle_width_m=7, vehicle_length_m=6)), 0
        )

    def test_missing_walk(self):
        self.d["walks"].popitem()
        with self.assertRaisesRegex(ValueError, "Missing residential access"):
            verify(self.d)

    def test_mid_run_cover(self):
        t = self.d["sewers"]["SEW-W"]
        row = t["profile"][len(t["profile"]) // 2]
        row[4] = row[2] + t["crown_m"] + 1.19
        with self.assertRaisesRegex(ValueError, "Crown cover"):
            verify(self.d)

    def test_adverse_fall(self):
        p = self.d["sewers"]["SEW-W"]["profile"]
        p[3][2] -= 0.1
        with self.assertRaisesRegex(ValueError, "Drain fall"):
            verify(self.d)

    def test_pressure_at_low_point(self):
        self.d["water"]["mains"]["SP-13"]["points"][300][2] = -10
        with self.assertRaisesRegex(ValueError, "Supply profile"):
            verify(self.d)

    def test_disconnected_transfer(self):
        self.d["water"]["transfers"]["P-C1-C2"]["points"][-1][2] += 1
        with self.assertRaisesRegex(ValueError, "Broken head tank connection"):
            verify(self.d)

    def test_double_counted_moat(self):
        self.d["flows"]["summer"]["west"] += 4
        with self.assertRaisesRegex(ValueError, "Water budget"):
            verify(self.d)


if __name__ == "__main__":
    unittest.main()
