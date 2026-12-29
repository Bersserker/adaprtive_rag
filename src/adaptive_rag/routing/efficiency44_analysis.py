"""Offline analysis of authorized Train quality and actual fixed-runtime observations."""

import itertools
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import ks_2samp

from adaptive_rag.data.io import read_json, read_jsonl
from adaptive_rag.routing.efficiency44 import (
    BUDGETS,
    EPSILONS,
    RECORDS,
    ROOT,
    STRATEGIES,
    TOLERANCES,
    latency_stats,
    oracle_routes,
    train_queries,
    validate_matrix,
    write_csv,
)
from adaptive_rag.routing.features import PATTERNS, STRUCTURAL, WORDS
from adaptive_rag.routing.robust432 import save


def quality_inputs():
    qs = train_queries()
    y = np.array(
        [
            [
                read_json(RECORDS / f"{q['query_id']}.json")["strategies"][s]["metrics"][
                    "ndcg_at_5"
                ]
                for s in STRATEGIES
            ]
            for q in qs
        ]
    )
    if y.shape != (3061, 4) or not np.isfinite(y).all() or (y < 0).any() or (y > 1).any():
        raise ValueError("Invalid complete Train quality matrix")
    return qs, y


def group_draws(groups):
    levels = sorted(set(groups))
    lookup = {g: i for i, g in enumerate(levels)}
    codes = np.array([lookup[g] for g in groups])
    draws = np.random.default_rng(42).integers(0, len(levels), size=(2000, len(levels)))
    return levels, codes, draws


def quality_bootstrap(values, codes, draws):
    sizes = np.bincount(codes)
    sums = np.stack([np.bincount(codes, weights=v, minlength=len(sizes)) for v in values.T], axis=1)
    return sums[draws].sum(axis=1) / sizes[draws].sum(axis=1)[:, None]


def ci(values):
    return [float(v) for v in np.quantile(values, [0.025, 0.975])]


def compatibility_mask(selected, rows):
    quarantined = sorted(
        {r["query_id"] for r in rows if not r["rank_compatible"] or not r["scores_compatible"]}
    )
    return np.array([q["query_id"] not in quarantined for q in selected]), quarantined


