"""Full 252-pair LLM calibration; aggregate stdout and separate model-only storage."""

import argparse
import fcntl
import json
import subprocess
import time
import uuid
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation.store import Store, item_hash, validate_judgment
from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.common import PACKAGE, load_items
from adaptive_rag.annotation32.extended import metrics
from adaptive_rag.annotation32.lan import atomic_json, check, one
from adaptive_rag.annotation32.llm import identity
from adaptive_rag.annotation32.prompt_v2 import PROMPT, PROMPT_VERSION
from adaptive_rag.data.io import file_hash, read_json, text_hash, timestamp

ROOT = Path("artifacts/annotation/stage32_calibration")
PINNED = Path("artifacts/annotation/stage32_extended/runs/extended-17c8d554a5eb")
REVIEWER = "llm-calibration"
SYSTEMIC = {
    "unauthorized",
    "forbidden",
    "model_id_mismatch",
    "model_not_loaded",
    "model_not_found",
    "secret_echo_rejected",
    "redirect_or_invalid_request",
    "connection_unavailable",
    "connection_timeout",
    "connection_refused",
    "network_unreachable",
    "remote_disconnected",
    "not_found",
    "server_error",
    "service_unavailable",
}


def atomic_text(path, text):
    # Same atomic primitive as JSON, but preserve compatible JSONL content.
    import os
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(text.encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def specification(config, package=PACKAGE):
    config.validate()
    if (
        config.model,
        config.temperature,
        config.max_tokens,
        config.max_concurrency,
        config.timeout,
        config.max_retries,
    ) != ("google/gemma-4-e4b", 0, 512, 1, 120, 3):
        raise ValueError("Only the approved calibration generation parameters are allowed")
    pinned = read_json(PINNED / "plan.json")
    for name, digest in pinned["code_sha256"].items():
        if file_hash(Path(name)) != digest:
            raise ValueError("Approved prompt/retry/transport code changed")
    for key in ("base_url", "allowed_host", "allowed_port", "network_interface"):
        if config.public()[key] != pinned["config"][key]:
            raise ValueError("Approved network configuration changed")
    path, items = load_items("calibration", package)
    if len(items) != 252 or len({r["item_id"] for r in items}) != 252:
        raise ValueError("Exactly the existing 252 calibration pairs are authorized")
    info = identity(config, path)
    info.update(prompt_version=PROMPT_VERSION, prompt_sha256=text_hash(PROMPT))
    for key in (
        "items_sha256",
        "prompt_version",
        "prompt_sha256",
        "schema_sha256",
        "guidelines_version",
        "guidelines_sha256",
    ):
        if info[key] != pinned[key]:
            raise ValueError("Frozen dataset/prompt/schema/guidelines mismatch")
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    code = [
        "src/adaptive_rag/annotation32/calibration.py",
        "src/adaptive_rag/annotation/store.py",
        "src/adaptive_rag/annotation/llm.py",
        "src/adaptive_rag/annotation32/common.py",
        "Makefile",
        *pinned["code_sha256"],
    ]
    return (
        path,
        items,
        {
            **info,
            "subset": "calibration",
            "expected_pairs": 252,
            "membership": [r["item_id"] for r in items],
            "annotation_package_manifest_sha256": file_hash(package / "manifest.json"),
            "code_revision": revision,
            "working_tree_code_hashes": {name: file_hash(Path(name)) for name in code},
            "effective_output_mode": "schema",
            "validation_feedback": "unchanged_annotation_v2",
            "smoke_judgments_reused": False,
            "human_storage_used": False,
            "scope": "LLM_calibration_only_no_audit_production_test_or_oracle",
        },
    )


def save_accepted(store, item, record, spec, run_id):
    if record["validation_status"] != "valid":
        return
    validate_judgment(item, record)
    existing = store.latest(REVIEWER).get(item["item_id"])
    if existing:
        if existing.get("run_id") != run_id or any(
            existing[k] != record[k] for k in ("relevance", "evidence", "rationale", "disputed")
        ):
            raise ValueError("Checkpoint and accepted-store mismatch")
        return
    store.save(
        REVIEWER,
        item,
        {
            **{k: record[k] for k in ("relevance", "evidence", "rationale", "disputed")},
            "run_id": run_id,
            "annotation_status": "accepted",
            "model_name": spec["config"]["model"],
            "model_revision": spec["config"]["model_revision"] or "unknown",
            "prompt_version": spec["prompt_version"],
            "prompt_sha256": spec["prompt_sha256"],
            "schema_sha256": spec["schema_sha256"],
            "guidelines_sha256": spec["guidelines_sha256"],
            "generation_identity": {
                k: spec[k]
                for k in (
                    "config",
                    "config_sha256",
                    "prompt_version",
                    "prompt_sha256",
                    "schema_sha256",
                    "guidelines_version",
                    "guidelines_sha256",
                    "effective_output_mode",
                )
            },
            "latency_seconds": record["latency_seconds"],
            "retry_requests": record["retry_requests"],
            "usage": {
                key: record["result"].get(key)
                for key in (
                    "input_tokens",
                    "output_tokens",
                    "billed_input_tokens",
                    "billed_output_tokens",
                )
            },
        },
    )


def exports(directory, store, records, spec):
    folder = directory / "exports"
    accepted = folder / "llm-calibration.jsonl"
    atomic_text(accepted, store.export(REVIEWER))
    rejected = [r for r in records if r["validation_status"] == "requires_human_review"]
    atomic_text(
        folder / "requires_human_review.jsonl",
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rejected),
    )
    atomic_json(
        folder / "manifest.json",
        {
            "dataset_sha256": spec["items_sha256"],
            "expected_pairs": 252,
            "accepted_pairs": len(store.latest(REVIEWER)),
            "requires_human_review": len(rejected),
            "pending_pairs": 252 - len(records),
            "accepted_export_sha256": file_hash(accepted),
            "review_export_sha256": file_hash(folder / "requires_human_review.jsonl"),
            "accepted_source": "llm",
            "not_human_ground_truth": True,
            "visibility": "coordinator_only_until_independent_human_completion",
            "null_grade_cases_excluded_from_comparison_export_and_preserved_separately": True,
        },
    )


