"""Allowlisted artifact bundle, portable hashes and conflict-safe import."""

import hashlib
import json
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from adaptive_rag.annotation32.common import save_json
from adaptive_rag.data.io import file_hash, read_json

RUN = "artifacts/runs/stage3/stage3-1798322390567674881-a0862018"
RAW_NAMES = {"LICENSE", "corpus.jsonl", "qa_train.jsonl", "qa_eval.jsonl"}
PREFIXES = (
    "data/processed/dev_v1/",
    RUN + "/",
    "artifacts/annotation/stage31/",
    "artifacts/annotation/stage32/",
)


def allowed(name: str) -> bool:
    path = PurePosixPath(name)
    if path.as_posix() != name:
        return False
    if (
        path.is_absolute()
        or ".." in path.parts
        or "\\" in name
        or ":" in name
        or any(
            part.rstrip(" .") != part
            or part.lower().split(".")[0]
            in {
                "con",
                "prn",
                "aux",
                "nul",
                *(f"com{i}" for i in range(1, 10)),
                *(f"lpt{i}" for i in range(1, 10)),
            }
            for part in path.parts
        )
    ):
        return False
    if any(
        part.startswith(".env") or part in {"__pycache__", ".cache", "models", ".git"}
        for part in path.parts
    ):
        return False
    if path.suffix.lower() in {
        ".log",
        ".part",
        ".tmp",
        ".pyc",
        ".gguf",
        ".bin",
        ".safetensors",
        ".key",
        ".pem",
    }:
        return False
    if name.startswith("data/raw/k8s_docs/"):
        return path.name in RAW_NAMES and len(path.parts) == 4
    return name.startswith(PREFIXES) and not name.endswith(("-wal", "-shm", "-journal"))


def verify_source(root: Path) -> dict:
    plan_path = root / "docs/oracle/STAGE3_PLAN.json"
    run = root / RUN
    manifest = read_json(run / "run_manifest.json")
    if file_hash(plan_path) != manifest["plan_sha256"]:
        raise ValueError("Registered stage-3 plan mismatch")
    plan = read_json(plan_path)
    for name, digest in plan["sha256"].items():
        if file_hash(root / name) != digest:
            raise ValueError(f"Registered stage-3 file changed: {name}")
    for name, digest in manifest["output_sha256"].items():
        if file_hash(run / name) != digest:
            raise ValueError(f"Original run output changed: {name}")
    preparation = read_json(root / "data/processed/dev_v1/preparation_manifest.json")
    for name, digest in preparation["raw_sha256"].items():
        if file_hash(root / "data/raw/k8s_docs" / name) != digest:
            raise ValueError(f"Original raw file changed: {name}")
    for name, digest in preparation["output_sha256"].items():
        if file_hash(root / "data/processed/dev_v1" / name) != digest:
            raise ValueError(f"Original prepared file changed: {name}")
    package = root / "artifacts/annotation/stage31"
    for name, digest in read_json(package / "manifest.json")["files_sha256"].items():
        if file_hash(package / name) != digest:
            raise ValueError(f"Original annotation task changed: {name}")
    curation = read_json(root / "docs/oracle/CURATION_MANIFEST.json")
    for name, digest in curation["outputs_sha256"].items():
        if file_hash(root / "docs/oracle" / name) != digest:
            raise ValueError(f"Original curated stage-3 result changed: {name}")
    previous = read_json(root / "docs/annotation/STAGE31_MANIFEST.json")
    snap = root / "artifacts/annotation/stage32/prior_stage31"
    for name, digest in previous["files_sha256"].items():
        # Living entrypoints (AGENTS/progress) may evolve; retain their exact prior bytes.
        mismatch = not (root / name).is_file() or file_hash(root / name) != digest
        if mismatch and name not in {"AGENTS.md", "docs/PROGRESS.md", "Makefile"}:
            raise ValueError(f"Original stage-3.1 result or code changed: {name}")
        if mismatch and (not (snap / name).is_file() or file_hash(snap / name) != digest):
            raise ValueError(f"Stage-3.1 file neither unchanged nor preserved: {name}")
    return {
        "stage3_plan_sha256": file_hash(plan_path),
        "stage31_manifest_sha256": file_hash(root / "docs/annotation/STAGE31_MANIFEST.json"),
        "source_revision": preparation["source_revision"],
        "raw_files": 4,
        "prepared_outputs": len(preparation["output_sha256"]),
        "stage3_outputs": len(manifest["output_sha256"]),
        "stage31_pairs": 2027,
    }


