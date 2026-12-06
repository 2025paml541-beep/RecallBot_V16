"""Rebuild the r18 console output exactly as run_session.py printed it, from the transcripts and probe answers."""
import json, re, sys
R = sys.argv[1]
conv = json.load(open(f"{R}/data/test_conversation.json"))
probes = json.load(open(f"{R}/data/probes.json"))["probes"]
for S, lo, hi in (("A", 1, 25), ("B", 26, 42)):
    tag = f"r18_hybrid_mem_{S}"
    tr = [json.loads(l) for l in open(f"{R}/results/transcripts/{tag}.jsonl")]
    pa = {r["probe_id"]: r for r in map(json.loads, open(f"{R}/results/probe_answers/{tag}.jsonl"))}
    out = []
    n_sem, n_epi = (0, 0) if S == "A" else (9, 26)
    out.append(f"[{tag}] long-term memory from disk: {n_sem} semantic records, {n_epi} episodes (memory/r18_hybrid_mem)")
    out.append(f"[{tag}] skills: PROMPT, TASK")
    for t in tr:
        if t.get("event") == "reflection":
            out.append(f"[{tag}] REFLECTION {t['id']} (imp {t['importance']}): {t['text']}")
            continue
        out.append(f"[{tag}] t{t['turn']:02d} {t['intent']:<15} {t.get('action', ''):<24} "
                   f"{re.sub(chr(10), ' / ', t['reply'])[:110]}")
        for p in [p for p in probes if p["ask_after_turn"] == t["turn"] and lo <= p["ask_after_turn"] <= hi]:
            r = pa[p["probe_id"]]
            out.append(f"    PROBE {p['probe_id']} auto={r['auto_check']} :: {r['answer'][:110]!r}")
    open(f"{sys.argv[2]}/console_{S}.txt", "w").write("\n".join(out) + "\n")
    print(len(out), "lines", S)
