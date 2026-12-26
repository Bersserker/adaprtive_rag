"""Meaningful guards against fabricated qrels, leakage and incorrect evidence mapping."""

import shutil
from pathlib import Path

import pytest

from adaptive_rag.cli import main
from adaptive_rag.data.io import read_json, read_jsonl, write_json, write_jsonl
from adaptive_rag.data.validate import validate_dataset

FIXTURE = Path(__file__).resolve().parents[2] / "data/fixtures/synthetic"


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    destination = tmp_path / "fixture"
    shutil.copytree(FIXTURE, destination)
    return destination


def edit_table(directory: Path, name: str, edit) -> None:
    path = directory / f"{name}.jsonl"
    rows = read_jsonl(path)
    edit(rows)
    write_jsonl(path, rows)


def test_synthetic_smoke_is_never_scientific_evidence(dataset):
    report = validate_dataset(dataset)
    assert report["structural_validation_passed"]
    assert report["counts"]["queries"] == 10
    assert report["counts"]["qrels"] == 20
    assert report["judged_queries"] == 10
    assert report["scientific_ready"] is False
    assert len(report["query_type_counts"]) == 5


@pytest.mark.parametrize("grade", [None, -1, 4, True, "3", 1.5])
def test_unknown_or_invalid_grade_is_not_a_judged_zero(dataset, grade):
    edit_table(dataset, "qrels", lambda rows: rows[0].update(relevance=grade))
    with pytest.raises(ValueError, match="integer relevance"):
        validate_dataset(dataset)


def test_empty_qrels_remain_unjudged(dataset):
    write_jsonl(dataset / "qrels.jsonl", [])
    report = validate_dataset(dataset)
    assert report["structural_validation_passed"]
    assert report["judged_queries"] == 0
    assert report["unjudged_queries"] == 10


@pytest.mark.parametrize(
    "change",
    [
        {"char_start": -1},
        {"char_end": 1},
        {"text_hash": "incorrect"},
        {"doc_id": "missing"},
    ],
)
def test_invalid_chunk_offsets_hash_or_mapping_fail(dataset, change):
    edit_table(dataset, "chunks", lambda rows: rows[0].update(change))
    with pytest.raises(ValueError):
        validate_dataset(dataset)


def test_document_level_qrels_are_not_expanded(dataset):
    edit_table(dataset, "qrels", lambda rows: rows[0].update(chunk_id="synthetic-doc-0"))
    with pytest.raises(ValueError, match="document qrels need mapping"):
        validate_dataset(dataset)


def test_duplicate_ids_fail(dataset):
    edit_table(dataset, "chunks", lambda rows: rows.append(rows[0].copy()))
    with pytest.raises(ValueError, match="duplicate chunk_id"):
        validate_dataset(dataset)


def test_unverified_source_anchor_cannot_be_a_grade(dataset):
    edit_table(dataset, "qrels", lambda rows: rows[0].update(status="unverified"))
    with pytest.raises(ValueError, match="Unverified anchors"):
        validate_dataset(dataset)


def test_evidence_span_must_match_text(dataset):
    edit_table(dataset, "qrels", lambda rows: rows[0]["evidence_span"].update(text="fabricated"))
    with pytest.raises(ValueError, match="Evidence offsets"):
        validate_dataset(dataset)


def test_source_group_leakage_fails(dataset):
    edit_table(
        dataset, "queries", lambda rows: rows[5].update(source_group=rows[0]["source_group"])
    )
    report = validate_dataset(dataset)
    assert not report["structural_validation_passed"]
    assert report["cross_split_source_groups"] == ["synthetic-doc-0"]


def test_normalized_query_duplicates_crossing_splits_fail(dataset):
    edit_table(
        dataset,
        "queries",
        lambda rows: rows[5].update(
            query_text="  " + rows[0]["query_text"].upper().replace(" ", "   ")
        ),
    )
    report = validate_dataset(dataset)
    assert not report["structural_validation_passed"]
    assert len(report["cross_split_duplicate_query_families"]) == 1


def test_test_split_rejected_before_any_table_is_opened(dataset, monkeypatch):
    manifest = read_json(dataset / "split_manifest.json")
    manifest["splits"]["test"] = []
    write_json(dataset / "split_manifest.json", manifest)

    def forbidden_read(*_args):
        raise AssertionError("Must not open any tables after sealed split is declared")

    monkeypatch.setattr("adaptive_rag.data.validate.read_jsonl", forbidden_read)
    with pytest.raises(ValueError, match="test remains sealed"):
        validate_dataset(dataset)


def test_fixture_grades_cannot_be_imported_as_real_judgments(dataset):
    manifest = read_json(dataset / "split_manifest.json")
    manifest["synthetic"] = False
    write_json(dataset / "split_manifest.json", manifest)
    with pytest.raises(ValueError, match="Synthetic judgments"):
        validate_dataset(dataset)


def test_cli_error_and_scientific_gate_are_nonzero(dataset, tmp_path):
    assert main(["validate-data", "--data", str(tmp_path / "missing")]) == 1
    assert main(["data-gate", "--data", str(dataset)]) == 2
    assert main(["smoke", "--data", str(dataset)]) == 0