def run(
    config,
    resume=None,
    package=PACKAGE,
    root=ROOT,
    transport=http_json,
    connector=None,
    sleep=time.sleep,
):
    path, items, spec = specification(config, package)
    directory = Path(resume) if resume else root / "runs" / ("calibration-" + uuid.uuid4().hex[:12])
    if not directory.resolve().is_relative_to((root / "runs").resolve()):
        raise ValueError("Calibration must use its dedicated storage")
    directory.mkdir(parents=True, exist_ok=bool(resume))
    with (directory / "run.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("This calibration run is already active") from None
        plan_path = directory / "plan.json"
        if resume:
            prior = read_json(plan_path)
            if prior["specification"] != spec:
                raise ValueError("Resume identity mismatch; no requests sent")
            plan = prior
        else:
            plan = {"run_id": directory.name, "created_at": timestamp(), "specification": spec}
            atomic_json(plan_path, plan)
            atomic_text(directory / "prompt.txt", PROMPT)
        manifest_path = directory / "run.json"
        manifest = (
            read_json(manifest_path)
            if manifest_path.exists()
            else {
                "run_id": directory.name,
                "started_at": timestamp(),
                "active_wall_seconds": 0,
                "sessions": [],
                "status": "started",
                "human_storage_used": False,
                "scientific_qrels_created": False,
                "smoke_judgments_reused": False,
                "model_id": config.model,
                "model_revision": config.model_revision or "unknown",
                "quantization": config.public()["quantization"],
                "lm_studio_version": config.public()["studio_version"],
            }
        )
        session_start = time.perf_counter()
        prior_active = manifest["active_wall_seconds"]
        for previous in manifest["sessions"]:
            if previous.get("status") == "running":
                previous["status"] = "interrupted_at_last_checkpoint"
                previous["unmeasured_tail_time"] = True
        session = {
            "started_at": timestamp(),
            "post_attempts_this_session": 0,
            "wall_seconds": 0,
            "status": "running",
        }
        manifest["sessions"].append(session)
        manifest["status"] = "running"
        atomic_json(manifest_path, manifest)
        diagnosis = check(config, transport, connector, sleep)
        atomic_json(directory / f"connection-{len(manifest['sessions'])}.json", diagnosis)
        manifest["actual_model_id"] = diagnosis.get("selected_model", {}).get("id")
        manifest["server_model_metadata"] = diagnosis.get("selected_model")
        store = Store(directory / "judgments", "llm", file_hash(path))
        records = []
        # Read all durable records first; do not duplicate accepted or exhausted cases.
        for item in items:
            target = directory / "records" / f"{item['item_id']}.json"
            if target.exists():
                record = read_json(target)
                if (
                    any(record.get(k) != value for k, value in item.items())
                    or record.get("run_id") != directory.name
                ):
                    raise ValueError("Durable record identity mismatch")
                if record["validation_status"] not in ("valid", "requires_human_review"):
                    raise ValueError("Unknown checkpoint state")
                save_accepted(store, item, record, spec, directory.name)
                records.append(record)
        terminal = {r["item_id"] for r in records}
        if diagnosis["status"] == "passed":
            for item in items:
                if item["item_id"] in terminal:
                    continue
                record = one(
                    replace(config, output_mode="schema"),
                    item,
                    "schema",
                    transport=transport,
                    sleep=sleep,
                    prompt=PROMPT,
                    validation_feedback=True,
                )
                record.update(
                    smoke_only=False,
                    judgment_source="llm",
                    run_id=directory.name,
                    item_sha256=item_hash(item),
                    annotation_phase="calibration",
                )
                atomic_json(directory / "records" / f"{item['item_id']}.json", record)
                records.append(record)
                session["post_attempts_this_session"] += len(record["attempts"])
                save_accepted(store, item, record, spec, directory.name)
                progress = {
                    "processed_pairs": len(records),
                    "accepted_pairs": sum(r["validation_status"] == "valid" for r in records),
                    "requires_human_review": sum(
                        r["validation_status"] != "valid" for r in records
                    ),
                }
                atomic_json(directory / "progress.json", progress)
                session["wall_seconds"] = time.perf_counter() - session_start
                manifest["active_wall_seconds"] = prior_active + session["wall_seconds"]
                atomic_json(manifest_path, manifest)
                if len(records) % 25 == 0 or len(records) == 252:
                    print(json.dumps(progress), flush=True)
                last = record["attempts"][-1]
                if last.get("diagnostic") in SYSTEMIC or last.get("http_status") in (400, 404, 422):
                    # Per-pair context limits can be reviewed while other pairs continue.
                    if last.get("diagnostic") != "context_length_exceeded":
                        break
        summary = metrics(records, 252)
        summary["production_forecast_seconds"] = (
            summary["mean_latency_seconds"] * 1511 if records else None
        )
        summary["forecast_note"] = (
            "Serial engineering extrapolation with observed retries; "
            "excludes human review and does not authorize production"
        )
        exports(directory, store, records, spec)
        session.update(
            finished_at=timestamp(),
            wall_seconds=time.perf_counter() - session_start,
            status="finished",
        )
        manifest["active_wall_seconds"] = prior_active + session["wall_seconds"]
        manifest.update(
            status="completed" if len(records) == 252 else "incomplete",
            finished_at=timestamp(),
            connection_status=diagnosis["status"],
            summary=summary,
            llm_export=str(directory / "exports/llm-calibration.jsonl"),
            awaiting_independent_human_annotation=True,
        )
        atomic_json(directory / "summary.json", summary)
        atomic_json(manifest_path, manifest)
        return {"run_directory": str(directory), **manifest}


def main():
    from adaptive_rag.annotation32.config import load_config

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--resume", type=Path)
    args = p.parse_args()
    try:
        result = run(load_config(), args.resume)
        # Aggregate report only: no per-item grades, evidence, rationale or semantic guesses.
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] == "completed" else 2
    except (ValueError, KeyError, OSError):
        p.exit(
            2, "Calibration prerequisites/checkpoint/storage failed; sensitive details omitted\n"
        )


if __name__ == "__main__":
    raise SystemExit(main())
