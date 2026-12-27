import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from adaptive_rag.annotation.store import Store, validate_judgment
from adaptive_rag.annotation32.api import ApiError
from adaptive_rag.annotation32.calibration import PINNED, REVIEWER, run
from adaptive_rag.annotation32.common import load_items
from adaptive_rag.annotation32.config import Config
from adaptive_rag.data.io import file_hash, read_json, read_jsonl


@pytest.fixture
def config():
    if not PINNED.exists():
        pytest.skip("Approved extended run absent")
    return Config(
        mode="lan",
        base_url="http://192.168.1.85:1234/v1",
        allowed_host="192.168.1.85",
        allowed_port=1234,
        model="google/gemma-4-e4b",
    )


class Socket:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def connector(*args, **kwargs):
    return Socket()


class Server:
    def __init__(self, fail_item=False, interrupt=None, systemic=False):
        self.posts = []
        self.counts = Counter()
        self.fail_item = fail_item
        self.interrupt = interrupt
        self.systemic = systemic

    def __call__(self, c, route, payload):
        if route == "models":
            return {"data": [{"id": c.model}]}
        item = json.loads(payload["messages"][1]["content"])
        self.posts.append(payload)
        self.counts[item["item_id"]] += 1
        if self.interrupt and len(self.posts) == self.interrupt:
            raise KeyboardInterrupt("Synthetic interruption")
        if self.systemic:
            raise ApiError(code="connection_refused")
        bad = self.fail_item and item["item_id"] == load_items()[1][0]["item_id"]
        j = {
            "relevance": 0,
            "evidence": "not_a_real_evidence_substring" if bad else item["chunk_text"][:30],
            "rationale": "Synthetic technical fixture only",
            "disputed": False,
        }
        return {
            "model": c.model,
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(j)}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }


def test_fresh_all252_export_null_rejections_and_no_smoke_reuse(config, tmp_path, capsys):
    server = Server(fail_item=True)
    root = tmp_path / "calibration"
    result = run(config, root=root, transport=server, connector=connector, sleep=lambda _: None)
    assert result["status"] == "completed"
    assert result["summary"]["attempted_pairs"] == 252
    assert result["summary"]["accepted_pairs"] == 251
    assert result["summary"]["requires_human_review"] == 1
    assert len(server.counts) == 252 and len(server.posts) == 255
    folder = Path(result["run_directory"])
    exports = read_jsonl(folder / "exports/llm-calibration.jsonl")
    rejected = read_jsonl(folder / "exports/requires_human_review.jsonl")
    assert len(exports) == 251 and len(rejected) == 1
    assert rejected[0]["relevance"] is None
    assert len(rejected[0]["attempts"]) == 4
    items = {r["item_id"]: r for r in load_items()[1]}
    for r in exports:
        assert r["judgment_source"] == "llm" and r["reviewer_id"] == REVIEWER
        assert r["prompt_version"] == "annotation_v2" and r["run_id"] == result["run_id"]
        validate_judgment(items[r["item_id"]], r)
    assert not list(root.rglob("human"))
    output = capsys.readouterr().out
    assert "item-" not in output and "evidence" not in output and "rationale" not in output
    manifest = read_json(folder / "plan.json")
    assert len(manifest["specification"]["membership"]) == 252
    assert manifest["specification"]["smoke_judgments_reused"] is False
    assert manifest["specification"]["code_revision"]
    # Resume also skips exhausted cases, with no reset of the retry budget.
    run(
        config,
        resume=folder,
        root=root,
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert len(server.posts) == 255


def test_interrupt_resume_skips_accepted_and_store_repair(config, tmp_path):
    server = Server(interrupt=3)
    root = tmp_path / "interrupted"
    with pytest.raises(KeyboardInterrupt):
        run(config, root=root, transport=server, connector=connector, sleep=lambda _: None)
    folder = next((root / "runs").iterdir())
    records = [read_json(p) for p in (folder / "records").glob("*.json")]
    assert len(records) == 2
    accepted_ids = {r["item_id"] for r in records}
    # Simulate crash after durable records, before accepted SQLite commit.
    for p in (folder / "judgments/llm").glob("judgments.sqlite3*"):
        p.unlink()
    server.interrupt = None
    result = run(
        config,
        resume=folder,
        root=root,
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert result["summary"]["accepted_pairs"] == 252
    assert all(server.counts[key] == 1 for key in accepted_ids)
    assert len(read_jsonl(folder / "exports/llm-calibration.jsonl")) == 252
    assert result["sessions"][0]["status"] == "interrupted_at_last_checkpoint"
    assert result["sessions"][0]["unmeasured_tail_time"]
    assert result["active_wall_seconds"] >= result["sessions"][0]["wall_seconds"]
    with pytest.raises(ValueError):
        run(
            replace(config, base_url="http://192.168.1.86:1234/v1", allowed_host="192.168.1.86"),
            resume=folder,
            root=root,
        )


def test_systemic_failure_stops_and_independent_human_store(config, tmp_path):
    path, items = load_items()
    human = Store(tmp_path / "human-work" / "judgments", "human", file_hash(path))
    human.save(
        "independent_reviewer",
        items[1],
        {
            "relevance": 1,
            "evidence": items[1]["chunk_text"][:30],
            "rationale": "Synthetic independent storage check",
            "disputed": False,
        },
    )
    before = human.export("independent_reviewer")
    server = Server(systemic=True)
    result = run(
        config,
        root=tmp_path / "separate-llm",
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert result["status"] == "incomplete" and result["summary"]["attempted_pairs"] == 1
    assert result["summary"]["not_attempted_pairs"] == 251
    assert len(server.posts) == 4
    assert human.export("independent_reviewer") == before
    assert result["human_storage_used"] is False
