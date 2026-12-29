"""Synthetic import invariants; no benchmark labels are invented."""

import importlib.util

import pytest

try:
    for dependency in ["pyarrow", "sklearn", "joblib", "pyndeval", "pytrec_eval"]:
        if importlib.util.find_spec(dependency) is None:
            raise ModuleNotFoundError(name=dependency)
    from adaptive_rag.routing.freshstack_data import aggregate_judgments, inference_query
    from adaptive_rag.routing.freshstack_run import checkpoint_name
except ModuleNotFoundError as exc:
    if exc.name in {"pyarrow", "sklearn", "joblib", "pyndeval", "pytrec_eval"}:
        pytest.skip("FreshStack tests require the optional .venv-router", allow_module_level=True)
    raise


def test_union_positive_all_negative_and_unknown_are_distinct():
    q = {
        "query_id": "q",
        "nuggets": [
            {"_id": "q_0", "relevant_corpus_ids": ["a"], "non_relevant_corpus_ids": ["b", "c"]},
            {"_id": "q_1", "relevant_corpus_ids": ["c"], "non_relevant_corpus_ids": ["b"]},
        ],
    }
    native, binary, duplicates = aggregate_judgments(q, {"a", "b", "c", "unjudged"})
    assert duplicates == 0 and len(native) == 5
    assert {r["corpus_id"]: r["relevance"] for r in binary} == {"a": 1, "b": 0, "c": 1}
    assert "unjudged" not in {r["corpus_id"] for r in binary}
    q["nuggets"][1]["relevant_corpus_ids"] = []
    _, binary, _ = aggregate_judgments(q, {"a", "b", "c"})
    assert {r["corpus_id"]: r["relevance"] for r in binary} == {"a": 1, "b": 0, "c": None}


def test_clipping_saturation_is_distinct_from_learned_unique_maximum():
    from adaptive_rag.routing.freshstack_evaluate import prediction_diagnostics

    result = prediction_diagnostics([[2, 3, 4, 5], [-4, -3, -2, -1], [0.1, 0.2, 0.3, 0.4]])
    assert result["raw_above_one"] == result["raw_below_zero"] == 4
    assert result["all_four_raw_above_one_queries"] == 1
    assert result["all_four_raw_below_zero_queries"] == 1
    assert result["clipped_max_tie_queries"] == result["clipping_created_max_tie_queries"] == 2
    assert result["upper_bound_max_tie_queries"] == 1


def test_linear_decomposition_reconstructs_frozen_raw_prediction_without_new_policy():
    import numpy as np
    from scipy import sparse

    from adaptive_rag.routing.freshstack_evaluate import linear_components

    features = sparse.csr_matrix([[2.0, 3.0, 10.0, 0.5]])
    coef = np.array([[1.0, 2.0, -3.0, 4.0]])
    pieces = linear_components(features, ["word:a", "char:b", "chars", "bge_cls_0"], coef, [0.2])
    assert pieces["technical"][0, 0] == -30
    assert pieces["word_tfidf"][0, 0] == 2
    assert pieces["char_tfidf"][0, 0] == 6
    assert pieces["embedding"][0, 0] == 2
    assert np.allclose(sum(pieces.values()), [[-19.8]])


def test_contradictory_nugget_or_unknown_reference_cannot_be_silently_overwritten():
    q = {
        "query_id": "q",
        "nuggets": [{"_id": "n", "relevant_corpus_ids": ["a"], "non_relevant_corpus_ids": ["a"]}],
    }
    with pytest.raises(ValueError, match="Contradictory"):
        aggregate_judgments(q, {"a"})
    q["nuggets"][0]["non_relevant_corpus_ids"] = []
    with pytest.raises(ValueError, match="absent corpus"):
        aggregate_judgments(q, {"b"})


def test_duplicate_nugget_ids_fail_and_repeated_same_label_counted():
    n = {"_id": "n", "relevant_corpus_ids": ["a", "a"], "non_relevant_corpus_ids": []}
    with pytest.raises(ValueError, match="Duplicate nugget"):
        aggregate_judgments({"query_id": "q", "nuggets": [n, n]}, {"a"})
    native, _, duplicates = aggregate_judgments({"query_id": "q", "nuggets": [n]}, {"a"})
    assert len(native) == 1 and duplicates == 1


def test_inference_query_is_official_join_and_excludes_answers_qrels():
    source = {
        "query_id": "q",
        "query_title": "Title",
        "query_text": "question",
        "answer_text": "SECRET",
        "nuggets": [{"text": "SECRET"}],
    }
    assert inference_query(source) == {"query_id": "q", "query_text": "Title question"}
    assert "SECRET" not in str(inference_query(source))


