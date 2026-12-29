"""Russian scientific synthesis and figures; measured and unavailable results separated."""

import csv
import json
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.efficiency44 import write_csv
from adaptive_rag.routing.raar import ROOT
from adaptive_rag.routing.robust432 import save

DOCS = Path("docs/thesis")
TEMPLATES = DOCS / "templates"
THESIS = Path("artifacts/thesis")
FINAL_ROOT = Path("artifacts/stage4_5")
NOTE = (
    "Exploratory Train3061, Source Anchor: неполные слабые бинарные judgments, не экспертный gold. "
    "Все225 all-zero@5 сохранены. OOF bootstrap условен относительно fitted моделей, shared folds и выбора порогов; "
    "внутри bootstrap нет refit. Результаты не подтверждают независимо H1/H2 и не доказывают non-inferiority. "
    "Stage4.4C не запущен из-за gateFAIL; adaptive latency, overhead, throughput и resource savings — N/A. "
    "Старые fixed timings4.4A измерены на другом по размеру cohort300 и показаны отдельно. "
    "HOLD и FS-TEXT-VERSION-PROVENANCE-001 сохраняются."
)


def render(name, **values):
    text = (TEMPLATES / name).read_text()
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def table(data, columns):
    def format_value(x):
        if isinstance(x, float):
            return f"{x:.6f}"
        if isinstance(x, list):
            return "[" + "; ".join(f"{v:.6f}" for v in x) + "]"
        return str(x)

    return (
        "| "
        + " | ".join(columns)
        + " |\n| "
        + " | ".join("---" for _ in columns)
        + " |\n"
        + "\n".join(
            "| " + " | ".join(format_value(r.get(c, "N/A")) for c in columns) + " |" for r in data
        )
        + "\n"
    )


