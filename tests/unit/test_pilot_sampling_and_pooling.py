"""Independent stratified sampling and blank pooled judgments."""

import csv
import shutil
from pathlib import Path

import pytest

from adaptive_rag.data.io import read_json, read_jsonl, write_json, write_jsonl
from adaptive_rag.data.pooling import STRATEGIES, build_pool
from adaptive_rag.data.sampling import query_type_hint, select_pilot

FIXTURE = Path(__file__).resolve().parents[2] / "data/fixtures/synthetic"


def test_query_only_hints_cover_five_provisional_categories():
    examples = {
        "Why did the Pod crash?": "troubleshooting",
        "What is the difference between X and Y?": "comparison_or_multi_section",
        "How can I enable this setting?": "procedure_or_configuration",
        "What is NodePort?": "exact_technical_identifier",
        "What is a lease?": "conceptual",
    }
    assert {text: query_type_hint(text) for text in examples} == examples


def test_sampler_is_order_independent_unique_by_group_and_rejects_eval():
    original = read_jsonl(FIXTURE / "queries.jsonl")
    train = [row for row in original if row["split"] == "train"]
    selected, info = select_pilot(train, size=5, seed=42)
    repeated, _ = select_pilot(list(reversed(train)), size=5, seed=42)
    assert selected == repeated
    assert len({q["source_group"] for q in selected}) == 5
    assert len(info["selected_query_type_counts"]) == 5
    with pytest.raises(ValueError, match="training queries"):
        select_pilot(original, size=5)
    with pytest.raises(ValueError, match="distinct source groups"):
        select_pilot(train, size=6)
    same_group = [dict(row, source_group="same") for row in train]
    with pytest.raises(ValueError, match="distinct source groups"):
        select_pilot(same_group, size=2)


def test_pool_requires_four_complete_rankings_and_leaves_all_grades_blank(tmp_path):
    dataset = tmp_path / "dataset"
    shutil.copytree(FIXTURE, dataset)
    manifest = read_json(dataset / "split_manifest.json")
    manifest.update(evaluation_mode="binary_pilot", qrels_scope="pilot_oracle_only")
    # Synthetic test data may exercise the pool, but the public builder requires
    # a real-pilot readiness flag. Test completeness/union logic by checking its
    # validator separately with a deliberately declared non-synthetic fixture.
    manifest["synthetic"] = False
    write_json(dataset / "split_manifest.json", manifest)
    queries = read_jsonl(dataset / "queries.jsonl")
    chunks = read_jsonl(dataset / "chunks.jsonl")
    qrels, candidates = [], []
    for i, query in enumerate(queries):
        chunk_id = chunks[i]["chunk_id"]
        query["source_chunk"] = chunk_id
        qrels.append(
            {
                "query_id": query["query_id"],
                "chunk_id": chunk_id,
                "relevance": 1,
                "status": "source_anchor",
                "annotation_source": "upstream_source_chunk_anchor",
                "independently_verified": False,
                "evidence_span": None,
            }
        )
        candidates.append(
            {
                "query_id": query["query_id"],
                "chunk_id": chunk_id,
                "status": "unverified",
                "annotation_source": "authored_pool_test",
            }
        )
    write_jsonl(dataset / "queries.jsonl", queries)
    write_jsonl(dataset / "qrels.jsonl", qrels)
    write_jsonl(dataset / "evidence_candidates.jsonl", candidates)
    write_jsonl(dataset / "pilot/queries.jsonl", queries[:1])
    rankings = [
        {
            "query_id": queries[0]["query_id"],
            "strategy_id": strategy,
            "items": [{"chunk_id": row["chunk_id"]} for row in chunks[1:6]],
        }
        for strategy in STRATEGIES
    ]
    path = tmp_path / "rankings.jsonl"
    write_jsonl(path, rankings)
    report = build_pool(dataset, path, tmp_path / "pool.csv")
    assert report["rows"] == 6  # Five shared hits plus the otherwise absent source anchor.
    with (tmp_path / "pool.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert all(row["relevance"] == "" for row in rows)
    assert len({row["chunk_id"] for row in rows}) == 6
    write_jsonl(path, rankings[:-1])
    with pytest.raises(ValueError, match="Incomplete pilot ranking matrix"):
        build_pool(dataset, path, tmp_path / "missing.csv")
    assert not (tmp_path / "missing.csv").exists()
