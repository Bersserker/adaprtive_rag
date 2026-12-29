"""Train-only fixed-runtime benchmark and preregistered cost-oracle primitives."""

import argparse
import csv
import fcntl
import itertools
import json
import os
import platform
import resource
import subprocess
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.retrieval.core import STRATEGIES
from adaptive_rag.routing.robust432 import save

ROOT = Path("artifacts/stage4_4a")
TRAIN = Path("artifacts/stage4_1/datasets/train.jsonl")
RECORDS = TRAIN.parent / "retrieval_records"
BUDGETS = (0, 0.1, 0.25, 0.5, 0.75, 0.9, 1)
EPSILONS = (0, 0.005, 0.010, 0.020)
TOLERANCES = (1e-12, 0.005, 0.01, 0.02, 0.05, 0.1)


def train_queries():
    qs = read_jsonl(TRAIN)
    if len(qs) != 3061 or any(q["split"] != "train" for q in qs):
        raise ValueError("Only the registered Train3061 is permitted")
    if len({q["query_id"] for q in qs}) != len(qs):
        raise ValueError("Duplicate Train IDs")
    return qs


def sample(qs, n=300):
    if any(q["split"] != "train" for q in qs) or len(qs) < n + 20:
        raise ValueError("Train-only sample and 20 disjoint warm-up queries required")
    ordered = sorted(qs, key=lambda q: q["query_id"])
    ix = np.random.default_rng(42).permutation(len(ordered))
    return [ordered[i] for i in ix[:n]], [ordered[i] for i in ix[n : n + 20]]


def schedule(qs):
    rows = list(itertools.product(range(3), [q["query_id"] for q in qs], STRATEGIES))
    return [rows[i] for i in np.random.default_rng(42).permutation(len(rows))]


def oracle_routes(quality, ids, budget):
    if not 0 <= budget <= 1:
        raise ValueError("Budget outside [0,1]")
    q = np.asarray(quality, float)
    if q.shape != (len(ids), 2) or not np.isfinite(q).all() or len(set(ids)) != len(ids):
        raise ValueError("Finite aligned two-action quality matrix required")
    gains = q[:, 1] - q[:, 0]
    order = sorted((i for i in range(len(ids)) if gains[i] > 0), key=lambda i: (-gains[i], ids[i]))
    result = np.zeros(len(ids), dtype=int)
    result[order[: int(np.floor(budget * len(ids)))]] = 1
    return result


def latency_stats(values):
    a = np.asarray(values, float)
    if a.size == 0 or not np.isfinite(a).all() or (a < 0).any():
        raise ValueError("Successful finite latency observations required")
    result = {f"p{p}_ms": float(np.percentile(a, p, method="linear")) for p in (50, 90, 95, 99)}
    result.update(
        mean_ms=float(a.mean()),
        median_ms=float(np.median(a)),
        std_ms=float(a.std(ddof=1)),
        min_ms=float(a.min()),
        max_ms=float(a.max()),
        observations=int(a.size),
    )
    return result


def validate_matrix(rows, qs):
    expected = set(itertools.product([q["query_id"] for q in qs], STRATEGIES, range(3)))
    actual = [(r["query_id"], r["strategy_id"], int(r["repetition"])) for r in rows]
    if len(actual) != len(expected) or set(actual) != expected:
        raise ValueError("Incomplete/duplicate latency matrix; no silent exclusion")
    if any(r["status"] != "ok" for r in rows):
        raise ValueError("Failed execution retained; scientific latency analysis blocked")
    if any(r["measurement"] != "measured_fixed_warm_query" for r in rows):
        raise ValueError("Estimated latency cannot enter measured matrix")


def command(args):
    r = subprocess.run(args, capture_output=True, text=True, check=False)
    return {"exit_code": r.returncode, "stdout": r.stdout.strip(), "stderr": r.stderr.strip()}


def hardware():
    import torch

    return {
        "captured_at": timestamp(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "cpu": command(["lscpu"]),
        "available_cores": len(os.sched_getaffinity(0)),
        "ram": command(["free", "-b"]),
        "gpu": command(["nvidia-smi"]),
        "gpu_state": command(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,driver_version,pstate,temperature.gpu,"
                "utilization.gpu,power.draw,clocks.sm,clocks.mem",
                "--format=csv",
            ]
        ),
        "packages": {
            p: version(p)
            for p in (
                "numpy",
                "torch",
                "transformers",
                "scipy",
                "scikit-learn",
                "matplotlib",
                "threadpoolctl",
            )
        },
        "cuda_available": torch.cuda.is_available(),
        "cuda_build": torch.version.cuda,
        "torch_threads_registered": 4,
        "request_batch_size": 1,
        "pair_batch_size": 1,
        "environment": {
            k: os.environ.get(k)
            for k in (
                "OMP_NUM_THREADS",
                "OPENBLAS_NUM_THREADS",
                "HF_HUB_OFFLINE",
                "TRANSFORMERS_OFFLINE",
            )
        },
        "load": os.getloadavg(),
        "power_clock_control": "observed, not locked",
    }


