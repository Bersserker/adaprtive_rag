"""Frozen FreshStack evaluation and predeclared statistics, after complete rankings."""

import argparse
import csv
import importlib.util
import math
import re
from collections import Counter, defaultdict

import joblib
import numpy as np
import pyndeval

from adaptive_rag.data.io import read_json, read_jsonl
from adaptive_rag.routing.diagnostics import near_set, regression, switch_class
from adaptive_rag.routing.evaluate import holm, paired_test
from adaptive_rag.routing.freshstack_data import ROOT, STRATEGIES, check_prior, save
from adaptive_rag.routing.freshstack_run import ReadOnlyQueryEncoder, checkpoint_name


def csv_save(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(
                {
                    k: __import__("json").dumps(v, ensure_ascii=False)
                    if isinstance(v, (dict, list))
                    else v
                    for k, v in r.items()
                }
            )


def binary_metrics(ranked, qrels):
    positive = {cid for cid, rel in qrels.items() if rel == 1}
    if not positive:
        raise ValueError("Positive-IDCG cohort required")
    if len(ranked) != len(set(ranked)):
        raise ValueError("Duplicate ranking IDs")
    if len(ranked) < 50:
        raise ValueError("Complete50 ranking required for the declared metric cutoffs")
    gain = sum(1 / math.log2(i + 2) for i, cid in enumerate(ranked[:5]) if cid in positive)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(5, len(positive))))
    out = {"ndcg5": gain / ideal}
    for k in [1, 3, 5, 10, 50]:
        out[f"recall{k}"] = len(set(ranked[:k]) & positive) / len(positive)
    positions = [i for i, cid in enumerate(ranked[:5], 1) if cid in positive]
    out["mrr5"] = 1 / min(positions) if positions else 0.0
    out["success5"] = float(bool(positions))
    for k in [5, 10, 20, 50]:
        unknown = sum(qrels.get(cid) is None for cid in ranked[:k])
        out[f"unknown_fraction{k}"] = unknown / k
    return out


