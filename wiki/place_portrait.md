# The place portrait

**Status: a method for the next settlement, written 28 December 2026. Not yet tried from start to finish. Riverwood does not have to be redone.**

## The idea

The user's words: we are "treating every square inch of land as canonical and sacred". Instead, look at the game files and "identify key characteristics of varying importance and what makes them important and their relationship to each other".

A portrait artist doesn't copy every pore. They get the few features that make the face, and how those sit together. We do the same with a place: **keep the features and the relationships that make it itself, and let the ground between them go free.**

The lore dossier says what the place *is*. The portrait says what makes it *recognizable*, and why. It is the second half of the dossier, and it is finished before we choose a real valley, a size or a population.

## What it produces

One short file for each place, `cities/<slug>/atlas/portrait.yaml`, and one page a person can read in two minutes:

1. **The sentence.** The place in one line, with no names in it. If it could describe another town, it isn't done.
2. **Features**, ranked, each with a reason.
3. **Relationships** between them, ranked the same way.
4. **Free ground:** everything we may reshape without asking.
5. **The approach:** what you meet, in order, on each way in.
6. **Views and mood**, for the camera.

## 1. Features

A feature can be a building, a landform, an open space, a route, a view, a sound, a material or a habit of the people. Empty space counts: a gap that lets you see the mountain is a feature.

**Why does it matter?** Every feature needs at least one reason:

| Reason | The question |
| --- | --- |
| **Identity** | Would someone name the town from this alone? |
| **Purpose** | Does the town exist or survive because of it? |
| **Story** | Does the lore or a quest hang on it? |
| **Wayfinding** | Do people steer by it? |
| **Social life** | Do people gather, work or argue here? |
| **Mood** | Does the place feel different without it? |
| **Memory** | Does every player pass it or do something here? |

**How much does it matter?** Test by taking it away in your head:

| Rank | Take it away and... | How many |
| --- | --- | --- |
| **Signature** | it's a different place | 3 to 7 |
| **Character** | it's the same place, but something is off | About 10 to 15 |
| **Supporting** | only a careful player notices, though the *kind* of thing should stay | Grouped: "pines on the slope", not each pine |
| **Free** | nobody notices | Everything else, and most of the land |

The cap on signatures is deliberate. If everything is sacred, nothing is.

**What exactly must stay?** Importance and freedom are different things. The mill is a signature, but the size of its wheel is free. So each feature lists its traits separately:

- **Holds:** what makes it itself, such as its role, silhouette, material or position beside something.
- **Bends:** what may change within reason, such as size, angle or distance.
- **Free:** what nobody should defend.

This is the step that would have prevented the water wheel mistake.

## 2. Relationships

Often the relationship matters more than either thing in it. Write each one as a plain sentence that can be true or false:

| Kind | Example of the wording |
| --- | --- |
| **Order** | Coming from the south, you pass A, then B, then C |
| **Side** | A is on the river side of the street, B on the hill side |
| **Seen from** | From A you can see B above the roofs |
| **Hidden from** | You can't see A until you turn at B |
| **Above and below** | A looks down on B |
| **Near and far** | A and B share a yard. C is a walk away |
| **Rank** | A is the largest building, B the oldest |
| **Depends on** | A needs B: the mill needs the river, the forge needs the road |
| **Contrast** | A is tight and noisy, B is open and quiet |
| **Edge** | The town ends at A |

Each gets a rank and a strength: **must** (breaking it breaks the place), **should** (break it only with a written reason) or **nice**.

**Keep order, side and sight. Don't keep distances.** "A walk away" survives any change of size. "38 metres" doesn't.

## 3. Reading the game files

The files show what the designers put effort into. These are clues, never proof.

| Clue | What it can suggest | Can we read it today? |
| --- | --- | --- |
| A model used only once in the area | Something made or chosen specially for here | Yes |
| Objects packed closely together | A spot meant to be looked at or used | Yes |
| Named markers for scenes, work, play and lookouts | Where life and story happen, and what people were meant to look at | Names and positions, yes |
| Center and edge markers for the location | Where the designers thought the town begins and ends | Yes |
| Signs, doors, furniture, work spots | Purpose, and which side is the front | Yes |
| Placed sounds, mist, birds, falling water | Mood | Yes, as placed objects |
| Shape of the land | Slopes, skyline, what blocks a view | Yes |
| What is visible from where | Landmarks and reveals | Partly: buildings, but not hills (`engine/recognise.py`) |
| Who owns what, and daily routines | Social life | Not yet. Use dialogue and the wiki |
| Paths that characters walk | The real main street and shortcuts | Not yet |
| Quest steps, lighting, music, weather | Story and mood | Not yet |

