"""OOF quality, decision diagnostics and preregistered gate; no new model fits."""

import math
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
from scipy import sparse
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score

from adaptive_rag.data.io import file_hash, read_json, read_jsonl
from adaptive_rag.routing.efficiency44 import BUDGETS, RECORDS, STRATEGIES, TRAIN, write_csv
from adaptive_rag.routing.efficiency44_analysis import group_draws, quality_bootstrap
from adaptive_rag.routing.evaluate import holm, paired_test
from adaptive_rag.routing.raar import ROOT, TOL, validate_registration
from adaptive_rag.routing.robust432 import save


def decision_metrics(y, run):
    gain = y[:, 3] - y[:, 2]
    chosen = np.where(run == 1, y[:, 3], y[:, 2])
    delta = chosen - y[:, 3]
    binary = y[:, 2:].max(axis=1)
    gap = float((binary - y[:, 3]).mean())
    return {
        "queries": len(y),
        "ndcg5": float(chosen.mean()),
        "delta_fixed": float(delta.mean()),
        "delta_rrf": float((chosen - y[:, 2]).mean()),
        "binary_regret": float((binary - chosen).mean()),
        "recovered_binary_gap": float(delta.mean() / gap) if gap > 0 else None,
        "calls": int(run.sum()),
        "call_fraction": float(run.mean()),
        "call_saving": float(1 - run.mean()),
        "pairs": int(run.sum()) * 50,
        "beneficial_calls": int(((run == 1) & (gain > TOL)).sum()),
        "harmful_calls": int(((run == 1) & (gain < -TOL)).sum()),
        "neutral_calls": int(((run == 1) & (abs(gain) <= TOL)).sum()),
        "beneficial_skipping": int(((run == 0) & (gain < -TOL)).sum()),
        "harmful_skipping": int(((run == 0) & (gain > TOL)).sum()),
        "neutral_skipping": int(((run == 0) & (abs(gain) <= TOL)).sum()),
        "missed_positive_gains": int(((run == 0) & (gain > TOL)).sum()),
        "gross_gain_vs_fixed": float(np.maximum(delta, 0).sum()),
        "gross_loss_vs_fixed": float(-np.minimum(delta, 0).sum()),
    }


def extended_metrics(qs):
    ids = {q["query_id"] for q in qs}
    anchors = defaultdict(dict)
    # Shared development file: only allowlisted Train IDs enter any computation/export.
    for r in read_jsonl(Path("data/processed/dev_v1/qrels.jsonl")):
        if r["query_id"] in ids:
            assert r["relevance"] == 1 and r["status"] == "source_anchor"
            anchors[r["query_id"]][r["chunk_id"]] = 1
    assert set(anchors) == ids
    metric_names = [
        "ndcg5",
        "ndcg10",
        "recall1",
        "recall3",
        "recall5",
        "recall10",
        "mrr5",
        "success5",
    ]
    result = np.empty((len(qs), 4, len(metric_names)))
    for i, q in enumerate(qs):
        record = read_json(RECORDS / f"{q['query_id']}.json")
        known = set(anchors[q["query_id"]])
        for j, s in enumerate(STRATEGIES):
            ranking = [h["chunk_id"] for h in record["strategies"][s]["ranking"]]
            ndcg = []
            for k in (5, 10):
                ideal = sum(1 / math.log2(p + 2) for p in range(min(k, len(known))))
                ndcg.append(
                    sum(
                        1 / math.log2(p + 2)
                        for p, chunk in enumerate(ranking[:k])
                        if chunk in known
                    )
                    / ideal
                )
            result[i, j] = [
                *ndcg,
                *[len(set(ranking[:k]) & known) / len(known) for k in (1, 3, 5, 10)],
                next((1 / (p + 1) for p, chunk in enumerate(ranking[:5]) if chunk in known), 0),
                int(bool(set(ranking[:5]) & known)),
            ]
    return metric_names, result


