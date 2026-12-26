"""Limited stage 2 runs: real BM25/neural smoke, explicit fixture smoke, no quality scoring."""

import platform
import subprocess
import time
import uuid
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import (
    file_hash,
    read_json,
    read_jsonl,
    text_hash,
    timestamp,
    write_json,
    write_jsonl,
)
from adaptive_rag.retrieval.adapters import (
    FixtureEncoder,
    FixtureReranker,
    TorchRuntime,
    TransformerEncoder,
    TransformerReranker,
)
from adaptive_rag.retrieval.cache import cached_index, dependencies, descriptor
from adaptive_rag.retrieval.core import BM25, STRATEGIES, Dense, RetrievalSuite
from adaptive_rag.retrieval.models import local_paths, manifest


def read_config(path: Path) -> dict:
    config = read_json(path)
    if config["profile"] not in {"bge_m3", "synthetic_test_doubles"}:
        raise ValueError("Unknown retrieval profile")
    if config["strategies"] != list(STRATEGIES) or config.get("quality_metrics") is not False:
        raise ValueError("Stage 2 requires four known strategies and no Oracle/quality scoring")
    for key in (
        "candidate_depth_per_backend",
        "rrf_constant",
        "rerank_candidate_depth",
        "saved_ranking_depth",
        "final_context_k",
        "timing_repetitions",
        "stage2_max_queries",
    ):
        if type(config[key]) is not int or config[key] < 1:
            raise ValueError(f"Invalid positive integer setting: {key}")
    if not (
        config["final_context_k"]
        <= config["saved_ranking_depth"]
        <= config["rerank_candidate_depth"]
        <= config["candidate_depth_per_backend"]
    ):
        raise ValueError("Depth settings do not preserve common candidate/output budgets")
    if (
        config["stage2_max_queries"] > 5
        or type(config["warmup_queries"]) is not int
        or config["warmup_queries"] < 0
    ):
        raise ValueError("Stage 2 is limited to five queries and valid warmup settings")
    if config["profile"] == "bge_m3":
        if config["allow_remote_code"] or not config["local_models_only"]:
            raise ValueError("Only verified local model files and no remote code are allowed")
        for key in ("embedding", "reranker"):
            if len(config[key]["revision"]) != 40 or config[key]["batch_size"] < 1:
                raise ValueError("Neural revision/batch settings are invalid")
            if not 1 <= config[key]["max_length"] <= 8192:
                raise ValueError("Pinned BGE input length must be within its supported limit")
        if (
            config["embedding"]["pooling"] != "cls"
            or config["embedding"]["normalize"] is not True
            or config["embedding"]["dimensions"] != 1024
            or config["reranker"]["scores"] != "raw_logit"
        ):
            raise ValueError(
                "Pinned BGE adapters require normalized 1024-d CLS and raw reranker logits"
            )
    return config


def load_inputs(dataset: Path, config: dict, limit: int) -> tuple[list[dict], list[dict], dict]:
    split = read_json(dataset / "split_manifest.json")
    if split.get("scope") != "development_only" or set(split["splits"]) - {"train", "validation"}:
        raise ValueError("Test access is prohibited; only declared development splits allowed")
    synthetic = config["profile"] == "synthetic_test_doubles"
    if split.get("synthetic") is not synthetic:
        raise ValueError("Synthetic test doubles and real scientific data must never be mixed")
    if not synthetic:
        if split.get("evaluation_mode") != "binary_pilot":
            raise ValueError("This real-data smoke expects the approved binary dev version")
        preparation = read_json(dataset / "preparation_manifest.json")
        for name, digest in preparation["output_sha256"].items():
            path = dataset / name
            if not path.resolve().is_relative_to(dataset.resolve()) or file_hash(path) != digest:
                raise ValueError("Dataset provenance path/checksum mismatch")
        source = dataset / "pilot/queries.jsonl"
    else:
        source = dataset / "queries.jsonl"
    if type(limit) is not int or not 1 <= limit <= config["stage2_max_queries"]:
        raise ValueError("Stage 2 query limit must be within the preregistered small smoke budget")
    chunks = sorted(read_jsonl(dataset / "chunks.jsonl"), key=lambda row: row["chunk_id"])
    if len({c["chunk_id"] for c in chunks}) != len(chunks) or not chunks:
        raise ValueError("Nonempty unique shared corpus required")
    for chunk in chunks:
        if text_hash(chunk["text"]) != chunk["text_hash"]:
            raise ValueError("Shared chunk text hash differs")
    # Strip answers, evidence and source IDs from the retrieval query interface.
    queries = [
        {key: row[key] for key in ("query_id", "query_text", "query_type")}
        for row in read_jsonl(source)
        if row["split"] == "train"
    ]
    if len({q["query_id"] for q in queries}) != len(queries):
        raise ValueError("Duplicate smoke query IDs")
    selected, categories = [], set()
    for query in sorted(queries, key=lambda row: row["query_id"]):
        if query["query_type"] not in categories and len(selected) < limit:
            selected.append(query)
            categories.add(query["query_type"])
    for query in sorted(queries, key=lambda row: row["query_id"]):
        if len(selected) == limit:
            break
        if query not in selected:
            selected.append(query)
    if len(selected) != limit:
        raise ValueError("Not enough allowed smoke queries")
    return (
        chunks,
        selected,
        {
            "synthetic": synthetic,
            "corpus_file_sha256": file_hash(dataset / "chunks.jsonl"),
            "query_file_sha256": file_hash(source),
            "query_selection": "first sorted query per type, then sorted fill",
        },
    )


