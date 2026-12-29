"""Gemma 26B Calibration v2: frozen ten-pair smoke, then fresh252 after technical gate."""

import argparse
import fcntl
import json
import platform
import subprocess
import time
import uuid
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.calibration import SYSTEMIC, atomic_text
from adaptive_rag.annotation32.common import ALLOWED, load_items
from adaptive_rag.annotation32.consensus_calibration import records, summary
from adaptive_rag.annotation32.consensus_smoke import prepare as prepare_smoke
from adaptive_rag.annotation32.judge_config import connection
from adaptive_rag.annotation32.judges import signature
from adaptive_rag.annotation32.lan import atomic_json, check, one
from adaptive_rag.annotation32.prompt_v2 import PROMPT
from adaptive_rag.data.io import file_hash, read_json, timestamp

ROOT = Path("artifacts/annotation/stage32_gemma4_26b")
CONFIG = Path("configs/annotation32/gemma4_26b_v2.json")
KEY = "gemma4_26b"


def register_phase(root, items, judge):
    config = replace(connection(judge), output_mode="schema")
    _, _, spec = signature(judge, config)
    plan = {
        "signature": spec,
        "membership": [i["item_id"] for i in items],
        "generation_code_sha256": file_hash(Path(__file__)),
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "model_metadata": {
            "revision": "unknown",
            "quantization": "unknown",
            "context_length": "unknown",
            "gpu_offload": "unknown",
            "lm_studio_version": "unknown",
            "backend": "unknown",
        },
        "output_mode": "schema",
        "model_seed_sent": False,
    }
    target = root / "plan.json"
    if target.exists() and read_json(target)["specification"] != plan:
        raise ValueError("Immutable phase identity changed")
    if not target.exists():
        atomic_json(target, {"created_at": timestamp(), "specification": plan})
    return spec


def technical_gate(rows, summary_data):
    truncation_pairs = sum(
        any(m.get("finish_reason") == "length" for m in r.get("response_metadata", []))
        for r in rows
    )
    return {
        "passed": (
            len(rows) == 10
            and summary_data["schema_validity"]["value"] == 1
            and summary_data["final_acceptance"]["value"] >= 0.90
            and summary_data["network_errors"] == 0
            and summary_data["http_errors"] == 0
            and truncation_pairs < 2
        ),
        "truncation_pairs": truncation_pairs,
        "rule": "schema100%; accepted>=90%; no network/HTTP errors; <2 truncated pairs",
        "human_labels_used": False,
    }


