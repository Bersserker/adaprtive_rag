"""Canonical schemas and development-only leakage/integrity audits."""

import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp

QUERY_TYPES = {
    "exact_technical_identifier",
    "conceptual",
    "procedure_or_configuration",
    "troubleshooting",
    "comparison_or_multi_section",
}
TABLES = ("documents", "chunks", "queries", "qrels", "evidence_candidates")


def normalized_query(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()


def _require(row: dict, fields: tuple[str, ...], table: str) -> None:
    missing = set(fields) - row.keys()
    if missing:
        raise ValueError(f"{table}: missing fields {sorted(missing)}")


def _index(rows: list[dict], field: str) -> dict[str, dict]:
    result = {}
    for row in rows:
        key = row.get(field)
        if not isinstance(key, str) or not key or key in result:
            raise ValueError(f"Invalid or duplicate {field}: {key!r}")
        result[key] = row
    return result


def validate_dataset(directory: Path, *, mode: str = "graded_research") -> dict:
    # Check scope and the allowed split names before opening any query/qrel file.
    manifest = read_json(directory / "split_manifest.json")
    if mode not in {"graded_research", "binary_pilot"}:
        raise ValueError("Unknown evaluation mode")
    if manifest.get("evaluation_mode", "graded_research") != mode:
        raise ValueError("Evaluation mode mismatch; binary_pilot cannot be used as graded_research")
    if mode == "binary_pilot" and manifest.get("qrels_scope") != "pilot_oracle_only":
        raise ValueError("Binary qrels must be explicitly restricted to Pilot Oracle")
    if manifest.get("scope") != "development_only":
        raise ValueError("Only development-only datasets may be opened in stage 1")
    splits = manifest.get("splits", {})
    if not splits or set(splits) - {"train", "validation"}:
        raise ValueError("Only train/validation membership is permitted; test remains sealed")
    if type(manifest.get("synthetic")) is not bool:
        raise ValueError("Dataset must explicitly declare synthetic true/false")
    for name in TABLES:
        path = directory / f"{name}.jsonl"
        if path.is_symlink():
            raise ValueError(f"Symlink table is not allowed: {name}")
    tables = {name: read_jsonl(directory / f"{name}.jsonl") for name in TABLES}
    documents = _index(tables["documents"], "doc_id")
    chunks = _index(tables["chunks"], "chunk_id")
    queries = _index(tables["queries"], "query_id")
    if not documents or not chunks or not queries:
        raise ValueError("Documents, chunks and queries must be nonempty")
    for row in documents.values():
        _require(row, ("source_url", "revision", "text", "representation"), "documents")
        if not all(isinstance(row[k], str) and row[k] for k in row):
            raise ValueError("Document fields must be nonempty strings")
    for row in chunks.values():
        _require(
            row,
            ("doc_id", "section_path", "char_start", "char_end", "text", "text_hash"),
            "chunks",
        )
        doc = documents.get(row["doc_id"])
        if doc is None or not isinstance(row["text"], str) or not row["text"]:
            raise ValueError("Chunk needs an existing document and nonempty text")
        start, end = row["char_start"], row["char_end"]
        if (
            type(start) is not int
            or type(end) is not int
            or not 0 <= start < end <= len(doc["text"])
        ):
            raise ValueError("Invalid half-open chunk offsets")
        if doc["text"][start:end] != row["text"] or text_hash(row["text"]) != row["text_hash"]:
            raise ValueError("Chunk offsets or text hash do not match document")
        if not isinstance(row["section_path"], list) or not all(
            isinstance(s, str) for s in row["section_path"]
        ):
            raise ValueError("section_path must be a list of strings")
    membership = {}
    for split, ids in splits.items():
        if not isinstance(ids, list):
            raise ValueError("Split membership must be a list")
        for query_id in ids:
            if not isinstance(query_id, str) or query_id in membership:
                raise ValueError("Duplicate/invalid split membership")
            membership[query_id] = split
    if set(membership) != set(queries):
        raise ValueError("Split manifest and query IDs differ")
    group_splits = defaultdict(set)
    text_splits = defaultdict(set)
    text_ids = defaultdict(list)
    for row in queries.values():
        _require(
            row,
            ("query_text", "split", "source_group", "query_type", "reference_answer"),
            "queries",
        )
        if not isinstance(row["query_text"], str) or not normalized_query(row["query_text"]):
            raise ValueError("Query text must be nonempty")
        if row["split"] != membership[row["query_id"]]:
            raise ValueError("Query split differs from split manifest")
        if not isinstance(row["source_group"], str) or not row["source_group"]:
            raise ValueError("Queries require a nonempty independent source_group")
        if row["query_type"] is not None and row["query_type"] not in QUERY_TYPES:
            raise ValueError("Unknown query type")
        if row["reference_answer"] is not None and not isinstance(row["reference_answer"], str):
            raise ValueError("Reference answer must be text or null")
        normalized = normalized_query(row["query_text"])
        text_splits[normalized].add(row["split"])
        text_ids[normalized].append(row["query_id"])
        group_splits[row["source_group"]].add(row["split"])

    errors = []
    leaked_groups = sorted(group for group, values in group_splits.items() if len(values) > 1)
    duplicate_families = [text_ids[text] for text, values in text_splits.items() if len(values) > 1]
    if leaked_groups:
        errors.append("source_group crosses development splits")
    if duplicate_families:
        errors.append("normalized duplicate queries cross development splits")
    pairs = set()
    judged_queries = set()
    for row in tables["qrels"]:
        _require(
            row,
            ("query_id", "chunk_id", "relevance", "evidence_span", "annotation_source", "status"),
            "qrels",
        )
        if row["query_id"] not in queries or row["chunk_id"] not in chunks:
            raise ValueError(
                "Qrel references an unknown query or chunk; document qrels need mapping"
            )
        pair = (row["query_id"], row["chunk_id"])
        if pair in pairs:
            raise ValueError("Duplicate qrel pair")
        pairs.add(pair)
        if type(row["relevance"]) is not int or row["relevance"] not in range(4):
            raise ValueError("Only explicit integer relevance grades 0–3 are judgments")
        if mode == "binary_pilot":
            if (
                row["relevance"] != 1
                or row["status"] != "source_anchor"
                or row["annotation_source"] != "upstream_source_chunk_anchor"
                or row.get("independently_verified") is not False
                or queries[row["query_id"]].get("source_chunk") != row["chunk_id"]
            ):
                raise ValueError(
                    "Binary pilot requires exactly the declared unverified source anchor"
                )
        elif row["status"] != "verified" or not row["annotation_source"]:
            raise ValueError("Unverified anchors must be evidence_candidates, never graded qrels")
        if not manifest["synthetic"] and row["annotation_source"].startswith("synthetic"):
            raise ValueError("Synthetic judgments cannot enter a scientific dataset")
        span = row["evidence_span"]
        if mode == "graded_research" and row["relevance"] > 0 and not isinstance(span, dict):
            raise ValueError("Positive relevance requires an explicit evidence span")
        if span is not None:
            _require(span, ("char_start", "char_end", "text"), "evidence_span")
            start, end = span["char_start"], span["char_end"]
            text = chunks[row["chunk_id"]]["text"]
            if (
                type(start) is not int
                or type(end) is not int
                or not 0 <= start < end <= len(text)
                or text[start:end] != span["text"]
            ):
                raise ValueError("Evidence offsets/text do not match the evidence chunk")
        judged_queries.add(row["query_id"])
    if mode == "binary_pilot" and (
        len(tables["qrels"]) != len(queries) or len(judged_queries) != len(queries)
    ):
        errors.append("Binary pilot requires exactly one positive source-anchor qrel per query")
    for row in tables["evidence_candidates"]:
        _require(
            row, ("query_id", "chunk_id", "status", "annotation_source"), "evidence_candidates"
        )
        if row["query_id"] not in queries or row["chunk_id"] not in chunks:
            raise ValueError("Evidence candidate references an unknown query/chunk")
        if row["status"] != "unverified" or "relevance" in row:
            raise ValueError("Evidence candidates may not carry relevance grades")
        if queries[row["query_id"]]["source_group"] != chunks[row["chunk_id"]]["doc_id"]:
            raise ValueError("Source anchor page differs from query source group")

    blockers = [
        "protocol and primary metric conflict still require agreement",
        "manual paraphrase/version and pooled-judgment audit required",
        "upstream chunking vs proposed 512/64 chunking decision required",
    ]
    if mode == "binary_pilot":
        blockers.append("source-anchor binary labels are Pilot Oracle only, not graded research")
    if manifest["synthetic"]:
        blockers.append("synthetic smoke data cannot support scientific evaluation")
    if len(judged_queries) != len(queries):
        blockers.append("not every query has independently verified relevance judgments")
    if any(row["query_type"] is None for row in queries.values()):
        blockers.append("query categories require manual review")
    return {
        "created_at": timestamp(),
        "scope": "development_only",
        "synthetic": manifest["synthetic"],
        "evaluation_mode": mode,
        "structural_validation_passed": not errors,
        "scientific_ready": False,  # Stage 1 cannot approve a scientific protocol.
        "pilot_data_ready": mode == "binary_pilot" and not errors and not manifest["synthetic"],
        "counts": {name: len(rows) for name, rows in tables.items()},
        "split_counts": dict(Counter(row["split"] for row in queries.values())),
        "query_type_counts": dict(
            Counter(row["query_type"] or "unreviewed" for row in queries.values())
        ),
        "independent_source_groups": len(group_splits),
        "judged_queries": len(judged_queries) if mode == "graded_research" else 0,
        "source_anchor_positive_queries": len(judged_queries) if mode == "binary_pilot" else 0,
        "qrel_covered_queries": len(judged_queries),
        "unjudged_queries": len(queries) - len(judged_queries),
        "within_or_cross_split_duplicate_query_families": [
            ids for ids in text_ids.values() if len(ids) > 1
        ],
        "cross_split_duplicate_query_families": duplicate_families,
        "cross_split_source_groups": leaked_groups,
        "duplicate_chunk_text_hash_groups": sum(
            count > 1 for count in Counter(row["text_hash"] for row in chunks.values()).values()
        ),
        "full_test_leakage_audit": "not performed; test remains sealed",
        "errors": errors,
        "scientific_blockers": blockers,
        "table_sha256": {name: file_hash(directory / f"{name}.jsonl") for name in TABLES},
    }
