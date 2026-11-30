"""Probe judging -> results/probe_results.csv (judged_by = manual by default, or --judged-by).

Step 1:  python src/judge_probes.py export --run-id r04
         writes results/probe_review_<run>.csv: one row per probe answer with the expected answer and
         an automatic keyword check (auto_check) as a hint. The `correct` column is left EMPTY.
Step 2:  open the CSV, read each answer, type 1 or 0 in `correct`.
Step 3:  python src/judge_probes.py finalize --run-id r04
         appends the judged rows to results/probe_results.csv and prints accuracy per strategy.
"""
import argparse
import csv
import json

from config import RESULTS_DIR

FIELDS = ["run_id", "config", "probe_id", "category", "expected", "answer", "correct", "judged_by"]


def export(run_id):
    rows = []
    for f in sorted((RESULTS_DIR / "probe_answers").glob(f"{run_id}_*.jsonl")):
        rows += [json.loads(line) for line in open(f)]
    out = RESULTS_DIR / f"probe_review_{run_id}.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["run_id", "config", "probe_id", "category", "question", "expected",
                                           "answer", "auto_check", "correct"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in w.fieldnames} | {"correct": ""})
    print(f"wrote {out} ({len(rows)} rows); fill the `correct` column with 1/0, then run finalize")


def finalize(run_id, judged_by="manual"):
    src = RESULTS_DIR / f"probe_review_{run_id}.csv"
    rows = list(csv.DictReader(open(src)))
    missing = [r["probe_id"] + "/" + r["config"] for r in rows if r["correct"].strip() not in ("0", "1")]
    if missing:
        raise SystemExit(f"`correct` not filled for: {', '.join(missing)}")
    dest = RESULTS_DIR / "probe_results.csv"
    new = not dest.exists()
    with open(dest, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in FIELDS if k in r} | {"correct": int(r["correct"]), "judged_by": judged_by})
    by = {}
    for r in rows:
        by.setdefault(r["config"], []).append(int(r["correct"]))
    for cfg, v in by.items():
        print(f"{cfg}: {sum(v)}/{len(v)} correct")
    checked = [r for r in rows if r["auto_check"] != ""]   # surprise probes have no keyword check
    agree = sum(int(r["correct"]) == int(r["auto_check"]) for r in checked)
    print(f"auto_check agreed with {judged_by} judging on {agree}/{len(checked)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["export", "finalize"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--judged-by", default="manual", help="who filled `correct` (recorded in probe_results.csv)")
    a = ap.parse_args()
    export(a.run_id) if a.mode == "export" else finalize(a.run_id, a.judged_by)
