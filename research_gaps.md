# Research Gaps and Proposed Contribution

**Status:** Preliminary evidence-based gap analysis, 22 December 2026. A claim of scientific novelty has **not** been established.

## 1. What is already known

The literature establishes that external retrieval can be integrated with language generation [@lewis2020rag], that BM25 and dense passage retrieval use different relevance signals [@robertson2009bm25; @karpukhin2020dpr], and that rank fusion can combine results [@cormack2009rrf]. Adaptive retrieval and generation control are documented by Adaptive-RAG, Self-RAG, and CRAG [@jeong2024adaptive; @asai2024selfrag; @yan2026crag].

Two 2026 studies are particularly relevant to the novelty claim. **Query-Adaptive Hybrid Search** conditions sparse/dense fusion on the query [@posokhov2026hybrid]. **One Size Does Not Fit All!** studies dynamic retriever and generator selection, including quality/cost behavior [@anand2026drag]. **TechDocRAG** directly investigates technical-document evidence structure [@lee2026techdocrag]. These studies mean that neither “adaptive retrieval” nor “technical-document-aware RAG” can be claimed as a wholly new concept.

## 2. Narrow candidate research gap

The proposed question is whether **a lightweight selector among four complete retrieval configurations**, informed by query type and technical evidence artifacts, can improve **Recall@5 under a defined retrieval-latency constraint** relative to the strongest validation-selected fixed configuration in the studied technical-document corpus.

Potential distinctions to test:

| Dimension | Existing related work | Proposed thesis focus | Required validation |
|---|---|---|---|
| Adaptation target | Triggering retrieval, reasoning depth, fusion weights, model selection | Selection among S1 BM25, S2 Dense, S3 Hybrid, S4 Hybrid + Rerank | Verify direct comparability with 2026 routing papers |
| Technical-document signal | TechDocRAG already conditions relation expansion on query intent | Predicted artifact needs plus observable metadata for S1–S4 selection | Test incremental value over query-only and Avg-IDF routing; never use gold evidence types as online inputs |
| Feasibility analysis | Adaptive-RAG, Query-Adaptive Hybrid Search, and DRAG include oracle references | Mandatory early quality matrix and oracle gap | Treat as a feasibility safeguard, not novelty |
| Evaluation | Different datasets, measures, and compute budgets | Fixed chunking, identical corpus, separate retrieval/generation/cost, router overhead | Full reproducible protocol and strong baselines |
| Practicality | Some systems invoke expensive runtime models | Lightweight routing under mean latency budget | Report p50/p95 and latency constraints |

These are **proposed research design choices**. They do not prove novelty. Targeted full-text inspection is recorded in `literature_matrix.md`; it narrows the candidate contribution to incremental empirical evidence about the controlled routing problem. Different action names, an early oracle, or a technical corpus alone do not establish an advance. A negative finding about routability would still answer the research question.

## 3. Falsifiable scientific questions

**RQ1 — Oracle feasibility:** Do the four strategies differ enough at the query level to justify adaptive selection? Measure oracle gap and strict-win frequency, with paired uncertainty intervals.

**RQ2 — Feature predictability:** Are query class and evidence-artifact features predictive of the strategy that maximizes retrieval utility? Compare routing without such features and with them.

**RQ3 — Quality–cost trade-off:** Does the implemented router improve the primary retrieval metric relative to the best fixed strategy without exceeding the latency constraint? Include the router's own cost.

**RQ4 — Generalization:** Does performance persist across held-out technical-document families, versions, and query categories? Treat this as exploratory if the dataset is too small.

## 4. Decision gate before router development

The pilot (approximately 40–60 development-only queries) should produce a query-by-strategy quality matrix. Use an internal validation partition for operational fixed-strategy selection; report the ex-post best fixed as a separate descriptive bound. Let `BestFixed` be the validation-selected strategy and `Oracle` the per-query highest observed retrieval-quality choice. A sufficiently large oracle gap is **necessary evidence of possible value**, not proof of routability. Its quality-only value does not guarantee a policy satisfying the latency constraint. A small gap may require:

1. Checking annotation validity and whether relevant passages were exhaustively identified.
2. Checking query diversity and technical artifacts.
3. Verifying retrieval strategy implementation and fair candidate budgets.
4. Reporting a negative feasibility result if the gap remains small.

Do **not** adapt the held-out test set to manufacture the gap. If the pool or dataset design is revised following the pilot, clearly document the change and reserve fresh independent test data.

## 5. Proposed contribution wording (conditional)

> This thesis investigates a technical-document-aware routing method that selects among four retrieval pipelines using observable query and evidence-type signals. Its contribution will be assessed through an independently evaluated oracle-feasibility analysis, comparison with strong fixed and dynamic baselines, and cost-aware ablation experiments.

Avoid: “This is the first method to select retrieval strategies adaptively.” This is incompatible with verified related work.

## 6. Open issues for the supervisor

- Is a 3-percentage-point improvement in Recall@5 meaningful and statistically resolvable with the planned test sample?
- Should latency be retrieval-stage mean or full end-to-end mean for the primary constraint? Current working definition: retrieval-stage mean, with end-to-end latency reported secondarily.
- What is the canonical relevance unit: a chunk, a technical-document section, or an evidence span mapped to chunks?
- Which technical documentation domains and licenses permit reproducible release?
- Can authentic engineer questions and two independent annotators be obtained?
- Can the validation-tuned Avg-IDF router and query-only learned router be accepted as minimum adaptive controls? Is an additional adaptive-fusion implementation feasible?

**Next action:** Resolve the source/protocol issues in `bibliography_verification.md`, agree on relevance units and inference-time features, and run the development-only pilot before finalizing a novelty claim.
