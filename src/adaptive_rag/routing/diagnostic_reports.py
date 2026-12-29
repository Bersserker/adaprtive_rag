"""Stage4.2 descriptive reports and figures, from saved diagnostics only."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.diagnostics import ROOT, SOURCE, STRATEGIES, save_json
from adaptive_rag.routing.features import PATTERNS

LIMITS = """Все выводы exploratory на повторно использованной Validation745/131 source groups.
Source Anchor — weak binary convention, не полная экспертная релевантность.
Неразмеченные chunks численно0 только в этой конвенции. Нет причинной идентификации,
нового независимого quality validation или доказанного превосходства. Near-tie
чувствительность не доказывает устойчивость к ошибкам labels. Ни routes, ни Ridge,
ни retrieval pool не менялись. Online latency не измерялась. HOLD сохраняется.
"""
TYPES = {
    "conceptual": "Концептуальные",
    "exact_technical_identifier": "Точные технические",
    "procedure_or_configuration": "Процедуры",
    "comparison_or_multi_section": "Сопоставления",
    "troubleshooting": "Диагностика ошибок",
}
ACTIONS = {
    "beneficial_switch": "Полезное",
    "harmful_switch": "Вредное",
    "neutral_switch": "Нейтральное",
    "no_switch": "Без смены",
}


def fmt(value):
    if value is None:
        return "undefined"
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value).replace("|", "\\|").replace("\n", " ")


def table(headers, rows):
    return (
        "\n".join(
            [
                "| " + " | ".join(headers) + " |",
                "| " + " | ".join("---" for _ in headers) + " |",
                *["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows],
            ]
        )
        + "\n"
    )


def write(root, name, text):
    p = root / "reports" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.strip() + "\n", encoding="utf-8")


def group_table(groups):
    return table(
        [
            "Группа",
            "N",
            "Source groups",
            "Mean Gap",
            "Mean regret",
            "Mean Δ",
            "Доля всего regret",
            "Missed без смены",
            "N<20",
        ],
        [
            [
                g["value"],
                g["n"],
                g["source_groups"],
                g["mean_gap"],
                g["mean_regret"],
                g["mean_delta"],
                g["regret_share"],
                g["no_switch_missed_n"],
                g["small_group"],
            ]
            for g in groups
        ],
    )


def reports(root, result, rows):
    s = result["summary"]
    actions = table(
        ["Действие", "N", "Доля", "Σ Gap", "Σ Δ", "Σ regret", "Missed"],
        [
            [
                ACTIONS[g["action"]],
                g["n"],
                g["n"] / s["n"],
                g["sum_gap"],
                g["sum_delta"],
                g["sum_regret"],
                g["missed_opportunity_n"],
            ]
            for g in result["switch_decomposition"]
        ],
    )
    original = read_json(SOURCE / "metrics.json")["comparisons"][
        "ridge_all__vs__B3_fixed_hybrid_rerank"
    ]
    write(
        root,
        "ROUTER_FAILURE_ANALYSIS.md",
        f"""# Stage 4.2 — почему реализована малая доля Oracle Gap

{LIMITS}

## Проверяемая декомпозиция

N={s["n"]}, Fixed={s["fixed_mean"]:.6f}, Ridge={s["router_mean"]:.6f},
Oracle={s["oracle_mean"]:.6f}. Mean Gap={s["mean_gap"]:.6f},
mean regret={s["mean_regret"]:.6f}, mean Δ={s["mean_delta"]:.6f};
Recovered Gap={100 * s["recovered_gap"]:.2f}%.
Ранее рассчитанный paired source_group bootstrap CI Δ={original["ci"]}, Holm p={original["holm_adjusted_p"]}.
Это не новая проверка превосходства; исходный критерий +0.02 и положительного CI не выполнен.

Для каждого q: G=O−F; D=R−F; regret=O−R=G−D.
Σregret={s["sum_regret"]:.6f}=ΣGap {s["sum_gap"]:.6f}−ΣΔ {s["sum_delta"]:.6f}.
Суммы — nDCG-пункты по запросам, не средние качества, не проценты.

{actions}

Положительный Gap есть только у {s["opportunity_n"]}/{s["n"]} ({100 * s["opportunity_rate"]:.2f}%)
запросов. У остальных Fixed уже входит в optimal set, включая26 all-zero@5.
Ridge переключается в111 случаях;70 нейтральны по exact nDCG. Поэтому частота
переключения сама по себе не измеряет полезность. Полезные25 переключений здесь
полностью достигают Oracle; это наблюдение, не часть определения beneficial.