def test_checkpoint_namespace_is_stable_and_path_safe():
    assert checkpoint_name("../q") == checkpoint_name("../q")
    assert len(checkpoint_name("../q")) == 64 and "/" not in checkpoint_name("../q")
    assert checkpoint_name("q1") != checkpoint_name("q2")


def test_binary_metrics_use_positive_idcg_and_keep_unknown_distinct():
    import math

    from adaptive_rag.routing.freshstack_evaluate import binary_metrics

    metrics = binary_metrics(
        ["unknown", "p1", "negative", "p2", "z"] + [f"other{i}" for i in range(45)],
        {"p1": 1, "p2": 1, "negative": 0},
    )
    expected = (1 / math.log2(3) + 1 / math.log2(5)) / (1 + 1 / math.log2(3))
    assert metrics["ndcg5"] == pytest.approx(expected)
    assert metrics["recall1"] == 0 and metrics["recall3"] == 0.5 and metrics["recall5"] == 1
    assert metrics["mrr5"] == 0.5 and metrics["success5"] == 1
    assert metrics["unknown_fraction5"] == 0.4
    with pytest.raises(ValueError, match="Positive-IDCG"):
        binary_metrics(["a"], {"a": 0})
    with pytest.raises(ValueError, match="Duplicate"):
        binary_metrics(["a", "a"], {"a": 1})
    with pytest.raises(ValueError, match="Complete50"):
        binary_metrics(["a"], {"a": 1})


def test_native_alpha_is_official_diversity_metric_not_plain_ndcg():
    from adaptive_rag.routing.freshstack_data import ROOT
    from adaptive_rag.routing.freshstack_evaluate import official_module

    if not (ROOT / "official/metrics.py").exists():
        pytest.skip("Pinned official source absent; run the documented fetch first")

    official = official_module()
    native = {"q_0": {"a": 1, "b": 1, "c": 0}, "q_1": {"a": 0, "b": 0, "c": 1}}
    mapping = {"q": ["q_0", "q_1"]}
    diversified = {"q": {"a": 3.0, "c": 2.0, "b": 1.0}}
    redundant = {"q": {"a": 3.0, "b": 2.0, "c": 1.0}}
    better = official.alpha_ndcg(native, mapping, diversified, [10])["alpha-nDCG@10"]
    worse = official.alpha_ndcg(native, mapping, redundant, [10])["alpha-nDCG@10"]
    assert better > worse
    assert official.coverage(native, mapping, {"q": {"a": 1}}, [1])["Coverage@1"] == 0.5


