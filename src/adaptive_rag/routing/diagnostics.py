"""Stage4.2: saved-score diagnostics only; never fits or calls a retriever/model."""

import argparse
import csv
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, timestamp
from adaptive_rag.routing.features import PATTERNS, STRUCTURAL, WORDS, load_tokenizer, technical

SOURCE = Path("artifacts/stage4_1")
ROOT = Path("artifacts/stage4_2")
STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
TOL = 1e-12
THRESHOLDS = (0.0, 0.01, 0.02, 0.03, 0.05, 0.10)
CONFIG = {
    "version": "stage42-diagnostics-v1",
    "policy": "ridge_all",
    "fixed": "hybrid_rerank",
    "thresholds": THRESHOLDS,
    "tolerance": TOL,
    "word_upper_bounds": [10, 20, 30],
    "char_upper_bounds": [80, 160],
    "token_upper_bounds": [16, 32, 64],
    "predicted_margin_upper_bounds": [0.01, 0.03, 0.10],
    "distribution_quantiles": [0, 0.25, 0.5, 0.75, 0.9, 0.95, 1],
    "high_gap_threshold": 0.10,
    "ranked_query_export_size": 50,
    "small_group_n": 20,
    "group_inference": "descriptive only; no significance search or decisions",
    "transitions": "fractional mass 1/near-optimal-set-size, plus membership incidence",
    "missed": "gap>tau and regret>tau; no-switch-missed is a strict subset",
    "scope": "745 saved Validation; Train scores only for original target context; no held-out labels",
}
PROTOCOL = """# Stage 4.2 — зарегистрированные правила диагностики

Только сохранённые Stage4.1 Validation745 predictions/score matrix/rankings и тексты
этих же вопросов. Primary Ridge(all), Fixed hybrid_rerank и пул неизменны. Нет fit,
нового retrieval, embedding inference, LLM/LMStudio, Test/Audit/Calibration judgments
или Production annotation. Локальный pinned tokenizer используется только для
повторения query-only technical features; ни один FeatureBank не обучается.

G=O−F, D=R−F, regret=O−R; regret=G−D. Переключение — выбранная стратегия != Fixed.
При переключении beneficial D>tau, harmful D<−tau, иначе neutral; no-switch всегда
отдельно. Порог tau не меняет ни routes, ни predictions, ни scores, только диагностику.
Missed opportunity: G>tau и regret>tau; может сосуществовать с beneficial partial
switch. Отдельно no-switch-missed и полностью неиспользованная возможность D<=tau.
Экономия или смена имени стратегии сами по себе не считаются выигрышем качества.

Сетка near-ties [0,.01,.02,.03,.05,.10] определена до расчётов Stage4.2. Exact ties
с tolerance1e-12. Near-optimal set={s:O−score_s<=tau+tol}; все элементы сохраняются.
Переходы Fixed→predicted→Oracle: fractional1/|set|, одна единица массы на query.
Дополнительно incidence (сумма может превышать N) и точные множества/unique/tied/
all-zero. Fractional mass — описание принадлежности множеству, не реальные частоты
побед и не вероятности лучшей стратегии. Нет deterministic Oracle tie-choice.

Регрессия: MAE/RMSE/bias/R2/std/correlations абсолютных clipped Qhat; все6 pairwise
разностей, в том числе3 относительно Fixed; sign diagnostics с ties отдельно,
precision/recall положительного преимущества, error covariance, bins prediction
и actual score. Undefined correlations/R2/precision записываются null с denominators.
Точность абсолютного прогноза не равна корректности выбора стратегии. Никакого
recalibration, clipping change, нового classifier или нового policy threshold.

Все query types, фиксированные length bins и все existing binary technical/linguistic
индикаторы; source_group и найденные source_component только диагностика, не признаки.
Малые группы N<20 помечаются; пересекающиеся flags не суммируются. Gap/regret share
для disjoint partitions суммируются; posthoc ranking high regret не независимая
гипотеза. High gap G>=.10, top50 residual opportunity cases — только очередь анализа.
Никаких p-value searches. Source_group CI и Holm выводы Stage4.1 лишь воспроизводятся,
не новое доказательство. Near-tie robustness не заменяет label robustness.

Source Anchor остаётся weak binary convention, а не экспертным ground truth.
All-zero@5 не означает semantic unanswerable; Top10 anchor positions ограничены
saved rankings. Low/zero Oracle не означает отсутствие иных релевантных chunks.
Validation повторно используется: все выводы exploratory; причинные объяснения
и query-only Bayes ceiling из этих наблюдений не идентифицируются. HOLD сохраняется.
Stage4.3 — только предложение с отдельной авторизацией. Остановка после4.2.
"""


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def csv_save(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
                    for k, v in row.items()
                }
            )


