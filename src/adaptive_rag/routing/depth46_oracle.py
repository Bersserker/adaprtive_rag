"""Exact multiple-choice pair DP and explicitly bounded measured-input MILP."""

import math
from functools import reduce

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp


def validate(quality, costs):
    q, c = np.asarray(quality, float), np.asarray(costs)
    if q.ndim != 2 or q.shape != c.shape or not len(q) or not np.isfinite(q).all():
        raise ValueError("Finite aligned query/action matrices required")
    if not np.isfinite(c).all() or (c < 0).any() or np.any(c[:, 0] != 0):
        raise ValueError("Nonnegative costs and zero-cost first action required")
    return q, c


def pair_dp(quality, costs, trace_path=None):
    q, c = validate(quality, costs)
    if not np.equal(c, np.floor(c)).all():
        raise ValueError("Pair DP requires integer costs")
    c = c.astype(int)
    unit = reduce(math.gcd, c.ravel().tolist()) or 1
    units = c // unit
    width = int(units.max(axis=1).sum()) + 1
    shape = (len(q), width)
    choices = (
        np.lib.format.open_memmap(trace_path, mode="w+", dtype=np.uint8, shape=shape)
        if trace_path is not None
        else np.zeros(shape, np.uint8)
    )
    prev = np.full(width, -np.inf)
    prev[0] = 0
    for i, row in enumerate(q):
        new = prev + row[0]
        choices[i] = 0
        for action in range(1, q.shape[1]):
            cost = units[i, action]
            candidate = prev[: width - cost] + row[action]
            improve = candidate > new[cost:]
            new[cost:][improve] = candidate[improve]
            choices[i, cost:][improve] = action
        prev = new
    if hasattr(choices, "flush"):
        choices.flush()
    return {"objective": prev, "choices": choices, "unit": unit, "cost_units": units}


def allocation(dp, quality, costs, budget=None, target_sum=None):
    if (budget is None) == (target_sum is None):
        raise ValueError("Supply exactly one constraint")
    objective = dp["objective"]
    if budget is not None:
        bound = min(int(np.floor(budget / dp["unit"])), len(objective) - 1)
        if bound < 0:
            raise ValueError("Negative budget")
        state = int(np.argmax(objective[: bound + 1]))
    else:
        feasible = np.flatnonzero(objective >= target_sum - 1e-10)
        if not len(feasible):
            return None
        state = int(feasible[0])
    result = np.zeros(len(quality), int)
    initial = state
    for i in range(len(quality) - 1, -1, -1):
        result[i] = dp["choices"][i, state]
        state -= dp["cost_units"][i, result[i]]
    if state != 0:
        raise AssertionError("Invalid DP traceback")
    ix = np.arange(len(result))
    total_cost = int(np.asarray(costs)[ix, result].sum())
    total_quality = float(np.asarray(quality)[ix, result].sum())
    if total_cost != initial * dp["unit"] or abs(total_quality - objective[initial]) > 1e-8:
        raise AssertionError("DP reconstruction failed")
    if budget is not None and total_cost > budget:
        raise AssertionError("Infeasible budget")
    if target_sum is not None and total_quality < target_sum - 1e-8:
        raise AssertionError("Infeasible quality")
    return {
        "routes": result,
        "total_pairs": total_cost,
        "quality": total_quality / len(result),
        "objective_bound": float(objective[initial]),
        "optimality_gap": 0.0,
        "status": "OPTIMAL_EXACT_DP_FLOAT64",
    }


def preserving(quality, tolerance=0):
    q = np.asarray(quality, float)
    if q.ndim != 2 or tolerance < 0 or not np.isfinite(q).all():
        raise ValueError("Finite quality matrix and nonnegative tolerance required")
    feasible = q >= q[:, -1:] - tolerance - 1e-12
    return np.argmax(feasible, axis=1)


def measured_milp(quality, costs, budget=None, target_sum=None, time_limit=60):
    q, c = np.asarray(quality, float), np.asarray(costs, float)
    if q.shape != c.shape or q.ndim != 2 or not np.isfinite(c).all() or (c < 0).any():
        raise ValueError("Aligned finite measured costs required")
    if (budget is None) == (target_sum is None):
        raise ValueError("One constraint required")
    n, m = q.shape
    row_sum = sparse.kron(sparse.eye(n), np.ones((1, m)), format="csr")
    if budget is not None:
        objective = -q.ravel()
        matrix = sparse.vstack([row_sum, sparse.csr_matrix(c.ravel()[None])], format="csr")
        lower, upper = np.r_[np.ones(n), -np.inf], np.r_[np.ones(n), budget]
    else:
        objective = c.ravel()
        matrix = sparse.vstack([row_sum, sparse.csr_matrix(q.ravel()[None])], format="csr")
        lower, upper = np.r_[np.ones(n), target_sum], np.r_[np.ones(n), np.inf]
    result = milp(
        objective,
        integrality=np.ones(n * m),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(matrix, lower, upper),
        options={"time_limit": time_limit, "mip_rel_gap": 1e-6},
    )
    meta = {
        "solver": "SciPy HiGHS MILP",
        "solver_status": int(result.status),
        "message": result.message,
        "optimality_gap": float(result.mip_gap)
        if getattr(result, "mip_gap", None) is not None
        else None,
        "dual_bound": float(result.mip_dual_bound)
        if getattr(result, "mip_dual_bound", None) is not None
        else None,
    }
    if result.x is None:
        return {**meta, "status": "NOT_SOLVED_NO_FEASIBLE_INCUMBENT", "routes": None}
    routes = np.argmax(result.x.reshape(n, m), axis=1)
    x = np.eye(m)[routes]
    cost, value = float(c[np.arange(n), routes].sum()), float(q[np.arange(n), routes].sum())
    feasible = (
        np.allclose(result.x.reshape(n, m), x, atol=1e-5)
        and (budget is None or cost <= budget + 1e-5)
        and (target_sum is None or value >= target_sum - 1e-7)
    )
    return {
        **meta,
        "status": "OPTIMAL_MILP"
        if result.status == 0 and feasible and result.mip_gap == 0
        else "OPTIMAL_WITHIN_MIP_TOLERANCE"
        if result.status == 0 and feasible
        else "APPROXIMATE_FEASIBLE_MILP"
        if feasible
        else "INFEASIBLE_INCUMBENT_REJECTED",
        "routes": routes if feasible else None,
        "total_cost_ms": cost if feasible else None,
        "quality": value / n if feasible else None,
        "objective_kind": "negative_total_quality" if budget is not None else "total_latency_ms",
        "quality_upper_bound": (
            -float(result.mip_dual_bound) / n
            if budget is not None and getattr(result, "mip_dual_bound", None) is not None
            else None
        ),
        "latency_lower_bound_ms": (
            float(result.mip_dual_bound)
            if target_sum is not None and getattr(result, "mip_dual_bound", None) is not None
            else None
        ),
        "certification": "numerical HiGHS certificate with declared MIP tolerance; not exact arithmetic",
    }
