"""Fresh independent three-model ten-pair smoke; isolated from annotation Stores."""

import argparse
import fcntl
import json
import shutil
import subprocess
import time
import uuid
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation32.api import http_json
from adaptive_rag.annotation32.calibration import SYSTEMIC
from adaptive_rag.annotation32.common import ALLOWED
from adaptive_rag.annotation32.consensus_smoke import CONFIG, prepare, technical
from adaptive_rag.annotation32.judge_config import connection, definitions
from adaptive_rag.annotation32.judges import signature
from adaptive_rag.annotation32.lan import atomic_json, check, one
from adaptive_rag.annotation32.prompt_v2 import PROMPT
from adaptive_rag.data.io import file_hash, read_json, timestamp


def run(judge_id, root, resume=None, transport=http_json, connector=None, sleep=time.sleep):
    if judge_id not in ("gemma", "qwen25", "qwen3"):
        raise ValueError("Only the three registered models may generate")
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
                        if (
                            msg.get("reasoning_content")
                            or (response_meta[-1]["reasoning_tokens"] or 0) > 0
                        ):
                            atomic_json(
                                folder / "thinking_stop.json",
                                {
                                    "item_id": item["item_id"],
                                    "metadata": response_meta,
                                    "response": response,
                                },
                            )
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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--judge", choices=("gemma", "qwen25", "qwen3"), required=True)
    p.add_argument("--resume", type=Path)
    args = p.parse_args()
    result = run(args.judge, args.root, resume=args.resume)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
