"""Read saved development outcomes; write additive report assets only. No scientific execution."""

import csv
import hashlib
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
S = ROOT / "artifacts/stage4_6"
checks = []
sources = {}
claims = []
figures = []


def load(p):
    p = ROOT / p if not Path(p).is_absolute() else Path(p)
    sources[str(p.relative_to(ROOT))] = hashlib.file_digest(p.open("rb"), "sha256").hexdigest()
    return json.loads(p.read_text())


def rows(p):
    p = ROOT / p if not Path(p).is_absolute() else Path(p)
    sources[str(p.relative_to(ROOT))] = hashlib.file_digest(p.open("rb"), "sha256").hexdigest()
    with p.open() as h:
        return list(csv.DictReader(h))


def check(name, condition, detail=""):
    checks.append({"check": name, "passed": bool(condition), "detail": detail})
    if not condition:
        raise AssertionError((name, detail))


def near(name, a, b, tol=1e-10):
    check(name, abs(float(a) - float(b)) <= tol, f"{a} vs {b}; atol={tol}")


def dump(name, d):
    (OUT / "data" / name).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")


def claim(
    text, dataset, cohort, n, experiment, metric, value, ci, path, kind, lim, status="EXPLORATORY"
):
    claims.append(
        dict(
            claim_id=f"C{len(claims) + 1:03}",
            scientific_claim=text,
            dataset=dataset,
            cohort=f"{cohort}; N={n}",
            experiment=experiment,
            metric=metric,
            value=value,
            confidence_interval=ci,
            source_artifact=path,
            evidence_type=kind,
            limitation=lim,
            claim_status=status,
        )
    )


D = {}
Q = {}
A = {}
for cohort, n in [("train", 3061), ("validation", 745), ("freshstack", 203)]:
    d = load(S / cohort / "summary.json")
    D[cohort] = d
    rr = rows(S / cohort / "quality_matrix.csv")
    check(f"{cohort} cells", len(rr) == n * 5)
    byid = {}
    for r in rr:
        byid.setdefault(r["query_id"], {})[int(r["depth"])] = r
    check(
        f"{cohort} complete",
        len(byid) == n and all(set(x) == {0, 5, 10, 20, 50} for x in byid.values()),
    )
    ids = [str(x) for x in np.load(S / cohort / "quality.npz")["query_ids"]]
    check(f"{cohort} npz IDs", set(ids) == set(byid))
    q = np.array([[float(byid[i][k]["ndcg5"]) for k in [0, 5, 10, 20, 50]] for i in ids])
    Q[cohort] = (ids, q)
    for r in d["fixed"]:
        k = int(r["mean_depth"])
        j = [0, 5, 10, 20, 50].index(k)
        for met in [
            "ndcg5",
            "ndcg10",
            "recall1",
            "recall3",
            "recall5",
            "recall10",
            "mrr5",
            "success5",
        ]:
            near(f"{cohort} {k} {met}", np.mean([float(byid[i][k][met]) for i in ids]), r[met])
        near(f"{cohort} retention{k}", r["quality"] / d["fixed"][-1]["quality"], r["retention"])
        near(f"{cohort} saving{k}", 1 - r["total_pairs"] / (50 * n), r["pair_saving"])
        for met in ["quality", "retention", "pair_saving", "recall5", "mrr5", "delta_fixed50"]:
            claim(
                f"Fixed{k}: {met}",
                cohort,
                cohort,
                n,
                "4.6A/B",
                met,
                r[met],
                r.get(
                    {
                        "quality": "quality_ci",
                        "delta_fixed50": "delta_ci",
                        "retention": "retention_ci",
                    }.get(met, ""),
                    "",
                ),
                f"artifacts/stage4_6/{cohort}/fixed_quality.csv",
                "reconstructed_quality" if met not in ["pair_saving"] else "pair_count_proxy",
                "Неполные qrels; development; не независимая NI",
            )
    diag = rows(S / cohort / "query_diagnostics.csv")
    for col, key in [
        ("all_zero", "all_zero"),
        ("all_equal", "all_equal"),
        ("nonmonotone", "nonmonotone"),
    ]:
        check(f"{cohort} {col}", sum(r[col] == "True" for r in diag) == d[key])
    with np.load(S / cohort / "allocations.npz") as z:
        A[cohort] = {k: z[k].copy() for k in z.files}
    for r in d["policies"]:
        alloc = A[cohort][r["policy"]].astype(int)
        check(f"{cohort} allocation range {r['policy']}", np.all((alloc >= 0) & (alloc < 5)))
        near(f"{cohort} allocated Q {r['policy']}", q[np.arange(n), alloc].mean(), r["quality"])
        near(
            f"{cohort} allocated pairs {r['policy']}",
            np.array([0, 5, 10, 20, 50])[alloc].sum(),
            r["total_pairs"],
        )
    for r in d["constraints"]:
        check(f"{cohort} feasible {r['policy']}", r["quality"] + 1e-12 >= r["target_quality"])
        check(
            f"{cohort} certified {r['policy']}",
            r["status"] == "OPTIMAL_EXACT_DP_FLOAT64" and r["optimality_gap"] == 0,
        )
    for name in [
        "depth_quality_oracle",
        "binary_oracle",
        "per_query_preservation_0",
        "cost_relative_0",
        "cost_relative_0.01",
    ]:
        r = next(r for r in d["policies"] if r["policy"] == name)
        for met in ["quality", "mean_depth", "pair_saving", "total_pairs", "harmful"]:
            claim(
                f"{name}: {met}",
                cohort,
                cohort,
                n,
                "4.6A/B",
                met,
                r[met],
                r.get("quality_ci", "") if met == "quality" else "",
                f"artifacts/stage4_6/{cohort}/policy_summary.csv",
                "hindsight_oracle",
                "Выбор по labels на том же cohort; не learnability и не runtime",
            )
