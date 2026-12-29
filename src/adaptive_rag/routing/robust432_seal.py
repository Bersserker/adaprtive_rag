"""Seal completed research artifacts after checks, without fitting or evaluation."""

import argparse
import importlib.metadata
import platform
import shutil
import subprocess
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.robust432 import ROOT, save, verify_registration


def run():
    registration = verify_registration()
    verification = read_json(ROOT / "verification.json")
    assert verification["status"] == "passed" and verification["models_verified"] == 90
    assert "282 passed" in (ROOT / "tests.log").read_text()
    assert "14 passed" in (ROOT / "targeted_tests_final.log").read_text()
    assert "All checks passed!" in (ROOT / "lint.log").read_text()
    assert "already formatted" in (ROOT / "format.log").read_text()
    reports = read_json(ROOT / "report_manifest.json")["reports"]
    assert len(reports) == 7
    expected = reports + ["ROBUST_ROUTER_PROTOCOL.md", "ROBUST_FEATURE_TRANSFORMATIONS.md"]
    assert all((ROOT / name).exists() for name in expected)
    files = list(Path("src/adaptive_rag/routing").glob("robust432*.py"))
    files += [Path("tests/unit/test_robust432.py"), Path("docs/routing/STAGE4_3_2A.md")]
    for path in files:
        out = ROOT / "source_snapshot" / path
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out)
    packages = (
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
    manifest = {
        "stage": "4.3.2A",
        "status": "completed_exploratory",
        "sealed_at": timestamp(),
        "registered_at": registration["registered_at"],
        "git_revision": revision,
        "working_tree_dirty": True,
        "source_sha256": {str(p): file_hash(p) for p in files},
        "registration_sha256": file_hash(ROOT / "plans/registration.json"),
        "folds_sha256": file_hash(ROOT / "plans/folds.json"),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_threads_limit": 4,
            "packages": {p: importlib.metadata.version(p) for p in packages},
        },
        "actual_ridge_multioutput_fits": 90,
        "actual_scalar_heads": 360,
        "actual_text_banks": len(list((ROOT / "fits").rglob("text.joblib"))),
        "actual_technical_transforms": len(list((ROOT / "fits").rglob("*_transform.joblib"))),
        "registered_technical_transform_upper_budget": 72,
        "actual_count_note": (
            "54 transforms:18 inner banks*2+6 outer/full banks*3; "
            "registered72 allowance was an overestimate, no extra search"
        ),
        "primary_unchanged_sha256": file_hash(Path("artifacts/stage4_1/models/ridge_all.joblib")),
        "selection_protocol": "nested Train-only utility; no family winner chosen from aggregate OOF",
        "final_policy": read_json(ROOT / "final_policy.json"),
        "new_retrieval_calls": 0,
        "encoder_forwards": 0,
        "llm_api_calls": 0,
        "external_cohort_evaluation": False,
        "online_latency_measured": False,
        "hold": True,
        "freshstack_provenance_blocker": "FS-TEXT-VERSION-PROVENANCE-001 remains open",
        "next_stage": "not_started",
    }
    save(ROOT / "run_manifest.json", manifest)
    hashes = {
        str(p.relative_to(ROOT)): file_hash(p)
        for p in ROOT.rglob("*")
        if p.is_file() and p.name != "completion.json"
    }
    save(
        ROOT / "completion.json",
        {
            "status": "completed_exploratory",
            "created_at": timestamp(),
            "hold": True,
            "next_stage": "not_started",
            "verification": verification,
            "output_sha256": hashes,
        },
    )
    print("Sealed", len(hashes), "output files")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
