"""Offline three-scale Calibration v2, explicit cohorts and reusable frozen outputs."""

import argparse
import csv
import io
from collections import Counter
from pathlib import Path

from adaptive_rag.annotation.store import item_hash, validate_judgment
from adaptive_rag.annotation32.common import PACKAGE, load_items
from adaptive_rag.annotation32.gemma26_metrics import (
    BOOT_METRICS,
    SCALES,
    bootstrap,
    metrics,
    transform,
)
from adaptive_rag.annotation32.gemma26_run import KEY, ROOT
from adaptive_rag.annotation32.judge_analysis import valid
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp

OLD = Path("artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c")
HUMAN = Path(
    "artifacts/annotation/stage32_calibration_evaluation/evaluation-alex1-v1/human/calibration-alex_1.jsonl"
)
HUMAN_HASH = "2eb760ba83dcb1f9b6a0d88f2ca0a12fa5e8ec05a5bac543f18fecb08bff11b1"
MODELS = ("gemma", "qwen25", "qwen3", KEY, "consensus", "majority")
NAMES = {
    "gemma": "Gemma E4B",
    "qwen25": "Qwen2.5 7B",
    "qwen3": "Qwen3.8 27B*",
    KEY: "Gemma 26B A4B",
    "consensus": "Consensus v1*",
    "majority": "Мажоритарный класс",
}


def csv_save(path, rows):
    if not rows:
        return
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(stream.getvalue(), encoding="utf-8")


def load(root=ROOT):
    if file_hash(HUMAN) != HUMAN_HASH:
        raise ValueError("Frozen human v1 checksum mismatch")
    experiment = read_json(root / "experiment.json")
    if experiment["status"] != "completed_generation":
        raise ValueError("Generation must finish before human comparison")
    path, rows = load_items("calibration")
    items = {r["item_id"]: r for r in rows}
    hrows = read_jsonl(HUMAN)
    if len(hrows) != 252 or len({r["item_id"] for r in hrows}) != 252:
        raise ValueError("Exactly252 unique frozen human judgments required")
    human = {}
    for r in hrows:
        if r["reviewer_id"] != "alex_1" or r["judgment_source"] != "human":
            raise ValueError("Wrong human provenance")
        if r["item_sha256"] != item_hash(items[r["item_id"]]):
            raise ValueError("Human item/context mismatch")
        validate_judgment(items[r["item_id"]], r)
        human[r["item_id"]] = r["relevance"]
    models = {}
    raw = {}
    scheduled = {}
    summary = {}
    sources = {str(HUMAN): HUMAN_HASH}
    for model in ("gemma", "qwen25", "qwen3", KEY):
        folder = (
            (root / "calibration" / experiment["calibration_id"] / KEY)
            if model == KEY
            else OLD / model
        )
        records = {p.stem: read_json(p) for p in (folder / "records").glob("*.json")}
        expected_id = {
            "gemma": "google/gemma-4-e4b",
            "qwen25": "qwen2.5-7b-instruct",
            "qwen3": "qwen/qwen3.8-27b",
            KEY: "google_gemma-4-26b-a4b-it",
        }[model]
        if read_json(folder / "run.json")["model_id"] != expected_id:
            raise ValueError("Wrong model identity in source run")
        sources[str(folder / "run.json")] = file_hash(folder / "run.json")
        if model != "qwen3" and set(records) != set(items):
            raise ValueError("Primary model must attempt all252 items")
        if not set(records) <= set(items):
            raise ValueError("Out-of-calibration model records")
        raw[model] = records
        scheduled[model] = len(records)
        models[model] = {k: None for k in items}
        for k, r in records.items():
            v = valid(r, items[k])
            if v is not None:
                if r.get("judge_id") != model or r["result"]["server_model"] != expected_id:
                    raise ValueError("Wrong model identity in accepted judgment")
                models[model][k] = v["relevance"]
            elif r.get("relevance") is not None:
                raise ValueError("Invalid record must have a null grade")
        summary[model] = read_json(folder / "summary.json")
        for p in [folder / "summary.json", *(folder / "records").glob("*.json")]:
            sources[str(p)] = file_hash(p)
    models["consensus"] = {}
    scheduled["consensus"] = 252
    for k in items:
        path = OLD / "consensus/decisions" / (k + ".json")
        decision = read_json(path)["decision"]
        models["consensus"][k] = (
            decision["relevance"] if decision["status"] == "provisional_consensus" else None
        )
        sources[str(path)] = file_hash(path)
    # Full Calibration majority: descriptive in-sample baseline, not a held-out predictor.
    majority = min(Counter(human.values()), key=lambda g: (-Counter(human.values())[g], g))
    models["majority"] = {k: majority for k in items}
    scheduled["majority"] = 252
    mapping = {
        r["item_id"]: r
        for r in read_jsonl(PACKAGE / "coordinator/mapping.jsonl")
        if r["item_id"] in items
    }
    if set(mapping) != set(items):
        raise ValueError("Calibration metadata incomplete")
    return items, human, models, raw, scheduled, summary, mapping, sources


