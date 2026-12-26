"""Run: python -m adaptive_rag.retrieval COMMAND."""

import argparse
import json
from pathlib import Path

from adaptive_rag.retrieval.models import download_models, model_plan
from adaptive_rag.retrieval.run import read_config, run_retrieval


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage 2 retrieval; no Oracle, training or test")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("model-plan", "download-models"):
        command = sub.add_parser(name)
        command.add_argument("--manifest", type=Path, default=Path("configs/retrieval/models.json"))
        if name == "download-models":
            command.add_argument("--directory", type=Path, default=Path("artifacts/models"))
            command.add_argument("--approved-bytes", type=int, default=0)
    command = sub.add_parser("run")
    command.add_argument("--config", type=Path, required=True)
    command.add_argument("--data", type=Path, required=True)
    command.add_argument("--output", type=Path, required=True)
    command.add_argument(
        "--strategies", nargs="+", default=["bm25", "dense", "hybrid_rrf", "hybrid_rerank"]
    )
    command.add_argument("--query-limit", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        if args.command == "model-plan":
            result = model_plan(args.manifest)
        elif args.command == "download-models":
            result = download_models(args.manifest, args.directory, args.approved_bytes)
        else:
            result = run_retrieval(
                args.data, read_config(args.config), args.output, args.strategies, args.query_limit
            )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result.get("status") == "failed" else 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
