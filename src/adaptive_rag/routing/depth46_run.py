"""Checkpointed GPU executions; qrels are unavailable to this worker."""

import fcntl
import os
import resource
import time

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.retrieval.core import reciprocal_rank_fusion
from adaptive_rag.routing.depth46 import (
    DEPTHS,
    FS,
    ROOT,
    archived_scores,
    depth_ranking,
    ids,
    old_record,
    queries,
    verify_registration,
)
from adaptive_rag.routing.efficiency44 import append, hardware
from adaptive_rag.routing.robust432 import save


def point_path(cohort, qid):
    return ROOT / f"points/{cohort}/{text_hash(qid)}.json"


def generate(suite, query):
    cfg = suite.config
    dense = suite.dense.search(query, cfg["candidate_depth_per_backend"])
    sparse = suite.bm25.search(query, cfg["candidate_depth_per_backend"])
    return reciprocal_rank_fusion([sparse, dense], cfg["rrf_constant"])[:50]


def execute(suite, query, depth):
    candidates = generate(suite, query)
    docs = [h.chunk_id for h in candidates]
    n = min(depth, len(docs))
    scores = suite.reranker.score(query, [suite.chunks[d] for d in docs[:n]]) if n else []
    ranking = depth_ranking(docs, scores, depth)
    return {
        "candidates": docs,
        "rrf_scores": [h.score for h in candidates],
        "prefix_scores": scores,
        "ranking": ranking,
        "final_context": ranking[:5],
        "reranker_calls": int(n > 0),
        "reranker_pairs": n,
    }


def compare_old(cohort, qid, row, texts):
    old = old_record(cohort, qid)
    ranked = depth_ranking(row["candidates"], row["scores"], 50)
    checks = {}
    for action, newids in (("hybrid_rrf", row["candidates"][:10]), ("hybrid_rerank", ranked)):
        historic = ids(old[action])[:10]
        same = historic == newids
        text_equal = [text_hash(texts[d]) for d in historic] == [
            text_hash(texts[d]) for d in newids
        ]
        checks[action] = {
            "old_ids": historic,
            "new_ids": newids,
            "exact_rank": same,
            "text_sequence_equal": text_equal,
        }
    # Historical mismatches are logged, never fixed or used to select a subset.
    # Nonidentical output text blocks the whole cohort pending a decision.
    return checks


def score_point(suite, q, cohort, compatibility=False):
    p = point_path(cohort, q["query_id"])
    if p.exists():
        return read_json(p)
    if cohort == "freshstack":
        old = old_record(cohort, q["query_id"])
        candidates = ids(old["hybrid_rrf"])
        scores = archived_scores(candidates, old["hybrid_rerank"])
        rrf_scores = [h["score"] for h in old["hybrid_rrf"]]
        provenance = "reconstructed_from_complete_archived_pointwise_scores"
    else:
        hits = generate(suite, q["query_text"])
        candidates, rrf_scores = [h.chunk_id for h in hits], [h.score for h in hits]
        scores = suite.reranker.score(q["query_text"], [suite.chunks[d] for d in candidates])
        provenance = "replayed_candidate_generation_and_full50_pointwise_scores"
    row = {
        "query_id": q["query_id"],
        "cohort": cohort,
        "query_text_sha256": text_hash(q["query_text"]),
        "candidates": candidates,
        "rrf_scores": rrf_scores,
        "scores": scores,
        "text_sha256": [text_hash(suite.chunks[d]) for d in candidates],
        "provenance": provenance,
        "recorded_at": timestamp(),
    }
    row["endpoint_compatibility"] = compare_old(cohort, q["query_id"], row, suite.chunks)
    if compatibility:
        tests = []
        for depth in (5, 10, 20, 50):
            measured = suite.reranker.score(
                q["query_text"], [suite.chunks[d] for d in candidates[:depth]]
            )
            expected = depth_ranking(candidates, scores[:depth], depth)
            actual = depth_ranking(candidates, measured, depth)
            tests.append(
                {
                    "depth": depth,
                    "scores": measured,
                    "expected_scores": scores[:depth],
                    "exact_rank": expected == actual,
                    "scores_compatible": bool(
                        np.allclose(measured, scores[:depth], atol=1e-5, rtol=1e-5)
                    ),
                    "max_score_difference": float(
                        np.max(np.abs(np.array(measured) - scores[:depth]))
                    ),
                }
            )
        row["pointwise_compatibility"] = tests
    save(p, row)
    if any(not c["text_sequence_equal"] for c in row["endpoint_compatibility"].values()):
        save(
            ROOT / "blocker.json",
            {
                "kind": "historical_endpoint_nonidentical_text",
                "cohort": cohort,
                "query_id": q["query_id"],
                "point": str(p),
                "cohort_unchanged": True,
                "requires_decision": True,
            },
        )
        raise ValueError(
            "Historical endpoint incompatibility retained; entire cohort blocked, no exclusion"
        )
    if compatibility and any(
        not t["exact_rank"] or not t["scores_compatible"] for t in row["pointwise_compatibility"]
    ):
        save(
            ROOT / "blocker.json",
            {
                "kind": "pointwise_reconstruction_failed",
                "cohort": cohort,
                "query_id": q["query_id"],
                "requires_decision": True,
            },
        )
        raise ValueError("Pointwise reconstruction failed; no automatic method change")
    return row


