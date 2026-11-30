"""Task 3(d): compare episodic retrieval weightings on the E probes (and the Session B episodic turn 41).

    python src/eval_episodic.py --run-id r06

Uses the memory stream on disk after Session B (memory/<run>_hybrid_mem/), scores every episode for each
question at the time the probes are asked (after turn 42) with each weighting in memory.WEIGHTINGS, and
reports the top 3 with their recency / importance / relevance and the rank of the gold episode.
Only embedding calls are made (logged with call_type=embed under run id <run>e).
"""
import argparse
import json

import call_logger
from config import RESULTS_DIR, ROOT
from embedder import embed
from memory import WEIGHTINGS, LongTermMemory, turn_time

# gold episode for each question: the turn where it happened in Session A
GOLD = {"E1": ["EP-A19"], "E2": ["EP-A22"], "E3": ["EP-A23"], "t41": ["EP-A22"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", default="hybrid_mem")
    a = ap.parse_args()
    call_logger.RUN_ID = a.run_id + "e"
    conv = json.loads((ROOT / "data" / "test_conversation.json").read_text())
    probes = {p["probe_id"]: p for p in json.loads((ROOT / "data" / "probes.json").read_text())["probes"]}
    questions = {pid: probes[pid]["question"] for pid in ("E1", "E2", "E3")}
    questions["t41"] = next(t["text"] for t in conv["turns"] if t["turn"] == 41)
    lo, hi = conv["sessions"]["B"]["turns"]
    now = turn_time(conv["sessions"]["B"]["date"], lo, hi)
    ltm = LongTermMemory(a.run_id, a.config, user="U1", semantic=True, episodic=True)
    ltm.read_only = True
    qvecs = embed(list(questions.values()), config=a.config, user="U1", session="B", turn=hi)

    md = [f"# Task 3(d) episodic weightings, run {a.run_id} (stream after Session B, {len(ltm.epi.records)} entries, "
          f"scored at {now:%Y-%m-%d %H:%M})", "",
          "score = w_rec * recency + w_imp * importance + w_rel * relevance, each min-max normalised over the stream; "
          "recency = 0.995^hours.", "",
          "| weighting (rec, imp, rel) | question | top 3 (id: score, recency, importance, cosine) | gold | gold rank | gold in top 3 |",
          "|---|---|---|---|---|---|"]
    summary = {}
    for wname, w in WEIGHTINGS.items():
        hits = 0
        for (qid, q), qv in zip(questions.items(), qvecs):
            ranked = ltm.score(qv, now, wname)
            ids = [r["id"] for r in ranked]
            rank = min((ids.index(g) + 1 for g in GOLD[qid] if g in ids), default=None)
            hits += int(rank is not None and rank <= 3)
            top = "<br>".join(f"{r['id']}: {r['score']:.2f}, {r['recency']:.2f}, {r['importance']}, {r['relevance']:.2f}"
                              for r in ranked[:3])
            md.append(f"| {wname} {w} | {qid}: {q} | {top} | {', '.join(GOLD[qid])} | {rank} | {'yes' if rank and rank <= 3 else 'no'} |")
        summary[wname] = hits
    md += ["", "| weighting | gold episode in top 3 |", "|---|---|"]
    md += [f"| {w} | {h}/{len(questions)} |" for w, h in summary.items()]
    out = RESULTS_DIR / f"task3_episodic_weights_{a.run_id}.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
