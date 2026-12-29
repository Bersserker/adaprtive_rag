"""Registered Train-only Retrieval-Aware Adaptive Reranking nested experiment."""

import argparse
import fcntl
import os
import platform
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp, write_jsonl
from adaptive_rag.routing.efficiency44 import BUDGETS, RECORDS, STRATEGIES, TRAIN, write_csv
from adaptive_rag.routing.probe433 import FEATURE_NAMES, extract
from adaptive_rag.routing.robust432 import inputs, save

ROOT = Path("artifacts/stage4_4b")
CONTROL = Path("artifacts/stage4_3_2a")
REPS = ("A", "B", "C")
SPECS = ("M1:0.1", "M1:1.0", "M2:1.0", "M2:10.0", "M2:100.0", "M3:3", "M3:5")
TOL = 1e-12


def actions(scores, threshold):
    scores = np.asarray(scores, float)
    if scores.ndim != 1 or not np.isfinite(scores).all():
        raise ValueError("Finite one-dimensional pre-reranker scores required")
    if threshold == "skip":
        return np.zeros(len(scores), dtype=int)
    if threshold == "run":
        return np.ones(len(scores), dtype=int)
    if not isinstance(threshold, (float, int)) or not np.isfinite(threshold):
        raise ValueError("Frozen finite numeric or explicit endpoint threshold required")
    return (scores > threshold).astype(int)


def threshold_for(scores, budget):
    if budget == 0:
        return "skip"
    if budget == 1:
        return "run"
    return float(np.quantile(scores, 1 - budget, method="higher"))


def heuristic(probe):
    x = np.asarray(probe)
    return -x[:, FEATURE_NAMES.index("dense:margin_1_2")] / np.maximum(
        x[:, FEATURE_NAMES.index("dense:margin_1_10")], 1e-12
    )


def feature_schema():
    rows = []
    for name in FEATURE_NAMES:
        rows.append(
            {
                "name": name,
                "source": "actual archived BM25/Dense/RRF Top10",
                "formula_reference": "probe433.extract/score_stats/agreement (SHA registered)",
                "type": "float64",
                "online": True,
                "cost": "O(10) or O(10 log10), after probe",
                "missing": "raise, never fabricated; online fallback rerank",
                "leakage": "IDs only set/rank operations; no identities or ground truth predictors",
            }
        )
    return {
        "A": {"technical": 41, "cached_bge": 1024, "dimensions": 1065},
        "B": {"probe": 38, "dimensions": 38},
        "C": {"dimensions": 1103},
        "probe": rows,
        "query": "existing technical41 canonical order + frozen BGE1024; no TFIDF search",
        "transform": (
            "matched foldTrain A2 technical transform; new per-representation StandardScaler fit foldTrain"
        ),
        "availability": "Top10 retained count is not total candidates; parent50 unchanged. Top20/50 features omitted.",
        "rank_absence": "11 is only truncated-rank metric penalty, never an observed missing position",
    }


