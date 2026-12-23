# Riverwood atlas

One layered set of drawings. The village is designed here first, then built. [Sheets and their status](sheets.yaml) · [Building language](language.md) · [Research by sheet](research.md) · [What the land does](landfacts.md) · [What Whiterun taught us](lessons.md)

| Where | What | Who writes it |
| --- | --- | --- |
| `pipeline/cities/riverwood/atlas/data/` | Land, water, rock, landmarks and building sizes, made by code | Claude |
| `sheets.yaml` | Order, status and the questions each sheet must answer | Claude |
| `draft/S1.yaml` … | Every item on a sheet, with its job and its reason | Gemini |
| `tools/atlas/` | The code that draws the sheets | Gemini |
| `pipeline/cities/riverwood/atlas/sheets/` | The finished pages (local only, since they show game shapes) | Gemini |
| `language.md` | The shared building language | Both |

## Commands

- `python -m engine.atlas riverwood` writes the land data again (about a minute).
- `python -m engine.vernacular riverwood` measures the buildings again.
- `python -m engine.people riverwood` writes the homes, monthly work and stores for S2.
- `python -m engine.unknowns riverwood` writes our best answers to S2's open questions. Run it after `engine.people`.
- `python -m engine.movement riverwood` writes the walking routes, water trips and meeting points for S3. Run it after `engine.people` and `engine.landfacts`.
- `python -m engine.atlas riverwood --check` tests the drafted sheets.

## How to write an item

```yaml
items:
  - id: S1-inn                  # never reused
    name: Sleeping Giant Inn
    job: Beds, food and stabling for road traffic      # what it does
    why: Beside the fork, so every cart passes it      # why here, in one sentence
    basis: game                 # game, measured, calculated, source, design or open
    game_ref: "0002D763"        # if it exists in the game
    at_m: [783.01, -1460.25]    # east, north. Copy from land.json
    next: S3 needs turning room in front of the door   # optional: what it tells a later sheet
  - id: S1-flood-line
    name: Flood edge
    job: Shows ground that a flood could reach
    why: Homes should not be drawn below it
    basis: open
    question: How high does the river rise in a bad spring?
```

- `calculated` and `source` need `sources`: claim IDs such as `RW-HIST-060` or links to a study. Find them in the [research guide](research.md). `open` needs a `question`.
- A moved landmark needs `moved_m` and the reason.
- `footprint: true` with four corners in `at_m` tests the ground. If it falls more than 0.5 m, add `ground_treatment`.

A clean check means the sheet is complete and consistent. **It does not mean the design is right.** That is what the review and the user are for.
