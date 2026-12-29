import json
from dataclasses import replace
from pathlib import Path

import pytest

from adaptive_rag.annotation32.common import load_items
from adaptive_rag.annotation32.config import Config
from adaptive_rag.annotation32.judge_analysis import bootstrap, category, measure, prepare
from adaptive_rag.annotation32.judge_config import connection, definitions
from adaptive_rag.annotation32.judges import execute, import_gemma
from adaptive_rag.data.io import read_json, read_jsonl
from tests.unit.test_annotation_calibration import Server, connector


@pytest.fixture
def judge():
    return definitions()["qwen"]


@pytest.fixture
def config(judge):
    return Config(
        mode="lan",
        base_url="http://192.168.1.85:1234/v1",
        allowed_host="192.168.1.85",
        allowed_port=1234,
        model=judge["model_id"],
        model_revision="unknown",
    )


def run(judge, config, phase, root, server, **kwargs):
    return execute(
        judge,
        config,
        phase,
        root=root,
        transport=server,
        connector=connector,
        sleep=lambda _: None,
        **kwargs,
    )


def test_config_many_judges_secret_references_and_no_env_mutation(tmp_path, judge):
    path = tmp_path / "judges.yaml"
    third = {**judge, "judge_id": "third", "model_id": "third-model"}
    data = {"judges": [*definitions().values(), third]}
    path.write_text(json.dumps(data))
    assert len(definitions(path)) == 3
    env = tmp_path / ".env"
    text = "OPENAI_BASE_URL=http://127.0.0.1:1234/v1\nOPENAI_API_KEY=secret-value\n"
    env.write_text(text)
    c = connection(judge, env, environ={})
    assert c.model == "qwen3.5-9b" and c.api_key == "secret-value"
    assert "secret-value" not in json.dumps(c.public())
    assert env.read_text() == text
    data["judges"][2]["api_key"] = "secret-value"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        definitions(path)
    data["judges"] = [judge, judge]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        definitions(path)
    with pytest.raises(ValueError):
        connection(
            judge,
            tmp_path / "absent",
            environ={
                "OPENAI_BASE_URL": "https://external.example/v1",
            },
        )


def test_hand_calculated_agreement_and_undefined_statistics():
    m = measure([0, 0, 1, 3], [0, 1, 1, 3])
    assert m["exact_agreement"] == 0.75
    assert m["mean_absolute_error"] == 0.25
    assert m["quadratic_weighted_kappa"] == pytest.approx(10 / 11)
    assert m["spearman"] == pytest.approx(5 / 6)
    assert m["confusion_matrix"] == [[1, 1, 0, 0], [0, 1, 0, 0], [0] * 4, [0, 0, 0, 1]]
    m = measure([2, 2], [2, 2])
    assert m["quadratic_weighted_kappa"] is None and m["spearman"] is None
    assert measure([], [])["exact_agreement"] is None
    with pytest.raises(ValueError):
        measure([True], [1])


@pytest.mark.parametrize(
    "grades,expected",
    [
        ([0, 0], "EXACT_AGREEMENT"),
        ([0, 1], "MINOR_DISAGREEMENT"),
        ([1, 2], "MAJOR_DISAGREEMENT"),
        ([2, 3], "MINOR_DISAGREEMENT"),
        ([0, 3], "MAJOR_DISAGREEMENT"),
        ([0, 1, 3], "MAJOR_DISAGREEMENT"),
    ],
)
def test_categories_no_averaging(grades, expected):
    rows = [{"relevance": g, "disputed": False} for g in grades]
    assert category(rows) == expected
    assert category([*rows, None]) == "REQUIRES_REVIEW"
    assert category([*rows, {"relevance": 0, "disputed": True}]) == "REQUIRES_REVIEW"


def test_query_cluster_bootstrap_is_reproducible_with_undefined_intervals():
    rows = [
        {
            "query_id": q,
            "a": {"relevance": 2, "disputed": False},
            "b": {"relevance": 2, "disputed": False},
        }
        for q in ("q1", "q1", "q1", "q2")
    ]
    b = bootstrap(rows, iterations=25)
    assert b == bootstrap(rows, iterations=25)
    assert b["query_groups"] == 2 and b["unit"] == "query_id_cluster_paired"
    assert b["intervals"]["exact_agreement"]["ci"] == [1, 1]
    assert b["intervals"]["quadratic_weighted_kappa"] == {"ci": None, "valid_replicates": 0}


