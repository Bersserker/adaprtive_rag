"""Authored engineering fixture exercises the stage 3 lifecycle and failure paths."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_rag.data.io import read_json, read_jsonl, write_json
from adaptive_rag.evaluation import pilot
from adaptive_rag.retrieval.core import Hit

ROOT = Path(__file__).resolve().parents[2]


def test_real_loader_refuses_test_or_synthetic_before_reading_contents(tmp_path):
    write_json(
        tmp_path / "split_manifest.json",
        {
            "scope": "development_only",
            "synthetic": False,
            "evaluation_mode": "binary_pilot",
            "splits": {"train": [], "test": []},
        },
    )
    with pytest.raises(ValueError, match="no test/fixture"):
        pilot.load_data(tmp_path, {})
    write_json(tmp_path / "split_manifest.json", {"scope": "development_only", "synthetic": True})
    with pytest.raises(ValueError, match="no test/fixture"):
        pilot.load_data(tmp_path, {})


def fixture_run(tmp_path, monkeypatch, fail=False):
    spec = pilot.read_spec(ROOT / "configs/evaluation/stage3_binary.json")
    config = read_json(ROOT / spec["retrieval_config"])
    phases = {
        name: [
            {
                "query_id": name + str(i),
                "query_text": name + str(i),
                "source_group": name + str(i),
                "query_type": "conceptual",
            }
            for i in range(2)
        ]
        for name in ("selection", "pilot")
    }
    labels = {p: {q["query_id"]: {"target": 1} for q in qs} for p, qs in phases.items()}
    data = ([], phases, labels, {"test_fixture": True})
    plan = {
        "specification": spec,
        "retrieval_configuration": config,
        "inputs": data[3],
        "query_membership": {p: [q["query_id"] for q in qs] for p, qs in phases.items()},
    }
    path = tmp_path / "fixture_plan.json"
    write_json(path, plan)
    monkeypatch.setattr(pilot, "verify_plan", lambda p: plan)
    monkeypatch.setattr(pilot, "load_data", lambda *a: data)

    class Suite:
        def __init__(self):
            self.config = config
            self.dense = SimpleNamespace(encoder=SimpleNamespace(truncated_inputs=0))
            self.reranker = SimpleNamespace(truncated_pairs=0)

        def search(self, query, strategy, depth):
            if query.startswith("pilot"):
                # The choice must be persisted before the first pilot search (including warmup).
                fixed = next((tmp_path / "runs").glob("*/best_fixed_selection.json"))
                assert read_json(fixed)["strategy_id"] == "dense"
                if fail:
                    raise ValueError("Injected retrieval failure")
            target_first = (query.startswith("selection") and strategy == "dense") or (
                query.startswith("pilot") and strategy == "bm25"
            )
            ids = (["target"] if target_first else []) + [f"other{i}" for i in range(10)]
            return [Hit(c, 10.0 - i) for i, c in enumerate(ids[:depth])], {}

    monkeypatch.setattr(
        pilot, "build_suite", lambda *a: (Suite(), {"model_test_doubles": False}, None)
    )
    monkeypatch.setattr(pilot, "build_pool", lambda *a: {"rows": 12, "status": "unjudged_fixture"})
    return pilot.run_pilot(path, tmp_path / "runs")


def test_full_lifecycle_freezes_validation_choice_before_pilot(tmp_path, monkeypatch):
    result = fixture_run(tmp_path, monkeypatch)
    assert result["status"] == "passed", result
    run = Path(result["run_directory"])
    summary = read_json(run / "summary.json")
    assert summary["best_fixed_strategy"] == "dense"
    assert summary["oracle_score"] == summary["oracle_gap"] == 1
    assert summary["decision"]["research_gate"] == "hold_for_verified_pool"
    assert summary["decision"]["router_training_authorized"] is False
    assert len(read_jsonl(run / "pilot_matrix.jsonl")) == 8
    assert len(read_jsonl(run / "pilot_timings.jsonl")) == 16
    assert len(read_jsonl(run / "bootstrap_replicates.jsonl")) == 2000


def test_retrieval_error_never_becomes_a_zero_score_or_passed_gate(tmp_path, monkeypatch):
    result = fixture_run(tmp_path, monkeypatch, fail=True)
    assert result["status"] == "failed"
    run = Path(result["run_directory"])
    assert not (run / "summary.json").exists()
    assert "Injected retrieval failure" in read_jsonl(run / "errors.jsonl")[0]["message"]


def test_registered_hashes_detect_changes(tmp_path):
    source = tmp_path / "source.json"
    source.write_text("original")
    from adaptive_rag.data.io import file_hash

    path = tmp_path / "plan.json"
    write_json(path, {"sha256": {str(source): file_hash(source)}})
    pilot.verify_plan(path)
    source.write_text("changed")
    with pytest.raises(ValueError, match="changed"):
        pilot.verify_plan(path)
