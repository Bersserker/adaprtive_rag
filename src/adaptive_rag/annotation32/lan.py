"""Allowlisted LAN diagnostics and ten-pair smoke, never scientific/human judgments."""

import argparse
import json
import os
import random
import tempfile
import time
import urllib.parse
import uuid
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

import numpy as np
from jsonschema import ValidationError, validate

from adaptive_rag.annotation.llm import SCHEMA
from adaptive_rag.annotation.store import validate_judgment
from adaptive_rag.annotation32.api import ApiError, call, connect_socket, http_json, network_code
from adaptive_rag.annotation32.common import PACKAGE, load_items
from adaptive_rag.annotation32.config import Config, load_config
from adaptive_rag.annotation32.llm import complete, estimate, identity
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp

ROOT = Path("artifacts/annotation/stage32_lan")
TYPES = (
    "exact_technical_identifier",
    "conceptual",
    "procedure_or_configuration",
    "troubleshooting",
    "comparison_or_multi_section",
)


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode(
        "utf-8"
    )
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def select(package=PACKAGE):
    path, items = load_items("calibration", package)
    lookup = {r["item_id"]: r for r in items}
    groups = defaultdict(list)
    mapping = read_jsonl(package / "coordinator/mapping.jsonl")
    for r in mapping:
        if r["item_id"] in lookup:
            if r["subset"] != "calibration" or r["query_type"] not in TYPES:
                raise ValueError("Invalid calibration-only metadata")
            groups[r["query_type"]].append(r["item_id"])
    rng = random.Random(42)
    selected, types = [], {}
    for kind in TYPES:
        ids = sorted(groups[kind])
        if len(set(ids)) != len(ids) or len(ids) < 2:
            raise ValueError("Need at least two unique calibration pairs per query type")
        for item_id in rng.sample(ids, 2):
            selected.append(lookup[item_id])
            types[item_id] = kind
    return path, selected, types


def tcp_probe(config: Config, connector=None):
    parsed = urllib.parse.urlsplit(config.url("models"))
    started = time.perf_counter()
    try:
        connect = connector or (lambda address, timeout: connect_socket(config, address, timeout))
        with connect((parsed.hostname, parsed.port or 80), timeout=min(config.timeout, 10)):
            return {"status": "passed", "seconds": time.perf_counter() - started}
    except OSError as exc:
        return {
            "status": "failed",
            "code": network_code(exc),
            "seconds": time.perf_counter() - started,
        }


def check(config, transport=http_json, connector=None, sleep=time.sleep):
    config.validate()
    result = {
        "timestamp": timestamp(),
        "requested_model": config.model,
        "base_url": config.base_url,
        "connection_mode": config.mode,
        "network_interface": config.network_interface,
        "tcp": tcp_probe(config, connector),
        "status": "failed",
        "generation_calls": 0,
    }
    if result["tcp"]["status"] != "passed":
        result["diagnostic"] = result["tcp"]["code"]
        return result
    started = time.perf_counter()
    try:
        response = call(config, "models", transport=transport, sleep=sleep)
        rows = response.get("data")
        if not isinstance(rows, list) or any(
            not isinstance(r, dict) or not isinstance(r.get("id"), str) for r in rows
        ):
            raise ApiError(code="invalid_json")
        if config.api_key and config.api_key in json.dumps(response):
            raise ApiError(code="secret_echo_rejected")
        result["available_models"] = [r["id"] for r in rows]
        if config.model not in result["available_models"]:
            result["diagnostic"] = "model_not_loaded" if not rows else "model_id_mismatch"
        else:
            result["status"] = "passed"
            result["selected_model"] = next(r for r in rows if r["id"] == config.model)
            result["diagnostic"] = "tcp_and_models_passed_post_checked_by_smoke"
    except ApiError as exc:
        result.update(diagnostic=exc.code, http_status=exc.status)
    result["models_wall_seconds"] = time.perf_counter() - started
    return result


