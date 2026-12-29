"""Fixed-budget Stage4.1 training and query-only validation; no retrieval or LLM calls."""

import shutil
import time
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.multioutput import MultiOutputRegressor
from threadpoolctl import threadpool_limits

from adaptive_rag.annotation32.gemma26_eval import csv_save
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp, write_jsonl
from adaptive_rag.routing.data import ROOT, STRATEGIES
from adaptive_rag.routing.evaluate import holm, paired_test, summarize
from adaptive_rag.routing.features import FeatureBank
from adaptive_rag.routing.policies import Router, random_route, rule


def targets(records, queries):
    y = np.array(
        [
            [records[q["query_id"]]["strategies"][s]["metrics"]["ndcg_at_5"] for s in STRATEGIES]
            for q in queries
        ]
    )
    if not np.isfinite(y).all() or np.any(y < 0) or np.any(y > 1):
        raise ValueError("Invalid quality targets")
    nonzero = y.max(1) > 1e-12
    optimum = y >= y.max(1)[:, None] - 1e-12
    # np.argmax only resolves the first True within a retained optimal set.
    labels = optimum.argmax(1)
    return y, nonzero, optimum, labels


def run():
    plan = read_json(ROOT / "plans/STAGE4_1_PLAN.json")
    for p, sha in plan["hashes"].items():
        if file_hash(Path(p)) != sha:
            raise ValueError("Registered protocol/code/config changed: " + p)
    for p, sha in read_json(ROOT / "manifests/dataset.json")["hashes"].items():
        if file_hash(Path(p)) != sha:
            raise ValueError("Registered dataset input changed: " + p)
    status = read_json(ROOT / "manifests/retrieval_status.json")
    if status["status"] != "completed":
        raise ValueError("Wait for complete retrieval and query embeddings")
    queries = {s: read_jsonl(ROOT / ("datasets/" + s + ".jsonl")) for s in ("train", "validation")}
    records = {
        q["query_id"]: read_json(ROOT / ("datasets/retrieval_records/" + q["query_id"] + ".json"))
        for values in queries.values()
        for q in values
    }
    train, val = queries["train"], queries["validation"]
    texts = {s: [q["query_text"] for q in qs] for s, qs in queries.items()}
    embeddings = {
        s: np.stack(
            [
                np.load(
                    ROOT / ("features/query_embeddings/" + text_hash(q["query_text"]) + ".npy"),
                    allow_pickle=False,
                )
                for q in qs
            ]
        )
        for s, qs in queries.items()
    }
    for phase in queries:
        np.save(
            ROOT / ("features/" + phase + "_query_embeddings.npy"),
            embeddings[phase],
            allow_pickle=False,
        )
    y, nonzero, optimum, labels = targets(records, train)
    matrix = []
    for qs in queries.values():
        yy, mask, oo, ll = targets(records, qs)
        for i, q in enumerate(qs):
            matrix.append(
                {
                    **q,
                    **{s + "_ndcg5": float(yy[i, j]) for j, s in enumerate(STRATEGIES)},
                    "oracle_score": float(yy[i].max()),
                    "optimal_strategy_set": "|".join(np.array(STRATEGIES)[oo[i]]),
                    "all_zero": bool(not mask[i]),
                    "tie_count": int(oo[i].sum()),
                    "classification_target": STRATEGIES[ll[i]] if mask[i] else None,
                    "ranking_reference": "datasets/retrieval_records/" + q["query_id"] + ".json",
                }
            )
    csv_save(ROOT / "datasets/training_matrix.csv", matrix)
    for phase in queries:
        rows = [r for r in matrix if r["split"] == phase]
        active = [r for r in rows if not r["all_zero"]]
        summary = {
            "queries": len(rows),
            "all_zero": len(rows) - len(active),
            "unique_optima": sum(r["tie_count"] == 1 for r in active),
            "tied_nonzero": sum(r["tie_count"] > 1 for r in active),
            "unique_winners": {
                s: sum(r["optimal_strategy_set"] == s for r in active) for s in STRATEGIES
            },
            "inclusive_optima_nonzero": {
                s: sum(s in r["optimal_strategy_set"].split("|") for r in active)
                for s in STRATEGIES
            },
            "tie_choice_targets_nonzero": dict(Counter(r["classification_target"] for r in active)),
            "cheaper_not_worse_than_rerank": sum(
                any(r[s + "_ndcg5"] >= r["hybrid_rerank_ndcg5"] - 1e-12 for s in STRATEGIES[:-1])
                for r in rows
            ),
            "mean_regret": {
                s: float(np.mean([r["oracle_score"] - r[s + "_ndcg5"] for r in rows]))
                for s in STRATEGIES
            },
            "by_query_type": {},
        }
        for typ in sorted({r["query_type"] for r in rows}):
            subset = [r for r in rows if r["query_type"] == typ]
            summary["by_query_type"][typ] = {
                "queries": len(subset),
                "all_zero": sum(r["all_zero"] for r in subset),
                "strategy_means": {
                    s: float(np.mean([r[s + "_ndcg5"] for r in subset])) for s in STRATEGIES
                },
            }
        atomic_json(ROOT / ("metrics/targets_" + phase + ".json"), summary)
    # Cost coefficients are frozen from TRAIN observations before prediction comparison.
    reused_train = [
        records[q["query_id"]]
        for q in train
        if records[q["query_id"]]["origin"] == "stage3_verified"
    ]
    base_costs = [
        float(np.mean([r["strategies"][s]["stage3_latency_ms"] for r in reused_train]))
        for s in STRATEGIES
    ]
    embed_ms = [
        read_json(ROOT / ("features/query_embeddings/" + text_hash(q["query_text"]) + ".json"))[
            "seconds"
        ]
        * 1000
        for q in train
    ]
    costs = {
        "strategies_ms": dict(zip(STRATEGIES, base_costs, strict=True)),
        "training_cost_queries": len(reused_train),
        "embedding_mean_ms": float(np.mean(embed_ms)),
        "source": "stage3 independent per-strategy timing, TRAIN subset only",
        "online_latency": False,
    }
    atomic_json(ROOT / "manifests/cost_coefficients.json", costs)
    # This additional code did not exist during retrieval registration. Freeze it before first fit.
    fit_files = ["data.py", "train.py", "features.py", "policies.py", "evaluate.py", "inference.py"]
    hashes = {
        str(Path("src/adaptive_rag/routing") / name): file_hash(
            Path("src/adaptive_rag/routing") / name
        )
        for name in fit_files
    }
    execution = {
        "code_sha256": hashes,
        "plan_sha256": file_hash(ROOT / "plans/STAGE4_1_PLAN.json"),
        "matrix_sha256": file_hash(ROOT / "datasets/training_matrix.csv"),
        "cost_coefficients_sha256": file_hash(ROOT / "manifests/cost_coefficients.json"),
        "target_scale": "weak Source Anchor Binary",
        "interpretation_budget": {"train_sample": 100, "permutation_repeats": 3, "seed": 42},
    }
    execution_path = ROOT / "manifests/training_execution.json"
    if execution_path.exists():
        previous = read_json(execution_path)
        if any(previous[k] != v for k, v in execution.items()):
            raise ValueError("Training resume frozen to a different implementation or data")
    else:
        atomic_json(execution_path, {"registered_before_first_fit": timestamp(), **execution})
    source_snapshot = ROOT / "plans/source"
    source_snapshot.mkdir(exist_ok=True)
    for source in Path("src/adaptive_rag/routing").glob("*.py"):
        target = source_snapshot / source.name
        if not target.exists():
            shutil.copyfile(source, target)
    bank_path = ROOT / "features/feature_bank.joblib"
    if bank_path.exists():
        bank = joblib.load(bank_path)
    else:
        bank = FeatureBank().fit(texts["train"])
        joblib.dump(bank, bank_path)
    modes = ["technical", "tfidf", "embedding", "tfidf+technical", "embedding+technical", "all"]
    xtrain = {m: bank.transform(texts["train"], embeddings["train"], m) for m in modes}
    atomic_json(
        ROOT / "features/manifest.json",
        {
            "fit_query_ids": plan["memberships"]["train"],
            "not_fit_validation": True,
            "dimensions": {m: x.shape[1] for m, x in xtrain.items()},
            "bank_sha256": file_hash(bank_path),
        },
    )
    cfg = plan["configuration"]["models"]
    fitted = {}
    timings, interpretation = {}, {}
    names = {
        "technical": "B8_technical_lr",
        "tfidf": "B7_tfidf_lr",
        "embedding": "B9_embedding_lr",
        "all": "B10_combined_lr",
        "tfidf+technical": "A4_tfidf_technical_lr",
        "embedding+technical": "A5_embedding_technical_lr",
    }
    for mode in modes:
        name = names[mode]
        p = ROOT / ("models/" + name + ".joblib")
        started = time.perf_counter()
        if p.exists():
            router = joblib.load(p)
        else:
            model = LogisticRegression(**cfg["logistic"], random_state=42)
            model.fit(xtrain[mode][nonzero], labels[nonzero])
            router = Router(bank, model, mode, "classifier")
            joblib.dump(router, p)
        fitted[name] = router
        timings[name] = time.perf_counter() - started
        coef = np.abs(router.model.coef_).mean(axis=0)
        names_in = bank.names(mode)
        interpretation[name] = [
            {"feature": names_in[i], "mean_abs_coefficient": float(coef[i])}
            for i in np.argsort(coef)[-30:][::-1]
        ]
        np.savez_compressed(
            ROOT / ("features/" + name + "_coefficients.npz"),
            coefficients=router.model.coef_,
            classes=router.model.classes_,
            feature_names=np.array(names_in),
        )
        print("fitted", name, timings[name], flush=True)
    boosting = cfg["boosting"].copy()
    boosting.pop("implementation")
    boosting.pop("features")
    boosting["random_state"] = 42
    specs = [
        ("B11_hist_gradient_boost", "technical", "boost_classifier"),
        ("ridge_all", "all", "regression"),
        ("gradient_boost_quality", "technical", "boost_regression"),
    ]
    for name, mode, kind in specs:
        p = ROOT / ("models/" + name + ".joblib")
        started = time.perf_counter()
        if p.exists():
            router = joblib.load(p)
        else:
            if kind == "boost_classifier":
                model = HistGradientBoostingClassifier(**boosting)
                model.fit(xtrain[mode][nonzero].toarray(), labels[nonzero])
            elif kind == "boost_regression":
                model = MultiOutputRegressor(HistGradientBoostingRegressor(**boosting), n_jobs=1)
                model.fit(xtrain[mode].toarray(), y)
            else:
                model = Ridge(**cfg["ridge"])
                model.fit(xtrain[mode], y)
            router = Router(bank, model, mode, kind)
            joblib.dump(router, p)
        fitted[name] = router
        timings[name] = time.perf_counter() - started
        print("fitted", name, timings[name], flush=True)
    sample = np.random.default_rng(42).choice(
        np.flatnonzero(nonzero), min(100, int(nonzero.sum())), replace=False
    )
    permutation = permutation_importance(
        fitted["B11_hist_gradient_boost"].model,
        xtrain["technical"][sample].toarray(),
        labels[sample],
        n_repeats=3,
        random_state=42,
        n_jobs=1,
    )
    atomic_json(
        ROOT / "features/boosting_permutation_train.json",
        {
            "in_sample_diagnostic": True,
            "sample_size": len(sample),
            "features": [
                {"feature": name, "mean": float(mean), "std": float(std)}
                for name, mean, std in zip(
                    bank.names("technical"),
                    permutation.importances_mean,
                    permutation.importances_std,
                    strict=True,
                )
            ],
        },
    )
    np.savez_compressed(
        ROOT / "features/ridge_quality_coefficients.npz",
        coefficients=fitted["ridge_all"].model.coef_,
        feature_names=np.array(bank.names("all")),
        strategies=np.array(STRATEGIES),
    )
    quality_predictions = {}
    for name in ("ridge_all", "gradient_boost_quality"):
        parent = fitted[name]
        xval = bank.transform(texts["validation"], embeddings["validation"], parent.mode)
        if parent.kind == "boost_regression":
            xval = xval.toarray()
        values = np.clip(parent.model.predict(xval), 0, 1)
        quality_predictions[name] = values
        write_jsonl(
            ROOT / ("predictions/" + name + "_quality.jsonl"),
            [
                {
                    "query_id": q["query_id"],
                    **{strategy: float(values[i, j]) for j, strategy in enumerate(STRATEGIES)},
                }
                for i, q in enumerate(val)
            ],
        )
    atomic_json(ROOT / "features/coefficients_top.json", interpretation)
    atomic_json(ROOT / "models/training_times.json", timings)
    for regname in ("ridge_all", "gradient_boost_quality"):
        for epsilon in cfg["epsilon"]:
            parent = fitted[regname]
            candidate_costs = base_costs.copy()
            if parent.mode in ("embedding", "embedding+technical", "all"):
                candidate_costs[0] += costs["embedding_mean_ms"]
            fitted[regname + f"_epsilon_{epsilon:.2f}"] = Router(
                bank, parent.model, parent.mode, parent.kind, candidate_costs, epsilon
            )
    majority = int(Counter(labels[nonzero]).most_common()[0][0])
    # Explicit tie on counts, then fixed order, rather than dependence on Counter insertion.
    counts = Counter(labels[nonzero])
    majority = min(counts, key=lambda i: (-counts[i], i))
    policies = {
        f"B{i}_fixed_{s}": (lambda t, e, selected=s: [selected] * len(t))
        for i, s in enumerate(STRATEGIES)
    }
    policies["B5_rule"] = lambda t, e: [rule(x) for x in t]
    policies["B6_majority"] = lambda t, e: [STRATEGIES[majority]] * len(t)
    for seed in cfg["random_seeds"]:
        policies[f"B4_random_seed{seed}"] = lambda t, e, seed=seed: [
            random_route(x, seed) for x in t
        ]
    for name, router in fitted.items():
        policies[name] = router.predict
    registry = {}
    for name in policies:
        if name in fitted:
            parent = name.split("_epsilon_")[0] if "_epsilon_" in name else name
            registry[name] = {
                "kind": "learned",
                "model": "models/" + parent + ".joblib",
                "epsilon": fitted[name].epsilon,
                "costs": fitted[name].costs,
            }
        elif name.startswith("B4_"):
            registry[name] = {"kind": "random", "seed": int(name.split("seed")[1])}
        elif name == "B5_rule":
            registry[name] = {"kind": "rule"}
        else:
            registry[name] = {
                "kind": "constant",
                "strategy": STRATEGIES[majority]
                if name == "B6_majority"
                else next(s for s in STRATEGIES if name.endswith(s)),
            }
    atomic_json(ROOT / "models/policy_registry.json", registry)
    # All predictions are query-only: strings plus cached BGE of the same string, never query_id.
    metrics, per_query, choices_by_name = {}, [], {}
    for name, predictor in policies.items():
        warmtext, warmvec = texts["validation"][:1], embeddings["validation"][:1]
        predictor(warmtext, warmvec)
        choices, durations = [], []
        for i, text in enumerate(texts["validation"]):
            start = time.perf_counter()
            choices.extend(predictor([text], embeddings["validation"][i : i + 1]))
            durations.append((time.perf_counter() - start) * 1000)
        if name in fitted and "_epsilon_" not in name:
            restored = joblib.load(ROOT / ("models/" + name + ".joblib"))
            assert restored.predict(warmtext, warmvec) == choices[:1]
        choices_by_name[name] = choices
        result = summarize(val, records, choices)
        is_embedding = name in fitted and fitted[name].mode in (
            "embedding",
            "embedding+technical",
            "all",
        )
        retrieval_cost = [base_costs[STRATEGIES.index(s)] for s in choices]
        total_cost = [
            c + d + (costs["embedding_mean_ms"] if is_embedding and s == "bm25" else 0)
            for c, d, s in zip(retrieval_cost, durations, choices, strict=True)
        ]
        result.update(
            {
                "router_feature_inference_mean_ms": float(np.mean(durations)),
                "router_feature_inference_median_ms": float(np.median(durations)),
                "router_feature_inference_p95_ms": float(np.percentile(durations, 95)),
                "embedding_usage_rate": 1.0 if is_embedding else result["retrieval_embedding_rate"],
                "estimated_cost_ms": float(np.mean(total_cost)),
                "feature_embedding": is_embedding,
                "estimated_cost_online_measured": False,
                "by_query_type": {},
            }
        )
        for typ in sorted({q["query_type"] for q in val}):
            idx = [i for i, q in enumerate(val) if q["query_type"] == typ]
            result["by_query_type"][typ] = summarize(
                [val[i] for i in idx], records, [choices[i] for i in idx]
            )
        metrics[name] = result
        for i, q in enumerate(val):
            selected = records[q["query_id"]]["strategies"][choices[i]]["metrics"]
            per_query.append(
                {
                    "policy": name,
                    "query_id": q["query_id"],
                    "source_group": q["source_group"],
                    "query_type": q["query_type"],
                    "selected_strategy": choices[i],
                    **selected,
                    "oracle": result["oracle"],  # overwritten to per-query below
                    "router_feature_inference_ms": durations[i],
                    "estimated_cost_ms": total_cost[i],
                }
            )
            per_query[-1]["oracle"] = max(
                records[q["query_id"]]["strategies"][s]["metrics"]["ndcg_at_5"] for s in STRATEGIES
            )
            per_query[-1]["regret"] = per_query[-1]["oracle"] - selected["ndcg_at_5"]
            parent = name.split("_epsilon_")[0]
            for j, strategy in enumerate(STRATEGIES):
                per_query[-1]["predicted_" + strategy + "_ndcg5"] = (
                    float(quality_predictions[parent][i, j])
                    if parent in quality_predictions
                    else None
                )
        print("evaluated", name, result["ndcg_at_5"], flush=True)
    groups = [q["source_group"] for q in val]
    arrays = {
        name: [
            records[q["query_id"]]["strategies"][s]["metrics"]["ndcg_at_5"]
            for q, s in zip(val, choices, strict=True)
        ]
        for name, choices in choices_by_name.items()
    }
    comparisons = {}
    for name in policies:
        if name.startswith(("B0_", "B1_", "B2_", "B3_", "B4_")):
            continue
        for reference in ("B3_fixed_hybrid_rerank", "B5_rule", "B4_random_seed42"):
            if name == reference:
                continue
            comparisons[name + "__vs__" + reference] = paired_test(
                arrays[name], arrays[reference], groups
            )
            comparisons[name + "__vs__" + reference]["absolute_regret"] = metrics[name][
                "mean_regret"
            ]
    holm(comparisons)
    atomic_json(ROOT / "metrics/statistical_comparisons.json", comparisons)
    csv_save(ROOT / "per_query_predictions.csv", per_query)
    atomic_json(ROOT / "predictions/routes.json", choices_by_name)
    atomic_json(
        ROOT / "metrics.json",
        {
            "status": "completed_exploratory",
            "policies": metrics,
            "baseline": "hybrid_rerank",
            "primary_expected_quality": "ridge_all",
            "comparisons": comparisons,
            "costs": costs,
        },
    )
    comparison_rows = []
    for name, result in metrics.items():
        row = {"policy": name, **{k: v for k, v in result.items() if not isinstance(v, dict)}}
        comparison_rows.append(row)
    csv_save(ROOT / "router_comparison.csv", comparison_rows)
    atomic_json(
        ROOT / "manifests/training_status.json",
        {"status": "completed", "policies": len(policies), "created_at": timestamp()},
    )
    print("Training and validation complete", flush=True)


if __name__ == "__main__":
    with threadpool_limits(limits=4):
        run()