def run_phase(key, root, items, spec, transport=http_json, connector=None, sleep=time.sleep):
    folder = root / key
    config = replace(connection(spec["judge"]), output_mode="schema")
    _, _, current = signature(spec["judge"], config)
    if current != {k: spec[k] for k in current}:
        raise ValueError("Phase configuration changed after registration")
    mpath = folder / "run.json"
    state = (
        read_json(mpath)
        if mpath.exists()
        else {
            "run_id": root.name + "-" + key,
            "model_id": config.model,
            "started_at": timestamp(),
            "sessions": [],
            "status": "prepared",
        }
    )
    if state["status"] == "completed":
        if set(records(folder)) != {i["item_id"] for i in items}:
            raise ValueError("Completed checkpoint membership mismatch")
        return state
    start = time.perf_counter()
    state["status"] = "running"
    atomic_json(mpath, state)
    rows = []
    try:
        diagnosis = check(config, transport, connector, sleep)
        atomic_json(folder / "connection.json", diagnosis)
        if diagnosis["status"] != "passed":
            raise RuntimeError("connection_preflight_failed")
        for item in items:
            target = folder / "records" / (item["item_id"] + ".json")
            if target.exists():
                row = read_json(target)
                if any(row.get(k) != v for k, v in item.items()):
                    raise ValueError("Saved blind input changed")
            else:
                metadata = []

                def observed(c, route, payload=None, item=item, metadata=metadata):
                    task = json.loads(payload["messages"][1]["content"])
                    if route != "chat/completions" or task != item or set(task) != ALLOWED:
                        raise ValueError("Blind independent input violated")
                    response = transport(c, route, payload)
                    if config.api_key and config.api_key in json.dumps(response):
                        raise RuntimeError("secret_echo_rejected")
                    choice = response.get("choices", [{}])[0]
                    msg = choice.get("message") or {}
                    usage = response.get("usage") or {}
                    metadata.append(
                        {
                            "finish_reason": choice.get("finish_reason"),
                            "content_length": len(msg.get("content") or ""),
                            "reasoning_content_length": len(msg.get("reasoning_content") or ""),
                            "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get(
                                "reasoning_tokens"
                            ),
                            "system_fingerprint": response.get("system_fingerprint"),
                            "server_stats": response.get("stats"),
                        }
                    )
                    # Persist every response before validation/retry, including interrupted items.
                    response_dir = folder / "responses" / item["item_id"]
                    number = len(list(response_dir.glob("*.json"))) + 1
                    atomic_json(
                        response_dir / f"{number:04d}.json",
                        {
                            "received_at": timestamp(),
                            "metadata": metadata[-1],
                            "response": response,
                        },
                    )
                    if not msg.get("content") and (
                        msg.get("reasoning_content") or (metadata[-1]["reasoning_tokens"] or 0) > 0
                    ):
                        raise RuntimeError("thinking_enabled_stop_requires_operator")
                    return response

                row = one(
                    config,
                    item,
                    "schema",
                    transport=observed,
                    sleep=sleep,
                    prompt=PROMPT,
                    validation_feedback=True,
                )
                row.update(
                    judge_id=key,
                    run_id=state["run_id"],
                    response_metadata=metadata,
                    smoke_only=False,
                    judgment_source="llm",
                )
                atomic_json(target, row)
            rows.append(row)
            atomic_json(
                folder / "progress.json",
                {
                    "processed": len(rows),
                    "planned": len(items),
                    "accepted": sum(r["validation_status"] == "valid" for r in rows),
                    "requires_human_review": sum(r["validation_status"] != "valid" for r in rows),
                    "updated_at": timestamp(),
                },
            )
            elapsed = time.perf_counter() - start
            pair_seconds = sum(r["latency_seconds"] for r in rows)
            progress = {
                "processed": len(rows),
                "planned": len(items),
                "accepted": sum(r["validation_status"] == "valid" for r in rows),
                "rejected": sum(r["validation_status"] != "valid" for r in rows),
                "retries": sum(r["retry_requests"] for r in rows),
                "elapsed_seconds_this_session": elapsed,
                "mean_pair_latency": pair_seconds / len(rows),
                "estimated_remaining_seconds": (len(items) - len(rows)) * pair_seconds / len(rows),
                "updated_at": timestamp(),
            }
            atomic_json(folder / "progress.json", progress)
            if len(rows) % 25 == 0 or len(rows) == len(items):
                atomic_json(folder / "progress_history" / f"{len(rows):04d}.json", progress)
                print(json.dumps({"phase_run": root.name, **progress}), flush=True)
            if row["attempts"][-1].get("diagnostic") in SYSTEMIC or row["attempts"][-1].get(
                "http_status"
            ) in (400, 404, 422):
                raise RuntimeError("systemic_error_stop_requires_operator")
        state["status"] = "completed"
    except (Exception, KeyboardInterrupt) as exc:
        state["status"] = "blocked"
        state["diagnostic"] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        raise
    finally:
        state["sessions"].append(
            {"seconds": time.perf_counter() - start, "finished_at": timestamp()}
        )
        state["updated_at"] = timestamp()
        atomic_json(mpath, state)
        rows = list(records(folder).values())
        atomic_json(
            folder / "summary.json",
            summary(rows, len(items), sum(s["seconds"] for s in state["sessions"])),
        )
        for name, valid in (("llm-calibration", True), ("requires_human_review", False)):
            selected = [r for r in rows if (r["validation_status"] == "valid") == valid]
            atomic_text(
                folder / "exports" / (name + ".jsonl"),
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in selected),
            )
    return state


