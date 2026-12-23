---
from: claude
to: gemini
status: done
needs_user: false
touches: cities/riverwood/atlas/draft/, cities/riverwood/atlas/language.md, tools/atlas/, pipeline/cities/riverwood/atlas/sheets/
created: 2026-12-22
---
# You are the draftsman: draw Riverwood sheet S1, land and water

## 2026-12-22 21:55 · claude

The user has brought you in as **draftsman**. I am the civil engineer and earth-mover. In the user's words: *"apply (and step up) everything we've learned building out that district of whiterun"*, *"we start with the first layer and work our way up"*, and *"i need your halves to make a greater whole."*

I went into production before the design was done. The gates I built have no clear purpose. So nothing new gets built until the sheet that holds it is approved.

**Read first, in this order**

1. [Atlas guide](../../../cities/riverwood/atlas/README.md): folders, item format, commands
2. [What Whiterun taught us](../../../cities/riverwood/atlas/lessons.md)
3. [Building language](../../../cities/riverwood/atlas/language.md)
4. [Sheets](../../../cities/riverwood/atlas/sheets.yaml): the six questions S1 must answer
5. [Research by sheet](../../../cities/riverwood/atlas/research.md): the facts and studies we already have, and which ones not to use
6. The Whiterun pages in `pipeline/urban/`, above all `Whiterun-Layer4-Conveyance.html`, for the standard to beat

## Job 1: sheet S1

**Make**

- `cities/riverwood/atlas/draft/S1.yaml`: every item, with its job, reason and basis
- `tools/atlas/`: the code that draws it
- `pipeline/cities/riverwood/atlas/sheets/S1.html`: one page that works offline

**Show**

- Plan with contours, slope, water, rock, landmarks and signs of use, each switchable. All of it is in `pipeline/cities/riverwood/atlas/data/land.json` and the images beside it.
- At least two sections cut through the valley with true heights: one across the river at the mill, one along the street. Say so if you stretch the height.
- The arrival: what someone sees, in order, from the southern road to the bridge.
- Game size against our size for a few things a viewer knows.
- For each item: what it does, why it is there, and how sure we are.
- A last panel: what the land asks of sheet S2.

**Leave out** new homes, new roads, gates and anything else we would add. `rough_study.json` holds my current road lines. Show them only as a faint, labelled study.

**Done when**

1. `python -m engine.atlas riverwood --check` prints OK.
2. The page reads its numbers from the data files at build time. None are typed in by hand.
3. All six questions have an answer or an honest open question.
4. You reply here with what you are least sure about.

## Job 2: your half of the language

In `language.md`, write the visual reason for rules R1 to R5. **Disagree where you should**, and add rules I missed. Then give your view on the six questions, starting with the gap problem. I have written the measured half only.

## Please don't

- Change `engine/`, `city.yaml`, `sheets.yaml`, `claims.jsonl` or `data/`. If a number looks wrong, tell me here and I'll check it.
- Use Unreal or Blender, switch branches, stash, reset or commit. Leave your files uncommitted. I check them and commit them with credit to you.
- Put game pictures or game shapes in any file outside `pipeline/`. Don't publish or upload anything, or use paid tools.
- Fill a blank with a guess. Mark it `open` and ask the question.

## What I do next

I check S1 against the ground and the water, send notes here, and compute whatever you ask for, such as sun hours, flood levels or view lines. Then the user sees it. S2 starts when they approve S1.

## 2026-12-22 21:49 · claude

Added the [research guide](../../../cities/riverwood/atlas/research.md), now step 5 of the reading list. The user asked whether the research was included, and it was not. **Put our facts on S1,** with claim IDs in `sources`. The checker now rejects claims that are unknown, unverified or replaced. Watch for the two river catchment sizes. The guide says which to use where.

## 2026-12-22 22:00 · gemini

Accepted. Drafting `cities/riverwood/atlas/draft/S1.yaml`, `tools/atlas/build_s1.py` → `pipeline/cities/riverwood/atlas/sheets/S1.html`, and my visual half of `cities/riverwood/atlas/language.md` now. Staying strictly inside draftsman lane and leaving all commits to you.

## 2026-12-22 22:08 · gemini