def prepare():
    path = ROOT / "plans/STAGE4_2_PLAN.json"
    if path.exists():
        assert read_json(path)["configuration"] == json.loads(json.dumps(CONFIG))
        return
    completion = read_json(SOURCE / "completion.json")
    protected = {
        **read_json(SOURCE / "manifests/preservation.json"),
        **completion["artifact_hashes"],
    }
    for p in [
        SOURCE / "completion.json",
        Path("uv.lock"),
        Path(".gitignore"),
        Path(".env"),
        Path("docs/routing/STAGE4_1.md"),
        Path("tests/unit/test_stage41_router.py"),
    ]:
        if p.exists():
            protected[str(p)] = file_hash(p)
    for p in Path("src/adaptive_rag/routing").glob("*.py"):
        if not p.name.startswith("diagnostic"):
            protected[str(p)] = file_hash(p)
    for p in [Path("AGENTS.md"), Path("docs/PROGRESS.md"), Path("docs/PROJECT_STATE.md")]:
        dest = ROOT / "plans/prior_state" / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(p.read_bytes())
    for p, sha in protected.items():
        if file_hash(Path(p)) != sha:
            raise ValueError(f"Prior artifact changed before Stage4.2: {p}")
    save_json(ROOT / "plans/preservation.json", protected)
    (ROOT / "plans/STAGE4_2_PROTOCOL.md").write_text(PROTOCOL)
    save_json(
        path,
        {
            "registered_at": timestamp(),
            "configuration": CONFIG,
            "protocol_sha256": file_hash(ROOT / "plans/STAGE4_2_PROTOCOL.md"),
            "stage41_completion_sha256": file_hash(SOURCE / "completion.json"),
            "preservation_sha256": file_hash(ROOT / "plans/preservation.json"),
            "validation_sha256": file_hash(SOURCE / "datasets/validation.jsonl"),
            "validation_ids": [
                q["query_id"] for q in read_jsonl(SOURCE / "datasets/validation.jsonl")
            ],
            "prior_validation_already_observed": True,
            "new_stage42_thresholds_fixed_before_diagnostics": True,
        },
    )


def near_set(values, tau=0):
    a = np.asarray(values, dtype=float)
    if a.shape != (4,) or not np.isfinite(a).all() or tau < 0:
        raise ValueError("Four finite scores and nonnegative tau required")
    return [STRATEGIES[i] for i in np.flatnonzero(a.max() - a <= tau + TOL)]


def switch_class(selected, delta, tau=0):
    if selected == "hybrid_rerank":
        return "no_switch"
    if delta > tau + TOL:
        return "beneficial_switch"
    if delta < -tau - TOL:
        return "harmful_switch"
    return "neutral_switch"


def bucket(value, bounds):
    lower = 0
    for upper in bounds:
        if value <= upper:
            return f"({lower:g},{upper:g}]" if lower else f"[0,{upper:g}]"
        lower = upper
    return f">{lower:g}"


def ratio(a, b):
    return float(a / b) if b else None


def correlation(a, b, rank=False):
    if len(a) < 2 or np.std(a) < TOL or np.std(b) < TOL:
        return None
    return float(spearmanr(a, b).statistic if rank else np.corrcoef(a, b)[0, 1])


def regression(actual, predicted):
    a, p = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    e = p - a
    return {
        "n": len(a),
        "mae": float(np.mean(abs(e))),
        "rmse": float(np.sqrt(np.mean(e**2))),
        "bias_predicted_minus_actual": float(e.mean()),
        "r2": 1 - float(np.sum(e**2) / np.sum((a - a.mean()) ** 2)) if np.std(a) > TOL else None,
        "pearson": correlation(a, p),
        "spearman": correlation(a, p, True),
        "actual_mean": float(a.mean()),
        "predicted_mean": float(p.mean()),
        "actual_std": float(a.std()),
        "predicted_std": float(p.std()),
    }


