"""Tiny offline fixture: exercises analysis/serialization without scientific input."""

import copy

import numpy as np

from adaptive_rag.data.io import read_json
from adaptive_rag.routing import depth46_analysis as analysis
from adaptive_rag.routing import depth46_reports as reports
from adaptive_rag.routing import depth46_verify as verifier
from adaptive_rag.routing.robust432 import save


def test_offline_analysis_and_twelve_report_renderers_on_fixture(monkeypatch, tmp_path):
    root = tmp_path / "artifacts"
    prior = tmp_path / "prior"
    docs = tmp_path / "docs"
    docs.mkdir()
    qs = [{"query_id": f"fixture{i}", "source_component": f"fixture_group{i}"} for i in range(3)]
    q = np.array([[0.1, 0.4, 0.5, 0.5, 0.8], [0.8, 0.7, 0.9, 0.8, 0.6], [0, 0, 0, 0, 0]])
    metrics = np.repeat(q[:, :, None], 8, axis=2)
    costs = np.tile([0, 5, 10, 20, 50], (3, 1))
    rows = [
        {"query_id": query["query_id"], "depth": d, "unknown5": 4, "explicit_negative5": 0}
        for query in qs
        for d in (0, 5, 10, 20, 50)
    ]
    (root / "train").mkdir(parents=True)
    np.savez_compressed(
        root / "train/quality.npz",
        quality=metrics,
        pairs=costs,
        query_ids=np.array([q["query_id"] for q in qs]),
    )
    for query in qs:
        save(
            prior / f"retrieval_records/{query['query_id']}.json",
            {"strategies": {"fixture": {"metrics": {"ndcg_at_5": 0.5}}}},
        )
    monkeypatch.setattr(analysis, "ROOT", root)
    monkeypatch.setattr(analysis, "PRIOR", prior)
    monkeypatch.setattr(analysis, "build_quality", lambda c: (qs, metrics, costs, rows))
    monkeypatch.setattr(
        analysis, "qrels", lambda c: {q["query_id"]: {"fixture_doc": 1} for q in qs}
    )
    comparator = analysis.analyze_cohort("train")
    summary = read_json(root / "train/summary.json")
    assert comparator == 2
    assert summary["depth_oracle"]["quality"] == np.max(q, axis=1).mean()
    assert summary["nonmonotone"] == 1
    independent = verifier.independent_objective(q, costs)
    assert np.allclose(independent, np.load(root / "train/dp_objective.npy"))
    for c in ("validation", "freshstack"):
        replica = copy.deepcopy(summary)
        replica["cohort"] = c
        save(root / c / "summary.json", replica)
    runtime = {
        "latency": [
            {
                "depth": d,
                "batch_size": 1,
                "mean_ms": 10 + d,
                "p50_ms": 10 + d,
                "p90_ms": 11 + d,
                "p95_ms": 12 + d,
                "p99_ms": 13 + d,
                "pairs": d * 9,
                "max_vram_allocated_bytes": 100,
                "max_rss_bytes": 200,
            }
            for d in (0, 5, 10, 20, 50)
        ],
        "comparisons": [],
        "compatibility": {"all300_compatible": True, "joint_analysis": "ALLOWED_ALL300"},
    }
    save(root / "benchmark_original/summary.json", runtime)
    save(root / "plans/samples.json", {"benchmark": qs})
    save(
        root / "batch_selection.json", {"selected_batch": 1, "selection": "fixture", "batches": []}
    )
    save(
        root / "decision_gate.json",
        {
            "recommendation": "NO-GO",
            "selected_fixed_depth": 50,
            "fixed_retention": 1.0,
            "fixed_pair_saving": 0.0,
            "oracle_99pct_pair_saving": 0.7,
            "additional_absolute_pair_saving": 0.7,
            "fixed_measured_mean_latency_saving": 0.0,
            "all300_joint_compatible": True,
            "runtime_regime": "fixture",
            "adaptive_reserve_sufficient": True,
        },
    )
    monkeypatch.setattr(reports, "ROOT", root)
    monkeypatch.setattr(reports, "DOCS", docs)
    texts = reports.documents()
    assert len(texts) == 12
    assert all((docs / name).read_text() == text for name, text in texts.items())
    assert "RQ9" in texts["STAGE4_6_NEXT_STEP_PROPOSAL.md"]


def test_independent_metric_reference():
    got = verifier.independent_metrics(["unknown", "positive"], {"positive": 1, "negative": 0})
    assert got["recall5"] == 1 and got["mrr5"] == 0.5
