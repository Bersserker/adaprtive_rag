"""Publication plots, Russian labels, PNG300dpi and SVG; offline only."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adaptive_rag.annotation32.gemma26_eval import MODELS, NAMES
from adaptive_rag.annotation32.gemma26_run import KEY, ROOT
from adaptive_rag.data.io import read_json

TITLES = {
    "accuracy": "Точное совпадение оценок",
    "macro_f1": "Macro F1",
    "quadratic_weighted_kappa": "Квадратично взвешенная каппа",
    "binary_accuracy": "Совпадение по границе\nсущественной релевантности",
}
TYPES = {
    "exact_technical_identifier": "Точный идентификатор",
    "conceptual": "Понятие",
    "procedure_or_configuration": "Процедура / настройка",
    "troubleshooting": "Диагностика",
    "comparison_or_multi_section": "Сравнение / несколько разделов",
}


def figures(root=ROOT):
    r = read_json(root / "evaluation/metrics.json")
    data = r["scales"]
    out = root / "figures"
    out.mkdir(exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 12,
            "svg.fonttype": "none",
            "savefig.bbox": "tight",
        }
    )
    written = []

    def save(fig, name):
        fig.tight_layout()
        for suffix in ["png", "svg"]:
            path = out / (name + "." + suffix)
            fig.savefig(path, dpi=300)
            written.append(str(path))
        plt.close(fig)

    labels = [NAMES[m] + f"\nn={data['A']['available'][m]['pairs']}" for m in MODELS]
    for metric, title in TITLES.items():
        fig, ax = plt.subplots(figsize=(11, 4.7))
        values = [data["A"]["available"][m]["metrics"][metric] for m in MODELS]
        ax.bar(
            np.arange(6),
            values,
            color=["#527da5", "#93a4ae", "#b98f73", "#4c9d83", "#9c75ad", "#c6bdab"],
        )
        ax.set_xticks(np.arange(6), labels, fontsize=8)
        ax.set_ylim(-0.05, 1.08)
        ax.set_ylabel("Значение метрики")
        ax.set_title(
            title + " — шкала A (0–3)\nРазные доступные подмножества; сравнение описательное"
        )
        for i, v in enumerate(values):
            ax.text(i, v + 0.025, f"{v:.3f}", ha="center", fontsize=9)
        save(fig, "comparison_" + metric)
    for scale, block in data.items():
        for model in MODELS:
            d = block["available"][model]
            for normalized in [False, True]:
                values = np.array(
                    d["metrics"][
                        "normalized_confusion_matrix" if normalized else "confusion_matrix"
                    ]
                )
                fig, ax = plt.subplots(figsize=(5, 4.4))
                im = ax.imshow(values, cmap="Blues", vmin=0, vmax=1 if normalized else None)
                for (i, j), v in np.ndenumerate(values):
                    ax.text(
                        j,
                        i,
                        f"{v:.2f}" if normalized else str(int(v)),
                        ha="center",
                        va="center",
                        color="white" if v > values.max() * 0.65 else "black",
                    )
                ax.set_xticks(range(len(values)))
                ax.set_yticks(range(len(values)))
                ax.set_xlabel("Оценка метода")
                ax.set_ylabel("Оценка человека")
                ax.set_title(
                    f"{NAMES[model]} · шкала {scale} · n={d['pairs']}\n"
                    + ("Доли внутри человеческого класса" if normalized else "Число пар")
                )
                fig.colorbar(im, ax=ax, label="Доля" if normalized else "Число пар")
                save(fig, f"confusion_{scale}_{model}" + ("_normalized" if normalized else ""))
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    for ax, model in zip(axes.flat, MODELS, strict=True):
        d = data["A"]["available"][model]
        m = d["metrics"]
        x = np.arange(4)
        ax.bar(x - 0.18, m["human_distribution"], width=0.36, label="Человек")
        ax.bar(x + 0.18, m["predicted_distribution"], width=0.36, label="Метод")
        ax.set_xticks(x)
        ax.set_title(f"{NAMES[model]} · n={d['pairs']} · A")
        ax.set_ylabel("Число пар")
        ax.set_xlabel("Релевантность")
        ax.legend(fontsize=8)
    save(fig, "grade_distributions")
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, metric in zip(axes, ["accuracy", "macro_f1", "cohens_kappa"], strict=True):
        x = np.arange(6)
        for index, scale in enumerate(data):
            v = [data[scale]["available"][m]["metrics"][metric] for m in MODELS]
            ax.bar(x + (index - 1) * 0.25, v, width=0.25, label=f"Шкала {scale}")
        ax.set_xticks(x, labels, rotation=35, ha="right", fontsize=7)
        ax.set_ylim(-0.05, 1.05)
        ax.set_title(
            {"accuracy": "Accuracy", "macro_f1": "Macro F1", "cohens_kappa": "Невзвешенная каппа"}[
                metric
            ]
        )
        ax.legend(fontsize=8)
    fig.suptitle("Три шкалы: объединение классов само по себе повышает совпадение", y=1.03)
    save(fig, "three_scales")
    times = {
        m: r["technical"][m]["actual_run_wall_seconds"] / r["technical"][m]["attempted_pairs"]
        for m in ["gemma", "qwen25", "qwen3", KEY]
    }
    times["consensus"] = (
        sum(
            t["actual_run_wall_seconds"]
            for m, t in r["technical"].items()
            if m in ["gemma", "qwen25", "qwen3"]
        )
        / 252
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    for m, t in times.items():
        d = data["A"]["available"][m]
        y = d["metrics"]["quadratic_weighted_kappa"]
        ax.scatter(t, y, s=65)
        ax.annotate(
            f"{NAMES[m]}, n={d['pairs']}",
            (t, y),
            xytext=(5, 7),
            textcoords="offset points",
            fontsize=8,
        )
    ax.set_xlabel("Wall-фазы / число запланированных пар, с")
    ax.set_ylabel("QWK")
    ax.set_title(
        "Согласованность и вычислительное время · шкала A\n"
        "Разные подмножества и условия GPU; это не задержка retrieval онлайн"
    )
    save(fig, "quality_vs_latency")
    fig, ax = plt.subplots(figsize=(9, 5))
    for m in MODELS:
        d = data["A"]["available"][m]
        ax.scatter(d["valid_coverage_of252"], d["metrics"]["accuracy"], s=65)
        ax.annotate(
            f"{NAMES[m]} n={d['pairs']}",
            (d["valid_coverage_of252"], d["metrics"]["accuracy"]),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
        )
    ax.set_xlim(0.3, 1.25)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Доля доступных оценок от252")
    ax.set_ylabel("Точное совпадение")
    ax.set_title("Покрытие и согласованность · шкала A\n* Арбитр и consensus имеют условный отбор")
    save(fig, "coverage_vs_agreement")
    fig, axes = plt.subplots(2, 3, figsize=(13, 8))
    for ax, metric in zip(
        axes.flat,
        [
            "accuracy",
            "macro_f1",
            "quadratic_weighted_kappa",
            "binary_accuracy",
            "severe_disagreement_original",
            "cohens_kappa",
        ],
        strict=True,
    ):
        for i, (name, cohort) in enumerate(data["A"]["cohorts"].items()):
            if name == "all_models":
                continue
            d = cohort["paired_difference_26b_minus_other"]
            v = d["point_difference"][metric]
            ci = d["intervals"][metric]["ci"]
            if v is not None and ci:
                ax.plot(ci, [i, i], color="#4c9d83")
                ax.scatter(v, i, color="#4c9d83")
                ax.text(ci[1] + 0.01, i, f"n={cohort['pairs']}", fontsize=8, va="center")
        ax.axvline(0, color="grey", linestyle="--")
        ax.set_yticks(
            range(4), ["26B − E4B", "26B − Qwen3.8*", "26B − консенсус*", "26B − Qwen2.5"]
        )
        ax.set_title(
            {
                **TITLES,
                "severe_disagreement_original": "Грубое расхождение ≥2",
                "cohens_kappa": "Каппа Коэна",
            }[metric]
        )
        ax.set_xlabel("Разность; 95% ДИ, ресэмплинг по запросам")
    fig.suptitle("Парные разности на совпадающих подмножествах · шкала A", y=1.02)
    save(fig, "paired_confidence_intervals")
    fig, axes = plt.subplots(2, 3, figsize=(14, 9))
    for ax, m in zip(axes.flat, MODELS, strict=True):
        types = data["A"]["available"][m]["by_query_type"]
        names = list(types)
        vals = [types[t]["accuracy"] for t in names]
        ax.barh(range(len(names)), vals)
        ax.set_yticks(
            range(len(names)), [TYPES[t] + f" (n={types[t]['n']})" for t in names], fontsize=8
        )
        ax.set_xlim(0, 1)
        ax.set_title(NAMES[m] + " · шкала A")
        ax.set_xlabel("Точное совпадение")
    save(fig, "agreement_by_query_type")
    pair = data["A"]["cohorts"]["gemma_vs_26b"]
    fig, ax = plt.subplots(figsize=(10, 5))
    names = ["accuracy", "macro_f1", "quadratic_weighted_kappa", "binary_accuracy"]
    x = np.arange(4)
    for i, m in enumerate(["gemma", KEY]):
        ax.bar(
            x + (i - 0.5) * 0.35, [pair["metrics"][m][n] for n in names], width=0.35, label=NAMES[m]
        )
    ax.set_xticks(x, ["Accuracy", "Macro F1", "QWK", "Бинарное совпадение"])
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.set_title(f"Семейство Gemma · шкала A · одинаковые n={pair['pairs']} пар")
    save(fig, "gemma_family_same_cohort")
    fig, ax = plt.subplots(figsize=(11, 5))
    bottom = np.zeros(6)
    for e in range(4):
        v = np.array([data["A"]["available"][m]["metrics"][f"difference_{e}"] for m in MODELS])
        ax.bar(np.arange(6), v, bottom=bottom, label=f"Разность {e}")
        bottom += v
    ax.set_xticks(range(6), labels, fontsize=8)
    ax.set_ylabel("Доля пар")
    ax.set_title("Распределение абсолютной ошибки · шкала A")
    ax.legend(ncols=4)
    save(fig, "absolute_error_distribution")
    return written


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    print({"files": len(figures(p.parse_args().root))})
