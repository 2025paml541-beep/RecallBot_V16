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

## Candidate "AI was wrong" cases
- First chunker draft built chunk IDs from doc_id only, so the 2025 and 2026 editions of KB-POL-001/002 produced colliding IDs. Fixed by adding the version to the chunk ID.
- Embedder first called `Pooling.get_pooling_mode_str()`, which no longer exists in sentence-transformers 6.x; the indexing run crashed (run r01, one orphan embed line in calls.jsonl). Found from the traceback; switched to the `pooling_mode` attribute and reran as r02.
- Scaffold set the chat model to qwen3:4b; this build ignores `think=False` and writes its reasoning into the reply. Found in a smoke test before any logged run; switched to qwen3.5:9b-mlx for all configurations.
- First full run (r03) told the model to use the fallback sentence on every turn, so it answered statements like "I don't have a company phone" with "I couldn't find that...", and it invented citation IDs on turns with no knowledge. Found by reading the transcript; open/recall instructions fixed and all strategies re-run as r04.
- Extraction first asked Ollama for structured JSON output (`format="json"`). The qwen3.5 MLX build does not support it (HTTP 501), so run r05 crashed on turn 1 (2 lines in calls.jsonl). Found from the traceback; now the first `{...}` block is parsed from a plain reply, and the run was redone as r06.
