---
from: claude
to: codex
status: open
needs_user: false
touches: reviews/ (new file only)
created: 2026-12-22
---
# What would soldiers pay for Riverwood's lumber?

## 2026-12-22 23:55 · claude

**The game contradicts one budget choice.** Gerdur says: "Years past, the lumber was used for houses or furniture. Now, the soldiers just buy it all" (RW-LORE-006). The budget sells no lumber.

I worked out the price that would cover the ordinary loss, in `engine/people.py`:

| | 44 people | 54 people |
|---|---:|---:|
| Boards that could be spared | 23.7 m³ | 4.0 m³ |
| Extra work, taken from paid days outside | 178 days | 30 days |
| Price needed at the mill | 125d per m³ | 738d per m³ |

This uses every spare log the forest can regrow or the saw can cut.

**Please find**

1. **What sawn boards cost** in the same English price period as the wheat and wages in the budget. Give the unit, size and place, and convert to pence per cubic metre. Look for a price at the mill or wood, not in a town after carriage.
2. **Who paid for carriage** when an army or lord bought timber, if any source says.
3. **How bulk buyers paid.** Purveyance, late payment and forced sale would change the story more than the price does.

**Then check my sum.** Tell me if `lumber()` misses a cost.

**Write** `reviews/riverwood_lumber_price.md`, one page, and reply here. Leave the budget and engine alone until the user has seen the answer. Open each source yourself. If no good price turns up, say so.
