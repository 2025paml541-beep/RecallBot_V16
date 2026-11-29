"""Task 2(b): input tokens per turn for full / trim / summary, drawn only from logs/calls.jsonl.

    python src/plot_tokens.py --run-id r04

Writes results/plots/task2_input_tokens_<run>.png and results/task2_tokens_<run>.md
(totals include the extra summary calls).
"""
import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from config import LOG_FILE, RESULTS_DIR  # noqa: E402

STRATEGIES = ["full", "trim", "summary"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--session", default="A")
    a = ap.parse_args()
    df = pd.DataFrame(json.loads(line) for line in open(LOG_FILE))
    df = df[(df.run_id == a.run_id) & (df.session == a.session) & (df.config.isin(STRATEGIES))]
    llm = df[df.call_type.isin(["chat", "summary"])]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for cfg, marker in zip(STRATEGIES, "o^s"):
        chat = llm[(llm.config == cfg) & (llm.call_type == "chat")].groupby("turn").input_tokens.sum()
        ax.plot(chat.index, chat.values, marker=marker, label=f"{cfg} (chat)")
    summ = llm[(llm.config == "summary") & (llm.call_type == "summary")].groupby("turn").input_tokens.sum()
    ax.bar(summ.index, summ.values, alpha=0.3, color="grey", label="summary calls (extra)")
    ax.set_xlabel("user turn (Session A)")
    ax.set_ylabel("input tokens per call")
    ax.set_title(f"Input tokens per turn by short-term memory strategy (run {a.run_id}, from calls.jsonl)")
    ax.legend()
    ax.grid(alpha=0.3)
    (RESULTS_DIR / "plots").mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / "plots" / f"task2_input_tokens_{a.run_id}.png"
    fig.tight_layout()
    fig.savefig(out, dpi=150)

    rows = ["| strategy | chat calls | chat input | chat output | summary calls | summary input | summary output | total tokens | mean chat input/call |",
            "|---|---|---|---|---|---|---|---|---|"]
    for cfg in STRATEGIES:
        c = llm[(llm.config == cfg) & (llm.call_type == "chat")]
        s = llm[(llm.config == cfg) & (llm.call_type == "summary")]
        total = int(c.input_tokens.sum() + c.output_tokens.sum() + s.input_tokens.sum() + s.output_tokens.sum())
        rows.append(f"| {cfg} | {len(c)} | {c.input_tokens.sum()} | {c.output_tokens.sum()} | {len(s)} | "
                    f"{s.input_tokens.sum()} | {s.output_tokens.sum()} | {total} | {c.input_tokens.mean():.0f} |")
    md = f"# Task 2(b) token totals, run {a.run_id}, Session {a.session} (from logs/calls.jsonl)\n\n" + "\n".join(rows) + "\n"
    (RESULTS_DIR / f"task2_tokens_{a.run_id}.md").write_text(md)
    print(md)
    print("plot:", out)


if __name__ == "__main__":
    main()