PROTOCOL = """# Stage 4.4A preregistered exploratory protocol

H1 unchanged: adaptive quality delta >= .02, positive lower paired CI, online p95 <=1.2x Fixed.
H2 additional: potentially reduce computational cost with a separately justified acceptable
quality loss. This is feasibility, NOT non-inferiority or confirmation of either hypothesis.

Only Dataset A Train3061 saved Source Anchor nDCG@5 matrix; missing judgments numerically
zero under original binary-pilot convention, not expert negative labels. Preserve all225
all-zero@5 queries. No Validation/FreshStack/Test/Audit/Calibration evaluation or training.
HOLD and FS-TEXT-VERSION-PROVENANCE-001 remain. No LLM/download/model/pool/fit changes.

Before first execution: sort Train by query ID; NumPy default_rng42 permutation, first300
measurement, next20 disjoint warm-up. Manifest retains source_group/source_component/type.
No quality used in selection. First20 measured queries also define separate diagnostic
cohort. Freeze all3600 measurement schedule entries: shuffled Cartesian product300x4x3,
default_rng42. Warm-up20x4 before measurements, then3600 single-query executions. No
per-query embedding/search/result cache; original Transformer adapters and RetrievalSuite.
Resident models/indexes, CPU threads4/BLAS4, CUDA FP16 and pair batch1, original max8192,
parents50/rerank50/RRF60/Top10/context5. Models/revisions/config/index identities in manifests.
No CPU fallback. No new corpus indexing: preexisting exact registered caches required.
Library/OS/allocator caches allowed; not cold-cache. Model verification/loading and cache
loading measured separately; no claim of cold-start/index-build timing. Record GPU/process
conditions and peak allocated/reserved memory, RSS outside timing. No energy or throughput
benchmark. Returned final ranked IDs are prepared inside interval. Original suite Top10
returned, final context first5, serialization/disk writes outside timer.

Primary E2E uses perf_counter_ns and CUDA synchronization immediately before/after original
suite.search, no intrusive inner synchronization/instrumentation. After all3600, separate
80 executions (first20 measured queries x4) instrument CPU spans and model CUDA events.
No extra queries or parameter changes. Diagnostic spans overlap/nest and cannot be summed.
CUDA events per model forward exclude CPU tokenization and are diagnostic only. Tokenizer
proxy accounts both diagnostic length-tokenization and padded/truncated tokenization.
Dense inclusive search minus encoder inclusive span estimates index/ranking CPU overhead;
rerank inclusive minus tokenizer time is NOT pure GPU inference. No component-p95 summing.

Every attempt durable checkpoint; exclusive process lock. Failures retained without zero
imputation/replacement; no automatic retry; any failure blocks common-cohort conclusions.
Compare Top10 IDs/order and scores to saved Train records on EVERY execution. Score
compatibility atol1e-5/rtol1e-5; any rank mismatch quarantines quality-latency combination
and requires diagnosis without editing old artifacts. Abort on first mismatch/failure.
Interrupted observations remain documented; resume only completed checkpoint skipping,
new warm-up session logged; no deletion/replacement of failed measurements.

Primary latency: pooled repeated-observation mean/p50/p90/p95/p99/std(ddof1)/min/max,
query means secondary. Comparisons6unordered strategy pairs; paired bootstrap2000seed42
over source_component (conservative union of source_groups), keeping all queries and3
repeats together, query-weighted macro mean, direct pooled p95. Report mean and p95
difference and ratio95%percentileCI, exploratory/unadjusted, no significance claims.
Query/source groups not observations3600 are resampling units. Save draws and distributions.
Quality bootstrap uses same group algorithm, separately fullTrain505groups. CIs condition
on saved weak labels; no refitting. Tail estimates limited by300queries and group sizes.

Reranker utility: G=S4-S3; exact gains for optimization; category tolerance1e-12; sensitivity
tolerances[1e-12,.005,.01,.02,.05,.1]. Report counts/types/distribution/sums and allzero.
Binary Oracle=max(S3,S4), distinct from four-action Oracle. Call-budget Oracle exact for
equal per-invocation cost: sort strictly-positive gains descending then query ID ascending,
at most floor(b*N). Budgets[0,.1,.25,.5,.75,.9,1]; do not spend on nonpositive gains.
Quality retention=Qbudget/Qfixed (undefined if denominator0). Quality constraints epsilon
[0,.005,.01,.02]: minimal prefix reaching meanFixed-epsilon, no margin chosen afterward.
Each call50pairs with canonical pool, so pair-budget numerically equivalent here; varying
sequence lengths still mean unequal wall cost. 100% Oracle differs from always rerank.

Random baseline: one default_rng42 label-blind permutation; nested firstfloor(b*N) routes,
save IDs. Bernoulli expected quality=(1-b)Qrrf+bQrerank; exact fixed-count expectation uses
floor(b*N)/N. Also2000 label-blind seeded permutations for random-quality variability,
which is not a scientific data CI. Match Oracle actual calls additionally.

Fixed Pareto uses measured300cohortquality+latency only. FullTrain call frontier separate.
Estimated policy latency replay uses same300cohort per-query3repeat mean and pooled
chosen-route observations; zero unmeasured feature/router overhead is an optimistic lower
bound, not online policy latency. Group bootstrap conditional on fixed hindsight choices,
not an independent policy evaluation. Optional four-action frontier: preregister Lagrangian
quality-lambda*cost_ms for lambda logspace(-6,0,61), plus cheapest/quality endpoints;
approximate supported frontier only, not exact constrained optimization. No router fit.

Future adaptive DAG pays common embedding/BM25/Dense/RRF once, plus measured future
probe/router overhead h; break-even skip s > h / incremental rerank cost when positive.
Report h=.1,1,5,10ms illustrative grid, NOT observed router measurements. Post-probe full
pool must pay already executed common operations. Future H2 margin requires independent
domain/answer-quality justification; tentative efficiency target20%mean reduction,
p95nonincrease and measured calls, independent authorized evaluation, separately freeze.
Stop after4.4A. Stage4.4B proposal only.
"""


