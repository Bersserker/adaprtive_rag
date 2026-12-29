"""Benefit/risk mathematics, missing classes, deterministic policies, split contracts."""

import numpy as np
import pytest

from adaptive_rag.routing.benefit432b import (
    conditional,
    expanded_probability,
    outcomes,
    route,
    utility,
)


def test_utility_formula_and_counterfactual_class_targets():
    p = np.tile([0.5, 0.2, 0.3], (2, 3, 1))
    expected = utility(p, np.array([0.4, 0.2, 0]), np.array([0.1, 0.6, 0]))
    np.testing.assert_allclose(expected, np.tile([0.17, -0.08, 0], (2, 1)))
    np.testing.assert_array_equal(
        outcomes(np.array([-1.0, -1e-13, 0, 1e-13, 0.1])), [2, 1, 1, 1, 0]
    )


def test_missing_outcomes_have_zero_magnitude_and_constant_probability():
    d = np.tile([0.0, 0.5, -0.2], (4, 1))
    stats = conditional(d)
    np.testing.assert_allclose(stats["gain"], [0, 0.5, 0])
    np.testing.assert_allclose(stats["loss"], [0, 0, 0.2])
    p = expanded_probability(None, np.ones((3, 2)), constant=1)
    np.testing.assert_array_equal(p, np.tile([0, 1, 0], (3, 1)))


def test_binary_probability_expansion_class_order():
    class Fake:
        classes_ = np.array([0, 2])

        def predict_proba(self, x):
            return np.tile([0.25, 0.75], (len(x), 1))

    np.testing.assert_array_equal(
        expanded_probability(Fake(), np.zeros((2, 4))), [[0.25, 0, 0.75], [0.25, 0, 0.75]]
    )


def test_deterministic_routes_and_strict_threshold():
    x = np.array([[0.1, 0.1, 0.0], [0, -0.2, -1], [0.02, 0.01, 0], [0.05, 0.06, 0.04]])
    np.testing.assert_array_equal(route(x, 0.02), [0, 3, 3, 1])
    with pytest.raises(ValueError):
        route(np.array([[np.nan, 0, 0]]), 0)


def test_probability_validation():
    with pytest.raises(ValueError):
        utility(np.ones((1, 3, 3)), np.ones(3), np.ones(3))
    with pytest.raises(ValueError):
        utility(np.ones((1, 3)), np.ones(3), np.ones(3))


def test_conditional_stats_do_not_accept_heldout_targets_implicitly():
    training = np.tile([0.2, -0.3, 0], (10, 1))
    heldout = np.ones((10, 3)) * 0.9
    before = conditional(training)
    heldout[:] = -0.9
    after = conditional(training)
    for key in before:
        np.testing.assert_array_equal(before[key], after[key])


def test_synthetic_checkpoint_resume_does_not_repeat_fits(tmp_path, monkeypatch):
    from adaptive_rag.routing import benefit432b as module

    rng = np.random.default_rng(42)
    x = rng.normal(size=(30, 5))
    y = rng.random((30, 4))
    y[:10] = 0.5
    split = {"train": list(range(20)), "test": list(range(20, 30))}
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(
        module, "B_PARAMS", {**module.B_PARAMS, "max_iter": 2, "min_samples_leaf": 2}
    )
    monkeypatch.setattr(module, "features", lambda phase, j, s, r, v: (x[s["train"]], x[s["test"]]))
    params = {"B1": [3], "C1": [1.0]}
    a = module.fit_predict("synthetic", 0, split, x, x, y, params)
    monkeypatch.setattr(
        module.HistGradientBoostingRegressor, "fit", lambda *args: pytest.fail("Repeated fit")
    )
    monkeypatch.setattr(module.LogisticRegression, "fit", lambda *args: pytest.fail("Repeated fit"))
    b = module.fit_predict("synthetic", 0, split, x, x, y, params)
    for key in a:
        np.testing.assert_array_equal(a[key], b[key])
    split["test"] = []
    c = module.fit_predict("synthetic", 0, split, x, x, y, params)
    assert all(value.shape == (0, 3) for value in c.values())


