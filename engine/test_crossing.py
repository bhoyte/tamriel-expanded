import unittest

import numpy as np

from engine import bridge as b
from engine import palisade as pl
from engine.adapters.skyrim import ROOT
from engine.schema import load_yaml


class Crossing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = load_yaml(ROOT / "cities/riverwood/city.yaml")
        cls.cfg = cls.spec["hydrology"]["bridge"]

    def test_deck_keeps_the_cart_grade_and_meets_the_roads(self):
        x = np.linspace(-42, 42, 1681)
        z = b.deck(self.cfg, x)
        self.assertAlmostEqual(z[0], self.cfg["deck_level_m"])
        self.assertAlmostEqual(z[-1], self.cfg["deck_level_m"])
        self.assertLessEqual(100 * abs(np.gradient(z, x)).max(), self.spec["infrastructure"]["freight"]["max_cart_grade_pct"])

    def test_arches_spring_from_the_set_level_and_miss_each_other(self):
        rings = b.arches(self.cfg)
        for a in rings:
            edge = a["level"] + np.sqrt(a["r"] ** 2 - a["span"] ** 2 / 4)
            self.assertAlmostEqual(edge, self.cfg["springing_m"])
            self.assertAlmostEqual(float(b.soffit(self.cfg, a["x"])), a["crown"])
        for p, q in zip(rings, rings[1:]):
            pier = q["x"] - q["span"] / 2 - p["x"] - p["span"] / 2
            self.assertGreaterEqual(pier, max(p["span"], q["span"]) / 5)
        self.assertTrue(np.isnan(b.soffit(self.cfg, 41.0)))

    def test_waterway_counts_only_the_openings(self):
        cfg = dict(self.cfg, springing_m=0)
        d = np.arange(-50, 50, 0.01)
        area = b.waterway(cfg, d, np.full(d.shape, -2.0), 0.0)
        self.assertAlmostEqual(area, 2 * sum(a["span_m"] for a in cfg["arches"]), delta=0.2)

    def test_arch_formula(self):
        row = b.strength(dict(self.cfg, ring_m=1.0, fill_m=0.4), dict(a=0.5))[1]
        self.assertAlmostEqual(row["provisional_axle_t"], 740 * 1.4**2 / 18**1.3)
        self.assertAlmostEqual(row["allowed_axle_t"], row["provisional_axle_t"] / 2)

    def test_stones_face_outwards(self):
        st = b.Stones(1)
        b.pillar(st, 0, 0, 2, 0, 3, [0.6, 0.4])
        m = st.mesh()
        p = m["xyz"][m["tri"]]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        self.assertTrue(((n * m["normal"][m["tri"]].mean(1)).sum(1) >= 0).all())
        self.assertLess(m["tri"].max(), len(m["xyz"]))

    def test_culvert_carries_the_heavy_storm_when_half_blocked(self):
        cfg, run = self.spec["crossing"]["culvert"], self.spec["fieldwork"]["runoff"]
        flow = b.culvert_flow(cfg, cfg["catchment_m2"], max(run["rain_mm_h"]), run["coefficient"])
        self.assertGreater(flow["fall_pct"], 0.5)
        self.assertGreater(flow["capacity_ls"], flow["storm_ls"])


class Gates(unittest.TestCase):
    def setUp(self):
        self.cfg = load_yaml(ROOT / "cities/riverwood/city.yaml")["palisade"]
        fine = np.linspace(0, 40, 161)
        self.plan = dict(
            a=np.array([0.0, 0]), along=np.array([1.0, 0]), out=np.array([0, 1.0]), length=40.0, at=20.0,
            posts=np.r_[np.linspace(0, 17, 6), np.linspace(23, 40, 6)], fine=fine, deck=np.full(161, self.cfg["deck_m"]), road_z=0.0, row=dict(stairs_at=0.2),
        )

    def ground(self, xy):
        return np.zeros(np.asarray(xy).shape[:-1])

    def test_road_crossing(self):
        road = np.array([[12.0, y, 0] for y in np.linspace(-9, 9, 19)])
        self.assertAlmostEqual(pl.crosses(np.zeros(2), np.array([1.0, 0]), road)[0], 12.0)

    def test_gate_stays_open_for_a_cart(self):
        st = pl.build(self.plan, self.cfg, self.ground)
        fact = pl.report(self.plan, self.cfg, st, self.ground)
        self.assertGreater(fact["headroom_m"], 2.7)
        p = st.mesh()["xyz"]
        # Nothing stands in the road below the headroom, apart from the corner braces.
        blocked = (abs(p[:, 0] - 20) < 1.9) & (abs(p[:, 1]) < 1.5) & (p[:, 2] < 2.6)
        self.assertFalse(blocked.any())

    def test_wall_closes_the_rest(self):
        p = pl.build(self.plan, self.cfg, self.ground).mesh()["xyz"]
        face = np.sort(p[(abs(p[:, 1] - 1.2) < 0.2) & (p[:, 2] < -0.3), 0])
        self.assertLess(np.diff(face[face < 17]).max(), 0.13)  # one missing log would leave 0.2


if __name__ == "__main__":
    unittest.main()
