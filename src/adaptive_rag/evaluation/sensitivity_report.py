"""Russian reports and figures, exclusively from saved Stage 3.3 outputs."""

import itertools
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json, timestamp
from adaptive_rag.evaluation.sensitivity import ROOT, STRATEGIES, bootstrap, opt

NAMES = {
    "anchor": "Source Anchor",
    "human": "Человек",
    "gemma": "Gemma E4B",
    "gemma4_26b": "Gemma 26B",
    "qwen25": "Qwen2.5",
    "qwen3": "Qwen3.8 27B*",
    "consensus": "Consensus v1*",
}
SCALES = {"A": "Четырёхуровневая", "B": "Трёхуровневая", "C": "Бинарная"}
SNAME = {
    "bm25": "BM25",
    "dense": "Dense",
    "hybrid_rrf": "Hybrid RRF",
    "hybrid_rerank": "Hybrid Rerank",
}


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, (list, tuple)):
        return "[" + "; ".join(fmt(x) for x in v) + "]"
    return f"{v:.4f}" if isinstance(v, float) else str(v)


def table(headers, rows):
    return (
        "\n".join(
            [
                "| " + " | ".join(headers) + " |",
                "| " + " | ".join("---" for _ in headers) + " |",
                *["| " + " | ".join(fmt(x) for x in row) + " |" for row in rows],
            ]
        )
        + "\n"
    )


def write(name, text):
    (ROOT / name).write_text(text.strip() + "\n", encoding="utf-8")


def title(name):
    parts = name.split(":")
    return NAMES[parts[0]] + (
        " / " + SCALES[parts[1]] if len(parts) == 2 else " / исходная бинарная"
    )


