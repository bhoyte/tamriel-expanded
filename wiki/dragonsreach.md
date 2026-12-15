# Dragonsreach in the first second

[Play the vertical study](../pipeline/set/art/reach/Dragonsreach-3s.mp4) · [Compare all views](../pipeline/set/art/reach/Dragonsreach.html) · [Editable scene](../pipeline/set/art/Whiterun-Reach02.blend) · [Shared city guide](set_desk.md)

The head-on view shows the narrow roof cap and swept finials above two gables, dark masonry arcades, stepped timber halls, two round windows and low spreading wings. Follow it with the bridge ribs to give the entrance scale. Finish at the Gildergreen to put the hall in Whiterun. The three-second proof uses stills with hard cuts after 32 and 52 frames at 30 fps. No music, titles, crowds or camera animation. Check recognition with viewers and check captions against the actual Shorts interface before finishing a shot.

## Registration and evidence

The supplied front, Cloud District and aerial images guided the shapes and framing. The local BSA and PyNifly readers measured the placed castle components in the bridge frame. Look northeast from the portal origin at E618 N584. The measured bridge, entrance, main building and upper timber tower reach 230.2, 255.3, 297.2 and 381.9 survey units respectively. Roof geometry and materials are authored for the set. Measurement grids and working files stay local.

The [profile test](../pipeline/set/art/reach/Reach02-profiles.json) compares the highest projected point every quarter unit over the central 150 units across the front and from −65 to 194 along the side. It uses the same intervals for both models. Mean absolute vertical errors dropped from 24.44 to 3.56 in front and 16.26 to 4.79 on the side. The test excludes outlying tips and the far rear. It cannot assess visual recognition, materials, interior geometry or structural feasibility.

The model keeps the previous hill, floor ledger and mature Gildergreen. Rocks and planting around the upper pool and stair were cleared locally. The light and background were adjusted, so compare geometry separately from color in the two Crown images. Visible limitations include repeating shingles, angular rocks, simplified carving and close bridge supports. Validate connections at the steps and water before street-level shooting.

## Working files

The five portrait bookmarks in the art scene are Head-on, Three-quarter, Bridge, City and Ascent. The render helper also selects landscape cameras by name. Fresh shot copies inherit the new shared collection, daylight and world. The [aerial work copy](../pipeline/set/work/WR-reach-02/WR-reach-02.blend) uses the registered SW and SE cameras. Existing files retain their own version.

For reproducibility, run from the project root with the original survey and WR-wide-01 starter. Keep Reach02 intact. For revisions, choose another tag, update the tag in the review builder and register only after checks.

1. Use Blender’s bundled Python to run `tools/reach_survey.py` with the local Skyrim data directory argument if the measurement grid is missing.
2. Open the starter in background Blender with auto-execution disabled and run `-P tools/reach_build.py -- Reach02`. The summit is its own collection under the shared city.
3. Render the saved scene using `-P tools/sky_render.py -- reach/Reach02 1920 20 CITY PORTRAIT RIBS QUARTER FRONT CROWN SE ASCENT`.
4. Run background Blender with `-P tools/check_reach.py -- Reach02` to check both profiles and the unchanged floor ledger. Run `python tools/reach_review.py` for the offline viewer and cut, then `python tools/check_set.py` for set regressions. The reference tab uses three local PNG files. Keep the viewer private.
