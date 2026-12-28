"""Where things stand once the village is drawn in. Every sheet and engine moves its old places through this one map.

Homes, doors, gates and yards move towards Alvor's forge. The river, the mill, the bridge and the outer roads stay where they are, and the
move fades out smoothly on the way to them. Buildings keep their size and turn. Settings: core in atlas/next.yaml.
"""

import numpy as np
from scipy import ndimage


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


class Layout:
    def __init__(self, core):
        self.c, self.anchor = core, np.array(core["anchor_m"], float)

    def pull(self, p):
        """How strongly a place moves: 1 in the village, 0 at the south road and the bridge."""
        p, f = np.asarray(p, float), self.c["fades_m"]
        across = lambda v, ends: ease((v - ends[0]) / (ends[1] - ends[0]))
        return across(p[..., 0], f["west"]) * across(p[..., 1], f["north"])

    def __call__(self, p):
        p = np.asarray(p, float)
        return p + self.pull(p)[..., None] * (self.c["share"] - 1) * (p - self.anchor)

    def shift(self, shape):
        """How far a whole building moves, so it keeps its size and turn."""
        mid = np.asarray(shape, float).mean(0)
        return self(mid) - mid


def narrow(z, wet, level, step, by_m, least_half_m=10):
    """Bring in both banks of the river. Streams stay as they are. Returns the new ground and water."""
    r = int(np.ceil(least_half_m / step))
    inner = ndimage.distance_transform_edt(wet) * step
    wide = ndimage.distance_transform_edt(~(inner >= least_half_m)) <= r * 1.5  # Water beside a wide reach
    bank = wet & wide & (inner <= by_m)
    top = level + 0.1 + 0.1 * (by_m - inner)  # A low shelf, dry at the usual level
    return np.where(bank, np.maximum(z, top), z), wet & ~bank
