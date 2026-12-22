"""First occupation field study, using synthetic ground only."""

import unittest
from types import SimpleNamespace

import numpy as np

from engine import fieldwork as fw


class FieldworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = fw.f.load_yaml(fw.f.sk.ROOT / "cities/riverwood/city.yaml")
        cls.cfg = cls.spec["fieldwork"]

    def test_hollow_spills_at_its_lowest_rim(self):
        z = np.tile(np.arange(9.0)[:, None], (1, 9))
        z[4, 4] = 0
        water = np.zeros_like(z, bool)
        water[0] = True
        self.assertEqual(fw.descend(z, (6, 4), water)[1], "hollow")
        level = fw.spill_surface(z, water)
        self.assertGreaterEqual(level[4, 4], 3)
        self.assertLess(level[4, 4], 3.01)
        self.assertEqual(fw.descend(level, (6, 4), water)[1], "hit")
        np.testing.assert_allclose(np.delete(level.ravel(), 40), np.delete(z.ravel(), 40), atol=0.01)

    def test_catchment_includes_ground_above_a_hollow(self):
        z = np.tile(np.arange(10.0)[:, None], (1, 7))
        z[5, 3] = 1
        hit = np.zeros_like(z, bool)
        hit[2] = True
        water = np.zeros_like(hit)
        dry = fw.intercept(z, hit, 2, water)[0].sum()
        wet = fw.intercept(fw.spill_surface(z, water), hit, 2, water)[0].sum()
        self.assertGreater(wet, dry)

    def test_shared_drains_add_up_and_loops_fail(self):
        np.testing.assert_allclose(fw.accumulate([1, 2, 3, 4], [2, 2, 3, None]), [1, 2, 6, 10])
        with self.assertRaises(ValueError):
            fw.accumulate([1, 1], [1, 0])

    def slope(self, bench):
        """Straight tread falling 5% across a hillside, with an optional bank on both sides."""
        x, y = np.arange(0, 121.0), -np.arange(0, 81.0)
        z = np.tile(100 - 0.05 * x + 0.3 * (y[:, None] + 40), (1, 1))
        z = np.where(abs(y[:, None] + 40) < 1.6, 100 - 0.05 * x, z)
        z = z + np.where(abs(y[:, None] + 40) >= 1.6, bench, 0)
        D = np.arange(0, 81.0)
        xy = np.c_[D + 20, np.full(len(D), -40.0)]
        strip = xy[:, None] + np.array([[0, -0.9], [0, 0], [0, 0.9]])
        tread = 100 - 0.05 * xy[:, 0]
        wet = np.where(y[:, None] < -78, 0.0, 50.0) * np.ones_like(z)
        spec = {"access_options": {"routes": {"pack": {"width_m": 1.8}}}}
        s = SimpleNamespace(spec=spec, plot={
            "haul_surface": (np.zeros(2), z, 1.0, np.full_like(z, 20), None, wet, None),
            "pack_trace": (D, xy, tread, None, strip, None),
            "tread": (tread, None, None),
        })
        return s

    def test_open_hillside_drains_to_river(self):
        s = self.slope(0)
        rain = fw.runoff(s, self.cfg["runoff"])
        net = fw.drain_network(s, self.cfg["runoff"], rain)
        self.assertEqual(net["trapped"], 0)
        self.assertTrue(all(r["ends"] == "river" for r in net["sections"] if r["outlet"]))
        own = sum(r["area_m2"] for r in net["sections"])
        leaving = sum(r["total_lps"][0] for r in net["sections"] if r["to"] is None)
        self.assertAlmostEqual(leaving, fw.storm(own, self.cfg["runoff"])[0])

    def test_sunken_trail_is_reported(self):
        s = self.slope(30)
        rain = fw.runoff(s, self.cfg["runoff"])
        net = fw.drain_network(s, self.cfg["runoff"], rain)
        self.assertEqual(net["outlets"], 0)
        self.assertEqual(net["trapped"], 1)

    def test_yard_zones_fit_without_overlap(self):
        w, h = self.spec["access_options"]["yard"]["size_m"]
        cover = np.zeros((h, w), int)
        for x, y, a, b in self.cfg["zones"].values():
            cover[y + h // 2 : y + b + h // 2, x + w // 2 : x + a + w // 2] += 1
        self.assertEqual(cover.max(), 1)
        self.assertEqual(cover.min(), 1)

    def test_carrier_days_wait_for_goods(self):
        kg = {"wheat": 1000, "hay": 500}
        plan = fw.op.dispatch(kg, [500, 250], [1000, 500], 2, workdays=[6])
        self.assertEqual(plan["dates"], [[5], [5]])
        with self.assertRaises(ValueError):
            fw.op.dispatch(kg, [500, 250], [1000, 500], 2, workdays=[4])
        with self.assertRaises(ValueError):
            fw.op.dispatch(kg, [500, 250], [1000, 500], 2, workdays=[6, 7])


if __name__ == "__main__":
    unittest.main()
