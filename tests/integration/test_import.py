"""Small authored upstream-shaped examples exercise the complete import path."""

import hashlib
from pathlib import Path

import pytest

from adaptive_rag.cli import main
from adaptive_rag.data.audit import audit_raw
from adaptive_rag.data.importer import import_k8s
from adaptive_rag.data.io import file_hash, read_jsonl, write_jsonl


def upstream(tmp_path: Path, duplicate: bool = False) -> tuple[Path, dict]:
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "LICENSE").write_text("Synthetic license fixture, not actual benchmark content.\n")
    write_jsonl(
        raw / "corpus.jsonl",
        [
            {
                "id": f"chunk-{i}",
                "page_id": f"page-{i}",
                "url": f"https://example.invalid/{i}",
                "text": f"Fixture page {i} has its own supporting text.",
                "chunk_index": 0,
                "section": "Fixture",
                "section_anchor": "Demo",
            }
            for i in range(2)
        ],
    )
    for i, split in enumerate(["train", "eval"]):
        write_jsonl(
            raw / f"qa_{split}.jsonl",
            [
                {
                    "id": f"query-{i}",
                    "question": "Same question?" if duplicate else f"Question {i}?",
                    "answer": f"Fixture page {i}",
                    "source_chunk": f"chunk-{i}",
                    "source_page": f"page-{i}",
                    "provenance": "authored_fixture",
                }
            ],
        )
    specs = [
        {"path": p.name, "size": p.stat().st_size, "sha256": file_hash(p)}
        for p in sorted(raw.iterdir())
    ]
    return raw, {
        "repository": "fixture",
        "revision": "0" * 40,
        "license": "fixture",
        "files": specs,
    }


def test_import_preserves_ids_and_anchors_without_inventing_qrels(tmp_path):
    raw, config = upstream(tmp_path)
    output = tmp_path / "processed"
    report = import_k8s(config, raw, output)
    assert report["structural_validation_passed"]
    assert report["counts"]["qrels"] == 0
    assert report["counts"]["evidence_candidates"] == 2
    assert report["scientific_ready"] is False
    assert read_jsonl(output / "chunks.jsonl")[0]["chunk_id"] == "chunk-0"
    assert read_jsonl(output / "queries.jsonl")[1]["split"] == "validation"
    assert all("relevance" not in r for r in read_jsonl(output / "evidence_candidates.jsonl"))
    with pytest.raises(ValueError, match="already exists"):
        import_k8s(config, raw, output)
    second = tmp_path / "second"
    repeated = import_k8s(config, raw, second)
    assert report["table_sha256"] == repeated["table_sha256"]


def test_import_records_cross_split_duplicates_without_silently_excluding_queries(tmp_path):
    raw, config = upstream(tmp_path, duplicate=True)
    audit = audit_raw(config, raw)
    assert not audit["source_integrity_passed"]
    assert len(audit["issues"]["cross_split_normalized_query_duplicates"]) == 1
    report = import_k8s(config, raw, tmp_path / "processed")
    assert not report["structural_validation_passed"]
    assert report["counts"]["queries"] == 2
    assert len(report["cross_split_duplicate_query_families"]) == 1


def test_invalid_anchor_fails_without_partial_dataset(tmp_path):
    raw, config = upstream(tmp_path)
    path = raw / "qa_eval.jsonl"
    rows = read_jsonl(path)
    rows[0]["source_chunk"] = "missing"
    write_jsonl(path, rows)
    for spec in config["files"]:
        if spec["path"] == path.name:
            spec.update(
                size=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest()
            )
    output = tmp_path / "processed"
    audit = audit_raw(config, raw)
    assert audit["issues"]["missing_source_chunks"][0]["query_id"] == "query-1"
    with pytest.raises(ValueError, match="Unmapped source anchor"):
        import_k8s(config, raw, output)
    assert not output.exists()


def test_cli_import_preserves_audit_and_stops_before_publishing_bad_source(tmp_path, monkeypatch):
    raw, config = upstream(tmp_path, duplicate=True)
    monkeypatch.setattr("adaptive_rag.cli.source_config", lambda _: config)
    output = tmp_path / "processed"
    audit = tmp_path / "audit.json"
    code = main(
        [
            "import-data",
            "--raw",
            str(raw),
            "--output",
            str(output),
            "--audit-report",
            str(audit),
        ]
    )
    assert code == 1
    assert audit.exists()
    assert not output.exists()


def test_raw_audit_never_opens_test_or_judge_files(tmp_path, monkeypatch):
    raw, config = upstream(tmp_path)
    for name in ["qa_test.jsonl", "judge_labels.jsonl"]:
        (raw / name).write_bytes(b"not JSON: must never be opened")
    original = read_jsonl
    opened = []

    def guarded_read(path):
        assert path.name in {"corpus.jsonl", "qa_train.jsonl", "qa_eval.jsonl"}
        opened.append(path.name)
        return original(path)

    monkeypatch.setattr("adaptive_rag.data.audit.read_jsonl", guarded_read)
    report = audit_raw(config, raw)
    assert report["source_integrity_passed"]
    assert set(opened) == {"corpus.jsonl", "qa_train.jsonl", "qa_eval.jsonl"}