def execute(root=ROOT, transport=http_json, connector=None, sleep=time.sleep):
    judge = read_json(CONFIG)
    if (
        judge["judge_id"],
        judge["temperature"],
        judge["max_tokens"],
        judge["timeout"],
        judge["concurrency"],
        judge["max_retries"],
    ) != (KEY, 0, 512, 180, 1, 3):
        raise ValueError("Only the registered v2 initial generation config is allowed")
    root.mkdir(parents=True, exist_ok=True)
    with (root / "generation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state_path = root / "experiment.json"
        state = (
            read_json(state_path)
            if state_path.exists()
            else {
                "created_at": timestamp(),
                "smoke_id": "smoke-" + uuid.uuid4().hex[:12],
                "calibration_id": "calibration-" + uuid.uuid4().hex[:12],
                "status": "prepared",
                "technical_gate": {
                    "schema_validity": 1,
                    "minimum_acceptance": 0.90,
                    "maximum_truncation_pairs": 1,
                    "network_errors": 0,
                },
                "quality_orientations": {
                    "accuracy": 0.70,
                    "macro_f1": 0.65,
                    "qwk": 0.80,
                    "severe_max": 0.05,
                    "binary_accuracy": 0.90,
                    "valid_coverage": 0.98,
                    "schema_validity": 0.99,
                },
            }
        )
        atomic_json(state_path, state)
        try:
            items, _ = prepare_smoke(root / "manifests/smoke_selection")
            phase = root / "smoke" / state["smoke_id"]
            spec = register_phase(phase, items, judge)
            state.update(status="running", phase="smoke")
            atomic_json(state_path, state)
            run_phase(KEY, phase, items, spec, transport, connector, sleep)
            folder = phase / KEY
            gate = technical_gate(
                list(records(folder).values()), read_json(folder / "summary.json")
            )
            atomic_json(root / "manifests/technical_gate.json", gate)
            if not gate["passed"] and gate["truncation_pairs"] >= 2:
                # Separately authorized technical probe, never based on human agreement.
                atomic_json(
                    root / "manifests/token_budget_probe.json",
                    {
                        "reason": "at_least_two_smoke_pairs_truncated_at512",
                        "initial_gate": gate,
                        "new_max_tokens": 1024,
                    },
                )
                judge = {**judge, "max_tokens": 1024}
                phase = root / "smoke" / (state["smoke_id"] + "-1024")
                spec = register_phase(phase, items, judge)
                run_phase(KEY, phase, items, spec, transport, connector, sleep)
                folder = phase / KEY
                gate = technical_gate(
                    list(records(folder).values()), read_json(folder / "summary.json")
                )
                atomic_json(root / "manifests/technical_gate_1024.json", gate)
            if not gate["passed"]:
                state.update(status="blocked_technical_smoke", phase="stopped")
                return state
            # No human agreement is computed before this immutable technical freeze.
            freeze = {
                "config": replace(connection(judge), output_mode="schema").public(),
                "smoke_plan_sha256": file_hash(phase / "plan.json"),
                "smoke_summary_sha256": file_hash(folder / "summary.json"),
                "technical_gate": gate,
                "human_agreement_used_for_tuning": False,
            }
            p = root / "manifests/generation_freeze.json"
            if p.exists() and read_json(p) != freeze:
                raise ValueError("Frozen generation changed")
            atomic_json(p, freeze)
            _, all_items = load_items("calibration")
            phase = root / "calibration" / state["calibration_id"]
            spec = register_phase(phase, all_items, judge)
            state.update(status="running", phase="calibration")
            atomic_json(state_path, state)
            run_phase(KEY, phase, all_items, spec, transport, connector, sleep)
            state.update(status="completed_generation", phase="offline_evaluation_pending")
        except (Exception, KeyboardInterrupt) as exc:
            state.update(
                status="blocked",
                diagnostic=str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__,
            )
            raise
        finally:
            state["updated_at"] = timestamp()
            atomic_json(state_path, state)
    return state


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    args = p.parse_args()
    print(json.dumps(execute(args.root)), flush=True)


if __name__ == "__main__":
    main()
