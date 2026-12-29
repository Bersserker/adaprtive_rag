"""Archived-probe Train-only utility, coverage, cost and restricted Oracle reports."""

import argparse
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr, wasserstein_distance
from sklearn.metrics import average_precision_score, roc_auc_score

from adaptive_rag.data.io import read_json
from adaptive_rag.routing.benefit432b_reports import regression_errors
from adaptive_rag.routing.evaluate import holm, paired_test
from adaptive_rag.routing.probe433 import FEATURE_NAMES, ROOT
from adaptive_rag.routing.robust432 import save
from adaptive_rag.routing.robust432_reports import csv_save, metrics, table

NOTE = (
    "Exploratory Train-only post-probe routing; weak Source Anchor labels, not expert qrels. "
    "Same3061queries/505groups and previous folds. Conditional bootstrap does not refit shared "
    "foldTrain/model selection. Unadjusted CIs and preregistered Holm families reported separately. "
    "No independent superiority claim. No new retrieval/encoder/reranker/LLM/external evaluation. "
    "Full online probe cost must be charged, even for BM25 route. Cached replay is not online latency. "
    "Online p95criterion unmeasured; HOLD and FreshStack provenance blocker remain open."
)

COST_DAG = (
    "# Routing computational DAG / future E2E protocol\n\nP1/P2 are POST-PROBE, not "
    "pure query-only. Current experiment uses archived real\nrankings for offline "
    "quality; its runtime/zero new forwards is not deployment cost.\nOriginal pool "
    "uses BM25/Dense50,RRFconstant60,reranker50. Savedfeaturedepth10 does\nnot reduce "
    "the pool; RRFTop10 requires canonicalfusion of parents50.\n\n```mermaid\nflowchart "
    "TD\n  Q[Query] --> B[BM25 top50]\n  Q --> E[Single frozen BGE query encoding]\n  E "
    "--> D[Dense top50]\n  B --> F[Canonical RRF union / top50]\n  D --> F\n  B --> "
    "P[Top10 score and rank probe features]\n  D --> P\n  F --> P\n  Q --> T[P2 "
    "technical query features]\n  E --> T\n  P --> R[Router inference]\n  T --> R\n  R "
    "--> S{Selected route}\n  S --> M[Reuse BM25 ranking]\n  S --> N[Reuse Dense "
    "ranking]\n  S --> H[Reuse RRF ranking]\n  S --> K[Rerank existing fused "
    "top50]\n```\n\n| Policy/route | Query technical/semantic input | Query embedding | "
    "BM25 | Dense | RRF | Probe features/router | Reranker |\n| --- | --- | --- | --- "
    "| --- | --- | --- | --- |\n| Fixed hybrid_rerank | no query router | once "
    "|50|50|once|none|50pairs|\n| P0→BM25 | A2technical+BGE |once for query "
    "features|10 output|none|none|query router only|none|\n| P0→Dense | "
    "A2technical+BGE |once, reuse for Dense|none|10 output|none|query router "
    "only|none|\n| P0→RRF/rerank | A2technical+BGE |once, reuse for "
    "Dense|50|50|once|query router only|only rerank route50pairs|\n| P1→any | no "
    "query input to router, but Dense needs encoding "
    "|once|50|50|once|all38+router|only rerank route50pairs|\n| P2→any | "
    "A2technical+BGE, reuse probe encoding |once|50|50|once|all38+router|only rerank "
    "route50pairs|\n\nSelecting BM25 after P1/P2 cannot recover Dense/embedding/RRF "
    "costs already paid.\nDo not sum entire stand-alone pipeline latencies and "
    "doublecharge shared work.\nNo observed latency saving is claimed. Singlegraph "
    "reusable intermediates must be\nimplemented/verified on actual futureonline "
    "path. P1 skips technical input but\nstill pays mandatoryDense queryencoding. P2 "
    "no second embedding. Tokenization/\ntechnical extraction not automatically free; "
    "account actualwork separately.\n\nTheoretical reranker-call fraction equals "
    "fraction selectinghybrid_rerank; it\nignores feature/router/probe overhead and "
    "is NOT speedup or p95 estimate.\n\nFuture benchmarking needs separate approval "
    "and frozen policies/configs. Same\nUbuntu hardware/device/FP16/index/model "
    "revisions/threads,batch1,synchronized GPU,\ncommonqueryuniverse and seeded "
    "interleavedpairedqueryorder. Record CPU/GPU model,\nsoftware/power state. Warm "
    "models/indexes first; predeclare50warmupqueries/onepass\nexcluded, then "
    "allpermittedbenchmarkqueries in3passes. Distinguish warmindex/model\nfrom "
    "forbidden perquery embedding/ranking responsecache; no savedquerylookup "
    "in\nonline path. Keep coldstartup/indexbuild separately. Measure p50/p95E2E wall "
    "time\nfrom query input to finalTop5, plus "
    "embedding,sparse,dense,fusion,feature,router,\nreranker spans and callcounters. "
    "No tokenization/feature costs omitted. Report\npairedquery-cluster bootstrapCI "
    "and p95ratio toFixed on same regime; check literal\np95<=1.2×Fixed only with "
    "these measurements, not archivedtimings or syntheticwork.\nCorpus/rank/qrel "
    "provenance limitations and separate independent-split approval\nmust be resolved "
    "for confirmatory claims. No benchmark performed in this stage.\n"
)


