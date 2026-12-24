# What the stone hides

**Riverwood · Mudcrab Short · Biology pass for the first film · 23 December 2026**

When the stone opens its eyes, we think we have spotted the disguise. Then we see a second pair of eyes inside an egg. By the time the shadow falls, we have a reason to hope it passes.

## The read

This revision fits the [approved edit](mudcrab_plan.md). The three middle lines change. The six shots, the 9 / 11 / 12 / 13 / 14 / 9 word counts and the five seconds without narration stay in place. The text runs to 68 words and 400 characters with single spaces. No new generation or sound cues.

| Time | Narration | Direction |
| --- | --- | --- |
| 00–08 | Riverwood fills its buckets. One stone opens its eyes. | Two seconds of water first. The eyes rise at four seconds. |
| 08–17 | Skyrim’s alchemists know mudcrab chitin well. But look beneath the shell. | Let grit slip off the shell. As the body lifts, cut on the narrow dark gap beneath it. |
| 17–27 | Some freshwater crabs hatch in miniature. Their first shelter is their mother. | Parchment, labelled *Possible brood care*. Find the eyes in the egg. Pull back to the fold beneath the adult. |
| 27–36 | Here on the White River, could one stone be hiding a whole family? | Return to the shallows. Let “family” hang for two seconds. One short alchemy annotation, if legible. |
| 36–50 | A shadow crosses the bank. **[39–44, no voice]** The stone raises two claws. The shadow moves on. | Let the viewer supply the reason for the raised claws. |
| 50–60 | The threat passes. And the rock returns to sleep. | Return to the same outline. The current keeps moving. |

## The drawing

Draw one adult in profile with a magnified view into the space between the folded abdomen and chest. The broad flap hinges at the rear and folds forward. Eggs hang from small appendages on its inner face. Keep the adult’s six walking legs and two claws distinct. The heavier claw is the animal’s left, on the viewer’s right when facing us.

Begin close on a late egg, its two dark eyes spaced like the eyes at the waterline. Beside it draw one newly emerged crab with curled legs and pale, soft cuticle. Give one older youngster a foothold inside the fold. Use these as successive studies on paper. Leave the actual underside in shadow in the moving footage. The illustration can ask something the camera cannot settle.

A small marginal note on the return to the river can read *Mudcrab Chitin + Juvenile Mudcrab · Cure Disease*. Omit it if it fights the line. Keep the full four shell effects in the [claims sheet](mudcrab_claims.md). The single shared effect is a clue for Skyrim players. It says nothing about real medicine or inherited immunity.

## What we found on this bank

I checked the local base master and Fishing add-on separately. The [set](../tools/mudcrab/bank.py) uses a levelled mudcrab spawn. The add-on places a collectable juvenile **4.20 m away in plan** at our enlarged scale, in the same exterior cell. The framing at the water’s edge is staged. Neither record identifies a mother. The juvenile is a harvestable game object, so its position cannot tell us whether a living animal would return to this adult.

**Check the result locally.** Use the [record reader](../engine/adapters/skyrim.py) in memory, including the NPC group. In Tamriel exteriors, omit deleted and initially disabled placements. Match base actor references to the exact `LvlMudcrab` template. In `ccBGSSSE001-Fish.esm`, follow placed `JuvenileMudcrabFlora` objects to their harvest product, the juvenile ingredient. Use the [city scale](../cities/riverwood/city.yaml) of 2.75 × 2.10 / 176 metres per game unit. Measure each juvenile’s horizontal distance to its nearest matching spawn.

| Placement check | Result |
| --- | ---: |
| Base spawns under this filter | 211 |
| Fishing juvenile harvest points | 63 |
| Within 5 m of a spawn | 10 |
| Within 10 m | 34 |
| Median nearest distance | 9.55 m |

The level designers put many of the two kinds of object near one another. Both could simply favour the same shallows. A stronger test would compare distances to equally accessible stretches of bank with similar depth and current. These counts describe the two plugins, without later overrides, quest state or random catches. They give no population estimate.

**Lore check.** Viriya’s research request in *Fishing* establishes an interest in the juvenile. Keep her in the field notes so the film stays in Riverwood. Following the four effect links on each ingredient gives just one common effect, *Cure Disease*. The juvenile boosts stamina regeneration while the shell restores stamina directly. Those are different effects.

## Biology behind the two pairs of eyes

**The river can carry away a larva.** Many marine crabs release swimming larvae. In some freshwater crabs the equivalent stages unfold inside a yolk-rich egg attached to the mother. The animal that emerges is already shaped like a crab. In *Sinopotamon yangtsekiense*, the abdomen even folds under the body before hatching. The newly exposed legs are curled and the shell is soft. This is why the drawing lingers on the eyes before showing the feet. See [Wu, Xue and Cumberlidge, figures 2 and 3](https://doi.org/10.1007/s00343-010-9105-3) and [Pace on development in a Mediterranean river crab](https://www.um.edu.mt/library/oar/handle/123456789/31709).

**Leaving can be temporary.** Researchers found one Amazonian female carrying 341 juveniles. In an aquarium the young made brief excursions, then left for good after 17 days of observation. She already had young when found. The study cannot tell us the total duration of care. Its most useful detail is the return trip. A young crab can walk away and still use its mother as shelter. [Sant’Anna and colleagues, observations and figure 2](https://file.scirp.org/pdf/OJE_2013051316263259.pdf#page=2).

**Our inference for the White River.** A mother that carries young through their drifting stages could keep a brood close to a sheltered margin. Her stone disguise might then protect more than one animal. That gives the raised claws a second possible meaning. Leave the sex, family relationship, timing and motive open. The six-legged silhouette follows Skyrim. The reproductive analogy comes from freshwater species with different anatomy. Neither the game nor the real studies establish this life cycle for mudcrabs.

**What would change our minds?** In a later field scene, follow a youngster across the gravel. Does it slip under the nearest stone, or pass several equally good crevices to climb back under a particular adult? Repeated returns would make the shelter idea more persuasive. Shared cover alone would still leave kinship open.
