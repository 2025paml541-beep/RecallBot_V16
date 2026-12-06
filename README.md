# RecallBot — V16 (Corporate IT helpdesk, twist C: Codes and IDs)

PCA MZG517 Conversational Generative AI, Mini Project 1. Individual submission.

| Variant | Domain | Twist | Window k | Context window | Scale |
|---|---|---|---|---|---|
| V16 | Corporate IT helpdesk | C. Codes and IDs | 6 turns | 4,096 tokens | 5,000 daily users |

Stack: Python 3.10+, Ollama `qwen3.5:9b-mlx` (chat, all configs), `all-MiniLM-L6-v2` (384-d, mean pooling),
NumPy flat index for the KB (FAISS for the 5(b) benchmark only), own BM25 + RRF, SQLite back-end,
JSON/JSONL memory, `tiktoken` `cl100k_base` for every token count.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3.5:9b-mlx
```

## Commands

```bash
python -m pytest tests/          # BM25 + RRF (CS4 worked examples) + chunker
python src/kb_stats.py           # KB checks against the brief, chunk counts at 128 and 256
python src/validate_data.py      # Task 1 data files against the brief's minimums
RECALLBOT_RUN_ID=r02 python src/index_kb.py        # 3(a) chunk at 128/256, embed, save index/
RECALLBOT_RUN_ID=r02 python src/eval_hit_rate.py   # 3(b) hit@1/3/5 -> results/hit_rate.csv + summary
python src/show_cases.py 128:Q05 256:Q21 128:Q07 > results/hybrid_cases.md   # ranked-list evidence
python src/eval_nlu.py                              # 2(a) NLU accuracy -> results/nlu_accuracy.md
for c in full trim summary; do python src/run_session.py --config $c --session A --run-id r04; done   # 2(b)/(c)
python src/plot_tokens.py --run-id r04              # 2(b) plot + totals from calls.jsonl
python src/judge_probes.py export --run-id r04      # then fill `correct` by hand in results/probe_review_r04.csv
python src/judge_probes.py finalize --run-id r04    # -> results/probe_results.csv (judged_by=manual)

# Task 3(c)-(f): Session A and Session B are separate processes; B reads memory/r07_hybrid_mem/ from disk
python src/run_session.py --config hybrid_mem --session A --run-id r07
python src/run_session.py --config hybrid_mem --session B --run-id r07
# Task 6(a) demo runs (demo only, probes not judged): r17 as above; r18 with the 4(b) episode-label fix switched on
python src/run_session.py --config hybrid_mem --session A --run-id r17
python src/run_session.py --config hybrid_mem --session B --run-id r17
python src/run_session.py --config hybrid_mem --session A --run-id r18 --episode-labels
python src/run_session.py --config hybrid_mem --session B --run-id r18 --episode-labels
python src/eval_memory.py --run-id r07              # 3(c)/(d) extraction P/R, supersede, forget scan, reflections
python src/eval_episodic.py --run-id r07            # 3(d) two weightings on the E probes
python src/context_table.py --run-id r07 --turn 32  # 3(e) context-assembly table
python src/twist_c.py --run-id r07                  # 3(f) codes: WordPiece vs BM25, near-code cosine, C probes

# Task 4(a): ablation, one memory type added at a time (hybrid_mem reuses r07)
for c in no_rag hybrid hybrid_sem; do for s in A B; do python src/run_session.py --config $c --session $s --run-id r08; done; done
python src/judge_probes.py export --run-id r08      # fill `correct`, then:
python src/judge_probes.py finalize --run-id r08   # (same for r04, r07, r11)
python src/ablation_table.py --runs no_rag=r08 hybrid=r08 hybrid_sem=r08 hybrid_mem=r07
python src/rubric.py export --runs no_rag=r08 hybrid=r08 hybrid_sem=r08 hybrid_mem=r07   # 60 Session B replies
python src/rubric.py judge --run-id r12             # LLM judge with tool results + booking state in its evidence
python src/rubric.py summary --run-id r12 --rated-by manual

