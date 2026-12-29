"""Independent Train-only artifact verification, with all fitting blocked."""

import argparse
import csv
import shutil
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import joblib
import numpy as np
from scipy.special import expit, softmax
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.benefit432b import (
    CONTROL,
    ROOT,
    SPECS,
    choose,
    splits,
    verify_registration,
)
from adaptive_rag.routing.robust432 import TechnicalTransform, inputs, mapped, save


def replay_reports():
    from adaptive_rag.routing import benefit432b_reports as report

    files = [
        "comparison.csv",
        "statistics.json",
        "breakdown.csv",
        "calibration_breakdown.csv",
        "reliability.csv",
        "ece.csv",
        "calibration.json",
        "advantage_errors.csv",
        "fold_conditional_magnitudes.csv",
        "near_tie_sensitivity.csv",
        "headroom_diagnostics.csv",
        "oof_predictions.csv",
        "costs.json",
        "diagnostic_length_bins.json",
        "report_manifest.json",
    ]
    files += read_json(ROOT / "report_manifest.json")["reports"]
    with TemporaryDirectory(prefix="stage432b-report-replay-") as temp:
        out = Path(temp)
        for path in (ROOT / "fits").rglob("*.json"):
            dest = out / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
        shutil.copytree(ROOT / "selections", out / "selections")
        for name in ("oof.npz", "oof_membership.json", "status.json"):
            shutil.copyfile(ROOT / name, out / name)
        with patch.object(report, "ROOT", out), patch.object(report, "figures", lambda *args: None):
            report.run()
        for name in files:
            assert (out / name).read_bytes() == (ROOT / name).read_bytes(), name
    return len(files)


