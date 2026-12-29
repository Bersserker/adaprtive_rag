"""Probe math/availability/strict feature boundary and fold inference tests."""

import numpy as np
import pytest

from adaptive_rag.routing.probe433 import (
    FEATURE_NAMES,
    agreement,
    clean_ranking,
    extract,
    overlap,
    score_stats,
)


def ranking(ids, scores=None):
    return [
        {"chunk_id": doc, "score": float(10 - j) if scores is None else scores[j], "rank": j + 1}
        for j, doc in enumerate(ids)
    ]


def test_score_statistics_and_flat_concentration():
    stats = score_stats(ranking(list(map(str, range(10))), [2.0] * 10))
    np.testing.assert_allclose(stats, [2, 2, 0, 0, 0, 0.1, 0.5, 1, 10])
    stats = score_stats(ranking(list(map(str, range(10)))))
    assert stats[0] == 10 and stats[1] == 5.5 and stats[3] == 1 and stats[4] == 9
    assert stats[5] > 0.1 and stats[6] > 0.5 and stats[7] < 1


def test_overlap_and_rank_agreement_exact_disjoint_reversed():
    a = list(map(str, range(10)))
    assert agreement(a, a)[:5] == [1, 1, 1, 1, 1]
    assert agreement(a, list(map(str, range(10, 20)))) == [0] * 7
    assert agreement(a, a[::-1])[0] == 0
    assert agreement(a, a[::-1])[1:3] == [1, 1]
    with pytest.raises(ValueError):
        overlap(a, a, 20)


def test_no_ground_truth_reranker_or_identity_predictors():
    a = list(map(str, range(10)))
    record = {s: ranking(a) for s in ("bm25", "dense", "hybrid_rrf")}
    baseline = extract(record)
    record.update({"qrels": "forbidden", "hybrid_rerank": [{"score": 999}], "ndcg_at_5": 1})
    record["bm25"][0]["anchor"] = True
    np.testing.assert_array_equal(baseline, extract(record))
    for backend in ("bm25", "dense", "hybrid_rrf"):
        for hit in record[backend]:
            hit["chunk_id"] = "renamed-" + hit["chunk_id"]
    np.testing.assert_array_equal(baseline, extract(record))
    assert len(FEATURE_NAMES) == 38
    assert all("id" not in name.replace("hybrid_rrf", "") for name in FEATURE_NAMES)


def test_no_missing_positions_or_duplicate_ids_allowed():
    with pytest.raises(ValueError):
        clean_ranking(ranking(["x"] * 10))
    with pytest.raises(ValueError):
        clean_ranking(ranking(list(map(str, range(5)))))


def test_concentration_affine_invariant_within_backend():
    ids = list(map(str, range(10)))
    a = score_stats(ranking(ids, list(np.arange(10.0, 0, -1))))
    b = score_stats(ranking(ids, list(np.arange(10.0, 0, -1) * 7 - 20)))
    np.testing.assert_allclose(a[5:], b[5:])


def test_actual_folds_control_and_coverage():
    from adaptive_rag.data.io import read_json
    from adaptive_rag.routing.probe433 import PRIOR, RIDGE, ROOT

    if not (ROOT / "oof.npz").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    d, p = np.load(ROOT / "oof.npz"), np.load(PRIOR / "oof.npz")
    np.testing.assert_array_equal(d["P0_route"], p["B1_route"])
    assert read_json(ROOT / "plans/folds.json") == read_json(RIDGE / "plans/folds.json")
    matrix = np.load(ROOT / "probe_features.npy")
    assert matrix.shape == (3061, 38) and np.isfinite(matrix).all()
    plan = read_json(ROOT / "plans/folds.json")
    groups = np.array(plan["groups"])
    for f in plan["outer"]:
        assert not set(groups[f["train"]]) & set(groups[f["test"]])


def test_completed_checkpoint_never_refits(monkeypatch):
    from adaptive_rag.routing import probe433

    if not (probe433.ROOT / "final_policy.json").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    monkeypatch.setattr(
        probe433, "fit_predict", lambda *args: pytest.fail("Repeated completed fit")
    )
    probe433.run()


def test_saved_models_query_probe_roundtrip():
    from adaptive_rag.data.io import read_jsonl
    from adaptive_rag.routing.probe433 import ROOT
    from adaptive_rag.routing.probe433_inference import ProbeRouter
    from adaptive_rag.routing.robust432 import PRIOR

    if not (ROOT / "final_policy.json").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    ranks = [r["rankings"] for r in read_jsonl(ROOT / "plans/probe_inputs.jsonl")[:2]]
    texts = [q["query_text"] for q in read_jsonl(PRIOR / "datasets/train.jsonl")[:2]]
    vectors = np.load(PRIOR / "features/train_query_embeddings.npy")[:2]
    for family in ("P1", "P2"):
        a, b = (
            ProbeRouter(family).predict(ranks, texts, vectors),
            ProbeRouter(family).predict(ranks, texts, vectors),
        )
        np.testing.assert_array_equal(a["advantage"], b["advantage"])
        np.testing.assert_array_equal(a["strategy_indices"], b["strategy_indices"])
