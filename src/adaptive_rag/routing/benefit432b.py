"""Train-only nonlinear advantage and benefit-risk nested selection experiment."""

import argparse
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.robust432 import inputs, save

ROOT = Path("artifacts/stage4_3_2b")
CONTROL = Path("artifacts/stage4_3_2a")
TOL = 1e-12
THRESHOLDS = (0.0, 0.01, 0.02, 0.05)
SPECS = {"B1": (3, 5), "C1": (1.0, 10.0)}
B_PARAMS = dict(
    loss="squared_error",
    learning_rate=0.05,
    max_iter=100,
    max_leaf_nodes=31,
    min_samples_leaf=20,
    l2_regularization=1.0,
    max_features=1.0,
    max_bins=63,
    categorical_features=None,
    early_stopping=False,
    random_state=42,
)
C_PARAMS = dict(
    solver="lbfgs",
    max_iter=1000,
    tol=1e-4,
    fit_intercept=True,
    class_weight=None,
    random_state=42,
    l1_ratio=0.0,
)


def outcomes(delta, tolerance=TOL):
    """Class order beneficial=0, neutral=1, harmful=2, with no Oracle-class label."""
    delta = np.asarray(delta, float)
    if not np.isfinite(delta).all():
        raise ValueError("Finite advantage required")
    return np.where(delta > tolerance, 0, np.where(delta < -tolerance, 2, 1))


def conditional(delta):
    labels = outcomes(delta)
    counts = np.array([[np.sum(labels[:, s] == c) for c in range(3)] for s in range(3)])
    gain = np.array([delta[labels[:, s] == 0, s].mean() if counts[s, 0] else 0.0 for s in range(3)])
    loss = np.array(
        [-delta[labels[:, s] == 2, s].mean() if counts[s, 2] else 0.0 for s in range(3)]
    )
    return {"counts": counts, "gain": gain, "loss": loss, "prior": counts / len(delta)}


def utility(probabilities, gain, loss):
    p = np.asarray(probabilities)
    if p.ndim != 3 or p.shape[1:] != (3, 3) or not np.isfinite(p).all():
        raise ValueError("N by strategy3 by outcome3 probabilities required")
    if (p < 0).any() or not np.allclose(p.sum(2), 1.0, atol=1e-10):
        raise ValueError("Normalized nonnegative probabilities required")
    return p[:, :, 0] * gain - p[:, :, 2] * loss


def route(advantage, threshold):
    a = np.asarray(advantage)
    if a.ndim != 2 or a.shape[1] != 3 or not np.isfinite(a).all() or threshold < 0:
        raise ValueError("Finite N by3 advantage and nonnegative threshold required")
    best = a.argmax(1)
    return np.where(a[np.arange(len(a)), best] > threshold, best, 3)


def expanded_probability(model, x, constant=None):
    p = np.zeros((len(x), 3))
    if constant is not None:
        p[:, constant] = 1.0
    elif len(x):
        p[:, np.asarray(model.classes_, int)] = model.predict_proba(x)
    return p


def splits():
    plan = read_json(CONTROL / "plans/folds.json")
    cases = []
    for outer in plan["outer"]:
        i = outer["fold"]
        cases += [(f"outer{i}_inner", j, s) for j, s in enumerate(outer["inner"])]
        cases.append((f"outer{i}", 0, outer))
    cases += [("final_inner", j, s) for j, s in enumerate(plan["final_inner"])]
    cases.append(("full_train", 0, {"train": list(range(3061)), "test": []}))
    return plan, cases