104 no-switch misses оставляют ΣGap={s["missed_gap_no_switch"]:.6f},
{100 * s["missed_gap_no_switch"] / s["sum_gap"]:.2f}% исходного headroom и
{100 * s["missed_gap_no_switch"] / s["sum_regret"]:.2f}% итогового regret.
Всего missed opportunities={s["missed_opportunity_n"]};4 из них всё же переключены,
но выбранная стратегия не достигает Oracle. Missed — отдельный флаг, а не пятая
взаимоисключающая категория действий.

Σположительных выигрышей={s["beneficial_gain_sum"]:.6f};
Σвредных потерь={s["harmful_loss_sum"]:.6f}. Потери поглощают
{100 * s["harmful_loss_sum"] / s["beneficial_gain_sum"]:.2f}% gross gain.
Regret на запросах без headroom={s["regret_on_no_opportunity"]:.6f};
на запросах с headroom={s["regret_on_opportunities"]:.6f}.
Даже устранение только вредных переключений — ретроспективный, использующий
реальные scores сценарий; такой oracle filter не реализован и недоступен online.

## Что наблюдения объясняют и чего не устанавливают

1. Редкие возможности и сильный Fixed делают gain чувствительным к небольшому
   количеству неверных переключений. Это непосредственно следует из декомпозиции.
2. Главный остаток — не замеченные возможности при no switch, а не только ошибки
   выбора альтернативы после переключения. Нужна диагностика advantage prediction.
3. Абсолютные и относительные прогнозы имеют слабую индивидуальную объясняющую
   способность; см. REGRESSION_ERROR_ANALYSIS.md. Это согласуется с консервативным
   выбором Fixed, но не доказывает причинную роль alpha, feature set или класса модели.
4. Weak anchors, множество ties, дискретность метрики и неравномерность query types
   ограничивают интерпретацию Oracle как достижимого query-only прироста.
   Нельзя из этого результата вывести Bayes ceiling или доказать невозможность адаптации.

Полная таблица745 запросов: tables/per_query.csv и per_query.json. Ни один score
или judgment не исправлен. Конкретные high-regret запросы — диагностическая очередь,
не новые labels и не новая обучающая выборка. Предложение следующего этапа отдельно.
""",
    )
    quantiles = table(
        ["Переменная", "Quantile", "Значение"],
        [
            [r["variable"], r["quantile"], r["value"]]
            for r in result["distributions"]
            if r["variable"] in ("oracle_gap", "regret", "delta")
        ],
    )
    sens = table(
        [
            "τ",
            "Beneficial",
            "Harmful",
            "Neutral",
            "No switch",
            "Gap>τ",
            "Missed",
            "No-switch missed",
            "Selected near-optimal",
        ],
        [
            [
                r["tau"],
                r["beneficial_switch_n"],
                r["harmful_switch_n"],
                r["neutral_switch_n"],
                r["no_switch_n"],
                r["opportunity_n"],
                r["missed_opportunity_n"],
                r["no_switch_missed_n"],
                r["selected_near_optimal_n"],
            ]
            for r in result["near_tie_sensitivity"]
        ],
    )
    concentration_table = table(
        ["Величина", "Top N queries", "Доля суммы"],
        [[r["variable"], r["top_n"], r["share"]] for r in result["concentration"]],
    )
    exact = [r for r in result["transitions"] if r["tau"] == 0]
    matrix = table(
        ["Predicted → Oracle member", *STRATEGIES],
        [
            [
                a,
                *[
                    next(
                        r["fractional_mass"]
                        for r in exact
                        if r["predicted"] == a and r["oracle_member"] == b
                    )
                    for b in STRATEGIES
                ],
            ]
            for a in STRATEGIES
        ],
    )
    write(
        root,
        "ORACLE_GAP_DIAGNOSTICS.md",
        f"""# Oracle Gap, regret и near-ties

{LIMITS}

## Концентрация возможностей

Gap>0:133/745; minimum positive Gap={s["minimum_positive_gap"]:.6f}.
High gap задан заранее как G>=0.10: {s["high_gap_n"]} запросов,
{100 * s["high_gap_gap_share"]:.2f}% всего Gap и {100 * s["high_gap_regret_share"]:.2f}% всего regret.
Источник концентрации исследуется по query types/length/flags в QUERY_GROUP_ANALYSIS.md.

