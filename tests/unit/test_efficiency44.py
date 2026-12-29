"""Engineering invariants, not scientific annotation or benchmark evidence."""

import itertools

import numpy as np
import pytest

from adaptive_rag.routing.efficiency44 import (
    BUDGETS,
    STRATEGIES,
    latency_stats,
    oracle_routes,
    sample,
    schedule,
    validate_matrix,
)


def fixture_queries():
    return [
        {"query_id": f"q{i:04}", "split": "train", "source_group": f"g{i // 3}"} for i in range(400)
    ]


def test_sampling_label_blind_reproducible_disjoint():
    qs = fixture_queries()
    a, w = sample(qs)
    b, v = sample(list(reversed(qs)))
    assert a == b and w == v and len(a) == 300 and len(w) == 20
    assert not {q["query_id"] for q in a} & {q["query_id"] for q in w}
    enriched = [{**q, "quality": 999, "latency": -1} for q in qs]
    assert [q["query_id"] for q in sample(enriched)[0]] == [q["query_id"] for q in a]
    qs[0]["split"] = "validation"
    with pytest.raises(ValueError):
        sample(qs)


def test_schedule_complete_and_shuffled():
    a, _ = sample(fixture_queries())
    s = schedule(a)
    assert s == schedule(a) and len(set(s)) == 3600
    assert set(s) == set(itertools.product(range(3), [q["query_id"] for q in a], STRATEGIES))


def test_oracle_exact_exhaustive_and_monotone():
    q = np.array([[0, 0.6], [0.2, 0.7], [1, 0], [0, 0], [0.3, 0.8]])
    ids = ["e", "d", "c", "b", "a"]
    last = -1
    for b in BUDGETS:
        r = oracle_routes(q, ids, b)
        score = q[np.arange(5), r].mean()
        brute = max(
            q[np.arange(5), x].mean()
            for x in itertools.product((0, 1), repeat=5)
            if sum(x) <= int(b * 5)
        )
        assert score == pytest.approx(brute)
        assert r.sum() <= int(b * 5) and score >= last
        assert not r[2] and not r[3]
        np.testing.assert_array_equal(r, oracle_routes(q, ids, b))
        last = score
    with pytest.raises(ValueError):
        oracle_routes(q, ids, 1.1)


def test_oracle_ties_use_query_id():
    r = oracle_routes([[0, 1], [0, 1]], ["z", "a"], 0.5)
    assert r.tolist() == [0, 1]


def test_percentiles_not_sum_of_component_percentiles():
    s = latency_stats([1, 2, 3, 4, 100])
    assert s["p50_ms"] == 3 and s["p95_ms"] == pytest.approx(80.8)
    assert s["mean_ms"] == 22 and s["std_ms"] == pytest.approx(np.std([1, 2, 3, 4, 100], ddof=1))


def test_failures_missing_estimated_are_not_scientific_success():
    qs = [{"query_id": "q"}]
    rows = [
        {
            "query_id": "q",
            "strategy_id": s,
            "repetition": r,
            "status": "ok",
            "measurement": "measured_fixed_warm_query",
        }
        for s, r in itertools.product(STRATEGIES, range(3))
    ]
    validate_matrix(rows, qs)
    for bad in (
        rows[:-1],
        rows + rows[:1],
        [{**r, "status": "failed"} for r in rows],
        [{**r, "measurement": "estimated_offline_replay"} for r in rows],
    ):
        with pytest.raises(ValueError):
            validate_matrix(bad, qs)


def test_random_expectation_all_uniform_subsets():
    q = np.array([[0, 1], [0.8, 0.2], [0.4, 0.9], [0.2, 0.1]])
    for k in range(5):
        scores = []
        for chosen in itertools.combinations(range(4), k):
            r = np.zeros(4, int)
            r[list(chosen)] = 1
            scores.append(q[np.arange(4), r].mean())
        expected = (1 - k / 4) * q[:, 0].mean() + k / 4 * q[:, 1].mean()
        assert np.mean(scores) == pytest.approx(expected)
