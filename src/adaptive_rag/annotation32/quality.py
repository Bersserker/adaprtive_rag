"""Real human-vs-LLM agreement, error diagnostics and query-cluster bootstrap."""

from collections import Counter, defaultdict

import numpy as np

from adaptive_rag.annotation.quality import agreement
from adaptive_rag.annotation.store import item_hash, validate_judgment


def measures(a, b):
    n = len(a)
    result = agreement(a, b)
    binary = [[0, 0], [0, 0]]
    for x, y in zip(a, b, strict=True):
        binary[int(x >= 2)][int(y >= 2)] += 1
    result.update(
        severe_difference_at_least_2=sum(abs(x - y) >= 2 for x, y in zip(a, b, strict=True)) / n
        if n
        else None,
        difference_2=sum(abs(x - y) == 2 for x, y in zip(a, b, strict=True)) / n if n else None,
        difference_3=sum(abs(x - y) == 3 for x, y in zip(a, b, strict=True)) / n if n else None,
        binary_accuracy=(binary[0][0] + binary[1][1]) / n if n else None,
        binary_confusion_matrix=binary,
        binary_threshold=2,
        llm_overgrade_rate=sum(y > x for x, y in zip(a, b, strict=True)) / n if n else None,
        llm_undergrade_rate=sum(y < x for x, y in zip(a, b, strict=True)) / n if n else None,
    )
    return result


def grouped_ci(keys, human, llm, items, iterations=2000, seed=42):
    groups = defaultdict(list)
    for k in keys:
        groups[items[k]["query_id"]].append(k)
    if len(groups) < 2:
        return {"groups": len(groups), "intervals": None, "reason": "fewer_than_two_query_groups"}
    rng = np.random.default_rng(seed)
    ordered = sorted(groups)
    names = (
        "quadratic_weighted_kappa",
        "accuracy",
        "macro_f1",
        "binary_accuracy",
        "severe_difference_at_least_2",
        "difference_2",
        "difference_3",
    )
    samples = {name: [] for name in names}
    for _ in range(iterations):
        drawn = [
            k
            for i in rng.integers(0, len(ordered), size=len(ordered))
            for k in groups[ordered[int(i)]]
        ]
        scores = measures(
            [human[k]["relevance"] for k in drawn], [llm[k]["relevance"] for k in drawn]
        )
        for name in names:
            if scores[name] is not None:
                samples[name].append(scores[name])
    return {
        "groups": len(groups),
        "iterations": iterations,
        "seed": seed,
        "unit": "query_id_cluster_paired",
        "confidence": 0.95,
        "intervals": {
            name: {
                "ci": np.percentile(values, [2.5, 97.5]).tolist() if values else None,
                "valid_replicates": len(values),
            }
            for name, values in samples.items()
        },
        "note": "Conditional empirical agreement; undefined kappa replicates omitted and counted",
    }


def compare(human_rows, llm_rows, item_rows, mapping, iterations=2000, seed=42):
    items = {r["item_id"]: r for r in item_rows}
    meta = {r["item_id"]: r for r in mapping}

    def index(rows, source):
        if len({r["reviewer_id"] for r in rows}) > 1:
            raise ValueError("Exactly one independent reviewer/model export per side is required")
        result = {}
        for r in rows:
            k = r["item_id"]
            if k not in items or k in result or r["judgment_source"] != source:
                raise ValueError("Duplicate, wrong-source or non-subset judgment")
            if r["item_sha256"] != item_hash(items[k]):
                raise ValueError("Judgment target/context mismatch")
            validate_judgment(items[k], r)
            result[k] = r
        return result

    human, llm = index(human_rows, "human"), index(llm_rows, "llm")
    common = sorted(human.keys() & llm.keys())
    if not set(items) <= meta.keys():
        raise ValueError("Missing coordinator metadata")
    types = defaultdict(list)
    for k in common:
        types[meta[k]["query_type"]].append(k)

    def score(keys):
        return measures([human[k]["relevance"] for k in keys], [llm[k]["relevance"] for k in keys])

    grade_counts = {}
    confusion = score(common)["confusion_matrix"]
    for grade in range(4):
        ref = sum(confusion[grade])
        predicted = sum(row[grade] for row in confusion)
        correct = confusion[grade][grade]
        grade_counts[str(grade)] = {
            "human_support": ref,
            "llm_support": predicted,
            "recall": correct / ref if ref else None,
            "exact_agreement": correct / ref if ref else None,
            "precision": correct / predicted if predicted else None,
            "f1": 2 * correct / (ref + predicted) if ref + predicted else None,
        }
    errors = []
    for k in common:
        h, predicted_grade = human[k]["relevance"], llm[k]["relevance"]
        if h != predicted_grade or human[k]["disputed"] or llm[k]["disputed"]:
            errors.append(
                {
                    "item_id": k,
                    "query_id": items[k]["query_id"],
                    "query_type": meta[k]["query_type"],
                    "human_grade": h,
                    "llm_grade": predicted_grade,
                    "signed_error": predicted_grade - h,
                    "severe": abs(predicted_grade - h) >= 2,
                    "binary_error": "false_positive"
                    if h < 2 <= predicted_grade
                    else "false_negative"
                    if predicted_grade < 2 <= h
                    else None,
                    "human_revision": human[k]["revision"],
                    "llm_revision": llm[k]["revision"],
                    "human_rationale": human[k]["rationale"],
                    "llm_rationale": llm[k]["rationale"],
                }
            )
    status = (
        "awaiting_human_judgments"
        if not human
        else "awaiting_llm_judgments"
        if not llm
        else "complete"
        if len(common) == len(items)
        else "partial"
    )
    report = {
        "status": status,
        "expected_pairs": len(items),
        "human_pairs": len(human),
        "llm_pairs": len(llm),
        "paired": len(common),
        "overall": score(common),
        "agreement_by_relevance_grade": grade_counts,
        "by_query_type": {kind: score(keys) for kind, keys in sorted(types.items())},
        "bootstrap": grouped_ci(common, human, llm, items, iterations, seed),
        "left_only": sorted(human.keys() - llm.keys()),
        "right_only": sorted(llm.keys() - human.keys()),
        "error_candidates_by_type": dict(Counter(e["query_type"] for e in errors)),
        "interpretation": (
            "Human-vs-LLM agreement, not human-human reliability; "
            "directional patterns require evidence review for semantic causes"
        ),
    }
    return report, errors
