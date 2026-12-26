"""Frozen-plan binary Pilot Oracle; independent selection first, no test reader."""

import csv
import json
import platform
import subprocess
import sys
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
from adaptive_rag.data.pooling import build_pool
from adaptive_rag.evaluation.metrics import (
    complete_matrix,
    retrieval_metrics,
    select_fixed,
    summarize,
)
from adaptive_rag.retrieval.cache import dependencies
from adaptive_rag.retrieval.core import STRATEGIES
from adaptive_rag.retrieval.run import build_suite, read_config


def load_data(dataset: Path, spec: dict) -> tuple[list, dict, dict, dict]:
    split = read_json(dataset / "split_manifest.json")
    if (
        split.get("scope") != "development_only"
        or split.get("synthetic") is not False
        or split.get("evaluation_mode") != "binary_pilot"
        or set(split["splits"]) != {"train", "validation"}
    ):
        raise ValueError("Only immutable real binary development data; no test/fixture access")
    preparation = read_json(dataset / "preparation_manifest.json")
    for name, digest in preparation["output_sha256"].items():
        p = dataset / name
        if not p.resolve().is_relative_to(dataset.resolve()) or file_hash(p) != digest:
            raise ValueError("Prepared data path/checksum mismatch")
    chunks = sorted(read_jsonl(dataset / "chunks.jsonl"), key=lambda r: r["chunk_id"])
    ids = {c["chunk_id"] for c in chunks}
    if (
        not chunks
        or len(ids) != len(chunks)
        or any(text_hash(c["text"]) != c["text_hash"] for c in chunks)
    ):
        raise ValueError("Shared corpus ID/text integrity failed")
    phases, labels = {}, {}
    files = {
        "selection": ("fixed_selection_queries.jsonl", "fixed_selection_qrels.jsonl", "validation"),
        "pilot": ("queries.jsonl", "qrels.jsonl", "train"),
    }
    for phase, (qfile, rfile, expected_split) in files.items():
        queries = read_jsonl(dataset / "pilot" / qfile)
        qids = {q["query_id"] for q in queries}
        if len(queries) != spec[f"{phase}_queries"] or len(qids) != len(queries):
            raise ValueError("Query count/unique-ID contract failed")
        if any(q["split"] != expected_split or not q["source_group"] for q in queries):
            raise ValueError("Forbidden split or missing group")
        if not qids <= set(split["splits"][expected_split]):
            raise ValueError("Query outside declared development membership")
        labels[phase] = {}
        for r in read_jsonl(dataset / "pilot" / rfile):
            if (
                r["query_id"] in labels[phase]
                or r["query_id"] not in qids
                or r["chunk_id"] not in ids
                or r["relevance"] != 1
                or r["status"] != "source_anchor"
                or r["independently_verified"] is not False
            ):
                raise ValueError("Expected one unverified binary source-anchor qrel per query")
            labels[phase][r["query_id"]] = {r["chunk_id"]: 1}
        if set(labels[phase]) != qids or any(
            set(labels[phase][q["query_id"]]) != {q["source_chunk"]} for q in queries
        ):
            raise ValueError("Missing/mismatched anchor; zero-IDCG not silently excluded")
        # Answer text and evidence/source IDs never enter the retrieval query interface.
        phases[phase] = sorted(
            [
                {k: q[k] for k in ("query_id", "query_text", "query_type", "source_group")}
                for q in queries
            ],
            key=lambda q: q["query_id"],
        )
    if {q["source_group"] for q in phases["selection"]} & {
        q["source_group"] for q in phases["pilot"]
    } or {q["query_id"] for q in phases["selection"]} & {q["query_id"] for q in phases["pilot"]}:
        raise ValueError("Selection/pilot groups or query IDs overlap")
    if len({q["source_group"] for q in phases["pilot"]}) != len(phases["pilot"]):
        raise ValueError("Pilot requires one query per source page")
    inputs = {
        "preparation_manifest_sha256": file_hash(dataset / "preparation_manifest.json"),
        "corpus_sha256": file_hash(dataset / "chunks.jsonl"),
        "pilot_spec_sha256": file_hash(dataset / "pilot/protocol.json"),
        "counts": {p: len(q) for p, q in phases.items()},
        "group_counts": {p: len({q["source_group"] for q in rows}) for p, rows in phases.items()},
        "phase_files_sha256": {
            f: file_hash(dataset / "pilot" / f) for values in files.values() for f in values[:2]
        },
        "zero_idcg_queries": 0,
        "all_prepared_hashes_verified": True,
    }
    return chunks, phases, labels, inputs


