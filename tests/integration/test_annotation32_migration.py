import json
import shutil
import zipfile
from pathlib import Path

import pytest

from adaptive_rag.annotation32.migration import export_bundle, import_bundle, verify_source
from adaptive_rag.data.io import file_hash


def test_real_bundle_roundtrip_preserves_bytes_and_refuses_conflicts(tmp_path):
    root = Path.cwd()
    if not (root / "artifacts/annotation/stage31").exists():
        pytest.skip("Original development artifacts absent")
    archive = tmp_path / "bundle.zip"
    info = export_bundle(root, archive)
    clone = tmp_path / "clone"
    clone.mkdir()
    for name in ("docs", "configs", "src", "requirements", "scripts", "tests"):
        shutil.copytree(root / name, clone / name)
    for name in ("uv.lock", "AGENTS.md", "README.md", "Makefile", ".gitignore"):
        shutil.copyfile(root / name, clone / name)
    result = import_bundle(archive, clone, info["archive_sha256"])
    assert result["status"] == "imported"
    assert verify_source(clone)["stage31_pairs"] == 2027
    with zipfile.ZipFile(archive) as z:
        expected = json.loads(z.read("BUNDLE_MANIFEST.json"))["files"]
    assert all(file_hash(clone / name) == meta["sha256"] for name, meta in expected.items())
    assert not (clone / ".env").exists()
    assert not (clone / "artifacts/models").exists()
    assert import_bundle(archive, clone, info["archive_sha256"], True)["status"] == "verified"
    target = clone / "artifacts/annotation/stage31/reviewer/calibration.jsonl"
    target.write_bytes(b"changed\n")
    with pytest.raises(ValueError, match="conflict"):
        import_bundle(archive, clone, info["archive_sha256"])
    with pytest.raises(ValueError, match="SHA-256"):
        import_bundle(archive, clone, "bad")


def test_import_rejects_traversal_before_writes(tmp_path):
    archive = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("BUNDLE_MANIFEST.json", json.dumps({"files": {"../evil": {}}, "provenance": {}}))
        z.writestr("../evil", "bad")
    with pytest.raises(ValueError, match="unsafe"):
        import_bundle(archive, tmp_path / "clone", file_hash(archive))
    assert not (tmp_path / "evil").exists()
