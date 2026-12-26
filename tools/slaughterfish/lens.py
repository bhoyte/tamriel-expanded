"""Does the camera ever pass through a real fish? Free, no pictures. Run: python tools/slaughterfish/lens.py [first last]

For every frame: how far the lens is from each fish, and whether it's inside one.
"""

import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).with_name("graybox.py")
first, last = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (1, 1416)


def load():
    global g
    sys.dont_write_bytecode = True
    os.environ["FISH"] = "real"
    sys.argv = ["graybox", "--", "check"]
    g = {"__file__": str(HERE), "__name__": "graybox"}
    exec(HERE.read_text(encoding="utf-8").split('if ARGS[0] == "check"')[0], g)


def look(n):
    F, got = g["F"], g["state"]((n - 1) / 24)
    cam, out = np.array(got[4], float), []
    for name, p in zip(("first hunter", "smaller fish", "second hunter", "giant"), got[:4]):
        if p is None:
            continue
        v, f = p.whole()[: F.BODY] - cam, F.FACES
        r = np.linalg.norm(v, axis=1)
        inside = False
        if r.min() < 60:  # Solid angle: 1 inside a closed skin, 0 outside
            a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            x, y, z = r[f[:, 0]], r[f[:, 1]], r[f[:, 2]]
            top = np.einsum("ij,ij->i", a, np.cross(b, c))
            under = x * y * z + (a * b).sum(1) * z + (b * c).sum(1) * x + (c * a).sum(1) * y
            inside = abs(np.arctan2(top, under).sum() / (2 * np.pi)) > 0.5
        out.append((float(r.min()), n, name, inside))
    return out


if __name__ == "__main__":
    with Pool(6, load) as pool:
        got = [x for r in pool.imap(look, range(first, last + 1), 16) for x in r]
    bad = [x for x in got if x[3]]
    print("nearest", [(n, name, round(d, 1)) for d, n, name, _ in sorted(got)[:8]])
    print("INSIDE A FISH at frames", [(n, name) for _, n, name, _ in bad] if bad else "none")
