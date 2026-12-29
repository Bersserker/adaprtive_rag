import json

import pytest

from adaptive_rag.annotation32.common import ALLOWED
from adaptive_rag.annotation32.consensus_calibration import prepare, run
from adaptive_rag.data.io import read_json
from tests.unit.test_annotation_calibration import Server, connector


def test_gate_unchanged_explicit_exception_required(tmp_path):
    with pytest.raises(ValueError, match="explicit Qwen2.5"):
        prepare(tmp_path)
    items, plan = prepare(tmp_path, True)
    assert len(items) == 252
    assert plan["specifications"]["qwen25"]["exception"]
    assert not plan["specifications"]["qwen25"]["ordinary_smoke_gate_passed"]
    assert plan["specifications"]["gemma"]["ordinary_smoke_gate_passed"]
    assert plan["specifications"]["qwen3"]["ordinary_smoke_gate_passed"]


def test_full_fresh_conditional_blind_c_and_no_repeat(tmp_path):
    server = Server()

    def transport(c, route, payload):
        response = server(c, route, payload)
        if route == "chat/completions":
            item = json.loads(payload["messages"][1]["content"])
            assert set(item) == ALLOWED
            # Differ on just one pair; C sees only the original blind task.
            if c.model == "qwen2.5-7b-instruct" and item["item_id"] == first:
                judgment = json.loads(response["choices"][0]["message"]["content"])
                judgment["relevance"] = 1
                response["choices"][0]["message"]["content"] = json.dumps(judgment)
        return response

    items, _ = prepare(tmp_path, True)
    first = items[0]["item_id"]
    result = run(tmp_path, True, transport, connector, lambda _: None)
    assert result["status"] == "completed" and len(server.posts) == 505
    assert len(list((tmp_path / "gemma/records").glob("*.json"))) == 252
    assert len(list((tmp_path / "qwen25/records").glob("*.json"))) == 252
    assert read_json(tmp_path / "arbiter_membership.json")["membership"] == [first]
    assert read_json(tmp_path / "consensus/summary.json")["provisional_consensus"] == 252
    assert all(p["model"] == "qwen/qwen3.8-27b" for p in server.posts[504:])
    assert run(tmp_path, True, transport, connector, lambda _: None)["status"] == "completed"
    assert len(server.posts) == 505


def test_resume_preserves_completed_pairs_and_thinking_stops(tmp_path):
    server = Server(interrupt=4)
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, True, server, connector, lambda _: None)
    assert len(list((tmp_path / "gemma/records").glob("*.json"))) == 3
    assert read_json(tmp_path / "status.json")["status"] == "blocked"
    server.interrupt = None
    run(tmp_path, True, server, connector, lambda _: None)
    assert len(server.posts) == 505  # three saved pairs skipped; one interrupted request repeated
    root = tmp_path / "thinking"

    def thinking(c, route, payload):
        response = server(c, route, payload)
        if route == "chat/completions":
            response["choices"][0]["message"]["reasoning_content"] = "synthetic"
        return response

    with pytest.raises(RuntimeError, match="thinking_enabled"):
        run(root, True, thinking, connector, lambda _: None)
    assert read_json(root / "status.json")["status"] == "blocked"
    assert not list((root / "gemma/records").glob("*.json"))
    assert len(list((root / "gemma/responses").glob("*/*.json"))) == 1
