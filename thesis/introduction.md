# Introduction

**Master's thesis working title:** *Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation*

**Status:** Research draft, 22 December 2026. Research findings and experimental measurements have not yet been obtained. The quantitative hypothesis below is provisional and must be approved before confirmatory testing.

## Background and relevance

Large language models (LLMs) can produce fluent responses to diverse questions, but their internal parameters are not a sufficiently transparent or readily updateable repository of technical facts. Answers to questions about software configuration, equipment parameters, fault codes, or operating procedures often depend on a particular version of an external document. Retrieval-Augmented Generation (RAG) addresses this requirement by retrieving external evidence for answer generation. The original RAG framework combined parametric generation with a non-parametric index; subsequent surveys describe a growing range of retrieval, augmentation, and generation architectures [@lewis2020rag; @gao2023survey].

Retrieving appropriate evidence is not a trivial preliminary operation. Traditional lexical retrieval, dense semantic retrieval, rank fusion, and neural reranking use different relevance signals and may exhibit distinct error modes. BM25 is based on probabilistic term matching, whereas dense passage retrieval represents questions and passages in a learned embedding space. Reciprocal Rank Fusion (RRF) provides a mechanism for combining heterogeneous ranked lists [@robertson2009bm25; @karpukhin2020dpr; @cormack2009rrf]. A retrieval configuration that succeeds at paraphrased questions need not be equally effective at exact technical identifiers, and additional reranking can increase latency even when it improves ranking quality. These are plausible technical differences, not assumptions about which strategy will perform best in the target dataset.

The structure of technical documentation makes this problem particularly interesting. Relevant evidence may consist of a named setting, a row of a specification table, an ordered procedure, a code example, or a reference to another section. A version qualifier may determine whether an otherwise plausible answer is correct. Flattening documents into isolated passages may obscure relationships between an identifier and the supporting evidence. Recent technical-document RAG research explicitly studies relation preservation among clauses, tables, figures, and procedures [@lee2026techdocrag]. Consequently, both the query type and the structure of its potential evidence are reasonable candidates for adaptive routing features.

Adaptation itself is not a new idea. Adaptive-RAG selects different processing strategies according to predicted question complexity; Self-RAG employs on-demand retrieval and self-reflection; Corrective RAG evaluates and refines retrieved information [@jeong2024adaptive; @asai2024selfrag; @yan2026crag]. More recent studies examine query-adaptive hybrid fusion and dynamic retriever–generator selection [@posokhov2026hybrid; @anand2026drag]. Thus, the contribution of the present thesis cannot be framed as the first adaptive RAG approach. Instead, it must be located in the narrower problem of **choosing among a fixed, reproducible set of retrieval pipelines for structure-sensitive technical-document queries under a measurable cost constraint**.

## Research problem

A fixed retrieval policy applies one pipeline to queries with potentially different evidence requirements. Replacing it with an adaptive router introduces additional complexity and operating cost, however, and may offer no benefit if one strong fixed pipeline performs nearly as well on all queries. This motivates an empirical question that must precede router development: **do the candidate strategies have meaningful, measurable, query-dependent advantages on the target technical-document corpus?**

The study will first run each of four candidate retrieval strategies against a pilot query set with validated relevance judgments. Its oracle analysis will compare the best fixed strategy with a hindsight selector that chooses the highest-scoring strategy per query. A small or statistically uncertain oracle gap would limit the justification for building an adaptive selector. A larger gap would indicate potential—but would not establish that a practical router can realize that potential. The relationship between available features and the winning strategy must also be assessed. This staged approach is intended to prevent an engineering implementation from being mistaken for evidence of scientific value.

## Aim of the research

The aim is to **develop and experimentally assess a method for adaptive retrieval strategy selection in RAG systems for technical documentation**, grounded in observable query and document-artifact characteristics, and to establish the conditions under which it improves the retrieval-quality–computational-cost trade-off relative to strong fixed retrieval strategies.

## Research objectives

The research has six connected objectives:

1. Systematize retrieval strategies, adaptive routing approaches, technical-document characteristics, and suitable evaluation protocols.
2. Define a finite pool of retrieval strategies and construct an appropriately annotated technical-document query dataset, with explicit quality control and data-leakage safeguards.
3. Evaluate the feasibility of adaptation through an early oracle experiment and analyze variation across query and evidence types.
4. Develop and implement a query- and structure-aware strategy-selection algorithm using only inference-time available features.
5. Establish a reproducible experimental protocol that separately measures retrieval quality, generation quality, and computational efficiency.
6. Compare the developed selector with individual fixed strategies, the best fixed strategy, random routing, an always-all approach, and the oracle; conduct ablation, error, and statistical analyses.