# Verify archived percentile intervals, without resampling or changing any parameter.
for cohort, d in D.items():
    with np.load(S / cohort / "bootstrap.npz") as z:
        for r in d["policies"]:
            b = z[r["policy"]]
            for field, values in [
                ("quality_ci", b[:, 0]),
                ("delta_ci", b[:, 0] - b[:, 1]),
                ("retention_ci", b[:, 0] / b[:, 1]),
                ("pair_saving_ci", 1 - b[:, 2] / b[:, 3]),
            ]:
                for actual, expected in zip(
                    np.percentile(values, [2.5, 97.5]), r[field], strict=True
                ):
                    near(f"{cohort} saved CI {r['policy']} {field}", actual, expected)
    for filename in ["quality.npz", "allocations.npz", "bootstrap.npz"]:
        p = S / cohort / filename
        sources[str(p.relative_to(ROOT))] = hashlib.file_digest(p.open("rb"), "sha256").hexdigest()
# Raw timing, with all repeats retained for the historical quantile convention.
timing = rows(S / "benchmark_original/raw_timing_resources.csv")
lat = rows(S / "benchmark_original/latency_summary.csv")
check("raw timing cells", len(timing) == 4500)
check("all300 joint compatibility", all(r["joint_contract_compatible"] == "True" for r in timing))
check("matched timing queries", len({r["query_id"] for r in timing}) == 300)
matched = []
for r in lat:
    k = int(r["depth"])
    rr = [x for x in timing if int(x["depth"]) == k]
    x = np.array([float(x["milliseconds"]) for x in rr])
    check(
        f"timing complete{k}",
        len(rr) == 900 and len({(x["query_id"], x["repetition"]) for x in rr}) == 900,
    )
    near(f"mean raw{k}", x.mean(), r["mean_ms"])
    for p in [50, 95, 99]:
        near(f"raw p{p} depth{k}", np.percentile(x, p), r[f"p{p}_ms"])
    for met in ["mean_ms", "p50_ms", "p95_ms", "p99_ms"]:
        claim(
            f"Измеренная latency Fixed{k}",
            "Dataset A",
            "matched Train300, 3 repeats",
            300,
            "4.6B",
            met,
            r[met],
            "",
            "artifacts/stage4_6/benchmark_original/raw_timing_resources.csv",
            "measured_fixed_runtime",
            "Одна RTX3060Laptop; warm resident; no adaptive controller",
        )
    ids, q = Q["train"]
    idx = {v: i for i, v in enumerate(ids)}
    mq = float(
        np.mean(
            [q[idx[i], [0, 5, 10, 20, 50].index(k)] for i in sorted({x["query_id"] for x in rr})]
        )
    )
    matched.append(
        {
            "dataset": "A",
            "cohort": "matched Train300",
            "n": 300,
            "depth": k,
            "quality_ndcg5": mq,
            "mean_ms": float(r["mean_ms"]),
            "p95_ms": float(r["p95_ms"]),
            "evidence": "quality reconstruction + measured fixed runtime",
            "source_quality": "artifacts/stage4_6/train/quality_matrix.csv",
            "source_latency": "artifacts/stage4_6/benchmark_original/raw_timing_resources.csv",
        }
    )
