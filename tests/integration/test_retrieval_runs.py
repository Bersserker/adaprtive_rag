"""End-to-end engineering smoke and strict real/synthetic/no-test boundaries."""

from pathlib import Path

import pytest

from adaptive_rag.data.io import read_json, read_jsonl, write_json
from adaptive_rag.retrieval.core import STRATEGIES
from adaptive_rag.retrieval.run import load_inputs, read_config, run_retrieval

ROOT = Path(__file__).resolve().parents[2]


def smoke_config(tmp_path):
    config = read_config(ROOT / "configs/retrieval/synthetic_smoke.json")
    config["index_directory"] = str(tmp_path / "indexes")
    return config


def test_four_strategy_smoke_writes_complete_rankings_and_real_call_timings(tmp_path):
    config = smoke_config(tmp_path)
    result = run_retrieval(
        ROOT / "data/fixtures/synthetic", config, tmp_path / "runs", list(STRATEGIES)
    )
    assert result["status"] == "passed", result
    assert result["ranking_cells"] == 20 and result["model_test_doubles"]
    run = Path(result["run_directory"])
    records = read_jsonl(run / "rankings.jsonl")
    assert len({(r["query_id"], r["strategy_id"]) for r in records}) == 20
    assert all(len(r["items"]) == 10 and len(r["final_context_chunk_ids"]) == 5 for r in records)
    timings = read_jsonl(run / "timings.jsonl")
    assert len(timings) == 40 and all(r["measurement"] == "online_pipeline" for r in timings)
    assert read_jsonl(run / "errors.jsonl") == []
    assert read_json(run / "run_manifest.json")["quality_or_oracle_metrics_computed"] is False
    repeated = run_retrieval(
        ROOT / "data/fixtures/synthetic", config, tmp_path / "runs", list(STRATEGIES)
    )
    assert repeated["status"] == "passed"
    manifest = read_json(Path(repeated["run_directory"]) / "run_manifest.json")
    assert manifest["indexing"]["cache"]["bm25"]["reused"]
    assert manifest["indexing"]["cache"]["dense"]["reused"]


def test_synthetic_profile_and_test_splits_cannot_leak_into_real_runs(tmp_path):
    config = smoke_config(tmp_path)
    fake = tmp_path / "real"
    fake.mkdir()
    write_json(
        fake / "split_manifest.json",
        {"scope": "development_only", "synthetic": False, "splits": {"train": []}},
    )
    with pytest.raises(ValueError, match="never be mixed"):
        load_inputs(fake, config, 1)
    write_json(
        fake / "split_manifest.json",
        {"scope": "development_only", "synthetic": True, "splits": {"test": []}},
    )
    with pytest.raises(ValueError, match="Test access"):
        load_inputs(fake, config, 1)


def test_failed_reranker_is_a_failed_run_not_zero_filled_or_silently_excluded(
    tmp_path, monkeypatch
):
    config = smoke_config(tmp_path)

    def fail(*args):
        raise ValueError("synthetic injected reranker failure")

    monkeypatch.setattr("adaptive_rag.retrieval.adapters.FixtureReranker.score", fail)
    result = run_retrieval(
        ROOT / "data/fixtures/synthetic", config, tmp_path / "runs", list(STRATEGIES)
    )
    assert result["status"] == "failed"
    manifest = read_json(Path(result["run_directory"]) / "run_manifest.json")
    assert manifest["status"] == "failed"
    assert "reranker failure" in manifest["errors"][0]["message"]


def test_stage2_query_budget_rejects_full_pilot_execution(tmp_path):
    with pytest.raises(ValueError, match="limit"):
        load_inputs(ROOT / "data/fixtures/synthetic", smoke_config(tmp_path), 200)
