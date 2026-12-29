"""Russian reports and standalone scientific figures from sealed numeric inputs."""

import csv

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.depth46 import DEPTHS, DOCS, ROOT, write_csv
from adaptive_rag.routing.robust432 import save

COHORTS = ("train", "validation", "freshstack")
LABELS = {"train": "A Train3061", "validation": "A Validation745", "freshstack": "FreshStack203"}


def fmt(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def table(rows, columns):
    return "\n".join(
        [
            "| " + " | ".join(label for _, label in columns) + " |",
            "| " + " | ".join("---" for _ in columns) + " |",
            *["| " + " | ".join(fmt(row.get(key)) for key, _ in columns) + " |" for row in rows],
        ]
    )


def policy(summary, name):
    return next(r for r in summary["policies"] if r["policy"] == name)


def load():
    summaries = {c: read_json(ROOT / c / "summary.json") for c in COHORTS}
    runtime = read_json(ROOT / "benchmark_original/summary.json")
    batch = read_json(ROOT / "batch_selection.json")
    gate = read_json(ROOT / "decision_gate.json")
    return summaries, runtime, batch, gate


def documents():
    summaries, runtime, batch, gate = load()
    fixed_rows, oracle_rows, cost_rows, practical = [], [], [], []
    for c, s in summaries.items():
        for r in s["fixed"]:
            fixed_rows.append(
                {
                    "dataset": LABELS[c],
                    "depth": r["policy"].replace("fixed", ""),
                    "n": s["n"],
                    "quality": r["quality"],
                    "retention": r["retention"],
                    "delta": r["delta_fixed50"],
                    "mean_pairs": r["mean_depth"],
                    "saving": r["pair_saving"],
                    "mean_ms": None,
                    "p95": None,
                }
            )
        for name in (
            "binary_oracle",
            "depth_quality_oracle",
            "per_query_preservation_0",
            "cost_relative_0",
            "cost_relative_0.01",
        ):
            r = policy(s, name)
            oracle_rows.append(
                {
                    "dataset": LABELS[c],
                    "oracle": name,
                    "quality": r["quality"],
                    "saving": r["pair_saving"],
                    "depth": r["mean_depth"],
                    "delta": r["delta_fixed50"],
                    "delta_best": r["delta_best_train_fixed"],
                }
            )
        for r in s["constraints"]:
            if r["mode"] == "relative":
                cost_rows.append(
                    {
                        "dataset": LABELS[c],
                        "loss": r["allowed_loss"],
                        "pairs": r["total_pairs"],
                        "saving": r["pair_saving"],
                        "quality": r["quality"],
                    }
                )
        comparator = next(
            r for r in s["fixed"] if r["policy"] == f"fixed{gate['selected_fixed_depth']}"
        )
        reserve = policy(s, "cost_relative_0.01")["pair_saving"] - comparator["pair_saving"]
        practical.append(
            {
                "dataset": LABELS[c],
                "depth": gate["selected_fixed_depth"],
                "retention": comparator["retention"],
                "fixed_saving": comparator["pair_saving"],
                "extra_saving": reserve,
                "needs50": s["per_query_requires50"],
                "n": s["n"],
                "observed_best_fixed_posthoc_depth": s["observed_best_fixed_posthoc_depth"],
                "matched_cost_oracle_delta": s["matched_cost_comparison"]["oracle_minus_fixed"],
                "matched_cost_oracle_delta_ci": s["matched_cost_comparison"]["delta_ci"],
            }
        )
    if runtime["compatibility"]["all300_compatible"]:
        sample = read_json(ROOT / "plans/samples.json")["benchmark"]
        data = np.load(ROOT / "train/quality.npz")
        lookup = {q: i for i, q in enumerate(data["query_ids"])}
        quality = data["quality"][[lookup[q["query_id"]] for q in sample], :, 0].mean(axis=0)
        for j, r in enumerate(runtime["latency"]):
            fixed_rows.append(
                {
                    "dataset": "A Train300 matched, batch1",
                    "depth": r["depth"],
                    "n": 300,
                    "quality": float(quality[j]),
                    "retention": float(quality[j] / quality[4]),
                    "delta": float(quality[j] - quality[4]),
                    "mean_pairs": r["depth"],
                    "saving": 1 - r["depth"] / 50,
                    "mean_ms": r["mean_ms"],
                    "p95": r["p95_ms"],
                }
            )
    fixed_columns = [
        ("dataset", "Dataset"),
        ("depth", "Depth"),
        ("n", "N"),
        ("quality", "nDCG5"),
        ("retention", "Retention"),
        ("delta", "ΔFixed50"),
        ("mean_pairs", "Mean pairs"),
        ("saving", "Pair saving"),
        ("mean_ms", "Mean ms"),
        ("p95", "p95 ms"),
    ]
    oracle_columns = [
        ("dataset", "Dataset"),
        ("oracle", "Oracle"),
        ("quality", "Quality"),
        ("saving", "Pair saving"),
        ("depth", "Mean depth"),
        ("delta", "ΔFixed50"),
        ("delta_best", "ΔTrain-selected Fixed"),
    ]
    cost_columns = [
        ("dataset", "Dataset"),
        ("loss", "Allowed relative loss"),
        ("pairs", "Min pairs"),
        ("saving", "Pair saving"),
        ("quality", "Oracle quality"),
    ]
    practical_columns = [
        ("dataset", "Dataset"),
        ("depth", "Train-selected depth"),
        ("retention", "Retention"),
        ("fixed_saving", "Fixed pair saving"),
        ("extra_saving", "Additional Oracle saving"),
        ("needs50", "Require50"),
        ("n", "N"),
    ]
    common = """Все результаты exploratory. Source Anchor — weak binary; unknown numerical gain0
не является экспертной нерелевантностью. FreshStack judgments опубликованы и
сведены прежней binary convention; FS-TEXT-VERSION-PROVENANCE-001 сохраняется.
Validation и LangChain203 раскрыты и не являются независимым итоговым Test.
Oracle использует labels задним числом и не является измеренной adaptive системой.
H1 неизменна, H2 не подтверждена; controller не обучался, Stage4.6C не запущена.
Для Dataset A прежний Top50 отсутствует: проверяется доступный historical Top10
и его метрики. Новый candidate50 получен реальным replay прежнего контракта;
идентичность всего прежнего candidate set не доказана. Согласованные ID-level
deviations при равных метриках не означают семантически идентичный контекст.
"""
    train = summaries["train"]
    short = f"""# Oracle Depth — краткий отчёт

Рекомендация: **{gate["recommendation"]} для отдельного исследования Adaptive Depth Reranking**.
Зафиксированный Train comparator: depth{gate["selected_fixed_depth"]}. Его retention
{gate["fixed_retention"]:.4%}, pair saving {gate["fixed_pair_saving"]:.2%}.
Oracle при99% среднего Q50 даёт {gate["oracle_99pct_pair_saving"]:.2%} saving;
дополнительный резерв {gate["additional_absolute_pair_saving"]:.2%} от полного50,
при заранее заданном пороге10 процентных пунктов. Это резерв, не learnability.

## Фиксированные глубины

Quality полных cohort и measured matched300 показаны отдельными строками.

{table(fixed_rows, fixed_columns)}

## Oracle

{table(oracle_rows, oracle_columns)}

## Ограничения среднего качества

{table(cost_rows, cost_columns)}

## Практический результат

{table(practical, practical_columns)}

Measured mean saving экономичного fixed против strongest compatible Fixed50:
{gate["fixed_measured_mean_latency_saving"]:.2%}. Совместимость всех300:
{gate["all300_joint_compatible"]}. Regime: {gate["runtime_regime"]}.
Лучший eligible batch: {batch["selected_batch"]}; выбор без relevance labels.

Измерены реальные fixed-depth E2E timings и ресурсы. Quality A получена full50
replay и pointwise reconstruction меньших depths; FreshStack — archival reconstruction
после реального scoring smoke. Pair и latency Oracle — retrospective optimization.
Нет actual adaptive latency, overhead, energy, генерации ответов или независимого
NI evidence. Все all-zero и tied cases сохранены, cohort не менялся.

{common}
"""
    texts = {"ORACLE_DEPTH_RESULTS_SHORT.md": short}
    fixed_detail = []
    preservation_detail = []
    budget_detail, constraints_detail, diagnostics = [], [], []
    for c, s in summaries.items():
        fixed_detail.append(
            f"## {LABELS[c]}\n\n"
            + table(
                s["fixed"],
                [
                    ("policy", "Depth"),
                    ("quality", "nDCG5"),
                    ("delta_fixed50", "Δ50"),
                    ("delta_ci", "95%CI Δ"),
                    ("retention", "Retention"),
                    ("recall5", "Recall5"),
                    ("mrr5", "MRR5"),
                    ("mean_depth", "Pairs"),
                    ("pair_saving", "Saving"),
                    ("harmful", "Harmful"),
                    ("holm_p", "Holm p"),
                ],
            )
        )
        preserve = [r for r in s["policies"] if r["policy"].startswith("per_query_preservation")]
        preservation_detail.append(
            f"## {LABELS[c]}\n\n"
            + table(
                preserve,
                [
                    ("absolute_tolerance", "Per-query tolerance"),
                    ("quality", "Quality"),
                    ("total_pairs", "Pairs"),
                    ("pair_saving", "Saving"),
                    ("harmful", "Observed degradation"),
                    ("depth_histogram", "Depth counts"),
                ],
            )
        )
        budgets = [r for r in s["policies"] if r["policy"].startswith("pair_budget")]
        budget_detail.append(
            f"## {LABELS[c]}\n\n"
            + table(
                budgets,
                [
                    ("budget_fraction", "Budget"),
                    ("quality", "Quality"),
                    ("budget_pairs", "Limit pairs"),
                    ("total_pairs", "Used pairs"),
                    ("pair_saving", "Saving"),
                    ("delta_fixed50", "Δ50"),
                    ("regret_depth_oracle", "Regret"),
                    ("status", "Status"),
                ],
            )
        )
        constraints_detail.append(
            f"## {LABELS[c]}\n\n"
            + table(
                s["constraints"],
                [
                    ("mode", "Mode"),
                    ("allowed_loss", "Margin"),
                    ("target_quality", "Target"),
                    ("quality", "Achieved"),
                    ("mean_depth", "Mean depth"),
                    ("total_pairs", "Pairs"),
                    ("pair_saving", "Saving"),
                    ("harmful", "Queries degraded"),
                    ("gross_gain_sum", "Gross gain"),
                    ("gross_loss_sum", "Gross loss"),
                ],
            )
        )
        diagnostics.append(
            f"{LABELS[c]}: N={s['n']}, allzero={s['all_zero']}, all equal={s['all_equal']}, "
            f"nonmonotone={s['nonmonotone']}, optimal ties={s['optimal_ties']}, smaller "
            f"matches50={s['smaller_depth_matches50']}, smaller "
            f"beats50={s['smaller_depth_beats50']}, require50={s['per_query_requires50']}. "
            f"Four-strategy historical "
            f"Oracle={s['four_strategy_oracle_historical_same_cohort']:.6f}."
        )
    texts["FIXED_DEPTH_QUALITY_REPORT.md"] = (
        "# Fixed-depth quality\n\n"
        + "\n\n".join(fixed_detail)
        + "\n\n"
        + "\n\n".join(diagnostics)
        + "\n\nDepth5 rearranges Top5 only: Recall5 и Success5 должны совпадать с depth0; nDCG5 "
        "и MRR5 могут меняться. Отдельно проверены все adjacent depth outcomes.\n"
    )
    texts["ADAPTIVE_DEPTH_ORACLE_REPORT.md"] = (
        "# Adaptive Depth Quality Oracle\n\n"
        + table(oracle_rows, oracle_columns)
        + "\n\n"
        + "\n\n".join(diagnostics)
        + "\n\nПолные optimal sets — query_diagnostics.csv; минимальная оптимальная depth "
        "используется только как secondary cost-aware tie-break. У неё нет статуса объективно "
        "единственного класса. CI и group counts сохранены в summary.json/bootstrap.npz.\n"
    )
    texts["QUALITY_PRESERVATION_REPORT.md"] = (
        "# Per-query quality preservation\n\n"
        + "\n\n".join(preservation_detail)
        + "\n\nExact observed preservation отличается от mean-quality preservation. Sensitivity "
        "с ненулевым допуском сохраняет отдельный счётчик degraded queries. All-zero не "
        "считается доказательством простоты или семантической безопасности.\n"
    )
    texts["PAIR_BUDGET_ORACLE_REPORT.md"] = (
        "# Exact multiple-choice pair-budget Oracle\n\n"
        + "\n\n".join(budget_detail)
        + "\n\nDP использует integer actual pair costs и gcd units. Recurrence исчерпывает "
        "ровноодно действие на запрос; traceback и complete terminal objective сохранены. "
        "Bounds равны достигнутому objective с float64 tolerance, gap0. Budget соблюдается "
        "буквально. Это не Lagrangian approximation. Random control и соседние fixed "
        "mixtures: random_mixtures.csv и random_allocations.npz, seeds42–46 не выбирались по "
        "quality.\n"
    )
    texts["QUALITY_CONSTRAINED_COST_REPORT.md"] = (
        "# Minimum pairs при ограничении среднего quality\n\n"
        + "\n\n".join(constraints_detail)
        + "\n\nMean-quality Oracle допускает компенсацию потерь одних запросов выигрышами "
        "других. Gross gain/loss и harmful counts раскрывают её; это не per-query safety. "
        "Margins exploratory, не утверждённые NI критерии.\n"
    )
    texts["BEST_FIXED_COMPARATOR_REPORT.md"] = (
        f"# Экономичный fixed comparator\n\nВыбран только на Train по заранее заданному "
        f"правилу minimum depth с retention≥99%: depth{gate['selected_fixed_depth']}. "
        f"Validation/FreshStack не участвовали в выборе.\n\n"
        + table(practical, practical_columns)
        + "\n\nObserved best fixed depths в дополнительных cohort показаны отдельно в "
        "summary.json как post hoc; основной comparator не заменяется. Дополнительный reserve "
        "измеряется относительно этого сильного fixed, а не только дорогого50.\n"
    )
    latency_rows = runtime["latency"]
    texts["DEPTH_LATENCY_REPORT.md"] = (
        "# Реальный benchmark глубины\n\nTrain300, три повтора каждого depth, отдельный "
        "прогрев, original batch1; новые timings, не присоединение старых traces. Полный "
        "query-to-context path без query-result/embedding cache; модели и индексы "
        "резидентны.\n\n"
        + table(
            latency_rows,
            [
                ("depth", "Depth"),
                ("batch_size", "Batch"),
                ("mean_ms", "Mean ms"),
                ("p50_ms", "p50"),
                ("p90_ms", "p90"),
                ("p95_ms", "p95"),
                ("p99_ms", "p99"),
                ("pairs", "Actual pairs"),
                ("max_vram_allocated_bytes", "Peak allocated bytes"),
                ("max_rss_bytes", "RSS high-water bytes"),
            ],
        )
        + "\n\n"
        + table(
            runtime["comparisons"],
            [
                ("depth", "Depth"),
                ("delta_mean_ms", "Δmean ms"),
                ("delta_mean_ci", "95%CI Δ"),
                ("mean_ratio", "Mean ratio"),
                ("mean_ratio_ci", "95%CI ratio"),
                ("p95_ratio", "p95 ratio"),
                ("p95_ratio_ci", "95%CI p95ratio"),
                ("holm_p", "Holm p"),
            ],
        )
        + f"\n\nCompatibility: {runtime['compatibility']}.\n\nРесурсные peak показатели включают "
        f"resident models, не доказывают proportional memory saving. Process CPU time не "
        f"является системной CPU utilization. Energy, pure GPU time, tokens и throughput не "
        f"измерялись. Quality–latency Oracle использует per-query mean реальных трёх timings; "
        f"solver bounds/status сохраняются отдельно. Это measured-input replay, не online "
        f"adaptive latency, и hypothetical mixture p95 не публикуется как измеренная.\n"
    )
    batchrows = [
        {k: v for k, v in r.items() if k != "mismatches"} | {"deviations": len(r["mismatches"])}
        for r in batch["batches"]
    ]
    for row in batchrows:
        row["not_run_due_to_oom_or_failure"] = 60 - row["completed"] - row["oom"]
    texts["BATCH_OPTIMIZATION_REPORT.md"] = (
        "# Контроль batching\n\n20 disjoint development queries, Fixed50, три повтора, "
        "batches1/4/8/16. Выбор без relevance labels. Eligibility требует полных60 cells, "
        "identical candidate/ranking IDs и allclose scores 1e-5.\n\n"
        + table(
            batchrows,
            [
                ("batch_size", "Batch"),
                ("completed", "Successful"),
                ("oom", "OOM"),
                ("not_run_due_to_oom_or_failure", "Not run after OOM/failure"),
                ("mean_ms", "Mean ms"),
                ("eligible", "Eligible"),
                ("deviations", "Deviations"),
            ],
        )
        + f"\n\nВыбран batch{batch['selected_batch']}. {batch['selection']}.\n\nЕсли выбран1, "
        f"исходные4500 служат обоим regimes; повторов для новой красивой оценки нет. Для "
        f"выбранного>1 отдельные4500 сохраняются в benchmark_optimized. Несовместимый быстрый "
        f"batch не заменяет Fixed50 comparator. Все scores/ranks и failures сохранены, включая "
        f"неизвестную причину numerical batch dependence.\n"
    )
    texts["CROSS_DATASET_REPORT.md"] = (
        "# Exploratory replication без усреднения cohorts\n\n"
        + table(practical, practical_columns)
        + "\n\n"
        + table(
            practical,
            [
                ("dataset", "Dataset"),
                ("observed_best_fixed_posthoc_depth", "Observed best fixed depth (post hoc)"),
                (
                    "matched_cost_oracle_delta",
                    "Oracle Δ vs Train-selected fixed, equal pair budget",
                ),
                ("matched_cost_oracle_delta_ci", "Conditional 95%CI"),
            ],
        )
        + "\n\n"
        + "\n\n".join(diagnostics)
        + "\n\nРазличаются корпуса, распределения запросов, qrel provenance и полнота judgment "
        "pools. Различия не являются причинным эффектом домена. FreshStack query bootstrap не "
        "устраняет возможную зависимость StackOverflow вопросов. Conflicting duplicate ID "
        "отсутствует в используемых candidates; indirect index/version uncertainty не "
        "устранена.\n"
    )
    extra_latency = []
    phases = ["benchmark_original"]
    if batch["selected_batch"] != 1:
        phases.append("benchmark_optimized")
        optimized = read_json(ROOT / "benchmark_optimized/summary.json")
        extra_latency.append(
            "## Отдельный benchmark при фиксированном оптимизированном batching\n\n"
            + table(
                optimized["latency"],
                [
                    ("depth", "Depth"),
                    ("batch_size", "Batch"),
                    ("mean_ms", "Mean ms"),
                    ("p50_ms", "p50"),
                    ("p95_ms", "p95"),
                    ("p99_ms", "p99"),
                    ("pairs", "Pairs"),
                ],
            )
        )
    for phase in phases:
        path = ROOT / phase / "latency_oracle.json"
        if path.exists():
            extra_latency.append(
                f"## Measured-input Oracle: {phase}\n\n"
                + table(
                    read_json(path),
                    [
                        ("policy", "Constraint"),
                        ("quality", "Quality"),
                        ("mean_latency_ms", "Replay mean ms"),
                        ("mean_latency_ci", "Conditional 95%CI"),
                        ("status", "Solver status"),
                        ("optimality_gap", "MIP gap"),
                        ("quality_upper_bound", "Quality upper bound"),
                        ("latency_lower_bound_ms", "Total latency lower bound ms"),
                    ],
                )
            )
    texts["DEPTH_LATENCY_REPORT.md"] += "\n\n" + "\n\n".join(extra_latency)
    rq = [
        f"RQ1. Влияние глубины не предполагается монотонным: на Train "
        f"{train['nonmonotone']}/{train['n']} запросов имеют и рост, и падение при соседних "
        f"увеличениях depth. Полные cohort-wise means приведены в Fixed report.",
        f"RQ2. Минимальный fixed depth по зарегистрированному Train99% screen — "
        f"{gate['selected_fixed_depth']}; правило не перенастраивалось на replication.",
        f"RQ3. На Train для exact per-query preservation нужен50 у "
        f"{train['per_query_requires50']}/{train['n']} запросов, условно по weak labels.",
        f"RQ4. Exact mean-quality preservation "
        f"saving={policy(train, 'cost_relative_0')['pair_saving']:.2%}; per-query preservation "
        f"saving={policy(train, 'per_query_preservation_0')['pair_saving']:.2%}. Это разные "
        f"ограничения.",
        f"RQ5. При99% retention дополнительный reserve против экономичного "
        f"fixed={gate['additional_absolute_pair_saving']:.2%}; заранее заданный порог10п.п. "
        f"{('достигнут' if gate['adaptive_reserve_sufficient'] else 'не достигнут')}.",
        f"RQ6. Real fixed mean latency saving выбранной "
        f"depth={gate['fixed_measured_mean_latency_saving']:.2%}; совместный all300 analysis "
        f"{runtime['compatibility']['joint_analysis']}. Снижение pairs само по себе не "
        f"доказывает линейное ускорение.",
        f"RQ7. Самый быстрый eligible batch={batch['selected_batch']}. Полные измерения и "
        f"несовместимости доступны отдельно; batch и depth effects разделены.",
        "RQ8. Validation/FreshStack — только exploratory replication уже выбранных "
        "действий/comparator; отдельные quality/retention tables не смешивают qrel "
        "conventions и не образуют общий mean.",
        f"RQ9. Итоговый gate={gate['recommendation']}. Он оценивает feasibility reserve, но не "
        f"learnability. Новое исследование controller требует отдельного решения; обучение не "
        f"инициировано.",
    ]
    texts["STAGE4_6_NEXT_STEP_PROPOSAL.md"] = (
        f"# Следующий шаг\n\n**{gate['recommendation']} для исследования Adaptive Depth Reranking.**\n\n"
        + "\n\n".join(rq)
        + "\n\nДаже при GO следующий этап должен отдельно определить доступные inference "
        "features, ограниченный model budget, честные group folds и safety/utility criteria. "
        "Нельзя использовать Oracle scores как runtime features. H2 margin требует "
        "независимого обоснования и ещё закрытой независимой оценки; H1 не ослабляется. При "
        "NO-GO следует сохранить отрицательный результат и рассмотреть простую fixed-depth "
        "optimization вместо controller. При INCONCLUSIVE сначала устраняется конкретный "
        "compatibility/evidence blocker, не выполняется новый широкий model search.\n"
    )
    texts["ORACLE_DEPTH_RESULTS_FULL.md"] = (
        short
        + "\n\n# Подробные исследовательские ответы\n\n"
        + "\n\n".join(rq)
        + "\n\n# Числовые определения и выводы\n\n"
        + "\n\n".join(fixed_detail + preservation_detail + budget_detail + constraints_detail)
        + "\n\n# Статистика и ограничения\n\nPaired source-component bootstrap2000seed42 для A, "
        "query bootstrap для FreshStack; repeats сохраняются вместе. CI условны по "
        "archived/replayed rankings и неполным judgments. Oracle выбор происходит на том же "
        "cohort задним числом. Holm family5 quality/cohort, family4 latency/regime; pointwise "
        "CIs не simultaneous confidence bands. Quality retention не равно answer correctness, "
        "semantic equivalence или доказанной NI. Hardware/load и warm-cache режим "
        "ограничивают перенос latency.\n\n" + common
    )
    for name, text in texts.items():
        if not text.endswith("\n"):
            text += "\n"
        (DOCS / name).write_text(text)
    save(
        ROOT / "report_tables.json",
        {
            "fixed": fixed_rows,
            "oracles": oracle_rows,
            "constraints": cost_rows,
            "practical": practical,
            "rq_answers": rq,
        },
    )
    for name, rows in (
        ("fixed", fixed_rows),
        ("oracles", oracle_rows),
        ("constraints", cost_rows),
        ("practical", practical),
    ):
        write_csv(ROOT / f"report_table_{name}.csv", rows)
    return texts


def figures():
    summaries, runtime, batch, gate = load()
    folder = ROOT / "figures"
    folder.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    outputs = []

    def finish(fig, name, data):
        fig.tight_layout()
        fig.savefig(folder / f"{name}.png", dpi=300)
        fig.savefig(folder / f"{name}.svg")
        plt.close(fig)
        save(folder / f"{name}.json", data)
        outputs.append(
            {
                "name": name,
                "png": str(folder / f"{name}.png"),
                "svg": str(folder / f"{name}.svg"),
                "data": str(folder / f"{name}.json"),
            }
        )

    for name, key, ylabel in (
        ("01_depth_quality", "quality", "Mean nDCG@5"),
        ("02_depth_retention", "retention", "Quality retention vs Fixed50"),
    ):
        fig, ax = plt.subplots(figsize=(8, 4.8))
        data = {}
        for c, s in summaries.items():
            y = [r[key] for r in s["fixed"]]
            data[c] = y
            ax.plot(DEPTHS, y, marker="o", label=LABELS[c])
        if key == "retention":
            ax.axhline(0.99, ls="--", color="gray", label="Exploratory 99% screen")
        ax.axvline(
            gate["selected_fixed_depth"],
            color="gray",
            ls=":",
            label="Train-selected economical depth",
        )
        ax.set(xlabel="Reranking depth", ylabel=ylabel)
        ax.legend()
        finish(fig, name, data)
    for name, key, ylabel in (
        ("03_depth_mean_latency", "mean_ms", "Measured mean query-to-context ms"),
        ("04_depth_p95_latency", "p95_ms", "Measured p95 query-to-context ms"),
        (
            "05_depth_vram",
            "max_vram_allocated_bytes",
            "Peak allocated VRAM (GiB), resident models included",
        ),
    ):
        fig, ax = plt.subplots(figsize=(8, 4.8))
        y = [r[key] / (1024**3 if key.endswith("bytes") else 1) for r in runtime["latency"]]
        ax.plot(DEPTHS, y, marker="o", label="Original batch1, Train300 x3")
        data = {"original": y}
        if batch["selected_batch"] != 1:
            opt = read_json(ROOT / "benchmark_optimized/summary.json")
            z = [r[key] / (1024**3 if key.endswith("bytes") else 1) for r in opt["latency"]]
            ax.plot(DEPTHS, z, marker="s", label=f"Optimized batch{batch['selected_batch']}")
            data["optimized"] = z
        ax.set(xlabel="Reranking depth", ylabel=ylabel)
        ax.legend()
        finish(fig, name, data)
    for name, pol in (
        ("06_optimal_depths", "depth_quality_oracle"),
        ("07_preserving_depths", "per_query_preservation_0"),
    ):
        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        data = {}
        for ax, (c, s) in zip(axes, summaries.items(), strict=True):
            counts = policy(s, pol)["depth_histogram"]
            data[c] = counts
            ax.bar([str(d) for d in DEPTHS], [counts[str(d)] / s["n"] for d in DEPTHS])
            ax.set(
                title=LABELS[c],
                xlabel="Minimum tied-best depth"
                if "optimal" in name
                else "Minimum observed preserving depth",
                ylabel="Fraction of queries",
            )
        finish(fig, name, data)
    for name, random in (("08_pair_budget_frontier", False), ("12_random_vs_oracle", True)):
        fig, axes = plt.subplots(1, 3, figsize=(13, 4))
        data = {}
        for ax, (c, s) in zip(axes, summaries.items(), strict=True):
            rows = [r for r in s["policies"] if r["policy"].startswith("pair_budget")]
            x, y = [r["mean_depth"] for r in rows], [r["quality"] for r in rows]
            ax.plot(x, y, "o-", label="Exact hindsight Oracle")
            ax.scatter(
                [r["mean_depth"] for r in s["fixed"]],
                [r["quality"] for r in s["fixed"]],
                marker="s",
                label="Fixed depths",
            )
            if random:
                with (ROOT / c / "random_mixtures.csv").open() as f:
                    mixes = [
                        r
                        for r in csv.DictReader(f)
                        if r["policy"].startswith("requested_") and r["seed"] == "42"
                    ]
                ax.plot(
                    [float(r["actual_pairs"]) / s["n"] for r in mixes],
                    [float(r["expected_quality"]) for r in mixes],
                    "--",
                    label="Label-blind mixture expectation",
                )
                ax.scatter(
                    [float(r["actual_pairs"]) / s["n"] for r in mixes],
                    [float(r["quality"]) for r in mixes],
                    marker="x",
                    label="Realized seed42",
                )
            ax.set(title=LABELS[c], xlabel="Mean reranker pairs", ylabel="nDCG@5")
            ax.legend(fontsize=7)
            data[c] = rows
        finish(fig, name, data)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    data = {}
    for c, s in summaries.items():
        rows = [r for r in s["constraints"] if r["mode"] == "relative"]
        ax.plot(
            [100 * r["allowed_loss"] for r in rows],
            [100 * r["pair_saving"] for r in rows],
            "o-",
            label=LABELS[c],
        )
        data[c] = rows
    ax.set(
        xlabel="Exploratory allowed relative quality loss (%)",
        ylabel="Exact Oracle pair saving (%)",
    )
    ax.legend()
    finish(fig, "09_quality_loss_saving", data)
    for name, names in (
        (
            "10_best_fixed_vs_depth_oracle",
            [f"fixed{gate['selected_fixed_depth']}", "depth_quality_oracle"],
        ),
        ("11_binary_vs_depth_oracle", ["fixed50", "binary_oracle", "depth_quality_oracle"]),
    ):
        fig, ax = plt.subplots(figsize=(9, 4.8))
        data = {}
        width = 0.8 / len(names)
        for j, namepol in enumerate(names):
            y = [policy(s, namepol)["quality"] for s in summaries.values()]
            data[namepol] = y
            ax.bar(np.arange(3) + (j - (len(names) - 1) / 2) * width, y, width, label=namepol)
        ax.set(
            xticks=np.arange(3),
            xticklabels=[LABELS[c] for c in COHORTS],
            ylabel="nDCG@5 (separate cohorts)",
        )
        ax.legend()
        finish(fig, name, data)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    joint = runtime["compatibility"]["all300_compatible"]
    data = {"compatible_all300": joint}
    if joint:
        samples = read_json(ROOT / "plans/samples.json")["benchmark"]
        quality = np.load(ROOT / "train/quality.npz")
        lookup = {q: i for i, q in enumerate(quality["query_ids"])}
        qmean = quality["quality"][[lookup[q["query_id"]] for q in samples], :, 0].mean(axis=0)
        times = [r["mean_ms"] for r in runtime["latency"]]
        ax.plot(times, qmean, "o-", label="Actual fixed depths, batch1")
        for d, t, q in zip(DEPTHS, times, qmean, strict=True):
            ax.annotate(f"depth{d}", (t, q), xytext=(3, 5), textcoords="offset points")
        data.update(mean_ms=times, matched_n=300, quality=qmean.tolist())
    else:
        ax.text(
            0.5,
            0.5,
            "Joint quality–latency blocked\nNo automatic compatible subset",
            ha="center",
            transform=ax.transAxes,
        )
    ax.set(xlabel="Measured fixed mean query-to-context ms", ylabel="Matched Train300 nDCG@5")
    finish(fig, "13_quality_measured_latency", data)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.bar(
        [str(r["batch_size"]) for r in batch["batches"]],
        [r["mean_ms"] or 0 for r in batch["batches"]],
        color=["#267b70" if r["eligible"] else "#c2c2c2" for r in batch["batches"]],
    )
    for bar, row in zip(bars, batch["batches"], strict=True):
        if not row["eligible"]:
            bar.set_hatch("//")
    ax.set(
        xlabel="Pair batch size (hatched = incompatible/incomplete)",
        ylabel="Measured Fixed50 control mean ms",
    )
    finish(fig, "14_batch_latency", batch)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    data = {}
    for ax, (c, s) in zip(axes, summaries.items(), strict=True):
        y = [r["delta_fixed50"] for r in s["fixed"]]
        ax.bar([str(d) for d in DEPTHS], y)
        ax.axhline(0, color="black", lw=0.8)
        ax.set(title=LABELS[c], xlabel="Depth", ylabel="Delta nDCG@5 vs cohort Fixed50")
        data[c] = y
    finish(fig, "15_cross_dataset_patterns", data)
    save(ROOT / "figure_manifest.json", outputs)
    return outputs


def run():
    if (ROOT / "completion.json").exists():
        print("Sealed experiment; no report overwrite")
        return
    if not (ROOT / "analysis_completion.json").exists():
        raise ValueError("Analysis must complete first")
    DOCS.mkdir(exist_ok=True, parents=True)
    texts = documents()
    plots = figures()
    save(
        ROOT / "report_manifest.json",
        {
            "reports": {str(DOCS / p): file_hash(DOCS / p) for p in texts},
            "figures": len(plots),
            "protocols_unchanged": True,
        },
    )


if __name__ == "__main__":
    run()
