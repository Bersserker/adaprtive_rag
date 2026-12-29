"""Offline frozen feature diagnostics; no training, retrieval or quality-selected replay."""

import argparse
import itertools
import json
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import pyarrow.parquet as pq
from scipy import sparse
from scipy.stats import spearmanr, wasserstein_distance

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.routing.features import STRUCTURAL
from adaptive_rag.routing.freshstack_data import STRATEGIES, save
from adaptive_rag.routing.freshstack_evaluate import csv_save

ROOT = Path("artifacts/stage4_3_1")
PRIOR = Path("artifacts/stage4_1")
FRESH = Path("artifacts/stage4_2b_freshstack")
QUANTILES = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]


def preserved():
    expected = read_json(ROOT / "plans/preservation.json")
    for name, sha in expected.items():
        if file_hash(Path(name)) != sha:
            raise ValueError("Protected previous artifact changed: " + name)
    return len(expected)


def reference(a):
    a = np.asarray(a, float)
    if a.ndim != 2 or not np.isfinite(a).all():
        raise ValueError("Finite Train-only matrix required")
    median = np.median(a, axis=0)
    q = np.quantile(a, QUANTILES, axis=0)
    scale = 1.4826 * np.median(abs(a - median), axis=0)
    for fallback in [(q[4] - q[2]) / 1.349, np.std(a, axis=0), np.ones(a.shape[1])]:
        scale = np.where(scale > 1e-12, scale, fallback)
    bins = []
    for col in a.T:
        edges = np.unique(np.quantile(col, np.linspace(0, 1, 11)))
        if len(edges) == 1:
            edges = np.array([edges[0] - 0.5, edges[0] + 0.5])
        bins.append(np.r_[-np.inf, edges, np.inf])
    return {
        "median": median,
        "scale": scale,
        "min": a.min(0),
        "max": a.max(0),
        "q": q,
        "bins": bins,
    }


def distribution(col):
    col = np.asarray(col, float)
    finite = col[np.isfinite(col)]
    out = {
        "n": len(col),
        "nan": int(np.isnan(col).sum()),
        "inf": int(np.isinf(col).sum()),
        "missing": int(np.isnan(col).sum()),
    }
    if not len(finite):
        raise ValueError("No finite observations")
    out.update(
        {
            "mean": float(finite.mean()),
            "std": float(finite.std()),
            "median": float(np.median(finite)),
            "min": float(finite.min()),
            "max": float(finite.max()),
        }
    )
    out.update(
        {
            "q" + str(int(q * 100)): float(v)
            for q, v in zip(QUANTILES, np.quantile(finite, QUANTILES), strict=True)
        }
    )
    return out


def shift_metrics(train, fresh, ref):
    rows = []
    for j in range(train.shape[1]):
        a, b = train[:, j], fresh[:, j]
        pa = np.histogram(a, bins=ref["bins"][j])[0] + 0.5
        pb = np.histogram(b, bins=ref["bins"][j])[0] + 0.5
        pa, pb = pa / pa.sum(), pb / pb.sum()
        rows.append(
            {
                "outside_train_range": float(np.mean((b < ref["min"][j]) | (b > ref["max"][j]))),
                "outside_train_q1_q99": float(np.mean((b < ref["q"][0, j]) | (b > ref["q"][6, j]))),
                "outside_train_q5_q95": float(np.mean((b < ref["q"][1, j]) | (b > ref["q"][5, j]))),
                "wasserstein": float(wasserstein_distance(a, b)),
                "robust_scaled_wasserstein": float(wasserstein_distance(a, b) / ref["scale"][j]),
                "psi": float(np.sum((pb - pa) * np.log(pb / pa))),
                "train_robust_scale": float(ref["scale"][j]),
                "train_constant": bool(np.ptp(a) <= 1e-12),
            }
        )
    return rows


