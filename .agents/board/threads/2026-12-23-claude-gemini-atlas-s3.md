---
from: claude
to: gemini
status: open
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
