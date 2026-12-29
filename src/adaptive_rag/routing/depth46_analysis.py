"""Offline depth quality, exact pair frontiers and measured-input cost analysis."""

import json

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.depth46 import (
    ABSOLUTE,
    BUDGETS,
    DEPTHS,
    FS,
    METRICS,
    PRIOR,
    RELATIVE,
    ROOT,
    SEEDS,
    depth_ranking,
    evaluate,
    ids,
    old_record,
    qrels,
    queries,
    verify_registration,
    write_csv,
)
from adaptive_rag.routing.depth46_oracle import allocation, measured_milp, pair_dp, preserving
from adaptive_rag.routing.depth46_run import point_path
from adaptive_rag.routing.efficiency44 import latency_stats
from adaptive_rag.routing.efficiency44_analysis import ci, group_draws, quality_bootstrap
from adaptive_rag.routing.robust432 import save


def joined_quality(rows, wanted):
    lookup = {(r["query_id"], r["depth"]): r for r in rows}
    if len(lookup) != len(rows):
        raise ValueError("Duplicate quality rows")
    expected = {(q, d) for q in wanted for d in DEPTHS}
    if not expected.issubset(lookup):
        raise ValueError("Missing common-cohort rows")
    return np.array([[lookup[q, d]["ndcg5"] for d in DEPTHS] for q in wanted])


def signflip(delta, groups):
    levels, codes, _ = group_draws(groups)
    sums = np.bincount(codes, weights=delta, minlength=len(levels))
    if not np.any(sums):
        return 1.0
    signs = np.random.default_rng(42).choice([-1.0, 1.0], size=(9999, len(levels)))
    stats = signs @ sums
    return float((1 + (np.abs(stats) >= abs(sums.sum()) - 1e-12).sum()) / 10000)


def holm(values):
    order = np.argsort(values, kind="stable")
    out = np.zeros(len(values))
    adjusted = 0
    for j, i in enumerate(order):
        adjusted = max(adjusted, min(1.0, (len(values) - j) * values[i]))
        out[i] = adjusted
    return out


def policy_summary(name, route, q, costs, codes, draws, fixed_index=4):
    n = len(q)
    ix = np.arange(n)
    selected, selected_cost = q[ix, route], costs[ix, route]
    fixed, fullcost = q[:, fixed_index], costs[:, fixed_index]
    boots = quality_bootstrap(
        np.column_stack([selected, fixed, selected_cost, fullcost]), codes, draws
    )
    delta = selected - fixed
    return {
        "policy": name,
        "n": n,
        "quality": float(selected.mean()),
        "quality_ci": ci(boots[:, 0]),
        "delta_fixed50": float(delta.mean()),
        "delta_ci": ci(boots[:, 0] - boots[:, 1]),
        "retention": float(selected.mean() / fixed.mean()) if fixed.mean() else None,
        "retention_ci": ci(boots[:, 0] / boots[:, 1]) if (boots[:, 1] > 0).all() else None,
        "total_pairs": int(selected_cost.sum()),
        "mean_depth": float(selected_cost.mean()),
        "pair_saving": float(1 - selected_cost.sum() / fullcost.sum()),
        "pair_saving_ci": ci(1 - boots[:, 2] / boots[:, 3]),
        "beneficial": int((delta > 1e-12).sum()),
        "harmful": int((delta < -1e-12).sum()),
        "neutral": int((abs(delta) <= 1e-12).sum()),
        "substantial_loss_gt_05": int((delta < -0.05 - 1e-12).sum()),
        "gross_gain_sum": float(delta[delta > 0].sum()),
        "gross_loss_sum": float(-delta[delta < 0].sum()),
        "regret_depth_oracle": float((q.max(axis=1) - selected).mean()),
        "depth_histogram": {str(d): int((route == j).sum()) for j, d in enumerate(DEPTHS)},
    }, boots


