"""Task 4(a): one ablation table for no_rag, hybrid, hybrid_sem and hybrid_mem, built only from the logs.

    python src/ablation_table.py --runs no_rag=r08 hybrid=r08 hybrid_sem=r08 hybrid_mem=r07

Per configuration (Sessions A and B together, 42 user turns):
- accuracy per probe category: judged `correct` from results/probe_results.csv when that run has been judged,
  otherwise the auto keyword check from results/probe_answers/ (the table says which one was used)
- mean input tokens per turn: input tokens of every LLM call made for a user turn (reply, summary, fact extraction,
  importance), divided by the number of user turns; the end-of-session reflection is counted in the total only
- median latency: per user turn, the sum of latency_ms of all calls logged for that turn (embedding, tools, LLM),
  over the turns that made at least one call (template-only booking steps make none and are not timed)
- total tokens: input + output of every LLM call of the run (embedding calls run locally and are listed apart)
Probe calls are logged under run id <run>p and are excluded from the token and latency numbers.
Writes results/task4_ablation.md.
"""
import argparse
import csv
import json
import statistics
from collections import defaultdict

from config import RESULTS_DIR, ROOT

CONFIGS = ["no_rag", "hybrid", "hybrid_sem", "hybrid_mem"]
CATEGORIES = ["R", "U", "S", "K", "E", "F", "N", "C"]
LLM_CALLS = {"chat", "summary", "extract", "importance", "reflect"}


def probe_rows(run, cfg):
    manual = RESULTS_DIR / "probe_results.csv"
    if manual.exists():
        rows = [r for r in csv.DictReader(open(manual)) if r["run_id"] == run and r["config"] == cfg]
        if rows:
            return {r["probe_id"]: (r["category"], int(r["correct"])) for r in rows}, \
                "/".join(sorted({r["judged_by"] for r in rows}))
    out = {}
    for s in "AB":
        f = RESULTS_DIR / "probe_answers" / f"{run}_{cfg}_{s}.jsonl"
        for r in map(json.loads, open(f)):
            out[r["probe_id"]] = (r["category"], r["auto_check"])
    return out, "auto"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="config=run_id for each of the four configurations")
    a = ap.parse_args()
    runs = dict(x.split("=") for x in a.runs)
    logs = [json.loads(line) for line in open(ROOT / "logs" / "calls.jsonl")]
    conv = json.loads((ROOT / "data" / "test_conversation.json").read_text())
    n_turns = len(conv["turns"])

    head = ["metric"] + CONFIGS
    rows, notes = defaultdict(dict), []
    for cfg in CONFIGS:
        run = runs[cfg]
        probes, judged = probe_rows(run, cfg)
        for cat in CATEGORIES:
            v = [c for k, (pc, c) in probes.items() if pc == cat]
            rows[f"accuracy {cat} ({len(v)})"][cfg] = f"{sum(v)}/{len(v)}"
        rows[f"accuracy all ({len(probes)})"][cfg] = f"{sum(c for _, c in probes.values())}/{len(probes)} " \
                                                    f"= {sum(c for _, c in probes.values()) / len(probes):.2f}"
        rows["probe judging"][cfg] = judged

        calls = [r for r in logs if r["run_id"] == run and r["config"] == cfg]
        turns = {(r["session"], r["turn"]) for r in calls}
        for sess in "AB":   # every user turn must be in the transcript (template-only turns make no logged call)
            tr = [t for t in map(json.loads, open(RESULTS_DIR / "transcripts" / f"{run}_{cfg}_{sess}.jsonl")) if "event" not in t]
            assert len(tr) == sum(t["session"] == sess for t in conv["turns"]), f"{cfg}/{run}/{sess}: incomplete transcript"
        llm = [r for r in calls if r["call_type"] in LLM_CALLS]
        per_turn_in = sum(r["input_tokens"] for r in llm if r["call_type"] != "reflect")
        lat = defaultdict(int)
        for r in calls:
            if r["call_type"] != "reflect":
                lat[(r["session"], r["turn"])] += r["latency_ms"]
        chat = [r for r in calls if r["call_type"] == "chat"]
        rows["LLM calls"][cfg] = f"{len(llm)} ({', '.join(f'{t} {sum(r['call_type'] == t for r in llm)}' for t in sorted(LLM_CALLS) if any(r['call_type'] == t for r in llm))})"
        rows["mean input tokens per turn (all LLM calls)"][cfg] = f"{per_turn_in / n_turns:.0f}"
        rows["mean input tokens per reply call"][cfg] = f"{statistics.mean(r['input_tokens'] for r in chat):.0f}" if chat else "-"
        rows["mean retrieved tokens per reply call (KB + memory)"][cfg] = f"{statistics.mean(r['retrieved_tokens'] for r in chat):.0f}" if chat else "-"
        rows["median latency per turn (ms)"][cfg] = f"{statistics.median(lat.values()):.0f} ({len(lat)} turns with calls)"
        rows["total tokens (LLM in + out)"][cfg] = f"{sum(r['input_tokens'] + r['output_tokens'] for r in llm):,}"
        rows["embedding tokens (local, not in total)"][cfg] = f"{sum(r['input_tokens'] for r in calls if r['call_type'] == 'embed'):,}"
        notes.append(f"{cfg}: run {run}, log rows {len(calls)}")

    md = ["# Task 4(a) ablation: one memory type added at a time (Sessions A + B, %d user turns)" % n_turns, "",
          "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += [f"| {k} | " + " | ".join(v.get(c, "-") for c in CONFIGS) + " |" for k, v in rows.items()]
    md += ["", "Probe categories: R recall of a fact, U updated fact, S state follow-up, K knowledge base, "
           "E episode, F forget, N not known (fallback), C twist C codes.", "",
           "Source: logs/calls.jsonl (" + "; ".join(notes) + "), results/probe_answers/, results/probe_results.csv.",
           "Reproduce: `python src/ablation_table.py --runs " + " ".join(f"{c}={runs[c]}" for c in CONFIGS) + "`"]
    out = RESULTS_DIR / "task4_ablation.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
