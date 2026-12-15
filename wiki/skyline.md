# Whiterun from afar

**December 13, 2026 · Wide01, architectural review** · [Review six frames](../pipeline/set/art/Whiterun-Wide.html) · [Art scene](../pipeline/set/art/Whiterun-Wide01.blend) · [Linked shot file](../pipeline/set/work/WR-wide-02/WR-wide-02.blend) · [Set desk](set_desk.md)

Start with Crown for the hierarchy of the city, then East ridge for the stair beside the channels. Approach tests the gate against the tree. South shows the wall between the districts. Drag the slider in SW aerial or SE aerial to reveal the surveyed relief on the left. Every frame is a local Cycles render at 2560 × 1440. The survey ends at the edge of its square. The horizon, fields, planting and proposed settlement beyond it are interpretive.

## What to preserve

The terrain and building positions use the same survey frame. Keep the main grade sequence and the gaps around the tree, stairs and high bridge. Use local grading where walks, landings and foundations meet the terrain. The old selective deformation is inactive. This draft uses new geometry for the architecture, including stepped hall gables, the long curved roof of Jorrvaskr, a separate crossing below the main gate and a flowering tree with an exposed court. Architectural details and roof profiles still need comparison with the supplied photos.

| Control | Design height in survey coordinates | Check |
| --- | ---: | --- |
| West gate | 63.60 | E185 N142 |
| Market | 77.44 | E477 N144 |
| Gildergreen court | 98.70 | E484 N327 |
| High bridge | 167.55 | Modeled deck top |
| Upper court | 168.70 | E622 N588 |

The Gildergreen is anchored at E484.44 N327.36 on the court. Its measured mature envelope is 118.3 × 123.6 × 80.58 in survey units. The crown reaches 179.28, a little above the upper court while the hall still dominates the skyline. The surveyed base is about one unit below the finished court. The branches and spring color are artistic choices. The drawbridge has a water surface beneath the deck. A continuous hydraulic profile and believable current still need work.

## Where 10,000 could live

One design metre per survey coordinate gives 9.70 ÷ 2.10 ≈ 4.62 times the ordinary door calibration. This is a trial for the [human-scale study](human_scale.md). Keep the adopted multiplier open. The [floor ledger](../pipeline/set/art/Wide01-floors.json) counts central footprint times modeled levels, excluding side wings, roofs and public halls. It assumes that mixed compounds can be subdivided beyond the previous four-home screen. Footprints may intersect, and stairs, foundations and usable floors have yet to be drawn.

| Area | Candidate stock | Gross floor area | Required homes | Required residential share |
| --- | --- | ---: | ---: | ---: |
| Inside | 235 infill buildings and 14 mixed compounds | 181,038.9 m² | 1,685 | 59.7% |
| Approaches | 217 buildings | 43,436 m² | 422 | 62.3% |

Divide each population target of 8,000 and 2,000 by five and by 0.95, rounding up per area. Allow 50 m² net per household at 78% usable area. At a common 3× scale with unchanged floor counts, required shares rise to 141.4% and 147.6%. Even at the larger scale, infill alone supplies only 59,864 m² inside. The 14 large compounds carry two thirds of potential internal floor area. Test an inn or merchant compound with a rear entrance, daylight, stairs and shops below before relying on that volume. No occupancy is verified.

## Next production work

1. Review the side elevation of Dragonsreach and its plinth, repeating gables, flat gate courts and long stretches of identical wall. Break up the regular verge plots, integrate the fields and improve the exposed rock, forest and distant mountain materials. The current pass is suitable for wide composition review. Photoreal finish is pending.
2. Check one delivery route from the stables through the crossing and gate toward the market. Inspect the grade at each landing, service courts, water beneath road decks and foundation intersections. Finish only the visible returns and close details along the chosen move. Recheck both wide views after changes.
3. The linked shot file uses the shared collection in [the registry](../production/whiterun.json). Frames 1 and 2 select SW and SE. New copies also link the sky and sun. The relief remains available with its collection excluded to prevent overdraw. Old work copies retain their previous references. Create a new copy for each shot with `python tools/set_copy.py freight freight-02` or another unused name. No tile has been promoted to final status.

## Rebuild and checks

Keep source data, Blender files, media and local review pages under the ignored pipeline folder. Run from the repository root with the prior city survey, registered paths and original WR-wide-01 work copy present. Use a fresh tag for changes. Preserve reviewed scenes and their renders. The review builder currently targets Wide01.

- `python tools/sky_survey.py` prepares the design surfaces and site ledger.
- `blender -b --factory-startup --disable-autoexec pipeline/set/work/WR-wide-01/WR-wide-01.blend --python-exit-code 1 -P tools/sky_architecture.py -- Wide01` assembles the original art scene. Substitute the local Blender executable path as needed.
- `blender -b --factory-startup --disable-autoexec pipeline/set/art/Whiterun-Wide01.blend --python-exit-code 1 -P tools/sky_render.py -- Whiterun 2560 16 CROWN GATEWAY SE SW SOUTH RIDGE` checks tree bounds and renders a review set.
- `python tools/set_desk.py --index` uses a focal length of 715 pixels for both 864-pixel aerial previews. The old projection used the street lens despite the aerial camera metadata. Coverage now reports 118 SW and 110 SE visible survey tiles. Older saved briefs can differ. These masks describe the survey and exclude new art outside the board.
- `python tools/sky_review.py` checks image files, floor counts, surface controls and water under the crossing. It writes the [calculations](../pipeline/set/art/Wide01-checks.json) and comparison page. Run `python tools/check_set.py` for the projection and set regressions.