with (OUT / "data/matched_train300.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=matched[0])
    w.writeheader()
    w.writerows(matched)
gate = load(S / "decision_gate.json")
f20 = D["train"]["fixed"][3]
f50 = D["train"]["fixed"][4]
cost = next(r for r in D["train"]["constraints"] if r["policy"] == "cost_relative_0.01")
lat20 = next(r for r in lat if r["depth"] == "20")
lat50 = next(r for r in lat if r["depth"] == "50")
near(
    "gate latency reduction",
    1 - float(lat20["mean_ms"]) / float(lat50["mean_ms"]),
    gate["fixed_measured_mean_latency_saving"],
)
near(
    "gate additional reserve",
    cost["pair_saving"] - f20["pair_saving"],
    gate["additional_absolute_pair_saving"],
)
check(
    "registered gate verified",
    gate["recommendation"] == "GO"
    and f20["retention"] >= 0.99
    and f20["pair_saving"] >= 0.3
    and gate["fixed_measured_mean_latency_saving"] >= 0.2
    and gate["additional_absolute_pair_saving"] >= 0.1,
)
check(
    "HOLD",
    load(S / "completion.json")["hold"]
    and not gate["h2_confirmed"]
    and not gate["stage4_6c_authorized"],
)
# Match all registered output seals for main stage. Hashing only, no rerun.
seal = load(S / "completion.json")
for field in ["source_sha256", "report_sha256", "output_sha256"]:
    val = seal[field]
    check("seal mapping " + field, isinstance(val, dict))
    for p, sha in val.items():
        path = ROOT / p
        if not path.exists():
            path = S / p
        check(
            "sealed " + p,
            path.is_file() and hashlib.file_digest(path.open("rb"), "sha256").hexdigest() == sha,
        )
# Historical evidence tables; no raw Calibration or human store opened.
history = []
for stage, cohort, n, name, base, policy in [
    ("4.3.2A", "Train OOF", 3061, "A0", "fixed_hybrid_rerank", "A0"),
    ("4.3.2A", "Train OOF", 3061, "Robust A1", "fixed_hybrid_rerank", "A1"),
    ("4.3.2A", "Train OOF", 3061, "Robust A2", "fixed_hybrid_rerank", "A2"),
    ("4.3.2A", "Train OOF", 3061, "OOD D1", "fixed_hybrid_rerank", "D1"),
    ("4.3.2B", "Train OOF", 3061, "Nonlinear B1", "fixed_hybrid_rerank", "B1"),
    ("4.3.2B", "Train OOF", 3061, "Benefit-risk C1", "fixed_hybrid_rerank", "C1"),
    ("4.3.3", "Train OOF", 3061, "Probe P2", "fixed_hybrid_rerank", "P2"),
]:
    directory = {"4.3.2A": "stage4_3_2a", "4.3.2B": "stage4_3_2b", "4.3.3": "stage4_3_3"}[stage]
    r = next(r for r in rows(f"artifacts/{directory}/comparison.csv") if r["policy"] == policy)
    stats = load(f"artifacts/{directory}/statistics.json")
    family = stats.get("primary_holm7", stats.get("family6", stats.get("primary_holm4")))
    s = family[f"{policy}__vs__{base}"]
    history.append(
        dict(
            dataset="A",
            cohort=cohort,
            n=n,
            method=name,
            quality=float(r["ndcg5"]),
            delta=float(r["delta_fixed"]),
            ci=s["ci"],
            p=s["holm_adjusted_p"],
            source=f"artifacts/{directory}/comparison.csv",
            stats_source=f"artifacts/{directory}/statistics.json",
        )
    )
    for met, v in [("nDCG5", r["ndcg5"]), ("delta_fixed", r["delta_fixed"])]:
        claim(
            name,
            "Dataset A",
            cohort,
            n,
            stage,
            met,
            v,
            s["ci"] if met == "delta_fixed" else "",
            f"artifacts/{directory}/comparison.csv; artifacts/{directory}/statistics.json",
            "outer_grouped_OOF",
            "505 source groups; weak labels; original budget; не итоговый Test",
        )
mr = load("artifacts/stage4_1/metrics.json")
stage3path = "artifacts/runs/stage3/stage3-1798322390567674881-a0862018/summary.json"
s3 = load(stage3path)
for met in ["oracle_score", "best_fixed_score", "oracle_gap"]:
    claim(
        "Первоначальный Pilot Oracle",
        "Dataset A",
        "Pilot",
        200,
        "3",
        met,
        s3[met],
        s3["bootstrap"]["intervals"].get(met, ""),
        stage3path,
        "historical_pilot",
        "Weak Source Anchor; fixed выбран на другом development cohort",
    )
for name in ["ridge_all", "B8_technical_lr", "B13_all_lr"]:
    if name in mr["policies"]:
        r = mr["policies"][name]
        stat = mr["comparisons"].get(name + "__vs__B3_fixed_hybrid_rerank", {})
        claim(
            name,
            "Dataset A",
            "Validation",
            745,
            "4.1",
            "nDCG5",
            r["ndcg_at_5"],
            stat.get("ci", ""),
            "artifacts/stage4_1/metrics.json",
            "historical_validation",
            "Раскрытый development; не confirmatory Test",
        )
fs = load("artifacts/stage4_2b_freshstack/metrics.json")
for name, r in fs["fixed"].items():
    claim(
        name,
        "FreshStack LangChain",
        "development pilot",
        203,
        "4.2B",
        "nDCG5",
        r["ndcg5"],
        "",
        "artifacts/stage4_2b_freshstack/metrics.json",
        "historical_published_binary",
        "Provenance blocker; unknown; не causal domain comparison",
    )
raar = load("artifacts/stage4_4b/development_gate.json")
for met in ["ndcg5", "delta_fixed", "call_saving"]:
    claim(
        "RAAR Primary C",
        "Dataset A",
        "Train OOF",
        3061,
        "4.4B",
        met,
        raar["primary"][met],
        raar["primary"].get(
            {
                "ndcg5": "quality_ci95",
                "delta_fixed": "delta_ci95",
                "call_saving": "call_saving_ci95",
            }[met],
            "",
        ),
        "artifacts/stage4_4b/development_gate.json",
        "outer_grouped_OOF",
        "Gate FAIL; online не выполнен",
        "NEGATIVE_RESULT",
    )
dump("historical_quality.json", history)
# Store small audit source excerpts only from reports.
for p in [
    ROOT / "docs/oracle/STAGE3_REPORT.md",
    ROOT / "artifacts/oracle_sensitivity/ORACLE_SENSITIVITY_REPORT.md",
    ROOT / "artifacts/stage4_2b_freshstack/dataset_manifest.json",
    ROOT / "artifacts/stage4_4b/development_gate.json",
    ROOT / "artifacts/stage4_4a/quality_analysis.json",
    ROOT / "artifacts/stage4_6/plans/registration.json",
    ROOT / "artifacts/stage4_6/plans/compatibility_amendment.json",
    ROOT / "artifacts/stage4_6/verification.json",
]:
    sources[str(p.relative_to(ROOT))] = hashlib.file_digest(p.open("rb"), "sha256").hexdigest()
dump(
    "evidence_summary.json",
    {
        "cohorts": {
            k: {
                x: d[x]
                for x in [
                    "n",
                    "resampling_groups",
                    "all_zero",
                    "historical_four_pool_all_zero",
                    "binary_pool_all_zero",
                    "nonmonotone",
                    "all_equal",
                    "optimal_ties",
                    "per_query_requires50",
                ]
            }
            for k, d in D.items()
        },
        "gate": gate,
        "mean_speedup_20": float(lat50["mean_ms"]) / float(lat20["mean_ms"]),
        "p95_reduction_20": 1 - float(lat20["p95_ms"]) / float(lat50["p95_ms"]),
        "additional_fraction_of_fixed20": 1 - cost["total_pairs"] / f20["total_pairs"],
        "matched300": matched,
    },
)
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.fonttype": "none",
    }
)


