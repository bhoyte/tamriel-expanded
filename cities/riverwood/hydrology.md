# Riverwood | Can the mill village support 74 people?

> **Changed on 27 December 2026.** The wheel stands in the river again and turns on its own. A rock ledge across both arms gives it the fall it needs ([settings](atlas/mill.yaml), [sums](../../engine/mill.py)). The channel and high storage below are no longer needed.

**Feasibility review · 21 December 2026 · proposed**

Keep 74 as the working population. Reserve both river arms, an eastern foot and handcart crossing, curved main bridge approaches and a high storage site. Leave the wheel drive, bridge structure, water source and permanent plots open. The decisive constraint is dependable water through a poor season. A full river on the map cannot answer that question.

[Local map and bridge section](../../pipeline/cities/riverwood/hydrology.png) · [Machine-readable trials](../../pipeline/cities/riverwood/hydrology.json) · [Scale study](calibration.md) · [Inputs](city.yaml) · [Claims](claims.jsonl)

## What the game establishes

The local Tamriel survey uses the calibrated 2.75× terrain, 0.0328125 m per game unit (GU). Machinery and building dimensions use the door baseline of 83.81 GU/m. The terrain vertices are 4.2 m apart. Finer profile samples interpolate the same evidence. Elevations below are relative to the mill and main bridge pool at −250 GU. Cell water levels and placed cascade effects (000A0084 and 0001AC76) support flow from southwest to northeast.

| Cell | Raw XCLW, GU | Relative water, m |
| --- | ---: | ---: |
| (0, −15) | 600 | +27.89 |
| (1, −13) | 30 | +9.19 |
| (4, −11), mill | −250 | 0 |
| (5, −10), bridge | −250 | 0 |
| (7, −8) | −1280 | −33.80 |

