"""Regression tests for the Riverwood water-year comparison."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from engine.seasonal import (
    basin,
    downhill,
    contributors,
    smooth_period,
    tank_balance,
    gauge_data,
    schedule,
    groundwater,
)
from engine.hydrology import peak_queue, ROOT
from engine.schema import load_yaml


class SeasonalTests(unittest.TestCase):
    def test_outlet_competes_with_open_boundary(self):
        z = np.ones((13, 13)) * 9
        z[:, 6] = 12
        z[2:11, 2:5] = 3
        z[2:11, 8:11] = 3
        z[6, 8:] = 1
        z[4, 4] = -2
        z[6, 3] = 1
        seed = np.zeros_like(z, dtype=bool)
        seed[6, 3] = True
        m = basin(z, seed)
        self.assertTrue(m[4, 4])
        self.assertFalse(m[6, 9])

    def test_no_runoff_over_a_local_ridge(self):
        z = np.tile(np.array([0, 1, 2, 5, 3, 2, 1]), (5, 1))
        m = contributors(downhill(z), (2, 1))
        self.assertTrue(m[2, 2])
        self.assertFalse(m[2, 4])

    def test_periodic_mass_and_lag(self):
        pulse = np.zeros(365)
        pulse[-1] = 1000
        out = smooth_period(pulse, 120)
        self.assertAlmostEqual(sum(out), sum(pulse))
        self.assertGreater(out[0], out[1])
        np.testing.assert_allclose(smooth_period(np.full(365, 2.0), 45), 2.0)

    def test_subdaily_intermittency_and_recovery(self):
        # Exactly enough daily water, but the peak empties the small tank.
        draw = np.array([10.0, 2.0])
        produce = np.array([1.0, 11.0])
        self.assertEqual(tank_balance(produce, draw, 5, 2)["days_short"], 1)
        self.assertEqual(tank_balance(produce, draw, 9, 2)["days_short"], 0)
        self.assertEqual(tank_balance(produce * 0, draw, 99, 2)["unmet_l"], 12)

    def test_power_requires_stored_water_and_stops_for_ice_and_high_flow(self):
        p = dict(shift_m3=100, usable_m3=110, geometry_ok=True)
        op = dict(hands_off_lps=10, max_share=0.25)
        days = np.array([30, 30, 30, 30, 100, 30, 5, 30])
        closed = [False, False, True, False, False, False, False, False]
        runs = schedule(days, closed, 90, p, op)
        self.assertEqual(list(np.flatnonzero(runs)), [1, 7])
        self.assertFalse(schedule(days, closed, 90, {**p, "usable_m3": 99}, op).any())

    def test_demand_peak_can_fail_inside_90_metres(self):
        c = dict(peak_share=0.5, peak_hours=1, container_l=20, max_collection_min=5)

        def test(indices):
            return peak_queue(
                [60, 60], np.array(indices), np.array([20, 20]), 50, 100, [1, 1], c
            )

        self.assertFalse(test([0, 0])["collection_ok"])
        self.assertTrue(test([0, 1])["collection_ok"])

    def test_gauge_gap_is_an_error(self):
        cfg = dict(id="123", start="2000-01-01", end="2000-01-03")
        with TemporaryDirectory() as directory:
            f = Path(directory) / "record"
            f.write_text("USGS\t123\t2000-01-01\t20\tA\nUSGS\t123\t2000-01-03\t5\tA\n")
            with self.assertRaisesRegex(ValueError, "Non-contiguous"):
                gauge_data(f, cfg)

    def test_dry_busy_year_storage(self):
        from types import SimpleNamespace

        s = SimpleNamespace(
            spec=load_yaml(ROOT / "cities/riverwood/city.yaml"), plot={}
        )
        data = groundwater(s, dict(east=dict(ha=9.442692), south=dict(ha=13.676292)))
        dry = data["scenarios"]["dry"]
        self.assertGreater(dry["peak_busy_by_tank_l"]["12000"]["days_short"], 0)
        self.assertEqual(dry["peak_busy_by_tank_l"]["20000"]["days_short"], 0)
        self.assertEqual(dry["peak_basic"]["days_short"], 0)
        self.assertGreater(
            data["scenarios"]["drought"]["peak_busy_by_tank_l"]["20000"]["days_short"],
            0,
        )