def evaluate(root=ROOT, iterations=2000):
    items, human, models, raw, scheduled, technical, mapping, sources = load(root)
    query_ids = {k: i["query_id"] for k, i in items.items()}
    available = {m: {k for k, v in p.items() if v is not None} for m, p in models.items()}
    cohorts = {
        f"{m}_vs_26b": available[m] & available[KEY]
        for m in ["gemma", "qwen3", "consensus", "qwen25"]
    }
    cohorts["all_models"] = set.intersection(*(available[m] for m in MODELS))
    results = {}
    boot_rows = []
    comparison_rows = []
    per_item = []
    for k in sorted(items):
        r = {"item_id": k, "query_id": query_ids[k], "query_type": mapping[k]["query_type"]}
        for scale in SCALES:
            r["human_" + scale] = transform(human[k], scale)
            for model in MODELS:
                r[model + "_" + scale] = transform(models[model][k], scale)
        per_item.append(r)
    csv_save(root / "evaluation/per_item_predictions.csv", per_item)
    for scale in SCALES:
        results[scale] = {"available": {}, "cohorts": {}}
        for model in MODELS:
            keys = sorted(available[model])
            m = metrics([human[k] for k in keys], [models[model][k] for k in keys], scale)
            ci = bootstrap(keys, human, models[model], query_ids, scale, iterations=iterations)
            details = {
                "pairs": len(keys),
                "queries": len({query_ids[k] for k in keys}),
                "valid_coverage_of252": len(keys) / 252,
                "scheduled": scheduled[model],
                "invalid_or_abstained": scheduled[model] - len(keys),
                "not_evaluated": 252 - scheduled[model],
                "membership": keys,
                "metrics": m,
                "bootstrap": ci,
                "by_query_type": {
                    kind: metrics(
                        [human[k] for k in keys if mapping[k]["query_type"] == kind],
                        [models[model][k] for k in keys if mapping[k]["query_type"] == kind],
                        scale,
                    )
                    for kind in sorted({r["query_type"] for r in mapping.values()})
                },
            }
            results[scale]["available"][model] = details
            comparison_rows.append(
                {
                    "scale": scale,
                    "model": model,
                    "n": len(keys),
                    "queries": details["queries"],
                    "coverage": details["valid_coverage_of252"],
                    **{
                        name: value
                        for name, value in m.items()
                        if isinstance(value, (int, float)) or value is None
                    },
                }
            )
            for metric, c in ci["intervals"].items():
                boot_rows.append(
                    {
                        "scale": scale,
                        "comparison": model,
                        "metric": metric,
                        "difference": False,
                        "lower": c["ci"][0] if c["ci"] else None,
                        "upper": c["ci"][1] if c["ci"] else None,
                        "valid_replicates": c["valid_replicates"],
                        "n": len(keys),
                    }
                )
        for name, ids in cohorts.items():
            members = (
                list(MODELS)
                if name == "all_models"
                else [name.split("_vs_26b")[0], KEY, "majority"]
            )
            keys = sorted(ids)
            d = {
                "pairs": len(keys),
                "queries": len({query_ids[k] for k in keys}),
                "coverage_of252": len(keys) / 252,
                "membership": keys,
                "excluded_invalid_or_abstained_per_model": {
                    m: scheduled[m] - len(available[m]) for m in members
                },
                "not_evaluated_per_model": {m: 252 - scheduled[m] for m in members},
                "excluded_from_this_cohort_per_model": {
                    m: len(available[m] - ids) for m in members
                },
                "metrics": {
                    m: metrics([human[k] for k in keys], [models[m][k] for k in keys], scale)
                    for m in members
                },
            }
            if name != "all_models":
                other = members[0]
                delta = bootstrap(
                    keys,
                    human,
                    models[KEY],
                    query_ids,
                    scale,
                    other=models[other],
                    iterations=iterations,
                )
                delta["point_difference"] = {
                    m: d["metrics"][KEY][m] - d["metrics"][other][m]
                    if d["metrics"][KEY][m] is not None and d["metrics"][other][m] is not None
                    else None
                    for m in BOOT_METRICS
                }
                d["paired_difference_26b_minus_other"] = delta
                for metric, c in delta["intervals"].items():
                    boot_rows.append(
                        {
                            "scale": scale,
                            "comparison": KEY + " minus " + other,
                            "metric": metric,
                            "difference": True,
                            "lower": c["ci"][0] if c["ci"] else None,
                            "upper": c["ci"][1] if c["ci"] else None,
                            "valid_replicates": c["valid_replicates"],
                            "n": len(keys),
                        }
                    )
            results[scale]["cohorts"][name] = d
    # Original-label diagnostics, not adjudications or a new independent Audit.
    diagnostics = []
    transitions = {(0, 1), (1, 0), (1, 2), (2, 1), (3, 0), (0, 3)}
    for k in sorted(available[KEY]):
        predicted = models[KEY][k]
        h = human[k]
        if h != predicted:
            row = raw[KEY][k]
            diagnostics.append(
                {
                    "item_id": k,
                    "query_id": query_ids[k],
                    "query_type": mapping[k]["query_type"],
                    "human_grade": h,
                    "model_grade": predicted,
                    "requested_transition": (h, predicted) in transitions,
                    "difference": predicted - h,
                    "query_text": items[k]["query_text"],
                    "target_chunk": items[k]["chunk_text"],
                    "model_evidence": row["evidence"],
                    "model_rationale": row["rationale"],
                    "evidence_exact_in_target": row["evidence"] in items[k]["chunk_text"],
                    "semantic_cause": "requires diagnostic reading; not inferred automatically",
                }
            )
    csv_save(root / "diagnostics/disagreements.csv", diagnostics)
    atomic_json(
        root / "diagnostics/transition_counts.json",
        {
            f"{a}->{b}": sum(human[k] == a and models[KEY][k] == b for k in available[KEY])
            for a, b in sorted(transitions)
        },
    )
    # Same human-derived scales; preserve null in every derived record.
    for scale in SCALES:
        atomic_json(
            root / "evaluation" / f"derived_scale_{scale}.json",
            {
                "mapping": SCALES[scale],
                "human": {k: transform(v, scale) for k, v in human.items()},
                "models": {
                    m: {k: transform(v, scale) for k, v in p.items()} for m, p in models.items()
                },
                "not_new_annotation": True,
            },
        )
    excluded = {"item-1927"}
    sensitivity = {
        scale: {
            m: metrics(
                [human[k] for k in sorted(available[m] - excluded)],
                [models[m][k] for k in sorted(available[m] - excluded)],
                scale,
            )
            for m in MODELS
        }
        for scale in SCALES
    }
    result = {
        "status": "completed_offline_exploratory",
        "created_at": timestamp(),
        "scales": results,
        "sensitivity_excluding_possible_exposure": {
            "excluded": sorted(excluded),
            "results": sensitivity,
        },
        "model_names": NAMES,
        "technical": technical,
        "human_export_sha256": HUMAN_HASH,
        "bootstrap": {
            "iterations": iterations,
            "seed": 42,
            "unit": "query_id",
            "multiplicity": "unadjusted exploratory",
        },
        "majority_baseline": (
            "class frequencies from full calibration human; in-sample diagnostic only"
        ),
        "previous_arbiter_actual_model_id": "qwen/qwen3.8-27b; not Qwen3-8B",
        "no_human_reannotation": True,
        "audit_opened": False,
    }
    atomic_json(root / "evaluation/metrics.json", result)
    csv_save(root / "comparisons/model_comparison.csv", comparison_rows)
    csv_save(root / "comparisons/bootstrap_results.csv", boot_rows)
    atomic_json(
        root / "manifests/evaluation_manifest.json",
        {
            "created_at": timestamp(),
            "source_files_sha256": sources,
            "code_sha256": {
                str(Path(__file__)): file_hash(Path(__file__)),
                str(Path(__file__).with_name("gemma26_metrics.py")): file_hash(
                    Path(__file__).with_name("gemma26_metrics.py")
                ),
            },
            "human_sha256": HUMAN_HASH,
            "iterations": iterations,
            "seed": 42,
        },
    )
    if any(file_hash(Path(p)) != h for p, h in sources.items()):
        raise ValueError("Input artifacts changed")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    args = p.parse_args()
    result = evaluate(args.root)
    print({"status": result["status"], "output": str(args.root / "evaluation/metrics.json")})


if __name__ == "__main__":
    main()
