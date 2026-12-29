"""Independent FreshStack data, scalar metric, frozen model and ranking verification."""

import argparse
import csv
import hashlib
import math
from collections import Counter, defaultdict
from pathlib import Path

import joblib
import numpy as np
import pyarrow.parquet as pq
from PIL import Image

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.routing.freshstack_data import ROOT, STRATEGIES, check_prior, save
from adaptive_rag.routing.freshstack_run import ReadOnlyQueryEncoder, checkpoint_name


def close(a, b):
    if not math.isclose(a, b, abs_tol=1e-10, rel_tol=1e-10):
        raise AssertionError((a, b))


def verify_data():
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    manifest = read_json(ROOT / "dataset_manifest.json")
    for p, sha in manifest["files_sha256"].items():
        assert file_hash(ROOT / p) == sha, p
    originals = pq.read_table(ROOT / "raw/corpus.parquet").to_pylist()
    canonical = {str(r["_id"]): r["text"] for r in originals}
    chunks = read_jsonl(ROOT / "data/chunks.jsonl")
    assert {r["chunk_id"]: r["text"] for r in chunks} == canonical
    queries = pq.read_table(ROOT / "raw/queries.parquet").to_pylist()
    qids = [str(q["query_id"]) for q in queries]
    inference = read_jsonl(ROOT / "data/inference_queries.jsonl")
    assert len(qids) == len(set(qids))
    assert inference == [
        {"query_id": str(q["query_id"]), "query_text": q["query_title"] + " " + q["query_text"]}
        for q in queries
    ]
    native = read_jsonl(ROOT / "data/native_nugget_qrels.jsonl")
    derived = read_jsonl(ROOT / "data/binary_query_qrels.jsonl")
    native_index = {(r["query_id"], r["nugget_id"], r["corpus_id"]): r["relevance"] for r in native}
    assert len(native) == len(native_index)
    binary = defaultdict(dict)
    for row in derived:
        assert row["corpus_id"] in canonical and row["query_id"] in qids
        assert row["corpus_id"] not in binary[row["query_id"]]
        binary[row["query_id"]][row["corpus_id"]] = row["relevance"]
    positive = {}
    checks = 0
    for q in queries:
        qid = str(q["query_id"])
        labels = defaultdict(list)
        for n in q["nuggets"]:
            assert not set(n["relevant_corpus_ids"]) & set(n["non_relevant_corpus_ids"])
            for rel, name in [(1, "relevant_corpus_ids"), (0, "non_relevant_corpus_ids")]:
                for cid in set(n[name]):
                    assert cid in canonical and native_index[qid, str(n["_id"]), cid] == rel
                    labels[cid].append(rel)
                    checks += 1
        expected = {
            cid: 1 if 1 in rels else 0 if len(rels) == len(q["nuggets"]) else None
            for cid, rels in labels.items()
        }
        assert expected == binary[qid]
        positive[qid] = {cid for cid, rel in expected.items() if rel == 1}
    assert read_json(ROOT / "data/cohort.json")["positive_idcg_query_ids"] == [
        qid for qid in qids if positive[qid]
    ]
    original = read_json(Path("artifacts/stage4_1/plans/STAGE4_1_PLAN.json"))[
        "retrieval_configuration"
    ]
    for k, value in original.items():
        if k != "index_directory":
            assert plan["retrieval_configuration"][k] == value, k
    assert plan["auxiliary_ranking_archive_depth"] == 50 and original["saved_ranking_depth"] == 10
    return positive, binary, checks


