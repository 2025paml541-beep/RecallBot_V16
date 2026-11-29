"""Run one scripted session with one short-term memory strategy (Task 2), in its own process.

    python src/run_session.py --config full --session A --run-id r03

Writes
    results/transcripts/<run>_<config>_<session>.jsonl   one trace per user turn (intent, state, action, prompt
                                                          composition, cut turns, retrieved chunk ids, reply)
    results/probe_answers/<run>_<config>_<session>.jsonl probe answers for manual judging
Probes are asked on a deep copy of the bot after their ask_after_turn, and their calls are logged under
run id <run>p so they never mix with the per-turn conversation numbers.
"""
import argparse
import copy
import json
import re

import call_logger
from config import RESULTS_DIR, ROOT
from dm import RecallBot


def auto_check(answer: str, probe: dict) -> int:
    low = answer.lower()
    ok = all(any(alt.lower() in low for alt in item.split("|")) for item in probe["must_contain"])
    bad = any(x.lower() in low for x in probe["must_not_contain"])
    return int(ok and not bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True, choices=["full", "trim", "summary"])
    ap.add_argument("--session", default="A", choices=["A"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--user", default="U1")
    args = ap.parse_args()

    conv = json.loads((ROOT / "data" / "test_conversation.json").read_text())
    probes = json.loads((ROOT / "data" / "probes.json").read_text())["probes"]
    lo, hi = conv["sessions"][args.session]["turns"]
    turns = [t for t in conv["turns"] if lo <= t["turn"] <= hi]
    session_probes = [p for p in probes if lo <= p["ask_after_turn"] <= hi]

    tdir, pdir = RESULTS_DIR / "transcripts", RESULTS_DIR / "probe_answers"
    tdir.mkdir(parents=True, exist_ok=True)
    pdir.mkdir(parents=True, exist_ok=True)
    tag = f"{args.run_id}_{args.config}_{args.session}"

    bot = RecallBot(args.config, user=args.user, session=args.session,
                    today=conv["sessions"][args.session]["date"], run_id=args.run_id)
    print(f"[{tag}] skills: {bot.prompt_file}, {bot.task_file}")
    with open(tdir / f"{tag}.jsonl", "w") as tf, open(pdir / f"{tag}.jsonl", "w") as pf:
        for t in turns:
            call_logger.RUN_ID = args.run_id
            trace = bot.handle(t["turn"], t["text"])
            trace["summary"] = bot.summary if args.config == "summary" else None
            tf.write(json.dumps(trace, default=str) + "\n")
            tf.flush()
            print(f"[{tag}] t{t['turn']:02d} {trace['intent']:<15} {trace.get('action', ''):<24} "
                  f"{re.sub(chr(10), ' / ', trace['reply'])[:110]}")
            for p in [p for p in session_probes if p["ask_after_turn"] == t["turn"]]:
                call_logger.RUN_ID = args.run_id + "p"
                probe_bot = copy.deepcopy(bot)
                ptrace = probe_bot.handle(t["turn"], p["question"])
                row = {"run_id": args.run_id, "config": args.config, "probe_id": p["probe_id"],
                       "category": p["category"], "question": p["question"], "expected": p["expected"],
                       "answer": ptrace["reply"], "auto_check": auto_check(ptrace["reply"], p),
                       "intent": ptrace["intent"], "action": ptrace.get("action"),
                       "history_turns": ptrace.get("history_turns"), "cut_turns": ptrace.get("cut_turns"),
                       "retrieved": ptrace.get("retrieved")}
                pf.write(json.dumps(row) + "\n")
                print(f"    PROBE {p['probe_id']} auto={row['auto_check']} :: {ptrace['reply'][:110]!r}")
    call_logger.RUN_ID = args.run_id


if __name__ == "__main__":
    main()
