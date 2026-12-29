import json
from pathlib import Path

import pytest

from adaptive_rag.annotation32.common import ALLOWED, load_items
from adaptive_rag.annotation32.config import Config
from adaptive_rag.annotation32.consensus import (
    agreement_audit,
    arbiter_payload,
    arbitrate,
    decide,
    research,
    save_decision,
)
from adaptive_rag.annotation32.consensus_smoke import EXTENDED, prepare, run
from adaptive_rag.data.io import read_json
from tests.unit.test_annotation_calibration import Server, connector


@pytest.fixture
def item():
    return load_items()[1][0]


def judgment(item, grade, disputed=False):
    return {
        **item,
        "validation_status": "valid",
        "relevance": grade,
        "evidence": item["chunk_text"][:30],
        "rationale": "Synthetic technical fixture only",
        "disputed": disputed,
    }


@pytest.mark.parametrize(
    "grades,status,grade,priority",
    [
        ((0, 0, None), "provisional_consensus", 0, False),
        ((1, 1, None), "provisional_consensus", 1, False),
        ((0, 1, 1), "provisional_consensus", 1, False),
        ((0, 1, 0), "provisional_consensus", 0, False),
        ((0, 1, 2), "requires_human_review", None, False),
        ((0, 3, 3), "provisional_consensus", 3, True),
        ((0, 3, 1), "requires_human_review", None, True),
        ((1, 2, None), "pending_arbiter", None, False),
    ],
)
def test_decisions_no_average(item, grades, status, grade, priority):
    rows = [judgment(item, g) if g is not None else None for g in grades]
    result = decide(item, *rows)
    assert (result["status"], result["relevance"], result["priority_audit"]) == (
        status,
        grade,
        priority,
    )


def test_invalid_disputed_and_evidence_revalidated(item):
    a, b, c = (judgment(item, g) for g in (0, 1, 1))
    a["evidence"] = "definitely not an exact source excerpt"
    assert decide(item, a, b, c)["status"] == "requires_human_review"
    a = judgment(item, 1, disputed=True)
    assert decide(item, a, b)["status"] == "requires_human_review"
    a = judgment(item, 0)
    c["disputed"] = True
    flagged_majority = decide(item, a, b, c)
    assert flagged_majority["status"] == "provisional_consensus"
    assert flagged_majority["disputed_present"] and flagged_majority["review_recommended"]
    c["validation_status"] = "requires_human_review"
    assert decide(item, a, b, c)["reason"] == "invalid_arbiter_judgment"


def test_independent_callback_and_immutable_history(item, tmp_path):
    a, b = (judgment(item, g) for g in (0, 3))
    seen = []

    def judge(payload):
        seen.append(payload)
        assert set(payload) == ALLOWED
        assert not {"relevance", "rationale", "retrieval_score", "query_type"} & payload.keys()
        return judgment(payload, 3)

    result = arbitrate(item, a, b, judge)
    assert len(seen) == 1 and result["decision"]["supporting_judges"] == ["B", "C"]
    save_decision(tmp_path / "decision.json", item, a, b, result["arbiter_judgment"])
    stored = read_json(tmp_path / "decision.json")
    assert stored["history"][0]["status"] == "pending_arbiter"
    assert stored["history"][1]["status"] == "provisional_consensus"
    assert stored["original_judgments"]["A"]["evidence"] == a["evidence"]
    with pytest.raises(ValueError):
        save_decision(tmp_path / "decision.json", item, a, b, judgment(item, 2))
    arbitrate(item, a, a, judge)
    assert len(seen) == 1
    with pytest.raises(ValueError):
        arbiter_payload({**item, "query_type": "secret"})


def test_common_selection_blind_and_seeded(tmp_path):
    items, plan = prepare(tmp_path)
    source = read_json(EXTENDED / "plan.json")
    assert len(items) == 10 and set(plan["membership"]) <= set(source["selected_item_ids"])
    assert set(plan["types"].values()) == set(source["query_type_by_item"].values())
    assert all(list(plan["types"].values()).count(k) == 2 for k in set(plan["types"].values()))
    assert not plan["selection_uses_predictions"]
    assert plan == prepare(tmp_path)[1]
    assert all(set(r) == ALLOWED for r in items)


