"""Download bounds, provenance validation and sealed-file exclusion."""

import hashlib
import io
import json
from pathlib import Path

import pytest

from adaptive_rag.data.io import read_json, write_json
from adaptive_rag.data.source import download, download_plan, source_config, verify_file

CONFIG = Path(__file__).resolve().parents[2] / "configs/data/k8s_docs.json"


@pytest.mark.parametrize("path", ["qa_test.jsonl", "judge_labels.jsonl", "../qa_eval.jsonl"])
def test_sealed_unknown_or_traversal_file_is_rejected(tmp_path, path):
    config = read_json(CONFIG)
    config["files"][-1]["path"] = path
    write_json(tmp_path / "bad.json", config)
    with pytest.raises(ValueError, match="allowlist"):
        source_config(tmp_path / "bad.json")


@pytest.mark.parametrize("revision", ["main", "latest", "", "0" * 39])
def test_mutable_revision_is_rejected(tmp_path, revision):
    config = read_json(CONFIG)
    config["revision"] = revision
    write_json(tmp_path / "bad.json", config)
    with pytest.raises(ValueError, match="immutable commit"):
        source_config(tmp_path / "bad.json")


def test_download_plan_is_small_and_dev_only():
    config = source_config(CONFIG)
    plan = download_plan(config)
    assert plan["total_bytes"] == 13_018_668
    assert plan["total_bytes"] < 20 * 1024 * 1024
    assert {f["path"] for f in plan["files"]} == {
        "LICENSE",
        "corpus.jsonl",
        "qa_train.jsonl",
        "qa_eval.jsonl",
    }


def test_digest_and_size_tampering_fail(tmp_path):
    file = tmp_path / "file"
    file.write_bytes(b"valid")
    spec = {"size": 5, "sha256": hashlib.sha256(b"valid").hexdigest()}
    verify_file(file, spec)
    file.write_bytes(b"wrong")
    with pytest.raises(ValueError, match="Digest mismatch"):
        verify_file(file, spec)
    file.write_bytes(b"too long")
    with pytest.raises(ValueError, match="size mismatch"):
        verify_file(file, spec)


def test_download_is_atomic_bounded_and_does_not_replace_corrupt_existing_file(
    tmp_path, monkeypatch
):
    spec = {"path": "LICENSE", "size": 5, "sha256": hashlib.sha256(b"valid").hexdigest()}
    config = {"repository": "fixture", "revision": "0" * 40, "license": "fixture", "files": [spec]}
    monkeypatch.setattr("adaptive_rag.data.source._request", lambda _: io.BytesIO(b"oversized"))
    with pytest.raises(ValueError, match="exceeded expected size"):
        download(config, tmp_path)
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr("adaptive_rag.data.source._request", lambda _: io.BytesIO(b"valid"))
    result = download(config, tmp_path)
    assert result["files"][0]["sha256"] == spec["sha256"]
    assert (
        json.loads((tmp_path / "download_manifest.json").read_text())["scope"] == "development_only"
    )
    (tmp_path / "LICENSE").write_bytes(b"wrong")
    with pytest.raises(ValueError, match="Digest mismatch"):
        download(config, tmp_path)
    assert (tmp_path / "LICENSE").read_bytes() == b"wrong"
