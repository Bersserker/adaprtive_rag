from pathlib import Path

import pytest

from adaptive_rag.routing import depth46_resume as resume
from adaptive_rag.routing.robust432 import save


def fixture(monkeypatch, tmp_path, change_positive):
    qid = "fixture-not-scientific"
    point = {
        "query_id": qid,
        "cohort": "train",
        "candidates": ["positive", "unknown_new"]
        if not change_positive
        else ["unknown_new", "positive"],
        "rrf_scores": [1, 0],
        "scores": [1, 0],
    }
    p = tmp_path / "point.json"
    save(p, point)
    monkeypatch.setattr(resume, "ROOT", tmp_path)
    monkeypatch.setattr(resume.worker, "point_path", lambda *a: p)
    monkeypatch.setattr(resume, "labels", lambda c: {qid: {"positive": 1}})
    old = [{"chunk_id": "positive", "score": 1}, {"chunk_id": "unknown_old", "score": 0}]
    monkeypatch.setattr(resume, "old_record", lambda *a: {"hybrid_rrf": old, "hybrid_rerank": old})
    return point


def test_authorized_amendment_accepts_id_change_with_all_eight_metrics_equal(monkeypatch, tmp_path):
    p = fixture(monkeypatch, tmp_path, False)
    result = resume.check(p)
    assert result["all_endpoint_metrics_equal"]
    assert not result["comparisons"]["hybrid_rrf"]["exact_rank"]
    assert not result["semantic_equivalence_claimed"]


def test_amendment_still_stops_on_metric_change_and_retains_blocker(monkeypatch, tmp_path):
    p = fixture(monkeypatch, tmp_path, True)
    with pytest.raises(ValueError, match="metric mismatch"):
        resume.check(p)
    assert (tmp_path / "blocker.json").exists()
    assert Path(tmp_path / "point.json").exists()
