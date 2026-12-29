"""Hand-calculated diagnostics, never reads scientific held-out data or fits models."""

import math

import numpy as np
import pytest

try:
    from adaptive_rag.routing import diagnostics as d
except ModuleNotFoundError as exc:
    if exc.name in {"scipy", "sklearn"}:
        pytest.skip("Stage4.2 uses the existing .venv-router", allow_module_level=True)
    raise


def fixture_row(qid, scores, predicted):
    selected = d.STRATEGIES[int(np.argmax(predicted))]
    fixed, oracle = scores[-1], max(scores)
    value = scores[d.STRATEGIES.index(selected)]
    features = dict(
        zip(
            (*d.STRUCTURAL, *d.PATTERNS, *d.WORDS, "question_word"),
            d.technical("What is YAML?", 6),
            strict=True,
        )
    )
    row = {
        "query_id": qid,
        "query_text": "What is YAML?",
        "source_group": qid,
        "source_component": qid,
        "query_type": "fixture",
        **features,
        "selected_strategy": selected,
        "fixed_score": fixed,
        "router_score": value,
        "oracle_score": oracle,
        "oracle_gap": oracle - fixed,
        "regret": oracle - value,
        "delta": value - fixed,
        "switch_class": d.switch_class(selected, value - fixed),
        "optimal_set": d.near_set(scores),
        "all_zero_at_5": oracle == 0,
        "unique_optimum": len(d.near_set(scores)) == 1,
        "missed_opportunity": oracle > fixed and oracle > value,
        "no_switch_missed": selected == d.STRATEGIES[-1] and oracle > fixed,
        "high_gap": oracle - fixed >= 0.1 - 1e-12,
        "predicted_top_margin": sorted(predicted)[-1] - sorted(predicted)[-2],
        "predicted_selected_gain": max(predicted) - predicted[-1],
        "actual_best_alternative_gain": max(scores[:3]) - fixed,
        "predicted_best_alternative_gain": max(predicted[:3]) - predicted[-1],
        "word_bin": "short",
        "char_bin": "short",
        "token_bin": "short",
        "predicted_margin_bin": "low",
    }
    for i, s in enumerate(d.STRATEGIES):
        row["actual_" + s] = scores[i]
        row["predicted_" + s] = predicted[i]
        row["anchor_rank_" + s] = 1 if scores[i] else None
    return row


@pytest.fixture
def rows():
    return [
        fixture_row("partial", [0.8, 1, 0.2, 0.5], [0.9, 0.8, 0.2, 0.5]),
        fixture_row("harm", [0.1, 0.2, 0.3, 0.9], [0.9, 0.2, 0.3, 0.8]),
        fixture_row("tie", [0.5, 0.5, 0.1, 0.5], [0.8, 0.2, 0.1, 0.5]),
        fixture_row("miss", [1, 0.1, 0.1, 0.4], [0.2, 0.1, 0.1, 0.8]),
        fixture_row("zero", [0, 0, 0, 0], [0.2, 0.1, 0.1, 0.8]),
    ]


def test_exact_switch_and_partial_missed_are_separate(rows):
    assert [r["switch_class"] for r in rows] == [
        "beneficial_switch",
        "harmful_switch",
        "neutral_switch",
        "no_switch",
        "no_switch",
    ]
    assert rows[0]["missed_opportunity"] and not rows[0]["no_switch_missed"]
    assert rows[3]["missed_opportunity"] and rows[3]["no_switch_missed"]
    assert not rows[4]["missed_opportunity"]
    s = d.aggregate(rows)
    assert s["sum_gap"] == pytest.approx(1.1)
    assert s["sum_delta"] == pytest.approx(-0.5)
    assert s["sum_regret"] == pytest.approx(1.6)
    assert s["sum_regret"] == pytest.approx(s["sum_gap"] - s["sum_delta"])
    assert s["recovered_gap"] == pytest.approx(-0.5 / 1.1)


def test_fractional_transition_mass_conserves_queries_and_keeps_all_zero(rows):
    matrix, sets = d.transitions(rows, 0)
    assert sum(r["fractional_mass"] for r in matrix) == pytest.approx(5)
    assert sum(r["membership_count"] for r in matrix) == 10
    assert sum(r["n"] for r in sets) == 5
    assert next(r for r in sets if r["all_zero_at_5"])["oracle_set"] == "|".join(d.STRATEGIES)


