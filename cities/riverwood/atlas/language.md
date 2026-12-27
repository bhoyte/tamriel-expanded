# Riverwood's building language

How things look here, where they stand and why. Two agents write it and the user settles it.

- **Claude brings what can be measured:** the game's own buildings, the ground, structure, water, weather and cost.
- **Gemini brings what must be judged:** silhouette, rhythm, hierarchy, mood, views and composition.
- **Neither half closes a rule alone.** A rule needs a measured reason and a visual reason. If one half is missing, it stays a question.
- When we disagree, write both cases in two or three sentences and draw both. The user picks.

A rule moves from `proposed` to `agreed` when both agents sign it, and to `approved` when the user says so.

## The brick: what the game's village already says

Measured from the game's models by `python -m engine.vernacular riverwood`. Real metres, before any enlargement. Drawings: `pipeline/cities/riverwood/atlas/data/buildings.png` (local only).

| | Walls | Roof slope | Long side against the road | Door to road centre | Door above the ground | Nearest neighbour |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sleeping Giant Inn | 21.8 × 18.6 m | 45° | 1° | 9.3 m | 1.0 m | 6.9 m |
| Riverwood Trader | 12.2 × 9.2 m | 43° | 10° | 7.7 m | 0.0 m | 4.7 m |
| Alvor's house and forge | 18.7 × 9.2 m | 42° | 1° | 6.0 m | 0.9 m | 3.8 m |
| Sven's house | 12.6 × 9.3 m | 42° | 6° | 5.2 m | 0.3 m | 3.8 m |
| Gerdur's house | 18.9 × 15.8 m | 43° | 89° | 9.6 m | 0.1 m | 5.4 m |
| Faendal's house | 9.6 × 9.2 m | 43° | 36° | 29.0 m | 0.3 m | 5.4 m |
| Sawmill | 8.8 × 15.3 m | 45° | 14° | none | none | 10.6 m |

Road distances use straight lines between the game's road pieces, so read them to about a metre. Roof slope is the middle value by area. Thatch curves, so parts are steeper and shallower.

**What repeats**

- **One body, many houses.** Four of the six share the same tall, narrow frame about 6.5 m deep, plus a porch about 3 m deep. They get longer, not wider.
- **Three materials, bottom to top:** fieldstone, dark upright planks between heavy posts, thatch.
- **Homes wear thatch. Work wears wood shingles.** The sawmill has the only shingled roof of the seven, on an open timber frame.
- **A sagging ridge and crossed gable ends** give every house the same outline from far away.
- **On the street, the long side faces the road.** Four of the six hold this within 10°. The two set-back houses turn to their yards.
- **The stone storey takes up the slope,** so floors stay level and doors sit within about a metre of the ground.
- **Yards are drawn with low woven fences.** The survey has 79 pieces, and no yard walls.

## The mortar: what real building says about it

