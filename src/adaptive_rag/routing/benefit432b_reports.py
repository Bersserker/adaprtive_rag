"""Frozen-OOF utility, advantage errors and probability reliability diagnostics."""

import argparse
import csv
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, roc_auc_score

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.benefit432b import ROOT, TOL, outcomes
from adaptive_rag.routing.data import STRATEGIES
from adaptive_rag.routing.evaluate import holm, paired_test
from adaptive_rag.routing.robust432 import save
from adaptive_rag.routing.robust432_reports import csv_save, metrics, table

NOTE = (
    "Exploratory Train-only grouped nested CV on weak Source Anchor labels, not expert qrels. "
    "Paired group CIs condition on OOF outcomes; shared training folds and tuning dependence "
    "are not refitted in bootstrap. No independent superiority/non-inferiority claim. "
    "Both new families omit TFIDF, unlike Ridge controls: representation/targets/family differ. "
    "No external evaluation, Test/Audit/Calibration/LLM/retrieval calls. "
    "Online end-to-end p95 remains unmeasured; HOLD and duplicate-ID provenance blocker remain."
)


def policy_metrics(y, choice, a0, a2):
    row = metrics(y, choice, a0)
    selected = y[np.arange(len(y)), choice]
    switch = choice != 3
    headroom = y.max(1) - y[:, 3] > TOL
    row.update(
        {
            "delta_A2": float(np.mean(selected - a2)),
            "loss_fraction_of_gross_gain": row["gross_loss"] / row["gross_gain"]
            if row["gross_gain"] > 0
            else None,
            "beneficial_harmful_ratio": row["beneficial"] / row["harmful"]
            if row["harmful"]
            else None,
            "switch_rate": float(switch.mean()),
            "headroom_switch_recall": float(np.sum(switch & headroom) / headroom.sum())
            if headroom.any()
            else None,
            "headroom_switch_precision": float(np.mean(headroom[switch])) if switch.any() else None,
            "beneficial_switch_precision": row["beneficial"] / int(switch.sum())
            if switch.any()
            else None,
            "beneficial_headroom_capture": row["beneficial"] / int(headroom.sum())
            if headroom.any()
            else None,
        }
    )
    return row


def calibration(prob, prior, labels, indices=None):
    ids = np.arange(len(labels)) if indices is None else np.flatnonzero(indices)
    if not len(ids):
        return {"n": 0, "brier": None, "prior_brier": None}
    target = np.eye(3)[labels[ids]]
    error = np.sum((prob[ids] - target) ** 2, axis=2)
    prior_error = np.sum((prior[ids] - target) ** 2, axis=2)
    return {
        "n": len(ids),
        "brier": float(error.mean()),
        "prior_brier": float(prior_error.mean()),
        **{s + "_brier": float(error[:, j].mean()) for j, s in enumerate(STRATEGIES[:3])},
    }


def reliability(prob, labels, predictor):
    rows = []
    for s, strategy in enumerate(STRATEGIES[:3]):
        for c, outcome in enumerate(("beneficial", "neutral", "harmful")):
            p = prob[:, s, c]
            bins = np.minimum((p * 10).astype(int), 9)
            for k in range(10):
                flag = bins == k
                rows.append(
                    {
                        "predictor": predictor,
                        "strategy": strategy,
                        "outcome": outcome,
                        "bin": k,
                        "lower": k / 10,
                        "upper": (k + 1) / 10,
                        "count": int(flag.sum()),
                        "mean_probability": float(p[flag].mean()) if flag.any() else None,
                        "observed_frequency": float(np.mean(labels[flag, s] == c))
                        if flag.any()
                        else None,
                    }
                )
    return rows


def regression_errors(pred, target, policy):
    rows = []
    labels = outcomes(target)
    for j, strategy in enumerate(STRATEGIES[:3]):
        for name, mask in [
            ("all", np.ones(len(target), bool)),
            ("beneficial", labels[:, j] == 0),
            ("neutral", labels[:, j] == 1),
            ("harmful", labels[:, j] == 2),
        ]:
            a, b = pred[mask, j], target[mask, j]
            correlation = (
                float(spearmanr(a, b).statistic)
                if len(a) > 1 and np.ptp(a) > 0 and np.ptp(b) > 0
                else None
            )
            rows.append(
                {
                    "policy": policy,
                    "strategy": strategy,
                    "outcome": name,
                    "n": len(a),
                    "prediction_min": float(a.min()) if len(a) else None,
                    "prediction_max": float(a.max()) if len(a) else None,
                    "mean_error": float(np.mean(a - b)) if len(a) else None,
                    "rmse": float(np.sqrt(np.mean((a - b) ** 2))) if len(a) else None,
                    "mae": float(np.mean(abs(a - b))) if len(a) else None,
                    "spearman": correlation,
                }
            )
    return rows