def read_spec(path: Path) -> dict:
    spec = read_json(path)
    if (
        spec.get("stage") != 3
        or spec.get("mode") != "binary_pilot"
        or spec.get("test_access") is not False
        or spec.get("router_training") is not False
        or spec.get("llm_annotation") is not False
        or spec.get("confirmatory_thesis_claim") is not False
        or spec.get("quality_gate_requires_verified_graded_pool") is not True
        or spec.get("pilot_queries") != 200
        or spec.get("selection_queries") != 745
        or spec.get("seed") != 42
        or spec.get("primary_metric") != "ndcg_at_5"
        or spec.get("relevance_scale") != [0, 1]
        or spec.get("unjudged_metric_convention") != 0
        or spec.get("require_source_group_disjointness") is not True
        or spec.get("bootstrap") != {"iterations": 2000, "seed": 42, "confidence_level": 0.95}
        or spec.get("pilot_repetitions") != 2
        or spec.get("selection_repetitions") != 1
        or spec.get("warmup_queries_per_strategy_per_phase") != 1
        or spec.get("minimum_exploratory_gap") != 0.03
        or spec.get("require_positive_lower_ci") is not True
        or spec.get("query_order") != "sorted_query_id"
        or spec.get("strategy_order") != "seed42_per_query_permutation"
    ):
        raise ValueError("Stage 3 protocol differs from the explicit binary-pilot contract")
    return spec


def register_plan(spec_path: Path, protocol_path: Path, destination: Path) -> dict:
    spec = read_spec(spec_path)
    retrieval = read_config(Path(spec["retrieval_config"]))
    if retrieval["profile"] != "bge_m3":
        raise ValueError("Real Pilot Oracle cannot use model test doubles")
    _, phases, _, inputs = load_data(Path(spec["data_directory"]), spec)
    files = [
        spec_path,
        protocol_path,
        Path(spec["retrieval_config"]),
        Path(retrieval["model_manifest"]),
        Path("uv.lock"),
    ]
    files += sorted(Path("src/adaptive_rag/evaluation").glob("*.py"))
    files += sorted(Path("src/adaptive_rag/retrieval").glob("*.py"))
    plan = {
        "registered_at": timestamp(),
        "scope": "exploratory_binary_pilot_not_confirmatory_freeze",
        "specification": spec,
        "retrieval_configuration": retrieval,
        "inputs": inputs,
        "sha256": {str(p): file_hash(p) for p in files},
        "query_membership": {
            phase: [q["query_id"] for q in rows] for phase, rows in phases.items()
        },
        "prior_exposure": "five pilot queries used for stage2 engineering smoke; no tuning",
        "test_access": False,
    }
    if destination.exists():
        previous = read_json(destination)
        if any(previous[key] != plan[key] for key in plan if key != "registered_at"):
            raise ValueError("Registered plan immutable; do not overwrite or tune after scores")
        return previous
    write_json(destination, plan)
    return plan


def verify_plan(path: Path) -> dict:
    plan = read_json(path)
    if any(file_hash(Path(p)) != digest for p, digest in plan["sha256"].items()):
        raise ValueError("Registered protocol/config/code changed; stop before execution")
    return plan


def append(stream, value: dict) -> None:
    stream.write(json.dumps(value, ensure_ascii=False) + "\n")
    stream.flush()