def export_bundle(root: Path, output: Path) -> dict:
    root = root.resolve()
    if output.exists():
        raise ValueError("Refusing to overwrite an existing artifact archive")
    provenance = verify_source(root)
    files = []
    for directory in (
        "data/raw/k8s_docs",
        "data/processed/dev_v1",
        RUN,
        "artifacts/annotation/stage31",
        "artifacts/annotation/stage32",
    ):
        for p in (root / directory).rglob("*"):
            if p.is_file():
                name = p.relative_to(root).as_posix()
                if p.is_symlink():
                    raise ValueError("Symlinks are not supported in migration artifacts")
                if allowed(name):
                    files.append((name, p))
    output.parent.mkdir(parents=True, exist_ok=True)
    entries = {}
    with tempfile.TemporaryDirectory() as temporary:
        temp = Path(temporary)
        archive = temp / "bundle.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for i, (name, p) in enumerate(sorted(files)):
                source = p
                if p.suffix == ".sqlite3":
                    source = temp / f"database-{i}.sqlite3"
                    # Snapshot active databases consistently, without copying WAL sidecars.
                    src = sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True)
                    dest = sqlite3.connect(source)
                    try:
                        src.backup(dest)
                    finally:
                        dest.close()
                        src.close()
                entries[name] = {"sha256": file_hash(source), "bytes": source.stat().st_size}
                z.write(source, name)
            manifest = {
                "schema_version": 1,
                "provenance": provenance,
                "files": entries,
                "excludes": ["environments", "caches", "model weights", "secrets", "test split"],
                "sqlite": "consistent backup snapshots; preserve human/llm paths separately",
            }
            z.writestr(
                "BUNDLE_MANIFEST.json",
                json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
            )
        shutil.copyfile(archive, output)
    result = {
        "archive": output.as_posix(),
        "archive_sha256": file_hash(output),
        "archive_bytes": output.stat().st_size,
        "uncompressed_bytes": sum(v["bytes"] for v in entries.values()),
        "files": len(entries),
        "provenance": provenance,
    }
    save_json(output.with_suffix(".manifest.json"), {**result, "bundle": manifest})
    return result


def import_bundle(archive: Path, root: Path, expected_sha256: str, verify_only=False) -> dict:
    if not expected_sha256 or file_hash(archive) != expected_sha256:
        raise ValueError("Archive SHA-256 mismatch; use the sender's digest")
    root = root.resolve()
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len({n.casefold() for n in names}) != len(names) or "BUNDLE_MANIFEST.json" not in names:
            raise ValueError("Invalid/duplicate archive entries")
        if sum(i.file_size for i in z.infolist()) > 512 * 1024 * 1024:
            raise ValueError("Archive exceeds the reviewed 512MiB uncompressed bound")
        manifest = json.loads(z.read("BUNDLE_MANIFEST.json").decode("utf-8"))
        expected = manifest["files"]
        if set(names) != {"BUNDLE_MANIFEST.json", *expected} or any(
            not allowed(n) for n in expected
        ):
            raise ValueError("Unexpected or unsafe archive member")
        provenance = manifest["provenance"]
        for name, key in (
            ("docs/oracle/STAGE3_PLAN.json", "stage3_plan_sha256"),
            ("docs/annotation/STAGE31_MANIFEST.json", "stage31_manifest_sha256"),
        ):
            if file_hash(root / name) != provenance[key]:
                raise ValueError("Clone and artifact bundle belong to different experiments")
        with tempfile.TemporaryDirectory() as temporary:
            staged = Path(temporary)
            for name, metadata in expected.items():
                content = z.read(name)
                if (
                    len(content) != metadata["bytes"]
                    or hashlib.sha256(content).hexdigest() != metadata["sha256"]
                ):
                    raise ValueError(f"Corrupt archive member: {name}")
                destination = root / name
                if not destination.resolve().is_relative_to(root):
                    raise ValueError("Destination symlink escapes repository")
                if destination.exists() and file_hash(destination) != metadata["sha256"]:
                    raise ValueError(f"Existing artifact conflict; no files imported: {name}")
                temp_file = staged / name
                temp_file.parent.mkdir(parents=True, exist_ok=True)
                temp_file.write_bytes(content)
            # Validate the staged experiment before any destination mutation.
            # Code/docs come from the matching Git clone, data from the staging tree.
            for name in ("docs", "configs", "src", "uv.lock"):
                source = root / name
                if source.is_dir():
                    shutil.copytree(source, staged / name, dirs_exist_ok=True)
                elif source.is_file():
                    shutil.copyfile(source, staged / name)
            prior = read_json(root / "docs/annotation/STAGE31_MANIFEST.json")
            for name in prior["files_sha256"]:
                source = root / name
                if source.is_file():
                    target = staged / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
            verify_source(staged)
            if not verify_only:
                for name in expected:
                    destination = root / name
                    if not destination.exists():
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(staged / name, destination)
    return {
        "status": "verified" if verify_only else "imported",
        "files": len(expected),
        "archive_sha256": expected_sha256,
        "existing_files_overwritten": 0,
    }