def verify(replay=False):
    registration = verify_registration()
    plan, cases = splits()
    assert plan == read_json(ROOT / "plans/folds.json")
    qs, y, raw, vectors = inputs()
    d = np.load(ROOT / "oof.npz")
    previous = np.load(CONTROL / "oof.npz")
    np.testing.assert_array_equal(y, d["y"])
    membership = read_json(ROOT / "oof_membership.json")
    assert membership["query_ids"] == [q["query_id"] for q in qs] == plan["query_ids"]
    assert membership["groups"] == plan["groups"]
    for key in previous.files:
        if key.endswith("_route") and key in d.files:
            np.testing.assert_array_equal(previous[key], d[key])
    groups = np.array(plan["groups"])
    counts = np.zeros(len(y), int)
    for f in plan["outer"]:
        tr, te = f["train"], f["test"]
        assert set(tr) | set(te) == set(range(len(y)))
        assert not set(groups[tr]) & set(groups[te])
        counts[te] += 1
    np.testing.assert_array_equal(counts, 1)
    protected = read_json(ROOT / "plans/preservation.json")
    for path, digest in protected.items():
        assert file_hash(Path(path)) == digest, path
    scalar_predictions, heads, bundles, portable_models = 0, 0, 0, 0
    probabilities_by_outer, advantages = {}, {}
    with ExitStack() as stack:
        for estimator in (
            HistGradientBoostingRegressor,
            LogisticRegression,
            StandardScaler,
            TechnicalTransform,
        ):
            stack.enter_context(
                patch.object(
                    estimator, "fit", side_effect=AssertionError("Fit during verification")
                )
            )
        for phase, j, split in cases:
            tr, te = split["train"], split["test"]
            if te:
                assert not set(groups[tr]) & set(groups[te])
            fold = ROOT / "fits" / phase / str(j)
            meta = read_json(fold / "fold.json")
            assert meta["fit_indices"] == tr and meta["heldout_indices"] == te
            reference = CONTROL / "fits" / phase / str(j) / "A2_transform.joblib"
            assert str(reference) == meta["transform_reference"]
            transformer = joblib.load(reference)
            mapped_train = mapped(raw[tr], "A2")
            lo, hi = np.quantile(mapped_train[:, :11], [0.01, 0.99], axis=0)
            z = np.clip(mapped_train[:, :11], lo, hi)
            center = np.median(z, axis=0)
            q = np.quantile(z, [0.25, 0.75], axis=0)
            scale = np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0)
            np.testing.assert_array_equal(transformer.lo, lo)
            np.testing.assert_array_equal(transformer.hi, hi)
            np.testing.assert_array_equal(transformer.center, center)
            np.testing.assert_array_equal(transformer.scale, scale)
            xt = mapped(raw[te], "A2")
            xt[:, :11] = (np.clip(xt[:, :11], lo, hi) - center) / scale
            x = np.hstack([xt, vectors[te]])
            assert x.shape == (len(te), 1065)
            delta = y[tr, :3] - y[tr, 3, None]
            label = np.where(delta > 1e-12, 0, np.where(delta < -1e-12, 2, 1))
            counts_c = np.array([[sum(label[:, s] == c) for c in range(3)] for s in range(3)])
            gain = np.array(
                [delta[label[:, s] == 0, s].mean() if counts_c[s, 0] else 0.0 for s in range(3)]
            )
            loss = np.array(
                [-delta[label[:, s] == 2, s].mean() if counts_c[s, 2] else 0.0 for s in range(3)]
            )
            np.testing.assert_array_equal(meta["conditional_stats"]["counts"], counts_c)
            np.testing.assert_array_equal(meta["conditional_stats"]["gain"], gain)
            np.testing.assert_array_equal(meta["conditional_stats"]["loss"], loss)
            np.testing.assert_array_equal(meta["conditional_stats"]["prior"], counts_c / len(tr))
            for model_folder in sorted(p for p in fold.iterdir() if p.is_dir()):
                family, parameter = model_folder.name.split("_")
                parameter = float(parameter)
                assert parameter in SPECS[family]
                pred = np.zeros((len(te), 3))
                p = np.zeros((len(te), 3, 3))
                for s in range(3):
                    state_path = model_folder / f"head{s}.joblib"
                    state = joblib.load(state_path)
                    metadata = read_json(model_folder / f"head{s}.json")
                    assert file_hash(state_path) == metadata["model_sha256"]
                    assert metadata["family"] == family and metadata["parameter"] == parameter
                    assert metadata["conditional_stats"] == meta["conditional_stats"]
                    model = state["model"]
                    if model is not None:
                        assert model.n_features_in_ == 1065
                        portable_models += 1
                    if family == "B1":
                        assert model.max_depth == parameter and model.max_iter == 100
                        assert model.max_bins == 63 and not model.early_stopping
                        assert model.random_state == 42
                        pred[:, s] = model.predict(x) if te else []
                    else:
                        observed = np.unique(label[:, s])
                        if model is None:
                            assert len(observed) == 1 and state["constant_class"] == observed[0]
                            p[:, s, observed[0]] = 1.0
                        else:
                            assert model.alpha == parameter and model.solver == "lbfgs"
                            assert model.max_iter == 1000 and model.class_weight is None
                            np.testing.assert_array_equal(model.classes_, observed)
                            if te:
                                pp = model.predict_proba(x)
                                decision = x @ model.coef_.T + model.intercept_
                                direct = (
                                    np.column_stack(
                                        [1 - expit(decision[:, 0]), expit(decision[:, 0])]
                                    )
                                    if len(observed) == 2
                                    else softmax(decision, axis=1)
                                )
                                np.testing.assert_allclose(pp, direct, atol=1e-14, rtol=0)
                                p[:, s, observed] = pp
                    heads += 1
                if family == "C1":
                    np.testing.assert_array_equal(p, np.load(model_folder / "probabilities.npy"))
                    if te:
                        np.testing.assert_allclose(p.sum(2), 1.0, atol=1e-15, rtol=0)
                    pred = p[:, :, 0] * gain - p[:, :, 2] * loss
                stored = np.load(model_folder / "advantage.npy")
                np.testing.assert_array_equal(pred, stored)
                scalar_predictions += pred.size
                advantages[(phase, j, family, parameter)] = pred
                bundles += 1
                if phase.startswith("outer") and "_inner" not in phase:
                    np.testing.assert_array_equal(d[family + "_advantage"][te], pred)
                    if family == "C1":
                        np.testing.assert_array_equal(d["C1_probabilities"][te], p)
                        np.testing.assert_array_equal(
                            d["C1_prior_probabilities"][te],
                            np.broadcast_to(counts_c / len(tr), p.shape),
                        )
                        probabilities_by_outer[phase] = p
        # Inner-only selection replay and model specification checks for outer/final.
        for phase, inner_splits, ids in [
            (f"outer{f['fold']}_inner", f["inner"], f["train"]) for f in plan["outer"]
        ] + [("final_inner", plan["final_inner"], list(range(len(y))))]:
            predictions = {
                (family, parameter): np.full((len(y), 3), np.nan)
                for family in SPECS
                for parameter in SPECS[family]
            }
            for j, s in enumerate(inner_splits):
                for family, parameter in predictions:
                    predictions[(family, parameter)][s["test"]] = advantages[
                        (phase, j, family, float(parameter))
                    ]
            selection = read_json(ROOT / "selections" / (phase + ".json"))
            for family in SPECS:
                selected, log = choose(predictions, np.array(ids), y, groups, family)
                assert log == selection[family]
                if phase != "final_inner":
                    outer = int(phase[len("outer") : -len("_inner")])
                    test = plan["outer"][outer]["test"]
                    pred = advantages[(f"outer{outer}", 0, family, float(selected[0]))]
                    best = pred.argmax(1)
                    choices = np.where(pred[np.arange(len(test)), best] > selected[1], best, 3)
                    np.testing.assert_array_equal(choices, d[family + "_route"][test])
                    assert membership["selected_by_outer_fold"][outer][family] == list(selected)
                else:
                    assert read_json(ROOT / "final_policy.json")["selected"][family] == list(
                        selected
                    )
                    assert ("full_train", 0, family, float(selected[0])) in advantages
    assert heads == registration["budget"]["maximum_scalar_head_fits"] == 252
    assert bundles == registration["budget"]["total_bundles"] == 84
    # Probability Brier score and bin reliability, independently from stored outcomes.
    true_delta = y[:, :3] - y[:, 3, None]
    true_labels = np.where(true_delta > 1e-12, 0, np.where(true_delta < -1e-12, 2, 1))
    target = np.eye(3)[true_labels]
    c = read_json(ROOT / "calibration.json")
    assert abs(c["brier"] - np.mean(np.sum((d["C1_probabilities"] - target) ** 2, axis=2))) < 1e-15
    assert (
        abs(c["prior_brier"] - np.mean(np.sum((d["C1_prior_probabilities"] - target) ** 2, axis=2)))
        < 1e-15
    )
    with (ROOT / "reliability.csv").open() as f:
        for r in csv.DictReader(f):
            s = ("bm25", "dense", "hybrid_rrf").index(r["strategy"])
            outcome = ("beneficial", "neutral", "harmful").index(r["outcome"])
            key = "C1_probabilities" if r["predictor"] == "C1" else "C1_prior_probabilities"
            p = d[key][:, s, outcome]
            mask = np.minimum((p * 10).astype(int), 9) == int(r["bin"])
            assert int(r["count"]) == int(mask.sum())
            if mask.any():
                assert abs(float(r["mean_probability"]) - p[mask].mean()) < 1e-15
                assert (
                    abs(float(r["observed_frequency"]) - np.mean(true_labels[mask, s] == outcome))
                    < 1e-15
                )
    statistics = read_json(ROOT / "statistics.json")
    boot = np.load(ROOT / "bootstrap.npz")
    ordered = sorted(set(groups))
    draws = np.random.default_rng(42).integers(0, len(ordered), size=(2000, len(ordered)))
    np.testing.assert_array_equal(draws, boot["draws"])
    positions = [np.flatnonzero(groups == g) for g in ordered]
    sizes = np.array([len(p) for p in positions])
    signs = np.random.default_rng(42).choice([-1, 1], size=(10000, len(ordered)))
    for key, result in statistics["family6"].items():
        model, reference = key.split("__vs__")
        a, b = d[model + "_route"], d[reference + "_route"]
        delta = y[np.arange(len(y)), a] - y[np.arange(len(y)), b]
        sums = np.array([delta[p].sum() for p in positions])
        dist = sums[draws].sum(1) / sizes[draws].sum(1)
        np.testing.assert_array_equal(dist, boot[key])
        np.testing.assert_array_equal(np.quantile(dist, [0.025, 0.975]), result["ci"])
        p = (1 + sum(abs((signs * sums).sum(1) / len(y)) >= abs(delta.mean()) - 1e-12)) / 10001
        assert p == result["unadjusted_sign_flip_p"]
    ordered_keys = sorted(
        statistics["family6"], key=lambda k: statistics["family6"][k]["unadjusted_sign_flip_p"]
    )
    maximum = 0.0
    for i, key in enumerate(ordered_keys):
        maximum = max(
            maximum, min(1.0, (6 - i) * statistics["family6"][key]["unadjusted_sign_flip_p"])
        )
        assert maximum == statistics["family6"][key]["holm_adjusted_p"]
    with (ROOT / "comparison.csv").open() as f:
        for row in csv.DictReader(f):
            choice = d[row["policy"] + "_route"]
            selected = y[np.arange(len(y)), choice]
            delta = selected - y[:, 3]
            assert abs(float(row["ndcg5"]) - selected.mean()) < 1e-15
            assert abs(float(row["gross_gain"]) - float(row["gross_loss"]) - delta.mean()) < 1e-15
            assert int(row["beneficial"]) + int(row["harmful"]) + int(row["neutral"]) + int(
                row["no_switch"]
            ) == len(y)
            assert int(row["missed"]) == int(
                np.sum((y.max(1) - y[:, 3] > 1e-12) & (delta <= 1e-12))
            )
    replay_count = replay_reports() if replay else 0
    result = {
        "status": "passed",
        "timestamp": timestamp(),
        "protected_files_unchanged": len(protected),
        "scalar_heads_checked": heads,
        "bundles_checked": bundles,
        "prediction_scalar_values_replayed": scalar_predictions,
        "inner_selections_replayed": 12,
        "paired_bootstrap_and_p_replayed": 6,
        "reliability_bins_checked": 180,
        "portable_models": portable_models,
        "preprocessing_fold_references_checked": 24,
        "fit_blocked_during_verification": True,
        "control_oof_identical": True,
        "registration_verified": True,
        "byte_exact_report_replay_files": replay_count,
    }
    save(ROOT / "verification.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    arguments = parser.parse_args()
    with threadpool_limits(limits=4):
        verify(arguments.replay)
