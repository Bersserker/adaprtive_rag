"""Independent numerical/provenance checks and no-retrieval offline replay."""

import argparse
import csv
import itertools
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.retrieval.core import RetrievalSuite
from adaptive_rag.routing.efficiency44 import (
    BUDGETS,
    RECORDS,
    ROOT,
    STRATEGIES,
    TRAIN,
    verify_registration,
)
from adaptive_rag.routing.robust432 import save


def csv_rows(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def verify(replay=False):
    reg = verify_registration()
    previous = read_json(ROOT / "plans/preservation.json")
    for path, digest in previous.items():
        assert file_hash(Path(path)) == digest, path
    stage3 = read_json(Path("docs/oracle/STAGE3_PLAN.json"))
    for path, digest in stage3["sha256"].items():
        assert file_hash(Path(path)) == digest, path
    assert reg["config"] == read_json(Path("configs/retrieval/bge_m3.json"))
    assert reg["config"]["strategies"] == list(STRATEGIES)
    qs = read_jsonl(TRAIN)
    assert len(qs) == 3061 and all(q["split"] == "train" for q in qs)
    manifest = read_json(ROOT / "benchmark_query_manifest.json")
    sorted_qs = sorted(qs, key=lambda q: q["query_id"])
    perm = np.random.default_rng(42).permutation(3061)
    assert manifest["measurement"] == [sorted_qs[i] for i in perm[:300]]
    assert manifest["warmup"] == [sorted_qs[i] for i in perm[300:320]]
    expected_order = list(
        itertools.product(range(3), [q["query_id"] for q in manifest["measurement"]], STRATEGIES)
    )
    expected_order = [expected_order[i] for i in np.random.default_rng(42).permutation(3600)]
    assert [
        (r["repetition"], r["query_id"], r["strategy_id"]) for r in manifest["execution_schedule"]
    ] == expected_order
    d = np.load(ROOT / "quality_matrix.npz")
    quality = np.array(
        [
            [
                read_json(RECORDS / f"{q['query_id']}.json")["strategies"][s]["metrics"][
                    "ndcg_at_5"
                ]
                for s in STRATEGIES
            ]
            for q in qs
        ]
    )
    np.testing.assert_array_equal(d["quality"], quality)
    assert d["query_ids"].tolist() == [q["query_id"] for q in qs]
    gains = quality[:, 3] - quality[:, 2]
    positive = [(float(gains[i]), qs[i]["query_id"], i) for i in range(len(qs)) if gains[i] > 0]
    positive.sort(key=lambda t: (-t[0], t[1]))
    prefix = np.r_[0, np.cumsum([t[0] for t in positive])]
    budget_rows = csv_rows("call_budget_oracle.csv")
    scalar_checks = int(quality.size)
    for j, row in enumerate(budget_rows):
        budget = BUDGETS[j]
        limit = int(np.floor(budget * len(qs)))
        chosen = [t[2] for t in positive[:limit]]
        expected = np.zeros(len(qs), int)
        expected[chosen] = 1
        np.testing.assert_array_equal(d["budget_routes"][j], expected)
        assert int(row["actual_calls"]) == len(chosen) <= limit
        expected_score = quality[:, 2].mean() + prefix[len(chosen)] / len(qs)
        np.testing.assert_allclose(float(row["ndcg_at_5"]), expected_score, atol=1e-14)
        scalar_checks += len(qs) + 2
    assert all(
        float(a["ndcg_at_5"]) <= float(b["ndcg_at_5"])
        for a, b in zip(budget_rows, budget_rows[1:], strict=False)
    )
    for row in csv_rows("quality_constraints.csv"):
        k = int(row["minimal_calls"])
        target = quality[:, 3].mean() - float(row["epsilon"])
        assert quality[:, 2].mean() + prefix[k] / len(qs) >= target - 1e-14
        assert k == 0 or quality[:, 2].mean() + prefix[k - 1] / len(qs) < target + 1e-14
        scalar_checks += 2
    for row in csv_rows("random_skipping.csv"):
        k = int(row["actual_calls"])
        expected = (1 - k / len(qs)) * quality[:, 2].mean() + k / len(qs) * quality[:, 3].mean()
        np.testing.assert_allclose(
            float(row["analytical_fixed_count_expected"]), expected, atol=1e-15
        )
        b = float(row["budget"])
        np.testing.assert_allclose(
            float(row["analytical_bernoulli_expected"]),
            (1 - b) * quality[:, 2].mean() + b * quality[:, 3].mean(),
            atol=1e-15,
        )
        scalar_checks += 2
    qboot = np.load(ROOT / "quality_bootstrap.npz")
    names = qboot["names"].tolist()
    values = np.column_stack(
        [
            quality,
            quality[:, 2:].max(axis=1),
            quality.max(axis=1),
            *[quality[:, 2] + gains * r for r in d["budget_routes"]],
        ]
    )
    codes, draws = qboot["codes"], qboot["draws"]
    np.testing.assert_array_equal(draws, np.random.default_rng(42).integers(0, 505, (2000, 505)))
    sizes = np.bincount(codes)
    totals = np.array(
        [[values[codes == i, j].sum() for j in range(values.shape[1])] for i in range(505)]
    )
    independently = np.array([totals[draw].sum(axis=0) / sizes[draw].sum() for draw in draws])
    np.testing.assert_allclose(independently, qboot["distributions"], atol=2e-14)
    scalar_checks += independently.size
    result = {
        "status": "passed",
        "verified_at": timestamp(),
        "protected_files_unchanged": len(previous),
        "stage3_registered_hashes_unchanged": True,
        "quality_scalar_checks": scalar_checks,
        "quality_methods": names,
        "hold": True,
    }
    if (ROOT / "worker_completion.json").exists():
        observations = read_jsonl(ROOT / "observations.jsonl")
        assert len(observations) == 3600 and [r["sequence"] for r in observations] == list(
            range(3600)
        )
        lookup = {q["query_id"]: i for i, q in enumerate(manifest["measurement"])}
        t = np.empty((300, 4, 3))
        for r in observations:
            assert r["status"] == "ok" and r["measurement"] == "measured_fixed_warm_query"
            assert r["milliseconds"] > 0
            old = read_json(RECORDS / f"{r['query_id']}.json")["strategies"][r["strategy_id"]][
                "ranking"
            ]
            assert r["rank_compatible"] == (
                [h["chunk_id"] for h in r["ranking"]] == [h["chunk_id"] for h in old]
            )
            assert r["scores_compatible"] == np.allclose(
                [h["score"] for h in r["ranking"]], [h["score"] for h in old], rtol=1e-5, atol=1e-5
            )
            assert r["embedding_calls"] == int(r["strategy_id"] != "bm25")
            assert r["reranker_calls"] == int(r["strategy_id"] == "hybrid_rerank")
            assert r["reranker_pairs"] == 50 * int(r["strategy_id"] == "hybrid_rerank")
            t[lookup[r["query_id"]], STRATEGIES.index(r["strategy_id"]), r["repetition"]] = r[
                "milliseconds"
            ]
        for j, r in enumerate(csv_rows("latency_summary.csv")):
            np.testing.assert_allclose(
                [float(r[k]) for k in ("mean_ms", "p50_ms", "p95_ms", "p99_ms")],
                [t[:, j].mean(), *np.percentile(t[:, j], [50, 95, 99])],
                atol=1e-12,
            )
        lb = np.load(ROOT / "latency_bootstrap.npz")
        np.testing.assert_array_equal(lb["timings"], t)
        for k, draw in enumerate(lb["draws"]):
            idx = np.concatenate([np.flatnonzero(lb["codes"] == g) for g in draw])
            np.testing.assert_allclose(lb["means"][k], t[idx].mean(axis=(0, 2)), atol=1e-12)
            np.testing.assert_allclose(
                lb["p95"][k], np.percentile(t[idx], 95, axis=(0, 2)), atol=1e-12
            )
        comparison_rows = read_json(ROOT / "latency_comparisons.json")["comparisons"]
        for j, (a, b) in enumerate(itertools.combinations(range(4), 2)):
            reconstructed = np.column_stack(
                [
                    lb["means"][:, a] - lb["means"][:, b],
                    lb["means"][:, a] / lb["means"][:, b],
                    lb["p95"][:, a] - lb["p95"][:, b],
                    lb["p95"][:, a] / lb["p95"][:, b],
                ]
            )
            np.testing.assert_allclose(lb["paired_distributions"][j], reconstructed, atol=1e-12)
            for col, key in enumerate(
                ("mean_difference_ms", "mean_ratio", "p95_difference_ms", "p95_ratio")
            ):
                np.testing.assert_allclose(
                    comparison_rows[j][key]["ci95"],
                    np.quantile(reconstructed[:, col], [0.025, 0.975]),
                    atol=1e-12,
                )
        quarantined = {
            r["query_id"]
            for r in observations
            if not r["rank_compatible"] or not r["scores_compatible"]
        }
        cr = read_json(ROOT / "compatibility_report.json")
        assert set(cr["quarantined_query_ids"]) == quarantined
        eb = np.load(ROOT / "estimated_bootstrap.npz")
        assert len(eb["query_ids"]) == 300 - len(quarantined)
        assert not set(eb["query_ids"]) & quarantined
        keep = [
            i for i, q in enumerate(manifest["measurement"]) if q["query_id"] not in quarantined
        ]
        train_lookup = {q["query_id"]: i for i, q in enumerate(qs)}
        joint_y = quality[[train_lookup[manifest["measurement"][i]["query_id"]] for i in keep]]
        for j, r in enumerate(csv_rows("fixed_compatible_frontier.csv")):
            np.testing.assert_allclose(float(r["mean_ms"]), t[keep, j].mean(), atol=1e-12)
            np.testing.assert_allclose(
                float(r["ndcg_at_5_cohort"]), joint_y[:, j].mean(), atol=1e-15
            )
        for j, r in enumerate(csv_rows("quality_cost_frontier.csv")):
            route = eb["routes"][j]
            np.testing.assert_allclose(
                float(r["estimated_mean_ms"]),
                t[keep][np.arange(len(keep)), route].mean(),
                atol=1e-12,
            )
            np.testing.assert_allclose(
                float(r["ndcg_at_5"]), joint_y[np.arange(len(keep)), route].mean(), atol=1e-15
            )
            assert r["measurement"] == "estimated_offline_replay"
        diag = read_jsonl(ROOT / "component_observations.jsonl")
        assert len(diag) == 80 and {r["query_id"] for r in diag} == set(manifest["diagnostic"])
        assert sum(r["span_counts"].get("reranker_gpu_forward", 0) for r in diag) == 1000
        assert sum(r["span_counts"].get("embedding_gpu_forward", 0) for r in diag) == 60
        result.update(
            measured_observations=3600,
            complete_queries=300,
            diagnostic_executions=80,
            compatibility_quarantine_queries=len(quarantined),
            latency_scalar_checks=3600 * 8 + 2000 * 8,
        )
    if replay:
        from adaptive_rag.routing import efficiency44_analysis as analysis
        from adaptive_rag.routing import efficiency44_reports as reports

        with TemporaryDirectory(prefix="stage44-offline-replay-") as temp:
            root = Path(temp)
            for name in (
                "benchmark_query_manifest.json",
                "hardware_manifest.json",
                "run_manifest.json",
                "worker_completion.json",
                "observations.jsonl",
                "component_observations.jsonl",
                "plans/registration.json",
            ):
                if (ROOT / name).exists():
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / name, root / name)
            with (
                patch.object(analysis, "ROOT", root),
                patch.object(
                    RetrievalSuite,
                    "search",
                    side_effect=AssertionError("No retrieval during offline replay"),
                ),
            ):
                analysis.run()
            if (ROOT / "worker_completion.json").exists():
                with (
                    patch.object(reports, "ROOT", root),
                    patch.object(reports, "figures", return_value=[]),
                ):
                    reports.run()
            names = [
                p.name
                for p in root.iterdir()
                if p.suffix in (".csv", ".md", ".json")
                and p.name
                not in (
                    "report_manifest.json",
                    "worker_completion.json",
                    "hardware_manifest.json",
                    "run_manifest.json",
                    "benchmark_query_manifest.json",
                )
            ]
            for name in names:
                assert (root / name).read_bytes() == (ROOT / name).read_bytes(), name
            result["byte_exact_replayed_reports_tables"] = len(names)
    save(ROOT / "verification.json", result)
    print(result, flush=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    verify(parser.parse_args().replay)
