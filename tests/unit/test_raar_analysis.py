"""Hand-calculated decision/metric checks and leakage invariance fixtures."""

import numpy as np
import pytest

from adaptive_rag.routing import raar_analysis as analysis
from adaptive_rag.routing.probe433 import extract


def test_decision_accounting_and_no_false_gain_for_always_run():
    y = np.array([[0, 0, 0, 1], [0, 0, 1, 0], [0, 0, 0.3, 0.3]])
    result = analysis.decision_metrics(y, np.ones(3, int))
    assert result["delta_fixed"] == 0 and result["gross_gain_vs_fixed"] == 0
    assert result["beneficial_calls"] == 1 and result["harmful_calls"] == 1
    assert result["neutral_calls"] == 1 and result["pairs"] == 150
    result = analysis.decision_metrics(y, np.zeros(3, int))
    assert result["harmful_skipping"] == 1 and result["beneficial_skipping"] == 1
    assert result["neutral_skipping"] == 1 and result["calls"] == 0


def test_binary_regret_and_negative_recovered_gap():
    y = np.array([[0, 0, 1, 0], [0, 0, 0, 1]])
    result = analysis.decision_metrics(y, np.array([1, 0]))
    assert result["ndcg5"] == 0 and result["recovered_binary_gap"] == -1
    assert result["binary_regret"] == 1


def test_features_ignore_forbidden_outcomes_and_id_values():
    record = {
        s: [{"chunk_id": f"doc{i}", "rank": i + 1, "score": 10 - i} for i in range(10)]
        for s in ("bm25", "dense", "hybrid_rrf")
    }
    a = extract(record)
    record.update(grade=3, ndcg5=1, reference_answer="secret", reranker_scores=[999])
    np.testing.assert_array_equal(a, extract(record))
    renamed = {
        s: [{**h, "chunk_id": "new_" + h["chunk_id"]} for h in record[s]]
        for s in ("bm25", "dense", "hybrid_rrf")
    }
    np.testing.assert_array_equal(a, extract(renamed))


def test_missing_ranked_features_raise_instead_of_imputation():
    record = {
        s: [{"chunk_id": f"doc{i}", "rank": i + 1, "score": 10 - i} for i in range(10)]
        for s in ("bm25", "dense", "hybrid_rrf")
    }
    record["dense"] = record["dense"][:9]
    with pytest.raises(ValueError):
        extract(record)


def test_extended_metrics_hand_calculated_and_train_allowlist(monkeypatch):
    monkeypatch.setattr(
        analysis,
        "read_jsonl",
        lambda path: [
            {"query_id": "q", "chunk_id": "d1", "relevance": 1, "status": "source_anchor"},
            {
                "query_id": "forbidden",
                "chunk_id": "d0",
                "relevance": 99,
                "status": "never_evaluated",
            },
        ],
    )
    ranking = [{"chunk_id": f"d{i}"} for i in range(10)]
    monkeypatch.setattr(
        analysis,
        "read_json",
        lambda path: {
            "strategies": {
                s: {"ranking": ranking} for s in ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
            }
        },
    )
    names, values = analysis.extended_metrics([{"query_id": "q"}])
    assert names == [
        "ndcg5",
        "ndcg10",
        "recall1",
        "recall3",
        "recall5",
        "recall10",
        "mrr5",
        "success5",
    ]
    np.testing.assert_allclose(values[0, 0], [1 / np.log2(3), 1 / np.log2(3), 0, 1, 1, 1, 0.5, 1])


def test_completed_analysis_does_not_overwrite_sealed_outputs(tmp_path, monkeypatch):
    (tmp_path / "completion.json").write_text("{}")
    monkeypatch.setattr(analysis, "ROOT", tmp_path)
    monkeypatch.setattr(
        analysis, "validate_registration", lambda: pytest.fail("Sealed analysis must not start")
    )
    analysis.run()
    assert list(tmp_path.iterdir()) == [tmp_path / "completion.json"]


def test_completed_reports_do_not_overwrite_frozen_documents(tmp_path, monkeypatch):
    from adaptive_rag.routing import raar_reports

    (tmp_path / "completion.json").write_text("{}")
    monkeypatch.setattr(raar_reports, "ROOT", tmp_path)
    monkeypatch.setattr(
        raar_reports, "read_json", lambda path: pytest.fail("Sealed reports must not start")
    )
    raar_reports.run()
    assert list(tmp_path.iterdir()) == [tmp_path / "completion.json"]