def observe(response, item, config):
    observation = {
        "response_received": True,
        "json_valid": False,
        "schema_valid": False,
        "evidence_valid": None,
        "diagnostic": "invalid_json",
        "response_model": response.get("model"),
    }
    usage = response.get("usage") or {}
    for key, source in (("input_tokens", "prompt_tokens"), ("output_tokens", "completion_tokens")):
        v = usage.get(source)
        observation[key] = v if type(v) is int and v >= 0 else None
    try:
        choice = response["choices"][0]
        content = choice["message"]["content"]
        content.encode("utf-8", errors="strict")
        if config.api_key and config.api_key in content:
            return {"response_received": True, "diagnostic": "secret_echo_rejected"}
        observation["content"] = content
        obj = json.loads(content)
        observation["json_valid"] = True
        validate(obj, SCHEMA)
        observation["schema_valid"] = True
        observation["evidence_valid"] = bool(
            obj["evidence"].strip() and obj["evidence"] in item["chunk_text"]
        )
        if not observation["evidence_valid"]:
            observation["diagnostic"] = "invalid_evidence"
        elif response.get("model") != config.model:
            observation["diagnostic"] = "model_id_mismatch"
        elif choice.get("finish_reason") != "stop":
            observation["diagnostic"] = "truncated_or_refused_output"
        else:
            validate_judgment(item, obj)
            observation["diagnostic"] = "valid"
    except UnicodeError:
        observation["diagnostic"] = "invalid_utf8"
    except ValidationError:
        observation["diagnostic"] = "invalid_schema"
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        pass
    return observation


def one(
    config,
    item,
    requested_mode,
    previous=None,
    transport=http_json,
    sleep=time.sleep,
    *,
    prompt=None,
    validation_feedback=False,
):
    traces = list(previous.get("attempts", [])) if previous else []
    mode = requested_mode
    feedback_messages = []
    started = time.perf_counter()
    record = {
        **item,
        "validation_status": "failed",
        "relevance": None,
        "evidence": None,
        "rationale": None,
        "disputed": None,
        "smoke_only": True,
        "attempts": traces,
    }
    for attempt in range(config.max_retries + 1):
        if validation_feedback and traces:
            from adaptive_rag.annotation32.prompt_v2 import feedback

            feedback_messages.append(
                feedback(traces[-1].get("diagnostic", "invalid_model_response"), len(traces))
            )
        trace = {"attempt": len(traces) + 1, "output_mode": mode, "response_received": False}
        if validation_feedback:
            trace["feedback_messages"] = list(feedback_messages)
        traces.append(trace)

        def tracked(c, route, payload, trace=trace):
            start = time.perf_counter()
            trace["request_sha256"] = text_hash(
                json.dumps(payload, ensure_ascii=False, sort_keys=True)
            )
            try:
                response = transport(c, route, payload)
                trace.update(observe(response, item, config))
                return response
            except ApiError as exc:
                trace.update(diagnostic=exc.code, http_status=exc.status)
                raise
            finally:
                trace["seconds"] = time.perf_counter() - start

        try:
            options = {}
            if prompt is not None:
                options["prompt"] = prompt
            if validation_feedback:
                options["feedback_messages"] = feedback_messages
            result = complete(replace(config, max_retries=0), item, mode, tracked, sleep, **options)
            record.update(result["judgment"], validation_status="valid", result=result)
            break
        except ApiError as exc:
            if (
                config.output_mode == "auto"
                and mode == "schema"
                and exc.status in (400, 422)
                and exc.code in ("http_error", "structured_output_unsupported")
            ):
                mode = "validated_json"
                trace["fallback"] = "native_schema_rejected_use_locally_validated_json"
            elif exc.status in (401, 403, 404) or exc.code in (
                "context_length_exceeded",
                "model_not_loaded",
                "model_not_found",
                "secret_echo_rejected",
                "redirect_or_invalid_request",
            ):
                break
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, ValidationError):
            trace.setdefault("diagnostic", "invalid_model_response")
            if trace["diagnostic"] in ("model_id_mismatch", "secret_echo_rejected"):
                break
        if attempt < config.max_retries:
            sleep(min(2**attempt, 8))
    if validation_feedback and record["validation_status"] != "valid":
        record["validation_status"] = "requires_human_review"
    record["effective_output_mode"] = mode
    record["latency_seconds"] = (
        (previous.get("latency_seconds", 0) if previous else 0) + time.perf_counter() - started
    )
    record["retry_requests"] = max(0, len(traces) - 1)
    record["saved_at"] = timestamp()
    if record.get("result"):
        r = record["result"]
        r["wall_seconds"] = record["latency_seconds"]
        for label in ("input", "output"):
            values = [t.get(f"{label}_tokens") for t in traces]
            r[f"billed_{label}_tokens"] = (
                sum(values) if all(v is not None for v in values) else None
            )
        r["output_tokens_per_wall_second"] = (
            r["output_tokens"] / r["wall_seconds"] if r["output_tokens"] is not None else None
        )
    return record


