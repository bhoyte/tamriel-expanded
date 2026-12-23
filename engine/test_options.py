"""Access trials, using synthetic terrain and the public assumptions only."""

import unittest
from types import SimpleNamespace

import numpy as np

from engine import options as opt


class OptionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = opt.f.load_yaml(opt.f.sk.ROOT / "cities/riverwood/city.yaml")

    def test_stages_preserve_existing_residents(self):
        cases = [opt.stage(self.spec, m) for m in self.spec["access_options"]["stages"]]
        self.assertEqual(
            [s["enlargement"]["target_population"] for s, _ in cases],
            [34, 44, 54, 64, 74],
        )
        self.assertEqual(cases[0][0]["enlargement"]["target_households"], 10)
        self.assertEqual(cases[-1][1], 40)
        self.assertEqual(cases[-1][0]["enlargement"], self.spec["enlargement"])
        with self.assertRaises(ValueError):
            opt.stage(self.spec, [1, 2, 3, 4, 5])

    def test_main_range_has_its_own_labour_and_contracts(self):
        trials = opt.study_cases(self.spec)
        self.assertEqual(list(trials), ["44", "54", "34", "74"])
        for pop, homes in [("44", 12), ("54", 14)]:
            case, workers = trials[pop]
            self.assertEqual(case["enlargement"]["target_households"], homes)
            trade = case["provisioning"]["trade"]
            self.assertEqual(trade["labour_equivalents"], workers)
            self.assertEqual(
                case["provisioning"]["tests"]["contract_lean"]["crew"], workers // 2
            )
            self.assertEqual(trade["timing"], "large_river")
            self.assertLess(workers, 40)
        self.assertEqual(self.spec["enlargement"]["target_population"], 74)

    def test_pack_accounts_charge_hire_and_only_book_used_shifts(self):
        monthly = [0, 0, 16, 18, 13, 19, 20, 21, 20, 19, 16, 16]
        gauge = dict(mean=sum(monthly), shifts=[sum(monthly)], monthly_shifts=[monthly])
        wood = dict(
            gauges={"c6": {"large_river": gauge}},
            saw=opt.woodland.saw(self.spec["woodland"]["saw"]),
        )
        mech = {"races": {"north": {"length_m": 603.153}}}
        for pop in ("44", "54"):
            spec, workers = opt.study_cases(self.spec)[pop]
            prod = opt.production(spec, wood, mech, 85.5)
            b = prod["scenarios"]["local"]
            self.assertEqual(sum(prod["shifts"][0]), b["minimum_shifts"])
            self.assertLess(b["used_shifts"], sum(monthly))
            self.assertEqual(prod["ledger"][0]["unfilled"], 0)
            self.assertEqual(prod["ledger"][0]["sold"], 0)

            def replay(**kw):
                return opt.balance(
                    spec,
                    workers,
                    prod,
                    {"ha": 20},
                    0.307,
                    "pack",
                    {"run_m": 1581, "rest_count": 7},
                    **kw,
                )

            good = replay()
            lean = replay(food_case="contract_lean")
            high = replay(high=True)
            skilled = replay(high=True, craft=True)
            self.assertEqual(skilled["min_paid"], high["min_paid"])
            self.assertGreater(skilled["min_net_d"], high["min_net_d"])
            self.assertLess(
                replay(high=True, craft=True, food_case="contract_lean")["min_net_d"], 0
            )
            self.assertLess(
                replay(high=True, dairy=True, food_case="contract_lean")["min_net_d"], 0
            )
            self.assertGreater(lean["sources"]["total_ha"], good["sources"]["total_ha"])
            self.assertLess(lean["min_net_d"], good["min_net_d"])
            self.assertTrue(good["turn"]["stock_ok"])
            self.assertEqual(good["max_local_deficit"], 0)
            self.assertAlmostEqual(
                good["min_paid"] * good["wage_d"]
                + sum(good["receipts_d"].values())
                - good["bill_d"],
                good["min_net_d"],
            )
            spec["access_options"]["routes"]["pack"]["carrier"]["hire_d"] = 0
            self.assertAlmostEqual(
                replay()["min_net_d"] - good["min_net_d"],
                7 * good["turn"]["animal_days"] * 3.1,
            )

    def test_subdivision_detects_between_station_peak(self):
        strip = np.array([[[0.0, 0.0]], [[2.0, 0.0]]])
        z = np.zeros((3, 4))
        z[:, 1] = 5
        check = opt.audit_strip(strip, np.zeros(2), z, np.zeros(2), 1, 3.5)
        self.assertLess(check["tier_margin_m"], 0)

    def test_bounds_find_platform_beyond_pivot(self):
        r = dict(
            game_xyz=[0, 0, 0],
            bounds_gu=[-5, -1, -1, 5, 1, 1],
            name="WRStablePlat",
            form_id="test",
            rot_rad=[0, 0, np.pi / 2],
            disabled=False,
            enable_parent=False,
            scale=1,
        )
        s = SimpleNamespace(factor=1, plot={"regional_context": ([r], [])})
        self.assertEqual(opt.bound_hits(s, np.array([[4.0, 0.0]])), [])
        self.assertEqual(len(opt.bound_hits(s, np.array([[0.0, 4.0]]))), 1)

    def test_rendezvous_requires_both_loads(self):
        kg = {"wheat": 1000, "hay": 500}
        plan = opt.dispatch(kg, [500, 250], [1000, 500], 2)
        self.assertEqual(plan["lower_loads"], 4)
        self.assertEqual(plan["dates"], [[4], [4]])
        self.assertEqual(plan["peak_kg"], 1500)
        self.assertEqual(plan["active_days"], 1)

    def test_inventory_and_carrier_cost(self):
        spec, workers = opt.stage(self.spec, [1, 1, 0, 1, 1])
        p = spec["provisioning"]
        test = p["tests"]["contract"]
        row = opt.food.year(spec, 0.307, **test)
        traffic = {**p["traffic"], **test["road"]}
        route = {"run_m": 1404, "rest_count": 6}

        def service(n):
            return opt.carriage(spec, row, traffic, "pack", route, n)

        one, two = service(1), service(2)
        self.assertTrue(two["stock_ok"])
        self.assertEqual(two["upper_loads"], one["upper_loads"])
        self.assertGreater(one["extra_d"], two["extra_d"])
        self.assertLessEqual(two["last_day"], 35)
        self.assertEqual(two["animal_days"], 8 * two["active_days"])

    def test_paid_days_and_inventory_are_separate(self):
        spec, workers = opt.stage(self.spec, [1, 1, 0, 1, 1])
        b = dict(fire_m3=160, kiln_m3=8, other_round_m3=24, available_m3=300)
        prod = dict(
            scenarios={"hewn": b},
            saw={"log_m3": 0.15},
            shifts=[[0] * 12],
            ledger=[dict(produced=0, unfilled=1)],
        )

        def trial(**params):
            return opt.balance(
                spec,
                workers,
                prod,
                {"ha": 20},
                0.307,
                "pack",
                {"run_m": 1404, "rest_count": 6},
                **params,
            )

        base, high, retained = trial(), trial(high=True), trial(retained=True)
        self.assertAlmostEqual(high["min_net_d"] - base["min_net_d"], 2690)
        self.assertLess(retained["min_net_d"], base["min_net_d"])
        self.assertEqual(base["years"][0]["missing_boards"], 1)
        self.assertEqual(
            sum(base["turn"]["monthly_arrivals"]), 7 * base["turn"]["upper_loads"]
        )
        self.assertEqual(base["min_paid"], high["min_paid"])
