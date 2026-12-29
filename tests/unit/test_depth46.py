"""Engineering fixtures only: none contribute to scientific metrics."""

import pytest

from adaptive_rag.routing.depth46 import archived_scores, depth_ranking, evaluate, queries
from adaptive_rag.routing.depth46_run import execute


def test_zero_full_prefix_and_suffix():
    ids = [f"d{i:02d}" for i in range(50)]
    scores = list(range(50))
    assert depth_ranking(ids, [], 0) == ids[:10]
    assert depth_ranking(ids, scores, 50) == ids[::-1][:10]
    assert depth_ranking(ids, scores[:5], 5) == ids[:5][::-1] + ids[5:10]
    assert len(set(depth_ranking(ids, scores[:20], 20))) == 10


def test_deterministic_ties_and_short_counter_contract():
    assert depth_ranking(["z", "a", "b"], [0, 0, 0], 5) == ["a", "b", "z"]
    assert depth_ranking(["z", "a"], [1, 0], 50) == ["z", "a"]
    with pytest.raises(ValueError):
        depth_ranking(["a", "a"], [1, 2], 5)
    with pytest.raises(ValueError):
        depth_ranking(["a"], [], 5)


def test_pointwise_archive_requires_full_set():
    candidates = ["b", "a", "c"]
    archived = [
        {"corpus_id": "a", "score": 2},
        {"corpus_id": "b", "score": 1},
        {"corpus_id": "c", "score": 0},
    ]
    assert archived_scores(candidates, archived) == [1, 2, 0]
    with pytest.raises(ValueError):
        archived_scores(candidates, archived[:2])


def test_hand_metrics_unknown_not_explicit_negative():
    m = evaluate(["unknown", "positive", "negative"], {"positive": 1, "negative": 0})
    assert m["ndcg5"] == pytest.approx(1 / __import__("math").log2(3))
    assert m["recall3"] == 1 and m["mrr5"] == 0.5
    assert m["unknown5"] == 1 and m["explicit_negative5"] == 1
    with pytest.raises(ValueError):
        evaluate(["a"], {})


def test_reserved_cohorts_rejected_before_io():
    for cohort in ("test", "audit", "calibration", "production", "other_domain"):
        with pytest.raises(ValueError):
            queries(cohort)


def test_realized_pairs_and_zero_skips(monkeypatch):
    from adaptive_rag.retrieval.core import Hit
    from adaptive_rag.routing import depth46_run

    class Scorer:
        def score(self, query, texts):
            assert query == "question"
            return list(range(len(texts)))

    class Suite:
        chunks = {"a": "textA", "b": "textB"}
        reranker = Scorer()

    monkeypatch.setattr(depth46_run, "generate", lambda *a: [Hit("a", 1), Hit("b", 0)])
    assert execute(Suite(), "question", 0)["reranker_calls"] == 0
    assert execute(Suite(), "question", 50)["reranker_pairs"] == 2
    assert execute(Suite(), "question", 5)["ranking"] == ["b", "a"]
