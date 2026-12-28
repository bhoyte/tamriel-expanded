"""Tests that the cards on S1 to S7 say what the data says."""

import json
import re
import unittest

from engine import cards
from engine.schema import load_yaml


class Cards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.F = cards.Facts("riverwood")
        except FileNotFoundError:
            raise unittest.SkipTest("run the engines first")

    def words(self, n):
        return json.dumps(load_yaml(self.F.src / f"draft/S{n}.yaml"), ensure_ascii=False)

    def test_no_sheet_still_speaks_of_the_bigger_village(self):
        for n in range(1, 8):
            self.assertEqual(re.findall(r"NH-[56]|44 people|12 homes|six new homes|rock ledge", self.words(n)), [], f"S{n}")

    def test_the_wood_on_s2_is_the_wood_in_the_budget(self):
        year = self.F.stage["year"]["wood_m3"]
        self.assertIn(f"about {year['forest_can_give']:.0f} m³ a year", self.words(2))
        self.assertAlmostEqual(year["forest_can_give"], self.F.goods["wood"]["cap_m3"], delta=0.5)

    def test_every_new_home_has_a_card(self):
        ids = {i["id"] for i in load_yaml(self.F.src / "draft/S4.yaml")["items"]}
        self.assertTrue(all(f"S4-{n}" in ids for n in self.F.new), ids)


if __name__ == "__main__":
    unittest.main()
