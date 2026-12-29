"""Stage 3.3: offline, complete-query, pool-conditional Oracle sensitivity."""

import argparse
import itertools
import math
import platform
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from adaptive_rag.annotation32.gemma26_eval import KEY, csv_save, load
from adaptive_rag.annotation32.gemma26_metrics import SCALES, transform
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp

ROOT = Path("artifacts/oracle_sensitivity")
STAGE3 = Path("artifacts/runs/stage3/stage3-1798322390567674881-a0862018")
STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
BASELINE = "hybrid_rerank"
TOL = 1e-12
MIN_QUERIES = 2


def ndcg(ranking, grades):
    """Never interpret an unjudged item as zero. None means zero pooled IDCG."""
    if len(ranking) != 5 or len(set(ranking)) != 5:
        raise ValueError("Exactly five distinct ranked chunks required")
    if any(c not in grades or grades[c] is None for c in ranking):
        raise ValueError("Incomplete Top-5 judgments")
    if any(type(g) is not int or g not in range(4) for g in grades.values()):
        raise ValueError("Complete integer pool required")
    ideal = sorted(grades.values(), reverse=True)[:5]
    idcg = sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    if idcg == 0:
        return None
    return sum((2 ** grades[c] - 1) / math.log2(i + 2) for i, c in enumerate(ranking)) / idcg


def opt(scores):
    top = max(scores.values())
    return [s for s in STRATEGIES if top - scores[s] <= TOL]


def bootstrap(values):
    """Columns already paired on a sorted query_id cohort."""
    a = np.asarray(values, dtype=float)
    if a.ndim == 1:
        a = a[:, None]
    if len(a) < MIN_QUERIES or not np.isfinite(a).all():
        raise ValueError("At least two finite query observations required")
    draws = np.random.default_rng(42).integers(0, len(a), size=(2000, len(a)))
    reps = a[draws].mean(axis=1)
    ci = np.percentile(reps, [2.5, 97.5], axis=0).T.tolist()
    return ci, reps.tolist()


def row_values(scores):
    oracle = max(scores.values())
    fixed = scores[BASELINE]
    return [oracle, fixed, oracle - fixed]


def aggregate(rows, keys):
    if len(keys) < MIN_QUERIES:
        return {"status": "insufficient_coverage", "queries": len(keys), "membership": keys}, []
    values = [row_values(rows[q]) for q in keys]
    ci, reps = bootstrap(values)
    means = np.mean(values, axis=0)
    strategy_means = {s: float(np.mean([rows[q][s] for q in keys])) for s in STRATEGIES}
    winners = {q: opt(rows[q]) for q in keys}
    result = {
        "status": "extremely_small_selective" if len(keys) < 10 else "exploratory",
        "queries": len(keys),
        "membership": keys,
        "oracle": float(means[0]),
        "fixed": float(means[1]),
        "gap": float(means[2]),
        "ci": dict(zip(("oracle", "fixed", "gap"), ci, strict=True)),
        "strategy_means": strategy_means,
        "retrospective_best_fixed": [
            s for s in STRATEGIES if max(strategy_means.values()) - strategy_means[s] <= TOL
        ],
        "gap_to_retrospective_best_fixed": float(means[0] - max(strategy_means.values())),
        "strict_oracle_wins": sum(v[2] > TOL for v in values),
        "strict_wins_vs_baseline": {
            s: sum(rows[q][s] - rows[q][BASELINE] > TOL for q in keys) for s in STRATEGIES
        },
        "unique_wins": {s: sum(winners[q] == [s] for q in keys) for s in STRATEGIES},
        "inclusive_optimal_wins": {s: sum(s in winners[q] for q in keys) for s in STRATEGIES},
        "tie_size_distribution": dict(Counter(len(w) for w in winners.values())),
        "tie_set_distribution": dict(Counter("|".join(w) for w in winners.values())),
        "ties_by_strategy": {
            s: sum(s in w and len(w) > 1 for w in winners.values()) for s in STRATEGIES
        },
        "mean_regret": {
            s: float(np.mean([max(rows[q].values()) - rows[q][s] for q in keys]))
            for s in STRATEGIES
        },
        "all_zero_queries": [q for q in keys if max(rows[q].values()) <= TOL],
    }
    return result, reps