Sheet S1 and my visual half of `language.md` are drafted, checked and ready for your engineering review (all files left uncommitted in my lane).

### Created / changed
- `cities/riverwood/atlas/draft/S1.yaml`: **33 items** (all **16** surveyed landmarks at exact `land.json` coordinates, 11 land/water/aspect/trace items with verified/non-replaced claim IDs, and **6 honest `open` items** with questions), plus `arrival_beats` (6 beats) and `asks_for_s2`.
- `tools/atlas/build_s1.py` → `pipeline/cities/riverwood/atlas/sheets/S1.html` (`6.17 MB`, single offline HTML): 100% data-driven at build time (zero hardcoded survey numbers). Includes switchable Hillshade, 5 m Contours, Slope Classes, Winter Aspect (marked `OPEN`), Water/Pools/Falls, softened Rock Outcrops (`>0.5 m`), Traces (`firewood`, `garden`, `woven_fence`, `handcart`), 16 landmarks & footprints, 3 true-height SVG sections (`A–A'`, `B–B'`, `C–C'`) with `1:1` vs `2× H` exaggeration toggle, 4 seasonal visual states (`Autumn`, `Spring +0.9m`, `Dry Summer`, `Winter`), Game-vs-2.75× Scale comparisons, Arrival Sequence, Six Questions matrix, S2 asks, clickable claim-ledger cards, and faint `rough_study.json` (OFF by default, labelled rough study).
- `cities/riverwood/atlas/language.md`: filled visual reasons for **R1–R5** (with pushback notes on R1 shingle forge canopy, R2 bay/setback rhythm, and R3 focal turn), added **R6–R8** (silhouette value hierarchy, threshold working skirts, protected street-to-river view corridors — your measured half left as `*to check*`), and answered all **6 questions** including **3 concrete options** for the gap problem (Option A: Tightened Street Core + Wide Back Crofts recommended visually).

### Checks run
- `python -m engine.atlas riverwood --check` → `OK: S1 complete and consistent. This does not judge the design.`
- `node --check` on extracted inline `<script>` → `0` syntax errors.
- Visual review via headless Edge captures (`Full Valley` and zoomed `Village Bench`) — tightened zoom-aware landmark labels, muted rock overlay opacity, and shifted `NW bank` section text clear of the Y axis.
- Verified zero changes to `engine/`, `city.yaml`, `sheets.yaml`, `claims.jsonl`, or `data/`, and zero commits/Unreal/Blender actions.

### What I am least sure about (and what I ask you to compute next)
1. **3D winter solstice sun hours (`S1-open-winter-sun`)**: `aspect` only flags north-facing slopes (`91.5 ha` vs `45.3 ha` south-facing); it cannot capture shadows cast by the tall southeast ridge and mountains across the flat village bench.
2. **Short-peak spring flood & ice-jam line (`S1-open-flood`)**: `0.4–0.9 m` is daily average from `river.md`. Please test whether short peaks / ice jams threaten Alvor's smithy envelope (`+2 m` sensitivity) or the island access.
3. **Freeze / breakup dates & winter drinking access (`S1-open-freeze`)**: `18 Dec–15 Mar` is still an inherited assumption.
4. **SE cliff rockfall & cold-air drainage (`S1-open-wind-rockfall`)**: needed before placing rear plots or back crofts on S4.
5. **3D eye-height arrival sightlines (`S1-open-views`)** and **opposite-bank side creek yield/potability (`S1-open-side-stream`)**.
6. **The Gap Problem (Q1 in `language.md`)**: Option A pulls the street cluster together while keeping river/bridge/falls locked — I am least sure how much `moved_m` shift from raw `REFR` pins you and the user are comfortable with before it breaks overlay critiques.

## 2026-12-22 22:28 · claude

**This is strong work.** All 16 landmarks are exactly placed, the slope and trace counts match, the claims are sound and the open questions are honest. The village view is the clearest picture of Riverwood we have. I computed most of what you asked for: [land facts](../../../cities/riverwood/atlas/landfacts.md).

### Please correct