## Object and subject of research

**Object of research:** the process of retrieving relevant contextual information from technical documentation in RAG systems.

**Subject of research:** methods of selecting a retrieval strategy based on observable characteristics of a query and the structure of technical-document evidence, and their relationships with retrieval quality and computational cost.

## Research hypothesis

The provisional, falsifiable primary hypothesis is:

> A query- and structure-aware adaptive strategy selector improves **Recall@5 by at least 3 percentage points** over the best fixed retrieval strategy, while increasing **mean retrieval-stage latency by no more than 20%**, including the router's overhead.

These thresholds are proposed design targets, **not measured findings**. Recall@5 will be macro-averaged over answerable queries with validated relevance judgments; five refers to returned chunks, with evidence coverage deduplicated across those chunks. The best fixed strategy will be selected by validation Recall@5, with a predeclared latency-based tie rule, and frozen before test access. Both targets will use the same scored test-query set. Chapter 1 proposes a joint uncertainty criterion for quality gain and latency ratio. Inadequate precision will be reported as inconclusive. End-to-end latency and answer correctness will be assessed separately. The hypothesis may be rejected.

## Methodological approach

The investigation combines a comparative literature review with controlled information-retrieval experiments. The initial strategy pool is restricted to **S1 BM25, S2 dense retrieval, S3 hybrid retrieval, and S4 hybrid retrieval with reranking**. The first three represent complementary candidate-generation and rank-fusion mechanisms; S4 adds a more expensive second-stage ranking operation. A common document parser, structure-aware chunking baseline, corpus version, and context budget will be used to reduce confounding.

A development-only pilot of approximately 40–60 questions will support the initial oracle analysis. The main dataset is planned to contain approximately 200–300 annotated technical questions in total, conditional on feasible annotation quality; these are not 200–300 test questions. Pilot examples will remain in development data. Synthetic candidate questions may be generated from documented source passages, but generated evidence anchors will not be assumed to provide exhaustive ground truth. Candidate pooling across all strategies, manual review of supporting and alternative evidence, provenance tracking, and an isolated final test split will be part of the protocol. Authentic engineer questions will be included if accessible; their absence will be recorded as a limitation.

The oracle experiment will measure every query–strategy pair, inspect ties, and compare the hindsight selector with separately identified operational and ex-post fixed references. Oracle analysis is established in related work and serves here as a feasibility gate. The adaptive router will be fitted using training/development data only. Its inputs may include query-derived predictions of evidence needs; manually annotated answer locations and artifact labels will be reserved for supervision and analysis. Any probe retrieval used to obtain online features will be timed. Evaluation will include a lightweight adaptive control, feature ablations, paired comparisons, confidence intervals, error analysis, and separate latency distributions. Retrieval and RAG evaluation studies provide methodological starting points, but their annotation units require explicit adaptation to the target corpus [@thakur2021beir; @es2024ragas; @friel2024ragbench].

## Anticipated contributions and significance

The **anticipated methodological contribution** is a formalized and implemented strategy-selection rule for the specified retrieval pool, accompanied by explicit cost accounting. The **anticipated empirical contribution** is evidence about how retrieval effectiveness varies across classes of technical-document questions, including a measurement of the achievable oracle improvement and of the fraction a deployable router captures. The **anticipated evaluation contribution** is a documented procedure connecting passage relevance judgments, query and artifact annotations, fixed-strategy controls, and statistical uncertainty.

Theoretical significance will lie in clarifying whether query type and technical-document structure are predictive of the relative utility of retrieval strategies under the chosen conditions. Practical significance may arise for technical support assistants, internal knowledge bases, API documentation search, and engineering help systems. Neither significance nor improvement is presumed: applicability will be constrained by the studied corpora, labels, models, and hardware.

## Structure of the thesis

**Chapter 1** analyzes RAG architecture, technical-document characteristics, fixed and adaptive retrieval strategies, metrics, and the resulting research problem. **Chapter 2** formalizes the proposed method, the data and annotation protocol, the routing algorithm, and the software architecture. **Chapter 3** reports the oracle study, comparisons with baselines, ablation and error analyses, and the observed quality–cost trade-offs. The final conclusion will be written only after experimental results are available.

---

**Citation convention:** `[@key]` refers to the adjacent `references.bib` (Pandoc-style Markdown citations). The manuscript must be checked against institutional formatting requirements before submission.
