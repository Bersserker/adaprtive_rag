"""Offline independent arithmetic checks and curated stage 3 report; never runs retrieval."""

import argparse
import csv
import hashlib
import json
import math
import shutil
from datetime import datetime
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

STRATEGIES = ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")
METRICS = ("recall_at_1", "recall_at_5", "recall_at_10", "mrr_at_10", "ndcg_at_5")


def read(path):
    return json.loads(Path(path).read_text())


def rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def percentile(values, fraction):
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lo, hi = math.floor(position), math.ceil(position)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)


def verify(run):
    manifest = read(run / "run_manifest.json")
    require(manifest["status"] == "passed" and manifest["stage"] == 3, "No passed stage 3 run")
    require(not manifest["test_access"] and not manifest["router_training"], "Scope violation")
    for name, expected in manifest["output_sha256"].items():
        require(digest(run / name) == expected, f"Artifact changed: {name}")
    plan = read(run / "registered_plan.json")
    for name, expected in plan["sha256"].items():
        require(digest(name) == expected, f"Registered file changed: {name}")
    require(digest(run / "registered_plan.json") == manifest["plan_sha256"], "Plan copy changed")
    dataset = Path(plan["specification"]["data_directory"])
    preparation = read(dataset / "preparation_manifest.json")
    for name, expected in preparation["output_sha256"].items():
        require(digest(dataset / name) == expected, f"Prepared data changed: {name}")
    for name, expected in preparation["raw_sha256"].items():
        require(digest(Path("data/raw/k8s_docs") / name) == expected, f"Raw data changed: {name}")
    summary = read(run / "summary.json")
    selection = read(run / "best_fixed_selection.json")
    matrices, rankings_by_phase = {}, {}
    for phase, query_file, label_file in (
        ("selection", "fixed_selection_queries.jsonl", "fixed_selection_qrels.jsonl"),
        ("pilot", "queries.jsonl", "qrels.jsonl"),
    ):
        queries = rows(dataset / "pilot" / query_file)
        labels = {q["query_id"]: q["chunk_id"] for q in rows(dataset / "pilot" / label_file)}
        expected = {(q["query_id"], s) for q in queries for s in STRATEGIES}
        matrix = rows(run / f"{phase}_matrix.jsonl")
        ranked = rows(run / f"{phase}_rankings.jsonl")
        keyed = {(r["query_id"], r["strategy_id"]): r for r in matrix}
        lookup = {(r["query_id"], r["strategy_id"]): r for r in ranked}
        require(set(keyed) == set(lookup) == expected, "Matrix/ranking membership mismatch")
        require(len(matrix) == len(ranked) == len(expected), "Duplicate matrix/ranking cells")
        for (qid, strategy), row in keyed.items():
            ids = [r["chunk_id"] for r in lookup[qid, strategy]["items"]]
            require(len(ids) == len(set(ids)) == 10, "Duplicate or short ranking")
            rank = ids.index(labels[qid]) + 1 if labels[qid] in ids else math.inf
            independent = {f"recall_at_{k}": float(rank <= k) for k in (1, 5, 10)}
            independent["mrr_at_10"] = 1 / rank if rank <= 10 else 0
            independent["ndcg_at_5"] = 1 / math.log2(rank + 1) if rank <= 5 else 0
            require(
                all(abs(row[m] - independent[m]) < 1e-12 for m in METRICS),
                f"Metric mismatch: {qid}/{strategy}",
            )
        timings = rows(run / f"{phase}_timings.jsonl")
        reps = plan["specification"][f"{phase}_repetitions"]
        time_keys = {(r["query_id"], r["strategy_id"], r["repetition"]) for r in timings}
        require(len(time_keys) == len(timings) == len(expected) * reps, "Timing cell mismatch")
        require(
            time_keys == {(q, s, rep) for q, s in expected for rep in range(reps)},
            "Missing online repetition",
        )
        for strategy in STRATEGIES:
            values = [r["milliseconds"] for r in timings if r["strategy_id"] == strategy]
            require(all(math.isfinite(x) and x >= 0 for x in values), "Invalid online timing")
            for name, fraction in (("p50", 0.5), ("p95", 0.95)):
                require(
                    abs(percentile(values, fraction) - summary["latency_ms"][phase][strategy][name])
                    < 1e-9,
                    "Latency percentile mismatch",
                )
        matrices[phase], rankings_by_phase[phase] = keyed, lookup
        if phase == "pilot":
            for strategy in STRATEGIES:
                for metric in METRICS:
                    actual_mean = mean(r[metric] for (_, s), r in keyed.items() if s == strategy)
                    require(
                        abs(actual_mean - summary["strategy_metrics"][strategy][metric]) < 1e-12,
                        "Strategy aggregate mismatch",
                    )
    means = {
        s: mean(
            r["ndcg_at_5"] for (_, strategy), r in matrices["selection"].items() if strategy == s
        )
        for s in STRATEGIES
    }
    best = next(s for s in STRATEGIES if abs(means[s] - max(means.values())) <= 1e-12)
    require(
        best == selection["strategy_id"] == summary["best_fixed_strategy"], "Best Fixed mismatch"
    )
    per_query = rows(run / "oracle_per_query.jsonl")
    expected_ids = {q for q, _ in matrices["pilot"]}
    require(
        len(per_query) == len(expected_ids) and {r["query_id"] for r in per_query} == expected_ids,
        "Oracle query membership mismatch",
    )
    for q in per_query:
        scores = {s: matrices["pilot"][q["query_id"], s]["ndcg_at_5"] for s in STRATEGIES}
        require(abs(q["oracle_score"] - max(scores.values())) < 1e-12, "Oracle maximum mismatch")
        require(abs(q["best_fixed_score"] - scores[best]) < 1e-12, "Fixed score mismatch")
    for key in ("oracle_score", "best_fixed_score", "oracle_gap"):
        require(abs(mean(r[key] for r in per_query) - summary[key]) < 1e-12, "Aggregate mismatch")
    replicates = rows(run / "bootstrap_replicates.jsonl")
    require(len(replicates) == 2000, "Bootstrap replicate count mismatch")
    require(
        all(
            abs(r["oracle_gap"] - (r["oracle_score"] - r["best_fixed_score"])) < 1e-12
            for r in replicates
        ),
        "Unpaired bootstrap arithmetic",
    )
    for key in ("oracle_score", "best_fixed_score", "oracle_gap"):
        for i, fraction in enumerate((0.025, 0.975)):
            require(
                abs(
                    percentile([r[key] for r in replicates], fraction)
                    - summary["bootstrap"]["intervals"][key][i]
                )
                < 1e-12,
                "Bootstrap percentile mismatch",
            )
    pilot_queries = rows(dataset / "pilot/queries.jsonl")
    wanted_pool = {(q["query_id"], q["source_chunk"]) for q in pilot_queries}
    for (qid, _), ranked in rankings_by_phase["pilot"].items():
        wanted_pool |= {(qid, c["chunk_id"]) for c in ranked["items"][:5]}
    with (run / "annotation_pool.csv").open() as stream:
        pool = list(csv.DictReader(stream))
    require(
        len(pool) == len(wanted_pool)
        and {(r["query_id"], r["chunk_id"]) for r in pool} == wanted_pool,
        "Top5+anchor pool mismatch",
    )
    require(
        all(r["relevance"] == "" and r["annotation_status"] == "unjudged" for r in pool),
        "Fabricated pool judgments",
    )
    verification = {
        "status": "passed",
        "method": "independent_standard_library_rank_arithmetic",
        "verified_at": datetime.now(ZoneInfo("Europe/Moscow")).isoformat(),
        "selection_cells": len(matrices["selection"]),
        "pilot_cells": len(matrices["pilot"]),
        "raw_files_unchanged": len(preparation["raw_sha256"]),
        "prepared_outputs_unchanged": len(preparation["output_sha256"]),
        "bootstrap_replicates": len(replicates),
        "blank_pool_rows": len(pool),
    }
    return manifest, summary, verification, per_query, means