def compare_rows(left, right, keys):
    """Signed differences left minus right, never difference of unmatched means."""
    a, _ = aggregate(left, keys)
    b, _ = aggregate(right, keys)
    if len(keys) < MIN_QUERIES:
        return {"status": "insufficient_coverage", "membership": keys, "queries": len(keys)}, []
    wa, wb = [opt(left[q]) for q in keys], [opt(right[q]) for q in keys]
    jaccard = [len(set(x) & set(y)) / len(set(x) | set(y)) for x, y in zip(wa, wb, strict=True)]
    unique_both = sum(len(x) == len(y) == 1 for x, y in zip(wa, wb, strict=True))
    unique_changed = sum(len(x) == len(y) == 1 and x != y for x, y in zip(wa, wb, strict=True))
    changes = [row_values(left[q])[2] - row_values(right[q])[2] for q in keys]
    ci, reps = bootstrap(changes)
    transitions = dict(
        Counter(("|".join(x) + " -> " + "|".join(y)) for x, y in zip(wa, wb, strict=True))
    )
    mean_rank = {}
    for name, rows in (("left", left), ("right", right)):
        means = {s: float(np.mean([rows[q][s] for q in keys])) for s in STRATEGIES}
        mean_rank[name] = {
            s: 1 + sum(means[t] > means[s] + TOL for t in STRATEGIES) for s in STRATEGIES
        }
    return {
        "status": a["status"],
        "queries": len(keys),
        "membership": keys,
        "left": a,
        "right": b,
        "gap_delta_left_minus_right": float(np.mean(changes)),
        "gap_delta_ci": ci[0],
        "optimal_set_exact_agreement": sum(x == y for x, y in zip(wa, wb, strict=True)) / len(keys),
        "optimal_sets_overlap_rate": sum(bool(set(x) & set(y)) for x, y in zip(wa, wb, strict=True))
        / len(keys),
        "mean_jaccard": float(np.mean(jaccard)),
        "unique_both": unique_both,
        "unique_changed": unique_changed,
        "unique_change_rate_among_both_unique": unique_changed / unique_both
        if unique_both
        else None,
        "unique_change_rate_all_queries": unique_changed / len(keys),
        "optimal_set_change_rate": sum(x != y for x, y in zip(wa, wb, strict=True)) / len(keys),
        "deterministic_choice_change_rate": sum(x[0] != y[0] for x, y in zip(wa, wb, strict=True))
        / len(keys),
        "optimal_set_transitions": transitions,
        "strategy_mean_ranks": mean_rank,
    }, reps


def human_regret(human, automated, keys):
    if len(keys) < MIN_QUERIES:
        return {"status": "insufficient_coverage", "queries": len(keys)}, []
    rows = []
    for q in keys:
        choices = opt(automated[q])
        hs = [human[q][s] for s in choices]
        score = human[q][choices[0]]
        rows.append(
            {
                "query_id": q,
                "chosen": choices[0],
                "llm_optimal": choices,
                "human_oracle": max(human[q].values()),
                "human_fixed": human[q][BASELINE],
                "human_selected": score,
                "regret": max(human[q].values()) - score,
                "human_tie_best": max(hs),
                "human_tie_worst": min(hs),
                "human_tie_uniform": float(np.mean(hs)),
            }
        )
    ci, reps = bootstrap(
        [[r["regret"], r["human_selected"], r["human_oracle"], r["human_fixed"]] for r in rows]
    )
    orders = []
    for order in itertools.permutations(STRATEGIES):
        scores = [human[q][next(s for s in order if s in opt(automated[q]))] for q in keys]
        orders.append(
            {
                "order": list(order),
                "human_score": float(np.mean(scores)),
                "regret": float(
                    np.mean([max(human[q].values()) - s for q, s in zip(keys, scores, strict=True)])
                ),
            }
        )
    summary = {
        k: float(np.mean([r[k] for r in rows]))
        for k in rows[0]
        if k not in ("query_id", "chosen", "llm_optimal")
    }
    summary.update(
        {
            "queries": len(keys),
            "membership": keys,
            "per_query": rows,
            "ci": dict(
                zip(("regret", "human_selected", "human_oracle", "human_fixed"), ci, strict=True)
            ),
            "all_24_tie_orders": orders,
            "tie_queries": sum(len(r["llm_optimal"]) > 1 for r in rows),
        }
    )
    return summary, reps


