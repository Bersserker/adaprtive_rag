# Literature Matrix: Adaptive Retrieval for Technical Documentation

**Updated:** 22 December 2026. **Scope:** Targeted literature review. The accessible full-text methods and results of the three closest 2026 studies were inspected; numerical tables embedded outside the extracted text were not independently audited. Other entries have the verification depth recorded in `bibliography_verification.md`. This is not a systematic review or a replication.

The `Citation key` column corresponds to `thesis/references.bib` (from the repository root).

| Citation key / source | Main problem and approach | Evaluation information available from source description | Relevance to thesis | Important limitation / follow-up |
|---|---|---|---|---|
| `lewis2020rag` — Lewis et al., NeurIPS 2020 | Combines non-parametric retrieval with parametric sequence generation; introduces RAG formulations. | Knowledge-intensive NLP tasks, including open-domain question answering. | Architectural foundation; motivates evidence-grounded answers. | Not a study of the specific sparse/dense/hybrid/reranked routing pool. |
| `robertson2009bm25` — Robertson & Zaragoza, 2009 | Reviews probabilistic retrieval and BM25 family. | Theoretical and methodological treatment of term-based ranking. | Strong lexical baseline and explanation of term matching. | Exact performance on technical documentation is an empirical question. |
| `cormack2009rrf` — Cormack et al., SIGIR 2009 | Combines rankings using reciprocal rank fusion. | Rank-aggregation study. | Defines the S3/S4 hybrid combination mechanism. | Fusion settings and candidate counts require validation. |
| `karpukhin2020dpr` — Karpukhin et al., EMNLP 2020 | Learns dense representations for passage retrieval in QA. | Evaluated on open-domain QA benchmarks. | Semantic baseline; motivates embedding-based retrieval. | Reported benchmark gains do not transfer automatically to technical corpora. |
| `gao2023survey` — Gao et al., arXiv 2024 revision | Surveys naive, advanced, and modular RAG architectures. | Research survey, not a single primary experiment. | Literature structure, design choices, failure modes. | Pinned to v5, 27 March 2024; initial submission 2023; stable citation key retained. |
| `jeong2024adaptive` — Jeong et al., NAACL 2024 | Selects QA/RAG strategies based on predicted query complexity. | Open-domain QA, including varying query complexity. | Core example of learned adaptive processing. | Its action space differs from choosing among BM25/Dense/Hybrid/Rerank. |
| `asai2024selfrag` — Asai et al., ICLR 2024 | Uses retrieval on demand and self-reflection during generation. | Evaluates generative quality and grounding-related behavior. | Shows alternative adaptation mechanisms. | Not the same decision as pre-retrieval algorithm routing. |
| `yan2026crag` — Yan et al., Findings IJCNLP-AACL 2026 | Corrects and refines retrieved evidence after evaluating its adequacy. | Retrieval-augmented generation robustness. | Complementary approach to retrieval quality control. | Earlier 2024 preprint; cite official 2026 publication consistently. |
| `thakur2021beir` — Thakur et al., NeurIPS D&B 2021 | Heterogeneous zero-shot retrieval benchmark. | Diverse IR tasks and ranking measures. | Establishes baseline evaluation practices. | May not provide the exact artifact-level labels needed. |
| `es2024ragas` — Es et al., EACL 2024 | Automated assessment of RAG components. | RAG evaluation framework, including reference-free approaches. | Generation/grounding metrics. | Judge scores need calibration for technical facts and numerical units. |
| `friel2024ragbench` — Friel et al., arXiv 2024 | RAG benchmark and explainable assessment labels. | Diverse industry-oriented RAG examples and explainable metrics. | Candidate data and annotation design references. | Validate source licensing and chunk-level labels before reuse. |
| `liu2024lost` — Liu et al., TACL 2024 | Tests model sensitivity to placement of relevant context. | Multi-document QA and key-value retrieval. | Motivates fixed context packing and separate generation tests. | Does not evaluate our routing strategy pool. |
| `posokhov2026hybrid` — Posokhov et al., MAKE 2026 | Query-conditioned weight prediction for hybrid sparse/dense retrieval. | Hybrid retrieval efficiency/effectiveness experiments. | **Very close prior work**; limits claims about query-adaptive hybrid novelty. | Compare its adaptation target and protocol with complete-pipeline routing. |
| `lee2026techdocrag` — Lee & Choi, AI 2026 | Relation-preserving retrieval with intent-conditioned expansion. | Technical document QA and relation-oriented comparisons. | Close overlap in structure-aware query control. | Also adapts retrieval paths; cannot be characterized as representation alone. |
| `anand2026drag` — Anand et al., arXiv 2026 | Joint dynamic retriever/generator selection, including training-free and supervised routing. | Reported comparisons on QA benchmarks and latency. | **Very close prior work**; strongest novelty overlap to examine. | Preprint; verify full methodology, datasets, and whether artifact-aware routing is evaluated. |

## Proposed narrative for Chapter 1

