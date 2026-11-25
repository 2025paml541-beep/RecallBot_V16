"""BM25 tests. The CS4 worked example is REQUIRED by the brief (score 4.160 with the slide's inputs).

TODO (Karthikeyan): copy the exact inputs from the CS4 slide into CS4_BM25_TERMS below
(one dict per query term) and set CS4_IDF_VARIANT to the idf formula the slide uses.
Until then that test is skipped, and the submission checklist is NOT met.
"""
import math

import pytest

from bm25 import BM25, idf, term_score, tokenize

# ---- CS4 worked example (fill in from the slide) -----------------------------
CS4_K1 = 1.2
CS4_B = 0.75
CS4_IDF_VARIANT = "plus1"   # or "classic" -- whichever the slide uses
# Example shape: {"tf": 3, "df": 2, "N": 10, "dl": 120, "avgdl": 100}
CS4_BM25_TERMS: list[dict] = []
CS4_EXPECTED = 4.160


@pytest.mark.skipif(not CS4_BM25_TERMS, reason="CS4 slide inputs not entered yet")
def test_cs4_worked_example():
    total = sum(term_score(t["tf"], t["df"], t["N"], t["dl"], t["avgdl"],
                           CS4_K1, CS4_B, CS4_IDF_VARIANT) for t in CS4_BM25_TERMS)
    assert round(total, 3) == pytest.approx(CS4_EXPECTED, abs=1e-3)


# ---- Own sanity tests -------------------------------------------------------------
def test_term_score_by_hand():
    # N=4, df=1 -> idf = ln(1 + 3.5/1.5) = 1.20397; tf=2, dl=avgdl -> 2*2.2/3.2
    assert term_score(2, 1, 4, 10, 10) == pytest.approx(1.20397 * 4.4 / 3.2, abs=1e-4)


def test_idf_variants():
    assert idf(10, 2, "classic") == pytest.approx(math.log(8.5 / 2.5))
    assert idf(10, 2, "plus1") == pytest.approx(math.log(1 + 8.5 / 2.5))
    assert idf(2, 2, "plus1") > 0          # plus1 never goes negative
    assert idf(2, 2, "classic") < 0


def test_length_normalisation_prefers_shorter_doc():
    s_short = term_score(1, 1, 10, 50, 100)
    s_long = term_score(1, 1, 10, 200, 100)
    assert s_short > s_long


def test_codes_stay_whole_tokens():
    toks = tokenize("Outlook shows ERR-4012 after VPN-809 and 0x80070005")
    assert "err-4012" in toks and "vpn-809" in toks and "0x80070005" in toks
    assert "4012" in toks   # parts also emitted


def test_exact_code_ranks_first():
    docs = ["ERR-4012 means the mailbox is full; archive old mail.",
            "ERR-4021 means the licence expired; contact procurement.",
            "General email troubleshooting for Outlook clients."]
    bm = BM25(docs, ids=["a", "b", "c"])
    assert bm.search("what does ERR-4012 mean", k=1)[0][0] == "a"


def test_no_match_returns_empty():
    bm = BM25(["printer toner"], ids=["p"])
    assert bm.search("vpn token") == []
