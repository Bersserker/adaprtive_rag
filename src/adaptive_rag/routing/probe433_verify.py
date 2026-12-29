"""Independent archived-signal validation, no-fit prediction and statistical replay."""

import argparse
import csv
import shutil
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.probe433 import (
    FEATURE_NAMES,
    PARAMETERS,
    PRIOR,
    RIDGE,
    ROOT,
    choose,
    verify_registration,
)
from adaptive_rag.routing.robust432 import TechnicalTransform, inputs, mapped, save


def independent_features(record):
    ids, values = {}, []
    for backend in ("bm25", "dense", "hybrid_rrf"):
        ranking = record[backend]
        ids[backend] = [r["chunk_id"] for r in ranking]
        scores = np.array([r["score"] for r in ranking])
        span = scores.max() - scores.min()
        scaled = (scores - scores.min()) / span if span > 1e-12 else np.zeros(10)
        weights = np.exp(scaled - max(scaled))
        weights /= sum(weights)
        values += [
            scores[0],
            np.mean(scores),
            np.std(scores),
            scores[0] - scores[1],
            scores[0] - scores[9],
            weights[0],
            sum(weights[:5]),
            -sum(weights * np.log(weights)) / np.log(10),
            10,
        ]
    a, b = ids["bm25"], ids["dense"]
    sa, sb = set(a), set(b)
    common = sorted(sa & sb)
    ra, rb = {v: i + 1 for i, v in enumerate(a)}, {v: i + 1 for i, v in enumerate(b)}
    values += [
        len(set(a[:5]) & set(b[:5])) / 5,
        len(common) / 10,
        len(common) / len(sa | sb),
        1 - sum(abs(ra.get(v, 11) - rb.get(v, 11)) for v in sa | sb) / 110,
        sum(1 - abs(ra[v] - rb[v]) / 9 for v in common) / 10,
        np.mean([ra[v] for v in common]) / 10 if common else 0,
        np.mean([rb[v] for v in common]) / 10 if common else 0,
    ]
    values += [
        len(set(ids["hybrid_rrf"][:k]) & set(ids[s][:k])) / k
        for s in ("bm25", "dense")
        for k in (5, 10)
    ]
    return values


def report_replay():
    from adaptive_rag.routing import probe433_reports as reports

    names = [
        "comparison.csv",
        "statistics.json",
        "adaptive_reranking.json",
        "feature_coverage.csv",
        "feature_shift.csv",
        "feature_headroom_association.csv",
        "advantage_errors.csv",
        "headroom.csv",
        "oof_predictions.csv",
        "breakdown.csv",
        "execution_cost.json",
        "report_manifest.json",
    ]
    names += read_json(ROOT / "report_manifest.json")["reports"]
    with TemporaryDirectory(prefix="probe433-replay-") as tmp:
        folder = Path(tmp)
        for p in (ROOT / "fits").rglob("*.json"):
            out = folder / p.relative_to(ROOT)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, out)
        shutil.copytree(ROOT / "selections", folder / "selections")
        shutil.copytree(ROOT / "plans", folder / "plans")
        for name in ("oof.npz", "oof_membership.json", "probe_features.npy", "status.json"):
            shutil.copyfile(ROOT / name, folder / name)
        with (
            patch.object(reports, "ROOT", folder),
            patch.object(reports, "figures", lambda *args: None),
        ):
            reports.run()
        for name in names:
            assert (ROOT / name).read_bytes() == (folder / name).read_bytes(), name
    return len(names)


