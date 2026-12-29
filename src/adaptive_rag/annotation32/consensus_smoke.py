"""Ten common Extended-Gemma pairs, independent local smoke and offline consensus report."""

import argparse
import fcntl
import json
import math
import random
import shutil
import subprocess
import time
import uuid
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.calibration import SYSTEMIC
from adaptive_rag.annotation32.common import ALLOWED, load_items
from adaptive_rag.annotation32.consensus import POLICY, agreement_audit, research, save_decision
from adaptive_rag.annotation32.extended import metrics
from adaptive_rag.annotation32.judge_config import connection, definitions
from adaptive_rag.annotation32.judges import signature
from adaptive_rag.annotation32.lan import TYPES, atomic_json, check, one
from adaptive_rag.annotation32.prompt_v2 import PROMPT
from adaptive_rag.data.io import file_hash, read_json, text_hash, timestamp

ROOT = Path("artifacts/annotation/stage32_consensus")
EXTENDED = Path("artifacts/annotation/stage32_extended/runs/extended-17c8d554a5eb")
CONFIG = Path("configs/annotation32/judges_consensus.yaml")


def prepare(root=ROOT):
    # Selection reads only saved membership/types and blinded calibration tasks, NEVER predictions.
    source = read_json(EXTENDED / "plan.json")
    path, rows = load_items("calibration")
    if file_hash(path) != source["items_sha256"]:
        raise ValueError("Extended input mismatch")
    lookup = {r["item_id"]: r for r in rows}
    rng = random.Random(42)
    ids = [
        key
        for kind in TYPES
        for key in rng.sample(
            sorted(
                key
                for key in source["selected_item_ids"]
                if source["query_type_by_item"][key] == kind
            ),
            2,
        )
    ]
    items = [lookup[key] for key in ids]
    plan = {
        "seed": 42,
        "membership": ids,
        "types": {key: source["query_type_by_item"][key] for key in ids},
        "source_plan_sha256": file_hash(EXTENDED / "plan.json"),
        "items_sha256": file_hash(path),
        "selected_input_sha256": text_hash(json.dumps(items, sort_keys=True, ensure_ascii=False)),
        "selection_uses_predictions": False,
        "pairs": 10,
        "pairs_per_type": 2,
    }
    p = root / "selection.json"
    if p.exists() and read_json(p) != plan:
        raise ValueError("Registered selection changed")
    atomic_json(p, plan)
    atomic_json(root / "blind_items.json", items)
    return items, plan