def save(num, title, source, description, chapter, fig, data=None):
    stem = (
        f"{num:02d}_"
        + [
            "history",
            "original_oracles",
            "query_only",
            "utility",
            "depth_quality",
            "depth_retention",
            "depth_mean_latency",
            "depth_p95_latency",
            "dataset_comparison",
            "minimum_depth",
            "budget_frontier",
            "quality_cost",
            "fixed_vs_oracle",
            "margin_saving",
            "architecture",
            "oracle_to_controller",
        ][num - 1]
    )
    fig.savefig(OUT / "figures" / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "figures" / f"{stem}.svg", bbox_inches="tight")
    plt.close(fig)
    figures.append(
        dict(
            number=num,
            title=title,
            source=source,
            description=description,
            chapter=chapter,
            png=f"figures/{stem}.png",
            svg=f"figures/{stem}.svg",
            type="conceptual" if data is None else "saved_numerical",
        )
    )
    if data is not None:
        dump(stem + ".json", data)


def plot(num, title, source, desc, ch, x, y, xlab, ylab, labels=None):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.plot(x, y, "o-", label=labels)
    ax.set(xlabel=xlab, ylabel=ylab, title=title)
    ax.grid(alpha=0.22)
    save(
        num,
        title,
        source,
        desc,
        ch,
        fig,
        {"x": list(x), "y": list(y), "xlabel": xlab, "ylabel": ylab},
    )


