"""Reviewed model file plan and explicit-budget downloads, separate from inference."""

import tempfile
from pathlib import Path, PurePosixPath

from adaptive_rag.data.io import file_hash, read_json, timestamp, write_json
from adaptive_rag.data.source import _request, verify_file


def manifest(path: Path) -> dict:
    result = read_json(path)
    expected = {"BAAI/bge-m3", "BAAI/bge-reranker-v2-m3"}
    if {m["id"] for m in result["models"]} != expected:
        raise ValueError("Only the reviewed two-model BGE pool is supported")
    for model in result["models"]:
        if len(model["revision"]) != 40:
            raise ValueError("Model revision must be pinned")
        for spec in model["files"]:
            p = PurePosixPath(spec["path"])
            if p.is_absolute() or ".." in p.parts or spec["size"] < 1:
                raise ValueError("Invalid model file path or size")
            if p.suffix not in {".json", ".model", ".bin", ".safetensors"}:
                raise ValueError("Model executable code or arbitrary files are not allowed")
    if sum(f["size"] for m in result["models"] for f in m["files"]) != result["total_bytes"]:
        raise ValueError("Model download plan total differs from file sizes")
    return result


def model_plan(path: Path) -> dict:
    data = manifest(path)
    return {
        "models": [
            {
                "id": m["id"],
                "revision": m["revision"],
                "license": m["license"],
                "bytes": sum(f["size"] for f in m["files"]),
            }
            for m in data["models"]
        ],
        "total_model_file_bytes": data["total_bytes"],
        "approval_status": data["download_approval_status"],
        "runtime_dependencies": "optional models extra in uv.lock; not installed automatically",
        "embedding_index_float32_bytes": 7908 * 1024 * 4,
        "model_execution": "not performed by this command",
    }


def local_paths(data: dict, root: Path, needed_ids: set[str]) -> dict[str, Path]:
    result = {}
    for model in data["models"]:
        if model["id"] not in needed_ids:
            continue
        directory = root / model["directory"] / model["revision"]
        for spec in model["files"]:
            try:
                verify_file(directory / spec["path"], spec)
            except FileNotFoundError as exc:
                raise ValueError(
                    f"Pinned local weights unavailable: {model['id']}; see model-plan"
                ) from exc
        result[model["id"]] = directory
    if set(result) != needed_ids:
        raise ValueError("Requested model is absent from reviewed manifest")
    return result


def download_models(path: Path, root: Path, approved_bytes: int = 0) -> dict:
    data = manifest(path)
    if approved_bytes < data["total_bytes"]:
        raise ValueError(f"Model download needs explicit budget >= {data['total_bytes']} bytes")
    records = []
    for model in data["models"]:
        directory = root / model["directory"] / model["revision"]
        for spec in model["files"]:
            target = directory / spec["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://huggingface.co/{model['id']}/resolve/{model['revision']}/{spec['path']}"
            if target.exists():
                verify_file(target, spec)
            else:
                temporary = None
                try:
                    with tempfile.NamedTemporaryFile(
                        dir=target.parent, suffix=".part", delete=False
                    ) as out:
                        temporary = Path(out.name)
                        with _request(url) as response:
                            size = 0
                            while block := response.read(1024 * 1024):
                                size += len(block)
                                if size > spec["size"]:
                                    raise ValueError("Model download exceeded reviewed file size")
                                out.write(block)
                    verify_file(temporary, spec)
                    temporary.rename(target)
                finally:
                    if temporary is not None:
                        temporary.unlink(missing_ok=True)
            records.append(
                {
                    "model_id": model["id"],
                    "revision": model["revision"],
                    "file": spec["path"],
                    "bytes": spec["size"],
                    "sha256": file_hash(target),
                }
            )
    result = {"created_at": timestamp(), "total_bytes": data["total_bytes"], "files": records}
    write_json(root / "download_manifest.json", result)
    return result