def register():
    if (ROOT / "plans/registration.json").exists():
        raise ValueError("Already registered: resume, do not overwrite")
    completion = read_json(CONTROL / "completion.json")
    for name, digest in completion["output_sha256"].items():
        assert file_hash(CONTROL / name) == digest, name
    plan, cases = splits()
    save(ROOT / "plans/folds.json", plan)
    qs, y, _, _ = inputs()
    assert plan["query_ids"] == [q["query_id"] for q in qs]
    previous_oof = np.load(CONTROL / "oof.npz")
    np.testing.assert_array_equal(y, previous_oof["y"])
    preserve = read_json(CONTROL / "plans/preservation.json")
    for base in (
        CONTROL,
        Path("src/adaptive_rag"),
        Path("tests"),
        Path("docs/routing"),
        Path("configs"),
    ):
        for p in base.rglob("*"):
            if (
                p.is_file()
                and "__pycache__" not in str(p)
                and "benefit432b" not in p.name
                and "STAGE4_3_2B" not in p.name
            ):
                preserve[str(p)] = file_hash(p)
    save(ROOT / "plans/preservation.json", preserve)
    source = Path(__file__)
    tracked = [
        source,
        ROOT / "STAGE_4_3_2B_PROTOCOL.md",
        ROOT / "plans/folds.json",
        CONTROL / "completion.json",
        CONTROL / "oof.npz",
        Path("artifacts/stage4_1/datasets/train.jsonl"),
        Path("artifacts/stage4_1/features/train_query_embeddings.npy"),
        Path("artifacts/stage4_3_1/matrices/technical.npz"),
    ]
    refs = []
    for phase, j, s in cases:
        folder = CONTROL / "fits" / phase / str(j)
        meta = read_json(next(folder.glob("A2_*.json")))
        assert meta["fit_indices"] == s["train"] and meta["heldout_indices"] == s["test"]
        tracked += [folder / "A2_transform.joblib"]
        refs.append(
            {
                "phase": phase,
                "fold": j,
                "transform": str(folder / "A2_transform.joblib"),
                "fit_indices": s["train"],
                "heldout_indices": s["test"],
            }
        )
    save(ROOT / "plans/preprocessing_reuse.json", refs)
    tracked.append(ROOT / "plans/preprocessing_reuse.json")
    save(
        ROOT / "plans/registration.json",
        {
            "registered_at": timestamp(),
            "hypotheses": [
                "B1 nonlinear advantage improves retrieval utility",
                "C1 expected benefit minus harm improves switch utility",
                "conservative switching need not improve headroom capture",
            ],
            "data": {
                "queries": 3061,
                "source_components": 505,
                "quality": "weak Source Anchor nDCG5",
                "all_zero_retained": True,
            },
            "feature_set": "A2 technical41 + unchanged BGE1024; no TFIDF; dimension1065 both families",
            "specs": SPECS,
            "switching_thresholds": THRESHOLDS,
            "tolerance": TOL,
            "B1_estimator": "HistGradientBoostingRegressor, existing proposal-approved small nonlinear equivalent",
            "B1_parameters": B_PARAMS,
            "C1_estimator": (
                "three independent multinomial LogisticRegression heads; missing classes "
                "expanded to fixed order; singleton constant"
            ),
            "C1_parameters": C_PARAMS,
            "budget": {
                "outer_inner_bundles_per_family": 30,
                "outer_bundles_per_family": 5,
                "final_inner_bundles_per_family": 6,
                "full_train_bundles_per_family": 1,
                "total_bundles": 84,
                "maximum_scalar_head_fits": 252,
                "boosted_trees_upper": 12600,
                "new_preprocessing_fits": 0,
                "reused_fold_transforms": 24,
                "threads": 4,
            },
            "selection": (
                "per-family one group-SE inner utility; minimum harmful loss then higher "
                "threshold then depth3/alpha10 then key; outer outcomes never tune"
            ),
            "statistics": (
                "paired component bootstrap2000 seed42; sign-flip10000; Holm one family6 B1/C1 "
                "vs Fixed/A0/A2; percentile CI unadjusted; exploratory overlap limitations"
            ),
            "near_tie_diagnostics": [1e-12, 0.005, 0.01, 0.02, 0.05],
            "criteria": {
                "minimum_delta_fixed": 0.02,
                "positive_ci_lower": True,
                "online_p95_ratio": 1.2,
                "online_latency_measured": False,
            },
            "sha256": {str(p): file_hash(p) for p in tracked},
            "hold": True,
        },
    )
    snapshot = ROOT / "plans/registered_source.py"
    snapshot.write_bytes(source.read_bytes())
    print("Registered84bundles/<=252heads before first fit", flush=True)


def verify_registration():
    reg = read_json(ROOT / "plans/registration.json")
    for p, digest in reg["sha256"].items():
        assert file_hash(Path(p)) == digest, p
    return reg


def features(phase, j, split, raw, vectors):
    folder = CONTROL / "fits" / phase / str(j)
    meta = read_json(next(folder.glob("A2_*.json")))
    assert meta["fit_indices"] == split["train"] and meta["heldout_indices"] == split["test"]
    transformer = joblib.load(folder / "A2_transform.joblib")
    return tuple(
        np.hstack([transformer.transform(raw[ids]), vectors[ids]])
        for ids in (split["train"], split["test"])
    )


