# Whiterun from above

**December 15, 2026 · Illustrated planning review** · [Open the atlas](../pipeline/urban/Whiterun-Expanded.html) · [Full overhead](../pipeline/urban/whiterun-atlas/Whiterun.png) · [Local layout](../pipeline/urban/whiterun-atlas/layout.json)

**How does supper reach the Bannered Mare?** Choose **Follow the grain**. The first frame holds on Pelagia Farm. Move through the mills to the granary, then look up the steps beside the south gate. The sacks change hands here in this reconstruction. A short walk separates the proposed bakehouse from the inn. The western approach keeps its familiar reversal because the bulk of the work happens on lower ground.

Choose **Fit all** for the full valley. Drag to pan, scroll or pinch to zoom, and use **1–8** to switch plates at the same scale. **Compare** or **C** reveals another plate behind a movable divider. **H** hides the controls. Open a clean still with **Open plate**. Select a roof to inspect the floor estimate. **Find a place** locates all 26 named sites, eight valley stops and 14 service sites. The **Planning ledger** links back to the detailed source atlases.

## What each plate adds

| Plate | Look for | What the image tests |
| --- | --- | --- |
| [01 Bluff](../pipeline/urban/whiterun-atlas/1.webp) | Ravine, cliff shoulders and forked creek | Where can the climb begin? |
| [02 Water](../pipeline/urban/whiterun-atlas/2.webp) | Four relay basins, standpipes, wheel pits, reed beds | Can the public court and smiths share the fall? Inspect the buried supply and sewer proposals separately. |
| [03 Stone](../pipeline/urban/whiterun-atlas/3.webp) | Benches, broken outer bailey, twin shelters and stepped walls | How much level ground can the hill offer? |
| [04 Roads](../pipeline/urban/whiterun-atlas/4.webp) | Kerbs, stair treads, turning aprons, hoist landings and log boom | Where do wheeled journeys end? |
| [05 Trade](../pipeline/urban/whiterun-atlas/5.webp) | Dragonsreach pools, curved Jorrvaskr roof, flowering Gildergreen, striped stalls and mill ridge | Can the neighbourhoods be recognized without labels? |
| [06 Homes](../pipeline/urban/whiterun-atlas/6.webp) | Narrow frontages, rear rows and court infill | How many households could fit near the market? |
| [07 Daily life](../pipeline/urban/whiterun-atlas/7.webp) | Granary, bakehouses, baths, infirmary and kitchen gardens | What competes with housing for street frontage? |
| [08 Hold](../pipeline/urban/whiterun-atlas/8.webp) | Field strips, woodlots, rock scatter and the river corridor | How far beyond the gate does the city extend? |

The map is a north-up illustrated relief. It uses the local survey, the [reference board](whiterun-references.html) and [recognition notes](lore_bible.md). Eight 6,000 × 5,680 plates share a 1,800 × 1,704 m window at 0.30 m per pixel. The first two show the bare terrain. Later plates share the graded terrain to avoid registration changes. Road smoothing is already present underneath the stone plate. The shadows use a separate drawing buffer. Roof heights, colour, timber courses, trees, fields and small fittings express the proposal and cannot supply measured sections for Unreal.

## Evidence behind the drawing