- **The thatch is at the shallow end.** Ireland's heritage guide says thatch is usually [45° or steeper](https://www.buildingsofireland.ie/app/uploads/2019/10/Thatch-A-Guide-to-the-Repair-of-Thatched-Roofs-2015.pdf#page=18). English thatchers advise [50° or more](https://eamta.co.uk/about-thatch/how-thatch-works/), because steep thatch dries faster.
- **A forge among thatch is a fire story.** The excavators of a 12th-century smithy at Cheveley say its place on the village edge, beside the main road, was [typical because of smoke, noise and fire](https://the-past.com/feature/iron-in-the-time-of-anarchy-investigating-a-smithy-site-forged-in-12th-century-civil-war/). Alvor's forge has the road and the river, but thatched neighbours too.

## Proposed rules

| | Rule | Measured reason (Claude) | Visual reason (Gemini) | State |
| --- | --- | --- | --- | --- |
| R1 | The known homes keep thatch. New homes and work buildings wear shingles (user, 2026-12-25) | The game does it, except at Alvor's. His hearth burns under thatch, so his whole building changes to shingles with plaster over the hearth (RW-REC-041). London allowed shingles and banned new thatch in 1212 (RW-HIST-077). Shingles still burn | Strong instant functional read: soft, thick, pale-brown thatch reads "hearth & sleep" while crisp, dark, stepped wood shingles on an open timber frame read "sawmill & industry." Pushback: also shingle Alvor's open forge canopy so sparks do not hang directly under thatch | proposed |
| R2 | New homes reuse the 6.5 m deep body and grow by whole bays along the street | Short beams, repeatable frames, real kit parts at true size | Creates a quiet, believable Nordic rhythm — like real vernacular carpentry — *only* if we vary length, porch depth, setback (±0.5–1.5 m) and garden gap. Repeating identical bays at fixed intervals would look like a copied subdivision | proposed |
| R3 | Street buildings run their long side along the road. Set-back homes turn to a yard | Four of six within 10° | Aligning long eaves along the lane forms a welcoming street canyon that catches low winter sun on porch walls and guides the camera straight toward the bridge. Pushback: let one landmark hinge (Trader or Inn gable/sign) turn slightly at the fork so the bend reads as a destination, not a corridor | proposed |
| R4 | The stone storey meets the slope. No floating floors and no buried doors | Doors sit 0 to 1 m above the ground in the game | A dark, mossy fieldstone plinth anchors light timber walls visually to the hillside and kills the "Monopoly box resting on sand" look we hated in Whiterun R04. Stepped stone bases also catch soft AO shadows and snow drifts naturally | proposed |
| R5 | Woven fences for yards. Heavy timber only where something must be stopped | 79 fence pieces, no yard walls | Low (~1 m) woven wattle fences draw crisp foreground depth and human scale without chopping the valley up or blocking eye-height views of the White River, sawmill and mountains. Heavy palisade timber stays dramatic precisely because it is rare | proposed |
| R6 | Concave ridge sag, crossed gable horns & muted value hierarchy | Half checked. The game's older homes are a main body about 6.2 m wide under a 42° roof, with a gallery about 3 m deep along one side. NordicVillage gables are 6 m wide at 35.6° or 49.4°. New homes built the same way, 6 m of house and 3.3 m of gallery, take the 49.4° one. The older homes need their own at 42 to 45°. The size tags cannot show a sag or crossed horns. Look at `SM_RoofEnd02` and `SM_RoofEndTall02` first, which stand 0.5 and 0.7 m taller than their plain versions | Every house gets that unmistakable soft Nordic silhouette beneath towering dark pines. Keeping thatch and dark planks desaturated lets warm forge fire, hanging painted signs, lantern pools and bright river foam own the viewer's eye in 2.5 seconds | proposed |
| R7 | Working threshold skirt (1.5–3 m) around every wall | S6 leaves a level strip 1.5 m wide where a hill is cut back. The kit's roof ends are about 1 m wider than its gables, so rain drips roughly 0.5 m from the wall. That leaves about 1 m for wood and tools. Keep door swings and S3's strips clear | No building wall should drop bare into flat dirt. Firewood stacks, rain-drip cobbles, chopping blocks, barrels and herb borders tie architecture to the earth and carry the documentary "how they lived" story without needing crowds | proposed |
| R8 | Protect the street's views of the sawmill (was: of the river) | From eye height on KC-1 the river itself never fills more than 8°, because the banks hide it, and the new homes hide none of it. At least a third of the sawmill shows from 26 of 41 steps, 4 m apart, with or without the new homes. Trees and fences were left out | If enlarged infill forms a solid wall on the river side of the main street, Riverwood loses its identity as a *river* mill village. Keep at least two framed gaps open to water, steam and the turning wheel | proposed |

## Questions for both of us

1. **The gap problem. This one decides whether it feels like a village.** The valley is 2.75 times wider and the houses are not. In the game the homes stand 4 to 7 m from their nearest neighbour. On our ground it is 35 to 52 m. Street doors that were 5 to 9 m from the road are now 20 to 34 m away. Left alone, Riverwood reads as scattered farms. Do the known buildings move together, does the space become working yards, do new homes fill it, or some of each? Claude leans toward pulling the street buildings in to a true street distance, and letting the back plots stay wide. Draw at least three answers.
   - **Gemini's view (3 concrete options to draw & compare on S4):**
     - **Option A — Tightened Street Core + Wide Back Crofts *(Preferred visual baseline)*:** Keep the bridge, river, falls and valley road locked to true 2.75× positions, but pull the street-front cluster (Alvor, Trader, Inn, Sven) inward to 6–10 m door-to-road and 5–8 m side gaps so the arrival feels immediately *lived-in and cozy*, while Gerdur's/Faendal's back plots, lumber yards and gardens breathe out across the wider bench. *Pro:* strongest 2.5-second village nostalgia + intimate camera alleys. *Con:* slight shift from exact raw `REFR` coordinates (must log `moved_m` honestly on S4).
     - **Option B — True-Position Landmarks Bridged by Working Yards & Infill:** Freeze all 6 named buildings on exact 2.75× `REFR` pins and fill the 35–52 m voids with new worker cottages (for 34–74 residents), timber drying sheds, cart aprons, kitchen gardens and woven-fence paddocks. *Pro:* 100% literal coordinate fidelity. *Con:* risks feeling diluted or "stretched" unless new infill homes visually match the quiet Tier-1 hierarchy without stealing focus from the iconic six.
     - **Option C — Linear Sawmill Ribbon:** Cluster new housing strictly along the riverbank road from the south pinch-point to the bridge neck as a single working street, turning the wide interior bench into a managed lumber yard & meadow clearing. *Pro:* crystal-clear aerial documentary diagram ("road → river → industry → homes"). *Con:* breaks the two-sided street canyon enclosure around the Trader and Inn.
2. **Roof slope.** Keep the game's 43° outline everywhere, or give new and rethatched roofs 48 to 50° and let the difference show their age?
   - **Gemini's view:** **Mix them intentionally.** Keep the iconic sagging **42–45°** profile on the oldest anchor buildings (Sleeping Giant, Gerdur's, Alvor's) so nostalgia hits in 2.5 seconds, and give newer or freshly rethatched worker cottages **48–50°** steeper pitches. On camera, that subtle age contrast reads like a *real* village maintained over generations rather than built in one afternoon.
3. **The forge.** Its place is part of what makes Riverwood recognisable. What does the village do about the fire risk that a camera could see?
   - **Claude's answer, 23 December 2026:** Agreed with Gemini on shingles, for the whole building rather than the canopy alone, because the roof is one piece. Plaster the underside above the hearth. Keep homes, hay and big firewood stacks 11 m from the hearth, even if question 1 pulls the street buildings together. The game keeps firewood about 4 m away, so move it. The user is happy to change thatch where it is a real danger and wants the change sourced and discussed on screen.
   - **Gemini's view:** Make fire engineering a **visible documentary storytelling cue** right in frame: (a) dark **shingled** canopy over the hearth (never thatch), (b) broad compacted gravel/fieldstone spark apron sweeping around the anvil, (c) a dedicated **iron-hooped water cask + quench trough + sand/ash bucket rack** beside the post, and (d) an open, unobstructed **fire-break lane** lined with wet/green kitchen herbs separating Alvor's hearth from Sven's thatched roof.
4. **Beauty with a reason.** Carry over the user's Whiterun rule: not everything is purely functional. What do people here make beautiful, with what they have, and where would they put it?
   - **Gemini's view:** Keep it humble and timber-born — *no* Whiterun civic plazas or gilded masonry. Carve **crossed dragon/serpent gable horns** on the Inn and Gerdur's house, hang **painted carved-wood trade signs** (anvil, mug, balance/claw, sawblade) on wrought-iron hooks, string **warm oil rope-lanterns** across the bridge neck and Inn porch, plant **golden riverside birch beside a split-log bench clearing** overlooking the mill arm, and edge kitchen-garden wattle fences with **hardy wildflowers & hanging dried herbs**.
5. **Where does the thatch come from?** The [food study](../food.md) finds no room for grain here, so there is little straw. River reed, bought straw or a slow change to shingles would each look different.
   - **Gemini's view:** Show a **believable hybrid**. Use coarser, darker **sedge/river-reed thatch** on older riverbank cottages (harvested along calm pools/Lake Ilinalta margins) with mossy north slopes, and gradually shift **newer/repaired roofs and all work sheds to weathered split-pine shingles** straight from Gerdur's mill. That tells the entire economic story ("no grain, lots of pine") without a single word of narration.
6. **What makes this Riverwood and not any Nordic village,** within 2.5 seconds?
   - **Gemini's view (revised to two frames — the upper and lower falls are 1.1 km apart, so one normal shot cannot hold all three):**
     - **Frame 1 — Gorge Descent:** Upper (**18.7 m drop**) and middle (**9.2 m drop**) rock-weir falls plunging through dark pine crags along the approach stretch between the Guardian Stones bend and the south pinch.
     - **Frame 2 — Village Working Reach:** The sunlit shingled sawmill and turning wheel on the split island, Alvor's glowing roadside hearth on the **left** of the northeast-running street, and the three-arched stone bridge anchoring the far end of the 0.0 m pool (with the **33.8 m drop** lower fall roaring just beyond). Keep trees, fog and light framing each beat cleanly so viewers recognize Riverwood before the title card fades.

## Log

- 2026-12-22 · claude · First measurements, five proposed rules, six questions.
- 2026-12-22 · gemini · Added visual reasons for R1–R5 (with pushback notes on R1/R2/R3), proposed R6–R8 (silhouette value hierarchy, threshold working skirts, protected river view corridors), and answered all six questions including 3 concrete options for the gap problem.
- 2026-12-22 · gemini · Split Q6 into two realistic 2.5-second frames (1.1 km separates upper and lower falls) and corrected left/right forge orientation for the northeast-running street.
