"""Small independent checks of the plot and resource screens."""

import unittest

import numpy as np

from engine.calibrate import connected_sites, pack, crossing
from engine.layers.checks import check_enlargement, check_infrastructure


class CalibrationTests(unittest.TestCase):
    def test_landlocked_plot(self):
        free = np.ones((25, 30), bool)
        free[:, 9] = False
        street = np.zeros_like(free)
        street[:, 3] = True
        site = [15, 12, 6, 5]
        self.assertEqual(connected_sites([site], free, street), [])
        free[8:13, 9] = True
        self.assertEqual(connected_sites([site], free, street), [site])

    def test_plot_limits_and_spacing(self):
        ground = np.zeros((36, 47))
        mask = np.ones_like(ground, bool)
        mask[:, 15:20] = False
        config = dict(
            plot_m=[12, 18],
            cottage_pad_m=[7, 10],
            max_pad_relief_m=1.5,
            max_plot_centre_to_street_m=35,
        )
        self.assertFalse(pack(mask, ground, ground + 36, config))
        self.assertFalse(
            pack(mask, np.indices(ground.shape)[0].astype(float), ground, config)
        )
        sites = pack(mask, ground, ground, config)
        self.assertGreater(len(sites), 1)
        for x, y, w, h, *_ in sites:
            section = mask[y : y + h + 1, x : x + w + 1]
            self.assertEqual(section.shape, (h + 1, w + 1))
            self.assertTrue(section.all())
            section[:] = False

    def test_crossing_uses_scaled_transect(self):
        grid = np.full((101, 101), 10.0)
        grid[41:60, :] = -10.0
        refs = {"r": dict(cell=[0, 0], rot_rad=[0, 0, 0], game_xyz=[0, 0, 0])}
        meta = dict(
            origin_nw_game_xy=[-5000, 5000],
            pixel_step_game_xy=[100, -100],
            game_units_per_m=100,
            linear_scale_multiplier=2,
        )
        width = crossing(
            refs, {(0, 0): dict(xclw_raw_gu=0)}, grid, meta, dict(bridge="r")
        )
        self.assertEqual(width, 38.0)

    def test_new_households_and_unverified_resources(self):
        e = dict(
            target_population=12,
            target_households=3,
            vanilla_approx_residents=2,
            people_per_new_household=5,
            new_home_roles={"trade": 2},
        )
        stage = {"status": "proposed"}
        spec = dict(
            enlargement=e,
            calibration=dict(premises=["A"]),
            infrastructure=dict(
                fuel=dict(comparison_solid_m3_per_household_year=10),
                freight=dict(turning_radius_m=6.5),
                drainage=dict(min_crown_cover_m=1.2),
            ),
            gates=dict(L2_water_and_resources=stage),
        )
        self.assertFalse(check_enlargement(spec))
        off = {**spec, "enlargement": {**spec["enlargement"], "population_range": {"residents": [44, 60], "homes": [12, 14]}}}
        self.assertTrue(check_enlargement(off))
        self.assertFalse(check_infrastructure(spec))
        e["target_population"] = 15
        self.assertTrue(check_enlargement(spec))
        stage["check_ok"] = True
        self.assertEqual(len(check_infrastructure(spec)), 2)
