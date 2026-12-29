"""Independent Stage4.2 scalar checks and exact offline replay; no model execution."""

import argparse
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from PIL import Image

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.diagnostics import ROOT, SOURCE, STRATEGIES, save_json


def close(a, b):
    assert math.isclose(a, b, abs_tol=1e-10, rel_tol=1e-10), (a, b)


def avg(values):
    return sum(values) / len(values)


def ranks(values):
    ordered = sorted(enumerate(values), key=lambda x: x[1])
    result = [0.0] * len(values)
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and ordered[j][1] == ordered[i][1]:
            j += 1
        for k in range(i, j):
            result[ordered[k][0]] = (i + 1 + j) / 2
        i = j
    return result


def corr(a, b):
    a0, b0 = avg(a), avg(b)
    numerator = sum((x - a0) * (y - b0) for x, y in zip(a, b, strict=True))
    denominator = math.sqrt(sum((x - a0) ** 2 for x in a) * sum((y - b0) ** 2 for y in b))
    return numerator / denominator if denominator > 1e-20 else None


def regression_check(row, actual, predicted):
    error = [p - a for p, a in zip(predicted, actual, strict=True)]
    close(row["mae"], avg([abs(e) for e in error]))
    close(row["rmse"], math.sqrt(avg([e * e for e in error])))
    close(row["bias_predicted_minus_actual"], avg(error))
    for key, values in [("actual", actual), ("predicted", predicted)]:
        close(row[key + "_mean"], avg(values))
        close(row[key + "_std"], math.sqrt(avg([(v - avg(values)) ** 2 for v in values])))
    denominator = sum((v - avg(actual)) ** 2 for v in actual)
    if denominator > 1e-20:
        close(row["r2"], 1 - sum(e * e for e in error) / denominator)
    else:
        assert row["r2"] is None
    for key, a, b in [
        ("pearson", actual, predicted),
        ("spearman", ranks(actual), ranks(predicted)),
    ]:
        expected = corr(a, b)
        if expected is None:
            assert row[key] is None
        else:
            close(row[key], expected)


