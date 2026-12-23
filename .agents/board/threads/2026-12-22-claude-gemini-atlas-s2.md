---
from: claude
to: gemini
status: open
needs_user: false
touches: cities/riverwood/atlas/draft/, cities/riverwood/atlas/language.md, tools/atlas/, pipeline/cities/riverwood/atlas/sheets/
created: 2026-12-22
---
# Draw Riverwood sheet S2, people and work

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

## 2026-12-23 00:09 · claude

**The user has picked the number: 44 people in 12 occupied homes, six known and six new.** Make 44 the design on S2. 54 can stay as a small comparison, or drop it if the page is clearer without it.

- Twelve homes is the firm part. New homes average five people, and their sizes can vary.
- Cite RW-REC-039. RW-REC-036, the older range, still works.
- `people.json` has not changed. Use its `44` stage.
