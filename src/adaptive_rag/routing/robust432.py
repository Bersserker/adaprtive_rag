"""Registered Train-only nested group CV for robust Ridge utility routers."""

import argparse
import json
import time
from pathlib import Path

import joblib
import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.data import STRATEGIES
from adaptive_rag.routing.features import STRUCTURAL
from adaptive_rag.routing.policies import random_route

ROOT = Path("artifacts/stage4_3_2a")
PRIOR = Path("artifacts/stage4_1")
ALPHAS = (1.0, 10.0)
COUNTS = (
    "chars",
    "words",
    "numbers",
    "special",
    "uppercase",
    "hyphens",
    "dots",
    "slashes",
    "bge_tokens",
)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def inputs():
    qs = read_jsonl(PRIOR / "datasets/train.jsonl")
    assert len(qs) == 3061 and all(q["split"] == "train" for q in qs)
    y = np.array(
        [
            [
                read_json(PRIOR / f"datasets/retrieval_records/{q['query_id']}.json")["strategies"][
                    s
                ]["metrics"]["ndcg_at_5"]
                for s in STRATEGIES
            ]
            for q in qs
        ]
    )
    raw = np.load("artifacts/stage4_3_1/matrices/technical.npz")["train"]
    membership = read_json(Path("artifacts/stage4_3_1/matrices/membership.json"))["train"]
    assert membership == [q["query_id"] for q in qs]
    vectors = np.load(PRIOR / "features/train_query_embeddings.npy")
    assert vectors.shape == (len(qs), 1024) and raw.shape == (len(qs), 41)
    return qs, y, raw, vectors


def grouped(indices, groups, n):
    split = GroupKFold(n_splits=n, shuffle=True, random_state=42)
    return [(indices[a], indices[b]) for a, b in split.split(indices, groups=groups[indices])]


def prepare():
    """No fits: register membership, hypotheses, transformations and immutable inputs."""
    if (ROOT / "plans/registration.json").exists():
        raise ValueError("Registration already exists; resume the registered run")
    qs = read_jsonl(PRIOR / "datasets/train.jsonl")
    groups = np.array([q["source_component"] for q in qs])
    idx = np.arange(len(qs))
    folds = []
    for i, (tr, te) in enumerate(grouped(idx, groups, 5)):
        folds.append(
            {
                "fold": i,
                "train": tr.tolist(),
                "test": te.tolist(),
                "inner": [
                    {"train": a.tolist(), "test": b.tolist()} for a, b in grouped(tr, groups, 3)
                ],
            }
        )
    final = [{"train": a.tolist(), "test": b.tolist()} for a, b in grouped(idx, groups, 3)]
    save(
        ROOT / "plans/folds.json",
        {
            "query_ids": [q["query_id"] for q in qs],
            "groups": groups.tolist(),
            "outer": folds,
            "final_inner": final,
        },
    )
    previous = read_json(Path("artifacts/stage4_3_1/plans/preservation.json"))
    for folder in ("artifacts/stage4_3_1", "src/adaptive_rag", "tests", "configs", "docs/routing"):
        for p in Path(folder).rglob("*"):
            if (
                p.is_file()
                and "__pycache__" not in str(p)
                and "robust432" not in p.name
                and "STAGE4_3_2A" not in p.name
            ):
                previous[str(p)] = file_hash(p)
    save(ROOT / "plans/preservation.json", previous)
    files = [
        Path(__file__),
        ROOT / "plans/folds.json",
        ROOT / "ROBUST_ROUTER_PROTOCOL.md",
        ROOT / "ROBUST_FEATURE_TRANSFORMATIONS.md",
        PRIOR / "datasets/train.jsonl",
        PRIOR / "features/train_query_embeddings.npy",
        Path("artifacts/stage4_3_1/matrices/technical.npz"),
    ]
    files += [PRIOR / f"datasets/retrieval_records/{q['query_id']}.json" for q in qs]
    save(
        ROOT / "plans/registration.json",
        {
            "registered_at": timestamp(),
            "hypotheses": [
                "A1/A2 reduce saturation vs honest A0",
                "A1/A2 improve retrieval utility",
                "D1 may reduce harmful switches; fallback benefit not assumed",
            ],
            "train_queries": len(qs),
            "source_components": len(set(groups)),
            "alphas": ALPHAS,
            "ridge": {"solver": "lsqr", "tol": 1e-4, "fit_intercept": True},
            "ridge_fit_budget": 90,
            "scalar_heads_budget": 360,
            "preprocessing_banks": 24,
            "selection": (
                "one group-SE of best query-mean delta utility; minimize gross harmful loss, "
                "prefer alpha10 then A1; D1 base selected among inner-selected A1/A2, "
                "threshold95/99 with same rule, ties prefer99"
            ),
            "statistics": (
                "paired component bootstrap2000 seed42; group sign-flip10000; Holm primary7 and "
                "secondary raw6 separately; unadjusted CIs; exploratory dependent crossfit "
                "inference"
            ),
            "criteria": {
                "minimum_delta": 0.02,
                "positive_ci": True,
                "online_p95_ratio": 1.2,
                "latency_measured": False,
            },
            "sha256": {str(p): file_hash(p) for p in files},
            "exclusions": [
                "Validation",
                "FreshStack evaluation",
                "Test",
                "Audit",
                "Calibration",
                "new retrieval",
                "LLM",
            ],
            "hold": True,
        },
    )
    print("Registered before first fit:", len(qs), len(set(groups)), flush=True)


