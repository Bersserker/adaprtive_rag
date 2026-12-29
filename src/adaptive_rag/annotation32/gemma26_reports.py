"""Exploratory research reports from saved v2 metrics, without generation or human edits."""

import argparse
import random
from pathlib import Path

from adaptive_rag.annotation32.gemma26_eval import MODELS, NAMES, csv_save, load
from adaptive_rag.annotation32.gemma26_run import KEY, ROOT
from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, timestamp


def pct(v):
    return "unknown" if v is None else f"{100 * v:.1f}%"


def fmt(v):
    return "не определено" if v is None else f"{v:.3f}"


def interval(v):
    return "не определён" if not v else f"[{v[0]:.3f}, {v[1]:.3f}]"


def reports(root=ROOT):
    r = read_json(root / "evaluation/metrics.json")
    scales = r["scales"]
    a = scales["A"]
    new = a["available"][KEY]
    items, human, models, raw, scheduled, technical, mapping, sources = load(root)
    exp = read_json(root / "experiment.json")
    smoke = root / "smoke" / exp["smoke_id"] / KEY
    if (root / "manifests/technical_gate_1024.json").exists():
        smoke = root / "smoke" / (exp["smoke_id"] + "-1024") / KEY
    st = read_json(smoke / "summary.json")
    nt = technical[KEY]
    out = root / "reports"
    out.mkdir(exist_ok=True)
    names = []

    def write(name, title, content):
        p = out / (name + ".md")
        p.write_text("# " + title + "\n\n" + content + "\n", encoding="utf-8")
        names.append(str(p))

    caveat = (
        "Все результаты exploratory. Human alex_1 — единственный reference, не независимый "
        "экспертный consensus. "
        "25 query clusters; несколько пар внутри query зависимы. Шкалы получены программно "
        "из frozen v1, "
        "не новой разметкой. Qwen3.8 и consensus имеют условный отбор. Ни Audit, ни "
        "Production, ни Test "
        "не открывались, новые retrieval/Oracle/router не выполнялись."
    )

    def quality_table(scale="A"):
        lines = [
            "| Метод | n /252 | Запросов | Accuracy | Bal.Acc | Macro F1 | QWK | Binary Acc "
            "| Severe исходной шкалы |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for model in MODELS:
            d = scales[scale]["available"][model]
            m = d["metrics"]
            lines.append(
                f"| {NAMES[model]} | {d['pairs']}/252 | {d['queries']} | {pct(m['accuracy'])} "
                f"| {pct(m['balanced_accuracy'])} | {fmt(m['macro_f1'])} | "
                f"{fmt(m['quadratic_weighted_kappa'])} | {pct(m['binary_accuracy'])} | "
                f"{pct(m['severe_disagreement_original'])} |"
            )
        return "\n".join(lines)

    schema = nt["schema_validity"]["value"]
    m = new["metrics"]
    binary = scales["C"]["available"][KEY]["metrics"]
    checks = {
        "accuracy>=.70": m["accuracy"] >= 0.70,
        "macro_f1>=.65": m["macro_f1"] >= 0.65,
        "QWK>=.80": m["quadratic_weighted_kappa"] is not None
        and m["quadratic_weighted_kappa"] >= 0.80,
        "severe<=.05": m["severe_disagreement_original"] <= 0.05,
        "binary_accuracy>=.90": binary["accuracy"] >= 0.90,
        "valid_coverage>=.98": new["valid_coverage_of252"] >= 0.98,
        "schema>=.99": schema is not None and schema >= 0.99,
    }
    proposed = read_json(Path("configs/annotation32/acceptance.proposed.json"))
    kappa_ci = new["bootstrap"]["intervals"]["quadratic_weighted_kappa"]["ci"]
    old_checks = {
        "QWK>=.70": m["quadratic_weighted_kappa"] is not None
        and m["quadratic_weighted_kappa"] >= proposed["minimum_quadratic_weighted_kappa"],
        "lower_CI>=.60": kappa_ci is not None and kappa_ci[0] >= proposed["minimum_kappa_ci_lower"],
        "binary_accuracy>=.90": m["binary_accuracy"] >= proposed["minimum_binary_accuracy"],
        "severe<=.05": m["severe_disagreement_original"]
        <= proposed["maximum_severe_difference_rate"],
        "full_paired_coverage252": new["pairs"] == 252,
        "accepted_exact_evidence": True,
    }
    decision = (
        "Кандидат для подготовки независимого Audit, без научного PASS"
        if all(checks.values())
        else "HOLD для автоматического принятия четырехуровневых Production qrels"
    )
    atomic_json(
        root / "evaluation/research_orientations.json",
        {
            "orientations_checks": checks,
            "acceptance_proposed_diagnostic": old_checks,
            "not_formal_acceptance": True,
            "audit_opened": False,
            "decision": decision,
        },
    )
    smoke_body = (
        f"Run `{smoke.parent.name}`. Только исходные10 Calibration-пар, прежний membership, "
        f"seed42, по2/query_type. "
        f"Accepted{st['accepted_pairs']}/10, first "
        f"attempt{st['first_attempt_success']['numerator']}/10, "
        f"POST{st['completion_requests']}, retries{st['retry_requests']}, "
        f"JSON{pct(st['json_validity']['value'])}, "
        f"Schema{pct(st['schema_validity']['value'])}, exact "
        f"evidence{pct(st['exact_evidence_validity']['value'])}. "
        f"Mean{fmt(st['mean_latency_seconds'])}с, median{fmt(st['median_latency_seconds'])}с, "
        f"p95{fmt(st['p95_latency_seconds'])}с. "
        f"Wall{fmt(st['actual_run_wall_seconds'])}с. Reasoning tokens={st['reasoning_tokens']}.\n\n"
        "Технический gate установлен до POST: Schema100%, acceptance≥90%, network/HTTP0, "
        "менее2 пар с finish_reason=length. "
        "На решение не влияли human labels. После успеха generation_freeze.json зафиксировал "
        "параметры, "
        "затем все252 пары обработаны заново. Smoke labels не копировались. Seed задаёт "
        "выборку и bootstrap, "
        "в API seed/thinking-специфичные параметры не отправлялись."
    )
    write("GEMMA4_26B_SMOKE_REPORT", "Gemma26B: технический Smoke Test", smoke_body)
    main = (
        f"**Решение: {decision}.**\n\nRun `{exp['calibration_id']}`. Модель: "
        f"`google_gemma-4-26b-a4b-it`; "
        f"valid{new['pairs']}/252, human252/25query. Frozen human SHA256 `"
        + r["human_export_sha256"]
        + "`.\n\n"
        + quality_table()
        + "\n\n"
        + caveat
        + "\n\n## Исследовательские ориентиры\n\n"
        + "\n".join(f"- {k}: {'достигнут' if v else 'не достигнут'}." for k, v in checks.items())
        + "\n\nЭто заранее заданные ориентиры Calibration v2, "
        "не замена acceptance.proposed.json и не научный PASS. "
        "Порогам не присваивался новый смысл после просмотра данных. Все исходные human "
        "judgments/evidence/rationale и SQLite неизменны.\n\n"
        "Все метрики/матрицы/классы/CI: ../evaluation/metrics.json. Полные исходные и "
        "преобразованные labels: "
        "../evaluation/per_item_predictions.csv и derived_scale_A/B/C.json.\n\n"
        "![Согласованность](../figures/comparison_quadratic_weighted_kappa.png)\n\n"
        "![Покрытие](../figures/coverage_vs_agreement.png)"
    )
    main += "\n\n## Сверка с acceptance.proposed.json (не утверждённые критерии)\n\n"
    main += "\n".join(
        f"- {k}: {'достигнут' if v else 'не достигнут'}." for k, v in old_checks.items()
    )
    main += "\n\nЭта сверка диагностическая; полный coverage252 отличается от нового ориентира98%."
    write(
        "GEMMA4_26B_CALIBRATION_REPORT",
        "Gemma26B Calibration v2: итоговый исследовательский отчёт",
        main,
    )
    family = []
    for scale in scales:
        c = scales[scale]["cohorts"]["gemma_vs_26b"]
        d = c["paired_difference_26b_minus_other"]
        family += [
            f"## Шкала {scale}: одинаковые{c['pairs']} пар /{c['queries']} запросов",
            "",
            "| Метрика | E4B | 26B | Разность26B−E4B | 95%CI разности |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
        for metric in [
            "accuracy",
            "macro_f1",
            "quadratic_weighted_kappa",
            "binary_accuracy",
            "severe_disagreement_original",
        ]:
            family.append(
                f"| {metric} | {fmt(c['metrics']['gemma'][metric])} | "
                f"{fmt(c['metrics'][KEY][metric])} | {fmt(d['point_difference'][metric])} | "
                f"{interval(d['intervals'][metric]['ci'])} |"
            )
        family.append("")
    family += [
        "## Границы классов на общем исходном cohort",
        "",
        "Строки: human; столбцы: модель. Нормированные матрицы и полные per-class "
        "precision/recall/F1 доступны в metrics.json. "
        "Описательное улучшение соседней границы не устанавливает причину различия "
        "архитектур/квантизации/бекенда.",
        "",
    ]
    c = a["cohorts"]["gemma_vs_26b"]
    for model in ["gemma", KEY]:
        cm = c["metrics"][model]["confusion_matrix"]
        family += [f"### {NAMES[model]}", "", str(cm), ""]
    family += [
        "![Gemma](../figures/gemma_family_same_cohort.png)",
        "",
        "Данные не позволяют приписать разницу исключительно числу параметров: revision, "
        "quantization и GPU offload не удостоверены.",
    ]
    family += [
        "",
        "## Техническое сравнение сохраненных полных проходов",
        "",
        "| Показатель | E4B | 26B |",
        "| --- | ---: | ---: |",
    ]
    for label, field in [
        ("Технических отказов", "requires_human_review"),
        ("Mean pair latency, с", "mean_latency_seconds"),
        ("POST", "completion_requests"),
    ]:
        family.append(f"| {label} | {technical['gemma'][field]} | {nt[field]} |")
    for label, field in [
        ("Exact evidence по attempts", "exact_evidence_validity"),
        ("Retry rate по парам", "retry_rate_pairs"),
    ]:
        family.append(
            f"| {label} | {pct(technical['gemma'][field]['value'])} | {pct(nt[field]['value'])} |"
        )
    family += [
        "",
        "## Переходы классов на общем исходном cohort",
        "",
        "| Диагностический счётчик | E4B | 26B |",
        "| --- | ---: | ---: |",
    ]
    for lo, hi in [(0, 1), (1, 2), (2, 3)]:
        counts = []
        for model in ["gemma", KEY]:
            cm = c["metrics"][model]["confusion_matrix"]
            counts.append(cm[lo][hi] + cm[hi][lo])
        family.append(f"| Соседние {lo}↔{hi} | {counts[0]} | {counts[1]} |")
    for label, h, allowed in [("Human1→model2/3", 1, [2, 3]), ("Human3→model0/1", 3, [0, 1])]:
        values = [
            sum(c["metrics"][model]["confusion_matrix"][h][p] for p in allowed)
            for model in ["gemma", KEY]
        ]
        family.append(f"| {label} | {values[0]} | {values[1]} |")
    write("GEMMA_FAMILY_COMPARISON", "Сравнение семейства Gemma", "\n".join(family))
    comparisons = [
        quality_table(),
        "",
        "## Общие подмножества",
        "",
        "| Cohort | Пар | Запросов | Доля252 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, c in a["cohorts"].items():
        comparisons.append(
            f"| {name} | {c['pairs']} | {c['queries']} | {pct(c['coverage_of252'])} |"
        )
    comparisons += [
        "",
        "Valid coverage относится к252; для C отдельно указаны159 scheduled и93 "
        "not_evaluated, а не технические отказы. "
        "Consensus null — отказ политики от решения, а не искусственный grade0. В CSV/JSON "
        "все null сохранены. "
        "Majority baseline выбирает наиболее частый класс full Calibration human "
        "(tie→меньший класс): "
        "это in-sample диагностический baseline, не независимая прогнозная модель.",
        "",
        "Исторический арбитр имеет фактический ID `qwen/qwen3.8-27b`, а не Qwen3-8B из "
        "текста задания. "
        "Сохранённые old runs не перезапускались. Сравнения на разных cohort описательные; "
        "парные выводы берутся только из одинаковых membership.",
        "",
        caveat,
    ]
    write("MODEL_COMPARISON", "Сравнение моделей", "\n".join(comparisons))
    scale_text = [
        "Шкалы: A=0/1/2/3; B:0→0,1→0,2→1,3→2; C:0→0,1→0,2→1,3→1. Null→null. "
        "Для всех моделей и human применено одно и то же преобразование; original judgments "
        "не менялись.",
        "",
    ]
    for scale in scales:
        scale_text += [f"## Шкала {scale}", "", quality_table(scale), ""]
    scale_text += [
        "Объединение0/1 исключает саму возможность соответствующего расхождения и меняет "
        "смысл нулевого gain. "
        "Рост Accuracy после слияния классов — не отдельное доказательство улучшения оценщика. "
        "Binary теряет различие частичного и достаточного ответа. A сохраняет максимальную "
        "graded информацию; "
        "B допустима как отдельная исследовательская гипотеза, если различие0/1 ненадёжно; C "
        "соответствует заранее используемой границе≥2. "
        "Выбор новой шкалы для Oracle потребует отдельной версии протокола и независимой "
        "проверки; сейчас Oracle не рассчитывался.",
        "",
        "Severe в таблицах всех шкал обозначает разность≥2 **исходной** шкалы A, поэтому не "
        "исчезает искусственно при слиянии. "
        "MAE и difference0/1/2/3 относятся к выбранной шкале; напрямую сравнивать их между "
        "разными числом уровней нельзя.",
        "",
        "![Шкалы](../figures/three_scales.png)",
    ]
    write("RELEVANCE_SCALE_ANALYSIS", "Гранулярность шкалы релевантности", "\n".join(scale_text))
    stats = [
        "2000 paired percentile bootstrap resamples, seed42, confidence95%, единица=query_id. "
        "Все пары выбранного query переносятся вместе с кратностью. Для дельт используются "
        "одни и те же sampled indices обеих моделей. "
        "Undefined replicates исключаются только для соответствующей метрики с явным "
        "valid_replicates. "
        "CI разности, включающий0, не доказывает превосходства. Сравнения множественные, "
        "интервалы не скорректированы: результаты exploratory.",
        "",
    ]
    for scale in scales:
        stats += [
            f"## Шкала {scale}",
            "",
            "| Сравнение | n | Метрика | Δ26B−другой | 95%CI | Valid replicates |",
            "| --- | ---: | --- | ---: | --- | ---: |",
        ]
        for name, c in scales[scale]["cohorts"].items():
            if name == "all_models":
                continue
            d = c["paired_difference_26b_minus_other"]
            for metric, v in d["intervals"].items():
                stats.append(
                    f"| {name} | {c['pairs']} | {metric} | "
                    f"{fmt(d['point_difference'][metric])} | {interval(v['ci'])} | "
                    f"{v['valid_replicates']} |"
                )
        stats.append("")
    stats += [caveat, "", "![Парные интервалы](../figures/paired_confidence_intervals.png)"]
    write("STATISTICAL_ANALYSIS", "Статистическая проверка", "\n".join(stats))
    costs = []
    forecast = []
    for model, t in technical.items():
        seconds = t["actual_run_wall_seconds"] / t["attempted_pairs"]
        costs.append((model, seconds))
    consensus_sec = (
        sum(technical[m]["actual_run_wall_seconds"] for m in ["gemma", "qwen25", "qwen3"]) / 252
    )
    costs.append(("consensus", consensus_sec))
    for n in [252, 264, 1511, 2027, 10000, 50000]:
        for model, seconds in costs:
            forecast.append(
                {
                    "model": model,
                    "pairs": n,
                    "extrapolated_seconds": n * seconds,
                    "scope": "mean phase wall per scheduled pair; C conditional; consensus "
                    "observed arbiter159/252; no human time",
                }
            )
    csv_save(root / "comparisons/cost_forecasts.csv", forecast)
    cost = [
        "## Фактический новый Calibration",
        "",
        f"Wall{nt['actual_run_wall_seconds'] / 60:.2f}мин; "
        f"mean{nt['mean_latency_seconds']:.3f}с, median{nt['median_latency_seconds']:.3f}с, "
        f"p95{nt['p95_latency_seconds']:.3f}с. "
        f"Accepted/min={nt['accepted_pairs'] / (nt['actual_run_wall_seconds'] / 60):.2f}; "
        f"input/output tokens={nt['total_input_tokens']}/{nt['total_output_tokens']}; "
        f"reasoning tokens={nt['reasoning_tokens']}; POST{nt['completion_requests']}, "
        f"retry{nt['retry_requests']}; "
        f"retry pair rate{pct(nt['retry_rate_pairs']['value'])}, "
        f"rejection{pct(nt['rejection_rate']['value'])}, "
        f"first-attempt{pct(nt['first_attempt_success']['value'])}, "
        f"acceptance{pct(nt['final_acceptance']['value'])}.",
        "",
        "Все usage включают retries. None/unknown не означает0. При отсутствии части usage "
        "точный total неизвестен. "
        "Pair latency включает generation/HTTP/validation/retry; decoder speed, prompt-eval "
        "time, чистая сетевая задержка "
        "и отдельно validation не измерены сервером и не выдумываются. Запись responses "
        "сохраняет server stats/usage и fingerprint, если они присутствуют.",
        "",
        "## Линейные прогнозы (не фактические запуски)",
        "",
        "| Метод |252,ч|264,ч|1511,ч|2027,ч|10000,ч|50000,ч|",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for model, seconds in costs:
        cost.append(
            "| "
            + NAMES[model]
            + " | "
            + " | ".join(f"{n * seconds / 3600:.2f}" for n in [252, 264, 1511, 2027, 10000, 50000])
            + " |"
        )
    cost += [
        "",
        "C прогнозирует стоимость одиночного вызова по условным159, не качество на новом "
        "пуле. Consensus использует наблюдённую долю арбитража159/252, "
        "которая может измениться. Загрузка/выгрузка и нагрузка GPU не контролировались; "
        "нельзя объяснять разницу latency только размером модели. "
        "Online retrieval latency, VRAM-use и активное человеческое время не измерялись.",
        "",
        f"Технически невалидных пар нового Calibration: {252 - new['pairs']}; accepted "
        f"disputed: {nt['disputed_accepted_only']}. "
        "Это нижняя техническая очередь ручной проверки, не полный необходимый объём: "
        "семантические ошибки могут быть и у валидных undisputed оценок. "
        "Масштабирование требует случайного human audit и критериев; число нужных экспертных "
        "решений нельзя гарантировать по25queries.",
        "",
        "![Качество и время](../figures/quality_vs_latency.png)",
    ]
    perf_path = root / "evaluation/performance_breakdown.json"
    if perf_path.exists():
        perf = read_json(perf_path)
        cost += [
            "",
            "## Доступное разбиение времени",
            "",
            f"Первая HTTP attempt Calibration: {perf['first_http_attempt_seconds']:.3f}с; "
            f"первая pair включая retries: "
            f"{perf['first_pair_seconds_including_retries']:.3f}с. "
            f"Медиана последующих251 пар: {perf['later_pairs_median_seconds']:.3f}с. "
            "Calibration следовал после10 smoke: это не удостоверенный cold-start benchmark.",
            f"Сумма наблюдённых attempt seconds: {perf['sum_observed_attempt_seconds']:.3f}с; "
            f"pair seconds: {perf['sum_pair_seconds']:.3f}с; остаток "
            f"{perf['residual_seconds_validation_backoff_other']:.3f}с объединяет "
            "validation/backoff/другие клиентские операции, не чистую validation.",
            f"Finish_reason=length: {perf['truncated_attempts']}; "
            f"reasoning_content attempts: {perf['reasoning_content_attempts']}. "
            "Чистая decode speed и чистая сеть не измерены.",
        ]
    write("COMPUTATIONAL_COST", "Вычислительные затраты", "\n".join(cost))
    sensitivity_new = r["sensitivity_excluding_possible_exposure"]["results"]["A"][KEY]
    transition = read_json(root / "diagnostics/transition_counts.json")
    diagnostic = []
    candidates = []
    rng = random.Random(42)
    for label, count in transition.items():
        h, p = map(int, label.split("->"))
        eligible = sorted(k for k in items if human[k] == h and models[KEY][k] == p)
        candidates.extend(rng.sample(eligible, min(2, len(eligible))))
        diagnostic.append(f"- Human{h}→26B{p}: {count}.")
    selected = []
    for k in dict.fromkeys(candidates):
        row = raw[KEY][k]
        selected.append(
            {
                "item_id": k,
                "query": items[k]["query_text"],
                "target": items[k]["chunk_text"],
                "human_grade": human[k],
                "model_grade": models[KEY][k],
                "evidence": row["evidence"],
                "rationale": row["rationale"],
            }
        )
    atomic_json(
        root / "diagnostics/review_sample.json",
        {
            "seed": 42,
            "selection": "posthoc requested transition strata; not representative audit",
            "rows": selected,
        },
    )
    error = [
        "Диагностические переходы исходной шкалы, не автоматическая adjudication:",
        "",
        *diagnostic,
        "",
        "Построена воспроизводимая posthoc очередь (до2 примеров каждого запрошенного "
        "перехода, seed42). "
        "Полные вопросы/targets/evidence/rationale в diagnostics/review_sample.json; все "
        "расхождения — disagreements.csv. "
        "Причина расхождения не выводится из класса автоматически. Semantic correctness "
        "требует содержательного сопоставления target, условий вопроса и rationale.",
        "",
        "Для идентификаторов/CLI/YAML проверять точные строки и направление операции; для "
        "частичного ответа — наличие именно существенной части, "
        "а не общего фона; для полного — все существенные условия вопроса. Neighbor context "
        "разрешён для понимания, но evidence только target. "
        "Exact validator подтверждает происхождение цитаты, не семантическую правильность.",
        "",
        "Ранее item-0072 (human2/assistant proposal1) и item-1044 (пограничная0/1) отмечены "
        "как потенциально неоднозначные human judgments. "
        "Они не исправлены и не удалены из основного сравнения. Все252 human judgments "
        "остаются frozen reference. "
        "Повторная ручная разметка не требуется в этой итерации.",
        "",
        "Sensitivity исключает ранее документированную возможную экспозицию item-1927. "
        "Новая26B в основном: "
        f"Accuracy{pct(m['accuracy'])}, QWK{fmt(m['quadratic_weighted_kappa'])}; безitem-1927: "
        f"Accuracy{pct(sensitivity_new['accuracy'])}, "
        f"QWK{fmt(sensitivity_new['quadratic_weighted_kappa'])}. "
        "Это posthoc проверка чувствительности, не удостоверение независимости остальных labels.",
        "",
    ]
    for sample in selected:
        error += [
            f"## {sample['item_id']}: human{sample['human_grade']} /26B{sample['model_grade']}",
            "",
            sample["query"],
            "",
            "Evidence: " + sample["evidence"],
            "",
            "Rationale: " + sample["rationale"],
            "",
        ]
    review_path = root / "diagnostics/qualitative_review.json"
    if review_path.exists():
        review = read_json(review_path)
        error += [
            "## Содержательное диагностическое чтение",
            "",
            "Неслепая проверка AI-ассистентом, не независимая экспертная валидация "
            "и не adjudication. Предложения не заменяют human reference.",
            "",
            "| Item | Human /26B | Правдоподобный балл | Наблюдение |",
            "| --- | --- | --- | --- |",
        ]
        for row in review["rows"]:
            error.append(
                f"| {row['item_id']} | {row['human_grade']}/{row['model_grade']} "
                f"| {row['plausible_grades']} | {row['finding']} |"
            )
    write("ERROR_ANALYSIS", "Диагностика расхождений", "\n".join(error))
    recommendation = [
        f"**{decision}.**",
        "",
        "1. Согласованность26B с человеком приведена в основном отчёте и CI. Это reference "
        "agreement, не безошибочность human.",
        "2. Превосходство над E4B оценивается по paired common-cohort CI, а не разным "
        "overall выборкам.",
        "3. Сравнения с Qwen3.8 и consensus условны на их отборе; новые модели не генерировались.",
        "4. Грубые и соседние расхождения показаны в Gemma family и error diagnostics; знак "
        "эффекта зависит от метрики.",
        "5. ШкалыB/C объединяют классы; рост совпадений от потери информации не является "
        "улучшением исходного judge.",
        "6. Для четырехуровневого Graded Oracle исходнаяA сохраняет все grades. B можно "
        "обосновывать отдельной гипотезой, C — только как бинарную существенную релевантность.",
        "7. Замена трех judges одной26B возможна лишь как кандидат метода; текущая "
        "Calibration сама по себе не даёт разрешения Production.",
        "8. Фактические затраты и прогнозы разделены. Размер параметров/файла не использован "
        "как замер VRAM.",
        "9. Технические отказы/disputed — нижняя очередь review; нужна также случайная "
        "проверка принятых оценок.",
        "10. Подготовка независимого Audit возможна после явной фиксации метода/критериев и "
        "отдельного решения пользователя; здесь Audit не открыт.",
        "11. Неполный Top5pool ограничивает Recall/MRR; ошибки градуированной разметки и "
        "выбор шкалы могут менять Oracle winners/gap. Oracle сейчас не считался.",
        "12. Следующий шаг — принять решение о кандидате и шкале по сохраненным результатам, "
        "затем отдельный protocol freeze; при изменении модели/prompt сохранить новую версию.",
        "",
        caveat,
        "",
        "Все исходные stage3/stage3.1/v1 manifests, human SQLite/export и основной uv.lock "
        "сохранены. Новые данные только в stage32_gemma4_26b.",
    ]
    family_delta = a["cohorts"]["gemma_vs_26b"]["paired_difference_26b_minus_other"]
    family_ci = family_delta["intervals"]["accuracy"]["ci"]
    recommendation = [
        f"**{decision}.**",
        "",
        f"1. Согласованность26B: Accuracy{pct(m['accuracy'])}, Macro F1{fmt(m['macro_f1'])}, "
        f"QWK{fmt(m['quadratic_weighted_kappa'])} на{new['pairs']} валидных парах из252. "
        f"Бинарное совпадение{pct(m['binary_accuracy'])}, "
        f"severe{pct(m['severe_disagreement_original'])}.",
        f"2. На общих246 парах26B улучшает Accuracy относительно E4B на "
        f"{100 * family_delta['point_difference']['accuracy']:.2f}п.п.; "
        f"95%CI[{100 * family_ci[0]:.2f};{100 * family_ci[1]:.2f}]п.п. "
        "Улучшение QWK исходной шкалы не установлено, CI включает0. "
        "Macro F1 имеет положительную, но близкую к0 нижнюю границу нескорректированного CI.",
        "3. Относительно Qwen2.5 улучшение выражено. На условных общих155 с Qwen3.8 "
        "26B не превосходит его по Accuracy; QWK ниже, CI разности[-.183,-.007]. "
        "На147 общих с consensus превосходство по Accuracy/QWK не установлено; "
        "грубых расхождений больше. Эти выводы относятся только к их условным cohort.",
        "4. Грубые расхождения не уменьшились:24/248(9.7%). На общем cohort с E4B "
        "дельта+2.85п.п., CI[-1.94;7.54]п.п.; уменьшение не установлено. "
        "На общих cohort с арбитром/consensus увеличение severe имеет CI выше0, exploratory.",
        "5. Граница0/1 не решена:54 случая human1→model0. Случаев human1→model2 "
        "меньше, но встречаются переходы1→3 и2→0. Соседние и тяжелые переходы "
        "показаны на одинаковом cohort в Gemma family; одной Accuracy недостаточно.",
        "6. A сохраняется основной зарегистрированной шкалой. B — обоснованный кандидат "
        "сокращённой шкалы: сохраняет частичный/достаточный ответ, убирая границу0/1. "
        "Ее Accuracy77.8% не доказывает улучшения judge, поскольку информация теряется; "
        "Macro F1=.644 и QWK=.769. C дает83.5%, ниже ориентира90%; утверждать новую "
        "шкалу по одной Calibration преждевременно.",
        "7. Надежная замена трехмодельной системы не подтверждена. Одиночная26B "
        "технически покрывает98.4% и дешевле, но не проходит заданные quality ориентиры "
        "и имеет больше severe на сопоставимых cohort. Ни consensus, ни26B не являются "
        "экспертными qrels.",
        "8. Фактическое время26B16.64мин против E4B51.02мин и всей v1 consensus-системы106.37мин "
        "на252 исходных парах. Это разные runtime/hardware состояния; разницу нельзя "
        "приписывать размеру модели. C47.93мин относится только к159 условным вызовам.",
        "9. Техническая очередь —4/252(1.6%), disputed0. На1511 при переносе этой доли "
        "получится около24 технических случаев, но это не весь необходимый human review. "
        "Среди валидных оценок115/248 не совпадают с единственным human reference; "
        "это не удостоверенные115 ошибок, но основание для случайного аудита принятых оценок.",
        "10. Для научной приемки и открытия Audit оснований недостаточно. Допустимо "
        "подготовить будущий протокол после выбора кандидата/шкалы/критериев, "
        "но Audit этой итерацией не разрешён и не открыт.",
        "11. Ошибки0/1 и2/3 меняют graded gains и могут менять Oracle winners/gap. "
        "Неполный Top5pool ограничивает Recall/MRR. Human reference может ошибаться; "
        "никакой новый Oracle по этим оценкам не вычислялся.",
        "12. Рекомендуется отдельная версия prompt/rubric с уточнением границ0/1,1/2,2/3 "
        "и чтения явного ответа из YAML. Следующий smoke/Calibration — только по новому "
        "разрешению; использовать тот же frozen human v1 без повторной ручной разметки. "
        "Текущий prompt, human labels и результаты не исправлялись.",
        "",
        caveat,
    ]
    write("RECOMMENDATIONS", "Рекомендации и ответы исследователю", "\n".join(recommendation))
    write(
        "SUPERVISOR_SUMMARY",
        "Краткое заключение для руководителя",
        f"Gemma26B оценила все252 Calibration-пары; valid "
        f"coverage{pct(new['valid_coverage_of252'])}. "
        f"На валидных оценках Accuracy{pct(m['accuracy'])}, Macro F1{fmt(m['macro_f1'])}, "
        f"QWK{fmt(m['quadratic_weighted_kappa'])}, "
        f"binary accuracy{pct(m['binary_accuracy'])}, "
        f"severe{pct(m['severe_disagreement_original'])}. "
        f"Фактический wall{nt['actual_run_wall_seconds'] / 60:.2f}мин.\n\n{decision}. "
        "Переход к более грубой шкале изучен offline без повторной ручной разметки. "
        "Сравнения выполняются на одинаковых подмножествах с query-cluster bootstrap; выводы "
        "exploratory. "
        "Production, Audit и Graded Oracle не выполнялись.",
    )
    write(
        "TECHNICAL_CONCLUSION",
        "Развёрнутое техническое заключение для ВКР",
        main
        + "\n\n"
        + "\n\n".join(
            ["## Сравнение Gemma", "\n".join(family), "## Рекомендации", "\n".join(recommendation)]
        ),
    )
    atomic_json(
        root / "manifests/report_manifest.json",
        {
            "created_at": timestamp(),
            "reports_sha256": {p: file_hash(Path(p)) for p in names},
            "no_formal_pass": True,
            "audit_opened": False,
        },
    )
    return {"reports": len(names), "decision": decision}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    print(reports(p.parse_args().root))
