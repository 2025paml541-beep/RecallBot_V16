"""Task 3(c)/(d) evidence from one hybrid_mem (or hybrid_sem) run, Sessions A and B. No LLM calls.

    python src/eval_memory.py --run-id r05 [--config hybrid_mem]

Writes results/task3_memory_<run>.md:
    - extraction precision / recall against the facts planted in data/test_conversation.json
      (a planted fact counts as found when an extracted record has the same key and its value matches)
    - every extracted record per turn, filler turns included
    - semantic store after Session B: current vs superseded records
    - forget: what was deleted at turn 24, and a scan of every file in memory/ for the forgotten value
    - reflections and the Session B turns whose prompt contained one
"""
import argparse
import json
import re

from config import MEMORY_DIR, RESULTS_DIR, ROOT

NUM_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5"}
NONE_WORDS = {"none", "no", "false", "not available", "n/a", "no company phone"}


def toks(s: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", s.lower()):
        w = NUM_WORDS.get(w, w)
        out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
    return out


def value_match(gold: str, got: str) -> bool:
    """Gold core = text before '(' or ','; every core token must appear in the extracted value.
    Digits are compared without spaces; 'none' matches its synonyms."""
    if gold.lower() == "none":
        return got.strip().lower() in NONE_WORDS
    if re.fullmatch(r"[\d ]+", gold):
        return re.sub(r"\D", "", gold) == re.sub(r"\D", "", got)
    core = re.split(r"[(,]", gold)[0]
    return toks(core) <= toks(got)


def load_traces(run, config):
    rows = []
    for s in "AB":
        f = RESULTS_DIR / "transcripts" / f"{run}_{config}_{s}.jsonl"
        if f.exists():
            rows += [json.loads(line) for line in open(f)]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", default="hybrid_mem")
    a = ap.parse_args()
    conv = json.loads((ROOT / "data" / "test_conversation.json").read_text())
    traces = load_traces(a.run_id, a.config)
    by_turn = {t["turn"]: t for t in traces if "event" not in t}
    gold = [(t["turn"], f["key"], f["value"]) for t in conv["turns"] for f in t.get("facts", [])]
    md = [f"# Task 3(c)/(d) memory evidence, run {a.run_id}, config {a.config}", ""]

    # ---- extraction precision / recall ---------------------------------------------------
    extracted = [(t, f["key"], f["value"]) for t, tr in sorted(by_turn.items())
                 for f in (tr.get("memory_write") or {}).get("extracted", [])]
    matched_gold, correct_ext = set(), set()
    for i, (gt, gk, gv) in enumerate(gold):
        for j, (et, ek, ev) in enumerate(extracted):
            if et == gt and ek == gk and value_match(gv, ev):
                matched_gold.add(i)
                correct_ext.add(j)
    p = len(correct_ext) / len(extracted) if extracted else 0.0
    r = len(matched_gold) / len(gold) if gold else 0.0
    md += ["## 3(c) Extraction precision and recall (against the planted facts)", "",
           f"- planted facts: {len(gold)} (turns {sorted({g[0] for g in gold})})",
           f"- extracted records: {len(extracted)}",
           f"- **precision = {len(correct_ext)}/{len(extracted)} = {p:.2f}**, **recall = {len(matched_gold)}/{len(gold)} = {r:.2f}**",
           "", "Rule: same turn, same key, and every token of the gold value (text before '(' or ',') appears in the "
           "extracted value; digits compared without spaces; 'none' matches its synonyms.", "",
           "| turn | tags | user text | extracted (key = value) | verdict |", "|---|---|---|---|---|"]
    tags = {t["turn"]: t["tags"] for t in conv["turns"]}
    for t, tr in sorted(by_turn.items()):
        ex = (tr.get("memory_write") or {}).get("extracted")
        if ex is None:
            cell, verdict = "(no extraction: forget turn)", ""
        elif not ex:
            cell = "-"
            verdict = "missed" if any(g[0] == t for g in gold) else "ok (nothing)"
        else:
            cell = "<br>".join(f"{f['key']} = {f['value']}" for f in ex)
            js = [j for j, e in enumerate(extracted) if e[0] == t]
            n_ok = sum(j in correct_ext for j in js)
            n_gold = sum(1 for g in gold if g[0] == t)
            verdict = f"{n_ok}/{len(js)} correct" + (f", {n_gold - sum(1 for i in matched_gold if gold[i][0] == t)} missed"
                                                      if n_gold > sum(1 for i in matched_gold if gold[i][0] == t) else "")
        md.append(f"| {t} | {','.join(tags.get(t, []))} | {tr['user'][:70]} | {cell} | {verdict} |")
    missed = [gold[i] for i in range(len(gold)) if i not in matched_gold]
    if missed:
        md += ["", "Missed planted facts: " + "; ".join(f"t{t} {k}={v}" for t, k, v in missed)]

    # ---- semantic store after the last session ----------------------------------------------
    folder = MEMORY_DIR / f"{a.run_id}_{a.config}"
    sem = json.loads((folder / "semantic.json").read_text())
    md += ["", "## 3(c) Semantic store on disk after the last session (`" + str(folder.relative_to(ROOT)) + "/semantic.json`)", "",
           "| id | key | value | source turn | status |", "|---|---|---|---|---|"]
    md += [f"| {x['id']} | {x['key']} | {x['value']} | {x['source_turn']} | {x['status']}"
           + (f" (by turn {x['superseded_by_turn']})" if x.get("superseded_by_turn") else "") + " |" for x in sem]
    ups = [(t, tr["memory_write"]["semantic"]) for t, tr in sorted(by_turn.items())
           if any(s_["superseded"] for s_ in (tr.get("memory_write") or {}).get("semantic", []))]
    md += ["", "Updates (an old record is marked superseded, never duplicated as current):"]
    md += [f"- turn {t}: " + "; ".join(f"{s_['added']} supersedes {', '.join(s_['superseded'])}" for s_ in ss if s_["superseded"])
           for t, ss in ups]

    # ---- forget ---------------------------------------------------------------------------
    fg = [tr for tr in by_turn.values() if tr.get("action") == "forget"]
    md += ["", "## 3(c)/(d) Forget request"]
    for tr in fg:
        md += [f"- turn {tr['turn']} \"{tr['user']}\": short-term history redacted turns {tr.get('redacted_turns')}; "
               f"long-term deleted {json.dumps(tr.get('long_term'))}"]
    forgotten = [f["value"] for t in conv["turns"] if "forget" in t for t2 in conv["turns"]
                 if t2["turn"] == t["forget"]["planted_turn"] for f in t2.get("facts", []) if f["key"] == t["forget"]["key"]]
    for v in forgotten:
        digits = re.sub(r"\D", "", v)
        hits = []
        for f in sorted(folder.iterdir()):
            if f.suffix == ".json":
                txt = f.read_text()
                if v in txt or (digits and digits in re.sub(r"\D", "", txt)):
                    hits.append(f.name)
        md.append(f"- scan of {folder.relative_to(ROOT)}/*.json after the restart for \"{v}\" (also without spaces): "
                  f"{'FOUND in ' + ', '.join(hits) if hits else 'not found in any file'}")
    eps = json.loads((folder / "episodes.json").read_text()) if (folder / "episodes.json").exists() else []
    if eps:
        md.append(f"- episodes on disk: {len(eps)}; turn 7 episode present: {any(e['id'] == 'EP-A07' for e in eps)}")

        # ---- episodic stream + reflections ---------------------------------------------------------
        md += ["", "## 3(d) Episodic stream (importance rated by the LLM, call_type=importance)", "",
               "| id | kind | ts | importance | text |", "|---|---|---|---|---|"]
        md += [f"| {e['id']} | {e['kind']} | {e['ts'][:16]} | {e['importance']} | {e['text'][:110]} |" for e in eps]
        refl = [e for e in eps if e["kind"] == "reflection"]
        md += ["", "### Reflections and where Session B used them"]
        for e in refl:
            used = [t for t, tr in sorted(by_turn.items()) if t >= 26 and
                    any(x["id"] == e["id"] for x in (tr.get("episodes_used") or []))]
            md.append(f"- **{e['id']}** (importance {e['importance']}, sources {e['sources']}): {e['text']}  \n"
                      f"  in the prompt of Session B turns: {used or 'none'}")
    out = RESULTS_DIR / f"task3_memory_{a.run_id}.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
