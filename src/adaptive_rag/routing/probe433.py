"""Registered archived first-stage probe extraction and matched-budget crossfit."""

import argparse
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.benefit432b import B_PARAMS, THRESHOLDS, route
from adaptive_rag.routing.robust432 import inputs, save

ROOT = Path("artifacts/stage4_3_3")
PRIOR = Path("artifacts/stage4_3_2b")
RIDGE = Path("artifacts/stage4_3_2a")
DEPTH = 10
PARAMETERS = (3, 5)
BACKENDS = ("bm25", "dense", "hybrid_rrf")
STATS = (
    "max_score",
    "mean_score",
    "std_score",
    "margin_1_2",
    "margin_1_10",
    "softmax_top1_mass",
    "softmax_top5_mass",
    "normalized_entropy",
    "retained_count",
)
AGREEMENT = (
    "overlap5",
    "overlap10",
    "jaccard10",
    "rank_agreement10",
    "common_position_agreement10",
    "common_bm25_mean_rank10",
    "common_dense_mean_rank10",
)
FEATURE_NAMES = (
    [s + ":" + f for s in BACKENDS for f in STATS]
    + list(AGREEMENT)
    + [f"rrf_{s}_overlap{k}" for s in ("bm25", "dense") for k in (5, 10)]
)


def clean_ranking(items, depth=DEPTH):
    if len(items) != depth:
        raise ValueError("Only exact observed ranking depths accepted")
    result = []
    for i, row in enumerate(items, 1):
        if (
            row["rank"] != i
            or not isinstance(row["chunk_id"], str)
            or not np.isfinite(row["score"])
        ):
            raise ValueError("Invalid observed rank/ID/score")
        result.append({"chunk_id": row["chunk_id"], "rank": i, "score": float(row["score"])})
    if len({r["chunk_id"] for r in result}) != depth or any(
        result[i]["score"] < result[i + 1]["score"] for i in range(depth - 1)
    ):
        raise ValueError("Duplicate IDs or unordered observed scores")
    return result


def score_stats(items):
    scores = np.array([r["score"] for r in items], float)
    if len(scores) != DEPTH or not np.isfinite(scores).all():
        raise ValueError("Observed finite Top10 scores required")
    span = scores.max() - scores.min()
    z = (scores - scores.min()) / span if span > 1e-12 else np.zeros(len(scores))
    p = np.exp(z - z.max())
    p /= p.sum()
    return [
        float(scores[0]),
        float(scores.mean()),
        float(scores.std()),
        float(scores[0] - scores[1]),
        float(scores[0] - scores[-1]),
        float(p[0]),
        float(p[:5].sum()),
        float(-np.sum(p * np.log(p)) / np.log(len(p))),
        len(p),
    ]


def overlap(a, b, k):
    if len(a) < k or len(b) < k:
        raise ValueError("Unavailable ranking positions cannot be imputed")
    return len(set(a[:k]) & set(b[:k])) / k


def agreement(a, b):
    k = DEPTH
    ra, rb = ({doc: i for i, doc in enumerate(seq, 1)} for seq in (a, b))
    common, union = set(a) & set(b), set(a) | set(b)
    footrule = sum(abs(ra.get(doc, k + 1) - rb.get(doc, k + 1)) for doc in union)
    position = sum(1 - abs(ra[doc] - rb[doc]) / (k - 1) for doc in sorted(common)) / k
    return [
        overlap(a, b, 5),
        overlap(a, b, 10),
        len(common) / len(union),
        1 - footrule / (k * (k + 1)),
        position,
        np.mean([ra[doc] for doc in sorted(common)]) / k if common else 0.0,
        np.mean([rb[doc] for doc in sorted(common)]) / k if common else 0.0,
    ]


def extract(record):
    """Strict allowlist: reranker/metrics/qrels/source anchors cannot enter features."""
    ranks = {s: clean_ranking(record[s]) for s in BACKENDS}
    ids = {s: [r["chunk_id"] for r in ranks[s]] for s in ranks}
    values = sum([score_stats(ranks[s]) for s in BACKENDS], [])
    values += agreement(ids["bm25"], ids["dense"])
    values += [overlap(ids["hybrid_rrf"], ids[s], k) for s in ("bm25", "dense") for k in (5, 10)]
    array = np.asarray(values, float)
    assert array.shape == (len(FEATURE_NAMES),) and np.isfinite(array).all()
    return array