def verify(replay=False):
    verify_registration()
    qs, y, raw, vectors = inputs()
    plan = read_json(ROOT / "plans/folds.json")
    groups = np.array(plan["groups"])
    member = read_json(ROOT / "oof_membership.json")
    d = np.load(ROOT / "oof.npz")
    prior = np.load(PRIOR / "oof.npz")
    assert plan["query_ids"] == member["query_ids"] == [q["query_id"] for q in qs]
    np.testing.assert_array_equal(y, d["y"])
    np.testing.assert_array_equal(y, prior["y"])
    np.testing.assert_array_equal(d["P0_route"], prior["B1_route"])
    np.testing.assert_array_equal(d["P0_advantage"], prior["B1_advantage"])
    probe = np.load(ROOT / "probe_features.npy")
    records = read_jsonl(ROOT / "plans/probe_inputs.jsonl")
    audit = read_json(ROOT / "plans/data_audit.json")["provenance"]
    assert len(records) == len(audit) == len(y) and probe.shape == (3061, 38)
    for i, (row, provenance) in enumerate(zip(records, audit, strict=True)):
        assert row["query_id"] == qs[i]["query_id"] == provenance["query_id"]
        source = read_json(Path(provenance["source"]))
        assert file_hash(Path(provenance["source"])) == provenance["sha256"]
        for backend in ("bm25", "dense", "hybrid_rrf"):
            clean = row["rankings"][backend]
            assert all(set(r) == {"chunk_id", "rank", "score"} for r in clean)
            assert clean == [
                {k: r[k] for k in ("chunk_id", "rank", "score")}
                for r in source["strategies"][backend]["ranking"]
            ]
        np.testing.assert_allclose(
            independent_features(row["rankings"]), probe[i], atol=1e-14, rtol=0
        )
    assert read_json(ROOT / "feature_schema.json")["names"] == FEATURE_NAMES
    cases = []
    seen = np.zeros(len(y), int)
    for f in plan["outer"]:
        assert not set(groups[f["train"]]) & set(groups[f["test"]])
        seen[f["test"]] += 1
        cases += [(f"outer{f['fold']}_inner", j, s) for j, s in enumerate(f["inner"])]
        cases.append((f"outer{f['fold']}", 0, f))
    cases += [("final_inner", j, s) for j, s in enumerate(plan["final_inner"])]
    cases.append(("full_train", 0, {"train": list(range(len(y))), "test": []}))
    np.testing.assert_array_equal(seen, 1)
    heads, values, predictions = 0, 0, {}
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(
                HistGradientBoostingRegressor,
                "fit",
                side_effect=AssertionError("Fit during verification"),
            )
        )
        stack.enter_context(
            patch.object(
                TechnicalTransform,
                "fit",
                side_effect=AssertionError("Preprocessing fit during verification"),
            )
        )
        for phase, j, split in cases:
            tr, te = split["train"], split["test"]
            folder = ROOT / "fits" / phase / str(j)
            assert read_json(folder / "fold.json") == {"fit_indices": tr, "heldout_indices": te}
            if te:
                assert not set(groups[tr]) & set(groups[te])
            transform = joblib.load(RIDGE / "fits" / phase / str(j) / "A2_transform.joblib")
            train_mapped = mapped(raw[tr], "A2")
            lo, hi = np.quantile(train_mapped[:, :11], [0.01, 0.99], axis=0)
            z = np.clip(train_mapped[:, :11], lo, hi)
            np.testing.assert_array_equal(transform.lo, lo)
            np.testing.assert_array_equal(transform.hi, hi)
            np.testing.assert_array_equal(transform.center, np.median(z, axis=0))
            q = np.quantile(z, [0.25, 0.75], axis=0)
            np.testing.assert_array_equal(
                transform.scale, np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0)
            )
            for model_folder in sorted(p for p in folder.iterdir() if p.is_dir()):
                family, depth = model_folder.name.split("_")
                depth = int(depth)
                assert depth in PARAMETERS
                x = (
                    probe[te]
                    if family == "P1"
                    else np.hstack([transform.transform(raw[te]), vectors[te], probe[te]])
                )
                pred = np.empty((len(te), 3))
                for s in range(3):
                    path = model_folder / f"head{s}.joblib"
                    model = joblib.load(path)
                    meta = read_json(path.with_suffix(".json"))
                    assert file_hash(path) == meta["model_sha256"]
                    assert (
                        model.max_depth == depth
                        and model.max_iter == 100
                        and not model.early_stopping
                    )
                    assert model.n_features_in_ == (38 if family == "P1" else 1103)
                    assert (
                        abs(float(model._baseline_prediction[0, 0]) - np.mean(y[tr, s] - y[tr, 3]))
                        < 1e-14
                    )
                    pred[:, s] = model.predict(x) if te else []
                    heads += 1
                np.testing.assert_array_equal(pred, np.load(model_folder / "advantage.npy"))
                values += pred.size
                predictions[(phase, j, family, depth)] = pred
                if phase.startswith("outer") and "_inner" not in phase:
                    np.testing.assert_array_equal(pred, d[family + "_advantage"][te])
        for phase, inners, ids in [
            (f"outer{f['fold']}_inner", f["inner"], f["train"]) for f in plan["outer"]
        ] + [("final_inner", plan["final_inner"], list(range(len(y))))]:
            logs = read_json(ROOT / "selections" / (phase + ".json"))
            for family in ("P1", "P2"):
                pred = {p: np.full((len(y), 3), np.nan) for p in PARAMETERS}
                for j, split in enumerate(inners):
                    for p in PARAMETERS:
                        pred[p][split["test"]] = predictions[(phase, j, family, p)]
                selected, log = choose(pred, np.array(ids), y, groups, family)
                assert log == logs[family]
                if phase != "final_inner":
                    f = int(phase[5:-6])
                    te = plan["outer"][f]["test"]
                    rawpred = d[family + "_advantage"][te]
                    best = rawpred.argmax(1)
                    choice = np.where(rawpred[np.arange(len(te)), best] > selected[1], best, 3)
                    np.testing.assert_array_equal(choice, d[family + "_route"][te])
                    np.testing.assert_array_equal(
                        np.where(rawpred[:, 2] > selected[1], 2, 3),
                        d["R" + family[-1] + "_route"][te],
                    )
                    assert member["selected_outer"][f][family] == list(selected)
                else:
                    assert read_json(ROOT / "final_policy.json")["selected"][family] == list(
                        selected
                    )
    assert heads == 252
    boot = np.load(ROOT / "bootstrap.npz")
    ordered = sorted(set(groups))
    pos = [np.flatnonzero(groups == g) for g in ordered]
    sizes = np.array([len(p) for p in pos])
    draws = np.random.default_rng(42).integers(0, len(pos), (2000, len(pos)))
    np.testing.assert_array_equal(draws, boot["draws"])
    stats = read_json(ROOT / "statistics.json")
    signs = np.random.default_rng(42).choice([-1, 1], (10000, len(pos)))
    for family in ("primary_holm4", "secondary_holm2"):
        rows = stats[family]
        for key, r in rows.items():
            a, b = key.split("__vs__")
            delta = y[np.arange(len(y)), d[a + "_route"]] - y[np.arange(len(y)), d[b + "_route"]]
            sums = np.array([delta[p].sum() for p in pos])
            dist = sums[draws].sum(1) / sizes[draws].sum(1)
            np.testing.assert_array_equal(dist, boot[key])
            np.testing.assert_array_equal(np.quantile(dist, [0.025, 0.975]), r["ci"])
            p = (1 + sum(abs((signs * sums).sum(1) / len(y)) >= abs(delta.mean()) - 1e-12)) / 10001
            assert p == r["unadjusted_sign_flip_p"]
        order = sorted(rows, key=lambda k: rows[k]["unadjusted_sign_flip_p"])
        maximum = 0.0
        for i, k in enumerate(order):
            maximum = max(maximum, min(1.0, (len(order) - i) * rows[k]["unadjusted_sign_flip_p"]))
            assert maximum == rows[k]["holm_adjusted_p"]
    adaptive = read_json(ROOT / "adaptive_reranking.json")
    gap = np.maximum(y[:, 2], y[:, 3]) - y[:, 3]
    assert abs(adaptive["gap"] - gap.mean()) < 1e-15 and adaptive[
        "oracle_skip_without_quality_loss"
    ] == int(np.sum(y[:, 2] >= y[:, 3] - 1e-12))
    for name, value in [
        ("oracle2", np.maximum(y[:, 2], y[:, 3]) - y[:, 3]),
        ("oracle4", y.max(1) - y[:, 3]),
    ]:
        sums = np.array([value[p].sum() for p in pos])
        np.testing.assert_array_equal(sums[draws].sum(1) / sizes[draws].sum(1), boot[name])
    with (ROOT / "comparison.csv").open() as f:
        for r in csv.DictReader(f):
            choice = d[r["policy"] + "_route"]
            selected = y[np.arange(len(y)), choice]
            delta = selected - y[:, 3]
            assert abs(float(r["ndcg5"]) - selected.mean()) < 1e-15
            assert abs(float(r["gross_gain"]) - float(r["gross_loss"]) - delta.mean()) < 1e-15
            assert sum(int(r[k]) for k in ("beneficial", "harmful", "neutral", "no_switch")) == len(
                y
            )
    preserve = read_json(ROOT / "plans/preservation.json")
    for path, sha in preserve.items():
        assert file_hash(Path(path)) == sha, path
    replays = report_replay() if replay else 0
    result = {
        "status": "passed",
        "timestamp": timestamp(),
        "protected_files_unchanged": len(preserve),
        "probe_values_independently_verified": probe.size,
        "head_models_verified": heads,
        "predicted_scalar_values_replayed": values,
        "inner_selections_replayed": 12,
        "paired_comparisons_replayed": 6,
        "control_P0_identical": True,
        "fit_blocked_during_verification": True,
        "byte_exact_report_replay_files": replays,
    }
    save(ROOT / "verification.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    with threadpool_limits(limits=4):
        verify(args.replay)
