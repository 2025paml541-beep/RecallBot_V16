"""Mandatory call log: one JSON line per LLM, embedding or tool call in logs/calls.jsonl.

Never edit or delete lines from the log. If a run goes wrong, start a new run_id.
"""
import datetime
import json
import os
import time
from contextlib import contextmanager

from config import LOG_FILE, VALID_CALL_TYPES, VALID_CONFIGS

RUN_ID = os.environ.get("RECALLBOT_RUN_ID", "r00")


def log_call(config, user, session, turn, call_type, model,
             input_tokens, output_tokens, retrieved_tokens, start, run_id=None):
    """Append one line to logs/calls.jsonl. `start` is time.time() taken just before the call."""
    if config not in VALID_CONFIGS:
        raise ValueError(f"unknown config {config!r}")
    if call_type not in VALID_CALL_TYPES:
        raise ValueError(f"unknown call_type {call_type!r}")
    if call_type == "tool":  # the brief: tool calls log 0 tokens and the measured latency
        input_tokens = output_tokens = 0
    rec = {
        "ts": datetime.datetime.now().astimezone().isoformat(timespec="milliseconds"),
        "run_id": run_id or RUN_ID,
        "config": config,
        "user": user,
        "session": session,
        "turn": turn,
        "call_type": call_type,
        "model": model,
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "retrieved_tokens": int(retrieved_tokens),
        "latency_ms": int((time.time() - start) * 1000),
    }
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


@contextmanager
def logged(config, user, session, turn, call_type, model, retrieved_tokens=0):
    """Context manager form. Set `out['input_tokens']` / `out['output_tokens']` inside the block.

        with logged("hybrid", "U1", "A", 3, "chat", CHAT_MODEL, rt) as out:
            resp = ollama.chat(...)
            out["input_tokens"] = resp["prompt_eval_count"]
            out["output_tokens"] = resp["eval_count"]
    """
    out = {"input_tokens": 0, "output_tokens": 0}
    start = time.time()
    try:
        yield out
    finally:
        log_call(config, user, session, turn, call_type, model,
                 out["input_tokens"], out["output_tokens"], retrieved_tokens, start)
