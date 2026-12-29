"""Seal completed Stage4.3.2B after tests and independent no-fit verification."""

import argparse
import importlib.metadata
import platform
import shutil
import subprocess
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.benefit432b import CONTROL, ROOT, verify_registration
from adaptive_rag.routing.robust432 import save


def run():
    registration = verify_registration()
    verification = read_json(ROOT / "verification.json")
    assert verification["status"] == "passed"
    assert verification["scalar_heads_checked"] == 252
    assert verification["byte_exact_report_replay_files"] == 22
    assert "295 passed" in (ROOT / "tests.log").read_text()
    assert "13 passed" in (ROOT / "targeted_tests_final.log").read_text()
    assert "All checks passed!" in (ROOT / "lint.log").read_text()
    assert "already formatted" in (ROOT / "format.log").read_text()
    reports = read_json(ROOT / "report_manifest.json")["reports"]
    assert len(reports) == 7
    assert all((ROOT / name).exists() for name in reports + ["STAGE_4_3_2B_PROTOCOL.md"])
    assert file_hash(ROOT / "final_transform.joblib") == file_hash(
        CONTROL / "fits/full_train/0/A2_transform.joblib"
    )
    files = list(Path("src/adaptive_rag/routing").glob("benefit432b*.py"))
    files += [Path("tests/unit/test_benefit432b.py"), Path("docs/routing/STAGE4_3_2B.md")]
    for path in files:
        snapshot = ROOT / "source_snapshot" / path
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, snapshot)
    versions = (
        "numpy",
        "scipy",
        "scikit-learn",
        "joblib",
        "torch",
        "transformers",
        "matplotlib",
        "pytest",
    )
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], text=True, capture_output=True, check=True
    ).stdout.strip()
    parameters = [read_json(p) for p in (ROOT / "fits").rglob("head*.json")]
    save(
        ROOT / "run_manifest.json",
        {
            "stage": "4.3.2B",
            "status": "completed_exploratory",
            "sealed_at": timestamp(),
            "registered_at": registration["registered_at"],
            "git_revision": revision,
            "working_tree_dirty": True,
            "source_sha256": {str(p): file_hash(p) for p in files},
            "registration_sha256": file_hash(ROOT / "plans/registration.json"),
            "folds_sha256": file_hash(ROOT / "plans/folds.json"),
            "control_completion_sha256": file_hash(CONTROL / "completion.json"),
            "actual_head_checkpoints": len(parameters),
            "actual_fit_calls": sum(p["fitted"] for p in parameters),
            "actual_B1_boosting_stages": sum(
                p["n_iter"] for p in parameters if p["family"] == "B1"
            ),
            "actual_preprocessing_fits": 0,
            "reused_fold_transforms": 24,
            "final_policy": read_json(ROOT / "final_policy.json"),
            "metrics_scope": "Original Train3061 only, component-grouped nested OOF",
            "feature_dim": 1065,
            "same_feature_set_as_Ridge_controls": False,
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "threads": 4,
                "versions": {p: importlib.metadata.version(p) for p in versions},
            },
            "costs": read_json(ROOT / "costs.json"),
            "new_retrieval_calls": 0,
            "encoder_forwards": 0,
            "LLM_API_calls": 0,
            "new_external_cohort_evaluation": False,
            "old_control_refits": 0,
            "primary_unchanged_sha256": file_hash(
                Path("artifacts/stage4_1/models/ridge_all.joblib")
            ),
            "hold": True,
            "blocker": "FS-TEXT-VERSION-PROVENANCE-001 open",
            "next_stage": "not_started",
        },
    )
    hashes = {
        str(p.relative_to(ROOT)): file_hash(p)
        for p in ROOT.rglob("*")
        if p.is_file() and p.name != "completion.json"
    }
    save(
        ROOT / "completion.json",
        {
            "status": "completed_exploratory",
            "timestamp": timestamp(),
            "verification": verification,
            "hold": True,
            "next_stage": "not_started",
            "output_sha256": hashes,
        },
    )
    print("Sealed", len(hashes), "output files")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
