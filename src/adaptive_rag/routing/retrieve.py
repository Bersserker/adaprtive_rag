"""Resumable missing-development retrieval and query-only BGE cache; no LLM."""

import os
import time
from pathlib import Path

import numpy as np

from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.evaluation.metrics import retrieval_metrics
from adaptive_rag.retrieval.run import build_suite
from adaptive_rag.routing.data import DATA, PRIOR, ROOT, STRATEGIES

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"


class CachedEncoder:
    """Offline cache only: embeddings are still charged in cost model, not online latency."""

    def __init__(self, encoder, root):
        self.encoder, self.root = encoder, root
        root.mkdir(parents=True, exist_ok=True)
        self.seconds = []

    def encode(self, texts):
        vectors = []
        for text in texts:
            stem = text_hash(text)
            p, meta = self.root / (stem + ".npy"), self.root / (stem + ".json")
            if p.exists() and meta.exists():
                m = read_json(meta)
                if file_hash(p) != m["sha256"]:
                    raise ValueError("Query embedding cache corrupt")
                value = np.load(p, allow_pickle=False)
            else:
                start = time.perf_counter()
                self.encoder.runtime.synchronize()
                value = self.encoder.encode([text])[0]
                self.encoder.runtime.synchronize()
                seconds = time.perf_counter() - start
                self.seconds.append(seconds)
                temp = p.with_suffix(".tmp")
                with temp.open("wb") as stream:
                    np.save(stream, value, allow_pickle=False)
                temp.replace(p)
                atomic_json(
                    meta,
                    {
                        "sha256": file_hash(p),
                        "query_text_sha256": stem,
                        "seconds": seconds,
                        "model": "BAAI/bge-m3",
                        "revision": self.encoder.config["revision"],
                        "created_at": timestamp(),
                    },
                )
            if value.shape != (1024,) or not np.isfinite(value).all():
                raise ValueError("Invalid cached query embedding")
            vectors.append(value)
        return np.stack(vectors)


class CachedSparse:
    def __init__(self, original):
        self.original, self.cache = original, {}
        self.ids = original.ids

    def search(self, text, k):
        key = (text, k)
        if key not in self.cache:
            self.cache[key] = self.original.search(text, k)
        return self.cache[key]


def validate_prior():
    plan = read_json(Path("docs/oracle/STAGE3_PLAN.json"))
    for name, digest in plan["sha256"].items():
        if file_hash(Path(name)) != digest:
            raise ValueError("Stage3 registered code/config changed: " + name)
    run = read_json(PRIOR / "run_manifest.json")
    for name, digest in run["output_sha256"].items():
        if file_hash(PRIOR / name) != digest:
            raise ValueError("Stage3 output mismatch")
    if run["inputs"]["corpus_sha256"] != file_hash(DATA / "chunks.jsonl"):
        raise ValueError("Corpus changed")
    return plan["retrieval_configuration"]


