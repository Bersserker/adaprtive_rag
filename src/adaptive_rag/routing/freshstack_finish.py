"""Wait for the single existing worker, then evaluate/report/test; never starts retrieval."""

import argparse
import os
import subprocess
import sys
import time

from adaptive_rag.data.io import read_json, timestamp
from adaptive_rag.routing.freshstack_data import ROOT, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    while not (ROOT / "manifests/worker_completion.json").exists():
        if not args.wait:
            raise ValueError("Worker not complete; --wait does not start a duplicate worker")
        try:
            print(
                "Waiting for current FreshStack worker:",
                read_json(ROOT / "status.json"),
                flush=True,
            )
        except (ValueError, FileNotFoundError):
            pass
        time.sleep(50)
    env = {
        **os.environ,
        "PYTHONPATH": "src",
        "OMP_NUM_THREADS": "4",
        "OPENBLAS_NUM_THREADS": "4",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "MPLCONFIGDIR": "/tmp/freshstack-mpl",
    }
    for module in ["freshstack_evaluate", "freshstack_reports", "freshstack_verify"]:
        save(ROOT / "pipeline_status.json", {"phase": module, "updated_at": timestamp()})
        print("FreshStack:", module, flush=True)
        with (ROOT / "logs" / (module + ".log")).open("w", encoding="utf-8") as out:
            subprocess.run(
                [sys.executable, "-u", "-m", "adaptive_rag.routing." + module],
                stdout=out,
                stderr=subprocess.STDOUT,
                env=env,
                check=True,
            )
    for command, log in [
        ([sys.executable, "-m", "pytest", "-q"], "tests.log"),
        (
            [".venv-annotation/bin/ruff", "check", "--line-length", "120", "src", "tests"],
            "lint.log",
        ),
        ([".venv-annotation/bin/ruff", "format", "--check", "src", "tests"], "format.log"),
    ]:
        with (ROOT / "logs" / log).open("w", encoding="utf-8") as out:
            subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, env=env, check=True)
    save(
        ROOT / "pipeline_status.json",
        {
            "phase": "cpu_analysis_and_checks_completed_rank_replay_pending",
            "updated_at": timestamp(),
        },
    )
    print(
        "CPU analysis/tests complete. Real2query rank replay and final manifest still required.",
        flush=True,
    )


if __name__ == "__main__":
    main()