def observation(suite, rt, q, depth, extra):
    rt.torch.cuda.reset_peak_memory_stats()
    cpu_before = time.process_time_ns()
    rt.synchronize()
    start = time.perf_counter_ns()
    try:
        result = execute(suite, q["query_text"], depth)
        rt.synchronize()
        elapsed = (time.perf_counter_ns() - start) / 1e6
        return {
            **extra,
            "query_id": q["query_id"],
            "depth": depth,
            "status": "ok",
            "measurement": "measured_fixed_depth_warm_query",
            "milliseconds": elapsed,
            "cpu_process_ms": (time.process_time_ns() - cpu_before) / 1e6,
            "peak_gpu_allocated_bytes": rt.torch.cuda.max_memory_allocated(),
            "peak_gpu_reserved_bytes": rt.torch.cuda.max_memory_reserved(),
            "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
            **result,
        }
    except Exception as exc:
        rt.synchronize()
        return {
            **extra,
            "query_id": q["query_id"],
            "depth": depth,
            "status": "failed",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "milliseconds": (time.perf_counter_ns() - start) / 1e6,
        }


def benchmark(suite, rt, samples, batch, phase):
    path = ROOT / f"{phase}.jsonl"
    rows = read_jsonl(path) if path.exists() else []
    if any(r["status"] != "ok" for r in rows):
        raise ValueError("Saved failed execution requires decision, no retry")
    done = {r["sequence"] for r in rows}
    suite.reranker.config["batch_size"] = batch
    qs = {q["query_id"]: q for q in samples["benchmark"]}
    session = timestamp()
    for q in samples["warmup"]:
        for depth in DEPTHS:
            row = observation(
                suite, rt, q, depth, {"phase": phase, "batch_size": batch, "session": session}
            )
            append(ROOT / "warmup.jsonl", row)
            if row["status"] != "ok":
                raise ValueError("Warmup failed")
    for entry in samples["schedule"]:
        if entry["sequence"] in done:
            continue
        q = qs[entry["query_id"]]
        row = observation(
            suite,
            rt,
            q,
            entry["depth"],
            {
                **entry,
                "batch_size": batch,
                "session": session,
                "source_component": q["source_component"],
            },
        )
        point = read_json(point_path("train", q["query_id"]))
        expected = depth_ranking(
            point["candidates"], point["scores"][: entry["depth"]], entry["depth"]
        )
        row["quality_rank_compatible"] = row.get("ranking") == expected
        row["expected_ranking"] = expected
        append(path, row)
        if row["status"] != "ok":
            raise ValueError("Failed benchmark retained; no replacement")
        done.add(entry["sequence"])
        if len(done) % 50 == 0:
            save(
                ROOT / "status.json",
                {
                    "phase": phase,
                    "completed": len(done),
                    "expected": 4500,
                    "updated_at": timestamp(),
                    "batch_size": batch,
                },
            )
            print(f"{phase}: {len(done)}/4500", flush=True)
    save(
        ROOT / f"{phase}_completion.json",
        {
            "completed_at": timestamp(),
            "executions": len(done),
            "batch_size": batch,
            "rank_mismatches": sum(not r["quality_rank_compatible"] for r in read_jsonl(path)),
            "cohort": "all300; no exclusion; joint analysis blocked if any mismatch",
        },
    )


