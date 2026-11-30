"""Task 4(b): offline test of the fix for the E2 failure (complaint episode not retrieved).

    python src/fix_episode_labels.py --run-id r14 --memory-run r07

The stored episode text is the user's own words ("... I'm not happy about it."), which shares no words with the
question "Did I complain about anything before?" (cosine 0.18). The fix is at the memory-write stage: when an
episode is written, the LLM also names its type from a fixed list, and the text that is embedded starts with that
label ("Complaint: User said ..."). A second change at retrieval: episodes labelled `question` (the user asking
something, e.g. EP-B41 "Is there any update on the complaint ...") are not recall candidates, because they only
echo the query. A third change, also at retrieval: when the question refers to the past ("before", "last time",
"previously", "earlier"), episodes of the current session are not candidates.

The test does not change memory on disk: it reads memory/<memory-run>_hybrid_mem/ read-only, labels every
episode (call_type=label), re-embeds the labelled text, and ranks the gold episode for E1, E2, E3 and the Session B
turn 41 with the kept relevance_heavy weights, as in results/task3_episodic_weights_<memory-run>.md.
Writes results/task4b_fix_labels.md.
"""
import argparse
import json


import re

import call_logger
from config import RESULTS_DIR, ROOT
from embedder import embed
from llm import TASK, chat
from memory import LongTermMemory, turn_time

TYPES = ["complaint", "booking", "decision", "fact", "question", "request", "forget", "smalltalk"]
LABEL_PROMPT = """Classify this memory from an IT helpdesk conversation into exactly one type:
complaint (the user is unhappy about the service), booking (an appointment was made or changed), decision (the user
decided to do something), fact (the user told us something about themselves), question (the user asked a question),
request (the user asked the bot to do something), forget (data was deleted), smalltalk (greeting, thanks).
Memory: {text}
Answer with the type only."""
GOLD = {"E1": "EP-A19", "E2": "EP-A22", "E3": "EP-A23", "t41": "EP-A22"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--memory-run", default="r07")
    a = ap.parse_args()
    call_logger.RUN_ID = a.run_id
    conv = json.loads((ROOT / "data" / "test_conversation.json").read_text())
    probes = {p["probe_id"]: p for p in json.loads((ROOT / "data" / "probes.json").read_text())["probes"]}
    questions = {pid: probes[pid]["question"] for pid in ("E1", "E2", "E3")}
    questions["t41"] = next(t["text"] for t in conv["turns"] if t["turn"] == 41)
    lo, hi = conv["sessions"]["B"]["turns"]
    now = turn_time(conv["sessions"]["B"]["date"], lo, hi)
    ltm = LongTermMemory(a.memory_run, "hybrid_mem", user="U1", semantic=True, episodic=True)
    ltm.read_only = True
    ctx = {"config": "hybrid_mem", "user": "U1", "session": "B", "turn": hi}

    labels = {}
    for r in ltm.epi.records:
        if r["kind"] == "reflection":
            labels[r["id"]] = "reflection"
            continue
        raw = chat([{"role": "user", "content": LABEL_PROMPT.format(text=r["text"])}], decoding=TASK,
                   call_type="label", ctx=ctx, max_tokens=5).lower()
        labels[r["id"]] = next((t for t in TYPES if t in raw), "fact")
    base_vecs = ltm.epi.vecs.copy()
    labelled_vecs = embed([f"{labels[r['id']].capitalize()}: {r['text']}" for r in ltm.epi.records], **ctx)
    qvecs = embed(list(questions.values()), **ctx)

    past_cue = re.compile(r"\b(before|last time|previous(ly)?|earlier)\b", re.I)

    def ranks(vecs, drop_questions, past_only=False):
        ltm.epi.vecs = vecs
        out = {}
        for (qid, q), qv in zip(questions.items(), qvecs):
            ranked = [r for r in ltm.score(qv, now, "relevance_heavy")
                      if not (drop_questions and labels[r["id"]] == "question")
                      and not (past_only and past_cue.search(q) and r["session"] == "B")]
            ids = [r["id"] for r in ranked]
            g = ids.index(GOLD[qid]) + 1 if GOLD[qid] in ids else None
            out[qid] = (g, ", ".join(f"{r['id']} ({labels[r['id']]}, {r['relevance']:.2f})" for r in ranked[:3]),
                        next(r["relevance"] for r in ranked if r["id"] == GOLD[qid]))
        return out

    variants = {"stored text (as run)": ranks(base_vecs, False),
                "label prefix at write": ranks(labelled_vecs, False),
                "label prefix + no question episodes": ranks(labelled_vecs, True),
                "+ past-session filter when the query says before / last time": ranks(labelled_vecs, True, True)}
    ltm.epi.vecs = base_vecs

    md = [f"# Task 4(b) fix test for E2: episode type labels (memory of run {a.memory_run}, labels and embeddings "
          f"under run {a.run_id})", "",
          "Weights relevance_heavy (0.5, 0.5, 2); stream after Session B; scored at "
          f"{now:%Y-%m-%d %H:%M}. Cosine of the gold episode in brackets.", "",
          "| variant | " + " | ".join(f"{q} gold {GOLD[q]}: rank (cosine)" for q in questions) + " | gold in top 3 |",
          "|---|" + "---|" * (len(questions) + 1)]
    for name, res in variants.items():
        md.append(f"| {name} | " + " | ".join(f"{res[q][0]} ({res[q][2]:.2f})" for q in questions) +
                  f" | {sum(1 for q in questions if res[q][0] and res[q][0] <= 3)}/{len(questions)} |")
    md += ["", "Top 3 per question:", "", "| variant | question | top 3 (id, label, cosine) |", "|---|---|---|"]
    for name, res in variants.items():
        md += [f"| {name} | {q}: {questions[q]} | {res[q][1]} |" for q in questions]
    md += ["", "Labels given by the LLM:", "",
           ", ".join(f"{i} {l}" for i, l in labels.items())]
    out = RESULTS_DIR / "task4b_fix_labels.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