def register():
    if (ROOT / "plans/registration.json").exists():
        raise ValueError("Already registered; no overwrite")
    previous = read_json(PRIOR / "completion.json")
    for name, digest in previous["output_sha256"].items():
        assert file_hash(PRIOR / name) == digest, name
    qs = read_jsonl(Path("artifacts/stage4_1/datasets/train.jsonl"))
    audit, records = [], []
    for q in qs:
        path = Path("artifacts/stage4_1/datasets/retrieval_records") / (q["query_id"] + ".json")
        source = read_json(path)
        sanitized = {s: clean_ranking(source["strategies"][s]["ranking"]) for s in BACKENDS}
        audit.append(
            {
                "query_id": q["query_id"],
                "source": str(path),
                "sha256": file_hash(path),
                "origin": source["origin"],
                "depths": {s: len(sanitized[s]) for s in BACKENDS},
            }
        )
        records.append({"query_id": q["query_id"], "rankings": sanitized})
    # Audit/sanitization is structural, before extracting any feature-quality results.
    save(
        ROOT / "plans/data_audit.json",
        {
            "queries": len(qs),
            "actual_saved_depth": 10,
            "overlap20": "unavailable; omitted from feature matrix",
            "new_retrieval": 0,
            "new_reranker_inference": 0,
            "provenance": audit,
        },
    )
    from adaptive_rag.data.io import write_jsonl

    write_jsonl(ROOT / "plans/probe_inputs.jsonl", records)
    save(ROOT / "plans/folds.json", read_json(RIDGE / "plans/folds.json"))
    preserve = read_json(PRIOR / "plans/preservation.json")
    for base in (
        PRIOR,
        Path("src/adaptive_rag"),
        Path("tests"),
        Path("docs/routing"),
        Path("configs"),
    ):
        for p in base.rglob("*"):
            if (
                p.is_file()
                and "__pycache__" not in str(p)
                and "probe433" not in p.name
                and "STAGE4_3_3" not in p.name
            ):
                preserve[str(p)] = file_hash(p)
    save(ROOT / "plans/preservation.json", preserve)
    tracked = [
        Path(__file__),
        ROOT / "RETRIEVAL_PROBE_PROTOCOL.md",
        ROOT / "RETRIEVAL_PROBE_FEATURES.md",
        ROOT / "plans/folds.json",
        ROOT / "plans/data_audit.json",
        ROOT / "plans/probe_inputs.jsonl",
        PRIOR / "oof.npz",
        Path("docs/oracle/STAGE3_PLAN.json"),
    ]
    save(
        ROOT / "plans/registration.json",
        {
            "registered_at": timestamp(),
            "feature_names": FEATURE_NAMES,
            "saved_depth": 10,
            "online_parent_depth": 50,
            "new_retrieval": 0,
            "families": ["P0 reused B1", "P1 probe-only", "P2 A2technical+BGE+probe"],
            "dimensions": {"P0": 1065, "P1": len(FEATURE_NAMES), "P2": 1065 + len(FEATURE_NAMES)},
            "model": "same B1 HistGradientBoostingRegressor independent3advantageheads",
            "parameters": B_PARAMS,
            "depths": PARAMETERS,
            "thresholds": THRESHOLDS,
            "budget": {
                "new_bundles": 84,
                "new_head_fits": 252,
                "boosted_stages": 25200,
                "new_preprocessing_fits": 0,
                "reused_P0_head_fits": 126,
            },
            "cv": "exact5outer3inner source-component folds; per-family1SE/safetyinnerselection; no posthoc family fit",
            "statistics": (
                "primary Holm4 P1/P2 vsFixed/P0; secondary Holm2 R1/R2 vsFixed; "
                "pairedcomponentbootstrap2000+signflip10000seed42,CIunadjusted"
            ),
            "success": (
                "deltaFixed>=.02,positive lowerCI; additional-information lowerCI vsP0>0; "
                "latency gate unmeasured HOLD"
            ),
            "secondary": (
                "R1/R2 use only RRF head and main-inner threshold, no extra fit/tuning;2strategy "
                "Oracle potential meaningful ifgap>=.02 and lowerCI>0"
            ),
            "sha256": {str(p): file_hash(p) for p in tracked},
            "hold": True,
        },
    )
    (ROOT / "plans/registered_source.py").write_bytes(Path(__file__).read_bytes())
    print("Registered Train3061, actualTop10, features", len(FEATURE_NAMES), flush=True)