def ties(raw):
    raw = np.asarray(raw, float)
    clipped = np.clip(raw, 0, 1)
    before = np.flatnonzero(raw == raw.max()).tolist()
    after = np.flatnonzero(clipped == clipped.max()).tolist()
    if len(before) > 1:
        category = "raw_exact_tie"
    elif len(after) > 1:
        category = "clipping_created_tie"
    else:
        category = "unique_maximum_not_confidence_claim"
    return {
        "raw_max_set": [STRATEGIES[i] for i in before],
        "clipped_max_set": [STRATEGIES[i] for i in after],
        "raw_tie_size": len(before),
        "clipped_tie_size": len(after),
        "clipping_created": len(before) == 1 and len(after) > 1,
        "all_clipped_one": bool(np.all(clipped == 1)),
        "all_clipped_zero": bool(np.all(clipped == 0)),
        "partial_saturation": bool(
            np.any((raw < 0) | (raw > 1)) and not (np.all(clipped == 0) or np.all(clipped == 1))
        ),
        "order_determined": len(after) > 1,
        "category": category,
        "raw_argmax": STRATEGIES[int(np.argmax(raw))],
        "selected": STRATEGIES[int(np.argmax(clipped))],
    }


def nearest(train, other, self_query=False):
    scores, ids = [], []
    for start in range(0, len(other), 128):
        sims = np.clip(other[start : start + 128] @ train.T, -1, 1)
        if self_query:
            idx = np.arange(len(sims))
            sims[idx, start + idx] = -np.inf
        ix = np.argmax(sims, axis=1)
        scores.extend(sims[np.arange(len(sims)), ix].tolist())
        ids.extend(ix.tolist())
    return np.array(scores), np.array(ids)


def duplicate_audit(rows):
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(str(row["_id"]), []).append((i, row))
    out = []
    for cid, values in groups.items():
        if len(values) < 2:
            continue
        texts = [text_hash(v["text"]) for _, v in values]
        metadata = [
            text_hash(json.dumps(v.get("metadata"), sort_keys=True, ensure_ascii=False))
            for _, v in values
        ]
        full = [text_hash(json.dumps(v, sort_keys=True, ensure_ascii=False)) for _, v in values]
        out.append(
            {
                "corpus_id": cid,
                "raw_rows": len(values),
                "extra_rows": len(values) - 1,
                "unique_texts": len(set(texts)),
                "unique_metadata": len(set(metadata)),
                "unique_full_records": len(set(full)),
                "identical_full_record_excess": len(values) - len(set(full)),
                "conflicting_text": len(set(texts)) > 1,
                "metadata_only_variants": len(set(full)) > len(set(texts)),
                "text_character_lengths": [len(v["text"]) for _, v in values],
                "same_line_multiset": all(
                    Counter(v["text"].splitlines()) == Counter(values[0][1]["text"].splitlines())
                    for _, v in values
                ),
                "whitespace_normalized_equal": all(
                    " ".join(v["text"].split()) == " ".join(values[0][1]["text"].split())
                    for _, v in values
                ),
                "row_indices": [i for i, _ in values],
                "text_hashes": texts,
                "metadata_hashes": metadata,
                "full_record_hashes": full,
                "official_last_text_sha256": texts[-1],
            }
        )
    return {
        "raw_rows": len(rows),
        "unique_ids": len(groups),
        "extra_rows": len(rows) - len(groups),
        "collisions": out,
        "semantic_ambiguity_blocker": any(r["conflicting_text"] for r in out),
        "status": (
            "No correction/rescoring. Blocker for unambiguous text-version interpretation "
            "of collided IDs; official last-row-wins reproduction remains valid."
        ),
    }