def plots(data, scores):
    folder = ROOT / "figures"
    folder.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none"})
    manifest = []

    def save(fig, name):
        fig.tight_layout()
        for suffix in ("png", "svg"):
            path = folder / (name + "." + suffix)
            fig.savefig(path, dpi=300, bbox_inches="tight")
            manifest.append(
                {
                    "path": str(path),
                    "sha256": file_hash(path),
                    "dpi": 300 if suffix == "png" else None,
                }
            )
        plt.close(fig)

    names = ["anchor", "human:A", "gemma:A", "gemma4_26b:A", "qwen25:A", "qwen3:A"]
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, name in enumerate(names):
        r = data["sources"][name]
        lo, hi = r["ci"]["gap"]
        ax.errorbar(i, r["gap"], yerr=[[r["gap"] - lo], [hi - r["gap"]]], fmt="o", capsize=5)
    labels = [title(n).split(" / ")[0] + f"\nN={data['sources'][n]['queries']}" for n in names]
    ax.set_xticks(range(len(names)), labels)
    ax.set_ylabel("Oracle Gap, nDCG@5 (95% ДИ)")
    ax.set_title("Собственные допустимые выборки: различия включают эффект состава")
    ax.axhline(0, color="gray", linewidth=0.8)
    save(fig, "oracle_gap_by_source_ci")

    fig, ax = plt.subplots(figsize=(10, 5))
    labels, x = [], 0
    for scale in ("A", "B", "C"):
        c = data["comparisons"][f"human:{scale}__vs__gemma4_26b:{scale}"]
        for label, key, color in [
            ("Человек", "left", "#2563eb"),
            ("Gemma 26B", "right", "#d97706"),
        ]:
            r = c[key]
            lo, hi = r["ci"]["gap"]
            ax.errorbar(
                x,
                r["gap"],
                yerr=[[r["gap"] - lo], [hi - r["gap"]]],
                fmt="o",
                capsize=5,
                color=color,
            )
            labels.append(label + "\n" + SCALES[scale])
            x += 1
    ax.set_xticks(range(6), labels, rotation=15)
    ax.set_title("Общие 21 вопрос Human–Gemma 26B: шкалы и 95% ДИ")
    ax.set_ylabel("Oracle Gap, nDCG@5")
    ax.axhline(0, color="gray", linewidth=0.8)
    save(fig, "matched_gap_scales_ci")

    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(4)
    for i, name in enumerate(["human:A", "human:B", "human:C"]):
        ax.bar(
            x + (i - 1) * 0.24,
            [data["sources"][name]["strategy_means"][s] for s in STRATEGIES],
            width=0.24,
            label=SCALES[name[-1]],
        )
    ax.set_xticks(x, [SNAME[s] for s in STRATEGIES])
    ax.set_ylim(0, 1)
    ax.set_ylabel("Среднее nDCG@5")
    ax.set_title("Человеческая разметка: одинаковые 25 вопросов")
    ax.legend()
    save(fig, "four_strategies_human_scales")

    for model in ("gemma", "gemma4_26b"):
        comp = data["comparisons"][f"human:A__vs__{model}:A"]
        matrix = np.zeros((5, 5), dtype=int)
        for q in comp["membership"]:
            a, b = opt(scores["human:A"][q]), opt(scores[model + ":A"][q])
            i = STRATEGIES.index(a[0]) if len(a) == 1 else 4
            j = STRATEGIES.index(b[0]) if len(b) == 1 else 4
            matrix[i, j] += 1
        fig, ax = plt.subplots(figsize=(7, 6))
        ax.imshow(matrix, cmap="Blues")
        labels = [SNAME[s] for s in STRATEGIES] + ["Ничья"]
        ax.set_xticks(range(5), labels, rotation=35, ha="right")
        ax.set_yticks(range(5), labels)
        for i, j in itertools.product(range(5), repeat=2):
            ax.text(
                j,
                i,
                str(matrix[i, j]),
                ha="center",
                va="center",
                color="white" if matrix[i, j] > matrix.max() / 2 else "black",
            )
        ax.set_xlabel(NAMES[model] + ": единственный победитель или ничья")
        ax.set_ylabel("Человек: единственный победитель или ничья")
        ax.set_title(f"Изменение победителей, общие N={comp['queries']}; шкала A")
        save(fig, "winner_transitions_" + model)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, model in zip(axes, ("gemma", "gemma4_26b"), strict=True):
        r = data["human_evaluated_regret"][f"human:A__vs__{model}:A"]
        ax.hist(
            [x["regret"] for x in r["per_query"]],
            bins=np.linspace(0, 1, 11),
            color="#2563eb",
            edgecolor="white",
        )
        ax.set_title(NAMES[model] + f", N={r['queries']}")
        ax.set_xlabel("Regret выбора LLM по Human nDCG@5")
        ax.set_ylabel("Число вопросов")
    save(fig, "human_evaluated_regret_distribution")

    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(2)
    rs = [data["human_evaluated_regret"][f"human:A__vs__{m}:A"] for m in ("gemma", "gemma4_26b")]
    for i, (key, label) in enumerate(
        [
            ("human_oracle", "Human Oracle"),
            ("human_fixed", "Hybrid Rerank"),
            ("human_selected", "Выбор LLM, оценённый человеком"),
        ]
    ):
        ax.bar(x + (i - 1) * 0.24, [r[key] for r in rs], width=0.24, label=label)
    ax.set_xticks(x, ["Gemma E4B, общие N=23", "Gemma 26B, общие N=21"])
    ax.set_ylabel("Среднее nDCG@5 по человеческим меткам")
    ax.set_ylim(0, 1)
    ax.set_title("Выбор по LLM qrels — ретроспективный, не deployable router")
    ax.legend(fontsize=9, loc="lower right")
    save(fig, "human_oracle_vs_llm_selection")

    for scale in ("B", "C"):
        m = data["calibration_v2"][scale]["metrics"]
        matrix = np.array(m["confusion_matrix"])
        fig, ax = plt.subplots(figsize=(5, 4))
        ax.imshow(matrix, cmap="Blues")
        k = len(matrix)
        ax.set_xticks(range(k))
        ax.set_yticks(range(k))
        for i, j in itertools.product(range(k), repeat=2):
            ax.text(
                j,
                i,
                str(matrix[i, j]),
                ha="center",
                va="center",
                color="white" if matrix[i, j] > matrix.max() / 2 else "black",
            )
        ax.set_xlabel("Gemma 26B")
        ax.set_ylabel("Человек")
        ax.set_title(SCALES[scale] + ": 248 валидных пар")
        save(fig, "calibration_confusion_" + scale)
    atomic_json(ROOT / "figures_manifest.json", manifest)


