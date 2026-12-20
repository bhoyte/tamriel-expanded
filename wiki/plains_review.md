# Plains District in Unreal

**December 19, 2026** · [Studio plates and site map](../pipeline/urban/ue5-plains-pla/Plains.html) · [Blender source](../pipeline/urban/ue5-plains-pla/trims/Plains_Trims.blend) · [Unreal project](../pipeline/unreal/Whiterun/Whiterun.uproject) · [Saved level checks](../pipeline/urban/ue5-plains-pla/R04.json)

Open `/Game/WR_Plains/R04/PlainsReview` in the local Whiterun project. The original project startup map is unchanged. Look for **Plains overview**, **Market** and **Gate** in the Outliner. Try **Market** first to see the well and the four groups of daily stalls. Use the **Foundation review** folders under each ward to inspect uneven plots.

## How to read the model

This is a first exterior assembly for the layered plan at 1.20 m per survey unit. The separate WR/3.0 terrain study has its own scale, coordinate conventions, population split and project.

- The 143 installation rows include the market well. The 36 daily stalls come from Layer 4. Twelve overflow positions remain unused. Each building is a fitted exterior kit, scaled from its nominal dimensions. Check doors, shop fronts, steps and rooflines at eye height before accepting the fit.
- The 33 archetypes have independent source levels and native Packed Level Actor Blueprints. The patrician manor is ready for a future ward. Four additional variations of the stall keep cloth colours in the packed source. Instance-only material overrides disappeared when the level reopened.
- All seven primary trims and four alternate sign designs are Nanite-enabled static meshes. The overshot wheel pivots around local Y. Its stationary sluice is separate. The Water Stair flume is available in Meshes. Fit it to the WS-01 profile in D8 before use. The dictionary groups it with the D7 tenter yard, which occupies a different site.
- The kit uses selected exterior pieces from nine local packs. The first-pass palette uses simple colour and a snow mask on upward-facing surfaces. Interior props, full surface detail, water flow, fire, moving wheels and collision checks remain open.
- Use **Execute Python Script** in Unreal to run a file from [seasons](../pipeline/urban/ue5-plains-pla/seasons/). Each preset changes Frostscape's `WinterAmount` in this world and adjusts the review sun. The scripts leave the collection asset unchanged. Snow and lighting are look-development values. Actual seasonal photography remains unreviewed.

## Terrain and population

[All site readings](../pipeline/urban/ue5-plains-pla/placements.json) keep the original XYZ in centimetres. The review level preserves XY and places each base at the interpolated centre of a 624 × 480 m static mesh sampled from Layer 3. The north-up raster uses column X + 240 and row 860 − Y in survey units. Heights follow the actual triangle diagonal. The largest absolute centre adjustment is 2.26 m on the northern stall rows. Resolve the original stall datum before detailed design.

The layer linter tests structure centres at a 1.2 m tolerance and checks 2D overlap. The additional review tests four corners, including stalls. **39 sites** exceed a provisional 0.50 m corner range. Start at **D6-RES-S5** (8.50 m), **D6-PROVISIONER** (8.03 m) and **EC-RES-S2** (8.02 m). A corner range cannot establish bearing or entry clearance. Check split foundations, retaining walls and route levels before further dressing.

The register assigns 5,390 residents individually. The [D8 ledger](../tools/build_asset_08_d8_complete_slice.py) adds 22 upper-floor households across the arcades. At five people per household this brings the planning total to 5,500. No individual arcade tenancies were invented. Usable interior capacity remains unverified.

## Reproduce locally

Close the editor and run [build_plains_review.ps1](../tools/build_plains_review.ps1) from PowerShell. The script expects the existing L3 raster, Layer 4 files, asset dictionary, Plains CSV, installed packs, Blender 5.3, UE 5.9, Python, NumPy, Pillow and OpenCV. Run from the project root with the command below.

```powershell
.\tools\build_plains_review.ps1
```

The builder refreshes generated FBXs, studio plates, Blender source and readings in the local review folder. Keep hand edits in a separate work copy. Each run uses a fresh Unreal package. The builder checks FBX round trips, creates the material library and meshes in a commandlet, packs in an offscreen editor, then reopens the level in another commandlet. The editor uses a project-local filesystem cache. UE 5.9 warns that this cache type is deprecated.

The final report checks level transforms, component counts, Blueprint classes, imported mesh settings, all nine source packs, the five shared palette overrides, each stall colour and the four snow parameter values. It does not certify framing, roof intersections, contact with the full footprint or photorealism. Keep the review, media, licensed assets and build logs local.
