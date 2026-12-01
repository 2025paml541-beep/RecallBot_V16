"""Task 5(a): monthly token cost of trim and hybrid_mem at V16 scale, with and without prompt caching.

    python src/cost_estimate.py --runs trim=r04 hybrid_mem=r07

Assumptions (from the brief and Table 5): 5,000 daily users, one conversation per user per day, 42 user turns per
conversation (the test conversation), 30 days per month.
Measured: per user turn, the input and output tokens of every LLM call (reply, fact extraction, importance,
reflection) from logs/calls.jsonl, for the given run and config (probe calls, run id <run>p, are excluded). The log
counts come from the model's own tokenizer (Ollama prompt_eval_count / eval_count).
Prices: CS3 slide 17 row "GPT-4o (OpenAI)", per 1M tokens: input $2.50, output $10.00, cached input $1.25.
Caching rules: CS3 slide 18, minimum cacheable prompt 1,024 tokens (Claude Sonnet/Opus and OpenAI), 50% discount
on cached input (OpenAI). The fixed prefix of each call type is measured with the project tokenizer (src/tokens.py).
Embedding calls run locally (MiniLM) and are not priced.
Writes results/task5_cost.md.
"""
import argparse
import json
from collections import defaultdict

import dm
from config import RESULTS_DIR, ROOT, SKILLS_DIR
from memory import EXTRACT_PROMPT, IMPORTANCE_PROMPT, REFLECT_PROMPT
from tokens import count

USERS, DAYS, TURNS = 5000, 30, 42
PRICE = {"model": "GPT-4o (OpenAI), CS3 slide 17", "in": 2.50, "out": 10.00, "cached": 1.25}
MIN_CACHE = 1024
LLM_CALLS = ("chat", "summary", "extract", "importance", "reflect")


def prefixes(config):
    """Fixed prefix (identical for every user on a given day) of each call type, in tokens."""
    prompt_file = "system_prompt.v1.md" if config in dm.TASK2_CONFIGS else "system_prompt.v2.md"
    system = (SKILLS_DIR / prompt_file).read_text(encoding="utf-8")
    return {
        # the system message starts with the skill file and the date; "User id: U1" is the first per-user text
        "chat": (count(system + "\n\nToday is 2026-11-25."), f"skills/{prompt_file} + date line"),
        "summary": (count(dm.SUMMARY_PROMPT.split("{")[0]), "SUMMARY_PROMPT up to the first slot"),
        "extract": (count(EXTRACT_PROMPT.split("Message:")[0]), "EXTRACT_PROMPT up to the message"),
        "importance": (count(IMPORTANCE_PROMPT.split("Memory:")[0]), "IMPORTANCE_PROMPT up to the memory"),
        "reflect": (count(REFLECT_PROMPT.split("{date}")[0]), "REFLECT_PROMPT up to the date"),
    }