1. Start with the RAG architecture and why technical evidence is structurally different from ordinary passages.
2. Compare the four retrieval strategies as controlled algorithmic alternatives, not as inherently ordered by quality.
3. Distinguish types of adaptation: triggering, depth, fusion-weight, evidence correction, and complete-pipeline routing.
4. Review the close **2026** studies before specifying what the thesis does differently.
5. Separate retrieval metrics, generation metrics, and cost measurements.
6. Conclude with an **empirical question**: is the oracle gap large and predictable enough to justify an adaptive router under a latency budget?

## Reading priorities

- **First:** `jeong2024adaptive`, `posokhov2026hybrid`, `anand2026drag`, `lee2026techdocrag` — direct contribution and novelty comparison.
- **Second:** `thakur2021beir`, `es2024ragas`, `friel2024ragbench` — metrics, datasets, and label validity.
- **Third:** `robertson2009bm25`, `karpukhin2020dpr`, `cormack2009rrf` — precise retrieval baseline specification.
- **Background:** `lewis2020rag`, `gao2023survey`, `asai2024selfrag`, `yan2026crag`, `liu2024lost`.

## Full-text evidence notes

The locations below refer to section and table identifiers in the linked primary sources, accessed on 22 December 2026. Reported findings remain the authors' claims; no thesis results are implied. Unresolved issues are tracked separately in `bibliography_verification.md`.

### Query-Adaptive Hybrid Search — `posokhov2026hybrid`

[Publisher full text](https://www.mdpi.com/2504-4990/8/4/91), §§3.1–3.4, 4.1–4.2, Appendix A, Algorithm A1:

- **Actions/features/labels:** query-embedding predictor over 101 sparse/dense mixing weights; supervision from relevance-based nDCG@10 profiles. Dense-encoder training is another experimental factor.
- **Data/splits:** multilingual MLDR and MIRACL; official MLDR partitions; MIRACL development used for final evaluation with validation sampled from training (§3.1). Table 2 nevertheless says MLDR development; resolve before reproduction.
- **Controls/cost/uncertainty:** sparse, dense, fixed fusion, adaptive fusion, and per-query weight oracle (§4.1, Tables 2–4); ten seeded runs with means (§4). §3.3 gives efficiency claims, without a router-inclusive latency protocol comparable to this thesis.
- **Overlap:** oracle comparison and lightweight query adaptation already exist. Discrete pipeline selection is the scoped distinction.

### DRAG — `anand2026drag`

[Versioned full text](https://arxiv.org/html/2609.17709v1), §§3–6, Tables 2–5:

- **Actions/features/labels:** BM25, E5, E5 with reranking, decomposition with reranking; generator effort also varies. Avg-IDF/perplexity routing and Qwen routing trained on efficiency-aware oracle labels (§§3–4).
- **Data/splits:** TriviaQA, HotpotQA, MuSiQue; FRAMES transfer from MuSiQue (§§5.1, 6.3). Exact supervised validation partition remains unclear.
- **Controls/cost/statistics:** static, oracle, prompted router, ground-truth-AP control (§5.4); EM/F1/accuracy, AP@10; McNemar/paired t-tests (§5.5); A100, batch 12, routing plus downstream latency, offline indexing excluded (Table 5).
- **Limitations/overlap:** §4.1.2 reverses threshold direction between equation and prose. Oracle-guided pipeline routing substantially overlaps; this thesis fixes generation and studies technical evidence.

### TechDocRAG — `lee2026techdocrag`

[Publisher full text](https://www.mdpi.com/2673-2688/7/5/161), §§4.4–6.6, Tables 1–10:

- **Actions/features:** predicted intent controls graph relations and evidence bundling; identifier, summary, and raw views. Intent-label training/splits are insufficiently specified for reproduction.
- **Data/controls:** curated 7500+ QA subset from MPMQA, DesignQA, MMLongBench-Doc, LongDocURL; flat and non-flat baselines; shared generator and normalized evidence budget (§§5.1–5.3).
- **Evaluation/cost:** ranking, answer, and relation-aware metrics (§5.4); DesignQA resource profiling (Table 9), component ablations and parser perturbations (§6). Independent confidence intervals and subset manifests remain unverified; derived artifacts are available upon request (Data Availability).
- **Overlap:** intent-based technical retrieval already exists. The thesis must test incremental value of S1–S4 routing with a fixed representation.

### Adaptive-RAG — `jeong2024adaptive`

[Official PDF](https://aclanthology.org/2024.naacl-long.389.pdf), §3.2, pp. 7040–7041; §§4.2–4.4, p. 7041:

The query-only classifier selects no retrieval, one retrieval step, or iterative retrieval. Labels favor the simplest successful system, with dataset-derived fallback labels. The experiments hold BM25 retrieval fixed across processing strategies, include an oracle classifier, and measure answer scores, steps, and relative answer time. These are QA-level actions and labels, whereas the thesis proposes retrieval-quality supervision over S1–S4. This targeted inspection does not establish a complete audit of every experimental table.

## Consequences for the experimental design

Early oracle testing is a feasibility safeguard, not an original contribution. Add a validation-tuned Avg-IDF threshold router over the same S1–S4 pool as a feasible adaptive control inspired by DRAG; label it an adaptation, not a reproduction. Assess artifact features beyond this control and beyond a query-only learned router. Reproducing adaptive fusion would require freezing a separate score-normalization and training protocol; it is an optional additional comparator, not a fifth primary strategy.