# 1 history diagram
fig, ax = plt.subplots(figsize=(11, 4.8))
ax.axis("off")
steps = [
    "Oracle качества\nЕсть headroom",
    "Query-only / probe\nМалый OOF gain",
    "RUN / SKIP\nGate FAIL",
    "Глубины 0–50\nFixed20: measured",
    "Cost Oracle\nGO feasibility",
    "Контроллер H2\nPROPOSED",
]
for i, t in enumerate(steps):
    x = 0.02 + (i % 3) * 0.335
    y = 0.72 - (i // 3) * 0.46
    ax.text(
        x,
        y,
        t,
        transform=ax.transAxes,
        va="center",
        bbox=dict(boxstyle="round,pad=.7", fc="#e9f1fb", ec="#39658e"),
    )
    if i % 3 < 2:
        ax.annotate(
            "",
            xy=(x + 0.30, y),
            xytext=(x + 0.22, y),
            xycoords="axes fraction",
            arrowprops=dict(arrowstyle="->"),
        )
ax.set_title("Развитие исследовательской постановки; схема, не временная метрика")
save(
    1,
    "История исследования",
    "Сохранённые протоколы 3–4.6; авторский синтез",
    "Хронология без причинного утверждения",
    4,
    fig,
)
# 2 same-train Oracle pools only
hist = rows(S / "train/historical_pool_comparison.csv")
vals = [
    float(np.mean([float(r[k]) for r in hist]))
    for k in ["historical_four_strategy_oracle", "binary_oracle", "depth_oracle"]
]
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.bar(["4 стратегии", "0 / 50", "5 глубин"], vals, color=["#7b9cc0", "#508fba", "#19756b"])
ax.axhline(f50["quality"], color="black", ls="--", label="Fixed50")
ax.set(ylabel="nDCG@5", title="Разные action pools: один Train3061, Source Anchor")
ax.legend()
save(
    2,
    "Исходные Oracle: сопоставимый Train",
    "artifacts/stage4_6/train/historical_pool_comparison.csv",
    "Разные action pools не вложены; historical quality",
    3,
    fig,
    {"pools": ["four", "binary", "depth"], "quality": vals, "fixed50": f50["quality"]},
)
fig, ax = plt.subplots(figsize=(10, 5))
ax.barh([r["method"] for r in history], [r["delta"] for r in history])
ax.errorbar(
    [r["delta"] for r in history],
    range(len(history)),
    xerr=np.array(
        [[r["delta"] - r["ci"][0] for r in history], [r["ci"][1] - r["delta"] for r in history]]
    ),
    fmt="none",
    ecolor="black",
)
ax.axvline(0, color="black")
ax.set(
    xlabel="ΔnDCG@5 к Fixed; pointwise 95% CI",
    title="Train3061 OOF: query-only и probe P2 отдельно",
)
save(
    3,
    "Quality improvements: grouped OOF",
    "; ".join(sorted({r["source"] + "; " + r["stats_source"] for r in history})),
    "P2 содержит retrieval probe; не query-only. CIs не simultaneous",
    4,
    fig,
    history,
)
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.bar(
    ["Full50 лучше RRF", "Равны", "Full50 хуже RRF"],
    [849, 1845, 367],
    color=["#358675", "#7c8c9a", "#c47463"],
)
ax.set(ylabel="Запросы", title="Train3061; observed Source Anchor utility, не semantic gold")
save(
    4,
    "Полезность полного reranking",
    "artifacts/stage4_6/train/quality_matrix.csv",
    "Все запросы сохранены, включая binary all-zero",
    5,
    fig,
    {"counts": [849, 1845, 367]},
)
depths = [0, 5, 10, 20, 50]
for num, metric, title, yl in [
    (5, "quality", "Глубина и качество; Train3061", "nDCG@5"),
    (6, "retention", "Глубина и retention; Train3061", "Retention, доля Fixed50"),
]:
    plot(
        num,
        title,
        "artifacts/stage4_6/train/fixed_quality.csv",
        "Реконструированное качество, weak labels",
        9,
        depths,
        [r[metric] for r in D["train"]["fixed"]],
        "Depth, пары/query",
        yl,
    )
for num, metric, title in [
    (7, "mean_ms", "Глубина и measured mean latency"),
    (8, "p95_ms", "Глубина и measured p95 latency"),
]:
    plot(
        num,
        title,
        "artifacts/stage4_6/benchmark_original/raw_timing_resources.csv",
        "Train300; 3 повтора; batch1; квантиль по 900 наблюдениям/depth",
        10,
        depths,
        [float(r[metric]) for r in lat],
        "Depth, пары/query",
        "Latency, ms",
    )
fig, axs = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
for ax, (key, d) in zip(axs, D.items(), strict=True):
    ax.plot(depths, [r["quality"] for r in d["fixed"]], "o-")
    ax.set(title=f"{key}, N={d['n']}", xlabel="Depth")
    ax.grid(alpha=0.2)
axs[0].set_ylabel("nDCG@5; разные labels, без pooling")
save(
    9,
    "Переносимость depth–quality",
    "artifacts/stage4_6/{train,validation,freshstack}/fixed_quality.csv",
    "Раздельные панели; не причинное сравнение",
    11,
    fig,
    {k: [r["quality"] for r in d["fixed"]] for k, d in D.items()},
)
pres = next(r for r in D["train"]["policies"] if r["policy"] == "per_query_preservation_0")
fig, ax = plt.subplots(figsize=(8, 4.6))
ax.bar([str(k) for k in depths], [pres["depth_histogram"][str(k)] for k in depths])
ax.set(
    xlabel="Минимальная глубина с Qk ≥ Q50",
    ylabel="Запросы",
    title="Train3061; hindsight по weak labels",
)
save(
    10,
    "Минимальные preserving depths",
    "artifacts/stage4_6/train/query_diagnostics.csv",
    "Не классификация реальной сложности запросов",
    9,
    fig,
    pres["depth_histogram"],
)
fig, ax = plt.subplots(figsize=(8, 4.6))
fr = {}
for key, _d in D.items():
    rr = rows(S / key / "pair_budget_oracle.csv")
    x = [float(r["budget_fraction"]) for r in rr]
    y = [float(r["quality"]) for r in rr]
    ax.plot(x, y, "o-", label=key)
    fr[key] = {"budget_fraction": x, "quality": y}
ax.set(
    xlabel="Разрешённый budget / Fixed50 pairs",
    ylabel="nDCG@5",
    title="Exact pair DP; только зарегистрированные точки",
)
ax.legend()
save(
    11,
    "Budget-Constrained Oracle frontier",
    "artifacts/stage4_6/{train,validation,freshstack}/pair_budget_oracle.csv",
    "Линии соединяют наблюдаемые точки; не новая оптимизация",
    7,
    fig,
    fr,
)
rr = [r for r in D["train"]["constraints"] if r["mode"] == "relative"]
plot(
    12,
    "Quality-Constrained Cost Oracle; Train3061",
    "artifacts/stage4_6/train/quality_constraints.csv",
    "Hindsight minimum cost; mean constraint допускает individual harm",
    7,
    [r["target_quality"] for r in rr],
    [r["total_pairs"] for r in rr],
    "Требуемое среднее nDCG@5",
    "Минимальное число пар",
)
fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
rr = [f50, f20, cost]
names = ["Fixed50", "Fixed20", "Oracle99%"]
axs[0].bar(names, [r["quality"] for r in rr], color=["#7b9cc0", "#19756b", "#d59d49"])
axs[0].set_ylabel("Train3061 reconstructed nDCG@5")
axs[1].bar(names, [r["total_pairs"] for r in rr], color=["#7b9cc0", "#19756b", "#d59d49"])
axs[1].set_ylabel("Pair proxy; Oracle theoretical")
save(
    13,
    "Fixed50, Fixed20 и hindsight Oracle",
    "artifacts/stage4_6/train/policy_summary.csv",
    "Не measured adaptive latency и не mixed-cohort quality–runtime",
    9,
    fig,
    [{k: r[k] for k in ["policy", "quality", "total_pairs"]} for r in rr],
)
rr = [r for r in D["train"]["constraints"] if r["mode"] == "relative"]
plot(
    14,
    "Потенциальная экономия при mean-quality loss; Train3061",
    "artifacts/stage4_6/train/quality_constraints.csv",
    "Relative margin sensitivity; не утверждённые NI margins",
    9,
    [r["allowed_loss"] * 100 for r in rr],
    [r["pair_saving"] * 100 for r in rr],
    "Допустимая относительная потеря, %",
    "Экономия пар к Fixed50, %",
)
for num, title, boxes, ch in [
    (
        15,
        "Предлагаемая архитектура; НЕ РЕАЛИЗОВАНА",
        [
            "Query → BM25 + Dense → RRF50",
            "Static: query + retrieval → depth 0/5/10/20/50",
            "Progressive: 5 → STOP или 10 → 20 → 50",
            "Reuse scores → prefix sort + suffix → context5",
        ],
        14,
    ),
    (
        16,
        "Переход Oracle → контроллер; только proposal",
        [
            "Saved outcomes → hindsight targets",
            "Train-only grouped nested CV; limited model budget",
            "Select / freeze without independent outcomes",
            "Online overhead + matched quality; joint NI / speed gate",
            "Independent approved evaluation → decision; HOLD until then",
        ],
        15,
    ),
]:
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.axis("off")
    if num == 15:
        for x, y, t in [
            (0.5, 0.88, "Query → BM25 + Dense → RRF (c=60, cap50)"),
            (0.23, 0.57, "STATIC\nquery + retrieval features\nвыбор 0 / 5 / 10 / 20 / 50"),
            (0.77, 0.57, "PROGRESSIVE\n5 → STOP или 10 → 20 → 50\nreuse ранее вычисленных scores"),
            (0.5, 0.17, "Prefix sort + untouched suffix → Top10 / context5"),
        ]:
            ax.text(
                x,
                y,
                t,
                ha="center",
                va="center",
                transform=ax.transAxes,
                bbox=dict(boxstyle="round,pad=.65", fc="#edf4fa", ec="#55768d"),
            )
        for start, end in [
            ((0.43, 0.83), (0.25, 0.68)),
            ((0.57, 0.83), (0.75, 0.68)),
            ((0.23, 0.43), (0.43, 0.23)),
            ((0.77, 0.43), (0.57, 0.23)),
        ]:
            ax.annotate(
                "", xy=end, xytext=start, xycoords="axes fraction", arrowprops=dict(arrowstyle="->")
            )
        ax.text(0.5, 0.57, "ИЛИ", ha="center", va="center", transform=ax.transAxes, color="#805520")
        ax.set_title(title)
        save(
            num,
            title,
            "Авторский PROPOSED synthesis; без numerical experiment",
            "Альтернативные архитектуры, не последовательные контроллеры",
            ch,
            fig,
        )
        continue
    for i, t in enumerate(boxes):
        y = 0.9 - i * 0.18
        ax.text(
            0.5,
            y,
            t,
            ha="center",
            va="center",
            transform=ax.transAxes,
            bbox=dict(boxstyle="round,pad=.6", fc="#edf4fa", ec="#55768d"),
        )
        if i < len(boxes) - 1:
            ax.annotate(
                "",
                xy=(0.5, y - 0.12),
                xytext=(0.5, y - 0.045),
                xycoords="axes fraction",
                arrowprops=dict(arrowstyle="->"),
            )
    ax.set_title(title)
    save(
        num,
        title,
        "Авторский PROPOSED synthesis; без numerical experiment",
        "Концептуальная схема, не измеренная система",
        ch,
        fig,
    )
for r in matched:
    claim(
        "Matched cohort quality",
        "Dataset A",
        "matched Train300",
        300,
        "4.6A/B",
        f"Fixed{r['depth']} nDCG5",
        r["quality_ndcg5"],
        "",
        "docs/oracle_research_final/data/matched_train300.csv; artifacts/stage4_6/train/quality_matrix.csv",
        "matched_saved_outcomes_join",
        "No new retrieval; тот же300 query IDs; descriptive",
    )
for met, key in [
    ("additional reserve fraction Full50", "additional_absolute_pair_saving"),
    ("measured fixed mean latency reduction", "fixed_measured_mean_latency_saving"),
]:
    claim(
        met,
        "Dataset A",
        "Train3061" if "reserve" in met else "matched Train300",
        3061 if "reserve" in met else 300,
        "4.6A/B",
        met,
        gate[key],
        "",
        "artifacts/stage4_6/decision_gate.json",
        "registered_feasibility_gate",
        "Hindsight reserve / fixed measured runtime; H2 not confirmed",
        "PASS_EXPLORATORY_SCREEN",
    )
claim(
    "Historical human pooled Oracle Gap",
    "Dataset A",
    "historical Calibration report only",
    25,
    "3.3",
    "four-level Gap",
    0.040046,
    "[0.007141,0.081707]",
    "artifacts/oracle_sensitivity/ORACLE_SENSITIVITY_REPORT.md",
    "historical_aggregate_report",
    "Single reviewer; pooled labels; no new Calibration access/scoring",
)
comp = mr["comparisons"]["ridge_all__vs__B3_fixed_hybrid_rerank"]
claim(
    "Primary Ridge quality change",
    "Dataset A",
    "Validation",
    745,
    "4.1",
    "delta_ndcg5",
    comp["delta_ndcg5"],
    comp["ci"],
    "artifacts/stage4_1/metrics.json",
    "historical_development",
    "Holm p1; +.02 not reached; no independent Test",
)
dump("figures.json", figures)
dump("source_artifacts_sha256.json", sources)
dump("numerical_checks.json", checks)
with (OUT / "SCIENTIFIC_CLAIMS_TRACEABILITY.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=list(claims[0]))
    w.writeheader()
    w.writerows(claims)
print(
    json.dumps(
        {
            "checks": len(checks),
            "claims": len(claims),
            "figures": len(figures),
            "matched300": matched,
        },
        ensure_ascii=False,
    )
)