def quality_analysis():
    qs, y = quality_inputs()
    ids = [q["query_id"] for q in qs]
    gain = y[:, 3] - y[:, 2]
    fixed, base = float(y[:, 3].mean()), float(y[:, 2].mean())
    binary = y[:, 2:].max(axis=1)
    rows = []
    for i, q in enumerate(qs):
        rows.append(
            {
                **q,
                "q_rrf": y[i, 2],
                "q_rerank": y[i, 3],
                "gain": gain[i],
                "category": "improves"
                if gain[i] > 1e-12
                else "reduces"
                if gain[i] < -1e-12
                else "unchanged",
                "all_zero_at_5": bool(y[i].max() == 0),
            }
        )
    write_csv(ROOT / "reranker_utility.csv", rows)
    categories, near = [], []
    for tol in TOLERANCES:
        for label, mask in (
            ("improves", gain > tol),
            ("reduces", gain < -tol),
            ("unchanged", abs(gain) <= tol),
        ):
            a = gain[mask]
            near.append(
                {
                    "tolerance": tol,
                    "category": label,
                    "count": int(mask.sum()),
                    "share": float(mask.mean()),
                    "sum_gain": float(a.sum()),
                    "mean_gain": float(a.mean()) if len(a) else None,
                }
            )
            if tol == 1e-12:
                categories.append(
                    {
                        **near[-1],
                        **{
                            f"gain_p{p}": float(np.percentile(a, p)) if len(a) else None
                            for p in (0, 25, 50, 75, 100)
                        },
                    }
                )
    write_csv(ROOT / "utility_categories.csv", categories)
    write_csv(ROOT / "near_tie_sensitivity.csv", near)
    breakdown = []
    for kind in sorted({q["query_type"] for q in qs}):
        for label in ("improves", "unchanged", "reduces"):
            selected = [r for r in rows if r["query_type"] == kind and r["category"] == label]
            n = sum(q["query_type"] == kind for q in qs)
            breakdown.append(
                {
                    "query_type": kind,
                    "category": label,
                    "count": len(selected),
                    "type_denominator": n,
                    "share_within_type": len(selected) / n,
                    "sum_gain": sum(r["gain"] for r in selected),
                }
            )
    write_csv(ROOT / "utility_by_type.csv", breakdown)
    routes, budget_rows, random_rows = [], [], []
    permutation = np.random.default_rng(42).permutation(len(qs))
    # Random-order decisions are fixed without reading outcome values.
    random_orders = np.array(
        [np.random.default_rng(i + 42).permutation(len(qs)) for i in range(2000)]
    )
    random_gain_prefix = np.cumsum(gain[random_orders], axis=1)
    np.save(ROOT / "random_orders.npy", random_orders, allow_pickle=False)
    random_distributions = []
    for b in BUDGETS:
        r = oracle_routes(y[:, 2:], ids, b)
        routes.append(r)
        values = y[np.arange(len(y)), 2 + r]
        calls = int(r.sum())
        budget_rows.append(
            {
                "budget": b,
                "allowed_calls": int(np.floor(b * len(y))),
                "actual_calls": calls,
                "call_fraction": calls / len(y),
                "excluded_fraction": 1 - calls / len(y),
                "budget_used_fraction": calls / int(np.floor(b * len(y))) if b else 0,
                "ndcg_at_5": float(values.mean()),
                "delta_fixed": float(values.mean() - fixed),
                "quality_retention": float(values.mean() / fixed),
                "reranker_pairs": 50 * calls,
            }
        )
        for basis, k in (
            ("requested_budget", int(np.floor(b * len(y)))),
            ("oracle_actual_calls", calls),
        ):
            rr = np.zeros(len(y), int)
            rr[permutation[:k]] = 1
            dist = base + random_gain_prefix[:, k - 1] / len(y) if k else np.full(2000, base)
            random_distributions.append(dist)
            random_rows.append(
                {
                    "budget": b,
                    "basis": basis,
                    "actual_calls": k,
                    "fraction": k / len(y),
                    "seed42_quality": float(y[np.arange(len(y)), 2 + rr].mean()),
                    "analytical_fixed_count_expected": base + k / len(y) * float(gain.mean()),
                    "analytical_bernoulli_expected": (1 - b) * base + b * fixed,
                    "random_2000_mean": float(dist.mean()),
                    "random_p025": ci(dist)[0],
                    "random_p975": ci(dist)[1],
                }
            )
    write_csv(ROOT / "call_budget_oracle.csv", budget_rows)
    write_csv(ROOT / "random_skipping.csv", random_rows)
    save(
        ROOT / "random_seed42_membership.json",
        {"query_ids_in_order": [ids[i] for i in permutation]},
    )
    positive = sorted((i for i in range(len(y)) if gain[i] > 0), key=lambda i: (-gain[i], ids[i]))
    prefix = np.r_[0, np.cumsum(gain[positive])]
    constraint_rows = []
    for epsilon in EPSILONS:
        qualities = base + prefix / len(y)
        k = int(np.flatnonzero(qualities >= fixed - epsilon - 1e-14)[0])
        random_fraction = (
            np.clip((fixed - epsilon - base) / (fixed - base), 0, 1) if fixed > base else 0
        )
        constraint_rows.append(
            {
                "epsilon": epsilon,
                "minimal_calls": k,
                "call_fraction": k / len(y),
                "potential_call_saving": 1 - k / len(y),
                "oracle_quality": float(qualities[k]),
                "delta_fixed": float(qualities[k] - fixed),
                "reranker_pairs": 50 * k,
                "random_expected_min_fraction": float(random_fraction),
                "random_expected_quality_same_calls": float(base + k / len(y) * gain.mean()),
            }
        )
    write_csv(ROOT / "quality_constraints.csv", constraint_rows)
    levels, codes, draws = group_draws([q["source_component"] for q in qs])
    values = np.column_stack([y, binary, y.max(axis=1), *[y[:, 2] + gain * r for r in routes]])
    names = [*STRATEGIES, "binary_oracle", "four_oracle", *[f"budget_{b}" for b in BUDGETS]]
    boot = quality_bootstrap(values, codes, draws)
    np.savez_compressed(
        ROOT / "quality_bootstrap.npz",
        draws=draws,
        distributions=boot,
        codes=codes,
        names=np.array(names),
        groups=np.array(levels),
        random_quality_distributions=np.array(random_distributions),
    )
    intervals = {
        name: {
            "mean": float(values[:, i].mean()),
            "quality_ci": ci(boot[:, i]),
            "delta_fixed_ci": ci(boot[:, i] - boot[:, 3]),
        }
        for i, name in enumerate(names)
    }
    result = {
        "queries": len(qs),
        "groups": len(levels),
        "fixed": fixed,
        "rrf": base,
        "binary_oracle": float(binary.mean()),
        "binary_gap": float((binary - y[:, 3]).mean()),
        "binary_gap_ci": ci(boot[:, 4] - boot[:, 3]),
        "four_oracle": float(y.max(axis=1).mean()),
        "skip_without_observed_loss": int((gain <= 1e-12).sum()),
        "skip_improves": int((gain < -1e-12).sum()),
        "all_zero_at_5": int((y.max(axis=1) == 0).sum()),
        "potential_skip_loss_percentiles": {
            str(p): float(np.percentile(gain, p)) for p in (0, 25, 50, 75, 90, 95, 99, 100)
        },
        "intervals": intervals,
        "bootstrap": "paired source-component2000 seed42; conditional frozen oracle allocations",
    }
    save(ROOT / "quality_analysis.json", result)
    np.savez_compressed(
        ROOT / "quality_matrix.npz",
        quality=y,
        query_ids=np.array(ids),
        budget_routes=np.array(routes),
    )
    return result


