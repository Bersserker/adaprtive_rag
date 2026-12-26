"""Stage 1 command line interface; no retrieval or router commands."""

import argparse
import json
import sys
from pathlib import Path
from urllib.error import URLError

from adaptive_rag.data.audit import audit_raw
from adaptive_rag.data.importer import import_k8s
from adaptive_rag.data.io import read_json, write_json
from adaptive_rag.data.pooling import build_pool
from adaptive_rag.data.prepare import prepare_dev, verify_prepared
from adaptive_rag.data.source import download, download_plan, source_config, verify_remote
from adaptive_rag.data.validate import validate_dataset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Adaptive RAG stage 1: development-only data")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in (
        "data-plan",
        "verify-source",
        "download",
        "audit-data",
        "import-data",
        "prepare-dev",
    ):
        command = sub.add_parser(name)
        command.add_argument("--config", type=Path, default=Path("configs/data/k8s_docs.json"))
        if name in {"download", "audit-data", "import-data", "prepare-dev"}:
            command.add_argument("--raw", type=Path, default=Path("data/raw/k8s_docs"))
        if name in {"audit-data", "import-data", "prepare-dev"}:
            command.add_argument(
                "--mode",
                choices=["graded_research", "binary_pilot"],
                default="binary_pilot" if name == "prepare-dev" else "graded_research",
            )
            command.add_argument(
                "--review", type=Path, default=Path("configs/data/dev_v1_review.json")
            )
            command.add_argument(
                "--pilot-config", type=Path, default=Path("configs/evaluation/pilot_binary.json")
            )
        if name == "prepare-dev":
            command.add_argument("--output", type=Path, default=Path("data/processed/dev_v1"))
        if name == "import-data":
            command.add_argument("--output", type=Path, default=Path("data/processed/k8s_docs_dev"))
            command.add_argument(
                "--audit-report", type=Path, default=Path("artifacts/reports/raw_audit.json")
            )
        if name == "audit-data":
            command.add_argument("--data", type=Path, default=Path("data/processed/dev_v1"))
            command.add_argument(
                "--report", type=Path, default=Path("artifacts/reports/raw_audit.json")
            )
        if name == "verify-source":
            command.add_argument(
                "--report", type=Path, default=Path("artifacts/reports/source.json")
            )
    for name in ("validate-data", "smoke", "data-gate"):
        command = sub.add_parser(name)
        default = "data/fixtures/synthetic" if name == "smoke" else "data/processed/k8s_docs_dev"
        command.add_argument("--data", type=Path, default=Path(default))
        command.add_argument("--report", type=Path, default=None)
        command.add_argument(
            "--mode", choices=["graded_research", "binary_pilot"], default="graded_research"
        )
    plan = sub.add_parser("pilot-plan")
    plan.add_argument("--config", type=Path, default=Path("configs/evaluation/pilot_binary.json"))
    pool = sub.add_parser("pool-pilot")
    pool.add_argument("--data", type=Path, default=Path("data/processed/dev_v1"))
    pool.add_argument("--rankings", type=Path, required=True)
    pool.add_argument("--output", type=Path, default=Path("artifacts/annotation/pilot_pool.csv"))
    args = parser.parse_args(argv)
    try:
        if args.command in {"validate-data", "smoke", "data-gate"}:
            result = validate_dataset(args.data, mode=args.mode)
            if args.command == "smoke" and not result["synthetic"]:
                raise ValueError("Smoke requires explicitly synthetic data")
            if args.report:
                write_json(args.report, result)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if not result["structural_validation_passed"]:
                return 1
            ready = (
                result["pilot_data_ready"]
                if args.mode == "binary_pilot"
                else result["scientific_ready"]
            )
            if args.command == "data-gate" and not ready:
                print("Scientific data gate NOT passed; see scientific_blockers.", file=sys.stderr)
                return 2
        elif args.command == "pilot-plan":
            print(json.dumps(read_json(args.config), ensure_ascii=False, indent=2))
        elif args.command == "pool-pilot":
            print(
                json.dumps(
                    build_pool(args.data, args.rankings, args.output), ensure_ascii=False, indent=2
                )
            )
        else:
            config = source_config(args.config)
            if args.command == "data-plan":
                result = download_plan(config)
            elif args.command == "verify-source":
                result = verify_remote(config)
                write_json(args.report, result)
            elif args.command == "download":
                result = download(config, args.raw)
            elif args.command == "audit-data":
                if args.mode == "binary_pilot":
                    result = verify_prepared(
                        config,
                        args.raw,
                        read_json(args.review),
                        read_json(args.pilot_config),
                        args.data,
                    )["validation"]
                else:
                    result = audit_raw(config, args.raw)
                write_json(args.report, result)
            elif args.command == "prepare-dev" or (
                args.command == "import-data" and args.mode == "binary_pilot"
            ):
                if args.mode != "binary_pilot":
                    raise ValueError("prepare-dev is only available in explicit binary_pilot mode")
                result = prepare_dev(
                    config,
                    args.raw,
                    read_json(args.review),
                    read_json(args.pilot_config),
                    args.output,
                )
            else:
                audit = audit_raw(config, args.raw)
                write_json(args.audit_report, audit)
                if not audit["source_integrity_passed"]:
                    print(json.dumps(audit, ensure_ascii=False, indent=2))
                    print(
                        "ERROR: raw source audit failed; import stopped without exclusions.",
                        file=sys.stderr,
                    )
                    return 1
                result = import_k8s(config, args.raw, args.output)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            if args.command == "audit-data" and not result.get(
                "structural_validation_passed", result.get("source_integrity_passed")
            ):
                return 1
            if args.command == "import-data" and not result.get(
                "structural_validation_passed",
                result.get("validation", {}).get("structural_validation_passed"),
            ):
                return 1
    except (OSError, ValueError, KeyError, TypeError, URLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0
