"""Check the river frames before they are cut together: none missing, none blank, no stutters, and the story's promises kept.

Run: python tools/mudcrab/check_river.py [folder]        default river_cut
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / "pipeline/mudcrab" / (sys.argv[1] if len(sys.argv) > 1 else "river_cut")
WANT = [*range(1, 913), *range(1001, 1205)]


def small(n):
    p = ROOT / f"{n:04d}.png"
    return np.asarray(Image.open(p).convert("L").resize((54, 96), Image.BOX), "f4") if p.exists() else None


if __name__ == "__main__":
    with Pool(6) as pool:
        got = dict(zip(WANT, pool.map(small, WANT, 16)))
    notes = {q["frame"]: q for q in map(json.loads, (ROOT / "notes.jsonl").read_text().splitlines())}
    missing = [n for n in WANT if got[n] is None]
    print("missing", len(missing), missing[:12])
    print("blank", [n for n in WANT if got[n] is not None and got[n].std() < 3])
    step = {n: float(np.abs(got[n] - got[n - 1]).mean()) for n in WANT if n - 1 in got and got[n] is not None and got[n - 1] is not None}
    odd = []
    for n, v in step.items():  # A frame that jumps far more than those around it
        near = [step[m] for m in range(n - 6, n + 7) if m != n and m in step]
        if len(near) > 5 and v > 3 * np.median(near) + 1.5:
            odd.append((n, round(v, 1), round(float(np.median(near)), 1)))
    print("jumps (frame, change, usual)", odd)
    left = {n: v["left"] for n, v in notes.items() if n < 1000}
    empty = [n for n in sorted(left) if n > 469 and left[n] == 0]
    print("young at the start", left.get(469), "| hatch empty from frame", empty[0] if empty else None, "| any back on her later", any(left[n] for n in left if empty and n > empty[0]))
    back = {n: v["back"] for n, v in notes.items() if n < 1000}
    print("lowest her back goes, cm above the water", min(back.values()) if back else None)
    wet = [n for n in sorted(notes) if n < 1000 and notes[n]["eye"] < 0]
    print("camera under water, frames", wet[0] if wet else None, "to", wet[-1] if wet else None)
