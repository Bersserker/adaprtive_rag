"""Approved dev_v1 cleanup, immutable lineage and source-anchor pilot import."""

import json
import platform
import tempfile
import unicodedata
from collections import defaultdict
from pathlib import Path

from adaptive_rag.data.importer import import_k8s
from adaptive_rag.data.io import (
    file_hash,
    read_json,
    read_jsonl,
    text_hash,
    timestamp,
    write_json,
    write_jsonl,
)
from adaptive_rag.data.pooling import write_annotation_table
from adaptive_rag.data.sampling import query_type_hint, select_pilot
from adaptive_rag.data.source import verify_raw
from adaptive_rag.data.validate import normalized_query, validate_dataset


def record_hash(row: dict) -> str:
    return text_hash(json.dumps(row, sort_keys=True, ensure_ascii=False))


def clean_records(
    corpus: list[dict],
    by_split: dict[str, list[dict]],
    review: dict,
) -> tuple[dict, list[dict], dict]:
    chunks = {row["id"]: row for row in corpus}
    if len(chunks) != len(corpus):
        raise ValueError("Duplicate chunk IDs; source must not be silently deduplicated")
    all_queries = {q["id"]: (split, q) for split, rows in by_split.items() for q in rows}
    if len(all_queries) != sum(map(len, by_split.values())):
        raise ValueError("Duplicate query IDs")
    exclusions, missing_checks = {}, []
    for query_id, (split, query) in sorted(all_queries.items()):
        if query["source_chunk"] in chunks:
            if chunks[query["source_chunk"]]["page_id"] != query["source_page"]:
                raise ValueError("Source page mismatch must be reviewed, not auto-corrected")
            continue
        page = [c for c in corpus if c["page_id"] == query["source_page"]]
        suffix = query["source_chunk"].removeprefix(query["source_page"] + "-")
        index = int(suffix) if suffix.isdigit() else None
        normalized = unicodedata.normalize("NFKC", query["source_chunk"]).strip()
        aliases = [
            c["id"] for c in corpus if unicodedata.normalize("NFKC", c["id"]).strip() == normalized
        ]
        index_matches = [c["id"] for c in page if c["chunk_index"] == index]
        if aliases or index_matches:
            raise ValueError("Potential same-revision ID mapping recovery requires explicit review")
        missing_checks.append(
            {
                "query_id": query_id,
                "split": split,
                "missing_chunk_id": query["source_chunk"],
                "source_page": query["source_page"],
                "exact_id_found": False,
                "normalized_id_matches": aliases,
                "same_page_same_index_matches": index_matches,
                "released_page_chunk_ids": [c["id"] for c in page],
                "released_page_chunk_indexes": [c["chunk_index"] for c in page],
                "recovered": False,
                "finding": "Anchor absent from complete pinned corpus; original bytes unavailable",
                "upstream_root_cause": "unknown QA/corpus inconsistency; not a proven ID alias",
            }
        )
        exclusions[query_id] = "missing_anchor_unrecoverable_in_pinned_corpus"

    duplicate_reviews = review.get("duplicate_reviews", [])
    reviewed_pairs = set()
    for decision in duplicate_reviews:
        train_id, eval_id = decision["train_id"], decision["eval_id"]
        pair = (train_id, eval_id)
        if pair in reviewed_pairs:
            raise ValueError("Duplicate review decision")
        reviewed_pairs.add(pair)
        train_split, train = all_queries[train_id]
        eval_split, evaluation = all_queries[eval_id]
        if train_split != "train" or eval_split != "validation":
            raise ValueError("Duplicate policy only removes train and keeps eval")
        if normalized_query(train["question"]) != normalized_query(evaluation["question"]):
            raise ValueError("Reviewed duplicate question changed")
        for label, row in [("train", train), ("eval", evaluation)]:
            if record_hash(row) != decision[f"{label}_record_sha256"]:
                raise ValueError("Duplicate review record fingerprint mismatch")
            if text_hash(chunks[row["source_chunk"]]["text"]) != decision[f"{label}_anchor_sha256"]:
                raise ValueError("Duplicate evidence fingerprint mismatch")
        if decision["decision"] != "confirmed_equivalent":
            raise ValueError("Conflicting duplicate annotations require separate review")
        exclusions[train_id] = "confirmed_cross_split_duplicate_keep_eval"
    by_text = defaultdict(list)
    for query_id, (split, q) in all_queries.items():
        if query_id not in exclusions or exclusions[query_id].startswith("confirmed_"):
            by_text[normalized_query(q["question"])].append((split, query_id))
    for family in by_text.values():
        if len({split for split, _ in family}) > 1:
            for split, train_id in family:
                if split == "train" and not any(
                    (train_id, eval_id) in reviewed_pairs
                    for eval_split, eval_id in family
                    if eval_split == "validation"
                ):
                    raise ValueError("Unreviewed cross-split duplicate family")

    cleaned = {
        split: [q for q in rows if q["id"] not in exclusions] for split, rows in by_split.items()
    }
    page_sets = [{q["source_page"] for q in cleaned[split]} for split in ("train", "validation")]
    text_sets = [
        {normalized_query(q["question"]) for q in cleaned[split]}
        for split in ("train", "validation")
    ]
    if page_sets[0] & page_sets[1] or text_sets[0] & text_sets[1]:
        raise ValueError("Cleanup did not remove development group/text overlap")
    ledger = [
        {
            "original_query_id": query_id,
            "final_query_id": None if query_id in exclusions else query_id,
            "original_split": "eval" if split == "validation" else split,
            "final_split": None if query_id in exclusions else split,
            "original_source_chunk": row["source_chunk"],
            "final_source_chunk": None if query_id in exclusions else row["source_chunk"],
            "original_record_sha256": record_hash(row),
            "retained_upstream_record_sha256": None if query_id in exclusions else record_hash(row),
            "action": "exclude" if query_id in exclusions else "retain",
            "reason": exclusions.get(query_id, "unchanged_upstream_id_and_content"),
        }
        for query_id, (split, row) in sorted(all_queries.items())
    ]
    details = {
        "before": {key: len(rows) for key, rows in by_split.items()},
        "after": {key: len(rows) for key, rows in cleaned.items()},
        "excluded_queries": len(exclusions),
        "missing_anchor_exclusions": sum(
            reason.startswith("missing_") for reason in exclusions.values()
        ),
        "recovered_chunks": 0,
        "removed_cross_split_duplicates": sum(
            reason.startswith("confirmed_") for reason in exclusions.values()
        ),
        "conflicting_duplicate_annotations": [],
        "missing_anchor_checks": missing_checks,
        "duplicate_reviews": duplicate_reviews,
        "excluded_records": [
            {"reason": exclusions[qid], "record": row, "record_sha256": record_hash(row)}
            for qid, (_, row) in sorted(all_queries.items())
            if qid in exclusions
        ],
    }
    return cleaned, ledger, details


