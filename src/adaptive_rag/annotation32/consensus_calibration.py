"""Fresh 252-pair research calibration; independent A/B and blind conditional C."""

import argparse
import fcntl
import json
import subprocess
import time
import uuid
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.calibration import SYSTEMIC, atomic_text
from adaptive_rag.annotation32.common import ALLOWED, PACKAGE, load_items
from adaptive_rag.annotation32.consensus import POLICY, decide, research, save_decision
from adaptive_rag.annotation32.consensus_smoke import CONFIG
from adaptive_rag.annotation32.extended import metrics
from adaptive_rag.annotation32.judge_config import connection, definitions
from adaptive_rag.annotation32.judges import signature, technical_pass
from adaptive_rag.annotation32.lan import atomic_json, check, one
from adaptive_rag.annotation32.prompt_v2 import PROMPT
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp

BASE = Path("artifacts/annotation/stage32_consensus_calibration")
SMOKE = Path("artifacts/annotation/stage32_triple_smoke/triple-fce7edcdc197")
JUDGES = ("gemma", "qwen25", "qwen3")
EXCEPTION = (
    "Explicit user approval: research Calibration Qwen2.5 despite smoke "
    "acceptance 9/10 below ordinary 98% gate; preserve invalid judgments as None"
)


def prepare(root, approve_qwen25_exception=False):
    path, items = load_items("calibration")
    if len(items) != 252 or len({i["query_id"] for i in items}) != 25:
        raise ValueError("Only existing 252-pair/25-query Calibration is authorized")
    judges = definitions(CONFIG)
    specifications = {}
    for key in JUDGES:
        config = replace(connection(judges[key]), output_mode="schema")
        _, _, spec = signature(judges[key], config)
        folder = Path(read_json(SMOKE / (key + "_latest.json"))["directory"])
        smoke = read_json(folder / "summary.json")
        old = read_json(folder / "plan.json")["specification"]["signature"]
        if old != spec:
            raise ValueError("Smoke identity mismatch")
        ordinary = technical_pass(smoke, 10)
        if not ordinary and not (key == "qwen25" and approve_qwen25_exception):
            raise ValueError("Technical smoke gate requires explicit Qwen2.5 research exception")
        specifications[key] = {
            **spec,
            "ordinary_smoke_gate_passed": ordinary,
            "smoke_plan": str(folder / "plan.json"),
            "smoke_plan_sha256": file_hash(folder / "plan.json"),
            "smoke_summary_sha256": file_hash(folder / "summary.json"),
            "exception": EXCEPTION if not ordinary else None,
            "membership": [i["item_id"] for i in items] if key != "qwen3" else None,
            "membership_policy": "all_252_fresh"
            if key != "qwen3"
            else "only_valid_primary_grade_disagreements; freeze before C generation",
        }
    code = [Path(__file__), Path(__file__).with_name("consensus.py")]
    plan = {
        "specifications": specifications,
        "items_sha256": file_hash(path),
        "membership": [i["item_id"] for i in items],
        "expected_pairs": 252,
        "consensus_policy": POLICY,
        "config_sha256": file_hash(CONFIG),
        "working_tree_code_hashes": {str(p): file_hash(p) for p in code},
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "fresh_all_primaries": True,
        "smoke_or_old_calibration_judgments_reused": False,
        "human_storage_used": False,
        "audit_production_test_allowed": False,
        "qwen25_research_exception_approved": approve_qwen25_exception,
    }
    dest = root / "plan.json"
    if dest.exists():
        if read_json(dest)["specification"] != plan:
            raise ValueError("Immutable calibration plan mismatch")
    else:
        atomic_json(dest, {"created_at": timestamp(), "run_id": root.name, "specification": plan})
        atomic_text(root / "prompt.txt", PROMPT)
    return items, plan


def summary(rows, count, wall):
    result = metrics(rows, count)
    result.pop("predicted_relevance_accepted_only")
    meta = [m for r in rows for m in r.get("response_metadata", [])]
    reasoning = [m["reasoning_tokens"] for m in meta if m.get("reasoning_tokens") is not None]
    result.update(
        actual_run_wall_seconds=wall,
        measured_pair_seconds=sum(r["latency_seconds"] for r in rows),
        reasoning_tokens=sum(reasoning) if len(reasoning) == len(meta) and meta else None,
        reasoning_usage_reported_attempts=len(reasoning),
    )
    return result


def records(folder):
    return {p.stem: read_json(p) for p in (folder / "records").glob("*.json")}


