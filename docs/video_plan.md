# Task 6(a) video plan (at most 5 minutes, own voice, screen recording)

Only the first 5 minutes are marked. The rubric gives full marks when all seven items are shown, with a clear
explanation of my own RRF or episodic scoring code. The notes below are prompts for speaking, not a script to
read out.

## Before recording
- Start Ollama. Open a terminal in the repo with the venv active, and open an editor with `src/rrf.py`,
  `src/retriever.py` and `src/memory.py`.
- Record a **fresh demo run, r17**, so the video shows the bot working live. Each session takes a few minutes, so
  record it and cut the waiting:
  ```bash
  python src/run_session.py --config hybrid_mem --session A --run-id r17
  python src/run_session.py --config hybrid_mem --session B --run-id r17
  ```
  The calls are logged under r17 (probe calls under r17p), and the README should list r17 as the video demo run.
  r17 was run on 2026-12-01: booking TB-20261202-007; after the restart, Session B loaded 9 semantic records and 26
  episodes; `98400` appears in no memory file; E2 failed again, as in r07, so the failure case can be shown from r17
  itself. r17 is a demo run only: its probes were not judged and are not in `results/probe_results.csv`.

## Shot list (about 4:40 in all)

| # | time | brief item | what to show | what to say |
|---|---|---|---|---|
| 0 | 0:00-0:15 | intro | the README header | V16 IT helpdesk, twist C (codes and IDs), qwen3.5 9B on Ollama, MiniLM, k=6 window, hybrid_mem config |
| 1 | 0:15-1:00 | **Session A with a confirmed booking** | console lines t15-t19 of Session A | slot filling for location, date, time and ticket; "after lunch" makes the bot ask a clarifying question (t17); summary and confirmation request (t18); after "Yes, book it" the booking is written to the DB with a new TB reference (t19; it was TB-20261202-005 in r07); then show the row with `sqlite3 db/recallbot.sqlite "select * from bookings where run_id='r17'"` |
| 2 | 1:00-1:20 | **process restart** | Session A ends with its reflections (RF-A1/A2); the process exits; start Session B with a new command | Nothing is carried over in Python; Session B's first line reads "long-term memory from disk: N semantic records, M episodes" |
| 3 | 1:20-2:00 | **Session B recalls a semantic fact and an episode from A** | probe lines R2 (employee ID, cites SEM-A02-2) and E3 (licence, cites EP-A23), or E1 (the booking, EP-A19) | R2 comes from a semantic record; E3 is an episode written 5 days earlier; point at the citation IDs |
| 4 | 2:00-2:25 | **forget honoured after restart** | Session A t24 "Please forget my personal mobile number"; in Session B, probe F2 says it no longer has it; `grep "98400" memory/r17_hybrid_mem/*` returns nothing | The forget removes the semantic record and every episode that mentions the number, and it holds across a restart |
| 5 | 2:25-2:50 | **KB answer with its cited chunk** | Session A t12 (VPN-ERR-809) or Session B t36 (SW-JB-IDEA); show the cited chunk with `grep '"KB-ERR-001@2026#128-02"' index/kb_128_meta.jsonl` | The citation format is doc@version#size-chunk; the answer's wording comes from that chunk; the exact code match is helped by BM25 (twist C) |
| 6 | 2:50-3:30 | **one failure case** | r17 (and r07) probe E2 "Did I complain about anything before?" → "no record"; the ranked list in `results/task4b_errors.md` (EP-A22 at rank 21, cosine 0.18; question echo EP-B41 at 0.57) | It is a retrieval fault caused by the memory-write wording: "not happy" doesn't match "complain". The offline fix (type labels + past-session filter, r14) puts the gold episode at rank 1 |
| 7 | 3:30-4:40 | **walkthrough of my scoring code** | `src/rrf.py:5-14`, `src/retriever.py:46-49`, then `src/memory.py:35-39` and `src/memory.py:183-201` | RRF: each ranker adds 1/(k+rank), k=60; duplicates are skipped; dense top-20 and BM25 top-20 are fused. Episodic score: recency 0.995^hours, importance 1-10 from the LLM, relevance = cosine; each is min-max normalised over the user's episodes; weights 0.5/0.5/2 (relevance_heavy), chosen because equal weights let recency push 5-day-old episodes to rank 13-14 (E1, E3 in r06) |

Leave about 20 seconds spare. Run a stopwatch and drop the intro first if you are over time.

## After recording
- Upload the video (e.g. YouTube unlisted or Google Drive set to "anyone with the link") and check the link in a
  private browser window.
- Put the link in `video_link.txt` at the repo root (a deliverable).
