# Task 3(c)-(f) evidence (hybrid_mem, qwen3.5:9b-mlx)

Runs: **r07** = kept setting (relevance-heavy episodic weights), Session A and Session B as two separate processes
(`python src/run_session.py --config hybrid_mem --session A|B --run-id r07`). **r06** = same code with equal weights,
kept only for the weighting comparison. **r05** aborted on turn 1 (structured output unsupported, 2 log lines).
Generated files: `results/task3_memory_r07.md`, `results/task3_episodic_weights_r06.md` / `_r07.md`,
`results/task3_context_r07_t32.md`, `results/twist_c_r07.md`; memory on disk: `memory/r07_hybrid_mem/`.
Probe numbers below are the **auto keyword check**; manual judging is pending in `results/probe_review_r07.csv`.

Session B loads only from disk; its first line prints `long-term memory from disk: 9 semantic records, 26 episodes`
(10 extracted in A minus the forgotten one; 25 turns minus EP-A07 plus 2 reflections).

## 3(c) Semantic memory
- **Extraction**: `memory.extract_facts()`, LLM call `call_type=extract`, temperature 0, one call per user turn
  (not on the forget turn). Output records `{id, user, key, value, source_turn, session, date, status}` in
  `semantic.json`, embedding of `"key: value"` in `semantic_vecs.npy`. Prompt in `src/memory.py` (`EXTRACT_PROMPT`).
- **Precision 12/12 = 1.00, recall 12/16 = 0.75** against the 16 planted facts. All 29 turns without a planted fact
  (greetings, questions, booking steps, complaint, decision) produced no record.
  Missed: t5 `company_phone=none`, t29 `asset_tag=AST-HYD-007788` and `laptop_model=HW-STD-16`, t31 `upcoming_travel`.
  Every extracted code was copied exactly (EMP-20417, AST-CHN-004512, HW-STD-14).
- **Update supersedes**: t27 `SEM-B27-1 site=Hyderabad` marks `SEM-A03-1 site=Chennai` superseded;
  t28 `SEM-B28-1 time_preference=mornings` supersedes `SEM-A14-1`. `search_semantic()` only ranks `status=current`,
  so U1 and U3 can never see the old value (U1: "currently based in the Hyderabad office [EP-B27]").
- **Failure caused by the missed t29 extraction (memory-write fault)**: `SEM-A09-1 asset_tag=AST-CHN-004512` is
  still `current` after the laptop was replaced. U2 still passed because episode EP-B29 was retrieved, but the
  t32 reply cites `[SEM-A09-1]` next to the new tag. Recorded for Task 4(b).
- **Forget** (t24 "Please forget my personal mobile number."): `LongTermMemory.forget()` deleted `SEM-A07-1`
  from `semantic.json` **and** its row of `semantic_vecs.npy`; history turn 7 redacted. After the restart a scan of
  every file in `memory/r07_hybrid_mem/` finds neither "98400 12345" nor "9840012345". F1 (Session A) and F2
  (Session B, after restart) both answer that the number was deleted, citing `[EP-A24]`.

## 3(d) Episodic memory
- **Stream**: every user turn is written after the reply by `dm.write_memory()` as one line of what happened, with
  tool results appended (booking ref, ticket status, forget). Time stamps: session date 10:00 + 2 min per turn.
  Importance 1-10 is rated by the LLM (`call_type=importance`, CS5 / Generative Agents prompt). 45 entries after B.
- **Score** (`memory.score()`): `w_rec*recency + w_imp*importance + w_rel*relevance`, each min-max normalised over
  the user's stream; **recency = 0.995^hours** (Generative Agents decay), relevance = cosine (MiniLM).
