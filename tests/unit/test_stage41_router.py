"""Router invariants on explicit fixtures, not scientific evidence or test split access."""

import numpy as np
import pytest

try:
    import joblib
    from scipy import sparse
    from sklearn.linear_model import Ridge

    from adaptive_rag.routing.data import STRATEGIES, normalized, safe_split
    from adaptive_rag.routing.evaluate import holm, paired_test, summarize
    from adaptive_rag.routing.features import technical
    from adaptive_rag.routing.policies import Router, epsilon_choose, random_route, rule
    from adaptive_rag.routing.train import targets
except ModuleNotFoundError as exc:
    if exc.name in {"joblib", "scipy", "sklearn"}:
        pytest.skip("Optional Stage4.1 dependencies require .venv-router", allow_module_level=True)
    raise


def row(qid, text, group, split="train"):
    return {
        "query_id": qid,
        "query_text": text,
        "source_group": group,
        "query_type": "fixture",
        "split": split,
    }


def test_split_excludes_closed_groups_without_inspecting_text():
    class ClosedText:
        def casefold(self):
            raise AssertionError("Closed query content must not be used")

    rows = [
        row("held", ClosedText(), "held"),
        row("t1", "What does this exact Kubernetes flag do?", "g1"),
        row("v1", "What does this exact Kubernetes flag do", "g2", "validation"),
        row("t2", "A different train query about nodes", "g3"),
        row("t3", "A different question from the same closed group", "held"),
    ]
    train, val, excluded, links = safe_split(rows, {"held"})
    assert [r["query_id"] for r in train] == ["t2"]
    assert [r["query_id"] for r in val] == ["v1"]
    assert {r["query_id"] for r in excluded} == {"held", "t1", "t3"}
    assert links and normalized(rows[1]["query_text"]) == normalized(rows[2]["query_text"])


def test_targets_keep_ties_and_all_zero_mask():
    queries = [row("a", "a", "g"), row("b", "b", "g")]
    records = {
        q["query_id"]: {
            "strategies": {
                s: {"metrics": {"ndcg_at_5": v}} for s, v in zip(STRATEGIES, values, strict=True)
            }
        }
        for q, values in zip(queries, ([0.8, 0.8, 0.1, 0.2], [0, 0, 0, 0]), strict=True)
    }
    scores, mask, optimum, labels = targets(records, queries)
    assert mask.tolist() == [True, False]
    assert optimum[0].tolist() == [True, True, False, False]
    assert optimum[1].all() and labels[0] == 0
    assert len(labels[mask]) == 1
    assert scores[1].sum() == 0


def test_epsilon_quality_tolerance_and_fixed_costs():
    predicted = [0.90, 0.91, 0.905, 0.92]
    costs = [5, 2, 9, 20]
    assert epsilon_choose(predicted, costs, 0) == "hybrid_rerank"
    assert epsilon_choose(predicted, costs, 0.01) == "dense"
    assert epsilon_choose([0.5] * 4, [1] * 4, 0) == "bm25"
    with pytest.raises(ValueError):
        epsilon_choose([np.nan] * 4, costs, 0.01)


def test_query_rules_and_seed_reproducibility():
    assert rule("How does kubectl --help work?") == "bm25"
    assert rule("Why did this request fail with an error?") == "hybrid_rerank"
    assert rule("What is a node?") == "dense"
    assert random_route("any question", 42) == random_route("any question", 42)
    assert set(random_route(str(i), 42) for i in range(100)) == set(STRATEGIES)
    assert len(technical("kubectl --request-timeout=5", 8)) == 41


class FixtureBank:
    def transform(self, texts, vectors, mode):
        assert all(isinstance(t, str) for t in texts)
        return sparse.csr_matrix([[len(t)] for t in texts])


def test_regression_inference_no_ground_truth_and_serialization(tmp_path):
    model = Ridge(alpha=1, solver="lsqr").fit(
        np.array([[1], [4], [10]]), np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
    )
    router = Router(FixtureBank(), model, "fixture", "regression")
    before = router.predict(["a", "aaaa", "a" * 10])
    path = tmp_path / "router.joblib"
    joblib.dump(router, path)
    assert joblib.load(path).predict(["a", "aaaa", "a" * 10]) == before
    with pytest.raises(TypeError):
        router.predict([{"query_id": "forbidden", "ndcg": 1}])


