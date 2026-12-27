"""Read-only validation of original stage 3 and the new stage 3.1 package."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from report_stage3 import verify

from adaptive_rag.annotation.analysis import analyze
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, write_json
from adaptive_rag.data.pooling import STRATEGIES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run_manifest, summary, original, _, _ = verify(args.run)
    if file_hash(Path("docs/oracle/STAGE3_PLAN.json")) != run_manifest["plan_sha256"]:
        raise ValueError("Original registered plan changed")
    # Verify curated original stage-3 results, too, without rewriting the report.
    curation = read_json(Path("docs/oracle/CURATION_MANIFEST.json"))
    for name, digest in curation["outputs_sha256"].items():
        if file_hash(Path("docs/oracle") / name) != digest:
            raise ValueError(f"Original curated report changed: {name}")
    package = read_json(args.package / "manifest.json")
    for name, digest in package["files_sha256"].items():
        if file_hash(args.package / name) != digest:
            raise ValueError(f"Prepared annotation file changed: {name}")
    items = read_jsonl(args.package / "reviewer/items.jsonl")
    mapping = read_jsonl(args.package / "coordinator/mapping.jsonl")
    actual = read_json(args.analysis / "PILOT_EXTENDED.json")
    recomputed, _ = analyze(
        read_jsonl(args.run / "pilot_matrix.jsonl"), read_jsonl(args.run / "pilot_timings.jsonl")
    )
    if json.loads(json.dumps(recomputed)) != {
        k: v for k, v in actual.items() if k != "input_sha256"
    }:
        raise ValueError("Extended analysis does not reproduce")
    # Independent counting in the standard library, distinct from analyze().
    scores = defaultdict(dict)
    for row in read_jsonl(args.run / "pilot_matrix.jsonl"):
        scores[row["query_id"]][row["strategy_id"]] = row["ndcg_at_5"]
    sets = [
        {s for s in STRATEGIES if abs(v[s] - max(v.values())) <= 1e-12} for v in scores.values()
    ]
    unique = Counter(next(iter(v)) for v in sets if len(v) == 1)
    inclusive = Counter(s for v in sets for s in v)
    assert actual["unique_wins"] == {s: unique[s] for s in STRATEGIES}
    assert actual["all_optimal_ties_inclusive_wins"] == {s: inclusive[s] for s in STRATEGIES}
    assert (
        abs(actual["regret_distribution"]["hybrid_rerank"]["mean"] - summary["oracle_gap"]) < 1e-12
    )
    assert sum(actual["tie_size_distribution"].values()) == 200
    assert len(items) == len(mapping) == len({r["item_id"] for r in items}) == 2027
    split_queries = defaultdict(set)
    for m in mapping:
        split_queries[m["subset"]].add(m["query_id"])
    assert not split_queries["calibration"] & split_queries["audit"]
    assert not split_queries["production"] & (split_queries["calibration"] | split_queries["audit"])
    assert sorted(map(len, split_queries.values())) == [25, 25, 150]
    allowed = {
        "item_id",
        "query_id",
        "chunk_id",
        "query_text",
        "chunk_text",
        "section_path",
        "document_revision",
        "preceding_context",
        "following_context",
    }
    assert all(set(r) == allowed for r in items)
    assert all(r["query_text"] and r["chunk_text"] and r["section_path"] for r in items)
    result = {
        "status": "passed",
        "stage3_original_verification": original,
        "stage3_plan_sha256": file_hash(Path("docs/oracle/STAGE3_PLAN.json")),
        "original_curated_outputs_unchanged": len(curation["outputs_sha256"]),
        "package_manifest_sha256": file_hash(args.package / "manifest.json"),
        "extended_analysis_reproduced": True,
        "independent_winner_counts_passed": True,
        "annotation_fields_and_blinding_passed": True,
        "query_subsets_disjoint": True,
        "llm_calls": 0,
        "retrieval_calls": 0,
        "router_training": False,
        "test_access": False,
        "graded_oracle_calculated": False,
    }
    write_json(args.output, result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