def run():
    d = np.load(ROOT / "oof.npz")
    member = read_json(ROOT / "oof_membership.json")
    y, groups = d["y"], np.array(member["groups"])
    policies = {k[:-6]: d[k] for k in d.files if k.endswith("_route")}
    quality = {k: y[np.arange(len(y)), choice] for k, choice in policies.items()}
    rows = [
        {"policy": k, **policy_metrics(y, c, quality["A0"], quality["A2"])}
        for k, c in policies.items()
    ]
    csv_save(ROOT / "comparison.csv", rows)
    comparisons = {}
    bootstrap = {}
    ordered = sorted(set(groups))
    positions = [np.flatnonzero(groups == g) for g in ordered]
    sizes = np.array([len(p) for p in positions])
    draws = np.random.default_rng(42).integers(0, len(ordered), size=(2000, len(ordered)))
    for candidate in ("B1", "C1"):
        for reference in ("fixed_hybrid_rerank", "A0", "A2"):
            key = candidate + "__vs__" + reference
            comparisons[key] = paired_test(quality[candidate], quality[reference], groups)
            delta = quality[candidate] - quality[reference]
            sums = np.array([delta[p].sum() for p in positions])
            bootstrap[key] = sums[draws].sum(1) / sizes[draws].sum(1)
    holm(comparisons)
    gap = y.max(1) - y[:, 3]
    sums = np.array([gap[p].sum() for p in positions])
    bootstrap["oracle_gap"] = sums[draws].sum(1) / sizes[draws].sum(1)
    np.savez_compressed(ROOT / "bootstrap.npz", draws=draws, group_sizes=sizes, **bootstrap)
    save(
        ROOT / "statistics.json",
        {
            "family6": comparisons,
            "oracle_gap": float(gap.mean()),
            "oracle_gap_ci": np.quantile(bootstrap["oracle_gap"], [0.025, 0.975]).tolist(),
            "groups": ordered,
            "unadjusted_ci": True,
            "exploratory": True,
        },
    )
    actual_delta = y[:, :3] - y[:, 3, None]
    labels = outcomes(actual_delta)
    zero = y.max(1) <= TOL
    tie = np.sum(abs(y - y.max(1)[:, None]) <= TOL, axis=1) > 1
    breakdown, calrows = [], []
    partitions = [
        ("query_type", np.array(member["query_types"])),
        ("outer_fold", d["fold"]),
        ("all_zero", zero),
        ("optimal_tie", tie),
    ]
    raw_technical = np.load("artifacts/stage4_3_1/matrices/technical.npz")["train"]
    length_references = {}
    for name, coordinate in (("chars", 0), ("words", 1), ("bge_tokens", 10)):
        edges = np.quantile(raw_technical[:, coordinate], [0.25, 0.5, 0.75])
        length_references[name] = edges.tolist()
        partitions.append(
            (
                name + "_train_quartile",
                np.searchsorted(edges, raw_technical[:, coordinate], side="right"),
            )
        )
    save(
        ROOT / "diagnostic_length_bins.json",
        {
            "quantiles": length_references,
            "scope": "pooled Train descriptive only, never fit/selection inputs",
        },
    )
    for grouping, values in partitions:
        for value in sorted(set(values)):
            mask = values == value
            for k, choice in policies.items():
                breakdown.append(
                    {
                        "grouping": grouping,
                        "group": str(value),
                        "policy": k,
                        **policy_metrics(
                            y[mask], choice[mask], quality["A0"][mask], quality["A2"][mask]
                        ),
                    }
                )
            calrows.append(
                {
                    "grouping": grouping,
                    "group": str(value),
                    **calibration(d["C1_probabilities"], d["C1_prior_probabilities"], labels, mask),
                }
            )
    csv_save(ROOT / "breakdown.csv", breakdown)
    csv_save(ROOT / "calibration_breakdown.csv", calrows)
    cal = calibration(d["C1_probabilities"], d["C1_prior_probabilities"], labels)
    rel = reliability(d["C1_probabilities"], labels, "C1") + reliability(
        d["C1_prior_probabilities"], labels, "fold_train_prior"
    )
    csv_save(ROOT / "reliability.csv", rel)
    ece = []
    for predictor in ("C1", "fold_train_prior"):
        for strategy in STRATEGIES[:3]:
            for outcome in ("beneficial", "neutral", "harmful"):
                sub = [
                    r
                    for r in rel
                    if r["predictor"] == predictor
                    and r["strategy"] == strategy
                    and r["outcome"] == outcome
                    and r["count"]
                ]
                value = sum(
                    r["count"] * abs(r["mean_probability"] - r["observed_frequency"]) for r in sub
                ) / len(y)
                ece.append(
                    {
                        "predictor": predictor,
                        "strategy": strategy,
                        "outcome": outcome,
                        "ece10": value,
                    }
                )
    csv_save(ROOT / "ece.csv", ece)
    save(
        ROOT / "calibration.json",
        {
            **cal,
            "definition": "mean over queries and strategies of sum over3class errors; range[0,2]",
            "calibrator_fitted": False,
        },
    )
    regression = regression_errors(d["B1_advantage"], actual_delta, "B1") + regression_errors(
        d["C1_advantage"], actual_delta, "C1"
    )
    csv_save(ROOT / "advantage_errors.csv", regression)
    magnitudes = []
    for outer in range(5):
        state = read_json(ROOT / f"fits/outer{outer}/0/fold.json")["conditional_stats"]
        for j, strategy in enumerate(STRATEGIES[:3]):
            magnitudes.append(
                {
                    "outer_fold": outer,
                    "strategy": strategy,
                    "beneficial_train": state["counts"][j][0],
                    "neutral_train": state["counts"][j][1],
                    "harmful_train": state["counts"][j][2],
                    "conditional_gain": state["gain"][j],
                    "conditional_loss": state["loss"][j],
                }
            )
    csv_save(ROOT / "fold_conditional_magnitudes.csv", magnitudes)
    sensitivity = []
    for tolerance in (1e-12, 0.005, 0.01, 0.02, 0.05):
        for k, choice in policies.items():
            delta = quality[k] - y[:, 3]
            switch = choice != 3
            headroom = gap > tolerance
            sensitivity.append(
                {
                    "tolerance": tolerance,
                    "policy": k,
                    "beneficial": int(np.sum(switch & (delta > tolerance))),
                    "harmful": int(np.sum(switch & (delta < -tolerance))),
                    "neutral": int(np.sum(switch & (abs(delta) <= tolerance))),
                    "no_switch": int(np.sum(~switch)),
                    "headroom_queries": int(headroom.sum()),
                    "missed": int(np.sum(headroom & (delta <= tolerance))),
                    "delta_fixed_unchanged": float(delta.mean()),
                }
            )
    csv_save(ROOT / "near_tie_sensitivity.csv", sensitivity)
    headroom_diagnostics = []
    for candidate in ("B1", "C1"):
        score = d[candidate + "_advantage"].max(1)
        truth = gap > TOL
        headroom_diagnostics.append(
            {
                "policy": candidate,
                "headroom_queries": int(truth.sum()),
                "score_min": float(score.min()),
                "score_max": float(score.max()),
                "roc_auc": float(roc_auc_score(truth, score))
                if np.unique(truth).size == 2
                else None,
                "average_precision": float(average_precision_score(truth, score))
                if truth.any()
                else None,
                "prevalence": float(truth.mean()),
                "score_is_probability_of_any_benefit": False,
            }
        )
    csv_save(ROOT / "headroom_diagnostics.csv", headroom_diagnostics)
    perquery = []
    for k, choice in policies.items():
        for i, c in enumerate(choice):
            delta = quality[k][i] - y[i, 3]
            item = {
                "policy": k,
                "query_id": member["query_ids"][i],
                "source_component": groups[i],
                "query_type": member["query_types"][i],
                "outer_fold": int(d["fold"][i]),
                "strategy": STRATEGIES[c],
                "ndcg5": quality[k][i],
                "fixed": y[i, 3],
                "oracle": y[i].max(),
                "delta_fixed": delta,
                "regret": y[i].max() - quality[k][i],
                "all_zero": bool(zero[i]),
                "optimal_tie": bool(tie[i]),
                "category": "no_switch"
                if c == 3
                else "beneficial"
                if delta > TOL
                else "harmful"
                if delta < -TOL
                else "neutral",
            }
            perquery.append(item)
    csv_save(ROOT / "oof_predictions.csv", perquery)
    timing = [read_json(p) for p in sorted((ROOT / "fits").rglob("head*.json"))]
    state = read_json(ROOT / "status.json")
    costs = {
        "fit_head_checkpoints": len(timing),
        "actual_fit_calls": sum(t["fitted"] for t in timing),
        "training_checkpoint_seconds": {
            f: sum(t["fit_seconds"] for t in timing if t["family"] == f) for f in ("B1", "C1")
        },
        "warnings": [t["warnings"] for t in timing if t["warnings"]],
        "worker_wall_seconds": (
            datetime.fromisoformat(state["completed_at"])
            - datetime.fromisoformat(state["started_at"])
        ).total_seconds(),
        "online_latency_measured": False,
        "router_inference_benchmarked": False,
    }
    save(ROOT / "costs.json", costs)
    figures(d, rows, comparisons, rel, sensitivity, regression, quality)
    reports(rows, comparisons, cal, ece, regression, headroom_diagnostics, costs, sensitivity)