def register():
    if (ROOT / "plans/registration.json").exists():
        raise ValueError("Existing registration is immutable")
    qs = train_queries()
    chosen, warm = sample(qs)
    config = read_json(Path("artifacts/stage4_1/plans/STAGE4_1_PLAN.json"))[
        "retrieval_configuration"
    ]
    assert config == read_json(Path("configs/retrieval/bge_m3.json"))
    hw = hardware()
    if not hw["cuda_available"]:
        raise ValueError("CUDA required before registration, no fallback")
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "STAGE_4_4A_PROTOCOL.md").write_text(PROTOCOL)
    save(ROOT / "hardware_manifest.json", hw)
    save(
        ROOT / "benchmark_query_manifest.json",
        {
            "seed": 42,
            "split": "train",
            "selection": "label-blind sorted-ID permutation",
            "measurement": chosen,
            "warmup": warm,
            "diagnostic": [q["query_id"] for q in chosen[:20]],
            "execution_schedule": [
                {"sequence": i, "repetition": r, "query_id": q, "strategy_id": s}
                for i, (r, q, s) in enumerate(schedule(chosen))
            ],
        },
    )
    previous = read_json(Path("artifacts/stage4_3_3/plans/preservation.json"))
    for folder in ("artifacts/stage4_3_3", "src/adaptive_rag", "tests", "configs", "docs/routing"):
        for p in Path(folder).rglob("*"):
            if p.is_file() and "__pycache__" not in str(p) and "efficiency44" not in p.name:
                previous[str(p)] = file_hash(p)
    # Byte preservation checks are not scientific access/evaluation of sealed labels.
    save(ROOT / "plans/preservation.json", previous)
    inputs = [
        TRAIN,
        Path("data/processed/dev_v1/chunks.jsonl"),
        Path("configs/retrieval/bge_m3.json"),
        Path("configs/retrieval/models.json"),
        Path(__file__),
        ROOT / "STAGE_4_4A_PROTOCOL.md",
        ROOT / "benchmark_query_manifest.json",
        ROOT / "hardware_manifest.json",
    ]
    inputs += [RECORDS / f"{q['query_id']}.json" for q in qs]
    inputs += list(Path("src/adaptive_rag/retrieval").glob("*.py"))
    inputs += [
        Path("src/adaptive_rag/routing/efficiency44_components.py"),
        Path("tests/unit/test_efficiency44.py"),
    ]
    cache = read_json(Path("artifacts/stage4_1/manifests/retrieval_execution.json"))["indexing"][
        "cache"
    ]
    for kind, spec in cache.items():
        folder = Path(config["index_directory"]) / spec["key"]
        inputs += [
            folder / "manifest.json",
            folder / ("index.json" if kind == "bm25" else "embeddings.npy"),
        ]
    save(
        ROOT / "plans/registration.json",
        {
            "registered_at": timestamp(),
            "stage": "4.4A",
            "config": config,
            "index_cache": cache,
            "sha256": {str(p): file_hash(p) for p in inputs},
            "bootstrap_iterations": 2000,
            "seed": 42,
            "budgets": BUDGETS,
            "epsilons": EPSILONS,
            "tolerances": TOLERANCES,
            "expected_observations": 3600,
            "warmup_executions": 80,
            "diagnostic_executions": 80,
            "hold": True,
            "no_training": True,
        },
    )
    print("Registered Train300x4x3 and separate warmup20/diagnostic20", flush=True)