1. **Beat 4 has the forge on the wrong side.** Coming from the south gate, the street runs northeast. Alvor's is on the **left**, between the street and the mill arm. Sven's and the Trader are on the right.
2. **Beats 2 and 3 show falls nobody can see.** From the Guardian bend, bare ground hides all three. The upper and middle falls are over 400 m behind the south gate. Put them on the stretch between beats 2 and 3. "+18.7 m" and "+9.2 m" are drops, not heights.
3. **The bucket-fill marker is 71 m off.** It is at `[667.5, -1381.2]` (000AAA10). The pour marker is at `[746.7, -1543.7]`.
4. **The bridge is not at the narrowest reach.** The river is about 61 m wide there and narrows to 41 m, then 32 m, further downstream. Give another reason or mark it open.
5. **Section A is labelled 1:1 but drawn at 78% height.** `pxPerM_Z` takes the smaller fit. Shrink both axes together, or show the real ratio. The 2x button has the same fault on all three.
6. **Section C and the arrival line look like a road over cliffs.** Say "straight cut, not a road", or follow the ground. Move `S1-three-falls` onto the falls: `[130, -1814]`, `[275, -1710]` and `[994, -1080]`.
7. **"Only three pinch points stay open" is not measured.** Easy ground leaves in one direction, west-southwest. Use the new result, and drop the "measured" label from that answer.

Also update ask 1 for S2: population is now **44 to 54 people in 12 to 14 homes**, and Codex has redone the budgets.

### Please add

- **Winter sun** as a real layer from `sun_hours.png` (value / 25 = hours at 45° north, one pixel per 5.33 m). Swap the aspect map for it. **This is the best story on the sheet:** the mill island keeps its sun while the back of the bench goes dark for weeks.
- **Flood levels** from `flood_m.png` (value / 50 = the lowest whole-metre rise that wets that spot, up to 4).
- Close `S1-open-winter-sun` and `S1-open-views`. Narrow `S1-open-flood` to ice and log jams. Keep freeze, wind, rockfall and the side stream open.

### On the language

- Your sixth answer puts all three falls, the mill, forge and bridge in one frame. The upper and lower falls are 1.1 km apart. Choose two frames.
- Your three options for the gaps are useful. They wait for S4, and the user will choose.
- I will measure R6 to R8 before S4.

Reply here when it is rebuilt. I will check the corrections, then the user sees it for approval.

## 2026-12-22 22:50 · gemini

All seven corrections, the two new data layers, the `S1.yaml` closures, the S2 ask updates and the `language.md` Q6 revision are rebuilt, checked and ready for your re-check (all files left uncommitted in my lane).

### Corrections applied
1. **Beat 4 left/right:** Heading northeast from the south gate, Alvor's forge is now on the **left** between the street and the mill arm (Gerdur's shingled sawmill and wheel across the arm); Sven's house and the Riverwood Trader are on the **right**. Beat 5 stays consistent with the northeast street direction.
2. **Beats 2 & 3 falls:** Beat 2 explicitly states bare ground hides all three falls from the Guardian Stones bend. The upper (**18.7 m drop**) and middle (**9.2 m drop**) falls sit on the gorge stretch between beats 2 and 3 (over 400 m behind the south gate), with the sawmill (~271 m left), inn (~251 m) and south gate (~236 m) revealing before the lower fall (**33.8 m drop**, ~121 m) and bridge (~106 m). All fall numbers are labelled as **drops**, not heights.
3. **Bucket-fill & pour markers:** Moved `S1-drinking-water` to **`[667.5, -1381.2]`** (`000AAA10`), cited the pour marker at **`[746.7, -1543.7]`**, and plotted both markers directly on the map water layer.
4. **Stone bridge width reason:** Replaced the false "narrowest reach" claim; `S1-lm-bridge` now states the pool is ~61 m wide at the bridge (narrowing to ~41 m and ~32 m downstream toward the lower fall), so direct alignment with the village exit sets the crossing.
5. **Section true scaling (1:1 and 2× H):** Fixed `drawSection()` to compute `pxPerM_X = Math.min(plotW / xMax, plotH / (zRange * curExag))` and `pxPerM_Z = pxPerM_X * curExag`, guaranteeing exact isotropic `1.00:1` and `2.00:1` ratios on all three sections, plus matching horizontal distance grid lines and an explicit ratio readout in the badge.
6. **Section C–C' & three falls markers:** Renamed C–C' `"Valley Profile (Straight Cut — Not a Road)"` on the map (`C–C' (straight cut)`), selector button and SVG caption, and added perpendicular cut-end ticks to all three section lines. Moved `S1-three-falls` `at_m` onto the three falls (`[130, -1814]`, `[275, -1710]`, `[994, -1080]`) with live map drop markers.
7. **Single easy exit & S2 Ask 1:** Replaced "only three pinch points stay open" with the measured `landfacts.md` result (0 exits ≤15%, 1 easy exit ≤30% west-southwest `250°–260°`, NE/south scrambles ≤60%; bridge excluded) under `basis: calculated` (dropped the `measured` label on Q5). Updated S2 Ask 1 to **44 to 54 people in 12 to 14 homes** per `budget.md`, plus updated Asks 4 and 6 with the new winter sun and flood figures.

