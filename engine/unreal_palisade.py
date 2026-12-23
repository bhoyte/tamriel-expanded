"""Build the three gates and walkways in the open Unreal editor.

Run after the terrain step: `python -m engine.unreal_palisade riverwood`, then the
same command with a camera name for a lit frame.
"""

from __future__ import annotations

import json
import sys

import numpy as np

from engine import hydrology as hy
from engine import palisade as pl
from engine.adapters.skyrim import ROOT
from engine.site import Site
from engine.unreal_bridge import MATERIAL, MESH, write
from engine.unreal_terrain import LOOK, SAVE, Editor
from engine.unreal_water import CAMERA, CLEAR

FOLDER = "L3_Palisade"


def plans(site):
    """Lay out every line on the finished ground and the finished roads."""
    lines = json.loads((site.folder / "landscape/roads.json").read_text(encoding="utf-8"))
    roads = {k: np.array(v) for k, v in lines.items()}
    s = hy.Survey(site.spec, site.folder / "base")
    return pl.layout(s, site.spec["palisade"], site.ground, roads)


def shapes(site):
    cfg, out, facts = site.spec["palisade"], {}, {}
    for k, (name, plan) in enumerate(plans(site).items()):
        st = pl.build(plan, cfg, site.ground, seed=3 + k)
        out[f"Gate{name.title()}"] = st.mesh()
        facts[name] = pl.report(plan, cfg, st, site.ground)
    return out, facts


def run(city):
    site = Site(city)
    cfg, land = site.spec["palisade"]["unreal"], site.spec["terrain"]["landscape"]["unreal"]
    meshes, facts = shapes(site)
    folder = site.folder / "palisade"
    folder.mkdir(exist_ok=True)
    (folder / "report.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    editor = Editor()
    print("replaced", editor.python(CLEAR, level=land["level"], folder=FOLDER))
    print(editor.python(MATERIAL, path=cfg["material"], textures=cfg["textures"], numbers=cfg["numbers"]))
    for name, mesh in meshes.items():
        at = write(folder, name, mesh)
        print(name, editor.python(MESH, files=folder.as_posix(), name=name, folder=FOLDER, folder_path=site.spec["water_surface"]["unreal"]["meshes"], material=cfg["material"], centre=at))
    editor.python(CAMERA, folder=FOLDER, views=site.spec["palisade"]["looks"])
    print("unsaved", editor.python(SAVE))


def look(city, name):
    """Ask the editor for one lit frame. It writes the file shortly after."""
    file = (ROOT / "pipeline" / "cities" / city / "palisade" / f"L3_{name}.png").as_posix()
    Editor().python(LOOK.replace("'RW_LookCamera'", f"'RW_Look_{name}'"), file=file)
    return file


if __name__ == "__main__":
    print(look(sys.argv[1], sys.argv[2])) if len(sys.argv) > 2 else run(sys.argv[1])
