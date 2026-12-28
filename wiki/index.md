# Tamriel Expanded

**City planning meets Tamriel.** Explore a recognizable place like a travel documentary. Use architecture and a testable question to show how the place could work at a believable population. Preserve the distinctions between the game, sources about the setting, historical evidence and our reconstruction.

## Method for the next settlement

**December 28, 2026** · [The place portrait](place_portrait.md). Find the few features and relationships that make a place itself, and let the ground between them go free. It comes after the lore dossier and before land and water. Not yet tried. Riverwood isn't being redone.

## Current study

**What would change on the approach to Whiterun if 10,000 people lived here?** Start at the stables, follow the climb past the drawbridge and turn toward the main gate. Test how much of a larger city's activity belongs on the lower ground. The old gate mock-up is retired.

| Read for | Knowledge | Current data |
| --- | --- | --- |
| What identifies the place | [Whiterun and visual direction](lore_bible.md) | [Reference points](../state/city_manifest.json) |
| What changes and why | [Planning principles](urban_rules.md) | [Population scenario](../state/urban_plan.json) |
| What is ready to make | [Production notes](tech_notes.md) | [Proposed shots](../state/shot_list.json) |

## Current review

**December 16, 2026** · [The road to Dragonsreach](../pipeline/urban/Whiterun-Terrain.html) · [Terrain, evidence and engine guide](terrain_city.md) · [Overhead](../pipeline/urban/whiterun-terrain/Whiterun.png) · [Under the high street](../pipeline/urban/whiterun-terrain/understreet.jpg)

Follow the stable road uphill and drag the section across the hidden hollow. Compare Skyforge with its old site. The terrain trial at 1.40 m per survey unit places 5,200 residents inside and 4,800 in the lower wards. The [205-site review](../pipeline/urban/whiterun-terrain/205-sites.csv) tracks the earlier decisions.

### Earlier register at 1.15 m per survey unit

**December 16, 2026** · [City register](../pipeline/urban/Whiterun-City.html) · [Model, evidence and engineering limits](whiterun_city.md) · [Full overhead](../pipeline/urban/whiterun-city/Whiterun.png) · [3D view](../pipeline/urban/whiterun-city/terraces.jpg)

Start with Breezehome and select Water. Compare the walk with the flour route from Pelagia. The new trial fits 6,800 inside and 3,200 outside at 1.15 m per survey unit. Street access, property IDs and the coordinate conversion have been checked. Use the Earthworks view before relying on that capacity.

### Previous atlas

**December 15, 2026 · [Open Whiterun Expanded](../pipeline/urban/Whiterun-Expanded.html)** · [Full overhead](../pipeline/urban/whiterun-atlas/Whiterun.png) · [Design decisions and checks](relief_atlas.md)

Eight registered plates build from the bare bluff to a working valley. Start with **Follow the grain** from Pelagia Farm to the Bannered Mare. Compare the recognizable western climb with the proposed bulk transfer at Southbridge. The original 8,000 inside target exceeds the current floor estimate. The review tests 6,135 inside and 3,865 outside. Access and occupancy remain open.

### Technical studies

| Subject | Notes | Source plan |
| --- | --- | --- |
| Bare ground | [Scale and slope](layer1_base.md) | [Layer 1](../state/layer1_base.json) |
| Water and waste | [Channels and buried services](layer2_hydrology.md) · [Script notes](layer2_script_assistant.md) | [Layer 2](../state/layer2_hydrology.json) |
| Grading and walls | [Terraces and approach](layer3_fortifications.md) | [Layer 3](../state/layer3_fortifications.json) |
| Physical assets & architecture | [Layer 4 · Physical Assets & Urban Architecture](layer4_conveyance.md) | [Layer 4](../state/layer4_conveyance.json) |
| Plains and freight approaches | [M1.1 engineering review](engineering.md) · [Interactive map](../pipeline/urban/Whiterun-Engineering.html) | [Design](../state/engineering_plan.json) · [Results](../state/engineering_status.json) |
| Landmarks and wards | [26 anchors and 12 wards](layer4a_anchors.md) | [Layer 4A](../state/layer4a_anchors.json) |

### Prior work

**December 14, 2026 · 2D Master Floorplan (v0.1 — Parked until Layer 1 locked)** · [Earlier v0.1 Multi-Layer Atlas](../pipeline/urban/Whiterun-Masterplan.html) · [Masterplan Spec](../state/masterplan.json) · [Notes](masterplan.md). Superseded as starting point by pure Layer 1 bare base.

**Episode 01 · Gate to Market (Paused pending 2D Masterplan)** · [Compare Warmaiden’s and follow a handcart through the gate ward](../pipeline/unreal/review/Gate-to-Market.html) · Unreal project deleted 2026-12-25 · [Ten views, assets and handoff](episode_01.md). Start at Lens_Smith. The wheelwright’s landing still needs a way to transfer heavy loads.

**December 14, 2026 · Architecture** · [Compare 12 views and find a doorway](../pipeline/set/art/facade/Architecture.html) · [Editable set](../pipeline/set/work/WR-craft-05/WR-craft-05.blend) · [Design choices and checks](architecture.md). Craft05 remains the Blender comparison and context source.

**December 14, 2026 · Working streets** · [Open the street book](../pipeline/set/art/street/Street-Book.html) · [Editable episode](../pipeline/set/work/WR-market-street-05/WR-market-street-05.blend) · [Start a tile and read the checks](street_book.md). Street05 is the previous street comparison.