def test_brier_definition_reliability_empty_bins():
    from adaptive_rag.routing.benefit432b_reports import calibration, reliability

    labels = np.zeros((2, 3), int)
    correct = np.tile([1.0, 0, 0], (2, 3, 1))
    wrong = np.tile([0.0, 0, 1], (2, 3, 1))
    result = calibration(correct, wrong, labels)
    assert result["brier"] == 0 and result["prior_brier"] == 2
    bins = reliability(correct, labels, "fixture")
    assert len(bins) == 90
    assert all(r["mean_probability"] is None for r in bins if not r["count"])
    assert sum(r["count"] for r in bins) == 2 * 3 * 3


def test_registered_folds_and_reused_oof_are_identical():
    from adaptive_rag.data.io import read_json
    from adaptive_rag.routing.benefit432b import CONTROL, ROOT

    if not (ROOT / "oof.npz").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    assert read_json(ROOT / "plans/folds.json") == read_json(CONTROL / "plans/folds.json")
    d, previous = np.load(ROOT / "oof.npz"), np.load(CONTROL / "oof.npz")
    np.testing.assert_array_equal(d["y"], previous["y"])
    for key in ("A0_route", "A2_route", "D1_route", "random42_route", "majority_route"):
        np.testing.assert_array_equal(d[key], previous[key])
    groups = np.array(read_json(ROOT / "plans/folds.json")["groups"])
    for fold in read_json(ROOT / "plans/folds.json")["outer"]:
        assert not set(groups[fold["train"]]) & set(groups[fold["test"]])


def test_query_only_saved_final_models_roundtrip_deterministically():
    from adaptive_rag.data.io import read_jsonl
    from adaptive_rag.routing.benefit432b import ROOT
    from adaptive_rag.routing.benefit432b_inference import AdvantageRouter
    from adaptive_rag.routing.robust432 import PRIOR

    if not (ROOT / "final_transform.joblib").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    texts = [q["query_text"] for q in read_jsonl(PRIOR / "datasets/train.jsonl")[:3]]
    vectors = np.load(PRIOR / "features/train_query_embeddings.npy")[:3]
    for family in ("B1", "C1"):
        a, b = (
            AdvantageRouter(family).predict(texts, vectors),
            AdvantageRouter(family).predict(texts, vectors),
        )
        np.testing.assert_array_equal(a["advantage"], b["advantage"])
        assert a["strategies"] == b["strategies"]


def test_completed_checkpoint_never_refits(monkeypatch):
    from adaptive_rag.routing import benefit432b as module

    if not (module.ROOT / "final_policy.json").exists():
        pytest.skip("Scientific Train artifacts unavailable")
    monkeypatch.setattr(
        module, "fit_predict", lambda *args: pytest.fail("Completed research run refit")
    )
    module.run()


def test_inner_selection_ignores_outer_targets():
    from adaptive_rag.routing.benefit432b import SPECS, choose

    rng = np.random.default_rng(42)
    y = rng.random((30, 4))
    groups = np.repeat(np.arange(10), 3)
    ids = np.arange(18)
    preds = {(f, p): rng.normal(size=(30, 3)) * 0.05 for f in SPECS for p in SPECS[f]}
    a = choose(preds, ids, y, groups, "B1")
    y[18:] = 9999
    b = choose(preds, ids, y, groups, "B1")
    assert a == b


def test_fold_features_reject_mismatched_train_membership():
    from adaptive_rag.data.io import read_json
    from adaptive_rag.routing.benefit432b import CONTROL, features

    plan_path = CONTROL / "plans/folds.json"
    if not plan_path.exists():
        pytest.skip("Scientific Train artifacts unavailable")
    wrong = dict(read_json(plan_path)["outer"][0]["inner"][0])
    wrong["train"] = wrong["train"][:-1]
    with pytest.raises(AssertionError):
        features("outer0_inner", 0, wrong, None, None)
