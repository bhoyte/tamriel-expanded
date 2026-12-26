"""Do the real fish ever pass through each other where they shouldn't? Free, no pictures.

Run: FISH=real python tools/slaughterfish/touch.py miss | chase | shift | release
miss, chase: how deep any part of the hunter's head is inside the smaller fish, frame by frame. shift: which teeth are in it.
release: the same as miss, every quarter frame while the jaws let go.
"""

import os
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

which = sys.argv[1]
sys.dont_write_bytecode = True
os.environ["FISH"] = "real"
sys.argv = ["graybox", "--", "check"]
g = {"__file__": str(Path(__file__).with_name("graybox.py")), "__name__": "graybox"}
exec(Path(g["__file__"]).read_text(encoding="utf-8").split('if ARGS[0] == "check"')[0], g)
F = g["F"]
head = np.flatnonzero(F.VERTS[:, 0] > 26)[::3]


def deepest(h, s):
    """Signed gap between the hunter's head and the smaller fish's skin; negative is inside it."""
    v, f = s.whole()[: F.BODY], F.FACES
    m = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
    c, p = v[f].mean(1), h.whole()[head]
    d, k = cKDTree(c).query(p, k=9)
    inside = (np.einsum("...k,...k", p[:, None] - c[k], m[k]) < 0).mean(1) > 0.85
    return np.where(inside, -d[:, 0], d[:, 0]).min()


if which == "shift":
    for t in np.arange(23.8, 24.4, 1 / 24):
        h, s, *_ = g["state"](t)
        up, low = g["live"].room(F, h, s)
        print(f"{t:5.2f}", "upper", up.round(1), "lower", low.round(1))
elif which == "release":
    for n in np.arange(676, 706, 0.25):
        h, s, *_ = g["state"]((n - 1) / 24)
        print(f"{n:.2f}:{deepest(h, s):.1f}", end="  ")
    print()
else:
    a, b = (54, 78) if which == "miss" else (766, 830)
    got = []
    for n in range(a, b, 1 if which == "miss" else 2):
        h, s, *_ = g["state"](n / 24)
        if h is not None and s is not None:
            got.append((deepest(h, s), n + 1))
    print(which, "nearest", [(n, round(float(d), 1)) for d, n in sorted(got)[:6]], "CLEAR" if min(got)[0] > 0 else "TOUCHES")