**December 14, 2026 · The water stair** · [View the climb and test footprints on the street plan](../pipeline/set/art/water/Water-Stair.html) · [Vertical frame](../pipeline/set/art/water/Flow04-WATERSTAIR.png) · [Build notes and checks](water_stair.md). Flow04 supplies the route lock. Preserve the registered route plan.

**December 13, 2026 · Western approach** · [Compare the five views and trace the road](../pipeline/set/art/west/West-Approach.html) · [Survey, scale and remaining checks](west_approach.md). West03 is the approach comparison. Prioritize the outer ruins, crossing levels and cliff profiles before more material work. Weather02 remains the comparison.

**December 13, 2026 · Dragonsreach materials** · [Matched frames and three-second cut](../pipeline/set/art/reach/Dragonsreach-Weather.html) · [Finish notes and assets](dragonsreach_weather.md). Drag across a frame to compare it with Reach02.

**December 13, 2026 · Dragonsreach** · [Earlier cut and reference comparisons](../pipeline/set/art/reach/Dragonsreach.html) · [Summit notes](dragonsreach.md). Reach02 preserves the silhouette study. Wide01 remains available to compare Crown from the same camera.

**December 13, 2026 · Citywide architecture** · [Six views and two survey comparisons](../pipeline/set/art/Whiterun-Wide.html) · [Scale, evidence and next pass](skyline.md) · [Linked Blender set](../pipeline/set/work/WR-wide-02/WR-wide-02.blend). The flowering Gildergreen and new roofs are in the shared draft. Housing, service routes and final frames remain under review.

**December 13, 2026 · Production workflow** · Start with [Whiterun set desk](../pipeline/set/Whiterun-Set.html) and the [set guide](set_desk.md). One reusable city with a skyline pass, visible frontages and shot-specific detail. The [registry](../production/whiterun.json) tracks plans and actual reviews separately. The current relief is a planning reference. The first work copies cover the two wide views, the freight route, the gate and the market.

**December 13, 2026 · Current direction** · [A door within a gate](../pipeline/urban/Whiterun-Scale.html) and [the director’s scale decision](human_scale.md). Preserve Whiterun’s terrain and the relationships between landmarks. Show size through everyday details and new uses within familiar silhouettes. The [architectural calibration](../pipeline/urban/Whiterun-Contours.html#measure) remains useful. Set the selective land expansion aside. The multiplier is open.

## Prior comparisons

**December 13, 2026** · [Compare the hill at six scales](../pipeline/urban/Whiterun-Hill.html) and [read the terrain trial](hill.md). Start with the land and the sequence of public spaces. Growing the terrain reduces overlaps. The atlas makes existing buildings look oversized beside new ones. Calibrate architecture independently before adopting a scale. The 1.75× case is a comparison only.

**December 13, 2026** · [Explore the city and terrain survey](../pipeline/urban/Whiterun-Survey.html) and [review the measurements and limitations](city_survey.md). The survey takes priority over schematic landmark boxes. The earlier stepped layout touches buildings or walls on 132 inner plots. Keep both older plans for comparison and reserve the surveyed architecture before replanning. Companion viewers are a continuing part of the channel concept. Keep this local reference edition private.

**December 13, 2026** · [Open the market terrace review](../pipeline/urban/Market-Block.html) and [read the source and design notes](market_block.md). Community readers confirmed a raised platform below the proposed north row. The two-house alternative is local to this block. Check an uphill service route, displaced plots and five projected overlaps next.

Open the [Whiterun planning atlas](../pipeline/urban/Whiterun-Atlas.html) and [read the terrace comparison](terraces.md). The 8,000 inside and 2,000 outside test falls short inside in both layouts. Select a roof to inspect the ground and floor section. The original ground gaps omit built platforms. Keep citywide rendering paused.

## Earlier studies

Open the [gate-to-market street test](../pipeline/urban/Market-Street.html) to compare three layouts with the same combined footprint. The [diagnosis and next design questions](urban_rules.md#market-road-test) cover the loss of relief, large gaps and poor access. The comparison is separate from the current Blender scene.

Start with the [31 local reference images and design comparisons](whiterun-references.html). The director supplied the images in pipeline/whiterun. Preserve those files when rebuilding the viewer. The reference board reads them locally.

Open the [offline viewer](../pipeline/whiterun/Whiterun.html) or [editable Blender study](../pipeline/entrance/Whiterun.blend). The fourteen camera views share one landscape. Slide across the crossing to see the water under the drawbridge. [Waterline](../pipeline/entrance/13%20Waterline.png) looks through the opening from beneath the deck. Read the [landmark checks](lore_bible.md) before changing the skyline. The [SVG plan](../pipeline/whiterun/Plan.svg) follows the revised approach past two bridges. That earlier fitted scenario allocates 6,370 people inside and 3,630 outside. Neither the design scale nor the distribution is canon.

## Decisions on December 12, 2026

The director retired the gate test and requested a new environment study using Skyrim as a geographic reference. Photorealism is required. Omit all people for now. Retain the 10,000-person premise. The initial concept pair and gross land budget are preserved for comparison. The second pass used placement records and a local terrain survey to test the road, sightlines and housing. The third pass corrected the gate and revisited the summit, market and stables. A 10 m stretch of the last 50 m climbs 1.96 m in the proposed design. The fourth pass uses the exterior, drawbridge and missing-deck references. The road and passage align, and water passes below the deck between the stone abutments. Open questions remain. Trace the water beyond the crossing, check the upper hall against the supplied references, calibrate dimensions and test the receiving yard, street access and floor space. The native scene is a planning study. Photoreal materials and final shot selection remain open.

Keep this index short. Record lasting decisions with dates and source links here or on the relevant page. Put measurements, unknowns, approvals and progress in JSON. Keep media out of the wiki.
