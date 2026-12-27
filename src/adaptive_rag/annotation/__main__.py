"""Explicit stage 3.1 commands; no auto retrieval, training or graded scoring."""

import argparse
import json
from pathlib import Path

from adaptive_rag.data.io import read_jsonl, write_json, write_jsonl


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "analyze"):
        p = sub.add_parser(name)
        p.add_argument("--run", type=Path, required=True)
        p.add_argument("--output", type=Path, required=True)
        if name == "prepare":
            p.add_argument("--data", type=Path, default=Path("data/processed/dev_v1"))
    p = sub.add_parser("llm")
    p.add_argument("--items", type=Path, required=True)
    p.add_argument("--judgments", type=Path, required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--limit", type=int, default=5)
    p = sub.add_parser("export")
    p.add_argument("--items", type=Path, required=True)
    p.add_argument("--judgments", type=Path, required=True)
    p.add_argument("--kind", choices=("human", "llm", "adjudicated"), required=True)
    p.add_argument("--reviewer", required=True)
    p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("agreement")
    p.add_argument("--left", type=Path, required=True)
    p.add_argument("--right", type=Path, required=True)
    p.add_argument("--mapping", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            from adaptive_rag.annotation.prepare import prepare

            result = prepare(args.run, args.data, args.output)
        elif args.command == "analyze":
            from adaptive_rag.annotation.analysis import report

            result = report(args.run, args.output)
        elif args.command == "llm":
            from adaptive_rag.annotation.llm import annotate

            result = annotate(args.items, args.judgments, args.config, args.limit)
            print(json.dumps(result, ensure_ascii=False))
            return int(bool(result["failed_items"]))
        elif args.command == "export":
            from adaptive_rag.annotation.store import Store
            from adaptive_rag.data.io import file_hash

            if args.output.exists():
                raise ValueError("Refusing to overwrite an existing export")
            store = Store(args.judgments, args.kind, file_hash(args.items))
            payload = store.export(args.reviewer)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(payload, encoding="utf-8")
            result = {"exported": len(payload.splitlines()), "output": str(args.output)}
        else:
            from adaptive_rag.annotation.quality import compare

            if args.output.exists():
                raise ValueError("Choose a fresh agreement output path")
            result, disputes = compare(
                read_jsonl(args.left), read_jsonl(args.right), read_jsonl(args.mapping)
            )
            write_json(args.output, result)
            write_jsonl(args.output.with_suffix(".disagreements.jsonl"), disputes)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, f"stage3.1 error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
