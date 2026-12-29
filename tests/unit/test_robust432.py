"""Train-only robust transformations and crossfit contracts."""

import numpy as np
import pytest
from sklearn.preprocessing import StandardScaler

from adaptive_rag.routing.robust432 import (
    TechnicalTransform,
    TextBank,
    grouped,
    mapped,
    ood_distance,
    ood_fit,
    routes,
    select,
)


@pytest.mark.parametrize("variant", ["A0", "A1", "A2"])
def test_transform_finite_empty_and_constant(variant):
    x = np.zeros((10, 41))
    transform = TechnicalTransform(variant).fit(x)
    assert np.isfinite(transform.transform(x)).all()
    assert np.isfinite(transform.transform(np.ones((1, 41)) * 100)).all()


def test_exact_frequency_mapping_and_flags():
    x = np.zeros((1, 41))
    x[0, :11] = [100, 10, 5, 2, 0.02, 4, 3, 2, 1, 2, 20]
    x[0, 11] = 1
    a = mapped(x, "A2")[0]
    assert a[3] == 0.2 and a[5] == 0.04 and a[6] == 0.03
    assert a[2] == 5 and a[4] == 0.02 and a[11] == 1
    assert a[0] == np.log1p(100)
    assert mapped(x, "A1")[0, 2] == 5


def test_no_heldout_preprocessor_effect():
    tr = np.arange(20 * 41).reshape(20, 41).astype(float)
    fit = TechnicalTransform("A1").fit(tr)
    limits = fit.hi.copy()
    fit.transform(np.ones((5, 41)) * 1e10)
    np.testing.assert_array_equal(limits, fit.hi)
    a0 = TechnicalTransform("A0").fit(tr)
    np.testing.assert_allclose(a0.transform(tr), StandardScaler().fit_transform(tr))


def test_group_nested_partition():
    groups = np.repeat(np.arange(20), 3)
    counts = np.zeros(len(groups), int)
    for tr, te in grouped(np.arange(len(groups)), groups, 5):
        assert not set(groups[tr]) & set(groups[te])
        counts[te] += 1
        for a, b in grouped(tr, groups, 3):
            assert set(a) | set(b) == set(tr)
            assert not set(groups[a]) & set(groups[b])
    np.testing.assert_array_equal(counts, 1)


def test_clip_tie_order_and_raw():
    raw = np.array([[2, 3, 0, 0], [-4, -2, -3, -1]])
    np.testing.assert_array_equal(routes(raw), [0, 0])
    np.testing.assert_array_equal(routes(raw, False), [1, 3])


def test_ood_is_unbounded_and_reference_frozen():
    x = np.zeros((20, 41))
    ref = ood_fit(x)
    assert ood_distance(np.ones((1, 41)) * 100, ref)[0] == 100
    assert ref["95"] == 0


def test_text_vocabulary_train_only():
    bank = TextBank().fit(["alpha common", "alpha common"])
    bank.transform(["heldoutunseen common"])
    assert "heldoutunseen" not in bank.word.vocabulary_
    assert bank.transform([]).shape[0] == 0


def test_selection_utility_not_label_accuracy():
    y = np.tile([0.0, 0.9, 0.8, 0.7], (6, 1))
    key, _ = select(
        {"A1:1.0": np.ones(6, int), "A1:10.0": np.zeros(6, int)}, y, np.repeat([0, 1, 2], 2)
    )
    assert key == "A1:1.0"


def test_registered_artifacts_no_group_leakage_and_budget():
    from adaptive_rag.data.io import read_json
    from adaptive_rag.routing.robust432 import ROOT

    if not (ROOT / "oof.npz").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    plan = read_json(ROOT / "plans/folds.json")
    groups = np.array(plan["groups"])
    seen = []
    for fold in plan["outer"]:
        assert not set(groups[fold["train"]]) & set(groups[fold["test"]])
        seen.extend(fold["test"])
    assert sorted(seen) == list(range(3061))
    assert len(list((ROOT / "fits").rglob("A[012]_*.json"))) == 90
    data = np.load(ROOT / "oof.npz")
    assert data["y"].shape == (3061, 4)
    for key in ("A0", "A1", "A2"):
        np.testing.assert_array_equal(routes(data[key + "_pred"]), data[key + "_route"])


def test_portable_query_only_final_candidate_reproducibility():
    from adaptive_rag.data.io import read_jsonl
    from adaptive_rag.routing.robust432 import PRIOR, ROOT
    from adaptive_rag.routing.robust432_inference import RobustRouter

    if not (ROOT / "final_policy.json").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    qs = read_jsonl(PRIOR / "datasets/train.jsonl")[:2]
    vectors = np.load(PRIOR / "features/train_query_embeddings.npy")[:2]
    a = RobustRouter("D1").predict([q["query_text"] for q in qs], vectors)
    b = RobustRouter("D1").predict([q["query_text"] for q in qs], vectors)
    np.testing.assert_array_equal(a["raw_predictions"], b["raw_predictions"])
    assert a["strategies"] == b["strategies"]


def test_completed_resume_never_refits(monkeypatch):
    import sys

    from adaptive_rag.routing import robust432_execute as executor
    from adaptive_rag.routing.robust432 import ROOT

    if not (ROOT / "final_policy.json").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    monkeypatch.setattr(sys, "argv", ["robust432_execute"])
    monkeypatch.setattr(executor, "run", lambda: pytest.fail("Completed run refit"))
    monkeypatch.setattr(executor, "finish", lambda: pytest.fail("Completed final models refit"))
    executor.main()


def test_utility_categories_missed_and_clipping_hand_calculated():
    from adaptive_rag.routing.robust432_reports import clipping, metrics

    y = np.array([[1.0, 0, 0, 0.5], [0, 0, 0, 1.0], [1.0, 1.0, 1.0, 1.0], [1.0, 0, 0, 0.5]])
    choice = np.array([0, 0, 0, 3])
    result = metrics(y, choice, y[:, 3])
    assert (
        result["beneficial"] == result["harmful"] == result["neutral"] == result["no_switch"] == 1
    )
    assert result["missed"] == 1 and result["positive_headroom"] == 2
    c = clipping(np.array([[2.0, 3.0, 0, 0], [1.0, 1.0, 0, 0], [-4.0, -3.0, -2.0, -1.0]]))
    assert c["clipping_created_ties"] == 2 and c["raw_max_ties"] == 1