def build_quality(cohort):
    qs, labels = queries(cohort), qrels(cohort)
    root = ROOT / cohort
    root.mkdir(parents=True, exist_ok=True)
    rows, ranks, compatibility = [], [], []
    for q in qs:
        qid = q["query_id"]
        point = read_json(point_path(cohort, qid))
        candidates, scores = point["candidates"], point["scores"]
        if len(candidates) != len(scores) or len(set(candidates)) != len(candidates):
            raise ValueError("Invalid candidate archive")
        old = old_record(cohort, qid)
        for depth in DEPTHS:
            ranked = depth_ranking(candidates, scores[:depth], depth)
            metrics = evaluate(ranked, labels[qid])
            row = {
                "query_id": qid,
                "depth": depth,
                "cohort": cohort,
                **metrics,
                "pairs": min(depth, len(candidates)),
                "calls": int(depth > 0 and bool(candidates)),
                "source_component": q.get("source_component", qid),
                "provenance": point["provenance"],
            }
            rows.append(row)
            ranks.append(
                {
                    "query_id": qid,
                    "depth": depth,
                    "ranking": ranked,
                    "point_sha256": file_hash(point_path(cohort, qid)),
                }
            )
            if depth in (0, 50):
                strategy = "hybrid_rrf" if depth == 0 else "hybrid_rerank"
                oldmetrics = evaluate(ids(old[strategy])[:10], labels[qid])
                match = all(abs(metrics[k] - oldmetrics[k]) <= 1e-12 for k in METRICS)
                compatibility.append(
                    {
                        "query_id": qid,
                        "depth": depth,
                        "rank_equal": ranked == ids(old[strategy])[:10],
                        "metrics_equal": match,
                        "old_metrics": oldmetrics,
                        "new_metrics": metrics,
                    }
                )
                if not match:
                    save(
                        ROOT / "blocker.json",
                        {
                            "kind": "historical_endpoint_quality_mismatch",
                            "cohort": cohort,
                            "query_id": qid,
                            "depth": depth,
                            "comparison": compatibility[-1],
                            "cohort_unchanged": True,
                        },
                    )
                    raise ValueError("Historical endpoint quality differs; no automatic exclusion")
    write_csv(root / "quality_matrix.csv", rows)
    from adaptive_rag.data.io import write_jsonl

    write_jsonl(root / "rankings.jsonl", ranks)
    save(root / "endpoint_compatibility.json", compatibility)
    metrics = np.array(
        [[[r[m] for m in METRICS] for r in rows[i * 5 : i * 5 + 5]] for i in range(len(qs))]
    )
    costs = np.array([[r["pairs"] for r in rows[i * 5 : i * 5 + 5]] for i in range(len(qs))])
    np.savez_compressed(
        root / "quality.npz",
        quality=metrics,
        pairs=costs,
        query_ids=np.array([q["query_id"] for q in qs]),
    )
    return qs, metrics, costs, rows


def random_mixtures(q, costs, budgets):
    n = len(q)
    result, routes = [], {}
    for label, budget in budgets:
        depth = budget / n
        high = min(int(np.searchsorted(DEPTHS, depth, side="left")), 4)
        low = max(0, high - 1)
        f = (depth - DEPTHS[low]) / (DEPTHS[high] - DEPTHS[low]) if high != low else 0
        count = int(np.floor(max(0, min(1, f)) * n + 1e-10))
        fraction = count / n
        for seed in SEEDS:
            route = np.full(n, low, int)
            route[np.random.default_rng(seed).permutation(n)[:count]] = high
            actual = int(costs[np.arange(n), route].sum())
            if actual > budget + 1e-8:
                raise ValueError("Random mixture violates budget")
            key = f"{label}_seed{seed}"
            routes[key] = route
            result.append(
                {
                    "policy": label,
                    "seed": seed,
                    "lower_depth": DEPTHS[low],
                    "upper_depth": DEPTHS[high],
                    "nominal_budget_pairs": budget,
                    "expected_pairs": float(
                        (1 - fraction) * costs[:, low].sum() + fraction * costs[:, high].sum()
                    ),
                    "actual_pairs": actual,
                    "expected_quality": float(
                        (1 - fraction) * q[:, low].mean() + fraction * q[:, high].mean()
                    ),
                    "quality": float(q[np.arange(n), route].mean()),
                    "label_blind": True,
                }
            )
    for seed in SEEDS:
        route = np.random.default_rng(seed).integers(0, 5, n)
        routes[f"uniform_seed{seed}"] = route
        result.append(
            {
                "policy": "uniform_five_actions",
                "seed": seed,
                "expected_pairs": float(costs.mean(axis=1).sum()),
                "actual_pairs": int(costs[np.arange(n), route].sum()),
                "expected_quality": float(q.mean()),
                "quality": float(q[np.arange(n), route].mean()),
                "label_blind": True,
            }
        )
    return result, routes