def label_key(family, parameter):
    return f"{family}_{parameter}"


def fit_predict(phase, j, split, raw, vectors, y, specs):
    xtr, xte = features(phase, j, split, raw, vectors)
    tr, te = split["train"], split["test"]
    delta = y[tr, :3] - y[tr, 3, None]
    labels, stats = outcomes(delta), conditional(delta)
    folder = ROOT / "fits" / phase / str(j)
    folder.mkdir(parents=True, exist_ok=True)
    stats_json = {k: v.tolist() for k, v in stats.items()}
    save(
        folder / "fold.json",
        {
            "fit_indices": tr,
            "heldout_indices": te,
            "conditional_stats": stats_json,
            "transform_reference": str(CONTROL / "fits" / phase / str(j) / "A2_transform.joblib"),
            "feature_dim": xtr.shape[1],
        },
    )
    predictions = {}
    for family, parameters in specs.items():
        for parameter in parameters:
            out = folder / label_key(family, parameter)
            out.mkdir(exist_ok=True)
            pred = np.zeros((len(te), 3))
            prob = np.zeros((len(te), 3, 3)) if family == "C1" else None
            for s in range(3):
                path = out / f"head{s}.joblib"
                meta_path = out / f"head{s}.json"
                started = time.monotonic()
                if path.exists():
                    state = joblib.load(path)
                    old = read_json(meta_path)
                    assert old["model_sha256"] == file_hash(path)
                    assert old["family"] == family and old["parameter"] == parameter
                else:
                    constant = None
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        if family == "B1":
                            model = HistGradientBoostingRegressor(
                                max_depth=int(parameter), **B_PARAMS
                            ).fit(xtr, delta[:, s])
                        else:
                            classes = np.unique(labels[:, s])
                            if len(classes) == 1:
                                constant, model = int(classes[0]), None
                            else:
                                model = LogisticRegression(alpha=float(parameter), **C_PARAMS).fit(
                                    xtr, labels[:, s]
                                )
                    state = {"model": model, "constant_class": constant}
                    temp = path.with_suffix(".tmp")
                    joblib.dump(state, temp)
                    temp.replace(path)
                    save(
                        meta_path,
                        {
                            "family": family,
                            "parameter": parameter,
                            "strategy_index": s,
                            "created_at": timestamp(),
                            "fit_seconds": time.monotonic() - started,
                            "model_sha256": file_hash(path),
                            "conditional_stats": stats_json,
                            "warnings": [str(w.message) for w in caught],
                            "constant_class": constant,
                            "n_iter": None if model is None else np.asarray(model.n_iter_).tolist(),
                            "fitted": model is not None,
                        },
                    )
                model = state["model"]
                if family == "B1":
                    pred[:, s] = model.predict(xte) if len(te) else np.empty(0)
                else:
                    prob[:, s] = expanded_probability(model, xte, state["constant_class"])
            if family == "C1":
                pred = utility(prob, stats["gain"], stats["loss"])
                np.save(out / "probabilities.npy", prob)
            np.save(out / "advantage.npy", pred)
            predictions[(family, parameter)] = pred
            print(phase, j, family, parameter, "completed", flush=True)
    return predictions


def choose(predictions, ids, y, groups, family):
    scores = {}
    options = {}
    for parameter in SPECS[family]:
        for threshold in THRESHOLDS:
            key = f"{family}:{parameter}:{threshold}"
            choice = route(predictions[(family, parameter)][ids], threshold)
            delta = y[ids, choice] - y[ids, 3]
            means = np.array([delta[groups[ids] == g].mean() for g in sorted(set(groups[ids]))])
            scores[key] = {
                "utility": float(delta.mean()),
                "group_se": float(means.std(ddof=1) / np.sqrt(len(means))),
                "harmful_loss": float(-np.minimum(delta, 0).sum()),
                "switch_rate": float(np.mean(choice != 3)),
            }
            options[key] = (parameter, threshold)
    best = min(scores, key=lambda k: (-scores[k]["utility"], k))
    eligible = [
        k
        for k in scores
        if scores[k]["utility"] >= scores[best]["utility"] - scores[best]["group_se"] - TOL
    ]
    selected = min(
        eligible,
        key=lambda k: (
            scores[k]["harmful_loss"],
            -options[k][1],
            options[k][0] if family == "B1" else -options[k][0],
            k,
        ),
    )
    return options[selected], {
        "selected": selected,
        "best_utility": best,
        "eligible": eligible,
        "scores": scores,
    }