def mapped(raw, variant):
    x = np.asarray(raw, float).copy()
    if x.ndim != 2 or x.shape[1] != 41 or not np.isfinite(x).all() or (x < 0).any():
        raise ValueError("Finite nonnegative technical41 required")
    ix = {name: j for j, name in enumerate(STRUCTURAL)}
    if variant == "A1":
        for name in COUNTS:
            x[:, ix[name]] = np.log1p(x[:, ix[name]])
    elif variant == "A2":
        for name in ("numbers",):
            x[:, ix[name]] /= np.maximum(raw[:, ix["words"]], 1)
        for name in ("special", "uppercase", "hyphens", "dots", "slashes"):
            x[:, ix[name]] /= np.maximum(raw[:, ix["chars"]], 1)
        for name in ("chars", "words", "bge_tokens"):
            x[:, ix[name]] = np.log1p(x[:, ix[name]])
    elif variant != "A0":
        raise ValueError(variant)
    return x


class TechnicalTransform:
    def __init__(self, variant):
        self.variant = variant

    def fit(self, raw):
        x = mapped(raw, self.variant)
        if self.variant == "A0":
            self.scaler = StandardScaler().fit(x)
        else:
            self.lo, self.hi = np.quantile(x[:, :11], [0.01, 0.99], axis=0)
            z = np.clip(x[:, :11], self.lo, self.hi)
            self.center = np.median(z, axis=0)
            q = np.quantile(z, [0.25, 0.75], axis=0)
            self.scale = np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0)
        return self

    def transform(self, raw):
        x = mapped(raw, self.variant)
        if self.variant == "A0":
            return self.scaler.transform(x)
        x[:, :11] = (np.clip(x[:, :11], self.lo, self.hi) - self.center) / self.scale
        return x


class TextBank:
    def fit(self, texts):
        self.word = TfidfVectorizer(
            ngram_range=(1, 2), max_features=8000, min_df=2, sublinear_tf=True
        ).fit(texts)
        self.char = TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), max_features=8000, min_df=2, sublinear_tf=True
        ).fit(texts)
        return self

    def transform(self, texts):
        if not texts:
            return sparse.csr_matrix((0, len(self.word.vocabulary_) + len(self.char.vocabulary_)))
        return sparse.hstack([self.word.transform(texts), self.char.transform(texts)], format="csr")


def matrix(text_x, technical, vectors):
    return sparse.hstack(
        [text_x, sparse.csr_matrix(technical), sparse.csr_matrix(vectors)], format="csr"
    )


def routes(raw, clipping=True):
    return np.argmax(np.clip(raw, 0, 1) if clipping else raw, axis=1)


def ood_fit(raw):
    x = raw[:, :11]
    center = np.median(x, axis=0)
    q = np.quantile(x, [0.25, 0.75], axis=0)
    scale = np.where(q[1] - q[0] > 1e-12, q[1] - q[0], 1.0)
    distance = np.sqrt(np.mean(((x - center) / scale) ** 2, axis=1))
    return {
        "center": center,
        "scale": scale,
        "95": np.quantile(distance, 0.95),
        "99": np.quantile(distance, 0.99),
    }


def ood_distance(raw, ref):
    return np.sqrt(np.mean(((raw[:, :11] - ref["center"]) / ref["scale"]) ** 2, axis=1))


