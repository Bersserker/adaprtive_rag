"""Calibration preflight and checkpointed drafts built on the existing rubric/schema/Store."""

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from jsonschema import ValidationError, validate

from adaptive_rag.annotation.llm import PROMPT, PROMPT_VERSION, SCHEMA
from adaptive_rag.annotation.store import Store, item_hash, validate_judgment
from adaptive_rag.annotation32.api import ApiError, call, http_json
from adaptive_rag.annotation32.common import GUIDELINES, PACKAGE, WORK, load_items, save_json
from adaptive_rag.annotation32.config import Config
from adaptive_rag.data.io import file_hash, read_json, text_hash


def config_hash(config: Config) -> str:
    return text_hash(json.dumps(config.public(), sort_keys=True))


def identity(config: Config, items_path: Path) -> dict:
    return {
        "config": config.public(),
        "config_sha256": config_hash(config),
        "items_sha256": file_hash(items_path),
        "prompt_version": PROMPT_VERSION,
        "prompt_sha256": text_hash(PROMPT),
        "schema_sha256": text_hash(json.dumps(SCHEMA, sort_keys=True)),
        "guidelines_version": "3.1-v1",
        "guidelines_sha256": file_hash(GUIDELINES),
    }


def models(config: Config, transport=http_json, sleep=time.sleep) -> dict:
    response = call(config, "models", transport=transport, sleep=sleep)
    data = response.get("data")
    if (
        not isinstance(data, list)
        or not data
        or any(not isinstance(r.get("id"), str) for r in data)
    ):
        raise ValueError("Invalid /models response")
    return {
        "model_ids": [r["id"] for r in data],
        "selected_model_available": config.model in [r["id"] for r in data],
        "revision_verifiable_via_models": False,
    }


def complete(
    config: Config,
    item: dict,
    mode: str,
    transport=http_json,
    sleep=time.sleep,
    *,
    prompt=PROMPT,
    feedback_messages=(),
) -> dict:
    start = time.perf_counter()
    payload = {
        "model": config.model,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "messages": [
            {"role": "system", "content": prompt + "\nJSON Schema: " + json.dumps(SCHEMA)},
            {"role": "user", "content": json.dumps(item, ensure_ascii=False)},
        ],
    }
    payload["messages"].extend({"role": "user", "content": text} for text in feedback_messages)
    if mode == "schema":
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "relevance_judgment", "strict": True, "schema": SCHEMA},
        }
    response = call(config, "chat/completions", payload, transport=transport, sleep=sleep)
    if response.get("model") != config.model:
        raise ValueError("Server returned a different model identifier")
    choice = response["choices"][0]
    if choice.get("finish_reason") != "stop":
        raise ValueError("Truncated/refused response; increase budget or configure reasoning mode")
    content = choice["message"]["content"]
    # Strict JSON only; never strip thinking or reconstruct a malformed response.
    content.encode("utf-8", errors="strict")
    judgment = json.loads(content)
    validate(judgment, SCHEMA)
    validate_judgment(item, judgment)
    if config.api_key and config.api_key in json.dumps(judgment, ensure_ascii=False):
        raise ValueError("Secret echo rejected")
    elapsed = time.perf_counter() - start
    usage = response.get("usage") or {}

    def token(name):
        v = usage.get(name)
        return v if type(v) is int and v >= 0 else None

    output = token("completion_tokens")
    return {
        "item_id": item["item_id"],
        "judgment": judgment,
        "wall_seconds": elapsed,
        "input_tokens": token("prompt_tokens"),
        "output_tokens": output,
        "output_tokens_per_wall_second": output / elapsed
        if output is not None and elapsed
        else None,
        "decoder_tokens_per_second": None,
        "rate_note": (
            "End-to-end output token rate includes prompt evaluation/HTTP; "
            "decoder rate not supplied by standard API"
        ),
        "output_mode": mode,
        "server_model": response["model"],
        "system_fingerprint": response.get("system_fingerprint"),
    }