def run(judge_id, root=ROOT, resume=None, transport=http_json, connector=None, sleep=time.sleep):
    if judge_id not in ("qwen25", "qwen3"):
        raise ValueError("Only the two authorized smoke candidates may generate")
    items, selection = prepare(root)
    judge = definitions(CONFIG)[judge_id]
    config = replace(connection(judge), output_mode="schema")
    _, _, base = signature(judge, config)
    spec = {
        "signature": base,
        "selection": selection,
        "runner_sha256": file_hash(Path(__file__)),
        "config_sha256": file_hash(CONFIG),
        "thinking_request_parameters": {},
        "thinking_policy": "operator_disable_if_supported; observed metadata recorded",
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    }
    folder = Path(resume) if resume else root / judge_id / ("smoke-" + uuid.uuid4().hex[:12])
    if not folder.resolve().is_relative_to((root / judge_id).resolve()):
        raise ValueError("Separate judge storage required")
    with (root / "generation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if resume:
            if read_json(folder / "plan.json")["specification"] != spec:
                raise ValueError("Resume configuration mismatch")
        else:
            atomic_json(folder / "plan.json", {"created_at": timestamp(), "specification": spec})
            shutil.copyfile(__file__, folder / "runner_snapshot.py")
        mpath = folder / "run.json"
        m = (
            read_json(mpath)
            if mpath.exists()
            else {
                "judge_id": judge_id,
                "model_id": config.model,
                "run_id": folder.name,
                "started_at": timestamp(),
                "sessions": [],
            }
        )
        m["status"] = "running"
        atomic_json(mpath, m)
        start = time.perf_counter()
        diagnosis = check(config, transport, connector, sleep)
        atomic_json(folder / "connection.json", diagnosis)
        records = []
        if diagnosis["status"] == "passed":
            for item in items:
                target = folder / "records" / f"{item['item_id']}.json"
                if target.exists():
                    row = read_json(target)
                    if any(row.get(k) != v for k, v in item.items()):
                        raise ValueError("Saved input changed")
                else:
                    response_meta = []

                    def observed(c, route, payload=None, item=item, response_meta=response_meta):
                        if route == "chat/completions":
                            task = json.loads(payload["messages"][1]["content"])
                            if task != item or set(task) != ALLOWED:
                                raise ValueError("Blind arbiter/annotator input violated")
                        response = transport(c, route, payload)
                        choice = response.get("choices", [{}])[0]
                        msg = choice.get("message") or {}
                        usage = response.get("usage") or {}
                        response_meta.append(
                            {
                                "finish_reason": choice.get("finish_reason"),
                                "content_length": len(msg.get("content") or ""),
                                "reasoning_content_length": len(msg.get("reasoning_content") or ""),
                                "reasoning_tokens": (
                                    usage.get("completion_tokens_details") or {}
                                ).get("reasoning_tokens"),
                            }
                        )
                        atomic_json(
                            folder / "response_metadata" / f"{item['item_id']}.json", response_meta
                        )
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
                        judge_id=judge_id, run_id=folder.name, response_metadata=response_meta
                    )
                    atomic_json(target, row)
                records.append(row)
                atomic_json(
                    folder / "progress.json",
                    {
                        "processed": len(records),
                        "accepted": sum(r["validation_status"] == "valid" for r in records),
                    },
                )
                if row["attempts"][-1].get("diagnostic") in SYSTEMIC:
                    break
        m["sessions"].append({"seconds": time.perf_counter() - start, "finished_at": timestamp()})
        m.update(
            status="completed" if len(records) == 10 else "incomplete",
            finished_at=timestamp(),
            active_wall_seconds=sum(s["seconds"] for s in m["sessions"]),
        )
        summary = technical(records, m["active_wall_seconds"])
        atomic_json(folder / "summary.json", summary)
        atomic_json(mpath, m)
        atomic_json(
            root / (judge_id + "_latest.json"), {"directory": str(folder), "status": m["status"]}
        )
        return {"run_directory": str(folder), "status": m["status"], "summary": summary}


def technical(rows, wall=None):
    m = metrics(rows, 10)
    # Class distribution suppressed: technical comparison is independent of semantic grades.
    m.pop("predicted_relevance_accepted_only")
    meta = [a for r in rows for a in r.get("response_metadata", [])]
    reported = [a["reasoning_tokens"] for a in meta if a.get("reasoning_tokens") is not None]
    m.update(
        actual_run_wall_seconds=wall,
        measured_pair_seconds=sum(r["latency_seconds"] for r in rows),
        reasoning_tokens=sum(reported)
        if reported and len(reported) == sum(len(r["attempts"]) for r in rows)
        else None,
        reasoning_usage_reported_attempts=len(reported),
        disputed_rate=m["disputed_accepted_only"] / m["accepted_pairs"]
        if m["accepted_pairs"]
        else None,
    )
    return m


