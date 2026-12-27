"""Verify/import an allowlisted artifact bundle into a matching clone."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from adaptive_rag.annotation32.migration import import_bundle  # noqa: E402

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    print(json.dumps(import_bundle(a.archive, a.root, a.sha256, a.verify_only), indent=2))
