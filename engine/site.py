"""The finished ground of a place, read back from its landscape file."""

from __future__ import annotations

import json

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from engine.adapters.skyrim import ROOT
from engine.schema import load_yaml


class Site:
    def __init__(self, city):
        self.city = city
        self.spec = load_yaml(ROOT / "cities" / city / "city.yaml")
        self.folder = ROOT / "pipeline" / "cities" / city
        land = json.loads((self.folder / "landscape/report.json").read_text(encoding="utf-8"))["main"]
        code = np.asarray(Image.open(self.folder / "landscape/height.png")).astype(float)
        self.height = (code - 32768) * land["scale_z"] / 12800 + land["centre_z_m"]
        self.origin = np.array([land["west_m"], -land["north_m"]])
        self.step = land["size_m"] / (land["vertices"] - 1)

    def ground(self, xy):
        """Ground level at points given as metres east and metres north."""
        p = np.asarray(xy, float)
        at = np.stack([(self.origin[1] - p[..., 1]) / self.step, (p[..., 0] - self.origin[0]) / self.step])
        return map_coordinates(self.height, at.reshape(2, -1), order=1, mode="nearest").reshape(p.shape[:-1])