def robust_complete(config, item, mode, transport=http_json, sleep=time.sleep):
    started = time.perf_counter()
    attempts_usage = []

    def tracked_transport(current_config, route, payload):
        try:
            response = transport(current_config, route, payload)
        except Exception:
            attempts_usage.append(None)
            raise
        usage = response.get("usage") or {}
        values = [usage.get("prompt_tokens"), usage.get("completion_tokens")]
        attempts_usage.append(values if all(type(v) is int and v >= 0 for v in values) else None)
        return response

    # HTTP retry is handled inside call; validation errors also receive bounded retries.
    for attempt in range(config.max_retries + 1):
        try:
            result = complete(config, item, mode, tracked_transport, sleep)
            result["wall_seconds"] = time.perf_counter() - started
            result["validation_attempts"] = attempt + 1
            result["http_attempts"] = len(attempts_usage)
            result["billed_input_tokens"] = (
                sum(v[0] for v in attempts_usage)
                if all(v is not None for v in attempts_usage)
                else None
            )
            result["billed_output_tokens"] = (
                sum(v[1] for v in attempts_usage)
                if all(v is not None for v in attempts_usage)
                else None
            )
            tokens = result["output_tokens"]
            result["output_tokens_per_wall_second"] = (
                tokens / result["wall_seconds"] if tokens is not None else None
            )
            return result
        except ApiError:
            raise
        except (ValueError, KeyError, IndexError, TypeError, ValidationError):
            if attempt == config.max_retries:
                raise ValueError("Invalid JSON/schema/evidence/model/UTF-8 response") from None
            sleep(min(2**attempt, 8))
    raise RuntimeError("Unreachable")


def estimate(rows: list[dict], config: Config) -> dict:
    if not rows:
        return {"mean_pair_seconds": None, "forecasts": None}
    mean = sum(r["wall_seconds"] for r in rows) / len(rows)
    result = {
        "measured_pairs": len(rows),
        "mean_pair_seconds": mean,
        "mean_output_tokens_per_wall_second": None,
        "decoder_tokens_per_second": None,
        "forecasts": {},
    }
    rates = [
        r["output_tokens_per_wall_second"]
        for r in rows
        if r["output_tokens_per_wall_second"] is not None
    ]
    if rates:
        result["mean_output_tokens_per_wall_second"] = sum(rates) / len(rates)
    for n in (252, 2027):
        input_tokens = (
            sum(r.get("billed_input_tokens", r["input_tokens"]) for r in rows) / len(rows) * n
            if all(r.get("billed_input_tokens", r["input_tokens"]) is not None for r in rows)
            else None
        )
        output_tokens = (
            sum(r.get("billed_output_tokens", r["output_tokens"]) for r in rows) / len(rows) * n
            if all(r.get("billed_output_tokens", r["output_tokens"]) is not None for r in rows)
            else None
        )
        cost = (
            (input_tokens * config.input_price + output_tokens * config.output_price) / 1e6
            if input_tokens is not None
            and output_tokens is not None
            and config.input_price is not None
            and config.output_price is not None
            else None
        )
        result["forecasts"][str(n)] = {
            "serial_seconds": mean * n,
            "ideal_parallel_seconds_lower_bound": mean * n / config.max_concurrency,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": cost,
        }
    result["limitation"] = (
        "Small engineering sample, variable lengths/warmup/retries; "
        "not a measured full-run time or an instruction to run production; prices unknown => null"
    )
    return result


def preflight(
    config: Config,
    output: Path,
    limit=5,
    models_only=False,
    package: Path = PACKAGE,
    transport=http_json,
    sleep=time.sleep,
) -> dict:
    if output.exists():
        raise ValueError("Choose a fresh preflight path")
    if not 1 <= limit <= 10:
        raise ValueError("Preflight supports at most ten calibration examples")
    config.validate()
    report = {
        "status": "unavailable",
        "config_sha256": config_hash(config),
        "endpoint_mode": config.mode,
        "subset": "calibration",
        "examples": [],
    }
    try:
        report["models"] = models(config, transport, sleep)
        if models_only:
            report["status"] = "models_only"
            return report
        if not config.model or not report["models"]["selected_model_available"]:
            raise ValueError("Set OPENAI_MODEL to an exact id returned by /models")
        if not config.model_revision or config.model_revision.startswith("REPLACE"):
            raise ValueError("Pin OPENAI_MODEL_REVISION (actual weight hash/provider revision)")
        path, items = load_items("calibration", package)
        report["identity"] = identity(config, path)
        mode = "schema" if config.output_mode == "auto" else config.output_mode
        for item in items[:limit]:
            try:
                result = robust_complete(config, item, mode, transport, sleep)
            except ApiError as exc:
                if config.output_mode != "auto" or mode != "schema" or exc.status not in (400, 422):
                    raise
                mode = "validated_json"
                report["fallback_reason"] = (
                    "Native schema request rejected HTTP400/422; "
                    "locally validated JSON mode selected explicitly in report"
                )
                # Restart all examples under the same effective generation mode.
                report["examples"] = []
                break
            report["examples"].append(result)
        if mode == "validated_json" and not report["examples"]:
            report["examples"] = [
                robust_complete(config, r, mode, transport, sleep) for r in items[:limit]
            ]
        report.update(
            status="passed",
            effective_output_mode=mode,
            performance=estimate(report["examples"], config),
            model_revision_claim="Operator-pinned; /models does not attest weight content",
            utf8_validated=True,
            evidence_validated=True,
        )
        return report
    except (ApiError, ValueError, KeyError, IndexError, TypeError) as exc:
        report["error_type"] = type(exc).__name__
        if isinstance(exc, ApiError):
            report["http_status"] = exc.status
        return report
    finally:
        save_json(output, report)


