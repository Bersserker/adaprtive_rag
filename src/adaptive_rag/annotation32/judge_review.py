"""Disjoint blind human subsets with explicit random/conditional/targeted designs."""

import json
import random
from collections import Counter

from adaptive_rag.annotation32.calibration import atomic_text
from adaptive_rag.annotation32.lan import TYPES, atomic_json


def balanced(rows, count, rng):
    groups = {
        kind: sorted([r for r in rows if r["query_type"] == kind], key=lambda r: r["item_id"])
        for kind in TYPES
    }
    allocation = dict.fromkeys(TYPES, 0)
    for _ in range(count):
        eligible = [k for k in TYPES if allocation[k] < len(groups[k])]
        if not eligible:
            break
        kind = min(eligible, key=lambda k: (allocation[k], TYPES.index(k)))
        allocation[kind] += 1
    selected = [r for kind in TYPES for r in rng.sample(groups[kind], allocation[kind])]
    return selected, {
        k: {
            "eligible": len(groups[k]),
            "selected": allocation[k],
            "conditional_inclusion_probability": allocation[k] / len(groups[k])
            if groups[k]
            else None,
        }
        for k in TYPES
    }


def review_samples(items, meta, pool, out, seed=42):
    rng = random.Random(seed)
    candidates = [
        {"item_id": r["item_id"], "query_type": meta[r["item_id"]]["query_type"]} for r in items
    ]
    random_rows, random_design = balanced(candidates, 50, rng)
    selected = {r["item_id"] for r in random_rows}
    roles = {"random_50": random_rows}
    design = {"random_50": random_design}
    status = "random_sample_ready_other_strata_awaiting_both_judges"
    if pool is not None:
        eligible = [
            r for r in pool if r["category"] == "EXACT_AGREEMENT" and r["item_id"] not in selected
        ]
        agreed, design["agreement_random_up_to_25"] = balanced(eligible, 25, rng)
        roles["agreement_random_up_to_25"] = agreed
        selected.update(r["item_id"] for r in agreed)
        targeted = []
        for priority in ("REQUIRES_REVIEW", "MAJOR_DISAGREEMENT", "MINOR_DISAGREEMENT"):
            eligible = [
                r for r in pool if r["category"] == priority and r["item_id"] not in selected
            ]
            sample, _ = balanced(eligible, 25 - len(targeted), rng)
            targeted.extend(sample)
            selected.update(r["item_id"] for r in sample)
        roles["targeted_up_to_25"] = targeted
        design["targeted_up_to_25"] = {
            "selection": (
                "priority then type-balanced random within eligible cases; not a population audit"
            )
        }
        status = "ready"
    lookup = {r["item_id"]: r for r in items}
    folder = out / "reviewer"
    for role, records in roles.items():
        # Only the existing blind ALLOWED fields; no model grades, categories or source type.
        text = "".join(json.dumps(lookup[r["item_id"]], ensure_ascii=False) + "\n" for r in records)
        atomic_text(folder / (role + ".jsonl"), text)
    manifest = {
        "status": status,
        "seed": seed,
        "recommended_human_max": 100,
        "selected_now": sum(len(v) for v in roles.values()),
        "subsets": {
            k: {
                "count": len(v),
                "item_ids": [r["item_id"] for r in v],
                "query_types": dict(Counter(r["query_type"] for r in v)),
            }
            for k, v in roles.items()
        },
        "sampling_design": design,
        "disjoint": True,
        "source": "calibration_only; original 264-pair Audit untouched and unopened",
        "bias_note": (
            "Only random_50 estimates full calibration with type population weights. "
            "Agreement audit is conditional; targeted review is biased. "
            "Never pool unweighted."
        ),
    }
    atomic_json(out / "review_sampling.json", manifest)
    return {k: v for k, v in manifest.items() if k not in ("subsets", "sampling_design")}
