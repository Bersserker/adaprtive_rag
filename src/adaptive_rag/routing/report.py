"""Exploratory Stage4.1 reports and Russian PNG300dpi/SVG, from saved results only."""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adaptive_rag.annotation32.lan import atomic_json
from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.data import ROOT, STRATEGIES

BASELINE = "B3_fixed_hybrid_rerank"
ABLATIONS = {
    "A1 технические": "B8_technical_lr",
    "A2 TF-IDF": "B7_tfidf_lr",
    "A3 BGE": "B9_embedding_lr",
    "A4 TF-IDF + технические": "A4_tfidf_technical_lr",
    "A5 BGE + технические": "A5_embedding_technical_lr",
    "A6 все признаки": "B10_combined_lr",
}


def f(value):
    if value is None:
        return "undefined"
    if isinstance(value, float):
        return f"{value:.5f}"
    if isinstance(value, (list, tuple)):
        return "[" + "; ".join(f(v) for v in value) + "]"
    return str(value)


def table(headers, rows):
    return (
        "\n".join(
            [
                "| " + " | ".join(headers) + " |",
                "| " + " | ".join("---" for _ in headers) + " |",
                *["| " + " | ".join(f(v) for v in r) + " |" for r in rows],
            ]
        )
        + "\n"
    )


def write(name, text):
    (ROOT / "reports" / name).write_text(text.strip() + "\n", encoding="utf-8")


def label(name):
    if "_epsilon_" in name:
        base, eps = name.split("_epsilon_")
        return ("Ridge" if base == "ridge_all" else "Бустинг качества") + " ε=" + eps
    return {
        "B0_fixed_bm25": "Фиксированный BM25",
        "B1_fixed_dense": "Фиксированный Dense",
        "B2_fixed_hybrid_rrf": "Фиксированный Hybrid RRF",
        BASELINE: "Фиксированный Hybrid Rerank",
        "B5_rule": "Правила",
        "B6_majority": "Частая стратегия обучения",
        "B7_tfidf_lr": "TF-IDF + LR",
        "B8_technical_lr": "Технические + LR",
        "B9_embedding_lr": "BGE + LR",
        "B10_combined_lr": "Все признаки + LR",
        "B11_hist_gradient_boost": "Технические + бустинг",
        "ridge_all": "Ridge: прогноз качества",
        "gradient_boost_quality": "Бустинг: прогноз качества",
        "A4_tfidf_technical_lr": "TF-IDF + технические + LR",
        "A5_embedding_technical_lr": "BGE + технические + LR",
    }.get(name, name.replace("B4_random_seed", "Случайный, seed "))


def pareto(policies):
    return [
        name
        for name, a in policies.items()
        if not any(
            b["ndcg_at_5"] >= a["ndcg_at_5"] - 1e-12
            and b["estimated_cost_ms"] <= a["estimated_cost_ms"]
            and (
                b["ndcg_at_5"] > a["ndcg_at_5"] + 1e-12
                or b["estimated_cost_ms"] < a["estimated_cost_ms"]
            )
            for other, b in policies.items()
            if other != name
        )
    ]


def duplicate_target_diagnostic(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["query_text"], []).append(row)
    repeated = [g for g in groups.values() if len(g) > 1]
    unreachable_sum = 0.0
    empty_intersection = 0
    for group in repeated:
        sets = [set(r["optimal_strategy_set"].split("|")) for r in group]
        empty_intersection += int(not set.intersection(*sets))
        oracle = sum(float(r["oracle_score"]) for r in group)
        single_strategy = max(sum(float(r[s + "_ndcg5"]) for r in group) for s in STRATEGIES)
        unreachable_sum += oracle - single_strategy
    return {
        "queries": len(rows),
        "exact_text_duplicate_groups": len(repeated),
        "queries_in_duplicate_groups": sum(len(g) for g in repeated),
        "groups_with_no_common_optimum": empty_intersection,
        "minimum_mean_regret_due_identical_inputs": unreachable_sum / len(rows) if rows else None,
        "interpretation": "Descriptive weak-label ambiguity; primary Oracle unchanged",
    }


