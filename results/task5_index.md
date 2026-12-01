# Task 5(b) vector index sizing

## One-year estimate

5,000 users x 365 days = 1,825,000 conversations of 42 user turns (one session each). Write rates measured in run r07 (hybrid_mem): 12 semantic records per conversation (the test conversation, which plants 16 facts in 42 turns, so this is an upper bound); 42 episodes (one per user turn) + 2 reflections per session.

| store | vectors after one year |
|---|---|
| knowledge base (kb_128 chunks) | 70 |
| semantic memory (12 per conversation) | 21,900,000 |
| episodic memory (44 per conversation) | 80,300,000 |
| **total** | **102,200,070** |

Per-vector memory (d = 384, float32): flat = 384 x 4 = 1,536 bytes; HNSW M=16 = 1,536 + 2x16x4 + 1 = 1,665 bytes (upper-layer links add about 1/M more, ignored as on CS3 slide 48).

| index | bytes per vector | memory for one year |
|---|---|---|
| flat float32 | 1,536 | 157.0 GB |
| HNSW M=16 | 1,665 | 170.2 GB |
| HNSW M=32 | 1,793 | 183.2 GB |

Per user and year: 20,440 memory vectors = 31.4 MB flat.

## Measured on this machine: N = 100,000 vectors (70 KB + 99,930 random unit vectors), d = 384

faiss 1.16.0, one thread, one query at a time, 30 kb_questions x 20 repeats = 600 timed queries per row. Recall against the flat index.

| index | ef_search | build (s) | median latency (ms) | p95 latency (ms) | recall@3 | recall@10 | speed-up vs flat | size (MB) |
|---|---|---|---|---|---|---|---|---|
| flat (exact) | - | - | 1.731 | 1.872 | 1.000 | 1.000 | - | 154 |
| HNSW M=16 | 16 | 39.1 | 0.019 | 0.036 | 0.833 | 0.803 | 94x | 168 |
| HNSW M=16 | 32 | 39.1 | 0.031 | 0.057 | 0.911 | 0.877 | 55x | 168 |
| HNSW M=16 | 64 | 39.1 | 0.069 | 0.126 | 0.978 | 0.920 | 25x | 168 |
| HNSW M=16 | 128 | 39.1 | 0.184 | 0.275 | 0.978 | 0.927 | 9x | 168 |
| HNSW M=16 | 256 | 39.1 | 0.462 | 0.624 | 0.978 | 0.933 | 4x | 168 |
| HNSW M=32 | 16 | 77.1 | 0.041 | 0.074 | 0.800 | 0.763 | 42x | 181 |
| HNSW M=32 | 32 | 77.1 | 0.069 | 0.150 | 0.944 | 0.890 | 25x | 181 |
| HNSW M=32 | 64 | 77.1 | 0.162 | 0.267 | 0.989 | 0.917 | 11x | 181 |
| HNSW M=32 | 128 | 77.1 | 0.390 | 0.510 | 1.000 | 0.937 | 4x | 181 |
| HNSW M=32 | 256 | 77.1 | 0.887 | 1.035 | 1.000 | 0.957 | 2x | 181 |

Caveat: the 99,930 padding vectors are random, so the data has no cluster structure except the 70 real KB vectors. Random high-dimensional data is a hard case for graph navigation, while the true neighbours of each query are among the 70 KB vectors (cosine to random vectors is near 0). Recall on a real store of similar memories could be higher or lower; latency depends on N, d, M and ef_search, not on the content, so it carries over.

Reproduce: `python src/index_sizing.py --run-id r16 --memory-run r07`