{concentration_table}

{quantiles}

All-zero@5={s["all_zero_at_5_n"]}, Oracle<1={s["actual_oracle_below_one_n"]},
anchor отсутствует во всех Top10 у {s["all_strategies_anchor_absent_top10_n"]} запросов.
Anchor rank получен из сохранённого MRR@10 (1/r); absent обозначен null.
All-zero@5 может означать anchor на6–10 или вне пула, а не semantic unanswerable.
Oracle ограничен четырьмя сохранёнными стратегиями и weak scoring. Rank/score
отдельных retriever нельзя сравнивать как калиброванную общую retrieval confidence.

## Переходы и множества оптимумов

Fixed всегда hybrid_rerank, поэтому трёхсторонний tensor имеет один Fixed slice.
Predicted — сохранённый argmax clipped Qhat. Oracle — полное множество, не tie-choice.
Ниже fractional membership mass:1/|optimal set| на каждого члена; сумма=745.
Это способ визуализации множеств, не объективное распределение победителей.

{matrix}

Точные множества и all-zero отдельно: tables/optimal_set_counts.csv.
Трёхсторонние long-form таблицы для всех τ: tables/transitions.csv; membership_count
считает все совпадения и может суммироваться выше745. All-zero даёт1/4 массы
каждому члену при любом τ, не четыре отдельных запроса. Tied queries не исключаются
из retrieval metrics; nonzero/unique/cohort distinctions сохранены в per-query.
Selected near-optimal counts ниже включают all-zero, это не accuracy.
В CSV отдельно сохранены nonzero counts и denominator719; при exact τ=0
это596/719, что воспроизводит nonzero tie-aware accuracy Stage4.1.

## Чувствительность near-ties

Near-optimal={{s:O−score_s<=τ+1e−12}}. Для действий переключение beneficial при
D>τ, harmful при D<−τ, neutral в остальных случаях. No-switch не переименовывается.
Missed: G>τ и regret>τ. Эти правила не меняют raw mean Gap, regret, Δ, routes и Qhat.
Показатели positive excess max(regret−τ,0) дополнительно сохранены, но не заменяют regret.

{sens}

На0–0.03 counts идентичны; при0.10 остаются130 возможностей и105 missed.
Это поддерживает диагноз крупных упущенных возможностей на данной weak шкале,
но частично обусловлено дискретным nDCG для одного anchor, а не доказанной
семантической устойчивостью. Смещение прогноза, ошибки labels и альтернативные
экспертные gains этой сеткой не проверяются. Near-ties не являются новой epsilon policy.
""",
    )
    groups = result["groups"]
    sections = []
    for dim in ("query_type", "word_bin", "char_bin", "token_bin", "predicted_margin_bin"):
        sections.append(
            "## " + dim + "\n\n" + group_table([g for g in groups if g["dimension"] == dim])
        )
    flags = [g for g in groups if g["dimension"] in PATTERNS and g["value"] == "1" and g["n"] >= 20]
    flags.sort(key=lambda g: -g["mean_regret"])
    sources = sorted(
        [g for g in groups if g["dimension"] == "source_group"],
        key=lambda g: (-g["sum_regret"], g["value"]),
    )[:15]
    write(
        root,
        "QUERY_GROUP_ANALYSIS.md",
        f"""# Группы запросов с нереализованным headroom

{LIMITS}

Все query types, structural length bins и прежние technical/linguistic flags
рассчитаны без отбора по значимости; полный результат tables/groups.csv.
Контекст query types/source groups — только анализ, не новые признаки router.
Small group=N<20; число независимых source groups также показано. Средние в
малых группах не дают основания выбирать отдельный router или threshold.

{"".join(sections)}

Conceptual и exact technical занимают674/745 вопросов. Сравнение суммарных
потерь учитывает размер группы: необходимы одновременно mean regret и regret share.
Группы имеют разный исходный headroom; высокий regret сам по себе не доказывает
слабость конкретного признака. Predicted margin bins — selection-conditioned,
высокая уверенность argmax не эквивалентна низкому regret.

## Technical flags: присутствует, N>=20, по mean regret

{group_table(flags)}

Полный файл содержит наблюдаемые absent/present страты, включая малые.
Комбинации с N=0 не создаются. Linguistic flags также сохранены. Флаги перекрываются: их доли regret
нельзя складывать. Spearman structural features vs Gap/regret/Δ:
tables/feature_correlations.csv, без p-value поиска или причинных выводов.

