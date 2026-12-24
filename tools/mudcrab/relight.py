"""Give a finished biology shot the film's new light, then render it with film.py's own options.

Run: blender -b pipeline/mudcrab/brood_male.blend -P tools/mudcrab/relight.py -- still 40 1 48 96
Earlier weeks (male, ovary) turn amber. Her brood (hatch) takes the green daylight of the river scene. Writes lit_<shot>_<mode>/.
"""

from pathlib import Path

import bpy

scene = bpy.context.scene
shot = Path(bpy.data.filepath).stem.split("_")[1]
past = shot in ("male", "ovary")
wash = (1.0, 0.72, 0.42) if past else (0.80, 1.0, 0.92)
back = (0.060, 0.034, 0.014) if past else (0.034, 0.090, 0.076)
nodes, links = scene.world.node_tree.nodes, scene.world.node_tree.links
sky = nodes["Background"]
ramp = next((n for n in nodes if n.type == "VALTORGB"), None)
if ramp:
    for e, k in zip(ramp.color_ramp.elements, (0.5, 1.5)):
        e.color = (*[q * k for q in back], 1)
else:
    sky.inputs["Color"].default_value = (*back, 1)
for o in scene.objects:
    if o.type == "LIGHT" and not (not past and o.name.startswith("Through")):  # Light through the eggs stays warm
        o.data.color = [a * b for a, b in zip(o.data.color, wash)]
if not past:
    for m in bpy.data.materials:
        if m.name.startswith("Far fold"):  # The far side of her flap falls away into green water
            m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.2
code = (Path(__file__).parent / "film.py").read_text(encoding="utf-8").replace("name = Path(bpy.data.filepath).stem", f'name = "lit_{shot}"')
exec(code)
