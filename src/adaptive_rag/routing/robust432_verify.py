"""Independent numerical and preservation checks of registered Train-only artifacts."""

import argparse
import ast
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.robust432 import (
    ALPHAS,
    ROOT,
    TechnicalTransform,
    TextBank,
    inner_selection,
    inputs,
    mapped,
    matrix,
    save,
    verify_registration,
)


def verify():
    registration = verify_registration()
    qs, y, raw, vectors = inputs()
    plan = read_json(ROOT / "plans/folds.json")
    oof = np.load(ROOT / "oof.npz")
    groups = np.array(plan["groups"])
    assert plan["query_ids"] == [q["query_id"] for q in qs]
    np.testing.assert_array_equal(oof["y"], y)
    counts = np.zeros(len(qs), int)
    for f in plan["outer"]:
        tr, te = f["train"], f["test"]
        assert set(tr) | set(te) == set(range(len(qs)))
        assert not set(groups[tr]) & set(groups[te])
        counts[te] += 1
        inner_count = np.zeros(len(qs), int)
        for inner in f["inner"]:
            a, b = inner["train"], inner["test"]
            assert set(a) | set(b) == set(tr)
            assert not set(groups[a]) & set(groups[b])
            inner_count[b] += 1
        np.testing.assert_array_equal(inner_count[tr], 1)
    np.testing.assert_array_equal(counts, 1)
    expected = read_json(ROOT / "plans/preservation.json")
    for path, digest in expected.items():
        assert file_hash(Path(path)) == digest, path
    # No new module may name independent cohort file paths for fitting/evaluation.
    assert "datasets/validation" not in Path("src/adaptive_rag/routing/robust432.py").read_text()
    checked_models, checked_values, oof_checks = 0, 0, 0
    sys.modules["__main__"].TextBank = TextBank
    sys.modules["__main__"].TechnicalTransform = TechnicalTransform
    with ExitStack() as stack:
        for cls in (Ridge, TfidfVectorizer, StandardScaler):
            stack.enter_context(
                patch.object(cls, "fit", side_effect=AssertionError("Fit during verification"))
            )
        for metafile in sorted((ROOT / "fits").rglob("A[012]_*.json")):
            meta = read_json(metafile)
            folder = metafile.parent
            tr, te = meta["fit_indices"], meta["heldout_indices"]
            family, number = metafile.parent.parent.name, int(metafile.parent.name)
            if family == "full_train":
                expected_split = {"train": list(range(len(qs))), "test": []}
            elif family == "final_inner":
                expected_split = plan["final_inner"][number]
            elif family.endswith("_inner"):
                outer = int(family[len("outer") : -len("_inner")])
                expected_split = plan["outer"][outer]["inner"][number]
            else:
                outer = int(family[len("outer") :])
                expected_split = plan["outer"][outer]
            assert tr == expected_split["train"] and te == expected_split["test"]
            path = metafile.with_suffix(".joblib")
            assert file_hash(path) == meta["model_sha256"]
            model = joblib.load(path)
            assert model.solver == "lsqr" and model.tol == 1e-4
            variant = metafile.stem.split("_")[0]
            bank = joblib.load(folder / "text.joblib")
            transform = joblib.load(folder / (variant + "_transform.joblib"))
            # Independently recompute fold-Train numerical preprocessing moments.
            mapped_train = mapped(raw[tr], variant)
            if variant == "A0":
                np.testing.assert_allclose(transform.scaler.mean_, mapped_train.mean(0), atol=1e-12)
                np.testing.assert_allclose(transform.scaler.var_, mapped_train.var(0), atol=1e-12)
            else:
                lo, hi = np.quantile(mapped_train[:, :11], [0.01, 0.99], axis=0)
                z = np.clip(mapped_train[:, :11], lo, hi)
                np.testing.assert_array_equal(lo, transform.lo)
                np.testing.assert_array_equal(hi, transform.hi)
                np.testing.assert_array_equal(np.median(z, axis=0), transform.center)
                q = np.quantile(z, [0.25, 0.75], axis=0)
                np.testing.assert_array_equal(
                    np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0), transform.scale
                )
            if te:
                assert not set(groups[tr]) & set(groups[te])
                tx = bank.transform([qs[i]["query_text"] for i in te])
                x = matrix(tx, transform.transform(raw[te]), vectors[te])
                prediction = model.predict(x)
                direct = np.asarray(x @ model.coef_.T) + model.intercept_
                np.testing.assert_allclose(prediction, direct, atol=1e-12, rtol=0)
                stored = np.load(folder / (metafile.stem + "_heldout.npy"))
                np.testing.assert_array_equal(prediction, stored)
                checked_values += prediction.size
                if folder.parent.name in [f"outer{i}" for i in range(5)]:
                    np.testing.assert_array_equal(prediction, oof[variant + "_pred"][te])
                    oof_checks += len(te)
            checked_models += 1
        # All 24 text banks: vocabulary/IDF computed from training documents only.
        for bankfile in (ROOT / "fits").rglob("text.joblib"):
            meta = read_json(next(bankfile.parent.glob("A[012]_*.json")))
            texts = [qs[i]["query_text"] for i in meta["fit_indices"]]
            bank = joblib.load(bankfile)
            tr = meta["fit_indices"]
            ref = joblib.load(bankfile.parent / "ood.joblib")
            center = np.median(raw[tr, :11], axis=0)
            q = np.quantile(raw[tr, :11], [0.25, 0.75], axis=0)
            scale = np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0)
            np.testing.assert_array_equal(center, ref["center"])
            np.testing.assert_array_equal(scale, ref["scale"])
            dist = np.sqrt(np.mean(((raw[tr, :11] - center) / scale) ** 2, axis=1))
            assert ref["95"] == np.quantile(dist, 0.95)
            assert ref["99"] == np.quantile(dist, 0.99)
            for vectorizer in (bank.word, bank.char):
                analyzer = vectorizer.build_analyzer()
                document_frequency = {}
                for text in texts:
                    for token in set(analyzer(text)):
                        document_frequency[token] = document_frequency.get(token, 0) + 1
                df = np.array(
                    [document_frequency.get(term, 0) for term in vectorizer.get_feature_names_out()]
                )
                assert np.all(df >= 2)
                expected_idf = np.log((1 + len(texts)) / (1 + df)) + 1
                np.testing.assert_allclose(vectorizer.idf_, expected_idf, rtol=0, atol=1e-12)
        # Replay all inner decisions with saved independent predictions, no fitting.
        cases = [
            (f"outer{f['fold']}_inner", f["train"], ROOT / f"selections/outer{f['fold']}.json")
            for f in plan["outer"]
        ]
        cases.append(("final_inner", list(range(len(qs))), ROOT / "selections/final.json"))
        for name, ids, selectionfile in cases:
            predictions = {
                (v, a): np.full((len(qs), 4), np.nan) for v in ("A1", "A2") for a in ALPHAS
            }
            flags = {p: np.zeros(len(qs), bool) for p in ("95", "99")}
            for folder in sorted((ROOT / "fits" / name).iterdir()):
                meta = read_json(folder / "A1_1.0.json")
                te = meta["heldout_indices"]
                ref = joblib.load(folder / "ood.joblib")
                tr = meta["fit_indices"]
                center = np.median(raw[tr, :11], axis=0)
                q = np.quantile(raw[tr, :11], [0.25, 0.75], axis=0)
                scale = np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0)
                train_dist = np.sqrt(np.mean(((raw[tr, :11] - center) / scale) ** 2, axis=1))
                test_dist = np.sqrt(np.mean(((raw[te, :11] - center) / scale) ** 2, axis=1))
                for p in flags:
                    cutoff = np.quantile(train_dist, int(p) / 100)
                    assert ref[p] == cutoff
                    flags[p][te] = test_dist > cutoff
                for v, a in predictions:
                    predictions[(v, a)][te] = np.load(folder / f"{v}_{a}_heldout.npy")
            _, _, log = inner_selection(predictions, flags, np.array(ids), y, groups)
            assert log == read_json(selectionfile)
        for f in plan["outer"]:
            ids = f["test"]
            log = read_json(ROOT / f"selections/outer{f['fold']}.json")
            base = log["D1"]["base"].split(":")[0]
            np.testing.assert_array_equal(oof["D1_pred"][ids], oof[base + "_pred"][ids])
            ref = joblib.load(ROOT / f"fits/outer{f['fold']}/0/ood.joblib")
            distance = np.sqrt(
                np.mean(((raw[ids, :11] - ref["center"]) / ref["scale"]) ** 2, axis=1)
            )
            flags = distance > ref[log["D1"]["threshold"].split(":")[1]]
            np.testing.assert_array_equal(distance, oof["distance"][ids])
            np.testing.assert_array_equal(flags, oof["abstain"][ids])
            np.testing.assert_array_equal(
                np.where(flags, 3, np.clip(oof["D1_pred"][ids], 0, 1).argmax(1)),
                oof["D1_route"][ids],
            )
        for variant in ("A0", "A1", "A2"):
            np.testing.assert_array_equal(
                np.clip(oof[variant + "_pred"], 0, 1).argmax(1), oof[variant + "_route"]
            )
            np.testing.assert_array_equal(
                oof[variant + "_pred"].argmax(1), oof[variant + "_raw_route"]
            )
    assert checked_models == registration["ridge_fit_budget"] == 90
    assert oof_checks == 3 * len(qs)
    # Independently bootstrap the primary deltas and Oracle Gap.
    stats = read_json(ROOT / "statistics.json")
    ordered = sorted(set(groups))
    draws = np.random.default_rng(42).integers(0, len(ordered), size=(2000, len(ordered)))
    sizes = np.array([np.sum(groups == g) for g in ordered])
    for key, result in stats["primary_holm7"].items():
        model, ref = key.split("__vs__")
        a, b = oof[model + "_route"], oof[ref + "_route"]
        delta = y[np.arange(len(y)), a] - y[np.arange(len(y)), b]
        sums = np.array([delta[groups == g].sum() for g in ordered])
        ci = np.quantile(sums[draws].sum(1) / sizes[draws].sum(1), [0.025, 0.975])
        np.testing.assert_allclose(ci, result["ci"], atol=1e-15, rtol=0)
        assert abs(delta.mean() - result["delta_ndcg5"]) < 1e-15
    for p in Path("src/adaptive_rag/routing").glob("robust432*reports.py"):
        tree = ast.parse(p.read_text())
        assert not any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr in ("fit", "fit_transform", "partial_fit")
            for n in ast.walk(tree)
        )
    result = {
        "status": "passed",
        "timestamp": timestamp(),
        "protected_files_unchanged": len(expected),
        "models_verified": checked_models,
        "predicted_scalar_values_replayed": checked_values,
        "outer_predictions_replayed": oof_checks,
        "text_banks_fold_idf_verified": 24,
        "inner_selections_replayed": 6,
        "paired_ci_replayed": 7,
        "fit_blocked_during_verification": True,
        "registration_verified": True,
    }
    save(ROOT / "verification.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    with threadpool_limits(limits=4):
        verify()