## Source groups: top15 по сумме regret (posthoc)

{group_table(sources)}

Группы страниц не используются при inference. Этот ranking — только localisation
ошибок на уже увиденной Validation. Source_component анализируется отдельно в CSV;
он не заменяет зарегистрированную source_group единицу bootstrap. Сходные тексты
между страницами могут сохранять зависимость. Certified paraphrase IDs отсутствуют.
Нельзя превращать названия страниц или этот ranking в routing rule.

## High-unrealized diagnostic queue

Заранее задано high gap>=0.10; отдельная top50 очередь missed queries сортируется
по regret, затем Gap, затем query_id. Это таблица high_unrealized_queries.csv,
не независимый audit и не исправленные qrels. Тексты доступны только для допустимых
Validation query IDs. Никаких Test/Audit/Calibration текстов здесь нет.
""",
    )
    absolute = table(
        ["Стратегия", "MAE", "RMSE", "Bias", "R²", "Spearman", "Actual std", "Pred std"],
        [
            [
                r["strategy"],
                r["mae"],
                r["rmse"],
                r["bias_predicted_minus_actual"],
                r["r2"],
                r["spearman"],
                r["actual_std"],
                r["predicted_std"],
            ]
            for r in result["absolute_errors"]
        ],
    )
    relative = table(
        ["Разность left−right", "MAE", "RMSE", "Bias", "R²", "Spearman"],
        [
            [
                r["left"] + "−" + r["right"],
                r["mae"],
                r["rmse"],
                r["bias_predicted_minus_actual"],
                r["r2"],
                r["spearman"],
            ]
            for r in result["relative_errors"]
        ],
    )
    signs = table(
        [
            "Альтернатива к Fixed",
            "TP",
            "FP",
            "FN",
            "TN",
            "Precision Δ>0",
            "Recall Δ>0",
            "Actual ties",
            "Sign acc decisive",
        ],
        [
            [
                r["left"],
                r["tp"],
                r["fp"],
                r["fn"],
                r["tn"],
                r["precision_positive"],
                r["recall_positive"],
                r["actual_tied_n"],
                r["sign_accuracy_decisive"],
            ]
            for r in result["pairwise_signs"]
            if r["right"] == "hybrid_rerank" and r["tau"] == 0
        ],
    )
    context = result["train_context"]
    trainmeans = table(
        ["Стратегия", "Train mean", "Validation mean", "Qhat mean"],
        [
            [
                r["strategy"],
                context["strategy_means"][r["strategy"]],
                r["actual_mean"],
                r["predicted_mean"],
            ]
            for r in result["absolute_errors"]
        ],
    )
    extremes = table(
        ["Стратегия", "Actual", "N", "Mean prediction", "Bias"],
        [
            [
                r["strategy"],
                r["actual_score"],
                r["n"],
                r["predicted_mean"],
                r["bias_predicted_minus_actual"],
            ]
            for r in result["actual_score_bins"]
            if r["actual_score"] in (0, 1)
        ],
    )
    write(
        root,
        "REGRESSION_ERROR_ANALYSIS.md",
        f"""# Ошибки Ridge(all): абсолютное качество и преимущество

{LIMITS}

Используются только сохранённые clipped Qhat из Stage4.1, без нового inference,
подгонки калибровки или fit. Bias=Qhat−actual; std population ddof0. R² может быть
отрицательным. Undefined при constant target/correlation, denominator0 — null в JSON,
пустая ячейка CSV и undefined в Markdown. Pooled query×strategy observations не
независимы; они не используются для фиктивного увеличения sample size или p-values.

## Абсолютный nDCG@5

{absolute}

Prediction std существенно меньше actual std, средний bias отрицательный для всех4.
Это наблюдаемая компрессия к среднему; она не устанавливает, почему она возникла:
feature information limit, линейность, regularisation и weak-label noise не разделены.
Нельзя по одному Validation R² объявить overfit/underfit или гарантировать улучшение
после изменения alpha/модели. Train residuals и cross-fitted counterfactuals не рассчитывались.

{extremes}

Actual0/1 strata показывают завышение низких и занижение высоких targets.
Calibration bins таблицы и диаграммы описательные, не posthoc probability calibration;
nDCG прогноз не является вероятностью релевантности. Клиппинг0/1 counts сохранены,
pre-clipping scores отсутствуют в использованном export и не реконструируются.

