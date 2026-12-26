# Literature Matrix: Adaptive Retrieval for Technical Documentation

**Updated:** 22 December 2026. **Scope:** Structured preliminary review based on publishers' bibliographic records, abstracts, and available article pages. Not a completed systematic or full-text review.

The `Citation key` column corresponds to `../thesis/references.bib`.

| Citation key / source | Main problem and approach | Evaluation information available from source description | Relevance to thesis | Important limitation / follow-up |
|---|---|---|---|---|
| `lewis2020rag` — Lewis et al., NeurIPS 2020 | Combines non-parametric retrieval with parametric sequence generation; introduces RAG formulations. | Knowledge-intensive NLP tasks, including open-domain question answering. | Architectural foundation; motivates evidence-grounded answers. | Not a study of the specific sparse/dense/hybrid/reranked routing pool. |
| `robertson2009bm25` — Robertson & Zaragoza, 2009 | Reviews probabilistic retrieval and BM25 family. | Theoretical and methodological treatment of term-based ranking. | Strong lexical baseline and explanation of term matching. | Exact performance on technical documentation is an empirical question. |
| `cormack2009rrf` — Cormack et al., SIGIR 2009 | Combines rankings using reciprocal rank fusion. | Rank-aggregation study. | Defines the S3/S4 hybrid combination mechanism. | Fusion settings and candidate counts require validation. |
| `karpukhin2020dpr` — Karpukhin et al., EMNLP 2020 | Learns dense representations for passage retrieval in QA. | Evaluated on open-domain QA benchmarks. | Semantic baseline; motivates embedding-based retrieval. | Reported benchmark gains do not transfer automatically to technical corpora. |
| `gao2023survey` — Gao et al., arXiv 2023 | Surveys naive, advanced, and modular RAG architectures. | Research survey, not a single primary experiment. | Literature structure, design choices, failure modes. | Preprint citation; check the version used. |
| `jeong2024adaptive` — Jeong et al., NAACL 2024 | Selects QA/RAG strategies based on predicted query complexity. | Open-domain QA, including varying query complexity. | Core example of learned adaptive processing. | Its action space differs from choosing among BM25/Dense/Hybrid/Rerank. |
| `asai2024selfrag` — Asai et al., ICLR 2024 | Uses retrieval on demand and self-reflection during generation. | Evaluates generative quality and grounding-related behavior. | Shows alternative adaptation mechanisms. | Not the same decision as pre-retrieval algorithm routing. |
| `yan2026crag` — Yan et al., Findings IJCNLP-AACL 2026 | Corrects and refines retrieved evidence after evaluating its adequacy. | Retrieval-augmented generation robustness. | Complementary approach to retrieval quality control. | Earlier 2024 preprint; cite official 2026 publication consistently. |
| `thakur2021beir` — Thakur et al., NeurIPS D&B 2021 | Heterogeneous zero-shot retrieval benchmark. | Diverse IR tasks and ranking measures. | Establishes baseline evaluation practices. | May not provide the exact artifact-level labels needed. |
| `es2024ragas` — Es et al., EACL 2024 | Automated assessment of RAG components. | RAG evaluation framework, including reference-free approaches. | Generation/grounding metrics. | Judge scores need calibration for technical facts and numerical units. |
| `friel2024ragbench` — Friel et al., arXiv 2024 | RAG benchmark and explainable assessment labels. | Diverse industry-oriented RAG examples and explainable metrics. | Candidate data and annotation design references. | Validate source licensing and chunk-level labels before reuse. |
| `liu2024lost` — Liu et al., TACL 2024 | Tests model sensitivity to placement of relevant context. | Multi-document QA and key-value retrieval. | Motivates fixed context packing and separate generation tests. | Does not evaluate our routing strategy pool. |
| `posokhov2026hybrid` — Posokhov et al., MAKE 2026 | Query-conditioned weight prediction for hybrid sparse/dense retrieval. | Hybrid retrieval efficiency/effectiveness experiments. | **Very close prior work**; limits claims about query-adaptive hybrid novelty. | Compare its adaptation target and protocol with complete-pipeline routing. |
| `lee2026techdocrag` — Lee & Choi, AI 2026 | Relation-preserving retrieval over technical-document elements. | Technical document QA and relation-oriented comparisons. | Direct evidence that document structure matters. | Its central contribution is evidence representation, not the same four-way routing task. |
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

## Required full-text extraction template

For each close paper, add a new verified note containing: exact experimental action space; features available before routing; supervised labels and split design; source corpus; datasets and query types; quality metrics; latency accounting; baselines; statistical uncertainty; concrete limitations; and a short statement of overlap with this thesis.

**Do not fill unavailable details by inference from the paper's title or abstract.**
