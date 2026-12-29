"""Resume registered experiment and its documented final-save engineering correction."""

import argparse
import sys

from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.robust432 import (
    ROOT,
    TechnicalTransform,
    TextBank,
    run,
    verify_registration,
)
from adaptive_rag.routing.robust432_finish import run as finish


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    verify_registration()
    if (ROOT / "status.json").exists() and read_json(ROOT / "status.json")[
        "stage"
    ] == "fits_completed":
        print("All registered fits already saved; no refit")
        return
    sys.modules["__main__"].TextBank = TextBank
    sys.modules["__main__"].TechnicalTransform = TechnicalTransform
    try:
        run()
    except ValueError as exc:
        count = len(list((ROOT / "fits").rglob("A[012]_*.json")))
        if count != 87 or "0 sample(s)" not in str(exc) or "StandardScaler" not in str(exc):
            raise
        finish()


if __name__ == "__main__":
    with threadpool_limits(limits=4):
        main()