def run():
    d = np.load(ROOT / "oof.npz")
    y = d["y"]
    member = read_json(ROOT / "oof_membership.json")
    groups = np.array(member["groups"])
    policies = {k[:-6]: d[k] for k in d.files if k.endswith("_route")}
    quality = {k: y[np.arange(len(y)), c] for k, c in policies.items()}
    rows = []
    for k, c in policies.items():
        r = {
            "policy": k,
            **metrics(y, c, quality["A0"]),
            "delta_P0": float(np.mean(quality[k] - quality["P0"])),
        }
        r["loss_fraction_of_gain"] = (
            r["gross_loss"] / r["gross_gain"] if r["gross_gain"] > 0 else None
        )
        rows.append(r)
    csv_save(ROOT / "comparison.csv", rows)
    primary, secondary, boot = {}, {}, {}
    ordered = sorted(set(groups))
    pos = [np.flatnonzero(groups == g) for g in ordered]
    sizes = np.array([len(p) for p in pos])
    draws = np.random.default_rng(42).integers(0, len(pos), (2000, len(pos)))
    for name in ("P1", "P2", "R1", "R2"):
        refs = ("fixed_hybrid_rerank", "P0") if name.startswith("P") else ("fixed_hybrid_rerank",)
        for ref in refs:
            key = name + "__vs__" + ref
            dest = primary if name.startswith("P") else secondary
            dest[key] = paired_test(quality[name], quality[ref], groups)
            delta = quality[name] - quality[ref]
            sums = np.array([delta[p].sum() for p in pos])
            boot[key] = sums[draws].sum(1) / sizes[draws].sum(1)
    holm(primary)
    holm(secondary)
    oracle4, oracle2 = y.max(1), y[:, 2:].max(1)
    gaps = {}
    for name, value in (("oracle4", oracle4), ("oracle2", oracle2)):
        delta = value - y[:, 3]
        sums = np.array([delta[p].sum() for p in pos])
        boot[name] = sums[draws].sum(1) / sizes[draws].sum(1)
        gaps[name] = {
            "oracle": float(value.mean()),
            "fixed": float(y[:, 3].mean()),
            "gap": float(delta.mean()),
            "ci": np.quantile(boot[name], [0.025, 0.975]).tolist(),
            "positive_queries": int(np.sum(delta > 1e-12)),
        }
    np.savez_compressed(ROOT / "bootstrap.npz", draws=draws, sizes=sizes, **boot)
    save(
        ROOT / "statistics.json",
        {"primary_holm4": primary, "secondary_holm2": secondary, "gaps": gaps, "groups": ordered},
    )
    skip = {
        "rrf_strictly_better": int(np.sum(y[:, 2] > y[:, 3] + 1e-12)),
        "rrf_tied": int(np.sum(abs(y[:, 2] - y[:, 3]) <= 1e-12)),
        "rrf_worse": int(np.sum(y[:, 2] < y[:, 3] - 1e-12)),
        "oracle_skip_without_quality_loss": int(np.sum(y[:, 2] >= y[:, 3] - 1e-12)),
        "all_zero": int(np.sum(y.max(1) <= 1e-12)),
        "online_savings_measured": False,
    }
    save(
        ROOT / "adaptive_reranking.json",
        {
            **gaps["oracle2"],
            **skip,
            "primary_four_strategy_gap": gaps["oracle4"]["gap"],
            "meaningful_potential": gaps["oracle2"]["gap"] >= 0.02 and gaps["oracle2"]["ci"][0] > 0,
        },
    )
    probe = np.load(ROOT / "probe_features.npy")
    coverage, shift, association = [], [], []
    plan = read_json(ROOT / "plans/folds.json")
    for j, name in enumerate(FEATURE_NAMES):
        col = probe[:, j]
        coverage.append(
            {
                "feature": name,
                "n": len(col),
                "missing": int(np.isnan(col).sum()),
                "inf": int(np.isinf(col).sum()),
                "min": float(col.min()),
                "max": float(col.max()),
                "mean": float(col.mean()),
                "std": float(col.std()),
                "constant": bool(np.ptp(col) <= 1e-12),
            }
        )
        association.append(
            {
                "feature": name,
                "headroom_spearman": float(spearmanr(col, oracle4 - y[:, 3]).statistic)
                if np.ptp(col) > 1e-12
                else None,
            }
        )
        for f in plan["outer"]:
            a, b = col[f["train"]], col[f["test"]]
            q = np.quantile(a, [0.25, 0.75])
            scale = q[1] - q[0]
            if scale <= 1e-12:
                scale = a.std() if a.std() > 1e-12 else 1.0
            shift.append(
                {
                    "fold": f["fold"],
                    "feature": name,
                    "train_min": float(a.min()),
                    "train_max": float(a.max()),
                    "train_mean": float(a.mean()),
                    "heldout_mean": float(b.mean()),
                    "wasserstein": float(wasserstein_distance(a, b)),
                    "scaled_wasserstein": float(wasserstein_distance(a, b) / scale),
                    "outside_train_range": float(np.mean((b < a.min()) | (b > a.max()))),
                }
            )
    csv_save(ROOT / "feature_coverage.csv", coverage)
    csv_save(ROOT / "feature_shift.csv", shift)
    csv_save(ROOT / "feature_headroom_association.csv", association)
    target = y[:, :3] - y[:, 3, None]
    errors = sum(
        [regression_errors(d[f + "_advantage"], target, f) for f in ("P0", "P1", "P2")], []
    )
    csv_save(ROOT / "advantage_errors.csv", errors)
    headroom = []
    for name in ("P0", "P1", "P2"):
        score = d[name + "_advantage"].max(1)
        truth = oracle4 - y[:, 3] > 1e-12
        headroom.append(
            {
                "policy": name,
                "roc_auc": float(roc_auc_score(truth, score)),
                "AP": float(average_precision_score(truth, score)),
                "prevalence": float(truth.mean()),
                "score_min": float(score.min()),
                "score_max": float(score.max()),
            }
        )
    csv_save(ROOT / "headroom.csv", headroom)
    perquery, breakdown = [], []
    for name, choice in policies.items():
        for i, c in enumerate(choice):
            delta = quality[name][i] - y[i, 3]
            perquery.append(
                {
                    "policy": name,
                    "query_id": member["query_ids"][i],
                    "source_component": groups[i],
                    "query_type": member["query_types"][i],
                    "outer_fold": int(d["fold"][i]),
                    "selected_strategy": ("bm25", "dense", "hybrid_rrf", "hybrid_rerank")[c],
                    "ndcg5": quality[name][i],
                    "fixed": y[i, 3],
                    "oracle": oracle4[i],
                    "regret": oracle4[i] - quality[name][i],
                    "delta_fixed": delta,
                    "category": "no_switch"
                    if c == 3
                    else "beneficial"
                    if delta > 1e-12
                    else "harmful"
                    if delta < -1e-12
                    else "neutral",
                }
            )
    csv_save(ROOT / "oof_predictions.csv", perquery)
    for grouping, values in [
        ("query_type", np.array(member["query_types"])),
        ("all_zero", y.max(1) <= 1e-12),
        ("outer_fold", d["fold"]),
    ]:
        for value in sorted(set(values)):
            mask = values == value
            for name in ("P0", "P1", "P2", "R1", "R2"):
                breakdown.append(
                    {
                        "grouping": grouping,
                        "group": str(value),
                        "policy": name,
                        **metrics(y[mask], policies[name][mask], quality["A0"][mask]),
                    }
                )
    csv_save(ROOT / "breakdown.csv", breakdown)
    timings = [read_json(p) for p in sorted((ROOT / "fits").rglob("head*.json"))]
    state = read_json(ROOT / "status.json")
    save(
        ROOT / "execution_cost.json",
        {
            "new_head_fits": len(timings),
            "fit_seconds": sum(p["fit_seconds"] for p in timings),
            "worker_wall_seconds": (
                datetime.fromisoformat(state["completed_at"])
                - datetime.fromisoformat(state["started_at"])
            ).total_seconds(),
            "new_retrieval": 0,
            "new_encoder": 0,
            "new_reranker": 0,
            "online_latency_measured": False,
            "theoretical_reranker_fraction": {
                k: float(np.mean(policies[k] == 3)) for k in ("P0", "P1", "P2", "R1", "R2")
            },
        },
    )
    reports(rows, primary, secondary, gaps, skip, coverage, shift, errors, headroom)
    figures(rows, primary, quality, y, probe, shift)