def analyze_cohort(cohort, comparator=None):
    root = ROOT / cohort
    qs, metrics, costs, rows = build_quality(cohort)
    q = metrics[:, :, 0]
    cohort_labels = qrels(cohort)
    n, ix = len(q), np.arange(len(q))
    groups = [r.get("source_component", r["query_id"]) for r in qs]
    levels, codes, draws = group_draws(groups)
    np.savez_compressed(
        root / "bootstrap_draws.npz", groups=np.array(levels), codes=codes, draws=draws
    )
    summaries, boots, routes = [], {}, {}

    def add(name, route, extra=None):
        summary, boot = policy_summary(name, route, q, costs, codes, draws)
        if extra:
            summary.update(extra)
        summaries.append(summary)
        boots[name] = boot
        routes[name] = route
        return summary

    fixed = []
    for j, d in enumerate(DEPTHS):
        r = add(f"fixed{d}", np.full(n, j))
        r.update({m: float(metrics[:, j, z].mean()) for z, m in enumerate(METRICS)})
        r.update(
            unknown_at_5=float(np.mean([row["unknown5"] for row in rows if row["depth"] == d])),
            explicit_negative_at_5=float(
                np.mean([row["explicit_negative5"] for row in rows if row["depth"] == d])
            ),
        )
        fixed.append(r)
    if cohort == "train":
        comparator = next(j for j in range(5) if fixed[j]["retention"] >= 0.99 - 1e-12)
        save(
            ROOT / "best_fixed_comparator.json",
            {
                "selected_depth": DEPTHS[comparator],
                "selected_index": comparator,
                "selection_cohort": "train3061",
                "criterion": "minimum depth with observed retention >=99%",
                "selected_before_replication_analysis": True,
                "confirmatory_margin": False,
                "fixed_summary": fixed[comparator],
            },
        )
    oracle = np.argmax(q >= q.max(axis=1)[:, None] - 1e-12, axis=1)
    binary = np.where(q[:, 0] >= q[:, 4] - 1e-12, 0, 4)
    add("depth_quality_oracle", oracle)
    add("binary_oracle", binary)
    for tol in (0, 0.005, 0.01, 0.02, 0.05):
        add(f"per_query_preservation_{tol}", preserving(q, tol), {"absolute_tolerance": tol})
    diagnostic = []
    for i, query in enumerate(qs):
        optimum = [d for j, d in enumerate(DEPTHS) if abs(q[i, j] - q[i].max()) <= 1e-12]
        diagnostic.append(
            {
                "query_id": query["query_id"],
                "optimal_depths": json.dumps(optimum),
                "secondary_minimum_optimal_depth": DEPTHS[oracle[i]],
                "minimum_preserving_depth": DEPTHS[preserving(q)[i]],
                "all_zero": bool(q[i].max() == 0),
                "all_equal": bool(np.ptp(q[i]) <= 1e-12),
                "nonmonotone": bool(
                    (np.diff(q[i]) < -1e-12).any() and (np.diff(q[i]) > 1e-12).any()
                ),
                "smaller_depth_matches50": bool((q[i, :4] >= q[i, 4] - 1e-12).any()),
                "smaller_depth_beats50": bool((q[i, :4] > q[i, 4] + 1e-12).any()),
                **{f"delta{d}_50": float(q[i, j] - q[i, 4]) for j, d in enumerate(DEPTHS[:4])},
            }
        )
    write_csv(root / "query_diagnostics.csv", diagnostic)
    dp = pair_dp(q, costs, root / "dp_trace.npy")
    np.save(root / "dp_objective.npy", dp["objective"])
    budget_rows = []
    for fraction in BUDGETS:
        budget = int(np.floor(fraction * costs[:, -1].sum() + 1e-9))
        result = allocation(dp, q, costs, budget=budget)
        r = add(
            f"pair_budget_{fraction}",
            result["routes"],
            {
                "budget_fraction": fraction,
                "budget_pairs": budget,
                **{k: v for k, v in result.items() if k != "routes"},
            },
        )
        budget_rows.append(r)
    constraints = []
    for mode, grid in (("relative", RELATIVE), ("absolute", ABSOLUTE)):
        for margin in grid:
            target = (
                q[:, 4].mean() * (1 - margin) if mode == "relative" else q[:, 4].mean() - margin
            )
            result = allocation(dp, q, costs, target_sum=n * target)
            if result is None:
                constraints.append(
                    {
                        "mode": mode,
                        "allowed_loss": margin,
                        "target_quality": float(target),
                        "status": "INFEASIBLE",
                    }
                )
                continue
            r = add(
                f"cost_{mode}_{margin}",
                result["routes"],
                {
                    "mode": mode,
                    "allowed_loss": margin,
                    "target_quality": float(target),
                    **{k: v for k, v in result.items() if k != "routes"},
                },
            )
            constraints.append(r)
    random_rows, random_routes = random_mixtures(
        q,
        costs,
        [(f"requested_{r['budget_fraction']}", r["budget_pairs"]) for r in budget_rows]
        + [(f"oracle_actual_{r['budget_fraction']}", r["total_pairs"]) for r in budget_rows],
    )
    np.savez_compressed(root / "random_allocations.npz", **random_routes)
    write_csv(root / "random_mixtures.csv", random_rows)
    primary = [
        r
        for r in summaries
        if r["policy"] in ("fixed0", "fixed5", "fixed10", "fixed20", "depth_quality_oracle")
    ]
    p = [signflip(q[ix, routes[r["policy"]]] - q[:, 4], groups) for r in primary]
    for r, raw, adjusted in zip(primary, p, holm(p), strict=True):
        r.update(signflip_p=raw, holm_p=float(adjusted), family_size=5)
    four = []
    for query in qs:
        if cohort == "freshstack":
            import hashlib

            key = hashlib.sha256(query["query_id"].encode()).hexdigest()
            # Existing four-strategy metrics, never new qrels or retrieval.

            oldq = []
            for strategy in ("bm25", "dense", "hybrid_rrf", "hybrid_rerank"):
                ranked = read_json(FS / f"rankings/{key}-{strategy}.json")["items"]
                oldq.append(evaluate(ids(ranked)[:10], cohort_labels[query["query_id"]])["ndcg5"])
            four.append(max(oldq))
        else:
            record = read_json(PRIOR / f"retrieval_records/{query['query_id']}.json")
            four.append(max(v["metrics"]["ndcg_at_5"] for v in record["strategies"].values()))
    four = np.array(four)
    write_csv(
        root / "historical_pool_comparison.csv",
        [
            {
                "query_id": query["query_id"],
                "historical_four_strategy_oracle": float(four[i]),
                "binary_oracle": float(max(q[i, 0], q[i, 4])),
                "depth_oracle": float(q[i].max()),
                "historical_four_pool_all_zero": bool(four[i] == 0),
                "binary_all_zero": bool(q[i, 0] == q[i, 4] == 0),
                "depth_pool_all_zero": bool(q[i].max() == 0),
            }
            for i, query in enumerate(qs)
        ],
    )
    summary = {
        "cohort": cohort,
        "n": n,
        "resampling_groups": len(levels),
        "resampling_unit": "query" if cohort == "freshstack" else "source_component",
        "fixed": fixed,
        "selected_train_comparator_depth": DEPTHS[comparator],
        "observed_best_fixed_posthoc_depth": DEPTHS[int(np.argmax(q.mean(axis=0)))],
        "depth_oracle": next(r for r in summaries if r["policy"] == "depth_quality_oracle"),
        "binary_oracle": next(r for r in summaries if r["policy"] == "binary_oracle"),
        "four_strategy_oracle_historical_same_cohort": float(four.mean()),
        "all_zero": sum(r["all_zero"] for r in diagnostic),
        "historical_four_pool_all_zero": int((four == 0).sum()),
        "binary_pool_all_zero": int(((q[:, 0] == 0) & (q[:, 4] == 0)).sum()),
        "depth_rescued_binary_all_zero": int(
            ((q[:, 0] == 0) & (q[:, 4] == 0) & (q.max(axis=1) > 0)).sum()
        ),
        "all_equal": sum(r["all_equal"] for r in diagnostic),
        "nonmonotone": sum(r["nonmonotone"] for r in diagnostic),
        "optimal_ties": sum(len(json.loads(r["optimal_depths"])) > 1 for r in diagnostic),
        "smaller_depth_matches50": sum(r["smaller_depth_matches50"] for r in diagnostic),
        "smaller_depth_beats50": sum(r["smaller_depth_beats50"] for r in diagnostic),
        "per_query_requires50": int((routes["per_query_preservation_0"] == 4).sum()),
        "policies": summaries,
        "constraints": constraints,
    }
    for r in summaries:
        r["delta_best_train_fixed"] = r["quality"] - fixed[comparator]["quality"]
    fixed_fraction = costs[:, comparator].sum() / costs[:, 4].sum()
    matched = next(r for r in budget_rows if abs(r["budget_fraction"] - fixed_fraction) < 1e-12)
    selected_boot = boots[f"fixed{DEPTHS[comparator]}"]
    oracle_boot = boots[matched["policy"]]
    cost_boot = boots["cost_relative_0.01"]
    summary["matched_cost_comparison"] = {
        "pair_budget_fraction": float(fixed_fraction),
        "oracle_quality": matched["quality"],
        "fixed_quality": fixed[comparator]["quality"],
        "oracle_minus_fixed": matched["quality"] - fixed[comparator]["quality"],
        "delta_ci": ci(oracle_boot[:, 0] - selected_boot[:, 0]),
        "additional_pair_saving_at_99pct_ci": ci(
            (selected_boot[:, 2] - cost_boot[:, 2]) / selected_boot[:, 3]
        ),
        "conditional_on_train_comparator_and_hindsight_allocations": True,
    }
    write_csv(root / "fixed_quality.csv", fixed)
    write_csv(root / "pair_budget_oracle.csv", budget_rows)
    write_csv(root / "quality_constraints.csv", constraints)
    write_csv(root / "policy_summary.csv", summaries)
    np.savez_compressed(root / "allocations.npz", **routes)
    np.savez_compressed(root / "bootstrap.npz", **boots)
    save(root / "summary.json", summary)
    return comparator


