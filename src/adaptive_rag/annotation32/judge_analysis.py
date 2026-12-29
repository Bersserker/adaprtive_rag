"""Symmetric model agreement and query-cluster CIs; never human accuracy or averaged qrels."""

import csv
import itertools
import json
from collections import Counter, defaultdict

import numpy as np

from adaptive_rag.annotation.store import validate_judgment
from adaptive_rag.annotation32.common import PACKAGE, load_items
from adaptive_rag.annotation32.judges import existing, registry
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash

CATEGORIES = ("EXACT_AGREEMENT", "MINOR_DISAGREEMENT", "MAJOR_DISAGREEMENT", "REQUIRES_REVIEW")


def rank(values):
    arr = np.asarray(values)
    result = np.empty(len(arr), dtype=float)
    for value in np.unique(arr):
        indices = np.flatnonzero(arr == value)
        result[indices] = np.count_nonzero(arr < value) + (len(indices) + 1) / 2
    return result


def measure(a, b):
    if len(a) != len(b) or any(type(v) is not int or v not in range(4) for v in a + b):
        raise ValueError("Matched integer grades 0-3 required")
    matrix = np.zeros((4, 4), dtype=int)
    for x, y in zip(a, b, strict=True):
        matrix[x, y] += 1
    n = len(a)
    if not n:
        return {
            "n": 0,
            "exact_agreement": None,
            "quadratic_weighted_kappa": None,
            "mean_absolute_error": None,
            "spearman": None,
            "difference_1": None,
            "difference_2": None,
            "difference_3": None,
            "binary_boundary_crossing": None,
            "confusion_matrix": matrix.tolist(),
        }
    diff = np.abs(np.asarray(a) - np.asarray(b))
    weights = (np.arange(4)[:, None] - np.arange(4)[None, :]) ** 2
    expected = np.outer(matrix.sum(1), matrix.sum(0)) / n
    denominator = float((weights * expected).sum())
    ar, br = rank(a), rank(b)
    correlation = (
        float(np.corrcoef(ar, br)[0, 1]) if n > 1 and np.std(ar) > 0 and np.std(br) > 0 else None
    )
    return {
        "n": n,
        "exact_agreement": float(np.trace(matrix) / n),
        "quadratic_weighted_kappa": 1 - float((weights * matrix).sum()) / denominator
        if denominator
        else None,
        "mean_absolute_error": float(np.mean(diff)),
        "spearman": correlation,
        "difference_1": float(np.mean(diff == 1)),
        "difference_2": float(np.mean(diff == 2)),
        "difference_3": float(np.mean(diff == 3)),
        "binary_boundary_crossing": float(np.mean((np.asarray(a) >= 2) != (np.asarray(b) >= 2))),
        "confusion_matrix": matrix.tolist(),
        "by_grade": {
            str(g): {
                "a_support": int(matrix[g].sum()),
                "b_support": int(matrix[:, g].sum()),
                "agreement_given_a_grade": matrix[g, g] / matrix[g].sum()
                if matrix[g].sum()
                else None,
                "agreement_given_b_grade": matrix[g, g] / matrix[:, g].sum()
                if matrix[:, g].sum()
                else None,
            }
            for g in range(4)
        },
    }


def category(judgments):
    if any(r is None or r.get("disputed") for r in judgments):
        return "REQUIRES_REVIEW"
    grades = [r["relevance"] for r in judgments]
    if len(set(grades)) == 1:
        return "EXACT_AGREEMENT"
    if max(grades) - min(grades) >= 2 or len({v >= 2 for v in grades}) > 1:
        return "MAJOR_DISAGREEMENT"
    return "MINOR_DISAGREEMENT"


def valid(row, item):
    if row is None or row.get("validation_status") != "valid":
        return None
    if any(row.get(k) != v for k, v in item.items()):
        raise ValueError("Judge target/context does not match the common calibration task")
    try:
        validate_judgment(item, row)
    except ValueError:
        return None
    return row


def pair_summary(rows):
    matched = [r for r in rows if r["a"] is not None and r["b"] is not None]
    result = measure([r["a"]["relevance"] for r in matched], [r["b"]["relevance"] for r in matched])
    n = len(rows)
    result["coverage"] = len(matched) / n if n else None
    for key in ("a", "b"):
        available = [r[key] for r in rows if r[key] is not None]
        result[key + "_technical_failure_rate"] = 1 - len(available) / n if n else None
        result[key + "_disputed_rate_valid"] = (
            sum(r["disputed"] for r in available) / len(available) if available else None
        )
    return result