def representation():
    qs = train_queries()
    selected = read_json(ROOT / "benchmark_query_manifest.json")["measurement"]
    ids = {q["query_id"] for q in selected}
    ix = np.array([q["query_id"] in ids for q in qs])
    raw = np.load("artifacts/stage4_3_1/matrices/technical.npz")["train"]
    member = read_json(Path("artifacts/stage4_3_1/matrices/membership.json"))["train"]
    assert member == [q["query_id"] for q in qs]
    names = [*STRUCTURAL, *PATTERNS, *WORDS, "question_word"]
    assert len(names) == raw.shape[1] == 41
    rows = []
    for j, name in enumerate(names):
        a, b = raw[:, j], raw[ix, j]
        sd = float(a.std())
        rows.append(
            {
                "feature": name,
                "train_mean": float(a.mean()),
                "sample_mean": float(b.mean()),
                "train_p50": float(np.median(a)),
                "sample_p50": float(np.median(b)),
                "train_p95": float(np.percentile(a, 95)),
                "sample_p95": float(np.percentile(b, 95)),
                "standardized_mean_difference": float((b.mean() - a.mean()) / sd) if sd else 0,
                "ks_effect": float(ks_2samp(a, b).statistic),
            }
        )
    write_csv(ROOT / "sample_feature_representativeness.csv", rows)
    groups = []
    for field in ("query_type", "source_group", "source_component"):
        a, b = Counter(q[field] for q in qs), Counter(q[field] for q in selected)
        for key in sorted(a):
            groups.append(
                {
                    "field": field,
                    "value": key,
                    "train_count": a[key],
                    "sample_count": b[key],
                    "train_fraction": a[key] / len(qs),
                    "sample_fraction": b[key] / len(selected),
                }
            )
    write_csv(ROOT / "sample_group_representativeness.csv", groups)
    save(
        ROOT / "representativeness.json",
        {
            "features": rows,
            "categorical": {
                f: {
                    "train_levels": len({q[f] for q in qs}),
                    "sample_levels": len({q[f] for q in selected}),
                    "total_variation": sum(
                        abs(r["train_fraction"] - r["sample_fraction"])
                        for r in groups
                        if r["field"] == f
                    )
                    / 2,
                }
                for f in ("query_type", "source_group", "source_component")
            },
            "caveat": (
                "Simple random sample, not stratified/group balanced; sparse groups absent; no replacement"
            ),
        },
    )


