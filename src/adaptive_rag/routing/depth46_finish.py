"""CPU finisher: wait for the single GPU worker, verify, test and seal outputs."""

import fcntl
import os
import subprocess
import time
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.depth46 import DOCS, ROOT
from adaptive_rag.routing.robust432 import save


def command(args, name):
    with (ROOT / f"logs/{name}.log").open("w") as stream:
        result = subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT, check=False)
    if result.returncode:
        raise RuntimeError(f"{name} failed; see saved log")


def seal():
    verification = read_json(ROOT / "verification.json")
    assert verification["status"] == "PASS"
    gate = read_json(ROOT / "decision_gate.json")
    for name in ("tests", "lint", "format"):
        assert (ROOT / f"logs/{name}.log").exists()
    source = ROOT / "source_snapshot"
    source.mkdir(exist_ok=True)
    for folder, pattern in (
        (Path("src/adaptive_rag/routing"), "depth46*.py"),
        (Path("tests/unit"), "test_depth46*.py"),
        (DOCS, "*.md"),
    ):
        for p in folder.glob(pattern):
            (source / p.name).write_bytes(p.read_bytes())
    save(
        ROOT / "status.json",
        {
            "status": "COMPLETED",
            "recommendation": gate["recommendation"],
            "completed_at": timestamp(),
            "hold": True,
        },
    )
    manifest = read_json(ROOT / "run_manifest.json")
    manifest.update(
        status="COMPLETED",
        completed_at=timestamp(),
        recommendation=gate["recommendation"],
        new_router_fits=0,
        new_llm_calls=0,
        cohort_exclusions=0,
        hold=True,
    )
    save(ROOT / "run_manifest.json", manifest)
    outputs = {
        str(p): file_hash(p)
        for p in ROOT.rglob("*")
        if p.is_file()
        and p.name != "completion.json"
        and str(p.relative_to(ROOT)) != "logs/finisher.log"
        and not p.name.endswith(".lock")
    }
    save(
        ROOT / "completion.json",
        {
            "completed_at": timestamp(),
            "status": "COMPLETED",
            "stage": "4.6A/B",
            "recommendation": gate["recommendation"],
            "source_sha256": {
                str(p): file_hash(p) for p in Path("src/adaptive_rag/routing").glob("depth46*.py")
            },
            "report_sha256": {str(p): file_hash(p) for p in DOCS.glob("*.md")},
            "output_sha256": outputs,
            "new_router_fits": 0,
            "llm_calls": 0,
            "test_access": False,
            "hold": True,
            "excluded_active_journal": "logs/finisher.log (written while sealing; other logs hashed)",
            "verification": verification,
        },
    )


def run():
    ROOT.mkdir(exist_ok=True, parents=True)
    with (ROOT / "finisher.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (ROOT / "completion.json").exists():
            print("Completed; no overwrite")
            return
        while not (ROOT / "worker_completion.json").exists():
            if (ROOT / "blocker.json").exists():
                raise ValueError("GPU compatibility blocker retained; finisher will not proceed")
            time.sleep(5)
        print("GPU complete; starting offline analysis", flush=True)
        python = str(Path(".venv-router/bin/python").absolute())
        for module, name in (
            ("depth46_analysis", "analysis"),
            ("depth46_reports", "reports"),
            ("depth46_verify", "verification"),
        ):
            command([python, "-u", "-m", f"adaptive_rag.routing.{module}"], name)
            print(name + " passed", flush=True)
        command([python, "-m", "pytest", "-q"], "tests")
        command(
            [".venv-annotation/bin/ruff", "check", "--line-length", "120", "src", "tests"], "lint"
        )
        command([".venv-annotation/bin/ruff", "format", "--check", "src", "tests"], "format")
        seal()
        print("Completed and sealed; no next-stage execution", flush=True)


if __name__ == "__main__":
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/adaptive-rag-depth46-mpl")
    run()