def reports(rows, comparisons, cal, ece, regression, headroom, costs, sensitivity):
    byname = {r["policy"]: r for r in rows}
    comparison_table = table(
        rows,
        ["policy", "ndcg5", "delta_fixed", "delta_A0", "delta_A2", "mean_regret", "recovered_gap"],
    )
    stat_table = table(
        [
            {
                "comparison": k,
                "delta": v["delta_ndcg5"],
                "CI95": str(v["ci"]),
                "Holm_p": v["holm_adjusted_p"],
            }
            for k, v in comparisons.items()
        ],
        ["comparison", "delta", "CI95", "Holm_p"],
    )
    switch_table = table(
        rows,
        [
            "policy",
            "beneficial",
            "harmful",
            "neutral",
            "no_switch",
            "missed",
            "gross_gain",
            "gross_loss",
            "loss_fraction_of_gross_gain",
        ],
    )
    selection = []
    for f in range(5):
        saved = read_json(ROOT / f"selections/outer{f}_inner.json")
        selection.append({"fold": f, "B1": saved["B1"]["selected"], "C1": saved["C1"]["selected"]})
    selected_table = table(selection, ["fold", "B1", "C1"])
    errors = table(
        [r for r in regression if r["outcome"] == "all"],
        ["policy", "strategy", "prediction_min", "prediction_max", "rmse", "mae", "spearman"],
    )
    calibration_text = table(
        [
            {"predictor": "C1", "Brier": cal["brier"]},
            {"predictor": "fold_train_prior", "Brier": cal["prior_brier"]},
        ],
        ["predictor", "Brier"],
    )
    practical = [
        f
        for f in ("B1", "C1")
        if byname[f]["delta_fixed"] >= 0.02
        and comparisons[f + "__vs__fixed_hybrid_rerank"]["ci"][0] > 0
    ]
    conclusion = (
        "Кандидаты, достигшие offline +.02 и положительной нижней CI: " + str(practical) + ". "
        "Online latency criterion не проверен. Не выбирать семейство по OOF для дополнительных "
        "попыток: это development selection с оптимизмом. Полные модели/thresholds выбраны "
        "отдельным innerCV полного Train и сохранены без независимой оценки."
    )
    interpretation = (
        "Отсутствие практически значимого прироста в данном ограниченном search space — "
        "отрицательный результат, а не доказательство бесполезности любых query-only моделей. "
        "Сравнивайте число beneficial с harmful, величину выигрыша/ущерба и missed opportunities: "
        "снижение вредных переключений при почти полном отказе от адаптации не решает задачу. "
        "Brier сочетает calibration и discrimination; ECE зависит от фиксированных bins, "
        "не означает выполненную probability calibration. Постоянные class-conditional "
        "magnitudes C1 не учитывают зависимость тяжести исхода от конкретного вопроса. "
        "Качество query-only признаков может ограничивать прогноз, но причинный потолок "
        "не идентифицирован: weak labels, pooling, малый Train, representation и алгоритм смешаны."
    )
    documents = {
        "NONLINEAR_ADVANTAGE_REPORT.md": "# B1 — нелинейный advantage\n\n"
        + comparison_table
        + "\n\n"
        + errors
        + (
            "\n\nHistGradientBoosting — предусмотренный прежним proposal малый nonlinear "
            "equivalent. Глубины3/5 и100iterations, maxbins63; переключение по "
            "положительному predicted advantage, без clipping. TFIDF отсутствует у обоих "
            "новых семейств; нельзя приписывать разность с A2 исключительно нелинейности.\n\n"
        )
        + selected_table,
        "BENEFIT_RISK_ROUTER_REPORT.md": "# C1 — benefit/risk\n\n"
        + switch_table
        + "\n\n"
        + calibration_text
        + (
            "\n\nТри независимых strategy-specific multinomial/binary heads. Фиксированный "
            "порядок классов benefit/neutral/harm. Missing class probability0, missing "
            "magnitude0; singleton — константа. "
            "Utility=Pbenefit×foldTrainGain−Pharm×foldTrainLoss. Fold statistics/priors "
            "сохранены отдельно; человека/Oracle class на inference нет.\n\n"
        )
        + selected_table,
        "GROUPED_CROSSFIT_COMPARISON.md": "# Grouped crossfit comparison\n\n"
        + comparison_table
        + "\n\n"
        + stat_table
        + "\n\n"
        + selected_table
        + (
            "\n\nFolds и universe полностью совпадают с4.3.2A; OOF контролей переиспользованы "
            "без fit. Все outer результаты исключают целиком source_component. Условные "
            "статистики C1 и все preprocessing refs соответствуют headTrain. FullTrain "
            "итоговые модели не использованы для OOF. Holm family6 заранее зарегистрирована; "
            "CI не familywise-adjusted."
        ),
        "CALIBRATION_REPORT.md": "# C1 probability diagnostics\n\n"
        + calibration_text
        + "\n\n"
        + table(ece, ["predictor", "strategy", "outcome", "ece10"])
        + (
            "\n\nMulticlass Brier=sum3squared errors, mean over query/strategy, диапазон[0,2]. "
            "Prior baseline обучен только на outerTrain. Reliability:10fixed equalwidth bins "
            "perclass/perstrategy, counts/mean confidence/observed frequency, empty "
            "bins=null. Никакого calibrator fit. Разбивки allzero/tie/querytype — "
            "calibration_breakdown.csv; не независимые subgroup tests."
        ),
        "SWITCH_UTILITY_ANALYSIS.md": "# Switch utility and headroom\n\n"
        + switch_table
        + "\n\n"
        + table(
            headroom, ["policy", "headroom_queries", "roc_auc", "average_precision", "prevalence"]
        )
        + (
            "\n\nHeadroom score=max expected advantage, не P(any benefit): корреляция исходов "
            "стратегий не игнорируется через искусственную формулу независимости. Headroom "
            "switch recall и beneficial capture различаются: переключение при наличии "
            "возможности ещё не гарантирует выбор полезной стратегии. Near-tie sensitivity в "
            "near_tie_sensitivity.csv только меняет интерпретацию категорий, не маршруты или "
            "nDCG. Остальные conditional breakdowns в breakdown.csv."
        ),
        "STAGE_4_3_2B_SUMMARY.md": "# Stage4.3.2B — результаты\n\n"
        + comparison_table
        + "\n\n"
        + stat_table
        + "\n\n"
        + switch_table
        + "\n\n"
        + calibration_text
        + "\n\nTraining/checkpoint cost: "
        + str(costs),
        "NEXT_STAGE_PROPOSAL.md": (
            "# Следующий этап — только предложение\n\nЕсли практического прироста нет, не "
            "продолжать автоматический перебор query-only. Для отдельного согласования:\n\n1. "
            "Retrieval-probe routing: заранее задать один дешёвый probe, его "
            "score/distribution features, общий бюджет и honest grouped evaluation; заново "
            "измерить полную online стоимость. Probe в этой итерации не запускался.\n2. "
            "Cost-aware adaptation: заранее фиксировать quality tolerance и целевую "
            "стоимость; различать сокращение модельных вызовов/теоретическую стоимость и "
            "измеренную end-to-end latency. Fixed остаётся comparator; нельзя скрывать "
            "quality loss.\n3. Независимая экспертная валидация: согласовать отдельный blind "
            "протокол и completeness pooling; weak Source Anchor не semantic gold. Не "
            "открывать закрытые Audit/Test/Calibration автоматически.\n4. Отрицательный "
            "результат: представить ограниченный Train-only search space, gain/loss баланс и "
            "uncertainty без утверждения абсолютного query-only потолка.\n\nКаждый пункт "
            "требует отдельной авторизации. Переход на независимый домен/проверку online "
            "требует заранее замороженной политики; раскрытые Validation/LangChain не "
            "восстанавливают независимость. FreshStack text-version provenance blocker "
            "остаётся открытым."
        ),
    }
    findings = (
        "\n\n## Фактическая интерпретация\n\n"
        "B1 переключается на60/3061вопросах (1.96%):22beneficial,10harmful,28neutral; "
        "53.62%grossgain поглощеноharmfulloss. Нереализованы515/537opportunities; "
        "закрыто1.91%OracleGap. К A0 unadjustedCI положителен, но Holm p=0.1146 "
        "не поддерживает familywise утверждение превосходства. К Fixed интервал "
        "включает0 и практический порог+.02 не достигнут.\n\n"
        "C1 делает6switches (0.196%):1beneficial,2harmful,3neutral; остаётся наFixed "
        "3055раз. Это почти отказ от адаптации, с536/537missedopportunities. "
        "Brier0.551208 против0.560517foldTrainprior означает небольшое улучшение "
        "вероятностного прогноза по weak outcomes, не полезную decision policy.\n\n"
        "Диагностический headroom ROC-AUC B1=.5581,C1=.5705; AP=.2308/.2362 при "
        "prevalence=.1754. Это ограниченное ранжирование возможностей без доказанного "
        "приростаutility. Ошибки magnitude существенны: для истинно beneficial "
        "альтернатив B1 сильно недооценивает advantage, что показано условными bias/MAE. "
        "Train-fold gain/loss/частоты классов доступны вfold_conditional_magnitudes.csv. "
        "Связи с длинами и querytype — descriptive breakdown, не основание retuning."
    )
    diagnostic_rows = list(csv.DictReader((ROOT / "breakdown.csv").read_text().splitlines()))
    diagnostic_rows = [
        r
        for r in diagnostic_rows
        if r["policy"] in ("B1", "C1")
        and r["grouping"] in ("query_type", "all_zero", "optimal_tie")
    ]
    documents["SWITCH_UTILITY_ANALYSIS.md"] += "\n\n" + table(
        diagnostic_rows,
        [
            "grouping",
            "group",
            "policy",
            "n",
            "delta_fixed",
            "beneficial",
            "harmful",
            "neutral",
            "no_switch",
            "missed",
        ],
    )
    documents["SWITCH_UTILITY_ANALYSIS.md"] += (
        "\n\nAll-zero225queries сохранены:12нейтральныхswitchesB1 и2C1, безgain/loss. "
        "Unique optimum727queries: B1delta−.001711; tied optimum2334queries "
        "(включаяallzero):+.002408. Это описательная неоднородность, не subgroup significance. "
        "20из22beneficialB1 — exact technical,2 — procedure; conceptual1152вопроса "
        "дают150missedopportunities и0beneficial. Ни querytype,ни источник не входят "
        "в input model; это posthoc exploratory breakdown без retuning. "
        "Near-tie0.005/.01/.02 не меняет ни countsB1/C1,ни537headroom. При.05 "
        "headroom532,missedB1510/C1531; switch categories остаются22/10/28 и1/2/3. "
        "Ключевой отрицательный вывод не определяется near-tie cutoff; quality means "
        "во всех случаях неизменны."
    )
    documents["BENEFIT_RISK_ROUTER_REPORT.md"] += "\n\n" + table(
        list(csv.DictReader((ROOT / "fold_conditional_magnitudes.csv").read_text().splitlines())),
        [
            "outer_fold",
            "strategy",
            "beneficial_train",
            "neutral_train",
            "harmful_train",
            "conditional_gain",
            "conditional_loss",
        ],
    )
    for filename, body in documents.items():
        (ROOT / filename).write_text(
            body + "\n\n" + conclusion + "\n\n" + interpretation + findings + "\n\n" + NOTE + "\n"
        )
    save(
        ROOT / "report_manifest.json",
        {
            "reports": list(documents),
            "practical_offline_candidates": practical,
            "hold": True,
            "next_stage": "not_started",
        },
    )


