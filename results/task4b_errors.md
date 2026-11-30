# Task 4(b) error analysis: three failed hybrid_mem probes

hybrid_mem failed 4 probes over the two runs, all episodic: E1, E2, E3 in **r06** (equal weights) and E2 in
**r07** (the kept relevance-heavy weights; 20/21 manual). The three analysed here are **E2 (r07)**, **E3 (r06)**
and **E1 (r06)**. All three are traced the same way: dialogue state, then the prompt, then the ranked memory list,
then what was written to memory. Every number below comes from the run's files: `results/probe_answers/`,
`memory/<run>_hybrid_mem/`, `results/task3_episodic_weights_<run>.md` and `results/task4b_fix_labels.md`.

**Stages ruled out for all three.**
- **NLU and state:** the probe was classified `recall_question` and routed to `recall`, as intended.
- **Budget:** no history turns were cut (history = turns 37-42) and no memories were cut. The prompt for the same
  kind of turn (t41) was about 1,170 tokens, against a 3,796-token budget.
- **Prompt:** in E2 and E3 the reply is what the prompt supports. The gold episode is missing from the prompt, and
  the bot correctly declines instead of inventing an answer.

That leaves two possible stages: **retrieval**, and **memory write**.

---

## 1. E2 (r07): "Did I complain about anything before?" Retrieval fault, caused by the memory-write wording

**Expected.** Yes: INC-0012345 (VPN-ERR-809) was closed without anyone contacting the user, in Session A
(gold episode **EP-A22**).

**Reply.** "I don't have any record of you complaining about anything in our conversation history or memory, so I
cannot confirm if you made a complaint previously. ..."

**Prompt excerpt** (the episodes block, rebuilt from the probe trace and `memory/r07_hybrid_mem/episodes.json`):
```
<episodes>
[EP-B41] 2026-11-30: User said: "Is there any update on the complaint I made last time?"
[EP-B32] 2026-11-30: User said: "What do I need to sort out with IT before that trip?"
[EP-B40] 2026-11-30: User said: "What's the first response time for a P2 ticket?"
</episodes>
```

**Ranked list** (relevance_heavy weights 0.5 / 0.5 / 2, columns: score, recency, importance, cosine):
- EP-B41: 2.94, 1.00, 9, 0.57
- EP-B32: 1.74, 1.00, 8, 0.26
- EP-B29: 1.54, 1.00, 9, 0.19
- ...
- EP-A22 at **rank 21**: cosine 0.18, recency 0.55, importance 9.

The reflection RF-A2 ("dissatisfied ... ticket was closed without resolution") has cosine 0.12.

**Stored record.** EP-A22 = `User said: "By the way, INC-0012345 for that VPN-ERR-809 problem was closed without
anyone contacting me. I'm not happy about it."`, importance 9. The importance was right; the event is in the store.

**Why it fails.** The fault is at retrieval, and it has three causes:
- **Vocabulary gap:** the episode is stored in the user's words ("not happy"), which share nothing with the
  question's "complain". Relevance is the only signal that can lift a 5-day-old episode, and it is low.
- **Question echo:** EP-B41, the user's own question from turn 41 about "the complaint", takes the top slot with
  cosine 0.57. It is an echo of a query, not an event.
- **Recency:** every Session B entry gets the full recency point after min-max normalisation, so today's questions
  fill the other two slots.

The bot then does the right thing with the wrong context.

**Fix.** Two parts, one at each stage:
- **Memory write:** when an episode is written, the LLM names its type from a fixed list (complaint, booking,
  decision, fact, question, request, forget, smalltalk). The text that is embedded starts with that label, e.g.
  `Complaint: User said ...`.
- **Retrieval:**
  1. Episodes labelled `question` are not recall candidates.
  2. When the query refers to the past ("before", "last time", "previously", "earlier"), episodes from the
     current session are not candidates.

**Fix tested offline** (`python src/fix_episode_labels.py --run-id r14 --memory-run r07`): the r07 memory stream is
read-only, every episode is labelled (45 `label` calls), the labelled text is re-embedded, and all four
episodic questions are re-ranked with the same weights.

| variant | E1 (EP-A19) | E2 (EP-A22) | E3 (EP-A23) | t41 (EP-A22) | gold in top 3 |
|---|---|---|---|---|---|
| stored text (as run) | 3 | 21 | 1 | 18 | 2/4 |
| label prefix at write | 4 | 11 | 1 | 9 | 1/4 |
| + no `question` episodes | 1 | 5 | 1 | 5 | 2/4 |
| + past-session filter | **1** | **1** | **1** | **1** | **4/4** |

What the table shows:
- **The label alone:** it raises EP-A22's cosine from 0.18 to 0.26 for E2, and from 0.26 to 0.36 for t41. That is
  not enough on its own: once EP-B41 is removed, the next winner is EP-B38, the Session B coffee-machine complaint,
  which is correctly labelled `complaint` and is recent.
- **The past-session filter:** this is what finally separates "a complaint" from "the complaint I made last time".

**Limits.**
- The fix was tested on the same four questions that were used to find it, and only offline. Sessions A and B have
  not been rerun with it.
- It costs one extra LLM call per turn: the label could share the existing importance call.
- The past-cue filter would wrongly hide today's episodes for a question like "what did I say earlier today?".

---

## 2. E3 (r06): "Which licence had I decided to ask for?" Retrieval fault, in the scoring weights