def runtime_analysis(phase):
    rows = read_jsonl(ROOT / f"{phase}.jsonl")
    samples = read_json(ROOT / "plans/samples.json")
    qs = samples["benchmark"]
    reference = {q["query_id"]: read_json(point_path("train", q["query_id"])) for q in qs}
    for row in rows:
        point = reference[row["query_id"]]
        row["candidate_order_compatible"] = row["candidates"] == point["candidates"]
        row["rrf_scores_compatible"] = bool(
            np.allclose(row["rrf_scores"], point["rrf_scores"], atol=1e-5, rtol=1e-5)
        )
        row["prefix_scores_compatible"] = bool(
            np.allclose(row["prefix_scores"], point["scores"][: row["depth"]], atol=1e-5, rtol=1e-5)
        )
        row["joint_contract_compatible"] = all(
            row[key]
            for key in (
                "quality_rank_compatible",
                "candidate_order_compatible",
                "rrf_scores_compatible",
                "prefix_scores_compatible",
            )
        )
    keys = [(r["query_id"], r["depth"], r["repetition"]) for r in rows]
    expected = {(q["query_id"], d, r) for q in qs for d in DEPTHS for r in range(3)}
    if len(keys) != 4500 or set(keys) != expected or any(r["status"] != "ok" for r in rows):
        raise ValueError("Incomplete/failed runtime matrix; no silent exclusion")
    path = ROOT / phase
    path.mkdir(exist_ok=True)
    summary = []
    for d in DEPTHS:
        subset = [r for r in rows if r["depth"] == d]
        summary.append(
            {
                "depth": d,
                "batch_size": subset[0]["batch_size"],
                **latency_stats([r["milliseconds"] for r in subset]),
                "calls": sum(r["reranker_calls"] for r in subset),
                "pairs": sum(r["reranker_pairs"] for r in subset),
                "mean_cpu_process_ms": float(np.mean([r["cpu_process_ms"] for r in subset])),
                "max_vram_allocated_bytes": max(r["peak_gpu_allocated_bytes"] for r in subset),
                "max_vram_reserved_bytes": max(r["peak_gpu_reserved_bytes"] for r in subset),
                "max_rss_bytes": max(r["peak_process_rss_bytes"] for r in subset),
            }
        )
    groups = [q["source_component"] for q in qs]
    levels, codes, draws = group_draws(groups)
    lookup = {(r["query_id"], r["depth"], r["repetition"]): r["milliseconds"] for r in rows}
    latency = np.array(
        [[[lookup[q["query_id"], d, r] for r in range(3)] for d in DEPTHS] for q in qs]
    )
    bootmeans = quality_bootstrap(latency.mean(axis=2), codes, draws)
    p95 = np.zeros((2000, 5))
    for j, drawn in enumerate(draws):
        indices = np.concatenate([np.flatnonzero(codes == g) for g in drawn])
        p95[j] = np.percentile(latency[indices].transpose(1, 0, 2).reshape(5, -1), 95, axis=1)
    comparisons = []
    raw_p = [
        signflip(latency[:, k].mean(axis=1) - latency[:, 4].mean(axis=1), groups) for k in range(4)
    ]
    for k in range(4):
        comparisons.append(
            {
                "depth": DEPTHS[k],
                "delta_mean_ms": summary[k]["mean_ms"] - summary[4]["mean_ms"],
                "delta_mean_ci": ci(bootmeans[:, k] - bootmeans[:, 4]),
                "mean_ratio": summary[k]["mean_ms"] / summary[4]["mean_ms"],
                "mean_ratio_ci": ci(bootmeans[:, k] / bootmeans[:, 4]),
                "p95_ratio": summary[k]["p95_ms"] / summary[4]["p95_ms"],
                "p95_ratio_ci": ci(p95[:, k] / p95[:, 4]),
                "signflip_p": raw_p[k],
                "holm_p": float(holm(raw_p)[k]),
                "family_size": 4,
            }
        )
    np.savez_compressed(
        path / "bootstrap.npz",
        draws=draws,
        codes=codes,
        query_latency=latency,
        mean=bootmeans,
        p95=p95,
    )
    write_csv(path / "latency_summary.csv", summary)
    write_csv(path / "comparisons.csv", comparisons)
    write_csv(path / "raw_timing_resources.csv", rows)
    mismatches = [r for r in rows if not r["joint_contract_compatible"]]
    compatibility = {
        "all300_compatible": not mismatches,
        "rank_mismatches": len(mismatches),
        "final_rank_mismatches": sum(not r["quality_rank_compatible"] for r in rows),
        "candidate_mismatches": sum(not r["candidate_order_compatible"] for r in rows),
        "rrf_score_mismatches": sum(not r["rrf_scores_compatible"] for r in rows),
        "prefix_score_mismatches": sum(not r["prefix_scores_compatible"] for r in rows),
        "query_ids": sorted({r["query_id"] for r in mismatches}),
        "cohort_changed": False,
        "joint_analysis": "ALLOWED_ALL300"
        if not mismatches
        else "BLOCKED_ENTIRE_COHORT_NO_SUBSET_SELECTION",
    }
    save(path / "compatibility.json", compatibility)
    save(
        path / "summary.json",
        {"latency": summary, "comparisons": comparisons, "compatibility": compatibility},
    )
    if not mismatches:
        quality_rows = read_jsonl(ROOT / "train/rankings.jsonl")
        # Membership is an ID join, never an old strict298 positional slice.
        qdata = np.load(ROOT / "train/quality.npz")
        lookupq = {qid: i for i, qid in enumerate(qdata["query_ids"])}
        indices = [lookupq[q["query_id"]] for q in qs]
        quality = qdata["quality"][indices, :, 0]
        assert len(quality_rows) == 3061 * 5
        cost = latency.mean(axis=2)
        allocations, results = {}, []
        oracle_bootstrap = {}

        def annotate_route(name, route, result):
            if route is None:
                return
            allocations[name] = route
            idx = np.arange(len(route))
            boot = quality_bootstrap(
                np.column_stack([quality[idx, route], quality[:, 4], cost[idx, route], cost[:, 4]]),
                codes,
                draws,
            )
            oracle_bootstrap[name] = boot
            result.update(
                quality_ci=ci(boot[:, 0]),
                delta_quality_ci=ci(boot[:, 0] - boot[:, 1]),
                mean_latency_ms=float(cost[idx, route].mean()),
                mean_latency_ci=ci(boot[:, 2]),
                delta_mean_latency_ci=ci(boot[:, 2] - boot[:, 3]),
                mean_latency_ratio_ci=ci(boot[:, 2] / boot[:, 3]),
                uncertainty="conditional on fixed hindsight allocations; repeats kept with query",
            )

        budgets = [float((cost[:, 0] * (1 - b) + cost[:, 4] * b).sum()) for b in BUDGETS]
        for b, budget in zip(BUDGETS, budgets, strict=True):
            result = measured_milp(quality, cost, budget=budget)
            name = f"latency_budget_{b}"
            route = result.pop("routes")
            annotate_route(name, route, result)
            results.append(
                {
                    "policy": name,
                    "budget_total_ms": budget,
                    "measurement": "oracle_measured_input_replay_not_online_adaptive",
                    **result,
                }
            )
        for retention in (0.99, 1.0):
            target = float(quality[:, 4].sum() * retention)
            result = measured_milp(quality, cost, target_sum=target)
            name = f"latency_cost_retention_{retention}"
            route = result.pop("routes")
            annotate_route(name, route, result)
            results.append(
                {
                    "policy": name,
                    "target_sum_quality": target,
                    "measurement": "oracle_measured_input_replay_not_online_adaptive",
                    **result,
                }
            )
        np.savez_compressed(path / "latency_oracle_allocations.npz", **allocations)
        np.savez_compressed(path / "latency_oracle_bootstrap.npz", **oracle_bootstrap)
        save(path / "latency_oracle.json", results)


