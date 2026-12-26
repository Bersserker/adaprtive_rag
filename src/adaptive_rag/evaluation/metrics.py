"""Explicit retrieval metrics and paired cluster bootstrap with hand-checkable inputs."""

import math
from collections import defaultdict

import numpy as np

from adaptive_rag.retrieval.core import STRATEGIES

METRICS = ("recall_at_1", "recall_at_5", "recall_at_10", "mrr_at_10", "ndcg_at_5")


def retrieval_metrics(ranking: list[str], grades: dict[str, int]) -> dict:
    if len(set(ranking)) != len(ranking):
        raise ValueError("Duplicate ranking chunk IDs")
    if any(type(g) is not int or not 0 <= g <= 3 for g in grades.values()):
        raise ValueError("Relevance must be an integer in 0..3")
    relevant = {c for c, g in grades.items() if g >= 1}
    ideal = sorted(grades.values(), reverse=True)[:5]
    idcg = sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    if not relevant or idcg <= 0:
        raise ValueError("Zero-IDCG query; stop rather than silently exclude")
    result = {
        f"recall_at_{k}": len(set(ranking[:k]) & relevant) / len(relevant) for k in (1, 5, 10)
    }
    result["mrr_at_10"] = next((1 / i for i, c in enumerate(ranking[:10], 1) if c in relevant), 0.0)
    result["ndcg_at_5"] = (
        sum((2 ** grades.get(c, 0) - 1) / math.log2(i + 2) for i, c in enumerate(ranking[:5]))
        / idcg
    )
    result["unjudged_at_5"] = sum(c not in grades for c in ranking[:5])
    return result


def complete_matrix(rows: list[dict], query_ids: set[str]) -> dict:
    keyed = {}
    for row in rows:
        key = (row["query_id"], row["strategy_id"])
        if key in keyed:
            raise ValueError("Duplicate metric matrix cell")
        if any(not math.isfinite(row[m]) or not 0 <= row[m] <= 1 for m in METRICS):
            raise ValueError("Nonfinite/out-of-range metric")
        keyed[key] = row
    if set(keyed) != {(q, s) for q in query_ids for s in STRATEGIES}:
        raise ValueError("Incomplete query-by-strategy matrix")
    return keyed


def select_fixed(rows: list[dict], query_ids: set[str]) -> dict:
    matrix = complete_matrix(rows, query_ids)
    scores = {
        s: float(np.mean([matrix[q, s]["ndcg_at_5"] for q in sorted(query_ids)]))
        for s in STRATEGIES
    }
    best = max(scores.values())
    selected = next(s for s in STRATEGIES if abs(scores[s] - best) <= 1e-12)
    return {"strategy_id": selected, "validation_ndcg_at_5": scores, "query_count": len(query_ids)}


def paired_group_bootstrap(
    values: np.ndarray, groups: list[str], iterations: int = 2000, seed: int = 42
) -> tuple[dict, list[dict]]:
    """Resample groups; sum all member queries and divide by sampled query count."""
    values = np.asarray(values, dtype=float)
    if (
        values.shape != (len(groups), 2)
        or not len(groups)
        or not np.isfinite(values).all()
        or iterations < 1
    ):
        raise ValueError("Invalid paired group bootstrap input")
    members = defaultdict(list)
    for i, group in enumerate(groups):
        members[group].append(i)
    ordered = sorted(members)
    totals = np.array([values[members[g]].sum(axis=0) for g in ordered])
    counts = np.array([len(members[g]) for g in ordered])
    rng = np.random.default_rng(seed)
    records = []
    for i in range(iterations):
        sampled = rng.integers(0, len(ordered), size=len(ordered))
        oracle, fixed = totals[sampled].sum(axis=0) / counts[sampled].sum()
        records.append(
            {
                "replicate": i,
                "oracle_score": float(oracle),
                "best_fixed_score": float(fixed),
                "oracle_gap": float(oracle - fixed),
            }
        )
    intervals = {
        key: [float(x) for x in np.percentile([r[key] for r in records], [2.5, 97.5])]
        for key in ("oracle_score", "best_fixed_score", "oracle_gap")
    }
    return {
        "confidence_level": 0.95,
        "method": "paired_source_group_percentile",
        "iterations": iterations,
        "seed": seed,
        "groups": len(ordered),
        "fixed_selection_uncertainty": "conditional_on_frozen_validation_choice",
        "intervals": intervals,
    }, records


def summarize(
    rows: list[dict], queries: list[dict], fixed: str, bootstrap: dict
) -> tuple[dict, list]:
    matrix = complete_matrix(rows, {q["query_id"] for q in queries})
    if fixed not in STRATEGIES:
        raise ValueError("Unknown independently selected strategy")
    per_query = []
    for query in sorted(queries, key=lambda q: q["query_id"]):
        q = query["query_id"]
        scores = {s: matrix[q, s]["ndcg_at_5"] for s in STRATEGIES}
        maximum = max(scores.values())
        optimal = [s for s in STRATEGIES if abs(scores[s] - maximum) <= 1e-12]
        per_query.append(
            {
                "query_id": q,
                "source_group": query["source_group"],
                "query_type": query["query_type"],
                "oracle_score": maximum,
                "best_fixed_score": scores[fixed],
                "oracle_gap": maximum - scores[fixed],
                "optimal_strategies": optimal,
                "tie_choice": optimal[0],
                "all_strategies_zero": maximum == 0,
            }
        )
    ci, replicates = paired_group_bootstrap(
        np.array([[r["oracle_score"], r["best_fixed_score"]] for r in per_query]),
        [r["source_group"] for r in per_query],
        bootstrap["iterations"],
        bootstrap["seed"],
    )
    result = {
        "queries": len(queries),
        "source_groups": len({q["source_group"] for q in queries}),
        "best_fixed_strategy": fixed,
        "strategy_metrics": {
            s: {m: float(np.mean([matrix[q["query_id"], s][m] for q in queries])) for m in METRICS}
            for s in STRATEGIES
        },
        **{
            key: float(np.mean([r[key] for r in per_query]))
            for key in ("oracle_score", "best_fixed_score", "oracle_gap")
        },
        "bootstrap": ci,
        "per_query": per_query,
        "all_strategies_zero_queries": sum(r["all_strategies_zero"] for r in per_query),
        "strict_improvement_queries": sum(r["oracle_gap"] > 1e-12 for r in per_query),
        "tied_optimum_queries": sum(len(r["optimal_strategies"]) > 1 for r in per_query),
        "oracle_tie_choice_distribution": {
            s: sum(r["tie_choice"] == s for r in per_query) for s in STRATEGIES
        },
    }
    result["by_query_type"] = {}
    for category in sorted({q["query_type"] for q in queries}):
        subset = [r for r in per_query if r["query_type"] == category]
        ids = {r["query_id"] for r in subset}
        result["by_query_type"][category] = {
            "queries": len(ids),
            **{
                k: float(np.mean([r[k] for r in subset]))
                for k in ("oracle_score", "best_fixed_score", "oracle_gap")
            },
            "strategy_ndcg_at_5": {
                s: float(np.mean([matrix[q, s]["ndcg_at_5"] for q in ids])) for s in STRATEGIES
            },
        }
    return result, replicates