def measured_analysis():
    qs, y = quality_inputs()
    manifest = read_json(ROOT / "benchmark_query_manifest.json")
    selected = manifest["measurement"]
    rows = read_jsonl(ROOT / "observations.jsonl")
    validate_matrix(rows, selected)
    deviations = [r for r in rows if not r["rank_compatible"] or not r["scores_compatible"]]
    compatible, quarantined = compatibility_mask(selected, rows)
    save(
        ROOT / "compatibility_report.json",
        {
            "measurement_queries": len(selected),
            "compatible_queries": int(compatible.sum()),
            "quarantined_query_ids": quarantined,
            "deviating_observations": len(deviations),
            "rank_mismatches": sum(not r["rank_compatible"] for r in rows),
            "score_mismatches": sum(not r["scores_compatible"] for r in rows),
            "policy": "all300 retained for latency; separate strict intersection for joint quality-latency",
            "amendment": "plans/compatibility_amendment.json",
            "original_artifacts_modified": False,
        },
    )
    lookup = {q["query_id"]: i for i, q in enumerate(qs)}
    ix = [lookup[q["query_id"]] for q in selected]
    quality = y[ix]
    timings = np.zeros((300, 4, 3))
    sample_idx = {q["query_id"]: i for i, q in enumerate(selected)}
    for row in rows:
        timings[
            sample_idx[row["query_id"]], STRATEGIES.index(row["strategy_id"]), row["repetition"]
        ] = row["milliseconds"]
    write_csv(
        ROOT / "latency_measurements.csv",
        [{k: v for k, v in r.items() if not isinstance(v, (list, dict))} for r in rows],
    )
    summary = []
    for j, s in enumerate(STRATEGIES):
        data = [r for r in rows if r["strategy_id"] == s]
        summary.append(
            {
                "strategy_id": s,
                **latency_stats(timings[:, j]),
                "queries": 300,
                "successful_executions": len(data),
                "failed_executions": 0,
                **{
                    k: sum(r[k] for r in data)
                    for k in ("embedding_calls", "reranker_calls", "reranker_pairs")
                },
                "peak_gpu_allocated_bytes": max(r["peak_gpu_allocated_bytes"] for r in data),
                "peak_gpu_reserved_bytes": max(r["peak_gpu_reserved_bytes"] for r in data),
                "peak_process_rss_bytes": max(r["peak_process_rss_bytes"] for r in data),
                "measurement": "measured_fixed_warm_query",
            }
        )
    for r in summary:
        r["mean_speedup_vs_fixed"] = summary[3]["mean_ms"] / r["mean_ms"]
        r["p95_speedup_vs_fixed"] = summary[3]["p95_ms"] / r["p95_ms"]
    write_csv(ROOT / "latency_summary.csv", summary)
    frontier = [
        {
            "strategy_id": s,
            **latency_stats(timings[compatible, j]),
            "ndcg_at_5_cohort": float(quality[compatible, j].mean()),
            "queries": int(compatible.sum()),
            "measurement": "measured_fixed_strict_compatible_subset",
            "embedding_calls": int(compatible.sum()) * 3 * int(s != "bm25"),
            "reranker_calls": int(compatible.sum()) * 3 * int(s == "hybrid_rerank"),
        }
        for j, s in enumerate(STRATEGIES)
    ]
    for j, r in enumerate(frontier):
        for metric, label in (("mean_ms", "mean"), ("p95_ms", "p95")):
            r[label + "_pareto_dominated"] = any(
                frontier[k]["ndcg_at_5_cohort"] >= r["ndcg_at_5_cohort"]
                and frontier[k][metric] <= r[metric]
                and (
                    frontier[k]["ndcg_at_5_cohort"] > r["ndcg_at_5_cohort"]
                    or frontier[k][metric] < r[metric]
                )
                for k in range(4)
                if k != j
            )
    write_csv(ROOT / "fixed_compatible_frontier.csv", frontier)
    write_csv(
        ROOT / "latency_by_session.csv",
        [
            {
                "session": session,
                "strategy_id": s,
                **latency_stats(
                    [
                        r["milliseconds"]
                        for r in rows
                        if r.get("session", "initial") == session and r["strategy_id"] == s
                    ]
                ),
            }
            for session in ("initial", "continuation")
            for s in STRATEGIES
        ],
    )
    levels, codes, draws = group_draws([q["source_component"] for q in selected])
    means = np.zeros((2000, 4))
    tails = np.zeros_like(means)
    group_indices = [np.flatnonzero(codes == i) for i in range(len(levels))]
    for i, draw in enumerate(draws):
        idx = np.concatenate([group_indices[g] for g in draw])
        means[i] = timings[idx].mean(axis=(0, 2))
        tails[i] = np.percentile(timings[idx], 95, axis=(0, 2))
    comparisons = []
    dists = []
    for a, b in itertools.combinations(range(4), 2):
        d = np.column_stack(
            [
                means[:, a] - means[:, b],
                means[:, a] / means[:, b],
                tails[:, a] - tails[:, b],
                tails[:, a] / tails[:, b],
            ]
        )
        dists.append(d)
        comparisons.append(
            {
                "numerator": STRATEGIES[a],
                "denominator": STRATEGIES[b],
                **{
                    name: {"estimate": float(value), "ci95": ci(d[:, k])}
                    for k, (name, value) in enumerate(
                        (
                            ("mean_difference_ms", summary[a]["mean_ms"] - summary[b]["mean_ms"]),
                            ("mean_ratio", summary[a]["mean_ms"] / summary[b]["mean_ms"]),
                            ("p95_difference_ms", summary[a]["p95_ms"] - summary[b]["p95_ms"]),
                            ("p95_ratio", summary[a]["p95_ms"] / summary[b]["p95_ms"]),
                        )
                    )
                },
            }
        )
    np.savez_compressed(
        ROOT / "latency_bootstrap.npz",
        draws=draws,
        codes=codes,
        groups=np.array(levels),
        timings=timings,
        means=means,
        p95=tails,
        paired_distributions=np.array(dists),
    )
    save(
        ROOT / "latency_comparisons.json",
        {
            "groups": len(levels),
            "comparisons": comparisons,
            "unit": "source_component with queries/repeats paired",
            "iterations": 2000,
            "multiplicity": "exploratory unadjusted intervals, no hypothesis tests",
        },
    )
    diag = read_jsonl(ROOT / "component_observations.jsonl")
    stages = []
    for r in diag:
        for label, duration in r["spans_ms"].items():
            stages.append(
                {
                    "query_id": r["query_id"],
                    "strategy_id": r["strategy_id"],
                    "component": label,
                    "milliseconds": duration,
                    "calls": r["span_counts"][label],
                    "measurement": "separate_instrumented_diagnostic",
                    "nested": True,
                }
            )
        stages.append(
            {
                "query_id": r["query_id"],
                "strategy_id": r["strategy_id"],
                "component": "whole_diagnostic",
                "milliseconds": r["total_ms"],
                "calls": 1,
                "measurement": "separate_instrumented_diagnostic",
                "nested": False,
            }
        )
        if "dense_search_inclusive" in r["spans_ms"]:
            stages.append(
                {
                    "query_id": r["query_id"],
                    "strategy_id": r["strategy_id"],
                    "component": "dense_index_and_ranking_residual",
                    "calls": 1,
                    "milliseconds": r["spans_ms"]["dense_search_inclusive"]
                    - r["spans_ms"]["query_embedding_inclusive"],
                    "measurement": "separate_instrumented_diagnostic",
                    "nested": True,
                }
            )
    write_csv(ROOT / "stage_timings.csv", stages)
    component_summary = []
    for s in STRATEGIES:
        for label in sorted({r["component"] for r in stages if r["strategy_id"] == s}):
            a = [
                r["milliseconds"]
                for r in stages
                if r["strategy_id"] == s and r["component"] == label
            ]
            component_summary.append(
                {
                    "strategy_id": s,
                    "component": label,
                    **latency_stats(a),
                    "measurement": "diagnostic",
                }
            )
    write_csv(ROOT / "component_summary.csv", component_summary)
    joint_qs = [q for q, keep in zip(selected, compatible, strict=True) if keep]
    _, joint_codes, joint_draws = group_draws([q["source_component"] for q in joint_qs])
    estimated_frontiers(
        joint_qs, quality[compatible], timings[compatible], joint_codes, joint_draws
    )
    return summary


