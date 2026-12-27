"""Build a strategy-blind package and disjoint query-level QA subsets."""

import csv
import hashlib
import random
from collections import Counter, defaultdict
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, write_json, write_jsonl


def prepare(run: Path, data: Path, output: Path, seed: int = 31042) -> dict:
    if output.exists():
        raise ValueError("Choose a fresh output directory")
    manifest = read_json(run / "run_manifest.json")
    if manifest["status"] != "passed" or manifest["test_access"]:
        raise ValueError("Requires passed development run")
    for name, digest in manifest["output_sha256"].items():
        if file_hash(run / name) != digest:
            raise ValueError(f"Changed run artifact: {name}")
    prepared = read_json(data / "preparation_manifest.json")
    if (
        file_hash(data / "preparation_manifest.json")
        != manifest["inputs"]["preparation_manifest_sha256"]
    ):
        raise ValueError("Changed preparation manifest")
    for name in ("pilot/queries.jsonl", "chunks.jsonl", "documents.jsonl"):
        if file_hash(data / name) != prepared["output_sha256"][name]:
            raise ValueError(f"Changed canonical annotation input: {name}")
    queries = {r["query_id"]: r for r in read_jsonl(data / "pilot/queries.jsonl")}
    chunks = {r["chunk_id"]: r for r in read_jsonl(data / "chunks.jsonl")}
    documents = {r["doc_id"]: r for r in read_jsonl(data / "documents.jsonl")}
    by_doc = defaultdict(list)
    for chunk in chunks.values():
        by_doc[chunk["doc_id"]].append(chunk)
    neighbors = {}
    for group in by_doc.values():
        group.sort(key=lambda c: c["char_start"])
        for i, chunk in enumerate(group):
            neighbors[chunk["chunk_id"]] = {
                "preceding_context": group[i - 1]["text"][-400:] if i else "",
                "following_context": group[i + 1]["text"][:400] if i + 1 < len(group) else "",
            }
    with (run / "annotation_pool.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"query_id", "chunk_id", "query_text", "chunk_text"}
        if not required <= set(reader.fieldnames or []):
            raise ValueError("Missing required pool columns")
        pool = list(reader)
    if len(pool) != 2027 or len({(r["query_id"], r["chunk_id"]) for r in pool}) != 2027:
        raise ValueError("Expected the approved 2027 unique pairs")
    if {r["query_id"] for r in pool} != set(queries):
        raise ValueError("Pool query membership mismatch")
    rng = random.Random(seed)
    types = defaultdict(list)
    for q in queries.values():
        if q["split"] != "train":
            raise ValueError("Only the registered train pilot is allowed")
        types[q["query_type"]].append(q["query_id"])
    assignments = {}
    for kind in sorted(types):
        ids = sorted(types[kind])
        rng.shuffle(ids)
        for i, qid in enumerate(ids):
            assignments[qid] = "calibration" if i < 5 else "audit" if i < 10 else "production"
    rng.shuffle(pool)
    rows, mapping = [], []
    for i, row in enumerate(pool, 1):
        q, c = queries[row["query_id"]], chunks[row["chunk_id"]]
        if row["query_text"] != q["query_text"] or row["chunk_text"] != c["text"]:
            raise ValueError("Pool text differs from canonical data")
        if row["relevance"] or not c["section_path"] or not c["text"].strip():
            raise ValueError("Expected unjudged pool and nonempty section/text")
        # Opaque identifiers do not disclose strategy, source anchor or query type.
        item = {
            "item_id": f"item-{i:04d}",
            "query_id": "q-" + hashlib.sha256(f"{seed}:{q['query_id']}".encode()).hexdigest()[:16],
            "chunk_id": "c-" + hashlib.sha256(f"{seed}:{c['chunk_id']}".encode()).hexdigest()[:16],
            "query_text": q["query_text"],
            "chunk_text": c["text"],
            "section_path": c["section_path"],
            "document_revision": documents[c["doc_id"]]["revision"],
            **neighbors[c["chunk_id"]],
        }
        rows.append(item)
        mapping.append(
            {
                "item_id": item["item_id"],
                "query_id": q["query_id"],
                "chunk_id": c["chunk_id"],
                "query_type": q["query_type"],
                "source_group": q["source_group"],
                "subset": assignments[q["query_id"]],
            }
        )
    output.mkdir(parents=True)
    write_jsonl(output / "reviewer/items.jsonl", rows)
    write_jsonl(output / "coordinator/mapping.jsonl", mapping)
    for subset in ("calibration", "audit", "production"):
        ids = {m["item_id"] for m in mapping if m["subset"] == subset}
        write_jsonl(output / f"reviewer/{subset}.jsonl", [r for r in rows if r["item_id"] in ids])
    write_jsonl(output / "coordinator/disagreement_review.jsonl", [])
    result = {
        "stage": "3.1",
        "seed": seed,
        "pairs": len(rows),
        "queries": len(queries),
        "source_pool_sha256": file_hash(run / "annotation_pool.csv"),
        "inputs": {
            str(data / name): file_hash(data / name)
            for name in ("pilot/queries.jsonl", "chunks.jsonl", "documents.jsonl")
        },
        "subset_pairs": dict(Counter(m["subset"] for m in mapping)),
        "subset_queries": dict(Counter(assignments.values())),
        "subsets_disjoint_by_query": True,
        "disagreement_status": "pending_independent_judgments_not_selected_from_pilot_scores",
        "context": "Frozen section path and adjacent 400-character excerpts; not graded evidence",
        "files_sha256": {
            str(p.relative_to(output)): file_hash(p) for p in sorted(output.rglob("*.jsonl"))
        },
    }
    write_json(output / "manifest.json", result)
    return result
