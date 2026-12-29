"""Frozen-depth experiment primitives, inventory and registration (no fitting)."""

import argparse
import itertools
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, text_hash, timestamp
from adaptive_rag.retrieval.core import rank
from adaptive_rag.routing.efficiency44 import write_csv
from adaptive_rag.routing.robust432 import save

ROOT = Path("artifacts/stage4_6")
DOCS = Path("docs/depth")
PRIOR = Path("artifacts/stage4_1/datasets")
FS = Path("artifacts/stage4_2b_freshstack")
DEPTHS = (0, 5, 10, 20, 50)
BUDGETS = (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 0.9, 1)
RELATIVE = (0, 0.005, 0.01, 0.02, 0.03, 0.05)
ABSOLUTE = (0, 0.005, 0.01, 0.02)
SEEDS = (42, 43, 44, 45, 46)
METRICS = ("ndcg5", "ndcg10", "recall1", "recall3", "recall5", "recall10", "mrr5", "success5")


def queries(cohort):
    if cohort not in ("train", "validation", "freshstack"):
        raise ValueError("Reserved or unknown cohort")
    p = FS / "data/inference_queries.jsonl" if cohort == "freshstack" else PRIOR / f"{cohort}.jsonl"
    rows = read_jsonl(p)
    expected = {"train": 3061, "validation": 745, "freshstack": 203}[cohort]
    if len(rows) != expected or len({q["query_id"] for q in rows}) != expected:
        raise ValueError("Cohort membership mismatch")
    if cohort != "freshstack" and any(q["split"] != cohort for q in rows):
        raise ValueError("Split mismatch")
    return rows


def old_record(cohort, qid):
    if cohort == "freshstack":
        return {
            s: read_json(FS / f"rankings/{text_hash(qid)}-{s}.json")["items"]
            for s in ("hybrid_rrf", "hybrid_rerank")
        }
    d = read_json(PRIOR / f"retrieval_records/{qid}.json")
    return {s: d["strategies"][s]["ranking"] for s in ("hybrid_rrf", "hybrid_rerank")}


def ids(items):
    result = [r.get("chunk_id", r.get("corpus_id")) for r in items]
    if None in result or len(set(result)) != len(result):
        raise ValueError("Missing/duplicate candidate ID")
    return result


def depth_ranking(candidates, scores, depth, k=10):
    if depth not in DEPTHS or k < 1 or len(set(candidates)) != len(candidates):
        raise ValueError("Invalid depth, output cutoff or candidate IDs")
    n = min(depth, len(candidates))
    if len(scores) != n:
        raise ValueError("Exact prefix pointwise scores required")
    prefix = [h.chunk_id for h in rank(candidates[:n], scores, n)] if n else []
    return (prefix + candidates[n:])[:k]


def archived_scores(candidates, ranking):
    ordered = ids(ranking)
    if set(candidates) != set(ordered):
        raise ValueError("Full candidate/reranker set required; Top10 is insufficient")
    scores = {doc: float(r["score"]) for doc, r in zip(ordered, ranking, strict=True)}
    reconstructed = rank(candidates, [scores[d] for d in candidates], len(candidates))
    if [h.chunk_id for h in reconstructed] != ordered:
        raise ValueError("Historical tie policy mismatch")
    return [scores[d] for d in candidates]


def evaluate(ranking, qrels):
    if len(set(ranking)) != len(ranking) or not any(v > 0 for v in qrels.values()):
        raise ValueError("Unique ranks and positive IDCG required")
    positive = {doc for doc, rel in qrels.items() if rel > 0}
    gains = np.array([float(doc in positive) for doc in ranking])
    result = {}
    for k in (5, 10):
        ideal = np.sum(1 / np.log2(np.arange(2, min(k, len(positive)) + 2)))
        result[f"ndcg{k}"] = float(
            np.sum(gains[:k] / np.log2(np.arange(2, min(k, len(gains)) + 2))) / ideal
        )
    for k in (1, 3, 5, 10):
        result[f"recall{k}"] = float(gains[:k].sum() / len(positive))
    pos = np.flatnonzero(gains[:5])
    result.update(mrr5=float(1 / (pos[0] + 1)) if len(pos) else 0.0, success5=float(bool(len(pos))))
    result.update(
        unknown5=sum(d not in qrels for d in ranking[:5]),
        explicit_negative5=sum(qrels.get(d) == 0 for d in ranking[:5]),
    )
    return result


def qrels(cohort):
    allowed = {q["query_id"] for q in queries(cohort)}
    p = (
        FS / "data/binary_query_qrels.jsonl"
        if cohort == "freshstack"
        else Path("data/processed/dev_v1/qrels.jsonl")
    )
    result = {qid: {} for qid in allowed}
    for row in read_jsonl(p):
        if row["query_id"] in allowed:
            result[row["query_id"]][row.get("chunk_id", row.get("corpus_id"))] = row["relevance"]
    return result


def config():
    d = read_json(Path("configs/retrieval/bge_m3.json"))
    return d


