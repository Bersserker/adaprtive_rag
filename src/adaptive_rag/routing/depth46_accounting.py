"""Read-only execution accounting; failed/OOM work is never credited as completed pairs."""

from adaptive_rag.data.io import read_json, read_jsonl
from adaptive_rag.routing.depth46 import ROOT
from adaptive_rag.routing.robust432 import save


def accounting():
    result = {"quality": {}, "runtime": {}}
    full_replay, score_only_calls, score_only_pairs = 0, 0, 0
    for cohort in ("train", "validation", "freshstack"):
        points = [read_json(p) for p in (ROOT / f"points/{cohort}").glob("*.json")]
        replay = [p for p in points if p["provenance"].startswith("replayed_")]
        tests = [t for p in points for t in p.get("pointwise_compatibility", [])]
        result["quality"][cohort] = {
            "points": len(points),
            "full50_replayed_queries": len(replay),
            "full50_replay_pairs": sum(len(p["scores"]) for p in replay),
            "archival_reconstructed_queries": len(points) - len(replay),
            "additional_direct_prefix_score_calls": len(tests),
            "additional_direct_prefix_pairs": sum(len(t["scores"]) for t in tests),
        }
        full_replay += len(replay)
        score_only_calls += len(tests)
        score_only_pairs += sum(len(t["scores"]) for t in tests)
    for name in ("benchmark_original", "benchmark_optimized", "warmup", "batch_control"):
        p = ROOT / f"{name}.jsonl"
        rows = read_jsonl(p) if p.exists() else []
        ok = [r for r in rows if r["status"] == "ok"]
        bad = [r for r in rows if r["status"] != "ok"]
        result["runtime"][name] = {
            "attempted_pipeline_executions": len(rows),
            "successful_executions": len(ok),
            "failed_or_oom_executions": len(bad),
            "successful_reranker_calls": sum(r["reranker_calls"] for r in ok),
            "successful_reranker_pairs": sum(r["reranker_pairs"] for r in ok),
            "failed_actual_pairs": None if bad else 0,
            "failed_requested_pairs": sum(r["depth"] for r in bad),
        }
    result.update(
        total_attempted_full_pipeline_executions=full_replay
        + sum(r["attempted_pipeline_executions"] for r in result["runtime"].values()),
        additional_direct_prefix_score_calls=score_only_calls,
        additional_direct_prefix_pairs=score_only_pairs,
        total_successfully_scored_pairs=sum(
            r["full50_replay_pairs"] for r in result["quality"].values()
        )
        + score_only_pairs
        + sum(r["successful_reranker_pairs"] for r in result["runtime"].values()),
        failures_included=True,
        failed_partial_forward_work="unknown when OOM; never substituted by requested50",
    )
    return result


def run():
    result = accounting()
    if not (ROOT / "completion.json").exists():
        save(ROOT / "execution_accounting.json", result)
    return result


if __name__ == "__main__":
    print(run())