def run_judge(key, root, items, spec, transport=http_json, connector=None, sleep=time.sleep):
    folder = root / key
    config = replace(connection(definitions(CONFIG)[key]), output_mode="schema")
    _, _, current = signature(definitions(CONFIG)[key], config)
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
                    if msg.get("reasoning_content") or (metadata[-1]["reasoning_tokens"] or 0) > 0:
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


def run(
    root, approve_qwen25_exception=False, transport=http_json, connector=None, sleep=time.sleep
):
    items, plan = prepare(root, approve_qwen25_exception)
    with (root / "generation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        status = {"run_id": root.name, "status": "running", "updated_at": timestamp()}
        atomic_json(root / "status.json", status)
        try:
            for key in ("gemma", "qwen25"):
                status["phase"] = key
                atomic_json(root / "status.json", status)
                run_judge(
                    key, root, items, plan["specifications"][key], transport, connector, sleep
                )
            a, b = records(root / "gemma"), records(root / "qwen25")
            selected = [
                i for i in items if decide(i, a[i["item_id"]], b[i["item_id"]])["arbiter_requested"]
            ]
            cplan = {
                "membership": [i["item_id"] for i in selected],
                "primary_record_hashes": {
                    str(p): file_hash(p)
                    for key in ("gemma", "qwen25")
                    for p in (root / key / "records").glob("*.json")
                },
                "previous_judgments_sent_to_C": False,
            }
            target = root / "arbiter_membership.json"
            if target.exists() and read_json(target) != cplan:
                raise ValueError("Frozen arbiter cohort changed")
            atomic_json(target, cplan)
            status["phase"] = "qwen3"
            atomic_json(root / "status.json", status)
            if selected:
                run_judge(
                    "qwen3",
                    root,
                    selected,
                    plan["specifications"]["qwen3"],
                    transport,
                    connector,
                    sleep,
                )
            c = records(root / "qwen3")
            decisions = [
                save_decision(
                    root / "consensus" / "decisions" / (i["item_id"] + ".json"),
                    i,
                    a[i["item_id"]],
                    b[i["item_id"]],
                    c.get(i["item_id"]),
                )
                for i in items
            ]
            atomic_json(
                root / "consensus" / "summary.json",
                {
                    "pairs": len(items),
                    "arbiter_pairs": len(selected),
                    "provisional_consensus": sum(
                        d["status"] == "provisional_consensus" for d in decisions
                    ),
                    "requires_human_review": sum(
                        d["status"] == "requires_human_review" for d in decisions
                    ),
                    "review_recommended": sum(d["review_recommended"] for d in decisions),
                    "priority_audit": sum(d["priority_audit"] for d in decisions),
                    "not_human_ground_truth": True,
                },
            )
            atomic_text(
                root / "consensus" / "exports" / "provisional-consensus.jsonl",
                "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in decisions),
            )
            types = {
                r["item_id"]: r["query_type"]
                for r in read_jsonl(PACKAGE / "coordinator/mapping.jsonl")
                if r["item_id"] in a
            }
            comparison = {
                key: read_json(root / key / "summary.json")
                for key in JUDGES
                if (root / key / "summary.json").exists()
            }
            atomic_json(
                root / "report.json",
                {
                    "completed_at": timestamp(),
                    "run_id": root.name,
                    "technical_comparison": comparison,
                    "intermodel_research_only": research(items, a, b, c, types),
                    "consensus": read_json(root / "consensus/summary.json"),
                    "qwen25_research_exception": EXCEPTION,
                    "arbiter_selection_bias": "C evaluated only valid A/B disagreements",
                    "semantic_accuracy": None,
                    "human_ground_truth_available": False,
                    "scope": "calibration_only; stop; no audit production test oracle router",
                },
            )
            status.update(status="completed", phase="finished")
        except (Exception, KeyboardInterrupt) as exc:
            status.update(
                status="blocked",
                diagnostic=str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__,
            )
            raise
        finally:
            status["updated_at"] = timestamp()
            atomic_json(root / "status.json", status)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run"))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--approve-qwen25-research-exception", action="store_true")
    args = parser.parse_args()
    root = args.root or BASE / ("calibration-" + uuid.uuid4().hex[:12])
    if not root.resolve().is_relative_to(BASE.resolve()):
        raise ValueError("Keep separate consensus-calibration storage")
    if args.command == "prepare":
        prepare(root, args.approve_qwen25_research_exception)
        print(json.dumps({"status": "prepared", "run_directory": str(root)}))
    else:
        print(json.dumps(run(root, args.approve_qwen25_research_exception)))


if __name__ == "__main__":
    main()
