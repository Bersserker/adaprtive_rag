"""Explicit calibration freeze and audit gate. Never selects/tunes on audit data."""

from pathlib import Path

from adaptive_rag.annotation32.common import GUIDELINES, PACKAGE, WORK, load_items, save_json
from adaptive_rag.annotation32.quality import compare
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp


def method_files():
    return [
        GUIDELINES,
        Path("configs/annotation32/acceptance.proposed.json"),
        Path("requirements/annotation.lock.txt"),
        Path("requirements/annotation-windows.lock.txt"),
        Path("docs/oracle/GRADED_ORACLE_PROTOCOL.md"),
        *sorted(Path("src/adaptive_rag/annotation").glob("*.py")),
        *sorted(Path("src/adaptive_rag/annotation32").glob("*.py")),
    ]


def freeze(
    config,
    preflight_path,
    human_path,
    llm_path,
    criteria_path,
    work=WORK,
    package=PACKAGE,
    accept_proposed=False,
):
    from adaptive_rag.annotation32.llm import identity

    target = work / "freeze.json"
    if target.exists():
        raise ValueError("Freeze already exists; retain it and register a new method version")
    if not accept_proposed:
        raise ValueError(
            "Explicit acceptance of calibration-only criteria is required before audit"
        )
    items_path, items = load_items("calibration", package)
    checked = read_json(preflight_path)
    if checked.get("status") != "passed" or checked["identity"] != identity(config, items_path):
        raise ValueError("Matching successful preflight is required")
    human, llm = read_jsonl(human_path), read_jsonl(llm_path)
    report, _ = compare(human, llm, items, read_jsonl(package / "coordinator/mapping.jsonl"))
    if report["status"] != "complete":
        raise ValueError("All calibration pairs require independent real human and LLM judgments")
    if any(r.get("guidelines_sha256") != file_hash(GUIDELINES) for r in human + llm):
        raise ValueError("Judgments require current guidelines provenance")
    expected = identity(config, items_path)
    if any(
        r.get("model_name") != config.model
        or r.get("model_revision") != config.model_revision
        or r.get("prompt_sha256") != expected["prompt_sha256"]
        or r.get("generation_identity", {}).get("config_sha256") != expected["config_sha256"]
        for r in llm
    ):
        raise ValueError("Calibration LLM judgments do not match the candidate being frozen")
    criteria = read_json(criteria_path)
    required = {
        "minimum_quadratic_weighted_kappa",
        "minimum_kappa_ci_lower",
        "minimum_binary_accuracy",
        "maximum_severe_difference_rate",
        "require_full_paired_coverage",
        "require_exact_valid_evidence",
    }
    if not required <= criteria.keys():
        raise ValueError("Incomplete acceptance criteria")
    # Calibration is a tuning set; its score need not meet audit thresholds to freeze a candidate.
    paths = [*method_files(), preflight_path, human_path, llm_path, criteria_path, items_path]
    hashes = {}
    root = Path.cwd().resolve()
    for p in paths:
        relative = p.resolve().relative_to(root).as_posix()
        hashes[relative] = file_hash(p)
    record = {
        "stage": "3.2",
        "status": "candidate_frozen_before_audit",
        "frozen_at": timestamp(),
        "config": config.public(),
        "preflight_sha256": file_hash(preflight_path),
        "criteria": criteria,
        "sha256": hashes,
        "calibration_pairs": report["paired"],
        "audit_items_sha256": read_json(package / "manifest.json")["files_sha256"][
            "reviewer/audit.jsonl"
        ],
        "calibration_report": report,
        "audit_tuning_allowed": False,
    }
    save_json(target, record)
    return record


def audit_available(work=WORK):
    path = work / "freeze.json"
    if not path.is_file():
        return False
    try:
        record = read_json(path)
        return record["status"] == "candidate_frozen_before_audit" and all(
            Path(name).is_file() and file_hash(Path(name)) == sha
            for name, sha in record["sha256"].items()
        )
    except (ValueError, KeyError, OSError):
        return False


def require_audit_freeze(work, config=None, preflight=None, package=PACKAGE):
    if not audit_available(work):
        raise ValueError("Audit locked: complete calibration and create an unchanged method freeze")
    record = read_json(work / "freeze.json")
    if config is not None and record["config"] != config.public():
        raise ValueError("Audit configuration differs from frozen candidate")
    if preflight is not None and record["preflight_sha256"] != file_hash(preflight):
        raise ValueError("Audit preflight differs from freeze")
    if file_hash(package / "reviewer/audit.jsonl") != record["audit_items_sha256"]:
        raise ValueError("Audit membership changed")
    return record


def audit_decision(report, criteria):
    if report["status"] != "complete":
        return "INCOMPLETE"
    metrics = report["overall"]
    interval = (
        report["bootstrap"].get("intervals", {}).get("quadratic_weighted_kappa", {}).get("ci")
    )
    if interval is None or metrics["quadratic_weighted_kappa"] is None:
        return "INDETERMINATE"
    passed = (
        metrics["quadratic_weighted_kappa"] >= criteria["minimum_quadratic_weighted_kappa"]
        and interval[0] >= criteria["minimum_kappa_ci_lower"]
        and metrics["binary_accuracy"] >= criteria["minimum_binary_accuracy"]
        and metrics["severe_difference_at_least_2"] <= criteria["maximum_severe_difference_rate"]
    )
    return "PASS_REQUIRES_EVIDENCE_REVIEW" if passed else "FAIL_REGISTER_NEW_INDEPENDENT_AUDIT"