def estimated_frontiers(qs, y, timings, codes, draws):
    ids = [q["query_id"] for q in qs]
    rows, routes = [], []
    random_order = np.random.default_rng(42).permutation(len(qs))
    for b in BUDGETS:
        oracle = oracle_routes(y[:, 2:], ids, b)
        rand = np.zeros(len(y), int)
        rand[random_order[: int(np.floor(b * len(y)))]] = 1
        for label, r in (("call_budget_oracle", oracle), ("random_skip_seed42", rand)):
            route = r + 2
            t = timings[np.arange(len(y)), route]
            q = y[np.arange(len(y)), route]
            routes.append(route)
            rows.append(
                {
                    "policy": label,
                    "budget": b,
                    "ndcg_at_5": float(q.mean()),
                    "estimated_mean_ms": float(t.mean()),
                    "estimated_p95_ms": float(np.percentile(t, 95)),
                    "call_fraction": float(r.mean()),
                    "measurement": "estimated_offline_replay",
                    "router_overhead": "unmeasured, optimistic zero lower bound",
                    "cohort": f"Train{len(y)}_strict_compatibility_subset",
                }
            )
    write_csv(ROOT / "quality_cost_frontier.csv", rows)
    qvalues = np.column_stack([y[np.arange(len(y)), r] for r in routes])
    tvalues = np.column_stack([timings[np.arange(len(y)), r].mean(axis=1) for r in routes])
    qboot = quality_bootstrap(qvalues, codes, draws)
    tboot = quality_bootstrap(tvalues, codes, draws)
    np.savez_compressed(
        ROOT / "estimated_bootstrap.npz",
        quality=qboot,
        mean_ms=tboot,
        routes=np.array(routes),
        codes=codes,
        draws=draws,
        query_ids=np.array(ids),
    )
    lagrange_rows = []
    costs = timings.mean(axis=2)
    route_rows = []
    for penalty in [None, *np.logspace(-6, 0, 61), "cheapest"]:
        r = (
            costs.argmin(axis=1)
            if penalty == "cheapest"
            else y.argmax(axis=1)
            if penalty is None
            else (y - penalty * costs).argmax(axis=1)
        )
        route_rows.append(r)
        lagrange_rows.append(
            {
                "lambda_per_ms": str(penalty),
                "ndcg_at_5": float(y[np.arange(len(y)), r].mean()),
                "estimated_mean_ms": float(costs[np.arange(len(y)), r].mean()),
                "measurement": "estimated_four_action_lagrangian_supported_frontier",
                **{s: int((r == j).sum()) for j, s in enumerate(STRATEGIES)},
            }
        )
    write_csv(ROOT / "four_action_lagrangian.csv", lagrange_rows)
    np.save(ROOT / "four_action_routes.npy", np.array(route_rows), allow_pickle=False)


def run():
    representation()
    quality_analysis()
    if (ROOT / "worker_completion.json").exists():
        measured_analysis()


if __name__ == "__main__":
    run()