def sign_metrics(actual, predicted, tau):
    a, p = np.asarray(actual), np.asarray(predicted)
    positive_a, positive_p = a > tau + TOL, p > tau + TOL
    tp = int(sum(positive_a & positive_p))
    fp = int(sum(~positive_a & positive_p))
    fn = int(sum(positive_a & ~positive_p))
    tn = int(sum(~positive_a & ~positive_p))
    actual_sign = np.where(a > tau + TOL, 1, np.where(a < -tau - TOL, -1, 0))
    predicted_sign = np.where(p > tau + TOL, 1, np.where(p < -tau - TOL, -1, 0))
    decisive = actual_sign != 0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision_positive": ratio(tp, tp + fp),
        "recall_positive": ratio(tp, tp + fn),
        "actual_decisive_n": int(sum(decisive)),
        "actual_tied_n": int(sum(~decisive)),
        "predicted_tied_n": int(sum(predicted_sign == 0)),
        "sign_accuracy_decisive": float(np.mean(actual_sign[decisive] == predicted_sign[decisive]))
        if any(decisive)
        else None,
        "sign_accuracy_all": float(np.mean(actual_sign == predicted_sign)),
    }


def load_rows():
    queries = read_jsonl(SOURCE / "datasets/validation.jsonl")
    with (SOURCE / "datasets/training_matrix.csv").open(encoding="utf-8", newline="") as stream:
        matrix = {r["query_id"]: r for r in csv.DictReader(stream) if r["split"] == "validation"}
    predictions = {
        r["query_id"]: r for r in read_jsonl(SOURCE / "predictions/ridge_all_quality.jsonl")
    }
    routes = read_json(SOURCE / "predictions/routes.json")["ridge_all"]
    assert len(queries) == len(matrix) == len(predictions) == len(routes) == 745
    tokenizer = load_tokenizer()
    tokens = tokenizer([q["query_text"] for q in queries], padding=False, truncation=False)[
        "input_ids"
    ]
    rows = []
    for q, route, ids in zip(queries, routes, tokens, strict=True):
        qid = q["query_id"]
        y = [float(matrix[qid][s + "_ndcg5"]) for s in STRATEGIES]
        pred = [float(predictions[qid][s]) for s in STRATEGIES]
        assert all(0 <= v <= 1 for v in y + pred)
        record = read_json(SOURCE / f"datasets/retrieval_records/{qid}.json")
        for s, value in zip(STRATEGIES, y, strict=True):
            assert abs(record["strategies"][s]["metrics"]["ndcg_at_5"] - value) < TOL
        assert route == STRATEGIES[int(np.argmax(pred))]
        selected = y[STRATEGIES.index(route)]
        fixed, oracle = y[-1], max(y)
        order = sorted(pred, reverse=True)
        features = dict(
            zip(
                (*STRUCTURAL, *PATTERNS, *WORDS, "question_word"),
                technical(q["query_text"], len(ids)),
                strict=True,
            )
        )
        row = {
            **q,
            **features,
            "selected_strategy": route,
            "fixed_score": fixed,
            "router_score": selected,
            "oracle_score": oracle,
            "oracle_gap": oracle - fixed,
            "regret": oracle - selected,
            "delta": selected - fixed,
            "switch_class": switch_class(route, selected - fixed),
            "optimal_set": near_set(y),
            "all_zero_at_5": oracle <= TOL,
            "unique_optimum": len(near_set(y)) == 1,
            "missed_opportunity": oracle - fixed > TOL and oracle - selected > TOL,
            "no_switch_missed": route == STRATEGIES[-1] and oracle - fixed > TOL,
            "high_gap": oracle - fixed >= CONFIG["high_gap_threshold"] - TOL,
            "predicted_top_margin": order[0] - order[1],
            "predicted_selected_gain": pred[STRATEGIES.index(route)] - pred[-1],
            "actual_best_alternative_gain": max(y[:3]) - fixed,
            "predicted_best_alternative_gain": max(pred[:3]) - pred[-1],
        }
        for i, s in enumerate(STRATEGIES):
            row["actual_" + s], row["predicted_" + s] = y[i], pred[i]
            mrr = record["strategies"][s]["metrics"]["mrr_at_10"]
            row["anchor_rank_" + s] = int(round(1 / mrr)) if mrr else None
        row["word_bin"] = bucket(features["words"], CONFIG["word_upper_bounds"])
        row["char_bin"] = bucket(features["chars"], CONFIG["char_upper_bounds"])
        row["token_bin"] = bucket(features["bge_tokens"], CONFIG["token_upper_bounds"])
        row["predicted_margin_bin"] = bucket(
            row["predicted_top_margin"], CONFIG["predicted_margin_upper_bounds"]
        )
        rows.append(row)
    return rows


