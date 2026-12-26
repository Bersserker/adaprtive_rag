"""Audit raw train/eval source anchors without loading sealed files."""

from collections import Counter, defaultdict
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_jsonl, timestamp
from adaptive_rag.data.source import verify_raw
from adaptive_rag.data.validate import normalized_query


def audit_raw(config: dict, directory: Path) -> dict:
    verify_raw(config, directory)
    corpus = read_jsonl(directory / "corpus.jsonl")
    chunks = {row["id"]: row for row in corpus}
    queries_by_split = {
        split: read_jsonl(directory / filename)
        for split, filename in [("train", "qa_train.jsonl"), ("validation", "qa_eval.jsonl")]
    }
    missing, mismatches = [], []
    groups, texts = defaultdict(set), defaultdict(list)
    ids = []
    exact_answers = Counter()
    for split, queries in queries_by_split.items():
        for row in queries:
            ids.append(row["id"])
            groups[row["source_page"]].add(split)
            texts[normalized_query(row["question"])].append({"query_id": row["id"], "split": split})
            chunk = chunks.get(row["source_chunk"])
            if chunk is None:
                missing.append(
                    {
                        "query_id": row["id"],
                        "split": split,
                        "source_chunk": row["source_chunk"],
                        "source_page": row["source_page"],
                    }
                )
            elif chunk["page_id"] != row["source_page"]:
                mismatches.append(
                    {
                        "query_id": row["id"],
                        "split": split,
                        "source_page": row["source_page"],
                        "chunk_page": chunk["page_id"],
                    }
                )
            elif isinstance(row.get("answer"), str) and row["answer"] in chunk["text"]:
                exact_answers[split] += 1
    duplicate_query_ids = sorted(key for key, count in Counter(ids).items() if count > 1)
    cross_groups = sorted(key for key, values in groups.items() if len(values) > 1)
    cross_texts = [rows for rows in texts.values() if len({r["split"] for r in rows}) > 1]
    duplicate_chunks = sorted(
        key for key, count in Counter(r["id"] for r in corpus).items() if count > 1
    )
    issues = {
        "missing_source_chunks": missing,
        "source_page_mismatches": mismatches,
        "duplicate_query_ids": duplicate_query_ids,
        "duplicate_chunk_ids": duplicate_chunks,
        "cross_split_source_groups": cross_groups,
        "cross_split_normalized_query_duplicates": cross_texts,
    }
    return {
        "created_at": timestamp(),
        "source_revision": config["revision"],
        "scope": "development_only",
        "synthetic": False,
        "source_integrity_passed": not any(issues.values()),
        "scientific_ready": False,
        "counts": {
            "corpus_chunks": len(corpus),
            "corpus_pages": len({row["page_id"] for row in corpus}),
            "queries": {key: len(rows) for key, rows in queries_by_split.items()},
            "query_pages": {
                key: len({row["source_page"] for row in rows})
                for key, rows in queries_by_split.items()
            },
            "graded_qrels": 0,
            "reference_answer_exact_substrings": dict(exact_answers),
        },
        "issues": issues,
        "duplicate_normalized_query_families_total": sum(len(rows) > 1 for rows in texts.values()),
        "corpus_fields": sorted(corpus[0]) if corpus else [],
        "query_fields": sorted(queries_by_split["train"][0]) if queries_by_split["train"] else [],
        "raw_sha256": {
            spec["path"]: file_hash(directory / spec["path"]) for spec in config["files"]
        },
        "test_and_judge_labels": "not downloaded or opened; metadata filenames only",
        "limitations": [
            "source anchors are not independently verified, graded or exhaustive qrels",
            "exact answer substring presence is a diagnostic, not relevance verification",
            "semantic paraphrase/version audit not performed",
            "test split content remains sealed; full split audit not performed",
            "no automatic query exclusions, source-anchor repairs or split changes",
        ],
    }
