"""User-authorized endpoint-metric compatibility amendment; frozen worker preserved."""

from functools import lru_cache

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, text_hash
from adaptive_rag.routing import depth46_run as worker
from adaptive_rag.routing.depth46 import (
    METRICS,
    ROOT,
    depth_ranking,
    evaluate,
    ids,
    old_record,
    qrels,
)
from adaptive_rag.routing.robust432 import save

ORIGINAL = worker.score_point


@lru_cache(maxsize=3)
def labels(cohort):
    # Labels enter only the compatibility checker, never retrieval/scoring inputs.
    return qrels(cohort)


def check(row):
    cohort, qid = row["cohort"], row["query_id"]
    old = old_record(cohort, qid)
    current = {
        "hybrid_rrf": row["candidates"][:10],
        "hybrid_rerank": depth_ranking(row["candidates"], row["scores"], 50),
    }
    score_map = dict(zip(row["candidates"], row["scores"], strict=True))
    checks = {}
    for strategy, newids in current.items():
        oldids = ids(old[strategy])[:10]
        a = evaluate(oldids, labels(cohort)[qid])
        b = evaluate(newids, labels(cohort)[qid])
        match = all(abs(a[k] - b[k]) <= 1e-12 for k in METRICS)
        newscore = (
            row["rrf_scores"][:10] if strategy == "hybrid_rrf" else [score_map[d] for d in newids]
        )
        oldscore = [r["score"] for r in old[strategy]][:10]
        checks[strategy] = {
            "old_ids": oldids,
            "new_ids": newids,
            "exact_rank": oldids == newids,
            "old_scores": oldscore,
            "new_scores": newscore,
            "scores_compatible": bool(np.allclose(oldscore, newscore, atol=1e-5, rtol=1e-5)),
            "max_positional_score_difference": float(np.max(np.abs(np.array(oldscore) - newscore))),
            "old_metrics": a,
            "new_metrics": b,
            "all_eight_metrics_equal": match,
        }
    result = {
        "query_id": qid,
        "cohort": cohort,
        "point_sha256": file_hash(worker.point_path(cohort, qid)),
        "comparisons": checks,
        "all_endpoint_metrics_equal": all(c["all_eight_metrics_equal"] for c in checks.values()),
        "semantic_equivalence_claimed": False,
    }
    save(ROOT / f"compatibility/{cohort}/{text_hash(qid)}.json", result)
    if not result["all_endpoint_metrics_equal"]:
        save(ROOT / "blocker.json", {"kind": "endpoint_metrics_differ_under_amendment", **result})
        raise ValueError("Endpoint metric mismatch; retained, no automatic continuation")
    return result


def archive_resolved_blocker():
    path = ROOT / "blocker.json"
    if not path.exists():
        return
    b = read_json(path)
    if b["kind"] != "historical_endpoint_nonidentical_text":
        raise ValueError("Amendment does not authorize this failure")
    check(read_json(worker.point_path(b["cohort"], b["query_id"])))
    destination = (
        ROOT / f"compatibility/resolved_stops/{b['cohort']}-{text_hash(b['query_id'])}.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    path.replace(destination)


def amended_score_point(suite, q, cohort, compatibility=False):
    try:
        row = ORIGINAL(suite, q, cohort, compatibility)
    except ValueError:
        if not (ROOT / "blocker.json").exists():
            raise
        archive_resolved_blocker()
        row = read_json(worker.point_path(cohort, q["query_id"]))
    check(row)
    return row


def run():
    if (ROOT / "worker_completion.json").exists():
        print("Completed; no new execution")
        return
    amendment = read_json(ROOT / "plans/compatibility_amendment.json")
    if amendment["status"] != "AUTHORIZED_BY_USER":
        raise ValueError("Explicit amendment authorization required")
    if file_hash(__import__("pathlib").Path(__file__)) != amendment["continuation_source_sha256"]:
        raise ValueError("Continuation source changed")
    archive_resolved_blocker()
    worker.score_point = amended_score_point
    worker.run()


if __name__ == "__main__":
    run()
