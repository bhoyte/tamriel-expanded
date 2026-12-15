# Weathering Dragonsreach

[Compare eight frames](../pipeline/set/art/reach/Dragonsreach-Weather.html) · [Three-second cut](../pipeline/set/art/reach/Dragonsreach-Weather-3s.mp4) · [Editable scene](../pipeline/set/art/Whiterun-Weather02.blend) · [Aerial shot copy](../pipeline/set/work/WR-weather-02/WR-weather-02.blend)

Weather02 is the earlier material study. [West03](west_approach.md) is the current shared scene. Keep [Reach02](dragonsreach.md) for the unweathered comparison. The most useful angles are Bridge for the joints, Hillside for the layering of the crag, and Head-on for the silhouette. Lighting and sky change along with the surface finish. Each pair uses matching camera position, orientation and focal length. The cut preserves the earlier 32, 20 and 38 frame holds at 30 fps.

## Construction

- The long direction of each independent beam drives its grain. Variable wear, roughness, rain streaks and damp near the pool break up the exposed faces. The larger members have eased edges. New crest profiles, ties, rivets, edge bands and stone coping resolve the bridge at the lower camera.
- The dressed masonry has irregular joints and tonal variation. Moss and lichen favor upper rock surfaces. Fracture planes and two scales of displacement break up the rock silhouette. Smaller debris, grass and spruce branches sit around the larger ledges. The lamp details and pool ripples are static.
- The light uses a photographed sky plus a directional key and distant haze. Surrounding ridges are synthetic. The daylight, terrain shading and some shared stone finishes carry through into wider shots. The lower districts still use the initial wide architecture.
- The [profile check](../pipeline/set/art/reach/Weather02-profiles.json) reports mean absolute vertical errors of 3.71 survey units in front and 4.96 at the side. Reach02 measured 3.56 and 4.79. The change includes the new swept ridge carvings. All 20 camera poses and lenses match. The Gildergreen dimensions and housing ledger are unchanged.

The remaining weak areas for close photography are the stair edges, the regular spacing of the lights, interior depth behind windows, water behavior and a few hard wall transitions. Test a moving camera before locking shots. No construction, clearance, historical material or hydraulic claims are implied by this finish.

## Asset record

The local input folder is `pipeline/set/art/reach`. The Blender scene contains 20 packed image files. The art uses [Poly Haven CC0 assets](https://polyhaven.com/license). These are the source pages for the texture maps and sky.

| Surface | Sources |
| --- | --- |
| Timber and shingles | [Rough Wood](https://polyhaven.com/a/rough_wood), [Weathered Planks](https://polyhaven.com/a/weathered_planks) |
| Fittings | [Rusty Iron](https://polyhaven.com/a/rusty_iron) |
| Masonry | [Old Stone Wall 02](https://polyhaven.com/a/old_stone_wall_02), [Stone Wall](https://polyhaven.com/a/stone_wall) |
| Rock and ground | [Cliff Side](https://polyhaven.com/a/cliff_side), [Rock Face](https://polyhaven.com/a/rock_face), [Mossy Rock](https://polyhaven.com/a/mossy_rock), [Rock 01](https://polyhaven.com/a/rock_01), [Rocky Terrain 02](https://polyhaven.com/a/rocky_terrain_02) |
| Environment | [Approaching Storm](https://polyhaven.com/a/approaching_storm) |

The art file still links the private local reference library. Keep the project and working media local. Only original rendered frames enter the silent proof.

## Rebuild

Use Blender 5.3 in background mode with automatic script execution disabled. Use a fresh tag for revisions and keep the existing approved comparison inputs. The steps below document the current tag.

1. Start with `pipeline/set/work/WR-wide-01/WR-wide-01.blend` and run `-P tools/reach_finish.py -- Weather02`. The script extends the summit builder and loads the surface graphs in `tools/reach_materials.py`.
2. Render the new art file using `-P tools/sky_render.py -- reach/Weather02 1920 24 CITY QUARTER PORTRAIT RIBS FRONT ASCENT CROWN SE`.
3. Run `-P tools/check_reach.py -- Weather02` in Blender to check camera registration, texture packing, profiles, links and the ledger. The section grids from the [summit survey](dragonsreach.md) are required.
4. Run `python tools/reach_review.py --weather` to verify the renders and produce the 90-frame silent cut and comparison. Run `python tools/set_desk.py` and `python tools/check_set.py` after changing the registry.
