"""Standalone figures and reports: measurements, hindsight bounds and estimates kept separate."""

import csv

import numpy as np

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.efficiency44 import ROOT
from adaptive_rag.routing.robust432 import save

LIMITATIONS = """Exploratory Train-only feasibility; weak incomplete binary Source Anchor labels, not expert
semantic qrels or answer quality. All225 all-zero@5 queries retained. All-zero and tied outcomes
inflate apparent safe skipping. No independent H2/non-inferiority test, H1 not replaced.
No new router fit/deployment. Oracle reads ground truth and is unavailable online.
Fixed timings are actual warm-query executions, not cold-cache/startup/throughput/energy.
One laptopGPU, uncontrolled power/clock/thermal/background OS state. Resident model/index
weights and OS/allocator caches allowed; no completed query-result/query-embedding cache.
Three repeats are not independent queries. Cluster intervals preserve source components;
300queries and many sparse groups limit p95 and especially p99 inference. Intervals are
exploratory/unadjusted and conditional on fixed saved quality/Oracle choices.
Two execution sessions were necessary after an explicitly user-approved compatibility
amendment; original schedule and completed observations retained. Cluster bootstrap does
not model all temporal/thermal system dependencies. All300 queries remain in latency;
strictly incompatible queries are transparently quarantined only from joint quality-cost
analysis, making that subset conditional on observed compatibility, not a replacement sample.
Call count/pair count ignores varying sequence length and actual per-pair inference time.
Hypothetical latency is matched-cohort offline replay, optimistic zero router/probe overhead,
not measured adaptive-system saving. No automatic VRAM saving: both models stay resident.
Lagrangian four-action points are supported approximate frontier, not exact constrained optima.
HOLD, FS-TEXT-VERSION-PROVENANCE-001 and all independent evaluation restrictions remain.
"""