def register():
    if (ROOT / "plans/registration.json").exists():
        raise ValueError("Immutable registration exists")
    prior = Path("artifacts/stage4_4a")
    completion = read_json(prior / "completion.json")
    assert read_json(prior / "verification.json")["status"] == "passed"
    for p, h in completion["output_sha256"].items():
        assert file_hash(prior / p) == h, p
    qs = read_jsonl(TRAIN)
    assert len(qs) == 3061 and all(q["split"] == "train" for q in qs)
    folds = read_json(CONTROL / "plans/folds.json")
    assert folds["query_ids"] == [q["query_id"] for q in qs]
    assert folds["groups"] == [q["source_component"] for q in qs]
    save(ROOT / "plans/folds.json", folds)
    save(ROOT / "plans/feature_schema.json", feature_schema())
    sanitized = []
    for q in qs:
        record = read_json(RECORDS / f"{q['query_id']}.json")
        sanitized.append(
            {
                "query_id": q["query_id"],
                "rankings": {
                    s: [
                        {k: h[k] for k in ("chunk_id", "rank", "score")}
                        for h in record["strategies"][s]["ranking"]
                    ]
                    for s in STRATEGIES[:3]
                },
            }
        )
    write_jsonl(ROOT / "plans/probe_inputs.jsonl", sanitized)
    preserve = read_json(prior / "plans/preservation.json")
    for base in (
        prior,
        Path("src/adaptive_rag"),
        Path("tests"),
        Path("configs"),
        Path("docs/routing"),
    ):
        for p in base.rglob("*"):
            if p.is_file() and "__pycache__" not in str(p) and "raar" not in p.name:
                preserve[str(p)] = file_hash(p)
    save(ROOT / "plans/preservation.json", preserve)
    paths = [
        Path(__file__),
        TRAIN,
        ROOT / "plans/folds.json",
        ROOT / "plans/feature_schema.json",
        ROOT / "plans/probe_inputs.jsonl",
        Path("docs/thesis/PROTOCOL_SHORT.md"),
        Path("docs/thesis/PROTOCOL_FULL.md"),
        Path("src/adaptive_rag/routing/probe433.py"),
        Path("src/adaptive_rag/routing/features.py"),
        Path("src/adaptive_rag/routing/robust432.py"),
        Path("artifacts/stage4_4a/quality_matrix.npz"),
        Path("configs/retrieval/bge_m3.json"),
    ]
    paths += [
        Path("artifacts/stage4_3_1/matrices/technical.npz"),
        Path("artifacts/stage4_1/features/train_query_embeddings.npy"),
        Path("tests/unit/test_raar.py"),
    ]
    paths += [RECORDS / f"{q['query_id']}.json" for q in qs]
    paths += list(CONTROL.glob("fits/**/A2_transform.joblib"))
    save(
        ROOT / "plans/registration.json",
        {
            "registered_at": timestamp(),
            "stage": "4.4B",
            "models": SPECS,
            "representations": REPS,
            "budgets": BUDGETS,
            "seed": 42,
            "new_model_fits": 396,
            "new_scaler_fits": 72,
            "new_retrieval": 0,
            "primary": "C with inner-only formal family/parameter/threshold selection",
            "gate": "C delta>=-.01, saving>=.30, >=4/5fold delta>=-.02, everyfold saving>=.15; technical checks pass",
            "sha256": {str(p): file_hash(p) for p in paths},
            "hold": True,
        },
    )
    print("Registered before fit: 396model fits,72scalers,Train3061 only", flush=True)


def validate_registration():
    reg = read_json(ROOT / "plans/registration.json")
    for p, h in reg["sha256"].items():
        assert file_hash(Path(p)) == h, p
    return reg


def prepare_features():
    qs, y, raw, vectors = inputs()
    prior = np.load("artifacts/stage4_4a/quality_matrix.npz")
    np.testing.assert_array_equal(y, prior["quality"])
    assert prior["query_ids"].tolist() == [q["query_id"] for q in qs]
    records = read_jsonl(ROOT / "plans/probe_inputs.jsonl")
    assert [r["query_id"] for r in records] == [q["query_id"] for q in qs]
    probe = np.stack([extract(r["rankings"]) for r in records])
    gain = y[:, 3] - y[:, 2]
    write_csv(
        ROOT / "targets.csv",
        [
            {
                **q,
                "gain": float(gain[i]),
                "sign": int(np.sign(gain[i])),
                "label": "benefit" if gain[i] > TOL else "harm" if gain[i] < -TOL else "neutral",
            }
            for i, q in enumerate(qs)
        ],
    )
    np.save(ROOT / "probe.npy", probe, allow_pickle=False)
    return qs, y, raw, vectors, probe


def matrices(phase, j, split, raw, vectors, probe):
    folder = CONTROL / "fits" / phase / str(j)
    meta = read_json(next(folder.glob("A2_*.json")))
    assert meta["fit_indices"] == split["train"] and meta["heldout_indices"] == split["test"]
    a2 = joblib.load(folder / "A2_transform.joblib")
    tr, te = np.array(split["train"], int), np.array(split["test"], int)
    a = np.hstack([a2.transform(raw), vectors])
    values = {"A": a, "B": probe, "C": np.hstack([a, probe])}
    result = {}
    for rep in REPS:
        out = ROOT / "models" / phase / str(j) / rep
        out.mkdir(parents=True, exist_ok=True)
        path = out / "scaler.joblib"
        if path.exists():
            scaler = joblib.load(path)
        else:
            scaler = StandardScaler().fit(values[rep][tr])
            joblib.dump(scaler, path)
            save(
                out / "preprocessing.json",
                {
                    "fit_indices": tr.tolist(),
                    "heldout_indices": te.tolist(),
                    "a2_transform": str(folder / "A2_transform.joblib"),
                    "a2_sha256": file_hash(folder / "A2_transform.joblib"),
                    "scaler_sha256": file_hash(path),
                    "dimensions": values[rep].shape[1],
                },
            )
        result[rep] = (
            scaler.transform(values[rep][tr]),
            scaler.transform(values[rep][te]) if len(te) else np.empty((0, values[rep].shape[1])),
        )
    return result


