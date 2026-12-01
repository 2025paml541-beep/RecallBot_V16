"""Task 5(b): vector index sizing after one year, and flat vs HNSW measured on this machine.

    python src/index_sizing.py --run-id r15 --memory-run r07

1. Estimate: knowledge-base chunks (index/kb_128) + semantic and episodic memories for all users after one year,
   with the write rates measured in the hybrid_mem run (--memory-run): semantic records written per conversation
   (from the transcripts) and one episode per user turn plus 2 reflections per session. Memory with the CS3
   per-vector formula (slides 48-49): flat float32 = d*4 bytes; HNSW = d*4 + 2M*4 + 1 bytes (layer-0 links + level).
2. Measured: the 70 knowledge-base vectors padded with random unit vectors to N (default 100,000), d = 384.
   Exact search = faiss IndexFlatIP; HNSW = faiss IndexHNSWFlat (inner product), efConstruction 200, M 16 and 32,
   ef_search 16-256. Queries: the 30 kb_questions (embedded, logged as call_type=embed under --run-id), one query
   at a time on one thread. Recall@k = share of the exact top-k that HNSW returns. Build time and serialized size
   are measured too.
Writes results/task5_index.md.
"""
import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from config import INDEX_DIR, RESULTS_DIR, ROOT

USERS, DAYS, TURNS, REFLECTIONS = 5000, 365, 42, 2
EF_SEARCH = [16, 32, 64, 128, 256]
MS = [16, 32]
REPEAT = 20


def gb(b):
    return f"{b / 1e9:,.1f} GB"


def search_times(index, q, k):
    times, ids = [], None
    for _ in range(REPEAT):
        for i in range(len(q)):
            t = time.perf_counter()
            index.search(q[i:i + 1], k)
            times.append((time.perf_counter() - t) * 1000)
    _, ids = index.search(q, k)
    return statistics.median(times), float(np.percentile(times, 95)), ids


