"""Portable paths, byte-stable outputs and blind task contracts."""

import json
from pathlib import Path

from adaptive_rag.data.io import file_hash, read_json, read_jsonl

PACKAGE = Path("artifacts/annotation/stage31")
WORK = Path("artifacts/annotation/stage32")
GUIDELINES = Path("docs/data/ANNOTATION_GUIDELINES.md")
ALLOWED = {
    "item_id",
    "query_id",
    "chunk_id",
    "query_text",
    "chunk_text",
    "section_path",
    "document_revision",
    "preceding_context",
    "following_context",
}


def save_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    )


def load_items(subset: str = "calibration", package: Path = PACKAGE) -> tuple[Path, list[dict]]:
    if subset not in ("calibration", "audit"):
        raise ValueError("Production annotation is not authorized by stage 3.2")
    path = package / f"reviewer/{subset}.jsonl"
    manifest = read_json(package / "manifest.json")
    if file_hash(path) != manifest["files_sha256"][f"reviewer/{subset}.jsonl"]:
        raise ValueError("Task bytes changed")
    rows = read_jsonl(path)
    if any(set(r) != ALLOWED for r in rows) or len({r["item_id"] for r in rows}) != len(rows):
        raise ValueError("Blind task contract violation")
    return path, rows


def progress(items: list[dict], saved: dict) -> dict:
    by_query = {}
    for r in items:
        group = by_query.setdefault(r["query_id"], {"total": 0, "done": 0})
        group["total"] += 1
        group["done"] += int(r["item_id"] in saved)
    return {
        "pairs_total": len(items),
        "pairs_done": sum(g["done"] for g in by_query.values()),
        "queries_total": len(by_query),
        "queries_done": sum(g["done"] == g["total"] for g in by_query.values()),
        "by_query": by_query,
    }


def initialize(package: Path = PACKAGE, work: Path = WORK) -> dict:
    manifest = read_json(package / "manifest.json")
    result = {}
    # Audit/production metadata and hashes only; no annotation use of their text.
    for subset in ("calibration", "audit", "production"):
        entry = {
            "subset": subset,
            "items": (package / f"reviewer/{subset}.jsonl").as_posix(),
            "items_sha256": manifest["files_sha256"][f"reviewer/{subset}.jsonl"],
            "pairs": manifest["subset_pairs"][subset],
            "queries": manifest["subset_queries"][subset],
            "status": "open" if subset == "calibration" else "locked",
            "guidelines_sha256": file_hash(GUIDELINES),
            "guidelines_version": "3.1-v1",
        }
        path = work / f"{subset}_manifest.json"
        if path.exists() and read_json(path) != entry:
            raise ValueError("Existing stage-3.2 task manifest mismatch")
        if not path.exists():
            save_json(path, entry)
        result[subset] = entry
    load_items("calibration", package)
    return result
