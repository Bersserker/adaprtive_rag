"""Independent scalar scoring and preservation checks for Stage4.1."""

import csv
import math
from pathlib import Path

import numpy as np
from PIL import Image

from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.routing.data import DATA, ROOT, STRATEGIES


def run():
    dataset = read_json(ROOT / "manifests/dataset.json")
    for p, sha in dataset["hashes"].items():
        assert file_hash(Path(p)) == sha, p
    preservation = read_json(ROOT / "manifests/preservation.json")
    for p, sha in preservation.items():
        assert file_hash(Path(p)) == sha, p
    plan = read_json(ROOT / "plans/STAGE4_1_PLAN.json")
    for p, sha in plan["hashes"].items():
        assert file_hash(Path(p)) == sha, p
    training = read_json(ROOT / "manifests/training_execution.json")
    for p, sha in training["code_sha256"].items():
        assert file_hash(Path(p)) == sha, p
    qs = {s: read_jsonl(ROOT / ("datasets/" + s + ".jsonl")) for s in ("train", "validation")}
    assert not {q["source_group"] for q in qs["train"]} & {
        q["source_group"] for q in qs["validation"]
    }
    assert not {q["source_component"] for q in qs["train"]} & {
        q["source_component"] for q in qs["validation"]
    }
    ids = {q["query_id"] for q in qs["train"] + qs["validation"]}
    reserved = set(dataset["counts"]["reserved_query_ids"])
    assert not ids & reserved
    reserved_groups = set(dataset["counts"]["reserved_groups"])
    assert not {q["source_group"] for q in qs["train"] + qs["validation"]} & reserved_groups
    original = {q["query_id"]: q for q in read_jsonl(ROOT / "datasets/original_membership.jsonl")}
    metadata = read_jsonl(Path("artifacts/annotation/stage31/coordinator/mapping.jsonl"))
    for row in metadata:
        if row["subset"] in ("calibration", "audit"):
            assert original[row["query_id"]]["source_group"] == row["source_group"]

    anchors = {}
    for r in read_jsonl(DATA / "qrels.jsonl"):
        if r["query_id"] in ids:
            assert r["query_id"] not in anchors and r["relevance"] == 1
            anchors[r["query_id"]] = r["chunk_id"]
    assert set(anchors) == ids
    cells, checks, independent = 0, 0, {}
    for qid in sorted(ids):
        row = read_json(ROOT / ("datasets/retrieval_records/" + qid + ".json"))
        independent[qid] = {}
        for s in STRATEGIES:
            ranked = sorted(row["strategies"][s]["ranking"], key=lambda r: r["rank"])
            chunks = [r["chunk_id"] for r in ranked]
            assert len(chunks) == len(set(chunks)) == 10
            assert [r["rank"] for r in ranked] == list(range(1, 11))
            rank = chunks.index(anchors[qid]) + 1 if anchors[qid] in chunks else math.inf
            expected = {
                "ndcg_at_5": 1 / math.log2(rank + 1) if rank <= 5 else 0,
                "recall_at_1": float(rank <= 1),
                "recall_at_5": float(rank <= 5),
                "recall_at_10": float(rank <= 10),
                "mrr_at_10": 1 / rank if rank <= 10 else 0,
            }
            independent[qid][s] = expected
            for k, v in expected.items():
                assert math.isclose(v, row["strategies"][s]["metrics"][k], abs_tol=1e-12), (
                    qid,
                    s,
                    k,
                )
                checks += 1
            cells += 1
    for q in qs["train"] + qs["validation"]:
        key = text_hash(q["query_text"])
        npy = ROOT / ("features/query_embeddings/" + key + ".npy")
        metadata = read_json(npy.with_suffix(".json"))
        assert metadata["query_text_sha256"] == key
        assert metadata["revision"] == plan["retrieval_configuration"]["embedding"]["revision"]
        assert file_hash(npy) == metadata["sha256"]
        vector = np.load(npy, allow_pickle=False)
        assert vector.shape == (1024,) and np.isfinite(vector).all()
        assert abs(float(np.linalg.norm(vector)) - 1) < 1e-5
    result = read_json(ROOT / "metrics.json")
    routes = read_json(ROOT / "predictions/routes.json")
    for name, choices in routes.items():
        assert len(choices) == len(qs["validation"])
        pairs = [(q["query_id"], c) for q, c in zip(qs["validation"], choices, strict=True)]
        for metric in ("ndcg_at_5", "recall_at_1", "recall_at_5", "recall_at_10", "mrr_at_10"):
            actual = sum(independent[q][c][metric] for q, c in pairs) / len(pairs)
            assert math.isclose(result["policies"][name][metric], actual, abs_tol=1e-12)
            checks += 1
        score = result["policies"][name]["ndcg_at_5"]
        oracle = sum(
            max(independent[q][s]["ndcg_at_5"] for s in STRATEGIES) for q, _ in pairs
        ) / len(pairs)
        fixed = sum(independent[q]["hybrid_rerank"]["ndcg_at_5"] for q, _ in pairs) / len(pairs)
        assert math.isclose(oracle - score, result["policies"][name]["mean_regret"], abs_tol=1e-12)
        if oracle > fixed:
            recovery = (score - fixed) / (oracle - fixed)
            assert math.isclose(recovery, result["policies"][name]["recovered_gap"], abs_tol=1e-10)
        else:
            assert result["policies"][name]["recovered_gap"] is None
        nonzero = [
            (q, c)
            for q, c in pairs
            if max(independent[q][s]["ndcg_at_5"] for s in STRATEGIES) > 1e-12
        ]
        ta = sum(
            max(independent[q][s]["ndcg_at_5"] for s in STRATEGIES) - independent[q][c]["ndcg_at_5"]
            <= 1e-12
            for q, c in nonzero
        ) / len(nonzero)
        assert math.isclose(
            ta, result["policies"][name]["tie_aware_accuracy_nonzero"], abs_tol=1e-12
        )
    registry = read_json(ROOT / "models/policy_registry.json")
    costs = read_json(ROOT / "manifests/cost_coefficients.json")
    for parent in ("ridge_all", "gradient_boost_quality"):
        predicted = {
            r["query_id"]: r
            for r in read_jsonl(ROOT / ("predictions/" + parent + "_quality.jsonl"))
        }
        for epsilon in plan["configuration"]["models"]["epsilon"]:
            name = parent + f"_epsilon_{epsilon:.2f}"
            candidate_costs = registry[name]["costs"]
            expected_bm25 = costs["strategies_ms"]["bm25"] + (
                costs["embedding_mean_ms"] if parent == "ridge_all" else 0
            )
            assert math.isclose(candidate_costs[0], expected_bm25, abs_tol=1e-12)
            for i, q in enumerate(qs["validation"]):
                scores = [predicted[q["query_id"]][s] for s in STRATEGIES]
                eligible = [j for j in range(4) if scores[j] >= max(scores) - epsilon - 1e-12]
                selected = min(eligible, key=lambda j: (candidate_costs[j], j))
                assert routes[name][i] == STRATEGIES[selected], (name, q["query_id"])
    # Independent cluster bootstrap replay for predeclared primary comparison.
    vals = []
    grouped = {}
    for i, q in enumerate(qs["validation"]):
        qid = q["query_id"]
        chosen = routes["ridge_all"][i]
        delta = (
            independent[qid][chosen]["ndcg_at_5"] - independent[qid]["hybrid_rerank"]["ndcg_at_5"]
        )
        grouped.setdefault(q["source_group"], []).append(delta)
    keys = sorted(grouped)
    rng = np.random.default_rng(42)
    for _ in range(2000):
        sampled = rng.integers(0, len(keys), size=len(keys))
        data = [v for i in sampled for v in grouped[keys[i]]]
        vals.append(sum(data) / len(data))
    ci = np.percentile(vals, [2.5, 97.5])
    expected = result["comparisons"]["ridge_all__vs__B3_fixed_hybrid_rerank"]["ci"]
    assert np.allclose(ci, expected, atol=1e-12)
    figures = read_json(ROOT / "manifests/figures.json")
    for r in figures:
        path = Path(r["path"])
        assert file_hash(path) == r["sha256"]
        if path.suffix == ".png":
            with Image.open(path) as im:
                assert all(abs(d - 300) < 0.1 for d in im.info["dpi"])
    with (ROOT / "per_query_predictions.csv").open(newline="", encoding="utf-8") as stream:
        prediction_rows = list(csv.DictReader(stream))
    assert len(prediction_rows) == len(qs["validation"]) * len(routes)
    atomic_json(
        ROOT / "manifests/verification.json",
        {
            "status": "passed",
            "created_at": timestamp(),
            "matrix_cells": cells,
            "independent_metric_checks": checks,
            "protected_files": len(preservation),
            "policies": len(routes),
            "queries": {s: len(v) for s, v in qs.items()},
            "primary_ci_replay": ci.tolist(),
            "figures": len(figures),
            "no_audit_judgments_test_or_llm": True,
        },
    )
    print("Independent scoring, bootstrap, input/code/protected hashes verified")


if __name__ == "__main__":
    run()
