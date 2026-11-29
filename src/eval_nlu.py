"""Task 2(a): NLU accuracy on held-out labelled utterances (data/nlu_labelled.json).

    python src/eval_nlu.py        -> results/nlu_accuracy.md
"""
import datetime as dt
import json

import nlu
from config import RESULTS_DIR, ROOT
from state import DialogueState

TODAY = dt.date(2026, 11, 25)


def state_for(context: str) -> DialogueState:
    s = DialogueState()
    if context in ("booking", "confirm"):
        s.active_task = "book_slot"
        s.slots = {"slot_type": "REPAIR"}
    if context == "confirm":
        s.awaiting_confirmation = True
    if context == "after_vpn_code":
        s.last_code, s.last_code_family, s.last_query = "VPN-ERR-691", "VPN-ERR", "What does VPN-ERR-691 mean?"
    return s


def main():
    items = json.loads((ROOT / "data" / "nlu_labelled.json").read_text())["utterances"]
    rows, intent_ok, ent_ok, ent_total = [], 0, 0, 0
    for u in items:
        p = nlu.parse(u["text"], state_for(u["context"]), TODAY)
        i_ok = p["intent"] == u["intent"]
        intent_ok += i_ok
        misses = []
        for k, v in u["entities"].items():
            ent_total += 1
            got = p["entities"].get(k)
            hit = (set(v) <= set(got or [])) if isinstance(v, list) else got == v
            ent_ok += hit
            if not hit:
                misses.append(f"{k}: expected {v}, got {got}")
        rows.append(f"| {u['id']} | {u['text']} | {u['intent']} | {p['intent']} | {'ok' if i_ok else 'WRONG'} | {'; '.join(misses)} |")
    n = len(items)
    out = [f"# NLU accuracy (rules + regex), {n} held-out utterances\n",
           f"- Intent accuracy: **{intent_ok}/{n} = {intent_ok / n:.0%}**",
           f"- Entity accuracy (labelled entities): **{ent_ok}/{ent_total} = {ent_ok / ent_total:.0%}**\n",
           "| id | utterance | gold intent | predicted | intent | entity misses |", "|---|---|---|---|---|---|", *rows]
    (RESULTS_DIR / "nlu_accuracy.md").write_text("\n".join(out) + "\n")
    print("\n".join(out[:3]))
    print("\n".join(r for r in rows if "WRONG" in r or r.rstrip(" |").endswith(("None", "]"))))


if __name__ == "__main__":
    main()
