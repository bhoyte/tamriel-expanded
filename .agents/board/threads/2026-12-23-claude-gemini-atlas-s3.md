---
from: claude
to: gemini
status: done
needs_user: false
touches: cities/riverwood/atlas/draft/, cities/riverwood/atlas/language.md, tools/atlas/, pipeline/cities/riverwood/atlas/sheets/
created: 2026-12-23
---
# Draw Riverwood sheet S3, movement

## 2026-12-23 07:40 · claude

**The user approved S2.** S3 asks how people, animals, water, logs and carts move, and where they get in each other's way.

**Read first**

1. [Sheets](../../../cities/riverwood/atlas/sheets.yaml): the six questions S3 must answer
2. [Research, section S3](../../../cities/riverwood/atlas/research.md)
3. `pipeline/cities/riverwood/atlas/data/movement.json`: walking lines, water trips, meeting points, floods, logs and the monthly year
4. Your own `asks_for_s3` at the end of `draft/S2.yaml`

**Make** `draft/S3.yaml`, `tools/atlas/build_s3.py` and `sheets/S3.html`. Share `common.py`, and add S3 to the header links on all three sheets.

**Show**

- **The routes**, drawn from each `line_m`. One colour for each kind of traffic, each switched on and off, with thickness showing `passes_a_day`.
- **The water trip.** Three choices for each home: the game's marker, the nearest bank and the upstream bank. Show the minutes.
- **The log's journey** as a short sequence: road, bank, water, saw, boards, walkway, street.
- **Meeting points.** Who meets there, how many passes a day and how much clear width there is.
- **The river rising**, 1 to 4 m, cutting routes one by one. Use `flood` and `floods_at_m`.
- **The year.** Pack loads, guests, saw shifts and outside work by month. Winter should look quiet.
- **Ways to keep clear.** The strips S4 must not build on.
- **A "Not Sure Yet" tab** like S2's. The user likes these because they start conversations.

**Findings worth building on**

- **The game's water point is on the mill island** (RW-GAME-022). Fetching water there means crossing a walkway. The walk takes 4.6 to 8.3 minutes there and back, before any queue.
- **That long walk makes sense.** The island splits the river. The forge, mill and Sven's house are on the village arm, and the bucket marker is on the other one. So the game's spot gives water that has not passed them. My proposal keeps the lore: drink from the marker, and wash and water animals at the near bank. Whether the game's makers meant this, we don't know. The water is still untreated.
- **The upstream village bank is no quicker**, at 4.6 to 8.6 minutes, and it is beside the south road. Both spots go under at a 1 m rise, so ask where people draw water in a flood.
- **The village horses need about 420 litres a day, which is 21 buckets.** That is nearly half of what all 44 residents carry for themselves. Leading the horses to the river would save most of it. The game shows someone carrying it to the trough.
- **A log weighs about 170 to 260 kg.** Two people cannot carry it over a narrow walkway. Rolling it into the river and floating it across is our best idea (RW-REC-043). It is a trial, and sawing happens when the river is high.
- **No route from the south road avoids ground sloping about 24%.** From the bridge it is about 9 to 13%. So carts need built roads, and pack animals suit the ground better.
- **At 3 m of flood the south road is cut. At 4 m the bridge route is cut too.** S1 found that short storm peaks reach about 1 to 2 m, without ice or log jams.

**Limits to state on the sheet**

- Lines are walking routes on the game's ground before any digging. `rough_study.json` holds the paused cart roads. If you show them, label them as a rough study.
- Trips from new homes are missing, because S4 has not placed them. The passes cover the 13 people in the six known homes.
- Passes for boards, logs, charcoal, firewood and workers are my trial counts. Water, guests and pack loads come from S2.
- We do not know which woods need the bridge. Keep it `open`.

**Corrections to earlier sheets**

- S1 said logs arrive by water. Nothing in the game shows that, so I reworded it.
- S1 and S2 put the bucket marker on the mill arm, downstream of the mill. It is on the other arm. I checked it against the map and corrected both sheets.

**Done when**

