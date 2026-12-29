"""Offline evaluation of frozen independent human Calibration; never opens Audit."""

import argparse
import csv
import io
import json
import sqlite3
import uuid
from collections import Counter
from pathlib import Path

import numpy as np

from adaptive_rag.annotation.store import item_hash, validate_judgment
from adaptive_rag.annotation32.calibration import atomic_text
from adaptive_rag.annotation32.common import PACKAGE, load_items
from adaptive_rag.annotation32.consensus import decide
from adaptive_rag.annotation32.judge_analysis import valid
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.annotation32.quality import grouped_ci, measures
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp

RUN = Path("artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c")
BASE = Path("artifacts/annotation/stage32_calibration_evaluation")
CRITERIA = Path("configs/annotation32/acceptance.proposed.json")


def freeze_human(output, reviewer, database):
    path, rows = load_items("calibration")
    items = {r["item_id"]: r for r in rows}
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("BEGIN")
        data = db.execute(
            "SELECT item,payload FROM judgments WHERE dataset=? AND reviewer=? ORDER BY revision",
            (file_hash(path), reviewer),
        ).fetchall()
    human = {key: json.loads(payload) for key, payload in data}
    if set(human) != set(items):
        raise ValueError("Complete exact 252-pair human Calibration required")
    for key, row in human.items():
        if (
            row["judgment_source"] != "human"
            or row["reviewer_id"] != reviewer
            or row["item_sha256"] != item_hash(items[key])
            or row["query_id"] != items[key]["query_id"]
            or row["chunk_id"] != items[key]["chunk_id"]
        ):
            raise ValueError("Human provenance/context mismatch")
        validate_judgment(items[key], row)
    atomic_text(
        output / "human" / f"calibration-{reviewer}.jsonl",
        "".join(json.dumps(human[k], ensure_ascii=False) + "\n" for k in sorted(human)),
    )
    return items, human


def score(keys, human, predicted, items, types, iterations=2000):
    keys = sorted(keys)
    result = measures(
        [human[k]["relevance"] for k in keys], [predicted[k]["relevance"] for k in keys]
    )
    matrix = result["confusion_matrix"]
    return {
        "paired": len(keys),
        "query_groups": len({items[k]["query_id"] for k in keys}),
        "coverage_of_252": len(keys) / len(items),
        "overall": result,
        "by_query_type": {
            kind: measures(
                [human[k]["relevance"] for k in keys if types[k] == kind],
                [predicted[k]["relevance"] for k in keys if types[k] == kind],
            )
            for kind in sorted(set(types.values()))
        },
        "by_human_relevance_grade": {
            str(g): {
                "support": sum(matrix[g]),
                "predicted_support": sum(row[g] for row in matrix),
                "precision": matrix[g][g] / sum(row[g] for row in matrix)
                if sum(row[g] for row in matrix)
                else None,
                "recall": matrix[g][g] / sum(matrix[g]) if sum(matrix[g]) else None,
                "f1": 2 * matrix[g][g] / (sum(matrix[g]) + sum(row[g] for row in matrix))
                if sum(matrix[g]) + sum(row[g] for row in matrix)
                else 0.0,
            }
            for g in range(4)
        },
        "bootstrap_95": grouped_ci(keys, human, predicted, items, iterations, 42),
        "correct_automatic_decisions": sum(
            human[k]["relevance"] == predicted[k]["relevance"] for k in keys
        ),
        "missing_not_scored_as_any_grade": sorted(set(items) - set(keys)),
        "human_grade_support_in_missing": dict(
            Counter(str(human[k]["relevance"]) for k in set(items) - set(keys))
        ),
    }


def paired_delta(keys, human, left, right, items, iterations=2000):
    """Right minus left on one fixed cohort; pairs travel in query clusters."""
    keys = sorted(keys)
    groups = sorted({items[k]["query_id"] for k in keys})
    names = ("accuracy", "macro_f1", "quadratic_weighted_kappa", "binary_accuracy")

    def delta(drawn):
        h = [human[k]["relevance"] for k in drawn]
        a = measures(h, [left[k]["relevance"] for k in drawn])
        b = measures(h, [right[k]["relevance"] for k in drawn])
        return {
            name: b[name] - a[name] if b[name] is not None and a[name] is not None else None
            for name in names
        }

    result = {
        "n": len(keys),
        "query_groups": len(groups),
        "right_minus_left": delta(keys),
        "bootstrap_95": {},
        "iterations": iterations,
        "seed": 42,
    }
    if len(groups) < 2:
        return result
    index = {q: [k for k in keys if items[k]["query_id"] == q] for q in groups}
    rng = np.random.default_rng(42)
    values = {name: [] for name in names}
    for _ in range(iterations):
        drawn = [k for i in rng.integers(0, len(groups), len(groups)) for k in index[groups[i]]]
        for name, value in delta(drawn).items():
            if value is not None:
                values[name].append(value)
    result["bootstrap_95"] = {
        name: {
            "ci": np.percentile(v, [2.5, 97.5]).tolist() if v else None,
            "valid_replicates": len(v),
        }
        for name, v in values.items()
    }
    return result