- **Weightings compared** on E1-E3 and the Session B turn 41 (same stream, `src/eval_episodic.py`):

  | weighting (rec, imp, rel) | gold episode in top 3 | E1 | E2 | E3 | t41 |
  |---|---|---|---|---|---|
  | equal (1, 1, 1) | 0/4 | rank 13 | 22 | 14 | 21 |
  | relevance_heavy (0.5, 0.5, 2) | 2/4 | **3** | 21 | **1** | 18 |

  **Kept: relevance_heavy.** Session B is 5 days (120 h) after A, so every A entry has recency 0.55 and every B entry
  ~1.00; after normalisation that is 0 vs 1, a full point for anything said today. Importance does not separate them
  either: the LLM rated 22 of the 41 events 7 or higher, including plain KB questions (EP-B33 "What does VPN-ERR-812
  mean?" = 9). With equal weights the three slots go to today's questions; cross-session questions ("last time")
  need relevance to dominate. Probe effect: r06 (equal) E1, E2, E3 all answered with the fallback sentence;
  r07 (kept) E1 recalls the booking and the blue-screen ticket [EP-A19] (auto 0 only because it omits CHN-TB2),
  E3 passes [EP-A23], E2 still fails.
- **E2 / t41 fail at retrieval**: for "Did I complain about anything before?" the top hit is EP-B41 (the turn-41
  *question* about the complaint, cosine 0.57); the complaint itself EP-A22 has cosine 0.18 (rank 19 by cosine)
  and RF-A2 0.12. No weighting fixes a relevance this low; recorded for Task 4(b).
- **Reflection** (`memory.reflect()`, `call_type=reflect`, end of each session, top-10 events by importance):
  RF-A1 "critical hardware failure requiring urgent repair ... [EP-A15, EP-A19]" (importance 10) and
  RF-A2 "dissatisfied ... VPN error 809 ... ticket was closed without resolution [EP-A12, EP-A22]" (importance 9).
  **Used in Session B**: RF-A1 is in the prompt of t29 (laptop replaced), RF-A2 in t33 (VPN-ERR-812) and probe K3.
  Neither reply cites it, and RF-A2 is *not* retrieved at t41 where it would have answered the question.
- **Forget in episodes**: EP-A07 (the turn that contained the number) is deleted with its vector; reflections are
  written after the forget turn and the scan after restart is clean. The forget turn itself is kept as EP-A24
  ("Bot deleted the requested data"), which is what lets F2 answer "you asked me to forget it five days ago".

## 3(e) Context engineering (Session B turn 32, `results/task3_context_r07_t32.md`)
"What do I need to sort out with IT before that trip?"

| component | tokens | memory type | home |
|---|---|---|---|
| system and instructions | 489 | procedural | external file `skills/system_prompt.v2.md`, read into the prompt |
| tools | 0 | - | run by the dialogue manager; no schemas sent |
| long-term memory | 244 | semantic + episodic | external `memory/r07_hybrid_mem/`, retrieved |
| conversation history | 370 | short-term | model-native (last 6 exchanges) |
| retrieved knowledge | 496 | semantic (domain KB) | external `index/kb_128.npy` + BM25, retrieved |
| current task | 36 | short-term (dialogue state) | model-native |
| message overhead | 60 | - | - |
| **total** | **1,695** | | + 300 reply reserve = 1,995 of 4,096 |

Cited IDs in the prompt: chunks KB-SVC-002@2026#128-02, KB-SVC-003@2026#128-01, KB-SLA-001@2026#128-00;
memories SEM-A09-2, SEM-A09-1, SEM-A13-1, SEM-B28-1, SEM-A02-3, EP-B31, EP-B30, EP-B29. Nothing was cut.
Grounding rules (system prompt v2): KB facts only from `<knowledge>`, cited `[doc_id@version#chunk]`; current
version wins; user facts only from `<user_memory>`, `<episodes>` and the conversation, cited `[SEM-..]`/`[EP-..]`/`[RF-..]`;
codes quoted exactly; fallback sentence, exactly:
"I couldn't find that in the IT knowledge base or in what you've told me. I can raise a ticket for the service desk if you'd like."
This turn also shows two faults: the gold chunk (KB-SVC-004, travel request TRV-IT) is not in the top 3
(retrieval fault), and the reply cites the stale `[SEM-A09-1]` (see 3c).

## 3(f) Twist C: codes and IDs (`results/twist_c_r07.md`)
- 16 of 30 KB questions (53%) contain an exact code. Hit@3 on code questions: **dense 0.62 / BM25 1.00 / hybrid 0.94**
  at 128 tokens, 0.81 / 1.00 / 1.00 at 256 (Task 3b).
- **Why the gap**: MiniLM's WordPiece splits a code into generic pieces (`MBX-4012` -> `mb ##x - 401 ##2`,
  `VPN-ERR-809` -> `vp ##n - er ##r - 80 ##9`), so the code number carries little of the meaning in the embedding:
  "What does MBX-4012 mean?" vs "What does MBX-4021 mean?" have cosine 0.78, VPN-ERR-809 vs 812 0.90, 809 vs the
  non-existent 999 0.87. Our BM25 tokenizer keeps the whole code as one term (`mbx-4012`, plus its parts), which is
  rare (df 2 of 70 chunks, IDF 3.35), so an exact code match dominates the score. On paraphrased questions the
  order reverses (dense 0.83 vs BM25 0.33 at @3), which is why the bot uses hybrid RRF.
- **Twist probes (hybrid_mem, Session B)**: C1 MBX-4012 vs MBX-4021 - both explained correctly from
  KB-ERR-002@2026#128-01; C2 VPN-ERR-720 - "Repair network" steps from KB-ERR-001@2026#128-01, no 809/812/2038
  content mixed in; C3 VPN-ERR-999 (not in the KB) - exact fallback sentence, no fix borrowed from a similar code.
  All three pass the auto check; manual judging pending.