def embed_questions(run_id, out):
    """Runs in a child process: torch (embedder) and faiss each bring an OpenMP runtime and cannot share one."""
    import call_logger
    from embedder import embed
    call_logger.RUN_ID = run_id
    qs = json.loads((ROOT / "data" / "kb_questions.json").read_text())["questions"]
    np.save(out, embed([x["question"] for x in qs], config="hybrid_mem", user="system", session="-", turn=0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embed-to", help=argparse.SUPPRESS)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--memory-run", default="r07")
    ap.add_argument("--n", type=int, default=100_000)
    ap.add_argument("--k", type=int, default=3)
    a = ap.parse_args()
    if a.embed_to:
        return embed_questions(a.run_id, a.embed_to)
    with tempfile.TemporaryDirectory() as tmp:
        qfile = Path(tmp) / "q.npy"
        subprocess.run([sys.executable, __file__, "--run-id", a.run_id, "--embed-to", str(qfile)], check=True)
        q = np.load(qfile).astype("float32")
    import faiss
    faiss.omp_set_num_threads(1)

    # ---- 1. one-year estimate -------------------------------------------------------------------------
    kb = np.load(INDEX_DIR / "kb_128.npy").astype("float32")
    d = kb.shape[1]
    sem_per_conv = 0
    for s in "AB":
        for t in map(json.loads, open(RESULTS_DIR / "transcripts" / f"{a.memory_run}_hybrid_mem_{s}.jsonl")):
            if "event" not in t:
                sem_per_conv += len((t.get("memory_write") or {}).get("semantic") or [])
    epi_per_conv = TURNS + REFLECTIONS
    convs = USERS * DAYS
    n_sem, n_epi = sem_per_conv * convs, epi_per_conv * convs
    n_total = len(kb) + n_sem + n_epi
    md = ["# Task 5(b) vector index sizing", "",
          "## One-year estimate", "",
          f"{USERS:,} users x {DAYS} days = {convs:,} conversations of {TURNS} user turns (one session each). "
          f"Write rates measured in run {a.memory_run} (hybrid_mem): {sem_per_conv} semantic records per conversation "
          f"(the test conversation, which plants 16 facts in 42 turns, so this is an upper bound); {TURNS} episodes "
          f"(one per user turn) + {REFLECTIONS} reflections per session.", "",
          "| store | vectors after one year |", "|---|---|",
          f"| knowledge base (kb_128 chunks) | {len(kb):,} |",
          f"| semantic memory ({sem_per_conv} per conversation) | {n_sem:,} |",
          f"| episodic memory ({epi_per_conv} per conversation) | {n_epi:,} |",
          f"| **total** | **{n_total:,}** |", "",
          f"Per-vector memory (d = {d}, float32): flat = {d} x 4 = {d * 4:,} bytes; HNSW M=16 = {d * 4:,} + 2x16x4 + 1 = "
          f"{d * 4 + 128 + 1:,} bytes (upper-layer links add about 1/M more, ignored as on CS3 slide 48).", "",
          "| index | bytes per vector | memory for one year |", "|---|---|---|",
          f"| flat float32 | {d * 4:,} | {gb(n_total * d * 4)} |",
          f"| HNSW M=16 | {d * 4 + 129:,} | {gb(n_total * (d * 4 + 129))} |",
          f"| HNSW M=32 | {d * 4 + 257:,} | {gb(n_total * (d * 4 + 257))} |",
          "", f"Per user and year: {(sem_per_conv + epi_per_conv) * DAYS:,} memory vectors = "
          f"{(sem_per_conv + epi_per_conv) * DAYS * d * 4 / 1e6:.1f} MB flat.", ""]

    # ---- 2. measurement --------------------------------------------------------------------------------
    qs = json.loads((ROOT / "data" / "kb_questions.json").read_text())["questions"]
    rng = np.random.default_rng(0)
    pad = rng.standard_normal((a.n - len(kb), d)).astype("float32")
    pad /= np.linalg.norm(pad, axis=1, keepdims=True)
    base = np.vstack([kb, pad])
    flat = faiss.IndexFlatIP(d)
    flat.add(base)
    f_med, f_p95, exact = search_times(flat, q, a.k)
    exact10 = flat.search(q, 10)[1]
    rows = [("flat (exact)", "-", "-", f"{f_med:.3f}", f"{f_p95:.3f}", "1.000", "1.000", "-",
             f"{len(faiss.serialize_index(flat)) / 1e6:.0f}")]
    for m in MS:
        h = faiss.IndexHNSWFlat(d, m, faiss.METRIC_INNER_PRODUCT)
        h.hnsw.efConstruction = 200
        t = time.perf_counter()
        h.add(base)
        build = time.perf_counter() - t
        size = len(faiss.serialize_index(h))
        for ef in EF_SEARCH:
            h.hnsw.efSearch = ef
            med, p95, ids = search_times(h, q, a.k)
            ids10 = h.search(q, 10)[1]
            rec = np.mean([len(set(ids[i]) & set(exact[i])) / a.k for i in range(len(q))])
            rec10 = np.mean([len(set(ids10[i]) & set(exact10[i])) / 10 for i in range(len(q))])
            rows.append((f"HNSW M={m}", ef, f"{build:.1f}", f"{med:.3f}", f"{p95:.3f}", f"{rec:.3f}", f"{rec10:.3f}",
                         f"{f_med / med:.0f}x", f"{size / 1e6:.0f}"))
    md += [f"## Measured on this machine: N = {a.n:,} vectors (70 KB + {a.n - len(kb):,} random unit vectors), d = {d}",
           "", f"faiss {faiss.__version__}, one thread, one query at a time, {len(qs)} kb_questions x {REPEAT} repeats "
           f"= {len(qs) * REPEAT} timed queries per row. Recall against the flat index.", "",
           f"| index | ef_search | build (s) | median latency (ms) | p95 latency (ms) | recall@{a.k} | recall@10 | speed-up vs flat | size (MB) |",
           "|---|---|---|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    md += ["", "Caveat: the 99,930 padding vectors are random, so the data has no cluster structure except the 70 real "
           "KB vectors. Random high-dimensional data is a hard case for graph navigation, while the true neighbours of "
           "each query are among the 70 KB vectors (cosine to random vectors is near 0). Recall on a real store of "
           "similar memories could be higher or lower; latency depends on N, d, M and ef_search, not on the content, "
           "so it carries over.",
           "", f"Reproduce: `python src/index_sizing.py --run-id {a.run_id} --memory-run {a.memory_run}`"]
    out = RESULTS_DIR / "task5_index.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