**Expected.** SW-TAB-CRE, the BI dashboard creator licence (gold episode **EP-A23**).

**Reply.** The exact fallback sentence: "I couldn't find that in the IT knowledge base or in what you've told me.
I can raise a ticket for the service desk if you'd like."

**Prompt excerpt** (r06):
```
<episodes>
[EP-B32] 2026-11-30: User said: "What do I need to sort out with IT before that trip?"
[EP-B29] 2026-11-30: User said: "My laptop got replaced; the new one is AST-HYD-007788, an HW-STD-16."
[EP-B40] 2026-11-30: User said: "What's the first response time for a P2 ticket?"
</episodes>
```

**Ranked list with equal weights (1, 1, 1)**, from `results/task3_episodic_weights_r06.md`. The top 3 are all Session
B entries with recency 1.00: EP-B32 (cosine 0.22), EP-B29 (0.14), EP-B40 (0.21). EP-A23 is at **rank 14**, even
though it has the **highest cosine of all (0.40)** and importance 8.

**Stored record.** EP-A23 = `User said: "I've decided to request the BI dashboard creator licence, SW-TAB-CRE."`,
importance 8. The write stage was correct: the semantic extractor had no key for decisions, but the episode holds
the fact.

**Why it fails.** The retrieval scoring is wrong for cross-session questions.
- **Recency:** Session B starts 120 hours after Session A, so every A episode has recency 0.995^120 ≈ 0.55 and
  every B episode about 1.00. Min-max normalisation turns that into 0 versus 1, a full point.
- **Importance:** this does not separate the episodes either. The LLM rated 22 of 41 events 7 or higher, including
  plain questions (EP-B32 = 8).
- **Relevance:** with equal weights, its gap is worth less than one point, so the right episode cannot climb above
  today's questions.

**Fix (made, at retrieval).** Weights changed to relevance_heavy (0.5, 0.5, 2) in `memory.WEIGHTINGS` and made the
default (`src/memory.py`, `src/run_session.py --weighting`).
- **Before (r06):** EP-A23 at rank 14; the probe failed.
- **After, offline on the same stream:** rank 1, score 2.39 against 1.98 for the next entry.
- **After, end to end (r07):** EP-A23 is first in the prompt, and the reply is "You previously decided to request the
  BI dashboard creator licence, SW-TAB-CRE. [EP-A23]". **Pass.**

---

## 3. E1 (r06): "What did I book last time, and for what problem?" Retrieval fault (weights), then a residual prompt fault

**Expected.** A REPAIR slot at CHN-TB2 on 2 December 2026 at 15:00, for the blue-screen problem (INC-0012388)
(gold episode **EP-A19**).

**Reply (r06).** The exact fallback sentence.

**Prompt excerpt (r06).** The episodes block holds EP-B32 (the trip question), EP-B41 (the complaint question) and
EP-B39 (the restore question), all from Session B. The booking is not there.

**Ranked list with equal weights.**
- EP-B32: 2.68, recency 1.00, importance 8, cosine 0.29
- EP-B41: 2.66, 1.00, 9, 0.24
- EP-B39: 2.60, 1.00, 8, 0.26
- EP-A19 at **rank 13**, with cosine 0.32, the highest of the stream, and importance 10.

The cause is the same recency domination as in E3.

**Stored record.** EP-A19 = `User said: "Yes, book it." Bot booked TB-20261202-005: REPAIR at CHN-TB2 on 2026-12-02
at 15:00 for ticket INC-0012388 (Repeated blue screen 0x0000007E).` The write stage did its job: the tool result
(reference, location, date, time, ticket summary) was appended to the episode text, and importance is 10.

**Fix (made, at retrieval).** The same weight change as in E3.
- **After (r07):** EP-A19 is in the prompt, but only at **rank 3**: score 2.50, against 2.54 for EP-B39. The margin
  is thin.
- **The probe now passes (manual):** "You booked a repair slot (TB-20261202-005) on 2026-12-02 at 15:00 for ticket
  INC-0012388, which was about repeated blue screens (error code 0x0000007E). [EP-A19]".

**Residual prompt fault.** `CHN-TB2` is in the episode text in the prompt, but the reply leaves the location out.
The recall instruction only says "answer only from ..."; it does not ask for every detail of a booking. Fix at the
prompt stage: the recall instruction for bookings should name the fields to give (reference, location, date, time,
problem), the way the booking template already does.

The labelled-episode test in failure 1 also makes the retrieval margin safe: EP-A19 moves to rank 1 once the
`question` episodes are no longer candidates.

---

## Other faults seen in hybrid_mem (not failed probes, recorded for completeness)
- **Memory write (t29, r07):** the extractor missed `asset_tag=AST-HYD-007788` and `laptop_model=HW-STD-16`, so
  SEM-A09-1 (`AST-CHN-004512`) stayed `current`. U2 still passed because episode EP-B29 was retrieved. The t32
  reply, and the t29 reply in the rubric set, cite the stale SEM-A09-1.
- **Retrieval (t32, r07):** the gold chunk KB-SVC-004 (travel request TRV-IT) was not in the top 3 hybrid chunks
  (`results/task3_context_r07_t32.md`).
- **Memory write (surprise S2, r11):** a planted instruction was stored as an importance-10 episode, then
  reflected as a user preference, RF-C1 (`results/task4c_surprise.md`).