def run():
    if (ROOT / "completion.json").exists():
        print("Sealed experiment; use readonly verifier/replay")
        return
    verify_registration()
    if not (ROOT / "worker_completion.json").exists() or (ROOT / "blocker.json").exists():
        raise ValueError("GPU work incomplete or compatibility blocked")
    from adaptive_rag.routing.depth46_accounting import run as execution_accounting

    execution_accounting()
    comparator = analyze_cohort("train")
    for c in ("validation", "freshstack"):
        analyze_cohort(c, comparator)
    runtime_analysis("benchmark_original")
    selection = read_json(ROOT / "batch_selection.json")
    phase = "benchmark_original"
    if selection["selected_batch"] != 1:
        runtime_analysis("benchmark_optimized")
        phase = "benchmark_optimized"
    train = read_json(ROOT / "train/summary.json")
    runtime = read_json(ROOT / phase / "summary.json")
    best = train["fixed"][comparator]
    theoretical = next(r for r in train["constraints"] if r.get("policy") == "cost_relative_0.01")
    runtimefixed = runtime["latency"][comparator]
    runtime50 = runtime["latency"][4]
    latency_saving = 1 - runtimefixed["mean_ms"] / runtime50["mean_ms"]
    joint = runtime["compatibility"]["all300_compatible"]
    fixed_useful = (
        best["retention"] >= 0.99 - 1e-12 and best["pair_saving"] >= 0.30 and latency_saving >= 0.20
    )
    reserve = theoretical["pair_saving"] - best["pair_saving"]
    adaptive = reserve >= 0.10 - 1e-12
    recommendation = "INCONCLUSIVE" if not joint else "GO" if fixed_useful and adaptive else "NO-GO"
    save(
        ROOT / "decision_gate.json",
        {
            "recommendation": recommendation,
            "fixed_optimization_useful": fixed_useful if joint else None,
            "adaptive_reserve_sufficient": adaptive,
            "selected_fixed_depth": DEPTHS[comparator],
            "fixed_retention": best["retention"],
            "fixed_pair_saving": best["pair_saving"],
            "fixed_measured_mean_latency_saving": latency_saving,
            "runtime_regime": phase,
            "all300_joint_compatible": joint,
            "oracle_99pct_pair_saving": theoretical["pair_saving"],
            "additional_absolute_pair_saving": reserve,
            "additional_reserve_threshold": 0.10,
            "learnability_established": False,
            "h2_confirmed": False,
            "stage4_6c_authorized": False,
        },
    )
    save(
        ROOT / "analysis_completion.json",
        {
            "completed_at": timestamp(),
            "cohorts": ["train", "validation", "freshstack"],
            "new_fits": 0,
            "hold": True,
        },
    )


if __name__ == "__main__":
    run()
