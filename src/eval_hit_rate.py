"""Task 3(b): hit rate@1/3/5 for dense, BM25 and hybrid at both chunk sizes.

    RECALLBOT_RUN_ID=r01 python src/eval_hit_rate.py

Hit = a top-k chunk from the gold doc_id AND version that contains the gold span. If a span is cut
by a chunk boundary at some size, a chunk counts when it holds the span's first or last 6 words
(these cases are printed). Outputs:
    results/hit_rate.csv            method, chunk_size, k, question_id, hit
    results/hit_rate_summary.md     tables by question type
    results/ranked_lists.jsonl      top-10 ranked list with scores per (size, method, question)
"""
import csv
import json
import re
from collections import defaultdict

from config import CHUNK_SIZES, ROOT, RESULTS_DIR
from embedder import embed
from retriever import KBRetriever

METHODS = ("dense", "bm25", "hybrid")
KS = (1, 3, 5)


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def gold_chunks(r: KBRetriever, q: dict) -> tuple[set, bool]:
    cands = [m for m in r.meta if m["doc_id"] == q["doc_id"] and m["version"] == q["version"]]
    span = norm(q["gold_span"])
    full = {m["chunk_id"] for m in cands if span in norm(m["text"])}
    if full:
        return full, False
    w = span.split()
    head, tail = " ".join(w[:6]), " ".join(w[-6:])
    return {m["chunk_id"] for m in cands if head in norm(m["text"]) or tail in norm(m["text"])}, True


def groups(q):
    g = ["all"]
    g.append("code" if q["has_code"] else "no_code")
    if q["paraphrase"]:
        g.append("paraphrase")
    if q["new_version"]:
        g.append("new_version")
    return g


def main():
    qs = json.loads((ROOT / "data" / "kb_questions.json").read_text())["questions"]
    qvecs = embed([q["question"] for q in qs], config="hybrid", session="eval")
    rows, ranked = [], []
    agg = defaultdict(list)  # (size, group, method, k) -> hits
    for size in CHUNK_SIZES:
        r = KBRetriever(size)
        for qi, q in enumerate(qs):
            gold, split = gold_chunks(r, q)
            if split:
                print(f"note: size {size} {q['qid']} span split across chunks -> gold {sorted(gold)}")
            if not gold:
                print(f"WARNING: size {size} {q['qid']} has no gold chunk")
            for method in METHODS:
                top = r.search(method, q["question"], k=10, qvec=qvecs[qi])
                ranked.append({"chunk_size": size, "method": method, "qid": q["qid"],
                               "gold": sorted(gold), "ranked": [[c, round(s, 4)] for c, s in top]})
                for k in KS:
                    hit = int(any(c in gold for c, _ in top[:k]))
                    rows.append({"method": method, "chunk_size": size, "k": k, "question_id": q["qid"], "hit": hit})
                    for g in groups(q):
                        agg[(size, g, method, k)].append(hit)

    RESULTS_DIR.mkdir(exist_ok=True)
    with open(RESULTS_DIR / "hit_rate.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["method", "chunk_size", "k", "question_id", "hit"])
        w.writeheader()
        w.writerows(rows)
    with open(RESULTS_DIR / "ranked_lists.jsonl", "w") as f:
        for x in ranked:
            f.write(json.dumps(x) + "\n")

    lines = ["# Hit rate@k (computed from results/hit_rate.csv)\n"]
    for g in ("all", "code", "no_code", "paraphrase", "new_version"):
        n = len(agg[(CHUNK_SIZES[0], g, "dense", 1)])
        lines += [f"\n## {g} (n={n})\n", "| chunk_size | method | @1 | @3 | @5 |", "|---|---|---|---|---|"]
        for size in CHUNK_SIZES:
            for m in METHODS:
                cells = [f"{sum(agg[(size, g, m, k)]) / n:.2f}" for k in KS]
                lines.append(f"| {size} | {m} | " + " | ".join(cells) + " |")
    (RESULTS_DIR / "hit_rate_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