def aggregate(rows, total_gap=None, total_regret=None):
    n = len(rows)
    gap, regret, delta = (sum(r[k] for r in rows) for k in ("oracle_gap", "regret", "delta"))
    result = {
        "n": n,
        "source_groups": len({r["source_group"] for r in rows}),
        "mean_gap": gap / n,
        "mean_regret": regret / n,
        "mean_delta": delta / n,
        "sum_gap": gap,
        "sum_regret": regret,
        "sum_delta": delta,
        "beneficial_gain_sum": sum(max(r["delta"], 0) for r in rows),
        "harmful_loss_sum": sum(max(-r["delta"], 0) for r in rows),
        "opportunity_n": sum(r["oracle_gap"] > TOL for r in rows),
        "missed_opportunity_n": sum(r["missed_opportunity"] for r in rows),
        "no_switch_missed_n": sum(r["no_switch_missed"] for r in rows),
        "high_gap_n": sum(r["high_gap"] for r in rows),
        "all_zero_at_5_n": sum(r["all_zero_at_5"] for r in rows),
        "unique_optimum_n": sum(r["unique_optimum"] for r in rows),
        "small_group": n < CONFIG["small_group_n"],
        "opportunity_rate": sum(r["oracle_gap"] > TOL for r in rows) / n,
        "switch_rate": sum(r["selected_strategy"] != STRATEGIES[-1] for r in rows) / n,
        "gap_share": ratio(gap, total_gap) if total_gap is not None else None,
        "regret_share": ratio(regret, total_regret) if total_regret is not None else None,
        "recovered_gap": ratio(delta, gap),
    }
    counts = Counter(r["switch_class"] for r in rows)
    for name in ("beneficial_switch", "harmful_switch", "neutral_switch", "no_switch"):
        result[name + "_n"] = counts[name]
        result[name + "_rate"] = counts[name] / n
    return result


def group_analysis(rows):
    result = []
    total_gap, total_regret = (sum(r[k] for r in rows) for k in ("oracle_gap", "regret"))
    partitions = (
        "query_type",
        "word_bin",
        "char_bin",
        "token_bin",
        "predicted_margin_bin",
        "source_group",
        "source_component",
    )
    binary = [
        *PATTERNS,
        *WORDS,
        "question_word",
        "high_gap",
        "all_zero_at_5",
        "unique_optimum",
        "missed_opportunity",
    ]
    for dimension in (*partitions, *binary):
        groups = defaultdict(list)
        for r in rows:
            groups[str(r[dimension])].append(r)
        for value, group in sorted(groups.items()):
            result.append(
                {
                    "dimension": dimension,
                    "value": value,
                    **aggregate(group, total_gap, total_regret),
                }
            )
    return result


def transitions(rows, tau):
    mass, incidence = Counter(), Counter()
    sets = Counter()
    for r in rows:
        opt = near_set([r["actual_" + s] for s in STRATEGIES], tau)
        sets[(r["selected_strategy"], "|".join(opt), r["all_zero_at_5"])] += 1
        for s in opt:
            mass[(r["selected_strategy"], s)] += 1 / len(opt)
            incidence[(r["selected_strategy"], s)] += 1
    return [
        {
            "tau": tau,
            "fixed": "hybrid_rerank",
            "predicted": a,
            "oracle_member": b,
            "fractional_mass": mass[(a, b)],
            "membership_count": incidence[(a, b)],
        }
        for a, b in itertools.product(STRATEGIES, repeat=2)
    ], [
        {"tau": tau, "predicted": a, "oracle_set": b, "all_zero_at_5": z, "n": n}
        for (a, b, z), n in sorted(sets.items())
    ]


def sensitivity(rows):
    result = []
    for tau in THRESHOLDS:
        counts = Counter(switch_class(r["selected_strategy"], r["delta"], tau) for r in rows)
        result.append(
            {
                "tau": tau,
                **{
                    c + "_n": counts[c]
                    for c in ("beneficial_switch", "harmful_switch", "neutral_switch", "no_switch")
                },
                "opportunity_n": sum(r["oracle_gap"] > tau + TOL for r in rows),
                "missed_opportunity_n": sum(
                    r["oracle_gap"] > tau + TOL and r["regret"] > tau + TOL for r in rows
                ),
                "no_switch_missed_n": sum(
                    r["oracle_gap"] > tau + TOL and r["selected_strategy"] == STRATEGIES[-1]
                    for r in rows
                ),
                "selected_near_optimal_n": sum(r["regret"] <= tau + TOL for r in rows),
                "selected_near_optimal_nonzero_n": sum(
                    r["regret"] <= tau + TOL and not r["all_zero_at_5"] for r in rows
                ),
                "nonzero_denominator": sum(not r["all_zero_at_5"] for r in rows),
                "unexploited_opportunity_n": sum(
                    r["oracle_gap"] > tau + TOL and r["delta"] <= tau + TOL for r in rows
                ),
                "mean_positive_excess_regret": sum(max(0, r["regret"] - tau) for r in rows)
                / len(rows),
                "mean_positive_excess_gap": sum(max(0, r["oracle_gap"] - tau) for r in rows)
                / len(rows),
            }
        )
    return result