def build_suite(
    chunks: list[dict], config: dict, strategies: list[str]
) -> tuple[RetrievalSuite, dict, object]:
    initialization_started = time.perf_counter()
    runtime = None
    encoder, reranker = None, None
    neural_needed = any(s != "bm25" for s in strategies)
    if config["profile"] == "synthetic_test_doubles":
        encoder, reranker = FixtureEncoder(), FixtureReranker()
    elif neural_needed:
        models = manifest(Path(config["model_manifest"]))
        needed = {config["embedding"]["id"]}
        if "hybrid_rerank" in strategies:
            needed.add(config["reranker"]["id"])
        for key in ("embedding", "reranker"):
            if config[key]["id"] in needed and not any(
                m["id"] == config[key]["id"] and m["revision"] == config[key]["revision"]
                for m in models["models"]
            ):
                raise ValueError("Retrieval model revision differs from reviewed download manifest")
        paths = local_paths(models, Path(config["model_directory"]), needed)
        runtime = TorchRuntime(config)
        encoder = TransformerEncoder(paths[config["embedding"]["id"]], config["embedding"], runtime)
        if "hybrid_rerank" in strategies:
            reranker = TransformerReranker(
                paths[config["reranker"]["id"]], config["reranker"], runtime
            )
    device, dtype = (runtime.device, runtime.dtype_name) if runtime else ("cpu", "float32")
    model_initialization_ms = (time.perf_counter() - initialization_started) * 1000
    description = descriptor(chunks, config, device, dtype)
    description["runtime_hardware"] = runtime.info if runtime else {"device": "cpu"}
    root = Path(config["index_directory"])
    started = time.perf_counter()
    bm25, reused_sparse, sparse_key = cached_index(
        root,
        "bm25",
        description,
        lambda: BM25(chunks, k1=config["bm25"]["k1"], b=config["bm25"]["b"]),
    )
    dense = None
    cache_info = {"bm25": {"reused": reused_sparse, "key": sparse_key}}
    if neural_needed:
        vectors, reused_dense, dense_key = cached_index(
            root, "dense", description, lambda: encoder.encode([c["text"] for c in chunks])
        )
        dense = Dense([c["chunk_id"] for c in chunks], vectors, encoder)
        cache_info["dense"] = {"reused": reused_dense, "key": dense_key}
    build_ms = (time.perf_counter() - started) * 1000
    return (
        RetrievalSuite(chunks, bm25, dense, reranker, config),
        {
            "cache": cache_info,
            "index_load_or_build_ms": build_ms,
            "model_initialization_ms": model_initialization_ms,
            "runtime": runtime.info if runtime else {"device": "cpu", "dtype": "float32"},
            "model_test_doubles": config["profile"] == "synthetic_test_doubles",
        },
        runtime,
    )


