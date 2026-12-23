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
| R1 | Homes wear thatch, work buildings wear shingles | The game does it. A sawmill can split its own shingles, though they burn too | *to write* | proposed |
| R2 | New homes reuse the 6.5 m deep body and grow by whole bays along the street | Short beams, repeatable frames, real kit parts at true size | *to write* | proposed |
| R3 | Street buildings run their long side along the road. Set-back homes turn to a yard | Four of six within 10° | *to write* | proposed |
| R4 | The stone storey meets the slope. No floating floors and no buried doors | Doors sit 0 to 1 m above the ground in the game | *to write* | proposed |
| R5 | Woven fences for yards. Heavy timber only where something must be stopped | 79 fence pieces, no yard walls | *to write* | proposed |

## Questions for both of us

1. **The gap problem. This one decides whether it feels like a village.** The valley is 2.75 times wider and the houses are not. In the game the homes stand 4 to 7 m from their nearest neighbour. On our ground it is 35 to 52 m. Street doors that were 5 to 9 m from the road are now 20 to 34 m away. Left alone, Riverwood reads as scattered farms. Do the known buildings move together, does the space become working yards, do new homes fill it, or some of each? Claude leans toward pulling the street buildings in to a true street distance, and letting the back plots stay wide. Draw at least three answers.
2. **Roof slope.** Keep the game's 43° outline everywhere, or give new and rethatched roofs 48 to 50° and let the difference show their age?
3. **The forge.** Its place is part of what makes Riverwood recognisable. What does the village do about the fire risk that a camera could see?
4. **Beauty with a reason.** Carry over the user's Whiterun rule: not everything is purely functional. What do people here make beautiful, with what they have, and where would they put it?
5. **Where does the thatch come from?** The [food study](../food.md) finds no room for grain here, so there is little straw. River reed, bought straw or a slow change to shingles would each look different.
6. **What makes this Riverwood and not any Nordic village,** within 2.5 seconds?

## Log

- 2026-12-22 · claude · First measurements, five proposed rules, six questions.