def load_csv(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def table(rows, columns):
    def fmt(x):
        if isinstance(x, (float, np.floating)):
            return f"{x:.6f}"
        return str(x)

    header = "| " + " | ".join(columns) + " |\n| " + " | ".join("---" for _ in columns) + " |\n"
    return (
        header
        + "\n".join("| " + " | ".join(fmt(r.get(k, "")) for k in columns) + " |" for r in rows)
        + "\n"
    )


def figures(lat, utility, budgets, constraints, frontier, pareto):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.size": 10,
            "svg.hashsalt": "stage4_4a",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    folder = ROOT / "figures"
    folder.mkdir(exist_ok=True)
    paths = []

    def finish(fig, name):
        fig.tight_layout()
        for suffix in ("png", "svg"):
            path = folder / f"{name}.{suffix}"
            fig.savefig(path, dpi=300, metadata={"Creator": "Adaptive RAG Stage4.4A"})
            paths.append(str(path))
        plt.close(fig)

    names = ["BM25", "Dense", "RRF", "Rerank"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(
        names,
        [float(r["mean_ms"]) for r in lat],
        color=["#507baf", "#62a7a5", "#e4b458", "#bb6776"],
    )
    ax.set(
        ylabel="Measured mean warm-query latency (ms)",
        title="Fixed pipelines: Train300 x 3 repeats",
    )
    finish(fig, "fixed_mean_latency")
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(4)
    ax.bar(x - 0.18, [float(r["p50_ms"]) for r in lat], 0.36, label="p50")
    ax.bar(x + 0.18, [float(r["p95_ms"]) for r in lat], 0.36, label="p95")
    ax.set(
        xticks=x,
        xticklabels=names,
        ylabel="Measured latency (ms)",
        title="Direct whole-request percentiles",
    )
    ax.legend()
    finish(fig, "fixed_p50_p95")
    times = np.load(ROOT / "latency_bootstrap.npz")["timings"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.boxplot([times[:, i].ravel() for i in range(4)], tick_labels=names, showfliers=True)
    ax.set(
        yscale="log",
        ylabel="Measured warm-query latency (ms, log scale)",
        title="900 observations per fixed strategy; 300 paired queries",
    )
    finish(fig, "latency_distribution")
    comp = load_csv("component_summary.csv")
    labels = [
        "query_embedding_inclusive",
        "bm25_search_inclusive",
        "dense_index_and_ranking_residual",
        "rrf_fusion",
        "reranker_inclusive",
    ]
    fig, ax = plt.subplots(figsize=(9, 4))
    data = [
        next(
            float(r["mean_ms"])
            for r in comp
            if r["strategy_id"] == "hybrid_rerank" and r["component"] == label
        )
        for label in labels
    ]
    ax.barh(
        [
            "Query embedding",
            "BM25",
            "Dense search + ranking",
            "RRF fusion",
            "Reranker (incl. tokens)",
        ],
        data,
    )
    ax.set(
        xlabel="Mean diagnostic span (ms)",
        title="Separate20-query component pass; no summed component p95",
    )
    finish(fig, "component_timing")
    gains = np.array([float(r["gain"]) for r in utility])
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(gains, bins=np.linspace(-1, 1, 42), color="#507baf")
    ax.axvline(0, color="black", linewidth=1)
    ax.set(
        xlabel="nDCG@5: rerank minus RRF",
        ylabel="Train query count",
        title="Full Train3061, all-zero queries retained",
    )
    finish(fig, "reranker_gain_distribution")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, metric in zip(axes, ("mean_ms", "p95_ms"), strict=True):
        for name, r in zip(names, pareto, strict=True):
            ax.scatter(float(r[metric]), float(r["ndcg_at_5_cohort"]), s=60)
            ax.annotate(
                name,
                (float(r[metric]), float(r["ndcg_at_5_cohort"])),
                xytext=(5, 5),
                textcoords="offset points",
            )
        ax.set(
            xlabel=f"Measured {metric} (ms)",
            ylabel=f"Matched compatible Train{pareto[0]['queries']} nDCG@5",
        )
    fig.suptitle("Fixed quality-latency Pareto points")
    finish(fig, "fixed_quality_latency")
    full = read_json(ROOT / "quality_analysis.json")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        [float(r["call_fraction"]) for r in budgets],
        [float(r["ndcg_at_5"]) for r in budgets],
        "o-",
        label="Hindsight call-budget Oracle",
    )
    x = np.linspace(0, 1, 200)
    ax.plot(x, (1 - x) * full["rrf"] + x * full["fixed"], "--", label="Random skipping expectation")
    ax.scatter(
        [0, 1], [full["rrf"], full["fixed"]], color="black", label="Always RRF / always rerank"
    )
    for epsilon in (0, 0.005, 0.01, 0.02):
        ax.axhline(
            full["fixed"] - epsilon, linewidth=0.7, alpha=0.6, label=f"Fixed - {epsilon:.3f}"
        )
    ax.set(
        xlabel="Reranker call fraction",
        ylabel="Full Train3061 nDCG@5",
        title="Call count bound; not measured online savings",
    )
    ax.legend(fontsize=8, loc="lower right")
    finish(fig, "call_budget_frontier")
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(
        [float(r["epsilon"]) for r in constraints],
        [100 * float(r["potential_call_saving"]) for r in constraints],
        "o-",
        label="Hindsight Oracle",
    )
    ax.plot(
        [float(r["epsilon"]) for r in constraints],
        [100 * (1 - float(r["random_expected_min_fraction"])) for r in constraints],
        "o--",
        label="Random skipping (expectation)",
    )
    ax.set(
        xlabel="Exploratory allowable mean quality loss epsilon",
        ylabel="Potential reranker calls excluded (%)",
        title="Sensitivity grid, not a non-inferiority conclusion",
    )
    ax.legend()
    finish(fig, "saving_quality_constraint")
    fig, ax = plt.subplots(figsize=(8, 4))
    for label in ("call_budget_oracle", "random_skip_seed42"):
        a = [r for r in frontier if r["policy"] == label]
        ax.plot(
            [float(r["estimated_mean_ms"]) for r in a],
            [float(r["ndcg_at_5"]) for r in a],
            "o-",
            label=label,
        )
    ax.scatter(
        [float(r["mean_ms"]) for r in pareto[2:]],
        [float(r["ndcg_at_5_cohort"]) for r in pareto[2:]],
        marker="x",
        color="black",
        label="Measured fixed endpoints",
    )
    ax.set(
        xlabel="Estimated replay mean latency (ms)",
        ylabel=f"Matched compatible Train{pareto[0]['queries']} nDCG@5",
        title="Hypothetical policies: unmeasured overhead optimistically zero",
    )
    ax.legend(fontsize=8)
    finish(fig, "estimated_latency_quality")
    return paths


def run():
    lat = load_csv("latency_summary.csv")
    utility = load_csv("reranker_utility.csv")
    categories = load_csv("utility_categories.csv")
    budgets = load_csv("call_budget_oracle.csv")
    constraints = load_csv("quality_constraints.csv")
    random = load_csv("random_skipping.csv")
    frontier = load_csv("quality_cost_frontier.csv")
    quality = read_json(ROOT / "quality_analysis.json")
    hardware = read_json(ROOT / "hardware_manifest.json")
    run = read_json(ROOT / "run_manifest.json")
    comp = load_csv("component_summary.csv")
    rep = read_json(ROOT / "representativeness.json")
    reg = read_json(ROOT / "plans/registration.json")
    comparisons = read_json(ROOT / "latency_comparisons.json")
    compatibility = read_json(ROOT / "compatibility_report.json")
    pareto = load_csv("fixed_compatible_frontier.csv")
    rerank_increment = float(lat[3]["mean_ms"]) - float(lat[2]["mean_ms"])
    plots = figures(lat, utility, budgets, constraints, frontier, pareto)
    reports = {}
    reports["HARDWARE_AND_ENVIRONMENT_REPORT.md"] = (
        "# Hardware and environment\n\n"
        + hardware["cpu"]["stdout"]
        + "\n\n```text\n"
        + hardware["gpu"]["stdout"]
        + "\n```\n\n"
        + "Packages: "
        + str(hardware["packages"])
        + "\n\nRAM bytes: "
        + hardware["ram"]["stdout"]
        + "\n\nAvailable cores: "
        + str(hardware["available_cores"])
        + "; CPU/BLAS threads4. Single query1, pair batch1. "
        + "Neural CUDA FP16; lexical/index/fusion/ranking CPU. Model weights resident/eval/inference mode. "
        + "Dense exact normalized float32 NumPy inner product over original corpus.\n\n"
        + "CUDA build: "
        + str(hardware["cuda_build"])
        + ". Power/clocks observed, not locked. "
        + (
            "See system_conditions.jsonl for observed temperature/clocks/load during run; "
            "monitoring began after startup. "
        )
        + "No reliable integrated energy or load-throughput benchmark.\n\n"
        + table(
            [{**reg["config"][k], "component": k} for k in ("embedding", "reranker")],
            ["component", "id", "revision", "max_length", "batch_size"],
        )
        + "\nConfig and index SHA: plans/registration.json. BM25 k1=1.5,b=.75,technical_unicode_v1 casefold; "
        + "RRF60, backend50, rerank50, Top10/context5. Tokenizers local/pinned, no remote code. "
        + "Query encoder CLS normalized1024; reranker raw logits. Truncation diagnostics in worker_completion.json.\n\n"
        + "Model verification+initialization and index load, outside warm-query timer:\n\n"
        + str(run["initialization"])
        + "\n\nIndex construction and controlled cold-start were not measured."
    )
    reports["FIXED_LATENCY_BENCHMARK.md"] = (
        (
            "# Measured fixed retrieval latency\n\n300 Train queries x4 strategies x3 "
            "repeats=3600 successful actual executions. "
        )
        + "Warm-up20 other Train queries x4 in each of two sessions=160; separate component20x4=80. "
        + "Original search called afresh, no cached results. "
        + "Whole query-to-ranked-IDs wall time, CUDA synchronized boundaries; disk serialization outside timer.\n\n"
        + table(
            lat,
            [
                "strategy_id",
                "mean_ms",
                "p50_ms",
                "p90_ms",
                "p95_ms",
                "p99_ms",
                "std_ms",
                "min_ms",
                "max_ms",
                "mean_speedup_vs_fixed",
            ],
        )
        + "\n"
        + table(
            lat,
            [
                "strategy_id",
                "successful_executions",
                "failed_executions",
                "embedding_calls",
                "reranker_calls",
                "reranker_pairs",
                "peak_gpu_allocated_bytes",
                "peak_gpu_reserved_bytes",
                "peak_process_rss_bytes",
            ],
        )
        + "\n900 observations/strategy, only300queries. Repeats kept paired and clustered; p95 is directly calculated, "
        + (
            "not a sum of spans. p99 especially uncertain. RSS is cumulative process "
            "high-water, not incremental per-strategy RAM. "
        )
        + "Shared resident models make memory figures unsuitable for VRAM-saving claims.\n\n"
        + "Bootstrap2000seed42, source_component groups="
        + str(comparisons["groups"])
        + ". Each draw keeps queries/strategies/repeats together. "
        + (
            "Six unordered paired comparisons; unadjusted exploratory intervals, not a "
            "multiple-testing superiority decision.\n\n"
        )
        + "```json\n"
        + __import__("json").dumps(comparisons["comparisons"], indent=2)
        + "\n```\n\n"
        + "Representativeness (label-blind sample unchanged): "
        + str(rep["categorical"])
        + ". "
        + (
            "All41technical/query length features, standardized mean differences and KS "
            "effects in sample_feature_representativeness.csv. "
        )
        + (
            "The sparse-source sample is not stratified/group balanced; missing source groups"
            " are reported, not repaired. "
        )
        + "Rank/score compatibility checked each execution; no old ranks/metrics recomputed or overwritten. "
        + "User-approved continuation after compatibility stop: "
        + str(compatibility)
        + (
            ". All300 latency observations retained; joint quality-latency uses a separate "
            "strict-compatible subset only. "
        )
        + "Two model-loading sessions and160 total warm-up executions; no completed main observation repeated. "
        + (
            "Session timing summaries in latency_by_session.csv are descriptive, unbalanced "
            "and not a causal session comparison."
        )
        + " Observed tail spikes near200 ms are retained. RRF p95 is sensitive to their frequency: "
        + "its p95 ratio CI to Fixed is much wider than its mean-ratio CI. "
        + "No causal attribution to GC, scheduler, thermal or other system effects was established."
    )
    reports["RETRIEVAL_COMPONENT_COST_REPORT.md"] = (
        (
            "# Separate component diagnostic cost\n\n20preselected measurement queries x4 "
            "actual executions AFTER main benchmark. "
        )
        + "CPU wall spans and CUDA events per forward are diagnostic and include instrumentation overhead. "
        + (
            "Tokenization records both full-length check and truncated/padded calls. "
            "Reranker50sequential pairs, batch1.\n\n"
        )
        + table(comp, ["strategy_id", "component", "observations", "mean_ms", "p50_ms", "p95_ms"])
        + f"\nMeasured stand-alone S4-S3 mean difference={rerank_increment:.6f} ms; "
        + "it includes run-to-run shared-path noise, "
        + (
            "not a pure paired rerank kernel measure. Separate reranker_inclusive span "
            "directly contains tokens/transfers/model/output conversion. "
        )
        + (
            "GPU events span forward work on CUDA stream; they exclude CPU tokenizer time. "
            "Inclusive dense minus encoder span is "
        )
        + (
            "index+ranking/wrapper residual, not an isolated matrix kernel. Nested "
            "rank/tokenizer/inclusive spans overlap; never sum all rows. "
        )
        + "Final sorting is nested in ranking_preparation; final-ID slicing remains inside whole timer. "
        + "Model loading and index-cache loading are in run_manifest, not included here."
    )
    reports["RERANKER_UTILITY_ANALYSIS.md"] = (
        (
            "# Reranker utility on full Train3061\n\nG=nDCG5(S4)-nDCG5(S3), category "
            "tolerance1e-12; all225all-zero@5retained.\n\n"
        )
        + table(
            categories,
            [
                "category",
                "count",
                "share",
                "mean_gain",
                "sum_gain",
                "gain_p0",
                "gain_p25",
                "gain_p50",
                "gain_p75",
                "gain_p100",
            ],
        )
        + "\nDetailed gain/type data: reranker_utility.csv, utility_by_type.csv. Near-tie sensitivity frozen grid "
        + (
            "1e-12,.005,.01,.02,.05,.1 in near_tie_sensitivity.csv; threshold does not alter "
            "scientific quality or Oracle optimization. "
        )
        + (
            "These are observed weak-label changes, not verified semantic benefit/harm. Loss "
            "when skipping is G (negative means improvement); "
        )
        + "gain percentiles: "
        + str(quality["potential_skip_loss_percentiles"])
        + "."
    )
    reports["ADAPTIVE_RERANKING_ORACLE_REPORT.md"] = (
        "# Binary adaptive-reranking Oracle\n\n"
        + table(
            [
                {"method": "Always RRF", "ndcg5": quality["rrf"]},
                {"method": "Always rerank (Fixed)", "ndcg5": quality["fixed"]},
                {"method": "Binary Oracle", "ndcg5": quality["binary_oracle"]},
                {"method": "Four-action Oracle (separate)", "ndcg5": quality["four_oracle"]},
            ],
            ["method", "ndcg5"],
        )
        + f"\nBinary Gap={quality['binary_gap']:.6f}, paired505source-component95%CI={quality['binary_gap_ci']}. "
        + f"Skip without observed loss {quality['skip_without_observed_loss']}/3061, "
        + f"including {quality['skip_improves']} strict improvements "
        + "and1845ties;225all-zero queries inflate tie headroom. Reranking improves849queries. "
        + "Binary Oracle uses ground truth; it is not an implemented policy, nor a query-only prediction ceiling. "
        + "Group bootstrap retains all queries, labels and routes; uncertainty conditional on existing weak qrels."
    )
    reports["CALL_BUDGET_ORACLE_REPORT.md"] = (
        (
            "# Exact equal-invocation call-budget Oracle\n\nInitialize S3, sort positive G "
            "decreasing then queryID ascending, "
        )
        + "choose at mostfloor(bN). Exact unit-invocation hindsight solution.\n\n"
        + table(
            budgets,
            [
                "budget",
                "allowed_calls",
                "actual_calls",
                "call_fraction",
                "excluded_fraction",
                "budget_used_fraction",
                "ndcg_at_5",
                "delta_fixed",
                "quality_retention",
                "reranker_pairs",
            ],
        )
        + "\nAlways rerank:3061calls/153050pairs, quality="
        + str(quality["fixed"])
        + ". "
        + "At100%Oracle uses only849positive-gaincalls, avoids367harmful and1845neutral calls; it is not Always S4. "
        + (
            "Quality retention is Qbudget/Qfixed, may exceed1. Calls50pairs each, so "
            "pair-budget is algebraically the same here; "
        )
        + (
            "length and GPU wall cost remain unequal. Per-budget conditional groupCIs in "
            "quality_analysis.json/quality_bootstrap.npz.\n\n"
        )
        + "Minimal calls for fixed exploratory epsilon grid:\n\n"
        + table(
            constraints,
            [
                "epsilon",
                "minimal_calls",
                "call_fraction",
                "potential_call_saving",
                "oracle_quality",
                "delta_fixed",
                "random_expected_min_fraction",
                "random_expected_quality_same_calls",
            ],
        )
        + (
            "\nPotential call-saving is theoretical. No epsilon selected for independent "
            "non-inferiority; no performance claim for an online router."
        )
    )
    reports["RANDOM_SKIPPING_BASELINE_REPORT.md"] = (
        (
            "# Label-blind random skipping\n\nSeed42permutation fixed without outcomes; exact "
            "firstfloor(bN), nested budgets. "
        )
        + (
            "Bernoulli expectation=(1-b)Qrrf+bQrerank. Fixed-count expectation "
            "usesfloor(bN)/N. Also compare at Oracleactualcalls.\n\n"
        )
        + table(
            random,
            [
                "budget",
                "basis",
                "actual_calls",
                "seed42_quality",
                "analytical_fixed_count_expected",
                "analytical_bernoulli_expected",
                "random_2000_mean",
                "random_p025",
                "random_p975",
            ],
        )
        + "\n2000fixed seed42..2041random permutations quantify decision randomness conditional on this dataset, "
        + "not a scientific group-bootstrap CI. Membership and orders saved. At epsilon0, random expected quality "
        + (
            "requires all calls; selective Oracle requires388. This large hindsight advantage"
            " establishes a prediction target, not its learnability."
        )
    )
    reports["QUALITY_EFFICIENCY_FRONTIER.md"] = (
        "# Three separate quality-efficiency frontiers\n\nA: strict-compatible joint subset only. "
        + str(compatibility)
        + ". Full300 measured latency is separate and retains all queries.\n\n"
        + table(
            pareto,
            [
                "strategy_id",
                "queries",
                "ndcg_at_5_cohort",
                "mean_ms",
                "p95_ms",
                "embedding_calls",
                "reranker_calls",
                "mean_pareto_dominated",
                "p95_pareto_dominated",
            ],
        )
        + "\nObserved dominance depends on cohort/hardware/weak labels, not universal retriever superiority.\n\n"
        + (
            "B: fullTrain3061quality-versus-call ceiling, shown in "
            "call_budget_frontier.png/svg and call_budget_oracle.csv; "
        )
        + "fixed endpoints, random expectation and4quality constraints.\n\nC: strict-compatible subset replay, "
        + "NOT measured adaptive latency:\n\n"
        + table(
            frontier,
            [
                "policy",
                "budget",
                "call_fraction",
                "ndcg_at_5",
                "estimated_mean_ms",
                "estimated_p95_ms",
                "measurement",
            ],
        )
        + (
            "\nZero unknown feature/router overhead is an optimistic lower bound, not an "
            "operational estimate with measured overhead. "
        )
        + (
            "Replay selects eachquery's actual standalone route observations; does not add "
            "S3+S4 or double-charge common stages. "
        )
        + "Conditional groupbootstrap arrays in estimated_bootstrap.npz.\n\n"
        + (
            "Additional four-action Lagrangian gridlambda1e-6..1/ms and cheapest/quality "
            "endpoints in four_action_lagrangian.csv, "
        )
        + "same strict-compatible subset mean costs, deterministic original action-order argmax ties. "
        + "Supported approximate frontier, not all exact constrained optima. "
        + (
            "Those standalone-action estimates describe pre-action omniscient selection; "
            "post-probe BM25/Dense returns must instead pay full common probe."
        )
    )
    architecture = """# Future adaptive-reranking architecture (proposal only)

```mermaid
flowchart TD
  Q[Query input and preprocessing] --> E[Single query embedding]
  Q --> B[BM25 top50]
  E --> D[Dense top50]
  B --> F[RRF60 fusion top50]
  D --> F
  F --> P[Probe feature extraction]
  P --> R[Cost-aware router inference]
  R --> S{Run reranker?}
  S -->|skip| C[Final RRF context5]
  S -->|run| K[Rerank same50 candidates]
  K --> C
```

The existing runtime was NOT rewritten. Future implementation must retain intermediate50
rankings, queryembedding, documenttexts and fusion, execute common work ONCE. Query technical
features can reuse embedding; router/features have a positive, currently unmeasured cost.
Sequential current baseline executes Dense then BM25; diagram dependencies do not claim
concurrent speedup. Full4action post-probe routing also pays BM25+embedding+Dense+RRF even
when ultimately returning BM25/Dense. Avoided reranking does not unload resident weights.

Let h be additional probe/features/router milliseconds; r incremental reranking cost, and s
skipfraction. Mean break-even condition s*r>h (constant incremental-cost approximation);
actual deployment needs per-query cost correlation and p95 tests. Illustrative h grid below,
NOT measured router overhead. For varying costs use mean(skipped incremental cost)>mean(h).
"""
    reports["COST_AWARE_ARCHITECTURE_PROPOSAL.md"] = (
        architecture
        + "\n\n"
        + table(
            [
                {
                    "illustrative_overhead_ms": h,
                    "measured_standalone_increment_ms": rerank_increment,
                    "break_even_skip_fraction": h / rerank_increment
                    if rerank_increment > 0
                    else "undefined",
                }
                for h in (0.1, 1, 5, 10)
            ],
            [
                "illustrative_overhead_ms",
                "measured_standalone_increment_ms",
                "break_even_skip_fraction",
            ],
        )
    )
    reports["LIMITATIONS.md"] = "# Limitations\n\n" + LIMITATIONS
    reports["STAGE_4_4B_PROPOSAL.md"] = """# Stage 4.4B proposal — not authorized or started

Prefer narrow adaptive reranking S3/S4 to full4strategy cost-aware learning first: common
probe already incurs both backend searches, while dominant optional cost is50pair reranking.
Candidate policy predicts incremental G from available query+RRF/BM25/Dense probe features,
then reranks if estimated benefit exceeds a Train-inner-selected quality/cost risk threshold;
no reranker-derived features or qrel/ID leakage. Reuse existing frozen probe38 and technical
features as small preregistered alternatives, not an open-ended model/threshold sweep.

Before any fit: separately authorize stage; freeze limited model budget, exact group nested
cross-fitting with all target/cost/threshold preprocessing inside training folds, random and
simple heuristic controls at matched actualcalls, unconditional AlwaysS3/S4, fallback/error
rules and exact selection criterion. Do not select from this Oracle frontier and call it CV.
Model cost explicitly variable perquery, require safety against harmful skipping; train on
positive/negative gain magnitude, not ties-as-certain semantic equivalence.

H1 unchanged: +.02 nDCG5, lower pairedCI>0, measured onlinep95<=1.2xFixed. H2 independent
proposal: domain/expert/answer-quality evidence must justify and freeze margin BEFORE any
independent evaluation (grid .005/.01/.02 here did not justify one). Tentative efficiency
target: >=20% actual mean E2E latency reduction, p95nonincrease and >=20% measured reranker
call reduction; preregister simultaneous confidence criteria and power/sample-size planning.
Use a one-sided clusterCI lowerqualitydelta>-margin and upperlatencyratio<=target, account
multiplicity if testing H1/H2/candidates. Need real deployed-path latency, including all
probe/features/router overhead, and a separately authorized independent dataset with adequate
graded evidence. Current weak Train Oracle is neither independent nor non-inferiority gold.

No Stage4.4B fitting/generation/evaluation runs in this stage. HOLD/provenance blocker remain.
"""
    reports["STAGE_4_4A_SUMMARY.md"] = (
        "# Stage 4.4A completed exploratory quality-efficiency feasibility\n\n"
        + "Real fixed benchmark: Train300x4x3=3600 executions, plus160 warm-up/80 diagnostic; no failed retrievals. "
        + "Compatibility stop and user-approved continuation: "
        + str(compatibility)
        + ". "
        + "All300 retained for latency; joint plots/replay use only explicitly reported strict-compatible subset. "
        + "RTX3060Laptop6GiB, pinnedBGE-M3/reranker-v2-m3, CUDAFP16, singlequery/pairbatch1, CPUthreads4.\n\n"
        + table(
            lat,
            [
                "strategy_id",
                "mean_ms",
                "p50_ms",
                "p95_ms",
                "mean_speedup_vs_fixed",
            ],
        )
        + f"\nStandalone S4-S3 mean increment={rerank_increment:.6f} ms. "
        + "Actual component spans in RETRIEVAL_COMPONENT_COST_REPORT.\n\n"
        + table(categories, ["category", "count", "share", "mean_gain", "sum_gain"])
        + f"\nFull Train Fixed={quality['fixed']:.6f}; RRF={quality['rrf']:.6f}; "
        + f"Binary Oracle={quality['binary_oracle']:.6f}; Gap={quality['binary_gap']:.6f}, "
        + f"95% CI={quality['binary_gap_ci']}. Four Oracle separate={quality['four_oracle']:.6f}.\n\n"
        + table(
            budgets, ["budget", "actual_calls", "ndcg_at_5", "delta_fixed", "excluded_fraction"]
        )
        + "\nExploratory quality constraints:\n\n"
        + table(
            constraints,
            [
                "epsilon",
                "minimal_calls",
                "potential_call_saving",
                "oracle_quality",
                "random_expected_min_fraction",
            ],
        )
        + (
            "\nA substantial theoretical selectivity reserve exists: at zero average loss "
            "toFixed,388/3061calls suffice in hindsight. "
        )
        + (
            "This can compensate harmful decisions acrossqueries and is not per-query "
            "no-loss. Avoiding only nonpositive gains "
        )
        + (
            "would use849calls and reachBinaryOracle. Random at388calls has markedly lower "
            "expected quality; selection matters. "
        )
        + (
            "Learning that selection remains unproven; previous limited routerquality results"
            " are not confirmation ofH2.\n\n"
        )
        + (
            "Recommend separately scoped adaptive-reranking development over full4action "
            "search as the first next experiment, "
        )
        + (
            "subject to independent quality margin justification and real online overhead "
            "measurement. Fixed Pareto and estimated "
        )
        + (
            "hypothetical frontier are distinct in QUALITY_EFFICIENCY_FRONTIER.md. "
            "OriginalH1criteria unchanged; noH2confirmation.\n\n"
        )
        + "Verification/test outcomes: verification.json and checks.json (final sealing only after these pass). "
        + (
            "Reproduction: docs/routing/STAGE4_4A.md. Allpreviousartifacts unchanged; no "
            "routerfit, reserveddata, LLM or push. "
        )
        + "STOP after4.4A,4.4Bproposal only.\n\n"
        + LIMITATIONS
    )
    for name, content in reports.items():
        (ROOT / name).write_text(content + "\n")
    save(
        ROOT / "report_manifest.json",
        {
            "reports": ["STAGE_4_4A_PROTOCOL.md", *reports],
            "figures": plots,
            "sha256": {name: file_hash(ROOT / name) for name in reports},
        },
    )


if __name__ == "__main__":
    run()
