"""Stage 3.2 calibration, human exports, agreement and explicit method freeze."""

import argparse
import json
from pathlib import Path

from adaptive_rag.annotation.store import Store
from adaptive_rag.annotation32.common import PACKAGE, WORK, initialize, load_items, save_json
from adaptive_rag.data.io import file_hash, read_jsonl


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    q = sub.add_parser("calibrate")
    q.add_argument("--preflight", type=Path, required=True)
    q.add_argument("--limit", type=int, default=5)
    q.add_argument("--subset", choices=("calibration", "audit"), default="calibration")
    q.add_argument("--allow-remote", action="store_true")
    q = sub.add_parser("export-human")
    q.add_argument("--reviewer", required=True)
    q.add_argument("--output", type=Path, required=True)
    q.add_argument("--subset", choices=("calibration", "audit"), default="calibration")
    q = sub.add_parser("compare")
    q.add_argument("--human", type=Path, required=True)
    q.add_argument("--llm", type=Path, required=True)
    q.add_argument("--output", type=Path, required=True)
    q.add_argument("--subset", choices=("calibration", "audit"), default="calibration")
    q = sub.add_parser("freeze")
    q.add_argument("--human", type=Path, required=True)
    q.add_argument("--llm", type=Path, required=True)
    q.add_argument("--preflight", type=Path, required=True)
    q.add_argument(
        "--criteria", type=Path, default=Path("configs/annotation32/acceptance.proposed.json")
    )
    q.add_argument("--accept-proposed-criteria", action="store_true")
    args = p.parse_args()
    try:
        if args.command == "init":
            result = initialize()
        elif args.command == "export-human":
            if args.subset == "audit":
                from adaptive_rag.annotation32.workflow import require_audit_freeze

                require_audit_freeze(WORK)
            path, _ = load_items(args.subset)
            if args.output.exists():
                raise ValueError("Choose a new export path")
            store = Store(WORK / "judgments", "human", file_hash(path))
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(store.export(args.reviewer).encode("utf-8"))
            result = {"pairs": len(store.latest(args.reviewer)), "output": args.output.as_posix()}
        elif args.command == "calibrate":
            from adaptive_rag.annotation32.config import load_config
            from adaptive_rag.annotation32.llm import annotate

            config = load_config()
            if config.mode == "remote" and not args.allow_remote:
                raise ValueError("Explicit --allow-remote required")
            result = annotate(config, args.preflight, args.limit, args.subset)
        elif args.command == "compare":
            from adaptive_rag.annotation32.quality import compare

            if args.output.exists():
                raise ValueError("Choose a new comparison output directory")
            if args.subset == "audit":
                from adaptive_rag.annotation32.workflow import require_audit_freeze

                frozen = require_audit_freeze(WORK)
            _, items = load_items(args.subset)
            human = read_jsonl(args.human) if args.human.is_file() else []
            llm = read_jsonl(args.llm) if args.llm.is_file() else []
            result, errors = compare(
                human, llm, items, read_jsonl(PACKAGE / "coordinator/mapping.jsonl")
            )
            if args.subset == "audit":
                from adaptive_rag.annotation32.workflow import audit_decision

                if any(
                    r.get("generation_identity", {}).get("config") != frozen["config"] for r in llm
                ):
                    raise ValueError("Audit judgments differ from frozen generation candidate")
                result["audit_decision"] = audit_decision(result, frozen["criteria"])
            result["input_hashes"] = {
                str(f): file_hash(f) for f in (args.human, args.llm) if f.is_file()
            }
            save_json(args.output / "agreement.json", result)
            save_json(args.output / "error_candidates.json", {"candidates": errors})
            (args.output / "REPORT.md").write_bytes(
                (
                    "# Human–LLM agreement\n\nStatus: "
                    + result["status"]
                    + "\n\n"
                    + json.dumps(result, ensure_ascii=False, indent=2)
                    + "\n\nError candidates are in error_candidates.json. "
                    "Semantic causes require evidence review; "
                    "no causal explanation inferred from grade differences alone.\n"
                ).encode("utf-8")
            )
        else:
            from adaptive_rag.annotation32.config import load_config
            from adaptive_rag.annotation32.workflow import freeze

            result = freeze(
                load_config(),
                args.preflight,
                args.human,
                args.llm,
                args.criteria,
                accept_proposed=args.accept_proposed_criteria,
            )
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return (
            2
            if result.get("status")
            in ("failed", "awaiting_human_judgments", "awaiting_llm_judgments")
            else 0
        )
    except (ValueError, OSError, KeyError):
        p.exit(2, "Stage-3.2 validation failed; check prerequisites (credentials omitted)\n")


if __name__ == "__main__":
    raise SystemExit(main())