def figures(result):
    policies = result["policies"]
    folder = ROOT / "figures"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none"})
    saved = []

    def save(fig, name):
        fig.tight_layout()
        for suffix in ("png", "svg"):
            path = folder / (name + "." + suffix)
            fig.savefig(path, dpi=300, bbox_inches="tight")
            saved.append(
                {
                    "path": str(path),
                    "sha256": file_hash(path),
                    "dpi": 300 if suffix == "png" else None,
                }
            )
        plt.close(fig)

    names = list(policies)
    for field, name, xlabel in [
        ("ndcg_at_5", "ndcg_all", "Среднее nDCG@5 по слабым Source Anchor меткам"),
        ("mean_regret", "regret_all", "Средняя потеря относительно Oracle"),
    ]:
        fig, ax = plt.subplots(figsize=(11, 12))
        ax.barh(range(len(names)), [policies[n][field] for n in names], color="#2563eb")
        ax.set_yticks(range(len(names)), [label(n) for n in names])
        ax.invert_yaxis()
        ax.set_xlabel(xlabel)
        if field == "ndcg_at_5":
            ax.axvline(policies[BASELINE][field], color="#dc2626", label="hybrid_rerank")
            ax.axvline(
                policies[BASELINE]["oracle"],
                color="#64748b",
                linestyle="--",
                label="Oracle: ретроспективная граница",
            )
            ax.legend()
        ax.set_title("Валидация: одинаковые вопросы, оценка по слабым меткам")
        save(fig, name)

    fig, ax = plt.subplots(figsize=(11, 12))
    left = np.zeros(len(names))
    for strategy in STRATEGIES:
        rates = np.array(
            [policies[n]["strategy_distribution"][strategy] / policies[n]["queries"] for n in names]
        )
        ax.barh(range(len(names)), rates, left=left, label=strategy)
        left += rates
    ax.set_yticks(range(len(names)), [label(n) for n in names])
    ax.invert_yaxis()
    ax.set_xlabel("Доля выбранных стратегий")
    ax.set_xlim(0, 1)
    ax.legend(loc="lower center", ncols=4, bbox_to_anchor=(0.5, 1.01))
    ax.set_title("Использование стратегий поиска")
    save(fig, "strategy_distribution")

    front = pareto(policies)
    fig, ax = plt.subplots(figsize=(11, 6))
    for name in names:
        p = policies[name]
        ax.scatter(
            p["estimated_cost_ms"], p["ndcg_at_5"], color="#dc2626" if name in front else "#64748b"
        )
        if name in front or name in (BASELINE, "ridge_all"):
            short = {
                BASELINE: "Hybrid Rerank",
                "ridge_all": "Ridge",
                "B8_technical_lr": "Технические + LR",
                "A5_embedding_technical_lr": "BGE + технические + LR",
            }.get(name, label(name))
            offsets = {
                BASELINE: (-5, -17),
                "ridge_all": (8, 0),
                "B8_technical_lr": (-5, -20),
                "A5_embedding_technical_lr": (0, 9),
                "ridge_all_epsilon_0.02": (0, 12),
                "ridge_all_epsilon_0.03": (0, -22),
                "ridge_all_epsilon_0.05": (-8, -20),
            }
            ax.annotate(
                short,
                (p["estimated_cost_ms"], p["ndcg_at_5"]),
                xytext=offsets.get(name, (3, 5)),
                textcoords="offset points",
                fontsize=8,
                ha="right" if name == BASELINE else "left",
            )
    ax.margins(x=0.08, y=0.13)
    front = sorted(front, key=lambda n: policies[n]["estimated_cost_ms"])
    ax.plot(
        [policies[n]["estimated_cost_ms"] for n in front],
        [policies[n]["ndcg_at_5"] for n in front],
        color="#dc2626",
        linestyle="--",
    )
    ax.set_xlabel("Прогноз стоимости, мс (не сквозная online задержка)")
    ax.set_ylabel("Среднее nDCG@5 по слабым меткам")
    ax.set_title("Фронт Парето качества и стоимости: описательная валидация")
    save(fig, "quality_cost_pareto")

    for field, stem, ylabel in [
        ("ndcg_at_5", "epsilon_quality", "Среднее nDCG@5 по слабым меткам"),
        ("reranker_rate", "epsilon_reranker", "Доля вызовов reranker"),
    ]:
        fig, ax = plt.subplots(figsize=(8, 5))
        for model in ("ridge_all", "gradient_boost_quality"):
            eps = [0, 0.01, 0.02, 0.03, 0.05, 0.1]
            ax.plot(
                eps,
                [policies[model + f"_epsilon_{e:.2f}"][field] for e in eps],
                marker="o",
                label=label(model),
            )
        ax.axhline(policies[BASELINE][field], color="gray", linestyle="--", label="hybrid_rerank")
        ax.set_xlabel("Допуск ε по прогнозируемому качеству")
        ax.set_ylabel(ylabel)
        ax.set_title("Наблюдаемое качество может отличаться от допуска по прогнозу")
        ax.legend()
        save(fig, stem)

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(
        list(ABLATIONS), [policies[n]["ndcg_at_5"] for n in ABLATIONS.values()], color="#2563eb"
    )
    ax.axvline(policies[BASELINE]["ndcg_at_5"], color="#dc2626", label="hybrid_rerank")
    ax.set_xlabel("Среднее nDCG@5 по слабым меткам")
    ax.set_title("Группы признаков: одинаковые разбиения и цели обучения")
    ax.legend()
    save(fig, "feature_ablation")

    names = [n for n in policies if n + "__vs__" + BASELINE in result["comparisons"]]
    fig, ax = plt.subplots(figsize=(10, 10))
    for i, n in enumerate(names):
        r = result["comparisons"][n + "__vs__" + BASELINE]
        lo, hi = r["ci"]
        ax.errorbar(
            r["delta_ndcg5"],
            i,
            xerr=[[r["delta_ndcg5"] - lo], [hi - r["delta_ndcg5"]]],
            fmt="o",
            capsize=3,
        )
    ax.set_yticks(range(len(names)), [label(n) for n in names])
    ax.invert_yaxis()
    ax.axvline(0, color="gray")
    ax.set_xlabel("Δ nDCG@5 к hybrid_rerank, pointwise 95% ДИ")
    ax.set_title("Парный bootstrap по группам страниц; поправка Холма отдельно")
    save(fig, "delta_confidence_intervals")
    atomic_json(ROOT / "manifests/figures.json", saved)