* **Water**. The [Byland Abbey archaeological survey](https://historicengland.org.uk/research/results/reports/4-2011) interprets channels as a way to reintroduce spring water after drainage. That distinction matters here. The public cascade divides around the tree while the interceptor stays underground. The spring flow, winter heat, treatment and storage remain [Layer 2 assumptions](../state/layer2_hydrology.json).
* **Freight**. The [National Maritime Museum in Gdańsk](https://nmm.pl/en/crane/historia-obiektu/) documents cargo handling by treadwheel at the medieval harbour. Whiterun borrows the lifting principle. The proposed upper and lower stations are separated horizontally. They need a haul route or a revised landing before a vertical lift can work. The source endpoints differ by 28.2 m and 21.1 m in elevation, compared with nominal lifts of 32 m and 19 m.
* **Land division**. [Historic England’s urban character terms](https://historicengland.org.uk/research/methods/characterisation/historic-landscape-characterisation/london-thesaurus) describe narrow burgage frontages and deeper holdings. That relationship informs the shop rows. The population, plot sizes and storey mix are project choices. Named locations follow [Layer 4A](../state/layer4a_anchors.json). Several property points were street junctions. The atlas records both the original anchor and fitted roof centre. The largest shift is Warmaiden’s at 45.6 m. Check its working connection to the lower wheel.

## Where the source plan breaks down

The original [Layer 4](layer4_conveyance.md) sampled a north-up image from the south. The corrected lookup uses row `860 − y`. The stables yard now reads about 6.2 m above datum. Every road retains both endpoints, including two-point stairs. The ground check samples 18 m runs at 1 m intervals along each spline. All 20 wheeled alignments have at least one ground window above target. A stream bed can register as a steep drop underneath a level bridge. The screen identifies sections to design.

The old southeast climb gains 78.8 m in 981.5 m. A uniform 6.8% climb would need about 1,159 m at those endpoints. The illustrated variant moves the meeting point onto the bank. Its 66.0 m in 997.3 m averages 6.6%, but the connecting southern leg averages 10.8% against a 6.5% target. Keep the Southbridge transfer. Draw the deck levels, retaining faces, landing turns and winter steps before assigning tonnage.

The atlas revises seven alignments, adds local lanes, separates the stair from the sacred tree and places the upper road around the hall. The bank sheds face each other across the east fork. The palisade stops at open water. These drawings do not change the source alignments in the local spline kit. **Original roads** displays the source for comparison. Earlier PNGs and the earlier mirror predate these corrections.

## How the floor estimate works

The [scenario](../state/urban_plan.json) keeps the original district targets. The drawing reserves circulation, utility corridors, water, public spaces and landmark precincts before fitting ordinary roofs. The placement test samples smoothed slope at the centre and corners with a 35% grade cutoff. This permits sloping sites that will need sections. The 967 ordinary footprints include 647 street frontages, 151 rear plots and 169 infill sites. Their combined gross floor area is approximately 208,389 m². Named buildings earn no housing credit.

Each ward pools floor area. Multiply by 0.78 usable and a housing share of 0.62 in D6–D11 or 0.80 elsewhere. Divide by 50 m² and round down to whole households. Allow 5% vacancy, round down again and multiply by five residents. The trial first fills each ward up to the smaller of its target and estimate. It distributes remaining households in groups of five to wards with the lowest occupied fraction until the total reaches 10,000.

| Area | Target | Floor estimate | Trial |
| --- | ---: | ---: | ---: |
| Inside | 8,000 | 6,275 | 6,135 |
| Outside | 2,000 | 4,240 | 3,865 |
| Total | 10,000 | 10,515 | 10,000 |

The 515-person margin could disappear if rear plots lack access or the lofts lose usable space. Check entry paths, foundations, fire separation, service coverage, waste collection and winter provisions before accepting this distribution. The cropped farmland illustrates a part of the supply chain. No annual harvest or citywide self-sufficiency claim follows from it.

## Local build

Use the existing Python environment with NumPy, SciPy, OpenCV and Pillow. Rebuild the source studies in [README order](../README.md) if the local survey or heightmaps change. Keep the art directory beside the HTML. The viewer needs no server or paid service.

```powershell
python tools/build_whiterun_atlas.py
python tools/check_whiterun_atlas.py
```

For text and interaction changes, edit [the viewer template](../tools/whiterun_atlas.html.in) and run `python tools/build_whiterun_atlas.py --viewer`. [Placement and layout](../tools/build_whiterun_atlas.py) are separate from [drawing and shading](../tools/whiterun_relief.py). The checker verifies plate dimensions and changes, source elevations, ordinary roof pairs including eaves, ward arithmetic, viewer data and review totals. It does not simulate traffic, utilities or structural loads.
