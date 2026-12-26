"""Hand-calculated ranking and pipeline budget invariants."""

import math

import numpy as np
import pytest

from adaptive_rag.retrieval.core import (
    BM25,
    Dense,
    Hit,
    RetrievalSuite,
    normalized,
    rank,
    reciprocal_rank_fusion,
    tokenize,
)


class FixedEncoder:
    def __init__(self, vector):
        self.vector = vector
        self.calls = 0

    def encode(self, texts):
        self.calls += 1
        return np.asarray([self.vector for _ in texts], dtype=np.float32)


def test_technical_tokenization_preserves_identifiers_and_flags():
    assert tokenize("kubectl --dry-run=client apps/v1 foo_bar NodePort") == [
        "kubectl",
        "--dry-run",
        "client",
        "apps/v1",
        "foo_bar",
        "nodeport",
    ]


def test_bm25_matches_hand_calculated_okapi_and_ties():
    model = BM25([{"chunk_id": "z", "text": "alpha alpha beta"}, {"chunk_id": "a", "text": "beta"}])
    expected = math.log(2) * 2 * 2.5 / (2 + 1.5 * (0.25 + 0.75 * 3 / 2))
    result = model.search("alpha", 2)
    assert result[0].chunk_id == "z"
    assert result[0].score == pytest.approx(expected)
    assert result[1].score == 0
    assert model.search("alpha alpha", 1)[0].score == pytest.approx(2 * expected)
    assert [h.chunk_id for h in model.search("unseen", 10)] == ["a", "z"]
    assert model.search("alpha", 2) == BM25.from_state(model.state()).search("alpha", 2)


def test_dense_is_normalized_exact_dot_with_stable_ties_and_fresh_query_embedding():
    encoder = FixedEncoder([1, 0])
    dense = Dense(["b", "a", "c"], np.array([[2, 0], [1, 0], [0, 3]]), encoder)
    assert [h.chunk_id for h in dense.search("q", 3)] == ["a", "b", "c"]
    assert [h.score for h in dense.search("q", 3)] == pytest.approx([1, 1, 0])
    assert encoder.calls == 2
    with pytest.raises(ValueError, match="dimension"):
        Dense(["x"], [[1, 0]], FixedEncoder([1, 0, 0])).search("q", 1)


@pytest.mark.parametrize("scores", [[float("nan")], [float("inf")], [1, 2]])
def test_nonfinite_or_wrong_length_scores_are_not_silently_zeroed(scores):
    with pytest.raises(ValueError, match="Score"):
        rank(["id"], scores, 1)


@pytest.mark.parametrize("vectors", [[[0, 0]], [[float("nan"), 1]], [1, 2]])
def test_invalid_embeddings_fail(vectors):
    with pytest.raises(ValueError):
        normalized(vectors)


def test_rrf_uses_one_based_ranks_unique_union_and_never_raw_score_scale():
    result = reciprocal_rank_fusion(
        [
            [Hit("a", -100), Hit("b", 0)],
            [Hit("b", 100000), Hit("c", 1)],
        ],
        60,
    )
    assert [h.chunk_id for h in result] == ["b", "a", "c"]
    assert result[0].score == pytest.approx(1 / 61 + 1 / 62)
    with pytest.raises(ValueError, match="Duplicate"):
        reciprocal_rank_fusion([[Hit("a", 1), Hit("a", 2)]])


def test_rerank_receives_top_fused_candidates_and_all_strategies_share_chunks():
    chunks = [{"chunk_id": str(i), "text": "alpha " * (i + 1)} for i in range(6)]
    encoder = FixedEncoder([1, 0])
    dense = Dense([c["chunk_id"] for c in chunks], [[1, i + 1] for i in range(6)], encoder)

    class Scorer:
        seen = []

        def score(self, query, texts):
            self.seen = texts
            return [5] * len(texts)

    scorer = Scorer()
    suite = RetrievalSuite(
        chunks,
        BM25(chunks),
        dense,
        scorer,
        {
            "candidate_depth_per_backend": 3,
            "rerank_candidate_depth": 3,
            "rrf_constant": 60,
        },
    )
    fused, _ = suite.search("alpha", "hybrid_rrf", 3)
    reranked, trace = suite.search("alpha", "hybrid_rerank", 2)
    assert scorer.seen == [
        next(c["text"] for c in chunks if c["chunk_id"] == h.chunk_id) for h in fused
    ]
    assert [h.chunk_id for h in reranked] == sorted(h.chunk_id for h in fused)[:2]
    assert trace["reranked"] == 3
    assert encoder.calls == 2
    with pytest.raises(ValueError, match="depth"):
        suite.search("alpha", "dense", 4)
    with pytest.raises(ValueError, match="positive"):
        suite.search("alpha", "bm25", 0)
    with pytest.raises(ValueError, match="known strategy"):
        suite.search("", "dense", 1)
