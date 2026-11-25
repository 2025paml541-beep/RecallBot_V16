"""Sentence embeddings with all-MiniLM-L6-v2 (384-d, mean pooling, L2-normalised).

Vectors are L2-normalised, so cosine similarity == dot product.
Every call is logged to logs/calls.jsonl with call_type="embed".
"""
import time
from functools import lru_cache

import numpy as np

import tokens
from call_logger import log_call
from config import EMBED_MODEL


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBED_MODEL, device="cpu")


def model_info() -> dict:
    m = _model()
    pooling = next((mod for mod in m if mod.__class__.__name__ == "Pooling"), None)
    mode = getattr(pooling, "pooling_mode", None) or "unknown"
    dim = m.get_embedding_dimension() if hasattr(m, "get_embedding_dimension") else m.get_sentence_embedding_dimension()
    return {"model": EMBED_MODEL, "dim": dim,
            "pooling": mode, "normalised": True, "max_seq_length": m.max_seq_length}


def embed(texts: list[str], *, config: str, user: str = "system", session: str = "-",
          turn: int = 0, batch_size: int = 32) -> np.ndarray:
    start = time.time()
    vecs = _model().encode(texts, batch_size=batch_size, normalize_embeddings=True,
                           convert_to_numpy=True, show_progress_bar=False)
    log_call(config, user, session, turn, "embed", EMBED_MODEL,
             sum(tokens.count(t) for t in texts), 0, 0, start)
    return vecs.astype(np.float32)