## Train label context, без новых обучаемых baseline

{trainmeans}

Train all-zero={context["targets"]["all_zero"]}/{context["n"]}, Validation26/745.
Разница средних targets и состава query types — наблюдаемое split-shift объяснение
части общего bias, но не причинная декомпозиция и не основание читать Test.
Train labels здесь только агрегируются; новый Train mean router не создаётся.

## Относительное преимущество

{relative}

Именно знак и величина Qhat_s−Qhat_fixed важны для переключения. Низкий bias
парной разности не гарантирует ранжирование: RMSE велик, R² мал, корреляция с
реальными относительными преимуществами слаба. Общая ошибка уровня может сокращаться
при вычитании; covariance всех4 ошибок сохранена в tables/error_covariance.csv.

{signs}

TP/FP/FN/TN относятся к каждому s отдельно на всех745 вопросах: actual advantage>0
и predicted advantage>0. Предсказание положительного преимущества не гарантирует,
что эта альтернатива выбрана финальным argmax. Ties сохраняются как0; sign accuracy
на decisive denominator исключает actual ties, но predicted tie при decisive actual
считается ошибкой. Для всех6 пар и6τ см. tables/pairwise_signs.csv.

Best-alternative advantage и selected-gain regression представлены
в tables/decision_errors.csv. Selected gain conditional on chosen strategy и не
заменяет per-strategy errors; no-switch даёт predicted_selected_gain=actual_delta=0,
что может искусственно улучшать агрегированную корреляцию. Анализ касается model
outputs, не semantic correctness. Стабильность заключений по actual near-ties
приведена отдельно; новые decision thresholds в этом этапе не выбирались.
""",
    )
    write(
        root,
        "STAGE_4_3_PROPOSAL.md",
        f"""# Предложение Stage 4.3 — только для отдельного согласования

{LIMITS}

## Обоснование и приоритет

Основная наблюдаемая проблема —104 пропуска при no switch из133 возможностей,
а не отсутствие weak Oracle headroom.25 полезных переключений полностью достигают
Oracle,16 вредных поглощают {100 * s["harmful_loss_sum"] / s["beneficial_gain_sum"]:.2f}% gross gain.
Ошибки advantage prediction к Fixed имеют слабый R², а абсолютные predictions
сжаты. Эти факты обосновывают исследование decision-aligned objective, но не
доказывают, что новая цель, нелинейная модель или больший embedding решат проблему.

## Предлагаемый ограниченный эксперимент

1. Сохранить Primary Ridge(all), Fixed hybrid_rerank, корпус и4 retrieval pipelines
   неизменными comparator. Новые модели — отдельные версии/каталоги, не overwrite.
2. Внутри разрешённого Train3061 заранее зарегистрировать source-component grouped
   folds, seed42 и малый бюджет. Рассмотреть как альтернативные гипотезы:
   прогноз трёх advantage targets y_s−y_fixed и decision/regret-weighted ranking.
   Само линейное вычитание targets при одинаковом Ridge не создаёт новой информации:
   без clipping и при одном alpha/дизайне Ridge линейный multioutput already даёт
   разности тех же fitted scores. Проверить эту алгебраическую эквивалентность,
   не выдавать простой reparameterization за улучшение или новизну.
3. Если исследуется utility-sensitive loss/веса, ranking model или нелинейный метод,
   зафиксировать один небольшой набор вариантов до нового fit и выбирать только
   по grouped cross-fitting на Train. Нулевая/negative utility и ties должны быть
   явными targets; не обучать фиктивный preferred label на all-zero.
4. Изучить отдельно benefit detection и harmful-switch control, цену FN и FP.
   Любой confidence/safety threshold оценивать и фиксировать только внутри Train;
   запрещено выбирать его по текущим 104 misses, по query groups Validation или
   по лучшему ε=.02 Stage4.1. Этот ε остаётся posthoc descriptive candidate.
5. Validation745 оставить фиксированной exploratory проверкой после freeze кандидата;
   она уже многократно просмотрена и не становится независимой после нового split
   или другого названия модели. Ни Calibration, ни Audit, ни Test для подбора не нужны.
   Любая будущая независимая финальная проверка требует отдельного согласования.
6. Для cost hypothesis отдельный разрешённый online benchmark выбранной политики:
   один query embedding с reuse, feature/model/search time, warmup/cache, hardware,
   p50/p95. Допуск потери качества/non-inferiority margin зарегистрировать заранее;
   совпадение средних и CI, включающий0, не доказывают non-inferiority.