def run():
    config = validate_prior()
    queries = read_jsonl(ROOT / "datasets/train.jsonl") + read_jsonl(
        ROOT / "datasets/validation.jsonl"
    )
    qids = {r["query_id"] for r in queries}
    records = ROOT / "datasets/retrieval_records"
    records.mkdir(exist_ok=True)
    prior = {}
    for phase in ("selection", "pilot"):
        matrix = {
            (r["query_id"], r["strategy_id"]): r
            for r in read_jsonl(PRIOR / (phase + "_matrix.jsonl"))
        }
        for row in read_jsonl(PRIOR / (phase + "_rankings.jsonl")):
            if row["query_id"] in qids:
                prior[row["query_id"], row["strategy_id"]] = (
                    row,
                    matrix[row["query_id"], row["strategy_id"]],
                )
    anchors = {}
    for row in read_jsonl(DATA / "qrels.jsonl"):
        if row["query_id"] in qids:
            assert row["relevance"] == 1 and row["status"] == "source_anchor"
            anchors.setdefault(row["query_id"], {})[row["chunk_id"]] = 1
    assert set(anchors) == qids
    for q in queries:
        p = records / (q["query_id"] + ".json")
        if p.exists():
            continue
        if all((q["query_id"], s) in prior for s in STRATEGIES):
            atomic_json(
                p,
                {
                    "query_id": q["query_id"],
                    "origin": "stage3_verified",
                    "strategies": {
                        s: {
                            "ranking": prior[q["query_id"], s][0]["items"],
                            "metrics": {
                                k: v
                                for k, v in prior[q["query_id"], s][1].items()
                                if k
                                in (
                                    "ndcg_at_5",
                                    "recall_at_1",
                                    "recall_at_5",
                                    "recall_at_10",
                                    "mrr_at_10",
                                )
                            },
                            "stage3_latency_ms": prior[q["query_id"], s][1]["latency_mean_ms"],
                        }
                        for s in STRATEGIES
                    },
                },
            )
    pending = [q for q in queries if not (records / (q["query_id"] + ".json")).exists()]
    if pending:
        order = np.random.default_rng(42).permutation(len(pending))
        pending = [pending[i] for i in order]
    chunks = sorted(read_jsonl(DATA / "chunks.jsonl"), key=lambda r: r["chunk_id"])
    suite, indexing, runtime = build_suite(chunks, config, list(STRATEGIES))
    if runtime.device != "cuda" or runtime.dtype_name != "float16":
        raise ValueError("Stage4.1 requires the verified CUDA FP16 profile, no silent fallback")
    encoder = CachedEncoder(suite.dense.encoder, ROOT / "features/query_embeddings")
    suite.dense.encoder = encoder
    suite.bm25 = CachedSparse(suite.bm25)
    atomic_json(
        ROOT / "manifests/retrieval_execution.json",
        {
            "started_at": timestamp(),
            "indexing": indexing,
            "queries": len(queries),
            "pending_queries": len(pending),
            "plan_sha256": file_hash(ROOT / "plans/STAGE4_1_PLAN.json"),
            "retrieval_configuration": config,
            "query_cache": "offline-only; no online latency claim",
        },
    )
    # Benchmark membership is saved before new rankings; no selection on quality.
    benchmark = pending[:20]
    path = ROOT / "manifests/benchmark_membership.json"
    if not path.exists():
        atomic_json(path, {"seed": 42, "query_ids": [q["query_id"] for q in benchmark]})
    start = time.perf_counter()
    benchmark_times = []
    for i, q in enumerate(pending):
        query_start = time.perf_counter()
        values = {}
        for s in STRATEGIES:
            hits, trace = suite.search(q["query_text"], s, 10)
            ranking = [
                {"chunk_id": h.chunk_id, "score": h.score, "rank": j} for j, h in enumerate(hits, 1)
            ]
            if len(ranking) != 10 or len({h["chunk_id"] for h in ranking}) != 10:
                raise ValueError("Incomplete ranking")
            values[s] = {
                "ranking": ranking,
                "metrics": retrieval_metrics(
                    [h["chunk_id"] for h in ranking], anchors[q["query_id"]]
                ),
                "trace": trace,
            }
        # Verify cache equivalence on first two queries against the unchanged native encoder.
        if i < 2:
            suite.dense.encoder = encoder.encoder
            native, _ = suite.search(q["query_text"], "dense", 10)
            suite.dense.encoder = encoder
            assert [h.chunk_id for h in native] == [
                h["chunk_id"] for h in values["dense"]["ranking"]
            ]
        elapsed = time.perf_counter() - query_start
        atomic_json(
            records / (q["query_id"] + ".json"),
            {
                "query_id": q["query_id"],
                "origin": "stage4_1_missing",
                "strategies": values,
                "execution_seconds_shared_query_cache": elapsed,
                "created_at": timestamp(),
            },
        )
        benchmark_times.append(elapsed)
        if i == 19:
            atomic_json(
                ROOT / "manifests/benchmark.json",
                {
                    "queries": 20,
                    "mean_seconds": float(np.mean(benchmark_times)),
                    "median_seconds": float(np.median(benchmark_times)),
                    "remaining_queries": len(pending) - 20,
                    "estimated_remaining_seconds": float(
                        np.mean(benchmark_times) * (len(pending) - 20)
                    ),
                    "gate": "passed_complete_finite_rankings_and_cache_equivalence",
                    "continuation": "automatic_user_authorized",
                    "online_latency": False,
                },
            )
        if i % 10 == 0 or i == len(pending) - 1:
            atomic_json(
                ROOT / "manifests/retrieval_status.json",
                {
                    "status": "retrieving",
                    "new_completed": i + 1,
                    "new_total": len(pending),
                    "elapsed_seconds": time.perf_counter() - start,
                    "updated_at": timestamp(),
                },
            )
            print(f"missing retrieval {i + 1}/{len(pending)}", flush=True)
        # Sparse cache is per query, avoiding unnecessary memory growth.
        suite.bm25.cache.clear()
    # Existing rankings do not supply feature embeddings; obtain only missing text embeddings.
    for i, q in enumerate(queries):
        encoder.encode([q["query_text"]])
        if i % 100 == 0:
            atomic_json(
                ROOT / "manifests/retrieval_status.json",
                {
                    "status": "query_embeddings",
                    "completed": i,
                    "total": len(queries),
                    "updated_at": timestamp(),
                },
            )
    atomic_json(
        ROOT / "manifests/retrieval_status.json",
        {
            "status": "completed",
            "queries": len(queries),
            "new_rankings_queries": len(pending),
            "reused_rankings_queries": len(queries) - len(pending),
            "elapsed_seconds": time.perf_counter() - start,
            "updated_at": timestamp(),
        },
    )
    print("Retrieval and query embeddings complete", flush=True)


if __name__ == "__main__":
    run()