def verify_prepared(config: dict, raw: Path, review: dict, pilot: dict, output: Path) -> dict:
    verify_raw(config, raw)
    manifest = read_json(output / "preparation_manifest.json")
    if manifest["source_revision"] != config["revision"]:
        raise ValueError("Prepared source revision differs")
    if manifest["review_sha256"] != record_hash(review) or manifest[
        "pilot_spec_sha256"
    ] != record_hash(pilot):
        raise ValueError("Prepared inputs differ; use a new version instead of overwriting")
    for name, digest in manifest["output_sha256"].items():
        if file_hash(output / name) != digest:
            raise ValueError(f"Prepared file checksum mismatch: {name}")
    for name, digest in manifest["raw_sha256"].items():
        if file_hash(raw / name) != digest:
            raise ValueError("Original raw file changed")
    report = validate_dataset(output, mode="binary_pilot")
    if not report["structural_validation_passed"]:
        raise ValueError("Prepared canonical audit failed")
    return {
        "status": "existing_immutable_import_verified",
        **read_json(output / "cleaning_summary.json"),
        "validation": report,
    }


def prepare_dev(config: dict, raw: Path, review: dict, pilot: dict, output: Path) -> dict:
    verify_raw(config, raw)
    if review["source_revision"] != config["revision"] or pilot["mode"] != "binary_pilot":
        raise ValueError("Only the approved pinned binary pilot may be prepared")
    if output.exists():
        return verify_prepared(config, raw, review, pilot, output)
    if pilot["sample_split"] != "train" or pilot["fixed_selection_split"] != "validation":
        raise ValueError("Pilot and fixed strategy selection must use independent dev splits")
    corpus = read_jsonl(raw / "corpus.jsonl")
    by_split = {
        key: read_jsonl(raw / filename)
        for key, filename in [("train", "qa_train.jsonl"), ("validation", "qa_eval.jsonl")]
    }
    cleaned, ledger, details = clean_records(corpus, by_split, review)
    raw_hashes = {spec["path"]: file_hash(raw / spec["path"]) for spec in config["files"]}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".prepare-dev-") as temporary:
        directory = Path(temporary) / "dataset"
        import_k8s(config, raw, directory, mode="binary_pilot", cleaned_queries=cleaned)
        queries = read_jsonl(directory / "queries.jsonl")
        for row in queries:
            row["query_type"] = query_type_hint(row["query_text"])
            row["query_type_source"] = "query_text_only_rules_v1_not_expert_annotation"
        write_jsonl(directory / "queries.jsonl", queries)
        chunks = {row["chunk_id"]: row for row in read_jsonl(directory / "chunks.jsonl")}
        selected, selection = select_pilot(
            [q for q in queries if q["split"] == "train"], pilot["sample_size"], pilot["seed"]
        )
        fixed_queries = [q for q in queries if q["split"] == "validation"]
        if {q["source_group"] for q in selected} & {q["source_group"] for q in fixed_queries}:
            raise ValueError("Pilot and fixed selection source groups overlap")
        all_qrels = read_jsonl(directory / "qrels.jsonl")
        pilot_ids = {q["query_id"] for q in selected}
        fixed_ids = {q["query_id"] for q in fixed_queries}
        write_jsonl(directory / "pilot/queries.jsonl", selected)
        write_jsonl(
            directory / "pilot/qrels.jsonl", [q for q in all_qrels if q["query_id"] in pilot_ids]
        )
        write_jsonl(directory / "pilot/fixed_selection_queries.jsonl", fixed_queries)
        write_jsonl(
            directory / "pilot/fixed_selection_qrels.jsonl",
            [q for q in all_qrels if q["query_id"] in fixed_ids],
        )
        selection.update(
            {
                "fixed_selection_split": "validation",
                "fixed_selection_query_ids": sorted(fixed_ids),
                "fixed_selection_source_groups_disjoint": True,
                "results_used_for_sampling": False,
            }
        )
        write_json(directory / "pilot/manifest.json", selection)
        write_json(directory / "pilot/protocol.json", pilot)
        origins = {(q["query_id"], q["source_chunk"]): ["source_chunk"] for q in selected}
        write_annotation_table(
            directory / "annotation/source_seed_candidates.csv",
            {q["query_id"]: q for q in selected},
            chunks,
            origins,
        )
        write_annotation_table(directory / "annotation/pooling_template.csv", {}, chunks, {})
        write_json(
            directory / "annotation/pooling_status.json",
            {
                "source_seed_rows": len(selected),
                "top5_pooling_executed": False,
                "reason": "Retrieval not run; template has no fabricated ranks",
                "llm_annotation_performed": False,
                "all_relevance_cells_blank": True,
            },
        )
        canonical_queries = {q["query_id"]: q for q in queries}
        for entry in ledger:
            final_id = entry["final_query_id"]
            entry["canonical_record_sha256"] = (
                record_hash(canonical_queries[final_id]) if final_id else None
            )
        write_jsonl(directory / "query_lineage.jsonl", ledger)
        write_jsonl(
            directory / "chunk_lineage.jsonl",
            [
                {
                    "original_chunk_id": c["id"],
                    "final_chunk_id": c["id"],
                    "text_sha256_before": text_hash(c["text"]),
                    "text_sha256_after": chunks[c["id"]]["text_hash"],
                    "action": "preserve_released_chunk",
                }
                for c in sorted(corpus, key=lambda c: c["id"])
            ],
        )
        write_jsonl(directory / "excluded_queries.jsonl", details.pop("excluded_records"))
        write_json(
            directory / "missing_anchor_investigation.json", details.pop("missing_anchor_checks")
        )
        write_json(directory / "duplicate_review.json", details.pop("duplicate_reviews"))
        write_jsonl(directory / "annotation_conflicts.jsonl", [])
        details.update(
            {
                "dataset_version": "dev_v1",
                "evaluation_mode": "binary_pilot",
                "binary_qrels": len(all_qrels),
                "pilot_size": len(selected),
                "fixed_selection_size": len(fixed_queries),
                "corpus_chunks_preserved": len(corpus),
                "raw_unchanged": True,
                "expert_relevance_annotation_performed": False,
            }
        )
        write_json(directory / "cleaning_summary.json", details)
        report = validate_dataset(directory, mode="binary_pilot")
        if not report["pilot_data_ready"]:
            raise ValueError("Prepared pilot did not pass strict canonical checks")
        write_json(directory / "validation_report.json", report)
        # Extend the import record with every final data/config file, before atomic publication.
        run = read_json(directory / "run_manifest.json")
        run.update(
            {
                "created_at": timestamp(),
                "python": platform.python_version(),
                "pilot_data_ready": True,
                "expert_annotation": False,
                "heavy_models_run": False,
                "raw_sha256": raw_hashes,
                "output_sha256": {
                    str(p.relative_to(directory)): file_hash(p)
                    for p in sorted(directory.rglob("*"))
                    if p.is_file() and p.name != "run_manifest.json"
                },
            }
        )
        write_json(directory / "run_manifest.json", run)
        write_json(
            directory / "preparation_manifest.json",
            {
                "dataset_version": "dev_v1",
                "created_at": timestamp(),
                "source_revision": config["revision"],
                "review_sha256": record_hash(review),
                "pilot_spec_sha256": record_hash(pilot),
                "raw_sha256": raw_hashes,
                "code_sha256": {
                    p.name: file_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))
                },
                "output_sha256": {
                    str(p.relative_to(directory)): file_hash(p)
                    for p in sorted(directory.rglob("*"))
                    if p.is_file()
                },
            },
        )
        verify_raw(config, raw)
        if raw_hashes != {spec["path"]: file_hash(raw / spec["path"]) for spec in config["files"]}:
            raise ValueError("Original files changed during preparation")
        directory.rename(output)
    return {"status": "new_immutable_import_created", **details, "validation": report}