def figures(d, rows, comparisons, reliability_rows, sensitivity, regression, quality):
    out = ROOT / "figures"
    out.mkdir(exist_ok=True)

    def emit(name, fig):
        fig.tight_layout()
        fig.savefig(out / (name + ".png"), dpi=300)
        fig.savefig(out / (name + ".svg"))
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    names = list(comparisons)
    means = [comparisons[k]["delta_ndcg5"] for k in names]
    lower = [means[i] - comparisons[k]["ci"][0] for i, k in enumerate(names)]
    upper = [comparisons[k]["ci"][1] - means[i] for i, k in enumerate(names)]
    ax.errorbar(range(6), means, yerr=[lower, upper], fmt="o", capsize=4)
    ax.set_xticks(
        range(6),
        [k.replace("__vs__", "\nvs ").replace("fixed_hybrid_rerank", "Fixed") for k in names],
    )
    ax.axhline(0, color="black")
    ax.axhline(0.02, color="grey", linestyle="--")
    ax.set_ylabel("Delta nDCG5; paired95% CI (exploratory)")
    emit("paired_deltas", fig)
    selected = [r for r in rows if r["policy"] in ("A0", "A2", "D1", "B1", "C1")]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(selected))
    ax.bar(x - 0.18, [r["gross_gain"] for r in selected], width=0.36, label="Gross gain")
    ax.bar(x + 0.18, [r["gross_loss"] for r in selected], width=0.36, label="Harmful loss")
    ax.set_xticks(x, [r["policy"] for r in selected])
    ax.legend()
    ax.set_ylabel("nDCG5 contribution")
    emit("gain_loss", fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for j, ax in enumerate(axes):
        target = d["y"][:, j] - d["y"][:, 3]
        ax.scatter(target, d["B1_advantage"][:, j], s=3, alpha=0.3, label="B1")
        ax.scatter(target, d["C1_advantage"][:, j], s=3, alpha=0.3, label="C1")
        ax.plot([-1, 1], [-1, 1], color="grey")
        ax.set_title(STRATEGIES[j])
        ax.set_xlabel("Actual advantage")
        ax.set_ylabel("Predicted advantage")
    axes[0].legend()
    emit("advantage_predictions", fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, outcome in zip(axes, ("beneficial", "neutral", "harmful"), strict=True):
        for s in STRATEGIES[:3]:
            sub = [
                r
                for r in reliability_rows
                if r["predictor"] == "C1"
                and r["strategy"] == s
                and r["outcome"] == outcome
                and r["count"]
            ]
            ax.plot(
                [r["mean_probability"] for r in sub],
                [r["observed_frequency"] for r in sub],
                marker="o",
                label=s,
            )
        ax.plot([0, 1], [0, 1], color="grey")
        ax.set_title(outcome)
        ax.set_xlabel("Mean probability")
        ax.set_ylabel("Observed frequency")
    axes[0].legend(fontsize=7)
    emit("reliability", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for name in ("A0", "A2", "D1", "B1", "C1"):
        sub = [r for r in sensitivity if r["policy"] == name]
        ax.plot([r["tolerance"] for r in sub], [r["missed"] for r in sub], marker="o", label=name)
    ax.legend()
    ax.set_xlabel("Near-tie diagnostic tolerance")
    ax.set_ylabel("Missed opportunities")
    emit("near_ties", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for name in ("A0", "A2", "D1", "B1", "C1"):
        ax.hist(d["y"].max(1) - quality[name], bins=30, histtype="step", label=name)
    ax.legend()
    ax.set_xlabel("Oracle regret")
    emit("regret", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    bottom = np.zeros(len(selected))
    for strategy in STRATEGIES:
        height = np.array([r[strategy + "_routes"] / r["n"] for r in selected])
        ax.bar([r["policy"] for r in selected], height, bottom=bottom, label=strategy)
        bottom += height
    ax.legend(fontsize=8)
    ax.set_ylabel("OOF route proportion")
    emit("routes", fig)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
