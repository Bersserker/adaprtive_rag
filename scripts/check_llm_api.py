"""Current diagnostic: TCP and /models only; POST diagnostics belong to the ten-pair smoke."""

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from adaptive_rag.annotation32.config import load_config  # noqa: E402
from adaptive_rag.annotation32.lan import atomic_json, check  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--env-file", type=Path, default=Path(".env"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--models-only",
        action="store_true",
        help="Compatible flag: diagnostics always use TCP + models",
    )
    p.add_argument("--timeout", type=float)
    p.add_argument("--retries", type=int)
    a = p.parse_args()
    if a.output.exists():
        p.exit(2, "Choose a fresh diagnostic output path\n")
    try:
        c = load_config(a.env_file)
        if not a.env_file.exists() and not c.model:
            raise ValueError("Configure the actual endpoint first")
        if a.timeout is not None:
            c = replace(c, timeout=a.timeout)
        if a.retries is not None:
            c = replace(c, max_retries=a.retries)
        report = check(c)
    except (ValueError, OSError):
        report = {
            "status": "not_configured_or_invalid",
            "diagnostic": "Configure an exact permitted host/port/model in .env; secret omitted",
        }
    atomic_json(a.output, report)
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
