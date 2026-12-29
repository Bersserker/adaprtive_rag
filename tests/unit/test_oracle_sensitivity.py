"""Hand-calculated complete-query Oracle tests, independent of production artifacts."""

import math

import pytest

from adaptive_rag.evaluation.sensitivity import (
    STRATEGIES,
    aggregate,
    bootstrap,
    compare_rows,
    human_regret,
    ndcg,
    opt,
)


def test_ndcg_gain_pool_and_missing():
    pool = dict(zip("abcdef", [3, 0, 0, 0, 0, 2], strict=True))
    expected = 7 / (7 + 3 / math.log2(3))
    assert ndcg(list("abcde"), pool) == pytest.approx(expected)
    with pytest.raises(ValueError, match="Incomplete"):
        ndcg(list("abcde"), {"a": 3})
    with pytest.raises(ValueError, match="Complete"):
        ndcg(list("abcde"), {**pool, "f": None})
    assert ndcg(list("abcde"), dict.fromkeys("abcde", 0)) is None


def test_ties_regret_and_paired_comparison():
    h = {
        "q1": dict(zip(STRATEGIES, [1, 0.5, 1, 0], strict=True)),
        "q2": dict(zip(STRATEGIES, [0, 0.5, 0, 0.5], strict=True)),
    }
    a = {q: dict(zip(STRATEGIES, [0, 1, 1, 0], strict=True)) for q in h}
    summary, _ = aggregate(h, sorted(h))
    assert summary["gap"] == 0.5
    assert summary["unique_wins"]["bm25"] == 0
    assert summary["inclusive_optimal_wins"]["bm25"] == 1
    assert sum(summary["unique_wins"].values()) == 0
    assert opt(h["q1"]) == ["bm25", "hybrid_rrf"]
    r, _ = human_regret(h, a, sorted(h))
    assert r["human_selected"] == 0.5
    assert r["regret"] == 0.25
    assert r["human_tie_best"] == 0.75
    assert r["human_tie_worst"] == 0.25
    assert len(r["all_24_tie_orders"]) == 24
    c, _ = compare_rows(h, a, sorted(h))
    assert c["gap_delta_left_minus_right"] == -0.5
    assert c["mean_jaccard"] == pytest.approx(1 / 3)
    assert c["unique_change_rate_among_both_unique"] is None
    assert aggregate(h, ["q1"])[0]["status"] == "insufficient_coverage"


def test_query_paired_bootstrap_exact_and_reproducible():
    ci, replicates = bootstrap([[1, 1], [3, 3]])
    assert bootstrap([[1, 1], [3, 3]]) == (ci, replicates)
    assert all(r[0] == r[1] for r in replicates)
    assert ci == [[1, 3], [1, 3]]
    with pytest.raises(ValueError):
        bootstrap([[1]])
