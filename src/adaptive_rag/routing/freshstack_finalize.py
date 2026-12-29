"""Seal completed FreshStack artifacts only after all technical and real replay checks."""

import argparse
import shutil
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.freshstack_data import ROOT, check_prior, save


def run():
    check_prior()
    verification = read_json(ROOT / "verification.json")
    replay = read_json(ROOT / "manifests/rank_replay.json")
    assert (
        verification["status"] == "passed" and replay["status"] == "passed" and replay["cells"] == 8
    )
    tests = (ROOT / "logs/tests.log").read_text().strip().splitlines()[-1]
    assert "passed" in tests and "failed" not in tests
    assert (ROOT / "logs/lint.log").read_text().strip() == "All checks passed!"
    assert "already formatted" in (ROOT / "logs/format.log").read_text()
    assert len(list((ROOT / "reports").glob("*.md"))) == 11
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    inputs = read_json(ROOT / "manifests/worker_inputs_first_launch.json")
    assert file_hash(Path("artifacts/stage4_1/models/ridge_all.joblib")) == plan["router_sha256"]
    sourcefiles = [
        *Path("src/adaptive_rag/routing").glob("freshstack*.py"),
        Path("tests/unit/test_freshstack.py"),
        Path("docs/routing/STAGE4_2B_FRESHSTACK.md"),
        Path("requirements/freshstack.txt"),
    ]
    for p in sourcefiles:
        target = ROOT / "source_snapshot" / p
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, target)
    save(
        ROOT / "run_manifest.json",
        {
            "stage": "4.2B",
            "status": "completed_exploratory",
            "domain": "langchain",
            "started_at": inputs["created_at"],
            "completed_at": timestamp(),
            "plan_sha256": file_hash(ROOT / "plans/EXPERIMENT_PLAN.json"),
            "dataset_manifest_sha256": file_hash(ROOT / "dataset_manifest.json"),
            "worker_first_inputs_sha256": file_hash(
                ROOT / "manifests/worker_inputs_first_launch.json"
            ),
            "router_sha256": plan["router_sha256"],
            "source_sha256": {str(p): file_hash(p) for p in sourcefiles},
            "runtime": read_json(ROOT / "manifests/execution.json"),
            "statistical_protocol": plan["statistics"],
            "official_code_provenance": read_json(ROOT / "manifests/official_source_manifest.json"),
            "frozen_pool_and_model_preserved": True,
            "hold": "unchanged",
            "stage43": "not_started",
        },
    )
    save(ROOT / "pipeline_status.json", {"phase": "completed", "updated_at": timestamp()})
    save(
        ROOT / "completion.json",
        {
            "stage": "4.2B",
            "status": "completed_exploratory",
            "completed_at": timestamp(),
            "verification": verification,
            "real_rank_replay": replay,
            "pytest_summary": tests,
            "run_manifest_sha256": file_hash(ROOT / "run_manifest.json"),
            "artifact_sha256": {
                str(p.relative_to(ROOT)): file_hash(p)
                for p in sorted(ROOT.rglob("*"))
                if p.is_file() and p != ROOT / "completion.json" and p.name != "worker.lock"
            },
            "production_graded_qrels": "HOLD",
            "stage43": "proposal_only_not_started",
        },
    )
    print("FRESHSTACK STAGE4.2B COMPLETED", tests)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    run()
