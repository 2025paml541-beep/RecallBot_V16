"""Check the Task 1 data files against the brief's minimums.

    python src/validate_data.py
"""
import json
import re
import sys

from bm25 import tokenize
from chunker import parse_doc
from config import KB_DIR, ROOT

DATA = ROOT / "data"
ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def main():
    docs = {}
    for p in KB_DIR.glob("*.md"):
        meta, body = parse_doc(p)
        docs[(meta["doc_id"], meta["version"])] = body

    # ---- test_conversation.json ----
    conv = json.loads((DATA / "test_conversation.json").read_text())
    turns = conv["turns"]
    tagged = lambda t: [x for x in turns if t in x["tags"]]
    facts = [f for x in turns for f in x.get("facts", [])]
    a = [x for x in turns if x["session"] == "A"]
    check(len(turns) >= 40, f"user turns: {len(turns)} (>= 40)")
    check([x["turn"] for x in a] == list(range(1, 26)), "Session A = turns 1-25")
    check(len(facts) >= 8, f"planted facts: {len(facts)} (>= 8)")
    check(len(tagged("update")) >= 2, f"updates: {len(tagged('update'))} (>= 2)")
    check(len(tagged("forget")) >= 1, f"forget requests: {len(tagged('forget'))} (>= 1)")
    check(len(tagged("episode")) >= 3, f"episodes: {len(tagged('episode'))} (>= 3)")
    check(len(tagged("low")) >= 5, f"low-importance turns: {len(tagged('low'))} (>= 5)")
    check(any("book_slot" in x.get("task", {}).get("tools", []) for x in turns), "slot-filling ends in book_slot")
    check(len(tagged("state_followup")) >= 2, f"state follow-ups: {len(tagged('state_followup'))} (>= 2)")
    check(len(tagged("clarify")) >= 1, f"clarification turns: {len(tagged('clarify'))} (>= 1)")
    kb_turns = tagged("kb")
    check(len(kb_turns) >= 5 and {x["session"] for x in kb_turns} == {"A", "B"},
          f"KB questions in conversation: {len(kb_turns)} across both sessions (>= 5)")
    for x in kb_turns:
        check((x["kb"]["doc_id"], x["kb"]["version"]) in docs, f"turn {x['turn']} gold doc exists")

    # ---- kb_questions.json ----
    qs = json.loads((DATA / "kb_questions.json").read_text())["questions"]
    n_code = sum(q["has_code"] for q in qs)
    check(len(qs) >= 25, f"kb questions: {len(qs)} (>= 25)")
    check(n_code >= 5 and n_code / len(qs) >= 0.40, f"code questions: {n_code} = {n_code / len(qs):.0%} (>= 5 and >= 40% for twist C)")
    check(sum(q["paraphrase"] for q in qs) >= 5, f"paraphrase questions: {sum(q['paraphrase'] for q in qs)} (>= 5)")
    check(sum(q["new_version"] for q in qs) >= 2, f"new-version questions: {sum(q['new_version'] for q in qs)} (>= 2)")
    for q in qs:
        body = docs.get((q["doc_id"], q["version"]))
        check(body is not None and norm(q["gold_span"]) in norm(body), f"{q['qid']} gold span found in {q['doc_id']}@{q['version']}")
        if q["new_version"]:
            old = [b for (d, v), b in docs.items() if d == q["doc_id"] and v != q["version"]]
            check(old and all(norm(q["gold_span"]) not in norm(b) for b in old), f"{q['qid']} span absent from older version")
        if q["paraphrase"]:
            shared = set(tokenize(q["question"], False)) & set(tokenize(q["gold_span"], False))
            check(not shared, f"{q['qid']} paraphrase shares no keyword with span {sorted(shared) or ''}")
        if q["has_code"]:
            check(re.search(r"[A-Z]{2,}[-_][A-Z0-9]|0x[0-9A-F]{4,}|\bP[1-4]\b", q["question"]), f"{q['qid']} contains a code")

    # ---- probes.json ----
    ps = json.loads((DATA / "probes.json").read_text())["probes"]
    cats = {p["category"] for p in ps}
    check(len(ps) >= 14, f"probes: {len(ps)} (>= 14)")
    check(set("RUFEKNS") <= cats, f"all 7 categories present: {sorted(cats)}")
    check(sum(p["category"] == "C" for p in ps) >= 2, "twist C probes >= 2")
    check(len({p["probe_id"] for p in ps}) == len(ps), "probe ids unique")

    print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
