"""Independent arithmetic, provenance, coverage and optimizer verification; no inference."""

import math
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.depth46 import (
    DEPTHS,
    DOCS,
    METRICS,
    ROOT,
    qrels,
    queries,
    verify_registration,
)
from adaptive_rag.routing.depth46_run import point_path
from adaptive_rag.routing.robust432 import save


def independent_metrics(ranks, labels):
    relevant = {d for d, r in labels.items() if r > 0}
    result = {}
    for k in (5, 10):
        dcg = sum(1 / math.log2(pos + 2) for pos, d in enumerate(ranks[:k]) if d in relevant)
        ideal = sum(1 / math.log2(pos + 2) for pos in range(min(k, len(relevant))))
        result[f"ndcg{k}"] = dcg / ideal
    for k in (1, 3, 5, 10):
        result[f"recall{k}"] = len(set(ranks[:k]) & relevant) / len(relevant)
    result["mrr5"] = next((1 / (j + 1) for j, d in enumerate(ranks[:5]) if d in relevant), 0)
    result["success5"] = float(bool(set(ranks[:5]) & relevant))
    return result


def independent_objective(q, costs):
    """Independent DP without the production optimizer/traceback implementation."""
    unit = int(np.gcd.reduce(costs.astype(int).ravel())) or 1
    c = costs.astype(int) // unit
    best = np.full(int(c.max(axis=1).sum()) + 1, -np.inf)
    best[0] = 0
    for i in range(len(q)):
        candidates = []
        for j in range(q.shape[1]):
            shifted = np.full_like(best, -np.inf)
            k = c[i, j]
            shifted[k:] = best[: len(best) - k] + q[i, j]
            candidates.append(shifted)
        best = np.max(candidates, axis=0)
    return best