def reports(result):
    p = result["policies"]
    audit = read_json(ROOT / "datasets/audit.json")
    targets = {
        s: read_json(ROOT / ("metrics/targets_" + s + ".json")) for s in ("train", "validation")
    }
    costs = result["costs"]
    baseline = p[BASELINE]
    best = max(p, key=lambda n: p[n]["ndcg_at_5"])
    adaptive = [n for n in p if not n.startswith(("B0_", "B1_", "B2_", "B3_", "B4_"))]
    best_adaptive = max(adaptive, key=lambda n: p[n]["ndcg_at_5"])
    main = p["ridge_all"]
    main_stats = result["comparisons"]["ridge_all__vs__" + BASELINE]
    limitation = """
Все результаты exploratory. Source Anchor — weak binary labels, не verified corpus
relevance; Recall/MRR относятся только к anchor positives. Validation уже использована
Stage3 для fixed selection и теперь для сравнения моделей: это не independent test.
Calibration/Audit groups исключены. Ни human/LLM graded judgments, ни Test не используются.
Oracle — недостижимая ретроспективная верхняя граница. Точность выбора класса вторична.
Estimated cost не является measured online latency; non-inferiority не доказана.
"""
    rows = [
        [
            label(n),
            r["ndcg_at_5"],
            r["mean_regret"],
            r["recovered_gap"],
            r["tie_aware_accuracy_nonzero"],
            r["unique_accuracy"],
            r["reranker_rate"],
            r["embedding_usage_rate"],
            r["estimated_cost_ms"],
        ]
        for n, r in p.items()
    ]
    main_table = table(
        [
            "Политика",
            "nDCG5",
            "Regret",
            "RecoveredGap",
            "Tie-aware nonzero",
            "Unique acc",
            "Reranker",
            "Embedding",
            "Estimated ms",
        ],
        rows,
    )
    write(
        "ROUTER_BASELINES_REPORT.md",
        "# Query-only Router Baselines\n\n"
        + limitation
        + "\n"
        + main_table
        + "\nB11 — sklearn HistGradientBoostingClassifier, разрешённый аналог CatBoost. "
        "Random пять фиксированных seeds; правило зафиксировано до обучения, majority fit только Train "
        "nonzero с registered tie order. Полные Recall1/5/10, MRR10, by-type routes и CPU "
        "inference в metrics.json и router_comparison.csv.\n",
    )
    training = "# Обучающая матрица и разбиение\n\n"
    training += table(
        ["Показатель", "Значение"],
        [
            [k, audit[k]]
            for k in (
                "original",
                "train",
                "validation",
                "excluded",
                "original_source_group_overlap",
                "final_source_overlap",
                "final_component_overlap",
                "final_exact_query_overlap",
                "lexical_duplicate_links",
            )
        ],
    )
    training += "\n" + audit["paraphrase_limitation"] + "\n\n"
    for phase, t in targets.items():
        training += f"## {phase}\n\n" + table(
            ["Queries", "All-zero", "Unique nonzero", "Tied nonzero", "Cheaper >= rerank"],
            [
                [
                    t["queries"],
                    t["all_zero"],
                    t["unique_optima"],
                    t["tied_nonzero"],
                    t["cheaper_not_worse_than_rerank"],
                ]
            ],
        )
        training += table(
            ["Стратегия", "Unique", "Inclusive nonzero optima", "Mean regret"],
            [
                [s, t["unique_winners"][s], t["inclusive_optima_nonzero"][s], t["mean_regret"][s]]
                for s in STRATEGIES
            ],
        )
        training += (
            "\nTie-choice training labels (не объективное распределение побед): "
            + str(t["tie_choice_targets_nonzero"])
            + ".\n\n"
        )
    training += """
Все score/ranking references сохранены в datasets/training_matrix.csv и
datasets/retrieval_records. Полный optimal set tolerance1e-12 сохраняется.
All-zero не формируют classifier preference; quality regression имеет действительные
нулевые score vectors. В retrieval mean они остаются, tie-aware accuracy их исключает.
71 lexical links — не71 независимая paraphrase family; components — connected groups.
Закрытый Audit не анализируется по тексту; исключение только coordinator metadata.
Исходные memberships и excluded reasons сохранены без исправления оригиналов.
"""
    write("TRAINING_MATRIX_REPORT.md", training)

    features = read_json(ROOT / "features/manifest.json")
    importance = read_json(ROOT / "features/coefficients_top.json")
    feature_text = "# Признаки и provenance\n\n" + table(
        ["Feature group", "Размерность"], features["dimensions"].items()
    )
    feature_text += """
Строковые тексты — единственный вход query features. Длина, символы, words,
числа/uppercase/пунктуация, реальный BGE token count, technical regex и question words.
Word TF-IDF(1,2), char(3,5), max8000 каждый, min_df2, sublinear_tf.
Весь fit vocabulary и StandardScaler — только Train, в том числе unsupervised
словарь всех Train queries; classifiers сами fit только nonzero rows.
Semantic — frozen BGE-M3 normalized CLS1024, no fine-tuning. Query embeddings
offline кешированы; цена их получения не исчезает из cost model.

Нет query_id/source_group/type/source page/chunk/reference answer, scores,
rankings или judgments в feature API. Query type используется только для отчётов.
source_component служит только split audit. FeatureBank не получает metadata rows.

Полные LR coefficients/classes/names в features/*_coefficients.npz; top30
mean absolute coefficients в coefficients_top.json. BGE coordinate index —
латентная ось, не семантическая интерпретация. Coefficients разных feature scaling
не следует сравнивать как причинное влияние. TF-IDF vocabulary Train-only.
"""
    for name in ("B8_technical_lr", "B7_tfidf_lr"):
        feature_text += (
            "\n## "
            + label(name)
            + "\n\n"
            + table(
                ["Признак", "Средний модуль коэффициента"],
                [[r["feature"], r["mean_abs_coefficient"]] for r in importance[name][:15]],
            )
        )
    permutation = read_json(ROOT / "features/boosting_permutation_train.json")
    feature_text += "\n## Boosting: Train permutation diagnostic\n\n"
    feature_text += table(
        ["Признак", "Среднее снижение accuracy", "Std"],
        [
            [v["feature"], v["mean"], v["std"]]
            for v in sorted(permutation["features"], key=lambda x: x["mean"], reverse=True)[:15]
        ],
    )
    feature_text += (
        "\n100 Train observations, seed42, repeats3; in-sample diagnostic, "
        "не independent importance и не причинное влияние.\n"
    )
    write("FEATURE_ENGINEERING_REPORT.md", feature_text)
    expected_names = [
        "ridge_all",
        "gradient_boost_quality",
        "B10_combined_lr",
        "B11_hist_gradient_boost",
    ]
    write(
        "EXPECTED_QUALITY_REPORT.md",
        "# Expected Quality Router\n\n"
        + limitation
        + """
Ridge(all) — заранее выбранный primary experimental method, alpha10/lsqr;
HistGradientBoosting quality —4 независимых technical regressors,100 iterations,
15 leaves, lr0.1,l2=1. Прогнозы clip[0,1], выбор argmax в fixed strategy order.
All-zero Train rows включены как реальные нулевые quality targets. Никакого
retrieval probe или score/label при inference. Ridge multioutput имеет отдельные
коэффициенты для каждой из4 стратегий. Вектор targets — actual weak nDCG@5.

"""
        + table(
            ["Метод", "nDCG5", "Regret", "RecoveredGap", "Δ к rerank", "95% ДИ", "Holm p"],
            [
                [
                    label(n),
                    p[n]["ndcg_at_5"],
                    p[n]["mean_regret"],
                    p[n]["recovered_gap"],
                    result["comparisons"][n + "__vs__" + BASELINE]["delta_ndcg5"],
                    result["comparisons"][n + "__vs__" + BASELINE]["ci"],
                    result["comparisons"][n + "__vs__" + BASELINE]["holm_adjusted_p"],
                ]
                for n in expected_names
            ],
        )
        + "\nПредпочтение классификации или регрессии определяется retrieval quality, не label accuracy. "
        "Validation selection остаётся exploratory; лучший posthoc не заменяет primary Ridge.\n",
    )
    cost_rows = [
        [
            label(n),
            r["ndcg_at_5"],
            r["estimated_cost_ms"],
            1 - r["estimated_cost_ms"] / baseline["estimated_cost_ms"],
            r["reranker_rate"],
            r["embedding_usage_rate"],
            r["router_feature_inference_mean_ms"],
        ]
        for n, r in p.items()
        if "_epsilon_" in n or n in (BASELINE, "ridge_all", "gradient_boost_quality")
    ]
    write(
        "COST_AWARE_REPORT.md",
        "# Cost-aware epsilon policy\n\n"
        + limitation
        + """
S_epsilon={s:Qhat(s)>=maxQhat−epsilon}; среди них минимум fixed Train mean cost,
tie по strategy order. Epsilon [0,.01,.02,.03,.05,.10] зарегистрирована до fit.
Candidate cost для semantic Ridge включает дополнительную BGE цену для BM25;
для neural pipelines она уже включена и используется один раз. CPU feature cost
одинакова для кандидатов одного router, поэтому не меняет argmin, но включена в итог.
Ни future per-query latency, ни истинные validation scores не используются при выборе.
Tolerance относится к ПРОГНОЗУ качества; фактическая потеря может превышать epsilon.

"""
        + table(["Стратегия", "Train fixed cost ms"], costs["strategies_ms"].items())
        + f"\nИсточник стоимости: {costs['training_cost_queries']} прежних TRAIN observations. "
        f"BGE feature mean={f(costs['embedding_mean_ms'])} ms по текущим Train query encodes.\n\n"
        + table(
            [
                "Политика",
                "nDCG5",
                "Estimated ms",
                "Доля экономии",
                "Reranker",
                "Embedding",
                "CPU feature+predict ms",
            ],
            cost_rows,
        )
        + """
Когда BGE нужен для features, его цена начисляется даже при выборе BM25. Если
выбрана neural strategy, embedding переиспользуется ровно один раз; extra embedding
не прибавляется поверх already inclusive Stage3 retrieval cost. Приложен online
adapter RoutedRetriever с unit test encode-once; реальный online benchmark НЕ проводился.
CPU feature+predict измерен single-query после warmup; это часть работы, не E2E latency.
Historical fixed costs и текущие CPU времена приблизительны; hardware load, cache,
порядок вызовов, initialization и p95 полного пути этим расчётом не оцениваются.
Нельзя утверждать measured online speedup, non-inferiority или соблюдение p95 gate.

Pareto frontier (descriptive, без confidence dominance): """
        + str([label(n) for n in pareto(p)])
        + ".\n",
    )
    write(
        "ABLATION_REPORT.md",
        "# Ablation шести feature groups\n\n"
        + limitation
        + table(
            ["Ablation", "nDCG5", "Regret", "Tie-aware", "Feature+inference ms", "Embedding usage"],
            [
                [
                    a,
                    p[n]["ndcg_at_5"],
                    p[n]["mean_regret"],
                    p[n]["tie_aware_accuracy_nonzero"],
                    p[n]["router_feature_inference_mean_ms"],
                    p[n]["embedding_usage_rate"],
                ]
                for a, n in ABLATIONS.items()
            ],
        )
        + """
Одинаковые split, targets, LR C1/balanced/seed42; differ feature groups only.
A1/B8, A2/B7, A3/B9, A6/B10 — одни и те же fits, не независимые повторные опыты.
Лучший observed feature group не доказывает популяционную полезность признаков;
feature scales и размерности различаются. Нет validation hyperparameter search.
""",
    )
    stats_rows = [
        [
            key,
            r["delta_ndcg5"],
            r["ci"],
            r["win_rate"],
            r["loss_rate"],
            r["tie_rate"],
            r["absolute_regret"],
            r["holm_adjusted_p"],
        ]
        for key, r in result["comparisons"].items()
    ]
    write(
        "STATISTICAL_ANALYSIS.md",
        "# Статистическое сопоставление\n\n"
        + limitation
        + """
Paired bootstrap2000,seed42,source_group; перенос всех queries группы с кратностью,
mean по query, не unweighted mean групповых средних. CI percentile95% pointwise.
Group sign-flip p10000 + Holm по всей семье adaptive/comparator comparisons.
CI условны на обученных моделях: здесь не выполняются refit внутри bootstrap,
пересэмплирование weak judgments или повторный подбор split. Вариативность обучения
этими интервалами не охватывается; Random seeds анализируются отдельно.
Этот p-test требует симметрии нулевого распределения; всё exploratory. Отдельные
выигрыши, CI без коррекции и выбор лучшей Validation модели не подтверждают ВКР.
Validation содержит несколько queries одной страницы; resampling отдельных query
как независимых не используется. Найденные lexical components между разными
validation source groups и невыявленные парафразы могут добавлять зависимость.

"""
        + table(
            [
                "Policy vs comparator",
                "Δ nDCG5",
                "95% ДИ",
                "Wins",
                "Losses",
                "Ties",
                "Regret",
                "Holm p",
            ],
            stats_rows,
        ),
    )
    with (ROOT / "per_query_predictions.csv").open(newline="", encoding="utf-8") as stream:
        prediction_rows = list(csv.DictReader(stream))
    with (ROOT / "datasets/training_matrix.csv").open(newline="", encoding="utf-8") as stream:
        training_matrix = list(csv.DictReader(stream))
    duplicate_diagnostics = {
        phase: duplicate_target_diagnostic([r for r in training_matrix if r["split"] == phase])
        for phase in ("train", "validation")
    }
    atomic_json(ROOT / "metrics/duplicate_target_diagnostic.json", duplicate_diagnostics)
    losses = sorted(
        [r for r in prediction_rows if r["policy"] == "ridge_all"],
        key=lambda r: float(r["regret"]),
        reverse=True,
    )[:20]
    write(
        "ERROR_ANALYSIS.md",
        "# Ошибки primary Ridge policy по weak metric\n\n"
        + limitation
        + table(
            ["Query ID (только отчёт)", "Тип", "Выбранная стратегия", "nDCG5", "Oracle", "Regret"],
            [
                [
                    r["query_id"],
                    r["query_type"],
                    r["selected_strategy"],
                    float(r["ndcg_at_5"]),
                    float(r["oracle"]),
                    float(r["regret"]),
                ]
                for r in losses
            ],
        )
        + """
Это ranked diagnostic sample по source-anchor regret, не независимая semantic
проверка. Плохое попадание в anchor не доказывает нерелевантность других chunks.
Высокая classifier accuracy при dominant strategy или множественных ties может
скрывать потерю nDCG; поэтому основная оценка — retrieval score.
All-zero queries не указывают предпочтение BM25; они не участвуют в label accuracy.
Новые human/LLM оценки не создавались и существующие judgments не исправлялись.
Ошибки weak supervision и смена optimal targets при Human qrels уже показаны Stage3.3;
они ограничивают переносимость текущего результата на подтверждающую оценку.
""",
    )
    best_stats = result["comparisons"][best_adaptive + "__vs__" + BASELINE]
    if best_stats["ci"][0] > 0 and best_stats["holm_adjusted_p"] < 0.05:
        conclusion = (
            "Для лучшего adaptive есть exploratory свидетельство положительной delta "
            "после Holm; это posthoc Validation результат на weak labels, не подтверждение ВКР."
        )
    elif best_stats["ci"][1] < 0:
        conclusion = (
            "Даже лучший adaptive имеет отрицательную delta с CI ниже нуля. "
            "Замена fixed hybrid_rerank обучаемой политикой этими результатами не поддерживается."
        )
    else:
        conclusion = (
            "Для лучшего adaptive положительное преимущество над fixed не установлено. "
            "Fixed hybrid_rerank остаётся обоснованным практическим comparator; "
            "cost-aware варианты требуют отдельной проверки качества и online стоимости."
        )
    with (ROOT / "reports/ERROR_ANALYSIS.md").open("a", encoding="utf-8") as diagnostic_report:
        diagnostic_report.write("\n## Одинаковые запросы и слабые targets\n\n")
        diagnostic_report.write(
            table(
                [
                    "Split",
                    "Повторяющиеся raw text группы",
                    "Queries в них",
                    "Нет общего optimum",
                    "Нижняя граница mean regret от одинаковых inputs",
                ],
                [
                    [
                        phase,
                        d["exact_text_duplicate_groups"],
                        d["queries_in_duplicate_groups"],
                        d["groups_with_no_common_optimum"],
                        d["minimum_mean_regret_due_identical_inputs"],
                    ]
                    for phase, d in duplicate_diagnostics.items()
                ],
            )
        )
        diagnostic_report.write(
            "\nQuery-only метод не различает полностью одинаковые тексты. Если weak qrels "
            "дают им несовместимые цели, per-query Oracle частично недостижим даже в принципе. "
            "Расчёт: внутри identical-text группы max стратегии по среднему, против mean "
            "per-query max. Это вторичная диагностика, primary Oracle/targets не меняются. "
            "Совпадение нормализованных или близких текстов здесь не считается identical input.\n"
        )
    improvement = main_stats["delta_ndcg5"]
    max_recovery = p[best_adaptive]["recovered_gap"]
    summary = f"""# Stage 4.1 — результаты и следующий шаг

{conclusion}

Train={audit["train"]}, Validation={audit["validation"]}.
Validation Oracle={f(baseline["oracle"])}, Oracle Gap={f(baseline["oracle_gap"])}.
Эта выборка745 отличается от исходного Pilot200; их scores не смешиваются.
Primary weak quality
Ridge(all): nDCG@5={f(main["ndcg_at_5"])}; hybrid_rerank={f(baseline["ndcg_at_5"])}.
Δ={f(improvement)},95%CI={f(main_stats["ci"])},Holm p={f(main_stats["holm_adjusted_p"])}.
Mean regret={f(main["mean_regret"])}; RecoveredGap={f(main["recovered_gap"])}.

{limitation}

1. По тексту запроса получены реальные query-only predictions всех политик.
   Можно ли предсказывать ПОЛЕЗНУЮ стратегию, оценивается по delta quality:
   primary Δ={f(improvement)},CI={f(main_stats["ci"])}. Это не гарантированный router gain.
2. Лучший observed метод среди всех: {label(best)}; среди adaptive:
   {label(best_adaptive)}, nDCG5={f(p[best_adaptive]["ndcg_at_5"])},
   Δ={f(best_stats["delta_ndcg5"])}, CI={f(best_stats["ci"])},
   Holm p={f(best_stats["holm_adjusted_p"])}.
   Это posthoc Validation описание, не независимо доказанное превосходство.
3. Primary реализует долю Gap {f(main["recovered_gap"])}; лучший adaptive observed
   {f(max_recovery)}. Отрицательная доля означает качество ниже fixed, не clamping0.
4. Лучший классификационный baseline по наблюдаемому nDCG5:
   {label(max(ABLATIONS.values(), key=lambda n: p[n]["ndcg_at_5"]))},
   {f(max(p[n]["ndcg_at_5"] for n in ABLATIONS.values()))};
   quality regression Ridge — {f(main["ndcg_at_5"])}.
   Полные сравнения содержит EXPECTED_QUALITY_REPORT.md. Primary Ridge задан до результатов; менять
   его задним числом на победителя нельзя.
5. Наиболее высокий LR feature group по observed nDCG:
   {max(ABLATIONS, key=lambda a: p[ABLATIONS[a]]["ndcg_at_5"])}. Ограниченная ablation,
   не причинное доказательство важности признаков.
6. Редукция reranker и качество перечислены COST_AWARE_REPORT.md. Доля обращений
   рассчитана по сохранённым routes; фактические online calls не измерялись.
   Сопоставимость качества и online latency отдельно не доказана.
7. Pareto quality–estimated-cost frontier descriptive. Будущая проверка E2E
   должна включать tokenization/features/BGE/router/search, warmup/cache и p95.
8. Source anchors неполны и не экспертны; ties/all-zero, доминирование стратегий,
   отсутствие certified paraphrase groups и sensitivity из Stage3.3 ограничивают выводы.
9. Для дальнейшего исследования primary Ridge(all) сохраняется как заранее выбранная
   исследовательская модель. Сравнить с лучшим fixed и простыми правилами в отдельно
   согласованном следующем протоколе; cost candidates выбирать с явной допустимой
   фактической потерей и независимой проверкой. Не утверждать преимущество без
   соответствующего CI/множительного контроля.

Automatic Production graded qrels HOLD сохранён. Нет Test/Audit judgments,
Production annotation, LLM API/LM Studio, изменения прежних стадий, BGE fine-tuning
или git push. Итоговое Test-testing не разрешено, автоматически не запускается.
"""
    write("STAGE4_1_SUMMARY.md", summary)


def main():
    result = read_json(ROOT / "metrics.json")
    reports(result)
    figures(result)
    atomic_json(
        ROOT / "manifests/reports.json",
        {str(p): file_hash(p) for p in (ROOT / "reports").glob("*.md")},
    )
    print("Nine reports and eight PNG300dpi/SVG figure pairs complete")


if __name__ == "__main__":
    main()
