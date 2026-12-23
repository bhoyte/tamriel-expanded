"""Cameras and lit frames for the cart roads in the open Unreal editor.

The roads themselves are part of the landscape. Run `python -m engine.terrain`,
`engine.unreal_terrain`, `engine.water` and `engine.unreal_water` first, then
this for the cameras, then `python -m engine.unreal_roads riverwood gate`.
"""

from __future__ import annotations

import sys

from engine.adapters.skyrim import ROOT
from engine.schema import load_yaml
from engine.unreal_terrain import LOOK, SAVE, Editor
from engine.unreal_water import CAMERA, CLEAR

FOLDER = "L3_Roads"


def run(city):
    spec = load_yaml(ROOT / "cities" / city / "city.yaml")
    editor = Editor()
    print("replaced", editor.python(CLEAR, level=spec["terrain"]["landscape"]["unreal"]["level"], folder=FOLDER))
    print("cameras", editor.python(CAMERA, folder=FOLDER, views=spec["roads"]["looks"]))
    print("unsaved", editor.python(SAVE))


def look(city, name):
    """Ask the editor for one lit frame. It writes the file shortly after."""
    folder = ROOT / "pipeline" / "cities" / city / "roads"
    folder.mkdir(exist_ok=True)
    file = (folder / f"L3_{name}.png").as_posix()
    Editor().python(LOOK.replace("'RW_LookCamera'", f"'RW_Look_{name}'"), file=file)
    return file


if __name__ == "__main__":
    print(look(sys.argv[1], sys.argv[2])) if len(sys.argv) > 2 else run(sys.argv[1])