def figures(comparison, d):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.size": 10,
            "svg.hashsalt": "raar-v1",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    folder = THESIS / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    index = []

    def finish(fig, name, meaning, source):
        fig.tight_layout()
        for ext in ("png", "svg"):
            fig.savefig(
                folder / f"{name}.{ext}", dpi=300, metadata={"Creator": "Adaptive RAG RAAR-v1"}
            )
        plt.close(fig)
        index.append(
            {
                "figure": name,
                "meaning": meaning,
                "data_source": source,
                "recommended_chapter": "Экспериментальная часть",
            }
        )

    for mode in ("fixed", "raar"):
        fig, ax = plt.subplots(figsize=(12, 3))
        labels = ["Запрос", "Embedding\n+ BM25 / Dense", "RRF top50"]
        labels += (
            ["Признаки\n+ predictor", "RUN / SKIP", "Rerank или RRF\nContext5"]
            if mode == "raar"
            else ["Reranker50", "Context5"]
        )
        for i, label in enumerate(labels):
            ax.text(
                i,
                0,
                label,
                ha="center",
                va="center",
                bbox={"boxstyle": "round,pad=.5", "fc": "#e5edf6", "ec": "#4b698d"},
            )
            if i:
                ax.annotate(
                    "", xy=(i - 0.36, 0), xytext=(i - 0.64, 0), arrowprops={"arrowstyle": "->"}
                )
        ax.set(
            xlim=(-0.6, len(labels) - 0.4),
            ylim=(-1, 1),
            title="Схема метода, не измерение быстродействия",
        )
        ax.axis("off")
        finish(
            fig,
            "architecture_" + mode,
            "Концептуальная архитектура",
            "docs/thesis/PROTOCOL_FULL.md",
        )
    y = d["quality"]
    save(
        THESIS / "tables/plot_data.json",
        {
            "cohort": "DatasetA Train3061",
            "quality": y.tolist(),
            "fold": d["fold"].tolist(),
            "C_score": d["C_score"].tolist(),
            "C_route": d["C_route"].tolist(),
            "historical_fixed_latency_cohort": "Stage4.4A Train300 x3",
            "historical_timings_ms": np.load("artifacts/stage4_4a/latency_bootstrap.npz")[
                "timings"
            ].tolist(),
            "architectures": {
                "fixed": "Query -> embedding/BM25/Dense -> RRF -> rerank -> context",
                "raar": "Query -> shared probe -> features/predictor -> RUN/SKIP -> context",
            },
        },
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(["BM25", "Dense", "RRF", "Fixed"], y.mean(axis=0))
    ax.set(ylabel="nDCG@5", title="Dataset A Train3061: fixed quality, Source Anchor")
    finish(fig, "fixed_quality", "Сохранённое качество на полном Train", "stage4_4b/oof.npz")
    historical_controls = rows(Path("artifacts/stage4_3_2a/comparison.csv"))
    historical_controls += rows(Path("artifacts/stage4_3_2b/comparison.csv"))
    allowed = ("A0", "A2", "D1", "B1", "C1")
    historical_lookup = {r["policy"]: r for r in historical_controls}
    shown = [historical_lookup[name] for name in allowed if name in historical_lookup]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar([r["policy"] for r in shown], [float(r["ndcg5"]) for r in shown])
    ax.axhline(y[:, 3].mean(), linestyle="--", color="black", label="Fixed")
    ax.set(ylabel="nDCG@5", title="Исторические query-only Train3061 OOF controls")
    ax.legend()
    write_csv(THESIS / "tables/historical_query_only.csv", shown)
    finish(
        fig,
        "historical_query_only",
        "Прежние limited-budget исследования; не новый model search",
        "thesis/tables/historical_query_only.csv",
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(
        ["Fixed", "Binary Oracle", "Four-action Oracle"],
        [y[:, 3].mean(), y[:, 2:].max(axis=1).mean(), y.max(axis=1).mean()],
    )
    ax.set(ylabel="nDCG@5", title="Train3061: отдельные hindsight границы")
    finish(fig, "oracle_gap", "Теоретические quality bounds", "stage4_4b/oof.npz")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(y[:, 3] - y[:, 2], bins=np.linspace(-1, 1, 42))
    ax.set(
        xlabel="G = nDCG5 rerank − RRF",
        ylabel="Число запросов",
        title="Train3061: 225 all-zero запросов включены",
    )
    finish(fig, "reranker_utility", "Наблюдаемая utility reranker", "stage4_4b/targets.csv")
    op = rows(ROOT / "operating_points.csv")
    oracle = rows(Path("artifacts/stage4_4a/call_budget_oracle.csv"))
    for xkey, filename, xlabel in (
        ("call_fraction", "learned_frontier", "Доля reranker calls (OOF)"),
        ("pairs", "pairs_frontier", "Число query-document pairs (OOF proxy)"),
        ("call_saving", "delta_saving", "Доля пропущенных calls (OOF)"),
    ):
        fig, ax = plt.subplots(figsize=(9, 5))
        for rep in ("A", "B", "C"):
            a = [r for r in op if r["policy"] == rep]
            ax.plot(
                [float(r[xkey]) for r in a],
                [float(r["delta_fixed"] if xkey == "call_saving" else r["ndcg5"]) for r in a],
                "o-",
                label=rep,
            )
        if xkey == "call_fraction":
            ax.plot(
                [float(r["call_fraction"]) for r in oracle],
                [float(r["ndcg_at_5"]) for r in oracle],
                "k--",
                label="Oracle (ground truth)",
            )
            x = np.linspace(0, 1, 100)
            ax.plot(
                x, (1 - x) * y[:, 2].mean() + x * y[:, 3].mean(), ":", label="Random expectation"
            )
        ax.set(
            xlabel=xlabel,
            ylabel="Δ nDCG@5 к Fixed" if xkey == "call_saving" else "nDCG@5",
            title="Train3061: inner-frozen thresholds, не online latency",
        )
        ax.legend()
        finish(
            fig,
            filename,
            "OOF frontier; бюджеты могут отличаться из-за ties",
            "stage4_4b/operating_points.csv",
        )
    primary = [r for r in comparison if r["policy"] in ("A", "B", "C")]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].bar([r["policy"] for r in primary], [r["ndcg5"] for r in primary])
    axes[0].axhline(y[:, 3].mean(), color="black", linestyle="--", label="Fixed")
    axes[0].set(ylabel="nDCG@5", title="Равный model budget")
    axes[0].legend()
    axes[1].bar([r["policy"] for r in primary], [100 * r["call_saving"] for r in primary])
    axes[1].axhline(30, color="black", linestyle="--")
    axes[1].set(ylabel="OOF call saving (%)", title="Development screen ≥30%")
    finish(
        fig,
        "feature_ablation",
        "Query-only / Retrieval-only / Combined",
        "stage4_4b/comparison.csv",
    )
    fig, ax = plt.subplots(figsize=(9, 4))
    p = next(r for r in comparison if r["policy"] == "C")
    labels = [
        "Полезный call",
        "Вредный call",
        "Нейтральный call",
        "Полезный skip",
        "Вредный skip",
        "Нейтральный skip",
    ]
    keys = [
        "beneficial_calls",
        "harmful_calls",
        "neutral_calls",
        "beneficial_skipping",
        "harmful_skipping",
        "neutral_skipping",
    ]
    ax.barh(labels, [p[k] for k in keys])
    ax.set(xlabel="Число запросов", title="Primary C: Train3061 OOF decisions")
    finish(fig, "decision_breakdown", "Фактические OOF решения", "stage4_4b/comparison.csv")
    fig, ax = plt.subplots(figsize=(8, 4))
    pr = rows(ROOT / "precision_recall.csv")
    for f in range(5):
        a = [r for r in pr if r["policy"] == "C" and int(r["fold"]) == f]
        ax.plot(
            [float(r["recall"]) for r in a], [float(r["precision"]) for r in a], label=f"outer {f}"
        )
    ax.set(
        xlabel="Recall полезных calls",
        ylabel="Precision",
        title="C: по folds; не смешивать шкалы разных семейств",
    )
    ax.legend()
    finish(
        fig,
        "benefit_precision_recall",
        "Диагностика, не quality utility",
        "stage4_4b/precision_recall.csv",
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    for f in range(5):
        mask = d["fold"] == f
        ax.scatter((y[:, 3] - y[:, 2])[mask], d["C_score"][mask], s=7, alpha=0.3, label=f"fold {f}")
    ax.set(
        xlabel="Истинный gain",
        ylabel="Предсказанный score (модель каждого fold)",
        title="Train3061 OOF: прогноз ≠ наблюдаемая utility",
    )
    ax.legend()
    finish(fig, "gain_prediction", "Fold-specific score diagnostics", "stage4_4b/predictions.csv")
    fold = rows(ROOT / "fold_comparison.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    cf = [r for r in fold if r["policy"] == "C"]
    axes[0].bar(range(5), [float(r["delta_fixed"]) for r in cf])
    axes[0].axhline(-0.02, color="black", linestyle="--")
    axes[0].set(xlabel="Outer fold", ylabel="Δ nDCG@5", title="Primary C quality stability")
    axes[1].bar(range(5), [100 * float(r["call_saving"]) for r in cf])
    axes[1].axhline(15, color="black", linestyle="--")
    axes[1].set(xlabel="Outer fold", ylabel="Call saving (%)", title="Три Always RUN fallback")
    finish(fig, "fold_stability", "Development gate stability", "stage4_4b/fold_comparison.csv")
    old = rows(Path("artifacts/stage4_4a/latency_summary.csv"))
    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(4)
    for _k, (label, offset) in enumerate((("p50_ms", -0.25), ("p95_ms", 0), ("p99_ms", 0.25))):
        ax.bar(x + offset, [float(r[label]) for r in old], 0.25, label=label)
    ax.set(
        xticks=x,
        xticklabels=["BM25", "Dense", "RRF", "Rerank"],
        ylabel="Measured latency (ms)",
        title="Исторический Stage4.4A: Train300×3, не RAAR",
    )
    ax.legend()
    finish(
        fig,
        "historical_latency_percentiles",
        "Measured fixed timings4.4A only",
        "stage4_4a/latency_summary.csv",
    )
    times = np.load("artifacts/stage4_4a/latency_bootstrap.npz")["timings"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.boxplot(
        [times[:, j].ravel() for j in range(4)], tick_labels=["BM25", "Dense", "RRF", "Rerank"]
    )
    ax.set(
        yscale="log",
        ylabel="Measured latency (ms, log)",
        title="Исторический Stage4.4A, Train300: RAAR не измерялся",
    )
    finish(
        fig,
        "historical_latency_distribution",
        "Historical measured fixed latency",
        "stage4_4a/latency_bootstrap.npz",
    )
    write_csv(THESIS / "tables/figure_data_index.csv", index)
    return index


def run():
    if (ROOT / "completion.json").exists():
        print("Sealed reports retained; use replay_no_fit.py for isolated reproduction")
        return
    comparison = read_json(ROOT / "comparison.json")
    gate = read_json(ROOT / "development_gate.json")
    assert gate["status"] == "FAIL", (
        "This report branch is specifically the registered negative-result path"
    )
    d = np.load(ROOT / "oof.npz")
    p = gate["primary"]
    historical = read_json(ROOT / "historical_primary.json")
    stats = read_json(ROOT / "statistics.json")
    fit = read_json(ROOT / "fit_completion.json")
    for folder in (DOCS, THESIS / "tables", THESIS / "summary", ROOT / "reports"):
        folder.mkdir(parents=True, exist_ok=True)
    figure_index = figures(comparison, d)
    main_table = table(
        comparison,
        [
            "policy",
            "ndcg5",
            "delta_fixed",
            "delta_ci95",
            "calls",
            "call_saving",
            "call_saving_ci95",
        ],
    )
    fixed_rows = [
        {
            "policy": s,
            "N": 3061,
            "ndcg5": float(d["quality"][:, j].mean()),
            "mode": "saved fixed quality",
            "mean_ms": "N/A for this3061cohort",
        }
        for j, s in enumerate(("BM25", "Dense", "RRF", "Fixed"))
    ]
    controls = fixed_rows + [
        {
            "policy": "Frozen Primary Ridge(all)",
            "N": 3061,
            "ndcg5": historical["ndcg5"],
            "mode": "HISTORICAL IN-SAMPLE, not OOF",
            "mean_ms": "NOT_MEASURED",
        },
        {
            "policy": "RAAR C",
            "N": 3061,
            "ndcg5": p["ndcg5"],
            "mode": "true outer OOF",
            "mean_ms": "NOT_MEASURED: gateFAIL",
        },
        {
            "policy": "Binary Oracle",
            "N": 3061,
            "ndcg5": float(d["quality"][:, 2:].max(axis=1).mean()),
            "mode": "hindsight, not deployable",
            "mean_ms": "N/A",
        },
    ]
    write_csv(THESIS / "tables/main_comparison.csv", controls)
    write_csv(THESIS / "tables/oof_policies.csv", comparison)
    report_short = f"""# Краткий итоговый отчёт

29 декабря 2026 года. Исследование адаптивного извлечения контекста в технической
документации. Текущий результат: **Stage4.4B завершён с отрицательным development
gate; Stage4.4C не запущен**. Это завершение зарегистрированного ограниченного
поиска, а не техническая невозможность запустить модели.

## Что проверено

Реализован offline механизм RAAR: по query и/или первичным BM25/Dense/RRF
rankings прогнозируется дополнительная польза reranker, затем выбирается RUN/SKIP.
Сравниваются A(query1065), B(retrieval38), C(combined1103), семь конфигураций на
каждом представлении. Точные прежние grouped5×3folds,396model fits и72scalers.
Обучение заняло {fit["wall_s"]:.2f} секунды CPU wall; это не retrieval latency.
Новых retrieval/encoder/reranker/LLM calls для обучения не было.

## Основные результаты

{main_table}

Primary C сохраняет наблюдаемое среднее качество в exploratory диапазоне −.01,
но экономия {100 * p["call_saving"]:.2f}% ниже требуемых30%. 95%CI saving:
{p["call_saving_ci95"]}. В трёх outer folds inner selection не нашла eligible
вариант и вернулась к Always RUN. В последнем fold loss≈.02142, saving≈46.45%.
На полном Train final-inner procedure также выбрала Always RUN. Полученная
сохранённая модель не допущена как новый эффективный online кандидат.

Численно unadjusted qualityCI C−Fixed отрицателен; Holm family5 p=
{stats["holm_family5"]["C_vs_fixed_rerank"]["holm_adjusted_p"]:.6f}. Не заявляется
familywise подтверждение превосходства или независимой деградации. Разница к
Random при тех же2459calls описательная; seed не подбирался. Oracle может
выбирать, зная ground truth, тогда как модель должна угадывать полезность.

![OOF frontier](../../artifacts/thesis/figures/learned_frontier.png)

![Feature ablation](../../artifacts/thesis/figures/feature_ablation.png)

![Outer-fold stability](../../artifacts/thesis/figures/fold_stability.png)

![Reranker utility](../../artifacts/thesis/figures/reranker_utility.png)

## Эффективность и гипотезы

В Stage4.4A Fixed занимал972.66msmean, RRF47.54msmean на Train300. Эти старые
измерения не являются измерением RAAR или paired controls новой сессии. Для
новой политики mean/p50/p95/throughput/overhead/resource saving=N/A: gate запретил
Stage4.4C. OOF602пропущенныхcalls/30100pairs — cost proxy, не реальные новые
вызовы и не measured GPU saving. Обе нейросетевые модели при будущем runtime
оставались бы resident; снижение VRAM не следует из skipping.

H1 не подтверждена; критерии+.02/positiveCI/Holm/p95≤1.2Fixed не ослаблены.
H2 независимо не проверена и development screen не пройден. Большой Oracle
резерв не преобразован в требуемую устойчивую практическую политику в данном
пространстве. Это не доказательство невозможности любых адаптивных методов.

{NOTE}

Команды/verification: `docs/routing/STAGE4_4B.md`; подробный анализ:
`RESULTS_FULL.md`; proposal независимой проверки: `FINAL_EVALUATION_PROTOCOL.md`.
Нет new Test/Audit/Calibration/Validation/FreshStack evaluation или нового tuning.
"""
    (DOCS / "RESULTS_SHORT.md").write_text(report_short)
    selected = []
    for f in range(5):
        log = read_json(ROOT / f"plans/selections/outer{f}_inner.json")
        for rep in ("A", "B", "C"):
            selected.append({"outer": f, "representation": rep, **log[rep]["selected"]})
    selection_table = table(
        selected, ["outer", "representation", "spec", "budget", "threshold", "delta", "saving"]
    )
    full = render(
        "RESULTS_FULL.md",
        MAIN_TABLE=main_table,
        CONTROLS_TABLE=table(controls, ["policy", "N", "ndcg5", "mode", "mean_ms"]),
        SELECTION_TABLE=selection_table,
        NOTE=NOTE,
    )
    (DOCS / "RESULTS_FULL.md").write_text(full)
    (ROOT / "reports/STAGE_4_4B_SUMMARY.md").write_text(report_short)
    (ROOT / "reports/MODEL_AND_THRESHOLD_SELECTION.md").write_text(
        "# Inner-only selection\n\n" + selection_table + "\n" + NOTE
    )
    (ROOT / "reports/DECISION_DIAGNOSTICS.md").write_text(
        "# Диагностика решений\n\n"
        + table(
            comparison,
            [
                "policy",
                "beneficial_calls",
                "harmful_calls",
                "neutral_calls",
                "beneficial_skipping",
                "harmful_skipping",
                "neutral_skipping",
                "gross_gain_vs_fixed",
                "gross_loss_vs_fixed",
            ],
        )
        + "\n"
        + NOTE
    )
    (ROOT / "reports/FEATURE_AND_LEAKAGE_AUDIT.md").write_text(
        "# Признаки и leakage\n\n"
        + json.dumps(read_json(ROOT / "plans/feature_schema.json"), ensure_ascii=False, indent=2)
        + "\n\n"
        + NOTE
    )
    (ROOT / "reports/STATISTICS.md").write_text(
        "# Paired source-component статистика\n\n```json\n"
        + json.dumps(stats, ensure_ascii=False, indent=2)
        + "\n```\n\n"
        + NOTE
    )
    thesis_sections(comparison, p, fit, historical, figure_index)


def thesis_sections(comparison, p, fit, historical, index):
    method = render(
        "THESIS_METHOD.md",
        TABLE=table(
            comparison, ["policy", "ndcg5", "delta_fixed", "delta_ci95", "call_saving", "calls"]
        ),
    )
    experiments = render(
        "THESIS_EXPERIMENTS.md",
        TABLE=table(
            comparison, ["policy", "ndcg5", "delta_fixed", "delta_ci95", "call_saving", "calls"]
        ),
    )
    results = render(
        "THESIS_RESULTS.md",
        TABLE=table(
            comparison, ["policy", "ndcg5", "delta_fixed", "delta_ci95", "call_saving", "calls"]
        ),
    )
    limitations = render(
        "THESIS_LIMITATIONS.md",
        TABLE=table(
            comparison, ["policy", "ndcg5", "delta_fixed", "delta_ci95", "call_saving", "calls"]
        ),
    )
    conclusion = render(
        "THESIS_CONCLUSION.md",
        TABLE=table(
            comparison, ["policy", "ndcg5", "delta_fixed", "delta_ci95", "call_saving", "calls"]
        ),
    )
    contribution = render(
        "AUTHOR_CONTRIBUTIONS.md",
        TABLE=table(
            comparison, ["policy", "ndcg5", "delta_fixed", "delta_ci95", "call_saving", "calls"]
        ),
    )
    for name, text in [
        ("THESIS_METHOD.md", method),
        ("THESIS_EXPERIMENTS.md", experiments),
        ("THESIS_RESULTS.md", results),
        ("THESIS_LIMITATIONS.md", limitations),
        ("THESIS_CONCLUSION.md", conclusion),
        ("AUTHOR_CONTRIBUTIONS.md", contribution),
    ]:
        (DOCS / name).write_text(text)
    (DOCS / "FIGURES_INDEX.md").write_text(
        "# Графики для ВКР\n\n"
        + table(index, ["figure", "meaning", "data_source", "recommended_chapter"])
        + "\nВсеPNG300dpi+SVGвartifacts/thesis/figures/. НетграфиковнеизмеренногоRAARoverhead/online/energy. "
        + "Historicallatencyотдельно4.4A300queries;остальныеquality3061Train. КонцептуальныеDAGнеизмерения.\n"
    )
    final_protocol(fit)
    ledger = [
        {
            "stage": "3",
            "cohort": "DatasetA Trainpilot200",
            "N": 200,
            "labels": "binary SourceAnchor",
            "status": "exploratory pilot",
            "comparator": "hybrid_rerank",
            "metric": "OracleGap5",
            "value": 0.072995,
            "CI": "[.048983,.099089]",
            "limitation": "weak incomplete labels",
            "source": "docs/oracle/STAGE3_REPORT.md",
        },
        {
            "stage": "3.3",
            "cohort": "historical Calibration25",
            "N": 25,
            "labels": "single human graded pool",
            "status": "historical sensitivity only",
            "comparator": "hybrid_rerank",
            "metric": "OracleGap5",
            "value": 0.040046,
            "CI": "[.007141,.081707]",
            "limitation": "not currentTrain/goldconsensus",
            "source": "docs/oracle/sensitivity/README.md",
        },
        {
            "stage": "4.1",
            "cohort": "DatasetA Validation745",
            "N": 745,
            "labels": "SourceAnchor",
            "status": "historical exposeddevelopment",
            "comparator": "hybrid_rerank",
            "metric": "RidgeΔnDCG5",
            "value": 0.004274,
            "CI": "[-.005051,.015473]",
            "limitation": "not independentTest",
            "source": "artifacts/stage4_1/reports/STAGE4_1_SUMMARY.md",
        },
        {
            "stage": "4.2B",
            "cohort": "FreshStackLangChain203",
            "N": 203,
            "labels": "published nuggetderivedbinary",
            "status": "historical externaldevelopment",
            "comparator": "hybrid_rerank",
            "metric": "RidgeΔnDCG5",
            "value": 0.045909,
            "CI": "[.008392,.085914]",
            "limitation": "belowRRF;shift/provenanceblocker",
            "source": "artifacts/stage4_2b_freshstack/reports/STAGE_4_2B_SUMMARY.md",
        },
        {
            "stage": "4.3.2B",
            "cohort": "DatasetATrain3061",
            "N": 3061,
            "labels": "SourceAnchor",
            "status": "nestedOOF exploratory",
            "comparator": "hybrid_rerank",
            "metric": "B1ΔnDCG5",
            "value": 0.001430,
            "CI": "[-.000840,.003521]",
            "limitation": "limitedcandidatebudget",
            "source": "docs/routing/STAGE4_3_2B.md",
        },
        {
            "stage": "4.3.3",
            "cohort": "DatasetATrain3061",
            "N": 3061,
            "labels": "SourceAnchor",
            "status": "nestedOOF exploratory",
            "comparator": "hybrid_rerank",
            "metric": "P2ΔnDCG5",
            "value": 0.003752,
            "CI": "[.001577,.006335]",
            "limitation": "below+.02;vsP0uncertain",
            "source": "docs/routing/STAGE4_3_3.md",
        },
        {
            "stage": "4.4A",
            "cohort": "DatasetATrain300",
            "N": 300,
            "labels": "notneededforlatency",
            "status": "measuredfixedruntime",
            "comparator": "hybrid_rerank",
            "metric": "RRFmeanratio",
            "value": 0.048874,
            "CI": "[.045611,.052316]",
            "limitation": "notadaptive;298joint",
            "source": "docs/routing/STAGE4_4A.md",
        },
        {
            "stage": "4.4B",
            "cohort": "DatasetATrain3061",
            "N": 3061,
            "labels": "SourceAnchor",
            "status": "trueOOF negativegate",
            "comparator": "hybrid_rerank",
            "metric": "CΔnDCG5",
            "value": p["delta_fixed"],
            "CI": str(p["delta_ci95"]),
            "limitation": "saving19.67%;noonline",
            "source": "artifacts/stage4_4b/comparison.json",
        },
    ]
    write_csv(THESIS / "tables/SYNTHESIS_LEDGER.csv", ledger)
    (THESIS / "summary/SYNTHESIS_LEDGER.md").write_text(
        "# Cohorts и статусы\n\n" + table(ledger, list(ledger[0]))
    )
    save(
        THESIS / "summary/manifest.json",
        {
            "source_reports": {r["source"]: file_hash(Path(r["source"])) for r in ledger},
            "figures": index,
            "new_evaluation_of_historical_cohorts": False,
        },
    )


def final_protocol(fit):
    folder = FINAL_ROOT
    folder.mkdir(parents=True, exist_ok=True)
    candidate = ROOT / "models/full_train/0/C/M2_10.0.joblib"
    scaler = ROOT / "models/full_train/0/C/scaler.joblib"
    info = {
        "candidate_status": "REJECTED_BY_DEVELOPMENT_GATE",
        "model": str(candidate),
        "model_sha256": file_hash(candidate),
        "scaler_sha256": file_hash(scaler),
        "schema_sha256": file_hash(ROOT / "plans/feature_schema.json"),
        "a2_transform_sha256": file_hash(
            Path("artifacts/stage4_3_2a/fits/full_train/0/A2_transform.joblib")
        ),
        "training_code_sha256": file_hash(Path("src/adaptive_rag/routing/raar.py")),
        "retrieval_config_sha256": file_hash(Path("configs/retrieval/bge_m3.json")),
        "online_runtime": "NOT_IMPLEMENTED_GATE_FAIL",
        "threshold": "run (Always RUN)",
        "independent_evaluation_authorized": False,
    }
    save(folder / "candidate_readiness.json", info)
    (DOCS / "FINAL_EVALUATION_PROTOCOL.md").write_text(render("FINAL_EVALUATION_PROTOCOL.md"))


if __name__ == "__main__":
    run()
