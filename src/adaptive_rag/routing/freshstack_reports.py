"""Fact-based FreshStack reports, from complete saved evaluation only."""

import argparse
import shutil
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.freshstack_data import ROOT, STRATEGIES, save

LIMITS = """Результаты exploratory. LangChain official test split использован как development
pilot и больше не является независимым итоговым Test. GPT-4o-derived published
judgments не равны полной экспертной человеческой разметке. Unjudged pairs unknown,
численно0 только для scoring. Корпус/labels отличаются от Dataset A; причинные
выводы о влиянии датасета и non-inferiority не следуют из этих наблюдений.
"""


def f(x):
    if x is None:
        return "undefined"
    if isinstance(x, float):
        return f"{x:.6f}"
    return str(x).replace("|", "\\|").replace("\n", " ")


def table(headers, rows):
    return (
        "\n".join(
            [
                "| " + " | ".join(headers) + " |",
                "| " + " | ".join("---" for _ in headers) + " |",
                *["| " + " | ".join(f(v) for v in row) + " |" for row in rows],
            ]
        )
        + "\n"
    )


def write(name, text):
    p = ROOT / "reports" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text.strip() + "\n", encoding="utf-8")


def dataset_a():
    a = read_json(Path("artifacts/stage4_2/metrics.json"))["summary"]
    policies = read_json(Path("artifacts/stage4_1/metrics.json"))["policies"]
    best = max(
        STRATEGIES,
        key=lambda s: policies["B" + str(STRATEGIES.index(s)) + "_fixed_" + s]["ndcg_at_5"],
    )
    return {**a, "observed_best_fixed": best, "chunks": 7908, "positive_pairs": 745}


