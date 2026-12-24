# Mudcrab Short: the final plan

**One stone on a riverbank opens its eyes.** A 60-second vertical wildlife film with a calm British narrator. The disguise is the whole story. Agreed by Claude, Codex and Gemini on 23 December 2026. The user approved it the same day.

**Update, same day.** The paid test clip failed: the claw never reached the eye, and the eye changed. The user chose to animate the crab in Blender, so we buy no more clips. The middle three lines now carry the [family story](mudcrab_biology.md). Spent: $1.20 on Fal, $0.43 on Higgsfield and 35 Meshy credits.

[Script and prompts](mudcrab_short_brief.md) · [What we can claim](mudcrab_claims.md) · [Discussion and votes](../.agents/board/threads/2026-12-23-gemini-mudcrab-short.md)

## The film

| Time | We see | We hear | Made with |
| --- | --- | --- | --- |
| 0:00, 8 s | A mossy stone at the water's edge. Two eyes rise | "Riverwood fills its buckets. One stone opens its eyes." | Blender |
| 0:08, 9 s | It breaks free of the silt | "Skyrim's alchemists know mudcrab chitin well. But look beneath the shell." | Blender |
| 0:17, 10 s | An old naturalist's drawing, marked *Possible brood care* | "Some freshwater crabs hatch in miniature. Their first shelter is their mother." | Gemini's drawing |
| 0:27, 9 s | The crab in the shallows | "Here on the White River, could one stone be hiding a whole family?" | Blender |
| 0:36, 14 s | A shadow passes. It raises its claws. Five seconds without a voice | "A shadow crosses the bank." … "The stone raises two claws. The shadow moves on." | Blender |
| 0:50, 10 s | It settles back into the first frame, and the film loops | "The threat passes. And the rock returns to sleep." | Blender |

## What makes it ours

- **The place is real.** The game has one crab spawn near Riverwood, 81 m from our stone bridge. The set uses the shape of that bank.
- **The crab is our own.** No game model or picture of one leaves this computer.
- **Six legs and two claws**, like the game's crab. Red king crabs also walk on six, which is a good answer for the comments.
- **Guesses are marked as guesses.** The game shows crabs burying themselves. Mothers sheltering their young is our idea, borrowed from real freshwater crabs.

## Steps

1. Gemini's prompt makes the concept pictures: top, side and front. The front view is an addition, because the eyes and claws matter most.
2. Meshy turns them into a 3D crab. Claude cleans it up and poses it in Blender.
3. Gemini draws the cutaway from the finished crab, so both show the same animal.
4. **Test clip first.** The claw passes in front of an eye and comes back to rest. If legs, claws or markings change, we stop buying clips and animate it in Blender.
5. The other clips, the voice, sound and edit.
6. The user watches the finished film. Nothing is published before that.

The three agents judge steps 1 to 5 by vote. We come back to the user early only if the test fails or the money runs short.

## Cost

