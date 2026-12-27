"""Authorized annotation_v2 engineering smoke: regression plus 49 unseen calibration pairs."""

import argparse
import json
import math
import random
import time
import uuid
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.common import PACKAGE, load_items
from adaptive_rag.annotation32.config import load_config
from adaptive_rag.annotation32.lan import TYPES, atomic_json, check, one
from adaptive_rag.annotation32.llm import identity
from adaptive_rag.annotation32.prompt_v2 import PROMPT, PROMPT_VERSION
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp

ROOT = Path("artifacts/annotation/stage32_extended")
INITIAL = Path("artifacts/annotation/stage32_lan/smoke/run-f1ae0bdd0504")
REGRESSION = "item-0255"
SEED = 42


def select(package=PACKAGE, initial=INITIAL):
    path, rows = load_items("calibration", package)
    original = read_json(initial / "plan.json")
    if original["items_sha256"] != file_hash(path):
        raise ValueError("Initial and extended calibration sources differ")
    excluded = set(original["selected_item_ids"])
    if len(excluded) != 10 or REGRESSION not in excluded:
        raise ValueError("Expected the approved initial ten-pair smoke")
    lookup = {r["item_id"]: r for r in rows}
    metadata_path = package / "coordinator/mapping.jsonl"
    expected = read_json(package / "manifest.json")["files_sha256"]
    if file_hash(metadata_path) != expected["coordinator/mapping.jsonl"]:
        raise ValueError("Coordinator metadata changed")
    types = {
        r["item_id"]: r["query_type"]
        for r in read_jsonl(metadata_path)
        if r["item_id"] in lookup and r["subset"] == "calibration"
    }
    if types.get(REGRESSION) != TYPES[0]:
        raise ValueError("Regression type mismatch")
    groups = defaultdict(list)
    for key in lookup:
        if key not in excluded and types.get(key) in TYPES:
            groups[types[key]].append(key)
    rng = random.Random(SEED)
    selected = [lookup[REGRESSION]]
    for kind in TYPES:
        selected.extend(
            lookup[key] for key in rng.sample(sorted(groups[kind]), 9 if kind == TYPES[0] else 10)
        )
    ids = [r["item_id"] for r in selected]
    if len(set(ids)) != 50 or set(ids) & excluded != {REGRESSION}:
        raise ValueError("Extended sample is not 1 regression plus 49 new pairs")
    return path, selected, {key: types[key] for key in ids}, original


def wilson(successes, count):
    if not count:
        return None
    z = 1.959963984540054
    proportion = successes / count
    denominator = 1 + z * z / count
    center = (proportion + z * z / (2 * count)) / denominator
    half = z * math.sqrt(proportion * (1 - proportion) / count + z * z / (4 * count**2))
    return [max(0.0, center - half / denominator), min(1.0, center + half / denominator)]


def fraction(successes, count):
    return {
        "numerator": successes,
        "denominator": count,
        "value": successes / count if count else None,
        "wilson_95_ci": wilson(successes, count),
    }