def model_for(spec):
    family, parameter = spec.split(":")
    p = float(parameter)
    if family == "M1":
        return LogisticRegression(C=p, solver="lbfgs", max_iter=1000, tol=1e-4, random_state=42)
    if family == "M2":
        return Ridge(alpha=p, solver="lsqr", tol=1e-4)
    return HistGradientBoostingRegressor(
        max_depth=int(p),
        max_iter=100,
        learning_rate=0.05,
        max_leaf_nodes=31,
        max_bins=63,
        min_samples_leaf=20,
        l2_regularization=1,
        early_stopping=False,
        random_state=42,
    )


def predict(model, x, spec):
    if len(x) == 0:
        return np.empty(0)
    return model.predict_proba(x)[:, 1] if spec.startswith("M1:") else model.predict(x)


def fit_case(phase, j, split, raw, vectors, probe, gain, selected=None):
    xs = matrices(phase, j, split, raw, vectors, probe)
    results = {}
    for rep in REPS:
        for spec in SPECS if selected is None else [selected[rep]["spec"]]:
            xtr, xte = xs[rep]
            folder = ROOT / "models" / phase / str(j) / rep
            path = folder / (spec.replace(":", "_") + ".joblib")
            meta_path = path.with_suffix(".json")
            if path.exists():
                assert file_hash(path) == read_json(meta_path)["model_sha256"]
                model = joblib.load(path)
            else:
                start = time.perf_counter()
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    model = model_for(spec).fit(
                        xtr,
                        (gain[split["train"]] > TOL).astype(int)
                        if spec.startswith("M1:")
                        else gain[split["train"]],
                    )
                joblib.dump(model, path)
                save(
                    meta_path,
                    {
                        "spec": spec,
                        "representation": rep,
                        "fit_indices": split["train"],
                        "heldout_indices": split["test"],
                        "model_sha256": file_hash(path),
                        "fit_seconds": time.perf_counter() - start,
                        "warnings": [str(w.message) for w in caught],
                        "created_at": timestamp(),
                    },
                )
            pred = predict(model, xte, spec)
            np.save(path.with_suffix(".npy"), pred, allow_pickle=False)
            results[rep, spec] = pred
    print(phase, j, "fits completed", flush=True)
    return results


def choose(predictions, y, ids, inner_folds):
    candidates = []
    for spec, scores in predictions.items():
        for budget in BUDGETS:
            threshold = threshold_for(scores[ids], budget)
            route = actions(scores[ids], threshold)
            delta = (y[ids, 2] + route * (y[ids, 3] - y[ids, 2])) - y[ids, 3]
            fold_delta = []
            for fold in inner_folds:
                mask = np.isin(ids, fold["test"])
                fold_delta.append(float(delta[mask].mean()))
            candidates.append(
                {
                    "spec": spec,
                    "budget": budget,
                    "threshold": threshold,
                    "delta": float(delta.mean()),
                    "saving": float(1 - route.mean()),
                    "worst_fold_delta": min(fold_delta),
                    "inner_fold_delta": fold_delta,
                }
            )
    eligible = [
        r
        for r in candidates
        if r["delta"] >= -0.01 - TOL
        and r["saving"] >= 0.30 - TOL
        and r["worst_fold_delta"] >= -0.03 - TOL
    ]
    if eligible:
        selected = min(
            eligible,
            key=lambda r: (
                -r["saving"],
                -r["delta"],
                SPECS.index(r["spec"]) if r["spec"] in SPECS else 0,
                r["budget"],
            ),
        )
    else:
        selected = {
            "spec": "M2:10.0" if "M2:10.0" in predictions else next(iter(predictions)),
            "budget": 1,
            "threshold": "run",
            "delta": 0.0,
            "saving": 0.0,
            "fallback": "no inner-eligible policy",
        }
    return {"selected": selected, "candidates": candidates}