def verify():
    check_prior()
    official = read_json(ROOT / "manifests/official_source_manifest.json")
    for source, expected in official["files"].items():
        path = ROOT / "official" / source.split("/")[-1]
        payload = path.read_bytes()
        assert len(payload) == expected["bytes"] and file_hash(path) == expected["sha256"]
        git_blob = b"blob " + str(len(payload)).encode("ascii") + b"\0" + payload
        assert hashlib.sha1(git_blob).hexdigest() == expected["git_blob"], source
    positive, binary, checks = verify_data()
    native_checks = checks
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    pre = read_json(ROOT / "manifests/pre_score_protocol.json")
    assert pre["json_plan_sha256"] == file_hash(ROOT / "plans/EXPERIMENT_PLAN.json") and pre[
        "protocol_sha256"
    ] == file_hash(ROOT / "plans/EXPERIMENT_PROTOCOL.md")
    cohort = read_json(ROOT / "data/cohort.json")["positive_idcg_query_ids"]
    cohort_set = set(cohort)
    corpus_ids = {r["chunk_id"] for r in read_jsonl(ROOT / "data/chunks.jsonl")}
    with (ROOT / "per_query_strategy_scores.csv").open(newline="", encoding="utf-8") as f:
        metric_rows = list(csv.DictReader(f))
    assert len(metric_rows) == len(cohort) * 4
    metrics = {(r["query_id"], r["strategy_id"]): r for r in metric_rows}
    assert len(metrics) == len(metric_rows)
    scores = {}
    ranking_sets = {}
    query_texts = {
        r["query_id"]: r["query_text"] for r in read_jsonl(ROOT / "data/inference_queries.jsonl")
    }
    for text in query_texts.values():
        stem = text_hash(text)
        path = ROOT / "embeddings/queries" / (stem + ".npy")
        metadata = read_json(path.with_suffix(".json"))
        assert metadata["query_text_sha256"] == stem and metadata["sha256"] == file_hash(path)
        assert metadata["model"] == plan["retrieval_configuration"]["embedding"]["id"]
        assert metadata["revision"] == plan["retrieval_configuration"]["embedding"]["revision"]
        vector = np.load(path, allow_pickle=False)
        assert vector.shape == (1024,) and np.isfinite(vector).all()
        assert abs(float(np.linalg.norm(vector)) - 1.0) < 1e-4
    for path in (ROOT / "rankings").glob("*.json"):
        r = read_json(path)
        qid = r["query_id"]
        strategy = r["strategy_id"]
        items = r["items"]
        assert r["status"] == "success" and len(items) == 50
        assert [x["rank"] for x in items] == list(range(1, 51))
        assert len({x["corpus_id"] for x in items}) == 50 and all(
            x["corpus_id"] in corpus_ids and math.isfinite(x["score"]) for x in items
        )
        assert items == sorted(items, key=lambda h: (-h["score"], h["corpus_id"]))
        assert r["query_text_sha256"] == text_hash(query_texts[qid])
        if qid not in cohort_set:
            continue
        retrieved = [x["corpus_id"] for x in items]
        ranking_sets[qid, strategy] = set(retrieved)
        known = positive[qid]
        dcg = sum((cid in known) / math.log2(i + 2) for i, cid in enumerate(retrieved[:5]))
        idcg = sum(1 / math.log2(i + 2) for i in range(min(5, len(known))))
        point = dcg / idcg
        close(point, float(metrics[qid, strategy]["ndcg5"]))
        scores[qid, strategy] = point
        checks += 1
        for k in [1, 3, 5, 10, 50]:
            close(
                sum(cid in known for cid in retrieved[:k]) / len(known),
                float(metrics[qid, strategy]["recall" + str(k)]),
            )
            checks += 1
        hit = next((i for i, cid in enumerate(retrieved[:5], 1) if cid in known), None)
        close(1 / hit if hit else 0, float(metrics[qid, strategy]["mrr5"]))
        close(float(hit is not None), float(metrics[qid, strategy]["success5"]))
        checks += 2
        for k in [5, 10, 20, 50]:
            close(
                sum(binary[qid].get(cid) is None for cid in retrieved[:k]) / k,
                float(metrics[qid, strategy]["unknown_fraction" + str(k)]),
            )
            checks += 1
    assert len(list((ROOT / "rankings").glob("*.json"))) == len(query_texts) * 4
    assert all(
        ranking_sets[qid, "hybrid_rrf"] == ranking_sets[qid, "hybrid_rerank"] for qid in cohort
    )
    decisions = read_json(ROOT / "decisions.json")
    assert [r["query_id"] for r in decisions] == cohort
    result = read_json(ROOT / "metrics.json")
    with (ROOT / "prediction_component_contributions.csv").open(newline="", encoding="utf-8") as f:
        components = list(csv.DictReader(f))
    assert len(components) == len(cohort) * 4
    indexed_decisions = {r["query_id"]: r for r in decisions}
    assert len({(r["query_id"], r["strategy"]) for r in components}) == len(components)
    for r in components:
        expected = indexed_decisions[r["query_id"]]["raw_predicted_" + r["strategy"]]
        close(float(r["raw_prediction"]), expected)
        close(
            sum(
                float(r[k])
                for k in ["intercept", "word_tfidf", "char_tfidf", "technical", "embedding"]
            ),
            expected,
        )
        checks += 1
    raw_values = [r["raw_predicted_" + s] for r in decisions for s in STRATEGIES]
    diagnostic_summary = result["prediction_diagnostics"]
    close(min(raw_values), diagnostic_summary["raw_min"])
    close(max(raw_values), diagnostic_summary["raw_max"])
    assert sum(v < 0 for v in raw_values) == diagnostic_summary["raw_below_zero"]
    assert sum(v > 1 for v in raw_values) == diagnostic_summary["raw_above_one"]
    deltas = []
    gaps = []
    regrets = []
    actions = Counter()
    for row in decisions:
        qid = row["query_id"]
        source = read_json(ROOT / "routes" / (checkpoint_name(qid) + ".json"))
        qhat = source["predicted_quality"]
        for s in STRATEGIES:
            close(min(1.0, max(0.0, row["raw_predicted_" + s])), qhat[s])
        choice = STRATEGIES[int(np.argmax([qhat[s] for s in STRATEGIES]))]
        assert choice == row["selected_strategy"] == source["choices"]["ridge_all"]
        actual = {s: scores[qid, s] for s in STRATEGIES}
        o = max(actual.values())
        fixed = actual["hybrid_rerank"]
        selected = actual[choice]
        close(row["gap"], o - fixed)
        close(row["regret"], o - selected)
        close(row["delta"], selected - fixed)
        close(row["regret"], row["gap"] - row["delta"])
        checks += 4
        assert row["optimal_set"] == [s for s in STRATEGIES if o - actual[s] <= 1e-12]
        assert row["missed_opportunity"] == (o - fixed > 1e-12 and o - selected > 1e-12)
        action = (
            "no_switch"
            if choice == "hybrid_rerank"
            else "beneficial_switch"
            if selected - fixed > 1e-12
            else "harmful_switch"
            if selected - fixed < -1e-12
            else "neutral_switch"
        )
        assert row["switch_class"] == action
        actions[action] += 1
        deltas.append(selected - fixed)
        gaps.append(o - fixed)
        regrets.append(o - selected)
        for s in STRATEGIES:
            assert o >= actual[s] - 1e-12
    close(np.mean(deltas), result["primary"]["delta"])
    close(np.mean(gaps), result["primary"]["gap"])
    close(np.mean(regrets), result["primary"]["regret"])
    for key, n in actions.items():
        assert result["primary"]["switches"][key] == n
    close(result["primary"]["gross_gain_sum"] - result["primary"]["harmful_loss_sum"], sum(deltas))
    for policy, r in result["policies"].items():
        points = [
            scores[
                qid,
                read_json(ROOT / "routes" / (checkpoint_name(qid) + ".json"))["choices"][policy],
            ]
            for qid in cohort
        ]
        close(np.mean(points), r["ndcg5"])
        assert r["oracle"] >= r["ndcg5"] - 1e-12
        checks += 1
    model = joblib.load("artifacts/stage4_1/models/ridge_all.joblib")
    assert file_hash(Path("artifacts/stage4_1/models/ridge_all.joblib")) == plan["router_sha256"]
    names = np.load(
        "artifacts/stage4_1/features/ridge_quality_coefficients.npz", allow_pickle=False
    )["feature_names"]
    assert list(names) == model.bank.names("all")
    for qid in cohort[:2]:
        vectors = ReadOnlyQueryEncoder().encode([query_texts[qid]])
        assert vectors.shape == (1, 1024)
        raw_prediction = model.model.predict(
            model.bank.transform([query_texts[qid]], vectors, model.mode)
        )[0]
        actual = np.clip(raw_prediction, 0, 1)
        diagnostic = next(row for row in decisions if row["query_id"] == qid)
        assert np.allclose(
            raw_prediction, [diagnostic["raw_predicted_" + s] for s in STRATEGIES], atol=1e-10
        )
        stored = read_json(ROOT / "routes" / (checkpoint_name(qid) + ".json"))["predicted_quality"]
        assert np.allclose(actual, [stored[s] for s in STRATEGIES], atol=1e-12)
    boot = read_json(ROOT / "manifests/bootstrap_groups.json")
    arrays = np.load(ROOT / "bootstrap_results.npz", allow_pickle=False)
    assert arrays["draws"].shape == (2000, len(boot["positions"]))
    for key, values in [("oracle_gap", gaps), ("ridge_vs_fixed", deltas)]:
        replay = []
        for draw in arrays["draws"]:
            picked = [values[i] for j in draw for i in boot["positions"][j]]
            replay.append(sum(picked) / len(picked))
        assert np.allclose(replay, arrays[key], atol=1e-12)
        assert np.allclose(
            np.quantile(replay, [0.025, 0.975]), result["bootstrap"][key]["ci"], atol=1e-12
        )
        checks += 2000
    for fig in read_json(ROOT / "manifests/figures.json"):
        p = ROOT / fig["path"]
        assert file_hash(p) == fig["sha256"]
        if p.suffix == ".png":
            with Image.open(p) as im:
                assert all(abs(d - 300) < 0.1 for d in im.info["dpi"])
    for name, sha in read_json(ROOT / "manifests/reports.json").items():
        assert file_hash(ROOT / "reports" / name) == sha
    parity = read_json(ROOT / "manifests/official_metric_parity.json")
    assert all(r["matches_per_query_aggregation"] for r in parity.values())
    save(
        ROOT / "verification.json",
        {
            "status": "passed",
            "verified_at": timestamp(),
            "cohort": len(cohort),
            "retrieval_cells": len(metrics),
            "native_judgments_verified": native_checks,
            "scalar_checks": checks,
            "protected_files": len(read_json(ROOT / "plans/preservation.json")),
            "model_sha256_unchanged": True,
            "feature_order_preserved": True,
            "official_native_metric_parity": True,
            "rerank_preserves_rrf_top50_candidate_set": True,
            "official_source_blobs_verified": len(official["files"]),
            "query_embedding_provenance_verified": len(query_texts),
            "bootstrap_replay": True,
            "no_new_router_training": True,
            "hold_preserved": True,
        },
    )
    print("Independent FreshStack verification passed", checks, "checks")


