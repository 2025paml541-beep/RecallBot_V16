"""RRF tests, including the CS4 example required by the brief: A, B, C, D, then E and F tied, k = 60.

CS4-RetrievalSystems slides 45-46: dense ranking A, C, B, E, D; sparse (BM25) ranking B, A, D, F, C.
"""
import pytest

from rrf import rrf, rrf_scores

CS4_RANKINGS = [
    ["A", "C", "B", "E", "D"],   # dense
    ["B", "A", "D", "F", "C"],   # sparse (BM25)
]
CS4_SCORES = {"A": 0.03252, "B": 0.03226, "C": 0.03151, "D": 0.03125, "E": 0.01562, "F": 0.01562}


def _check_abcd_ef_tie(rankings):
    fused = rrf(rankings, k=60)
    order = [d for d, _ in fused]
    scores = dict(fused)
    assert order[:4] == ["A", "B", "C", "D"]
    assert set(order[4:6]) == {"E", "F"}
    assert scores["E"] == pytest.approx(scores["F"])
    assert scores["D"] > scores["E"]


def test_cs4_worked_example():
    _check_abcd_ef_tie(CS4_RANKINGS)


def test_cs4_scores_match_slide():
    scores = rrf_scores(CS4_RANKINGS, k=60)
    for doc, expected in CS4_SCORES.items():
        assert scores[doc] == pytest.approx(expected, abs=1e-5)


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