def inputs():
    items, human, models, _, _, _, mapping, hashes = load()
    models.pop("majority")
    sources = {"human": human, **models}
    groups = defaultdict(list)
    for k in items:
        groups[mapping[k]["query_id"]].append(k)
    queries = sorted(groups)
    ranking_path = STAGE3 / "pilot_rankings.jsonl"
    rankings = {}
    for row in read_jsonl(ranking_path):
        if row["query_id"] not in groups:
            continue
        key = (row["query_id"], row["strategy_id"])
        if key in rankings or key[1] not in STRATEGIES:
            raise ValueError("Invalid/duplicate ranking")
        ordered = sorted(row["items"], key=lambda x: x["rank"])
        if [r["rank"] for r in ordered[:5]] != list(range(1, 6)):
            raise ValueError("Rank positions must be 1..5")
        rankings[key] = [r["chunk_id"] for r in ordered[:5]]
    if set(rankings) != set(itertools.product(queries, STRATEGIES)):
        raise ValueError("All four rankings required for every Calibration query")
    for q, keys in groups.items():
        pool = {mapping[k]["chunk_id"] for k in keys}
        union = set.union(*(set(rankings[q, s]) for s in STRATEGIES))
        if not union <= pool or len(pool) != len(keys):
            raise ValueError("Pool must contain unique Top-5 union")
    pilot_path = STAGE3 / "pilot_matrix.jsonl"
    anchor = {q: {} for q in queries}
    for row in read_jsonl(pilot_path):
        if row["query_id"] in groups:
            anchor[row["query_id"]][row["strategy_id"]] = row["ndcg_at_5"]
    qrel_path = Path("data/processed/dev_v1/pilot/qrels.jsonl")
    anchor_grades = defaultdict(dict)
    for r in read_jsonl(qrel_path):
        if r["query_id"] in groups:
            if r["relevance"] != 1 or r["status"] != "source_anchor":
                raise ValueError("Unexpected original binary convention")
            anchor_grades[r["query_id"]][r["chunk_id"]] = 1
    for q in queries:
        for s in STRATEGIES:
            # This explicit fill is ONLY the registered Source Anchor convention.
            grades = {c: 0 for c in set.union(*(set(rankings[q, t]) for t in STRATEGIES))}
            grades.update(anchor_grades[q])
            if not math.isclose(ndcg(rankings[q, s], grades), anchor[q][s], abs_tol=TOL):
                raise ValueError("Historical Source Anchor replay mismatch")
    for p in (
        ranking_path,
        pilot_path,
        qrel_path,
        Path(__file__),
        ROOT / "ORACLE_SENSITIVITY_PROTOCOL.md",
    ):
        hashes[str(p)] = file_hash(p)
    extra = [
        Path("artifacts/annotation/stage31/reviewer/calibration.jsonl"),
        Path("artifacts/annotation/stage31/coordinator/mapping.jsonl"),
        Path("docs/oracle/STAGE3_PLAN.json"),
    ]
    prior = Path("artifacts/annotation/stage32_gemma4_26b/evaluation")
    extra += [prior / "metrics.json", *[prior / ("derived_scale_" + s + ".json") for s in SCALES]]
    for p in extra:
        hashes[str(p)] = file_hash(p)
    return items, sources, groups, rankings, anchor, mapping, hashes