def test_retrieval_regret_recovered_gap_and_all_zero_accuracy():
    queries = [row("a", "a", "g"), row("b", "b", "h")]
    records = {}
    for q, vals in zip(queries, ([1, 0, 0, 0.5], [0, 0, 0, 0]), strict=True):
        records[q["query_id"]] = {
            "strategies": {
                s: {
                    "metrics": {
                        "ndcg_at_5": v,
                        "recall_at_1": v,
                        "recall_at_5": v,
                        "recall_at_10": v,
                        "mrr_at_10": v,
                    }
                }
                for s, v in zip(STRATEGIES, vals, strict=True)
            }
        }
    r = summarize(queries, records, ["bm25", "dense"])
    assert r["ndcg_at_5"] == 0.5 and r["mean_regret"] == 0
    assert r["recovered_gap"] == 1
    assert r["tie_aware_denominator"] == 1 and r["all_zero"] == 1
    assert r["tie_aware_accuracy_nonzero"] == 1
    same = {
        q["query_id"]: {
            "strategies": {
                s: {"metrics": dict(records["b"]["strategies"][s]["metrics"])} for s in STRATEGIES
            }
        }
        for q in queries
    }
    assert summarize(queries, same, ["bm25", "dense"])["recovered_gap"] is None


def test_group_paired_comparison_and_holm():
    a, b = [1, 1, 0], [0, 0, 0]
    result = paired_test(a, b, ["g", "g", "h"])
    assert result["delta_ndcg5"] == pytest.approx(2 / 3)
    assert result["source_groups"] == 2
    assert result == paired_test(a, b, ["g", "g", "h"])
    assert result["ci"] == [0, 1]
    rows = holm({"a": {"unadjusted_sign_flip_p": 0.01}, "b": {"unadjusted_sign_flip_p": 0.04}})
    assert rows["a"]["holm_adjusted_p"] == 0.02
    assert rows["b"]["holm_adjusted_p"] == 0.04


def test_online_adapter_encodes_once_and_selects_before_retrieval():
    from types import SimpleNamespace

    from adaptive_rag.routing.inference import RoutedRetriever

    class Encoder:
        calls = 0

        def encode(self, texts):
            self.calls += 1
            return np.ones((len(texts), 1024))

    class QueryRouter:
        mode = "all"

        def predict(self, texts, vectors):
            assert texts == ["question"] and vectors.shape == (1, 1024)
            return ["dense"]

    encoder = Encoder()

    class Suite:
        dense = SimpleNamespace(encoder=encoder)

        def search(self, text, strategy, k):
            assert strategy == "dense"
            self.dense.encoder.encode([text])
            return ["fixture-hit"], {}

    adapter = RoutedRetriever(QueryRouter(), Suite())
    _, trace = adapter.search("question")
    assert encoder.calls == 1 and trace["embedding_reused"]
    assert adapter.suite.dense.encoder is encoder
    with pytest.raises(ValueError):
        adapter.search({"query_id": "forbidden"})


def test_tfidf_and_scaler_fit_train_only(monkeypatch):
    from adaptive_rag.routing import features

    class Tokenizer:
        def __call__(self, texts, **kwargs):
            return {"input_ids": [[0] * len(t.split()) for t in texts]}

    monkeypatch.setattr(features, "load_tokenizer", lambda: Tokenizer())
    bank = features.FeatureBank().fit(["trainonly configure node", "trainonly configure pod"])
    before = bank.word.vocabulary_.copy()
    bank.transform(["validationunseen"], None, "tfidf")
    assert bank.word.vocabulary_ == before and "validationunseen" not in before
    assert "trainonly" in before


class FixtureTokenizer:
    def __call__(self, texts, **kwargs):
        return {"input_ids": [[1] * (len(t.split()) + 2) for t in texts]}


