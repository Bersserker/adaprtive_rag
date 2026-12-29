import numpy as np
import pytest

from adaptive_rag.routing.depth46_analysis import holm, joined_quality, random_mixtures


def test_common_cohort_join_is_by_id_and_rejects_missing_or_duplicates():
    rows = [
        {"query_id": q, "depth": d, "ndcg5": i / 10 + d / 100}
        for i, q in enumerate(("a", "b"))
        for d in (0, 5, 10, 20, 50)
    ]
    result = joined_quality(rows[::-1], ["b", "a"])
    assert result[0, 0] == pytest.approx(0.1)
    with pytest.raises(ValueError):
        joined_quality(rows[:-1], ["a", "b"])
    with pytest.raises(ValueError):
        joined_quality(rows + [rows[0]], ["a"])


def test_random_mixtures_match_budget_and_repeat_without_label_selection():
    q = np.tile([0.1, 0.3, 0.5, 0.8, 0.9], (10, 1))
    c = np.tile([0, 5, 10, 20, 50], (10, 1))
    rows, routes = random_mixtures(q, c, [("test", 75)])
    same, again = random_mixtures(q[::-1], c, [("test", 75)])
    for r in rows:
        if r["policy"] == "test":
            assert r["actual_pairs"] == r["expected_pairs"] == 75
            assert r["quality"] == pytest.approx(r["expected_quality"])
    assert rows == same
    assert all(np.array_equal(routes[k], again[k]) for k in routes)


def test_holm_monotonicity_in_original_comparison_order():
    assert holm([0.04, 0.001, 0.03]).tolist() == pytest.approx([0.06, 0.003, 0.06])