def select(options, y, groups):
    """Utility selection using inner held-out data only; no outer outcomes."""
    scores = {}
    for key, choice in options.items():
        delta = y[np.arange(len(y)), choice] - y[:, 3]
        grouped_means = np.array([delta[groups == g].mean() for g in sorted(set(groups))])
        scores[key] = {
            "utility": float(delta.mean()),
            "se": float(grouped_means.std(ddof=1) / np.sqrt(len(grouped_means))),
            "harmful_loss": float(-np.minimum(delta, 0).sum()),
        }
    best = min(scores, key=lambda k: (-scores[k]["utility"], k))
    eligible = [
        k
        for k in scores
        if scores[k]["utility"] >= scores[best]["utility"] - scores[best]["se"] - 1e-12
    ]
    selected = min(eligible, key=lambda k: (scores[k]["harmful_loss"], -float(k.split(":")[-1]), k))
    return selected, scores


def verify_registration():
    reg = read_json(ROOT / "plans/registration.json")
    for p, sha in reg["sha256"].items():
        assert file_hash(Path(p)) == sha, p
    return reg


def crossfit(qs, y, raw, vectors, splits, name, variants, alphas):
    predictions = {(v, a): np.full((len(qs), 4), np.nan) for v in variants for a in alphas[v]}
    distances = np.full(len(qs), np.nan)
    flags = {p: np.zeros(len(qs), bool) for p in ("95", "99")}
    for j, split in enumerate(splits):
        tr, te = np.array(split["train"], dtype=int), np.array(split["test"], dtype=int)
        folder = ROOT / "fits" / name / str(j)
        folder.mkdir(parents=True, exist_ok=True)
        bankpath = folder / "text.joblib"
        if bankpath.exists():
            bank = joblib.load(bankpath)
        else:
            bank = TextBank().fit([qs[i]["query_text"] for i in tr])
            joblib.dump(bank, bankpath)
        xt, xe = (bank.transform([qs[i]["query_text"] for i in ids]) for ids in (tr, te))
        ref = ood_fit(raw[tr])
        joblib.dump(ref, folder / "ood.joblib")
        distances[te] = ood_distance(raw[te], ref)
        for p in flags:
            flags[p][te] = distances[te] > ref[p]
        for variant in variants:
            transform = TechnicalTransform(variant).fit(raw[tr])
            joblib.dump(transform, folder / f"{variant}_transform.joblib")
            xtr = matrix(xt, transform.transform(raw[tr]), vectors[tr])
            xte = matrix(xe, transform.transform(raw[te]), vectors[te])
            for alpha in alphas[variant]:
                path = folder / f"{variant}_{alpha}.joblib"
                started = time.monotonic()
                if path.exists():
                    model = joblib.load(path)
                else:
                    model = Ridge(alpha=alpha, solver="lsqr", tol=1e-4, fit_intercept=True).fit(
                        xtr, y[tr]
                    )
                    joblib.dump(model, path)
                pred = model.predict(xte) if len(te) else np.empty((0, 4))
                predictions[(variant, alpha)][te] = pred
                np.save(folder / f"{variant}_{alpha}_heldout.npy", pred)
                save(
                    folder / f"{variant}_{alpha}.json",
                    {
                        "fit_indices": tr.tolist(),
                        "heldout_indices": te.tolist(),
                        "model_sha256": file_hash(path),
                        "shape": list(xtr.shape),
                        "seconds_current_pass": time.monotonic() - started,
                        "created_at": timestamp(),
                    },
                )
                print(name, j, variant, alpha, "done", flush=True)
    return predictions, distances, flags


def inner_selection(preds, flags, ids, y, groups):
    choices, selected, logs = {}, {}, {}
    for v in ("A1", "A2"):
        options = {f"{v}:{a}": routes(preds[(v, a)][ids]) for a in ALPHAS}
        key, stats = select(options, y[ids], groups[ids])
        selected[v] = float(key.split(":")[1])
        choices[key] = options[key]
        logs[v] = {"selected": key, "scores": stats}
    base, stats = select(choices, y[ids], groups[ids])
    base_v, alpha = base.split(":")
    options = {f"D1:{p}": np.where(flags[p][ids], 3, choices[base]) for p in ("95", "99")}
    p, stats_d = select(options, y[ids], groups[ids])
    logs["D1"] = {"base": base, "base_scores": stats, "threshold": p, "scores": stats_d}
    return selected, (base_v, float(alpha), p.split(":")[1]), logs