def verify_registration():
    reg = read_json(ROOT / "plans/registration.json")
    for p, sha in reg["sha256"].items():
        assert file_hash(Path(p)) == sha, p
    return reg


def choose(predictions, ids, y, groups, family):
    options, scores = {}, {}
    for depth in PARAMETERS:
        for threshold in THRESHOLDS:
            key = f"{family}:{depth}:{threshold}"
            choice = route(predictions[depth][ids], threshold)
            delta = y[ids, choice] - y[ids, 3]
            means = np.array([delta[groups[ids] == g].mean() for g in sorted(set(groups[ids]))])
            scores[key] = {
                "utility": float(delta.mean()),
                "group_se": float(means.std(ddof=1) / np.sqrt(len(means))),
                "harmful_loss": float(-np.minimum(delta, 0).sum()),
            }
            options[key] = (depth, threshold)
    best = min(scores, key=lambda k: (-scores[k]["utility"], k))
    eligible = [
        k
        for k in scores
        if scores[k]["utility"] >= scores[best]["utility"] - scores[best]["group_se"] - 1e-12
    ]
    selected = min(
        eligible, key=lambda k: (scores[k]["harmful_loss"], -options[k][1], options[k][0], k)
    )
    return options[selected], {
        "selected": selected,
        "best": best,
        "eligible": eligible,
        "scores": scores,
    }


def matrix(phase, j, ids, raw, vectors, probe, family):
    if family == "P1":
        return probe[ids]
    transformer = joblib.load(RIDGE / "fits" / phase / str(j) / "A2_transform.joblib")
    return np.hstack([transformer.transform(raw[ids]), vectors[ids], probe[ids]])


def fit_predict(phase, j, split, y, raw, vectors, probe, configurations):
    out = ROOT / "fits" / phase / str(j)
    out.mkdir(parents=True, exist_ok=True)
    anchor = read_json(next((RIDGE / "fits" / phase / str(j)).glob("A2_*.json")))
    assert anchor["fit_indices"] == split["train"] and anchor["heldout_indices"] == split["test"]
    save(out / "fold.json", {"fit_indices": split["train"], "heldout_indices": split["test"]})
    result = {}
    for family, depths in configurations.items():
        xtr, xte = [
            matrix(phase, j, ids, raw, vectors, probe, family)
            for ids in (split["train"], split["test"])
        ]
        for depth in depths:
            folder = out / f"{family}_{depth}"
            folder.mkdir(exist_ok=True)
            pred = np.zeros((len(split["test"]), 3))
            for s in range(3):
                path = folder / f"head{s}.joblib"
                if path.exists():
                    model = joblib.load(path)
                    assert file_hash(path) == read_json(path.with_suffix(".json"))["model_sha256"]
                else:
                    started = time.monotonic()
                    model = HistGradientBoostingRegressor(max_depth=depth, **B_PARAMS).fit(
                        xtr, y[split["train"], s] - y[split["train"], 3]
                    )
                    temp = path.with_suffix(".tmp")
                    joblib.dump(model, temp)
                    temp.replace(path)
                    save(
                        path.with_suffix(".json"),
                        {
                            "model_sha256": file_hash(path),
                            "family": family,
                            "depth": depth,
                            "strategy_index": s,
                            "feature_dim": xtr.shape[1],
                            "fit_seconds": time.monotonic() - started,
                            "n_iter": model.n_iter_,
                            "timestamp": timestamp(),
                        },
                    )
                pred[:, s] = model.predict(xte) if len(xte) else []
            np.save(folder / "advantage.npy", pred)
            result[(family, depth)] = pred
            print(phase, j, family, depth, "complete", flush=True)
    return result