def verify_registration():
    reg = read_json(ROOT / "plans/registration.json")
    for name, digest in reg["sha256"].items():
        if file_hash(Path(name)) != digest:
            raise ValueError("Registered input changed: " + name)
    return reg


def append(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row, allow_nan=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def run():
    from adaptive_rag.retrieval.run import build_suite

    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "worker.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / "worker_completion.json").exists():
            print("Completed; no new execution", flush=True)
            return
        reg = verify_registration()
        manifest = read_json(ROOT / "benchmark_query_manifest.json")
        qs = {q["query_id"]: q for q in manifest["measurement"]}
        records = {q: read_json(RECORDS / f"{q}.json") for q in qs}
        chunks = sorted(
            read_jsonl(Path("data/processed/dev_v1/chunks.jsonl")), key=lambda r: r["chunk_id"]
        )
        suite, init, rt = build_suite(chunks, reg["config"], list(STRATEGIES))
        if (
            rt.device != "cuda"
            or rt.dtype_name != "float16"
            or not all(x["reused"] for x in init["cache"].values())
        ):
            raise ValueError("Registered CUDA FP16 and existing indexes required")
        if init["cache"] != reg["index_cache"]:
            raise ValueError("Unexpected corpus index identity")
        save(
            ROOT / "run_manifest.json",
            {
                "started_at": timestamp(),
                "pid": os.getpid(),
                "initialization": init,
                "hardware_start": hardware(),
                "registration_sha256": file_hash(ROOT / "plans/registration.json"),
                "measurement_kind": "measured_fixed_warm_query",
                "query_cache": False,
            },
        )
        for q in manifest["warmup"]:
            for strategy in STRATEGIES:
                start = time.perf_counter_ns()
                suite.search(q["query_text"], strategy, 10)
                rt.synchronize()
                append(
                    ROOT / "warmup.jsonl",
                    {
                        "query_id": q["query_id"],
                        "strategy_id": strategy,
                        "milliseconds": (time.perf_counter_ns() - start) / 1e6,
                    },
                )
        path = ROOT / "observations.jsonl"
        rows = read_jsonl(path) if path.exists() else []
        if any(r["status"] != "ok" or not r["rank_compatible"] for r in rows):
            raise ValueError("Prior failure/mismatch requires separate diagnosis; not rerunning")
        done = {r["sequence"] for r in rows}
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
            if row["status"] != "ok" or not row["rank_compatible"] or not row["scores_compatible"]:
                save(
                    ROOT / "status.json",
                    {"status": "blocked_execution_or_compatibility", "sequence": entry["sequence"]},
                )
                raise ValueError("Failure or ranking/score incompatibility retained; stopping")
            done.add(entry["sequence"])
            if len(done) % 40 == 0:
                elapsed = time.perf_counter() - started
                save(
                    ROOT / "status.json",
                    {
                        "status": "benchmark_running",
                        "completed": len(done),
                        "expected": 3600,
                        "elapsed_session_s": elapsed,
                        "updated_at": timestamp(),
                        "gpu": hardware()["gpu_state"],
                        "load": os.getloadavg(),
                    },
                )
                print(f"Measured {len(done)}/3600; session {elapsed:.1f}s", flush=True)
        from adaptive_rag.routing.efficiency44_components import diagnostic

        diagnostic(suite, rt, manifest, qs)
        save(
            ROOT / "worker_completion.json",
            {
                "completed_at": timestamp(),
                "observations": len(done),
                "hardware_end": hardware(),
                "truncated_embedding_inputs": suite.dense.encoder.truncated_inputs,
                "truncated_reranker_pairs": suite.reranker.truncated_pairs,
                "hold": True,
                "new_training": False,
            },
        )
        save(
            ROOT / "status.json",
            {"status": "benchmark_complete_analysis_pending", "completed": len(done)},
        )


def write_csv(path, rows):
    rows = list(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("register", "run"))
    args = parser.parse_args()
    {"register": register, "run": run}[args.action]()
