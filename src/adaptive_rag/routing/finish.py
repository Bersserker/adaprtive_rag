"""Wait for the existing retrieval worker, then finish the authorized Stage4.1."""

import argparse
import os
import subprocess
import sys
import time

from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.data import ROOT


def command(args, log, env):
    with (ROOT / "reports" / log).open("w", encoding="utf-8") as output:
        subprocess.run(args, stdout=output, stderr=subprocess.STDOUT, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-retrieval", action="store_true")
    parser.add_argument("--resume-after-training", action="store_true")
    args = parser.parse_args()
    state = ROOT / "manifests/pipeline_status.json"
    last_print = -1e10
    while True:
        status = read_json(ROOT / "manifests/retrieval_status.json")
        if status["status"] == "completed":
            break
        if not args.wait_retrieval:
            raise ValueError("Existing retrieval still running; use --wait-retrieval")
        if time.monotonic() - last_print >= 60:
            print("Waiting for existing retrieval:", status, flush=True)
            last_print = time.monotonic()
        atomic_json(state, {"status": "waiting_for_existing_retrieval", "updated_at": timestamp()})
        time.sleep(10)
    env = {
        **os.environ,
        "PYTHONPATH": "src",
        "OMP_NUM_THREADS": "4",
        "OPENBLAS_NUM_THREADS": "4",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "MPLCONFIGDIR": "/tmp/stage41-matplotlib",
    }
    for module, log in [
        ("train", "TRAINING_LOG.txt"),
        ("report", "REPORT_LOG.txt"),
        ("verify", "VERIFICATION_LOG.txt"),
    ]:
        if module == "train" and args.resume_after_training:
            if read_json(ROOT / "manifests/training_status.json")["status"] != "completed":
                raise ValueError("Training must be complete before resuming reports and checks")
            continue
        atomic_json(state, {"status": module, "updated_at": timestamp()})
        print("Stage4.1:", module, flush=True)
        command([sys.executable, "-u", "-m", "adaptive_rag.routing." + module], log, env)
    print("Stage4.1: full pytest and Ruff", flush=True)
    atomic_json(state, {"status": "automatic_tests", "updated_at": timestamp()})
    command([sys.executable, "-m", "pytest", "-q"], "TEST_RESULTS.txt", env)
    # A frozen descriptive string in the registered data module is 113 columns.
    # Lint uses an explicit120 bound; formatter uses repository100; no registered code edits.
    command(
        [".venv-annotation/bin/ruff", "check", "--line-length", "120", "src", "tests"],
        "LINT_RESULTS.txt",
        env,
    )
    command(
        [".venv-annotation/bin/ruff", "format", "--check", "src", "tests"],
        "FORMAT_RESULTS.txt",
        env,
    )
    command(
        [sys.executable, "-m", "adaptive_rag.routing.verify"], "FINAL_VERIFICATION_LOG.txt", env
    )
    text = (ROOT / "reports/TEST_RESULTS.txt").read_text()
    with (ROOT / "reports/STAGE4_1_SUMMARY.md").open("a", encoding="utf-8") as report:
        report.write("\n## Автоматические проверки\n\n" + text.strip().splitlines()[-1] + "\n\n")
        report.write(
            "Ruff lint (line-length120) и default format check: passed. "
            "Зарегистрированный source/config не изменён. "
            "См. manifests/verification.json и полные test logs. "
            "В тестах есть tiny synthetic fixture — это инженерная проверка, "
            "не научные результаты.\n"
        )
    atomic_json(
        ROOT / "manifests/reports.json",
        {str(p): file_hash(p) for p in (ROOT / "reports").glob("*.md")},
    )
    atomic_json(state, {"status": "completed", "updated_at": timestamp()})
    atomic_json(
        ROOT / "completion.json",
        {
            "stage": "4.1",
            "status": "completed_exploratory",
            "completed_at": timestamp(),
            "plan_sha256": file_hash(ROOT / "plans/STAGE4_1_PLAN.json"),
            "verification": read_json(ROOT / "manifests/verification.json"),
            "pytest_summary": text.strip().splitlines()[-1],
            "no_test_audit_judgments_llm_production_annotation": True,
            "production_graded_qrels": "HOLD",
            "artifact_hashes": {
                str(p): file_hash(p)
                for p in sorted(ROOT.rglob("*"))
                if p.is_file() and p.name != "completion.json"
            },
        },
    )
    print("STAGE4.1 COMPLETE", flush=True)


if __name__ == "__main__":
    main()