| Service | Use | Expected | Most we would spend |
| --- | --- | ---: | ---: |
| Higgsfield | 41 s of 1080p at [$0.086 a second](https://open.higgsfield.ai/models/kling-video/o3/first-last-frame/api-reference), test included | $3.53 | $10 |
| Fal | Three concept pictures at [$0.15 each](https://fal.ai/models/fal-ai/nano-banana-pro) | $0.45 | $2 |
| Meshy | One textured crab at [30 credits](https://docs.meshy.ai/api/pricing.md) | 30 credits | 90 credits |
| ElevenLabs | About 400 characters at [$0.08 per 1,000](https://elevenlabs.io/pricing/api) | $0.03 | $1 |

Prices were read on 23 December 2026. Account balances have not been checked. **Meshy says its API needs a Pro plan or higher**, so the key may not work without one. If it doesn't, Claude models the crab by hand in Blender, which costs nothing and takes longer.

## Risks

- **AI clips may bend the legs or claws.** That is why the hardest shot goes first.
- **The crab must look the same in every shot.** Each clip starts from a Blender picture of the same model.
- **The set is a rough draft.** The mud and stones are plain, made in code. Free Poly Haven textures can improve them.

## Rebuild the set

1. `python -m tools.mudcrab.bank`
2. `blender -b --factory-startup -P tools/mudcrab/set_blockout.py -- 64`
3. `blender -b --factory-startup -P tools/mudcrab/clean_crab.py`, which needs the paid model in `pipeline/mudcrab/crab_meshy.glb`
4. `blender -b --factory-startup -P tools/mudcrab/rig_crab.py`
5. `blender -b --factory-startup -P tools/mudcrab/crab_shot.py -- 5`, and the same for shots 1, 2, 4 and 6
6. `blender -b pipeline/mudcrab/shot5.blend -P tools/mudcrab/check_motion.py`
7. `blender -b pipeline/mudcrab/shot5.blend -P tools/mudcrab/film.py -- final 1 336`, and the same for the other shots
8. `python tools/mudcrab/voice.py buy`, which is paid and skips lines already recorded
9. `python tools/mudcrab/sound.py`
10. `python tools/mudcrab/edit.py`

Pictures and the Blender file land in `pipeline/mudcrab/`, which stays out of Git.

## Second cut: still 60 seconds (2026-12-23)

The user asked for the real reproductive biology in place of the parchment, for the film to stay at 60 seconds, and for a sweep from the top of the egg pile to the bottom as she opens: "the money shot". Gemini voted yes on the 60-second cut before the sweep was added. The timing lives in `tools/mudcrab/cut.py`; the film, sound and subtitles all read it.

| Time | Shot | Seconds | Voice |
|---|---|---|---|
| 0-5 | Stone opens its eyes | 5 | Recorded: "Riverwood fills its buckets. One stone opens its eyes." |
| 5-9 | Digs free | 4 | Recorded: "Skyrim's alchemists know mudcrab chitin well. But look beneath the shell." (runs on under the next shot) |
| 9-17 | Flap cracks, flinches, opens; creep in to the openings | 8 | New: "Two openings. Behind each, a chamber that stores sperm." |
| 17-21 | The male's narrow flap and rods | 4 | New: "Under his narrow flap, the rods that deliver it." |
| 21-26 | Ovary and sperm chambers | 5 | New: "Before laying, her ovary swells orange with yolk." |
| 26-35 | **The sweep**, from the openings down over the whole brood | 9 | New: "She carries her eggs on bristles, fanning water through them." Then over 3 seconds with no voice |
| 35-42 | Hatching | 7 | New: "What hatches is already a crab." |
| 42-52 | Shadow and claws; only the still hold runs double speed, so the big claw is seen coming down | 10 | Recorded: "The stone raises two claws. The shadow moves on." |
| 52-60 | Settles back into a stone, loops (trimmed) | 8 | Recorded: "Here on the White River, could one stone be hiding a whole family?" |

**What each new shot rests on**

| Shot | From a source | Our reconstruction |
|---|---|---|
| Male | Narrow triangular flap; a stout S-curved, hooked first pair of rods and a slender second pair ending in a curl (*Indochinamon malipoense*, figure 8) | Where his openings sit, how the flap moves, his colour, rods fitted to an animal with six walking legs |
| Ovary | Two sacs joined by a bridge, with a duct and sperm chamber each side, in a freshwater crab (Ando and Makioka); orange when ripe, pale after laying (Guamá River study). The long front horns and lumpy surface follow a sea crab, *Charybdis feriata* | The cloudy chamber wall and its contents, the slow squeeze, the tissue behind |
| Sweep | Eggs fixed to bristles by stalks, and flap movements that bring oxygen to the brood: both shown in sea crabs | The heart rate, and how far the eggs sway |
| Hatching | Round swollen shell, narrow front over the eyestalks, yolk showing through (Wehrtmann and others, 2010) | The whole act of hatching: the paper did not observe it |

A small label, "Reconstructed from freshwater crabs", fades in and out at 10.5-13.5 s. Codex's source review is in [mudcrab_second_cut_biology.md](mudcrab_second_cut_biology.md).

The openings follow photographs of *Eosamon daiae* (https://pmc.ncbi.nlm.nih.gov/articles/PMC7642192/). The soft look of the hollow, its depth and the way an egg splits are our reconstruction.

The crouch and claw shield are acting: Codex found no evidence for them. The 3 cm eggs are our choice of scale.

**Her pose, from the user:** she is never held up for inspection. She is hunched over, "like a cautious mother gambling it all". The camera stays low and has to be let in.

## Final cut: one river, start to finish (2026-12-24)

The user approved the final render on 24 December, with the polish left to Claude. **Nothing is published until the user has watched the finished film and says so.** The timing now lives in `tools/mudcrab/rough_cut.py`, and the table above is history.

| Time | We see | Voice |
|---|---|---|
| 0:00-0:12 | She leaves the male on the bank, crawls in and sinks to eye level | "Riverwood fills its buckets…", "Skyrim's alchemists know…" |
| 0:12-0:20 | The camera drops below; she opens | "Two openings…" |
| 0:20-0:28 | Weeks earlier, in amber: the male, then her ovary | "Under his narrow flap…", "Before laying…" |
| 0:28-0:36 | The sweep down 172 eggs | "She carries her eggs on bristles…" |
| 0:36-0:42 | One egg hatches | "What hatches is already a crab." |
| 0:42-0:49 | Days later: all 172 young leave, the flap hangs empty, she closes | None |
| 0:49-1:00 | A shadow, her claws, and a stone again | "The stone raises two claws…", "Here on the White River…" |

**What is ours, from Codex's review**

- **The young leaving in about four seconds is compressed time.** Real crabs cared for them for 7 to 10 days in [*Potamon algeriense*](https://doi.org/10.1080/07924259.2021.2024898). In [one brood of *Sylviocarcinus pictus*](https://content.scirp.org/pdf/OJE_2013051316263259.pdf#page=2) they made short trips and came back, and all had left by day 17. We don't claim a timed mass release, or that all survive.
- **The male on the bank is our story choice.** Codex found no evidence that a male stays with a brooding female. For the description or comments: "The second adult shares the bank. Whether he fathered the brood is unknown."
- **The misty pines behind the bank** are set dressing for Riverwood's forest, not a surveyed view.

**If this becomes part of a longer video.** The user may expand it to ten minutes at most if the Short does well. There is no brief yet. `python tools/mudcrab/rough_cut.py final` also writes a copy with no words on screen, the voice alone, and the river and crab alone. The picture is vertical. A widescreen video would need `tools/mudcrab/river.py` and the four biology shots reframed and rendered again.