def annotate(
    config: Config,
    preflight_path: Path,
    limit=5,
    subset="calibration",
    package: Path = PACKAGE,
    work: Path = WORK,
    transport=http_json,
    sleep=time.sleep,
) -> dict:
    from adaptive_rag.annotation32.workflow import require_audit_freeze

    if subset == "audit":
        require_audit_freeze(work, config, preflight_path, package)
    path, items = load_items(subset, package)
    if not 1 <= limit <= len(items):
        raise ValueError("Explicit limit must be within the selected calibration/audit task")
    checked = read_json(preflight_path)
    calibration_path, _ = load_items("calibration", package)
    if (
        checked.get("status") != "passed"
        or checked.get("identity") != identity(config, calibration_path)
        or checked["effective_output_mode"] not in ("schema", "validated_json")
    ):
        raise ValueError("A successful matching preflight is required")
    current_models = models(config, transport, sleep)
    if not current_models["selected_model_available"]:
        raise ValueError("Pinned model no longer available")
    run_identity = {
        **identity(config, path),
        "preflight_sha256": file_hash(preflight_path),
        "effective_output_mode": checked["effective_output_mode"],
        "subset": subset,
    }
    folder = work / f"llm_{subset}"
    checkpoint = folder / "run.json"
    if checkpoint.exists() and read_json(checkpoint) != run_identity:
        raise ValueError("Resume identity mismatch; use a new versioned work directory")
    if not checkpoint.exists():
        save_json(checkpoint, run_identity)
    store = Store(folder / "judgments", "llm", file_hash(path))
    existing = store.latest("llm-draft")
    for r in items:
        if r["item_id"] in existing and existing[r["item_id"]]["item_sha256"] != item_hash(r):
            raise ValueError("Checkpoint item text/context changed")
    pending = [r for r in items if r["item_id"] not in existing][:limit]
    logger = logging.getLogger("annotation32")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = logging.FileHandler(folder / "events.log", encoding="utf-8")
    logger.addHandler(handler)
    rows, failures = [], []
    started = time.perf_counter()
    try:
        with ThreadPoolExecutor(max_workers=config.max_concurrency) as executor:
            futures = {
                executor.submit(
                    robust_complete,
                    config,
                    item,
                    checked["effective_output_mode"],
                    transport,
                    sleep,
                ): item
                for item in pending
            }
            for future in as_completed(futures):
                item = futures[future]
                try:
                    r = future.result()
                    store.save(
                        "llm-draft",
                        item,
                        {
                            **r["judgment"],
                            "workflow_version": "3.2-v1",
                            "guidelines_sha256": file_hash(GUIDELINES),
                            "model_name": config.model,
                            "model_revision": config.model_revision,
                            "prompt_version": PROMPT_VERSION,
                            "prompt_sha256": text_hash(PROMPT),
                            "generation_identity": run_identity,
                            "telemetry": {k: v for k, v in r.items() if k != "judgment"},
                        },
                    )
                    rows.append(r)
                    logger.info("item=%s status=saved", item["item_id"])
                except Exception as exc:
                    failures.append(item["item_id"])
                    logger.warning(
                        "item=%s status=failed error_type=%s", item["item_id"], type(exc).__name__
                    )
    finally:
        logger.removeHandler(handler)
        handler.close()
    # Always export to llm subtree, never into human storage.
    export = folder / "llm-draft.jsonl"
    export.write_bytes(store.export("llm-draft").encode("utf-8"))
    result = {
        "status": "passed" if not failures else "failed",
        "subset": subset,
        "completed_this_call": len(rows),
        "total_saved": len(store.latest("llm-draft")),
        "failed_items": failures,
        "elapsed_wall_seconds": time.perf_counter() - started,
        "performance_this_call": estimate(rows, config),
        "failed_request_usage_unknown": bool(failures),
        "export": export.as_posix(),
    }
    save_json(folder / "last_call.json", result)
    return result
