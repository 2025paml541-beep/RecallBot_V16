# Task 4(a) ablation: one memory type added at a time (Sessions A + B, 42 user turns)

| metric | no_rag | hybrid | hybrid_sem | hybrid_mem |
|---|---|---|---|---|
| accuracy R (3) | 0/3 | 0/3 | 3/3 | 3/3 |
| accuracy U (3) | 0/3 | 0/3 | 2/3 | 3/3 |
| accuracy S (2) | 0/2 | 1/2 | 2/2 | 2/2 |
| accuracy K (3) | 0/3 | 3/3 | 3/3 | 3/3 |
| accuracy E (3) | 0/3 | 0/3 | 0/3 | 2/3 |
| accuracy F (2) | 2/2 | 2/2 | 2/2 | 2/2 |
| accuracy N (2) | 2/2 | 2/2 | 2/2 | 2/2 |
| accuracy C (3) | 0/3 | 3/3 | 3/3 | 3/3 |
| accuracy all (21) | 4/21 = 0.19 | 11/21 = 0.52 | 17/21 = 0.81 | 20/21 = 0.95 |
| probe judging | manual | manual | manual | manual |
| LLM calls | 32 (chat 32) | 32 (chat 32) | 74 (chat 33, extract 41) | 122 (chat 33, extract 41, importance 46, reflect 2) |
| mean input tokens per turn (all LLM calls) | 751 | 883 | 1323 | 1544 |
| mean input tokens per reply call | 986 | 1158 | 1339 | 1451 |
| mean retrieved tokens per reply call (KB + memory) | 0 | 134 | 236 | 348 |
| median latency per turn (ms) | 2563 (37 turns with calls) | 2433 (37 turns with calls) | 3903 (41 turns with calls) | 3924 (42 turns with calls) |
| total tokens (LLM in + out) | 33,614 | 38,928 | 58,038 | 68,288 |
| embedding tokens (local, not in total) | 0 | 138 | 590 | 1,500 |

Probe categories: R recall of a fact, U updated fact, S state follow-up, K knowledge base, E episode, F forget, N not known (fallback), C twist C codes.

Source: logs/calls.jsonl (no_rag: run r08, log rows 37; hybrid: run r08, log rows 61; hybrid_sem: run r08, log rows 144; hybrid_mem: run r07, log rows 239), results/probe_answers/, results/probe_results.csv.
Reproduce: `python src/ablation_table.py --runs no_rag=r08 hybrid=r08 hybrid_sem=r08 hybrid_mem=r07`
