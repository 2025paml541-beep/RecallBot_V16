"""Task 3(f), twist C (codes and IDs): evidence for the dense vs BM25 gap on code questions, and the C probes.

    python src/twist_c.py --run-id r07

1. How each side sees a code: MiniLM WordPiece pieces vs our BM25 tokens (+ their IDF in the 128-token index).
2. Cosine between near-identical codes (embedding calls, logged under run id <run>t).
3. Code / non-code / paraphrase hit rate rows copied from results/hit_rate_summary.md (Task 3b).
4. The twist probes C1-C3 from the hybrid_mem Session B run.
Writes results/twist_c_<run>.md.
"""
import argparse
import json

import call_logger
from bm25 import idf, tokenize
from config import RESULTS_DIR
from embedder import _model, embed
from retriever import KBRetriever

PAIRS = [("MBX-4012", "MBX-4021"), ("VPN-ERR-809", "VPN-ERR-812"), ("VPN-ERR-720", "VPN-ERR-2038"),
         ("VPN-ERR-809", "VPN-ERR-999")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()
    call_logger.RUN_ID = a.run_id + "t"
    kb = KBRetriever(128)
    N = len(kb.ids)
    wp = _model().tokenizer
    codes = sorted({c for p in PAIRS for c in p})
    md = [f"# Task 3(f) twist C: codes and IDs (run {a.run_id})", "",
          "## How dense and BM25 see a code", "",
          "| code | MiniLM WordPiece pieces | our BM25 tokens | BM25 df / IDF (N=%d chunks) |" % N, "|---|---|---|---|"]
    for c in codes:
        toks = tokenize(c)
        df = kb.bm25.df.get(toks[0], 0)
        md.append(f"| {c} | {' '.join(wp.tokenize(c))} | {' '.join(toks)} | {df} / {idf(N, df):.2f} (`{toks[0]}`) |")
    vecs = embed([f"What does {c} mean?" for p in PAIRS for c in p], config="hybrid_mem", user="U1", session="B", turn=0)
    md += ["", "## Near-identical codes look almost the same to the embedder", "",
           "| query A | query B | cosine |", "|---|---|---|"]
    for i, (x, y) in enumerate(PAIRS):
        md.append(f"| What does {x} mean? | What does {y} mean? | {float(vecs[2 * i] @ vecs[2 * i + 1]):.3f} |")
    summary = (RESULTS_DIR / "hit_rate_summary.md").read_text()
    keep = [s for s in summary.split("\n## ") if s.split(" ")[0] in ("code", "no_code", "paraphrase")]
    md += ["", "## Hit rate on code vs other questions (from results/hit_rate_summary.md, Task 3b)", ""]
    md += ["### " + s.strip() for s in keep]
    md += ["", f"## Twist probes on hybrid_mem (run {a.run_id}, Session B, auto check only; manual judging pending)", "",
           "| probe | question | retrieved chunks | answer | auto |", "|---|---|---|---|---|"]
    for line in open(RESULTS_DIR / "probe_answers" / f"{a.run_id}_hybrid_mem_B.jsonl"):
        r = json.loads(line)
        if r["category"] == "C":
            md.append(f"| {r['probe_id']} | {r['question']} | {', '.join(r.get('retrieved') or [])} | "
                      f"{r['answer'].replace(chr(10), ' ')[:300]} | {r['auto_check']} |")
    out = RESULTS_DIR / f"twist_c_{a.run_id}.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
