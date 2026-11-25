"""RRF tests. The CS4 example is REQUIRED: ranking A, B, C, D, then E and F tied, with k = 60.

TODO (Karthikeyan): copy the ranked lists from the CS4 slide into CS4_RANKINGS.
Until then that test is skipped, and the submission checklist is NOT met.
"""
import pytest

from rrf import rrf, rrf_scores

# Example shape: [["A", "B", ...], ["B", "A", ...]]
CS4_RANKINGS: list[list[str]] = []


def _check_abcd_ef_tie(rankings):
    fused = rrf(rankings, k=60)
    order = [d for d, _ in fused]
    scores = dict(fused)
    assert order[:4] == ["A", "B", "C", "D"]
    assert set(order[4:6]) == {"E", "F"}
    assert scores["E"] == pytest.approx(scores["F"])
    assert scores["D"] > scores["E"]


@pytest.mark.skipif(not CS4_RANKINGS, reason="CS4 slide rankings not entered yet")
def test_cs4_worked_example():
    _check_abcd_ef_tie(CS4_RANKINGS)


# ---- Own sanity tests (NOT the CS4 example) -----------------------------------
def test_own_example_same_shape():
    _check_abcd_ef_tie([
        ["A", "B", "C", "D", "E"],
        ["A", "B", "D", "C", "F"],
        ["A", "C", "B", "D"],
    ])


def test_formula():
    s = rrf_scores([["x", "y"], ["y"]], k=60)
    assert s["x"] == pytest.approx(1 / 61)
    assert s["y"] == pytest.approx(1 / 62 + 1 / 61)


def test_duplicate_in_one_list_counts_once():
    s = rrf_scores([["x", "x"]], k=60)
    assert s["x"] == pytest.approx(1 / 61)


def test_top_n():
    assert len(rrf([["a", "b", "c"]], top_n=2)) == 2
