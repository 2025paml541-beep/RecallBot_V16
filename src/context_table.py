"""Task 3(e): context-assembly table for one Session B turn, from the transcript trace (tokens measured with
tiktoken cl100k_base when the prompt was built). No LLM calls.

    python src/context_table.py --run-id r06 --turn 32
"""
import argparse
import json

from config import CONTEXT_WINDOW, RESULTS_DIR
from llm import MAX_REPLY

ROWS = [  # component, memory type, home, what it holds
    ("system_and_instructions", "procedural", "external file (skills/system_prompt.v2.md) read into the prompt",
     "persona, scope, grounding rules, fallback sentence, output format; date, user id; per-turn instruction"),
    ("tools", "-", "external (run by the dialogue manager)",
     "no tool schemas are sent; search_kb / get_ticket / book_slot are called by dm.py and their results enter as "
     "retrieved knowledge or templates"),
    ("long_term_memory", "semantic + episodic", "external (memory/<run>_hybrid_mem/*.json + vectors), retrieved",
     "top-5 current user facts [SEM-..], top-3 episodes or reflections [EP-.. / RF-..]"),
    ("conversation_history", "short-term (working)", "model-native (the prompt)", "last k=6 exchanges of this session"),
    ("retrieved_knowledge", "semantic (domain KB)", "external (index/kb_128.npy + BM25), retrieved",
     "top-3 hybrid chunks with [doc_id@version#chunk] ids"),
    ("current_task", "short-term (dialogue state)", "model-native (the prompt)", "dialogue state line + the user's question"),
    ("message_overhead", "-", "-", "4 tokens per chat message (role markers)"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", default="hybrid_mem")
    ap.add_argument("--turn", type=int, default=32)
    a = ap.parse_args()
    f = RESULTS_DIR / "transcripts" / f"{a.run_id}_{a.config}_B.jsonl"
    tr = next(t for t in map(json.loads, open(f)) if t.get("turn") == a.turn and "event" not in t)
    c = tr["components"]
    total = sum(c.values())
    md = [f"# Task 3(e) context assembly, run {a.run_id}, {a.config}, Session B turn {a.turn}", "",
          f"User: \"{tr['user']}\"  (intent `{tr['intent']}`, action `{tr.get('action')}`)", "",
          "| component | tokens | memory type | home | content |", "|---|---|---|---|---|"]
    md += [f"| {name} | {c.get(name, 0)} | {mt} | {home} | {what} |" for name, mt, home, what in ROWS]
    md += [f"| **total prompt** | **{total}** | | | (builder estimate {tr['prompt_tokens_est']}) |",
           f"| reply reserved | {MAX_REPLY} | | | |",
           f"| **context window** | **{CONTEXT_WINDOW}** | | | headroom {CONTEXT_WINDOW - MAX_REPLY - total} tokens |", "",
           "Cited IDs placed in the prompt:",
           f"- knowledge chunks: {', '.join(tr.get('retrieved') or []) or '-'}",
           f"- semantic records: {', '.join(r['id'] + ' (' + r['key'] + ')' for r in tr.get('semantic_used') or []) or '-'}",
           f"- episodes / reflections: {', '.join(r['id'] for r in tr.get('episodes_used') or []) or '-'}",
           f"- history turns: {tr.get('history_turns')}, cut: {tr.get('cut_turns')}, memories cut: {tr.get('cut_memories')}",
           "", "Reply:", "", "> " + tr["reply"].replace("\n", "\n> ")]
    out = RESULTS_DIR / f"task3_context_{a.run_id}_t{a.turn}.md"
    out.write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
