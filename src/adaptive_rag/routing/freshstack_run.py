"""Resumable frozen-pool GPU retrieval and zero-shot routes; never loads qrels."""

import argparse
import fcntl
import gc
import os
import time
from pathlib import Path

import joblib
import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.retrieval.adapters import TorchRuntime, TransformerEncoder, TransformerReranker
from adaptive_rag.retrieval.cache import cached_index, descriptor
from adaptive_rag.retrieval.core import BM25, Dense, RetrievalSuite
from adaptive_rag.retrieval.models import local_paths, manifest
from adaptive_rag.routing.freshstack_data import ROOT, STRATEGIES, check_prior, save
from adaptive_rag.routing.policies import random_route, rule
from adaptive_rag.routing.retrieve import CachedEncoder, CachedSparse

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"


def checkpoint_name(qid):
    return text_hash(qid)


class CorpusEncoder:
    def __init__(self, encoder, chunks, config):
        self.encoder, self.chunks, self.config = encoder, chunks, config

    def encode(self, texts):
        assert texts == [c["text"] for c in self.chunks]
        folder = ROOT / "embeddings/corpus"
        folder.mkdir(parents=True, exist_ok=True)
        size = 64
        values = []
        start = time.perf_counter()
        new = 0
        for i in range(0, len(texts), size):
            end = min(i + size, len(texts))
            p = folder / f"{i:06d}.npy"
            m = p.with_suffix(".json")
            key = text_hash("".join(text_hash(t) for t in texts[i:end]))
            if p.exists() and m.exists():
                meta = read_json(m)
                assert meta["input_sha256"] == key and meta["payload_sha256"] == file_hash(p)
                assert meta["embedding_configuration"] == self.config
                vectors = np.load(p, allow_pickle=False)
            else:
                before = self.encoder.truncated_inputs
                beg = time.perf_counter()
                self.encoder.runtime.synchronize()
                vectors = self.encoder.encode(texts[i:end])
                self.encoder.runtime.synchronize()
                temp = p.with_suffix(".part")
                with temp.open("wb") as f:
                    np.save(f, vectors, allow_pickle=False)
                temp.replace(p)
                save(
                    m,
                    {
                        "input_sha256": key,
                        "payload_sha256": file_hash(p),
                        "embedding_configuration": self.config,
                        "start": i,
                        "end": end,
                        "seconds": time.perf_counter() - beg,
                        "truncated_inputs": self.encoder.truncated_inputs - before,
                    },
                )
                new += len(vectors)
            assert vectors.shape == (end - i, 1024) and np.isfinite(vectors).all()
            assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
            values.append(vectors)
            elapsed = time.perf_counter() - start
            status = {
                "stage": "4.2B",
                "phase": "corpus_embeddings",
                "completed": end,
                "total": len(texts),
                "new_this_process": new,
                "elapsed_seconds": elapsed,
                "eta_seconds": (len(texts) - end) * elapsed / new if new else None,
                "updated_at": timestamp(),
            }
            save(ROOT / "status.json", status)
            print(
                "corpus",
                end,
                "/",
                len(texts),
                "elapsed",
                round(elapsed, 1),
                "ETA",
                round(status["eta_seconds"] or 0, 1),
                flush=True,
            )
        return np.concatenate(values)


class ReadOnlyQueryEncoder:
    def encode(self, texts):
        values = []
        for text in texts:
            p = ROOT / "embeddings/queries" / (text_hash(text) + ".npy")
            meta = read_json(p.with_suffix(".json"))
            assert file_hash(p) == meta["sha256"] and meta["query_text_sha256"] == text_hash(text)
            values.append(np.load(p, allow_pickle=False))
        return np.stack(values)


def load_policies(plan):
    root = Path("artifacts/stage4_1")
    registry = read_json(root / "models/policy_registry.json")
    policies = {}
    for name in plan["policies"]:
        entry = registry[name]
        if entry["kind"] == "learned":
            model = joblib.load(root / entry["model"])
            assert entry["epsilon"] is None
            policies[name] = (entry, model)
        else:
            policies[name] = (entry, None)
    return policies