def inventory():
    """Inspect coverage/provenance only, without deriving new quality outcomes."""
    rows = []
    audit = read_json(Path("artifacts/stage4_3_1/duplicate_audit.json"))
    bad = {r["corpus_id"] for r in audit["collisions"] if r["conflicting_text"]}
    affected = []
    for cohort in ("train", "validation", "freshstack"):
        lengths, same_set = [], []
        for q in queries(cohort):
            r = old_record(cohort, q["query_id"])
            a, b = ids(r["hybrid_rrf"]), ids(r["hybrid_rerank"])
            lengths.append((len(a), len(b)))
            same_set.append(set(a) == set(b))
            if cohort == "freshstack" and bad.intersection(a + b):
                affected.append(q["query_id"])
        rows.append(
            {
                "cohort": cohort,
                "queries": len(lengths),
                "rrf_min": min(a for a, _ in lengths),
                "rerank_min": min(b for _, b in lengths),
                "full50_pairs": sum(a == b == 50 for a, b in lengths),
                "same_candidate_set": sum(same_set),
                "action": "reconstruct_after_compatibility"
                if cohort == "freshstack" and not affected
                else "minimal_full50_replay",
            }
        )
    result = {
        "created_at": timestamp(),
        "cohorts": rows,
        "freshstack_conflicting_ids": sorted(bad),
        "freshstack_affected_query_ids": sorted(affected),
        "blocker": "FS-TEXT-VERSION-PROVENANCE-001 remains open; no affected ranking evaluation permitted",
        "new_quality_outcomes_computed": False,
    }
    save(ROOT / "inventory.json", result)
    write_csv(ROOT / "inventory.csv", rows)
    return result


def register():
    if (ROOT / "plans/registration.json").exists():
        raise ValueError("Immutable registration exists")
    inv = inventory()
    old = read_json(Path("artifacts/stage4_4a/benchmark_query_manifest.json"))
    bench, warm = old["measurement"], old["warmup"]
    compat = {}
    for c, n in (("train", 10), ("validation", 5), ("freshstack", 5)):
        ordered = sorted(queries(c), key=lambda q: q["query_id"])
        ix = np.random.default_rng(42).permutation(len(ordered))[:n]
        compat[c] = [ordered[i]["query_id"] for i in ix]
    entries = list(itertools.product(range(3), [q["query_id"] for q in bench], DEPTHS))
    schedule = [
        {
            "sequence": j,
            "repetition": entries[i][0],
            "query_id": entries[i][1],
            "depth": entries[i][2],
        }
        for j, i in enumerate(np.random.default_rng(42).permutation(len(entries)))
    ]
    save(
        ROOT / "plans/samples.json",
        {
            "benchmark": bench,
            "warmup": warm,
            "batch_control": warm,
            "compatibility": compat,
            "schedule": schedule,
        },
    )
    prior = read_json(Path("artifacts/stage4_4b/plans/preservation.json"))
    for folder in (
        "artifacts/stage4_4b",
        "artifacts/stage4_4c",
        "artifacts/stage4_5",
        "artifacts/thesis",
        "docs/thesis",
        "src",
        "tests",
        "configs",
        "oracl",
        "docs/routing",
    ):
        for p in Path(folder).rglob("*"):
            if p.is_file() and "__pycache__" not in str(p) and "depth46" not in p.name:
                prior[str(p)] = file_hash(p)
    save(ROOT / "plans/preservation.json", prior)
    inputs = [
        Path(__file__),
        Path("src/adaptive_rag/routing/depth46_run.py"),
        Path("tests/unit/test_depth46.py"),
        ROOT / "inventory.json",
        ROOT / "plans/samples.json",
        Path("configs/retrieval/bge_m3.json"),
        Path("configs/retrieval/models.json"),
        Path("src/adaptive_rag/retrieval/core.py"),
        Path("src/adaptive_rag/retrieval/adapters.py"),
        Path("data/processed/dev_v1/chunks.jsonl"),
        Path("data/processed/dev_v1/qrels.jsonl"),
        PRIOR / "train.jsonl",
        PRIOR / "validation.jsonl",
        FS / "dataset_manifest.json",
        FS / "data/chunks.jsonl",
        FS / "data/binary_query_qrels.jsonl",
        FS / "data/inference_queries.jsonl",
        DOCS / "ORACLE_DEPTH_PROTOCOL_SHORT.md",
        DOCS / "ORACLE_DEPTH_PROTOCOL_FULL.md",
    ]
    save(
        ROOT / "plans/registration.json",
        {
            "registered_at": timestamp(),
            "stage": "4.6A/B",
            "sha256": {str(p): file_hash(p) for p in inputs},
            "depths": DEPTHS,
            "budgets": BUDGETS,
            "relative_margins": RELATIVE,
            "absolute_margins": ABSOLUTE,
            "bootstrap": {"iterations": 2000, "seed": 42},
            "random_seeds": SEEDS,
            "config": config(),
            "benchmark_executions": 4500,
            "batch_sizes": [1, 4, 8, 16],
            "batch_control_executions_max": 240,
            "optimized_benchmark_max": 4500,
            "inventory": inv,
            "training": False,
            "hold": True,
        },
    )
    save(
        ROOT / "run_manifest.json",
        {
            "registered_at": timestamp(),
            "registration_sha256": file_hash(ROOT / "plans/registration.json"),
            "status": "registered",
            "new_router_fits": 0,
            "llm_calls": 0,
            "test_access": False,
            "hold": True,
        },
    )
    print("Registered depth46 before new scoring", flush=True)


def verify_registration():
    reg = read_json(ROOT / "plans/registration.json")
    for p, sha in reg["sha256"].items():
        if file_hash(Path(p)) != sha:
            raise ValueError("Frozen input changed: " + p)
    return reg


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("inventory", "register"))
    args = parser.parse_args()
    {"inventory": inventory, "register": register}[args.action]()
