"""Cluster uncertainty and strict compatibility intersection engineering checks."""

import numpy as np
import pytest

from adaptive_rag.routing.efficiency44_analysis import (
    compatibility_mask,
    group_draws,
    quality_bootstrap,
)


def test_group_bootstrap_keeps_query_strategy_pairing():
    groups = ["a", "a", "b"]
    levels, codes, draws = group_draws(groups)
    assert levels == ["a", "b"] and draws.shape == (2000, 2)
    assert codes.tolist() == [0, 0, 1]
    values = np.array([[1, 11], [3, 13], [100, 110]])
    result = quality_bootstrap(values, codes, draws)
    np.testing.assert_allclose(result[:, 1] - result[:, 0], 10)
    assert set(result[:, 0]) == {2, 104 / 3, 100}
    np.testing.assert_array_equal(draws, group_draws(groups)[2])


def test_repeated_group_weight_is_query_weighted_not_group_average():
    values = np.array([[0.0], [0.0], [1.0]])
    result = quality_bootstrap(values, np.array([0, 0, 1]), np.array([[0, 1], [1, 1], [0, 0]]))
    assert result[:, 0].tolist() == [pytest.approx(1 / 3), 1, 0]


def test_quarantine_any_single_mismatch_excludes_only_joint_analysis():
    selected = [{"query_id": "a"}, {"query_id": "b"}, {"query_id": "c"}]
    rows = [
        {"query_id": "a", "rank_compatible": True, "scores_compatible": True},
        {"query_id": "a", "rank_compatible": True, "scores_compatible": False},
        {"query_id": "b", "rank_compatible": False, "scores_compatible": True},
        {"query_id": "c", "rank_compatible": True, "scores_compatible": True},
    ]
    mask, quarantined = compatibility_mask(selected, rows)
    assert mask.tolist() == [False, False, True] and quarantined == ["a", "b"]
    assert len(rows) == 4 and len(selected) == 3  # Original observations/universe retained.


def test_empty_quarantine_retains_full_cohort():
    selected = [{"query_id": "a"}]
    mask, ids = compatibility_mask(
        selected, [{"query_id": "a", "rank_compatible": True, "scores_compatible": True}]
    )
    assert mask.tolist() == [True] and ids == []