def summarize(records, config, expected=10):
    attempted = [r for r in records if r.get("attempts")]
    valid = [r for r in attempted if r["validation_status"] == "valid"]
    traces = [t for r in attempted for t in r["attempts"]]
    responses = [t for t in traces if t.get("response_received")]
    evidence = [t for t in responses if t.get("schema_valid")]
    latency = [r["latency_seconds"] for r in attempted]
    perf = estimate([r["result"] for r in valid], config)
    if perf.get("forecasts"):
        base = perf["forecasts"]["252"]
        for n in (264, 1511):
            perf["forecasts"][str(n)] = {
                k: v / 252 * n if v is not None else None for k, v in base.items()
            }

    def mean_tokens(field):
        numbers = [r["result"][field] for r in valid if r["result"].get(field) is not None]
        return {
            "mean": float(np.mean(numbers)) if numbers else None,
            "reported_pairs": len(numbers),
        }

    return {
        "expected_pairs": expected,
        "attempted_pairs": len(attempted),
        "successful_pairs": len(valid),
        "failed_pairs": len(attempted) - len(valid),
        "not_attempted_pairs": expected - len(attempted),
        "http_requests": len(traces),
        "http_request_scope": "chat/completions POST attempts; GET diagnostics stored separately",
        "latency_scope": (
            "HTTP, validation and retry/backoff; excludes disk writes and idle time between resumes"
        ),
        "retry_requests": sum(r["retry_requests"] for r in attempted),
        "failed_completion_attempts": sum(t.get("diagnostic") != "valid" for t in traces),
        "json_valid_fraction_per_response": sum(t.get("json_valid", False) for t in responses)
        / len(responses)
        if responses
        else None,
        "json_response_denominator": len(responses),
        "evidence_valid_fraction_per_schema_valid_response": sum(
            t["evidence_valid"] for t in evidence
        )
        / len(evidence)
        if evidence
        else None,
        "evidence_response_denominator": len(evidence),
        "mean_latency_seconds_all_attempted": float(np.mean(latency)) if latency else None,
        "median_latency_seconds_all_attempted": float(np.median(latency)) if latency else None,
        "p95_latency_seconds_all_attempted": float(np.percentile(latency, 95)) if latency else None,
        "p95_limit": (
            "At most ten pairs: descriptive engineering percentile; "
            "not a reliable online tail estimate"
        ),
        "input_tokens_successful_pairs": mean_tokens("input_tokens"),
        "output_tokens_successful_pairs": mean_tokens("output_tokens"),
        "performance_valid_pairs": perf,
        "error_counts": dict(
            Counter(t["diagnostic"] for t in traces if t.get("diagnostic") != "valid")
        ),
        "scientific_relevance_accuracy": None,
        "warning": (
            "JSON/evidence validity is not semantic relevance correctness; "
            "forecasts from successful pairs are optimistic if failures occurred"
        ),
    }