def report(root=ROOT):
    items, sel = prepare(root)
    a = {r["item_id"]: read_json(EXTENDED / "records" / f"{r['item_id']}.json") for r in items}
    data = {"gemma": a}
    table = {"gemma": {"model_id": "google/gemma-4-e4b", **technical(list(a.values()))}}
    sources = {
        "gemma": {
            str(EXTENDED / "records" / f"{key}.json"): file_hash(
                EXTENDED / "records" / f"{key}.json"
            )
            for key in a
        }
    }
    for judge_id in ("qwen25", "qwen3"):
        p = root / (judge_id + "_latest.json")
        if not p.exists():
            data[judge_id] = {}
            table[judge_id] = None
            continue
        folder = Path(read_json(p)["directory"])
        rows = [read_json(p) for p in (folder / "records").glob("*.json")]
        if not {r["item_id"] for r in rows} <= set(sel["membership"]):
            raise ValueError("Nonmatching comparison membership")
        data[judge_id] = {r["item_id"]: r for r in rows}
        table[judge_id] = {
            "model_id": read_json(folder / "run.json")["model_id"],
            **read_json(folder / "summary.json"),
        }
        sources[judge_id] = {str(p): file_hash(p) for p in folder.rglob("*.json")}
    stamp = text_hash(
        json.dumps(
            {
                "sources": sources,
                "policy": POLICY,
                "policy_code_sha256": file_hash(Path(__file__).with_name("consensus.py")),
            },
            sort_keys=True,
        )
    )[:12]
    out = root / "analysis" / stamp
    decisions = [
        save_decision(
            out / "decisions" / f"{i['item_id']}.json",
            i,
            a.get(i["item_id"]),
            data["qwen25"].get(i["item_id"]),
            data["qwen3"].get(i["item_id"]),
        )
        for i in items
    ]
    # Do not treat an unrun primary smoke as ten failed judgments.
    agreement = (
        research(items, a, data["qwen25"], data["qwen3"], sel["types"])
        if len(data["qwen25"]) == 10
        else None
    )
    audit = agreement_audit(decisions)
    atomic_json(
        out / "agreement_random_audit.json",
        {
            "seed": 42,
            "membership": audit,
            "population": "undisputed valid primary agreement",
            "status": "prepared_not_human_reviewed",
        },
    )
    atomic_json(
        out / "priority_audit.json",
        {"membership": [d["item_id"] for d in decisions if d["priority_audit"]]},
    )
    forecasts = []
    for n in (252, 264, 1511, 2027):
        for d in (0.1, 0.2, 0.3, 0.4, 0.5):
            ma = table["gemma"]["measured_pair_seconds"] / 10
            mb = (
                table["qwen25"]["measured_pair_seconds"] / 10
                if table["qwen25"] and len(data["qwen25"]) == 10
                else None
            )
            mc = (
                table["qwen3"]["measured_pair_seconds"] / 10
                if table["qwen3"] and len(data["qwen3"]) == 10
                else None
            )
            human_rate = (
                agreement["requires_human_review_observed"]["value"]
                if agreement and agreement["complete_final_decisions"]
                else None
            )
            h_primary = (
                sum(
                    decide_row["reason"]
                    in ("invalid_or_missing_primary_judgment", "disputed_primary")
                    for decide_row in decisions
                )
                / 10
                if len(data["qwen25"]) == 10
                else None
            )
            forecasts.append(
                {
                    "pairs": n,
                    "disagreement_scenario": d,
                    "arbiter_pairs_ceiling": math.ceil(n * d),
                    "primary_seconds": n * (ma + mb) if mb is not None else None,
                    "arbiter_seconds": n * d * mc if mc is not None else None,
                    "total_seconds": n * (ma + mb + d * mc)
                    if mb is not None and mc is not None
                    else None,
                    "observed_smoke_human_count_projection": n * human_rate
                    if human_rate is not None
                    else None,
                    "primary_review_floor_projection": n * h_primary
                    if h_primary is not None
                    else None,
                    "unresolved_arbiter_scenario_upper_count": min(n, n * (h_primary + d))
                    if h_primary is not None and mc is None
                    else None,
                }
            )
    result = {
        "comparison": table,
        "research": agreement,
        "forecasts": forecasts,
        "sources_sha256": sources,
        "sample_size": 10,
        "gemma_wall_scope": (
            "sum of measured matching-pair latency; no isolated ten-pair wall session"
        ),
        "forecast_scope": (
            "sequential measured pair processing including retries; "
            "no loading/human/online latency claim"
        ),
        "arbiter_smoke_all10_independent": True,
        "consensus": "provisional_not_expert",
        "qwen_family_correlated_errors_possible": True,
        "status": "completed"
        if all(len(data[k]) == 10 for k in data)
        else "awaiting_arbiter_or_primary",
    }
    atomic_json(out / "report.json", result)
    atomic_json(root / "latest_report.json", {"directory": str(out), "status": result["status"]})
    return {
        "status": result["status"],
        "report_directory": str(out),
        "comparison": table,
        "research": agreement,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("prepare", "run", "report"))
    p.add_argument("--judge", choices=("qwen25", "qwen3"))
    p.add_argument("--resume", type=Path)
    args = p.parse_args()
    if args.command == "prepare":
        _, sel = prepare()
        result = {"pairs": sel["pairs"], "seed": 42, "status": "prepared"}
    elif args.command == "report":
        result = report()
    else:
        result = run(args.judge, resume=args.resume)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in ("prepared", "completed") else 2


if __name__ == "__main__":
    raise SystemExit(main())