def run_retrieval(
    dataset: Path, config: dict, output: Path, strategies: list[str], limit: int = 5
) -> dict:
    if (
        not strategies
        or len(set(strategies)) != len(strategies)
        or set(strategies) - set(STRATEGIES)
    ):
        raise ValueError("Choose a nonempty unique subset of the four strategies")
    run_id = f"stage2-{time.time_ns()}-{uuid.uuid4().hex[:8]}"
    directory = output / run_id
    directory.mkdir(parents=True, exist_ok=False)
    git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    dirty = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=False
    )
    run = {
        "run_id": run_id,
        "stage": 2,
        "started_at": timestamp(),
        "status": "running",
        "config": config,
        "seed": config["seed"],
        "dependencies": dependencies(),
        "hardware": platform.platform(),
        "git_revision": git.stdout.strip() or None,
        "git_dirty": bool(dirty.stdout.strip()),
        "strategies": strategies,
        "quality_or_oracle_metrics_computed": False,
        "test_access": False,
    }
    rankings, timing, errors = [], [], []
    current_query, current_strategy = None, None
    try:
        chunks, queries, inputs = load_inputs(dataset, config, limit)
        suite, indexing, runtime = build_suite(chunks, config, strategies)
        synchronize = runtime.synchronize if runtime else lambda: None
        run.update(
            {
                "inputs": inputs,
                "indexing": indexing,
                "query_ids": [q["query_id"] for q in queries],
                "chunk_count": len(chunks),
                "models_loaded_before_timing": True,
            }
        )
        for strategy in strategies:
            current_strategy = strategy
            for i in range(config["warmup_queries"]):
                current_query = queries[i % len(queries)]["query_id"]
                suite.search(
                    queries[i % len(queries)]["query_text"], strategy, config["saved_ranking_depth"]
                )
                synchronize()
            for query in queries:
                current_query = query["query_id"]
                first = None
                for repetition in range(config["timing_repetitions"]):
                    synchronize()
                    start = time.perf_counter_ns()
                    hits, trace = suite.search(
                        query["query_text"], strategy, config["saved_ranking_depth"]
                    )
                    synchronize()
                    milliseconds = (time.perf_counter_ns() - start) / 1e6
                    items = [
                        {"chunk_id": h.chunk_id, "score": h.score, "rank": i}
                        for i, h in enumerate(hits, 1)
                    ]
                    if first is not None and [h["chunk_id"] for h in items] != [
                        h["chunk_id"] for h in first
                    ]:
                        raise ValueError("Repeated rankings changed under fixed timing conditions")
                    if first is None:
                        first = items
                    timing.append(
                        {
                            "run_id": run_id,
                            "query_id": query["query_id"],
                            "strategy_id": strategy,
                            "repetition": repetition,
                            "milliseconds": milliseconds,
                            "measurement": "online_pipeline",
                            "model_test_doubles": indexing["model_test_doubles"],
                        }
                    )
                rankings.append(
                    {
                        "run_id": run_id,
                        "query_id": query["query_id"],
                        "strategy_id": strategy,
                        "items": first,
                        "trace": trace,
                        "final_context_chunk_ids": [
                            h["chunk_id"] for h in first[: config["final_context_k"]]
                        ],
                    }
                )
        expected = {(q["query_id"], s) for q in queries for s in strategies}
        actual = {(r["query_id"], r["strategy_id"]) for r in rankings}
        if expected != actual or len(rankings) != len(expected):
            raise ValueError(
                "Incomplete query-by-strategy rankings; do not score or silently exclude"
            )
        run["latency_ms"] = {
            s: {
                "p50": float(
                    np.percentile([r["milliseconds"] for r in timing if r["strategy_id"] == s], 50)
                ),
                "p95": float(
                    np.percentile([r["milliseconds"] for r in timing if r["strategy_id"] == s], 95)
                ),
                "sample_count": sum(r["strategy_id"] == s for r in timing),
            }
            for s in strategies
        }
        run["truncation_diagnostics"] = {
            "embedding_input_calls_truncated": getattr(suite.dense.encoder, "truncated_inputs", 0)
            if suite.dense
            else 0,
            "reranker_pair_calls_truncated": getattr(suite.reranker, "truncated_pairs", 0),
        }
        run["status"] = "passed"
    except Exception as exc:
        errors.append(
            {
                "type": type(exc).__name__,
                "message": str(exc),
                "query_id": current_query,
                "strategy_id": current_strategy,
            }
        )
        run["status"] = "failed"
    finally:
        for name, rows in [("rankings", rankings), ("timings", timing), ("errors", errors)]:
            write_jsonl(directory / f"{name}.jsonl", rows)
        run.update(
            {
                "finished_at": timestamp(),
                "ranking_cells": len(rankings),
                "errors": errors,
                "output_sha256": {p.name: file_hash(p) for p in directory.iterdir() if p.is_file()},
            }
        )
        write_json(directory / "run_manifest.json", run)
    return {
        "status": run["status"],
        "run_directory": str(directory),
        "ranking_cells": len(rankings),
        "model_test_doubles": config["profile"] == "synthetic_test_doubles",
        "latency_ms": run.get("latency_ms"),
        "errors": errors,
    }