def test_freshstack_complete_cpu_pipeline_on_isolated_synthetic_fixture(tmp_path, monkeypatch):
    """Engineering fixture only; no real corpus/router fit or scientific evidence."""
    import json
    import shutil
    from pathlib import Path

    import joblib
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq

    from adaptive_rag.data.io import file_hash, text_hash
    from adaptive_rag.routing import freshstack_data as data
    from adaptive_rag.routing import freshstack_evaluate as evaluate
    from adaptive_rag.routing import freshstack_reports as reports
    from adaptive_rag.routing import freshstack_run as worker
    from adaptive_rag.routing import freshstack_verify as verify

    original_root = data.ROOT
    if not (original_root / "official/metrics.py").exists():
        pytest.skip("Pinned official source absent")
    for module in [data, evaluate, reports, worker, verify]:
        monkeypatch.setattr(module, "ROOT", tmp_path)
    for folder in [
        "plans",
        "raw",
        "data",
        "manifests",
        "rankings",
        "routes",
        "official",
        "figures",
    ]:
        (tmp_path / folder).mkdir()
    plan = json.loads((original_root / "plans/EXPERIMENT_PLAN.json").read_text())
    data.save(tmp_path / "plans/EXPERIMENT_PLAN.json", plan)
    data.save(tmp_path / "plans/preservation.json", {})
    (tmp_path / "plans/EXPERIMENT_PROTOCOL.md").write_text(
        "Synthetic engineering fixture only, not a scientific benchmark.\n"
    )
    provenance = json.loads((original_root / "manifests/official_source_manifest.json").read_text())
    data.save(tmp_path / "manifests/official_source_manifest.json", provenance)
    for name in provenance["files"]:
        filename = name.split("/")[-1]
        shutil.copyfile(original_root / "official" / filename, tmp_path / "official" / filename)
    corpus = [{"_id": f"d{i:03d}", "text": f"synthetic corpus text {i}"} for i in range(60)]
    queries = [
        {
            "query_id": f"q{i}",
            "query_title": f"Synthetic question {i}",
            "query_text": "What is a Service?",
            "answer_text": "TEST_ONLY_HIDDEN",
            "nuggets": [
                {
                    "_id": f"q{i}_0",
                    "text": "fixture",
                    "relevant_corpus_ids": ["d000", "d001"],
                    "non_relevant_corpus_ids": ["d002", "d003"],
                }
            ],
        }
        for i in range(3)
    ]
    pq.write_table(pa.Table.from_pylist(corpus), tmp_path / "raw/corpus.parquet")
    pq.write_table(pa.Table.from_pylist(queries), tmp_path / "raw/queries.parquet")
    data.run()
    data.save(
        tmp_path / "manifests/pre_score_protocol.json",
        {
            "json_plan_sha256": file_hash(tmp_path / "plans/EXPERIMENT_PLAN.json"),
            "protocol_sha256": file_hash(tmp_path / "plans/EXPERIMENT_PROTOCOL.md"),
        },
    )
    data.save(tmp_path / "manifests/worker_inputs.json", {"created_at": "synthetic fixture only"})
    data.save(tmp_path / "manifests/worker_completion.json", {"successful_cells": 12})
    data.save(
        tmp_path / "manifests/execution.json",
        {"runtime": {"device": "synthetic fixture"}, "index_seconds": 0.0},
    )
    model = joblib.load("artifacts/stage4_1/models/ridge_all.joblib")
    for q in read_queries(tmp_path):
        vector = np.ones((1, 1024), dtype=np.float32) / 32
        quality = np.clip(
            model.model.predict(model.bank.transform([q["query_text"]], vector, model.mode))[0],
            0,
            1,
        )
        choice = data.STRATEGIES[int(np.argmax(quality))]
        choices = {p: choice for p in plan["policies"]}
        for i, s in enumerate(data.STRATEGIES):
            choices["B" + str(i) + "_fixed_" + s] = s
        data.save(
            tmp_path / "routes" / (worker.checkpoint_name(q["query_id"]) + ".json"),
            {
                "choices": choices,
                "predicted_quality": dict(zip(data.STRATEGIES, quality.tolist(), strict=True)),
                "feature_dimension": 14233,
            },
        )
        folder = tmp_path / "embeddings/queries"
        folder.mkdir(parents=True, exist_ok=True)
        p = folder / (text_hash(q["query_text"]) + ".npy")
        np.save(p, vector[0])
        data.save(
            p.with_suffix(".json"),
            {
                "query_text_sha256": text_hash(q["query_text"]),
                "sha256": file_hash(p),
                "model": plan["retrieval_configuration"]["embedding"]["id"],
                "revision": plan["retrieval_configuration"]["embedding"]["revision"],
            },
        )
        for i, s in enumerate(data.STRATEGIES):
            ordered = corpus[i:] + corpus[:i]
            if s == "hybrid_rerank":
                ordered = corpus[2:52][::-1]  # Reorder precisely the RRF candidate50 set.
            items = [
                {"rank": j, "corpus_id": r["_id"], "score": float(51 - j)}
                for j, r in enumerate(ordered[:50], 1)
            ]
            data.save(
                tmp_path / "rankings" / (worker.checkpoint_name(q["query_id"]) + "-" + s + ".json"),
                {
                    "query_id": q["query_id"],
                    "query_text_sha256": text_hash(q["query_text"]),
                    "strategy_id": s,
                    "status": "success",
                    "items": items,
                    "timing_seconds": 0.0,
                },
            )
    evaluate.run()
    reports.reports()
    reports.figures()
    verify.verify()
    assert json.loads((tmp_path / "verification.json").read_text())["status"] == "passed"
    assert (
        json.loads((tmp_path / "verification.json").read_text())["native_judgments_verified"] == 12
    )
    assert len(list((tmp_path / "reports").glob("*.md"))) == 11
    assert len(list((tmp_path / "figures").glob("*.png"))) == 9
    assert (tmp_path / "per_query_strategy_scores.csv").exists()
    assert file_hash(Path("artifacts/stage4_1/models/ridge_all.joblib")) == plan["router_sha256"]


def read_queries(root):
    import json

    return [
        json.loads(line)
        for line in (root / "data/inference_queries.jsonl").read_text().splitlines()
    ]
