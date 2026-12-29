"""Development membership audit, conservative groups and immutable registration."""

import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp, write_jsonl

ROOT = Path("artifacts/stage4_1")
DATA = Path("data/processed/dev_v1")
PRIOR = Path("artifacts/runs/stage3/stage3-1798322390567674881-a0862018")
STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")


def normalized(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def safe_split(rows, reserved):
    """Page groups, exact normalized queries and conservative lexical near-duplicates."""
    parent = {r["source_group"]: r["source_group"] for r in rows}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        a, b = find(a), find(b)
        parent[max(a, b)] = min(a, b)

    allowed = [r for r in rows if r["source_group"] not in reserved]
    exact, index, seen = {}, defaultdict(list), []
    pairs = []
    for r in sorted(allowed, key=lambda x: x["query_id"]):
        text = normalized(r["query_text"])
        if text in exact:
            other = exact[text]
            union(r["source_group"], other["source_group"])
            pairs.append({"a": other["query_id"], "b": r["query_id"], "reason": "exact_normalized"})
        exact[text] = r
        tokens = set(text.split())
        candidates = set()
        for word in tokens:
            candidates.update(index[word])
        for j in sorted(candidates):
            other, ot = seen[j]
            if (
                min(len(tokens), len(ot)) < 5
                or abs(len(tokens) - len(ot)) > max(len(tokens), len(ot)) * 0.2
            ):
                continue
            similarity = len(tokens & ot) / len(tokens | ot)
            if similarity >= 0.85:
                union(r["source_group"], other["source_group"])
                pairs.append(
                    {
                        "a": other["query_id"],
                        "b": r["query_id"],
                        "reason": "token_jaccard>=0.85",
                        "similarity": similarity,
                    }
                )
        for word in tokens:
            index[word].append(len(seen))
        seen.append((r, tokens))
    val_components = {find(r["source_group"]) for r in allowed if r["split"] == "validation"}
    train, validation, excluded = [], [], []
    for r in rows:
        meta = {k: r[k] for k in ("query_id", "split", "source_group")}
        if r["source_group"] in reserved:
            excluded.append({**meta, "reason": "reserved_calibration_or_audit_group"})
        elif r["split"] == "train" and find(r["source_group"]) in val_components:
            excluded.append({**meta, "reason": "validation_page_or_duplicate_component"})
        else:
            target = train if r["split"] == "train" else validation
            target.append(
                {
                    **{k: r[k] for k in ("query_id", "query_text", "source_group", "query_type")},
                    "source_component": find(r["source_group"]),
                    "split": r["split"],
                }
            )
    for key in ("source_group", "source_component"):
        assert not {r[key] for r in train} & {r[key] for r in validation}
    assert not {normalized(r["query_text"]) for r in train} & {
        normalized(r["query_text"]) for r in validation
    }
    return (
        sorted(train, key=lambda x: x["query_id"]),
        sorted(validation, key=lambda x: x["query_id"]),
        excluded,
        pairs,
    )


def prepare():
    if (ROOT / "plans/STAGE4_1_PLAN.json").exists():
        raise ValueError("Already registered; use registered memberships and resume")
    mapping_path = Path("artifacts/annotation/stage31/coordinator/mapping.jsonl")
    mapping = read_jsonl(mapping_path)
    reserved = {r["source_group"] for r in mapping if r["subset"] in ("calibration", "audit")}
    reserved_ids = {r["query_id"] for r in mapping if r["subset"] in ("calibration", "audit")}
    # Closed judgments/reviewer files are never opened; metadata alone controls exclusion.
    rows = read_jsonl(DATA / "queries.jsonl")
    assert set(r["split"] for r in rows) == {"train", "validation"}
    assert len({r["query_id"] for r in rows}) == len(rows)
    train, validation, excluded, pairs = safe_split(rows, reserved)
    ids = {r["query_id"] for r in train + validation}
    assert not ids & reserved_ids
    for name, result in (("train", train), ("validation", validation), ("excluded", excluded)):
        write_jsonl(ROOT / ("datasets/" + name + ".jsonl"), result)
    original = [{k: r[k] for k in ("query_id", "split", "source_group")} for r in rows]
    write_jsonl(ROOT / "datasets/original_membership.jsonl", original)
    write_jsonl(ROOT / "datasets/duplicate_links.jsonl", pairs)
    groups = {r["query_id"]: r for r in original}
    pilot = read_jsonl(DATA / "pilot/queries.jsonl")
    counts = {
        "original": dict(Counter(r["split"] for r in rows)),
        "train": len(train),
        "validation": len(validation),
        "excluded": dict(Counter(r["reason"] for r in excluded)),
        "original_source_group_overlap": len(
            {r["source_group"] for r in rows if r["split"] == "train"}
            & {r["source_group"] for r in rows if r["split"] == "validation"}
        ),
        "reserved_groups": sorted(reserved),
        "reserved_query_ids": sorted(reserved_ids),
        "pilot_membership": [
            {
                "query_id": r["query_id"],
                "final": "train" if r["query_id"] in {x["query_id"] for x in train} else "excluded",
                "source_group": r["source_group"],
            }
            for r in pilot
        ],
        "calibration_membership": sorted(
            {r["query_id"] for r in mapping if r["subset"] == "calibration"}
        ),
        "audit_membership_metadata_only": sorted(
            {r["query_id"] for r in mapping if r["subset"] == "audit"}
        ),
        "lexical_duplicate_links": len(pairs),
        "paraphrase_limitation": (
            "No certified paraphrase-family IDs in source. Page and exact/Jaccard>=.85 "
            "components are conservative proxies, not semantic guarantees."
        ),
        "final_source_overlap": 0,
        "final_component_overlap": 0,
        "final_exact_query_overlap": 0,
    }
    assert all(q in groups for q in reserved_ids)
    atomic_json(ROOT / "datasets/audit.json", counts)
    source_files = [
        mapping_path,
        DATA / "queries.jsonl",
        DATA / "qrels.jsonl",
        DATA / "chunks.jsonl",
        DATA / "split_manifest.json",
        DATA / "query_lineage.jsonl",
        Path("configs/retrieval/bge_m3.json"),
        Path("configs/retrieval/models.json"),
        Path("docs/oracle/STAGE3_PLAN.json"),
    ]
    files = {str(p): file_hash(p) for p in source_files}
    files.update({str(p): file_hash(p) for p in (ROOT / "datasets").glob("*") if p.is_file()})
    atomic_json(
        ROOT / "manifests/dataset.json",
        {"created_at": timestamp(), "hashes": files, "counts": counts},
    )
    preservation = {}
    for base in (
        Path("artifacts/annotation"),
        Path("artifacts/oracle_sensitivity"),
        Path("artifacts/runs/stage3"),
    ):
        for p in base.rglob("*"):
            if p.is_file():
                preservation[str(p)] = file_hash(p)
    for p in (Path("uv.lock"), Path(".env"), *Path("src/adaptive_rag/retrieval").glob("*.py")):
        preservation[str(p)] = file_hash(p)
    atomic_json(ROOT / "manifests/preservation.json", preservation)
    print(
        {
            k: counts[k]
            for k in (
                "original",
                "train",
                "validation",
                "excluded",
                "original_source_group_overlap",
                "lexical_duplicate_links",
            )
        }
    )


def register():
    plan_path = ROOT / "plans/STAGE4_1_PLAN.json"
    if plan_path.exists():
        raise ValueError("Frozen plan exists")
    configs = {
        "features": {
            "query_only": True,
            "structural_technical_linguistic": True,
            "tokenizer": "pinned BGE-M3 local fast tokenizer",
            "word_ngrams": [1, 2],
            "character_ngrams": [3, 5],
            "max_features_each": 8000,
            "min_df": 2,
            "embedding": "pinned BGE-M3 normalized CLS1024",
            "tfidf_fit": "train_only",
            "technical_scaler": "train StandardScaler",
            "embedding_scaler": "none",
        },
        "models": {
            "seed": 42,
            "random_seeds": [11, 23, 42, 71, 101],
            "logistic": {"C": 1.0, "max_iter": 1500, "class_weight": "balanced", "solver": "lbfgs"},
            "ridge": {"alpha": 10.0, "solver": "lsqr"},
            "boosting": {
                "implementation": "sklearn HistGradientBoosting",
                "max_iter": 100,
                "max_leaf_nodes": 15,
                "learning_rate": 0.1,
                "l2_regularization": 1,
                "early_stopping": False,
                "features": "technical",
            },
            "classification_ties": list(STRATEGIES),
            "classification_all_zero": "exclude",
            "regression_all_zero": "include zero quality targets; no fake strategy label",
            "epsilon": [0.0, 0.01, 0.02, 0.03, 0.05, 0.1],
            "ablation": {
                "A1": "technical",
                "A2": "tfidf",
                "A3": "embedding",
                "A4": "tfidf+technical",
                "A5": "embedding+technical",
                "A6": "all",
            },
            "primary_expected_quality": "ridge_all",
            "rule": (
                "literal CLI/flag/config snippet/path/url -> bm25; "
                "compare/difference/error/failed/troubleshoot -> hybrid_rerank; otherwise dense; first rule wins"
            ),
        },
        "evaluation": {
            "primary": "macro ndcg_at_5",
            "weak_binary_convention": "source-anchor1, others numerically0",
            "baseline": "hybrid_rerank",
            "bootstrap": {"iterations": 2000, "seed": 42, "unit": "source_group", "level": 0.95},
            "all_zero": "keep retrieval evaluation; exclude from tie-aware accuracy",
            "cost_source": "TRAIN fixed per-strategy measured means, not future query latency",
            "embedding_feature_cost": (
                "add measured training BGE cost even for BM25; reuse once for neural strategy"
            ),
            "multiple_comparisons": (
                "Holm-adjusted paired sign-flip p-values across all "
                "adaptive-comparator tests; CIs pointwise exploratory"
            ),
            "selection": (
                "descriptive validation; primary policy ridge_all; no retuning after scores"
            ),
            "online_latency_claim": False,
            "new_llm_calls": False,
            "test": False,
        },
    }
    for name, cfg in configs.items():
        atomic_json(ROOT / ("plans/" + name + "_config.json"), cfg)
    model_config = read_json(Path("configs/retrieval/bge_m3.json"))
    sources = [
        *Path("src/adaptive_rag/routing").glob("*.py"),
        *Path("src/adaptive_rag/retrieval").glob("*.py"),
        Path("src/adaptive_rag/evaluation/metrics.py"),
        ROOT / "plans/STAGE4_1_PROTOCOL.md",
        ROOT / "manifests/dataset.json",
        *ROOT.glob("plans/*_config.json"),
    ]
    import importlib.metadata

    plan = {
        "stage": "4.1",
        "registered_at": timestamp(),
        "seed": 42,
        "source_revision": read_json(DATA / "split_manifest.json")["source_revision"],
        "retrieval_configuration": model_config,
        "configuration": configs,
        "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "hashes": {str(p): file_hash(p) for p in sources},
        "dependencies": {
            p: importlib.metadata.version(p)
            for p in (
                "numpy",
                "torch",
                "transformers",
                "scikit-learn",
                "scipy",
                "joblib",
                "matplotlib",
            )
        },
        "memberships": {
            s: [q["query_id"] for q in read_jsonl(ROOT / ("datasets/" + s + ".jsonl"))]
            for s in ("train", "validation")
        },
        "test_access": False,
        "generative_llm": False,
        "production_qrels_gate": "HOLD",
        "benchmark": {
            "queries": 20,
            "seed": 42,
            "continuation": "automatic after finite complete rankings and cache-equivalence check",
        },
        "budget": (
            "all leakage-safe Train/Validation; six logistic feature groups, two "
            "quality regressors, twelve epsilon policies; no grid search"
        ),
    }
    atomic_json(plan_path, plan)
    print("Registered immutable plan", file_hash(plan_path))


if __name__ == "__main__":
    prepare()
