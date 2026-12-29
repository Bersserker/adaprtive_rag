"""Offline aggregate comparison of exclusively fresh three-model smoke records."""

import argparse
import itertools
import random
from pathlib import Path

from adaptive_rag.annotation32.consensus import agreement_audit, research, save_decision
from adaptive_rag.annotation32.consensus_report import forecast
from adaptive_rag.annotation32.judge_analysis import bootstrap, measure, valid
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, timestamp


def report(root):
    items = read_json(root / "blind_items.json")
    selection = read_json(root / "selection.json")
    data, table, sources = {}, {}, {}
    for key in ("gemma", "qwen25", "qwen3"):
        folder = Path(read_json(root / (key + "_latest.json"))["directory"])
        run = read_json(folder / "run.json")
        if run["status"] != "completed":
            raise ValueError("All three fresh runs must finish before comparison")
        rows = [read_json(p) for p in (folder / "records").glob("*.json")]
        if {r["item_id"] for r in rows} != set(selection["membership"]):
            raise ValueError("Fresh matched ten-pair membership required")
        data[key] = {r["item_id"]: r for r in rows}
        table[key] = {"model_id": run["model_id"], **read_json(folder / "summary.json")}
        sources[key] = {str(p): file_hash(p) for p in folder.rglob("*.json")}
    a, b, c = (data[key] for key in ("gemma", "qwen25", "qwen3"))
    out = root / "analysis"
    decisions = [
        save_decision(
            out / "decisions" / (i["item_id"] + ".json"),
            i,
            a[i["item_id"]],
            b[i["item_id"]],
            c[i["item_id"]],
        )
        for i in items
    ]
    pairwise = {}
    for x, y in itertools.combinations(data, 2):
        pairs = []
        for item in items:
            aa, bb = (valid(data[key][item["item_id"]], item) for key in (x, y))
            if aa is not None and bb is not None:
                pairs.append({"query_id": item["query_id"], "a": aa, "b": bb})
        pairwise[x + "__" + y] = {
            "agreement": measure(
                [p["a"]["relevance"] for p in pairs], [p["b"]["relevance"] for p in pairs]
            ),
            "query_cluster_bootstrap_95": bootstrap(pairs, 2000),
        }
    unanimous = []
    primary_fail = unresolved = requested = 0
    for item, decision in zip(items, decisions, strict=True):
        rows = [valid(data[key][item["item_id"]], item) for key in data]
        if all(r is not None and not r["disputed"] for r in rows):
            if len({r["relevance"] for r in rows}) == 1:
                unanimous.append(item["item_id"])
        primary_fail += decision["reason"] in (
            "invalid_or_missing_primary_judgment",
            "disputed_primary",
        )
        requested += decision["arbiter_requested"]
        unresolved += (
            decision["arbiter_requested"] and decision["status"] == "requires_human_review"
        )
    atomic_json(
        out / "unanimous_random_audit.json",
        {
            "seed": 42,
            "eligible_count": len(unanimous),
            "membership": random.Random(42).sample(sorted(unanimous), min(5, len(unanimous))),
            "status": "prepared_not_human_reviewed",
        },
    )
    atomic_json(
        out / "primary_agreement_random_audit.json",
        {
            "seed": 42,
            "membership": agreement_audit(decisions),
            "status": "prepared_not_human_reviewed",
        },
    )
    atomic_json(
        out / "priority_audit.json",
        {"membership": [d["item_id"] for d in decisions if d["priority_audit"]]},
    )
    result = {
        "status": "completed",
        "created_at": timestamp(),
        "pairs_per_model": 10,
        "all_three_fresh": True,
        "comparison": table,
        "research": research(items, a, b, c, selection["types"]),
        "pairwise_intermodel_only": pairwise,
        "scenario_forecasts": forecast(
            *(table[key]["measured_pair_seconds"] / 10 for key in data),
            primary_fail / 10,
            unresolved / requested if requested else None,
        ),
        "sources_sha256": sources,
        "limits": [
            "Intermodel agreement is not semantic accuracy or independent expert evidence",
            "Only ten stratified calibration pairs; repeated subset is not validation",
            "Qwen family errors may correlate; model revision and quantization unknown",
            "Forecast excludes loading, human time and online retrieval latency",
            "Arbiter evaluated all ten independently for technical smoke only",
        ],
    }
    atomic_json(out / "report.json", result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    args = p.parse_args()
    result = report(args.root)
    print({"status": result["status"], "report": str(args.root / "analysis/report.json")})


if __name__ == "__main__":
    main()