def regression_tables(rows):
    absolute, relative, signs, calibration, actual_bins = [], [], [], [], []
    for s in STRATEGIES:
        actual = np.array([r["actual_" + s] for r in rows])
        pred = np.array([r["predicted_" + s] for r in rows])
        absolute.append(
            {
                "strategy": s,
                **regression(actual, pred),
                "prediction_zero_n": int(sum(pred == 0)),
                "prediction_one_n": int(sum(pred == 1)),
            }
        )
        for lo, hi in zip((0, 0.25, 0.5, 0.75), (0.25, 0.5, 0.75, 1), strict=True):
            idx = (pred >= lo) & ((pred <= hi) if hi == 1 else (pred < hi))
            if any(idx):
                calibration.append(
                    {"strategy": s, "lo": lo, "hi": hi, **regression(actual[idx], pred[idx])}
                )
        for value in sorted(set(actual)):
            idx = abs(actual - value) <= TOL
            actual_bins.append(
                {"strategy": s, "actual_score": value, **regression(actual[idx], pred[idx])}
            )
    for a, b in itertools.combinations(STRATEGIES, 2):
        actual = np.array([r["actual_" + a] - r["actual_" + b] for r in rows])
        pred = np.array([r["predicted_" + a] - r["predicted_" + b] for r in rows])
        relative.append({"left": a, "right": b, **regression(actual, pred)})
        for tau in THRESHOLDS:
            signs.append({"left": a, "right": b, "tau": tau, **sign_metrics(actual, pred, tau)})
    covariance = np.cov(
        np.array([[r["predicted_" + s] - r["actual_" + s] for s in STRATEGIES] for r in rows]),
        rowvar=False,
        ddof=0,
    )
    errors = [
        {"left": a, "right": b, "covariance": float(covariance[i, j])}
        for i, a in enumerate(STRATEGIES)
        for j, b in enumerate(STRATEGIES)
    ]
    return {
        "absolute_errors": absolute,
        "relative_errors": relative,
        "pairwise_signs": signs,
        "calibration_bins": calibration,
        "actual_score_bins": actual_bins,
        "error_covariance": errors,
    }


