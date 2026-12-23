"""Small material balance, board reserve and forest regression tests."""

import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np

from engine.woodland import (
    sk,
    load_yaml,
    series,
    river_calendar,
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

    def test_river_water_is_only_an_upper_bound(self):
        import datetime as dt
        from unittest.mock import patch

        dates = [dt.date(2019, 1, 1) + dt.timedelta(days=i) for i in range(365)]
        q = np.arange(1, 366, dtype=float)
        ref = dict(days=365, mean_m3s=183, mill_working_days=272 * 365.25 / 365)
        basin = dict(
            trials={"colder, Krycklan c6": ref}, needed_basin_km2=1, lake_km2=1
        )
        with patch("engine.hinterland.lake", return_value=q):
            cal = river_calendar(self.spec, basin, "c6", dates, q)
            self.assertLess(cal["mean"], cal["mean_water_days"])
            self.assertEqual(cal["monthly_shifts"][0][0], 0)
            self.assertEqual(cal["monthly_shifts"][0][4], 19)
            self.spec["livelihood"]["calendar"]["mill_crew"] = 100
            self.assertEqual(
                river_calendar(self.spec, basin, "c6", dates, q)["mean"], 0
            )
            ref["days"] = 364
            with self.assertRaisesRegex(ValueError, "Stale"):
                river_calendar(self.spec, basin, "c6", dates, q)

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

    def test_only_the_flume_is_renewed(self):
        r = budget(self.spec, self.mech, 142, 44, hewn=True)
        self.assertAlmostEqual(r["works_initial_sawn_m3"], 603.153 * 1.45 * 0.04 * 2)
        self.assertAlmostEqual(
            r["works_annual_sawn_m3"], r["works_initial_sawn_m3"] / 20
        )
        self.assertIsNone(r["stone_bridge_upkeep_d_year"])
        self.assertEqual(r["optional_gates_m3"], 390)
        self.spec["woodland"]["demand"]["optional_gates_m3"] = 0
        self.spec["hydrology"]["bridge"]["opening_m"] *= 2
        self.assertEqual(
            budget(self.spec, self.mech, 142, 44, hewn=True),
            {**r, "optional_gates_m3": 0},
        )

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
        fast = budget(self.spec, self.mech, 142, 44, feed=self.fast, hewn=True)
        self.assertLess(fixed["export_m3"], fast["export_m3"])
        self.assertGreater(fixed["minimum_shifts"], fast["minimum_shifts"])

    def test_lean_years_consume_previous_surplus(self):
        r = annual_series(
            self.spec, self.mech, 142, [55, 36, 61, 18, 28, 66], self.fast, hewn=True
        )
        self.assertEqual(r["years_surplus"], 4)
        self.assertAlmostEqual(r["largest_drawdown_m3"], 5.666304)
        self.assertAlmostEqual(r["banked_export_m3_year"], 4.775232)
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
