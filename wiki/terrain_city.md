# The road to Dragonsreach

**WR/3.0 · December 16, 2026** · [Open the atlas](../pipeline/urban/Whiterun-Terrain.html) · [Full overhead](../pipeline/urban/whiterun-terrain/Whiterun.png) · [Compare WR/2.0](whiterun_city.md)

## A walk for the camera

Begin with **Climb to Dragonsreach**. Drag across the ground section or step through the eight stops. The gold line is the walking surface. The hatched area is the unworked exterior. Read the numbers at the cursor for elevation, as the profile stretches vertically to fit the screen. The scale bar describes the current plate. **Compare** aligns older plans by survey coordinates. Press **1–8** for the layers, **C** for comparison or **H** for a clean frame.

1. **Leave the stables facing the wrong way.** The road bends away from the city to gain height on the shoulder. Hold the distant hall in view. A flour cart turns off into a different story here.
2. **Look down at the [drawbridge](../pipeline/urban/whiterun-terrain/ravine.jpg).** At 719 m along the plan, the surveyed walk is 59.5 m above the exterior sample. That number includes the depth to the underlying terrain. Water has its own surface. Only part of the crossing is timber.
3. **Make the familiar street disappear.** Walk through the west gate, then cut to [the same road from below](../pipeline/urban/whiterun-terrain/understreet.jpg). At survey coordinates 218.62, 142, the high street clears the raw hollow by 33 m. Carrying the street on arches lets the neighbourhood keep its front doors while a channel runs below. This is a proposed explanation of two different surfaces in the game data.
4. **Find the bread.** Use **Follow the grain**. The 132 m trip from Pelagia to the mill gives way to a 1,872 m cart journey to the southern freight gate. Smaller loads travel 262 m to an oven and another 152 m to the Bannered Mare. Match the mill sails to the round turning space at the market. The southern transfer is an addition to the city.
5. **Pass the Gildergreen.** Turn east to [Jorrvaskr](../pipeline/urban/whiterun-terrain/hearth.jpg). Read the hall, the Underforge entrance and the exposed hearth at three different levels. The forge floor is 17.45 m above the entrance. Their underground connection is still an interior design question.
6. **Take the high bridge.** The [summit hall](../pipeline/urban/whiterun-terrain/crown.jpg) occupies a lower saddle than in the earlier plan. End looking back over the households below the gates. The route from stable road to summit landing covers 2,269 m on the slope, including 225 m of ascent and 28 m of descent. The horizontal section measures 2,242 m.

The eight plates and five Blender cameras are planning studies. The [lore and reference guide](lore_bible.md), local survey and [landmark list](../state/layer4a_anchors.json) establish what to recognize. Scale, street profiles, the support structures, new uses and all population assignments are reconstruction choices. Keep people out of frame.

## Where the 205 sites went

[Open the change register](../pipeline/urban/whiterun-terrain/205-sites.csv) or select **What happened to the 205 sites?** in the atlas. The old flag was an absolute difference greater than 12 m between floor and nearest exterior raster sample at the centre. Positive means support, negative means cutting. Each column uses that version’s scale. Plan shifts use the new scale.

| Named site | Former centre Δ, m | New centre Δ, m | Plan shift, m |
| --- | ---: | ---: | ---: |
| Skyforge | +38.43 | −1.61 | 14.6 |
| Jorrvaskr | +29.55 | +0.40 | 13.7 |
| Dragonsreach | +25.76 | +1.68 | 18.8 |
| Temple of Kynareth | +18.72 | +0.45 | 19.1 |
| Underforge entrance | +18.23 | −3.43 | 2.2 |
| West guardhouse | +17.04 | +1.93 | 39.0 |
| Amren’s House | +16.56 | +0.19 | 4.1 |
| Ysolda’s House | −12.73 | −1.41 | 23.4 |

Eight named sites keep their identities. Twenty-one service sites point to the nearest current property with the same use. The other 176 sites contribute to a new allocation. The [assignment file](../pipeline/urban/whiterun-terrain/allocation.json) pairs all 2,000 old and new household slots once, minimizing total straight-line distance with priority for named family homes. Of the 460 households on flagged lots, each goes to one address. Ninety-two lots map to multiple addresses. The principal match receives the largest share. This reconciles two hypothetical plans. It does not preserve every earlier tenant or trade.

## How much city fits?

The same street network, width rules, floor allowances and reserved uses were tested at six uniform scales. The first two could not seat Dragonsreach. At 1.30 m per unit the margin was negative by 35 people, at 1.35 it was positive by 165. At **1.40 m per unit** the margin is 560. Going to 1.45 takes the mean offset of 34 named sites from 10.2 to 11.1 m. The selected trial keeps the hill smaller while leaving room for some losses during interior design.

| Measure | Earlier register | Terrain trial |
| --- | ---: | ---: |
| Properties | 885 | 852 |
| Residents inside / outside | 6,800 / 3,200 | 5,200 / 4,800 |
| Centres over 12 m | 205 | 0 |
| Longest occupied walk to water | 127.8 m | 129.0 m |
| To an oven | 382.6 m | 234.4 m |
| To a collection court | 355.7 m | 229.9 m |