def smoke(
    config,
    resume=None,
    package=PACKAGE,
    root=ROOT,
    transport=http_json,
    connector=None,
    sleep=time.sleep,
):
    config.validate()
    if config.temperature != 0 or config.max_tokens != 512 or config.max_concurrency != 1:
        raise ValueError("Authorized smoke requires temperature0/max_tokens512/concurrency1")
    path, items, types = select(package)
    specification = {
        **identity(config, path),
        "selected_item_ids": [r["item_id"] for r in items],
        "query_type_by_item": types,
        "seed": 42,
        "pairs_per_type": 2,
        "selected_input_sha256": text_hash(json.dumps(items, ensure_ascii=False, sort_keys=True)),
        "scope": "calibration_10_smoke_only_no_scientific_qrels",
        "code_sha256": {
            str(p): file_hash(p)
            for p in (
                Path("src/adaptive_rag/annotation32/lan.py"),
                Path("src/adaptive_rag/annotation32/api.py"),
                Path("src/adaptive_rag/annotation32/config.py"),
                Path("src/adaptive_rag/annotation32/llm.py"),
            )
        },
    }
    directory = Path(resume) if resume else root / "smoke" / ("run-" + uuid.uuid4().hex[:12])
    if not directory.resolve().is_relative_to((root / "smoke").resolve()):
        raise ValueError("Smoke output must stay under its separate smoke directory")
    plan_path = directory / "plan.json"
    if resume:
        if read_json(plan_path) != specification:
            raise ValueError("Smoke resume identity changed; no requests sent")
    else:
        atomic_json(plan_path, specification)
        atomic_json(directory / "inputs.json", {"items": items})
    manifest_path = directory / "run.json"
    manifest = (
        read_json(manifest_path)
        if manifest_path.exists()
        else {
            "run_id": directory.name,
            "started_at": timestamp(),
            "model_id": config.model,
            "model_revision": config.model_revision or "unknown",
            "quantization": config.public()["quantization"],
            "lm_studio_version": config.public()["studio_version"],
            "output_mode": "schema" if config.output_mode == "auto" else config.output_mode,
            "scientific_judgments": False,
            "human_storage_used": False,
        }
    )
    manifest["status"] = "started"
    atomic_json(manifest_path, manifest)
    diagnosis = check(config, transport, connector, sleep)
    atomic_json(directory / "connection.json", diagnosis)
    manifest["actual_model_id"] = diagnosis.get("selected_model", {}).get("id")
    manifest["server_model_metadata"] = diagnosis.get("selected_model")
    records = []
    if diagnosis["status"] == "passed":
        for item in items:
            dest = directory / "records" / f"{item['item_id']}.json"
            prior = read_json(dest) if dest.exists() else None
            if prior and prior["validation_status"] == "valid":
                records.append(prior)
                manifest["output_mode"] = prior["effective_output_mode"]
                continue
            record = one(config, item, manifest["output_mode"], prior, transport, sleep)
            atomic_json(dest, record)
            records.append(record)
            manifest["output_mode"] = record["effective_output_mode"]
            atomic_json(manifest_path, manifest)
            if record["validation_status"] != "valid" and record["attempts"][-1].get(
                "diagnostic"
            ) in (
                "unauthorized",
                "forbidden",
                "model_id_mismatch",
                "model_not_loaded",
                "model_not_found",
                "connection_refused",
                "connection_timeout",
                "network_unreachable",
            ):
                break
    else:
        records = [read_json(p) for p in sorted((directory / "records").glob("*.json"))]
    summary = summarize(records, config)
    manifest.update(
        status="passed" if summary["successful_pairs"] == 10 else "incomplete",
        finished_at=timestamp(),
        summary=summary,
        connection_status=diagnosis["status"],
    )
    atomic_json(manifest_path, manifest)
    atomic_json(directory / "summary.json", summary)
    lines = [
        "# LAN calibration smoke",
        "",
        "Run: " + directory.name,
        "Status: " + manifest["status"],
        "",
        "| Item | Status | Relevance | Seconds | Retries |",
        "| --- | --- | --- | --- | --- |",
    ]
    by_id = {r["item_id"]: r for r in records}
    for item in items:
        r = by_id.get(item["item_id"])
        lines.append(
            "| "
            + " | ".join(
                map(
                    str,
                    (
                        item["item_id"],
                        r["validation_status"] if r else "not_attempted",
                        r["relevance"] if r else "unknown",
                        r["latency_seconds"] if r else "unknown",
                        r["retry_requests"] if r else 0,
                    ),
                )
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "Technical validity does not establish semantic relevance correctness.",
            "",
            "```json",
            json.dumps(summary, ensure_ascii=False, indent=2),
            "```",
        ]
    )
    (directory / "REPORT.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    return {"run_directory": str(directory), **manifest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "smoke", "plan", "calibration"))
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    if args.command == "calibration":
        parser.exit(2, "Mass calibration is not authorized in this iteration; use llm-smoke\n")
    if args.command == "plan":
        path, items, types = select()
        atomic_json(
            ROOT / "selection.json",
            {
                "seed": 42,
                "source_sha256": file_hash(path),
                "item_ids": [r["item_id"] for r in items],
                "query_type_by_item": types,
            },
        )
        print(json.dumps(read_json(ROOT / "selection.json"), indent=2))
        return 0
    try:
        config = load_config()
        if not Path(".env").exists() and config.mode == "local" and not config.model:
            raise ValueError("Configure the actual LAN endpoint in a local .env")
        if args.command == "check":
            result = check(config)
            directory = ROOT / "checks" / ("check-" + uuid.uuid4().hex[:12])
            atomic_json(directory / "connection.json", result)
            print(json.dumps({"report": str(directory / "connection.json"), **result}, indent=2))
            return 0 if result["status"] == "passed" else 2
        result = smoke(config, args.resume)
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "passed" else 2
    except (ValueError, OSError, KeyError):
        result = {
            "status": "not_configured_or_invalid",
            "diagnostic": (
                "Set an explicit private IPv4, matching allowlist/port and model in .env; "
                "no key is printed"
            ),
        }
        atomic_json(ROOT / "last_configuration_error.json", result)
        print(json.dumps(result))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
