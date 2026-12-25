# Whiterun at the scale of a door

> Historical record of WR/2.0. The generator and query tools now target [WR/3.0](terrain_city.md). Keep the generated WR/2.0 register for comparison.

**16 December 2026** · [Open the city register](../pipeline/urban/Whiterun-City.html) · [Full overhead](../pipeline/urban/whiterun-city/Whiterun.png) · [Blender view](../pipeline/urban/whiterun-city/terraces.jpg) · [Earlier atlas](../pipeline/urban/Whiterun-Expanded.html)

Choose **Breezehome** under **Find a place**, then **Water**. The public draw point is 113 m away by the streets. The bend is a consequence of giving every plot a front door. Select **Oven** to see why the household can pick up bread more easily. For the other end of that journey, **Follow the grain** starts at Pelagia Farm. The mill is a short cart trip away. The flour then travels 1.56 km to the south gate to avoid the steep hillside shortcut. Small loads finish the trip.

**Compare** starts with the previous atlas on the left. The divider aligns survey coordinates. The old drawing used 1.20 metres per survey unit, while the scale bar describes this drawing at 1.15. Choose any other plate to compare at the same physical scale. Use **1–8**, **C** for comparison and **H** for a clean frame. Select a road, crossing or building. On a large screen the search box accepts a name or WR identifier. **Planning ledger** holds the scale, population and service comparisons. Each plate shares a 6,000 × 5,680 frame. The viewer runs offline with both atlas folders beside it.

## What comes from Whiterun

The [recognition notes](lore_bible.md), [reference board](whiterun-references.html) and local survey establish a western reversal, a southbound drawbridge, a turn east toward the gate, the approach to market, the split around the Gildergreen, Jorrvaskr’s long axis and a diagonal climb to Dragonsreach. The mills follow three separate survey pivots. Original terrain alone misses the high decks and structural terraces. The design uses 15 fixed levels, including measured crossings and proposed landings. The conversion stays uniform on all three axes. Fittings return to ordinary human dimensions.

The plan preserves 26 named city locations. Three are open places. The property file contains the other 23 plus eleven outlying or auxiliary sites, including Underforge, the malt house and the honey store. **Anchor shifts** shows the difference between a measured placement or an editorial mark and a new building centre. The mean shift across those 34 associations is 5 m. A game pivot might be at a hinge, corner or decorative detail. Matching it to an owner remains an interpretation. The survey does not establish an authentic population, a single map scale or a history of this expansion.

## How much city fits?

The assumed human reference is 2.10 m divided by 9.70 survey units. The working conversion is 5.312 times that reference, or 1.15 m per unit. The resulting window measures 1,725 × 1,633 m. The entire curtain polygon encloses 41.08 hectares including steep ground. The tested designs use the same width rules in metres even as the terrain changes size. Frontages regenerate at each size, so a row can gain or lose plots as intersections shift. This is a deterministic search and a sensitivity test. A better arrangement may exist.

| Metres per unit | Properties | Inside slots | Outside slots | People at 95% occupancy |
|---:|---:|---:|---:|---:|
| 1.00 | 670 | 1,003 | 604 | 7,630 |
| 1.05 | 738 | 1,141 | 680 | 8,645 |
| 1.10 | 809 | 1,248 | 731 | 9,400 |
| **1.15** | **885** | **1,437** | **776** | **10,510** |
| 1.20 | 957 | 1,521 | 879 | 11,400 |
| 1.25 | 1,019 | 1,708 | 871 | 12,250 |

I chose the smallest tested scale that cleared 10,000 with the reserve. If keeping 8,000 inside is essential, only the 1.25 trial reaches 1,600 occupied households inside with the same reserve. The 1.15 trial assigns 6,800 people inside and 3,200 outside. It fills roughly 95% of inner capacity and leaves more flexibility in the valley. The first sketch assigned 6,135 and 3,865. Here 769 properties have residential space, including 182 mixed frontages. Each mixed property reserves the ground floor. The model rounds 78% of residential floor area down to whole 50 m² homes per property and credits an identified family house with one home. At four people per household the selected trial reaches only 8,408 with the same reserve.

