# Task skill: book_slot — v1 (procedural memory)

Books a tech-bar slot (KB-SVC-002). Tools: `get_ticket(ticket_id)` (read), `book_slot(...)` (write, confirmation required).

## Slots
| Slot | Required | Valid values |
|---|---|---|
| location | yes | BLR-TB1, CHN-TB2, HYD-TB3 (DESK only BLR, P1/P2 or adjustment) |
| date | yes | today .. today+14 days; Saturday only at BLR-TB1 |
| time | yes | inside location hours, >= 2 h from now |
| slot_type | yes | REPAIR, HANDOVER, SETUP, QUICK (Saturday: QUICK, REPAIR only) |
| ticket_id | optional | INC-NNNNNNN or REQ-NNNNNNN; verified with get_ticket |

## Steps
1. Fill slots from the current turn, the dialogue state, then semantic memory (e.g. user's home site).
2. Ask for the first missing required slot, one at a time.
3. If a value is ambiguous ("tomorrow morning", "Chennai or Hyderabad"), ask a clarification question.
4. Validate against the rules above; if invalid, explain the rule and ask again.
5. If ticket_id is given, call get_ticket and check it belongs to the user.
6. Show the summary and ask "Shall I book this? (yes/no)". Set state.awaiting_confirmation = true.
7. Only on an explicit yes: call book_slot, return the reference TB-YYYYMMDD-NNN, write an episode (importance high).
8. On no: keep the slots, ask what to change.
