import copy
import json
import unittest

import numpy as np

from engine import rooms
from engine.atlas import paths
from engine.schema import load_yaml

CFG = load_yaml(paths("riverwood")[1] / "buildings.yaml")
SPOT = dict(door_m=[6.3, 0], base_m={})


def new(name="NH-1"):
    return rooms.build(name, CFG)


def wrong(b, beds=5):
    return rooms.check(b, SPOT, 5.0, CFG, {}, beds)[0]


class Rooms(unittest.TestCase):
    def test_a_new_home_works(self):
        self.assertEqual(wrong(new()), [])

    def test_a_blocked_door_is_found(self):
        b = new()
        hall = next(r for r in b["rooms"] if r["id"] == "hall")
        hall["items"] += rooms.spread([dict(k="table", at=[5.5, 3.5])], CFG["kinds"])
        self.assertTrue(any("blocks the front door" in w for w in wrong(b)))

    def test_a_walled_off_room_is_found(self):
        b = new()
        b["doors"] = [d for d in b["doors"] if "sleep" not in d["between"]]
        self.assertTrue(any("no way into Sleeping room" in w for w in wrong(b)))

    def test_a_loft_without_its_ladder_is_found(self):
        b = new()
        for r in b["rooms"]:
            r["items"] = [i for i in r["items"] if i.get("to") != "loft_a"]
        self.assertTrue(any("no way into Loft over the work room" in w for w in wrong(b)))

    def test_a_bed_too_near_the_fire_is_found(self):
        b = new()
        next(r for r in b["rooms"] if r["id"] == "hall")["items"] += rooms.spread([dict(k="cot", at=[7.4, 6.1])], CFG["kinds"])
        self.assertTrue(any("from the fire" in w for w in wrong(b, 6)))

    def test_flipping_twice_changes_nothing(self):
        b = new()
        self.assertEqual(json.dumps(rooms.flipped(rooms.flipped(copy.deepcopy(b)))), json.dumps(b))

    def test_the_roof_is_lowest_at_the_wall(self):
        b = new()
        wall, ridge = rooms.under_roof(b, 6.0, 3.25), rooms.under_roof(b, 6.0, 6.2)
        self.assertLess(float(wall), float(ridge))
        self.assertAlmostEqual(float(ridge), 6.83 - 0.1 - 0.15, 2)

    def test_openings_sit_in_the_wall_they_name(self):
        b = rooms.build("Gerdur's house", CFG)
        o = next(o for o in b["openings"] if o["wall"] == "left")
        self.assertEqual(rooms.shell_of(b, o)["id"], "wing")

    def test_a_misspelt_setting_is_found(self):
        b = new()
        b["openings"][0][True] = "body"
        self.assertTrue(any("unknown setting" in w for w in wrong(b)))

    def test_a_note_cut_short_by_a_comma_is_found(self):
        self.assertEqual(rooms.cut_short(CFG), [])
        self.assertEqual(rooms.cut_short(dict(a=[{"note": "Cups", "soap": None}])), ["/a[0]/soap"])

    def test_the_village_has_a_bed_for_everyone(self):
        file = paths("riverwood")[0] / "data/rooms.json"
        if not file.exists():
            self.skipTest("run engine.rooms first")
        data, _ = rooms.run("riverwood")
        self.assertEqual(data["problems"], {})
        self.assertEqual(data["totals"]["beds"], 34 + 10)
        self.assertTrue(all(np.isfinite(r["logs_m3"]["all"]) for r in data["buildings"]))


if __name__ == "__main__":
    unittest.main()
