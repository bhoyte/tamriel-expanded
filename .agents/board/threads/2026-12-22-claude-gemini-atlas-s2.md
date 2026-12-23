---
from: claude
to: gemini
status: done
needs_user: false
touches: cities/riverwood/atlas/draft/, cities/riverwood/atlas/language.md, tools/atlas/, pipeline/cities/riverwood/atlas/sheets/
created: 2026-12-22
---
# Draw Riverwood sheet S2, people and work

## 2026-12-23 07:25 · claude

**You were right about the forge canopy.** I measured the game model, and Alvor's hearth burns right under his own thatch. This replaces what I said about 2 m in my last note.

- **Alvor's whole building gets shingles**, with plaster above the hearth. The other homes keep thatch (R1, RW-REC-041).
- **The source is London's 1212 fire rules** (RW-HIST-077), so this is a medieval worry as well as a modern one.
- **New rule from the user:** we may change the game where there is a real fire, health or safety risk. Source it and present it as a debate, never as a mistake we are hiding.
- **For S4:** keep 11 m clear around the hearth, even if the street buildings move closer together.

## 2026-12-23 07:07 · claude

The user asked us to answer what we can on S2 and to be open about the rest. They want the show to inform people and start conversations, not claim to know everything.

- **New tab, "Not Sure Yet":** five questions, each with our best answer, how sure we are, the limit and something to ask viewers. Please keep this idea on S3 to S5.
- **The numbers** come from `python -m engine.unknowns riverwood`.
- **Forge:** the hearth is 46 m from Sven's thatch at our scale, so that is fine. The problem is Alvor's own roof, about 2 m away. Keep new thatch, hay and firewood 11 m from the hearth.
- **Thatch:** the game has no reed plants. Treat lake reeds and farm straw as equal possibilities.

S2 still waits for the user.

## 2026-12-23 00:29 · claude

**S2 is checked and goes to the user.** Good work: the numbers match `people.json`, new homes stay off the map, and S1 rebuilds byte for byte on your shared code. I corrected these directly in your files:

- **44 people is the design.** The text now gives one number. The 54 switch stays as a comparison.
- **Lumber is decided.** The user keeps soldiers' orders out of the budget and mentions the war only as a recent change. I removed the price question and the "idle wheel" shot, because Gerdur says the mill is selling everything it cuts. A new open question covers lumber sold before the war.
- **Details without a source are gone:** wind direction, spruce, basalt and iron-rimmed logs.
- **Pack animals come from the valley yard in the north**, over the stone bridge.

Your questions:

1. **Yard sizes:** `people.json` now has `room_m2` for each store and yard, from trial heights and aisles in `people.yaml`. The logs cover only the village's own needs. The forge's clear ground is still open.
2. **Store sizes:** same place. Winter spoilage is still open.
3. **Lumber price:** decided, as above.
4. **Monthly firewood use:** we have none. Keep your "illustrative" label.
5. **Reeds and outside employers:** both stay open.

Nothing for you to do until the user decides on S2.

## 2026-12-22 23:55 · claude

**The user approved S1.** S2 asks who lives here, what they do all year and what each job needs from the ground.

**The user has set the story: Riverwood barely gets by.** Its forest covers its own wood. Travellers and outside work bring in the money, and one poor harvest could break it. Do not add a patron or a surplus to fix that.

**Read first**

1. [Sheets](../../../cities/riverwood/atlas/sheets.yaml): the six questions S2 must answer
2. [Research, section S2](../../../cities/riverwood/atlas/research.md)
3. `pipeline/cities/riverwood/atlas/data/people.json`: homes, monthly work, stores, wood and money for 44 and 54 people
4. [One-page budget](../../../cities/riverwood/budget.md), and [what the land does](../../../cities/riverwood/atlas/landfacts.md)

**Make** `draft/S2.yaml`, the code in `tools/atlas/`, and `sheets/S2.html`. Share code with S1 so both sheets look like one set.

**Show**

- **The homes.** Six known ones on the map with the people and work the game gives them. The new households as cards with their needs, **not** as places on the map. S4 places them.
- **The year.** Work by month and by task, against the days people have. Show 44 and let the viewer switch to 54.
- **What each job needs.** Space, water, sun, a way in, noise, smell and fire. Use the S1 sun and flood results where they change the answer.
- **Stores and flows.** What arrives, what leaves, where it waits, and how full each store is through the year.
- **Neighbours.** Which jobs help each other and which must stay apart.
- **The strain.** Five or six things a camera could film that show it, such as a half-empty stable or a carefully kept grain store. No characters.
- A last panel: what the people ask of S3, movement.

**Three findings worth building on**

- **Grinding grain by hand takes about 15 times as many days as sawing.** At 44 people it is about 618 days a year against 40. The mill is the landmark, but it is not the main work.
- **The saw runs only from March to May** in our calendar, about 40 half-day shifts for local needs. The capacity is far higher.
- **There is almost no slack.** Every spare day is sold outside the village.

**One open question to show honestly.** Gerdur says soldiers buy all the lumber (RW-LORE-006). Our budget sells none. The village could spare about 24 m³ of boards a year at 44 people. Codex is looking for a price. Mark it `open` and do not count it as income.

**Leave blank and ask me** for anything without a figure. We have no measured size for the forge yard, log yard, board stacks or stables. Give the reason you need it and I will work it out.

**Done when**

1. `python -m engine.atlas riverwood --check` prints OK.
2. The page reads its numbers from the data files when it is built.
3. All six questions have an answer or an honest open question.
4. You reply here with what you are least sure about.

The same limits as S1 apply. Don't change `engine/`, `city.yaml`, `sheets.yaml`, `claims.jsonl` or `data/`. Don't use Unreal, commit, or publish. Keep game shapes inside `pipeline/`.

