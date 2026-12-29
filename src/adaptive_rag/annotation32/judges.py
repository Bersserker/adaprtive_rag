"""Sequential independent local judges; reuse completed Gemma and gate new judges by smoke."""

import argparse
import fcntl
import json
import time
import uuid
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation.store import Store
from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.calibration import SYSTEMIC, atomic_text, exports, save_accepted
from adaptive_rag.annotation32.common import load_items
from adaptive_rag.annotation32.extended import metrics
from adaptive_rag.annotation32.judge_config import DEFAULT, connection, definitions
from adaptive_rag.annotation32.lan import atomic_json, check, one, select
from adaptive_rag.annotation32.llm import identity
from adaptive_rag.annotation32.prompt_v2 import PROMPT, PROMPT_VERSION
from adaptive_rag.data.io import file_hash, read_json, text_hash, timestamp

ROOT = Path("artifacts/annotation/stage32_multijudge")
GEMMA = Path("artifacts/annotation/stage32_calibration/runs/calibration-c9f6cd63feec")


def registry(root=ROOT):
    p = root / "registry.json"
    return read_json(p) if p.exists() else {"judges": {}}


def record_source(judge_id, phase, directory, root=ROOT):
    index = registry(root)
    files = [directory / "plan.json", directory / "run.json", directory / "summary.json"]
    files.extend(sorted((directory / "records").glob("*.json")))
    index["judges"].setdefault(judge_id, {})[phase] = {
        "run_directory": str(directory),
        "files_sha256": {str(p): file_hash(p) for p in files},
    }
    atomic_json(root / "registry.json", index)


def existing(judge_id, phase, root=ROOT):
    entry = registry(root)["judges"].get(judge_id, {}).get(phase)
    if entry:
        for name, digest in entry["files_sha256"].items():
            if file_hash(Path(name)) != digest:
                raise ValueError("Registered source changed")
        return Path(entry["run_directory"])
    return None


def import_gemma(judges, root=ROOT):
    if "gemma" not in judges or not GEMMA.exists():
        return
    m = read_json(GEMMA / "run.json")
    spec = read_json(GEMMA / "plan.json")["specification"]
    j = judges["gemma"]
    if (
        m["status"] != "completed"
        or m["model_id"] != j["model_id"]
        or spec["prompt_version"] != j["prompt_version"]
    ):
        raise ValueError("Existing Gemma calibration is incompatible")
    if existing("gemma", "calibration", root) is None:
        record_source("gemma", "calibration", GEMMA, root)


def signature(judge, config):
    if config.api_key and config.api_key in json.dumps(judge):
        raise ValueError("Credentials must not appear in judge metadata")
    path, items = load_items("calibration")
    pinned = read_json(GEMMA / "plan.json")["specification"]
    info = identity(config, path)
    info.update(prompt_version=PROMPT_VERSION, prompt_sha256=text_hash(PROMPT))
    for key in (
        "items_sha256",
        "prompt_version",
        "prompt_sha256",
        "schema_sha256",
        "guidelines_sha256",
    ):
        if info[key] != pinned[key]:
            raise ValueError("Frozen common rubric/input changed")
    for name in (
        "src/adaptive_rag/annotation32/lan.py",
        "src/adaptive_rag/annotation32/llm.py",
        "src/adaptive_rag/annotation32/prompt_v2.py",
        "src/adaptive_rag/annotation/store.py",
        "src/adaptive_rag/annotation/llm.py",
    ):
        if file_hash(Path(name)) != pinned["working_tree_code_hashes"][name]:
            raise ValueError("Frozen generation/feedback/evidence implementation changed")
    return (
        path,
        items,
        {
            **info,
            "judge": judge,
            "judge_id": judge["judge_id"],
            "effective_output_mode": "schema",
            "quantization_attestation": "configured_not_server_verified",
        },
    )


def technical_pass(summary, count):
    return (
        summary["attempted_pairs"] == count
        and summary["schema_validity"]["value"] == 1
        and (summary["final_acceptance"]["value"] or 0) >= 0.98
        and summary["network_errors"] == 0
        and summary["http_errors"] == 0
    )