def phase_run(directory, phase, queries, labels, suite, synchronize, spec, run_id):
    config = suite.config
    rng = np.random.default_rng(spec["seed"])
    repetitions = spec[f"{phase}_repetitions"]
    rows = []
    for strategy in STRATEGIES:
        suite.search(queries[0]["query_text"], strategy, config["saved_ranking_depth"])
        synchronize()
    with (
        (directory / f"{phase}_rankings.jsonl").open("w") as rankings,
        (directory / f"{phase}_timings.jsonl").open("w") as timings,
        (directory / f"{phase}_matrix.jsonl").open("w") as matrix,
    ):
        for number, query in enumerate(queries, 1):
            for strategy in rng.permutation(STRATEGIES).tolist():
                first, measurements = None, []
                try:
                    for repetition in range(repetitions):
                        synchronize()
                        start = time.perf_counter_ns()
                        hits, trace = suite.search(
                            query["query_text"], strategy, config["saved_ranking_depth"]
                        )
                        synchronize()
                        milliseconds = (time.perf_counter_ns() - start) / 1e6
                        items = [
                            {"chunk_id": h.chunk_id, "score": h.score, "rank": rank}
                            for rank, h in enumerate(hits, 1)
                        ]
                        if len(items) != config["saved_ranking_depth"]:
                            raise ValueError("Short ranking; no implicit missing-candidate zeros")
                        if first is not None and [h["chunk_id"] for h in first] != [
                            h["chunk_id"] for h in items
                        ]:
                            raise ValueError("Ranking changed between online repetitions")
                        first = first if first is not None else items
                        measurements.append(milliseconds)
                        append(
                            timings,
                            {
                                "run_id": run_id,
                                "phase": phase,
                                "query_id": query["query_id"],
                                "strategy_id": strategy,
                                "repetition": repetition,
                                "milliseconds": milliseconds,
                                "measurement": "online_pipeline",
                            },
                        )
                    key = {"run_id": run_id, "query_id": query["query_id"], "strategy_id": strategy}
                    append(
                        rankings,
                        {
                            **key,
                            "items": first,
                            "trace": trace,
                            "final_context_chunk_ids": [h["chunk_id"] for h in first[:5]],
                        },
                    )
                    row = {
                        **key,
                        "phase": phase,
                        "source_group": query["source_group"],
                        "query_type": query["query_type"],
                        **retrieval_metrics(
                            [h["chunk_id"] for h in first], labels[query["query_id"]]
                        ),
                        "latency_mean_ms": float(np.mean(measurements)),
                        "ranking_reference": f"{phase}_rankings.jsonl",
                        "judgment_source": "unverified_source_anchor_binary_pilot",
                    }
                    append(matrix, row)
                    rows.append(row)
                except Exception as exc:
                    raise ValueError(f"{phase}/{query['query_id']}/{strategy}: {exc}") from exc
            write_json(
                directory / "progress.json",
                {
                    "phase": phase,
                    "queries_completed": number,
                    "queries_total": len(queries),
                    "updated_at": timestamp(),
                },
            )
            if number % 25 == 0 or number == len(queries):
                print(
                    f"{phase}: {number}/{len(queries)} queries complete",
                    file=sys.stderr,
                    flush=True,
                )
    complete_matrix(rows, {q["query_id"] for q in queries})
    return rows


