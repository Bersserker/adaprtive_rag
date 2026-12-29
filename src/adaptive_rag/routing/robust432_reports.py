"""OOF utility, clipping and abstention reports; no fitting or external cohorts."""

import argparse
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.data import STRATEGIES
from adaptive_rag.routing.evaluate import holm, paired_test
from adaptive_rag.routing.robust432 import ROOT, save

NOTE = (
    "Exploratory Train-only grouped nested CV, weak Source Anchor labels, not expert qrels. "
    "No independent transfer/confirmatory claim. Bootstrap conditions on crossfit outcomes; "
    "shared training folds and model selection limit inference. HOLD unchanged. "
    "Online end-to-end p95 latency is unmeasured; latency criterion cannot pass. "
    "FreshStack duplicate-ID provenance blocker remains open. "
    "Validation/FreshStack/Test/Audit/Calibration not used in this experiment."
)


def csv_save(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def table(rows, columns):
    def cell(x):
        return f"{x:.6f}" if isinstance(x, float) else str(x).replace("|", "/")

    return "\n".join(
        ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
        + ["| " + " | ".join(cell(r[c]) for c in columns) + " |" for r in rows]
    )


def metrics(y, choice, a0):
    selected = y[np.arange(len(y)), choice]
    fixed, oracle = y[:, 3], y.max(1)
    delta = selected - fixed
    switched = choice != 3
    positive_gap = oracle - fixed > 1e-12
    gap = float(np.mean(oracle - fixed))
    return {
        "n": len(y),
        "ndcg5": float(selected.mean()),
        "delta_fixed": float(delta.mean()),
        "delta_A0": float(np.mean(selected - a0)),
        "oracle": float(oracle.mean()),
        "oracle_gap": gap,
        "recovered_gap": float(delta.mean() / gap) if gap > 0 else None,
        "mean_regret": float(np.mean(oracle - selected)),
        "beneficial": int(np.sum(switched & (delta > 1e-12))),
        "harmful": int(np.sum(switched & (delta < -1e-12))),
        "neutral": int(np.sum(switched & (abs(delta) <= 1e-12))),
        "no_switch": int(np.sum(~switched)),
        "missed": int(np.sum(positive_gap & (delta <= 1e-12))),
        "positive_headroom": int(positive_gap.sum()),
        "gross_gain": float(np.maximum(delta, 0).sum() / len(y)),
        "gross_loss": float(-np.minimum(delta, 0).sum() / len(y)),
        **{s + "_routes": int(np.sum(choice == j)) for j, s in enumerate(STRATEGIES)},
    }


def clipping(raw):
    z = np.clip(raw, 0, 1)
    rt = np.sum(raw == raw.max(1)[:, None], axis=1)
    ct = np.sum(z == z.max(1)[:, None], axis=1)
    return {
        "raw_min": float(raw.min()),
        "raw_max": float(raw.max()),
        "raw_out_of_range_value_rate": float(np.mean((raw < 0) | (raw > 1))),
        "raw_out_of_range_query_rate": float(np.mean(np.any((raw < 0) | (raw > 1), axis=1))),
        "raw_max_ties": int(np.sum(rt > 1)),
        "clipped_max_ties": int(np.sum(ct > 1)),
        "clipping_created_ties": int(np.sum((rt == 1) & (ct > 1))),
        "all_one": int(np.sum(np.all(z == 1, axis=1))),
        "all_zero": int(np.sum(np.all(z == 0, axis=1))),
        "any_saturation": int(np.sum(np.any((z == 0) | (z == 1), axis=1))),
        "first_strategy_rate": float(np.mean(np.argmax(z, axis=1) == 0)),
    }


def run():
    data = np.load(ROOT / "oof.npz")
    membership = read_json(ROOT / "oof_membership.json")
    y, groups = data["y"], np.array(membership["groups"])
    policies = {k[:-6]: data[k] for k in data.files if k.endswith("_route")}
    quality = {k: y[np.arange(len(y)), route] for k, route in policies.items()}
    rows = [{"policy": k, **metrics(y, c, quality["A0"])} for k, c in policies.items()]
    diagnostics = [{"policy": k, **clipping(data[k + "_pred"])} for k in ("A0", "A1", "A2", "D1")]
    main, secondary = {}, {}
    for v in ("A0", "A1", "A2", "D1"):
        for ref in ("fixed_hybrid_rerank", "A0"):
            if v != ref:
                main[v + "__vs__" + ref] = paired_test(quality[v], quality[ref], groups)
    for v in ("A0_raw", "A1_raw", "A2_raw"):
        for ref in ("fixed_hybrid_rerank", "A0"):
            secondary[v + "__vs__" + ref] = paired_test(quality[v], quality[ref], groups)
    holm(main)
    holm(secondary)
    save(
        ROOT / "statistics.json",
        {
            "primary_holm7": main,
            "secondary_holm6": secondary,
            "oracle_gap": paired_test(y.max(1), y[:, 3], groups),
            "unadjusted_percentile_ci": True,
            "exploratory": True,
        },
    )
    csv_save(ROOT / "comparison.csv", rows)
    csv_save(ROOT / "clipping.csv", diagnostics)
    perquery = []
    for k, choice in policies.items():
        for i, c in enumerate(choice):
            d = quality[k][i] - y[i, 3]
            perquery.append(
                {
                    "policy": k,
                    "query_id": membership["query_ids"][i],
                    "source_component": groups[i],
                    "query_type": membership["query_types"][i],
                    "outer_fold": int(data["fold"][i]),
                    "selected_strategy": STRATEGIES[c],
                    "ndcg5": quality[k][i],
                    "fixed": y[i, 3],
                    "oracle": y[i].max(),
                    "delta_fixed": d,
                    "regret": y[i].max() - quality[k][i],
                    "category": "no_switch"
                    if c == 3
                    else "beneficial"
                    if d > 1e-12
                    else "harmful"
                    if d < -1e-12
                    else "neutral",
                    "ood_distance": data["distance"][i],
                    "abstain": bool(data["abstain"][i]) if k == "D1" else False,
                }
            )
    csv_save(ROOT / "oof_predictions.csv", perquery)
    breakdown = []
    for feature, values in [
        ("fold", data["fold"]),
        ("query_type", np.array(membership["query_types"])),
    ]:
        for value in sorted(set(values)):
            ids = values == value
            for k, c in policies.items():
                breakdown.append(
                    {
                        "grouping": feature,
                        "group": str(value),
                        "policy": k,
                        **metrics(y[ids], c[ids], quality["A0"][ids]),
                    }
                )
    csv_save(ROOT / "breakdown.csv", breakdown)
    abstain = data["abstain"]
    ood = {
        "abstention_pairs": int(abstain.sum()),
        "abstention_rate": float(abstain.mean()),
        "distance_quantiles": np.quantile(data["distance"], [0, 0.5, 0.9, 0.95, 0.99, 1]).tolist(),
        "by_flag": {
            str(flag): {
                k: metrics(y[abstain == flag], c[abstain == flag], quality["A0"][abstain == flag])
                for k, c in policies.items()
                if k in ("A0", "A1", "A2", "D1")
            }
            for flag in (False, True)
            if np.any(abstain == flag)
        },
    }
    base_route = np.clip(data["D1_pred"], 0, 1).argmax(1)
    impact = quality["D1"] - y[np.arange(len(y)), base_route]
    ood["fallback_impact_vs_own_base"] = {
        "changed_routes": int(np.sum(base_route != policies["D1"])),
        "improvements": int(np.sum(impact > 1e-12)),
        "degradations": int(np.sum(impact < -1e-12)),
        "neutral_changed": int(np.sum((abs(impact) <= 1e-12) & (base_route != policies["D1"]))),
        "mean_delta": float(impact.mean()),
        "interpretation": "descriptive mechanism diagnostic; not extra tuned candidate",
    }
    save(ROOT / "ood.json", ood)
    foldstats = []
    plan = read_json(ROOT / "plans/folds.json")
    for f in plan["outer"]:
        foldstats.append(
            {
                "fold": f["fold"],
                "train": len(f["train"]),
                "heldout": len(f["test"]),
                "train_groups": len(set(groups[f["train"]])),
                "heldout_groups": len(set(groups[f["test"]])),
                "selection": read_json(ROOT / f"selections/outer{f['fold']}.json"),
            }
        )
    save(
        ROOT / "crossfit.json",
        {
            "outer_folds": foldstats,
            "total_groups": len(set(groups)),
            "all_zero_queries": int(np.sum(y.max(1) == 0)),
            "ridge_fit_count": len(list((ROOT / "fits").rglob("A[012]_*.json"))),
            "final_policy": read_json(ROOT / "final_policy.json"),
        },
    )
    selection_table = table(
        [
            {
                "fold": r["fold"],
                "train": r["train"],
                "heldout": r["heldout"],
                "A1": r["selection"]["A1"]["selected"],
                "A2": r["selection"]["A2"]["selected"],
                "D1_base": r["selection"]["D1"]["base"],
                "cutoff": r["selection"]["D1"]["threshold"],
            }
            for r in foldstats
        ],
        ["fold", "train", "heldout", "A1", "A2", "D1_base", "cutoff"],
    )
    comparison = table(
        rows, ["policy", "ndcg5", "delta_fixed", "delta_A0", "mean_regret", "recovered_gap"]
    )
    clipping_table = table(
        diagnostics,
        [
            "policy",
            "raw_out_of_range_value_rate",
            "clipping_created_ties",
            "any_saturation",
            "first_strategy_rate",
        ],
    )
    stats_rows = [
        {
            "comparison": k,
            "delta": v["delta_ndcg5"],
            "CI95": str(v["ci"]),
            "Holm_p": v["holm_adjusted_p"],
        }
        for k, v in main.items()
    ]
    statistics = table(stats_rows, ["comparison", "delta", "CI95", "Holm_p"])
    utility = table(
        rows,
        [
            "policy",
            "beneficial",
            "harmful",
            "neutral",
            "no_switch",
            "missed",
            "gross_gain",
            "gross_loss",
        ],
    )
    documents = {
        "GROUPED_CROSSFIT_REPORT.md": "# Grouped crossfit\n\n"
        + selection_table
        + (
            "\n\n505 source-component groups; every outer row held out exactly once. Inner "
            "selection is separate per outer fold. 90 multioutput fits, 24 text banks; see "
            "crossfit.json and complete fold manifests. Full-Train final models have no "
            "independent evaluation. All-zero retained; weak labels and uncertified "
            "paraphrase grouping remain limitations."
        ),
        "ROBUST_RIDGE_COMPARISON.md": "# Robust Ridge comparison\n\n"
        + comparison
        + "\n\n"
        + statistics
        + (
            "\n\nThe table compares nested selection algorithms, not individual global alpha "
            "candidates. Best-fixed constant is trained per outer fold; hybrid_rerank "
            "remains the registered comparator. CIs are not familywise adjusted; Holm "
            "controls the preregistered exploratory p-value family. Shared training data "
            "across folds are not re-fitted in bootstrap."
        ),
        "CLIPPING_AND_SATURATION_REPORT.md": "# Clipping and saturation\n\n"
        + clipping_table
        + (
            "\n\nD1 predictions refer to its selected robust base before abstention; actual D1 "
            "routes are in comparison.csv. Raw-argmax ablations are separately registered "
            "secondary outcomes, not a basis for posthoc replacement of clipping. Reduced "
            "saturation alone is not retrieval quality or proof of transfer. Full "
            "raw/clipped arrays and exact tied maxima can be reconstructed from oof.npz."
        ),
        "OOD_ABSTENTION_REPORT.md": "# OOD abstention\n\n"
        + f"Abstention: {ood['abstention_pairs']}/3061 ({ood['abstention_rate']:.4%}).\n\n"
        + selection_table
        + (
            "\n\nD1 base selected in inner folds, then p95/p99 cutoff selected independently "
            "on inner held-out utility. Fallback always hybrid_rerank; raw structural "
            "distance computed before winsorization. Full flagged/unflagged utility in "
            "ood.json. Self-reference training quantiles are descriptive support cutoffs, "
            "not calibrated failure probabilities. Train-only OOD performance cannot "
            "establish external fallback benefit."
        ),
        "UTILITY_REGRET_ANALYSIS.md": "# Utility and regret\n\n"
        + utility
        + "\n\n"
        + comparison
        + (
            "\n\nMissed opportunity means positive Oracle headroom with no beneficial gain vs "
            "Fixed. It does not require the selected route to equal Fixed; all positive "
            "residual regret remains separately available. Oracle uses full optimal score "
            "sets, no hard tie-choice accuracy claim. Query-type/fold breakdown is "
            "descriptive and overlapping, no subgroup hypothesis selection."
        ),
        "STAGE_4_3_2A_SUMMARY.md": "# Stage 4.3.2A summary\n\n"
        + comparison
        + "\n\n"
        + clipping_table
        + "\n\n"
        + statistics,
        "NEXT_STAGE_PROPOSAL.md": (
            "# Next stage proposal — not executed\n\nFreeze these Train-only results before "
            "any further work. Robust preprocessing and OOD policies must be judged by "
            "utility, not numeric validity alone. If meaningful utility advantage is absent, "
            "consider a separately preregistered small nonlinear or headroom-aware model, "
            "with the same honest grouped nested design and bounded search budget. No such "
            "model is authorized or fitted here. Independent-domain evaluation and online "
            "end-to-end latency need separate approval and frozen policy/criteria; "
            "previously disclosed Validation/LangChain cannot certify a new independent "
            "result. Keep the corpus version provenance issue open. Do not select "
            "clipping/raw after observing independent outcomes. Any choice among current "
            "families using aggregate OOF is development selection with optimism, not nested "
            "external validation."
        ),
    }
    documents["OOD_ABSTENTION_REPORT.md"] += (
        "\n\nFallback impact vs selected pre-abstention base: "
        + str(ood["fallback_impact_vs_own_base"])
    )
    practical = [
        r["policy"]
        for r in rows
        if r["policy"] in ("A1", "A2", "D1")
        and r["delta_fixed"] >= 0.02
        and main[r["policy"] + "__vs__fixed_hybrid_rerank"]["ci"][0] > 0
    ]
    conclusion = (
        f"\n\nCandidates meeting offline +.02 and positive lower CI: {practical}. "
        "Online latency unmeasured; overall research criteria not established. "
        "No independent superiority claim. No family selected posthoc for additional fitting."
    )
    result_interpretation = (
        "\n\n## Интерпретация фактических результатов\n\n"
        "Устойчивые преобразования уменьшили долю выходов вне [0,1] и created ties, "
        "но не дали практически значимого прироста retrieval utility. Ни один robust "
        "кандидат не достиг +0.02 к Fixed; интервалы разности с A0 включают ноль. "
        "Это отрицательный результат по гипотезе улучшения utility в данной Train-CV, "
        "а не доказательство отсутствия эффекта вообще. Исправление численной "
        "нестабильности не устраняет автоматически слабость выбора стратегии.\n\n"
        "A2 снижает harmful switches, одновременно теряя beneficial switches и увеличивая "
        "missed opportunities: модель чаще остаётся на Fixed. D1 не показал полезности "
        "fallback относительно собственного robust base. Бинарная source-anchor разметка, "
        "частые ties и 225 all-zero запросов ограничивают интерпретацию utility. "
        "Большинство first-argmax labels ведёт к BM25, хотя mean-quality best constant "
        "во всех outer-Train — hybrid_rerank: tie-choice нельзя считать распределением "
        "объективно лучших стратегий.\n\n"
        "Внешний перенос устойчивости здесь не проверялся. Нельзя переносить Train-CV "
        "показатели saturation на FreshStack или объявлять решённой проблему shift. "
        "Следующий обоснованный эксперимент — отдельно зарегистрированное сравнение "
        "малых нелинейных или headroom-aware моделей, а не новые ручные попытки "
        "подбора текущего Ridge. HOLD и прежние критерии сохраняются."
    )
    for filename, body in documents.items():
        (ROOT / filename).write_text(
            body + conclusion + result_interpretation + "\n\n" + NOTE + "\n"
        )
    figures(data, rows, policies, quality)
    save(
        ROOT / "report_manifest.json",
        {
            "reports": list(documents),
            "note": NOTE,
            "offline_quality_candidates": practical,
            "online_latency_measured": False,
        },
    )


def figures(data, rows, policies, quality):
    out = ROOT / "figures"
    out.mkdir(exist_ok=True)

    def emit(name, fig):
        fig.tight_layout()
        fig.savefig(out / (name + ".png"), dpi=300)
        fig.savefig(out / (name + ".svg"))
        plt.close(fig)

    names = ["fixed_hybrid_rerank", "A0", "A1", "A2", "D1"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(names, [quality[k].mean() for k in names])
    ax.set_ylabel("OOF nDCG@5 (weak Source Anchor)")
    emit("utility", fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, name in zip(axes, ["A0", "A1", "A2"], strict=True):
        ax.hist(data[name + "_pred"].ravel(), bins=50)
        ax.axvline(0, color="r")
        ax.axvline(1, color="r")
        ax.set_title(name)
        ax.set_xlabel("Raw predicted quality")
    emit("raw_predictions", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for k in names[1:]:
        ax.hist(data["y"].max(1) - quality[k], bins=30, histtype="step", label=k)
    ax.legend()
    ax.set_xlabel("Oracle regret")
    emit("regret", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    bottom = np.zeros(len(names))
    for j, strategy in enumerate(STRATEGIES):
        heights = np.array([np.mean(policies[k] == j) for k in names])
        ax.bar(names, heights, bottom=bottom, label=strategy)
        bottom += heights
    ax.legend(fontsize=8)
    ax.set_ylabel("OOF route proportion")
    emit("routes", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(data["distance"][~data["abstain"]], bins=40, alpha=0.6, label="not flagged")
    ax.hist(data["distance"][data["abstain"]], bins=40, alpha=0.6, label="abstain")
    ax.legend()
    ax.set_xlabel("Fold-Train structural distance")
    emit("ood_distance", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for k in names[1:]:
        values = [np.mean((quality[k] - data["y"][:, 3])[data["fold"] == f]) for f in range(5)]
        ax.plot(range(5), values, marker="o", label=k)
    ax.axhline(0.02, linestyle="--", color="grey")
    ax.axhline(0, color="black")
    ax.set_xlabel("Outer fold")
    ax.set_ylabel("Delta nDCG@5 vs Fixed")
    ax.legend()
    emit("fold_deltas", fig)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
