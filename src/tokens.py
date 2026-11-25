"""Token counting with one tokenizer for chunking, budgets and logs."""
from functools import lru_cache

import tiktoken

from config import TOKENIZER


@lru_cache(maxsize=1)
def _enc():
    return tiktoken.get_encoding(TOKENIZER)


def encode(text: str) -> list[int]:
    return _enc().encode(text)


def decode(ids: list[int]) -> str:
    return _enc().decode(ids)


def count(text: str) -> int:
    return len(encode(text))
