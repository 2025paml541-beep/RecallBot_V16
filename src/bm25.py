"""Own BM25 implementation (rank_bm25 is banned for core logic).

score(q, d) = sum over query terms t of
    idf(t) * tf(t,d) * (k1 + 1) / (tf(t,d) + k1 * (1 - b + b * |d| / avgdl))

Two idf variants are offered because textbooks differ:
    "classic": ln((N - n + 0.5) / (n + 0.5))
    "plus1"  : ln(1 + (N - n + 0.5) / (n + 0.5))   (Lucene; never negative)
Use the one the CS4 slide uses for the 4.160 worked example (see tests/test_bm25.py).
"""
import math
import re
from collections import Counter

STOPWORDS = frozenset("""
a an and are as at be by can do does for from has have how i if in is it its me my
of on or our please the their there this to was what when where which who why will
with you your we us should would could not no yes
""".split())

# A code such as ERR-4012, P1, KB-0042, VPN-ERR-809 or 0x80070005 stays one token.
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-_./][a-z0-9]+)*")


def tokenize(text: str, keep_code_parts: bool = True) -> list[str]:
    """Lowercase, keep codes whole, drop stop words.

    With keep_code_parts, 'err-4012' also emits 'err' and '4012', so a user who types
    'error 4012' still overlaps with the document token.
    """
    out = []
    for tok in _TOKEN_RE.findall(text.lower()):
        if tok in STOPWORDS:
            continue
        out.append(tok)
        if keep_code_parts and re.search(r"[-_./]", tok):
            out.extend(p for p in re.split(r"[-_./]", tok) if p and p not in STOPWORDS)
    return out


def idf(N: int, n: int, variant: str = "plus1") -> float:
    ratio = (N - n + 0.5) / (n + 0.5)
    if variant == "classic":
        return math.log(ratio)
    if variant == "plus1":
        return math.log(1 + ratio)
    raise ValueError(f"unknown idf variant {variant!r}")


def term_score(tf: float, df: int, N: int, dl: float, avgdl: float,
               k1: float = 1.2, b: float = 0.75, idf_variant: str = "plus1") -> float:
    """BM25 contribution of a single term. Exposed so the CS4 worked example can be tested."""
    if tf == 0:
        return 0.0
    norm = tf + k1 * (1 - b + b * dl / avgdl)
    return idf(N, df, idf_variant) * tf * (k1 + 1) / norm


class BM25:
    def __init__(self, docs: list[str], ids: list[str] | None = None,
                 k1: float = 1.2, b: float = 0.75, idf_variant: str = "plus1",
                 tokenizer=tokenize):
        self.k1, self.b, self.idf_variant, self.tokenizer = k1, b, idf_variant, tokenizer
        self.ids = list(ids) if ids is not None else [str(i) for i in range(len(docs))]
        self.tfs = [Counter(tokenizer(d)) for d in docs]
        self.lens = [sum(c.values()) for c in self.tfs]
        self.N = len(docs)
        self.avgdl = (sum(self.lens) / self.N) if self.N else 0.0
        self.df = Counter()
        for c in self.tfs:
            self.df.update(c.keys())

    def score(self, query: str, i: int) -> float:
        tf = self.tfs[i]
        return sum(
            term_score(tf[t], self.df[t], self.N, self.lens[i], self.avgdl,
                       self.k1, self.b, self.idf_variant)
            for t in set(self.tokenizer(query)) if t in tf
        )

    def search(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        scored = [(self.ids[i], self.score(query, i)) for i in range(self.N)]
        scored = [s for s in scored if s[1] > 0]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:k]