def run():
    protocol_hash = file_hash(ROOT / "ORACLE_SENSITIVITY_PROTOCOL.md")
    items, sources, groups, rankings, anchor, mapping, hashes = inputs()
    coverage, configurations, per_query = {}, {"anchor": anchor}, []
    for source, labels in sources.items():
        complete = sorted(q for q, ks in groups.items() if all(labels[k] is not None for k in ks))
        missing = [k for k in items if labels[k] is None]
        top5 = {}
        for s in STRATEGIES:
            pairs = [(q, c) for q in groups for c in rankings[q, s]]
            lookup = {(mapping[k]["query_id"], mapping[k]["chunk_id"]): labels[k] for k in items}
            count = sum(lookup[p] is not None for p in pairs)
            top5[s] = {"judged": count, "total": len(pairs), "coverage": count / len(pairs)}
        coverage[source] = {
            "valid_judgments": len(items) - len(missing),
            "missing_judgments": len(missing),
            "missing_item_ids": missing,
            "complete_queries": complete,
            "incomplete_queries": sorted(set(groups) - set(complete)),
            "top5": top5,
            "scales": {},
        }
        for scale in SCALES:
            name = source + ":" + scale
            configurations[name] = {}
            zero = []
            for q in complete:
                grades = {mapping[k]["chunk_id"]: transform(labels[k], scale) for k in groups[q]}
                values = {s: ndcg(rankings[q, s], grades) for s in STRATEGIES}
                if next(iter(values.values())) is None:
                    zero.append(q)
                else:
                    configurations[name][q] = values
            coverage[source]["scales"][scale] = {
                "zero_idcg_queries": zero,
                "eligible_queries": sorted(configurations[name]),
                "eligible_query_count": len(configurations[name]),
            }
    # Persist exact membership/input/code provenance before any aggregate scoring.
    manifest_path = ROOT / "run_manifest.json"
    if manifest_path.exists():
        previous = read_json(manifest_path)
        if previous["input_hashes"] != hashes or previous["protocol_sha256"] != protocol_hash:
            raise ValueError(
                "Existing run frozen to different code/input/protocol; use a new directory"
            )
    else:
        atomic_json(
            manifest_path,
            {
                "stage": "3.3",
                "status": "registered_before_scoring",
                "created_at": timestamp(),
                "protocol_sha256": protocol_hash,
                "input_hashes": hashes,
                "code_revision": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], text=True
                ).strip(),
                "python": platform.python_version(),
                "numpy": np.__version__,
                "bootstrap": {
                    "seed": 42,
                    "iterations": 2000,
                    "unit": "query_id",
                    "confidence": 0.95,
                },
                "baseline": BASELINE,
                "tie_order": list(STRATEGIES),
                "minimum_queries": MIN_QUERIES,
                "configuration_memberships": {k: sorted(v) for k, v in configurations.items()},
                "originals_preservation_sha256": file_hash(ROOT / "preservation.json"),
            },
        )
    summaries, replicates = {}, {}
    types = {q: mapping[ks[0]]["query_type"] for q, ks in groups.items()}
    for name, rows in configurations.items():
        keys = sorted(rows)
        summaries[name], replicates[name] = aggregate(rows, keys)
        if len(keys) >= MIN_QUERIES:
            by_type = {}
            for typ in sorted(set(types.values())):
                qs = [q for q in keys if types[q] == typ]
                by_type[typ] = {
                    "queries": len(qs),
                    "mean_gap": float(np.mean([row_values(rows[q])[2] for q in qs]))
                    if qs
                    else None,
                    "overall_gap_contribution": sum(row_values(rows[q])[2] for q in qs) / len(keys),
                }
            summaries[name]["by_query_type"] = by_type
        for q, values in rows.items():
            for s in STRATEGIES:
                per_query.append(
                    {
                        "configuration": name,
                        "query_id": q,
                        "query_type": types[q],
                        "strategy": s,
                        "ndcg_at_5": values[s],
                        "oracle": max(values.values()),
                        "fixed": values[BASELINE],
                        "oracle_gap": row_values(values)[2],
                        "regret": max(values.values()) - values[s],
                        "optimal": s in opt(values),
                        "optimal_set": "|".join(opt(values)),
                    }
                )
    comparisons, regret, comparison_reps = {}, {}, {}
    pairs = []
    for scale in SCALES:
        names = ["anchor"] + [s + ":" + scale for s in sources]
        pairs.extend(itertools.combinations(names, 2))
    for s in sources:
        pairs.extend(itertools.combinations([s + ":" + t for t in SCALES], 2))
    for left, right in dict.fromkeys(pairs):
        keys = sorted(set(configurations[left]) & set(configurations[right]))
        name = left + "__vs__" + right
        comparisons[name], comparison_reps[name] = compare_rows(
            configurations[left], configurations[right], keys
        )
        if left.startswith("human:") and right.split(":")[0] not in ("human", "anchor"):
            regret[name], comparison_reps[name + "__regret"] = human_regret(
                configurations[left], configurations[right], keys
            )
    # Complete-query zero-IDCG=0 sensitivity, explicitly separate from primary.
    zero_sensitivity = {}
    for source, cov in coverage.items():
        for scale in SCALES:
            name = source + ":" + scale
            rows = {
                q: configurations[name].get(q, dict.fromkeys(STRATEGIES, 0.0))
                for q in cov["complete_queries"]
            }
            zero_sensitivity[name], _ = aggregate(rows, sorted(rows))
    exposed = {mapping[k]["query_id"] for k in items if k == "item-1927"}
    exposure = {}
    for scale in SCALES:
        name = "human:" + scale
        keys = sorted(set(configurations[name]) - exposed)
        exposure[name], _ = aggregate(configurations[name], keys)
    prior = Path("artifacts/annotation/stage32_gemma4_26b/evaluation")
    scale_paths = [
        prior / "metrics.json",
        *[prior / ("derived_scale_" + s + ".json") for s in SCALES],
    ]
    existing = read_json(scale_paths[0])
    scale_report = {s: existing["scales"][s]["available"][KEY] for s in SCALES}
    scale_hashes = {str(p): file_hash(p) for p in scale_paths}
    result = {
        "status": "completed_exploratory",
        "coverage": coverage,
        "sources": summaries,
        "comparisons": comparisons,
        "human_evaluated_regret": regret,
        "zero_idcg_zero_score_sensitivity": zero_sensitivity,
        "potential_exposure_query_excluded": exposure,
        "calibration_v2": scale_report,
        "calibration_v2_input_hashes": scale_hashes,
        "bootstrap_specification": {
            "unit": "query_id",
            "iterations": 2000,
            "seed": 42,
            "confidence": 0.95,
        },
    }
    atomic_json(ROOT / "metrics.json", result)
    atomic_json(
        ROOT / "bootstrap_replicates.json", {"sources": replicates, "comparisons": comparison_reps}
    )
    atomic_json(ROOT / "derived_query_scores.json", configurations)
    csv_save(ROOT / "per_query_results.csv", per_query)
    records = []
    for name, r in summaries.items():
        records.append(
            {
                "kind": "source",
                "name": name,
                "queries": r["queries"],
                "status": r["status"],
                "oracle": r.get("oracle"),
                "fixed": r.get("fixed"),
                "gap": r.get("gap"),
                "gap_ci": r.get("ci", {}).get("gap"),
                "gap_delta": None,
                "gap_delta_ci": None,
            }
        )
    for name, r in comparisons.items():
        records.append(
            {
                "kind": "paired_comparison",
                "name": name,
                "queries": r["queries"],
                "status": r["status"],
                "oracle": None,
                "fixed": None,
                "gap": None,
                "gap_ci": None,
                "gap_delta": r.get("gap_delta_left_minus_right"),
                "gap_delta_ci": r.get("gap_delta_ci"),
            }
        )
    csv_save(ROOT / "sensitivity_results.csv", records)
    preservation = read_json(ROOT / "preservation.json")
    changed = [
        p for p, sha in preservation.items() if not Path(p).is_file() or file_hash(Path(p)) != sha
    ]
    if changed:
        raise ValueError("Protected source files changed: " + str(changed))
    atomic_json(
        ROOT / "verification.json",
        {
            "preserved_files": len(preservation),
            "changed": changed,
            "stage3_anchor_replay_cells": len(groups) * 4,
            "calibration_queries": len(groups),
            "calibration_pairs": len(items),
            "created_at": timestamp(),
        },
    )
    print(
        {
            k: {t: v.get(t) for t in ("queries", "oracle", "fixed", "gap")}
            for k, v in summaries.items()
        }
    )


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()


if __name__ == "__main__":
    main()
