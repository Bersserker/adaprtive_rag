import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from adaptive_rag.annotation.llm import PROMPT as OLD_PROMPT
from adaptive_rag.annotation32.config import Config
from adaptive_rag.annotation32.extended import INITIAL, REGRESSION, metrics, run, select, wilson
from adaptive_rag.annotation32.lan import TYPES, one
from adaptive_rag.annotation32.prompt_v2 import EVIDENCE_RULES, PROMPT, PROMPT_VERSION
from adaptive_rag.data.io import file_hash, read_json


@pytest.fixture
def config():
    return Config(
        mode="lan",
        base_url="http://192.168.1.85:1234/v1",
        allowed_host="192.168.1.85",
        allowed_port=1234,
        model="google/gemma-4-e4b",
    )


@pytest.fixture
def items():
    if not INITIAL.exists():
        pytest.skip("Approved initial smoke absent")
    return select()[1]


class Socket:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


class Server:
    def __init__(self, fail_forever=False):
        self.posts = []
        self.fail_forever = fail_forever
        self.counts = Counter()

    def __call__(self, c, route, payload):
        if route == "models":
            return {"data": [{"id": c.model}]}
        self.posts.append(payload)
        item = json.loads(payload["messages"][1]["content"])
        self.counts[item["item_id"]] += 1
        bad = item["item_id"] == REGRESSION and (self.fail_forever or self.counts[REGRESSION] == 1)
        j = {
            "relevance": 2,
            "evidence": "NEVER_A_SOURCE_QUOTATION" if bad else item["chunk_text"][20:50],
            "rationale": "Synthetic technical test, not a scientific judgment",
            "disputed": False,
        }
        return {
            "model": c.model,
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(j)}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 30},
        }


def test_prompt_version_and_original_preserved():
    assert PROMPT_VERSION == "annotation_v2"
    assert PROMPT == OLD_PROMPT + "\n\n" + EVIDENCE_RULES
    assert Path("docs/annotation/prompts/annotation_v1.txt").read_text() == OLD_PROMPT
    assert Path("docs/annotation/prompts/annotation_v2.txt").read_text() == PROMPT
    assert "5–30 words" in EVIDENCE_RULES
    assert "For grade 0 quote its actual subject" in PROMPT
    assert "Flag ambiguity" in PROMPT


def test_fifty_unique_stratified_and_only_regression_reused(items):
    path, selected, types, original = select()
    assert len(items) == len(selected) == 50
    ids = {r["item_id"] for r in selected}
    assert len(ids) == 50 and ids & set(original["selected_item_ids"]) == {REGRESSION}
    assert Counter(types.values()) == dict.fromkeys(TYPES, 10)
    assert items == select()[1]
    assert file_hash(path) == original["items_sha256"]


@pytest.mark.parametrize("forever", [False, True])
def test_feedback_exact_validation_bounded_and_no_fake_grade(config, items, forever):
    server = Server(forever)
    r = one(
        config,
        items[0],
        "schema",
        transport=server,
        sleep=lambda _: None,
        prompt=PROMPT,
        validation_feedback=True,
    )
    assert all(p["messages"][0]["content"].startswith(PROMPT) for p in server.posts)
    assert len(r["attempts"]) == (4 if forever else 2)
    assert len({t["request_sha256"] for t in r["attempts"]}) == len(r["attempts"])
    assert not r["attempts"][0]["evidence_valid"]
    for i, p in enumerate(server.posts[1:], 1):
        assert len(p["messages"]) == 2 + i
        assert f"Previous attempt {i}" in p["messages"][-1]["content"]
        assert "not an exact substring" in p["messages"][-1]["content"]
        assert "Select a shorter verbatim quotation" in p["messages"][-1]["content"]
    assert items[0]["chunk_text"] == r["chunk_text"]
    if forever:
        assert r["validation_status"] == "requires_human_review"
        assert all(r[k] is None for k in ["relevance", "evidence", "rationale", "disputed"])
    else:
        assert r["validation_status"] == "valid" and r["evidence"] in r["chunk_text"]


def test_wilson_boundary_and_known_interval():
    assert wilson(0, 0) is None
    assert wilson(50, 50) == pytest.approx([0.9286524008666414, 1])
    assert wilson(0, 50) == pytest.approx([0, 0.07134759913335872])
    assert wilson(49, 50) == pytest.approx([0.8950455641036218, 0.9964607407283538])


def test_extended_run_separate_groups_resume_and_initial_immutable(config, tmp_path, items):
    original_hashes = {str(p): file_hash(p) for p in INITIAL.rglob("*") if p.is_file()}
    server = Server()
    result = run(
        config,
        root=tmp_path / "extended",
        transport=server,
        connector=lambda *a, **k: Socket(),
        sleep=lambda _: None,
    )
    assert result["status"] == "completed" and result["engineering_target_met"]
    groups = result["summary"]
    assert groups["all_50"]["first_attempt_success"]["value"] == 49 / 50
    assert groups["all_50"]["final_acceptance"]["value"] == 1
    assert groups["regression"]["retry_requests"] == 1
    assert groups["new_49"]["completion_requests"] == 49
    assert groups["all_50"]["total_input_tokens"] == 5100
    assert groups["all_50"]["total_output_tokens"] == 1530
    assert groups["all_50"]["json_validity"]["denominator"] == 51
    assert all(
        not {"rank", "score", "query_type", "strategy", "source_anchor", "human_grade"}
        & json.loads(p["messages"][1]["content"]).keys()
        for p in server.posts
    )
    directory = Path(result["run_directory"])
    assert read_json(directory / "plan.json")["prompt_version"] == "annotation_v2"
    again = run(
        config,
        resume=directory,
        root=tmp_path / "extended",
        transport=server,
        connector=lambda *a, **k: Socket(),
        sleep=lambda _: None,
    )
    assert again["status"] == "completed" and len(server.posts) == 51
    assert not list((tmp_path / "extended").rglob("*.sqlite3"))
    for path, digest in original_hashes.items():
        assert file_hash(Path(path)) == digest
    with pytest.raises(ValueError):
        run(
            replace(config, base_url="http://192.168.1.86:1234/v1", allowed_host="192.168.1.86"),
            resume=directory,
            root=tmp_path / "extended",
        )


def test_metrics_rejections_and_unknown_usage(config, items):
    record = one(
        config,
        items[0],
        "schema",
        transport=Server(True),
        sleep=lambda _: None,
        prompt=PROMPT,
        validation_feedback=True,
    )
    result = metrics([record], 1)
    assert result["final_acceptance"]["value"] == 0
    assert result["rejection_rate"]["value"] == 1
    assert result["retry_rate_pairs"]["value"] == 1
    assert result["exact_evidence_validity"]["value"] == 0
    assert result["total_output_tokens"] == 120
    assert sum(result["predicted_relevance_accepted_only"].values()) == 0
    record["attempts"][0]["input_tokens"] = None
    assert metrics([record], 1)["total_input_tokens"] is None