Count 78% of residential floor area at 50 m² net per home, rounded down per building. Reserve the shop floor in mixed buildings. Named family homes count once. The resulting 1,097 inner and 1,127 outer places support 1,040 and 960 occupied homes respectively. The split is a design choice. Five people per home give 10,000 residents across 695 properties. Even with 5% held back the entire plan has space for 10,560 people at five per home. At four it falls to 8,448. A roster, stairs, partitions, ventilation, fire access and seasonal visitors would change the answer.

## Engineering evidence and limits

- **Ground.** [Street solver](../tools/city/plan.py) balances preferred landings and sampled terrain against junction levels, channel clearance and slope bounds. The chosen ceilings are 8% for cart roads, 12% for lanes, 19% for pack routes, 57% for stairs and 4.5% for the high bridge. [Control points](../tools/city/survey.py) combine observations with designed landings. The exterior raster under the separate city space is a proxy for the hill. It cannot establish geology or the existence of a historical ravine.
- **Thresholds.** [Footprint tests](../tools/city/terrain.py) use every exterior grid point under the rotated footprint plus boundary samples at intervals of up to a metre. Ordinary sites permit up to 5.90 m local difference and 2.85 m mean absolute difference. Named structures have a separate 11.85 m upper limit. Actual maxima across all sites are 4.94 m at centre, 8.35 m support and 7.59 m cut. Skyforge alone needs up to 7.59 m of cut and 7.52 m of support. Select a roof to compare both sections. At 382 entrances, one to six rises of 17 cm with a 30 cm going bridge the level change.
- **Masonry.** The schedule assigns 217 shallow plinths, 491 stepped footings, 78 vaulted undercrofts and 66 rock benches. The [Worcester bridge record](https://historicengland.org.uk/listing/heritage-gateway/results/record/69d93d9f-3b59-408e-b4c8-c2837359a4b2/MWR26046) and the [vaults at St Olave’s Priory](https://www.english-heritage.org.uk/visit/places/st-olaves-priory/) informed the architectural vocabulary. Proposed piers, abutments and vaults are schematic. Check rock bearing, thrust, pier locations, drainage and the open waterway in section before detailing. Pad volumes describe differences to the original surface. They exclude road cuts and voids inside supports.
- **Water.** At an assumed 30 litres per person per day the 53 public reservoirs share 300 m³ of household demand. [The level test](../tools/city/headworks.py) routes a separate feed via 19 atmospheric breaks. With assumed loss of 2 m/km, peak static head falls from 212.9 m to 25.98 m. The lowest modelled residual is 0.535 m. Source yield, daily peaks, contamination, pipe dimensions, frost protection and flow are open. The 26 crossing checks use centre elevations.
- **Distribution.** Walks use the connected street graph and both door links. Twenty-one bakehouses and 20 collection courts have catchments by distance. The 12 tonnes per day waste scenario ends at transfer. Ten collection paths use steps and need hand carriage. Service throughput, turning paths and disposal still need design. The 35.6 cereal hectares shown are only a glimpse of the hold. At 0.5 kg per person per day and 0.6 tonnes net per hectare, annual demand would take about 3,042 hectares.

## Working files

[City graph](../pipeline/urban/whiterun-terrain/city.json) · [Transforms](../pipeline/urban/whiterun-terrain/properties.csv) · [Climb samples](../pipeline/urban/whiterun-terrain/climb.json) · [Blender](../pipeline/urban/whiterun-terrain/Whiterun.blend) · [GLB](../pipeline/urban/whiterun-terrain/Whiterun.glb) · [Unreal](../pipeline/urban/whiterun-terrain/WhiterunTerraces/WhiterunTerraces.uproject)

Use the schema and WR identifier together. The market origin is (477, 144, 77.44) survey units. Blender uses local east, north, up metres. The door faces local −Y. GLB uses east, up, negative north. Unreal uses east, south, up centimetres with yaw negated. The isolated Unreal level /Game/City/WhiterunLots contains property envelopes only. The Blender file carries the terrain, streets and architectural massing. For source coordinates, read the graph’s frame field carefully. Node heights are metres above datum while street polylines use survey units throughout. In climb.json the plan coordinates are survey units and all three remaining columns are metres.

```powershell
python tools/city/query.py --former WR-228E7C271
python tools/city/query.py --pad 6
python tools/city/query.py Breezehome --walk water
python tools/city/query.py --ward Wind --use bakehouse
```

Rebuild from the project root with the local survey, earlier atlas folders and WR/2.0 city.json in place. Use the existing NumPy, SciPy, OpenCV, Pillow, NetworkX and Shapely environment. Save manual edits separately before regenerating. Blender rewrites the generated scene. The Unreal helper preserves an existing map.

```powershell
python tools/city/compile_city.py
python tools/city/plates.py
python tools/city/ascent_profile.py
python tools/city/viewer.py
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/city/scene.py
# Fresh isolated project only
& ./tools/city/unreal_review.ps1
python tools/city/verify.py
```

The checker independently samples pads and street profiles, reconciles old and new slots, checks reserved space and travel distances, compares GLB transforms, verifies the embedded data and reads the Unreal placement report. It cannot prove structural performance or navigability of a finished set. Keep all working media local under pipeline.