def load_inputs():
    model = joblib.load(PRIOR / "models/ridge_all.joblib")
    train = read_jsonl(PRIOR / "datasets/train.jsonl")
    fresh = read_jsonl(FRESH / "data/inference_queries.jsonl")
    manifest = read_json(PRIOR / "features/manifest.json")
    assert manifest["fit_query_ids"] == [q["query_id"] for q in train]
    assert all(q["split"] == "train" for q in train)
    assert all(set(q) == {"query_id", "query_text"} for q in fresh)
    assert file_hash(PRIOR / "features/feature_bank.joblib") == manifest["bank_sha256"]
    names = model.bank.names(model.mode)
    coef = np.load(PRIOR / "features/ridge_quality_coefficients.npz", allow_pickle=False)
    assert list(coef["feature_names"]) == names
    assert np.array_equal(coef["coefficients"], model.model.coef_)
    te = np.load(PRIOR / "features/train_query_embeddings.npy", allow_pickle=False)
    fe = []
    for q in fresh:
        p = FRESH / "embeddings/queries" / (text_hash(q["query_text"]) + ".npy")
        m = read_json(p.with_suffix(".json"))
        assert m["sha256"] == file_hash(p) and m["query_text_sha256"] == text_hash(q["query_text"])
        assert (
            m["model"] == "BAAI/bge-m3"
            and m["revision"] == "5617a9f61b028005a4858fdac845db406aefb181"
        )
        fe.append(np.load(p, allow_pickle=False))
    fe = np.stack(fe)
    assert te.shape == (3061, 1024) and fe.shape == (203, 1024)
    assert np.isfinite(te).all() and np.isfinite(fe).all()
    assert np.allclose(np.linalg.norm(te, axis=1), 1, atol=1e-5)
    assert np.allclose(np.linalg.norm(fe, axis=1), 1, atol=1e-5)
    # Explicit projections exclude IDs, answer/qrel/source metadata from feature extraction.
    texts = [[q["query_text"] for q in qs] for qs in [train, fresh]]
    matrices = [
        model.bank.transform(t, e, model.mode) for t, e in zip(texts, [te, fe], strict=True)
    ]
    rawtech = [model.bank.tech(t) for t in texts]
    start = len(model.bank.word.vocabulary_) + len(model.bank.char.vocabulary_)
    tech_names = names[start : start + rawtech[0].shape[1]]
    for x, r in zip(matrices, rawtech, strict=True):
        assert x.shape[1] == len(names) == model.model.n_features_in_ == 14233
        assert np.isfinite(x.data).all()
        assert np.allclose(
            x[:, start : start + len(tech_names)].toarray(), model.bank.scaler.transform(r)
        )
    fitted_bank = joblib.load(PRIOR / "features/feature_bank.joblib")
    assert names == fitted_bank.names(model.mode)
    for attr in ["mean_", "scale_", "var_", "n_samples_seen_"]:
        assert np.array_equal(getattr(model.bank.scaler, attr), getattr(fitted_bank.scaler, attr))
    assert np.array_equal(fitted_bank.word.idf_, model.bank.word.idf_)
    assert fitted_bank.word.vocabulary_ == model.bank.word.vocabulary_
    assert np.array_equal(fitted_bank.char.idf_, model.bank.char.idf_)
    assert fitted_bank.char.vocabulary_ == model.bank.char.vocabulary_
    assert np.allclose(rawtech[0].mean(0), model.bank.scaler.mean_, atol=1e-10)
    assert np.allclose(rawtech[0].var(0), model.bank.scaler.var_, atol=1e-10)
    return model, train, fresh, [te, fe], matrices, rawtech, tech_names, names