These are separate game water planes. Interpolating a slope through their centres would invent a gradient at the wheel. Across the island at reference level the mill arm measures about 34.9 m wide and 88.5 m² in section. The other arm measures 31.8 m and 77.4 m². Restrict the grid to the local water plane, block each arm in turn at the wheel section, then trace wet neighbours sharing an edge. Both paths connect the upstream and downstream controls through the bridge in all seven trials. Sectional areas alone cannot give the split or speed. [USGS measures discharge](https://www.usgs.gov/water-science-school/science/how-streamflow-measured) by combining area and velocity across subsections.

### The break above the village

The cell-only water mask **does not connect** either upstream intake to the village. At the cell boundary near X 8192 GU the bed rises above the lower water plane. The game places two sloping waterfall effects here (000A0084 and 0001CCC9). A trial surface dropping 9.19 m over 25.2 m from X 7936 to 8704 GU, centred at Y −52224 with 34 m either side, includes both markers and restores a connected wet path from both intakes to the bridge. The map shows this proposed transition. The flume wet-ground counts retain the original cell levels. Keep the native terrain intact and resolve the fall, rocks and plunge pool in detail. This geometry test establishes neither discharge nor head at the island.

### What breaks as the level changes

| Trial relative to pool | Mill and occupied ground | Main bridge clearance to underside |
| --- | --- | ---: |
| −1 m | Connected arms, wheel dry | 4.3 m |
| −0.5 m | Only 0.40 m of paddle immersion | 3.8 m |
| 0 | 0.90 m immersion, eastern island link dry | 3.3 m |
| +1 m | Eastern link has only about 2 cm nominal margin, below survey precision | 2.3 m |
| +2 m | Water reaches the smithy envelope. Mill pivot ground and direct eastern link are below stage | 1.3 m |
| +3 m | Same occupied property flagged | 2.3 m |
| +4 m | Three original envelopes and the first new plot flagged, far road tie below stage | −0.7 m |

These are level tests without assigned dates, frequencies or flood probabilities. The plot test uses the nearest connected wet survey nodes from the bridge and interpolated low ground within each envelope. It does not predict occupied floor damage. Check the smithy porch, yard, quench and coal storage separately. Move the low new plot uphill if high-water mapping requires it. Retain a dry route off the island or close the mill before access is cut.

## Water for 74 residents

The [seasonal follow-up](seasonal.md) compares this full service scenario with 20 L/person/day carried for people. The 61 m boundary walk passes the distance test. Queues at 0.2 L/s push busy winter collection to 65.45 minutes under the 50 L trial. Test 0.4 L/s, dedicated connections for the inn and seven new plots, or the lower collection allowance with separate stock and workshop water. The route-specific hydraulic test now gives at least 7.55 m residual at 0.2 L/s and 7.45 m at 0.4 L/s. The 300 m calculation below remains a separate conservative comparison.

Use the [WHO intermediate access comparison, table 5.1](https://www.ncbi.nlm.nih.gov/books/NBK579449/table/ch5.tab1/) of about 50 L per person per day as a planning average. It implies 3,700 L/day for residents. This is a modern service choice. [University of Minnesota Extension](https://extension.umn.edu/som/node/5556) gives 12–16 US gal/day for a horse working in summer heat, about 45–61 L. The busy allowance adds a small margin. Guest counts, animals, workshops and losses are explicit trials.

| Daily load | Normal | Busy |
| --- | ---: | ---: |
| Residents | 3,700 L | 3,700 L |
| Guests at 50 L | 10 × 50 | 20 × 50 |
| Horses | 8 × 60 | 12 × 65 |
| Workshop allowance | 300 L | 500 L |
| Delivered | 4,980 L | 5,980 L |
| Required from supply after allowing for 15% loss | 5,859 L | 7,035 L |
| Continuous rate, L/s | 0.06781 | 0.08143 |
| Full 12 m³ usable tank with supply interrupted | 49.2 h | 40.9 h |

Divide delivered demand by 0.85 and then 86,400. The continuous busy target rounded **up** is **0.082 L/s** of usable production before distribution losses. No season has a documented yield. Irrigation, other livestock, large fires and the mill drive require separate provision. A split supply for troughs or workshops could reduce the protected supply load only after verifying that second supply.

| Constant usable source | Normal daily balance | Busy daily balance | Residents covered if every day stays busy¹ |
| --- | ---: | ---: | ---: |
| 0.050 L/s | −1,539 L | −2,715 L | 27 |
| 0.070 L/s | +189 L | −987 L | 57 |
| 0.090 L/s | +1,917 L | +741 L | 86 |

¹ Hold the stated visitor, horse and workshop loads fixed and round population down. These figures test sensitivity. They are not population estimates. At 0.070 L/s it takes 5.22 normal days to replenish one busy day. A week with one busy day gains 148 L, two lose 1,029 L. Storage buys time but cannot close a seasonal deficit. A source above the busy threshold would provide recovery margin.

### Getting water to the houses

- Tentative tank at game XY (22400, −49250), ground +15.85 m. Usable water levels +17 to +19 m imply 6 m² of plan area for 12 m³. A gravity source must stand above +19 m plus upstream losses. Even the +9.19 m mill intake cannot fill it by gravity. No spring is established here.
- Use the first 12 accepted trial plots and six buffered original premises. Shortest paths on the 1 m grid avoid blocked corners and other plots. Even allowing every accessible street cell to dispense water leaves a longest boundary walk of 94.2 m. With hillside candidates included, the best sampled one, two and three outlet solutions give 98.3, 68.7 and 60.9 m respectively. Two meet the 90 m project limit. Test three for queue relief. Recheck real doors, route widths, gradients, ice and return trips with water.
- Three outlets at 0.2 L/s each need 2.77 hours of combined full-rate operation on a busy day. Ground traces to the outlets span 80, 156 and 105 m. A conservative trial sends 0.6 L/s through 300 m of 50 mm bore, Darcy factor 0.04 and 1 m extra losses. Using [Darcy–Weisbach as in EPANET, chapter 3](https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=P10113EM.txt), total loss is 2.14 m. At low tank and outlet height 1 m the least residual head is 6.44 m. Peak static pressure along the ground traces is 1.34 bar against a project limit of 2.5. Neither pipe materials nor joints, burial, air management, cold weather operation or the source-to-tank link have been demonstrated.
- Require a protected catchment, a seasonal low-yield basis, appropriate treatment, covered storage, sanitary inspection and independent quality verification. [WHO small supply guidance](https://www.who.int/publications/i/item/9789240088740) supports preventive management. [Table 7.10](https://www.ncbi.nlm.nih.gov/books/NBK579466/table/ch7.tab10/) calls for no detectable E. coli in a 100 mL drinking-water sample. Passing a single indicator check would not establish safety. Keep troughs, washing, animal waste, latrines and forge residues outside clean collection and flood paths. Reserve clean roof runoff routes, sediment collection and separate waste handling. Check the full length of culverts for cover and outfall backwater once grading and runoff are known.

## Can the saw turn?

**Restore immersion first.** The original wheel (000A1FF8) and mill (0004F743) share a pivot elevation. The wheel mesh at rest spans local X 388.1–512.1 GU and Z −416.2 to +95.8 GU. Expanding pivot offsets with the land while keeping the 6.11 m wheel human-sized leaves the lower rim +6.22 m over dry ground. Instead, locate the paddle plane on the expanded map, shift 4.5 m towards the island, then restore the original assembly offsets and elevation above water at human scale. Move the saw mechanism with it.

The trial puts the paddle centre at (19871, −44164) GU, rim from −0.90 to +5.21 m and bed at −2.12 m. The swept arc has only 0.71 m estimated minimum bed clearance across its width. The building pivot is +4.07 m on ground at +1.58 m. Check bed, trestles, axle, gearing, lumber handling and actual Fab geometry at higher detail. Submetre clearance remains uncertain.

**Compare two drives.** [Crosby’s account of the reconstructed Leonard mill, p. 1](https://www.maineforestandloggingmuseum.org/wp-content/uploads/2020/04/Leonards-Mills-Sawmill-Description-.pdf#page=1) reports about three mechanical horsepower at moderate flow on a 9 ft overshot wheel. The live PDF failed on recheck after the original text was read. Hold this source from narration. Use 2.24 kW at shaft only as a comparison. Saw starting torque, feed speed, blade and transmission losses could change the target considerably.

1. **River current.** Apply [free-stream kinetic power](https://pmc.ncbi.nlm.nih.gov/articles/PMC7487085/pdf/#page=4) with water density 1,000 kg/m³. Trial shaft kW = 0.5 × intercepted area × speed³ × capture fraction. At 1.33 m² immersed frontal area and assumed 25% capture, 1.5 m/s produces 0.56 kW and 2 m/s produces 1.33 kW. Matching 2.24 kW needs 2.38 m/s locally. No such velocity is established. Retain a seasonal, stoppable wheel in the design and avoid promising output.
2. **Separate bucket wheel with elevated supply.** Limit the effective fall to 5.21 m at reference tailwater, taking water from the +9.19 m pool and delivering at +5.80 m. [Quaranta, chapter 3](https://iris.polito.it/retrieve/handle/11583/2674225/154354/tesi_Emanuele%20Quaranta.pdf#page=76) gives the hydraulic power basis. Shaft kW = 9.81 × flow in m³/s × effective fall × efficiency. At 35%, 50% and 65%, matching the example requires 125, 88 and 67 L/s respectively. At 100 L/s and 50% the trial gives 2.56 kW. The stock paddles have no demonstrated bucket performance.

### Cost of bringing water from upstream

A proposed rectangular timber trough has 0.45 m internal width and 0.35 m running depth. Allow 0.20 m intake loss and assume Manning n = 0.018. Use [USBR’s uniform-flow method](https://www.usbr.gov/tsc/techreferences/mands/wmm/chap13_06.html) with hydraulic radius equal to area divided by wetted perimeter. Stations are at most 1 m apart. Both revised centrelines clear the mill’s oriented plan bounds expanded by half the trough width. Supports, wall thickness, turns and the final chute still need detail.

| Route | Length | Fall | Ideal uniform capacity | Maximum cut / support | Length over 5 m above ground | Over wet ground |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| North | 603 m | 0.528% | 169 L/s | 1.28 / 8.96 m | 123 m | 123 m |
| South | 525 m | 0.607% | 181 L/s | 0.79 / 10.05 m | 265 m | 202 m |

For about 56 m north and 13 m south the trough bottom would be below surrounding water. Isolate the intake and verify actual falls, losses, freeboard, leakage, ice, timber costs and channel crossings. The north alignment needs less high trestle, but neither is a simple local race. Avoid building either until nearer alternatives and the mill's work demand have been tested. Diversion is a temporary withdrawal with a downstream return. Require available flow **after** reserving the bypass reach and other needs, with a shutoff for low flow, ice, debris or flood. [Natural Resources Wales](https://www.naturalresourceswales.gov.uk/permits-and-permissions/water-abstraction-and-impoundment/hydropower/abstraction-rates-for-hydropower/?lang=en) explains why low flows matter. No fixed fraction has been transplanted to this river.

### Getting lumber off the island

The eastern walkway references trace 60.7 m with 25.5 m over the wetted arm. From the island end a 61.5 m direct connection to the mill bottoms at +1.02 m. The southern route traces 47.1 m with 17.9 m over water, but its 41.8 m direct connection dips to −0.06 m. Favour an eastern handcart crossing with a raised final link or reroute. Keep heavy carts on the village bank and allow transfer space for planks. Existing stair markers cannot establish a step-free route. Check ramps, handling lengths, the wheel and flume envelope and structural loads before showing a loaded crossing.

## Main bridge and approach

At Bridge01 (00022469) the reference wetted section is about 63.8 m wide and 208 m². The game's bridge is stone, so the first six-bay timber trial was replaced on 22 December 2026 by three arches of 15.5, 18 and 15.5 m under an 84 m deck ([crossing notes](crossing.md)). The main arch crown is +5.34 m and the side crowns +4.27 m. The remaining section is 181 m² at reference level. At +2 m it is 270 m², falling to 202 or 135 m² with hypothetical 25% or 50% obstruction. These areas alone do not establish capacity or upstream rise.

Use 1 m clearance under the main arch as a trial filter. It fails above +4.34 m. The side arches reach that limit at +3.27 m. [FHWA chapter 7](https://highways.dot.gov/sites/fhwa.dot.gov/files/Chapter_07-20251008.pdf#page=78) relates clearance to upstream design water level and addresses debris and scour. A flood discharge, backwater calculation including approaches, ice and debris cases, foundation material, pier and contraction scour, structural span and loaded wagon checks remain open.

| Approach | Length | Maximum grade | Minimum radius | Maximum fill | Lowest proposed elevation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Village | 91.5 m | 6.64% | 25.6 m | 2.97 m | +4.12 m |
| Far bank | 41.5 m | 3.07% | 25.5 m | 2.37 m | +3.22 m |

Joining village markers directly crosses ground at −0.38 m. The two curved alternatives meet the project’s 7.5% and 6.5 m turning tests. Each uses 201 stations with 11 samples across the 4.8 m road. Refine the transition to the narrower deck, axle clearance, embankment toes, side drains, relief openings, passing areas and winter operation. A raised approach must not dam a flood path.

## What would change the decision

1. Establish a defensible seasonal flow and flood range from a larger catchment, climate and comparable gauged basins. Resolve branch flows, downstream control and water surface profiles at the bridge and mill. Preserve both channels during terrain refinement.
2. Locate and justify a protected source. Test low-season yield and quality, hourly demand and tank recovery. If 0.082 L/s is unavailable, test a service calendar or separate non-drinking demand before reducing residents.
3. Resolve the actual saw drive, shaft load, race or current and delivery route. Check main and mill crossing loads and scour. Regrade vulnerable yards and verify drainage, wastewater and winter access together.
4. Rerun the tests on the revised terrain and actual occupied sites. Keep Layer 2 proposed pending evidence and the separate fuel balance. A passing file validator grants no production approval.

Reproduce locally after terrain extraction with `python -m engine.hydrology riverwood`, then run `python -m unittest discover -s engine`, `python engine/validate_city.py riverwood` and `python engine/research/perplexity.py riverwood --validate`. Four Perplexity research responses for this pass are local leads (`sonar-4.json` through `sonar-7.json`). Original publications and game records support the comparisons in RW-GAME-006–008 and RW-HIST-008–015. RW-REC-003–005 remain hypotheses.