def official_module():
    spec = importlib.util.spec_from_file_location(
        "freshstack_official_metrics", ROOT / "official/metrics.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def native_scores(natives, nuggets, ranking_by_strategy, cohort, binary):
    native = defaultdict(dict)
    mapping = defaultdict(list)
    for n in nuggets:
        if n["query_id"] in cohort:
            mapping[n["query_id"]].append(n["nugget_id"])
    native_qrels = []
    for r in natives:
        if r["query_id"] in cohort:
            native[r["nugget_id"]][r["corpus_id"]] = r["relevance"]
            native_qrels.append(
                pyndeval.SubtopicQrel(r["query_id"], r["nugget_id"], r["corpus_id"], r["relevance"])
            )
    evaluator = pyndeval.RelevanceEvaluator(native_qrels, measures=["alpha-nDCG@10"])
    official = official_module()
    out = {}
    parity = {}
    for strategy in STRATEGIES:
        results = {
            qid: {cid: float(50 - i) for i, cid in enumerate(ranking_by_strategy[strategy][qid])}
            for qid in cohort
        }
        # Strict rank scores preserve registered chunk-id tie order inside native evaluators.
        runs = [
            pyndeval.ScoredDoc(qid, cid, score)
            for qid, docs in results.items()
            for cid, score in docs.items()
        ]
        alpha = evaluator.evaluate(runs)
        for qid in cohort:
            top20 = set(ranking_by_strategy[strategy][qid][:20])
            covered = sum(
                any(rel == 1 and cid in top20 for cid, rel in native[nid].items())
                for nid in mapping[qid]
            )
            out[qid, strategy] = {
                "alpha_ndcg10": alpha[qid]["alpha-nDCG@10"],
                "coverage20": round(covered / len(mapping[qid]), 5),
            }
        original_alpha = official.alpha_ndcg(native, mapping, results, [10])["alpha-nDCG@10"]
        original_coverage = official.coverage(native, mapping, results, [20])["Coverage@20"]
        query_qrels = {
            qid: {cid: rel for cid, rel in binary[qid].items() if rel is not None} for qid in cohort
        }
        original_recall = official.recall(query_qrels, results, [50])["Recall@50"]
        calculated = {
            "alpha_ndcg10": round(
                np.mean([out[qid, strategy]["alpha_ndcg10"] for qid in cohort]), 4
            ),
            "coverage20": round(np.mean([out[qid, strategy]["coverage20"] for qid in cohort]), 4),
            "recall50": round(
                np.mean(
                    [
                        len(
                            set(ranking_by_strategy[strategy][qid])
                            & {c for c, r in binary[qid].items() if r == 1}
                        )
                        / sum(r == 1 for r in binary[qid].values())
                        for qid in cohort
                    ]
                ),
                4,
            ),
        }
        assert all(
            abs(a - b) < 1e-8
            for a, b in zip(
                calculated.values(),
                [original_alpha, original_coverage, original_recall],
                strict=True,
            )
        )
        parity[strategy] = {
            "official_alpha_ndcg10": original_alpha,
            "official_coverage20": original_coverage,
            "official_recall50": original_recall,
            "matches_per_query_aggregation": True,
        }
    save(ROOT / "manifests/official_metric_parity.json", parity)
    return out


def group_statistics(rows):
    dims = ["length_bin", "has_code", "has_technical_identifier", "high_gap", "has_headroom"]
    results = []
    total_gap = sum(r["gap"] for r in rows)
    total_regret = sum(r["regret"] for r in rows)
    for dim in dims:
        for value in sorted({str(r[dim]) for r in rows}):
            subset = [r for r in rows if str(r[dim]) == value]
            n = len(subset)
            result = {
                "dimension": dim,
                "value": value,
                "n": n,
                "small_group": n < 20,
                "mean_gap": sum(r["gap"] for r in subset) / n,
                "mean_regret": sum(r["regret"] for r in subset) / n,
                "mean_delta": sum(r["delta"] for r in subset) / n,
                "gap_share": sum(r["gap"] for r in subset) / total_gap if total_gap else None,
                "regret_share": sum(r["regret"] for r in subset) / total_regret
                if total_regret
                else None,
            }
            results.append(result)
    return results


def prediction_diagnostics(raw):
    raw = np.asarray(raw, dtype=float)
    if raw.ndim != 2 or raw.shape[1] != 4 or not np.isfinite(raw).all():
        raise ValueError("Finite four-strategy raw predictions required")
    clipped = np.clip(raw, 0, 1)
    maxima = clipped.max(axis=1, keepdims=True)
    return {
        "queries": len(raw),
        "prediction_values": int(raw.size),
        "raw_min": float(raw.min()),
        "raw_max": float(raw.max()),
        "raw_below_zero": int((raw < 0).sum()),
        "raw_above_one": int((raw > 1).sum()),
        "all_four_raw_below_zero_queries": int((raw < 0).all(axis=1).sum()),
        "all_four_raw_above_one_queries": int((raw > 1).all(axis=1).sum()),
        "clipped_max_tie_queries": int(((clipped == maxima).sum(axis=1) > 1).sum()),
        "upper_bound_max_tie_queries": int(((clipped == 1).sum(axis=1) > 1).sum()),
        "clipping_created_max_tie_queries": int(
            (
                ((clipped == maxima).sum(axis=1) > 1)
                & ((raw == raw.max(axis=1, keepdims=True)).sum(axis=1) == 1)
            ).sum()
        ),
        "interpretation": "Posthoc prediction diagnostics only; original clipped argmax routes unchanged",
    }


def linear_components(features, names, coefficients, intercept):
    names = list(names)
    groups = {
        "word_tfidf": np.array([n.startswith("word:") for n in names]),
        "char_tfidf": np.array([n.startswith("char:") for n in names]),
        "embedding": np.array([n.startswith("bge_cls_") for n in names]),
    }
    groups["technical"] = ~np.logical_or.reduce(list(groups.values()))
    pieces = {
        name: np.asarray(features[:, mask] @ coefficients[:, mask].T)
        for name, mask in groups.items()
    }
    pieces["intercept"] = np.broadcast_to(intercept, (features.shape[0], len(intercept)))
    assert np.allclose(
        sum(pieces.values()),
        np.asarray(features @ coefficients.T) + intercept,
        atol=1e-10,
        rtol=1e-10,
    )
    return pieces


def run():
    check_prior()
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    done = read_json(ROOT / "manifests/worker_completion.json")
    queries = read_jsonl(ROOT / "data/inference_queries.jsonl")
    assert done["successful_cells"] == 4 * len(queries)
    cohort = read_json(ROOT / "data/cohort.json")["positive_idcg_query_ids"]
    binary = defaultdict(dict)
    for r in read_jsonl(ROOT / "data/binary_query_qrels.jsonl"):
        binary[r["query_id"]][r["corpus_id"]] = r["relevance"]
    rankings = {s: {} for s in STRATEGIES}
    raw = {}
    routes = {}
    for q in queries:
        qid = q["query_id"]
        routes[qid] = read_json(ROOT / "routes" / (checkpoint_name(qid) + ".json"))
        for s in STRATEGIES:
            r = read_json(ROOT / "rankings" / (checkpoint_name(qid) + "-" + s + ".json"))
            assert r["status"] == "success" and len(r["items"]) == 50
            rankings[s][qid] = [h["corpus_id"] for h in r["items"]]
            raw[qid, s] = r
    native = native_scores(
        read_jsonl(ROOT / "data/native_nugget_qrels.jsonl"),
        read_jsonl(ROOT / "data/nuggets.jsonl"),
        rankings,
        cohort,
        binary,
    )
    cells = []
    scores = {}
    by_metric = {}
    for qid in cohort:
        for s in STRATEGIES:
            m = {**binary_metrics(rankings[s][qid], binary[qid]), **native[qid, s]}
            scores[qid, s] = m["ndcg5"]
            by_metric[qid, s] = m
            cells.append(
                {
                    "query_id": qid,
                    "strategy_id": s,
                    **m,
                    "timing_seconds": raw[qid, s]["timing_seconds"],
                }
            )
    policy_metrics = {}
    arrays = {}
    decisions = []
    for policy in plan["policies"]:
        chosen = [routes[qid]["choices"][policy] for qid in cohort]
        values = np.array([scores[qid, s] for qid, s in zip(cohort, chosen, strict=True)])
        arrays[policy] = values
        oracle = np.array([max(scores[qid, s] for s in STRATEGIES) for qid in cohort])
        fixed = np.array([scores[qid, "hybrid_rerank"] for qid in cohort])
        gap = float(np.mean(oracle - fixed))
        result = {
            k: float(np.mean([by_metric[qid, s][k] for qid, s in zip(cohort, chosen, strict=True)]))
            for k in by_metric[cohort[0], STRATEGIES[0]]
        }
        result.update(
            {
                "queries": len(cohort),
                "oracle": float(oracle.mean()),
                "gap": gap,
                "delta": float(np.mean(values - fixed)),
                "regret": float(np.mean(oracle - values)),
                "recovered_gap": float(np.mean(values - fixed)) / gap if gap > 0 else None,
                "strategy_distribution": dict(Counter(chosen)),
            }
        )
        counts = Counter(
            switch_class(s, float(v - f)) for s, v, f in zip(chosen, values, fixed, strict=True)
        )
        result["switches"] = {
            c: counts[c]
            for c in ["beneficial_switch", "harmful_switch", "neutral_switch", "no_switch"]
        }
        result["missed_opportunities"] = int(
            sum((oracle - fixed > 1e-12) & (oracle - values > 1e-12))
        )
        positive = float(np.maximum(values - fixed, 0).sum())
        negative = float(np.maximum(fixed - values, 0).sum())
        result["gross_gain_sum"] = positive
        result["harmful_loss_sum"] = negative
        result["harmful_loss_to_gross_gain"] = negative / positive if positive else None
        assert np.all(oracle >= values - 1e-12)
        policy_metrics[policy] = result
    fixed_metrics = {
        s: {
            k: float(np.mean([by_metric[qid, s][k] for qid in cohort]))
            for k in by_metric[cohort[0], s]
        }
        for s in STRATEGIES
    }
    observed = max(STRATEGIES, key=lambda s: fixed_metrics[s]["ndcg5"])
    texts = {q["query_id"]: q["query_text"] for q in queries}
    model = joblib.load("artifacts/stage4_1/models/ridge_all.joblib")
    bank = model.bank
    vectors = ReadOnlyQueryEncoder().encode([texts[qid] for qid in cohort])
    features = bank.transform([texts[qid] for qid in cohort], vectors, model.mode)
    raw_predictions = model.model.predict(features)
    components = linear_components(
        features, bank.names(model.mode), model.model.coef_, model.model.intercept_
    )
    component_rows = [
        {
            "query_id": qid,
            "strategy": s,
            **{name: float(values[i, j]) for name, values in components.items()},
            "raw_prediction": float(raw_predictions[i, j]),
        }
        for i, qid in enumerate(cohort)
        for j, s in enumerate(STRATEGIES)
    ]
    component_summary = [
        {
            "component": name,
            "strategy": s,
            "mean_signed_contribution": float(values[:, j].mean()),
            "mean_absolute_contribution": float(np.abs(values[:, j]).mean()),
            "p95_absolute_contribution": float(np.percentile(np.abs(values[:, j]), 95)),
            "max_absolute_contribution": float(np.abs(values[:, j]).max()),
        }
        for name, values in components.items()
        for j, s in enumerate(STRATEGIES)
    ]
    assert np.allclose(
        np.clip(raw_predictions, 0, 1),
        [[routes[qid]["predicted_quality"][s] for s in STRATEGIES] for qid in cohort],
        atol=1e-10,
        rtol=1e-10,
    )
    tokens = bank.tokenizer([texts[qid] for qid in cohort], padding=False, truncation=False)[
        "input_ids"
    ]
    for qid, tok, raw_prediction in zip(cohort, tokens, raw_predictions, strict=True):
        choice = routes[qid]["choices"]["ridge_all"]
        y = [scores[qid, s] for s in STRATEGIES]
        o = max(y)
        f = y[-1]
        r = scores[qid, choice]
        text = texts[qid]
        words = len(re.findall(r"\w+", text))
        term = bank.word.build_analyzer()(text)
        row = {
            "query_id": qid,
            "query_text": text,
            "selected_strategy": choice,
            "fixed_score": f,
            "router_score": r,
            "oracle_score": o,
            "gap": o - f,
            "regret": o - r,
            "delta": r - f,
            "optimal_set": near_set(y),
            "all_zero_at_5": o <= 1e-12,
            "switch_class": switch_class(choice, r - f),
            "missed_opportunity": o - f > 1e-12 and o - r > 1e-12,
            "no_switch_missed": choice == "hybrid_rerank" and o - f > 1e-12,
            "has_headroom": o - f > 1e-12,
            "high_gap": o - f >= 0.1 - 1e-12,
            "chars": len(text),
            "words": words,
            "bge_tokens": len(tok),
            "has_code": bool(
                re.search(r"```|(?m:^ {4}\S)|\b(?:import|def|class|function)\s+\w", text)
            ),
            "has_technical_identifier": bool(
                re.search(r"\b\w+_\w+\b|\b[A-Z][a-z]+[A-Z]\w*|\w+\.\w+\(", text)
            ),
            "length_bin": next(
                (f"<={b}" for b in plan["diagnostics"]["word_bins"] if words <= b), ">300"
            ),
            "word_tfidf_oov_fraction": sum(t not in bank.word.vocabulary_ for t in term) / len(term)
            if term
            else None,
            "ridge_feature_dimension": routes[qid]["feature_dimension"],
            "raw_predictions_outside_unit_interval": int(
                ((raw_prediction < 0) | (raw_prediction > 1)).sum()
            ),
            "clipped_max_tie_set": [
                s
                for s in STRATEGIES
                if routes[qid]["predicted_quality"][s]
                == max(routes[qid]["predicted_quality"].values())
            ],
        }
        for s in STRATEGIES:
            row["actual_" + s] = scores[qid, s]
            row["predicted_" + s] = routes[qid]["predicted_quality"][s]
            row["raw_predicted_" + s] = float(raw_prediction[STRATEGIES.index(s)])
        decisions.append(row)
    sensitivity = []
    for tau in plan["diagnostics"]["near_ties"]:
        actions = Counter(switch_class(r["selected_strategy"], r["delta"], tau) for r in decisions)
        sensitivity.append(
            {
                "tau": tau,
                **dict(actions),
                "headroom_queries": sum(r["gap"] > tau + 1e-12 for r in decisions),
                "missed_opportunities": sum(
                    r["gap"] > tau + 1e-12 and r["regret"] > tau + 1e-12 for r in decisions
                ),
                "near_optimal_nonzero": sum(
                    r["regret"] <= tau + 1e-12 and not r["all_zero_at_5"] for r in decisions
                ),
            }
        )
    optimal = {
        "positive_gap_queries": sum(r["has_headroom"] for r in decisions),
        "fixed_optimal_queries": sum("hybrid_rerank" in r["optimal_set"] for r in decisions),
        "all_zero_at_5": sum(r["all_zero_at_5"] for r in decisions),
        "unique_winners": dict(
            Counter(r["optimal_set"][0] for r in decisions if len(r["optimal_set"]) == 1)
        ),
        "inclusive_optima": {s: sum(s in r["optimal_set"] for r in decisions) for s in STRATEGIES},
        "inclusive_optima_nonzero": {
            s: sum(s in r["optimal_set"] and not r["all_zero_at_5"] for r in decisions)
            for s in STRATEGIES
        },
        "strict_wins_vs_fixed": {
            s: sum(scores[qid, s] > scores[qid, "hybrid_rerank"] + 1e-12 for qid in cohort)
            for s in STRATEGIES
        },
    }
    groups = [re.sub(r"\W+", " ", texts[qid].casefold()).strip() for qid in cohort]
    comparisons = {}
    for s in STRATEGIES[:3]:
        comparisons[s + "-vs-hybrid_rerank"] = paired_test(
            [scores[qid, s] for qid in cohort],
            [scores[qid, "hybrid_rerank"] for qid in cohort],
            groups,
        )
    comparisons["ridge_all-vs-hybrid_rerank"] = paired_test(
        arrays["ridge_all"], [scores[qid, "hybrid_rerank"] for qid in cohort], groups
    )
    holm(comparisons)
    ordered = sorted(set(groups))
    positions = [[i for i, g in enumerate(groups) if g == key] for key in ordered]
    sizes = np.array([len(p) for p in positions])
    draws = np.random.default_rng(42).integers(0, len(ordered), size=(2000, len(ordered)))
    samples = {}
    differences = {
        "oracle_gap": np.array([r["gap"] for r in decisions]),
        "ridge_vs_fixed": np.array([r["delta"] for r in decisions]),
        "ridge_vs_observed_best": arrays["ridge_all"]
        - np.array([scores[qid, observed] for qid in cohort]),
    }
    for s in STRATEGIES[:3]:
        differences[s + "_vs_fixed"] = np.array(
            [scores[qid, s] - scores[qid, "hybrid_rerank"] for qid in cohort]
        )
    for name, d in differences.items():
        sums = np.array([d[p].sum() for p in positions])
        samples[name] = sums[draws].sum(1) / sizes[draws].sum(1)
    np.savez_compressed(ROOT / "bootstrap_results.npz", draws=draws, **samples)
    bootstrap = {
        name: {
            "mean": float(differences[name].mean()),
            "ci": np.quantile(v, [0.025, 0.975]).tolist(),
        }
        for name, v in samples.items()
    }
    groups_analysis = group_statistics(decisions)
    regression_errors = [
        {
            "strategy": s,
            **regression(
                [r["actual_" + s] for r in decisions], [r["predicted_" + s] for r in decisions]
            ),
        }
        for s in STRATEGIES
    ]
    for s in STRATEGIES[:3]:
        regression_errors.append(
            {
                "strategy": s + "-fixed",
                **regression(
                    [r["actual_" + s] - r["fixed_score"] for r in decisions],
                    [r["predicted_" + s] - r["predicted_hybrid_rerank"] for r in decisions],
                ),
            }
        )
    summary = {
        "cohort_queries": len(cohort),
        "fixed": fixed_metrics,
        "observed_best_fixed": observed,
        "pooling_by_strategy": {
            s: {
                "queries_with_unknown_top5": sum(
                    by_metric[qid, s]["unknown_fraction5"] > 0 for qid in cohort
                ),
                "queries_all_unknown_top5": sum(
                    by_metric[qid, s]["unknown_fraction5"] == 1 for qid in cohort
                ),
                "query_fraction_with_unknown_top5": float(
                    np.mean([by_metric[qid, s]["unknown_fraction5"] > 0 for qid in cohort])
                ),
                "query_fraction_all_unknown_top5": float(
                    np.mean([by_metric[qid, s]["unknown_fraction5"] == 1 for qid in cohort])
                ),
            }
            for s in STRATEGIES
        },
        "oracle_gap_vs_observed_best_fixed_descriptive": (
            policy_metrics["ridge_all"]["oracle"] - fixed_metrics[observed]["ndcg5"]
        ),
        "primary": policy_metrics["ridge_all"],
        "policies": policy_metrics,
        "optimal": optimal,
        "bootstrap": bootstrap,
        "comparisons": comparisons,
        "bootstrap_unit": "exact-normalized-query groups"
        if len(ordered) < len(cohort)
        else "individual Stack Overflow query",
        "resampling_groups": len(ordered),
        "near_tie_sensitivity": sensitivity,
        "groups": groups_analysis,
        "regression_errors": regression_errors,
        "prediction_diagnostics": prediction_diagnostics(raw_predictions),
        "linear_component_summary": component_summary,
        "metrics_interpretation": (
            "Exploratory external LangChain development pilot; GPT-4o-derived published judgments; "
            "unjudged is unknown/numerically zero only for metrics"
        ),
    }
    csv_save(ROOT / "per_query_strategy_scores.csv", cells)
    csv_save(ROOT / "per_query_routes.csv", decisions)
    csv_save(ROOT / "diagnostic_groups.csv", groups_analysis)
    csv_save(ROOT / "near_tie_sensitivity.csv", sensitivity)
    csv_save(ROOT / "regression_errors.csv", regression_errors)
    csv_save(ROOT / "prediction_component_contributions.csv", component_rows)
    csv_save(ROOT / "prediction_component_summary.csv", component_summary)
    csv_save(
        ROOT / "bootstrap_results.csv",
        [
            {"iteration": i, **{name: float(v[i]) for name, v in samples.items()}}
            for i in range(2000)
        ],
    )
    examples = []
    for category, predicate in [
        ("harmful", lambda r: r["delta"] < -1e-12),
        ("missed", lambda r: r["missed_opportunity"]),
    ]:
        examples.extend(
            {"diagnostic_category": category, **r}
            for r in sorted(
                filter(predicate, decisions), key=lambda r: (-r["regret"], r["query_id"])
            )[:10]
        )
    csv_save(ROOT / "diagnostic_examples.csv", examples)
    save(ROOT / "metrics.json", summary)
    save(ROOT / "decisions.json", decisions)
    save(
        ROOT / "manifests/bootstrap_groups.json",
        {"group_keys": ordered, "positions": positions, "query_ids": cohort},
    )
    print(
        "FreshStack evaluation complete:",
        {
            k: summary["primary"][k]
            for k in [
                "ndcg5",
                "oracle",
                "gap",
                "delta",
                "recovered_gap",
                "regret",
                "switches",
                "missed_opportunities",
            ]
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run()