def inner(phase, splits, qs, y, raw, vectors, probe):
    gain = y[:, 3] - y[:, 2]
    predictions = {(rep, spec): np.full(len(qs), np.nan) for rep in REPS for spec in SPECS}
    for j, split in enumerate(splits):
        results = fit_case(phase, j, split, raw, vectors, probe, gain)
        for key, value in results.items():
            predictions[key][split["test"]] = value
    ids = np.array(sorted({i for s in splits for i in s["test"]}))
    logs = {rep: choose({s: predictions[rep, s] for s in SPECS}, y, ids, splits) for rep in REPS}
    h = heuristic(probe)
    logs["heuristic"] = choose({"heuristic": h}, y, ids, splits)
    save(ROOT / "plans/selections" / (phase + ".json"), logs)
    return {rep: logs[rep]["selected"] for rep in (*REPS, "heuristic")}, predictions, ids


def run():
    validate_registration()
    if (ROOT / "fit_completion.json").exists():
        print("Completed; no refits", flush=True)
        return
    qs, y, raw, vectors, probe = prepare_features()
    save(
        ROOT / "run_manifest.json",
        {
            "started_at": timestamp(),
            "pid": os.getpid(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "registration_sha256": file_hash(ROOT / "plans/registration.json"),
            "fit_budget": 396,
            "source_scope": "Train3061 only",
            "llm_calls": 0,
            "new_retrieval": 0,
            "hold": True,
        },
    )
    plan = read_json(ROOT / "plans/folds.json")
    scores = {r: np.full(len(qs), np.nan) for r in (*REPS, "heuristic")}
    routes = {r: np.full(len(qs), -1, int) for r in scores}
    operating = {r: np.full((len(BUDGETS), len(qs)), -1, int) for r in REPS}
    fold_ids = np.full(len(qs), -1, int)
    started = time.perf_counter()
    for outer in plan["outer"]:
        i, te = outer["fold"], outer["test"]
        selected, inner_preds, inner_ids = inner(
            f"outer{i}_inner", outer["inner"], qs, y, raw, vectors, probe
        )
        pred = fit_case(f"outer{i}", 0, outer, raw, vectors, probe, y[:, 3] - y[:, 2], selected)
        for rep in REPS:
            spec = selected[rep]["spec"]
            scores[rep][te] = pred[rep, spec]
            routes[rep][te] = actions(pred[rep, spec], selected[rep]["threshold"])
            for b, budget in enumerate(BUDGETS):
                threshold = threshold_for(inner_preds[rep, spec][inner_ids], budget)
                operating[rep][b, te] = actions(pred[rep, spec], threshold)
        scores["heuristic"][te] = heuristic(probe)[te]
        routes["heuristic"][te] = actions(
            scores["heuristic"][te], selected["heuristic"]["threshold"]
        )
        fold_ids[te] = i
        save(
            ROOT / "status.json",
            {"status": "outer_cv", "completed_outer_folds": i + 1, "updated_at": timestamp()},
        )
    assert all(np.isfinite(s).all() for s in scores.values()) and (fold_ids >= 0).all()
    np.savez_compressed(
        ROOT / "oof.npz",
        quality=y,
        fold=fold_ids,
        **{r + "_score": s for r, s in scores.items()},
        **{r + "_route": v for r, v in routes.items()},
        **{r + "_operating": v for r, v in operating.items()},
    )
    selected, _, _ = inner("final_inner", plan["final_inner"], qs, y, raw, vectors, probe)
    fit_case(
        "full_train",
        0,
        {"train": list(range(len(qs))), "test": []},
        raw,
        vectors,
        probe,
        y[:, 3] - y[:, 2],
        selected,
    )
    save(
        ROOT / "final_policy.json",
        {
            "method": "RAAR",
            "primary": "C",
            "selection": selected,
            "fit_scope": "fullTrain; never evaluated as OOF",
            "hold": True,
        },
    )
    count = len(list((ROOT / "models").glob("**/M*.joblib")))
    scalers = len(list((ROOT / "models").glob("**/scaler.joblib")))
    assert count == 396 and scalers == 72, (count, scalers)
    save(
        ROOT / "fit_completion.json",
        {
            "completed_at": timestamp(),
            "models": count,
            "scalers": scalers,
            "wall_s": time.perf_counter() - started,
            "primary_is_formal_inner_selected_C": True,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("register", "run"))
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "worker.lock").open("w") as lock, threadpool_limits(limits=4):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        {"register": register, "run": run}[parser.parse_args().action]()
