"""Independent checkpoint inference, nested memberships, selection and OOF replay."""

import argparse
from pathlib import Path

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.efficiency44 import BUDGETS, TRAIN
from adaptive_rag.routing.probe433 import extract
from adaptive_rag.routing.raar import CONTROL, REPS, ROOT, SPECS, validate_registration
from adaptive_rag.routing.robust432 import inputs, save


def independent_choice(candidates):
    eligible = [
        r
        for r in candidates
        if r["delta"] >= -0.01 - 1e-12
        and r["saving"] >= 0.30 - 1e-12
        and r["worst_fold_delta"] >= -0.03 - 1e-12
    ]
    if not eligible:
        return None
    return min(
        eligible,
        key=lambda r: (
            -r["saving"],
            -r["delta"],
            SPECS.index(r["spec"]) if r["spec"] in SPECS else 0,
            r["budget"],
        ),
    )


def verify():
    validate_registration()
    previous = read_json(ROOT / "plans/preservation.json")
    for path, digest in previous.items():
        assert file_hash(Path(path)) == digest, path
    qs, y, raw, vectors = inputs()
    plan = read_json(ROOT / "plans/folds.json")
    assert plan == read_json(CONTROL / "plans/folds.json")
    assert all(q["split"] == "train" for q in read_jsonl(TRAIN))
    probe_records = read_jsonl(ROOT / "plans/probe_inputs.jsonl")
    probe = np.stack([extract(r["rankings"]) for r in probe_records])
    np.testing.assert_array_equal(probe, np.load(ROOT / "probe.npy"))
    data = np.load(ROOT / "oof.npz")
    np.testing.assert_array_equal(data["quality"], y)
    np.testing.assert_array_equal(y, np.load("artifacts/stage4_4a/quality_matrix.npz")["quality"])
    groups = np.array(plan["groups"])
    cases = []
    coverage = np.zeros(len(qs), int)
    for outer in plan["outer"]:
        i = outer["fold"]
        assert not set(groups[outer["train"]]) & set(groups[outer["test"]])
        coverage[outer["test"]] += 1
        for j, inner in enumerate(outer["inner"]):
            assert set(inner["train"]) | set(inner["test"]) == set(outer["train"])
            assert not set(groups[inner["train"]]) & set(groups[inner["test"]])
            cases.append((f"outer{i}_inner", j, inner))
        cases.append((f"outer{i}", 0, outer))
    np.testing.assert_array_equal(coverage, np.ones(len(qs)))
    cases += [("final_inner", j, s) for j, s in enumerate(plan["final_inner"])]
    cases.append(("full_train", 0, {"train": list(range(len(qs))), "test": []}))
    checked_models, predicted_values, scaler_values = 0, 0, 0
    for phase, j, split in cases:
        ref = CONTROL / "fits" / phase / str(j) / "A2_transform.joblib"
        a = np.hstack([joblib.load(ref).transform(raw), vectors])
        matrices = {"A": a, "B": probe, "C": np.hstack([a, probe])}
        for rep in REPS:
            folder = ROOT / "models" / phase / str(j) / rep
            scaler = joblib.load(folder / "scaler.joblib")
            meta = read_json(folder / "preprocessing.json")
            assert (
                meta["fit_indices"] == split["train"] and meta["heldout_indices"] == split["test"]
            )
            assert file_hash(folder / "scaler.joblib") == meta["scaler_sha256"]
            assert file_hash(ref) == meta["a2_sha256"]
            np.testing.assert_allclose(
                scaler.mean_, matrices[rep][split["train"]].mean(axis=0), atol=1e-12
            )
            np.testing.assert_allclose(
                scaler.var_, matrices[rep][split["train"]].var(axis=0), atol=1e-12
            )
            scaler_values += 2 * len(scaler.mean_)
            xt = (
                scaler.transform(matrices[rep][split["test"]])
                if split["test"]
                else np.empty((0, len(scaler.mean_)))
            )
            for path in folder.glob("M*.joblib"):
                m = read_json(path.with_suffix(".json"))
                assert file_hash(path) == m["model_sha256"]
                assert m["fit_indices"] == split["train"] and m["heldout_indices"] == split["test"]
                model = joblib.load(path)
                pred = (
                    (
                        model.predict_proba(xt)[:, 1]
                        if m["spec"].startswith("M1:")
                        else model.predict(xt)
                    )
                    if len(xt)
                    else np.empty(0)
                )
                np.testing.assert_allclose(pred, np.load(path.with_suffix(".npy")), atol=1e-12)
                checked_models += 1
                predicted_values += len(pred)
                if phase.startswith("outer") and "inner" not in phase:
                    np.testing.assert_allclose(
                        pred, data[rep + "_score"][split["test"]], atol=1e-12
                    )
                    outer_id = int(phase.removeprefix("outer"))
                    chosen = read_json(ROOT / f"plans/selections/outer{outer_id}_inner.json")[rep][
                        "selected"
                    ]
                    th = chosen["threshold"]
                    expected = (
                        np.zeros(len(pred), int)
                        if th == "skip"
                        else np.ones(len(pred), int)
                        if th == "run"
                        else (pred > th).astype(int)
                    )
                    np.testing.assert_array_equal(expected, data[rep + "_route"][split["test"]])
                    inner_scores = np.concatenate(
                        [
                            np.load(
                                ROOT
                                / "models"
                                / f"outer{outer_id}_inner"
                                / str(k)
                                / rep
                                / (chosen["spec"].replace(":", "_") + ".npy")
                            )
                            for k in range(3)
                        ]
                    )
                    for b, budget in enumerate(BUDGETS):
                        threshold = (
                            "skip"
                            if budget == 0
                            else "run"
                            if budget == 1
                            else float(np.quantile(inner_scores, 1 - budget, method="higher"))
                        )
                        expected = (
                            np.zeros(len(pred), int)
                            if threshold == "skip"
                            else np.ones(len(pred), int)
                            if threshold == "run"
                            else (pred > threshold).astype(int)
                        )
                        np.testing.assert_array_equal(
                            expected, data[rep + "_operating"][b, split["test"]]
                        )
    selections = []
    for phase, splits in [(f"outer{o['fold']}_inner", o["inner"]) for o in plan["outer"]] + [
        ("final_inner", plan["final_inner"])
    ]:
        logs = read_json(ROOT / "plans/selections" / (phase + ".json"))
        ids = np.array(sorted({i for s in splits for i in s["test"]}))
        for rep in REPS:
            preds = {}
            for spec in SPECS:
                score = np.full(len(qs), np.nan)
                for j, split in enumerate(splits):
                    score[split["test"]] = np.load(
                        ROOT / "models" / phase / str(j) / rep / (spec.replace(":", "_") + ".npy")
                    )
                preds[spec] = score
            recomputed = []
            for spec, score in preds.items():
                for b in BUDGETS:
                    th = (
                        "skip"
                        if b == 0
                        else "run"
                        if b == 1
                        else float(np.quantile(score[ids], 1 - b, method="higher"))
                    )
                    route = (
                        np.zeros(len(ids), int)
                        if th == "skip"
                        else np.ones(len(ids), int)
                        if th == "run"
                        else (score[ids] > th).astype(int)
                    )
                    delta = np.where(route == 1, y[ids, 3], y[ids, 2]) - y[ids, 3]
                    worst = min(delta[np.isin(ids, s["test"])].mean() for s in splits)
                    recomputed.append(
                        {
                            "spec": spec,
                            "budget": b,
                            "threshold": th,
                            "delta": float(delta.mean()),
                            "saving": float(1 - route.mean()),
                            "worst_fold_delta": float(worst),
                        }
                    )
            chosen = independent_choice(recomputed)
            registered = logs[rep]["selected"]
            assert (chosen is None) == ("fallback" in registered)
            if chosen:
                assert (
                    chosen["spec"] == registered["spec"]
                    and chosen["threshold"] == registered["threshold"]
                )
            else:
                assert registered["spec"] == "M2:10.0" and registered["threshold"] == "run"
            selections.append({"phase": phase, "representation": rep, "selected": registered})
    primary = data["C_route"]
    selected_q = np.where(primary == 1, y[:, 3], y[:, 2])
    gate = read_json(ROOT / "development_gate.json")
    np.testing.assert_allclose(gate["primary"]["ndcg5"], selected_q.mean(), atol=1e-15)
    np.testing.assert_allclose(gate["primary"]["call_saving"], 1 - primary.mean(), atol=1e-15)
    expected_gate = (
        np.mean(selected_q - y[:, 3]) >= -0.01 - 1e-12
        and 1 - primary.mean() >= 0.30 - 1e-12
        and sum(
            np.mean((selected_q - y[:, 3])[data["fold"] == f]) >= -0.02 - 1e-12 for f in range(5)
        )
        >= 4
        and all(1 - primary[data["fold"] == f].mean() >= 0.15 - 1e-12 for f in range(5))
    )
    assert (gate["status"] == "PASS") == expected_gate
    assert checked_models == 396 and len(selections) == 18
    boot = np.load(ROOT / "bootstrap.npz")
    sizes = np.bincount(boot["codes"])
    np.testing.assert_array_equal(
        boot["draws"], np.random.default_rng(42).integers(0, 505, (2000, 505))
    )
    cpos = list(boot["names"]).index("C")
    totals = np.bincount(boot["codes"], weights=selected_q)
    independent_boot = totals[boot["draws"]].sum(axis=1) / sizes[boot["draws"]].sum(axis=1)
    np.testing.assert_allclose(boot["quality"][:, cpos], independent_boot, atol=1e-14)
    policies = {name: data[name + "_route"] for name in ("A", "B", "C", "heuristic")}
    random_route = np.zeros(len(qs), int)
    random_route[np.random.default_rng(42).permutation(len(qs))[: int(primary.sum())]] = 1
    policies.update(
        random_matched_C=random_route,
        always_rrf=np.zeros(len(qs), int),
        fixed_rerank=np.ones(len(qs), int),
        binary_oracle=(y[:, 3] > y[:, 2]).astype(int),
    )
    for column, name in enumerate(boot["names"]):
        run = policies[str(name)]
        q = np.where(run == 1, y[:, 3], y[:, 2])
        for key, values in (("quality", q), ("saving", 1 - run)):
            totals = np.bincount(boot["codes"], weights=values)
            expected = totals[boot["draws"]].sum(axis=1) / sizes[boot["draws"]].sum(axis=1)
            np.testing.assert_allclose(boot[key][:, column], expected, atol=1e-14)
    result = {
        "status": "passed",
        "verified_at": timestamp(),
        "models_inference_verified": checked_models,
        "heldout_prediction_values": predicted_values,
        "foldTrain_scaler_values": scaler_values,
        "source_feature_values": int(probe.size),
        "inner_selections": len(selections),
        "true_OOF_queries": len(qs),
        "previous_files_unchanged": len(previous),
        "development_gate": gate["status"],
        "reserved_data_evaluated": False,
        "new_fits_during_verification": 0,
        "new_retrieval": 0,
        "OOF_actions_verified": 9183,
        "operating_actions_verified": 64281,
        "quality_and_saving_bootstrap_values_verified": 32000,
    }
    if not (ROOT / "completion.json").exists():
        save(ROOT / "verification.json", result)
    print(result, flush=True)
    return result


if __name__ == "__main__":
    argparse.ArgumentParser().parse_args()
    with threadpool_limits(limits=4):
        verify()
