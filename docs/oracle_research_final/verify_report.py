"""Verify report-only outputs and immutable saved inputs; never invoke experiments."""

import csv
import hashlib
import json
import re
import struct
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
checks = []


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(name, passed, detail=""):
    checks.append({"check": name, "passed": bool(passed), "detail": detail})


def load(path):
    return json.loads(path.read_text())


prior = load(OUT / "data/prior_files_sha256.json")
changed = []
for p, digest in prior["files"].items():
    path = ROOT / p
    if not path.is_file() or sha(path) != digest:
        changed.append(p)
check(
    "preexisting regular files unchanged",
    not changed,
    f"{len(prior['files'])} protected; changes={changed}",
)
sources = load(OUT / "data/source_artifacts_sha256.json")
for p, digest in sources.items():
    path = ROOT / p
    check("source hash: " + p, path.is_file() and sha(path) == digest)
num = load(OUT / "data/numerical_checks.json")
check(
    "saved outcome arithmetic/CI/seal checks",
    len(num) >= 9000 and all(r["passed"] for r in num),
    str(len(num)),
)
# Required artifacts and self-contained scientific status.
required = [
    "ORACLE_RESEARCH_FINAL_REPORT.md",
    "ORACLE_RESEARCH_EXECUTIVE_SUMMARY.md",
    "ORACLE_SUCCESS_JUSTIFICATION.md",
    "REVISED_RESEARCH_HYPOTHESIS.md",
    "ADAPTIVE_DEPTH_METHOD_PROPOSAL.md",
    "UPDATED_RESEARCH_PLAN.md",
    "THESIS_ORACLE_CHAPTER.md",
    "SCIENTIFIC_CLAIMS_TRACEABILITY.csv",
    "FIGURES_INDEX.md",
    "SOURCE_AUDIT.md",
    "README.md",
]
for name in required:
    check("deliverable " + name, (OUT / name).is_file())
text = (OUT / "ORACLE_RESEARCH_FINAL_REPORT.md").read_text()
check("17 report chapters", len(re.findall(r"^## Глава \d+\.", text, re.M)) == 17)
check("no unfilled placeholders", "<!--" not in text)
check("original H1 preserved", "H1" in text and "+0,02" in text and "1,2" in text)
check(
    "proposed H2 not frozen",
    "PROPOSED / REQUIRES APPROVAL" in text and "H2 требует независимой проверки" in text,
)
check("HOLD retained", "HOLD" in text)
check("non-inferiority limitation", "98,999962" in text)
check("matched cohort disclosed", "0,769274" in text and "0,766714" in text)
check("different all-zero pools disclosed", all(x in text for x in ["225", "262", "236"]))
check("RAAR negative gate retained", "Development gate FAIL" in text and "19,6678" in text)
check("freshstack stronger comparator disclosed", "Fixed0 является более сильным" in text)
check("no next-stage execution claim", "Stage4.6C" in text or "Stage 4.6 C" in text)
# Check every local markdown file/image reference, including directory links.
links = 0
for p in OUT.glob("*.md"):
    for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", p.read_text()):
        if "://" in target or target.startswith("#"):
            continue
        links += 1
        check(
            "link " + p.name + " " + target,
            (p.parent / target.split("#")[0]).exists() or target == "REPORT_VERIFICATION.json",
        )
# PNG parser reads dimensions and pHYs without adding dependencies.
figs = load(OUT / "data/figures.json")
check("16 figures", len(figs) == 16)
for fig in figs:
    png = OUT / fig["png"]
    svg = OUT / fig["svg"]
    raw = png.read_bytes()
    check("PNG signature " + png.name, raw[:8] == b"\x89PNG\r\n\x1a\n")
    w, h = struct.unpack(">II", raw[16:24])
    check("PNG resolution " + png.name, w >= 1500 and h >= 900, f"{w}x{h}")
    pos = 8
    dpi = None
    while pos < len(raw):
        size = struct.unpack(">I", raw[pos : pos + 4])[0]
        if raw[pos + 4 : pos + 8] == b"pHYs":
            px, py, unit = struct.unpack(">IIB", raw[pos + 8 : pos + 8 + size])
            if unit == 1:
                dpi = (px * 0.0254, py * 0.0254)
        pos += 12 + size
    check("PNG DPI " + png.name, dpi is not None and all(abs(x - 300) < 0.1 for x in dpi), str(dpi))
    xml = ET.fromstring(svg.read_text())
    check(
        "SVG valid " + svg.name,
        xml.tag.endswith("svg") and len(xml.findall(".//{http://www.w3.org/2000/svg}text")) > 0,
    )