def analyze(rows):
    summary = aggregate(rows)
    summary.update(
        {
            "fixed_mean": float(np.mean([r["fixed_score"] for r in rows])),
            "router_mean": float(np.mean([r["router_score"] for r in rows])),
            "oracle_mean": float(np.mean([r["oracle_score"] for r in rows])),
        }
    )
    summary["regret_on_no_opportunity"] = sum(r["regret"] for r in rows if r["oracle_gap"] <= TOL)
    summary["regret_on_opportunities"] = sum(r["regret"] for r in rows if r["oracle_gap"] > TOL)
    summary["missed_gap_no_switch"] = sum(r["oracle_gap"] for r in rows if r["no_switch_missed"])
    summary["positive_gain_on_opportunities"] = sum(max(r["delta"], 0) for r in rows)
    summary["actual_oracle_below_one_n"] = sum(r["oracle_score"] < 1 - TOL for r in rows)
    summary["all_strategies_anchor_absent_top10_n"] = sum(
        all(r["anchor_rank_" + s] is None for s in STRATEGIES) for r in rows
    )
    summary["high_gap_regret_share"] = ratio(
        sum(r["regret"] for r in rows if r["high_gap"]), summary["sum_regret"]
    )
    summary["high_gap_gap_share"] = ratio(
        sum(r["oracle_gap"] for r in rows if r["high_gap"]), summary["sum_gap"]
    )
    summary["minimum_positive_gap"] = min(
        (r["oracle_gap"] for r in rows if r["oracle_gap"] > TOL), default=None
    )
    distributions = [
        {"variable": name, "quantile": q, "value": float(np.quantile([r[name] for r in rows], q))}
        for name in (
            "oracle_gap",
            "regret",
            "delta",
            "predicted_top_margin",
            "predicted_selected_gain",
        )
        for q in CONFIG["distribution_quantiles"]
    ]
    concentration = []
    for variable in ("oracle_gap", "regret"):
        ordered = sorted(rows, key=lambda r: (-r[variable], r["query_id"]))
        total = sum(r[variable] for r in ordered)
        for n in (10, 25, 50, 100):
            concentration.append(
                {
                    "variable": variable,
                    "top_n": n,
                    "share": ratio(sum(r[variable] for r in ordered[:n]), total),
                }
            )
    correlations = [
        {
            "feature": feature,
            "outcome": target,
            "spearman": correlation([r[feature] for r in rows], [r[target] for r in rows], True),
        }
        for feature in STRUCTURAL
        for target in ("oracle_gap", "regret", "delta")
    ]
    transitions_out, set_counts = [], []
    for tau in THRESHOLDS:
        a, b = transitions(rows, tau)
        transitions_out += a
        set_counts += b
    by_action = [
        {"action": c, **aggregate([r for r in rows if r["switch_class"] == c])}
        for c in sorted({r["switch_class"] for r in rows})
    ]
    candidate_rows = sorted(
        [r for r in rows if r["missed_opportunity"]],
        key=lambda r: (-r["regret"], -r["oracle_gap"], r["query_id"]),
    )[: CONFIG["ranked_query_export_size"]]
    return {
        "summary": summary,
        "per_query": rows,
        "switch_decomposition": by_action,
        "groups": group_analysis(rows),
        "distributions": distributions,
        "concentration": concentration,
        "feature_correlations": correlations,
        "near_tie_sensitivity": sensitivity(rows),
        "transitions": transitions_out,
        "optimal_set_counts": set_counts,
        "high_unrealized_queries": candidate_rows,
        **regression_tables(rows),
        "decision_errors": [
            {
                "target": actual,
                "prediction": predicted,
                **regression([r[actual] for r in rows], [r[predicted] for r in rows]),
            }
            for actual, predicted in (
                ("delta", "predicted_selected_gain"),
                ("actual_best_alternative_gain", "predicted_best_alternative_gain"),
            )
        ],
    }


def run(output=ROOT):
    output = Path(output)
    if output.resolve() != ROOT.resolve() and not output.resolve().is_relative_to(Path("/tmp")):
        raise ValueError(
            "Outputs restricted to Stage4.2 or /tmp replay; prior artifacts are read-only"
        )
    prepare()
    plan = read_json(ROOT / "plans/STAGE4_2_PLAN.json")
    assert plan["protocol_sha256"] == file_hash(ROOT / "plans/STAGE4_2_PROTOCOL.md")
    for p, sha in read_json(ROOT / "plans/preservation.json").items():
        assert file_hash(Path(p)) == sha, p
    rows = load_rows()
    assert [r["query_id"] for r in rows] == plan["validation_ids"]
    result = analyze(rows)
    with (SOURCE / "datasets/training_matrix.csv").open(encoding="utf-8", newline="") as stream:
        train = [r for r in csv.DictReader(stream) if r["split"] == "train"]
    result["train_context"] = {
        "n": len(train),
        "strategy_means": {
            s: sum(float(r[s + "_ndcg5"]) for r in train) / len(train) for s in STRATEGIES
        },
        "query_type_counts": dict(Counter(r["query_type"] for r in train)),
        "targets": read_json(SOURCE / "metrics/targets_train.json"),
        "interpretation": "Descriptive Train target context only; no Train predictions/refit",
    }
    save_json(output / "metrics.json", {k: v for k, v in result.items() if k != "per_query"})
    for name, values in result.items():
        if isinstance(values, list):
            csv_save(output / "tables" / (name + ".csv"), values)
    save_json(output / "per_query.json", rows)
    execution = {
        "timestamp": timestamp(),
        "configuration": CONFIG,
        "code_sha256": {
            str(p): file_hash(p) for p in Path("src/adaptive_rag/routing").glob("diagnostic*.py")
        },
        "plan_sha256": file_hash(ROOT / "plans/STAGE4_2_PLAN.json"),
        "offline": True,
    }
    execution_path = (
        output
        / "manifests"
        / ("execution-" + str(len(list((output / "manifests").glob("execution-*.json")))) + ".json")
    )
    save_json(execution_path, execution)
    print(json.dumps(result["summary"], ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    prepare() if args.prepare else run(args.output)


if __name__ == "__main__":
    main()