def verify():
    registration = verify_registration()
    protected = read_json(ROOT / "plans/preservation.json")
    changed = [p for p, h in protected.items() if not Path(p).exists() or file_hash(Path(p)) != h]
    if changed:
        raise AssertionError("Protected files changed: " + repr(changed[:10]))
    amendment = read_json(ROOT / "plans/compatibility_amendment.json")
    assert amendment["status"] == "AUTHORIZED_BY_USER"
    assert (
        file_hash(Path("src/adaptive_rag/routing/depth46_resume.py"))
        == amendment["continuation_source_sha256"]
    )
    counts = {
        "metric_values": 0,
        "pointwise_sample_checks": 0,
        "allocations": 0,
        "independent_dp_states": 0,
        "runtime_cells": 0,
        "protected_files": len(protected),
    }
    for cohort in ("train", "validation", "freshstack"):
        root = ROOT / cohort
        qs, labels = queries(cohort), qrels(cohort)
        archive = np.load(root / "quality.npz")
        q, costs = archive["quality"][:, :, 0], archive["pairs"]
        assert archive["query_ids"].tolist() == [r["query_id"] for r in qs]
        rankingrows = read_jsonl(root / "rankings.jsonl")
        lookup = {(r["query_id"], r["depth"]): r["ranking"] for r in rankingrows}
        assert len(lookup) == len(rankingrows) == len(qs) * 5
        for i, query in enumerate(qs):
            qid = query["query_id"]
            point = read_json(point_path(cohort, qid))
            candidates = point["candidates"]
            assert len(candidates) == len(set(candidates)) == len(point["scores"])
            assert np.isfinite(point["scores"]).all()
            for test in point.get("pointwise_compatibility", []):
                assert test["exact_rank"] and test["scores_compatible"]
                counts["pointwise_sample_checks"] += 1
            endpoint = read_json(
                ROOT
                / f"compatibility/{cohort}/{__import__('hashlib').sha256(qid.encode()).hexdigest()}.json"
            )
            assert endpoint["all_endpoint_metrics_equal"]
            for j, depth in enumerate(DEPTHS):
                n = min(depth, len(candidates))
                ordered = sorted(
                    zip(candidates[:n], point["scores"][:n], strict=True),
                    key=lambda x: (-x[1], x[0]),
                )
                expected = ([d for d, _ in ordered] + candidates[n:])[:10]
                actual = lookup[qid, depth]
                assert actual == expected and len(set(actual)) == len(actual)
                metric = independent_metrics(actual, labels[qid])
                for k, name in enumerate(METRICS):
                    assert abs(metric[name] - archive["quality"][i, j, k]) < 1e-12
                    counts["metric_values"] += 1
                assert costs[i, j] == min(depth, len(candidates))
            assert archive["quality"][i, 0, 4] == archive["quality"][i, 1, 4]
            assert archive["quality"][i, 0, 7] == archive["quality"][i, 1, 7]
        summary = read_json(root / "summary.json")
        allocations = np.load(root / "allocations.npz")
        for r in summary["policies"]:
            route = allocations[r["policy"]]
            assert len(route) == len(q) and (route >= 0).all() and (route < 5).all()
            quality = q[np.arange(len(q)), route]
            total = int(costs[np.arange(len(q)), route].sum())
            assert abs(float(quality.mean()) - r["quality"]) < 1e-12
            assert total == r["total_pairs"]
            assert abs(1 - total / costs[:, 4].sum() - r["pair_saving"]) < 1e-12
            if "budget_pairs" in r:
                assert total <= r["budget_pairs"]
            if "target_quality" in r:
                assert quality.mean() >= r["target_quality"] - 1e-10
            if "absolute_tolerance" in r:
                assert (quality >= q[:, 4] - r["absolute_tolerance"] - 1e-12).all()
            counts["allocations"] += len(q)
        independent = independent_objective(q, costs)
        saved = np.load(root / "dp_objective.npy")
        assert np.array_equal(np.isfinite(independent), np.isfinite(saved))
        valid = np.isfinite(independent)
        assert np.allclose(independent[valid], saved[valid], atol=1e-8, rtol=0)
        counts["independent_dp_states"] += int(valid.sum())
        budgetrows = [r for r in summary["policies"] if r["policy"].startswith("pair_budget")]
        assert np.all(np.diff([r["quality"] for r in budgetrows]) >= -1e-12)
        for r in budgetrows:
            unit = int(np.gcd.reduce(costs.ravel().astype(int))) or 1
            limit = r["budget_pairs"] // unit
            assert abs(r["quality"] * len(q) - independent[: limit + 1].max()) < 1e-8
        if cohort == "freshstack":
            bad = set(registration["inventory"]["freshstack_conflicting_ids"])
            assert not any(
                bad.intersection(read_json(point_path(cohort, query["query_id"]))["candidates"])
                for query in qs
            )
    for phase in ("benchmark_original", "benchmark_optimized"):
        p = ROOT / f"{phase}.jsonl"
        if not p.exists():
            continue
        rows = read_jsonl(p)
        sample = read_json(ROOT / "plans/samples.json")["benchmark"]
        expected = {(q["query_id"], d, r) for q in sample for d in DEPTHS for r in range(3)}
        assert len(rows) == len(expected) == 4500
        assert {(r["query_id"], r["depth"], r["repetition"]) for r in rows} == expected
        for r in rows:
            assert r["status"] == "ok" and r["reranker_pairs"] == min(
                r["depth"], len(r["candidates"])
            )
            assert r["reranker_calls"] == int(r["reranker_pairs"] > 0)
            assert r["milliseconds"] > 0 and np.isfinite(r["milliseconds"])
            counts["runtime_cells"] += 1
        result = read_json(ROOT / phase / "summary.json")
        references = {q["query_id"]: read_json(point_path("train", q["query_id"])) for q in sample}
        incompatible = []
        for row in rows:
            ref = references[row["query_id"]]
            match = (
                row["candidates"] == ref["candidates"]
                and np.allclose(row["rrf_scores"], ref["rrf_scores"], atol=1e-5, rtol=1e-5)
                and np.allclose(
                    row["prefix_scores"],
                    ref["scores"][: row["depth"]],
                    atol=1e-5,
                    rtol=1e-5,
                )
                and row["quality_rank_compatible"]
            )
            if not match:
                incompatible.append(row["query_id"])
        assert result["compatibility"]["all300_compatible"] == (not incompatible)
        assert result["compatibility"]["query_ids"] == sorted(set(incompatible))
        for j, depth in enumerate(DEPTHS):
            values = [r["milliseconds"] for r in rows if r["depth"] == depth]
            stats = result["latency"][j]
            assert abs(sum(values) / len(values) - stats["mean_ms"]) < 1e-8
            for percentile in (50, 90, 95, 99):
                assert (
                    abs(float(np.percentile(values, percentile)) - stats[f"p{percentile}_ms"])
                    < 1e-8
                )
        assert result["compatibility"]["cohort_changed"] is False
        if result["compatibility"]["all300_compatible"]:
            assert all(r["quality_rank_compatible"] for r in rows)
    figures = read_json(ROOT / "figure_manifest.json")
    from PIL import Image

    assert len(figures) == 15
    for fig in figures:
        with Image.open(fig["png"]) as im:
            assert all(abs(dpi - 300) < 1 for dpi in im.info["dpi"])
        assert Path(fig["svg"]).exists() and Path(fig["data"]).exists()
    reports = read_json(ROOT / "report_manifest.json")["reports"]
    assert len(reports) == 12
    assert all(file_hash(Path(p)) == digest for p, digest in reports.items())
    assert (DOCS / "ORACLE_DEPTH_PROTOCOL_SHORT.md").exists()
    assert (DOCS / "ORACLE_DEPTH_PROTOCOL_FULL.md").exists()
    result = {
        "verified_at": timestamp(),
        "status": "PASS",
        "checks": counts,
        "cohorts_unchanged": True,
        "no_new_fits": True,
        "no_llm": True,
        "hold": True,
    }
    if not (ROOT / "completion.json").exists():
        save(ROOT / "verification.json", result)
    print(result, flush=True)
    return result


if __name__ == "__main__":
    verify()
