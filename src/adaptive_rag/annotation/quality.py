"""Agreement on matched independent judgments; no fabricated missing labels."""

from collections import defaultdict

import numpy as np


def agreement(a: list[int], b: list[int]) -> dict:
    if len(a) != len(b) or any(type(x) is not int or x not in range(4) for x in a + b):
        raise ValueError("Equal length integer grade lists 0–3 are required")
    matrix = np.zeros((4, 4), dtype=int)
    for x, y in zip(a, b, strict=True):
        matrix[x, y] += 1
    n = len(a)
    if not n:
        return {
            "n": 0,
            "accuracy": None,
            "macro_f1": None,
            "quadratic_weighted_kappa": None,
            "confusion_matrix": matrix.tolist(),
        }
    weights = (np.arange(4)[:, None] - np.arange(4)[None, :]) ** 2 / 9
    expected = np.outer(matrix.sum(axis=1), matrix.sum(axis=0)) / n
    denominator = float((weights * expected).sum())
    f1 = []
    for i in range(4):
        total = int(matrix[i].sum() + matrix[:, i].sum())
        f1.append(2 * int(matrix[i, i]) / total if total else 0.0)
    return {
        "n": n,
        "accuracy": float(np.trace(matrix) / n),
        "macro_f1": float(np.mean(f1)),
        "quadratic_weighted_kappa": 1 - float((weights * matrix).sum()) / denominator
        if denominator
        else None,
        "confusion_matrix": matrix.tolist(),
        "label_order": [0, 1, 2, 3],
        "macro_f1_absent_class": "zero_division=0; all four labels included",
    }


def compare(left: list[dict], right: list[dict], mapping: list[dict]) -> tuple[dict, list[dict]]:
    def index(rows):
        result = {}
        reviewers = {r["reviewer_id"] for r in rows}
        if len(reviewers) > 1:
            raise ValueError("Each input must contain exactly one reviewer/model export")
        for r in rows:
            if r["item_id"] in result:
                raise ValueError("Duplicate judgment; export latest revisions only")
            if type(r["relevance"]) is not int or r["relevance"] not in range(4):
                raise ValueError("Invalid relevance")
            result[r["item_id"]] = r
        return result

    a, b = index(left), index(right)
    meta = {r["item_id"]: r for r in mapping}
    if not (a.keys() | b.keys()) <= meta.keys():
        raise ValueError("Judgment outside prepared pool")
    common = sorted(a.keys() & b.keys())
    types = defaultdict(list)
    disagreements = []
    for key in common:
        if a[key]["item_sha256"] != b[key]["item_sha256"]:
            raise ValueError("Different target text/context")
        if (
            a[key]["judgment_source"] == b[key]["judgment_source"] == "human"
            and a[key]["reviewer_id"] == b[key]["reviewer_id"]
        ):
            raise ValueError("Human agreement requires independent reviewer IDs")
        types[meta[key]["query_type"]].append(key)
        if a[key]["relevance"] != b[key]["relevance"] or a[key]["disputed"] or b[key]["disputed"]:
            disagreements.append(
                {
                    "item_id": key,
                    "query_type": meta[key]["query_type"],
                    "left": a[key],
                    "right": b[key],
                }
            )

    def measure(keys):
        return agreement([a[k]["relevance"] for k in keys], [b[k]["relevance"] for k in keys])

    report = {
        "overall": measure(common),
        "by_query_type": {kind: measure(keys) for kind, keys in sorted(types.items())},
        "by_subset": {
            subset: measure([k for k in common if meta[k]["subset"] == subset])
            for subset in sorted({m["subset"] for m in mapping})
        },
        "left_only": sorted(a.keys() - b.keys()),
        "right_only": sorted(b.keys() - a.keys()),
        "disagreement_pairs": len(disagreements),
        "independence": "requires external review log",
    }
    return report, disagreements