def test_smoke_fresh_ten_checkpoint_resume(monkeypatch, tmp_path):
    from adaptive_rag.annotation32 import consensus_smoke as module

    c = Config(
        mode="lan",
        base_url="http://192.168.1.85:1234/v1",
        allowed_host="192.168.1.85",
        allowed_port=1234,
        model="qwen2.5-7b-instruct",
    )
    monkeypatch.setattr(module, "connection", lambda _: c)
    server = Server()
    r = run("qwen25", root=tmp_path, transport=server, connector=connector, sleep=lambda _: None)
    assert r["summary"]["accepted_pairs"] == 10 and len(server.posts) == 10
    r = run(
        "qwen25",
        root=tmp_path,
        resume=Path(r["run_directory"]),
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert len(server.posts) == 10 and r["summary"]["accepted_pairs"] == 10
    assert all(json.loads(p["messages"][1]["content"]).keys() == ALLOWED for p in server.posts)
    assert not list(tmp_path.rglob("human"))
    assert r["summary"]["reasoning_tokens"] is None


def test_research_denominators_and_random_agreement_audit(item):
    items = [{**item, "item_id": f"synthetic-{i}"} for i in range(4)]
    a = {r["item_id"]: judgment(r, g) for r, g in zip(items, [0, 0, 1, 3], strict=True)}
    b = {r["item_id"]: judgment(r, g) for r, g in zip(items, [0, 3, 2, 2], strict=True)}
    c = {r["item_id"]: judgment(r, g) for r, g in zip(items, [0, 3, 0, 3], strict=True)}
    types = {r["item_id"]: "synthetic-type" for r in items}
    m = research(items, a, b, c, types)
    assert m["primary_agreement"]["exact_agreement"] == 0.25
    assert m["arbiter_policy_invocation_rate"]["value"] == 0.75
    assert m["arbiter_favors_A"]["count"] == 1 and m["arbiter_favors_B"]["count"] == 1
    assert m["no_majority"]["count"] == 1 and m["priority_audit"] == 1
    assert m["requires_human_review_observed"]["value"] == 0.25
    pending = research(items, a, b, {}, types)
    assert pending["pending_arbiter"] == 3 and pending["no_majority"]["value"] is None
    assert not pending["complete_final_decisions"]
    ds = [decide(r, a[r["item_id"]], b[r["item_id"]], c[r["item_id"]]) for r in items]
    assert agreement_audit(ds) == ["synthetic-0"]


def test_cost_scenarios_do_not_invent_missing_arbiter_measurements():
    from adaptive_rag.annotation32.consensus_report import forecast

    rows = forecast(1, 2, 4, 0.1, 0.25)
    assert len(rows) == 20
    r = rows[0]
    assert r["pairs"] == 252 and r["total_seconds"] == pytest.approx(252 * (3 + 0.1 * 4))
    assert r["human_count"] == pytest.approx(252 * (0.1 + 0.1 * 0.25))
    missing = forecast(1, 2, None, 0, None)[0]
    assert missing["total_seconds"] is None and missing["human_count"] is None
    assert missing["human_lower_scenario_bound"] == 0
    assert missing["human_upper_scenario_bound"] == pytest.approx(25.2)


def test_interrupted_smoke_resume_keeps_accepted_pairs(monkeypatch, tmp_path):
    from adaptive_rag.annotation32 import consensus_smoke as module

    c = Config(
        mode="lan",
        base_url="http://192.168.1.85:1234/v1",
        allowed_host="192.168.1.85",
        allowed_port=1234,
        model="qwen2.5-7b-instruct",
    )
    monkeypatch.setattr(module, "connection", lambda _: c)
    server = Server(interrupt=3)
    with pytest.raises(KeyboardInterrupt):
        run("qwen25", root=tmp_path, transport=server, connector=connector, sleep=lambda _: None)
    folder = next((tmp_path / "qwen25").iterdir())
    accepted = [p.stem for p in (folder / "records").glob("*.json")]
    assert len(accepted) == 2
    server.interrupt = None
    r = run(
        "qwen25",
        root=tmp_path,
        resume=folder,
        transport=server,
        connector=connector,
        sleep=lambda _: None,
    )
    assert r["summary"]["accepted_pairs"] == 10
    assert all(server.counts[k] == 1 for k in accepted)


def test_offline_three_judge_report_blind_audits_and_forecasts(monkeypatch, tmp_path):
    from adaptive_rag.annotation32 import consensus_smoke as module
    from adaptive_rag.annotation32.consensus_report import enhance
    from adaptive_rag.data.io import read_jsonl

    def connect(judge):
        return Config(
            mode="lan",
            base_url="http://192.168.1.85:1234/v1",
            allowed_host="192.168.1.85",
            allowed_port=1234,
            model=judge["model_id"],
        )

    monkeypatch.setattr(module, "connection", connect)
    server = Server()
    run("qwen25", root=tmp_path, transport=server, connector=connector, sleep=lambda _: None)
    pending = enhance(tmp_path)
    assert pending["status"] == "awaiting_arbiter_or_primary"
    run("qwen3", root=tmp_path, transport=server, connector=connector, sleep=lambda _: None)
    result = enhance(tmp_path)
    assert result["status"] == "completed" and len(server.posts) == 20
    out = Path(result["directory"])
    full = read_json(out / "complete_report.json")
    assert len(full["scenario_forecasts"]) == 20
    assert all(r["total_seconds"] is not None for r in full["scenario_forecasts"])
    assert full["comparison"]["gemma"]["attempted_pairs"] == 10
    assert full["comparison"]["gemma"]["actual_run_wall_seconds"] is None
    assert len(list((out / "decisions").glob("*.json"))) == 10
    for p in (out / "reviewer").glob("*.jsonl"):
        assert all(set(r) == ALLOWED for r in read_jsonl(p))