def reports():
    x = read_json(ROOT / "metrics.json")
    audit = read_json(ROOT / "manifests/data_audit.json")
    plan = read_json(ROOT / "plans/EXPERIMENT_PLAN.json")
    a = dataset_a()
    p = x["primary"]
    n = x["cohort_queries"]
    o = x["optimal"]
    base = x["fixed"]["hybrid_rerank"]
    bootstrap = x["bootstrap"]
    ci = bootstrap["ridge_vs_fixed"]["ci"]
    collisions = read_json(ROOT / "manifests/corpus_id_collisions.json")
    overlap = read_json(ROOT / "manifests/dataset_overlap.json")
    frozen = read_json(ROOT / "manifests/worker_inputs.json")
    query_pos = list(audit["query_positive_counts"].values())
    nugget_n = list(audit["nuggets_per_query"].values())
    refs = """Источники: [queries](https://huggingface.co/datasets/freshstack/queries-oct-2024),
[corpus](https://huggingface.co/datasets/freshstack/corpus-oct-2024),
[FreshStack](https://fresh-stack.github.io/), [статья](https://arxiv.org/abs/2504.13128).
Официальный код pinned по official/tree.json; LICENSE сохранён (Apache2.0).
Датасет объявлен CC-BY-SA4.0; исходные README и revision metadata сохранены.
"""
    write(
        "FRESHSTACK_DATASET_CARD.md",
        f"""# FreshStack LangChain — dataset card

{LIMITS}

{refs}

203 ожидаемых запросов проверены фактически: {audit["queries"]}.
Raw corpus rows={audit["corpus_raw_rows"]}; unique original IDs={audit["chunks"]}.
Native nuggets={audit["nuggets"]}, judgments={audit["native_judgments"]};
positive={audit["native_positive"]}, negative={audit["native_negative"]}.
Binary query positive pairs={audit["binary_positive"]}, explicit negative={audit["binary_explicit_negative"]},
partial unknown={audit["binary_partial_unknown"]};
fully unjudged query×doc pairs={audit["binary_fully_unjudged_pairs"]}.
Среднее nuggets/query={np.mean(nugget_n):.4f}, range={min(nugget_n)}–{max(nugget_n)};
query positive docs mean={np.mean(query_pos):.4f}, range={min(query_pos)}–{max(query_pos)}.

Query revision={plan["dataset_revisions"]["queries"]}; corpus revision={plan["dataset_revisions"]["corpus"]}.
Raw hashes/bytes/schemas/versions находятся в dataset_manifest.json, raw/*_metadata.json,
manifests/data_audit.json и manifests/environment.json. Parquet загружен через urllib,
прочитан установленным PyArrow; новый HF Datasets runtime не нужен.

Query input=title+' '+text точно по pinned official loader. Не выполняется rechunking,
cleaning с изменением содержания, перевод, генерация вопросов/ответов/nuggets/labels.
Original corpus IDs сохраняются. Native и binary qrels отдельны; ответы остаются
в исходном parquet и не доступны retrieval/router worker. inference_queries.jsonl
содержит только query_id и query_text, а API routing получает только text/vector.

LangChain выбран заранее пользователем, не по величине Gap. Другие домены не загружены
и остаются зарезервированными. Общий лимит загрузки2GiB соблюдён; два parquet
занимают{read_json(ROOT / "dataset_manifest.json")["raw_parquet_bytes"]}bytes.
""",
    )
    write(
        "FRESHSTACK_DATA_AUDIT.md",
        f"""# Аудит корпуса, qrels и leakage

{LIMITS}

{
            table(
                ["Проверка", "Факт"],
                [
                    [k, audit[k]]
                    for k in [
                        "queries",
                        "corpus_raw_rows",
                        "chunks",
                        "nuggets",
                        "native_judgments",
                        "native_positive",
                        "native_negative",
                        "same_label_duplicate_entries",
                        "binary_positive",
                        "binary_explicit_negative",
                        "binary_partial_unknown",
                        "binary_fully_unjudged_pairs",
                        "positive_idcg_queries",
                        "empty_corpus_texts",
                    ]
                ],
            )
        }

## Коллизии corpus IDs

{audit["corpus_duplicate_id_count"]} повторяющихся ID, {
            audit["corpus_duplicate_extra_rows"]
        } лишних raw rows.
Conflicting text IDs={collisions["conflicting_text_ids"]}.
Pinned DataLoader._load_corpus строит dictionary comprehension, поэтому последнее
вхождение каждого ID заменяет предыдущее. Воспроизведено это официальное поведение:
49505 индексируемых единиц вместо49514 raw rows, без выдуманных новых IDs и без
исправления qrels. Все версии и raw row indices/text hashes в corpus_id_collisions.json.
Это ограничение опубликованных данных: judgment для collided ID может относиться
к другой исходной текстовой версии, что данный эксперимент не разрешает семантически.

## Разметка и cohort

Внутри nugget/doc нет противоречий1/0; все corpus references разрешаются в canonical
corpus. Равные повторения labels считаются и дедуплицируются с audit count.
Положительная query relevance — union positives, отрицательная — intersection
negatives всех nuggets без positives. Неполные отрицательные evidence сохраняются
unknown. Отсутствующие pairs не записаны как явные0. Никаких искусственных graded labels.

Positive-IDCG cohort={n}, исключены IDs={
            read_json(ROOT / "data/cohort.json")["excluded_zero_idcg_ids"]
        }.
Каждая стратегия запущена для всех исходных запросов, evaluation на едином cohort.
Все50 ranks сохранены; ни одна ошибка/нулевой outcome не исключаются молча.
Native qrels не заменяются binary для alpha/coverage. Qrels неизменны после retrieval.

## Пересечения и неизвестная независимость

Exact/near query matches с допустимыми Stage4.1 Train+Validation={len(overlap["query_matches"])};
corpus exact/candidate-near matches={len(overlap["corpus_matches"])};
corpus ID overlap={len(overlap["corpus_id_overlap"])}.
{overlap["limits"]}
Проверка не доказывает отсутствие semantic duplicates или pretraining contamination.
Ни старые Test/Audit/Calibration judgments, ни другие FreshStack domains для выбора
решений не использованы. Answers/nuggets/qrels находятся только в evaluation paths;
worker импортирует corpus и inference-only questions, не metrics/answer exports.
""",
    )
    target = ROOT / "reports/EXPERIMENT_PROTOCOL.md"
    shutil.copyfile(ROOT / "plans/EXPERIMENT_PROTOCOL.md", target)
    fixed_table = table(
        ["Стратегия", "nDCG5", "R1", "R3", "R5", "R10", "MRR5", "Success5"],
        [
            [
                s,
                *[
                    x["fixed"][s][k]
                    for k in [
                        "ndcg5",
                        "recall1",
                        "recall3",
                        "recall5",
                        "recall10",
                        "mrr5",
                        "success5",
                    ]
                ],
            ]
            for s in STRATEGIES
        ],
    )
    native_table = table(
        ["Стратегия", "α-nDCG10", "Coverage20", "Recall50", "Unknown Top5"],
        [
            [
                s,
                *[
                    x["fixed"][s][k]
                    for k in ["alpha_ndcg10", "coverage20", "recall50", "unknown_fraction5"]
                ],
            ]
            for s in STRATEGIES
        ],
    )
    stat_table = table(
        ["Сравнение", "Δ nDCG5", "95%CI", "Holm p"],
        [
            [name, r["delta_ndcg5"], r["ci"], r["holm_adjusted_p"]]
            for name, r in x["comparisons"].items()
        ],
    )
    write(
        "FIXED_BASELINES_REPORT.md",
        f"""# Четыре фиксированные стратегии

{LIMITS}

{fixed_table}

Отдельные официальные метрики другой гранулярности/cutoff:

{native_table}

α-nDCG10 вычислен pyndeval с native subtopics и alpha0.5; Coverage20 — доля
поддержанных nuggets; Recall50 — union-positive query document recall, как в
официальном wrapper. Все сверены с неизменённым pinned official metrics.py,
см. manifests/official_metric_parity.json. Первые две не обычный binary nDCG.
Raw retrieval scores сохранены; для native evaluator используется строгое
rank score убывание, сохраняющее зарегистрированный tie order по corpus ID.
Coverage per-query округлён5 знаков как в официальной реализации; aggregates
в этом отчёте приведены6 знаков, официальный wrapper округляет4.

{stat_table}

Primary family заранее4 comparisons, pointwise percentile CI, paired sign-flip
p и Holm на4. Отсутствие significance не означает equivalence. Other policies
только descriptive; observed best fixed={x["observed_best_fixed"]} posthoc, не новый
основной comparator. Main comparator остаётся hybrid_rerank независимо от исхода.
В этом запуске RRF и rerank имеют один Top50 candidate set (проверено по каждому
запросу), поэтому Recall50 совпадает. Разница nDCG5 rerank−RRF=
{base["ndcg5"] - x["fixed"]["hybrid_rrf"]["ndcg5"]:.6f}: в текущем benchmark
различается порядок тех же кандидатов, а не полнота Top50. При этом unknown Top5
у rerank={base["unknown_fraction5"]:.6f}, у RRF={x["fixed"]["hybrid_rrf"]["unknown_fraction5"]:.6f}.
Следовательно, численное ухудшение относительно опубликованного pool нельзя
автоматически считать доказанной семантической нерелевантностью поднятых документов.
""",
    )
    write(
        "ORACLE_EXPERIMENT_REPORT.md",
        f"""# Oracle в фиксированном пуле

{LIMITS}

Fixed hybrid_rerank={base["ndcg5"]:.6f}; Oracle={p["oracle"]:.6f};
Gap={p["gap"]:.6f},95%CI={bootstrap["oracle_gap"]["ci"]}.
Positive Gap queries={o["positive_gap_queries"]}/{n}; Fixed optimal={o["fixed_optimal_queries"]}/{
            n
        }.
Observed best fixed={x["observed_best_fixed"]} ({
            x["fixed"][x["observed_best_fixed"]]["ndcg5"]:.6f}),
только posthoc descriptive. All-zero retrieved@5={o["all_zero_at_5"]}, при positive-IDCG labels;
это не semantic unanswerable и не zero-IDCG cohort exclusion.
Дополнительно Oracle−observed-best-fixed=
{x["oracle_gap_vs_observed_best_fixed_descriptive"]:.6f} (только описательно).
Если этот остаток намного меньше Gap к прежнему Fixed, часть кажущегося headroom
объясняется сменой лучшей постоянной стратегии между доменами, а не необходимостью
query-adaptive выбора. Это не меняет main comparator и не доказывает причинность.

{
            table(
                [
                    "Стратегия",
                    "Unique wins",
                    "Inclusive optimal",
                    "Inclusive nonzero",
                    "Strict wins vs Fixed",
                ],
                [
                    [
                        s,
                        o["unique_winners"].get(s, 0),
                        o["inclusive_optima"][s],
                        o["inclusive_optima_nonzero"][s],
                        o["strict_wins_vs_fixed"][s],
                    ]
                    for s in STRATEGIES
                ],
            )
        }

Full optimal sets в per_query_routes.csv, tolerance1e-12. Inclusive counts пересекаются,
all-zero даёт все4 members; deterministic tie choice не является распределением
объективно лучших стратегий. Gap distribution и near-ties в отдельных таблицах/figures.
Oracle>=каждой fixed и adaptive на идентичном cohort, что проверено per-query.
Это ретроспективный максимум4 pipelines, не официальный answer/nugget-query oracle
FreshStack статьи и не достижимый online baseline.
""",
    )
    policies_table = table(
        ["Frozen policy", "nDCG5", "Δ к Fixed", "Regret", "RecoveredGap"],
        [
            [name, r["ndcg5"], r["delta"], r["regret"], r["recovered_gap"]]
            for name, r in x["policies"].items()
        ],
    )
    write(
        "ZERO_SHOT_TRANSFER_REPORT.md",
        f"""# Zero-shot frozen Ridge(all)

{LIMITS}

Primary Ridge(all)={p["ndcg5"]:.6f}; Fixed={base["ndcg5"]:.6f};
Δ={p["delta"]:.6f},95%CI={ci}; Holm p={x["comparisons"]["ridge_all-vs-hybrid_rerank"]["holm_adjusted_p"]}.
Mean regret={p["regret"]:.6f}; RecoveredGap={f(p["recovered_gap"])}.
Δ vs observed best fixed={bootstrap["ridge_vs_observed_best"]["mean"]:.6f},
conditional descriptive CI={bootstrap["ridge_vs_observed_best"]["ci"]}.
Отрицательный recovered gap не ограничивается нулём; при Gap0 это undefined.

Исходный artifact=artifacts/stage4_1/models/ridge_all.joblib,
SHA256={plan["router_sha256"]}. До/после выполнения digest неизменён.
Frozen bank/scaler/TFIDF vocab/feature order/BGE revision/dimension14233/coefficients/
argmax/clipping0..1 не fit/partial_fit на FreshStack. Размерности и выбор argmax
проверены для каждого запроса. Query embedding только этого же входного текста,
без answers/nuggets/qrels/IDs. Старые inference/preprocessing source также защищены.
worker registration before execution={frozen["created_at"]}.

{policies_table}

Эти19 policies заранее включены по доступности сохранённых артефактов. Новых моделей
для таблицы не обучали; не выбираем posthoc победителя как новый Primary Ridge.
Генерация новых LLM judgments не выполнялась. Feature compatibility/shift diagnostics
в ROUTER_FAILURE_ANALYSIS.md и diagnostic_groups.csv/regression_errors.csv.
""",
    )
    actions = p["switches"]
    prediction = x["prediction_diagnostics"]
    decisions = read_json(ROOT / "decisions.json")
    input_summary = []
    for key in ["words", "bge_tokens", "word_tfidf_oov_fraction"]:
        values = [r[key] for r in decisions if r[key] is not None]
        input_summary.append(
            [
                key,
                len(values),
                float(np.mean(values)),
                float(np.median(values)),
                float(np.percentile(values, 95)),
            ]
        )
    example_rows = []
    for label, predicate in [
        ("harmful", lambda r: r["delta"] < -1e-12),
        ("missed", lambda r: r["missed_opportunity"]),
    ]:
        for r in sorted(filter(predicate, decisions), key=lambda r: (-r["regret"], r["query_id"]))[
            :3
        ]:
            example_rows.append(
                [
                    label,
                    r["query_id"],
                    r["query_text"][:120],
                    r["selected_strategy"],
                    r["fixed_score"],
                    r["router_score"],
                    r["oracle_score"],
                    r["regret"],
                ]
            )
    group_table = table(
        ["Признак", "Значение", "N", "Mean Gap", "Mean regret", "Mean Δ", "Small N"],
        [
            [
                g["dimension"],
                g["value"],
                g["n"],
                g["mean_gap"],
                g["mean_regret"],
                g["mean_delta"],
                g["small_group"],
            ]
            for g in x["groups"]
        ],
    )
    write(
        "ROUTER_FAILURE_ANALYSIS.md",
        f"""# Переключения, ошибки и domain shift

{LIMITS}

{table(["Действие", "N"], [[k, v] for k, v in actions.items()])}

Missed opportunities={p["missed_opportunities"]}; no-switch missed=
{sum(r["no_switch_missed"] for r in read_json(ROOT / "decisions.json"))}.
Σpositive gain={p["gross_gain_sum"]:.6f}; Σharmful loss={p["harmful_loss_sum"]:.6f};
loss/gross gain={f(p["harmful_loss_to_gross_gain"])} (undefined при gross gain0).
G=O−F; D=R−F; regret=G−D. Полезное переключение не обязано полностью достигать
Oracle; missed — отдельный residual flag. No-switch не смешивается с neutral switch.
Здесь полученные counts не являются semantic expert accuracy.

{
            table(
                ["τ", "Beneficial", "Harmful", "Neutral", "No switch", "Headroom", "Missed"],
                [
                    [
                        r["tau"],
                        r.get("beneficial_switch", 0),
                        r.get("harmful_switch", 0),
                        r.get("neutral_switch", 0),
                        r.get("no_switch", 0),
                        r["headroom_queries"],
                        r["missed_opportunities"],
                    ]
                    for r in x["near_tie_sensitivity"]
                ],
            )
        }

Near-ties только diagnostic, не меняют predictions/routes или raw metrics.
Zero retrieved quality и unknown holes нужно различать: per_query_strategy_scores.csv
содержит unknown fractions5/10/20/50 отдельно для каждой стратегии. Большая доля
unknown не доказывает нерелевантность этих документов, а даёт pooling limitation.

{
            table(
                [
                    "Стратегия",
                    "Queries с unknown Top5",
                    "Доля",
                    "Queries весь Top5 unknown",
                    "Доля",
                ],
                [
                    [
                        s,
                        r["queries_with_unknown_top5"],
                        r["query_fraction_with_unknown_top5"],
                        r["queries_all_unknown_top5"],
                        r["query_fraction_all_unknown_top5"],
                    ]
                    for s, r in x["pooling_by_strategy"].items()
                ],
            )
        }

Это query-level coverage counts; средняя доля неизвестных документов — отдельная
величина в fixed-baseline report. Явные отрицательные judgments считаются покрытием.

{group_table}

{table(["Input descriptor", "N", "Mean", "Median", "p95"], input_summary)}

## Насыщение frozen Ridge predictions

{
            table(
                ["Диагностический показатель", "Факт"],
                [[k, v] for k, v in prediction.items() if k != "interpretation"],
            )
        }

До зарегистрированного clipping диапазон raw predictions составляет
[{prediction["raw_min"]:.6f};{prediction["raw_max"]:.6f}]. Значения качества вне0–1
не являются допустимыми nDCG, но показывают экстраполяцию регрессии.
Clipping создаёт максимальный tie при исходном уникальном raw maximum в
{prediction["clipping_created_max_tie_queries"]}/{n} запросах. В таком случае frozen
argmax использует прежний порядок bm25,dense,hybrid_rrf,hybrid_rerank; это техническое
разрешение равенства, а не свидетельство выученного уверенного предпочтения BM25.
Сохранены raw и clipped Qhat отдельно; никаких альтернативных routes или их качества
не подбирали и не оценивали. Все scientific результаты используют исходные routes.
Это posthoc prediction diagnostic, не причинное доказательство отдельного feature
effect и не разрешение убрать clipping или менять tie-breaking.

{
            table(
                ["Блок", "Стратегия", "Mean signed", "Mean |вклад|", "p95 |вклад|", "Max |вклад|"],
                [
                    [
                        r["component"],
                        r["strategy"],
                        r["mean_signed_contribution"],
                        r["mean_absolute_contribution"],
                        r["p95_absolute_contribution"],
                        r["max_absolute_contribution"],
                    ]
                    for r in x["linear_component_summary"]
                ],
            )
        }

Для каждого query/strategy проверено raw Qhat=intercept+word TFIDF+char TFIDF+
technical+embedding. Вклады — точная аддитивная декомпозиция линейного прогноза,
не абляция retrieval quality, не feature importance причинного эффекта и не новая
policy. Сами scaler/coefficients/order не изменялись. Полная таблица сохранена в
prediction_component_contributions.csv; агрегаты — prediction_component_summary.csv.
Максимальный абсолютный вклад technical блока={
            max(
                r["max_absolute_contribution"]
                for r in x["linear_component_summary"]
                if r["component"] == "technical"
            ):.6f};
максимум среди word/char/embedding блоков={
            max(
                r["max_absolute_contribution"]
                for r in x["linear_component_summary"]
                if r["component"] in ("word_tfidf", "char_tfidf", "embedding")
            ):.6f}.
Тем самым экстремальный масштаб raw Qhat алгебраически локализован в technical
блоке со frozen StandardScaler; размерность и feature order совместимы. Это
объясняет численный механизм экстраполяции, но не отделяет причинные вклады
отдельных признаков и неопределённости qrels в потерю retrieval quality.

Length bins взаимоисключающие по первому подходящему upper bound [10,20,30,100,300],
а не cumulative группы. Code/technical flags — regex descriptors, не expert taxonomy.
Small N<20 и перекрывающиеся флаги не дают независимых подтверждений гипотез.
Full per-query lengths/BGE token counts/word-TFIDF OOV fractions и source feature
compatibility сохранены. Long code questions и лексика LangChain существенно
отличаются по входному формату от коротких K8s вопросов, но связь ошибок с группами
не доказывает причинный эффект длины, кода или конкретного признака.

{
            table(
                ["Target", "MAE", "RMSE", "Bias", "R²"],
                [
                    [r["strategy"], r["mae"], r["rmse"], r["bias_predicted_minus_actual"], r["r2"]]
                    for r in x["regression_errors"]
                ],
            )
        }

Абсолютный Qhat и Qhat_s−Qhat_fixed диагностируются отдельно. Нельзя объявить
неизбежную невозможность query-only адаптации по этой frozen model. Возможны
model/input shift, другой anchor-vs-multi-positive target, incomplete judgments;
их причинные вклады этим наблюдением не разделены. Максимальные по regret harmful
и missed случаи представлены в diagnostic_examples.csv (до10 каждого типа),
не unbiased error sample и не новая adjudication. Qrels не исправлялись.

{
            table(
                [
                    "Тип",
                    "Query ID",
                    "Начало вопроса",
                    "Selected",
                    "Fixed",
                    "Router",
                    "Oracle",
                    "Regret",
                ],
                example_rows,
            )
        }

Показаны первые3 максимальных по regret случая каждого заранее определённого
типа; группы могут пересекаться. Тексты сокращены только для таблицы, исходные
вопросы/rankings/judgments сохранены полностью; семантические оценки не добавлялись.
""",
    )
    comparison_rows = [
        ["Queries", a["n"], n],
        ["Corpus unique chunks", a["chunks"], audit["chunks"]],
        [
            "Judgment source",
            "weak upstream source anchor",
            "published largely GPT-4o nugget support",
        ],
        ["Granularity", "one anchor doc/query", "nugget→doc; derived query binary"],
        ["Known positive query/doc pairs", a["positive_pairs"], audit["binary_positive"]],
        ["Fixed hybrid_rerank", a["fixed_mean"], base["ndcg5"]],
        ["Observed best fixed", a["observed_best_fixed"], x["observed_best_fixed"]],
        ["Oracle", a["oracle_mean"], p["oracle"]],
        ["Oracle Gap", a["mean_gap"], p["gap"]],
        ["Queries with positive Gap", a["opportunity_n"], o["positive_gap_queries"]],
        ["Positive Gap fraction", a["opportunity_rate"], o["positive_gap_queries"] / n],
        ["Frozen Ridge(all)", a["router_mean"], p["ndcg5"]],
        ["Delta", a["mean_delta"], p["delta"]],
        ["Recovered Gap", a["recovered_gap"], p["recovered_gap"]],
        ["Mean regret", a["mean_regret"], p["regret"]],
        ["Beneficial switches", a["beneficial_switch_n"], actions["beneficial_switch"]],
        ["Harmful switches", a["harmful_switch_n"], actions["harmful_switch"]],
        ["Missed opportunities", a["missed_opportunity_n"], p["missed_opportunities"]],
    ]
    from adaptive_rag.routing.freshstack_evaluate import csv_save

    csv_save(
        ROOT / "cross_dataset_comparison.csv",
        [
            {"metric": r[0], "dataset_a": r[1], "freshstack_langchain": r[2]}
            for r in comparison_rows
        ],
    )
    write(
        "CROSS_DATASET_COMPARISON.md",
        f"""# Dataset A vs FreshStack LangChain

{LIMITS}

{table(["Показатель", "Dataset A Validation", "FreshStack LangChain"], comparison_rows)}

Dataset A взят только из сохранённых Stage4.1/4.2 metrics, без повторного scoring
или изменения исходных artifacts. Cohorts не объединяются в общий macro average.
Для Dataset A known positive1/query, другие pairs обычно unjudged; FreshStack
нуждается в union-positive binary aggregation из several nuggets, при неполном pool.
Поэтому formal nDCG5 один, но labels/IDCG/corpus/query distribution различны.
Разница результатов не является причинной оценкой эффекта смены корпуса или модели.
Тот же Ridge без adaptation проверяет перенос конкретного зафиксированного pipeline,
а не предел качества всех возможных router architectures.
""",
    )
    execution = read_json(ROOT / "manifests/execution.json")
    latency = defaultdict(list)
    for path in (ROOT / "rankings").glob("*.json"):
        item = read_json(path)
        latency[item["strategy_id"]].append(item["timing_seconds"] * 1000)

    timing_table = table(
        ["Стратегия", "Trace N", "p50 ms", "p95 ms"],
        [[s, len(v), float(np.median(v)), float(np.percentile(v, 95))] for s, v in latency.items()],
    )
    write(
        "LIMITATIONS.md",
        f"""# Ограничения, стоимость и границы выводов

{LIMITS}

1. Published GPT-4o labels и pooled incompleteness: неизвестные retrieved docs
   могут быть релевантными. Unknown fractions показаны отдельно и не объявляются0gold.
2. Коллизии raw corpus IDs разрешены точно по official loader last-row-wins;
   неоднозначность text version одного ID не исправлена и не скрыта.
3. LangChain development pilot выбран заранее, но результаты теперь просмотрены.
   Он не независимый финальный Test; другие домены остаются reserved.
4. Bootstrap unit={x["bootstrap_unit"]},groups={x["resampling_groups"]}; SO queries
   могут разделять темы/ответы/repos. Надёжных independent query-family IDs нет;
   CI не покрывает неизвестную clustering, label uncertainty, pretraining contamination.
   Sign-flip p-values требуют exchangeability/симметрии нулевых paired differences;
   применяются только exploratory. Dataset A использовал source-page bootstrap,
   поэтому разные CI не дают прямого теста причинной разницы между датасетами.
5. Source-anchor Dataset A и union-of-nuggets FreshStack различаются. Междатасетный
   контраст observational, не доказывает причинную domain-shift explanation.
6. Frozen Ridge/all19 baselines не адаптировались. Это ограниченный zero-shot перенос,
   не сравнение оптимально обученных систем и не новая semantic expert evaluation.
7. Статистика primary family4 скорректирована Holm, CIs pointwise. Posthoc observed
   best fixed и error subgroups не становятся независимыми после выбора. Нет equivalence
   или non-inferiority proof из nonsignificance. Seed и bootstrap draws сохранены.
8. α10/Coverage20/Recall50 имеют разные cutoff/granularity; rankings50 не дают
   полноценных метрик выше50 и не реконструируют corpus-level semantic recall.
   Это проектный frozen pool/max-length8192, а не воспроизведение всех параметров
   опубликованного FreshStack leaderboard (его max-length setup может отличаться).

## Фактические execution traces, не online latency

Runtime={execution["runtime"]}, batch1, maximum lengths из frozen config8192;
CUDA synchronization вокруг измеряемых search вызовов. Index load/build отдельно:
{execution["index_seconds"]:.3f}s. Корпусные/запросные embeddings предрассчитаны;
BM25 результаты повторно используются между pipelines. Нет отдельного полного
согласованного online warmup protocol; cold/initialisation не равны online steady-state.
Поэтому ниже именно последовательные offline traces, не сравнимое с Stage3 ускорение.

{timing_table}

Успешные corpus/query representations: {audit["chunks"]}+{audit["queries"]}.
Reranker successful scorer calls={audit["queries"]}, forward pairs={audit["queries"] * 50},
batch1; retries и дополнительные verification calls учитываются отдельно в logs/
rank_replay manifest. При прерывании до checkpoint могло быть повторное незаписанное
вычисление; nominal materialised counts не гарантируют отсутствие такой работы.
Ridge CPU feature/predict time сохранён по каждому query и policy, cached embedding
cost в него не включён. Полноценный selected-route E2E p50/p95 benchmark, cache/warmup
и точный сравнительный подсчёт онлайн calls отложены на отдельно разрешённый Stage4.4.
Никакие cached/offline estimated timings не объявляются фактической online экономией.

HOLD сохранён. Нет новых annotations/LLM/LMStudio/fit/fine-tuning/pool changes/Test
старого проекта/other domain selection/git push. Итоговый Test не разрешён этим pilot.
""",
    )
    if ci[0] > 0 and x["comparisons"]["ridge_all-vs-hybrid_rerank"]["holm_adjusted_p"] < 0.05:
        verdict = (
            "На данном exploratory cohort Ridge имеет положительный Δ к заранее выбранному Fixed; "
            "подтверждение гипотезы ВКР и non-inferiority не заявляются."
        )
    elif ci[1] < 0 and x["comparisons"]["ridge_all-vs-hybrid_rerank"]["holm_adjusted_p"] < 0.05:
        verdict = (
            "На данном exploratory cohort frozen Ridge уступает Fixed; "
            "нельзя обобщать это как невозможность адаптации."
        )
    else:
        verdict = (
            "Убедительное преимущество frozen Ridge над Fixed не установлено; "
            "отсутствие significance не означает эквивалентность."
        )
    if p["ndcg5"] < x["fixed"][x["observed_best_fixed"]]["ndcg5"] - 1e-12:
        verdict += (
            " При этом Ridge ниже observed best fixed (описательное posthoc сравнение); "
            "превосходство адаптивного выбора над сильнейшей постоянной стратегией не установлено."
        )
    write(
        "STAGE_4_2B_SUMMARY.md",
        f"""# Stage 4.2B — фактический итог

{verdict}

{LIMITS}

Данные:203queries/{audit["corpus_raw_rows"]}raw corpus rows/{audit["chunks"]}unique IDs,
{audit["nuggets"]}nuggets,{audit["native_judgments"]}native judgments,
{audit["binary_positive"]}binary positive pairs. Все{audit["queries"] * 4}retrieval cells
успешны; архив50positions из прежнего candidate/rerank50, positive-IDCG cohort{n}.

{fixed_table}

Fixed={base["ndcg5"]:.6f}; observed best fixed={x["observed_best_fixed"]} posthoc;
Oracle={p["oracle"]:.6f}; Gap={p["gap"]:.6f},CI={bootstrap["oracle_gap"]["ci"]}.
Frozen Ridge={p["ndcg5"]:.6f}; Δ={p["delta"]:.6f},CI={ci};
Recovered Gap={f(p["recovered_gap"])}; mean regret={p["regret"]:.6f}.
Beneficial={actions["beneficial_switch"]},harmful={actions["harmful_switch"]},
neutral={actions["neutral_switch"]},no-switch={actions["no_switch"]},
missed={p["missed_opportunities"]}. Full qhat/routes/regret и unknown coverage сохранены.
Raw Qhat выходит в [{prediction["raw_min"]:.3f};{prediction["raw_max"]:.3f}];
clipping создаёт максимальные ties в {prediction["clipping_created_max_tie_queries"]}/{n}
запросах. В этих случаях прежний argmax использует фиксированный strategy order;
это не уверенное выученное предпочтение первой стратегии. Routes не изменялись.
BM25 выбран для {p["strategy_distribution"].get("bm25", 0)}/{n} запросов; постоянный
BM25 имеет nDCG5={x["fixed"]["bm25"]["ndcg5"]:.6f}, observed best fixed
{x["observed_best_fixed"]}={x["fixed"][x["observed_best_fixed"]]["ndcg5"]:.6f}.
Δ Ridge−observed-best={bootstrap["ridge_vs_observed_best"]["mean"]:.6f}, conditional
descriptive CI={bootstrap["ridge_vs_observed_best"]["ci"]}. Это ограничивает
интерпретацию положительного Δ к прежнему Fixed как выученной адаптивности.

## Ответы на исследовательские вопросы

RQ1: pooled-label Oracle headroom={p["gap"]:.6f},positive Gap queries={o["positive_gap_queries"]}/{n};
это максимум4strategies, не гарантия эффективности query-only выбора.
RQ2: Fixed-optimal={o["fixed_optimal_queries"]}/{n}; в Dataset A positive Gap17.85%.
Полные winner/tie distributions показывают различия без смены основного comparator.
RQ3: zero-shot Δ={p["delta"]:.6f},CI={ci};{verdict}
RQ4: декомпозиция harmful/missed/neutral/no-switch дана выше и в failure report.
Сходство counts не доказывает общую причину; формат запросов и qrels различаются.
RQ5: FreshStack полезен как дополнительный воспроизводимый external stress benchmark
для frozen pipeline и проверки границ обобщения. Он не решает автоматически проблему
качества разметки и не заменяет экспертный independent gold; LangChain теперь pilot.
Другие домены не выбираются по полученному Gap и остаются для отдельной авторизации.

Dataset A:Fixed0.831420/Oracle0.901743/Gap0.070323/Ridge0.835694/Δ0.004274,
Recovered6.08%. Ни эти метрики, ни их исходные артефакты не пересчитывались.

Созданы11reports, qrels двух форм, rankings/routes, dataset/run manifests,
per-query CSV, bootstrap arrays/results, plots, tests и verification.
Итог технических проверок и code/input hashes см. verification.json и completion.json.
Команды воспроизведения docs/routing/STAGE4_2B_FRESHSTACK.md.
HOLD сохранён; Stage4.3 только предложение, не запущен. Остановка после4.2B.
""",
    )
    write(
        "STAGE_4_3_PROPOSAL.md",
        f"""# Предложение Stage 4.3 после двух development экспериментов

{LIMITS}

FreshStack frozen transfer Δ={p["delta"]:.6f},CI={ci}; Stage4.1Δ0.004274,
CI[-0.005051;0.015473]. Эти наблюдения обосновывают исследование decision utility,
а не обещание, что следующий classifier или дополнительная feature group даст gain.
Raw prediction range=[{prediction["raw_min"]:.3f};{prediction["raw_max"]:.3f}],
clipping-created maximal ties={prediction["clipping_created_max_tie_queries"]}/{n}.
Поэтому сначала необходимы Train-only cross-fitted проверки диапазона признаков,
экстраполяции и калибровки score/advantage; не следует автоматически переносить
неограниченную линейную регрессию на другой формат длинных вопросов.
В малом предварительно зарегистрированном бюджете стоит проверить устойчивые
преобразования технических счётчиков и безопасный fallback при экстраполяции.
Оценку и настройку таких кандидатов проводить только в Train folds; их нельзя
выбирать по уже раскрытым FreshStack/Validation outcomes.

1. Оставить Primary Ridge(all)/pool4/Fixedhybrid_rerank frozen comparators.
   Никакого переименования observed best на FreshStack в основной baseline.
2. До новых fit зарегистрировать малый бюджет кандидатов и source-component grouped
   cross-fitting только на исходном разрешённом Train. Исследовать utility/regret-sensitive
   objective, распознавание положительного преимущества и контроль harmful switches.
   Простое вычитание targets при том же линейном Ridge/alpha/design без clipping
   линейно эквивалентно разностям прежних score predictions; это не новая информация.
3. Safety/abstention thresholds и feature selection выбирать лишь по Train folds,
   без тестирования гиперпараметров на уже просмотренных FreshStack203 и DatasetA745,
   тем более без старых Test/Audit/Calibration. Новые модели — отдельные версии.
4. LangChain использовать только как уже раскрытый exploratory stress replication;
   текущие negative/positive outcomes не повод выбирать следующий домен по Oracle Gap.
   Иные домены по-прежнему reserved; их использование потребует отдельного решения
   и frozen protocol, включая labels scope и multiplicity.
5. Weak-label/pooling uncertainty отделить от model architecture. Новая экспертная
   проверка, если понадобится, — отдельное согласование; текущие qrels не править,
   дополнительную LLM/Production annotation не запускать. HOLD сохраняется.
6. Отдельно согласовать Stage4.4 E2E latency protocol: query embedding/reuse, feature
   computation, выбранный retriever, warmup/cache/hardware и p50/p95. Нельзя заменить
   measured online cost текущими cached traces. Не ослаблять исходный quality criterion
   +0.02 и положительного paired CI или p95<=1.2×Fixed задним числом.

Не утверждать подтверждение гипотезы ВКР по development pilot. Если будущая
независимая проверка не покажет gain, оформить ограниченный/отрицательный результат.
Stage4.3 НЕ начат; этот документ не является разрешением на следующий эксперимент.
""",
    )
    save(
        ROOT / "manifests/reports.json",
        {p.name: file_hash(p) for p in (ROOT / "reports").glob("*.md")},
    )


