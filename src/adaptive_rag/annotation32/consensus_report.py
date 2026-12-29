"""Offline forecasts and uncertainty for the small matched smoke; never generation."""

import argparse
import csv
import json
import random
from pathlib import Path

from adaptive_rag.annotation32.consensus_smoke import EXTENDED, ROOT, prepare, report
from adaptive_rag.annotation32.extended import wilson
from adaptive_rag.annotation32.judge_analysis import bootstrap, valid
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import read_json


def forecast(ta, tb, tc, primary_review_rate, conditional_review_rate):
    rows = []
    for n in (252, 264, 1511, 2027):
        for d in (0.1, 0.2, 0.3, 0.4, 0.5):
            base = n * (ta + tb) if ta is not None and tb is not None else None
            arb = n * d * tc if tc is not None else None
            floor = n * primary_review_rate if primary_review_rate is not None else None
            rows.append(
                {
                    "pairs": n,
                    "disagreement_fraction": d,
                    "expected_arbiter_pairs": n * d,
                    "primary_seconds": base,
                    "arbiter_seconds": arb,
                    "total_seconds": base + arb if base is not None and arb is not None else None,
                    "human_count": min(n, floor + n * d * conditional_review_rate)
                    if floor is not None and conditional_review_rate is not None
                    else None,
                    "human_lower_scenario_bound": floor,
                    "human_upper_scenario_bound": min(n, floor + n * d)
                    if floor is not None
                    else None,
                }
            )
    return rows


def enhance(root=ROOT):
    result = report(root)
    out = Path(result["report_directory"])
    data = read_json(out / "report.json")
    items, sel = prepare(root)
    a = {r["item_id"]: read_json(EXTENDED / "records" / f"{r['item_id']}.json") for r in items}

    def records(key):
        p = root / (key + "_latest.json")
        if not p.exists():
            return {}
        return {
            p.stem: read_json(p)
            for p in (Path(read_json(p)["directory"]) / "records").glob("*.json")
        }

    b, c = records("qwen25"), records("qwen3")
    primary_fail = 0
    eligible_disagreements = 0
    human_arbiter = 0
    unanimous = []
    paired = []
    for item in items:
        k = item["item_id"]
        aa = valid(a.get(k), item)
        bb = valid(b.get(k), item)
        cc = valid(c.get(k), item)
        if (
            aa is not None
            and bb is not None
            and cc is not None
            and not any(r["disputed"] for r in (aa, bb, cc))
            and len({r["relevance"] for r in (aa, bb, cc)}) == 1
        ):
            unanimous.append(k)
        paired.append({"query_id": item["query_id"], "a": aa, "b": bb})
        if (
            aa is None
            or bb is None
            or (aa["relevance"] == bb["relevance"] and (aa["disputed"] or bb["disputed"]))
        ):
            primary_fail += 1
        elif aa["relevance"] != bb["relevance"]:
            eligible_disagreements += 1
            if k in c and (cc is None or cc["relevance"] not in (aa["relevance"], bb["relevance"])):
                human_arbiter += 1
    h0 = primary_fail / 10 if len(b) == 10 else None
    q = human_arbiter / eligible_disagreements if eligible_disagreements and len(c) == 10 else None
    table = data["comparison"]
    times = [
        table[k]["measured_pair_seconds"] / 10
        if table[k] and table[k]["attempted_pairs"] == 10
        else None
        for k in ("gemma", "qwen25", "qwen3")
    ]
    data["scenario_forecasts"] = forecast(*times, h0, q)
    data["manual_review_model"] = {
        "primary_review_rate": h0,
        "primary_review_wilson_95": wilson(primary_fail, 10) if h0 is not None else None,
        "eligible_arbiter_cases_observed": eligible_disagreements,
        "unresolved_cases_observed": human_arbiter if len(c) == 10 else None,
        "conditional_arbiter_review_rate": q,
        "conditional_arbiter_review_wilson_95": wilson(human_arbiter, eligible_disagreements)
        if q is not None
        else None,
        "assumption": (
            "N*h0+N*d*q capped at N, disjoint primary-review and scenario arbiter cohorts"
        ),
        "limits": (
            "10 stratified pairs; zero counts do not prove zero population error; "
            "bounds are scenarios, not CI"
        ),
    }
    data["primary_query_cluster_bootstrap"] = bootstrap(paired, 2000) if len(b) == 10 else None
    decisions = [read_json(p)["decision"] for p in (out / "decisions").glob("*.json")]
    resolved = [d for d in decisions if d["reason"] == "independent_majority_vote"]
    data["accepted_majority_alignment"] = {
        "resolved_majority_cases": len(resolved),
        "in_favor_A": sum(d["supporting_judges"] == ["A", "C"] for d in resolved),
        "in_favor_B": sum(d["supporting_judges"] == ["B", "C"] for d in resolved),
        "denominator_note": (
            "provisional majority decisions including flagged cases; raw arbiter agreement rates "
            "in research use all technically valid arbiter cases"
        ),
    }
    audit = random.Random(42).sample(sorted(unanimous), min(5, len(unanimous)))
    atomic_json(
        out / "unanimous_random_audit.json",
        {
            "seed": 42,
            "eligible": len(unanimous),
            "membership": audit,
            "selection": "random without replacement; census if eligible<=5",
            "population": "all three valid undisputed grades identical",
        },
    )
    data["unanimous_audit_counts"] = {"eligible": len(unanimous), "selected": len(audit)}
    reviewer = out / "reviewer"
    reviewer.mkdir(exist_ok=True)
    priority = {d["item_id"] for d in decisions if d["priority_audit"]}
    for role, ids in (("agreement_check", set(audit)), ("priority_check", priority)):
        (reviewer / (role + ".jsonl")).write_text(
            "".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items if i["item_id"] in ids),
            encoding="utf-8",
        )
    atomic_json(out / "complete_report.json", data)
    with (out / "forecasts.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data["scenario_forecasts"][0]))
        writer.writeheader()
        writer.writerows(data["scenario_forecasts"])
    return {
        "status": data["status"],
        "directory": str(out),
        "comparison": table,
        "research": data["research"],
        "review_model": data["manual_review_model"],
    }


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    result = enhance()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