def run():
    if (ROOT / "completion.json").exists():
        print("Sealed results retained; reproduce with replay_no_fit.py in a temporary directory")
        return
    validate_registration()
    qs = read_jsonl(TRAIN)
    data = np.load(ROOT / "oof.npz")
    y = data["quality"]
    groups = [q["source_component"] for q in qs]
    policies = {r: data[r + "_route"] for r in ("A", "B", "C", "heuristic")}
    rng_order = np.random.default_rng(42).permutation(len(qs))
    random = np.zeros(len(qs), int)
    random[rng_order[: int(policies["C"].sum())]] = 1
    policies["random_matched_C"] = random
    policies["always_rrf"] = np.zeros(len(qs), int)
    policies["fixed_rerank"] = np.ones(len(qs), int)
    policies["binary_oracle"] = (y[:, 3] > y[:, 2]).astype(int)
    rows = [
        {
            "policy": name,
            **decision_metrics(y, route),
            "status": "true_outer_OOF"
            if name in ("A", "B", "C", "heuristic")
            else "hindsight"
            if name == "binary_oracle"
            else "fixed_or_label_blind",
        }
        for name, route in policies.items()
    ]
    values = np.column_stack([np.where(r == 1, y[:, 3], y[:, 2]) for r in policies.values()])
    levels, codes, draws = group_draws(groups)
    boot = quality_bootstrap(values, codes, draws)
    savings = quality_bootstrap(np.column_stack([1 - r for r in policies.values()]), codes, draws)
    fixed_col = list(policies).index("fixed_rerank")
    for j, row in enumerate(rows):
        row.update(
            quality_ci95=np.quantile(boot[:, j], [0.025, 0.975]).tolist(),
            delta_ci95=np.quantile(boot[:, j] - boot[:, fixed_col], [0.025, 0.975]).tolist(),
            call_saving_ci95=np.quantile(savings[:, j], [0.025, 0.975]).tolist(),
        )
    comparisons = {
        f"{a}_vs_{b}": paired_test(
            values[:, list(policies).index(a)], values[:, list(policies).index(b)], groups
        )
        for a, b in (
            ("A", "fixed_rerank"),
            ("B", "fixed_rerank"),
            ("C", "fixed_rerank"),
            ("C", "A"),
            ("C", "B"),
        )
    }
    save(ROOT / "statistics.json", {"holm_family5": holm(comparisons), "conditional_OOF": True})
    np.savez_compressed(
        ROOT / "bootstrap.npz",
        quality=boot,
        saving=savings,
        codes=codes,
        draws=draws,
        groups=np.array(levels),
        names=np.array(list(policies)),
    )
    save(ROOT / "comparison.json", rows)
    write_csv(ROOT / "comparison.csv", rows)
    folds = []
    for name in ("A", "B", "C", "heuristic"):
        for f in range(5):
            mask = data["fold"] == f
            folds.append(
                {"policy": name, "outer_fold": f, **decision_metrics(y[mask], policies[name][mask])}
            )
    write_csv(ROOT / "fold_comparison.csv", folds)
    primary = next(r for r in rows if r["policy"] == "C")
    cf = [r for r in folds if r["policy"] == "C"]
    passed = (
        primary["delta_fixed"] >= -0.01 - TOL
        and primary["call_saving"] >= 0.30 - TOL
        and sum(r["delta_fixed"] >= -0.02 - TOL for r in cf) >= 4
        and all(r["call_saving"] >= 0.15 - TOL for r in cf)
    )
    save(
        ROOT / "development_gate.json",
        {
            "status": "PASS" if passed else "FAIL",
            "primary": primary,
            "primary_folds": cf,
            "registered_rule_unchanged": True,
            "stage4_4c_permitted": passed,
            "independent_H2_confirmed": False,
            "no_outer_winner_substitution": True,
        },
    )
    operating = []
    for rep in ("A", "B", "C"):
        for j, b in enumerate(BUDGETS):
            r = data[rep + "_operating"][j]
            stats = decision_metrics(y, r)
            f = float(r.mean())
            operating.append(
                {
                    "policy": rep,
                    "requested_inner_budget": b,
                    **stats,
                    "random_analytical_expected": float(
                        (1 - f) * y[:, 2].mean() + f * y[:, 3].mean()
                    ),
                    "threshold_source": "inner OOF only; actual heldout rate may differ",
                }
            )
    write_csv(ROOT / "operating_points.csv", operating)
    write_csv(
        ROOT / "epsilon_sensitivity.csv",
        [
            {
                "epsilon": epsilon,
                "policy": r["policy"],
                "quality_screen": r["delta_fixed"] >= -epsilon - TOL,
                "call_screen": r["call_saving"] >= 0.30 - TOL,
                "confirmatory_margin": False,
            }
            for epsilon in (0, 0.005, 0.01, 0.02)
            for r in rows[:3]
        ],
    )
    names, extra = extended_metrics(qs)
    np.testing.assert_allclose(extra[:, :, 0], y, atol=1e-14)
    extended = []
    for label, route in policies.items():
        selected = extra[np.arange(len(y)), 2 + route]
        extended.append(
            {"policy": label, **dict(zip(names, selected.mean(axis=0).tolist(), strict=True))}
        )
    # Historical Frozen Primary scored on its own Train, explicitly not an OOF baseline.
    frozen = joblib.load("artifacts/stage4_1/models/ridge_all.joblib")
    x = sparse.load_npz("artifacts/stage4_3_1/matrices/train.npz")
    raw = frozen.model.predict(x)
    historical_route = np.clip(raw, 0, 1).argmax(axis=1)
    historical = {
        "policy": "Frozen_Primary_Ridge_all",
        "status": "historical_fullTrain_in_sample",
        "ndcg5": float(y[np.arange(len(y)), historical_route].mean()),
        "model_sha256": file_hash(Path("artifacts/stage4_1/models/ridge_all.joblib")),
        "calls": int((historical_route == 3).sum()),
        "online_latency": "NOT_MEASURED",
    }
    for j in (0, 1):
        extended.append(
            {
                "policy": STRATEGIES[j],
                **dict(zip(names, extra[:, j].mean(axis=0).tolist(), strict=True)),
            }
        )
    save(ROOT / "historical_primary.json", historical)
    write_csv(ROOT / "extended_quality.csv", extended)
    np.savez_compressed(
        ROOT / "extended_quality.npz",
        metrics=extra,
        names=np.array(names),
        historical_route=historical_route,
    )
    per_query, error_rows, calibration, curves = [], [], [], []
    for rep in ("A", "B", "C"):
        for i, q in enumerate(qs):
            per_query.append(
                {
                    **q,
                    "policy": rep,
                    "outer_fold": int(data["fold"][i]),
                    "score": float(data[rep + "_score"][i]),
                    "run_rerank": int(data[rep + "_route"][i]),
                    "quality": float(y[i, 2 + data[rep + "_route"][i]]),
                    "true_gain": float(y[i, 3] - y[i, 2]),
                }
            )
        for f in range(5):
            spec = read_json(ROOT / f"plans/selections/outer{f}_inner.json")[rep]["selected"][
                "spec"
            ]
            mask = data["fold"] == f
            score, gain = data[rep + "_score"][mask], (y[:, 3] - y[:, 2])[mask]
            benefit = gain > TOL
            row = {
                "policy": rep,
                "outer_fold": f,
                "spec": spec,
                "n": int(mask.sum()),
                "roc_auc": float(roc_auc_score(benefit, score)),
                "average_precision": float(average_precision_score(benefit, score)),
            }
            if spec.startswith("M1:"):
                row["brier_benefit"] = float(np.mean((score - benefit) ** 2))
                for b in range(10):
                    bm = np.minimum((score * 10).astype(int), 9) == b
                    calibration.append(
                        {
                            "policy": rep,
                            "fold": f,
                            "bin": b,
                            "n": int(bm.sum()),
                            "mean_probability": float(score[bm].mean()) if bm.any() else None,
                            "observed_benefit": float(benefit[bm].mean()) if bm.any() else None,
                        }
                    )
            else:
                row.update(
                    mae_gain=float(abs(score - gain).mean()),
                    rmse_gain=float(np.sqrt(np.mean((score - gain) ** 2))),
                )
                for label, subset in (
                    ("large_positive", gain >= 0.5),
                    ("large_negative", gain <= -0.5),
                ):
                    row[label + "_mae"] = (
                        float(abs(score[subset] - gain[subset]).mean()) if subset.any() else None
                    )
            error_rows.append(row)
            precision, recall, _ = precision_recall_curve(benefit, score)
            curves += [
                {"policy": rep, "fold": f, "precision": float(p), "recall": float(r)}
                for p, r in zip(precision, recall, strict=True)
            ]
    write_csv(ROOT / "predictions.csv", per_query)
    write_csv(ROOT / "gain_prediction_diagnostics.csv", error_rows)
    write_csv(ROOT / "probability_calibration.csv", calibration)
    write_csv(ROOT / "precision_recall.csv", curves)
    write_csv(
        ROOT / "breakdown.csv",
        [
            {"policy": rep, "query_type": kind, **decision_metrics(y[mask], policies[rep][mask])}
            for rep in ("A", "B", "C")
            for kind in sorted({q["query_type"] for q in qs})
            for mask in [np.array([q["query_type"] == kind for q in qs])]
        ],
    )
    save(
        ROOT / "analysis_completion.json",
        {
            "gate": "PASS" if passed else "FAIL",
            "new_fits": 0,
            "random_matched_calls": int(random.sum()),
            "hold": True,
        },
    )
    print("Primary C", primary, "GATE", "PASS" if passed else "FAIL", flush=True)


if __name__ == "__main__":
    run()