def figures():
    x = read_json(ROOT / "metrics.json")
    a = dataset_a()
    rows = read_json(ROOT / "decisions.json")
    paths = []

    def finish(fig, name):
        fig.tight_layout()
        for ext in ["png", "svg"]:
            p = ROOT / "figures" / f"{name}.{ext}"
            fig.savefig(p, dpi=300, bbox_inches="tight")
            paths.append({"path": str(p.relative_to(ROOT)), "sha256": file_hash(p)})
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(STRATEGIES, [x["fixed"][s]["ndcg5"] for s in STRATEGIES])
    ax.set_ylim(0, 1)
    ax.set_ylabel("Binary query-level nDCG@5")
    ax.set_title("FreshStack: фиксированный retrieval pool")
    finish(fig, "fixed_strategies")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(
        ["Fixed", "Frozen Ridge", "Oracle"],
        [x["fixed"]["hybrid_rerank"]["ndcg5"], x["primary"]["ndcg5"], x["primary"]["oracle"]],
        color=["#64748b", "#2563eb", "#16a34a"],
    )
    ax.set_ylim(0, 1)
    ax.set_ylabel("Средний nDCG@5")
    ax.set_title("Fixed vs zero-shot Ridge vs ретроспективный Oracle")
    finish(fig, "fixed_ridge_oracle")
    for key, label in [("gap", "Oracle Gap"), ("regret", "Regret")]:
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.hist([r[key] for r in rows], bins=np.linspace(0, 1, 21), color="#2563eb")
        ax.set_xlabel(label)
        ax.set_ylabel("Число запросов")
        ax.set_title("FreshStack: распределение " + label)
        finish(fig, key + "_distribution")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    sw = x["primary"]["switches"]
    axes[0].bar(
        ["Полезное", "Вредное", "Нейтральное", "Без смены"],
        [sw[k] for k in ["beneficial_switch", "harmful_switch", "neutral_switch", "no_switch"]],
    )
    axes[0].set_ylabel("Запросы")
    axes[0].tick_params(axis="x", rotation=20)
    p = x["primary"]
    axes[1].bar(
        ["Gross gain", "Harmful loss", "Net gain"],
        [p["gross_gain_sum"], -p["harmful_loss_sum"], p["gross_gain_sum"] - p["harmful_loss_sum"]],
        color=["#16a34a", "#dc2626", "#2563eb"],
    )
    axes[1].axhline(0, color="black")
    axes[1].set_ylabel("Суммарные nDCG-пункты")
    finish(fig, "switch_decomposition")
    fig, ax = plt.subplots(figsize=(9, 4))
    names = list(x["comparisons"])
    values = [x["comparisons"][n]["delta_ndcg5"] for n in names]
    cis = [x["comparisons"][n]["ci"] for n in names]
    for i, (v, c) in enumerate(zip(values, cis, strict=True)):
        ax.plot(c, [i, i], color="#2563eb")
        ax.plot(v, i, "o", color="#2563eb")
    ax.set_yticks(range(len(names)), names)
    ax.axvline(0, color="black", linestyle="--")
    ax.set_xlabel("Разность nDCG@5: paired bootstrap95% CI (pointwise)")
    finish(fig, "confidence_intervals")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    offset = np.arange(2)
    for j, (label, old, new) in enumerate(
        [
            ("Fixed", a["fixed_mean"], x["fixed"]["hybrid_rerank"]["ndcg5"]),
            ("Ridge", a["router_mean"], p["ndcg5"]),
            ("Oracle", a["oracle_mean"], p["oracle"]),
        ]
    ):
        axes[0].bar(offset + (j - 1) * 0.23, [old, new], width=0.23, label=label)
    axes[0].set_xticks(offset, ["Dataset A", "FreshStack"])
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("nDCG@5, разная разметка")
    axes[0].legend()
    axes[1].bar(
        ["Dataset A", "FreshStack"],
        [
            a["recovered_gap"] * 100,
            p["recovered_gap"] * 100 if p["recovered_gap"] is not None else np.nan,
        ],
    )
    axes[1].axhline(0, color="black")
    axes[1].set_ylabel("Реализованная доля Oracle Gap, %")
    axes[1].set_title("Exploratory; различная разметка")
    finish(fig, "cross_dataset")
    fig, ax = plt.subplots(figsize=(8, 4))
    sensitivity = x["near_tie_sensitivity"]
    for key, label in [("headroom_queries", "Возможности"), ("missed_opportunities", "Упущенные")]:
        ax.plot([r["tau"] for r in sensitivity], [r[key] for r in sensitivity], "o-", label=label)
    ax.set_xlabel("Диагностический near-tie τ, routes неизменны")
    ax.set_ylabel("Запросы")
    ax.legend()
    finish(fig, "near_ties")
    g = [r for r in x["groups"] if r["dimension"] == "length_bin"]
    fig, ax = plt.subplots(figsize=(9, 4))
    pos = np.arange(len(g))
    ax.bar(pos - 0.17, [r["mean_gap"] for r in g], width=0.34, label="Mean Gap")
    ax.bar(pos + 0.17, [r["mean_regret"] for r in g], width=0.34, label="Mean regret")
    ax.set_xticks(pos, [r["value"] + "\nN=" + str(r["n"]) for r in g])
    ax.set_xlabel("Длина: первый подходящий word upper bound")
    ax.set_ylabel("Средние nDCG-пункты")
    ax.legend()
    finish(fig, "query_length")
    save(ROOT / "manifests/figures.json", paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    reports()
    figures()
    print("11 FreshStack reports and9 PNG300dpi/SVG figure pairs complete")
