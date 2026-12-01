# AI-use log (feeds Appendix A / Task 6b)

Keep adding entries as you go; the declaration needs one *specific* wrong or unsuitable AI suggestion.

| Date | Tool | What for | Notes / what I changed |
|---|---|---|---|
| 2026-11-23 | Claude Code | Project scaffold: config, call logger, BM25, RRF, chunker, tests, skills files | Reviewed; CS4 test inputs left for me to fill from the slide |
| 2026-11-23 | Claude Code | Drafted the 17 knowledge-base documents in data/kb/ | Fictional company; must check for contradictions before writing questions |
| 2026-11-25 | Claude Code | Drafted Task 1 data (conversation, kb_questions, probes) and src/validate_data.py | Validator checks spans exist in the right KB version |
| 2026-11-25 | Claude Code | Embedder, flat index, retriever (dense/BM25/RRF hybrid), hit-rate eval | r01 aborted: AI used a removed sentence-transformers API (get_pooling_mode_str); fixed, rerun as r02 |
| 2026-11-25 | Claude Code | Task 2 pipeline (NLU, state, DM, tools, strategies), NLU test set, runner, plots | NLU test set written before running; 2 misses left unfixed |
| 2026-11-29 | Claude Code | Task 3c-3f: semantic + episodic memory (memory.py), DM/runner changes, memory tests, evaluation scripts | r05 aborted (structured output unsupported); r06 used equal weights, comparison picked relevance-heavy, rerun as r07 |
| 2026-11-30 | Claude Code | Task 4(a): ablation runs (r08), ablation table script, rubric export, LLM judge (rubric.py judge) | Judge is the same local model as the bot; agreement checked against my own ratings. r09 judge: 3 replies unparsed (JSON cut by max_tokens), parser fixed, rerun as r10 |
| 2026-12-01 | Claude Code | Suggested the probe verdicts (r04, r07, r08, r11) and the 12 reference rubric ratings; I reviewed every verdict and rating and confirmed them, so they are recorded as manual. Surprise probes adapted and run (r11). Judge given tool results and booking state, rerun as r12 | Verdicts and ratings were AI-drafted, then checked by me |
| 2026-12-01 | Claude Code | Task 4(b) error analysis draft and the offline fix test for E2 (src/fix_episode_labels.py, runs r13/r14) | Label prefix alone was not enough (EP-B38 complaint won on recency); past-session filter added and rerun as r14 |
| 2026-12-01 | Claude Code | Task 5: cost script (GPT-4o row), index sizing and faiss flat vs HNSW benchmark, write-up | First benchmark (r15) said recall on random padding was an upper bound; corrected and rerun as r16 |
| 2026-12-01 | Claude Code | Task 6: drafted the AI-use declaration and the video shot list (docs/ai_use_declaration.md, docs/video_plan.md) | The video is recorded and narrated by me |
| 2026-12-01 | Claude Code | Task 4(b) fix made live as an opt-in flag (`run_session.py --episode-labels`, src/memory.py): the r14 episode labels and filters, used for the r18 demo run; checked first with a rehearsal in a scratch copy of the repo (not logged) | Runs before r18 are unchanged and reproduce without the flag |

## Candidate "AI was wrong" cases
- First chunker draft built chunk IDs from doc_id only, so the 2025 and 2026 editions of KB-POL-001/002 produced colliding IDs. Fixed by adding the version to the chunk ID.
- Embedder first called `Pooling.get_pooling_mode_str()`, which no longer exists in sentence-transformers 6.x; the indexing run crashed (run r01, one orphan embed line in calls.jsonl). Found from the traceback; switched to the `pooling_mode` attribute and reran as r02.
- Scaffold set the chat model to qwen3:4b; this build ignores `think=False` and writes its reasoning into the reply. Found in a smoke test before any logged run; switched to qwen3.5:9b-mlx for all configurations.
- First full run (r03) told the model to use the fallback sentence on every turn, so it answered statements like "I don't have a company phone" with "I couldn't find that...", and it invented citation IDs on turns with no knowledge. Found by reading the transcript; open/recall instructions fixed and all strategies re-run as r04.
- Extraction first asked Ollama for structured JSON output (`format="json"`). The qwen3.5 MLX build does not support it (HTTP 501), so run r05 crashed on turn 1 (2 lines in calls.jsonl). Found from the traceback; now the first `{...}` block is parsed from a plain reply, and the run was redone as r06.
- The first LLM-judge parser expected a complete JSON object, but on 3 of 60 replies the judge's "reason" ran past the 120-token limit and cut the JSON (run r09). Found from the "unparsed" list the script printed; the parser now reads each score on its own, and the judge was rerun as r10.
- The auto keyword check used for probes is too lenient: no_rag's C3 answer invents a fix for VPN-ERR-999 (not in the KB) and still scores 1, because the probe has no must_not_contain for it. Found by reading the r08 answers; manual judging overrides it.
- The first LLM judge (r10) saw only the knowledge chunks and memories in the prompt, not tool results. It scored every ticket-status reply (copied from the get_ticket database read) as "invented" (groundedness 1), giving 0/12 exact agreement on groundedness. Found from the disagreement list in the rubric summary; tool results and booking state were added to the judge's evidence and it was rerun as r12 (4/12 exact, 10/12 within one point).
- In the Task 5 benchmark write-up the AI first claimed that HNSW recall on random padding vectors is an upper bound for a real store. The measured recall@3 of 0.83 at ef_search 16 contradicted that (random high-dimensional data is hard for graph navigation). Found when reading the numbers; the caveat now says recall could differ in either direction, and the benchmark was rerun as r16.
- The benchmark first crashed because torch (embedder) and faiss each load their own OpenMP runtime in one process (OMP Error #15). Found from the error before any call was logged; query embedding now runs in a child process.
