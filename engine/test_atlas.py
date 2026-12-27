import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from engine import atlas, vernacular

GOOD = dict(id="S1-inn", name="Inn", job="Beds", why="By the fork", basis="game", game_ref="A1", at_m=[10, -10])


class Drafts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.out, self.drafts = root / "out", root / "drafts"
        (self.out / "data").mkdir(parents=True)
        (self.drafts / "draft").mkdir(parents=True)
        # Ground falling 1 m for every 10 m east, over a 100 m square.
        z = np.tile(np.linspace(65535, 0, 101), (101, 1)).astype(np.uint16)
        Image.fromarray(z).save(self.out / "data/ground_16bit.png")
        land = dict(window=dict(west=0, east=100, north=0, south=-100, pixels=101, step_m=1), ground=dict(low=0, high=10), landmarks=[dict(id="A1", name="Inn", at_m=[10, -10])])
        (self.out / "data/land.json").write_text(json.dumps(land))
        rows = [("RW-HIST-1", 3, True, ""), ("RW-HIST-2", 3, False, ""), ("RW-REC-1", 4, False, "Superseded by RW-REC-2."), ("RW-REC-2", 4, False, ""), ("RW-REC-3", 4, False, "Supersedes RW-REC-4. Trial."), ("RW-REC-4", 4, False, "")]
        tier = {3: "tier3_historical_parallel", 4: "tier4_reconstruction"}
        (root / "claims.jsonl").write_text("\n".join(json.dumps(dict(id=i, tier=tier[t], verified=v, notes=n)) for i, t, v, n in rows))
        self.sheets("drafted")

    def sheets(self, status):
        (self.drafts / "sheets.yaml").write_text(json.dumps(dict(sheets=[dict(id="S1", status=status, show_landmarks=True)])))

    def problems(self, *items):
        if items:
            (self.drafts / "draft/S1.yaml").write_text(json.dumps(dict(items=items)))
        with mock.patch.object(atlas, "paths", return_value=(self.out, self.drafts)):
            return atlas.check("x")

    def test_strips_stay_on_open_ground_and_every_point_has_its_own_card(self):
        code = np.zeros((101, 101), np.uint8)
        code[:, 50:60] = 1
        Image.fromarray(code).save(self.out / "data/walkable.png")
        moves = dict(walkable=dict(file="walkable.png", west=0, north=0, step_m=1), pinch_points=[dict(id="P1", at_m=[20, -20])], tight_spots=[], buildings={"Inn": {}})
        (self.out / "data/movement.json").write_text(json.dumps(moves))
        cards = [dict(shows="P1"), dict(shows="Inn")]
        dry = dict(id="KC-1", path_m=[[5, -20], [40, -20]])
        run = lambda items, *strips: list(atlas.strips(dict(items=items, keep_clear=strips), self.out / "data"))
        self.assertEqual(run(cards, dry), [])
        self.assertIn("crosses water", run(cards, dict(dry, path_m=[[5, -20], [80, -20]]))[0])
        self.assertIn("30 m from the nearest", run(cards, dict(dry, path_m=[[5, -50], [40, -50]]))[0])
        self.assertIn("P1: needs one card", run(cards[1:], dry)[0])
        self.assertIn("has 2", run(cards + [dict(shows="Inn")], dry)[0])

    def test_good_sheet(self):
        self.assertEqual(self.problems(GOOD), [])

    def test_missing_draft_matters_only_once_drafted(self):
        self.assertEqual(len(self.problems()), 1)
        self.sheets("ready")
        self.assertEqual(self.problems(), [])

    def test_every_item_needs_a_reason_and_a_basis(self):
        self.assertIn("no why", self.problems(dict(GOOD, why=""))[0])
        self.assertIn("basis must be", self.problems(dict(GOOD, basis="guess"))[0])
        self.assertIn("no sources", self.problems(dict(GOOD, basis="source"))[0])
        self.assertIn("needs a question", self.problems(dict(GOOD, basis="open"))[0])

    def test_landmarks_stay_put_unless_the_move_is_stated(self):
        self.assertIn("not where A1", self.problems(dict(GOOD, at_m=[30, -10]))[0])
        self.assertEqual(self.problems(dict(GOOD, at_m=[30, -10], moved_m=20)), [])
        self.assertIn("missing", self.problems({k: v for k, v in GOOD.items() if k != "game_ref"})[0])

    def test_sloping_ground_under_a_building_must_be_answered(self):
        home = dict(GOOD, id="S1-home", game_ref=None, footprint=True, at_m=[[50, -50], [60, -50], [60, -56], [50, -56]])
        self.assertIn("falls 1.0 m", self.problems(GOOD, home)[0])
        self.assertEqual(self.problems(GOOD, dict(home, ground_treatment="stone storey")), [])

    def test_claims_must_be_known_current_and_used_for_what_they_are(self):
        cite = lambda basis, *ids: self.problems(dict(GOOD, basis=basis, sources=list(ids)))
        self.assertEqual(cite("source", "RW-HIST-1"), [])
        self.assertEqual(cite("calculated", "RW-REC-2", "RW-REC-3"), [])
        self.assertIn("not in the claims ledger", cite("source", "RW-HIST-9")[0])
        self.assertIn("not verified", cite("source", "RW-HIST-2")[0])
        self.assertIn("our own hypothesis", cite("source", "RW-REC-2")[0])
        self.assertIn("replaced", cite("calculated", "RW-REC-1")[0])
        self.assertIn("replaced", cite("calculated", "RW-REC-4")[0])

    def test_outside_the_map_and_repeated_ids(self):
        far = dict(GOOD, game_ref=None, at_m=[500, -10])
        self.assertEqual(len(self.problems(GOOD, far)), 2)


class Buildings(unittest.TestCase):
    def test_roof_slope(self):
        a = np.array([[[0, 0, 5], [4, 0, 5], [0, 3, 8]], [[4, 0, 5], [4, 3, 8], [0, 3, 8]]], float)
        self.assertEqual(vernacular.roof(a), [45, 45, 45])

    def test_distance_to_a_road(self):
        gap, way = vernacular.nearest(np.array([5.0, 3]), np.array([[0.0, 0], [10, 0], [10, 10]]))
        self.assertAlmostEqual(gap, 3)
        self.assertEqual(vernacular.turned(way, np.array([0.0, 1])), 90)


if __name__ == "__main__":
    unittest.main()
