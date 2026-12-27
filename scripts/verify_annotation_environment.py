"""Portable annotation runtime/provenance check; no API or model execution."""

import argparse
import importlib.metadata
import json
import platform
import sqlite3
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artifacts", action="store_true")
    args = p.parse_args()
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("The portable annotation environment requires Python 3.12")
    result = {
        "python": sys.version,
        "platform": platform.platform(),
        "sqlite": sqlite3.sqlite_version,
        "timezone": str(ZoneInfo("Europe/Moscow")),
        "packages": {
            name: importlib.metadata.version(name)
            for name in ("streamlit", "jsonschema", "numpy", "pytest")
        },
    }
    if args.artifacts:
        from adaptive_rag.annotation32.migration import verify_source

        result["artifacts"] = verify_source(Path.cwd())
    print(json.dumps(result, ensure_ascii=True, indent=2))
