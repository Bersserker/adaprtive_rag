"""Paired source-group retrieval-policy evaluation, not label accuracy as primary."""

import numpy as np

from adaptive_rag.routing.data import STRATEGIES


def summarize(queries, records, choices, baseline="hybrid_rerank"):
    n = len(queries)
    selected, oracle, fixed, nonzero, correct, unique = [], [], [], [], [], []
    for q, choice in zip(queries, choices, strict=True):
        scores = {
            s: records[q["query_id"]]["strategies"][s]["metrics"]["ndcg_at_5"] for s in STRATEGIES
        }
        top = max(scores.values())
        optimal = [s for s in STRATEGIES if top - scores[s] <= 1e-12]
        selected.append(records[q["query_id"]]["strategies"][choice]["metrics"])
        oracle.append(top)
        fixed.append(scores[baseline])
        if top > 1e-12:
            nonzero.append(q["query_id"])
            correct.append(choice in optimal)
            if len(optimal) == 1:
                unique.append(choice == optimal[0])
    means = {
        k: float(np.mean([r[k] for r in selected]))
        for k in ("ndcg_at_5", "recall_at_1", "recall_at_5", "recall_at_10", "mrr_at_10")
    }
    gap = float(np.mean(oracle) - np.mean(fixed))
    return {
        **means,
        "queries": n,
        "oracle": float(np.mean(oracle)),
        "fixed": float(np.mean(fixed)),
        "oracle_gap": gap,
        "mean_regret": float(np.mean(oracle) - means["ndcg_at_5"]),
        "recovered_gap": (means["ndcg_at_5"] - float(np.mean(fixed))) / gap if gap > 0 else None,
        "tie_aware_accuracy_nonzero": float(np.mean(correct)) if correct else None,
        "tie_aware_denominator": len(nonzero),
        "all_zero": n - len(nonzero),
        "unique_accuracy": float(np.mean(unique)) if unique else None,
        "unique_queries": len(unique),
        "strategy_distribution": {s: choices.count(s) for s in STRATEGIES},
        "reranker_rate": choices.count("hybrid_rerank") / n,
        "retrieval_embedding_rate": 1 - choices.count("bm25") / n,
    }


def paired_test(values, reference, groups):
    a, b = np.asarray(values), np.asarray(reference)
    d = a - b
    ordered = sorted(set(groups))
    positions = [np.flatnonzero(np.array(groups) == g) for g in ordered]
    sums = np.array([d[p].sum() for p in positions])
    sizes = np.array([len(p) for p in positions])
    rng = np.random.default_rng(42)
    draws = rng.integers(0, len(ordered), size=(2000, len(ordered)))
    means = sums[draws].sum(1) / sizes[draws].sum(1)
    # Group sign-flip p-values for a symmetric-null exploratory comparison.
    signs = np.random.default_rng(42).choice([-1, 1], size=(10000, len(ordered)))
    null = (signs * sums).sum(1) / len(d)
    p = (1 + sum(abs(null) >= abs(d.mean()) - 1e-12)) / (len(null) + 1)
    return {
        "delta_ndcg5": float(d.mean()),
        "ci": np.quantile(means, [0.025, 0.975]).tolist(),
        "win_rate": float(np.mean(d > 1e-12)),
        "loss_rate": float(np.mean(d < -1e-12)),
        "tie_rate": float(np.mean(abs(d) <= 1e-12)),
        "source_groups": len(ordered),
        "unadjusted_sign_flip_p": float(p),
    }


def holm(rows):
    ordered = sorted(rows, key=lambda k: rows[k]["unadjusted_sign_flip_p"])
    previous = 0.0
    for i, key in enumerate(ordered):
        previous = max(previous, min(1.0, (len(rows) - i) * rows[key]["unadjusted_sign_flip_p"]))
        rows[key]["holm_adjusted_p"] = previous
    return rows