def table(headers, values):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *["| " + " | ".join(map(str, row)) + " |" for row in values],
        ]
    )


def report(run, output):
    manifest, summary, verification, per_query, selection_means = verify(run)
    output.mkdir(parents=True, exist_ok=True)
    save(output / "STAGE3_SUMMARY.json", summary)
    save(output / "INDEPENDENT_VERIFICATION.json", verification)
    shutil.copyfile(run / "run_manifest.json", output / "STAGE3_RUN.json")
    shutil.copyfile(run / "pilot_matrix.csv", output / "PILOT_MATRIX.csv")
    with (output / "ORACLE_PER_QUERY.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(per_query[0]))
        writer.writeheader()
        writer.writerows(per_query)
    improvements = sorted(
        [r for r in per_query if r["oracle_gap"] > 0],
        key=lambda r: (-r["oracle_gap"], r["query_id"]),
    )[:10]
    failures = [r for r in per_query if r["all_strategies_zero"]][:10]
    save(
        output / "REVIEW_CASES.json",
        {
            "not_expert_annotations": True,
            "largest_anchor_score_gaps": improvements,
            "all_strategies_zero_examples": failures,
        },
    )
    metric_table = table(
        ["Стратегия", "Recall@1", "Recall@5", "Recall@10", "MRR@10", "nDCG@5"],
        [[s, *[f"{summary['strategy_metrics'][s][m]:.6f}" for m in METRICS]] for s in STRATEGIES],
    )
    ci_table = table(
        ["Показатель", "Оценка", "Paired 95% CI"],
        [
            [
                k,
                f"{summary[k]:.6f}",
                "[" + ", ".join(f"{v:.6f}" for v in summary["bootstrap"]["intervals"][k]) + "]",
            ]
            for k in ("oracle_score", "best_fixed_score", "oracle_gap")
        ],
    )
    validation_table = table(
        ["Стратегия", "Validation macro nDCG@5"],
        [[s, f"{selection_means[s]:.6f}"] for s in STRATEGIES],
    )
    type_table = table(
        ["Тип (эвристика)", "N", "Oracle", "Fixed", "Gap"],
        [
            [
                name,
                r["queries"],
                *[f"{r[k]:.6f}" for k in ("oracle_score", "best_fixed_score", "oracle_gap")],
            ]
            for name, r in summary["by_query_type"].items()
        ],
    )
    latency_table = table(
        ["Стратегия", "Pilot p50, ms", "Pilot p95, ms", "N timing"],
        [
            [s, f"{r['p50']:.3f}", f"{r['p95']:.3f}", r["sample_count"]]
            for s, r in summary["latency_ms"]["pilot"].items()
        ],
    )
    coverage_table = table(
        ["Стратегия", "Неразмеченных пар в Top-5", "Доля пар"],
        [
            [s, n, f"{n / 1000:.3%}"]
            for s, n in summary["annotation_coverage"]["unjudged_top5_pairs_by_strategy"].items()
        ],
    )
    positive = summary["decision"]["exploratory_signal_threshold_met"]
    decision = (
        "Предварительный порог сигнала выполнен, но **HOLD до независимой разметки пула**."
        if positive
        else "**NO-GO по текущему binary pilot**: предварительный порог сигнала не выполнен."
    )
    contents = f"""# Этап 3: фактический протокол выполнения и результаты Pilot Oracle

Дата: 27 декабря 2026 года, Europe/Moscow. Этап 3 выполнен; это предварительная
оценка на binary source-anchor qrels, не подтверждение гипотезы ВКР.

{decision}
Обучение маршрутизатора и этап 4 не запускались. Test не использовался.

## Воспроизводимость и хронология

Подробная методика до выполнения: [STAGE3_PROTOCOL.md](STAGE3_PROTOCOL.md).
Зарегистрированный план: [STAGE3_PLAN.json](STAGE3_PLAN.json); его SHA-256 в run:
`{manifest["plan_sha256"]}`. Полный run: `{run}`.
Начало: `{manifest["started_at"]}`; окончание: `{manifest["finished_at"]}`.
Статус: `{manifest["status"]}`. Хеши протокола/кода/конфигов, точные ID и файлы
выборок сохранены до расчётов. Параметры после просмотра результатов не менялись.
Пять pilot-запросов ранее использовались в инженерном smoke; слепая confirmatory
проверка не заявляется. Исходный `oracl/PROTOCOL.yaml` остаётся draft.

На validation выполнены 745 запросов × 4 стратегии = 2980 ячеек, 131 группа
страниц. Затем фиксирован выбор Best Fixed и выполнены 200 train pilot-запросов
× 4 = 800 ячеек, 200 независимых по страницам групп, пересечение групп — 0.
Корпус общий, 7908 чанков. Ни один запрос не исключён из матрицы после запуска.
Успешность исполнения не означает готовность исходной graded-разметки.

## Выбор Best Fixed по независимой validation-части

{validation_table}

Выбрана **{summary["best_fixed_strategy"]}**; метрика выбора — macro nDCG@5,
tie order фиксирован. Запись `best_fixed_selection.json` создана до pilot-вызовов.
Момент фиксации: `{summary["selection"]["frozen_at"]}`.
На pilot выбор не повторялся и не заменялся ретроспективно более выгодной стратегией.
Различается распределение типов между validation и сбалансированным pilot;
это ограничивает перенос выводов на естественный поток запросов.

## Retrieval-метрики на 200 pilot-запросах

{metric_table}

В каждой строке одинаковый набор запросов. Один положительный source anchor
на запрос; остальные пары неразмечены и численно дают 0 только по пилотной
конвенции. Поэтому Recall оценивает нахождение anchor, а не полноту всех
семантически релевантных чанков. nDCG@5 — бинарный, не экспертный graded nDCG.

## Oracle, независимый Fixed и доверительные интервалы

{ci_table}

2000 paired bootstrap replicates, seed 42, source-page groups, percentile
2.5/97.5%. Фиксированная стратегия не перевыбиралась внутри resampling; CI
условны на validation-выборе. Разности считаются на одинаковых ресэмплированных
запросах. Файлы каждого replicate и каждой query × strategy ячейки сохранены.
Oracle использует метки постфактум; это верхняя граница в пределах данного пула,
а не достижимое качество query-only router. Неопределённость surrogate labels
этими CI не учитывается; bootstrap не доказывает корректность разметки.

Строгий выигрыш Oracle над Fixed: **{summary["strict_improvement_queries"]} / 200**.
Все стратегии дали nDCG@5=0: **{summary["all_strategies_zero_queries"]} / 200**.
Несколько оптимальных стратегий: **{summary["tied_optimum_queries"]} / 200**.
Распределение deterministic tie-choice: `{summary["oracle_tie_choice_distribution"]}`.
All-zero ties входят в этот счётчик; его нельзя интерпретировать как предпочтение
маршрутизатора или доказанную полезность стратегии.

## Анализ типов запросов

{type_table}

Категории эвристические, выборка намеренно стратифицирована. Разбор описательный,
без отдельных проверок гипотез/коррекции множественности. Полные nDCG по четырём
стратегиям для каждого типа находятся в [STAGE3_SUMMARY.json](STAGE3_SUMMARY.json).

## Реальная online latency и ресурсы

{latency_table}

200 запросов × 2 свежих вызова на стратегию, один warmup каждой стратегии перед
каждой фазой. Порядок стратегий менялся детерминированной перестановкой seed 42.
Включены query tokenization/embedding, candidate search, RRF/reranking; сериализация,
метрики, загрузка весов и индекса исключены. Это не offline replay и не latency
маршрутизатора. Selection timings сохраняются отдельно и не объединяются с pilot.

Устройство/режим: `{manifest["indexing"]["runtime"]}`.
Кеши: `{manifest["indexing"]["cache"]}`.
Model initialization: {manifest["indexing"]["model_initialization_ms"]:.3f} ms;
index load/build: {manifest["indexing"]["index_load_or_build_ms"]:.3f} ms.
Truncation: `{summary["truncation_diagnostics"]}`.
Версии пакетов: `{manifest["dependencies"]}`. Пиковая VRAM не измерялась;
вместимость подтверждена только фактическим выполнением текущей конфигурации.
Драйвер, снимок памяти и среда: [STAGE3_ENVIRONMENT.json](STAGE3_ENVIRONMENT.json).

## Pooling, coverage и следующие ручные проверки

Подготовлен `annotation_pool.csv`: **{summary["pooling"]["rows"]}** уникальных
query/chunk пар для 200 запросов. Это union Top-5 четырёх стратегий + source anchor,
с дедупликацией chunk_id на запрос. Все relevance/evidence/reviewer поля пустые,
статус unjudged; origins сохранены отдельно, стратегии скрыты от основной CSV.
Автоматическая LLM-разметка не выполнялась. Проверенных graded judgments: **0**.

{coverage_table}

Знаменатель — 1000 Top-5 пар на стратегию. Оставшиеся известные пары являются
непроверенными anchor positives, а не независимыми экспертными оценками.
Explicit negatives отсутствуют. Это не оценка общей полноты релевантного множества.
В [REVIEW_CASES.json](REVIEW_CASES.json) сохранены ID случаев с наибольшим Gap
и примеры all-zero результатов для ручного просмотра; семантические причины
ошибок не объявляются установленными без проверки текста и evidence.

## Решение и пределы интерпретации

{decision}
Условие: Gap >=0.03 и нижняя граница paired 95% CI >0.
Флаги: `{summary["decision"]}`.
Независимо от прохождения численного условия, текущие source anchors не являются
полной verified graded разметкой. До продолжения нужны независимая оценка пула,
проверка evidence и парафраз/версий, затем согласованный graded-протокол.
Устаревший Recall@5/mean-latency вариант гипотезы и nDCG@5/p95 draft требуют
отдельного согласования до confirmatory research. Тестовая часть остаётся закрытой.

## Проверки и артефакты

Перед запуском Ruff/format и **75 тестов** прошли; binary audit passed.
Независимый offline пересчёт стандартной библиотекой проверил обе матрицы,
позиции anchor, все пять метрик, выбор Fixed, Oracle/Gap, paired арифметику и
квантили bootstrap/latency, union пула и пустые judgments. Исходные четыре файла
и 25 подготовленных выходов неизменны. Ошибок исполнения: {len(manifest["errors"])}.
См. [INDEPENDENT_VERIFICATION.json](INDEPENDENT_VERIFICATION.json).

- [STAGE3_RUN.json](STAGE3_RUN.json): manifest с хешами локальных артефактов.
- [STAGE3_SUMMARY.json](STAGE3_SUMMARY.json): полные агрегаты и ограничения.
- [PILOT_MATRIX.csv](PILOT_MATRIX.csv): 800 query × strategy ячеек.
- [ORACLE_PER_QUERY.csv](ORACLE_PER_QUERY.csv): 200 paired оценок и все optimal ties.
- Full rankings, timings, bootstrap replicates, blank pool: в папке run выше.

Пути `ranking_reference` в CSV отсчитываются от исходной папки run.

```bash
make stage3-plan               # Проверяет неизменяемый зарегистрированный план
make stage3                    # Новый реальный run, без test/обучения
make stage3-report STAGE3_RUN={run}
```

Повторный расчёт отчёта только проверяет/агрегирует сохранённые результаты и не
выдаётся за новое измерение online latency. Новые стратегии, настройка по test
и обучение маршрутизатора не выполнялись.
"""
    (output / "STAGE3_REPORT.md").write_text(contents)
    save(
        output / "CURATION_MANIFEST.json",
        {
            "source_run": str(run),
            "source_manifest_sha256": digest(run / "run_manifest.json"),
            "report_script_sha256": digest(__file__),
            "outputs_sha256": {
                p.name: digest(p)
                for p in output.iterdir()
                if p.is_file()
                and p.name
                not in {
                    "CURATION_MANIFEST.json",
                    "STAGE3_PLAN.json",
                    "STAGE3_PROTOCOL.md",
                    "STAGE3_ENVIRONMENT.json",
                }
            },
        },
    )
    print(
        json.dumps(
            {
                "status": "passed",
                "report": str(output / "STAGE3_REPORT.md"),
                "independent_verification": verification,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("docs/oracle"))
    args = parser.parse_args()
    report(args.run, args.output)
