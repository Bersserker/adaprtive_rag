from adaptive_rag.annotation32.gemma26_run import KEY, execute
from adaptive_rag.data.io import read_json
from tests.unit.test_annotation_calibration import Server, connector


def test_fresh_smoke_and_full252_resume_without_reuse(tmp_path):
    server = Server()
    result = execute(tmp_path, server, connector, lambda _: None)
    assert result["status"] == "completed_generation"
    assert len(server.posts) == 262  # smoke10 and every calibration pair fresh
    assert all(p["model"] == "google_gemma-4-26b-a4b-it" for p in server.posts)
    assert all(not {"seed", "thinking", "enable_thinking"} & p.keys() for p in server.posts)
    path = tmp_path / "calibration" / result["calibration_id"] / KEY
    assert len(list((path / "records").glob("*.json"))) == 252
    assert read_json(path / "progress.json")["estimated_remaining_seconds"] == 0
    assert len(list((path / "progress_history").glob("*.json"))) == 11
    assert execute(tmp_path, server, connector, lambda _: None)["status"] == "completed_generation"
    assert len(server.posts) == 262


def test_scales_nulls_and_four_grade_metrics():
    import pytest

    from adaptive_rag.annotation32.gemma26_metrics import metrics, transform
    from adaptive_rag.annotation32.quality import measures

    assert [transform(v, "B") for v in [0, 1, 2, 3, None]] == [0, 0, 1, 2, None]
    assert [transform(v, "C") for v in [0, 1, 2, 3, None]] == [0, 0, 1, 1, None]
    with pytest.raises(ValueError):
        transform(True, "A")
    h = [0, 1, 2, 3, 1, 2]
    p = [0, 0, 2, 2, 1, 3]
    old = measures(h, p)
    new = metrics(h, p)
    for key in ["accuracy", "macro_f1", "quadratic_weighted_kappa", "binary_accuracy"]:
        assert new[key] == pytest.approx(old[key])
    assert new["severe_disagreement_original"] == old["severe_difference_at_least_2"]
    assert metrics([1, 1], [1, 1])["quadratic_weighted_kappa"] is None
    assert metrics([0, 1, 2, 3], [0, 0, 3, 3], "C")["accuracy"] == 1
    assert metrics([0, 1, 2, 3], [0, 0, 3, 3], "B")["accuracy"] == 0.75
    with pytest.raises(ValueError):
        metrics([None], [0])


def test_paired_bootstrap_shared_cohort_and_undefined_replicates():
    from adaptive_rag.annotation32.gemma26_metrics import bootstrap

    human = {"a": 0, "b": 1, "c": 2, "d": 3}
    q = {"a": "q1", "b": "q1", "c": "q2", "d": "q2"}
    other = {k: 0 for k in human}
    result = bootstrap(human.keys(), human, human, q, "A", other, iterations=100)
    assert result == bootstrap(human.keys(), human, human, q, "A", other, iterations=100)
    assert result["intervals"]["accuracy"]["valid_replicates"] == 100
    assert result["intervals"]["accuracy"]["ci"][0] >= 0
    binary = bootstrap(human.keys(), human, human, q, "C", iterations=20)
    assert binary["intervals"]["quadratic_weighted_kappa"]["valid_replicates"] == 0


def test_technical_gate_is_predeclared_and_independent_of_human():
    from adaptive_rag.annotation32.gemma26_run import technical_gate

    rows = [{"response_metadata": [{"finish_reason": "stop"}]} for _ in range(10)]
    data = {
        "schema_validity": {"value": 1},
        "final_acceptance": {"value": 0.9},
        "network_errors": 0,
        "http_errors": 0,
    }
    assert technical_gate(rows, data)["passed"]
    assert not technical_gate(rows, {**data, "final_acceptance": {"value": 0.8}})["passed"]
    assert not technical_gate(rows, {**data, "schema_validity": {"value": 0.99}})["passed"]
    rows[0]["response_metadata"][0]["finish_reason"] = "length"
    rows[1]["response_metadata"][0]["finish_reason"] = "length"
    assert not technical_gate(rows, data)["passed"]