**Riverwood shows it works.** Its extract has 6,435 placed objects and 651 different models, and 252 of those models appear only once. The one-offs include the mill's wheel, the Inn and its sign, the stone bridge and the forge building. Named markers include lookouts toward Bleak Falls, the children's play spots, the sawmill's work spots and the town's center and edge. Pines and plain rocks are the most repeated models: that is the free ground showing itself.

**Traps**
- **Rare isn't the same as important.** The one-offs also include a dagger and an end table. A clue needs a second, different kind of clue or a lore source before it makes a signature.
- **Some things are there for the game, not the place:** hidden walls, short distances, loading doors, loot, tutorials, and buildings turned to help the frame rate. Mark these **game needs** and let them go.
- **Look at the place too.** Walk it or watch it, because files don't show what stands out. Note the first five things you notice *before* reading the file results.
- **Older games may disagree.** What survives from one game to the next is strong evidence.
- **Game files stay on this computer.** Only our own words and findings go in Git.

## 4. Four tests before it's finished

1. **Remove it.** Take away each signature in turn. If the place survives, lower its rank.
2. **Swap it.** Put the portrait's sentence and signatures on a similar town. If they fit there too, it isn't specific enough.
3. **Sketch it.** Draw only the signatures and the **must** relationships as plain boxes on a blank page. Does someone who knows the game name the place? The user or a viewer is the best judge. An agent who worked on it isn't.
4. **Stretch it.** Redraw the sketch at a different size and shape with every **must** still true. If you can't, something is held too tightly. If anything passes, it's too loose.

## 5. How it's used afterwards

- **Choosing real land:** look for a real valley that satisfies the landform signatures and **must** relationships. Everything else comes from the real place.
- **Sizes:** no single multiplier. Signatures sit where their relationships put them, and free ground stretches, shrinks or disappears.
- **When two things clash:** the higher rank wins. A **must** beats a measurement every time. If two **musts** clash, tell the user.
- **Checks:** each **must** becomes an automatic test, such as "coming from the south, the forge comes before the Inn". The sheets are then tested against the portrait and not against the game's map.
- **Effort:** signatures get custom models, character features get good ones, and supporting features get library assets.
- **Lore still wins** over anything guessed from the files. The portrait can be corrected whenever we learn more.

## 6. For the camera

Fill this in while reading the place, because it's hard to recover later:

- **First sight:** where you first see it on each approach, and what you see first.
- **Reveals:** what is hidden, and the step where it appears.
- **Silhouettes:** which features read as a black shape against the sky.
- **Layers:** what sits near, middle and far in each strong view.
- **Upright and wide:** which signatures fit together in 9:16, and which need 16:9.
- **Light:** when the sun reaches each signature. Work this out from the direction it faces.
- **Sound:** what you hear before you see it.
- **Signs of life without people:** smoke, a turning wheel, a lit window, a worn path.
- **Pairs worth cutting between:** the contrasts from section 2.

A shot should carry at least one signature or one **must** relationship. If it has neither, it could be anywhere. The approach order is already a sequence for the edit, and the sentence is a first draft of the opening line.

## The form

The lines below only show the format. They are first guesses about Riverwood and nobody has tested them.

```yaml
sentence: A working sawmill hamlet strung along one street, squeezed between a fast river and a mountain with a ruin above it.
features:
  - id: mill
    rank: signature
    reasons: [identity, purpose, memory]
    holds: [on the river, turning wheel, open to view, gives the town its living]
    bends: [size, exact spot on the bank]
    free: [wheel diameter, gear layout]
    evidence: [dossier, one-off models, named work markers]   # At least two kinds for a signature
    sure: high          # high, medium or low
  - id: pines_on_slope
    rank: supporting
    reasons: [mood]
    holds: [pines, close to the village]
    free: [every single tree]
relationships:
  - {id: ruin_over_town, kind: seen_from, line: "The ruin can be seen from the street, above the roofs", strength: must, test: null}
free_ground: [slope behind the houses, river bank away from the mill]
game_needs: [loading doors, hidden walls]
approaches:
  south: [first sight of the river, gate, forge, inn]
views: [{from: south gate, shows: [forge, ruin], first: ruin, frame: upright}]
unknown: [what nobody could settle]
```

## Where it goes in the order of work

1. Lore dossier
2. **Place portrait**
3. Real land and water
4. What people built
5. How many people
6. How close together
7. Would a distracted viewer know it?

The last step then has something exact to test against: the signatures and the **musts**.

## First trial

Use it on the next settlement, starting small: the one-page version by hand, with the four tests. Build tools only for the parts that proved useful. The first worthwhile tool would list one-off models, dense clusters and named markers from the extract we already make.

Sources: `engine/adapters/skyrim.py` and the local Riverwood extract for the counts, read 28 December 2026. The ranks, caps and tests are our own design, not an established standard.
