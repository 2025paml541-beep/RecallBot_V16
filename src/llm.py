"""Chat LLM wrapper (Ollama). One model for every configuration; every call is logged.

Decoding settings:
    TASK  - KB answers, recall answers, summaries: greedy (temperature 0) so grounded answers are
            reproducible across the three strategies and do not drift from the retrieved text.
    OPEN  - small talk, complaints, acknowledgements: temperature 0.7, top_p 0.9 for natural,
            less repetitive replies where there is no single correct answer.
"""
import time

import ollama

from call_logger import log_call
from config import CHAT_MODEL, CONTEXT_WINDOW

TASK = {"temperature": 0.0, "top_p": 1.0}
OPEN = {"temperature": 0.7, "top_p": 0.9}
MAX_REPLY = 300  # tokens reserved for the reply inside the context window


def chat(messages: list[dict], *, decoding: dict, call_type: str, ctx: dict,
         retrieved_tokens: int = 0, max_tokens: int = MAX_REPLY, fmt: str | None = None) -> str:
    start = time.time()
    extra = {"format": fmt} if fmt else {}
    r = ollama.chat(model=CHAT_MODEL, messages=messages, think=False, **extra,
                    options={**decoding, "num_ctx": CONTEXT_WINDOW, "num_predict": max_tokens, "seed": 7})
    log_call(ctx["config"], ctx["user"], ctx["session"], ctx["turn"], call_type, CHAT_MODEL,
             r.prompt_eval_count or 0, r.eval_count or 0, retrieved_tokens, start)
    return (r.message.content or "").strip()