check(
    "32 figures files",
    len(list((OUT / "figures").glob("*.png"))) == 16
    and len(list((OUT / "figures").glob("*.svg"))) == 16,
)
# Data exported to plots is the exact numerical input to their generation.
for stem in [
    "05_depth_quality",
    "06_depth_retention",
    "07_depth_mean_latency",
    "08_depth_p95_latency",
]:
    data = load(OUT / "data" / (stem + ".json"))
    check("plot axes " + stem, data["x"] == [0, 5, 10, 20, 50] and len(data["y"]) == 5)
with (OUT / "SCIENTIFIC_CLAIMS_TRACEABILITY.csv").open() as f:
    reader = csv.DictReader(f)
    claims = list(reader)
    expected = [
        "claim_id",
        "scientific_claim",
        "dataset",
        "cohort",
        "experiment",
        "metric",
        "value",
        "confidence_interval",
        "source_artifact",
        "evidence_type",
        "limitation",
        "claim_status",
    ]
    check("claims schema", reader.fieldnames == expected)
check(
    "claims coverage",
    len(claims) >= 210 and len({c["claim_id"] for c in claims}) == len(claims),
    str(len(claims)),
)
for c in claims:
    check(
        "claim scope " + c["claim_id"],
        bool(c["limitation"] and c["source_artifact"] and c["evidence_type"]),
    )
    for source in c["source_artifact"].split("; "):
        check("claim source " + c["claim_id"], (ROOT / source).is_file(), source)
# Proposed work remains a textual proposal, without a new controller artifact.
gate = load(ROOT / "artifacts/stage4_6/decision_gate.json")
check(
    "unchanged scientific gate",
    gate["recommendation"] == "GO"
    and not gate["h2_confirmed"]
    and not gate["learnability_established"]
    and not gate["stage4_6c_authorized"],
)
failed = [c for c in checks if not c["passed"]]
newfiles = {
    str(p.relative_to(OUT)): sha(p)
    for p in sorted(OUT.rglob("*"))
    if p.is_file() and p.name != "REPORT_VERIFICATION.json" and "__pycache__" not in p.parts
}
report = {
    "verified_at": datetime.now(ZoneInfo("Europe/Moscow")).isoformat(),
    "status": "PASS" if not failed else "FAIL",
    "scope": "Additive scientific synthesis of saved allowed development artifacts; no new experiments",
    "numerical_checks": len(num),
    "report_checks": len(checks),
    "failed_checks": failed,
    "protected_files_checked": len(prior["files"]),
    "changed_protected_files": changed,
    "initial_git_status": prior["initial_git_status"],
    "current_git_status": subprocess.check_output(
        ["git", "status", "--short"], cwd=ROOT, text=True
    ),
    "source_artifacts_checked": len(sources),
    "claims": len(claims),
    "figures_png": 16,
    "figures_svg": 16,
    "local_links_checked": links,
    "report_word_count": len(text.split()),
    "historical_tests": {"stage4_6_full_suite": 348, "rerun_in_this_document_task": False},
    "current_validation": (
        "Arithmetic, saved allocations and bootstrap intervals, raw timings, original seals; "
        "file preservation, local links, PNG/SVG and manual scientific review; no model tests run"
    ),
    "new_model_fits": 0,
    "new_retrieval": 0,
    "llm_calls": 0,
    "new_judgments": 0,
    "new_calibration_test_audit_evaluation": False,
    "probe_aware_oracle_executed": False,
    "git_push": False,
    "hold": True,
    "h1_confirmed": False,
    "h2_confirmed": False,
    "oracle_feasibility_gate": "SUCCESS / GO; exploratory only",
    "visual_review": ["03_query_only.png", "15_architecture.png", "contact sheet all16"],
    "manual_review": [
        "formula definitions and ratio denominators",
        "separate Train3061 and matched Train300",
        "original H1 and RAAR FAIL preserved",
        "pointwiseCI vs Holm distinctions",
        "NI not inferred from point retention",
        "mean Oracle harm vs per-query preservation",
        "FreshStack Fixed0 stronger thanFull50",
        "proposed thresholds not frozen",
    ],
    "limitations": [
        "Preflight scope excludes reserved raw judgments, .env, symlinks, venvs and files outside named roots",
        "Historical Calibration sensitivity uses already published aggregate report only",
        "No independent semantic adjudication or new bibliography verification",
        "Word count is not a fixed rendered page count; no PDF requested",
    ],
    "checks": checks,
    "new_files_sha256": newfiles,
    "self_hash_convention": (
        "REPORT_VERIFICATION.json excluded from its own hash manifest; "
        "all other generated files covered"
    ),
}
(OUT / "REPORT_VERIFICATION.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print(
    json.dumps(
        {
            k: report[k]
            for k in [
                "status",
                "numerical_checks",
                "report_checks",
                "protected_files_checked",
                "claims",
                "report_word_count",
                "failed_checks",
            ]
        },
        ensure_ascii=False,
    )
)
raise SystemExit(bool(failed))
