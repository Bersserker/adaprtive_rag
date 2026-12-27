# ruff: noqa: E501
"""Offline extension of the unchanged binary pilot; no model execution."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from adaptive_rag.data.io import file_hash, read_json, read_jsonl, write_json
from adaptive_rag.data.pooling import STRATEGIES

TOL = 1e-12
BASELINE = "hybrid_rerank"


def distribution(values: list[float]) -> dict:
    return {
        "mean": float(np.mean(values)),
        "p0": float(np.min(values)),
        **{f"p{p}": float(np.percentile(values, p)) for p in (25, 50, 75, 90, 95, 100)},
        "zero": sum(abs(x) <= TOL for x in values),
        "bins": {
            "(0,.1]": sum(TOL < x <= 0.1 for x in values),
            "(.1,.25]": sum(0.1 < x <= 0.25 for x in values),
            "(.25,.5]": sum(0.25 < x <= 0.5 for x in values),
            "(.5,1]": sum(0.5 < x <= 1 + TOL for x in values),
        },
    }


def analyze(matrix: list[dict], timings: list[dict]) -> tuple[dict, list[dict]]:
    scores, kinds = defaultdict(dict), {}
    for r in matrix:
        q, s = r["query_id"], r["strategy_id"]
        if s not in STRATEGIES or s in scores[q]:
            raise ValueError("Duplicate/unknown matrix cell")
        scores[q][s] = r["ndcg_at_5"]
        kinds[q] = r["query_type"]
    if not scores or any(set(row) != set(STRATEGIES) for row in scores.values()):
        raise ValueError("Incomplete matrix")
    time_by_cell, repeats = defaultdict(list), set()
    for r in timings:
        key = (r["query_id"], r["strategy_id"])
        repeat = (*key, r["repetition"])
        if (
            key[0] not in scores
            or key[1] not in STRATEGIES
            or repeat in repeats
            or r["measurement"] != "online_pipeline"
            or r["milliseconds"] < 0
        ):
            raise ValueError("Invalid timing")
        repeats.add(repeat)
        time_by_cell[key].append(r["milliseconds"])
    if any(len(time_by_cell[q, s]) != 2 for q in scores for s in STRATEGIES):
        raise ValueError("Requires two saved online timings per pilot cell")
    unique, optimal, strict = Counter(), Counter(), Counter()
    tie_members, tie_sets, tie_sizes = defaultdict(Counter), Counter(), Counter()
    pairwise = {s: {t: Counter(win=0, loss=0, tie=0) for t in STRATEGIES} for s in STRATEGIES}
    by_type = {}
    regrets = {s: [] for s in STRATEGIES}
    per_query = []
    cheaper = {s: Counter(equal=0, equal_nonzero=0, at_least=0) for s in STRATEGIES[:-1]}
    theoretical, fastest = Counter(), Counter()
    base_times, replay_times = [], []
    for q in sorted(scores):
        row = scores[q]
        maximum = max(row.values())
        optima = [s for s in STRATEGIES if abs(row[s] - maximum) <= TOL]
        zeros = maximum <= TOL
        kind = kinds[q]
        group = by_type.setdefault(
            kind,
            {"n": 0, "all_zero": 0, "gap_sum": 0, "score_sums": dict.fromkeys(STRATEGIES, 0.0)},
        )
        group["n"] += 1
        group["all_zero"] += int(zeros)
        gap = maximum - row[BASELINE]
        group["gap_sum"] += gap
        for s in STRATEGIES:
            group["score_sums"][s] += row[s]
            regrets[s].append(maximum - row[s])
            strict[s] += int(row[s] > row[BASELINE] + TOL)
            if s != BASELINE:
                equal = abs(row[s] - row[BASELINE]) <= TOL
                cheaper[s]["equal"] += int(equal)
                cheaper[s]["equal_nonzero"] += int(equal and row[BASELINE] > TOL)
                cheaper[s]["at_least"] += int(row[s] >= row[BASELINE] - TOL)
            for t in STRATEGIES:
                delta = row[s] - row[t]
                pairwise[s][t]["win" if delta > TOL else "loss" if delta < -TOL else "tie"] += 1
        optimal.update(optima)
        tie_sizes[len(optima)] += 1
        if len(optima) == 1:
            unique.update(optima)
        else:
            tie_sets[" + ".join(optima)] += 1
            for s in optima:
                tie_members[s][f"{len(optima)}_way"] += 1
                tie_members[s]["all_zero"] += int(zeros)
        means = {s: float(np.mean(time_by_cell[q, s])) for s in STRATEGIES}
        cheap = optima[
            0
        ]  # Structural cost order; not the historical deterministic label frequency.
        fast = min(optima, key=lambda s: (means[s], STRATEGIES.index(s)))
        theoretical[cheap] += 1
        fastest[fast] += 1
        base_times.append(means[BASELINE])
        replay_times.append(means[fast])
        per_query.append(
            {
                "query_id": q,
                "query_type": kind,
                "all_zero": zeros,
                "optimal_strategies": "|".join(optima),
                "oracle_gap": gap,
                "structural_cheapest_optimum": cheap,
                "hindsight_fastest_optimum": fast,
                "baseline_saved_mean_ms": means[BASELINE],
                "hindsight_selected_saved_mean_ms": means[fast],
                **{f"regret_{s}": maximum - row[s] for s in STRATEGIES},
            }
        )
    n = len(scores)
    total_gap = sum(r["oracle_gap"] for r in per_query)
    for group in by_type.values():
        group["mean_ndcg_at_5"] = {s: v / group["n"] for s, v in group.pop("score_sums").items()}
        group["mean_gap"] = group["gap_sum"] / group["n"]
        group["overall_gap_contribution"] = group["gap_sum"] / n
        group["share_of_gap"] = group["gap_sum"] / total_gap if total_gap else None
    cost = {
        "structural_cheapest_optimum_counts": dict(theoretical),
        "baseline_rerank_calls": n,
        "selected_rerank_calls": theoretical[BASELINE],
        "avoided_rerank_calls": n - theoretical[BASELINE],
        "baseline_reranked_pairs": n * 50,
        "selected_reranked_pairs": theoretical[BASELINE] * 50,
        "baseline_query_embedding_calls": n,
        "selected_query_embedding_calls": n - theoretical["bm25"],
        "assumption": "Structural order BM25, dense, hybrid_rrf, hybrid_rerank; 50 rerank candidates; perfect oracle, zero decision cost",
    }
    replay = {
        "hindsight_fastest_optimum_counts": dict(fastest),
        "baseline_saved_ms_sum": sum(base_times),
        "selected_saved_ms_sum": sum(replay_times),
        "saved_ms_sum": sum(base_times) - sum(replay_times),
        "fraction_saved": 1 - sum(replay_times) / sum(base_times),
        "baseline_saved_mean_ms": float(np.mean(base_times)),
        "selected_saved_mean_ms": float(np.mean(replay_times)),
        "not_online_policy_latency": True,
        "limitation": "Per-query minimum over two historical call means selected with quality and timing hindsight; no router/probe/model-loading cost; not a measured deployable speedup",
    }
    actual = {
        s: {
            "n": len(v := [r["milliseconds"] for r in timings if r["strategy_id"] == s]),
            "p50_ms": float(np.percentile(v, 50)),
            "p95_ms": float(np.percentile(v, 95)),
        }
        for s in STRATEGIES
    }
    equal_any = sum(
        any(abs(scores[q][s] - scores[q][BASELINE]) <= TOL for s in STRATEGIES[:-1]) for q in scores
    )
    at_least_any = sum(
        any(scores[q][s] >= scores[q][BASELINE] - TOL for s in STRATEGIES[:-1]) for q in scores
    )
    return {
        "queries": n,
        "tolerance": TOL,
        "baseline": BASELINE,
        "unique_wins": {s: unique[s] for s in STRATEGIES},
        "all_optimal_ties_inclusive_wins": {s: optimal[s] for s in STRATEGIES},
        "strict_wins_over_baseline": {s: strict[s] for s in STRATEGIES},
        "tie_size_distribution": dict(tie_sizes),
        "optimal_tie_sets": dict(tie_sets),
        "optimal_tie_membership_by_strategy": dict(tie_members),
        "all_zero": sum(p["all_zero"] for p in per_query),
        "pairwise_win_loss_tie": pairwise,
        "by_query_type": by_type,
        "regret_distribution": {s: distribution(v) for s, v in regrets.items()},
        "cheaper_strategy_equal_baseline": cheaper,
        "any_cheaper_equal_baseline_queries": equal_any,
        "any_cheaper_at_least_baseline_queries": at_least_any,
        "theoretical_compute": cost,
        "hindsight_timing_replay": replay,
        "actual_stage3_online_latency": actual,
        "tie_choice_is_not_objective_winner_distribution": True,
    }, per_query


def table(headers, rows):
    return "\n".join(
        [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *("| " + " | ".join(map(str, r)) + " |" for r in rows),
        ]
    )


def report(run: Path, output: Path) -> dict:
    if output.exists():
        raise ValueError("Choose a fresh analysis output directory")
    manifest = read_json(run / "run_manifest.json")
    for name in ("pilot_matrix.jsonl", "pilot_timings.jsonl"):
        if file_hash(run / name) != manifest["output_sha256"][name]:
            raise ValueError("Changed pilot input")
    result, rows = analyze(
        read_jsonl(run / "pilot_matrix.jsonl"), read_jsonl(run / "pilot_timings.jsonl")
    )
    result["input_sha256"] = {
        str(run / name): file_hash(run / name)
        for name in ("pilot_matrix.jsonl", "pilot_timings.jsonl")
    }
    write_json(output / "PILOT_EXTENDED.json", result)
    with (output / "REGRET_PER_QUERY.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    blocks = [
        "# Этап 3.1: дополнительный анализ Binary Pilot Oracle\n",
        "200 train-запросов; прежние source-anchor binary qrels. Это exploratory post-hoc анализ сохранённых артефактов. hybrid_rerank — заранее выбранный validation baseline. Никакого нового retrieval, test или обучения. Допуск равенства 1e-12.\n",
        "## Победы и ties\n",
        table(
            ["Стратегия", "Единоличные", "Все optimal ties включены", "Strict > baseline"],
            [
                (
                    s,
                    result["unique_wins"][s],
                    result["all_optimal_ties_inclusive_wins"][s],
                    result["strict_wins_over_baseline"][s],
                )
                for s in STRATEGIES
            ],
        ),
        f"\nРаспределение размера optimal set: {result['tie_size_distribution']}. All-zero: {result['all_zero']}. Все четыре стратегии считаются tied optima в all-zero; это не успешные ответы. Сумма ties-inclusive побед превышает 200. Deterministic tie-choice не является объективной частотой лучших стратегий.\n",
        table(["Набор tied optima", "Запросов"], sorted(result["optimal_tie_sets"].items())),
        "\n"
        + table(
            ["Стратегия", "2-way", "3-way", "4-way", "В том числе all-zero"],
            [
                (
                    s,
                    *(
                        result["optimal_tie_membership_by_strategy"][s].get(k, 0)
                        for k in ("2_way", "3_way", "4_way", "all_zero")
                    ),
                )
                for s in STRATEGIES
            ],
        ),
        "\n## Pairwise win/loss/tie\nСтрока сравнивается со столбцом; любая равная оценка, включая неоптимальную и нулевую, — tie.\n",
        table(
            ["Стратегия", *STRATEGIES],
            [
                (
                    s,
                    *(
                        "/".join(
                            str(result["pairwise_win_loss_tie"][s][t][k])
                            for k in ("win", "loss", "tie")
                        )
                        for t in STRATEGIES
                    ),
                )
                for s in STRATEGIES
            ],
        ),
        "\n## Типы запросов и вклад в Gap\nТипы — прежние эвристические query-only категории, не экспертная разметка. Вклад = сумма gap типа / 200; доля = сумма gap типа / сумму всех gap.\n",
        table(
            ["Тип", "n", "all-zero", *STRATEGIES, "Mean Gap", "Вклад", "Доля Gap"],
            [
                (
                    t,
                    g["n"],
                    g["all_zero"],
                    *(f"{g['mean_ndcg_at_5'][s]:.6f}" for s in STRATEGIES),
                    f"{g['mean_gap']:.6f}",
                    f"{g['overall_gap_contribution']:.6f}",
                    f"{g['share_of_gap']:.2%}",
                )
                for t, g in sorted(result["by_query_type"].items())
            ],
        ),
        "\n## Regret относительно Oracle\nДля каждой фиксированной стратегии: max quality − quality. Все 200 запросов, включая нулевые. Полные значения в REGRET_PER_QUERY.csv.\n",
        table(
            [
                "Стратегия",
                "Mean",
                "Zero",
                "p25",
                "p50",
                "p75",
                "p90",
                "p95",
                "max",
                "(0,.1]",
                "(.1,.25]",
                "(.25,.5]",
                "(.5,1]",
            ],
            [
                (
                    s,
                    f"{d['mean']:.6f}",
                    d["zero"],
                    *(f"{d[k]:.6f}" for k in ("p25", "p50", "p75", "p90", "p95", "p100")),
                    *d["bins"].values(),
                )
                for s, d in result["regret_distribution"].items()
            ],
        ),
        "\n## Более дешёвые стратегии\nСтруктурная стоимость: BM25 < dense < hybrid_rrf < hybrid_rerank. Это предположение о компонентах, а не строгий порядок каждой online задержки.\n",
        table(
            ["Стратегия", "Равно baseline", "Равно ненулевому baseline", ">= baseline"],
            [
                (s, c["equal"], c["equal_nonzero"], c["at_least"])
                for s, c in result["cheaper_strategy_equal_baseline"].items()
            ],
        ),
        f"\nХотя бы одна более дешёвая стратегия равна baseline на {result['any_cheaper_equal_baseline_queries']} запросах; не хуже — на {result['any_cheaper_at_least_baseline_queries']}.\n",
        "\n## Теоретическая экономия компонентов\n",
        "```json\n"
        + json.dumps(result["theoretical_compute"], ensure_ascii=False, indent=2)
        + "\n```",
        "\n## Ретроспективный выбор самой быстрой optimal strategy\nВыбор по средней из двух сохранённых online длительностей для каждого query/strategy. Качество и длительности известны заранее; это оптимистичный offline расчет.\n",
        "```json\n"
        + json.dumps(result["hindsight_timing_replay"], ensure_ascii=False, indent=2)
        + "\n```",
        "\n## Фактически измеренная online latency этапа 3\nЭто отдельные вызовы фиксированных pipeline, 400 на стратегию. Новая online policy не измерялась.\n",
        table(
            ["Стратегия", "n", "p50 ms", "p95 ms"],
            [
                (s, a["n"], f"{a['p50_ms']:.3f}", f"{a['p95_ms']:.3f}")
                for s, a in result["actual_stage3_online_latency"].items()
            ],
        ),
        "\n## Ограничения\nНеизвестные пары численно равны 0 только в исходном binary pilot; метрика может менять победителей после независимой разметки. Нулевые ties не означают answerability. Пул Top-5 не исчерпывает корпус. Категории эвристические; выводы подгрупп описательные. Ретроспективный выбор использует недоступные online qrels и шумные тайминги двух повторов; расходы выбора, загрузки и генерации не включены. Расходы компонентов не являются FLOPs/энергией. Этот анализ не меняет исходный протокол, baseline или научный HOLD.\n",
    ]
    (output / "PILOT_EXTENDED_REPORT.md").write_text("\n\n".join(blocks), encoding="utf-8")
    return result
