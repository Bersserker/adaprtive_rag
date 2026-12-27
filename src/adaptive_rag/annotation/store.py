"""Durable, revisioned judgments with exact evidence and optimistic concurrency."""

import json
import re
import sqlite3
from pathlib import Path

from adaptive_rag.data.io import text_hash, timestamp

KINDS = {"human", "llm", "adjudicated"}


def item_hash(item: dict) -> str:
    return text_hash(json.dumps(item, sort_keys=True, ensure_ascii=False))


def validate_judgment(item: dict, judgment: dict) -> dict:
    rel = judgment.get("relevance")
    if type(rel) is not int or rel not in range(4):
        raise ValueError("relevance must be an integer 0–3")
    evidence = judgment.get("evidence")
    if not isinstance(evidence, str) or not evidence.strip() or evidence not in item["chunk_text"]:
        raise ValueError("Evidence must be a nonempty exact quote from the target chunk")
    rationale = judgment.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("A textual rationale is required for every grade")
    if type(judgment.get("disputed")) is not bool:
        raise ValueError("disputed must be boolean")
    start = item["chunk_text"].index(evidence)
    return {**judgment, "evidence_char_start": start, "evidence_char_end": start + len(evidence)}


class Store:
    def __init__(self, root: Path, kind: str, dataset_hash: str):
        if kind not in KINDS:
            raise ValueError("Invalid judgment source")
        self.kind, self.dataset_hash = kind, dataset_hash
        folder = root / kind
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "judgments.sqlite3"
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS judgments (
                dataset TEXT, reviewer TEXT, item TEXT, revision INTEGER, payload TEXT,
                PRIMARY KEY(dataset, reviewer, item, revision))""")

    def connect(self):
        return sqlite3.connect(self.path, timeout=30)

    def latest(self, reviewer: str) -> dict:
        with self.connect() as db:
            rows = db.execute(
                "SELECT item,payload FROM judgments WHERE dataset=? AND reviewer=? "
                "ORDER BY revision",
                (self.dataset_hash, reviewer),
            ).fetchall()
        return {item: json.loads(payload) for item, payload in rows}

    def save(self, reviewer: str, item: dict, judgment: dict, expected_revision: int = 0) -> dict:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", reviewer):
            raise ValueError("reviewer_id: use 1–64 letters, digits, underscore or hyphen")
        validated = validate_judgment(item, judgment)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = (
                db.execute(
                    "SELECT MAX(revision) FROM judgments WHERE dataset=? AND reviewer=? AND item=?",
                    (self.dataset_hash, reviewer, item["item_id"]),
                ).fetchone()[0]
                or 0
            )
            if current != expected_revision:
                raise ValueError("Stale edit: another session saved this record; reload")
            payload = {
                **validated,
                "item_id": item["item_id"],
                "reviewer_id": reviewer,
                "query_id": item["query_id"],
                "chunk_id": item["chunk_id"],
                "dataset_sha256": self.dataset_hash,
                "item_sha256": item_hash(item),
                "judgment_source": self.kind,
                "revision": current + 1,
                "saved_at": timestamp(),
                "guidelines_version": "3.1-v1",
            }
            db.execute(
                "INSERT INTO judgments VALUES (?,?,?,?,?)",
                (
                    self.dataset_hash,
                    reviewer,
                    item["item_id"],
                    current + 1,
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
        return payload

    def export(self, reviewer: str) -> str:
        return "".join(
            json.dumps(r, ensure_ascii=False) + "\n"
            for _, r in sorted(self.latest(reviewer).items())
        )
