"""Dense, BM25 and hybrid (RRF) retrieval over the KB index. All ranking logic is our own.

search_kb(query) is the tool the dialogue manager calls.
"""
import json
import time

import numpy as np

from bm25 import BM25
from call_logger import log_call
from config import INDEX_DIR, RRF_K
from embedder import embed
from index_kb import index_text
from rrf import rrf


class KBRetriever:
    def __init__(self, size: int, exclude_superseded: bool = True, pool: int = 20):
        self.size = size
        self.vecs = np.load(INDEX_DIR / f"kb_{size}.npy")
        with open(INDEX_DIR / f"kb_{size}_meta.jsonl", encoding="utf-8") as f:
            self.meta = [json.loads(line) for line in f]
        self.ids = [m["chunk_id"] for m in self.meta]
        self.by_id = {m["chunk_id"]: m for m in self.meta}
        self.bm25 = BM25([index_text(m) for m in self.meta], ids=self.ids)
        # Metadata filter (CS4 stale-chunk fix): superseded versions never reach the ranking.
        self.allowed = np.array([not (exclude_superseded and m["status"] == "superseded") for m in self.meta])
        self.pool = pool

    # ---- single methods -------------------------------------------------------------
    def dense(self, query: str, k: int = 5, qvec: np.ndarray | None = None, **log) -> list[tuple[str, float]]:
        if qvec is None:
            qvec = embed([query], config=log.get("config", "hybrid"), user=log.get("user", "system"),
                         session=log.get("session", "-"), turn=log.get("turn", 0))[0]
        sims = self.vecs @ qvec                      # cosine, vectors are normalised
        sims = np.where(self.allowed, sims, -np.inf)
        order = np.argsort(-sims)[:k]
        return [(self.ids[i], float(sims[i])) for i in order if np.isfinite(sims[i])]

    def sparse(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        hits = self.bm25.search(query, k=len(self.ids))
        allowed = {self.ids[i] for i in np.flatnonzero(self.allowed)}
        return [h for h in hits if h[0] in allowed][:k]

    def hybrid(self, query: str, k: int = 5, qvec: np.ndarray | None = None, **log) -> list[tuple[str, float]]:
        d = [cid for cid, _ in self.dense(query, self.pool, qvec=qvec, **log)]
        s = [cid for cid, _ in self.sparse(query, self.pool)]
        return rrf([d, s], k=RRF_K, top_n=k)

    def search(self, method: str, query: str, k: int = 5, qvec=None, **log):
        if method == "dense":
            return self.dense(query, k, qvec=qvec, **log)
        if method == "bm25":
            return self.sparse(query, k)
        if method == "hybrid":
            return self.hybrid(query, k, qvec=qvec, **log)
        raise ValueError(method)


_default: KBRetriever | None = None


def search_kb(query: str, k: int = 3, size: int = 128, *, config="hybrid", user="U1", session="A", turn=0):
    """Tool: hybrid search over the KB. Returns chunk dicts with their score, newest version only."""
    global _default
    if _default is None or _default.size != size:
        _default = KBRetriever(size)
    start = time.time()
    hits = _default.hybrid(query, k, config=config, user=user, session=session, turn=turn)
    log_call(config, user, session, turn, "tool", "search_kb", 0, 0, 0, start)
    return [dict(_default.by_id[cid], score=score) for cid, score in hits]
