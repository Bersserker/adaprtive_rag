"""Content-addressed, atomic, checksum-verified BM25/dense index caches."""

import json
import platform
import tempfile
from collections.abc import Callable
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, text_hash, write_json
from adaptive_rag.retrieval.core import BM25, normalized


def dependencies() -> dict:
    result = {"python": platform.python_version()}
    for package in ("numpy", "torch", "transformers"):
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = None
    return result


def descriptor(chunks: list[dict], config: dict, device: str, dtype: str) -> dict:
    return {
        "schema_version": 1,
        "config": config,
        "device": device,
        "dtype": dtype,
        "dependencies": dependencies(),
        "chunk_hashes": [[c["chunk_id"], text_hash(c["text"])] for c in chunks],
        "implementation_sha256": {
            name: file_hash(Path(__file__).parent / name)
            for name in ("core.py", "cache.py", "adapters.py")
        },
    }


def cache_key(kind: str, description: dict) -> str:
    return text_hash(json.dumps({"kind": kind, "descriptor": description}, sort_keys=True))


def cached_index(
    root: Path, kind: str, description: dict, build: Callable
) -> tuple[object, bool, str]:
    key = cache_key(kind, description)
    destination = root / key
    payload_name = "index.json" if kind == "bm25" else "embeddings.npy"
    if destination.exists():
        metadata = read_json(destination / "manifest.json")
        payload = destination / payload_name
        if metadata.get("cache_key") != key or file_hash(payload) != metadata.get("payload_sha256"):
            raise ValueError(f"Index cache checksum/key mismatch: {destination}")
        if kind == "bm25":
            value = BM25.from_state(read_json(payload))
            if value.ids != [row[0] for row in description["chunk_hashes"]]:
                raise ValueError("BM25 cache IDs differ from corpus")
        else:
            value = np.load(payload, allow_pickle=False)
            if value.shape != (
                len(description["chunk_hashes"]),
                description["config"]["embedding"]["dimensions"],
            ):
                raise ValueError("Dense cache shape mismatch")
            normalized(
                value
            )  # Reject corrupt/non-finite/zero vectors even with matching file metadata.
        return value, True, key
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".index-") as temp:
        staged = Path(temp) / "index"
        staged.mkdir()
        value = build()
        payload = staged / payload_name
        if kind == "bm25":
            write_json(payload, value.state())
        else:
            value = normalized(value)
            expected = (
                len(description["chunk_hashes"]),
                description["config"]["embedding"]["dimensions"],
            )
            if value.shape != expected:
                raise ValueError("Corpus embedding dimension mismatch")
            np.save(payload, value, allow_pickle=False)
        write_json(
            staged / "manifest.json",
            {
                "cache_key": key,
                "descriptor": description,
                "payload_sha256": file_hash(payload),
            },
        )
        staged.rename(destination)
    return value, False, key