def inner(phase, splits_, y, raw, vectors, probe, groups):
    pred = {(f, depth): np.full((len(y), 3), np.nan) for f in ("P1", "P2") for depth in PARAMETERS}
    for j, split in enumerate(splits_):
        result = fit_predict(
            phase, j, split, y, raw, vectors, probe, {"P1": PARAMETERS, "P2": PARAMETERS}
        )
        for key in pred:
            pred[key][split["test"]] = result[key]
    ids = np.array(sorted({i for s in splits_ for i in s["test"]}))
    selected, logs = {}, {}
    for family in ("P1", "P2"):
        selected[family], logs[family] = choose(
            {depth: pred[(family, depth)] for depth in PARAMETERS}, ids, y, groups, family
        )
    save(ROOT / "selections" / (phase + ".json"), logs)
    return selected


def run():
    verify_registration()
    if (ROOT / "status.json").exists() and read_json(ROOT / "status.json")[
        "status"
    ] == "fits_completed":
        print("Completed run, no refits")
        return
    qs, y, raw, vectors = inputs()
    records = read_jsonl(ROOT / "plans/probe_inputs.jsonl")
    assert [r["query_id"] for r in records] == [q["query_id"] for q in qs]
    probe = np.stack([extract(r["rankings"]) for r in records])
    np.save(ROOT / "probe_features.npy", probe)
    save(
        ROOT / "feature_schema.json",
        {"names": FEATURE_NAMES, "depth": DEPTH, "contains_ID_predictors": False},
    )
    plan = read_json(ROOT / "plans/folds.json")
    groups = np.array(plan["groups"])
    predictions = {f: np.zeros((len(y), 3)) for f in ("P1", "P2")}
    choices = {f: np.full(len(y), 3) for f in ("P1", "P2", "R1", "R2")}
    selected_all = []
    start = timestamp()
    for outer in plan["outer"]:
        i = outer["fold"]
        te = outer["test"]
        selected = inner(f"outer{i}_inner", outer["inner"], y, raw, vectors, probe, groups)
        selected_all.append(selected)
        result = fit_predict(
            f"outer{i}", 0, outer, y, raw, vectors, probe, {f: [p[0]] for f, p in selected.items()}
        )
        for f, (depth, threshold) in selected.items():
            pred = result[(f, depth)]
            predictions[f][te] = pred
            choices[f][te] = route(pred, threshold)
            choices["R" + f[-1]][te] = np.where(pred[:, 2] > threshold, 2, 3)
        save(
            ROOT / "status.json", {"status": "outer", "completed_folds": i + 1, "started_at": start}
        )
    prior = np.load(PRIOR / "oof.npz")
    np.testing.assert_array_equal(prior["y"], y)
    np.savez_compressed(
        ROOT / "oof.npz",
        y=y,
        fold=prior["fold"],
        P0_advantage=prior["B1_advantage"],
        P0_route=prior["B1_route"],
        **{f + "_advantage": v for f, v in predictions.items()},
        **{f + "_route": v for f, v in choices.items()},
        **{
            k: prior[k]
            for k in prior.files
            if k.endswith("_route") and k not in ("B1_route", "C1_route")
        },
    )
    save(
        ROOT / "oof_membership.json",
        {
            "query_ids": plan["query_ids"],
            "groups": plan["groups"],
            "query_types": [q["query_type"] for q in qs],
            "selected_outer": selected_all,
        },
    )
    selected = inner("final_inner", plan["final_inner"], y, raw, vectors, probe, groups)
    fit_predict(
        "full_train",
        0,
        {"train": list(range(len(y))), "test": []},
        y,
        raw,
        vectors,
        probe,
        {f: [p[0]] for f, p in selected.items()},
    )
    save(
        ROOT / "final_policy.json",
        {"selected": selected, "deployed": False, "independent_evaluation": False},
    )
    save(
        ROOT / "status.json",
        {
            "status": "fits_completed",
            "started_at": start,
            "completed_at": timestamp(),
            "new_head_fits": len(list((ROOT / "fits").rglob("head*.json"))),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["register", "run"])
    args = parser.parse_args()
    with threadpool_limits(limits=4):
        register() if args.action == "register" else run()
