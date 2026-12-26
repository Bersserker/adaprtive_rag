"""Register a fixed stage 3 plan, or execute it; never dispatch stages 4/5."""

import argparse
import json
from pathlib import Path

from adaptive_rag.evaluation.pilot import register_plan, run_pilot


def main(argv=None):
    parser = argparse.ArgumentParser(description="Development-only binary Pilot Oracle")
    commands = parser.add_subparsers(dest="command", required=True)
    registration = commands.add_parser("register")
    registration.add_argument(
        "--config", type=Path, default=Path("configs/evaluation/stage3_binary.json")
    )
    registration.add_argument(
        "--protocol", type=Path, default=Path("docs/oracle/STAGE3_PROTOCOL.md")
    )
    registration.add_argument("--plan", type=Path, default=Path("docs/oracle/STAGE3_PLAN.json"))
    run = commands.add_parser("run")
    run.add_argument("--plan", type=Path, default=Path("docs/oracle/STAGE3_PLAN.json"))
    run.add_argument("--output", type=Path, default=Path("artifacts/runs/stage3"))
    args = parser.parse_args(argv)
    try:
        if args.command == "register":
            result = register_plan(args.config, args.protocol, args.plan)
            result = {
                "status": "registered",
                "plan": str(args.plan),
                "counts": result["inputs"]["counts"],
            }
        else:
            result = run_pilot(args.plan, args.output)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if result.get("status") == "failed" else 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