def batch_control(suite, rt, samples):
    path = ROOT / "batch_control.jsonl"
    rows = read_jsonl(path) if path.exists() else []
    done = {(r["query_id"], r["batch_size"], r["repetition"]) for r in rows}
    qs = {q["query_id"]: q for q in samples["batch_control"]}
    schedule = [(b, r, qid) for b in (1, 4, 8, 16) for r in range(3) for qid in qs]
    for j in np.random.default_rng(42).permutation(len(schedule)):
        batch, repeat, qid = schedule[j]
        if (qid, batch, repeat) in done or any(
            r["batch_size"] == batch and r["status"] == "oom" for r in rows
        ):
            continue
        suite.reranker.config["batch_size"] = batch
        row = observation(
            suite,
            rt,
            qs[qid],
            50,
            {"batch_size": batch, "repetition": repeat, "phase": "batch_control"},
        )
        if row["status"] != "ok" and "out of memory" in row.get("error", "").lower():
            row["status"] = "oom"
            rt.torch.cuda.empty_cache()
        append(path, row)
        rows.append(row)
        if row["status"] not in ("ok", "oom"):
            raise ValueError("Unexpected batch failure, retained")
    baseline = {
        (r["query_id"], r["repetition"]): r
        for r in rows
        if r["batch_size"] == 1 and r["status"] == "ok"
    }
    report = []
    for batch in (1, 4, 8, 16):
        selected = [r for r in rows if r["batch_size"] == batch and r["status"] == "ok"]
        mismatches = []
        for r in selected:
            ref = baseline[(r["query_id"], r["repetition"])]
            equal = r["ranking"] == ref["ranking"] and r["candidates"] == ref["candidates"]
            close = bool(
                np.allclose(r["prefix_scores"], ref["prefix_scores"], atol=1e-5, rtol=1e-5)
            )
            if not equal or not close:
                mismatches.append(
                    {
                        "query_id": r["query_id"],
                        "repetition": r["repetition"],
                        "exact_ranks": equal,
                        "score_compatible": close,
                        "max_score_difference": float(
                            np.max(np.abs(np.array(r["prefix_scores"]) - ref["prefix_scores"]))
                        ),
                    }
                )
        eligible = len(selected) == 60 and not mismatches
        report.append(
            {
                "batch_size": batch,
                "completed": len(selected),
                "oom": sum(r["batch_size"] == batch and r["status"] == "oom" for r in rows),
                "mean_ms": float(np.mean([r["milliseconds"] for r in selected]))
                if selected
                else None,
                "eligible": eligible,
                "mismatches": mismatches,
            }
        )
    eligible = [r for r in report if r["eligible"]]
    if not eligible:
        raise ValueError("No stable batch, including original batch1")
    best = min(eligible, key=lambda r: (r["mean_ms"], r["batch_size"]))["batch_size"]
    save(
        ROOT / "batch_selection.json",
        {
            "selected_batch": best,
            "selection": (
                "minimum control mean latency among strict rank/score-compatible complete batches; "
                "labels unavailable"
            ),
            "batches": report,
            "same_as_original": best == 1,
        },
    )
    return best


