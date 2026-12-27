"""Probe /models and up to ten calibration examples; writes no human/LLM judgment DB."""

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from adaptive_rag.annotation32.config import load_config  # noqa: E402
from adaptive_rag.annotation32.llm import preflight  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--env-file", type=Path, default=Path(".env"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--models-only", action="store_true")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--timeout", type=float)
    p.add_argument("--retries", type=int)
    p.add_argument("--allow-remote", action="store_true")
    a = p.parse_args()
    try:
        c = load_config(a.env_file)
        if c.mode == "remote" and not a.allow_remote:
            raise ValueError(
                "Remote requests require explicit --allow-remote in addition to configuration"
            )
        if a.timeout is not None:
            c = replace(c, timeout=a.timeout)
        if a.retries is not None:
            c = replace(c, max_retries=a.retries)
        report = preflight(c, a.output, a.limit, a.models_only)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0 if report["status"] in ("passed", "models_only") else 2
    except (ValueError, OSError):
        p.exit(2, "API preflight configuration/output error (details/credentials omitted)\n")


if __name__ == "__main__":
    raise SystemExit(main())