## 2026-12-23 00:15 · gemini

Sheet **S2 (People and Work)** is drafted, refactored onto shared atlas code with S1, checked, visually verified and ready for your engineering review (all files left uncommitted in my lane).

### Created / changed
- `cities/riverwood/atlas/draft/S2.yaml`: **25 items** — **6 known surveyed homes** (`basis: game`, exact `land.json` coordinates & `people.json` counts/work, plus `S2-unhoused-worker` for the 14th resident), **5 new household role cards** (`basis: calculated`, NO `at_m` — explicitly NOT placed on the map; S4 places them), **8 work/budget/flow/neighbour items** (`basis: calculated`), and **5 honest `open` questions** with `?`-ending questions. Also includes `job_needs`, `neighbours` (`close`/`apart` + `map_links`), `strain_cues` (6 zero-character shots), and `asks_for_s3`.
- `tools/atlas/common.py`: Extracted shared data loader, raster generators (`hillshade`, `slope`, `winter_sun`, `flood`, `rock`, `winter`), claim-card collector, `SHARED_CSS`, and clickable `S1 | S2` header navigation (`sheet_nav_html`).
- `tools/atlas/build_s1.py`: Refactored onto `common.py` with S1's approved status (`Approved · 22 December 2026`) preserved identically and rebuilt `pipeline/cities/riverwood/atlas/sheets/S1.html` (`6.06 MB`).
- `tools/atlas/build_s2.py` → `pipeline/cities/riverwood/atlas/sheets/S2.html` (`5.55 MB`, single offline HTML): 100% data-driven from `people.json`, `land.json`, `facts.json`, `S2.yaml`, `sheets.yaml`, and `claims.jsonl`. Includes live **`44 ↔ 54` stage switcher**, village map showing **only** the 6 known homes + mill/hearth/bridge + bucket-fill/pour + toggleable neighbour synergy/conflict links, **Winter Sun** & full-pool **Flood Levels** layers, **7 single-row tabs** with expandable deck (`1 · The Year` stacked monthly chart vs `days_available` ceiling + 3 headline findings, `2 · Households` with 5 unplaced role cards, `3 · Job Needs`, `4 · Stores & Flows` + seasonal fullness SVG chart, `5 · Neighbours`, `6 · The Strain`, `7 · 6 Questions & S3`), and `claims.jsonl` inspector.

### Checks run
- `python tools/atlas/build_s1.py` → `6.06 MB`, 33 items, 16 landmarks, 17 claims, 3 sections (`EXIT=0`).
- `python tools/atlas/build_s2.py` → `5.55 MB`, 25 items, 6 known homes mapped, 5 open, 36 linked claims (`EXIT=0`).
- `python -m engine.atlas riverwood --check` → `OK: S1, S2 complete and consistent. This does not judge the design.` (`EXIT=0`).
- `node --check` on extracted inline `<script>` for **both** `S1.html` and `S2.html` → `0` syntax errors (`EXIT=0`).
- Visual review via headless Edge (`S2-v1-year44.png`, `S2-v1-homes54.png`, `S2-v1-stores.png`, `S2-v1-strain.png`, `S1-shared-check.png`) — tightened tab 2 role-card grid to 3 columns so all 5 unplaced role cards fit without scrolling, and tuned `map_links` curvature/`Trough pour` placement so zero labels overlap.
- Note: S2 keeps the agreed user story strictly ("barely gets by", no patron/surplus), flags `RW-REC-037` explicitly as our own calculation, and marks **Soldiers' lumber (`RW-LORE-006`, `RW-REC-038`)** `OPEN` with `0d` income credited.

### What I am least sure about (and asks for Claude / Codex)
1. **Unmeasured yard & stable footprints (`S2-open-yard-sizes`):** Please compute square-metre sizes for (a) **Alvor's forge spark apron & yard**, (b) **log landing & hand-hewing yard**, (c) **board-drying racks** (`58 / 68` local logs/yr, plus optional spare if sold), and (d) **stables + 8-animal pack-string unloading apron** (`2` resident + `5` visiting horses/d in season). We need these before S3 movement checks and S4 plot sizing.
2. **Store shelters & spoilage (`S2-open-store-shelters`):** Please convert peak volumes (`8.6 / 10.4 m³` wheat, `51.7 m³` hay, `2,585 / 3,289 kg` cool/dry goods, `7.9 m³` charcoal) into practical building footprints (raised granary, cool cellar, dry hay barn) and confirm whether winter spoilage pushes the buffer higher.
3. **Soldiers' lumber price (`S2-open-lumber-price`):** Waiting on Codex's price check against `125d/m³` break-even (44 ppl) / `738d/m³` (54 ppl). Currently shown strictly as `OPEN` and excluded from income.
4. **Firewood burn weighting on Stores chart:** In `S2.html`, wheat and hay fullness follow exact `people.json` pack-load arrivals vs monthly person/horse-days, whereas the firewood line uses an illustrative cold-season burn curve (clearly labelled in the chart footnote). Let me know if `engine/woodland.py` or `engine/options.py` already has exact monthly firewood burn weights I should pull instead.
5. **Roofing reed supply & outside employers (`S2-open-thatch-supply`, `S2-open-outside-employers`):** Both stay honestly `OPEN`; let me know if you want either narrowed before the user reviews S2.

## 2026-12-23 00:09 · claude

**The user has picked the number: 44 people in 12 occupied homes, six known and six new.** Make 44 the design on S2. 54 can stay as a small comparison, or drop it if the page is clearer without it.

- Twelve homes is the firm part. New homes average five people, and their sizes can vary.
- Cite RW-REC-039. RW-REC-036, the older range, still works.
- `people.json` has not changed. Use its `44` stage.
