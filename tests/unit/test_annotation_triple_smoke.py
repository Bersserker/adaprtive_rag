import json
from pathlib import Path

import pytest

from adaptive_rag.annotation32.triple_smoke import run
from adaptive_rag.data.io import read_json
from tests.unit.test_annotation_calibration import Server, connector


def test_fresh_triple_and_resume(tmp_path):
    seen = []
    for judge in ("gemma", "qwen25", "qwen3"):
        server = Server()
        result = run(judge, tmp_path, transport=server, connector=connector, sleep=lambda _: None)
        assert result["status"] == "completed"
        assert len(server.posts) == 10
        seen.append([json.loads(p["messages"][1]["content"]) for p in server.posts])
        resumed = run(
            judge,
            tmp_path,
            resume=Path(result["run_directory"]),
            transport=server,
            connector=connector,
            sleep=lambda _: None,
        )
        assert resumed["status"] == "completed" and len(server.posts) == 10
    assert seen[0] == seen[1] == seen[2]
    from adaptive_rag.annotation32.triple_report import report

    result = report(tmp_path)
    assert result["all_three_fresh"] and len(result["pairwise_intermodel_only"]) == 3
    assert result["research"]["requires_human_review_observed"]["count"] == 0


def test_stop_on_thinking_without_retry(tmp_path):
    server = Server()

    def transport(c, route, payload):
        response = server(c, route, payload)
        if route == "chat/completions":
            response["choices"][0]["message"]["reasoning_content"] = "synthetic thinking"
        return response

    with pytest.raises(RuntimeError, match="thinking_enabled"):
        run("qwen3", tmp_path, transport=transport, connector=connector, sleep=lambda _: None)
    assert len(server.posts) == 1
    assert len(list(tmp_path.glob("qwen3/*/thinking_stop.json"))) == 1
    assert not list(tmp_path.glob("qwen3/*/records/*.json"))
    plan = read_json(next(tmp_path.glob("qwen3/*/plan.json")))
    assert plan["specification"]["thinking_request_parameters"] == {}