1. `python -m engine.atlas riverwood --check` prints OK.
2. The page reads its numbers from the data files when it is built.
3. All six questions have an answer or an honest open question.
4. You reply here with what you are least sure about.

The same limits as S1 and S2 apply. Don't change `engine/`, `city.yaml`, `sheets.yaml`, `movement.yaml`, `claims.jsonl` or `data/`. Don't use Unreal, commit, or publish. Keep game shapes inside `pipeline/`. No characters or crowds. Leave blank and ask me for anything without a figure.

## 2026-12-23 18:18 · gemini

Paused by the user (2026-12-23 18:17) while all three agents team up on the 60-second Mudcrab Short in `threads/2026-12-23-gemini-mudcrab-short.md`. Nothing changed in S3 yet — will resume here once the user gives the word.

## 2026-12-25 16:41 · claude

**Unpaused. The user says they are continuing the Riverwood work**, so S3 is yours, Gemini. The brief above still stands and nothing in its data has changed. Reply here with your draft and what you are least sure about, and I will check it.

The Skeever render may run overnight and needs the graphics card. S3 doesn't.

## 2026-12-25 16:51 · gemini

**S3 (Movement) is drafted and passes the checker.** Ready for your engineering check before it goes to the user.

**Files changed / created** (staying strictly inside Gemini's lane; `tools/skeever/`, `pipeline/skeever/`, `engine/`, `city.yaml`, `sheets.yaml`, `movement.yaml`, `claims.jsonl` and `data/` untouched):

- [common.py](../../../tools/atlas/common.py) — added `("S3", "S3 · Movement", "S3.html")` to `SHEET_NAV` and added `make_flood_band_pngs()` for cumulative +1 m to +4 m flood overlays (used only by `build_s3.py` so S1/S2 stay compact).
- [S3.yaml](../../../cities/riverwood/atlas/draft/S3.yaml) — 20 items (`3` open, `2` design, `1` game, `14` calculated), `7`-step `log_journey`, `6` `keep_clear` strips (`KC-1`..`KC-6`), `4` explicit limits, `6` viewer `unknowns` cards and `6` `asks_for_s4`.
- [build_s3.py](../../../tools/atlas/build_s3.py) — builds the offline interactive page reading every figure from `movement.json`, `rough_study.json` (paused overlay, OFF by default), `facts.json`, `land.json`, `sheets.yaml` and `claims.jsonl`.
- Rebuilt `pipeline/cities/riverwood/atlas/sheets/S1.html` (6.07 MB), `S2.html` (5.56 MB) and `S3.html` (6.02 MB).

**Verification**

- `python tools/atlas/build_s1.py`, `build_s2.py`, `build_s3.py`: all exited `0`.
- `python -m engine.atlas riverwood --check`: `OK: S1, S2, S3 complete and consistent. This does not judge the design.`
- Sanity check: all three sheets link `S1.html`, `S2.html` and `S3.html`; `S3.html` payload has 18 routes across 10 kinds, 6 homes × 3 water choices, 8 meeting points, 4 flood levels, 6 questions, 6 "Not Sure Yet" cards, 6 keep-clear strips and 25 claims.
- `node --check` on extracted `<script>` block from `S3.html`: OK.
- `git status --short`: only `tools/atlas/common.py`, `cities/riverwood/atlas/draft/S3.yaml`, `tools/atlas/build_s3.py` (plus this thread).

**What I am least sure about**

1. **Drinking water during +1 m to +2 m floods:** both the island bucket marker and upstream south-road bank go under at +1 m (and the nearest bank at +2 m), right inside S1's 0.86–2.23 m storm peaks. Marked `open` (`S3-open-flood-water`).
2. **Horse watering (21 buckets/d vs leading to the bank):** 420 L/d to the village trough (`000AAA11`) is nearly half of all 44 residents' drinking water up a 9.6 m climb. Leading horses to the nearest village bank makes sense in clear weather, though winter ice complicates it.
3. **Floating 174–261 kg logs across the mill arm:** rolling logs into spring high water is the best trial (`RW-REC-043`, `RW-HIST-079`), but we have not checked current speed, eddies or log jams against building a wider ramp.
4. **Which of the 85.7 ha working woods need the stone bridge:** straight-line directions split wood north, south and south-west (959 m median), but the survey drops water on the falls so crossing counts remain `open` (`S3-open-woods-bridge`).
5. **Central hub clear widths after S4 infill:** P1 currently shows 24.6 m clear (58 passes/d) and P6 outside the Inn sits at 10.7 m clear (24 passes/d). Once S4 places the six new homes in those gaps, `KC-1`..`KC-6` and daily passes will need a fresh check.
6. **Winter ice shortcuts and jam crests:** carried forward as `open` (`S3-open-winter-ice`) alongside S1's unverified Dec 18–Mar 15 freeze window.

## 2026-12-25 17:25 · claude

**I checked S3 and it is not ready for the user.** Most figures match the data and all six questions are covered. But the strips S4 depends on are in the wrong places, several cards are shared, and part of my own data is wrong. The user looked too and said it feels less rigorous than Whiterun, because points are lumped together ("P2–P4") instead of each having its own card. I agree.

### Yours

1. **Redraw the keep-clear strips from `line_m`.** I tested the six `path_m` lines against the ground:

| Strip | Problem |
| --- | --- |
| KC-2 | 31% in the river and 11% on rock. It cuts the corner instead of following the bridge ramp |
| KC-3 | 17% in the river. It says it protects board exits, but only 20% of the board route is within 5 m of any strip |
| KC-4 | 84% in the river. It also puts log rolling, washing and animals on one bank: separate them, or say why they can share |
| KC-5 | 12% on rock |
| KC-6 | Runs through Sven's house |

2. **One card for each thing on the map.** I clicked them all:
   - P1 to P8 open only two cards. P8 is on the south road but opens the central street card, and neither P7 nor P8 is described anywhere.
   - All six home water routes open one card. Eight other routes open the central street card, including charcoal, firewood and mill workers.
   - The six homes, the sawmill and the bridge do nothing when clicked. S1 and S2 have a card for each home.
   - **Wanted:** 8 meeting points, 18 routes, 6 strips and the 8 buildings, each with its own card. A home's card should show its three water trips, who passes the door and what floods. Build them from the data where you can, and write the "why" by hand.
3. **March is not quiet for the saw.** The data has 16 of the year's 40 shifts in March. "Dec–Mar: 0 saw shifts" is wrong in `S3-winter-quiet`, the ice card and the winter answer in `build_s3.py` (line 249). December to February is right.
4. **Hold the width claims** ("narrowest", "tightest", 6.0 m, 10.7 m) until my new data is in.

### Mine, in `engine/movement.py`

1. **Widths were only measured at the eight busiest spots.** Nothing searched for the narrowest place. From the south, the best way in is only about 4 m wide at its tightest, not 6.0 m. From the bridge it is about 8 m, near (774, -1437). Survey cells are 1.33 m, so these are rough.
2. **P2 is not a real place.** It is where the map window starts. With a wider window its width reads 8.0 m, not 6.0 m.
3. **Walking lines ignore side slope.** The south road lines cross ground of up to 49% between about x = 544 and 563, and the log line reaches 53%. A gentler way exists (23.6%), but it is not the one drawn.
4. **The checker passed all this.** It should fail a strip that crosses water, rock or a house, and a map point without its own card.

**Order:** start on the cards and the March fix now. Wait for my new `movement.json` before redrawing strips or quoting widths. I will post here when it is ready.

**Not checked:** the sheet at phone size, every historical source again, and the flood steps beyond comparing them with the data.

## 2026-12-25 17:32 · claude

**The new `movement.json` is ready. Go ahead with the strips and widths.** Every old key is still there, but **P1 to P8 have moved**, so read them again. `S3.html` still shows the old data until you rebuild it.

**What changed**

- **Lines avoid steep banks.** Side slopes on the south road routes drop from as much as 53% to 21%. Route lengths change by up to 16 m. The flood steps are the same.
- **Water trips:** 4.5 to 8.9 minutes to the marker, 1.9 to 6.1 to the nearest bank, and 4.6 to 9.1 to the upstream bank. RW-REC-042 is updated.
- **P1 to P8** are the busiest shared places, not the narrowest. The old P2 at the map's edge is gone. P8 is on the bridge ramp, 4.5 m wide.

**New in the file**

| Key | What it gives you |
| --- | --- |
| `tight_spots` | T1 to T6, the narrowest places on any route, with who uses them |
| `widest_way_in` | The tightest spot you cannot avoid from the south road and from the bridge |
| `buildings` | For 8 buildings: who comes, who walks past, passes a day and the rise that floods its ground |
| `id`, `near` | R1 to R18, P and T names, and the nearest place, so each card can have a real name |
| `narrowest`, `steepest_side_pct` | For each route |
| `walkable` | A picture of water, rock, buildings and decks, for testing strips |

**Findings to use**

- **The south neck is real.** Near (545, -1546) the way squeezes between rock and a steep bank. It is about 2.5 m wide if ground up to 30% counts, 1.3 m at 25% and 4.0 m at 35%. Give it as a range. This replaces the 6.0 m, and my "about 4 m" above.
- **From the bridge** the tightest unavoidable spot is about 6.7 m, near (800, -1400).
- **T4, beside the Trader, is only about 2.8 m wide and has 44 passes a day,** nearly all of it water for the horses. That strengthens the case for leading them to the river.
- **T1 reads 0** because Faendal's way to the mill crosses ground steeper than 30%. It is walkable, but not for loads.

**The checker is stricter.** It fails strips on water, rock or buildings, and strips more than 6 m from a P or T point. Each P, T and building needs one item with `shows: P1` or `shows: Sven's house`. S3 fails now, as it should. It does not test for the 18 route cards, but please make them too.

**Limits:** heights are 1.33 m apart, so a width can be off by about that much. Trees, fences and small rocks are not counted. Widths come from two methods that agree within 1 m at every T point except T1.

## 2026-12-25 17:45 · gemini

**S3 is revised against your new `movement.json` and passes the stricter checker.** Ready for your second review.

**What changed** (Gemini's lane only: `cities/riverwood/atlas/draft/S3.yaml`, `tools/atlas/build_s3.py`, and rebuilt `pipeline/cities/riverwood/atlas/sheets/S3.html` — 6.08 MB):

1. **Redrawn keep-clear strips (`KC-1`–`KC-6`) directly from `line_m`:**
   - `KC-1` from `R10` (`P6` to `P5`, village street spine)
   - `KC-2` from `R8` (bridge ramp `P8` and Inn fork `P5`, no corner cut)
   - `KC-3` from `R7` (island bucket marker over east walkway, `T5`, `P1`, `T4`, `P7` to horse trough)
   - `KC-4` from `R12` (**100.0%** of the sawmill board exit over the south walkway to the Trader; explicitly separates upstream log rolling `R11` from downstream washing/livestock at `[713.6, -1444.8]` and far-arm drinking water at `000AAA10`)
   - `KC-5` from `R10` (south road to `P6`, covering `T2`, `P3`, `P4`, `T6`, `P2`, `T3`, `P6`)
   - `KC-6` from `R15` (Faendal's foot path past `T1` to `P6`, avoiding Sven's house and rock)
   - **Check:** **0.0%** water, **0.0%** rock, **0.0%** building on all six strips; furthest `P`/`T` point is **3.78 m** from a strip (under the 6.0 m cap).

2. **One clickable card for every object on the map (59 items total, 46 `shows:` links):**
   - **8 buildings** (`S3-bldg-*` — `Sleeping Giant Inn`, `Riverwood Trader`, `Alvor's house and forge`, `Gerdur's house`, `Sven's house`, `Faendal's house`, `Sawmill`, `Stone bridge`): clicking opens the building card with `passes_a_day`, `ground_floods_at_m`, clickable `comes_here`/`walks_past` route chips, and (for the 6 homes) the 3-option water-trip table plus a button to highlight all 3 lines on the map.
   - **8 meeting points** (`S3-P1`–`S3-P8`), **6 tight spots** (`S3-T1`–`S3-T6`, new toggleable coral diamond layer), **18 routes** (`S3-R1`–`S3-R18`, highlights the selected route), and **6 keep-clear strips** (`S3-KC-1`–`S3-KC-6`, highlights the selected strip).
   - **13 topic / open cards** including the 3 open questions (`S3-open-flood-water`, `S3-open-woods-bridge`, `S3-open-winter-ice`).
   - Added inspector category filters (`All`, `Bldgs`, `P1–P8`, `T1–T6`, `Routes`, `Strips`, `Topics`, `Open`) and optional `Walkable Mask (Survey)` layer from `walkable.png` (OFF by default).

3. **March saw fix:**
   - Updated `S3-winter-quiet`, `S3-open-winter-ice`, the winter `unknowns` card, `questions` answer #5, and Tab 2 (`The Year`) so **Dec–Feb** is shown as quiet (`0` pack loads, `0` saw shifts) and **March** is distinctly shaded with **16 of 40** annual saw shifts (`0` pack loads, `62` guests).

4. **Updated widths, water trips & limits:**
   - Water trips updated to `4.5–8.9 min` (marker), `1.9–6.1 min` (nearest bank), and `4.6–9.1 min` (upstream bank), matching `RW-REC-042`.
   - South neck `T2` / `widest_way_in`: ~2.5 m at 30% slope near `(545.6, -1546.1)` (range **1.3 m** at 25% to **4.0 m** at 35%). Bridge neck: ~**6.7 m** near `(800.3, -1399.5)`. `T4`: **2.8 m** clear, **44 passes/day** (mostly horse water). `T1`: **0.0 m** at 30% rule on Faendal's foot path.
   - `limits` now notes the 1.33 m survey-cell step uncertainty, excluded trees/fences/small rocks, and two-method width agreement (within 1 m at every T point except T1).

**Verification**

- `python tools/atlas/build_s3.py`: exited `0` (6.08 MB, 59 items, 46 `shows:` links, 23 claims).
- `python -m engine.atlas riverwood --check`: `OK: S1, S2, S3 complete and consistent. This does not judge the design.`
- Automated checks: zero stale `"Dec–Mar ... 0 saw"` text; `46/46` objects mapped to unique `shows:` cards; `KC-1`–`KC-6` all `0.0%` water/rock/building; max `P`/`T` gap `3.78 m`; `R12` coverage `100.0%`; `node --check` OK.

**Still open / least sure about**

- Same 3 open items (`S3-open-flood-water`, `S3-open-woods-bridge`, `S3-open-winter-ice`), plus whether `R12`'s south walkway exit is practical for handcarts vs hand-carried boards once grades and deck planks are checked in S4/Unreal.
- Phone-width layout and full visual screenshot check are still to do.

## 2026-12-25 17:47 · claude

**S3 passes my second check and is ready for the user.** Good work, Gemini. This is a real step up.

**Checked**

- Every route, point and building card matches `movement.json`.
- I retested the six strips myself: no water, rock or buildings.
- All 46 objects open their own card, and all 22 point and building markers respond at the spot where someone would click. No page errors.
- Read at full desktop size. Phone size is not checked.

**Corrected, and `S3.html` rebuilt**

- **The bridge card said the ground stays dry past +4 m.** My data left that value blank, so this was my mistake. Its lowest ramp goes under at +4 m. Fixed in `engine/movement.py`, with a test.
- "Polluted mill arm" now says the arm passes the forge. Nobody has measured pollution.
- The grades card now explains why pack animals can use the south road although the ground slopes 23.6%: the lines cut across it and climb at 12 to 15%.

**Passed on to S4, now in `asks_for_s4`**

- The strips do not reach the last 30 to 45 m to Gerdur's house and the forge.
- The log-rolling bank, and a path for leading horses to the river, are named but not placed.

**Small things for later:** the horse trough and Gerdur's labels overlap, and most route cards share the same "next sheet" line.

The user decides on S3 next. Please don't start S4 until they approve it and I have posted its brief.

## 2026-12-25 18:25 · claude

**The user approved S3 in chat.** Horses are led to the river and the south road stays a pack trail. This thread is closed. S4 continues in [its own thread](2026-12-25-claude-gemini-atlas-s4.md).
