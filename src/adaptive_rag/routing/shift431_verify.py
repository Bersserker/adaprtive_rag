"""Independent frozen arithmetic/provenance checks and isolated byte-exact table replay."""

import argparse
import ast
import csv
import itertools
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.features import FeatureBank
from adaptive_rag.routing.freshstack_data import STRATEGIES, save
from adaptive_rag.routing.shift431 import FRESH, ROOT, load_inputs, preserved


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify(root=ROOT, replay=False):
    protected = preserved()
    plan = read_json(ROOT / "plans/PLAN.json")
    assert file_hash(ROOT / "plans/preservation.json") == plan["preservation_sha256"]

    def blocked(*_args, **_kwargs):
        raise AssertionError("Fit forbidden during frozen diagnostics")

    with (
        patch.object(FeatureBank, "fit", blocked),
        patch.object(StandardScaler, "fit", blocked),
        patch.object(TfidfVectorizer, "fit", blocked),
        patch.object(TfidfVectorizer, "fit_transform", blocked),
        patch.object(Ridge, "fit", blocked),
    ):
        model, train, fresh, _emb, matrices, tech, tech_names, names = load_inputs()
    for path in Path("src/adaptive_rag/routing").glob("shift431*.py"):
        tree = ast.parse(path.read_text())
        forbidden = [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr in {"fit", "partial_fit", "fit_transform"}
        ]
        assert not forbidden, path
    stored_names = read_json(root / "matrices/feature_order.json")
    assert stored_names == names
    assert read_json(root / "matrices/membership.json") == {
        "train": [q["query_id"] for q in train],
        "fresh": [q["query_id"] for q in fresh],
    }
    preds = read_csv(root / "raw_prediction_diagnostics.csv")
    assert len(preds) == (3061 + 203) * 4
    points = {
        (r["dataset"], r["query_id"], r["strategy"]): float(r["raw_prediction"]) for r in preds
    }
    checks = 0
    raws = {}
    for ds, qs, x in zip(["train", "fresh"], [train, fresh], matrices, strict=True):
        saved = sparse.load_npz(root / "matrices" / (ds + ".npz"))
        assert saved.shape == x.shape and np.allclose((saved - x).data, 0, atol=1e-12)
        raw = np.asarray(x @ model.model.coef_.T) + model.model.intercept_
        assert np.allclose(raw, model.model.predict(x), atol=1e-10, rtol=1e-10)
        raws[ds] = raw
        for i, q in enumerate(qs):
            for j, s in enumerate(STRATEGIES):
                assert abs(raw[i, j] - points[ds, q["query_id"], s]) < 1e-9
                checks += 1
    full = np.load(root / "matrices/full_contributions.npz", allow_pickle=False)
    assert np.array_equal(full["coefficients"], model.model.coef_)
    assert np.array_equal(full["intercept"], model.model.intercept_)
    contribution = full["absolute"]
    x = matrices[1].toarray()
    for j in range(4):
        assert np.allclose(contribution[:, j, :], x * model.model.coef_[j], atol=1e-12)
    assert np.allclose(contribution.sum(2) + full["intercept"], raws["fresh"], atol=1e-10)
    assert np.allclose(
        full["relative_to_fixed"], contribution[:, :3] - contribution[:, 3:4], atol=1e-12
    )
    ref = read_json(root / "train_reference.json")
    assert np.array_equal(np.min(tech[0], axis=0), ref["min"])
    assert np.array_equal(np.max(tech[0], axis=0), ref["max"])
    assert np.array_equal(np.median(tech[0], axis=0), ref["median"])
    assert np.allclose(
        np.quantile(tech[0], [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99], axis=0), ref["q"]
    )
    reference_scale = 1.4826 * np.median(abs(tech[0] - np.median(tech[0], axis=0)), axis=0)
    quartiles = np.quantile(tech[0], [0.25, 0.75], axis=0)
    for fallback in [(quartiles[1] - quartiles[0]) / 1.349, tech[0].std(0), np.ones(41)]:
        reference_scale = np.where(reference_scale > 1e-12, reference_scale, fallback)
    assert np.allclose(reference_scale, ref["scale"])
    ood = {(r["dataset"], r["query_id"]): r for r in read_csv(root / "ood_diagnostics.csv")}
    for ds, qs, values in zip(["train", "fresh"], [train, fresh], tech, strict=True):
        for i, q in enumerate(qs):
            r = ood[ds, q["query_id"]]
            assert int(r["range_violation_count"]) == int(
                ((values[i] < ref["min"]) | (values[i] > ref["max"])).sum()
            )
            z = (values[i] - ref["median"]) / reference_scale
            assert (
                abs(float(r["structural_robust_rms"]) - float(np.sqrt(np.mean(z[:11] ** 2)))) < 1e-9
            )
    similarities = _emb[1] @ _emb[0].T
    for i, q in enumerate(fresh):
        assert (
            abs(
                float(ood["fresh", q["query_id"]]["embedding_nearest_cosine"])
                - float(similarities[i].max())
            )
            < 1e-6
        )
    self_similarity = _emb[0] @ _emb[0].T
    np.fill_diagonal(self_similarity, -np.inf)
    cutoff = read_json(root / "ood_train_cutoffs.json")
    assert (
        abs(
            float(np.quantile(1 - self_similarity.max(1), 0.95))
            - cutoff["embedding_nearest_distance"]
        )
        < 1e-6
    )
    del self_similarity, similarities
    all_ref = np.load(root / "matrices/train_feature_reference.npz", allow_pickle=False)
    for name in tech_names:
        j = names.index(name)
        col = matrices[0][:, j].toarray().ravel()
        assert col.min() == all_ref["minimum"][j] and col.max() == all_ref["maximum"][j]
        assert np.allclose(np.quantile(col, [0.01, 0.99]), [all_ref["q1"][j], all_ref["q99"][j]])
    tie_rows = read_csv(root / "clipping_ties.csv")
    assert len(tie_rows) == 3264
    indexed = {(r["dataset"], r["query_id"]): r for r in tie_rows}
    selected, created, all1, all0 = [], 0, 0, 0
    for ds, qs in [("train", train), ("fresh", fresh)]:
        for q, raw in zip(qs, raws[ds], strict=True):
            after = [min(1.0, max(0.0, float(v))) for v in raw]
            before_set = [i for i, v in enumerate(raw) if v == max(raw)]
            after_set = [i for i, v in enumerate(after) if v == max(after)]
            r = indexed[ds, q["query_id"]]
            assert json.loads(r["raw_max_set"]) == [STRATEGIES[i] for i in before_set]
            assert json.loads(r["clipped_max_set"]) == [STRATEGIES[i] for i in after_set]
            assert r["selected"] == STRATEGIES[after_set[0]]
            assert (r["clipping_created"] == "True") == (
                len(before_set) == 1 and len(after_set) > 1
            )
            if ds == "fresh":
                selected.append(r["selected"])
                created += len(before_set) == 1 and len(after_set) > 1
                all1 += all(v == 1 for v in after)
                all0 += all(v == 0 for v in after)
            checks += 1
    assert selected.count("bm25") == 184 and created == 133 and all1 == 52 and all0 == 42
    assert np.isclose(raws["fresh"].min(), -17.830764355454573)
    assert np.isclose(raws["fresh"].max(), 49.93072831137508)
    orders = read_csv(root / "tables/tie_order_replays.csv")
    assert {tuple(json.loads(r["order"])) for r in orders} == set(
        itertools.permutations(STRATEGIES)
    )
    for r in orders:
        order = json.loads(r["order"])
        choices = [
            next(
                s
                for s in order
                if s in json.loads(indexed["fresh", q["query_id"]]["clipped_max_set"])
            )
            for q in fresh
        ]
        assert int(r["changed_routes"]) == sum(
            a != b for a, b in zip(selected, choices, strict=True)
        )
        assert r["quality_scoring"] == "not performed"
    extreme = read_csv(root / "tables/extreme_queries.csv")
    assert len(extreme) == 195 and len(list((root / "extremes").glob("*.json"))) == 195
    for p in (root / "extremes").glob("*.json"):
        record = read_json(p)
        assert len(record["technical"]) == 41
        assert record["query_id"] in {q["query_id"] for q in fresh}
    audit = read_json(root / "duplicate_audit.json")
    rawrows = pq.read_table(FRESH / "raw/corpus.parquet").to_pylist()
    counts = {}
    for row in rawrows:
        counts[str(row["_id"])] = counts.get(str(row["_id"]), 0) + 1
    assert len(rawrows) == 49514 and len(counts) == 49505
    assert sum(v - 1 for v in counts.values()) == 9
    assert sum(r["identical_full_record_excess"] for r in audit["collisions"]) == 8
    assert sum(r["conflicting_text"] for r in audit["collisions"]) == 1
    canonical = {r["chunk_id"]: r["text"] for r in read_jsonl(FRESH / "data/chunks.jsonl")}
    for row in reversed(rawrows):
        cid = str(row["_id"])
        if cid in {r["corpus_id"] for r in audit["collisions"]}:
            assert canonical[cid] == next(
                v["text"] for v in reversed(rawrows) if str(v["_id"]) == cid
            )
    for entry in read_json(root / "figures_manifest.json"):
        path = root / entry["path"]
        assert file_hash(path) == entry["sha256"]
        if path.suffix == ".png":
            with Image.open(path) as im:
                assert all(abs(d - 300) < 0.1 for d in im.info["dpi"])
    for name, sha in read_json(root / "reports_manifest.json").items():
        assert file_hash(root / "reports" / name) == sha
    compared = []
    if replay:
        with tempfile.TemporaryDirectory(prefix="stage431-replay-") as tmp:
            env = {
                **os.environ,
                "PYTHONPATH": "src",
                "OMP_NUM_THREADS": "4",
                "OPENBLAS_NUM_THREADS": "4",
                "HF_HUB_OFFLINE": "1",
                "TRANSFORMERS_OFFLINE": "1",
            }
            subprocess.run(
                [sys.executable, "-m", "adaptive_rag.routing.shift431", "--output", tmp],
                env=env,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            paths = [
                *root.glob("*.csv"),
                *root.glob("tables/*.csv"),
                root / "summary.json",
                root / "duplicate_audit.json",
                root / "train_reference.json",
                root / "ood_train_cutoffs.json",
            ]
            for path in paths:
                relative = path.relative_to(root)
                assert file_hash(path) == file_hash(Path(tmp) / relative), str(relative)
                compared.append(str(relative))
    preserved()
    result = {
        "stage": "4.3.1",
        "status": "passed",
        "verified_at": timestamp(),
        "protected_files": protected,
        "prediction_scalar_checks": checks,
        "all_train_fresh_predictions_reproduced": True,
        "fit_dynamically_blocked": True,
        "ast_no_fit_calls": True,
        "feature_order_exact": True,
        "full_absolute_relative_decomposition": True,
        "train_only_references": True,
        "fresh_created_ties": created,
        "bm25_routes": selected.count("bm25"),
        "byte_exact_replay_files": compared,
        "duplicate_id_audit_verified": True,
        "hold": "unchanged",
        "stage432": "not_started",
    }
    save(root / "verification.json", result)
    print(json.dumps(result))


def seal():
    preserved()
    result = read_json(ROOT / "verification.json")
    assert result["status"] == "passed" and len(result["byte_exact_replay_files"]) == 15
    tests = (ROOT / "logs/tests.log").read_text().strip().splitlines()[-1]
    assert "passed" in tests and "failed" not in tests
    assert (ROOT / "logs/lint.log").read_text().strip() == "All checks passed!"
    assert "already formatted" in (ROOT / "logs/format.log").read_text()
    assert len(list((ROOT / "reports").glob("*.md"))) == 9
    paths = [
        *Path("src/adaptive_rag/routing").glob("shift431*.py"),
        Path("tests/unit/test_shift431.py"),
        Path("docs/routing/STAGE4_3_1.md"),
    ]
    for p in paths:
        dest = ROOT / "source_snapshot" / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dest)
    m = read_json(ROOT / "run_manifest.json")
    m["final_source_sha256"] = {str(p): file_hash(p) for p in paths}
    m["environment"] = {
        "python": sys.version,
        "platform": platform.platform(),
        "versions": {
            k: version(k)
            for k in [
                "numpy",
                "scipy",
                "scikit-learn",
                "joblib",
                "transformers",
                "pyarrow",
                "pandas",
                "matplotlib",
            ]
        },
        "threads": 4,
        "device": "CPU; cached BGE vectors,0encoder forwards",
    }
    m["sealed_at"] = timestamp()
    m["hold"] = "unchanged"
    m["stage432"] = "not_started"
    save(ROOT / "run_manifest.json", m)
    save(
        ROOT / "completion.json",
        {
            "stage": "4.3.1",
            "status": "completed_exploratory",
            "completed_at": timestamp(),
            "verification": result,
            "pytest": tests,
            "hold": "unchanged",
            "stage432": "not_started",
            "output_sha256": {
                str(p.relative_to(ROOT)): file_hash(p)
                for p in sorted(ROOT.rglob("*"))
                if p.is_file() and p != ROOT / "completion.json"
            },
        },
    )
    print("Stage4.3.1 sealed; STOP. Stage4.3.2 not started.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--seal", action="store_true")
    args = parser.parse_args()
    if args.seal:
        seal()
    else:
        verify(replay=args.replay)