def reports(data):
    sources, comparisons = data["sources"], data["comparisons"]
    caveat = (
        "Все результаты exploratory и pool-conditional. Один reviewer alex_1; Calibration "
        "не независимый holdout. CI: paired bootstrap query_id, 2000, seed=42, percentile "
        "95%, без коррекции множественности. Oracle — ретроспективная верхняя граница.\n"
    )
    names = [
        "anchor",
        "human:A",
        "human:B",
        "human:C",
        "gemma:A",
        "gemma:B",
        "gemma:C",
        "gemma4_26b:A",
        "gemma4_26b:B",
        "gemma4_26b:C",
        "qwen25:A",
        "qwen3:A",
    ]
    rows = [
        [
            title(n),
            sources[n]["queries"],
            sources[n]["oracle"],
            sources[n]["fixed"],
            sources[n]["gap"],
            sources[n]["ci"]["gap"],
            sources[n]["strict_oracle_wins"],
        ]
        for n in names
    ]
    aggregate = table(
        ["Источник / шкала", "N", "Oracle", "hybrid_rerank", "Gap", "95% ДИ Gap", "Strict wins"],
        rows,
    )
    compnames = [
        "anchor__vs__human:A",
        "human:A__vs__gemma:A",
        "human:A__vs__gemma4_26b:A",
        "human:B__vs__gemma4_26b:B",
        "human:C__vs__gemma4_26b:C",
        "human:A__vs__qwen25:A",
        "human:A__vs__qwen3:A",
    ]
    paired = table(
        ["Первый − второй", "N", "Gap первый", "Gap второй", "Δ Gap", "95% ДИ Δ"],
        [
            [
                n,
                comparisons[n]["queries"],
                comparisons[n]["left"]["gap"],
                comparisons[n]["right"]["gap"],
                comparisons[n]["gap_delta_left_minus_right"],
                comparisons[n]["gap_delta_ci"],
            ]
            for n in compnames
        ],
    )
    write(
        "ORACLE_SENSITIVITY_REPORT.md",
        f"""# Этап 3.3 — Oracle Sensitivity Analysis

На существующей человеческой разметке положительный Oracle Gap сохраняется:
Four-level **0.040046**, 95% CI **[0.007141; 0.081707]**, 25 вопросов.
Human Oracle=0.894400, исходный fixed hybrid_rerank=0.854354.
Источник и шкала меняют конкретные оптимальные стратегии даже при близком среднем Gap.

{caveat}

## Собственные полные positive-IDCG cohorts

{aggregate}
Составы различаются: это описание каждого источника, не чистая оценка его влияния.
Qwen2.5: 16 полных вопросов, 3 с IDCG=0, primary N=13.
Qwen3.8: N=3, отобранная арбитражная область — крайне малая селективная выборка.
Consensus: только 1 полный вопрос, агрегат/CI не рассчитываются.

## Попарно сопоставимые вопросы

Разность всегда первый источник минус второй. Human–Gemma26B Four-level:
на общих21 Human Gap=0.047674, LLM Gap=0.047331; Δ=0.000343,
CI включает ноль. Это не доказательство эквивалентности.

{paired}

Полный исторический Stage3 binary pilot N=200 имел Gap=0.072995;
его нельзя прямо противопоставлять Human N=25 как чистую смену qrels.
На тех же25 Source Anchor Gap=0.054763. Human−Anchor Δ=−0.014717,
95% CI [−0.069587; 0.033303]. Установленного различия величины Gap нет;
стабильность целей выбора стратегий существенно слабее.

## Выбор стратегии и дальнейший gate

Gemma26B A: exact agreement optimal sets=11/21, пересечение непусто=16/21,
у5 из16 вопросов с единственным победителем у обоих источников он меняется.
LLM-selected Human-evaluated regret=0.030878, 95% CI [0.006383; 0.064409].
Matched результаты и ties — HUMAN_EVALUATED_REGRET.md.

Человеческий сигнал headroom есть, автоматическое принятие четырёхуровневых
Production qrels остаётся HOLD. Обучение этапа4 не запускалось и не разрешено
этим экспериментом. Следующий отдельный шаг: согласовать протокол разработки
query-only baseline и чувствительности к слабым меткам. Качество такого метода
нельзя вывести из Oracle или consensus.

## Ограничения

Pool охватывает Top-5 четырёх стратегий плюс2 anchors вне Top-5, но не корпус gold.
Дополнительные фрагменты входят в pooled IDCG. IDCG зависит от пула; возможные
релевантные документы вне него неизвестны. Complete-case селекция может быть
связана с трудностью разметки. Нулевой IDCG не доказывает отсутствие ответа.
Отдельная sensitivity zero-IDCG=0 сохранена в metrics.json. Один reviewer,
шаблонные rationale, возможная экспозиция item-1927, неоднозначности без
adjudication, малая выборка и многочисленные posthoc сравнения ограничивают выводы.
Sensitivity без всего вопроса item-1927 сохранена отдельно.
Recall/MRR не вычислялись: Top-10 и corpus relevance неполны.

Нет новых LLM/API/retrieval, Audit/Production/Test, изменений labels или Stage3,
обучения/оценки маршрутизатора и измерений online latency.

## Воспроизведение

Из корня репозитория в существующей .venv-annotation:
""",
    )
    p = ROOT / "ORACLE_SENSITIVITY_REPORT.md"
    fence = chr(96) * 3
    with p.open("a", encoding="utf-8") as f:
        f.write(
            "\n" + fence + "bash\n"
            "PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.evaluation.sensitivity\n"
            "MPLCONFIGDIR=/tmp/adaptive-rag-matplotlib PYTHONPATH=src .venv-annotation/bin/python "
            "-m adaptive_rag.evaluation.sensitivity_report\n"
            "PYTHONPATH=src .venv-annotation/bin/python "
            "-m adaptive_rag.evaluation.sensitivity_verify\n"
            + fence
            + "\n\nПовторный scoring — только при совпадении frozen hashes. Для отдельного "
            "replay используйте новый ROOT. Manifest регистрирует код и inputs до scoring; "
            "bootstrap_replicates.json хранит повторы, CSV/JSON — memberships и query scores.\n"
        )

    p = ROOT / "ORACLE_SENSITIVITY_REPORT.md"
    with p.open("a", encoding="utf-8") as f:
        f.write("\n## Дополнительные sensitivity и query types\n\n")
        e = data["potential_exposure_query_excluded"]["human:A"]
        f.write(
            "Исключение всего вопроса с потенциально раскрытым item-1927: "
            f"N={e['queries']}, Gap={fmt(e['gap'])}, 95%CI={fmt(e['ci']['gap'])}. "
            "Исходная человеческая разметка не исправлялась.\n\n"
        )
        f.write(
            table(
                ["Тип запроса", "N", "Средний Gap", "Вклад в общий Gap"],
                [
                    [k, v["queries"], v["mean_gap"], v["overall_gap_contribution"]]
                    for k, v in sources["human:A"]["by_query_type"].items()
                ],
            )
        )
        f.write(
            "\nЭто пять запросов на тип, без заявлений о различии популяций. "
            "Oracle использует максимум четырёх оценок и по построению не хуже fixed; "
            "положительный bootstrap CI не доказывает реализуемость router gain.\n"
        )
    coverage_rows = []
    for source, c in data["coverage"].items():
        coverage_rows.append(
            [
                NAMES[source],
                c["valid_judgments"],
                c["missing_judgments"],
                len(c["complete_queries"]),
                *[c["top5"][s]["judged"] for s in STRATEGIES],
                *[len(c["scales"][s]["zero_idcg_queries"]) for s in ("A", "B", "C")],
                *[c["scales"][s]["eligible_query_count"] for s in ("A", "B", "C")],
            ]
        )
    write(
        "QRELS_COVERAGE_REPORT.md",
        """# Полнота qrels: только Calibration

252 уникальных пары,25 вопросов. Каждая стратегия имеет125 Top-5 позиций.
Missing — неизвестный judgment: технический отказ, not-evaluated арбитра либо
отсутствие provisional consensus; это не grade0.

"""
        + table(
            [
                "Источник",
                "Валидные",
                "Missing",
                "Полный pool N",
                "BM25 /125",
                "Dense /125",
                "RRF /125",
                "Rerank /125",
                "IDCG0 A",
                "IDCG0 B",
                "IDCG0 C",
                "Primary N A",
                "N B",
                "N C",
            ],
            coverage_rows,
        )
        + """
Top-5 union содержит250 пар; ещё2 пары — добавленные source anchors вне текущих
Top-5 (02591 и03213). Для pooled IDCG используется весь pool вопроса.
Source Anchor:25 вопросов по прежней бинарной конвенции; anchor=1, остальные
numerically0 только в историческом scoring, не252 verified judgments.
100 source-anchor matrix cells воспроизведены из rankings/qrels.

Human25; matched Human/E4B23; matched Human/26B21. Все попарные memberships
и insufficient_coverage есть в metrics.json/comparisons. Qwen3.8:3 полных запроса,
технический расчёт возможен, репрезентативности нет. Consensus1: агрегаты отсутствуют.
Минимум2 зафиксирован до scoring; <10 extremely_small_selective. Он не означает
научную достаточность. Нельзя оценивать частичный pool вопроса даже при полном
Top-5 одной стратегии. Positive-IDCG common cohort определяется отдельно по шкалам.

"""
        + table(
            ["Source A — matched Human", "Общие positive-IDCG queries"],
            [
                [m, comparisons[f"human:A__vs__{m}:A"]["queries"]]
                for m in ("gemma", "gemma4_26b", "qwen25", "qwen3", "consensus")
            ],
        ),
    )

    scale_rows = []
    for s in ("A", "B", "C"):
        r = data["calibration_v2"][s]
        m = r["metrics"]
        scale_rows.append(
            [
                SCALES[s],
                r["pairs"],
                r["valid_coverage_of252"],
                m["accuracy"],
                m["balanced_accuracy"],
                m["macro_f1"],
                m["macro_precision"],
                m["macro_recall"],
                m["cohens_kappa"],
                m["quadratic_weighted_kappa"],
            ]
        )
    text = """# Шкалы: Calibration v2 Gemma26B и Oracle

Преобразования: A=[0,1,2,3], B=[0,0,1,2], C=[0,0,1,1]; null сохраняется.
Agreement по парам и retrieval Oracle по запросам — разные задачи.
Ниже — сохранённые metrics.json и derived_scale_A/B/C.json; inference не было.
248 из252 валидны,4 технических отказа. Метрики — matched248, не полные252.

""" + table(
        [
            "Шкала",
            "Пары",
            "Coverage",
            "Accuracy",
            "Balanced Acc",
            "Macro F1",
            "Macro P",
            "Macro R",
            "Cohen κ",
            "Quadratic κ",
        ],
        scale_rows,
    )
    for s in ("A", "B", "C"):
        m = data["calibration_v2"][s]["metrics"]
        text += f"\n## {SCALES[s]}\n\nConfusion matrix: строки Human, столбцы Gemma26B.\n\n"
        text += table(
            ["Human / LLM"] + [str(x) for x in m["label_order"]],
            [[i, *r] for i, r in enumerate(m["confusion_matrix"])],
        )
        text += "\nHuman distribution: " + str(m["human_distribution"])
        text += "; Gemma26B: " + str(m["predicted_distribution"]) + ".\n\n"
        text += table(
            ["Класс", "Precision", "Recall", "F1", "Human support", "LLM support"],
            [
                [k, v["precision"], v["recall"], v["f1"], v["support"], v["predicted_support"]]
                for k, v in m["per_class"].items()
            ],
        )

    text += """
Бинарная шкала использует обычную Cohen κ; weighted ordinal κ не подменяет её.
Macro по всем объявленным классам, zero_division=0; Balanced Accuracy — по
присутствующим Human классам. Precision/Recall выше macro, per-class также указаны.
Source hashes в metrics.json и manifest. Схлопывание0/1 повышает agreement
механически и не доказывает улучшение модели. B сохраняет существенный/достаточный
ответ и меняет Human optimal sets реже Binary. Основной exploratory retrieval:
A плюс обязательные B/C sensitivity. B — кандидат упрощённого протокола,
а не автоматически утверждённая Production шкала.

"""
    text += table(
        ["Human шкалы (первый−второй)", "Δ Gap", "95% ДИ", "Exact sets", "Jaccard", "Смена sets"],
        [
            [
                n,
                comparisons[n]["gap_delta_left_minus_right"],
                comparisons[n]["gap_delta_ci"],
                comparisons[n]["optimal_set_exact_agreement"],
                comparisons[n]["mean_jaccard"],
                comparisons[n]["optimal_set_change_rate"],
            ]
            for n in ("human:A__vs__human:B", "human:A__vs__human:C", "human:B__vs__human:C")
        ],
    )
    write("SCALE_COMPARISON.md", text)

    text = (
        "# Стабильность стратегий\n\n"
        + caveat
        + "\nTies не заменяются объективными победами tie choice.\n\n"
    )
    text += table(
        [
            "Сравнение",
            "N",
            "Exact sets",
            "Непустое пересечение",
            "Mean Jaccard",
            "Смена unique / оба unique",
            "Смена sets",
        ],
        [
            [
                n,
                c["queries"],
                c["optimal_set_exact_agreement"],
                c["optimal_sets_overlap_rate"],
                c["mean_jaccard"],
                f"{c['unique_changed']}/{c['unique_both']}",
                c["optimal_set_change_rate"],
            ]
            for n, c in comparisons.items()
            if "human:" in n and c["queries"] >= 2
        ],
    )
    for n in names:
        r = sources[n]
        text += f"\n## {title(n)}, N={r['queries']}\n\n"
        text += table(
            [
                "Стратегия",
                "Mean nDCG@5",
                "Unique wins",
                "Inclusive optima",
                "Tied optima",
                "Strict > rerank",
                "Mean regret",
            ],
            [
                [
                    SNAME[s],
                    r["strategy_means"][s],
                    r["unique_wins"][s],
                    r["inclusive_optimal_wins"][s],
                    r["ties_by_strategy"][s],
                    r["strict_wins_vs_baseline"][s],
                    r["mean_regret"][s],
                ]
                for s in STRATEGIES
            ],
        )
        text += "\nTie-size distribution: " + str(r["tie_size_distribution"])
        text += ". Retrospective best fixed: " + str(r["retrospective_best_fixed"])
        text += "; Gap к нему=" + fmt(r["gap_to_retrospective_best_fixed"]) + ".\n"
    text += """
Mean ranks четырёх стратегий по каждой matched паре и полный optimal-set transition
matrix — metrics.json/comparisons. Heatmap выделяет ничью отдельным состоянием.
Смена deterministic choice сохранена только как техническая характеристика.
Retrospective best fixed не является независимо выбранным graded baseline.
"""
    write("STRATEGY_STABILITY.md", text)

    rows, supplement = [], {}
    for n, r in data["human_evaluated_regret"].items():
        if r["queries"] < 2:
            continue
        diff = [x["human_selected"] - x["human_fixed"] for x in r["per_query"]]
        ci, _ = bootstrap(diff)
        supplement[n] = {"selected_minus_fixed": float(np.mean(diff)), "ci": ci[0]}
        rows.append(
            [
                n,
                r["queries"],
                r["human_oracle"],
                r["human_fixed"],
                r["human_selected"],
                r["regret"],
                r["ci"]["regret"],
                float(np.mean(diff)),
                ci[0],
                r["tie_queries"],
            ]
        )
    write(
        "HUMAN_EVALUATED_REGRET.md",
        """# Выбор по LLM qrels, оценка по Human

Один полный positive-IDCG common cohort/scale у Human и LLM.
Выбор ретроспективный по LLM qrels всех четырёх стратегий — НЕ deployable router,
не проверка query-only обобщения. Все scores здесь по Human qrels;
LLM Oracle score с Human score не смешивается. Δ=Human selected−Human fixed.

"""
        + table(
            [
                "Сравнение",
                "N",
                "Human Oracle",
                "Human fixed",
                "Human selected",
                "Regret",
                "95% ДИ regret",
                "Δ к fixed",
                "95% ДИ Δ",
                "LLM ties N",
            ],
            rows,
        )
        + """
Tie order bm25,dense,hybrid_rrf,hybrid_rerank зафиксирован до scoring.
metrics.json хранит per-query choices, минимум/максимум Human score в LLM optimal
set, равномерное ожидание и все24 фиксированных порядка tie resolution.
Human tie-best — недоступная в реальной работе подсказка, не самостоятельный метод.

Gemma26B A selected0.879778 против fixed0.862982 на общих21,
но regret к Human Oracle0.030878. CI Δ к fixed нужен отдельно;
близость source-specific Gap не доказывает полезность LLM targets.
E4B A selected0.811641 ниже fixed0.845164 на общих23.
Эти два mean нельзя прямо сравнивать: cohorts различны.

"""
        + table(
            [
                "Модель (Human A)",
                "Tie-worst score",
                "Tie-uniform",
                "Tie-best score",
                "Min / max regret 24 порядков",
            ],
            [
                [
                    n,
                    r["human_tie_worst"],
                    r["human_tie_uniform"],
                    r["human_tie_best"],
                    [
                        min(v["regret"] for v in r["all_24_tie_orders"]),
                        max(v["regret"] for v in r["all_24_tie_orders"]),
                    ],
                ]
                for n, r in data["human_evaluated_regret"].items()
                if n.startswith("human:A") and r["queries"] >= 2
            ],
        ),
    )
    atomic_json(ROOT / "selected_vs_fixed_supplement.json", supplement)

    write(
        "RECOMMENDATIONS.md",
        """# Выводы и рекомендации

1. **Human headroom сохраняется:** Gap A=0.040046, 95%CI[0.007141;0.081707], N=25.
   Он положителен во всех трёх Human шкалах; это малый exploratory pool, не общий gate.
2. **Источник влияет:** matched Human–26B A ΔGap=0.000343, CI включает0;
   Anchor−Human Δ=0.014717, CI включает0. Это не эквивалентность.
   Qwen2.5 имеет больший Gap на селективных13 вопросах; сравнивать только matched.
3. **Выбор стратегий чувствителен:** Human/26B A exact optimal sets11/21,
   unique winner меняется5/16. Human-evaluated regret положителен; один aggregate
   Gap скрывает ошибки routing targets. Практическая существенность для будущего
   router не установлена; здесь измерен эффект на nDCG и CI.
4. **Anchors можно исследовать как слабые targets контролируемого baseline**, не expert qrels
   и не основание confirmatory тезиса. Возможны пропущенные/ложные позитивы и
   неустойчивые tie labels. Обучение пока не разрешено.
5. **LLM qrels допустимы для маркированных вспомогательных offline sensitivity/
   ablation**, с полным покрытием, неизменными originals и Human reference.
   Автоматическое принятие четырёхуровневых Production qrels остаётся HOLD.
6. **A сохраняет богатую информацию; B — кандидат упрощения**: Human A/B sets
   совпадают23/25, A/C18/25. B accuracy26B0.7782, MacroF10.6440, QWK0.7687.
   Binary accuracy0.8347 не достигает прежнего ориентира0.90. Рост agreement
   не достаточен для выбора шкалы; Production scale не утверждена.
7. **Не переходить автоматически к обучению на anchors.** Целесообразно отдельно
   согласовать этап4 как exploratory query-only baseline: слабые targets,
   sensitivity к Human/LLM меткам и обязательная независимая validation.
   Calibration не использовать одновременно как tuning и holdout.
   Test остаётся закрытым. Эта итерация этап4 не выполняет и не разрешает.
8. **Минимизировать ручной труд:** сохранить252 завершённых judgments, не размечать
   заново. В будущем после отдельного решения — адресное adjudication лишь
   неоднозначностей, случайная проверка согласованных автоматических случаев,
   независимый ещё не открытый audit по фиксированным критериям.
   Это будущая рекомендация, не авторизация новых проверок.

Необходимость новых моделей не установлена. Никаких новых inference/retrieval,
массовой Production или расширения разметки на этой итерации не требуется.
""",
    )


def main():
    data = read_json(ROOT / "metrics.json")
    scores = read_json(ROOT / "derived_query_scores.json")
    reports(data)
    plots(data, scores)
    atomic_json(
        ROOT / "report_manifest.json",
        {
            "created_at": timestamp(),
            "code_sha256": file_hash(Path(__file__)),
            "metrics_sha256": file_hash(ROOT / "metrics.json"),
            "artifacts": {str(p): file_hash(p) for p in ROOT.glob("*.md")},
        },
    )
    print("Reports complete; nine figures in PNG300dpi and SVG")


if __name__ == "__main__":
    main()