def test_gate_fresh252_resume_and_isolation(judge, config, tmp_path):
    server = Server()
    with pytest.raises(ValueError, match="smoke first"):
        run(judge, config, "calibration", tmp_path, server)
    assert not server.posts
    smoke = run(judge, config, "smoke", tmp_path, server)
    assert smoke["technical_pass"] and len(server.posts) == 10
    calibration = run(judge, config, "calibration", tmp_path, server)
    assert calibration["summary"]["accepted_pairs"] == 252
    assert len(server.posts) == 262  # Every smoke member processed afresh.
    directory = Path(calibration["run_directory"])
    assert len(read_jsonl(directory / "exports/llm-calibration.jsonl")) == 252
    result = run(judge, config, "calibration", tmp_path, server)
    assert result["generation_calls"] == 0 and len(server.posts) == 262
    with pytest.raises(ValueError, match="different identity"):
        run(judge, replace(config, model="different"), "calibration", tmp_path, server)
    for payload in server.posts:
        target = json.loads(payload["messages"][1]["content"])
        assert set(target) == set(load_items()[1][0])
        assert not {"query_type", "judge_id", "relevance", "retrieval_score"} & target.keys()
    assert not list(tmp_path.rglob("human"))
    import_gemma(definitions(), tmp_path)
    analysis = prepare(definitions(), tmp_path, iterations=10)
    assert analysis["status"] == "completed"
    out = Path(analysis["analysis_directory"])
    manifest = read_json(out / "review_sampling.json")
    groups = manifest["subsets"]
    ids = [i for g in groups.values() for i in g["item_ids"]]
    assert len(ids) == len(set(ids)) and 50 <= len(ids) <= 100
    assert groups["random_50"]["count"] == 50
    for f in (out / "reviewer").glob("*.jsonl"):
        for r in read_jsonl(f):
            assert set(r) == set(load_items()[1][0])
    assert analysis["pairwise_aggregates"]["gemma__qwen"]["overall"]["n"] == 249


def test_pending_is_not_fabricated_agreement(tmp_path):
    import_gemma(definitions(), tmp_path)
    report = prepare(definitions(), tmp_path, iterations=10)
    assert report["status"] == "awaiting_judges"
    assert report["pairwise_aggregates"] is None and report["category_counts"] is None
    out = Path(report["analysis_directory"])
    assert len((out / "disagreement_pool.csv").read_text().splitlines()) == 1
    assert len(read_jsonl(out / "reviewer/random_50.jsonl")) == 50


def test_interrupt_resume_skips_durable_records(judge, config, tmp_path):
    server = Server(interrupt=3)
    with pytest.raises(KeyboardInterrupt):
        run(judge, config, "smoke", tmp_path, server)
    folder = next((tmp_path / "judges/qwen/smoke").iterdir())
    saved = [p.stem for p in (folder / "records").glob("*.json")]
    assert len(saved) == 2
    server.interrupt = None
    result = run(judge, config, "smoke", tmp_path, server, resume=folder)
    assert result["summary"]["accepted_pairs"] == 10
    assert all(server.counts[i] == 1 for i in saved)


def test_failed_smoke_blocks_full(judge, config, tmp_path):
    class Bad(Server):
        def __call__(self, c, route, payload):
            result = super().__call__(c, route, payload)
            if route != "models":
                row = json.loads(result["choices"][0]["message"]["content"])
                row["evidence"] = "not an exact source excerpt"
                result["choices"][0]["message"]["content"] = json.dumps(row)
            return result

    server = Bad()
    result = run(judge, config, "smoke", tmp_path, server)
    assert not result["technical_pass"] and result["summary"]["requires_human_review"] == 10
    assert len(server.posts) == 40
    with pytest.raises(ValueError, match="smoke failed"):
        run(judge, config, "calibration", tmp_path, server)
    assert len(server.posts) == 40