def reports(rows, primary, secondary, gaps, skip, coverage, shift, errors, headroom):
    comparison = table(
        rows,
        [
            "policy",
            "ndcg5",
            "delta_fixed",
            "delta_P0",
            "mean_regret",
            "recovered_gap",
            "beneficial",
            "harmful",
            "missed",
        ],
    )
    stats = table(
        [
            {
                "comparison": k,
                "delta": v["delta_ndcg5"],
                "CI95": str(v["ci"]),
                "Holm_p": v["holm_adjusted_p"],
            }
            for k, v in primary.items()
        ],
        ["comparison", "delta", "CI95", "Holm_p"],
    )
    relative = table(
        [r for r in errors if r["outcome"] == "all"],
        ["policy", "strategy", "prediction_min", "prediction_max", "rmse", "mae", "spearman"],
    )
    selector = []
    for i in range(5):
        s = read_json(ROOT / f"selections/outer{i}_inner.json")
        selector.append({"fold": i, "P1": s["P1"]["selected"], "P2": s["P2"]["selected"]})
    selected = table(selector, ["fold", "P1", "P2"])
    byname = {r["policy"]: r for r in rows}
    practical = [
        k
        for k in ("P1", "P2")
        if byname[k]["delta_fixed"] >= 0.02
        and primary[k + "__vs__fixed_hybrid_rerank"]["ci"][0] > 0
    ]
    info = [k for k in ("P1", "P2") if primary[k + "__vs__P0"]["ci"][0] > 0]
    conclusion = (
        f"Offline practical+.02/positiveCI candidates: {practical}. "
        f"Positive unadjusted lowerCI vsP0: {info}. "
        "Holm p-values assessed separately; latencycriterionunmeasured, no overallPASS."
    )
    docs = {
        "RETRIEVAL_PROBE_DATA_AUDIT.md": (
            "# Архивированные first-stage данные\n\nTrain3061, all3backends have realTop10 "
            "finite ordered unique-ID rankings. Structural audit/provenance in "
            "plans/data_audit.json; sanitized strict allowlist in plans/probe_inputs.jsonl. "
            "Existing archive realpoolparent50,RRF60 preserved. No "
            "replay/newretrieval/encoder/reranker. Depth20 unavailable and not imputed; "
            "retained_count10 does not mean fullcandidatecount. Mixed tracecandidate_union "
            "deliberately not used. Original scores/ranks from olderStage3 andStage4.1 "
            "shares frozenconfiguration; sourceSHAs preserved. No "
            "qrels/metrics/anchors/finalrerank in feature inputs."
        ),
        "PROBE_FEATURE_SHIFT_AND_COVERAGE.md": "# Coverage / within-Train feature shift\n\n"
        + table(coverage, ["feature", "n", "missing", "inf", "min", "max", "std", "constant"])
        + (
            "\n\n190foldTrain-to-heldout feature comparisons in feature_shift.csv. Reference "
            "min/max/IQR fallbackSD/1 from outerTrain only. This is grouped-Train coverage, "
            "not external-domain evidence; no tuning from these diagnostics. "
            "Constantretained_count columns are reported, not deleted after viewing utility. "
            "feature_headroom_association.csv is descriptive, correlated/multiple tests, not "
            "causal importance or feature selection."
        ),
        "QUERY_VS_RETRIEVAL_FEATURES_REPORT.md": "# Query-only versus post-probe features\n\n"
        + comparison
        + "\n\n"
        + stats
        + "\n\n"
        + table(headroom, ["policy", "roc_auc", "AP", "prevalence"])
        + (
            "\n\nP0 exact previousB1 reused. P1probe38/P2query1065+probe38 "
            "same2depth×4threshold budget and same folds/targets. Representation is the "
            "factor under study. Any selected-family preference by aggregateOOF would be "
            "development selection with optimism. Query-only cannot be credited with "
            "post-probe information; both new routes need actualprobeonline."
        ),
        "RETRIEVAL_AWARE_ROUTER_REPORT.md": "# Post-probe nonlinear advantage routing\n\n"
        + comparison
        + "\n\n"
        + selected
        + "\n\n"
        + relative
        + (
            "\n\nConditional beneficial/neutral/harm magnitude errors, type/allzero/fold "
            "breakdown and perquery outputs saved. No sourceID/anchor/quality features. RRF "
            "is actually executed before predicting, never an unpaid not-yet-executed "
            "result. Finalmodels chosen viafullTraininnerCV, no independent evaluation. "
            "Limited retainedTop10 and weak SourceAnchor labels bound interpretations."
        ),
        "ADAPTIVE_RERANKING_ORACLE_REPORT.md": "# Secondary RRF / reranker Oracle\n\n"
        + table(
            [{"subset": k, **v} for k, v in gaps.items()],
            ["subset", "oracle", "fixed", "gap", "ci", "positive_queries"],
        )
        + "\n\n"
        + str(skip)
        + "\n\n"
        + table(
            [r for r in rows if r["policy"] in ("R1", "R2", "fixed_hybrid_rerank")],
            ["policy", "ndcg5", "delta_fixed", "beneficial", "harmful", "neutral", "no_switch"],
        )
        + "\n\nSecondary Holmfamily2: "
        + str(secondary)
        + (
            "\n\nOracle is retrospective potential, not operational quality/cost. R1/R2 use "
            "onlyRRFhead with MAIN4strategy inner-selected threshold; no separate binary "
            "tuning. Do not substitute subsetOracle for fullOracle or declare learnedpolicy "
            "reaches ceiling. Numeric tiedquality inclallzero is not expert equivalence. "
            "Reranker-call reduction is theoretical, not measured speedup."
        ),
        "ROUTING_COST_DAG.md": COST_DAG,
        "STAGE_4_3_3_SUMMARY.md": "# Stage4.3.3 — фактические результаты\n\n"
        + comparison
        + "\n\n"
        + stats
        + "\n\n"
        + table(headroom, ["policy", "roc_auc", "AP", "prevalence"])
        + "\n\nTwo-strategy Oracle: "
        + str(gaps["oracle2"])
        + "\n\n"
        + selected,
        "NEXT_STAGE_PROPOSAL.md": (
            "# Дальнейшие шаги — только proposal\n\nНе расширять search space автоматически. "
            "Если появились полезные probe signals, сначала separately approve cost-aware "
            "post-probe policy and actualE2Ebenchmark; pay Dense evenifBM25 chosen. Consider "
            "restricted adaptive reranking only with preregistered budget/threshold "
            "selection, never retrospectively choose freeprobe. If practicalgain absent, "
            "retain negative feasibility result and request independentexpert validation of "
            "weaklabels/poolcompleteness before further tuning. Full independent "
            "cohort/online benchmark needs separatefreeze/approval; no "
            "reserved/Test/Audit/Calibration access automatic. Resolve FreshStack "
            "duplicate-ID provenance under separate decision. HOLD remains."
        ),
    }
    findings = (
        "\n\n## Интерпретация результатов\n\n"
        "P2 улучшает Fixed на.003752 (CI[.001577,.006335],Holmp.0040), "
        "но не достигает+.02. Прибавка кP0=.002322,CI[−.000210,.005153], "
        "Holmp.2553: дополнительная utility относительно query-only не установлена. "
        "P1 почти повторяетFixed:6beneficial/5harmful/20neutral/3030noswitch. "
        "P2:44beneficial/18harmful/89neutral/2910noswitch,493/537missed; "
        "5.02%четырёхстратегийногоGap против1.91%P0. Harmfulloss поглощает38.07%grossgain.\n\n"
        "HeadroomAUC/AP: P0 .558/.231, P1 .389/.140, P2 .460/.190. "
        "Улучшения глобального ранжирования headroom не видно; maxpredictedadvantage "
        "не вероятность headroom, а оптимизация ожидаемого gain отличается от binary "
        "detection. Нельзя объявлять доказанную информационную достаточность/потолок "
        "по одному AUC или небольшому выбранному utility gain.\n\n"
        "SecondaryOracleRRF/rerankGap=.048253,CI[.042853,.054310],367strictRRFwins, "
        "1845ties,849losses. Теоретический skip без численного qualityloss2212/3061 "
        "включает225allzero и не означает экспертную эквивалентность. R2ΔFixed=.002755 "
        "сCI[.001142,.004657],secondaryHolmp.0024,ноheadroomиспользованчастично. "
        "R2пропускаетreranker93раз;P2в151случае. Это counts, не измеренная экономия: "
        "обе стратегии уже оплатилиBM25/Dense/RRF и должны оплатитьfeature/router overhead. "
        "ВыборузкогоRRF/reranksubset не заменяет основнойfourstrategycomparator.\n\n"
        "Результат ограничен retainedTop10,weak pooledlabels,малымTrain и зарегистрированным "
        "B1budget. Ни новые глубины,ни новые hyperparameters после этих результатов "
        "не исследовались. Следующее cost-aware/экспертное исследование только по "
        "отдельному согласованию."
    )
    for name, content in docs.items():
        (ROOT / name).write_text(content + "\n\n" + conclusion + findings + "\n\n" + NOTE + "\n")
    save(
        ROOT / "report_manifest.json",
        {
            "reports": list(docs),
            "practical_candidates": practical,
            "positive_lower_ci_vsP0": info,
            "hold": True,
            "next_stage": "not_started",
        },
    )


