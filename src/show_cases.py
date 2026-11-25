"""Print ranked lists for chosen (chunk_size, qid) cases from results/ranked_lists.jsonl (Task 3b evidence).

    python src/show_cases.py 128:Q05 256:Q21 128:Q07 > results/hybrid_cases.md
"""
import json
import sys

from config import INDEX_DIR, RESULTS_DIR, ROOT


def main(cases):
    ranked = [json.loads(line) for line in open(RESULTS_DIR / "ranked_lists.jsonl")]
    qs = {q["qid"]: q for q in json.loads((ROOT / "data" / "kb_questions.json").read_text())["questions"]}
    for case in cases:
        size, qid = case.split(":")
        size = int(size)
        meta = {json.loads(line)["chunk_id"]: json.loads(line)
                for line in open(INDEX_DIR / f"kb_{size}_meta.jsonl")}
        q = qs[qid]
        print(f"## {qid} @ chunk_size {size}\n\n**Q:** {q['question']}  \n**Gold:** {q['doc_id']}@{q['version']} - \"{q['gold_span']}\"\n")
        for method in ("dense", "bm25", "hybrid"):
            x = next(r for r in ranked if r["chunk_size"] == size and r["method"] == method and r["qid"] == qid)
            print(f"**{method}** (gold = {', '.join(x['gold'])})\n")
            print("| rank | chunk | score | section | gold |\n|---|---|---|---|---|")
            for i, (cid, s) in enumerate(x["ranked"][:5], 1):
                print(f"| {i} | {cid} | {s} | {meta[cid]['section']} | {'yes' if cid in x['gold'] else ''} |")
            print()


if __name__ == "__main__":
    main(sys.argv[1:])