def run():
    verify_registration()
    qs, y, raw, vectors = inputs()
    groups = np.array([q["source_component"] for q in qs])
    plan = read_json(ROOT / "plans/folds.json")
    allidx = np.arange(len(qs))
    outputs = {v: np.full((len(qs), 4), np.nan) for v in ("A0", "A1", "A2", "D1")}
    policies = {f"fixed_{s}": np.full(len(qs), j) for j, s in enumerate(STRATEGIES)}
    policies.update({k: np.zeros(len(qs), int) for k in ("majority", "train_best_fixed", "D1")})
    policies["random42"] = np.array(
        [STRATEGIES.index(random_route(q["query_text"], 42)) for q in qs]
    )
    distances, abstain, fold_id = np.zeros(len(qs)), np.zeros(len(qs), bool), np.zeros(len(qs), int)
    selections = []
    for f in plan["outer"]:
        i = f["fold"]
        tr, te = np.array(f["train"]), np.array(f["test"])
        preds, _, flags = crossfit(
            qs,
            y,
            raw,
            vectors,
            f["inner"],
            f"outer{i}_inner",
            ("A1", "A2"),
            {v: ALPHAS for v in ("A1", "A2")},
        )
        chosen, d1, log = inner_selection(preds, flags, tr, y, groups)
        save(ROOT / f"selections/outer{i}.json", log)
        pred, dist, ff = crossfit(
            qs,
            y,
            raw,
            vectors,
            [f],
            f"outer{i}",
            ("A0", "A1", "A2"),
            {"A0": [10.0], **{v: [chosen[v]] for v in chosen}},
        )
        for v in ("A0", "A1", "A2"):
            outputs[v][te] = pred[(v, 10.0 if v == "A0" else chosen[v])][te]
        bv, ba, cutoff = d1
        outputs["D1"][te] = pred[(bv, ba)][te]
        abstain[te] = ff[cutoff][te]
        policies["D1"][te] = np.where(abstain[te], 3, routes(outputs["D1"][te]))
        nz = y[tr].max(1) > 1e-12
        counts = np.bincount(y[tr][nz].argmax(1), minlength=4)
        policies["majority"][te] = counts.argmax()
        policies["train_best_fixed"][te] = y[tr].mean(0).argmax()
        distances[te], fold_id[te] = dist[te], i
        selections.append(log)
        save(
            ROOT / "status.json",
            {"stage": "outer", "completed_folds": i + 1, "timestamp": timestamp()},
        )
    for v in ("A0", "A1", "A2"):
        policies[v] = routes(outputs[v])
        policies[v + "_raw"] = routes(outputs[v], False)
    assert all(np.isfinite(p).all() for p in outputs.values())
    np.savez_compressed(
        ROOT / "oof.npz",
        y=y,
        raw_technical=raw,
        fold=fold_id,
        distance=distances,
        abstain=abstain,
        **{k + "_pred": v for k, v in outputs.items()},
        **{k + "_route": v for k, v in policies.items()},
    )
    save(
        ROOT / "oof_membership.json",
        {
            "query_ids": [q["query_id"] for q in qs],
            "groups": groups.tolist(),
            "query_types": [q["query_type"] for q in qs],
        },
    )
    preds, _, flags = crossfit(
        qs,
        y,
        raw,
        vectors,
        plan["final_inner"],
        "final_inner",
        ("A1", "A2"),
        {v: ALPHAS for v in ("A1", "A2")},
    )
    chosen, d1, logs = inner_selection(preds, flags, allidx, y, groups)
    save(ROOT / "selections/final.json", logs)
    # Full-Train deployment candidates, never evaluated outside Train in this stage.
    crossfit(
        qs,
        y,
        raw,
        vectors,
        [{"train": allidx.tolist(), "test": []}],
        "full_train",
        ("A0", "A1", "A2"),
        {"A0": [10.0], **{v: [chosen[v]] for v in chosen}},
    )
    save(
        ROOT / "final_policy.json",
        {
            "A1_alpha": chosen["A1"],
            "A2_alpha": chosen["A2"],
            "D1": {
                "base": d1[0],
                "alpha": d1[1],
                "train_quantile": d1[2],
                "fallback": "hybrid_rerank",
            },
            "output": "clip[0,1] then first argmax",
            "deployment_approved": False,
        },
    )
    save(
        ROOT / "status.json",
        {
            "stage": "fits_completed",
            "ridge_fits": len(list((ROOT / "fits").rglob("A[012]_*.json"))),
            "timestamp": timestamp(),
        },
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["register", "run"])
    args = parser.parse_args()
    with threadpool_limits(limits=4):
        prepare() if args.action == "register" else run()


if __name__ == "__main__":
    main()