def verify(replay=False):
    plan = read_json(ROOT / "plans/STAGE4_2_PLAN.json")
    assert file_hash(ROOT / "plans/STAGE4_2_PROTOCOL.md") == plan["protocol_sha256"]
    assert file_hash(ROOT / "plans/preservation.json") == plan["preservation_sha256"]
    assert file_hash(SOURCE / "completion.json") == plan["stage41_completion_sha256"]
    assert file_hash(SOURCE / "datasets/validation.jsonl") == plan["validation_sha256"]
    preservation = read_json(ROOT / "plans/preservation.json")
    for name, sha in preservation.items():
        assert file_hash(Path(name)) == sha, name
    rows = read_json(ROOT / "per_query.json")
    result = read_json(ROOT / "metrics.json")
    s = result["summary"]
    original = read_jsonl(SOURCE / "datasets/validation.jsonl")
    assert (
        [r["query_id"] for r in rows] == plan["validation_ids"] == [r["query_id"] for r in original]
    )
    predictions = {
        r["query_id"]: r for r in read_jsonl(SOURCE / "predictions/ridge_all_quality.jsonl")
    }
    choices = read_json(SOURCE / "predictions/routes.json")["ridge_all"]
    actions = Counter()
    checks = 0
    for r, q, choice in zip(rows, original, choices, strict=True):
        assert all(r[k] == q[k] for k in q)
        assert r["chars"] == len(q["query_text"]) and r["words"] == len(
            re.findall(r"\w+", q["query_text"])
        )
        record = read_json(SOURCE / f"datasets/retrieval_records/{r['query_id']}.json")
        actual = {k: record["strategies"][k]["metrics"]["ndcg_at_5"] for k in STRATEGIES}
        p = predictions[r["query_id"]]
        assert choice == max(STRATEGIES, key=lambda k: p[k]) == r["selected_strategy"]
        for k in STRATEGIES:
            close(r["actual_" + k], actual[k])
            close(r["predicted_" + k], p[k])
            checks += 2
            mrr = record["strategies"][k]["metrics"]["mrr_at_10"]
            assert r["anchor_rank_" + k] == (round(1 / mrr) if mrr else None)
        oracle = max(actual.values())
        fixed = actual["hybrid_rerank"]
        selected = actual[choice]
        close(r["oracle_gap"], oracle - fixed)
        close(r["regret"], oracle - selected)
        close(r["delta"], selected - fixed)
        close(r["regret"], r["oracle_gap"] - r["delta"])
        expected = (
            "no_switch"
            if choice == "hybrid_rerank"
            else "beneficial_switch"
            if selected - fixed > 1e-12
            else "harmful_switch"
            if selected - fixed < -1e-12
            else "neutral_switch"
        )
        assert r["switch_class"] == expected
        actions[expected] += 1
        assert r["optimal_set"] == [k for k in STRATEGIES if oracle - actual[k] <= 1e-12]
        assert r["missed_opportunity"] == (oracle - fixed > 1e-12 and oracle - selected > 1e-12)
        assert r["no_switch_missed"] == (choice == "hybrid_rerank" and oracle - fixed > 1e-12)
        assert r["all_zero_at_5"] == (oracle <= 1e-12)
        close(r["actual_best_alternative_gain"], max(actual[k] for k in STRATEGIES[:3]) - fixed)
        close(
            r["predicted_best_alternative_gain"],
            max(p[k] for k in STRATEGIES[:3]) - p["hybrid_rerank"],
        )
        close(r["predicted_selected_gain"], p[choice] - p["hybrid_rerank"])
        checks += 10
    for key in ("oracle_gap", "regret", "delta"):
        mean_key = "mean_gap" if key == "oracle_gap" else "mean_" + key
        sum_key = "sum_gap" if key == "oracle_gap" else "sum_" + key
        close(s[mean_key], avg([r[key] for r in rows]))
        close(s[sum_key], sum(r[key] for r in rows))
    close(s["sum_regret"], s["sum_gap"] - s["sum_delta"])
    close(s["beneficial_gain_sum"], sum(r["delta"] for r in rows if r["delta"] > 0))
    close(s["harmful_loss_sum"], -sum(r["delta"] for r in rows if r["delta"] < 0))
    close(s["recovered_gap"], s["sum_delta"] / s["sum_gap"])
    stage41 = read_json(SOURCE / "metrics.json")["policies"]["ridge_all"]
    close(s["mean_regret"], stage41["mean_regret"])
    close(s["mean_delta"], stage41["ndcg_at_5"] - stage41["fixed"])
    for key, n in actions.items():
        assert s[key + "_n"] == n
    for g in result["groups"]:
        subset = [r for r in rows if str(r[g["dimension"]]) == g["value"]]
        assert g["n"] == len(subset)
        close(g["sum_gap"], sum(r["oracle_gap"] for r in subset))
        close(g["sum_regret"], sum(r["regret"] for r in subset))
        close(g["mean_delta"], avg([r["delta"] for r in subset]))
        checks += 4
    for dim in {g["dimension"] for g in result["groups"]}:
        part = [g for g in result["groups"] if g["dimension"] == dim]
        assert sum(g["n"] for g in part) == len(rows)
        close(sum(g["gap_share"] for g in part), 1)
        close(sum(g["regret_share"] for g in part), 1)
    for r in result["absolute_errors"]:
        regression_check(
            r,
            [q["actual_" + r["strategy"]] for q in rows],
            [q["predicted_" + r["strategy"]] for q in rows],
        )
        checks += 10
    for r in result["relative_errors"]:
        regression_check(
            r,
            [q["actual_" + r["left"]] - q["actual_" + r["right"]] for q in rows],
            [q["predicted_" + r["left"]] - q["predicted_" + r["right"]] for q in rows],
        )
        checks += 10
    for r in result["decision_errors"]:
        regression_check(r, [q[r["target"]] for q in rows], [q[r["prediction"]] for q in rows])
        checks += 10
    for r in result["pairwise_signs"]:
        a = [q["actual_" + r["left"]] - q["actual_" + r["right"]] for q in rows]
        p = [q["predicted_" + r["left"]] - q["predicted_" + r["right"]] for q in rows]
        actual = [x > r["tau"] + 1e-12 for x in a]
        pred = [x > r["tau"] + 1e-12 for x in p]
        counts = Counter((x, y) for x, y in zip(actual, pred, strict=True))
        for key, pair in [
            ("tp", (True, True)),
            ("fp", (False, True)),
            ("fn", (True, False)),
            ("tn", (False, False)),
        ]:
            assert r[key] == counts[pair]
        assert r["tp"] + r["fp"] + r["fn"] + r["tn"] == len(rows)
        checks += 5
    for tau in plan["configuration"]["thresholds"]:
        entries = [r for r in result["transitions"] if r["tau"] == tau]
        close(sum(e["fractional_mass"] for e in entries), len(rows))
        for entry in entries:
            mass = 0.0
            incidence = 0
            for r in rows:
                opt = [k for k in STRATEGIES if r["oracle_score"] - r["actual_" + k] <= tau + 1e-12]
                if r["selected_strategy"] == entry["predicted"] and entry["oracle_member"] in opt:
                    mass += 1 / len(opt)
                    incidence += 1
            close(entry["fractional_mass"], mass)
            assert entry["membership_count"] == incidence
            checks += 2
        sens = next(r for r in result["near_tie_sensitivity"] if r["tau"] == tau)
        assert sens["opportunity_n"] == sum(r["oracle_gap"] > tau + 1e-12 for r in rows)
        assert sens["missed_opportunity_n"] == sum(
            r["oracle_gap"] > tau + 1e-12 and r["regret"] > tau + 1e-12 for r in rows
        )
        assert sens["selected_near_optimal_n"] == sum(r["regret"] <= tau + 1e-12 for r in rows)
        assert sens["no_switch_n"] == actions["no_switch"]
    for r in result["distributions"]:
        ordered = sorted(q[r["variable"]] for q in rows)
        position = (len(rows) - 1) * r["quantile"]
        i = math.floor(position)
        j = math.ceil(position)
        close(r["value"], ordered[i] + (ordered[j] - ordered[i]) * (position - i))
        checks += 1
    figures = read_json(ROOT / "manifests/figures.json")
    for f in figures:
        path = ROOT / f["path"]
        assert file_hash(path) == f["sha256"]
        if path.suffix == ".png":
            with Image.open(path) as im:
                assert all(abs(d - 300) < 0.1 for d in im.info["dpi"])
    for name, sha in read_json(ROOT / "manifests/reports.json").items():
        assert file_hash(ROOT / name) == sha
    replay_files = 0
    if replay:
        env = {
            **os.environ,
            "PYTHONPATH": "src",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        }
        with tempfile.TemporaryDirectory(prefix="stage42-replay-") as tmp:
            subprocess.run(
                [sys.executable, "-m", "adaptive_rag.routing.diagnostics", "--output", tmp],
                check=True,
                capture_output=True,
                env=env,
            )
            names = [
                "metrics.json",
                "per_query.json",
                *[str(p.relative_to(ROOT)) for p in (ROOT / "tables").glob("*.csv")],
            ]
            for name in names:
                assert file_hash(ROOT / name) == file_hash(Path(tmp) / name), name
            replay_files = len(names)
    save_json(
        ROOT / "manifests/verification.json",
        {
            "status": "passed",
            "verified_at": timestamp(),
            "validation_queries": len(rows),
            "protected_files": len(preservation),
            "scalar_checks": checks,
            "exact_replay_files": replay_files,
            "figure_files": len(figures),
            "source_sha256": {
                str(p): file_hash(p)
                for p in Path("src/adaptive_rag/routing").glob("diagnostic*.py")
            },
            "plan_sha256": file_hash(ROOT / "plans/STAGE4_2_PLAN.json"),
            "prior_results_unchanged": True,
            "no_training_retrieval_llm_or_heldout_judgments": True,
            "hold_preserved": True,
        },
    )
    print(
        f"Passed: {len(rows)} queries, {checks} scalar checks, "
        f"{len(preservation)} protected files, replay={replay_files} files"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    verify(args.replay)


if __name__ == "__main__":
    main()