def route_queries(queries, plan, runtime):
    policies = load_policies(plan)
    encoder = ReadOnlyQueryEncoder()
    model_file = Path("artifacts/stage4_1/models/ridge_all.joblib")
    assert file_hash(model_file) == plan["router_sha256"]
    for q in queries:
        p = ROOT / "routes" / (checkpoint_name(q["query_id"]) + ".json")
        if p.exists():
            data = read_json(p)
            assert (
                data["query_text_sha256"] == text_hash(q["query_text"])
                and data["router_sha256"] == plan["router_sha256"]
            )
            continue
        vector = encoder.encode([q["query_text"]])
        choices = {}
        durations = {}
        start = time.perf_counter()
        for name, (entry, model) in policies.items():
            beg = time.perf_counter()
            kind = entry["kind"]
            if kind == "learned":
                choice = model.predict([q["query_text"]], vector)[0]
            elif kind == "constant":
                choice = entry["strategy"]
            elif kind == "random":
                choice = random_route(q["query_text"], entry["seed"])
            elif kind == "rule":
                choice = rule(q["query_text"])
            else:
                raise ValueError("Unknown frozen policy")
            durations[name] = (time.perf_counter() - beg) * 1000
            choices[name] = choice
        parent = policies["ridge_all"][1]
        features = parent.bank.transform([q["query_text"]], vector, parent.mode)
        quality = np.clip(parent.model.predict(features)[0], 0, 1)
        assert (
            features.shape[1] == parent.model.n_features_in_
            and choices["ridge_all"] == STRATEGIES[int(np.argmax(quality))]
        )
        save(
            p,
            {
                "query_id": q["query_id"],
                "query_text_sha256": text_hash(q["query_text"]),
                "router_sha256": plan["router_sha256"],
                "predicted_quality": dict(zip(STRATEGIES, quality.tolist(), strict=True)),
                "choices": choices,
                "feature_inference_ms": durations,
                "all_policies_wall_seconds": time.perf_counter() - start,
                "feature_dimension": features.shape[1],
                "query_bge_cached": True,
                "actual_quality_not_loaded": True,
            },
        )
    assert file_hash(model_file) == plan["router_sha256"]