def evaluate(
    output,
    reviewer="alex_1",
    run=RUN,
    iterations=2000,
    database=Path("artifacts/annotation/stage32/judgments/human/judgments.sqlite3"),
):
    if output.exists():
        raise ValueError("Choose a new immutable evaluation directory")
    if read_json(run / "status.json")["status"] != "completed":
        raise ValueError("All calibration phases must finish first")
    source_files = [p for p in run.rglob("*.json") if p.is_file()]
    source_hashes = {str(p): file_hash(p) for p in source_files}
    items, human = freeze_human(output, reviewer, database)
    mapping = [
        r for r in read_jsonl(PACKAGE / "coordinator/mapping.jsonl") if r["item_id"] in items
    ]
    types = {r["item_id"]: r["query_type"] for r in mapping}
    if set(types) != set(items):
        raise ValueError("Calibration metadata incomplete")
    data, original = {}, {}
    for model in ("gemma", "qwen25", "qwen3"):
        raw = {p.stem: read_json(p) for p in (run / model / "records").glob("*.json")}
        if not set(raw) <= set(items):
            raise ValueError("Non-Calibration records rejected")
        if model != "qwen3" and set(raw) != set(items):
            raise ValueError("Primary model membership incomplete")
        original[model] = raw
        data[model] = {}
        for key, row in raw.items():
            result = valid(row, items[key])
            if result is not None:
                data[model][key] = result
            elif row.get("relevance") is not None:
                raise ValueError("Invalid record must retain a null grade")
    decisions = {}
    for key, item in items.items():
        computed = decide(
            item, original["gemma"][key], original["qwen25"][key], original["qwen3"].get(key)
        )
        stored = read_json(run / "consensus/decisions" / (key + ".json"))
        if stored["decision"] != computed:
            raise ValueError("Stored consensus disagrees with frozen policy")
        decisions[key] = computed
    data["consensus"] = {
        k: v for k, v in decisions.items() if v["status"] == "provisional_consensus"
    }
    manifest = {
        "created_at": timestamp(),
        "reviewer_id": reviewer,
        "human_export_sha256": file_hash(output / "human" / f"calibration-{reviewer}.jsonl"),
        "items_sha256": file_hash(load_items("calibration")[0]),
        "membership": sorted(items),
        "human_queries": len({r["query_id"] for r in human.values()}),
        "human_revisions": {k: v["revision"] for k, v in human.items()},
        "human_saved_at_range": [
            min(r["saved_at"] for r in human.values()),
            max(r["saved_at"] for r in human.values()),
        ],
        "human_ui_versions": dict(Counter(r.get("ui_version", "legacy") for r in human.values())),
        "human_template_use": sum(bool(r.get("rationale_template_code")) for r in human.values()),
        "source_files_sha256": source_hashes,
        "iterations": iterations,
        "seed": 42,
        "bootstrap_unit": "query_id_cluster",
        "label_order": [0, 1, 2, 3],
        "macro_f1": "all four labels, zero_division=0",
        "analysis_code_sha256": {
            str(p): file_hash(p)
            for p in (
                Path(__file__),
                Path(__file__).with_name("quality.py"),
                Path("src/adaptive_rag/annotation/quality.py"),
            )
        },
        "criteria_sha256": file_hash(CRITERIA),
        "human_independence": "user-reported completion; UI blinding; not independently certified",
        "source_human_rows_modified": False,
        "audit_access": False,
    }
    atomic_json(output / "manifest.json", manifest)
    reports = {
        key: score(pred.keys(), human, pred, items, types, iterations) for key, pred in data.items()
    }
    # Separate selective coverage from agreement: no invented grade for abstentions.
    common = set(data["gemma"]) & set(data["qwen25"]) & set(data["consensus"])
    reports["matched_consensus_cohort"] = {
        key: score(common, human, data[key], items, types, iterations)
        for key in ("gemma", "qwen25", "consensus")
    }
    requested = {k for k, d in decisions.items() if d["arbiter_requested"]}
    resolved = requested & set(data["consensus"])
    effect = {
        "requested": len(requested),
        "valid_C": len(data["qwen3"]),
        "resolved_majority": len(resolved),
        "unresolved": len(requested - resolved),
        "same_cohort_comparisons": {
            "A_to_consensus_all_covered": paired_delta(
                common, human, data["gemma"], data["consensus"], items, iterations
            ),
            "B_to_consensus_all_covered": paired_delta(
                common, human, data["qwen25"], data["consensus"], items, iterations
            ),
            "A_to_consensus_arbitrated_resolved": paired_delta(
                resolved, human, data["gemma"], data["consensus"], items, iterations
            ),
            "B_to_consensus_arbitrated_resolved": paired_delta(
                resolved, human, data["qwen25"], data["consensus"], items, iterations
            ),
        },
        "note": "C and resolved cohorts selected by A/B disagreement; no full-pool C claim",
    }
    both_valid = set(data["gemma"]) & set(data["qwen25"])
    agreed = {
        k for k in both_valid if data["gemma"][k]["relevance"] == data["qwen25"][k]["relevance"]
    }
    effect["primary_agreement_errors"] = {
        "valid_equal_pairs": len(agreed),
        "equal_but_wrong_vs_human": sum(
            data["gemma"][k]["relevance"] != human[k]["relevance"] for k in agreed
        ),
        "undisputed_equal_pairs": sum(
            not data["gemma"][k]["disputed"] and not data["qwen25"][k]["disputed"] for k in agreed
        ),
    }
    error_rows = []
    for model, predictions in data.items():
        for key, row in predictions.items():
            h, p = human[key]["relevance"], row["relevance"]
            if h == p:
                continue
            error_rows.append(
                {
                    "model": model,
                    "item_id": key,
                    "query_id": items[key]["query_id"],
                    "query_type": types[key],
                    "human_grade": h,
                    "model_grade": p,
                    "difference": p - h,
                    "severe": abs(p - h) >= 2,
                    "binary_crossing": (h >= 2) != (p >= 2),
                    "query_text": items[key]["query_text"],
                    "chunk_text": items[key]["chunk_text"],
                    "human_evidence": human[key]["evidence"],
                    "human_rationale": human[key]["rationale"],
                    "model_evidence": row.get("evidence", ""),
                    "model_rationale": row.get("rationale", ""),
                }
            )
    if error_rows:
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=list(error_rows[0]))
        writer.writeheader()
        writer.writerows(error_rows)
        atomic_text(output / "error_review.csv", stream.getvalue())
    criteria = read_json(CRITERIA)
    diagnostic = {}
    for key in ("gemma", "qwen25", "consensus"):
        rep = reports[key]
        q = rep["overall"]["quadratic_weighted_kappa"]
        ci = rep["bootstrap_95"]["intervals"]["quadratic_weighted_kappa"]["ci"]
        diagnostic[key] = {
            "kappa": q is not None and q >= criteria["minimum_quadratic_weighted_kappa"],
            "kappa_lower_ci": ci is not None and ci[0] >= criteria["minimum_kappa_ci_lower"],
            "binary_accuracy": rep["overall"]["binary_accuracy"]
            >= criteria["minimum_binary_accuracy"],
            "severe_error": rep["overall"]["severe_difference_at_least_2"]
            <= criteria["maximum_severe_difference_rate"],
            "full_paired_coverage": rep["paired"] == len(items),
        }
    result = {
        "status": "completed_offline_calibration_analysis",
        "reports": reports,
        "arbiter_effect": effect,
        "human_grade_distribution": dict(Counter(str(r["relevance"]) for r in human.values())),
        "model_grade_distributions": {
            m: dict(Counter(str(r["relevance"]) for r in d.values())) for m, d in data.items()
        },
        "proposed_criteria_diagnostic_only": diagnostic,
        "formal_acceptance": "not_evaluated_against_user_frozen_criteria; no audit unlock",
        "consensus_counts": dict(Counter(d["status"] for d in decisions.values())),
        "decision_reasons": dict(Counter(d["reason"] for d in decisions.values())),
    }
    atomic_json(output / "evaluation.json", result)
    if any(file_hash(Path(p)) != digest for p, digest in source_hashes.items()):
        raise ValueError("Original calibration artifacts changed during analysis")
    atomic_json(
        output / "verification.json",
        {
            "source_files_verified": len(source_hashes),
            "originals_unchanged": True,
            "completed_at": timestamp(),
            "human_export_sha256": manifest["human_export_sha256"],
        },
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer", default="alex_1")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or BASE / ("evaluation-" + uuid.uuid4().hex[:12])
    result = evaluate(output, args.reviewer)
    print(
        json.dumps(
            {
                "status": result["status"],
                "output": str(output),
                "metrics": {
                    k: {"n": result["reports"][k]["paired"], **result["reports"][k]["overall"]}
                    for k in ("gemma", "qwen25", "qwen3", "consensus")
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
