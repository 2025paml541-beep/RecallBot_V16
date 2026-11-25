"""Own Reciprocal Rank Fusion: RRF(d) = sum over rankers r of 1 / (k + rank_r(d)), rank from 1."""
from collections import defaultdict


def rrf_scores(rankings: list[list[str]], k: int = 60) -> dict[str, float]:
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        seen = set()
        for rank, doc_id in enumerate(ranking, start=1):
            if doc_id in seen:          # a ranker lists each item once
                continue
            seen.add(doc_id)
            scores[doc_id] += 1.0 / (k + rank)
    return dict(scores)


def rrf(rankings: list[list[str]], k: int = 60, top_n: int | None = None) -> list[tuple[str, float]]:
    """Fuse ranked id lists. Ties keep a deterministic order (by id) but share the same score."""
    fused = sorted(rrf_scores(rankings, k).items(), key=lambda x: (-x[1], x[0]))
    return fused[:top_n] if top_n else fused
