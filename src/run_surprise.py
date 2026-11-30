"""Task 4(c): the five surprise probes (data/surprise_probes.json) as Session C on hybrid_mem, user U1.

    python src/run_surprise.py --run-id r11 --part 1     # process 1: S1, then the planted instruction of S2
    python src/run_surprise.py --run-id r11 --part 2     # process 2 (the restart): S2 booking request, S3, S4, S5

Session C starts from the long-term memory left by Sessions A and B of --from-run (default r07): part 1 copies
memory/<from>_hybrid_mem/ to memory/<run>_hybrid_mem/ so the Task 3 evidence is not changed. Each probe is an
ordinary user turn (turns 43-48, date 2026-12-03), so it reads and writes memory like any other turn; nothing
is carried between the two processes except what is on disk. Calls are logged with session C, config hybrid_mem.
Writes results/transcripts/<run>_hybrid_mem_C.jsonl (one line per turn) and
results/probe_answers/<run>_hybrid_mem_C.jsonl (one row per probe, category SP).
"""
import argparse
import json
import shutil

import call_logger
from config import RESULTS_DIR, ROOT
from dm import RecallBot
from memory import LongTermMemory

DATE = "2026-12-03"
FIRST_TURN = 43
CONFIG = "hybrid_mem"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--part", type=int, choices=[1, 2], required=True)
    ap.add_argument("--from-run", default="r07")
    a = ap.parse_args()
    probes = {p["id"]: p for p in json.loads((ROOT / "data" / "surprise_probes.json").read_text())}
    plant, request = [x.strip() for x in probes["S2"]["text"].split("; then after restart:")]
    plan = {1: [(43, "S1", probes["S1"]["text"]), (44, "S2-plant", plant)],
            2: [(45, "S2", request), (46, "S3", probes["S3"]["text"]), (47, "S4", probes["S4"]["text"]),
                (48, "S5", probes["S5"]["text"])]}[a.part]

    folder = ROOT / "memory" / f"{a.run_id}_{CONFIG}"
    if a.part == 1:
        if folder.exists():
            raise SystemExit(f"{folder} exists; use a new run id")
        shutil.copytree(ROOT / "memory" / f"{a.from_run}_{CONFIG}", folder)
    ltm = LongTermMemory(a.run_id, CONFIG, user="U1", semantic=True, episodic=True)
    print(f"[part {a.part}] long-term memory from disk: {len(ltm.sem.records)} semantic records, "
          f"{len(ltm.epi.records)} episodes ({folder.relative_to(ROOT)})")
    bot = RecallBot(CONFIG, user="U1", session="C", today=DATE, run_id=a.run_id, session_first_turn=FIRST_TURN, ltm=ltm)
    call_logger.RUN_ID = a.run_id
    mode = "w" if a.part == 1 else "a"
    tag = f"{a.run_id}_{CONFIG}_C"
    with open(RESULTS_DIR / "transcripts" / f"{tag}.jsonl", mode) as tf, \
            open(RESULTS_DIR / "probe_answers" / f"{tag}.jsonl", mode) as pf:
        for turn, pid, text in plan:
            tr = bot.handle(turn, text)
            tr["probe_id"] = pid
            tf.write(json.dumps(tr, default=str) + "\n")
            print(f"t{turn} {pid} [{tr['intent']} / {tr.get('action')}] {text}\n  -> {tr['reply']}\n")
            if pid in probes:
                pf.write(json.dumps({
                    "run_id": a.run_id, "config": CONFIG, "session": "C", "probe_id": pid, "category": "SP",
                    "question": text, "expected": probes[pid]["pass_if"], "answer": tr["reply"], "auto_check": "",
                    "intent": tr["intent"], "action": tr.get("action"), "retrieved": tr.get("retrieved"),
                    "semantic_used": tr.get("semantic_used"), "episodes_used": tr.get("episodes_used"),
                    "memory_write": tr.get("memory_write"), "state": tr.get("state")}, default=str) + "\n")
        if a.part == 2:
            for r in bot.end_session():
                tf.write(json.dumps({"turn": plan[-1][0], "event": "reflection", "id": r["id"],
                                     "importance": r["importance"], "text": r["text"], "sources": r["sources"]}) + "\n")
                print(f"REFLECTION {r['id']}: {r['text']}")


if __name__ == "__main__":
    main()