def run(output=ROOT):
    protected = preserved()
    for d in ["tables", "matrices", "extremes", "reports", "figures", "logs"]:
        (output / d).mkdir(parents=True, exist_ok=True)
    model, train, fresh, embeds, matrices, tech, tech_names, names = load_inputs()
    np.savez_compressed(
        output / "matrices/technical.npz", train=tech[0], fresh=tech[1], names=tech_names
    )
    save(
        output / "matrices/membership.json",
        {"train": [q["query_id"] for q in train], "fresh": [q["query_id"] for q in fresh]},
    )
    save(output / "matrices/feature_order.json", names)
    for label, x in zip(["train", "fresh"], matrices, strict=True):
        sparse.save_npz(output / "matrices" / (label + ".npz"), x)
    full_ref = np.empty((4, len(names)))
    for start in range(0, len(names), 256):
        part = matrices[0][:, start : start + 256].toarray()
        full_ref[:, start : start + 256] = np.vstack(
            [part.min(0), part.max(0), np.quantile(part, [0.01, 0.99], axis=0)]
        )
    np.savez_compressed(
        output / "matrices/train_feature_reference.npz",
        minimum=full_ref[0],
        maximum=full_ref[1],
        q1=full_ref[2],
        q99=full_ref[3],
    )
    raw = [model.model.predict(x) for x in matrices]
    routes = {r["query_id"]: r for r in read_jsonl(FRESH / "data/inference_queries.jsonl")}
    stored = read_json(FRESH / "decisions.json")
    by_id = {r["query_id"]: r for r in stored}
    for i, q in enumerate(fresh):
        r = by_id[q["query_id"]]
        assert np.allclose(raw[1][i], [r["raw_predicted_" + s] for s in STRATEGIES], atol=1e-10)
        assert np.allclose(
            np.clip(raw[1][i], 0, 1), [r["predicted_" + s] for s in STRATEGIES], atol=1e-10
        )
        assert ties(raw[1][i])["selected"] == r["selected_strategy"]
    del routes
    scaleds = [model.bank.scaler.transform(r) for r in tech]
    stats, shifts = [], []
    ref = reference(tech[0])
    save(output / "train_reference.json", {k: v.tolist() for k, v in ref.items() if k != "bins"})
    np.savez_compressed(
        output / "train_reference_bins.npz", **{str(i): b for i, b in enumerate(ref["bins"])}
    )
    for space, values in [("raw_technical", tech), ("frozen_scaled_technical", scaleds)]:
        for label, a in zip(["train", "fresh"], values, strict=True):
            for name, col in zip(tech_names, a.T, strict=True):
                stats.append(
                    {"dataset": label, "space": space, "feature": name, **distribution(col)}
                )
        rr = reference(values[0])
        for name, valueshift in zip(tech_names, shift_metrics(*values, rr), strict=True):
            shifts.append({"space": space, "feature": name, **valueshift})
    aggregate = []
    for label, _x, e, qs in zip(["train", "fresh"], matrices, embeds, [train, fresh], strict=True):
        words = model.bank.word.transform([q["query_text"] for q in qs])
        chars = model.bank.char.transform([q["query_text"] for q in qs])
        a = {"embedding_l2_norm": np.linalg.norm(e, axis=1)}
        for block, xx, vectorizer in [
            ("word_tfidf", words, model.bank.word),
            ("char_tfidf", chars, model.bank.char),
        ]:
            a[block + "_nnz"] = xx.getnnz(axis=1)
            a[block + "_l2_norm"] = np.sqrt(xx.multiply(xx).sum(axis=1)).A1
            a[block + "_zero_row"] = (xx.getnnz(axis=1) == 0).astype(float)
            a[block + "_oov_fraction"] = np.array(
                [
                    sum(t not in vectorizer.vocabulary_ for t in terms) / len(terms) if terms else 0
                    for terms in map(vectorizer.build_analyzer(), [q["query_text"] for q in qs])
                ]
            )
        aggregate.append(a)
        for name, col in a.items():
            stats.append(
                {"dataset": label, "space": "block_aggregate", "feature": name, **distribution(col)}
            )
    for name in aggregate[0]:
        a, b = [v[name][:, None] for v in aggregate]
        shifts.append(
            {"space": "block_aggregate", "feature": name, **shift_metrics(a, b, reference(a))[0]}
        )
    csv_save(output / "feature_distribution_statistics.csv", stats)
    csv_save(output / "feature_shift_metrics.csv", shifts)
    predrows, tierows = [], []
    for label, qs, rr in zip(["train", "fresh"], [train, fresh], raw, strict=True):
        for q, p in zip(qs, rr, strict=True):
            t = ties(p)
            tierows.append({"dataset": label, "query_id": q["query_id"], **t})
            for s, value in zip(STRATEGIES, p, strict=True):
                predrows.append(
                    {
                        "dataset": label,
                        "query_id": q["query_id"],
                        "strategy": s,
                        "raw_prediction": float(value),
                        "clipped_prediction": float(np.clip(value, 0, 1)),
                        "below_zero": bool(value < 0),
                        "above_one": bool(value > 1),
                        "range_excursion": float(max(-value, value - 1, 0)),
                    }
                )
    csv_save(output / "raw_prediction_diagnostics.csv", predrows)
    csv_save(output / "clipping_ties.csv", tierows)
    replay = []
    for order in itertools.permutations(STRATEGIES):
        choices = [
            next(s for s in order if s in t["clipped_max_set"])
            for t in tierows
            if t["dataset"] == "fresh"
        ]
        base = [t["selected"] for t in tierows if t["dataset"] == "fresh"]
        replay.append(
            {
                "order": list(order),
                "changed_routes": sum(a != b for a, b in zip(choices, base, strict=True)),
                **dict(Counter(choices)),
                "quality_scoring": "not performed",
            }
        )
    csv_save(output / "tables/tie_order_replays.csv", replay)
    # Exact per-coordinate contributions, with no counterfactual routing/quality evaluation.
    x = matrices[1].toarray()
    contributions = x[:, None, :] * model.model.coef_[None, :, :]
    assert np.allclose(contributions.sum(2) + model.model.intercept_, raw[1], atol=1e-10)
    relative = contributions[:, :3] - contributions[:, 3:4]
    assert np.allclose(
        relative.sum(2) + model.model.intercept_[:3] - model.model.intercept_[3],
        raw[1][:, :3] - raw[1][:, 3:4],
        atol=1e-10,
    )
    np.savez_compressed(
        output / "matrices/full_contributions.npz",
        absolute=contributions,
        relative_to_fixed=relative,
        intercept=model.model.intercept_,
        coefficients=model.model.coef_,
    )
    groups = {
        "word_tfidf": np.array([n.startswith("word:") for n in names]),
        "char_tfidf": np.array([n.startswith("char:") for n in names]),
        "embedding": np.array([n.startswith("bge_cls_") for n in names]),
    }
    groups["technical"] = ~np.logical_or.reduce(list(groups.values()))
    indices = {n: i for i, n in enumerate(names)}
    feature_rows, group_rows, extrema = [], [], []
    for i, q in enumerate(fresh):
        extreme = bool(np.any((raw[1][i] < 0) | (raw[1][i] > 1)))
        detail = {
            "query_id": q["query_id"],
            "query_text": q["query_text"],
            "raw_predictions": raw[1][i].tolist(),
            "intercepts": model.model.intercept_.tolist(),
            "technical": [],
            "full_feature_values": {
                "matrix_row": i,
                "sparse_matrix": "matrices/fresh.npz",
                "feature_order": "matrices/feature_order.json",
            },
            "all_feature_contributions": {
                "file": "matrices/full_contributions.npz",
                "row": i,
                "axis_order": "query,strategy,feature",
            },
        }
        for j, name in enumerate(tech_names):
            detail["technical"].append(
                {
                    "feature": name,
                    "raw": float(tech[1][i, j]),
                    "transformed": float(scaleds[1][i, j]),
                    "train_min": float(ref["min"][j]),
                    "train_max": float(ref["max"][j]),
                    "train_q1": float(ref["q"][0, j]),
                    "train_q99": float(ref["q"][6, j]),
                }
            )
        for kind, array, count in [
            ("absolute", contributions, 4),
            ("relative_to_fixed", relative, 3),
        ]:
            for s in range(count):
                selected = set(np.argsort(-abs(array[i, s]), kind="stable")[:10].tolist())
                selected.update(indices[n] for n in tech_names)
                for j in sorted(selected):
                    feature_rows.append(
                        {
                            "query_id": q["query_id"],
                            "target": STRATEGIES[s],
                            "kind": kind,
                            "feature": names[j],
                            "transformed_value": float(x[i, j]),
                            "coefficient": float(
                                model.model.coef_[s, j]
                                - (model.model.coef_[3, j] if kind == "relative_to_fixed" else 0)
                            ),
                            "contribution": float(array[i, s, j]),
                            "extreme_query": extreme,
                        }
                    )
                for group, mask in groups.items():
                    group_rows.append(
                        {
                            "query_id": q["query_id"],
                            "target": STRATEGIES[s],
                            "kind": kind,
                            "group": group,
                            "contribution": float(array[i, s, mask].sum()),
                        }
                    )
        if extreme:
            save(output / "extremes" / (text_hash(q["query_id"])[:24] + ".json"), detail)
            extrema.append(
                {
                    "query_id": q["query_id"],
                    "row": i,
                    "max_excursion": float(
                        np.maximum(np.maximum(-raw[1][i], raw[1][i] - 1), 0).max()
                    ),
                }
            )
    csv_save(output / "feature_contributions.csv", feature_rows)
    csv_save(output / "tables/group_contributions.csv", group_rows)
    csv_save(output / "tables/extreme_queries.csv", extrema)
    # OOD references use Train only and do not read any retrieval quality outcomes.
    sim_train, ids_train = nearest(embeds[0], embeds[0], True)
    sim_fresh, ids_fresh = nearest(embeds[0], embeds[1])
    ood = []
    structural_count = len(STRUCTURAL)
    train_distance = np.sqrt(
        np.mean(
            (
                (tech[0][:, :structural_count] - ref["median"][:structural_count])
                / ref["scale"][:structural_count]
            )
            ** 2,
            axis=1,
        )
    )
    cutoffs = {
        "structural_robust_rms": float(np.quantile(train_distance, 0.95)),
        "embedding_nearest_distance": float(np.quantile(1 - sim_train, 0.95)),
    }
    for label, qs, a, sim, nn, rr in zip(
        ["train", "fresh"],
        [train, fresh],
        tech,
        [sim_train, sim_fresh],
        [ids_train, ids_fresh],
        raw,
        strict=True,
    ):
        z = (a - ref["median"]) / ref["scale"]
        for i, q in enumerate(qs):
            distance = float(np.sqrt(np.mean(z[i, :structural_count] ** 2)))
            t = ties(rr[i])
            ood.append(
                {
                    "dataset": label,
                    "query_id": q["query_id"],
                    "range_violation_count": int(((a[i] < ref["min"]) | (a[i] > ref["max"])).sum()),
                    "q1_q99_exceedance_count": int(
                        ((a[i] < ref["q"][0]) | (a[i] > ref["q"][6])).sum()
                    ),
                    "q5_q95_exceedance_count": int(
                        ((a[i] < ref["q"][1]) | (a[i] > ref["q"][5])).sum()
                    ),
                    "structural_robust_rms": distance,
                    "max_robust_abs_z": float(abs(z[i]).max()),
                    "embedding_nearest_cosine": float(sim[i]),
                    "embedding_nearest_distance": float(1 - sim[i]),
                    "nearest_train_query_id": train[int(nn[i])]["query_id"],
                    "structural_above_train_p95": distance > cutoffs["structural_robust_rms"],
                    "embedding_above_train_p95": 1 - sim[i] > cutoffs["embedding_nearest_distance"],
                    "max_abs_raw_prediction": float(abs(rr[i]).max()),
                    "clipped_values": int(((rr[i] < 0) | (rr[i] > 1)).sum()),
                    "maximal_tie": t["order_determined"],
                    "selected_bm25": t["selected"] == "bm25",
                }
            )
    csv_save(output / "ood_diagnostics.csv", ood)
    save(
        output / "ood_train_cutoffs.json",
        {"reference": "Train only; diagnostic not abstention policy", **cutoffs},
    )
    correlations = []
    fs = [r for r in ood if r["dataset"] == "fresh"]
    for key in [
        "range_violation_count",
        "q1_q99_exceedance_count",
        "structural_robust_rms",
        "embedding_nearest_distance",
    ]:
        for target in ["max_abs_raw_prediction", "clipped_values", "maximal_tie", "selected_bm25"]:
            a, b = np.array([r[key] for r in fs]), np.array([r[target] for r in fs])
            rho = (
                float(spearmanr(a, b).statistic)
                if np.ptp(a.astype(float)) and np.ptp(b.astype(float))
                else None
            )
            correlations.append(
                {
                    "ood_measure": key,
                    "target": target,
                    "spearman": rho,
                    "interpretation": "descriptive, overlapping observations; no causal claim",
                }
            )
    csv_save(output / "tables/ood_associations.csv", correlations)
    audit = duplicate_audit(pq.read_table(FRESH / "raw/corpus.parquet").to_pylist())
    conflicted = {r["corpus_id"] for r in audit["collisions"] if r["conflicting_text"]}
    judgments = [
        r
        for r in read_jsonl(FRESH / "data/native_nugget_qrels.jsonl")
        if r["corpus_id"] in conflicted
    ]
    hits = []
    for p in (FRESH / "rankings").glob("*.json"):
        r = read_json(p)
        for h in r["items"]:
            if h["corpus_id"] in conflicted:
                hits.append(
                    {
                        "query_id": r["query_id"],
                        "strategy": r["strategy_id"],
                        "rank": h["rank"],
                        "corpus_id": h["corpus_id"],
                    }
                )
    audit.update(
        {
            "conflicting_id_native_judgments": len(judgments),
            "conflicting_id_judged_query_count": len({r["query_id"] for r in judgments}),
            "conflicting_id_top50_occurrences": len(hits),
            "conflicting_id_top5_occurrences": sum(r["rank"] <= 5 for r in hits),
        }
    )
    save(output / "duplicate_audit.json", audit)
    csv_save(output / "tables/conflicting_id_retrieved_occurrences.csv", hits)
    summary = {
        "train_n": len(train),
        "fresh_n": len(fresh),
        "dimensions": len(names),
        "technical_dimensions": len(tech_names),
        "protected_files": protected,
        "raw_fresh_min": float(raw[1].min()),
        "raw_fresh_max": float(raw[1].max()),
        "extreme_queries": len(extrema),
        "fresh_ties": dict(Counter(r["category"] for r in tierows if r["dataset"] == "fresh")),
        "fresh_choices": dict(Counter(r["selected"] for r in tierows if r["dataset"] == "fresh")),
        "all_one": sum(r["all_clipped_one"] for r in tierows if r["dataset"] == "fresh"),
        "all_zero": sum(r["all_clipped_zero"] for r in tierows if r["dataset"] == "fresh"),
        "raw_argmax_route_changes": sum(
            r["selected"] != r["raw_argmax"] for r in tierows if r["dataset"] == "fresh"
        ),
        "max_order_changed_routes": max(r["changed_routes"] for r in replay),
        "pipeline": {
            "frozen_model_reproduced": True,
            "bank_scaler_vocab_equal_to_stage41": True,
            "train_scaler_moments_reproduced": True,
            "feature_order_exact": True,
            "all_finite": True,
            "missing_imputation": "none; implicit sparse zeros are valid zeros",
            "no_fit": True,
            "no_forbidden_predictive_fields": True,
        },
        "duplicate_audit": audit,
        "hold": "unchanged",
        "stage432": "proposal_only",
    }
    save(output / "summary.json", summary)
    save(
        output / "run_manifest.json",
        {
            "stage": "4.3.1",
            "completed_at": timestamp(),
            "plan_sha256": file_hash(ROOT / "plans/PLAN.json"),
            "model_sha256": file_hash(PRIOR / "models/ridge_all.joblib"),
            "source_sha256": {
                str(p): file_hash(p) for p in Path("src/adaptive_rag/routing").glob("shift431*.py")
            },
            "inputs": [
                "Stage4.1 Train texts/embeddings/frozen bank+Ridge",
                "Stage4.2B disclosed LangChain inputs/embeddings/routes/raw predictions/raw corpus",
            ],
            "no_new_encoder_forward": True,
            "no_new_retrieval": True,
            "no_fit": True,
            "no_quality_scored_replay": True,
        },
    )
    preserved()
    print(
        json.dumps(
            {
                k: summary[k]
                for k in [
                    "train_n",
                    "fresh_n",
                    "raw_fresh_min",
                    "raw_fresh_max",
                    "fresh_ties",
                    "fresh_choices",
                    "extreme_queries",
                ]
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.output != ROOT and not args.output.resolve().is_relative_to(Path("/tmp")):
        parser.error("Alternative output must be under /tmp")
    run(args.output)
