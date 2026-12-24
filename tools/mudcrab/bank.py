"""Shape of the river bank at the crab's spawn, for the mudcrab set. Run: python -m tools.mudcrab.bank

Reads the Riverwood ground at our size and writes a small height patch centred on the shoreline.
Local axes: x runs along the shore, y runs inland, z is height above the water. Metres.
"""

import json

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates

from engine.adapters import skyrim as sk
from engine.landfacts import Land

SPAWN = (716.6, -1304.1)  # LvlMudcrab in Skyrim.esm, at our size
HALF, GAP = 12.0, 0.25


def main():
    land = Land("riverwood")
    i, j = land.near(*SPAWN)
    ids, _ = label(land.wet)
    river = ids == np.bincount(ids[ids > 0]).argmax()  # Not the small pool behind the bank
    away, near = distance_transform_edt(~river, return_indices=True)
    shore = np.array([land.west + near[1][i, j] * land.step, land.north - near[0][i, j] * land.step])
    inland = np.array(SPAWN) - shore
    inland /= np.linalg.norm(inland)
    along = np.array([inland[1], -inland[0]])
    r = np.arange(-HALF, HALF + GAP / 2, GAP)
    u, v = np.meshgrid(r, r)
    z = gaussian_filter(land.z, 0.7)
    sample = lambda p: map_coordinates(z, land.cell(p[..., 0], p[..., 1]), order=3)
    line = shore + r[:, None] * inland
    edge = r[(sample(line) > 0) & (r > -2)][0]  # Where the ground really leaves the water
    shore = shore + edge * inland
    h = sample(shore + u[..., None] * along + v[..., None] * inland)
    out = sk.ROOT / "pipeline/mudcrab/bank.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(half_m=HALF, gap_m=GAP, shore_m=shore.tolist(), inland=inland.tolist(), spawn_inland_m=float(np.dot(np.array(SPAWN) - shore, inland)), height_m=h.round(3).tolist())), encoding="utf-8")
    k = len(r) // 2
    print("shore", shore.round(1), "inland points", inland.round(2), "spawn", round(float(np.dot(np.array(SPAWN) - shore, inland)), 1), "m inland")
    print("profile, y -> z", {float(r[n]): round(float(h[n, k]), 2) for n in range(0, len(r), 8)})


if __name__ == "__main__":
    main()
