"""The safeguards must catch the mistakes that made us build them. Old settings are read from Git, nothing is checked out."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from engine import founding
from engine.schema import load_yaml

ROOT = founding.ROOT
OLD = {"the wheel stood still": "d428949", "a wooden channel turned the wheel": "294ab3c"}
WANTED = ["cities/riverwood/city.yaml", "cities/riverwood/atlas/flume.yaml", "cities/riverwood/atlas/mill.yaml", "cities/riverwood/atlas/helgen.yaml"]


def old_version(commit, folder):
    for name in WANTED:
        r = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{name}"], capture_output=True)
        if r.returncode == 0:
            file = Path(folder) / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(r.stdout)
    (Path(folder) / "cities/riverwood/atlas").mkdir(parents=True, exist_ok=True)
    return Path(folder) / "cities/riverwood/atlas"


class OldVersions(unittest.TestCase):
    def setUp(self):
        self.c = load_yaml(ROOT / "cities/riverwood/atlas/founding.yaml")

    def judge(self, commit):
        with tempfile.TemporaryDirectory() as folder:
            try:
                atlas = old_version(commit, folder)
                lines, sizes = founding.judge(self.c, atlas, None)
            except FileNotFoundError:
                self.skipTest("This copy has no Git history")
        return {r["id"] for r in lines if not r["ok"]}, {r["id"]: r for r in sizes if not r["ok"]}

    def test_both_old_versions_fail_on_the_river_and_the_road(self):
        for name, commit in OLD.items():
            with self.subTest(name):
                lines, sizes = self.judge(commit)
                self.assertLessEqual({"river_turns_wheel", "cart_from_helgen"}, lines)
                self.assertLessEqual({"wheel_speed", "river_speed", "helgen_slope"}, set(sizes))
                self.assertGreater(sizes["river_speed"]["times_worse"], 7)


class Rules(unittest.TestCase):
    def sizes(self, measure, value):
        c = dict(twice_as_bad=2, measures=[dict(id="m", what="Thing", unit="m", **measure)])
        return next(founding.enlarge(c, {"m": value}))

    def test_works_at_game_size_and_fails_at_ours(self):
        r = self.sizes(dict(better="more", at_least=2), dict(game=3, ours=1.8))
        self.assertIn("our enlargement broke it", r["why"])

    def test_more_than_twice_as_bad_needs_an_answer(self):
        self.assertFalse(self.sizes(dict(better="less"), dict(game=10, ours=21))["ok"])
        self.assertTrue(self.sizes(dict(better="less"), dict(game=10, ours=19))["ok"])
        said = dict(better="less", accepted=dict(up_to=3, why="Fine"))
        self.assertTrue(self.sizes(said, dict(game=10, ours=27))["ok"])
        self.assertFalse(self.sizes(said, dict(game=10, ours=31))["ok"])

    def test_nothing_and_no_number_are_not_amounts(self):
        for bad in (0, float("inf"), float("nan")):
            self.assertFalse(self.sizes(dict(better="more"), dict(game=1, ours=bad))["ok"])

    def test_the_road_is_measured_and_not_taken_from_its_setting(self):
        self.assertAlmostEqual(founding.measured_slope([[i, 0, 0.27 * max(0, i - 50)] for i in range(100)]), 27, places=1)

    def test_a_line_must_point_to_a_real_sheet(self):
        line = dict(id="x", line="Beds", ours="works", shown_on="S99", value="Ten beds for guests upstairs")
        self.assertFalse(next(founding.compare(dict(works_in_game=[line]), {}, {"S12"}))["ok"])
        self.assertTrue(next(founding.compare(dict(works_in_game=[line | dict(shown_on="S12")]), {}, {"S12"}))["ok"])

    def test_a_reading_stops_counting_when_the_sheet_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "s.yaml"
            file.write_text("a: 1", encoding="utf-8")
            c = dict(read_from=dict(S1=["s.yaml"]))
            r = dict(sheet="S1", by="codex", read_on="2026-12-27", stay=True, why="Fast water, dry ground and a road both ways", seen=founding.fingerprint(c, folder, "S1"))
            sheets = [dict(id="S1", status="checked")]
            self.assertTrue(next(founding.signed(c | dict(reviews=[r]), sheets, folder))["ok"])
            file.write_text("a: 2", encoding="utf-8")
            self.assertFalse(next(founding.signed(c | dict(reviews=[r]), sheets, folder))["ok"])

    def test_a_change_from_the_game_needs_a_reason_and_a_source(self):
        line = dict(id="x", line="Thatch", ours="changed", why="", sources=[])
        self.assertFalse(next(founding.compare(dict(works_in_game=[line]), {}))["ok"])
        line |= dict(why="The hearth burns right under the thatch", sources=["RW-REC-041"])
        self.assertTrue(next(founding.compare(dict(works_in_game=[line]), {}))["ok"])

    def test_a_finished_sheet_needs_a_founder_who_would_stay(self):
        sheets = [dict(id="S1", status="checked"), dict(id="S2", status="drafted")]
        self.assertEqual([r["ok"] for r in founding.signed(dict(reviews=[]), sheets)], [False])
        yes = dict(sheet="S1", by="claude", read_on="2026-12-27", stay=True, why="Fast water, dry ground and a road both ways")
        self.assertTrue(next(founding.signed(dict(reviews=[yes]), sheets))["ok"])
        self.assertFalse(next(founding.signed(dict(reviews=[yes | dict(stay=False)]), sheets))["ok"])

    def real(self, ours, **change):
        place = dict(name="Carrabassett", width_m=65, depth_m=0.9, sources=["RW-HIST-109"])
        row = dict(id="river", what="River", exists=["RW-LORE-003"], match=["width_m", "depth_m"], places=[place]) | change
        return next(founding.real_places(dict(real_within=2, enlarged=[row]), {"river": ours}))

    def test_a_river_stretched_downwards_has_no_real_place(self):
        self.assertTrue(self.real(dict(width_m=67, depth_m=1.15))["ok"])
        got = self.real(dict(width_m=67, depth_m=3.16))  # What we had drawn until 28 December 2026
        self.assertFalse(got["ok"])
        self.assertEqual(got["off_in"], "depth_m")

    def test_two_places_cannot_each_cover_half(self):
        wide = dict(name="Wide and deep", width_m=65, depth_m=9, sources=["x"])
        thin = dict(name="Thin and shallow", width_m=5, depth_m=0.9, sources=["x"])
        self.assertFalse(self.real(dict(width_m=65, depth_m=0.9), places=[wide, thin])["ok"])

    def test_our_own_invention_is_no_evidence(self):
        ours = dict(width_m=65, depth_m=0.9)
        self.assertFalse(self.real(ours, exists=["RW-REC-059"])["ok"])
        self.assertFalse(self.real(ours, exists=[])["ok"])
        self.assertTrue(self.real(ours, exists=[], invented="The game shows a turning wheel and our river is too slow")["ok"])

    def test_a_missing_number_or_place_fails(self):
        self.assertFalse(self.real(dict(width_m=65))["ok"])
        self.assertFalse(self.real(dict(width_m=65, depth_m=0.9), places=[])["ok"])

    def test_nothing_is_enlarged_without_a_place_or_a_reason(self):
        c = dict(enlarged=[dict(id="river")], stretch=[dict(what="Width", real=["river"]), dict(what="Doors", no_place="Human size")])
        self.assertEqual(list(founding.unmatched(c)), [])
        c["stretch"] += [dict(what="Lake"), dict(what="Cliffs", real=["cliff"])]
        self.assertEqual(len(list(founding.unmatched(c))), 2)

    def test_no_reason_is_cut_short_by_a_stray_comma(self):
        c = load_yaml(Path(__file__).parents[1] / "cities/riverwood/atlas/founding.yaml")
        for r in c["came_for"] + c["never_break"] + c["works_in_game"] + c["measures"]:
            self.assertNotIn(None, r.values(), r)


if __name__ == "__main__":
    unittest.main()
