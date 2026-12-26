"""Lossless import of upstream chunks and ungraded source anchors."""

import platform
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from adaptive_rag.data.io import (
    file_hash,
    read_jsonl,
    text_hash,
    timestamp,
    write_json,
    write_jsonl,
)
from adaptive_rag.data.source import verify_raw
from adaptive_rag.data.validate import validate_dataset


def import_k8s(
    config: dict,
    raw: Path,
    output: Path,
    *,
    mode: str = "graded_research",
    cleaned_queries: dict[str, list[dict]] | None = None,
) -> dict:
    if mode not in {"graded_research", "binary_pilot"}:
        raise ValueError("Unknown evaluation mode")
    if cleaned_queries is not None and mode != "binary_pilot":
        raise ValueError("Cleaned-query override is limited to the approved binary pilot")
    verify_raw(config, raw)
    if output.exists():
        raise ValueError(
            f"Output already exists; choose a fresh directory, never overwrite: {output}"
        )
    upstream = read_jsonl(raw / "corpus.jsonl")
    ids = set()
    pages = defaultdict(list)
    for row in upstream:
        if not isinstance(row.get("id"), str) or row["id"] in ids:
            raise ValueError("Duplicate/invalid upstream chunk ID")
        ids.add(row["id"])
        if not isinstance(row.get("text"), str) or not row["text"]:
            raise ValueError("Upstream chunk text must be nonempty")
        if type(row.get("chunk_index")) is not int:
            raise ValueError("Upstream chunk_index must be integer")
        pages[row["page_id"]].append(row)
    documents, chunks, queries, candidates, qrels = [], [], [], [], []
    for page_id, rows in sorted(pages.items()):
        rows.sort(key=lambda row: (row["chunk_index"], row["id"]))
        if len({r["chunk_index"] for r in rows}) != len(rows):
            raise ValueError("Duplicate chunk index within a source page")
        if len({r["url"] for r in rows}) != 1:
            raise ValueError("Inconsistent page URL")
        text = "\n\n".join(row["text"] for row in rows)
        documents.append(
            {
                "doc_id": page_id,
                "source_url": rows[0]["url"],
                "revision": config["revision"],
                "text": text,
                "representation": "upstream_chunks_joined_not_original_page",
            }
        )
        offset = 0
        for row in rows:
            chunks.append(
                {
                    "chunk_id": row["id"],
                    "doc_id": page_id,
                    "section_path": [
                        str(row.get("section", "")),
                        str(row.get("section_anchor", "")),
                    ],
                    "char_start": offset,
                    "char_end": offset + len(row["text"]),
                    "text": row["text"],
                    "text_hash": text_hash(row["text"]),
                    "offset_basis": "reconstructed_document_unicode_codepoints",
                    "upstream_chunk_index": row["chunk_index"],
                }
            )
            offset += len(row["text"]) + 2
    chunk_index = {row["chunk_id"]: row for row in chunks}
    splits = {"train": [], "validation": []}
    for filename, split in [("qa_train.jsonl", "train"), ("qa_eval.jsonl", "validation")]:
        rows = cleaned_queries[split] if cleaned_queries is not None else read_jsonl(raw / filename)
        for row in rows:
            chunk = chunk_index.get(row["source_chunk"])
            if chunk is None or chunk["doc_id"] != row["source_page"]:
                raise ValueError("Unmapped source anchor or inconsistent source_page")
            queries.append(
                {
                    "query_id": row["id"],
                    "query_text": row["question"],
                    "split": split,
                    "source_group": row["source_page"],
                    "query_type": None,
                    "reference_answer": row.get("answer"),
                    "source_chunk": row["source_chunk"],
                    "upstream_split": "eval" if split == "validation" else "train",
                    "upstream_provenance_claim": row.get("provenance"),
                    "page_kind": row.get("page_kind"),
                    "annotation_status": "not_independently_reviewed",
                }
            )
            # A source anchor is not an exhaustive judgment and receives no grade.
            candidates.append(
                {
                    "query_id": row["id"],
                    "chunk_id": row["source_chunk"],
                    "annotation_source": "upstream_source_chunk_anchor",
                    "status": "unverified",
                    "reference_answer_exact_substring": isinstance(row.get("answer"), str)
                    and row["answer"] in chunk["text"],
                }
            )
            if mode == "binary_pilot":
                qrels.append(
                    {
                        "query_id": row["id"],
                        "chunk_id": row["source_chunk"],
                        "relevance": 1,
                        "evidence_span": None,
                        "annotation_source": "upstream_source_chunk_anchor",
                        "status": "source_anchor",
                        "independently_verified": False,
                    }
                )
            splits[split].append(row["id"])
    output.parent.mkdir(parents=True, exist_ok=True)
    # Build in a temporary directory, then publish the complete audited dataset.
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".import-") as temp:
        directory = Path(temp) / "dataset"
        directory.mkdir()
        for name, rows in [
            ("documents", documents),
            ("chunks", chunks),
            ("queries", queries),
            ("qrels", qrels),
            ("evidence_candidates", candidates),
        ]:
            write_jsonl(directory / f"{name}.jsonl", rows)
        write_json(
            directory / "split_manifest.json",
            {
                "schema_version": 1,
                "scope": "development_only",
                "synthetic": False,
                "evaluation_mode": mode,
                "qrels_scope": "pilot_oracle_only" if mode == "binary_pilot" else "research",
                "source_revision": config["revision"],
                "policy": (
                    "user-approved dev_v1 cleanup; eval retained; exclusions in cleaning ledger"
                    if cleaned_queries is not None
                    else "official train/eval preserved; eval renamed validation"
                ),
                "grouping": "source_page; paraphrase/version audit pending",
                "test": "sealed; not downloaded or opened",
                "splits": splits,
            },
        )
        write_json(
            directory / "corpus_manifest.json",
            {
                "created_at": timestamp(),
                "repository": config["repository"],
                "revision": config["revision"],
                "license": config["license"],
                "attribution": "The Kubernetes Authors; benchmark authors Palnikov and Gavrilova",
                "scope": "development_only",
                "raw_files": [
                    {
                        "path": spec["path"],
                        "source_url": (
                            f"https://huggingface.co/datasets/{config['repository']}/resolve/"
                            f"{config['revision']}/{spec['path']}"
                        ),
                        "revision": config["revision"],
                        "license": config["license"],
                        "bytes": (raw / spec["path"]).stat().st_size,
                        "sha256": file_hash(raw / spec["path"]),
                    }
                    for spec in config["files"]
                ],
                "chunking": "upstream preserved; not an implementation of draft 512/64 chunking",
                "document_offsets": "reconstruction only; original page offsets unavailable",
            },
        )
        report = validate_dataset(directory, mode=mode)
        write_json(directory / "validation_report.json", report)
        git = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
        )
        dirty = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, text=True, check=False
        )
        write_json(
            directory / "run_manifest.json",
            {
                "stage": 1,
                "created_at": timestamp(),
                "python": platform.python_version(),
                "git_revision": git.stdout.strip() if git.returncode == 0 else None,
                "git_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None,
                "source_revision": config["revision"],
                "seed": 42,
                "models": [],
                "config": config,
                "structural_validation_passed": report["structural_validation_passed"],
                "scientific_ready": False,
                "evaluation_mode": mode,
                "output_sha256": {
                    path.name: file_hash(path)
                    for path in sorted(directory.iterdir())
                    if path.is_file()
                },
            },
        )
        directory.rename(output)
    return report
