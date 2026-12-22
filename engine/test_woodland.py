"""Small material balance, board reserve and forest regression tests."""

import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np

from engine.woodland import (
    sk,
    load_yaml,
    series,
    patch_filter,
    annual_series,
    budget,
    saw,
)


class WoodlandTests(unittest.TestCase):
    def setUp(self):
        self.spec = load_yaml(sk.ROOT / "cities/riverwood/city.yaml")
        self.mech = {"races": {"north": {"length_m": 603.153}}}
        self.cfg = self.spec["woodland"]["saw"]
        self.fast = self.cfg["fast_feed_m_min"]

    def test_patch_area_does_not_include_background_or_diagonal_fragments(self):
        grid = np.eye(4, dtype=bool)
        grid[0, 1] = True
        self.assertEqual(patch_filter(grid, 0.1, 0.25).sum(), 3)

    def test_incomplete_stream(self):
        with TemporaryDirectory() as directory:
            f = Path(directory) / "stream.dat"
            f.write_text("Date,Q\nYYYY-MM-DD,l/s\n2015-01-01,1\n2015-01-03,2\n")
            with self.assertRaisesRegex(ValueError, "Missing"):
                series(f, 2015, 2015)

    def test_excess_kerf_and_residue(self):
        with self.assertRaises(ValueError):
            saw({**self.cfg, "kerf_m": 0.02})
        with self.assertRaises(ValueError):
            saw({**self.cfg, "usable_offcut_share_of_log": 0.7})

    def test_no_wood_or_no_water(self):
        for area, shifts in [(0, 200), (80, 200), (150, 0)]:
            r = budget(self.spec, self.mech, area, shifts)
            self.assertEqual(r["export_m3"], 0)
            self.assertEqual(r["processed_logs"], 0)
            self.assertEqual(r["slab_credit_m3"], 0)

    def test_mass_conservation_and_saw_grade_limit(self):
        data = budget(self.spec, self.mech, 142, 44, feed=self.fast, hewn=True)
        v = saw(self.cfg)
        self.assertGreater(data["export_m3"], 0)
        self.assertLessEqual(
            data["export_m3"] + data["local_boards_m3"], data["potential_boards_m3"]
        )
        direct = sum(data[k] for k in ["fire_m3", "other_round_m3", "kiln_m3"])
        self.assertAlmostEqual(
            data["harvest_needed_m3"],
            direct + data["processed_logs"] * v["log_m3"] - data["slab_credit_m3"],
        )
        self.assertLessEqual(data["harvest_needed_m3"], data["available_m3"])
        self.spec["woodland"]["forest"]["saw_grade_share"] = 0.01
        self.assertEqual(
            budget(self.spec, self.mech, 142, 44, feed=self.fast, hewn=True)[
                "export_m3"
            ],
            0,
        )

    def test_handling_limits_output(self):
        fixed = budget(
            self.spec,
            self.mech,
            142,
            44,
            feed=self.fast,
            hewn=True,
            fixed_handling=True,
        )
        self.assertEqual(fixed["export_m3"], 0)
        self.assertGreater(fixed["minimum_shifts"], 44)

    def test_lean_years_consume_previous_surplus(self):
        r = annual_series(
            self.spec, self.mech, 142, [55, 36, 61, 18, 28, 66], self.fast, hewn=True
        )
        self.assertEqual(r["years_surplus"], 4)
        self.assertAlmostEqual(r["largest_drawdown_m3"], 8.499456)
        self.assertAlmostEqual(r["banked_export_m3_year"], 3.571904)
        stock = 0
        for row in r["start_empty"]:
            self.assertEqual(
                stock + row["produced"],
                row["local_orders"]
                - row["unfilled"]
                + row["sold"]
                + row["rejects"]
                + row["ending_stock"],
            )
            self.assertEqual(row["unfilled"], 0)
            stock = row["ending_stock"]
        self.assertEqual(r["start_empty"][0]["sold"], 0)
        deficit = annual_series(self.spec, self.mech, 142, [55, 18], self.fast)
        self.assertEqual(deficit["banked_export_m3_year"], 0)
