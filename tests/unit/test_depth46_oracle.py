import itertools

import numpy as np
import pytest

from adaptive_rag.routing.depth46_oracle import allocation, measured_milp, pair_dp, preserving


def brute(q, c, budget):
    return max(
        sum(q[i, a] for i, a in enumerate(route))
        for route in itertools.product(range(q.shape[1]), repeat=len(q))
        if sum(c[i, a] for i, a in enumerate(route)) <= budget
    )


def test_dp_matches_exhaustive_and_monotonic_frontier():
    q = np.array([[0.7, 0.6, 1], [0.1, 0.9, 0.5], [0.6, 0.7, 0.2]])
    c = np.tile([0, 5, 10], (3, 1))
    dp = pair_dp(q, c)
    values = []
    for budget in range(31):
        r = allocation(dp, q, c, budget=budget)
        assert r["quality"] * len(q) == pytest.approx(brute(q, c, budget))
        assert r["total_pairs"] <= budget
        values.append(r["quality"])
    assert np.all(np.diff(values) >= -1e-12)


def test_min_cost_quality_matches_brute_including_nonmonotonic_actions():
    q = np.array([[0.1, 1, 0.5], [0.2, 0.5, 0.8]])
    c = np.array([[0, 5, 10], [0, 3, 4]])
    dp = pair_dp(q, c)
    for target in (0.3, 0.7, 1.0, 1.5, 1.8):
        routes = list(itertools.product(range(3), repeat=2))
        expected = min(
            sum(c[i, a] for i, a in enumerate(r))
            for r in routes
            if sum(q[i, a] for i, a in enumerate(r)) >= target - 1e-10
        )
        got = allocation(dp, q, c, target_sum=target)
        assert got["total_pairs"] == expected
    assert allocation(dp, q, c, target_sum=3) is None


def test_exact_preservation_and_tolerance_retains_observed_harm():
    q = np.array([[0.4, 0.5, 0.49], [0, 0, 0], [0.1, 0.2, 0.8]])
    assert preserving(q).tolist() == [1, 0, 2]
    route = preserving(q, 0.1)
    assert route.tolist() == [0, 0, 2]
    assert (q[np.arange(3), route] < q[:, -1] - 1e-12).sum() == 1


def test_milp_bound_and_feasibility_on_known_fixture():
    q = np.array([[0.1, 0.9], [0.1, 0.5]])
    c = np.array([[2, 5], [1, 8]])
    r = measured_milp(q, c, budget=6, time_limit=5)
    assert r["status"] == "OPTIMAL_MILP"
    assert r["quality"] == pytest.approx(0.5)
    assert r["total_cost_ms"] <= 6
    assert r["dual_bound"] == pytest.approx(-1)
    r = measured_milp(q, c, target_sum=1.0, time_limit=5)
    assert r["total_cost_ms"] == pytest.approx(6)


def test_dp_reproducibility_and_fractional_cost_rejection(tmp_path):
    q = np.array([[0, 1], [1, 0]])
    c = np.array([[0, 5], [0, 5]])
    a = pair_dp(q, c, tmp_path / "trace.npy")
    b = pair_dp(q, c)
    assert np.array_equal(a["objective"], b["objective"])
    assert np.array_equal(a["choices"], b["choices"])
    with pytest.raises(ValueError):
        pair_dp(q, [[0, 1.5], [0, 2]])
