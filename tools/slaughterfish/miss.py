"""Does the first miss really miss? Prints how deep any part of the hunter's head or teeth is inside the smaller fish, frame by frame.

Run: python tools/slaughterfish/miss.py
"""

import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.argv = ["graybox", "--", "check"]
g = {"__file__": str(Path(__file__).with_name("graybox.py")), "__name__": "graybox"}
exec(Path(g["__file__"]).read_text(encoding="utf-8").split('if ARGS[0] == "check"')[0], g)
F, V, P = g["F"], g["VERTS"], g["PART"]
head = (V[:, 0] > 28) & (np.abs(V[:, 1]) < 9)


def inside(prey, points):
    """How deep the points sit in the prey anywhere along it, body and jaws together."""
    q = (points - prey.spot) @ prey.R / prey.size
    near = np.argmin(((q[:, None, :2] - prey.path[None]) ** 2).sum(2), 1)
    x, off = F.GRID[near], q[:, :2] - prey.path[near]
    y = -off[:, 0] * np.sin(prey.turn[near]) + off[:, 1] * np.cos(prey.turn[near])
    along = off[:, 0] * np.cos(prey.turn[near]) + off[:, 1] * np.sin(prey.turn[near])
    d, w, c = F.at(F.ST, x)
    snout = x > 39
    d, w = np.where(snout, 7.0, d), np.where(snout, 6.0, w)
    e = np.sqrt((y / (w / 2)) ** 2 + ((q[:, 2] - c) / (d / 2)) ** 2)
    return np.where((np.abs(along) < 1) & (x > -51) & (x < 60), (1 - e) * w / 2, -9).max() * prey.size


if __name__ == "__main__":
    worst = -9
    for n in range(24, 48):
        h, s, *_ = g["state"](n / 24)
        deep = inside(s, h.place(V[head], P[head]))
        worst = max(worst, deep)
        print(f"frame {n + 1}  {n / 24:.2f} s  jaw {h.jaw:4.1f}  " + ("clear" if deep <= 0 else f"touching, {deep:.1f} cm deep"))
    print("MISSES CLEANLY" if worst <= 0 else f"STILL HITS by {worst:.1f} cm")
