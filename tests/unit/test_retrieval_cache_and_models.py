"""Cache invalidation and explicit no-network model download guards."""

from pathlib import Path

import numpy as np
import pytest

from adaptive_rag.data.io import read_json
from adaptive_rag.retrieval.cache import cache_key, cached_index, descriptor
from adaptive_rag.retrieval.core import BM25
from adaptive_rag.retrieval.models import download_models, local_paths, manifest

ROOT = Path(__file__).resolve().parents[2]


def test_index_reuse_and_model_revision_dtype_corpus_invalidation(tmp_path):
    chunks = [{"chunk_id": "a", "text": "alpha"}]
    config = {"embedding": {"revision": "one", "dimensions": 2}}
    description = descriptor(chunks, config, "cpu", "float32")
    calls = []

    def build():
        calls.append(1)
        return BM25(chunks)

    first, reused, key = cached_index(tmp_path, "bm25", description, build)
    assert not reused
    second, reused, _ = cached_index(tmp_path, "bm25", description, build)
    assert reused and len(calls) == 1
    assert first.search("alpha", 1) == second.search("alpha", 1)
    for changed in [
        descriptor(chunks, {"embedding": {"revision": "two", "dimensions": 2}}, "cpu", "float32"),
        descriptor(chunks, config, "cpu", "float16"),
        descriptor([{"chunk_id": "a", "text": "beta"}], config, "cpu", "float32"),
    ]:
        assert cache_key("bm25", changed) != key
    (tmp_path / key / "index.json").write_text("{}")
    with pytest.raises(ValueError, match="checksum"):
        cached_index(tmp_path, "bm25", description, build)
    assert len(calls) == 1


def test_dense_cache_reuses_without_reembedding_and_checks_dimensions(tmp_path):
    chunks = [{"chunk_id": "a", "text": "alpha"}]
    description = descriptor(chunks, {"embedding": {"dimensions": 2}}, "cpu", "float32")
    matrix, _, _ = cached_index(tmp_path, "dense", description, lambda: [[3, 4]])
    assert matrix[0].tolist() == pytest.approx([0.6, 0.8])

    def forbidden():
        raise AssertionError("Cached corpus must not be reembedded")

    matrix, reused, _ = cached_index(tmp_path, "dense", description, forbidden)
    assert reused and np.isfinite(matrix).all()
    with pytest.raises(ValueError, match="dimension"):
        cached_index(tmp_path / "wrong", "dense", description, lambda: [[1, 0, 0]])


def test_unapproved_models_never_request_network_or_create_files(tmp_path, monkeypatch):
    path = ROOT / "configs/retrieval/models.json"
    original_manifest = read_json(path)

    def forbidden(*args):
        raise AssertionError("No download is authorized")

    monkeypatch.setattr("adaptive_rag.retrieval.models._request", forbidden)
    with pytest.raises(ValueError, match="explicit budget"):
        download_models(path, tmp_path / "models", 0)
    assert not (tmp_path / "models").exists()
    data = manifest(path)
    assert data["total_bytes"] == 4586557909
    with pytest.raises(ValueError, match="unavailable"):
        local_paths(data, tmp_path, {"BAAI/bge-m3"})
    # A recorded user approval never replaces the explicit per-command byte budget.
    assert read_json(path) == original_manifest