def bootstrap(rows, iterations=2000, seed=42):
    groups = defaultdict(list)
    for r in rows:
        groups[r["query_id"]].append(r)
    if len(groups) < 2:
        return {
            "query_groups": len(groups),
            "intervals": None,
            "reason": "fewer_than_two_query_groups",
        }
    rng = np.random.default_rng(seed)
    ordered = sorted(groups)
    names = {k for k in pair_summary(rows) if k not in ("n", "by_grade", "confusion_matrix")}
    names.update(f"grade_{g}_agreement_given_{side}" for g in range(4) for side in ("a", "b"))
    scores = {name: [] for name in sorted(names)}
    for _ in range(iterations):
        sample = [
            r
            for i in rng.integers(0, len(ordered), size=len(ordered))
            for r in groups[ordered[int(i)]]
        ]
        stats = pair_summary(sample)
        for name, value in stats.items():
            if name not in ("n", "by_grade", "confusion_matrix") and value is not None:
                scores[name].append(float(value))
        for grade, stats_grade in stats.get("by_grade", {}).items():
            for side in ("a", "b"):
                value = stats_grade["agreement_given_" + side + "_grade"]
                if value is not None:
                    scores[f"grade_{grade}_agreement_given_{side}"].append(float(value))
    return {
        "unit": "query_id_cluster_paired",
        "query_groups": len(groups),
        "seed": seed,
        "iterations": iterations,
        "confidence": 0.95,
        "intervals": {
            name: {
                "ci": np.percentile(values, [2.5, 97.5]).tolist() if values else None,
                "valid_replicates": len(values),
            }
            for name, values in scores.items()
        },
        "undefined_replicates_omitted": True,
    }


def read_models(judges, items, root):
    data, summaries, statuses = {}, {}, {}
    for judge_id in judges:
        folder = existing(judge_id, "calibration", root)
        if folder is None or read_json(folder / "run.json")["status"] != "completed":
            statuses[judge_id] = "awaiting_calibration"
            data[judge_id] = None
            continue
        records = {p.stem: read_json(p) for p in (folder / "records").glob("*.json")}
        if set(records) != {r["item_id"] for r in items}:
            raise ValueError("A completed judge must cover the identical 252 pairs")
        data[judge_id] = {item["item_id"]: valid(records[item["item_id"]], item) for item in items}
        summaries[judge_id] = read_json(folder / "summary.json")
        statuses[judge_id] = "completed"
    return data, summaries, statuses


def prepare(judges, root, iterations=2000):
    from adaptive_rag.annotation32.judge_review import review_samples

    path, items = load_items("calibration")
    meta_path = PACKAGE / "coordinator/mapping.jsonl"
    if (
        file_hash(meta_path)
        != read_json(PACKAGE / "manifest.json")["files_sha256"]["coordinator/mapping.jsonl"]
    ):
        raise ValueError("Coordinator type metadata changed")
    meta = {
        r["item_id"]: r
        for r in read_jsonl(meta_path)
        if r["item_id"] in {i["item_id"] for i in items}
    }
    data, summaries, statuses = read_models(judges, items, root)
    complete = all(v == "completed" for v in statuses.values()) and len(judges) >= 2
    stamp = text_hash(
        json.dumps(
            {"sources": registry(root)["judges"], "judges": judges, "iterations": iterations},
            sort_keys=True,
        )
    )[:12]
    out = root / "analysis" / stamp
    out.mkdir(parents=True, exist_ok=True)
    pool = []
    pairwise = {}
    if complete:
        for a, b in itertools.combinations(judges, 2):
            paired = [
                {
                    "item_id": r["item_id"],
                    "query_id": r["query_id"],
                    "query_type": meta[r["item_id"]]["query_type"],
                    "a": data[a][r["item_id"]],
                    "b": data[b][r["item_id"]],
                }
                for r in items
            ]
            kinds = sorted({r["query_type"] for r in paired})
            pairwise[a + "__" + b] = {
                "judge_a": a,
                "judge_b": b,
                "overall": pair_summary(paired),
                "by_query_type": {
                    k: pair_summary([r for r in paired if r["query_type"] == k]) for k in kinds
                },
                "bootstrap": bootstrap(paired, iterations),
                "bootstrap_by_query_type": {
                    k: bootstrap([r for r in paired if r["query_type"] == k], iterations)
                    for k in kinds
                },
            }
        for r in items:
            decisions = [data[k][r["item_id"]] for k in judges]
            pool.append(
                {
                    "item_id": r["item_id"],
                    "query_id": r["query_id"],
                    "query_type": meta[r["item_id"]]["query_type"],
                    "category": category(decisions),
                    **{
                        k + "_relevance": data[k][r["item_id"]]["relevance"]
                        if data[k][r["item_id"]] is not None
                        else None
                        for k in judges
                    },
                }
            )
    columns = ["item_id", "query_id", "query_type", "category", *[k + "_relevance" for k in judges]]
    with (out / "disagreement_pool.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(pool)
    sampling = review_samples(items, meta, pool if complete else None, out)
    report = {
        "status": "completed" if complete else "awaiting_judges",
        "judge_status": statuses,
        "existing_model_aggregates": summaries,
        "pairwise": pairwise if complete else None,
        "disagreement_categories": dict(Counter(r["category"] for r in pool)) if complete else None,
        "disagreement_pool_rows": len(pool),
        "sampling": sampling,
        "interpretation": (
            "Intermodel agreement is not human accuracy or independent truth; "
            "no arithmetic consensus grades"
        ),
        "source_dataset_sha256": file_hash(path),
    }
    atomic_json(out / "agreement.json", report)
    atomic_json(root / "latest_analysis.json", {"directory": str(out), "status": report["status"]})
    # No individual grades are printed by the CLI.
    return {
        "status": report["status"],
        "analysis_directory": str(out),
        "judge_status": statuses,
        "category_counts": report["disagreement_categories"],
        "pairwise_aggregates": report["pairwise"],
        "sampling": sampling,
    }
