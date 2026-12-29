"""Provisional independent-judge decisions, never human/adjudicated ground truth."""

import random
from collections import Counter

from adaptive_rag.annotation32.common import ALLOWED
from adaptive_rag.annotation32.judge_analysis import measure, valid
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import text_hash

POLICY = "consensus-user-rules-v2"


def arbiter_payload(item):
    if set(item) != ALLOWED:
        raise ValueError("Only the original blind task is allowed")
    return dict(item)


def decide(item, a, b, c=None):
    aa, bb, cc = valid(a, item), valid(b, item), valid(c, item)
    priority = bool(aa and bb and abs(aa["relevance"] - bb["relevance"]) == 3)
    request = bool(aa and bb and aa["relevance"] != bb["relevance"])
    result = {
        "item_id": item["item_id"],
        "query_id": item["query_id"],
        "policy_version": POLICY,
        "judgment_source": "provisional_llm_consensus",
        "status": "requires_human_review",
        "relevance": None,
        "arbiter_requested": request,
        "priority_audit": priority,
        "supporting_judges": [],
        "disputed_present": any(r is not None and r["disputed"] for r in (aa, bb, cc)),
    }
    if aa is None or bb is None:
        reason = "invalid_or_missing_primary_judgment"
    elif not request:
        if aa["disputed"] or bb["disputed"]:
            reason = "disputed_primary"
        else:
            result.update(
                status="provisional_consensus",
                relevance=aa["relevance"],
                supporting_judges=["A", "B"],
            )
            reason = "independent_primary_agreement"
    elif c is None:
        result["status"] = "pending_arbiter"
        reason = "awaiting_independent_arbiter"
    elif cc is None:
        reason = "invalid_arbiter_judgment"
    else:
        grades = [r["relevance"] for r in (aa, bb, cc)]
        majority = [g for g, n in Counter(grades).items() if n >= 2]
        if majority:
            grade = majority[0]
            result.update(
                status="provisional_consensus",
                relevance=grade,
                supporting_judges=[j for j, g in zip("ABC", grades, strict=True) if g == grade],
            )
            reason = "independent_majority_vote"
        else:
            reason = "three_distinct_valid_grades"
    result["reason"] = reason
    result["review_recommended"] = (
        result["status"] == "requires_human_review" or result["disputed_present"]
    )
    return result


def save_decision(path, item, a, b, c=None):
    import json

    sources = {"A": a, "B": b, "C": c}
    result = {
        "decision": decide(item, a, b, c),
        "original_judgments": sources,
        "source_sha256": {
            k: text_hash(json.dumps(v, sort_keys=True, ensure_ascii=False))
            for k, v in sources.items()
        },
        "history": [decide(item, a, b)] + ([decide(item, a, b, c)] if c is not None else []),
    }
    if path.exists():
        from adaptive_rag.data.io import read_json

        if read_json(path) != result:
            raise ValueError("Existing decision is immutable; choose a new version/path")
    else:
        atomic_json(path, result)
    return result["decision"]


def agreement_audit(decisions, size=5, seed=42):
    eligible = sorted(
        d["item_id"] for d in decisions if d["reason"] == "independent_primary_agreement"
    )
    return random.Random(seed).sample(eligible, min(size, len(eligible)))


def research(items, a, b, c, types):
    pairs, decisions = [], []
    for item in items:
        key = item["item_id"]
        aa, bb, cc = (valid(d.get(key), item) for d in (a, b, c))
        d = decide(item, a.get(key), b.get(key), c.get(key))
        decisions.append(d)
        pairs.append((aa, bb, cc, d))
    matched = [(aa, bb) for aa, bb, _, _ in pairs if aa is not None and bb is not None]
    m = measure([r[0]["relevance"] for r in matched], [r[1]["relevance"] for r in matched])
    n = len(items)
    required = [(aa, bb, cc, d) for aa, bb, cc, d in pairs if d["arbiter_requested"]]
    observed = [(aa, bb, cc, d) for aa, bb, cc, d in required if cc is not None]

    def rate(count, denominator):
        return {
            "count": count,
            "denominator": denominator,
            "value": count / denominator if denominator else None,
        }

    return {
        "primary_agreement": m,
        "disagreement_rate": rate(
            sum(x["relevance"] != y["relevance"] for x, y in matched), len(matched)
        ),
        "major_disagreement_rate": rate(
            sum(
                abs(x["relevance"] - y["relevance"]) >= 2
                or (x["relevance"] >= 2) != (y["relevance"] >= 2)
                for x, y in matched
            ),
            len(matched),
        ),
        "arbiter_policy_invocation_rate": rate(len(required), n),
        "arbiter_observed_needed_count": len(observed),
        "arbiter_favors_A": rate(
            sum(cc["relevance"] == aa["relevance"] for aa, _, cc, _ in observed), len(observed)
        ),
        "arbiter_favors_B": rate(
            sum(cc["relevance"] == bb["relevance"] for _, bb, cc, _ in observed), len(observed)
        ),
        "no_majority": rate(
            sum(
                len({aa["relevance"], bb["relevance"], cc["relevance"]}) == 3
                for aa, bb, cc, _ in observed
            ),
            len(observed),
        ),
        "requires_human_review_observed": rate(
            sum(d["status"] == "requires_human_review" for d in decisions), n
        ),
        "review_recommended_including_disputed": rate(
            sum(d["review_recommended"] for d in decisions), n
        ),
        "pending_arbiter": sum(d["status"] == "pending_arbiter" for d in decisions),
        "priority_audit": sum(d["priority_audit"] for d in decisions),
        "by_query_type": {
            kind: measure(
                [
                    aa["relevance"]
                    for item, (aa, bb, _, _) in zip(items, pairs, strict=True)
                    if types[item["item_id"]] == kind and aa is not None and bb is not None
                ],
                [
                    bb["relevance"]
                    for item, (aa, bb, _, _) in zip(items, pairs, strict=True)
                    if types[item["item_id"]] == kind and aa is not None and bb is not None
                ],
            )
            for kind in sorted(set(types.values()))
        },
        "complete_final_decisions": all(d["status"] != "pending_arbiter" for d in decisions),
        "interpretation": "Intermodel agreement and provisional consensus are not human accuracy",
    }


def arbitrate(item, a, b, independent_judge):
    """Explicit caller-driven evaluation; callback receives no previous judgments."""
    initial = decide(item, a, b)
    if initial["status"] != "pending_arbiter":
        return {"decision": initial, "arbiter_judgment": None}
    c = independent_judge(arbiter_payload(item))
    return {"decision": decide(item, a, b, c), "arbiter_judgment": c}
