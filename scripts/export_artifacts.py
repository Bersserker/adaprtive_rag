"""Export only approved development artifacts, never environments/weights/secrets."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from adaptive_rag.annotation32.migration import export_bundle  # noqa: E402

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--root", type=Path, default=Path.cwd())
    a = p.parse_args()
    print(json.dumps(export_bundle(a.root, a.output), indent=2))
