# Research Work Plan: January–May 2027

**Title:** Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation

**Guiding principle:** Validate the possibility of useful query-dependent strategy selection **before** building the adaptive router. All documents and deliverables are in English.

| Period | Main activities | Checkable deliverables |
|---|---|---|
| **January 2027** | Verify literature and define K=4 retrieval pool; agree on primary retrieval and latency metrics; assemble a small technical-document corpus and ~40–60 validated pilot questions; execute each strategy for each question; calculate quality matrix, best fixed baseline, oracle gap, and tie/strict-win rates; refine hypothesis. | Chapter 1 draft; fixed experiment specification; pilot dataset and annotation notes; oracle pilot report; go/no-go decision. |
| **February 2027** | Expand corpus and QA dataset; validate evidence labels; record provenance and document versions; construct train/validation/test splits; implement and lock baseline configurations; run reproducible baseline evaluations. | Dataset manifest, annotation protocol, quality-control report, baselines, retrieval evaluation pipeline. |
| **March 2027** | Analyze associations between query types, technical artifacts, and successful strategies; design lightweight router; implement algorithm and integrated RAG prototype; run internal validation. | Chapter 2 draft; feature definitions; trained/implemented router; validated prototype. |
| **April 2027** | Evaluate on held-out data; compare S1–S4, best fixed, random router, always-all, and oracle; run ablations; separately assess retrieval, generation, and cost; calculate paired confidence intervals and analyze failures. | Chapter 3 experiments; figures, tables, statistical report, quality–cost discussion. |
| **May 2027** | Interpret results, document limitations, finalize all chapters, check bibliography and claims, prepare defense materials. | Final thesis, checked bibliography, reproducibility checklist, presentation. |

## Agreed fixed retrieval pool

- **S1:** BM25.
- **S2:** Dense semantic retrieval.
- **S3:** Hybrid sparse + dense with fixed fusion.
- **S4:** Hybrid + reranking.

Structure-aware chunking is held constant and is not itself routed in the initial experiment. All strategies must use the same source corpus and final context budget.

## Provisional primary hypothesis

> The adaptive router improves macro query-level Recall@5 by at least 3 percentage points over the validation-selected best fixed strategy at no more than a 20% increase in mean retrieval-stage latency (including router overhead).

Thresholds are provisional until approved by the supervisor. Retrieval and generation measurements must be separate.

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
