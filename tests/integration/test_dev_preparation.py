"""Approved cleanup, immutable publication and reproducible independent pilot selection."""

import copy

import pytest

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, write_jsonl
from adaptive_rag.data.prepare import clean_records, prepare_dev, record_hash, verify_prepared
from adaptive_rag.data.validate import validate_dataset


@pytest.fixture
def inputs(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "LICENSE").write_text("Synthetic license.\n")
    corpus = [
        {
            "id": f"{page}-0",
            "page_id": page,
            "chunk_index": 0,
            "url": f"https://example.invalid/{page}",
            "text": f"Authored fixture evidence for {page}.",
        }
        for page in ["train-a", "train-b", "train-c", "eval-a", "eval-b"]
    ]

    def query(qid, question, page, chunk=None):
        return {
            "id": qid,
            "question": question,
            "answer": "Authored fixture answer.",
            "source_page": page,
            "source_chunk": chunk or f"{page}-0",
        }

    rows = {
        "train": [
            query("t1", "What is alpha?", "train-a"),
            query("t2", "How can I enable beta?", "train-b"),
            query("t3", "What is a fixture?", "train-c"),
            query("tdup", "Same question?", "train-a"),
            query("missing", "Where is missing evidence?", "train-a", "train-a-9"),
        ],
        "validation": [
            query("edup", "Same question?", "eval-a"),
            query("e2", "Independent selection question?", "eval-b"),
        ],
    }
    write_jsonl(raw / "corpus.jsonl", corpus)
    write_jsonl(raw / "qa_train.jsonl", rows["train"])
    write_jsonl(raw / "qa_eval.jsonl", rows["validation"])
    config = {
        "repository": "fixture",
        "revision": "0" * 40,
        "license": "fixture",
        "files": [
            {"path": p.name, "size": p.stat().st_size, "sha256": file_hash(p)}
            for p in sorted(raw.iterdir())
        ],
    }
    review = {
        "source_revision": config["revision"],
        "duplicate_reviews": [
            {
                "train_id": "tdup",
                "eval_id": "edup",
                "decision": "confirmed_equivalent",
                "train_record_sha256": record_hash(rows["train"][3]),
                "eval_record_sha256": record_hash(rows["validation"][0]),
                "train_anchor_sha256": text_hash(corpus[0]["text"]),
                "eval_anchor_sha256": text_hash(corpus[3]["text"]),
            }
        ],
    }
    pilot = {
        "mode": "binary_pilot",
        "seed": 42,
        "sample_size": 2,
        "sample_split": "train",
        "fixed_selection_split": "validation",
    }
    return config, raw, review, pilot, corpus, rows


def test_cleanup_excludes_only_approved_records_and_keeps_eval(inputs):
    _, _, review, _, corpus, rows = inputs
    original = copy.deepcopy(rows)
    cleaned, ledger, stats = clean_records(corpus, rows, review)
    assert rows == original
    assert stats["before"] == {"train": 5, "validation": 2}
    assert stats["after"] == {"train": 3, "validation": 2}
    assert stats["missing_anchor_exclusions"] == 1
    assert stats["removed_cross_split_duplicates"] == 1
    assert stats["recovered_chunks"] == 0
    assert cleaned["validation"] == rows["validation"]
    assert {row["id"] for row in cleaned["train"]} == {"t1", "t2", "t3"}
    assert len(ledger) == 7
    assert sum(row["final_query_id"] is None for row in ledger) == 2


def test_conflicting_annotation_or_stale_review_cannot_be_auto_accepted(inputs):
    _, _, review, _, corpus, rows = inputs
    review["duplicate_reviews"][0]["decision"] = "conflict"
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        clean_records(corpus, rows, review)
    review["duplicate_reviews"][0]["decision"] = "confirmed_equivalent"
    rows["train"][3]["answer"] = "A changed and unreviewed answer."
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        clean_records(corpus, rows, review)


def test_new_duplicate_family_and_recoverable_id_mismatch_require_review(inputs):
    _, _, review, _, corpus, rows = inputs
    rows["train"][0]["question"] = rows["validation"][1]["question"]
    with pytest.raises(ValueError, match="Unreviewed cross-split"):
        clean_records(corpus, rows, review)
    rows["train"][0]["question"] = "What is alpha?"
    rows["train"][-1]["source_chunk"] = " train-a-0 "
    with pytest.raises(ValueError, match="ID mapping recovery"):
        clean_records(corpus, rows, review)


def test_immutable_import_binary_mode_and_lineage_are_reproducible(inputs, tmp_path):
    config, raw, review, pilot, _, _ = inputs
    before = {p.name: file_hash(p) for p in raw.iterdir()}
    output = tmp_path / "first"
    result = prepare_dev(config, raw, review, pilot, output)
    assert result["validation"]["pilot_data_ready"]
    assert not result["validation"]["scientific_ready"]
    assert result["binary_qrels"] == 5
    assert result["pilot_size"] == 2
    assert {p.name: file_hash(p) for p in raw.iterdir()} == before
    assert all(
        r["relevance"] == 1
        and r["status"] == "source_anchor"
        and r["independently_verified"] is False
        for r in read_jsonl(output / "qrels.jsonl")
    )
    with pytest.raises(ValueError, match="mode mismatch"):
        validate_dataset(output, mode="graded_research")
    assert validate_dataset(output, mode="binary_pilot")["judged_queries"] == 0
    lineage = read_jsonl(output / "query_lineage.jsonl")
    canonical = {r["query_id"]: r for r in read_jsonl(output / "queries.jsonl")}
    for row in lineage:
        if row["final_query_id"]:
            assert row["canonical_record_sha256"] == record_hash(canonical[row["final_query_id"]])
    second = tmp_path / "second"
    prepare_dev(config, raw, review, pilot, second)
    for path in output.rglob("*.jsonl"):
        relative = path.relative_to(output)
        assert path.read_bytes() == (second / relative).read_bytes(), relative
    assert read_json(output / "pilot/manifest.json") == read_json(second / "pilot/manifest.json")
    manifest_hash = file_hash(output / "preparation_manifest.json")
    assert (
        prepare_dev(config, raw, review, pilot, output)["status"]
        == "existing_immutable_import_verified"
    )
    assert file_hash(output / "preparation_manifest.json") == manifest_hash
    with (output / "queries.jsonl").open("a") as stream:
        stream.write("{}\n")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_prepared(config, raw, review, pilot, output)


@pytest.mark.parametrize(
    "change",
    [
        {"relevance": 3},
        {"relevance": 0},
        {"status": "verified"},
        {"independently_verified": True},
        {"chunk_id": "train-b-0"},
    ],
)
def test_binary_grade_scale_cannot_drift_to_graded_labels(inputs, tmp_path, change):
    config, raw, review, pilot, _, _ = inputs
    output = tmp_path / "dataset"
    prepare_dev(config, raw, review, pilot, output)
    rows = read_jsonl(output / "qrels.jsonl")
    rows[0].update(change)
    write_jsonl(output / "qrels.jsonl", rows)
    with pytest.raises(ValueError, match="declared unverified source anchor"):
        validate_dataset(output, mode="binary_pilot")