def test_near_ties_use_oracle_distance_and_preserve_decisions(rows):
    assert d.near_set([1, 0.96, 0.91, 0.5], 0.05) == ["bm25", "dense"]
    assert d.near_set([0] * 4, 0.1) == list(d.STRATEGIES)
    assert d.switch_class("dense", -0.02, 0.03) == "neutral_switch"
    assert d.switch_class("hybrid_rerank", 0, 0.1) == "no_switch"
    before = [r["selected_strategy"] for r in rows]
    result = d.sensitivity(rows)
    assert [r["selected_strategy"] for r in rows] == before
    assert all(
        r["beneficial_switch_n"] + r["harmful_switch_n"] + r["neutral_switch_n"] + r["no_switch_n"]
        == len(rows)
        for r in result
    )
    assert all(
        a["selected_near_optimal_n"] <= b["selected_near_optimal_n"]
        for a, b in zip(result, result[1:], strict=False)
    )
    with pytest.raises(ValueError):
        d.near_set([math.nan, 0, 0, 0])


def test_regression_errors_and_undefined_denominators():
    metrics = d.regression([0, 1], [0.25, 0.75])
    assert metrics["mae"] == metrics["rmse"] == 0.25
    assert metrics["bias_predicted_minus_actual"] == 0
    assert metrics["r2"] == 0.75
    assert metrics["pearson"] == pytest.approx(1)
    constant = d.regression([1, 1], [0.3, 0.3])
    assert constant["r2"] is None and constant["spearman"] is None
    assert d.ratio(0, 0) is None


def test_sign_metrics_count_ties_instead_of_inventing_winners():
    s = d.sign_metrics([0.3, -0.4, 0, 0.1], [0.1, 0.2, 0.3, 0], 0.05)
    assert (s["tp"], s["fp"], s["fn"], s["tn"]) == (1, 2, 1, 0)
    assert s["precision_positive"] == pytest.approx(1 / 3)
    assert s["recall_positive"] == 0.5
    assert s["actual_tied_n"] == 1
    assert s["sign_accuracy_decisive"] == pytest.approx(1 / 3)
    assert d.sign_metrics([0, 0], [0, 0], 0)["sign_accuracy_decisive"] is None


def test_group_contributions_disjoint_and_empty_indicators(rows):
    groups = d.group_analysis(rows)
    by_type = [r for r in groups if r["dimension"] == "query_type"]
    assert sum(r["gap_share"] for r in by_type) == pytest.approx(1)
    assert sum(r["regret_share"] for r in by_type) == pytest.approx(1)
    assert all(r["small_group"] for r in by_type)
    assert d.correlation([1, 1], [0, 1], True) is None


def test_absolute_and_relative_error_do_not_imply_same_ranking(rows):
    values = d.regression_tables(rows)
    assert len(values["absolute_errors"]) == 4
    assert len(values["relative_errors"]) == 6
    assert len(values["pairwise_signs"]) == 6 * len(d.THRESHOLDS)
    assert len(values["error_covariance"]) == 16
    # Common score error cancels from relative advantage.
    a = [0.1, 0.5]
    b = [0.2, 0.7]
    p = np.array(a) + 0.2
    q = np.array(b) + 0.2
    assert d.regression(np.array(a) - b, p - q)["mae"] == pytest.approx(0)


def test_output_cannot_overwrite_prior_experiment(tmp_path):
    with pytest.raises(ValueError, match="read-only"):
        d.run(d.SOURCE)


def test_full_saved_score_analysis_is_finite_and_reconciles(rows):
    result = d.analyze(rows)
    assert result["summary"]["sum_regret"] == pytest.approx(1.6)
    assert len(result["high_unrealized_queries"]) == 2
    import json

    json.dumps(result, allow_nan=False)


def test_independent_rank_and_regression_checker():
    from adaptive_rag.routing.diagnostic_verify import ranks, regression_check

    assert ranks([4, 1, 1, 3]) == [4, 1.5, 1.5, 3]
    actual, predicted = [0, 0.5, 1], [0.2, 0.4, 0.7]
    values = d.regression(actual, predicted)
    regression_check(values, actual, predicted)
    values["mae"] += 0.1
    with pytest.raises(AssertionError):
        regression_check(values, actual, predicted)


def test_nonzero_near_optimal_counts_never_count_allzero_as_accuracy(rows):
    for r in d.sensitivity(rows):
        assert r["nonzero_denominator"] == 4
        assert r["selected_near_optimal_n"] - r["selected_near_optimal_nonzero_n"] == 1