def run():
    from adaptive_rag.retrieval.run import build_suite

    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "worker.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / "worker_completion.json").exists():
            print("Completed; no new execution")
            return
        if (ROOT / "blocker.json").exists():
            raise ValueError("Unresolved compatibility blocker; no automatic continuation")
        reg = verify_registration()
        samples = read_json(ROOT / "plans/samples.json")
        chunks = sorted(
            read_jsonl(__import__("pathlib").Path("data/processed/dev_v1/chunks.jsonl")),
            key=lambda r: r["chunk_id"],
        )
        suite, init, rt = build_suite(chunks, reg["config"], ["hybrid_rrf", "hybrid_rerank"])
        if (
            rt.device != "cuda"
            or rt.dtype_name != "float16"
            or not all(c["reused"] for c in init["cache"].values())
        ):
            raise ValueError("Only existing CUDA FP16 models/indexes allowed")
        save(ROOT / "hardware_manifest.json", hardware())
        append(
            ROOT / "sessions.jsonl",
            {
                "started_at": timestamp(),
                "pid": os.getpid(),
                "initialization": init,
                "hardware_sha256": file_hash(ROOT / "hardware_manifest.json"),
            },
        )
        # Both Dataset A compatibility samples precede the remaining replay.
        for cohort in ("train", "validation"):
            lookup = {q["query_id"]: q for q in queries(cohort)}
            for qid in samples["compatibility"][cohort]:
                score_point(suite, lookup[qid], cohort, True)
        for cohort in ("train", "validation"):
            for i, q in enumerate(queries(cohort)):
                score_point(suite, q, cohort)
                if (i + 1) % 40 == 0:
                    save(
                        ROOT / "status.json",
                        {
                            "phase": "quality_replay",
                            "cohort": cohort,
                            "completed": i + 1,
                            "expected": len(queries(cohort)),
                            "updated_at": timestamp(),
                        },
                    )
                    print(f"{cohort} replay {i + 1}", flush=True)
        benchmark(suite, rt, samples, 1, "benchmark_original")
        best = batch_control(suite, rt, samples)
        if best != 1:
            benchmark(suite, rt, samples, best, "benchmark_optimized")
        else:
            save(
                ROOT / "benchmark_optimized_completion.json",
                {
                    "status": "same_batch1_original4500_reused",
                    "batch_size": 1,
                    "new_executions": 0,
                    "reason": "No higher batch passed identical scoring/ranking compatibility",
                },
            )
        suite.reranker.config["batch_size"] = 1
        # FreshStack needs only pointwise scoring compatibility, not a new index/model.
        suite.chunks = {r["chunk_id"]: r["text"] for r in read_jsonl(FS / "data/chunks.jsonl")}
        bad = set(reg["inventory"]["freshstack_conflicting_ids"])
        if reg["inventory"]["freshstack_affected_query_ids"]:
            raise ValueError(
                "FreshStack affected duplicate-text rankings blocked, no cohort alteration"
            )
        fslookup = {q["query_id"]: q for q in queries("freshstack")}
        for qid in samples["compatibility"]["freshstack"]:
            assert not bad.intersection(ids(old_record("freshstack", qid)["hybrid_rrf"]))
            score_point(suite, fslookup[qid], "freshstack", True)
        for q in queries("freshstack"):
            score_point(suite, q, "freshstack")
        save(
            ROOT / "worker_completion.json",
            {
                "completed_at": timestamp(),
                "quality_rows": {
                    c: len(list((ROOT / f"points/{c}").glob("*.json")))
                    for c in ("train", "validation", "freshstack")
                },
                "selected_batch": best,
                "hardware_end": hardware(),
                "new_model_fits": 0,
                "hold": True,
            },
        )
        save(
            ROOT / "status.json",
            {"status": "gpu_complete_analysis_pending", "completed_at": timestamp()},
        )


if __name__ == "__main__":
    run()
