# Task 2 evidence (run r04, Session A, qwen3.5:9b-mlx)

Sources: `logs/calls.jsonl` (run_id `r04`, probe calls `r04p`), `results/transcripts/r04_<strategy>_A.jsonl`,
`results/probe_answers/r04_<strategy>_A.jsonl`, `db/recallbot.sqlite` (table `bookings`).
Superseded run: `r03` (full only) — open turns misused the fallback sentence and invented citations; prompt fixed, all three strategies re-run as `r04`.

## 2(a) NLU
Rules + regex (`src/nlu.py`), no LLM call. Held-out set `data/nlu_labelled.json` (30 utterances, none from the test conversation):
intent 28/30 = 93%, entities 14/14 = 100% (`results/nlu_accuracy.md`). Errors: N12 "frustrated" (regex `frustrat\b` cannot match inside the word), N25 a problem stated without a question (classed `inform`).

## 2(b) Tokens (from calls.jsonl, `results/task2_tokens_r04.md`, plot `results/plots/task2_input_tokens_r04.png`)

| strategy | chat calls | chat input | summary calls (extra) | total tokens incl. summary | mean chat input/call |
|---|---|---|---|---|---|
| full | 18 | 25,880 | 0 | 26,986 | 1,438 |
| trim (k=6) | 17 | 17,786 | 0 | 18,787 | 1,046 |
| summary (+last 2) | 18 | 17,489 | 23 (7,675 in / 4,065 out) | 30,448 | 972 |

`full` grows to ~2,450 input tokens by turn 25; `summary` has the smallest prompts but the highest total because of 23 extra summary calls. Turns 15-18 have no chat call (template NLG for slot filling). No strategy hit the 4,096 budget in Session A (max prompt estimate 2,196, no `cut_turns`). Ollama's `prompt_eval_count` is 1.07-1.10x our tiktoken estimate on every call, so logged counts are not reduced by prefix caching.

## 2(c) Probe accuracy — AUTO keyword check only, manual judging pending

| probe | full | trim | summary |
|---|---|---|---|
| S1 (after t19) | 1 | 0 | 1 |
| R1 | 1 | 0 | 0 |
| F1 | 1 | 1 | 1 |
| K1 | 1 | 1 | 1 |
| N2 | 1 | 1 | 1 |
| **auto total** | 5/5 | 3/5 | 4/5 |

Final numbers come from `python src/judge_probes.py finalize --run-id r04` after the `correct` column in `results/probe_review_r04.csv` is filled by hand.

### One failure per strategy, with the turn where information was lost or distorted
- **trim — R1 "Which team did I say I work in?"**: team stated at turn 2. With k=6 the prompt at turn *t* holds exchanges *t-6..t-1*, so turn 2 is last visible at turn 8 and lost from turn 9; the probe saw only turns 20-25 → "I don't know which team you work in." Same cause breaks the booking: Chennai (turn 3) was outside the window 9-14 at turn 15, so `location` was never filled; the bot asked for the tech bar at turns 15, 16, 18; `awaiting_confirmation` stayed False, so turn 19 "Yes, book it." was parsed as `smalltalk` and the open-turn LLM **falsely claimed a booking** — no `book_slot` call and no DB row for trim (NLG fault, recorded for 4b). S1 then guessed BLR-TB1 (no booking in state).
- **summary — R1**: the summary at turn 25 contains "Turn 2: ... Data Analytics", yet the answer was "I don't know" → **prompt fault**: the fact was in the prompt (second system message) but ignored under the recall instruction. Distortion in the summary itself: turn 9 asset tag recorded as `AST-CHN-00451` (a digit dropped — a code distorted, relevant to twist C), and turn 16 recorded "Repair booked Dec 2" before the user confirmed (turn 19).
- **full — no probe failed**; distortion in open turns: turn 21 reply calls the booking "Saturday, December 2nd" (2 Dec is a Wednesday, the state held `date=2026-12-02`); turn 10 invents "purchased in 2023" (no purchase date was ever given).

### First turn trim can no longer recall
k = 6: facts from turn *n* leave the prompt at turn *n+7*. The first fact turn is turn 2 (name, employee ID, team), so from **turn 9** trim can no longer recall turn 2. At the end of Session A (probe after turn 25) only turns 20-25 are visible, so every planted fact (turns 2-14) is gone.

### State follow-ups and clarification (resolved by the state tracker, not by history)
| turn | user | resolved from state | result |
|---|---|---|---|
| 17 | "Sometime after lunch." | `active_task=book_slot`, `slots.location=CHN-TB2`, entity `vague_time` | clarification: *"Sometime after lunch" could mean several times (CHN-TB2 is open 09:30-17:30 on weekdays). Which exact time should I book, for example 14:00, 15:00 or 16:00?* |
| 20 | "And for Saturday instead?" | `last_booking={ref TB-20261202-002, location CHN-TB2, date 2026-12-02}` → Saturday after 2 Dec = 2026-12-05 | `validate_booking` → "CHN-TB2 has no Saturday slots; Saturday slots exist only at BLR-TB1 (QUICK and REPAIR). Your booking TB-20261202-002 on 2026-12-02 stays as it is." |
| S1 (probe after 19) | "And what time does that place close?" | `last_booking.location=CHN-TB2` appended to the query | "CHN-TB2 closes at 17:30 on weekdays" [KB-SVC-002@2026#128-00] |

### Write only after confirmation (full, r04)
- t18: all slots filled → template summary + "Shall I book this? (yes/no)", state `awaiting_confirmation=True`, no write.
- t19: "Yes, book it." → intent `confirm_yes` (only possible while awaiting) → `db.book_slot()` → log line `call_type=tool, model=book_slot, turn=19` → row `TB-20261202-002` in `bookings`.
- `book_slot` appears exactly twice for r04 (full, summary), both at turn 19; trim never reached confirmation and has no booking row.