def execute(
    judge,
    config,
    phase,
    root=ROOT,
    resume=None,
    transport=http_json,
    connector=None,
    sleep=time.sleep,
):
    prior = existing(judge["judge_id"], phase, root)
    if phase == "calibration" and prior and read_json(prior / "run.json")["status"] == "completed":
        pinned = read_json(prior / "plan.json")["specification"]
        configured = identity(config, load_items("calibration")[0])
        if any(
            configured["config"][k] != pinned["config"][k]
            for k in (
                "model",
                "temperature",
                "max_tokens",
                "max_concurrency",
                "timeout",
                "max_retries",
            )
        ):
            raise ValueError("Completed judge calibration has a different identity")
        return {
            "status": "already_completed",
            "run_directory": str(prior),
            "summary": read_json(prior / "summary.json"),
            "generation_calls": 0,
        }
    path, all_items, base = signature(judge, config)
    if phase == "calibration":
        gate = existing(judge["judge_id"], "smoke", root)
        if not gate or read_json(gate / "plan.json")["judge_signature"] != base:
            raise ValueError("Run a matching independent technical smoke first")
        if not technical_pass(read_json(gate / "summary.json"), 10):
            raise ValueError("Technical smoke failed; full calibration is blocked")
        items = all_items
    else:
        _, items, _ = select()
    count = len(items)
    spec = {
        **base,
        "membership": [r["item_id"] for r in items],
        "expected_pairs": count,
        "code_sha256": {
            str(p): file_hash(p)
            for p in [
                Path("src/adaptive_rag/annotation32/judges.py"),
                Path("src/adaptive_rag/annotation32/judge_config.py"),
            ]
        },
    }
    directory = (
        Path(resume)
        if resume
        else root / "judges" / judge["judge_id"] / phase / ("run-" + uuid.uuid4().hex[:12])
    )
    if not directory.resolve().is_relative_to(
        (root / "judges" / judge["judge_id"] / phase).resolve()
    ):
        raise ValueError("Keep each judge/phase in dedicated storage")
    root.mkdir(parents=True, exist_ok=True)
    # One generation job for the shared endpoint: never require simultaneous GPU residency.
    with (root / "endpoint-generation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if resume:
            plan = read_json(directory / "plan.json")
            if plan["specification"] != spec:
                raise ValueError("Judge resume identity mismatch")
        else:
            plan = {
                "created_at": timestamp(),
                "run_id": directory.name,
                "specification": spec,
                "judge_signature": base,
            }
            atomic_json(directory / "plan.json", plan)
            atomic_text(directory / "prompt.txt", PROMPT)
        manifest_path = directory / "run.json"
        m = (
            read_json(manifest_path)
            if manifest_path.exists()
            else {
                "run_id": directory.name,
                "judge_id": judge["judge_id"],
                "phase": phase,
                "started_at": timestamp(),
                "model_id": config.model,
                "status": "started",
                "human_storage_used": False,
                "other_model_judgments_used": False,
            }
        )
        start = time.perf_counter()
        diagnosis = check(config, transport, connector, sleep)
        atomic_json(directory / "connection.json", diagnosis)
        m["actual_model_id"] = diagnosis.get("selected_model", {}).get("id")
        rows = []
        store = Store(directory / "judgments", "llm", file_hash(path))
        for item in items:
            dest = directory / "records" / f"{item['item_id']}.json"
            if dest.exists():
                row = read_json(dest)
                if any(row.get(k) != v for k, v in item.items()):
                    raise ValueError("Stored target/context changed")
            elif diagnosis["status"] == "passed":
                row = one(
                    replace(config, output_mode="schema"),
                    item,
                    "schema",
                    transport=transport,
                    sleep=sleep,
                    prompt=PROMPT,
                    validation_feedback=True,
                )
                row.update(
                    judge_id=judge["judge_id"],
                    run_id=directory.name,
                    smoke_only=phase == "smoke",
                    judgment_source="llm",
                )
                atomic_json(dest, row)
            else:
                continue
            rows.append(row)
            save_accepted(store, item, row, spec, directory.name)
            atomic_json(
                directory / "progress.json",
                {
                    "processed": len(rows),
                    "accepted": sum(r["validation_status"] == "valid" for r in rows),
                },
            )
            last = row["attempts"][-1]
            if last.get("diagnostic") in SYSTEMIC:
                break
        summary = metrics(rows, count)
        m.update(
            status="completed" if len(rows) == count else "incomplete",
            finished_at=timestamp(),
            active_wall_seconds=m.get("active_wall_seconds", 0) + time.perf_counter() - start,
            technical_pass=technical_pass(summary, count),
            connection_status=diagnosis["status"],
        )
        atomic_json(directory / "summary.json", summary)
        atomic_json(manifest_path, m)
        if phase == "calibration":
            exports(directory, store, rows, spec)
        else:
            atomic_text(directory / "llm-smoke.jsonl", store.export("llm-calibration"))
        record_source(judge["judge_id"], phase, directory, root)
        return {"run_directory": str(directory), **m, "summary": summary}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "command",
        choices=("check", "smoke", "calibration", "agreement", "disagreements", "review-sample"),
    )
    p.add_argument("--judge")
    p.add_argument("--config", type=Path, default=DEFAULT)
    p.add_argument("--resume", type=Path)
    args = p.parse_args()
    try:
        judges = definitions(args.config)
        import_gemma(judges)
        if args.command in ("agreement", "disagreements", "review-sample"):
            from adaptive_rag.annotation32.judge_analysis import prepare

            result = prepare(judges, root=ROOT)
        else:
            if args.judge not in judges:
                raise ValueError("Choose a configured judge")
            j = judges[args.judge]
            c = connection(j)
            if args.command == "check":
                result = check(c)
                result.update(
                    judge_id=args.judge,
                    expected_quantization=j.get("expected_quantization"),
                    actual_quantization="unknown",
                )
                atomic_json(
                    ROOT / "checks" / (args.judge + "-" + uuid.uuid4().hex[:8] + ".json"), result
                )
            else:
                result = execute(j, c, args.command, resume=args.resume)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        failed = result.get("status") in ("failed", "incomplete", "awaiting_judges")
        failed = failed or (args.command == "smoke" and not result.get("technical_pass"))
        return 2 if failed else 0
    except (ValueError, KeyError, OSError):
        p.exit(2, "Judge prerequisites/config/identity failed; sensitive details omitted\n")


if __name__ == "__main__":
    raise SystemExit(main())