def metrics(records, expected):
    attempted = [r for r in records if r.get("attempts")]
    accepted = [r for r in attempted if r["validation_status"] == "valid"]
    traces = [t for r in attempted for t in r["attempts"]]
    schema = [t for t in traces if t.get("schema_valid")]
    latencies = [r["latency_seconds"] for r in attempted]
    errors = Counter(
        t.get("diagnostic", "unknown") for t in traces if t.get("diagnostic") != "valid"
    )
    network_errors = sum(
        n
        for k, n in errors.items()
        if k.startswith("connection_") or k in ("remote_disconnected", "network_unreachable")
    )
    result = {
        "planned_pairs": expected,
        "attempted_pairs": len(attempted),
        "accepted_pairs": len(accepted),
        "requires_human_review": sum(r["validation_status"] != "valid" for r in attempted),
        "not_attempted_pairs": expected - len(attempted),
        "completion_requests": len(traces),
        "json_validity": fraction(sum(bool(t.get("json_valid")) for t in traces), len(traces)),
        "schema_validity": fraction(len(schema), len(traces)),
        "exact_evidence_validity": fraction(
            sum(t.get("evidence_valid") is True for t in traces), len(traces)
        ),
        "evidence_given_valid_schema": fraction(
            sum(t.get("evidence_valid") is True for t in schema), len(schema)
        ),
        "first_attempt_success": fraction(
            sum(r["attempts"][0].get("diagnostic") == "valid" for r in attempted), expected
        ),
        "final_acceptance": fraction(len(accepted), expected),
        "retry_rate_pairs": fraction(sum(len(r["attempts"]) > 1 for r in attempted), expected),
        "retry_requests": sum(max(0, len(r["attempts"]) - 1) for r in attempted),
        "rejection_rate": fraction(
            sum(r["validation_status"] != "valid" for r in attempted), expected
        ),
        "mean_latency_seconds": float(np.mean(latencies)) if latencies else None,
        "median_latency_seconds": float(np.median(latencies)) if latencies else None,
        "p95_latency_seconds": float(np.percentile(latencies, 95)) if latencies else None,
        "error_counts": dict(errors),
        "network_errors": network_errors,
        "http_errors": sum(t.get("http_status") is not None for t in traces),
        "predicted_relevance_accepted_only": {
            str(k): sum(r["relevance"] == k for r in accepted) for k in range(4)
        },
        "disputed_accepted_only": sum(bool(r["disputed"]) for r in accepted),
        "semantic_accuracy": None,
    }
    for label in ("input", "output"):
        values = [t.get(label + "_tokens") for t in traces]
        result[f"total_{label}_tokens"] = (
            sum(values) if values and all(v is not None for v in values) else None
        )
        result[f"missing_{label}_usage_attempts"] = sum(v is None for v in values)
    return result


def grouped_metrics(records):
    return {
        "regression": metrics([r for r in records if r["item_id"] == REGRESSION], 1),
        "new_49": metrics([r for r in records if r["item_id"] != REGRESSION], 49),
        "all_50": metrics(records, 50),
        "notes": [
            "All completion attempts form JSON/schema/evidence denominators; "
            "API errors count as invalid.",
            "Wilson CI is descriptive binomial pair-level; "
            "it does not account for within-query dependence.",
            "Technical validity does not measure semantic accuracy. "
            "Samples differ; no significance claim.",
            "Latency includes retries/backoff and validation; "
            "excludes disk writes and resume idle time.",
        ],
    }