def rank_replay():
    from adaptive_rag.retrieval.adapters import TorchRuntime, TransformerReranker
    from adaptive_rag.retrieval.core import BM25, Dense, RetrievalSuite
    from adaptive_rag.retrieval.models import local_paths, manifest
    from adaptive_rag.routing.freshstack_run import ReadOnlyQueryEncoder

    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    cfg = plan["retrieval_configuration"]
    execution = read_json(ROOT / "manifests/execution.json")
    runtime = TorchRuntime(cfg)
    data = manifest(Path(cfg["model_manifest"]))
    paths = local_paths(data, Path(cfg["model_directory"]), {cfg["reranker"]["id"]})
    chunks = sorted(read_jsonl(ROOT / "data/chunks.jsonl"), key=lambda c: c["chunk_id"])
    sparse = BM25.from_state(
        read_json(Path(cfg["index_directory"]) / execution["bm25_cache"]["key"] / "index.json")
    )
    vectors = np.load(
        Path(cfg["index_directory"]) / execution["dense_cache"]["key"] / "embeddings.npy",
        allow_pickle=False,
    )
    suite = RetrievalSuite(
        chunks,
        sparse,
        Dense([c["chunk_id"] for c in chunks], vectors, ReadOnlyQueryEncoder()),
        TransformerReranker(paths[cfg["reranker"]["id"]], cfg["reranker"], runtime),
        cfg,
    )
    queries = read_jsonl(ROOT / "data/inference_queries.jsonl")[:2]
    save(
        ROOT / "manifests/rank_replay_membership.json",
        {
            "selection": "first2 original query order; not outcome based",
            "query_ids": [q["query_id"] for q in queries],
        },
    )
    checked = 0
    for q in queries:
        for s in STRATEGIES:
            hits, _ = suite.search(q["query_text"], s, 50)
            old = read_json(
                ROOT / "rankings" / (checkpoint_name(q["query_id"]) + "-" + s + ".json")
            )["items"]
            assert [h.chunk_id for h in hits] == [r["corpus_id"] for r in old]
            assert np.allclose(
                [h.score for h in hits], [r["score"] for r in old], atol=1e-7, rtol=1e-7
            )
            checked += 1
    save(
        ROOT / "manifests/rank_replay.json",
        {
            "status": "passed",
            "queries": 2,
            "cells": checked,
            "rankings_identical": True,
            "additional_reranker_scorer_calls": 2,
            "additional_reranker_forward_pairs": 100,
            "additional_embedding_forward_calls": 0,
            "runtime": runtime.info,
        },
    )
    print("Real saved-rankings replay passed for", checked, "cells")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rank-replay", action="store_true")
    args = parser.parse_args()
    rank_replay() if args.rank_replay else verify()