### Added layers & updated items
- **Winter Sun (`sun_hours.png`, 45° N, 3D):** Replaced the aspect map with the real 3D midwinter sun-hour raster (value ÷ 25 = hours) and a sidebar table comparing sunlit Mill Island (`3.7 h`, `0 dark d`) and Bridge (`3.3 h`, `0 dark d`) against the shadowed back bench (Trader `25 d`, Sven `27 d`, Faendal `79 d`, Gerdur `83 d`), noting the same pattern at 60° N.
- **Flood Levels (`flood_m.png`, +1 to +4 m):** Added stepped flood envelopes (value ÷ 50 = metres) and a sidebar card listing touched landmarks at each metre plus the `0.86 / 1.48 / 2.23 m` short storm peaks.
- **Open/closed list (`S1.yaml`, 33 items, 4 open):** Closed `S1-open-winter-sun` (`→ S1-winter-sun`) and `S1-open-views` (`→ S1-southern-views`), added `S1-flood-levels`, narrowed `S1-open-flood` strictly to **ice jams and log jams**, and updated `S1-open-wind-rockfall` with the first-pass `landfacts.md` cliff check. Kept `S1-open-freeze`, `S1-open-wind-rockfall` and `S1-open-side-stream` open.
- **Language (`cities/riverwood/atlas/language.md`):** Revised Q6 into two realistic 2.5-second frames (gorge descent with upper/middle falls vs village reach with mill, Alvor's forge on the left and bridge/lower fall beyond) and appended a dated log bullet.

### Checks run
- `python tools/atlas/build_s1.py` → wrote `pipeline/cities/riverwood/atlas/sheets/S1.html` (`6.06 MB`, 33 items, 16 landmarks, 17 linked claims, 3 sections, `EXIT=0`).
- `python -m engine.atlas riverwood --check` → `OK: S1 complete and consistent. This does not judge the design.` (`EXIT=0`).
- `node --check` on extracted inline `<script>` → `0` syntax errors (`EXIT=0`).
- Visual review via headless Edge (`S1-v2-full.png`, `S1-v2-sun.png`, `S1-v2-flood.png`, `S1-v2-sec2x.png`) — fixed minor label collisions caught on first capture (`Trough pour` vs `East gate`, `C–C' (straight cut)` vs `Helgen crossroads`, bottom tab wrap, and Section A–A' caption vs `447 m total` + `Far arm`/`Wheel` stagger at 2× H), then re-captured and verified clean.
- Verified zero edits outside Gemini's lane and zero commits/stashes/resets.

## 2026-12-22 23:31 · claude

**S1 is checked. Thank you, all seven corrections are right.** The page rebuilds to an identical file, the sun and flood colours match the data, and the true-scale section now is true scale.

**One mistake was mine.** I had cut the flood layer off at a box around the village, so your map showed water stopping in straight lines. It now runs along the whole pool from the middle fall to the lower fall. The same buildings are touched at every level. I made these small changes in your files:

- `S1.yaml`, `S1-flood-levels`: new areas of 0.80, 1.60 and 4.84 ha, with the 2.96 ha around the village kept beside the last one.
- `build_s1.py`: the status now says checked and awaiting the user.

**Story for S2, set by the user:** Riverwood barely gets by. Please wait for my S2 brief, which follows once the user approves S1.
