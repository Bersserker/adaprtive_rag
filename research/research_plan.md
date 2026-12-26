# Research Work Plan: January–May 2027

**Title:** Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation

**Guiding principle:** Validate the possibility of useful query-dependent strategy selection **before** building the adaptive router. All documents and deliverables are in English.

| Period | Main activities | Checkable deliverables |
|---|---|---|
| **January 2027** | Resolve literature verification issues and define the four-strategy pool; agree on relevance units, inference-time features, primary metrics, and uncertainty criterion; assemble ~40–60 validated development-only pilot questions; run each strategy; distinguish internally validation-selected and ex-post fixed references; calculate oracle gap and tie/strict-win rates; assess precision and cost feasibility. | Chapter 1 draft; experiment specification; pilot annotation notes; oracle feasibility report; go/no-go decision. |
| **February 2027** | Expand corpus and QA dataset; validate evidence labels; record provenance and document versions; construct train/validation/test splits; implement and lock baseline configurations; run reproducible baseline evaluations. | Dataset manifest, annotation protocol, quality-control report, baselines, retrieval evaluation pipeline. |
| **March 2027** | Analyze associations between query types, technical artifacts, and successful strategies; design lightweight router; implement algorithm and integrated RAG prototype; run internal validation. | Chapter 2 draft; feature definitions; trained/implemented router; validated prototype. |
| **April 2027** | Freeze selections before test access; compare S1–S4, validation-selected best fixed, random routing, always-all, Avg-IDF routing, query-only routing, and oracle; run feature and pool ablations; separately assess retrieval, generation, and cost; calculate paired/grouped uncertainty intervals and analyze failures. | Chapter 3 experiments; figures, tables, statistical report, quality–cost discussion. |
| **May 2027** | Interpret results, document limitations, finalize all chapters, check bibliography and claims, prepare defense materials. | Final thesis, checked bibliography, reproducibility checklist, presentation. |

## Agreed fixed retrieval pool

- **S1:** BM25.
- **S2:** Dense semantic retrieval.
- **S3:** Hybrid sparse + dense with fixed fusion.
- **S4:** Hybrid + reranking.

Structure-aware chunking is held constant and is not itself routed in the initial experiment. All strategies must use the same source corpus and final context budget.

S3 uses fixed RRF over the S1/S2 candidate union; S4 reranks that same union. Return at most five unique chunks for primary evaluation. Freeze model checkpoints, candidate depths, index settings, fusion, and reranker configuration using development data. The always-all control fuses the four S1–S4 top-five rankings with unweighted RRF and returns five chunks, with no additional reranker after fusion; check whether it duplicates S4. Its specification does not expand the primary action pool.

## Provisional primary hypothesis

> The adaptive router improves macro query-level Recall@5 by at least 3 percentage points over the validation-selected best fixed strategy at no more than a 20% increase in mean retrieval-stage latency (including router overhead).

Thresholds are provisional until approved by the supervisor. Retrieval and generation measurements must be separate.

The proposed joint confirmatory rule requires a one-sided 95% lower bound for the paired Recall@5 gain of at least 0.03 and a one-sided 95% upper bound for the ratio of router-inclusive to fixed mean retrieval latency of at most 1.20. Freeze the interval method before testing. Insufficient precision means an inconclusive outcome. Resampling must respect document-family dependence and within-query timing repetitions.

The proposed 200–300 questions describe the total main dataset, not the test sample. Keep pilot examples in development data, group near-duplicate questions and related versions, and validate every scored question/evidence pair. Pool evidence across strategies, document unjudged candidates, and reserve gold artifact labels for training or analysis. Query-based artifact predictions and any timed probe retrieval must match the deployed feature pipeline.

## Risk register

| Risk | Early mitigation |
|---|---|
| Oracle gap too small | Run January pilot before implementing routing; report negative result honestly |
| Synthetic QA labels incomplete | Manually verify source passages, inspect alternative supporting evidence, keep annotation status |
| Query distribution too narrow | Stratify by artifact and query type; distinguish authentic from synthetic questions |
| Test leakage | Freeze splits before optimization; use grouped splits by document/version when feasible |
| Overlap with recent prior work | Critically review 2026 hybrid adaptation, retriever selection, and technical-document papers |
| Latency comparison unfair | Fix hardware, output budgets, repetitions, warm-up, and count router overhead |
| Scope expansion | Do not add GraphRAG, HyDE, multi-query, or chunking adaptation without formal justification |
| Feature leakage | Separate predicted evidence needs from gold artifact labels; count probe-search cost |
| Low statistical precision | Estimate variability on the pilot; preserve independent groups and report inconclusive outcomes |
| Weak or duplicate controls | Include Avg-IDF/query-only routing; audit always-all equivalence to S4 |

## Thesis outline

**Chapter 1: Analysis of Context Retrieval Methods in RAG Systems**
1.1 RAG Architecture and Technical Documentation as an Information Source.
1.2 Retrieval Strategies and Adaptive Query Routing Methods.
1.3 Evaluation Metrics, Limitations of Existing Approaches, and Problem Formulation.

**Chapter 2: Method for Adaptive Retrieval Strategy Selection**
2.1 Formal Problem Definition: Strategy Pool, Query Features, Routing Function, Cost Budget.
2.2 Technical Documentation Corpus and Query Dataset Annotation.
2.3 Adaptive Selection Algorithm: Query Classification and Decision Rule.
2.4 Software Prototype Architecture and Test Environment.

**Chapter 3: Experimental Investigation**
3.1 Experimental Methodology, Baselines, Metrics, and Statistical Protocol.
3.2 Adaptation Potential: Oracle Experiment and Baseline Strategy Evaluation.
3.3 Adaptive Method Evaluation, Ablations, and Error Analysis.
3.4 Computational Efficiency and the Quality–Cost Trade-off.