def inner(qs, y, raw, vectors, group, splits_, phase):
    predictions = {(f, p): np.full((len(qs), 3), np.nan) for f in SPECS for p in SPECS[f]}
    for j, split in enumerate(splits_):
        result = fit_predict(phase, j, split, raw, vectors, y, SPECS)
        for key in predictions:
            predictions[key][split["test"]] = result[key]
    ids = np.array(sorted({i for s in splits_ for i in s["test"]}))
    selected, logs = {}, {}
    for family in SPECS:
        selected[family], logs[family] = choose(predictions, ids, y, group, family)
    save(ROOT / "selections" / (phase + ".json"), logs)
    return selected


def run():
    verify_registration()
    if (ROOT / "status.json").exists() and read_json(ROOT / "status.json")[
        "status"
    ] == "fits_completed":
        print("Completed run: no refits")
        return
    qs, y, raw, vectors = inputs()
    plan, _ = splits()
    group = np.array(plan["groups"])
    assert plan == read_json(ROOT / "plans/folds.json")
    prediction = {f: np.zeros((len(qs), 3)) for f in SPECS}
    choices = {f: np.full(len(qs), 3) for f in SPECS}
    probabilities, prior = np.zeros((len(qs), 3, 3)), np.zeros((len(qs), 3, 3))
    selected_parameters = []
    started = timestamp()
    for f in plan["outer"]:
        i = f["fold"]
        selected = inner(qs, y, raw, vectors, group, f["inner"], f"outer{i}_inner")
        selected_parameters.append(selected)
        result = fit_predict(
            f"outer{i}", 0, f, raw, vectors, y, {k: [v[0]] for k, v in selected.items()}
        )
        for family, (parameter, threshold) in selected.items():
            prediction[family][f["test"]] = result[(family, parameter)]
            choices[family][f["test"]] = route(result[(family, parameter)], threshold)
        cparam = selected["C1"][0]
        folder = ROOT / f"fits/outer{i}/0"
        probabilities[f["test"]] = np.load(folder / label_key("C1", cparam) / "probabilities.npy")
        prior[f["test"]] = read_json(folder / "fold.json")["conditional_stats"]["prior"]
        save(
            ROOT / "status.json",
            {
                "status": "outer",
                "completed_folds": i + 1,
                "started_at": started,
                "timestamp": timestamp(),
            },
        )
    control = np.load(CONTROL / "oof.npz")
    np.testing.assert_array_equal(control["y"], y)
    keep = (
        "fixed_bm25",
        "fixed_dense",
        "fixed_hybrid_rrf",
        "fixed_hybrid_rerank",
        "train_best_fixed",
        "random42",
        "majority",
        "A0",
        "A2",
        "D1",
    )
    np.savez_compressed(
        ROOT / "oof.npz",
        y=y,
        fold=control["fold"],
        B1_advantage=prediction["B1"],
        C1_advantage=prediction["C1"],
        C1_probabilities=probabilities,
        C1_prior_probabilities=prior,
        B1_route=choices["B1"],
        C1_route=choices["C1"],
        **{k + "_route": control[k + "_route"] for k in keep},
    )
    save(
        ROOT / "oof_membership.json",
        {
            "query_ids": plan["query_ids"],
            "groups": plan["groups"],
            "query_types": [q["query_type"] for q in qs],
            "selected_by_outer_fold": selected_parameters,
        },
    )
    selected = inner(qs, y, raw, vectors, group, plan["final_inner"], "final_inner")
    fit_predict(
        "full_train",
        0,
        {"train": list(range(len(qs))), "test": []},
        raw,
        vectors,
        y,
        {k: [v[0]] for k, v in selected.items()},
    )
    save(
        ROOT / "final_policy.json",
        {
            "selected": selected,
            "deployed": False,
            "output": "max positive advantage strictly greater than threshold; ties fixed alternative order",
            "independent_evaluation": False,
        },
    )
    save(
        ROOT / "status.json",
        {
            "status": "fits_completed",
            "started_at": started,
            "completed_at": timestamp(),
            "head_checkpoints": len(list((ROOT / "fits").rglob("head*.json"))),
        },
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["register", "run"])
    args = parser.parse_args()
    with threadpool_limits(limits=4):
        register() if args.action == "register" else run()


if __name__ == "__main__":
    main()
