"""Seal completed archived-probe feasibility experiment after no-fit verification."""

import argparse
import importlib.metadata
import platform
import shutil
import subprocess
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.routing.probe433 import PRIOR, ROOT, verify_registration
from adaptive_rag.routing.robust432 import save


def run():
    registration = verify_registration()
    v = read_json(ROOT / "verification.json")
    assert v["status"] == "passed" and v["head_models_verified"] == 252
    assert v["byte_exact_report_replay_files"] == 20
    assert "305 passed" in (ROOT / "tests.log").read_text()
    assert "8 passed" in (ROOT / "targeted_tests.log").read_text()
    assert "All checks passed!" in (ROOT / "lint.log").read_text()
    assert "already formatted" in (ROOT / "format.log").read_text()
    reports = read_json(ROOT / "report_manifest.json")["reports"]
    assert len(reports) == 8 and all((ROOT / name).exists() for name in reports)
    files = list(Path("src/adaptive_rag/routing").glob("probe433*.py"))
    files += [Path("tests/unit/test_probe433.py"), Path("docs/routing/STAGE4_3_3.md")]
    for p in files:
        out = ROOT / "source_snapshot" / p
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, out)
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
    heads = [read_json(p) for p in (ROOT / "fits").rglob("head*.json")]
    save(
        ROOT / "run_manifest.json",
        {
            "stage": "4.3.3",
            "status": "completed_exploratory",
            "sealed_at": timestamp(),
            "registered_at": registration["registered_at"],
            "git_revision": revision,
            "working_tree_dirty": True,
            "source_sha256": {str(p): file_hash(p) for p in files},
            "registration_sha256": file_hash(ROOT / "plans/registration.json"),
            "folds_sha256": file_hash(ROOT / "plans/folds.json"),
            "P0_completion_sha256": file_hash(PRIOR / "completion.json"),
            "actual_new_heads": len(heads),
            "actual_boosting_stages": sum(h["n_iter"] for h in heads),
            "P0_refits": 0,
            "new_preprocessing_fits": 0,
            "feature_shape": [3061, 38],
            "saved_probe_depth": 10,
            "online_parent_depth": 50,
            "overlap20_available": False,
            "final_policy": read_json(ROOT / "final_policy.json"),
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "threads": 4,
                "versions": {p: importlib.metadata.version(p) for p in versions},
            },
            "new_retrieval": 0,
            "new_encoder": 0,
            "new_reranker": 0,
            "LLM_API_calls": 0,
            "external_cohort_evaluation": False,
            "online_latency_measured": False,
            "execution_cost": read_json(ROOT / "execution_cost.json"),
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
            "created_at": timestamp(),
            "verification": v,
            "hold": True,
            "next_stage": "not_started",
            "output_sha256": hashes,
        },
    )
    print("Sealed", len(hashes), "output files")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
