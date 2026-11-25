# AI-use log (feeds Appendix A / Task 6b)

Keep adding entries as you go; the declaration needs one *specific* wrong or unsuitable AI suggestion.

| Date | Tool | What for | Notes / what I changed |
|---|---|---|---|
| 2026-11-23 | Claude Code | Project scaffold: config, call logger, BM25, RRF, chunker, tests, skills files | Reviewed; CS4 test inputs left for me to fill from the slide |
| 2026-11-23 | Claude Code | Drafted the 17 knowledge-base documents in data/kb/ | Fictional company; must check for contradictions before writing questions |
| 2026-11-25 | Claude Code | Drafted Task 1 data (conversation, kb_questions, probes) and src/validate_data.py | Validator checks spans exist in the right KB version |
| 2026-11-25 | Claude Code | Embedder, flat index, retriever (dense/BM25/RRF hybrid), hit-rate eval | r01 aborted: AI used a removed sentence-transformers API (get_pooling_mode_str); fixed, rerun as r02 |

## Candidate "AI was wrong" cases
- First chunker draft built chunk IDs from doc_id only, so the 2025 and 2026 editions of KB-POL-001/002 produced colliding IDs. Fixed by adding the version to the chunk ID.
- Embedder first called `Pooling.get_pooling_mode_str()`, which no longer exists in sentence-transformers 6.x; the indexing run crashed (run r01, one orphan embed line in calls.jsonl). Found from the traceback; switched to the `pooling_mode` attribute and reran as r02.