def figures(rows, primary, quality, y, probe, shift):
    folder = ROOT / "figures"
    folder.mkdir(exist_ok=True)

    def emit(name, fig):
        fig.tight_layout()
        fig.savefig(folder / (name + ".png"), dpi=300)
        fig.savefig(folder / (name + ".svg"))
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    keys = list(primary)
    means = [primary[k]["delta_ndcg5"] for k in keys]
    ax.errorbar(
        range(4),
        means,
        yerr=[
            [means[i] - primary[k]["ci"][0] for i, k in enumerate(keys)],
            [primary[k]["ci"][1] - means[i] for i, k in enumerate(keys)],
        ],
        fmt="o",
        capsize=4,
    )
    ax.set_xticks(
        range(4),
        [k.replace("__vs__", "\nvs ").replace("fixed_hybrid_rerank", "Fixed") for k in keys],
    )
    ax.axhline(0, color="black")
    ax.axhline(0.02, color="grey", linestyle="--")
    ax.set_ylabel("Delta nDCG5; exploratory95%CI")
    emit("paired_deltas", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for name in ("P0", "P1", "P2", "R1", "R2"):
        ax.hist(y.max(1) - quality[name], bins=30, histtype="step", label=name)
    ax.legend()
    ax.set_xlabel("Oracle regret")
    emit("regret", fig)
    selected = [r for r in rows if r["policy"] in ("P0", "P1", "P2", "R1", "R2")]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(selected))
    ax.bar(x - 0.18, [r["gross_gain"] for r in selected], width=0.36, label="Gain")
    ax.bar(x + 0.18, [r["gross_loss"] for r in selected], width=0.36, label="Harmful loss")
    ax.set_xticks(x, [r["policy"] for r in selected])
    ax.legend()
    emit("gain_loss", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist([r["scaled_wasserstein"] for r in shift], bins=30)
    ax.set_xlabel("FoldTrain-relative feature shift (Wasserstein/scale)")
    emit("feature_shift", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(probe[:, 27], bins=np.arange(-0.05, 1.1, 0.1), label="Overlap5")
    ax.hist(probe[:, 28], bins=np.arange(-0.05, 1.1, 0.1), alpha=0.5, label="Overlap10")
    ax.legend()
    ax.set_xlabel("BM25/Dense intersection fraction")
    emit("overlap", fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    bottom = np.zeros(len(selected))
    for s in ("bm25", "dense", "hybrid_rrf", "hybrid_rerank"):
        h = np.array([r[s + "_routes"] / r["n"] for r in selected])
        ax.bar([r["policy"] for r in selected], h, bottom=bottom, label=s)
        bottom += h
    ax.legend(fontsize=8)
    ax.set_ylabel("OOF route proportion")
    emit("routes", fig)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    run()
