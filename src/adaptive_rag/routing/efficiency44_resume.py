"""User-approved compatibility-logging continuation; frozen initial worker retained."""

import fcntl
import os
import resource
import time
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.retrieval.run import build_suite
from adaptive_rag.routing.efficiency44 import (
    RECORDS,
    ROOT,
    STRATEGIES,
    append,
    hardware,
    verify_registration,
)
from adaptive_rag.routing.efficiency44_components import diagnostic
from adaptive_rag.routing.robust432 import save


def run():
    with (ROOT / "worker.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / "worker_completion.json").exists():
            print("Completed; no further retrieval", flush=True)
            return
        amendment = read_json(ROOT / "plans/compatibility_amendment.json")
        if amendment["source_sha256"] != file_hash(Path(__file__)):
            raise ValueError("Continuation source changed after authorized registration")
        reg = verify_registration()
        manifest = read_json(ROOT / "benchmark_query_manifest.json")
        qs = {q["query_id"]: q for q in manifest["measurement"]}
        records = {q: read_json(RECORDS / f"{q}.json") for q in qs}
        path = ROOT / "observations.jsonl"
        rows = read_jsonl(path)
        if any(r["status"] != "ok" for r in rows) or len({r["sequence"] for r in rows}) != len(
            rows
        ):
            raise ValueError("Failed or duplicate prior observations; no automatic retry")
        done = {r["sequence"] for r in rows}
        chunks = sorted(
            read_jsonl(Path("data/processed/dev_v1/chunks.jsonl")),
            key=lambda r: r["chunk_id"],
        )
        suite, init, rt = build_suite(chunks, reg["config"], list(STRATEGIES))
        if rt.device != "cuda" or rt.dtype_name != "float16" or init["cache"] != reg["index_cache"]:
            raise ValueError("Frozen CUDA FP16/index configuration required")
        save(
            ROOT / "continuation_manifest.json",
            {
                "started_at": timestamp(),
                "pid": os.getpid(),
                "initialization": init,
                "hardware_start": hardware(),
                "saved_observations": len(done),
                "amendment_sha256": file_hash(ROOT / "plans/compatibility_amendment.json"),
            },
        )
        for q in manifest["warmup"]:
            for strategy in STRATEGIES:
                started = time.perf_counter_ns()
                suite.search(q["query_text"], strategy, 10)
                rt.synchronize()
                append(
                    ROOT / "warmup_continuation.jsonl",
                    {
                        "query_id": q["query_id"],
                        "strategy_id": strategy,
                        "milliseconds": (time.perf_counter_ns() - started) / 1e6,
                    },
                )
        started = time.perf_counter()
        for entry in manifest["execution_schedule"]:
            if entry["sequence"] in done:
                continue
            q, strategy = qs[entry["query_id"]], entry["strategy_id"]
            row = {
                **entry,
                "source_group": q["source_group"],
                "source_component": q["source_component"],
                "measurement": "measured_fixed_warm_query",
                "status": "ok",
                "session": "continuation",
            }
            rt.torch.cuda.reset_peak_memory_stats()
            rt.synchronize()
            start = time.perf_counter_ns()
            try:
                hits, trace = suite.search(q["query_text"], strategy, 10)
                final_ids = [h.chunk_id for h in hits[:5]]
                rt.synchronize()
                elapsed = (time.perf_counter_ns() - start) / 1e6
                expected = records[q["query_id"]]["strategies"][strategy]["ranking"]
                row.update(
                    milliseconds=elapsed,
                    ranking=[{"chunk_id": h.chunk_id, "score": h.score} for h in hits],
                    final_context_chunk_ids=final_ids,
                    trace=trace,
                    rank_compatible=[h.chunk_id for h in hits] == [h["chunk_id"] for h in expected],
                    scores_compatible=bool(
                        np.allclose(
                            [h.score for h in hits],
                            [h["score"] for h in expected],
                            atol=1e-5,
                            rtol=1e-5,
                        )
                    ),
                    max_score_difference=float(
                        max(abs(h.score - e["score"]) for h, e in zip(hits, expected, strict=True))
                    ),
                    embedding_calls=int(strategy != "bm25"),
                    reranker_calls=int(strategy == "hybrid_rerank"),
                    reranker_pairs=trace["reranked"],
                    peak_gpu_allocated_bytes=rt.torch.cuda.max_memory_allocated(),
                    peak_gpu_reserved_bytes=rt.torch.cuda.max_memory_reserved(),
                    peak_process_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                    * 1024,
                )
            except Exception as exc:
                row.update(status="failed", error_type=type(exc).__name__, error=str(exc))
            append(path, row)
            if row["status"] != "ok":
                save(
                    ROOT / "status.json",
                    {"status": "blocked_execution_failure", "sequence": entry["sequence"]},
                )
                raise ValueError("Failed observation saved, no automatic retry")
            if not row["rank_compatible"] or not row["scores_compatible"]:
                append(ROOT / "compatibility_deviations.jsonl", row)
            done.add(entry["sequence"])
            if len(done) % 40 == 0:
                elapsed = time.perf_counter() - started
                save(
                    ROOT / "status.json",
                    {
                        "status": "benchmark_running_approved_amendment",
                        "completed": len(done),
                        "expected": 3600,
                        "elapsed_session_s": elapsed,
                        "updated_at": timestamp(),
                    },
                )
                print(f"Measured {len(done)}/3600; continuation {elapsed:.1f}s", flush=True)
        diagnostic(suite, rt, manifest, qs)
        save(
            ROOT / "worker_completion.json",
            {
                "completed_at": timestamp(),
                "observations": len(done),
                "hardware_end": hardware(),
                "truncated_embedding_inputs_continuation": suite.dense.encoder.truncated_inputs,
                "truncated_reranker_pairs_continuation": suite.reranker.truncated_pairs,
                "original_session_truncation_counts": "not saved before compatibility stop; unavailable, not zero",
                "hold": True,
                "new_training": False,
            },
        )
        save(
            ROOT / "status.json",
            {"status": "benchmark_complete_analysis_pending", "completed": len(done)},
        )


if __name__ == "__main__":
    run()