def run():
    check_prior()
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    config = plan["retrieval_configuration"]
    inputs = read_json(ROOT / "dataset_manifest.json")
    for p, sha in inputs["files_sha256"].items():
        assert file_hash(ROOT / p) == sha, p
    queries = read_jsonl(ROOT / "data/inference_queries.jsonl")
    assert all(set(q) == {"query_id", "query_text"} for q in queries)
    chunks = sorted(read_jsonl(ROOT / "data/chunks.jsonl"), key=lambda c: c["chunk_id"])
    save(
        ROOT / "manifests/worker_inputs.json",
        {
            "created_at": timestamp(),
            "plan_sha256": file_hash(ROOT / "plans/EXPERIMENT_PLAN.json"),
            "dataset_manifest_sha256": file_hash(ROOT / "dataset_manifest.json"),
            "code_sha256": {
                str(p): file_hash(p)
                for p in Path("src/adaptive_rag/routing").glob("freshstack*.py")
            },
            "router_sha256": plan["router_sha256"],
            "disclosure": "Evaluation/report implementation may be added later; protocol fixed before scoring.",
        },
    )
    save(ROOT / "status.json", {"phase": "initializing", "updated_at": timestamp()})
    runtime = TorchRuntime(config)
    modelinfo = manifest(Path(config["model_manifest"]))
    paths = local_paths(
        modelinfo,
        Path(config["model_directory"]),
        {config["embedding"]["id"], config["reranker"]["id"]},
    )
    started = time.perf_counter()
    encoder = TransformerEncoder(paths[config["embedding"]["id"]], config["embedding"], runtime)
    description = descriptor(chunks, config, runtime.device, runtime.dtype_name)
    begin = time.perf_counter()
    sparse, reused_sparse, sparse_key = cached_index(
        Path(config["index_directory"]),
        "bm25",
        description,
        lambda: BM25(chunks, **{k: config["bm25"][k] for k in ["k1", "b"]}),
    )
    corpus_encoder = CorpusEncoder(encoder, chunks, config["embedding"])
    vectors, reused_dense, dense_key = cached_index(
        Path(config["index_directory"]),
        "dense",
        description,
        lambda: corpus_encoder.encode([c["text"] for c in chunks]),
    )
    index_seconds = time.perf_counter() - begin
    queryencoder = CachedEncoder(encoder, ROOT / "embeddings/queries")
    for i, q in enumerate(queries):
        vector = queryencoder.encode([q["query_text"]])
        assert vector.shape == (1, 1024)
        save(
            ROOT / "status.json",
            {
                "phase": "query_embeddings",
                "completed": i + 1,
                "total": len(queries),
                "updated_at": timestamp(),
            },
        )
    # Sequential loading only changes resource use: frozen corpus/query vectors already exist.
    encoder.model.to("cpu")
    del encoder, queryencoder
    gc.collect()
    if runtime.device == "cuda":
        runtime.torch.cuda.empty_cache()
    dense = Dense([c["chunk_id"] for c in chunks], vectors, ReadOnlyQueryEncoder())
    reranker = TransformerReranker(paths[config["reranker"]["id"]], config["reranker"], runtime)
    suite = RetrievalSuite(chunks, CachedSparse(sparse), dense, reranker, config)
    save(
        ROOT / "manifests/execution.json",
        {
            "started_at": timestamp(),
            "runtime": runtime.info,
            "index_seconds": index_seconds,
            "initialization_and_index_seconds": time.perf_counter() - started,
            "bm25_cache": {"reused": reused_sparse, "key": sparse_key},
            "dense_cache": {"reused": reused_dense, "key": dense_key},
            "batch_size": 1,
            "cache_regime": "offline corpus/query embeddings and per-query BM25 reused; no online latency claim",
            "model_loading": "encoder then CPU offload, reranker on execution device",
            "original_saved_depth": 10,
            "auxiliary_archival_depth": 50,
            "indexing_truncations": sum(
                read_json(p)["truncated_inputs"]
                for p in (ROOT / "embeddings/corpus").glob("*.json")
            ),
        },
    )
    route_queries(queries, plan, runtime)
    config_sha = text_hash(__import__("json").dumps(config, sort_keys=True))
    runstart = time.perf_counter()
    new = 0
    for i, q in enumerate(queries):
        for strategy in STRATEGIES:
            path = ROOT / "rankings" / (checkpoint_name(q["query_id"]) + "-" + strategy + ".json")
            if path.exists():
                old = read_json(path)
                if old["status"] == "success":
                    assert (
                        old["query_text_sha256"] == text_hash(q["query_text"])
                        and old["config_sha256"] == config_sha
                    )
                    continue
            attempts = []
            for attempt in range(3):
                try:
                    before = reranker.truncated_pairs
                    runtime.synchronize()
                    beg = time.perf_counter()
                    hits, trace = suite.search(q["query_text"], strategy, 50)
                    runtime.synchronize()
                    seconds = time.perf_counter() - beg
                    items = [
                        {"corpus_id": h.chunk_id, "rank": j, "score": h.score}
                        for j, h in enumerate(hits, 1)
                    ]
                    assert (
                        len(items) == 50
                        and len({r["corpus_id"] for r in items}) == 50
                        and all(np.isfinite(r["score"]) for r in items)
                    )
                    save(
                        path,
                        {
                            "query_id": q["query_id"],
                            "strategy_id": strategy,
                            "status": "success",
                            "query_text_sha256": text_hash(q["query_text"]),
                            "config_sha256": config_sha,
                            "items": items,
                            "timing_seconds": seconds,
                            "trace": trace,
                            "reranker_truncated_pairs": reranker.truncated_pairs - before,
                            "runtime": runtime.info,
                            "attempts": attempts,
                            "completed_at": timestamp(),
                        },
                    )
                    new += 1
                    break
                except Exception as exc:
                    attempts.append(
                        {"attempt": attempt + 1, "type": type(exc).__name__, "error": str(exc)}
                    )
                    save(
                        ROOT
                        / "logs"
                        / (checkpoint_name(q["query_id"]) + "-" + strategy + "-errors.json"),
                        attempts,
                    )
                    if attempt == 2:
                        save(
                            path,
                            {
                                "query_id": q["query_id"],
                                "strategy_id": strategy,
                                "status": "failed",
                                "attempts": attempts,
                            },
                        )
                        raise
                    if runtime.device == "cuda":
                        runtime.torch.cuda.empty_cache()
        suite.bm25.cache.clear()
        status = {
            "phase": "retrieval",
            "completed_queries": i + 1,
            "total_queries": len(queries),
            "new_cells_this_process": new,
            "elapsed_seconds": time.perf_counter() - runstart,
            "updated_at": timestamp(),
        }
        save(ROOT / "status.json", status)
        print("retrieval", i + 1, "/", len(queries), flush=True)
    paths = list((ROOT / "rankings").glob("*.json"))
    assert len(paths) == len(queries) * 4 and all(
        read_json(p)["status"] == "success" for p in paths
    )
    save(
        ROOT / "manifests/worker_completion.json",
        {
            "completed_at": timestamp(),
            "queries": len(queries),
            "successful_cells": len(paths),
            "retrieval_wall_seconds_this_process": time.perf_counter() - runstart,
            "model_sha256_unchanged": file_hash(Path("artifacts/stage4_1/models/ridge_all.joblib"))
            == plan["router_sha256"],
        },
    )
    save(
        ROOT / "status.json",
        {
            "phase": "retrieval_and_routes_completed",
            "queries": len(queries),
            "successful_cells": len(paths),
            "updated_at": timestamp(),
        },
    )
    print("FRESHSTACK RETRIEVAL COMPLETE", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    with (ROOT / "worker.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run()