# Task 4(c): surprise probes as Session C (two processes, restart in between), from r07's memory
python src/run_surprise.py --run-id r11 --part 1
python src/run_surprise.py --run-id r11 --part 2

# Task 4(b): offline test of the fix for E2 (episode type labels + retrieval filters) on r07's memory
python src/fix_episode_labels.py --run-id r14 --memory-run r07

# Task 5: cost at 5,000 daily users (GPT-4o row, CS3) and index sizing + flat vs HNSW benchmark (faiss)
python src/cost_estimate.py --runs trim=r04 hybrid_mem=r07
python src/index_sizing.py --run-id r16 --memory-run r07
```

Every LLM, embedding and tool call appends one line to `logs/calls.jsonl` via `src/call_logger.py`.
Set the run id per run: `RECALLBOT_RUN_ID=r01 python src/...`. Never edit the log.

## Layout (matches the required zip structure)

```
src/          code (config, call_logger, tokens, bm25, rrf, chunker, ...)
skills/       system prompt and book_slot step list, versioned (procedural memory)
tests/        BM25 and RRF tests against the CS4 worked examples
data/kb/      17 knowledge-base documents (2 with 2025 + 2026 editions)
db/  index/  memory/  logs/  results/  results/plots/
```

## Status

- [x] Scaffold, logging helper, own BM25 / RRF / chunker, tests
- [x] Knowledge base (17 docs, AI-drafted — declared in docs/AI_USE_LOG.md)
- [x] CS4 worked examples in tests: BM25 = 4.160 (slides 36-37), RRF A, B, C, D, then E/F tied at k=60 (slides 45-46)
- [x] Task 1 data: 42-turn conversation, 30 KB questions (16 with codes = 53%), 21 probes (7 categories + 3 twist C)
- [x] Embeddings + flat index, hit-rate@k (Task 3a/3b) - run r02 (r01 aborted after one embed line: pooling API error)
- [x] Task 2 pipeline + Session A x {full, trim, summary}: run r04 (r03 superseded: prompt fix). Evidence: results/task2_analysis.md, docs/architecture.md
- [x] Semantic + episodic memory, reflection, forget, context table, twist C (Task 3c-3f): r06 (equal weights) and r07 (kept relevance-heavy weights), hybrid_mem Sessions A and B. Evidence: results/task3_analysis.md
- [x] Ablation runs no_rag / hybrid / hybrid_sem Sessions A and B: run r08. Table: results/task4_ablation.md (auto check until judged)
- [x] Probe verdicts for r04, r07, r08, r11 in results/probe_results.csv (manual; AI-suggested, reviewed and confirmed by me)
- [x] LLM judge on 60 Session B replies: r12 (kept; tool results in evidence), r10 (no tool results; 0/12 groundedness agreement), r09 (3 unparsed). Manual reference ratings on 12 replies. results/task4_rubric_r12.md
- [x] Surprise probes (Task 4c): run r11, Session C, 5/5 pass. results/task4c_surprise.md
- [x] Error analysis (4b): E2 (r07), E3 and E1 (r06), results/task4b_errors.md; E2 fix tested offline as r14 (r13: same test before the past-session variant was added)
- [x] Cost and index sizing (Task 5): results/task5_analysis.md; benchmark run r16 (r15 superseded: caveat and size units)
- [x] AI-use declaration (Task 6b): docs/ai_use_declaration.md (goes into the report as Appendix A)
- [x] Video demo runs r17 (no fix; E2 fails) and r18 (4(b) fix on with `--episode-labels`; E2 passes, t41 reply still hedges), hybrid_mem Sessions A and B, two processes; demo only, probes not judged
- [x] Video (Task 6a): docs/video/ (narration script, captions, build scripts), plan in docs/video_plan.md; rendered from the repo with my recorded narration, see docs/AI_USE_LOG.md
- [x] video_link.txt: link to the uploaded video (Google Drive, anyone with the link)
- [x] Report: report.pdf (built from docs/report.md)
- [x] Zip: 2025paml541_V16_MP1.zip, built with `git archive` from the committed files
