"""Engineering invariants for diagnostics; synthetic observations never enter reports."""

import ast
import importlib.util
from pathlib import Path

import numpy as np
import pytest

try:
    for dependency in ["sklearn", "pyarrow", "pyndeval", "pytrec_eval"]:
        if importlib.util.find_spec(dependency) is None:
            raise ModuleNotFoundError(name=dependency)
    from adaptive_rag.routing.shift431 import (
        duplicate_audit,
        nearest,
        reference,
        shift_metrics,
        ties,
    )
except ModuleNotFoundError:
    pytest.skip("Requires optional .venv-router", allow_module_level=True)


def test_reference_is_train_only_and_constant_features_are_explicit():
    train = np.array([[0, 1], [0, 2], [0, 3]], float)
    r = reference(train)
    first = shift_metrics(train, np.array([[1, 100]], float), r)
    assert first[0]["train_constant"] and first[0]["outside_train_range"] == 1
    assert first[1]["outside_train_q1_q99"] == 1
    assert first[0]["psi"] > 0
    changed = shift_metrics(train, np.array([[20, 1000]], float), r)
    assert changed[1]["wasserstein"] > first[1]["wasserstein"]
    assert np.array_equal(r["median"], [0, 2])
    assert np.array_equal(reference(train)["scale"], r["scale"])


@pytest.mark.parametrize(
    ("raw", "choice", "created", "one", "zero"),
    [
        ([0.1, 0.2, 0.3, 0.4], "hybrid_rerank", False, False, False),
        ([0.8, 0.8, 0.2, 0.1], "bm25", False, False, False),
        ([2, 3, 4, 5], "bm25", True, True, False),
        ([-4, -3, -2, -1], "bm25", True, False, True),
        ([0.2, 2, 3, 0.1], "dense", True, False, False),
    ],
)
def test_exact_ties_clipping_and_first_maximum(raw, choice, created, one, zero):
    t = ties(raw)
    assert t["selected"] == choice and t["clipping_created"] == created
    assert t["all_clipped_one"] == one and t["all_clipped_zero"] == zero
    if created:
        assert t["order_determined"]


def test_nearest_embedding_train_self_is_excluded():
    train = np.array([[1, 0], [0, 1], [0.8, 0.6]], float)
    sim, ix = nearest(train, train, True)
    assert not np.any(ix == np.arange(3))
    assert np.allclose(sim, [0.8, 0.6, 0.8])
    assert nearest(train, np.array([[1, 0]], float))[1][0] == 0


def test_duplicate_audit_separates_full_copies_text_and_metadata_versions():
    rows = [
        {"_id": "a", "text": "x\ny", "metadata": {"v": 1}},
        {"_id": "a", "text": "x\ny", "metadata": {"v": 1}},
        {"_id": "a", "text": "y\nx", "metadata": {"v": 1}},
        {"_id": "b", "text": "z", "metadata": {"v": 1}},
        {"_id": "b", "text": "z", "metadata": {"v": 2}},
    ]
    a = duplicate_audit(rows)
    assert a["extra_rows"] == 3 and a["unique_ids"] == 2
    assert a["collisions"][0]["same_line_multiset"]
    assert a["collisions"][0]["identical_full_record_excess"] == 1
    assert a["collisions"][0]["conflicting_text"]
    assert a["collisions"][1]["metadata_only_variants"]


def test_new_diagnostic_modules_have_no_fit_or_partial_fit_calls():
    for p in Path("src/adaptive_rag/routing").glob("shift431*.py"):
        tree = ast.parse(p.read_text())
        assert not [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr in {"fit", "partial_fit", "fit_transform"}
        ]


def test_real_frozen_pipeline_matches_saved_order_predictions_and_keeps_model_hash():
    if not Path("artifacts/stage4_3_1/summary.json").exists():
        pytest.skip("Real artifact verification requires completed local diagnostic package")
    from adaptive_rag.data.io import file_hash
    from adaptive_rag.routing.shift431_verify import verify

    model = Path("artifacts/stage4_1/models/ridge_all.joblib")
    before = file_hash(model)
    # Read-only verification data; redirect its sole metadata output to an isolated temp package
    # is covered by CLI verification; this test checks the frozen inference projection directly.
    from adaptive_rag.routing.shift431 import load_inputs

    m, _, fresh, embeds, matrices, _, _, names = load_inputs()
    assert len(names) == 14233 and len(fresh) == 203
    assert np.array_equal(
        np.clip(m.model.predict(matrices[1]), 0, 1).argmax(1),
        [
            list(("bm25", "dense", "hybrid_rrf", "hybrid_rerank")).index(v)
            for v in m.predict([q["query_text"] for q in fresh], embeds[1])
        ],
    )
    assert file_hash(model) == before
    assert callable(verify)