The first serious uncertainty is the supporting ground. **Earthworks** highlights 205 centre points exceeding 12 m difference from the exterior terrain. A positive difference can represent a podium or existing stonework. The raw height difference cannot determine fill volume. Excluding those plots leaves 1,729 slots or 8,210 residents with the reserve. Inspect Skyforge, the Companions court, Huntsman Row and the west ridge first. On the southern bluff the revised lower street and downhill frontage avoid a run of cuts over 30 m deep. Building sections, retaining stability, usable room layouts, smoke and fire separation remain open.

## Engineering choices and precedents

* **Street frontage.** The [Newark historic area assessment](https://historicengland.org.uk/research/results/reports/9067/Newark-on-TrentNottinghamshireHistoricAreaAssessment#page=16) informs the street-facing plots and deeper backlands. The model clips wall openings and reserves roads, water, access and public courts before filling the edges. A back garden can occupy leftover land. No detached rear house receives population credit without street access. Named places take precedence. Trade assignments are testable suggestions by district and frontage. The model does not estimate demand for each occupation.
* **Levels.** The street solver minimizes deviation from preferred elevations subject to pinned levels and route class caps. The proposed caps are 8% for loaded carts, 12% for lanes, 19% for pack routes, 4.5% for the high bridge and 57% for stair segments. These are design assumptions. The 17.70 km network has 1,131 junctions and frontage stations, 1,207 links and 28 channel crossings. The least water-to-deck separation at a centreline is 2.25 m. Channel width, deck depth, banks, parapets, flood levels, turns, traction and passing places need section and vehicle checks.
* **Water.** The [Byland Abbey survey](https://historicengland.org.uk/research/results/reports/4-2011) and [Historic England utilities guide](https://historicengland.org.uk/images-books/publications/dssg-utilities/heag255-utilities-ssg/#page=7) inform the separation of open channels and covered supply. The [earlier water study](../state/layer2_hydrology.json) supplies the 30 L per person-day household trial. The 39 draw points serve 300 m³ per day. A 55% tank footprint at 1.2 m working depth sets the illustrative storage allowance. Outlet counts use 10 L/min, ten hours and 65% utilization. The longest occupied walk to water is 127.8 m. Livestock, baths, brewing, firefighting and other trades need additional provision.
* **Pressure.** The summit header feeds a street tree. A direct feed gives up to 191.4 m of elevation difference. The [chamber solver](../tools/city/headworks.py) samples branches at intervals up to four metres. It minimizes shared interruptions subject to 26 m maximum static head, a 2 m pipe depth, 0.5 m covered tank water level, 2 m/km assumed loss, at least 0.5 m residual and at least 2 m at service branches. Twelve proposed breaks give 25.774 m peak and 1.32 m minimum residual over the trunk. Trace a feeder to find its chamber IDs. The result is a vertical alignment proposal. Pipe sizing, supply yield, chamber access, river and bridge pipe support, freezing, joints, isolation, water quality and final connections need further work.
* **Waste.** The plan assigns dry collection to eleven courts and follows loads onward to a transfer yard. At 1.2 kg per person per day, the courts receive twelve tonnes. Seven routes to transfer use steps. The busiest court serves 1,885 people. That workload calls for a timed porter trial. Greywater, animal waste, actual treatment and the final destination remain open. The earlier sewer lines are retained in the comparison material.
* **The hold.** Of the 50.4 hectares of illustrated fields, 32.9 carry cereal labels. A hypothetical ration of 0.5 kg/day and a net cereal yield of 0.6 t/ha imply about 3,042 hectares for 10,000 people. These are scenario inputs. The land in view could supply only about 1% of that demand. The busiest of eleven shared ovens has 2,375 people in its nearest-door catchment. The four granaries, mills and ovens still require throughput and seasonal storage tests.

## Agent and engine contract

The authoritative local outputs are [city.json](../pipeline/urban/whiterun-city/city.json), [properties.csv](../pipeline/urban/whiterun-city/properties.csv) and [landscape.json](../pipeline/urban/whiterun-city/landscape.json). The WR identifier joins the property, GLB node extras, Blender object and Unreal actor tag. Named IDs derive from the name. Infill IDs derive from the original street, station and side, so moving a frontage can change its identity. Use a source-controlled crosswalk for later manual replacements. Graph indices belong to a single build.

| Field | Meaning |
| --- | --- |
| xy, station, door, anchor | East and north in local survey units, abbreviated SU |
| z | Metres above survey datum |
| xyz, entrance | Metres east, north and up relative to market at (477, 144, 77.44) SU |
| yaw | Degrees counterclockwise from east along frontage. Door faces local −Y |
| ue_cm, ue_yaw | Centimetres east, south and up. Reverse yaw and face local +Y |
| nodes | [east SU, north SU, elevation m above datum] |
| edges | [node A, node B, street index, sloping length m] |
| streets | [name, class, width m, first XYZ SU, last XYZ SU] |
| water, walls | Water vertices use XYZ SU. Wall vertices use plan SU and height in metres |
| grade.npy | North-up float raster in metres, sample [row, column] at (column − 240, 859 − row) SU |
| water, bread, waste on a property | Destination ID, one-way walk in metres and ordered node indices. Include both door links |
| feed, haul | Street routes from the summit or to transfer. The feeder tank indices refer to supply.drops |

[Blender](../pipeline/urban/whiterun-city/Whiterun.blend) holds the editable metric massing, architecture, terrain, spans, fields and water. Toggle terrain and streets off to see the buried supply. [GLB](../pipeline/urban/whiterun-city/Whiterun.glb) carries the geometry and [custom properties as extras](https://docs.blender.org/manual/en/4.0/addons/import_export/scene_gltf2.html). The exporter maps the Blender frame to glTF Y-up. [Unreal 5.9 review project](../pipeline/urban/whiterun-city/WhiterunReview/WhiterunReview.uproject) opens the separate /Game/City/WhiterunLots level. Use Unlit or orthographic view. Its 885 tagged boxes reach eaves height. Their centres are half the height above ground. The [Unreal coordinate conversion](https://dev.epicgames.com/documentation/unreal-engine/unity-to-unreal-engine-frequently-asked-questions-faq) was exercised in the engine with a largest door error of 0.0121 cm or less. That check uses the design threshold for open courts too. Detailed scene geometry is in Blender and GLB. These are planning meshes. Interiors, collision, navigation, finished materials and photoreal cinematography remain outside the verified result.

```powershell
python tools/city/query.py Breezehome --walk water
python tools/city/query.py --ward Wind --use cistern
python tools/city/query.py --earthworks 12
python tools/city/query.py WR-D87A80B19
```

## Regeneration

Run from the project root using the existing local survey and Python environment with NumPy, OpenCV, Pillow, SciPy, NetworkX and Shapely. The [survey and design knots](../tools/city/survey.py) are the starting point. Keep local products in pipeline. Back up manual 3D edits before a rebuild. The Blender script writes the generated scene anew. The Unreal helper refuses to replace an existing review map. The original episode project and the retired test are separate.

```powershell
python -m pip install --no-deps --target pipeline/urban/city-deps shapely==2.1.2
python tools/city/compile_city.py
python tools/city/plates.py
python tools/city/viewer.py
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/city/scene.py
# Only for a fresh isolated project
& ./tools/city/unreal_review.ps1
python tools/city/verify.py
```

The checker reads the delivered files and verifies floor counts, reserved clearances, threshold and centre elevations, market stalls, gate supports, fixed levels, street grades, connected routes, nearest service distances, demand totals, pressure break loads, plate dimensions, embedded page data and GLB transforms. The Unreal check reads the commandlet report and level presence. Rebuild that level after moving properties. The checks do not simulate 3D circulation or validate structures.

