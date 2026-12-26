"""Hand-calculated rankings, independent fixed choice and paired cluster inference."""

import math

import numpy as np
import pytest

from adaptive_rag.evaluation.metrics import (
    METRICS,
    complete_matrix,
    paired_group_bootstrap,
    retrieval_metrics,
    select_fixed,
    summarize,
)
from adaptive_rag.retrieval.core import STRATEGIES


def rows_for(scores):
    return [
        {"query_id": q, "strategy_id": s, **{m: values[i] for m in METRICS}}
        for q, values in scores.items()
        for i, s in enumerate(STRATEGIES)
    ]


def test_binary_anchor_metrics_at_known_positions_and_unjudged():
    values = retrieval_metrics(["x", "target", "z", "a", "b", "c"], {"target": 1})
    assert values["recall_at_1"] == 0
    assert values["recall_at_5"] == values["recall_at_10"] == 1
    assert values["mrr_at_10"] == 0.5
    assert values["ndcg_at_5"] == pytest.approx(1 / math.log2(3))
    assert values["unjudged_at_5"] == 4
    absent = retrieval_metrics([str(i) for i in range(10)], {"target": 1})
    assert all(absent[m] == 0 for m in METRICS)
    at_ten = retrieval_metrics([str(i) for i in range(9)] + ["target"], {"target": 1})
    assert at_ten["mrr_at_10"] == 0.1 and at_ten["recall_at_10"] == 1
    assert at_ten["ndcg_at_5"] == at_ten["recall_at_5"] == 0


def test_graded_dcg_gain_and_invalid_or_zero_idcg_inputs():
    result = retrieval_metrics(["b", "a"], {"a": 3, "b": 2})
    assert result["ndcg_at_5"] == pytest.approx((3 + 7 / math.log2(3)) / (7 + 3 / math.log2(3)))
    for ranking, labels in [(["a", "a"], {"a": 1}), (["a"], {}), (["a"], {"a": 4})]:
        with pytest.raises(ValueError):
            retrieval_metrics(ranking, labels)


def test_validation_selection_is_independent_of_pilot_winner_and_keeps_all_ties():
    validation = rows_for({"v1": [0, 1, 0, 0], "v2": [0, 1, 0, 0]})
    fixed = select_fixed(validation, {"v1", "v2"})
    assert fixed["strategy_id"] == "dense"
    rows = rows_for({"p1": [1, 0, 1, 0], "p2": [0, 0, 0, 0]})
    queries = [{"query_id": q, "source_group": q, "query_type": "conceptual"} for q in ("p1", "p2")]
    summary, _ = summarize(rows, queries, fixed["strategy_id"], {"iterations": 2000, "seed": 42})
    assert summary["oracle_score"] == summary["oracle_gap"] == 0.5
    assert summary["best_fixed_score"] == 0
    assert summary["per_query"][0]["optimal_strategies"] == ["bm25", "hybrid_rrf"]
    assert len(summary["per_query"][1]["optimal_strategies"]) == 4
    assert summary["all_strategies_zero_queries"] == 1


def test_matrix_missing_duplicate_and_nan_rejected():
    rows = rows_for({"q": [0, 0, 0, 0]})
    assert select_fixed(rows, {"q"})["strategy_id"] == "bm25"
    for bad in (rows[:-1], rows + [rows[0]], [{**r, "ndcg_at_5": float("nan")} for r in rows]):
        with pytest.raises(ValueError):
            complete_matrix(bad, {"q"})


def test_cluster_bootstrap_preserves_pairing_and_query_weighting():
    # Unequal group sizes: either draw AA => 1, BB => 0, or AB => query mean 2/3.
    values = np.array([[1, 0], [1, 0], [0, 0]], dtype=float)
    ci, samples = paired_group_bootstrap(values, ["A", "A", "B"], 2000, 42)
    assert {round(r["oracle_gap"], 8) for r in samples} == {0, round(2 / 3, 8), 1}
    assert all(r["oracle_gap"] == r["oracle_score"] - r["best_fixed_score"] for r in samples)
    assert ci["intervals"]["oracle_gap"] == [0, 1]
    assert (ci, samples) == paired_group_bootstrap(values, ["A", "A", "B"], 2000, 42)
    zero, _ = paired_group_bootstrap(np.array([[0.5, 0.5]]), ["A"], 50, 42)
    assert zero["intervals"]["oracle_gap"] == [0, 0]