def test_complete_training_and_prediction_workflow_on_synthetic_fixture(tmp_path, monkeypatch):
    """No scientific inputs/outputs: tiny fixture catches estimator/registry/export integration."""
    from pathlib import Path

    from threadpoolctl import threadpool_limits

    from adaptive_rag.annotation32.lan import atomic_json
    from adaptive_rag.data.io import read_json, text_hash, write_jsonl
    from adaptive_rag.routing import features, train

    monkeypatch.setattr(train, "ROOT", tmp_path)
    monkeypatch.setattr(features, "load_tokenizer", lambda: FixtureTokenizer())
    for name in (
        "plans",
        "models",
        "features",
        "predictions",
        "metrics",
        "datasets",
        "manifests",
        "features/query_embeddings",
        "datasets/retrieval_records",
    ):
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    configuration = read_json(Path("artifacts/stage4_1/plans/STAGE4_1_PLAN.json"))["configuration"]
    queries = {}
    for split, n in (("train", 64), ("validation", 8)):
        queries[split] = [
            {
                "query_id": f"fixture-{split}-{i}",
                "query_text": f"synthetic {split} class{chr(97 + i % 4)} word{chr(97 + i % 4)} {i}",
                "source_group": f"fixture-{split}-group{i // 2}",
                "source_component": f"fixture-{split}-group{i // 2}",
                "query_type": "synthetic_fixture",
                "split": split,
            }
            for i in range(n)
        ]
        write_jsonl(tmp_path / ("datasets/" + split + ".jsonl"), queries[split])
        for i, q in enumerate(queries[split]):
            text_key = text_hash(q["query_text"])
            vector = np.random.default_rng(i).normal(size=1024)
            np.save(tmp_path / ("features/query_embeddings/" + text_key + ".npy"), vector)
            atomic_json(
                tmp_path / ("features/query_embeddings/" + text_key + ".json"), {"seconds": 0.01}
            )
            strategies = {}
            for j, s in enumerate(STRATEGIES):
                score = 1.0 if i % 4 == j else 0.0
                strategies[s] = {
                    "metrics": {
                        m: score
                        for m in (
                            "ndcg_at_5",
                            "recall_at_1",
                            "recall_at_5",
                            "recall_at_10",
                            "mrr_at_10",
                        )
                    },
                    "stage3_latency_ms": float(j + 1),
                }
            atomic_json(
                tmp_path / ("datasets/retrieval_records/" + q["query_id"] + ".json"),
                {"origin": "stage3_verified", "synthetic_fixture": True, "strategies": strategies},
            )
    atomic_json(
        tmp_path / "plans/STAGE4_1_PLAN.json",
        {
            "hashes": {},
            "configuration": configuration,
            "memberships": {s: [q["query_id"] for q in rows] for s, rows in queries.items()},
        },
    )
    atomic_json(tmp_path / "manifests/dataset.json", {"hashes": {}, "synthetic_fixture": True})
    atomic_json(
        tmp_path / "manifests/retrieval_status.json",
        {"status": "completed", "synthetic_fixture": True},
    )
    with threadpool_limits(limits=2):
        train.run()
    result = read_json(tmp_path / "metrics.json")
    assert len(result["policies"]) == 32
    assert result["policies"]["ridge_all"]["queries"] == 8
    registry = read_json(tmp_path / "models/policy_registry.json")
    assert registry["ridge_all_epsilon_0.02"]["epsilon"] == 0.02
    assert registry["B3_fixed_hybrid_rerank"]["strategy"] == "hybrid_rerank"
    assert (tmp_path / "predictions/ridge_all_quality.jsonl").is_file()
    assert (tmp_path / "per_query_predictions.csv").is_file()


def test_identical_query_targets_can_make_oracle_unattainable():
    from adaptive_rag.routing.report import duplicate_target_diagnostic

    rows = []
    for winner in ("bm25", "dense"):
        rows.append(
            {
                "query_text": "identical question",
                "optimal_strategy_set": winner,
                "oracle_score": 1,
                **{s + "_ndcg5": int(s == winner) for s in STRATEGIES},
            }
        )
    result = duplicate_target_diagnostic(rows)
    assert result["groups_with_no_common_optimum"] == 1
    assert result["minimum_mean_regret_due_identical_inputs"] == 0.5