def run(
    config,
    resume=None,
    package=PACKAGE,
    initial=INITIAL,
    root=ROOT,
    transport=http_json,
    connector=None,
    sleep=time.sleep,
):
    config.validate()
    if (
        config.model,
        config.temperature,
        config.max_tokens,
        config.max_concurrency,
        config.timeout,
        config.max_retries,
    ) != ("google/gemma-4-e4b", 0, 512, 1, 120, 3):
        raise ValueError(
            "Extended smoke requires exactly the authorized model/generation parameters"
        )
    path, items, types, original = select(package, initial)
    spec = {
        **identity(config, path),
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": text_hash(PROMPT),
        "previous_prompt_version": original["prompt_version"],
        "previous_prompt_sha256": original["prompt_sha256"],
        "initial_run_files_sha256": {
            str(p): file_hash(p) for p in sorted(initial.rglob("*")) if p.is_file()
        },
        "seed": SEED,
        "regression_item_id": REGRESSION,
        "selected_item_ids": [r["item_id"] for r in items],
        "query_type_by_item": types,
        "selected_input_sha256": text_hash(json.dumps(items, ensure_ascii=False, sort_keys=True)),
        "code_sha256": {
            str(p): file_hash(p)
            for p in [
                Path("src/adaptive_rag/annotation32/extended.py"),
                Path("src/adaptive_rag/annotation32/lan.py"),
                Path("src/adaptive_rag/annotation32/llm.py"),
                Path("src/adaptive_rag/annotation32/prompt_v2.py"),
                Path("src/adaptive_rag/annotation32/api.py"),
                Path("src/adaptive_rag/annotation32/config.py"),
            ]
        },
        "scope": "extended_calibration_smoke_50_no_scientific_qrels",
        "validation_feedback": True,
    }
    directory = Path(resume) if resume else root / "runs" / ("extended-" + uuid.uuid4().hex[:12])
    if not directory.resolve().is_relative_to((root / "runs").resolve()):
        raise ValueError("Output must be in separate extended-smoke storage")
    if resume:
        if read_json(directory / "plan.json") != spec:
            raise ValueError("Resume identity mismatch; no requests sent")
    else:
        atomic_json(directory / "plan.json", spec)
        atomic_json(directory / "inputs.json", {"items": items})
        (directory / "prompt.txt").write_bytes(PROMPT.encode("utf-8"))
    manifest_path = directory / "run.json"
    manifest = (
        read_json(manifest_path)
        if manifest_path.exists()
        else {
            "run_id": directory.name,
            "started_at": timestamp(),
            "scientific_judgments": False,
            "human_storage_used": False,
            "model_id": config.model,
            "model_revision": config.model_revision or "unknown",
            "quantization": config.public()["quantization"],
            "lm_studio_version": config.public()["studio_version"],
            "prompt_version": PROMPT_VERSION,
            "output_mode": "schema" if config.output_mode == "auto" else config.output_mode,
        }
    )
    manifest["status"] = "started"
    atomic_json(manifest_path, manifest)
    diagnosis = check(config, transport, connector, sleep)
    atomic_json(directory / "connection.json", diagnosis)
    records = []
    if diagnosis["status"] == "passed":
        for item in items:
            target = directory / "records" / f"{item['item_id']}.json"
            if target.exists():
                record = read_json(target)
            else:
                record = one(
                    config,
                    item,
                    manifest["output_mode"],
                    transport=transport,
                    sleep=sleep,
                    prompt=PROMPT,
                    validation_feedback=True,
                )
                atomic_json(target, record)
            records.append(record)
            manifest["output_mode"] = record["effective_output_mode"]
            atomic_json(manifest_path, manifest)
            print(f"{len(records)}/50 {item['item_id']} {record['validation_status']}", flush=True)
            if record["attempts"][-1].get("diagnostic") in (
                "unauthorized",
                "forbidden",
                "model_id_mismatch",
                "model_not_loaded",
                "model_not_found",
                "secret_echo_rejected",
            ):
                break
    else:
        records = [read_json(p) for p in sorted((directory / "records").glob("*.json"))]
    summary = grouped_metrics(records)
    all_metrics = summary["all_50"]
    engineering = {
        "schema_100_percent": all_metrics["schema_validity"]["value"] == 1,
        "final_acceptance_at_least_98_percent": (all_metrics["final_acceptance"]["value"] or 0)
        >= 0.98,
        "no_network_errors": diagnosis["status"] == "passed" and all_metrics["network_errors"] == 0,
        "all_50_attempted": all_metrics["attempted_pairs"] == 50,
    }
    manifest.update(
        status="completed" if len(records) == 50 else "incomplete",
        finished_at=timestamp(),
        actual_model_id=diagnosis.get("selected_model", {}).get("id"),
        server_model_metadata=diagnosis.get("selected_model"),
        engineering_criteria=engineering,
        engineering_target_met=all(engineering.values()),
    )
    atomic_json(directory / "summary.json", summary)
    atomic_json(manifest_path, manifest)
    return {"run_directory": str(directory), **manifest, "summary": summary}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--resume", type=Path)
    a = p.parse_args()
    try:
        result = run(load_config(), a.resume)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "completed" and result["engineering_target_met"] else 2
    except (ValueError, KeyError, OSError):
        print("Extended smoke configuration/identity error; details and secrets omitted")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