def cost(calls, prefix, *, cache, pad_to=None):
    """Monthly $ for one configuration. calls: {type: (n per turn, mean in, mean out)}."""
    total_in = total_cached = total_out = 0.0
    for t, (n, tin, tout) in calls.items():
        p = prefix[t][0]
        if pad_to and t == "chat" and p < pad_to:     # option: grow the fixed prefix to the cache minimum
            tin, p = tin + pad_to - p, pad_to
        cached = p if cache and p >= MIN_CACHE else 0
        monthly = n * TURNS * USERS * DAYS
        total_in += monthly * (tin - cached)
        total_cached += monthly * cached
        total_out += monthly * tout
    usd = (total_in * PRICE["in"] + total_cached * PRICE["cached"] + total_out * PRICE["out"]) / 1e6
    return usd, total_in + total_cached, total_cached, total_out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True, help="config=run_id, e.g. trim=r04 hybrid_mem=r07")
    a = ap.parse_args()
    runs = dict(x.split("=") for x in a.runs)
    logs = [json.loads(line) for line in open(ROOT / "logs" / "calls.jsonl")]
    conv = json.loads((ROOT / "data" / "test_conversation.json").read_text())

    md = ["# Task 5(a) token economics: monthly cost at V16 scale", "",
          f"{USERS:,} daily users x 1 conversation/day x {TURNS} user turns x {DAYS} days = "
          f"{USERS * DAYS:,} conversations, {USERS * DAYS * TURNS:,} user turns per month.",
          f"Price row: **{PRICE['model']}**: input ${PRICE['in']:.2f}, output ${PRICE['out']:.2f}, cached input "
          f"${PRICE['cached']:.2f} per 1M tokens. Cache minimum {MIN_CACHE:,} tokens, 50% off cached input (CS3 slide 18).", ""]
    rows = []
    for cfg, run in runs.items():
        calls = [r for r in logs if r["run_id"] == run and r["config"] == cfg and r["call_type"] in LLM_CALLS]
        sessions = sorted({r["session"] for r in calls})
        n_turns = sum(1 for t in conv["turns"] if t["session"] in sessions)
        by = defaultdict(list)
        for r in calls:
            by[r["call_type"]].append(r)
        per_turn = {t: (len(v) / n_turns, sum(r["input_tokens"] for r in v) / len(v),
                        sum(r["output_tokens"] for r in v) / len(v)) for t, v in by.items()}
        pre = prefixes(cfg)
        md += [f"## {cfg} (run {run}, sessions {'+'.join(sessions)}, {n_turns} user turns, {len(calls)} LLM calls)", "",
               "| call type | calls per user turn | mean input tokens | mean output tokens | fixed prefix tokens | prefix | cacheable (>= 1,024)? |",
               "|---|---|---|---|---|---|---|"]
        md += [f"| {t} | {n:.2f} | {tin:.0f} | {tout:.0f} | {pre[t][0]} | {pre[t][1]} | {'yes' if pre[t][0] >= MIN_CACHE else 'no'} |"
               for t, (n, tin, tout) in sorted(per_turn.items())]
        tin_turn = sum(n * tin for n, tin, _ in per_turn.values())
        tout_turn = sum(n * tout for n, _, tout in per_turn.values())
        md += ["", f"Per user turn: {tin_turn:.0f} input + {tout_turn:.0f} output tokens; per conversation "
               f"({TURNS} turns): {tin_turn * TURNS:,.0f} input + {tout_turn * TURNS:,.0f} output.", ""]
        for name, kw in [("no caching", dict(cache=False)),
                         ("with caching, prompts as they are", dict(cache=True)),
                         (f"with caching, reply prefix grown to {MIN_CACHE:,} tokens", dict(cache=True, pad_to=MIN_CACHE))]:
            usd, tin_m, cached_m, tout_m = cost(per_turn, pre, **kw)
            rows.append((cfg, name, tin_m, cached_m, tout_m, usd))

    md += ["## Monthly cost", "", "| config | scenario | input tokens / month | of which cached | output tokens / month | cost / month (USD) |",
           "|---|---|---|---|---|---|"]
    md += [f"| {c} | {n} | {ti / 1e6:,.1f} M | {ca / 1e6:,.1f} M | {to / 1e6:,.1f} M | ${u:,.0f} |" for c, n, ti, ca, to, u in rows]
    p = {cfg: prefixes(cfg)["chat"][0] for cfg in runs}
    md += ["", "Break-even for growing the prefix: a reply prefix of P tokens costs P x $2.50 uncached; grown to 1,024 and "
           f"cached it costs 1,024 x $1.25, so padding only pays when P > 512. Our reply prefixes: "
           + ", ".join(f"{c} {v}" for c, v in p.items()) + " tokens.",
           "", "Reproduce: `python src/cost_estimate.py --runs " + " ".join(f"{c}={r}" for c, r in runs.items()) + "`"]
    out = RESULTS_DIR / "task5_cost.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
