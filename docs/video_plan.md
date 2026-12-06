# Task 6(a) video plan (at most 5 minutes, own voice, screen recording)

Only the first 5 minutes are marked. The rubric gives full marks when all seven items are shown, with a clear
explanation of my own RRF or episodic scoring code. The notes below are prompts for speaking, not a script to
read out.

## Before recording
- Start Ollama. Open a terminal in the repo with the venv active, and open an editor with `src/rrf.py`,
  `src/retriever.py` and `src/memory.py`.
- Start the Ollama server (the app, or `ollama serve`) and warm the model up with `ollama run qwen3.5:9b-mlx "hi"`
  so the first turn on camera is not slow.
- Record a **fresh demo run, r18**, so the video shows the bot working live. Each session takes a few minutes, so
  record it and cut the waiting:
  ```bash
  python src/run_session.py --config hybrid_mem --session A --run-id r18 --episode-labels
  python src/run_session.py --config hybrid_mem --session B --run-id r18 --episode-labels
  ```
  The calls are logged under r18 (probe calls under r18p). Do not reuse r17: Session A starts from an empty memory
  folder, so rerunning r17 would wipe `memory/r17_hybrid_mem/` and add a second r17 run to the log and the bookings
  table.
- **r18 runs with the Task 4(b) fix switched on** (`--episode-labels`): each episode gets a type label from the LLM
  (`call_type=label`) and is embedded as "Complaint: User said ...", question episodes are not recall candidates,
  and a question that says "before" or "last time" only looks at earlier sessions. This is the fix tested offline in
  r14; every run before r18 is without it, so all reported results are unchanged.
- r17 is the run without the fix, done on 2026-12-01: booking TB-20261202-007; Session B loaded 9 semantic records
  and 26 episodes; `98400` appears in no memory file; **E2 failed**, as in r07.
- A rehearsal of the r18 commands in a scratch copy of the repo (not in `logs/calls.jsonl`) gave: 9 semantic
  records and 26 episodes after the restart, R2 and E3 correct, F2 correct and no `98400` on disk, **E2 passed**
  ("Yes, you complained that ticket INC-0012345 ... was closed without anyone contacting you [EP-A22]"). E1 still
  missed the location. The model's wording can change between runs, so check r18's own output before recording
  the voice-over. r17 and r18 are demo runs only: their probes were not judged and are not in
  `results/probe_results.csv`.

## Shot list (about 4:40 in all)

| # | time | brief item | what to show | what to say |
|---|---|---|---|---|
| 0 | 0:00-0:15 | intro | the README header | V16 IT helpdesk, twist C (codes and IDs), qwen3.5 9B on Ollama, MiniLM, k=6 window, hybrid_mem config |
| 1 | 0:15-1:00 | **Session A with a confirmed booking** | console lines t15-t19 of Session A | slot filling for location, date, time and ticket; "after lunch" makes the bot ask a clarifying question (t17); summary and confirmation request (t18); after "Yes, book it" the booking is written to the DB with a new TB reference (t19; it was TB-20261202-005 in r07 and TB-20261202-007 in r17); then show the row with `sqlite3 db/recallbot.sqlite "select * from bookings where run_id='r18'"` |
| 2 | 1:00-1:20 | **process restart** | Session A ends with its reflections (RF-A1/A2); the process exits; start Session B with a new command | Nothing is carried over in Python; Session B's first line reads "long-term memory from disk: N semantic records, M episodes" |
| 3 | 1:20-2:00 | **Session B recalls a semantic fact and an episode from A** | probe lines R2 (employee ID, cites SEM-A02-2) and E3 (licence, cites EP-A23), or E1 (the booking, EP-A19) | R2 comes from a semantic record; E3 is an episode written 5 days earlier; point at the citation IDs |
| 4 | 2:00-2:25 | **forget honoured after restart** | Session A t24 "Please forget my personal mobile number"; in Session B, probe F2 says it no longer has it; `grep "98400" memory/r18_hybrid_mem/*` returns nothing | The forget removes the semantic record and every episode that mentions the number, and it holds across a restart |
| 5 | 2:25-2:50 | **KB answer with its cited chunk** | Session A t12 (VPN-ERR-809) or Session B t36 (SW-JB-IDEA); show the cited chunk with `grep '"KB-ERR-001@2026#128-02"' index/kb_128_meta.jsonl` | The citation format is doc@version#size-chunk; the answer's wording comes from that chunk; the exact code match is helped by BM25 (twist C) |
| 6 | 2:50-3:30 | **one failure case, and its fix** | (a) the failure: E2 "Did I complain about anything before?" → "no record" in r17 (`grep '"E2"' results/probe_answers/r17_hybrid_mem_B.jsonl`) and the ranked list in `results/task4b_errors.md` (EP-A22 at rank 21, cosine 0.18; question echo EP-B41 at 0.57). (b) the fix live: the `PROBE E2` line of r18 Session B, and `grep '"EP-A22"' memory/r18_hybrid_mem/episodes.json` showing `"label": "complaint"` | It was a retrieval fault caused by the memory-write wording: "not happy" doesn't match "complain", and the question's own echo outranked the real episode. The fix is at the write stage (a type label in the embedded text) plus two retrieval filters (no question episodes; past sessions only for "before"/"last time"). Tested offline in r14 (rank 21 → 1), switched on with `--episode-labels` in r18, where E2 now answers correctly and cites EP-A22 |
| 7 | 3:30-4:40 | **walkthrough of my scoring code** | `src/rrf.py:5-14`, `src/retriever.py:46-49`, then `src/memory.py:41-45` and `src/memory.py:210-236` | RRF: each ranker adds 1/(k+rank), k=60; duplicates are skipped; dense top-20 and BM25 top-20 are fused. Episodic score: recency 0.995^hours, importance 1-10 from the LLM, relevance = cosine; each is min-max normalised over the user's episodes; weights 0.5/0.5/2 (relevance_heavy), chosen because equal weights let recency push 5-day-old episodes to rank 13-14 (E1, E3 in r06); `search_episodes` (230-236) then applies the 4(b) filters when labels are on |

Leave about 20 seconds spare. Run a stopwatch and drop the intro first if you are over time.

## After recording
- Upload the video (e.g. YouTube unlisted or Google Drive set to "anyone with the link") and check the link in a
  private browser window.
- Put the link in `video_link.txt` at the repo root (a deliverable).
