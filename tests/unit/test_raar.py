"""Synthetic engineering tests; never annotation or scientific performance evidence."""

import numpy as np
import pytest

from adaptive_rag.routing.raar import (
    SPECS,
    actions,
    choose,
    feature_schema,
    model_for,
    threshold_for,
)


def test_actions_and_ties_are_deployable_pointwise():
    np.testing.assert_array_equal(actions([0, 0.5, 1], 0.5), [0, 0, 1])
    np.testing.assert_array_equal(actions([0, 1], "run"), [1, 1])
    np.testing.assert_array_equal(actions([0, 1], "skip"), [0, 0])
    with pytest.raises(ValueError):
        actions([float("nan")], 0)
    with pytest.raises(ValueError):
        actions([0], float("inf"))


def test_threshold_frozen_on_inner_scores_not_online_batch():
    threshold = threshold_for(np.arange(100), 0.25)
    assert threshold == 75
    assert actions([76], threshold)[0] == actions([0, 76, 1000], threshold)[1]
    assert threshold_for([1], 0) == "skip" and threshold_for([1], 1) == "run"


def test_constant_scores_do_not_fabricate_exact_budget():
    threshold = threshold_for(np.ones(100), 0.5)
    assert actions(np.ones(100), threshold).sum() == 0


def test_inner_selection_uses_only_supplied_inner_ids():
    y = np.array([[0, 0, 0.9, 0.9]] * 6 + [[0, 0, 0, 1]] * 2, float)
    scores = np.arange(8, dtype=float)
    ids = np.arange(6)
    folds = [{"test": [0, 1]}, {"test": [2, 3]}, {"test": [4, 5]}]
    a = choose({"M2:10.0": scores}, y, ids, folds)
    y[6:] = 999
    b = choose({"M2:10.0": scores}, y, ids, folds)
    assert a == b and a["selected"]["saving"] == 1


def test_inner_no_feasible_choice_falls_back_to_fixed():
    y = np.array([[0, 0, 0, 1]] * 6, float)
    r = choose({"M2:10.0": np.ones(6)}, y, np.arange(6), [{"test": [0, 1, 2]}, {"test": [3, 4, 5]}])
    assert r["selected"]["threshold"] == "run" and r["selected"]["saving"] == 0


def test_feature_schema_online_availability_and_dimensions():
    schema = feature_schema()
    assert schema["A"]["dimensions"] == 1065 and schema["B"]["dimensions"] == 38
    assert schema["C"]["dimensions"] == 1103 and len(schema["probe"]) == 38
    assert all(f["online"] and "ground truth" in f["leakage"] for f in schema["probe"])


def test_model_space_exactly_seven_small_configurations():
    assert len(SPECS) == 7
    assert model_for("M2:10.0").alpha == 10
    assert model_for("M3:3").max_iter == 100
    assert model_for("M1:0.1").C == 0.1