def run_pilot(plan_path: Path, output: Path) -> dict:
    plan = verify_plan(plan_path)
    spec, config = plan["specification"], plan["retrieval_configuration"]
    run_id = f"stage3-{time.time_ns()}-{uuid.uuid4().hex[:8]}"
    directory = output / run_id
    directory.mkdir(parents=True, exist_ok=False)
    git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    run = {
        "run_id": run_id,
        "stage": 3,
        "status": "running",
        "started_at": timestamp(),
        "plan_sha256": file_hash(plan_path),
        "plan": str(plan_path),
        "dependencies": dependencies(),
        "hardware": platform.platform(),
        "git_revision": git.stdout.strip(),
        "git_dirty": bool(
            subprocess.run(
                ["git", "status", "--porcelain"], capture_output=True, check=False
            ).stdout
        ),
        "test_access": False,
        "router_training": False,
        "confirmatory_thesis_claim": False,
    }
    write_json(directory / "run_manifest.json", run)
    write_json(directory / "registered_plan.json", plan)
    errors = []
    try:
        chunks, phases, labels, inputs = load_data(Path(spec["data_directory"]), spec)
        if inputs != plan["inputs"] or any(
            [q["query_id"] for q in rows] != plan["query_membership"][phase]
            for phase, rows in phases.items()
        ):
            raise ValueError("Data/membership changed since protocol registration")
        suite, indexing, runtime = build_suite(chunks, config, list(STRATEGIES))
        if indexing["model_test_doubles"]:
            raise ValueError("Scientific pilot refuses model test doubles")
        run.update({"inputs": inputs, "indexing": indexing, "chunk_count": len(chunks)})
        synchronize = runtime.synchronize if runtime else lambda: None
        selection = phase_run(
            directory,
            "selection",
            phases["selection"],
            labels["selection"],
            suite,
            synchronize,
            spec,
            run_id,
        )
        fixed = select_fixed(selection, {q["query_id"] for q in phases["selection"]})
        fixed.update(
            {
                "frozen_at": timestamp(),
                "selection_matrix_sha256": file_hash(directory / "selection_matrix.jsonl"),
                "pilot_scoring_started": False,
            }
        )
        write_json(directory / "best_fixed_selection.json", fixed)
        pilot = phase_run(
            directory, "pilot", phases["pilot"], labels["pilot"], suite, synchronize, spec, run_id
        )
        report, replicates = summarize(
            pilot, phases["pilot"], fixed["strategy_id"], spec["bootstrap"]
        )
        report["selection"] = fixed
        report["latency_ms"] = {}
        for phase in phases:
            timings = read_jsonl(directory / f"{phase}_timings.jsonl")
            report["latency_ms"][phase] = {
                s: {
                    "p50": float(
                        np.percentile(
                            [r["milliseconds"] for r in timings if r["strategy_id"] == s], 50
                        )
                    ),
                    "p95": float(
                        np.percentile(
                            [r["milliseconds"] for r in timings if r["strategy_id"] == s], 95
                        )
                    ),
                    "sample_count": sum(r["strategy_id"] == s for r in timings),
                }
                for s in STRATEGIES
            }
        lower = report["bootstrap"]["intervals"]["oracle_gap"][0]
        signal = report["oracle_gap"] >= spec["minimum_exploratory_gap"] and lower > 0
        report["decision"] = {
            "exploratory_signal_threshold_met": signal,
            "minimum_gap": 0.03,
            "positive_lower_95_ci": lower > 0,
            "research_gate": "hold_for_verified_pool" if signal else "no_go_binary_pilot_signal",
            "router_training_authorized": False,
            "reason": "Binary incomplete unverified anchors cannot establish confirmatory headroom",
        }
        report["annotation_coverage"] = {
            "source_anchor_pairs": sum(len(v) for v in labels["pilot"].values()),
            "verified_graded_pairs": 0,
            "unjudged_top5_pairs_by_strategy": {
                s: sum(r["unjudged_at_5"] for r in pilot if r["strategy_id"] == s)
                for s in STRATEGIES
            },
            "unjudged_metric_convention": 0,
            "explicit_negative_labels": 0,
        }
        write_jsonl(directory / "oracle_per_query.jsonl", report.pop("per_query"))
        write_jsonl(directory / "bootstrap_replicates.jsonl", replicates)
        with (directory / "pilot_matrix.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(pilot[0]))
            writer.writeheader()
            writer.writerows(pilot)
        report["pooling"] = build_pool(
            Path(spec["data_directory"]),
            directory / "pilot_rankings.jsonl",
            directory / "annotation_pool.csv",
        )
        report["truncation_diagnostics"] = {
            "embedding_input_calls_truncated": suite.dense.encoder.truncated_inputs,
            "reranker_pair_calls_truncated": suite.reranker.truncated_pairs,
        }
        run["matrix_cells"] = {"selection": len(selection), "pilot": len(pilot)}
        write_json(directory / "summary.json", report)
        run["status"] = "passed"
    except Exception as exc:
        errors.append({"type": type(exc).__name__, "message": str(exc)})
        run["status"] = "failed"
    finally:
        write_jsonl(directory / "errors.jsonl", errors)
        run.update(
            {
                "finished_at": timestamp(),
                "errors": errors,
                "output_sha256": {
                    p.name: file_hash(p)
                    for p in directory.iterdir()
                    if p.is_file() and p.name != "run_manifest.json"
                },
            }
        )
        write_json(directory / "run_manifest.json", run)
    return {"status": run["status"], "run_directory": str(directory), "errors": errors}
