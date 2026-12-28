"""The gray box must notice what a person would trip over."""

import unittest
from types import SimpleNamespace

import numpy as np

from engine import graybox


def wall(a, b, low, top, kind="tarred_plank", owner="House"):
    return dict(p=np.array([[*a, low], [*b, low], [*b, top], [*a, top]], float), kind=kind, owner=owner)


def village(ground=0.0, faces=(), trees=(), walks=(), steps=True, second=None, openings=()):
    """One 6 by 4 m house on flat ground at `ground`, with its floor at 1 m and its door to the south."""
    ring = [(0, 0), (6, 0), (6, 4), (0, 4)]
    f = [wall(a, b, -1, 1.05, "fieldstone_plinth") for a, b in zip(ring, ring[1:] + ring[:1])]
    f += [wall(a, b, 1, 3) for a, b in zip(ring, ring[1:] + ring[:1])]
    f += [dict(p=np.array([[0, 0, 3], [6, 0, 3], [6, 4, 4], [0, 4, 4]], float), kind="pine_shingle", owner="House")]
    if steps:
        f += [dict(p=np.array([[2, -0.3 * k, 1.2 - 0.2 * k], [4, -0.3 * k, 1.2 - 0.2 * k], [4, 0.3 - 0.3 * k, 1.2 - 0.2 * k], [2, 0.3 - 0.3 * k, 1.2 - 0.2 * k]], float), kind="cut_lumber", owner="House") for k in (1, 2, 3, 4, 5)]
    sc = SimpleNamespace(
        faces=f + list(faces), trees=[dict(at_m=t, z=ground, height_m=12, kind="pine") for t in trees],
        walks=[dict(start="A", end="B", line_m=w) for w in walks], openings=list(openings), high=lambda x, y: np.full(np.shape(x), float(ground)), g=SimpleNamespace(x=np.array([500, 600]), y=np.array([600, 500])),
    )
    plan = dict(House=dict(floor_m=1.0, door_m=[3, 0], middle_m=[3, 2], right=[1, 0], out=[0, -1], size_m=[6, 4]))
    if second is not None:
        sc.faces.append(dict(p=np.array(second, float), kind="pine_shingle", owner="House 2"))
        plan["House 2"] = dict(floor_m=None)
    return graybox.faults(sc, plan, np.array([[-50, -50, ground], [-40, -50, ground], [-30, -50, ground]], float))


class Faults(unittest.TestCase):
    kinds = staticmethod(lambda found: sorted({f["kind"] for f in found}))

    def test_a_sound_house_has_none(self):
        self.assertEqual(village(walks=[[[-5, -5], [12, -5]]], trees=[[20, 20]]), [])

    def test_a_base_that_ends_in_the_air(self):
        self.assertIn("floating", self.kinds(village(ground=-1.5)))

    def test_a_door_over_a_drop(self):
        self.assertEqual(self.kinds(village(steps=False)), ["door"])

    def test_a_tree_through_the_roof(self):
        self.assertEqual(self.kinds(village(trees=[[3, 2]])), ["tree"])

    def test_a_path_through_a_wall(self):
        self.assertEqual(self.kinds(village(walks=[[[-5, 2], [12, 2]]])), ["path"])

    def test_a_rail_across_a_path_blocks_it_and_a_post_beside_it_does_not(self):
        path = [[[-5, -5], [12, -5]]]
        self.assertEqual(self.kinds(village(faces=[wall((3, -7), (3, -3), 0, 1.1, owner="Rail")], walks=path)), ["path"])
        self.assertEqual(village(faces=[wall((3, -5.1), (3, -4.9), 0, 1.7, owner="Post")], walks=path), [])

    def test_an_opening_drawn_too_narrow(self):
        gate = [dict(id="Bar", at_m=[20, 0], width_m=6, line_m=[[16.5, 0], [23.5, 0]])]
        rails = lambda gap: [wall((16, 0), (20 - gap / 2, 0), 0, 1.1, owner="Bar"), wall((20 + gap / 2, 0), (24, 0), 0, 1.1, owner="Bar")]
        self.assertEqual(self.kinds(village(faces=rails(5), openings=gate)), ["opening"])
        self.assertEqual(village(faces=rails(6), openings=gate), [])
        self.assertEqual(self.kinds(village(faces=[wall((16, 0), (24, 0), 0, 1.1, owner="Bar")], openings=gate)), ["opening"])

    def test_two_roofs_that_touch(self):
        self.assertEqual(self.kinds(village(second=[[5, 1, 3], [9, 1, 3], [9, 3, 4], [5, 3, 4]])), ["overlap"])
        self.assertEqual(village(second=[[8, 1, 3], [12, 1, 3], [12, 3, 4], [8, 3, 4]]), [])


if __name__ == "__main__":
    unittest.main()
