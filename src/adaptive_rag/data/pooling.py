"""Create blank human annotation tables; never infer or populate relevance."""

import csv
from pathlib import Path

from adaptive_rag.data.io import read_json, read_jsonl, write_json
from adaptive_rag.data.validate import validate_dataset

STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
ANNOTATION_COLUMNS = (
    "query_id",
    "query_text",
    "chunk_id",
    "chunk_text",
    "relevance",
    "evidence_char_start",
    "evidence_char_end",
    "reviewer_id",
    "annotation_status",
    "notes",
)


def write_annotation_table(path: Path, queries: dict, chunks: dict, origins: dict) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=ANNOTATION_COLUMNS)
        writer.writeheader()
        for query_id, chunk_id in sorted(origins):
            writer.writerow(
                {
                    "query_id": query_id,
                    "query_text": queries[query_id]["query_text"],
                    "chunk_id": chunk_id,
                    "chunk_text": chunks[chunk_id]["text"],
                    "relevance": "",
                    "annotation_status": "unjudged",
                }
            )
    return len(origins)


def build_pool(dataset: Path, rankings: Path, output: Path) -> dict:
    manifest = read_json(dataset / "split_manifest.json")
    if (
        manifest.get("scope") != "development_only"
        or manifest.get("evaluation_mode") != "binary_pilot"
    ):
        raise ValueError("Pooling requires the development-only binary pilot version")
    if not validate_dataset(dataset, mode="binary_pilot")["pilot_data_ready"]:
        raise ValueError("Pilot dataset failed canonical validation")
    if output.exists():
        raise ValueError("Pooling output already exists; choose a fresh path")
    queries = {row["query_id"]: row for row in read_jsonl(dataset / "pilot/queries.jsonl")}
    chunks = {row["chunk_id"]: row for row in read_jsonl(dataset / "chunks.jsonl")}
    origins = {(q["query_id"], q["source_chunk"]): ["source_chunk"] for q in queries.values()}
    seen = set()
    for row in read_jsonl(rankings):
        key = (row["query_id"], row["strategy_id"])
        if key[0] not in queries or key[1] not in STRATEGIES or key in seen:
            raise ValueError("Unknown/duplicate pilot query-strategy ranking")
        seen.add(key)
        items = row["items"]
        if not isinstance(items, list) or len(items) < 5:
            raise ValueError("Ranking must contain at least five ordered items")
        if len({item["chunk_id"] for item in items}) != len(items):
            raise ValueError("Ranking contains duplicate chunk IDs")
        for item in items:
            if item["chunk_id"] not in chunks:
                raise ValueError("Ranking references a chunk outside the frozen corpus")
        for item in items[:5]:
            origins.setdefault((key[0], item["chunk_id"]), []).append(key[1])
    expected = {(query_id, strategy) for query_id in queries for strategy in STRATEGIES}
    if seen != expected:
        raise ValueError("Incomplete pilot ranking matrix; all four strategies are required")
    count = write_annotation_table(output, queries, chunks, origins)
    metadata = {
        "status": "unjudged_pool_no_llm_annotation",
        "rows": count,
        "query_count": len(queries),
        "top_k_per_strategy": 5,
        "strategy_names_hidden_from_annotation_csv": True,
        "origins": [
            {"query_id": q, "chunk_id": c, "origins": values}
            for (q, c), values in sorted(origins.items())
        ],
    }
    write_json(output.with_suffix(".provenance.json"), metadata)
    return {key: value for key, value in metadata.items() if key != "origins"}
