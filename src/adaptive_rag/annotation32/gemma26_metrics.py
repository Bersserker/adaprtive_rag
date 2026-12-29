"""Null-preserving ordinal scales, fixed-cohort metrics and query-cluster bootstrap."""

import numpy as np

SCALES = {"A": (0, 1, 2, 3), "B": (0, 0, 1, 2), "C": (0, 0, 1, 1)}


def transform(value, scale):
    if value is None:
        return None
    if type(value) is not int or value not in range(4):
        raise ValueError("Original grade must be 0..3 or null")
    return SCALES[scale][value]


def metrics(original_human, original_predicted, scale="A"):
    if len(original_human) != len(original_predicted):
        raise ValueError("Matched labels required")
    if any(v is None for v in original_human + original_predicted):
        raise ValueError("Exclude explicit nulls before computing metrics")
    human = np.array([transform(v, scale) for v in original_human], dtype=int)
    predicted = np.array([transform(v, scale) for v in original_predicted], dtype=int)
    labels = max(SCALES[scale]) + 1
    matrix = np.zeros((labels, labels), dtype=int)
    np.add.at(matrix, (human, predicted), 1)
    n = len(human)
    support, predicted_support = matrix.sum(1), matrix.sum(0)
    tp = matrix.diagonal()
    precision = np.divide(tp, predicted_support, out=np.zeros(labels), where=predicted_support > 0)
    recall = np.divide(tp, support, out=np.zeros(labels), where=support > 0)
    f1 = np.divide(
        2 * tp,
        support + predicted_support,
        out=np.zeros(labels),
        where=support + predicted_support > 0,
    )
    weights = (np.arange(labels)[:, None] - np.arange(labels)[None, :]) ** 2
    expected = np.outer(support, predicted_support) / n if n else np.zeros_like(matrix)
    qdenom = float((weights * expected).sum())
    cohen_denom = n - float(np.trace(expected))
    hb = np.asarray(original_human) >= 2
    pb = np.asarray(original_predicted) >= 2
    diff = np.abs(human - predicted)
    original_diff = np.abs(np.asarray(original_human) - np.asarray(original_predicted))
    return {
        "n": n,
        "scale": scale,
        "label_order": list(range(labels)),
        "accuracy": float(np.trace(matrix) / n) if n else None,
        "balanced_accuracy": float(recall[support > 0].mean()) if n else None,
        "macro_precision": float(precision.mean()) if n else None,
        "macro_recall": float(recall.mean()) if n else None,
        "macro_f1": float(f1.mean()) if n else None,
        "weighted_f1": float((f1 * support).sum() / n) if n else None,
        "cohens_kappa": float((np.trace(matrix) - np.trace(expected)) / cohen_denom)
        if cohen_denom
        else None,
        "quadratic_weighted_kappa": 1 - float((weights * matrix).sum()) / qdenom
        if qdenom and scale != "C"
        else None,
        "mean_absolute_error": float(diff.mean()) if n else None,
        "confusion_matrix": matrix.tolist(),
        "normalized_confusion_matrix": np.divide(
            matrix,
            support[:, None],
            out=np.zeros_like(matrix, dtype=float),
            where=support[:, None] > 0,
        ).tolist(),
        "human_distribution": support.tolist(),
        "predicted_distribution": predicted_support.tolist(),
        "per_class": {
            str(i): {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
                "predicted_support": int(predicted_support[i]),
            }
            for i in range(labels)
        },
        "overgrade_rate": float(np.mean(predicted > human)) if n else None,
        "undergrade_rate": float(np.mean(predicted < human)) if n else None,
        "difference_0": float(np.mean(diff == 0)) if n else None,
        "difference_1": float(np.mean(diff == 1)) if n else None,
        "difference_2": float(np.mean(diff == 2)) if n else None,
        "difference_3": float(np.mean(diff == 3)) if n else None,
        "severe_disagreement_original": float(np.mean(original_diff >= 2)) if n else None,
        "binary_accuracy": float(np.mean(hb == pb)) if n else None,
        "binary_false_positives": int(np.count_nonzero(~hb & pb)),
        "binary_false_negatives": int(np.count_nonzero(hb & ~pb)),
        "macro_averaging": "fixed declared labels; zero_division=0",
        "balanced_accuracy_averaging": "human classes with positive support only",
    }


BOOT_METRICS = (
    "accuracy",
    "macro_f1",
    "quadratic_weighted_kappa",
    "cohens_kappa",
    "binary_accuracy",
    "severe_disagreement_original",
)


def bootstrap(keys, human, predicted, query_ids, scale, other=None, iterations=2000):
    """Single-model CI or predicted minus other using identical sampled query groups."""
    keys = sorted(keys)
    groups = sorted({query_ids[k] for k in keys})
    index = {q: [k for k in keys if query_ids[k] == q] for q in groups}
    result = {
        "n": len(keys),
        "query_groups": len(groups),
        "unit": "query_id_cluster",
        "iterations": iterations,
        "seed": 42,
        "confidence": 0.95,
        "paired_difference": other is not None,
        "intervals": {},
    }
    if len(groups) < 2:
        result["reason"] = "fewer_than_two_query_groups"
        return result
    rng = np.random.default_rng(42)
    values = {name: [] for name in BOOT_METRICS}
    for _ in range(iterations):
        drawn = [k for i in rng.integers(0, len(groups), len(groups)) for k in index[groups[i]]]
        ref = [human[k] for k in drawn]
        scores = metrics(ref, [predicted[k] for k in drawn], scale)
        baseline = metrics(ref, [other[k] for k in drawn], scale) if other is not None else None
        for name in BOOT_METRICS:
            value = scores[name]
            if baseline is not None:
                value = (
                    value - baseline[name]
                    if value is not None and baseline[name] is not None
                    else None
                )
            if value is not None:
                values[name].append(value)
    result["intervals"] = {
        name: {
            "ci": np.percentile(data, [2.5, 97.5]).tolist() if data else None,
            "valid_replicates": len(data),
        }
        for name, data in values.items()
    }
    return result