## Проверка weak labels — отдельная ветка

В текущем анализе не установлено, что headroom реален семантически на всех133
вопросах. Если согласуется новый экспертный диагностический sample, выделить его
только из разрешённых development source groups, заранее изолировать от будущего
fit/tuning и включить случайные no-gap/полные согласия наряду с errors. Текущая
posthoc top50 очередь не даёт unbiased semantic accuracy. Это отдельное разрешение
на разметку; закрытые Calibration/Audit/Test и Production не открывать. До такого
разрешения — только существующая weak convention и сохранённый HOLD.

## Критерии интерпретации

До запуска зафиксировать primary candidate, targets, folds, бюджет и stop rules.
Сопоставлять фактический retrieval nDCG@5, regret, gross gains/losses и coverage,
а не только absolute RMSE, target accuracy или число switches. Исходная гипотеза
+0.02 nDCG и положительного paired CI не ослабляется после отрицательного результата.
Учесть multiplicity и source dependence; независимый Test не разрешён этим документом.
Прежнее online p95 условие <=1.2×Fixed остаётся непроверенным и не ослабляется.
При отсутствии надёжного выигрыша сохранить Fixed как практический comparator и
оформить ограниченный/отрицательный результат. Гарантия улучшения не заявляется.

Stage4.3 НЕ начат: нет fit, новых гиперпараметров, нового router threshold,
retrieval/LLM/annotation запусков. Stage4.2 завершается диагностикой и остановкой.
""",
    )
    save_json(
        root / "manifests/reports.json",
        {str(p.relative_to(root)): file_hash(p) for p in (root / "reports").glob("*.md")},
    )


def figures(root, result, rows):
    paths = []

    def save(fig, name):
        folder = root / "figures"
        folder.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        for ext in ("png", "svg"):
            p = folder / f"{name}.{ext}"
            fig.savefig(p, dpi=300, bbox_inches="tight")
            paths.append({"path": str(p.relative_to(root)), "sha256": file_hash(p)})
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    actions = result["switch_decomposition"]
    ax.bar(
        [ACTIONS[r["action"]] for r in actions],
        [r["n"] for r in actions],
        color=["#16a34a", "#dc2626", "#64748b", "#2563eb"],
    )
    for i, r in enumerate(actions):
        ax.text(i, r["n"] + 8, str(r["n"]), ha="center")
    ax.set_ylabel("Количество запросов")
    ax.set_title("Действия Primary Ridge: точные различия nDCG@5")
    save(fig, "switch_counts")
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, key, title in zip(
        axes,
        ("oracle_gap", "regret", "delta"),
        ("Oracle Gap", "Regret", "Изменение к Fixed"),
        strict=True,
    ):
        ax.hist(
            [r[key] for r in rows],
            bins=np.linspace(-1, 1, 31) if key == "delta" else np.linspace(0, 1, 21),
            color="#2563eb",
        )
        ax.set_yscale("log")
        ax.set_xlabel(title)
        ax.set_ylabel("Запросы, логарифмическая шкала")
    save(fig, "score_distributions")
    fig, ax = plt.subplots(figsize=(8, 4))
    for key, label in [("oracle_gap", "Oracle Gap"), ("regret", "Regret")]:
        a = np.sort([r[key] for r in rows])[::-1]
        ax.plot(np.arange(1, len(a) + 1), np.cumsum(a) / a.sum(), label=label)
    ax.set_xlabel("Top N запросов, сортировка отдельно по каждой величине")
    ax.set_ylabel("Накопленная доля суммы")
    ax.legend()
    save(fig, "concentration")
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, dim in zip(axes, ("query_type", "word_bin"), strict=True):
        g = [r for r in result["groups"] if r["dimension"] == dim]
        x = np.arange(len(g))
        ax.bar(x - 0.17, [r["mean_gap"] for r in g], width=0.34, label="Mean Gap")
        ax.bar(x + 0.17, [r["mean_regret"] for r in g], width=0.34, label="Mean regret")
        ax.set_xticks(
            x,
            [TYPES.get(r["value"], r["value"]) + f"\nN={r['n']}" for r in g],
            rotation=35,
            ha="right",
        )
        ax.set_ylabel("Средний nDCG@5")
        ax.legend()
    save(fig, "query_groups")
    fig, axes = plt.subplots(2, 2, figsize=(9, 7))
    for ax, s in zip(axes.flat, STRATEGIES, strict=True):
        bins = [r for r in result["calibration_bins"] if r["strategy"] == s]
        ax.scatter(
            [r["actual_" + s] for r in rows], [r["predicted_" + s] for r in rows], s=7, alpha=0.12
        )
        ax.plot([0, 1], [0, 1], linestyle="--", color="black")
        ax.plot(
            [r["actual_mean"] for r in bins],
            [r["predicted_mean"] for r in bins],
            "o-",
            color="#dc2626",
            label="Средние в prediction bins",
        )
        ax.set_title(s)
        ax.set_xlabel("Фактический weak nDCG@5")
        ax.set_ylabel("Сохранённый прогноз")
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.03, 1.03)
    save(fig, "absolute_predictions")
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, s in zip(axes, STRATEGIES[:3], strict=True):
        a = [r["actual_" + s] - r["fixed_score"] for r in rows]
        p = [r["predicted_" + s] - r["predicted_hybrid_rerank"] for r in rows]
        ax.scatter(a, p, s=9, alpha=0.3)
        ax.axhline(0, color="black", linestyle="--")
        ax.axvline(0, color="black", linestyle="--")
        ax.set_title(s + " − Fixed")
        ax.set_xlabel("Фактическое преимущество")
        ax.set_ylabel("Прогноз преимущества")
    save(fig, "relative_advantages")
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, tau in zip(axes, (0, 0.1), strict=True):
        a = np.array(
            [
                [
                    next(
                        r["fractional_mass"]
                        for r in result["transitions"]
                        if r["tau"] == tau and r["predicted"] == s and r["oracle_member"] == t
                    )
                    for t in STRATEGIES
                ]
                for s in STRATEGIES
            ]
        )
        im = ax.imshow(a, cmap="Blues")
        fig.colorbar(im, ax=ax, label="Fractional membership mass")
        for i, j in np.ndindex(a.shape):
            ax.text(
                j,
                i,
                f"{a[i, j]:.1f}",
                ha="center",
                color="white" if a[i, j] > a.max() / 2 else "black",
            )
        ax.set_xticks(range(4), STRATEGIES, rotation=35, ha="right")
        ax.set_yticks(range(4), STRATEGIES)
        ax.set_ylabel("Predicted стратегия")
        ax.set_xlabel("Член Oracle near-optimal set")
        ax.set_title(f"Fixed=hybrid_rerank, τ={tau:g}")
    save(fig, "transition_membership")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    values = result["near_tie_sensitivity"]
    x = [r["tau"] for r in values]
    for key, label in [
        ("opportunity_n", "Возможности"),
        ("missed_opportunity_n", "Упущенные"),
        ("no_switch_missed_n", "Упущенные без смены"),
    ]:
        axes[0].plot(x, [r[key] for r in values], "o-", label=label)
    for key, label in [
        ("beneficial_switch_n", "Полезные"),
        ("harmful_switch_n", "Вредные"),
        ("neutral_switch_n", "Нейтральные"),
    ]:
        axes[1].plot(x, [r[key] for r in values], "o-", label=label)
    for ax in axes:
        ax.set_xlabel("Диагностический порог τ (routes неизменны)")
        ax.set_ylabel("Число запросов")
        ax.legend()
    save(fig, "near_tie_sensitivity")
    fig, ax = plt.subplots(figsize=(8, 4))
    x = [r["predicted_top_margin"] for r in rows]
    y = [r["regret"] for r in rows]
    ax.scatter(x, y, s=12, alpha=0.35)
    ax.set_xlabel("Прогнозируемый отрыв top1 от top2")
    ax.set_ylabel("Фактический regret")
    ax.set_title("Уверенность выбора не равна отсутствию regret")
    save(fig, "confidence_regret")
    save_json(root / "manifests/figures.json", paths)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    args = p.parse_args()
    if args.root.resolve() != ROOT.resolve() and not args.root.resolve().is_relative_to(
        Path("/tmp")
    ):
        raise ValueError("Only Stage4.2 or /tmp outputs allowed")
    result = read_json(args.root / "metrics.json")
    rows = read_json(args.root / "per_query.json")
    reports(args.root, result, rows)
    figures(args.root, result, rows)
    print("Five reports, nine PNG300dpi/SVG figure pairs complete")


if __name__ == "__main__":
    main()
