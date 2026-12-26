"""Pinned, size-limited source verification and development-only downloads."""

import hashlib
import json
import re
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from adaptive_rag.data.io import file_hash, read_json, timestamp, write_json

ALLOWED_FILES = {"LICENSE", "corpus.jsonl", "qa_train.jsonl", "qa_eval.jsonl"}
REPOSITORY = "evgenypal/k8s-docs-rag-bench"
MAXIMUM_BYTES = 20 * 1024 * 1024


def source_config(path: Path) -> dict:
    config = read_json(path)
    if config.get("repository") != REPOSITORY:
        raise ValueError("Only the reviewed K8s source is supported")
    if not re.fullmatch(r"[0-9a-f]{40}", config.get("revision", "")):
        raise ValueError("Source revision must be an immutable commit SHA")
    if config.get("scope") != "development_only" or config.get("license") != "cc-by-4.0":
        raise ValueError("Expected development-only source and reviewed CC-BY-4.0 license")
    files = config.get("files", [])
    if len(files) != 4 or {f["path"] for f in files} != ALLOWED_FILES:
        raise ValueError("Source allowlist must contain exactly LICENSE, corpus, train and eval")
    for spec in files:
        if type(spec.get("size")) is not int or not 0 < spec["size"] <= MAXIMUM_BYTES:
            raise ValueError("Invalid source file size")
        key, length = ("sha256", 64) if "sha256" in spec else ("git_blob_sha1", 40)
        if not re.fullmatch(rf"[0-9a-f]{{{length}}}", spec.get(key, "")):
            raise ValueError("Each file needs a reviewed source digest")
    budget = config.get("maximum_download_bytes")
    if type(budget) is not int or not 0 < budget <= MAXIMUM_BYTES:
        raise ValueError("Download budget must be positive and at most 20 MiB")
    if sum(f["size"] for f in files) > budget:
        raise ValueError("Source files exceed the approved small-data budget")
    return config


def download_plan(config: dict) -> dict:
    return {
        "repository": config["repository"],
        "revision": config["revision"],
        "license": config["license"],
        "scope": config["scope"],
        "total_bytes": sum(f["size"] for f in config["files"]),
        "files": config["files"],
        "excluded": ["qa_test.jsonl", "judge_labels.jsonl", "all model weights"],
    }


def _request(url: str):
    return urlopen(Request(url, headers={"User-Agent": "adaptive-rag-stage1/0.1"}), timeout=45)


def verify_remote(config: dict) -> dict:
    """Fetch repository metadata only; never dataset preview rows or test content."""
    base = f"https://huggingface.co/api/datasets/{config['repository']}"
    with _request(f"{base}/revision/{config['revision']}") as response:
        info = json.loads(response.read(1024 * 1024 + 1))
    if info.get("sha") != config["revision"]:
        raise ValueError("Repository revision mismatch")
    if info.get("cardData", {}).get("license") != config["license"]:
        raise ValueError("License metadata mismatch")
    with _request(f"{base}/tree/{config['revision']}") as response:
        tree = json.loads(response.read(1024 * 1024 + 1))
    by_name = {f["path"]: f for f in tree}
    for spec in config["files"]:
        actual = by_name.get(spec["path"], {})
        if actual.get("size") != spec["size"]:
            raise ValueError(f"Remote size mismatch: {spec['path']}")
        digest = actual.get("lfs", {}).get("oid") if "sha256" in spec else actual.get("oid")
        if digest != spec.get("sha256", spec.get("git_blob_sha1")):
            raise ValueError(f"Remote digest mismatch: {spec['path']}")
    return {
        "verified_at": timestamp(),
        "metadata_url": f"{base}/revision/{config['revision']}",
        "tree_url": f"{base}/tree/{config['revision']}",
        "repository": info["id"],
        "revision": info["sha"],
        "license": config["license"],
        "files": tree,
        "content_accessed": "repository metadata only; no dataset rows",
    }


def verify_file(path: Path, spec: dict) -> None:
    if path.is_symlink() or path.stat().st_size != spec["size"]:
        raise ValueError(f"File type or size mismatch: {path.name}")
    if "sha256" in spec:
        digest = file_hash(path)
        expected = spec["sha256"]
    else:
        content = path.read_bytes()
        digest = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        expected = spec["git_blob_sha1"]
    if digest != expected:
        raise ValueError(f"Digest mismatch: {path.name}")


def verify_raw(config: dict, directory: Path) -> None:
    if directory.is_symlink():
        raise ValueError("Raw directory may not be a symlink")
    for spec in config["files"]:
        verify_file(directory / spec["path"], spec)


def download(config: dict, directory: Path) -> dict:
    """Download allowlisted files atomically, verify before exposing them, reuse verified files."""
    if directory.is_symlink():
        raise ValueError("Download directory may not be a symlink")
    directory.mkdir(parents=True, exist_ok=True)
    entries = []
    for spec in config["files"]:
        path = directory / spec["path"]
        url = (
            f"https://huggingface.co/datasets/{config['repository']}/resolve/"
            f"{config['revision']}/{spec['path']}"
        )
        if path.exists():
            verify_file(path, spec)  # Fail on corrupt files; never overwrite silently.
        else:
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    dir=directory, suffix=".part", delete=False
                ) as out:
                    temporary = Path(out.name)
                    with _request(url) as response:
                        size = 0
                        while block := response.read(64 * 1024):
                            size += len(block)
                            if size > spec["size"]:
                                raise ValueError(f"Download exceeded expected size: {path.name}")
                            out.write(block)
                verify_file(temporary, spec)
                temporary.rename(path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        entries.append({**spec, "url": url, "sha256": file_hash(path)})
    manifest = {
        "created_at": timestamp(),
        "repository": config["repository"],
        "revision": config["revision"],
        "license": config["license"],
        "scope": "development_only",
        "files": entries,
    }
    write_json(directory / "download_manifest.json", manifest)
    return manifest
