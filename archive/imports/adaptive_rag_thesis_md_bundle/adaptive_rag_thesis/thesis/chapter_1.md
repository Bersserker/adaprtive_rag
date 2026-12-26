# Chapter 1. Analysis of Context Retrieval Methods in RAG Systems

**Status:** Literature-based research draft, 22 December 2026. No thesis-specific experiments have been completed. Statements about the proposed system describe intended methods, not observed performance.

## 1.1. RAG Architecture and Technical Documentation as an Information Source

### 1.1.1. Retrieval-augmented generation and its components

Retrieval-Augmented Generation (RAG) combines a language model with an external information source that can be queried at inference time. In the formulation of Lewis et al. (2020), parametric knowledge in a neural sequence model is combined with non-parametric knowledge in a document index [@lewis2020rag]. The value of retrieval is not simply to add more text to a prompt. It also permits responses to be grounded in documentation that may be too specialized, too recently updated, or too version-dependent to treat model memory as an authoritative source. Gao et al. (2023) describe how RAG has developed into a family of designs encompassing indexing, retrieval, augmentation, and generation choices [@gao2023survey].

For this thesis, the operational RAG pipeline is decomposed into seven stages. First, documents are acquired under documented versions and licenses. Second, parsing extracts text and structural elements, including headings, tables, code blocks, and references. Third, chunking creates indexable evidence units and assigns stable identifiers. Fourth, sparse and/or dense indexes are built over these units. Fifth, the user's question is analyzed and retrieval is performed. Sixth, selected chunks are ordered and packed into a context window. Finally, a fixed language model generates an answer using the supplied evidence and an explicit response prompt. The proposed adaptive mechanism intervenes primarily at the **fifth stage**, choosing the retrieval pipeline; it is not intended to make independent decisions about the generator model, chunking method, or answer style.

This separation matters for causal interpretation. Suppose a hybrid retrieval system gives better answers than a lexical system. The difference might arise from better initial ranking, larger context volume, reranking, a different document parser, or generator variability. When the research question concerns strategy selection, these other factors must be controlled or recorded. In the main comparisons, the corpus, chunking, generator, and final context budget will remain constant. Candidate-generation depth may vary by strategy where necessary, but candidate depth and total work must be logged.

Retrieval quality and answer quality remain distinct. A system can retrieve the correct passage and still produce a misleading answer. Conversely, an LLM might answer a familiar question correctly from parametric knowledge without using the retrieved evidence. The first outcome concerns context selection; the second concerns grounding and generation. Long-context studies further show that supplying relevant material is not sufficient to guarantee that the generator uses it effectively, particularly when crucial information appears in the middle of the input (Liu et al., 2024) [@liu2024lost]. These observations justify separate evaluation of retrieval and generation stages rather than a single undifferentiated RAG score.

### 1.1.2. Technical documentation as a structured evidence source

Technical documents are not ordinary prose collections. A user manual may combine descriptive paragraphs, identifier-value tables, warnings, numbered procedures, compatibility matrices, diagrams, and cross-referenced clauses. Software documentation adds API signatures, configuration files, version notes, and command-line examples. A question about a maximum operating value may require a table row plus a footnote; a troubleshooting question may require an ordered sequence and a prerequisite from another section. Lee and Choi (2026) investigate this relation-preservation problem directly, emphasizing connections among technical identifiers, structured elements, and supporting evidence [@lee2026techdocrag].

Several properties are particularly relevant to retrieval. **Exact identifiers**—such as an error code, a command-line option, or a firmware revision—benefit from accurate token preservation and may be difficult to paraphrase. **Numerical facts** require retention of units, operating conditions, and qualifiers; an isolated value is not a sufficient answer if the manual specifies different thresholds by model. **Procedures** require sequence and dependency, so selecting one instruction from a multistep list can misrepresent the intended operation. **Cross-references** create evidence dependencies that may not be visible to a bag-of-words retriever or an embedding model operating on isolated chunks. **Versions** introduce an additional relevance dimension: a semantically related passage from an outdated release may be technically incorrect for the requested version.

An important distinction is therefore made between a *retrievable chunk* and an *evidence unit*. A retrievable chunk is the representation indexed by a search system; the evidence unit is the source content required to support an answer. One chunk may contain several evidence units, while one answer may require units distributed across several chunks. If annotations contain only source passage identifiers, retrieval evaluation must define how those identifiers map to the chunks returned by each strategy. Otherwise, reported Recall@K may depend more on segmentation artifacts than on actual retrieval quality.

### 1.1.3. Parsing, chunking, and metadata preservation

Chunking transforms documents into manageable indexable units. **Fixed-size chunking** creates segments according to a length threshold, often with overlap. It is straightforward and reproducible but can split a table or numbered procedure. **Semantic chunking** aims to keep conceptually related sentences together, but depends on additional modeling choices and may produce variable segment sizes. **Structure-aware chunking** uses headings, sections, lists, and other document features as boundary signals. In technical documentation, the last approach offers a direct way to preserve context that would otherwise be lost through flattening [@lee2026techdocrag].

The main investigation will hold one structure-aware chunking configuration constant across the four strategies. This is a deliberate scope decision. If chunking, retrieval, and routing changed simultaneously, observed differences would not isolate the effect of strategy selection. Each chunk should retain a stable chunk ID, source document ID, version, heading path, source span, artifact type, and parent reference where available. Tables should retain row and column labels. Code blocks should preserve indentation, symbols, and relevant language identifiers. A reproducible parser must record failed or lossy conversions rather than silently discarding them.

Structure-aware preprocessing is necessary but does not solve all evidence issues. Some relations cross sections or involve figures, and a purely text-based experiment may omit visual evidence. Such omissions should be stated as scope restrictions. Document versions and artifact metadata may be used as inference-time features only if they would truly be available in a deployed system and if their extraction cost is recorded. Ground-truth evidence location and oracle-winning strategy labels are **never** legitimate inputs to the deployed router.

### 1.1.4. Query categories and evidence requirements

A preliminary taxonomy is proposed to organize analysis, not to assume particular winners:

| Query class | Example request | Likely evidence artifact | Possible challenge |
|---|---|---|---|
| Definition | “What does parameter X mean?” | Explanatory paragraph or glossary | Synonyms and technical terminology |
| Numerical parameter | “What is the maximum input voltage for model Y?” | Specification table and notes | Exact identifiers, units, version qualifiers |
| Procedure | “How is service Z restarted?” | Numbered steps and prerequisites | Missing steps and ordering |
| Troubleshooting | “What causes error E42?” | Code list and corrective procedure | Exact codes and multiple related passages |
| Cross-section | “Which setting is required before enabling mode A?” | Multiple clauses | Combining evidence from distinct sections |
| Version comparison | “What changed between versions 2.0 and 3.0?” | Release notes and versioned specifications | Temporal or version-specific relevance |

The taxonomy should be refined through real examples and annotation disagreement analysis. A question may occupy more than one category: a troubleshooting query can also require a numerical threshold. Accordingly, the model may eventually use multilabel attributes rather than a single rigid category. A key scientific question is whether these categories and artifact signals explain strategy performance variation after controlling for document source and query difficulty.

**Section 1.1 conclusion.** Technical-document retrieval is distinguished by precise tokens, structured evidence, and cross-element relations. These properties motivate a common structure-preserving ingestion baseline and a study of query-dependent retrieval choices; they do not, on their own, prove that adaptation is advantageous.

## 1.2. Retrieval Strategies and Adaptive Query Routing Methods

### 1.2.1. Sparse retrieval: BM25

Sparse lexical retrieval ranks passages according to token-level evidence. A standard probabilistic implementation is BM25, whose term-weighting scheme accounts for term frequency, document frequency, and document length. Robertson and Zaragoza (2009) explain the probabilistic relevance framework underlying BM25 and related methods [@robertson2009bm25]. In simplified form, the BM25 score for query \(q\) and document \(d\) can be written as

\[
\operatorname{BM25}(q,d)=\sum_{t\in q}\operatorname{IDF}(t)\frac{f(t,d)(k_1+1)}{f(t,d)+k_1\left(1-b+b\frac{|d|}{\overline{|d|}}\right)}.
\]

Here \(f(t,d)\) is the within-document term frequency, \(\overline{|d|}\) is the mean indexed document length, and \(k_1,b\) control term saturation and length normalization. The formula is one common variant; practical implementations differ in preprocessing and inverse-document-frequency handling.

BM25 is an important baseline because exact words and rare technical tokens can be highly informative. It is comparatively inexpensive to run after indexing, does not require learned embeddings, and has interpretable relevance signals. However, literal matching may miss paraphrased questions when a manual expresses the same concept in different words. Tokenization can also split identifiers or normalize meaningful punctuation incorrectly. It would be inappropriate to infer from these properties that BM25 is always best on error codes or worst on definitions: the actual outcomes depend on corpus composition and preprocessing.

### 1.2.2. Dense retrieval

Dense retrieval maps a query and a passage into continuous vector representations and ranks passages by vector similarity. Dual-encoder architectures make it possible to precompute passage representations and search a dense index efficiently. Dense Passage Retrieval (DPR) demonstrated the practicality of learned dense representations for open-domain question answering on its evaluated datasets (Karpukhin et al., 2020) [@karpukhin2020dpr].

The general scoring function is

\[
\operatorname{score}_{\mathrm{dense}}(q,d)=\operatorname{sim}(E_q(q),E_d(d)),
\]

where \(E_q\) and \(E_d\) denote query and passage encoders. Depending on the model, \(\operatorname{sim}\) may be cosine similarity or an inner product. Dense retrieval can match semantic paraphrases and related terminology. Its performance nevertheless depends on the embedding model, domain vocabulary, chunk granularity, and index settings. Technical codes and exact numbers may be poorly separated in a semantic embedding space, and an embedding model trained on general-domain data may underrepresent specialized conventions. These are hypotheses about possible failure modes to be checked empirically.

Dense index cost includes document embedding generation and storage; online cost includes query encoding and nearest-neighbor search. The thesis will report whether measured latency includes query embedding and will separate offline indexing costs from online query processing. The dense model is held constant across all strategies that use it, preventing the hybrid variants from gaining an unfair advantage through stronger embeddings alone.

### 1.2.3. Hybrid retrieval and rank fusion

Sparse and dense rankings can be combined to exploit lexical exactness and semantic matching. One practical method is Reciprocal Rank Fusion (RRF), introduced as a rank-aggregation procedure by Cormack et al. (2009) [@cormack2009rrf]. For a document \(d\) returned in multiple ranked lists,

\[
\operatorname{RRF}(d)=\sum_{r\in\mathcal{R}}\frac{1}{c+\operatorname{rank}_r(d)},
\]

where \(\mathcal{R}\) is the set of input rankings and \(c\) is a positive smoothing constant. The formula avoids direct comparison of differently scaled BM25 and embedding similarity scores.

Hybrid retrieval raises choices about candidate counts, rank-fusion parameters, duplicate handling, and how source versions are filtered. A hybrid implementation that retrieves far more candidates than a sparse or dense baseline may improve recall simply by allocating more work. For a fair study, both the final returned context budget and intermediate candidate depth must be explicitly specified. Fusion parameters should be tuned only on development or validation data.

Recent work complicates simplistic novelty claims. Posokhov et al. (2026) already investigate **query-adaptive hybrid search**, using query-conditioned fusion weights rather than one fixed coefficient [@posokhov2026hybrid]. The proposed thesis therefore does **not** claim originality for adapting sparse/dense weights in general. Its narrower target is choosing among four complete retrieval configurations, including a reranking option, with technical-artifact-aware features and a strict quality–latency comparison.

### 1.2.4. Neural reranking

Reranking separates candidate retrieval from a second stage that computes more expressive relevance estimates for query–passage pairs. A cross-encoder, for example, jointly processes a query and each candidate passage instead of scoring independently precomputed document vectors. This can capture interactions unavailable to a simple dual-encoder similarity score, but requires additional inference work proportional to the number and length of candidates. A reranker also cannot recover relevant evidence that was excluded before the reranking stage.

For this research, **S4 = Hybrid + Reranking** will reuse the same sparse and dense candidate sources as S3, followed by a fixed reranker. The distinction between S3 and S4 is therefore principally the presence of the reranking stage. The reranker model, candidate count, batching scheme, and hardware must be recorded. Its computational overhead makes S4 a potentially useful test of whether a router can assign costly processing selectively.

### 1.2.5. Adaptive retrieval is not one single mechanism

RAG methods described as *adaptive* may adapt different decisions. Adaptive-RAG (Jeong et al., 2024) predicts question complexity and selects among processing strategies of different complexity, including approaches that require differing amounts of retrieval and reasoning [@jeong2024adaptive]. Self-RAG (Asai et al., 2024) involves on-demand retrieval and self-reflection to assess generated content [@asai2024selfrag]. Corrective RAG evaluates the retrieved evidence and applies correction/refinement when retrieval appears inadequate (Yan et al., published in Findings of IJCNLP-AACL 2026 following an earlier 2024 preprint) [@yan2026crag]. These studies provide strong motivations for adaptation, but do not evaluate the exact same routing decision.

A useful conceptual taxonomy is:

| Adaptation target | Question answered by controller | Relation to thesis |
|---|---|---|
| Retrieval triggering | Should the system retrieve at all? | Related but outside primary strategy pool |
| Retrieval depth | How many retrieval/reasoning rounds? | Relevant as background |
| Retrieval algorithm | BM25, dense, hybrid, or hybrid + rerank? | **Primary research target** |
| Fusion coefficients | How should sparse/dense rankings be weighted? | Close related work; not main decision |
| Evidence correction | Is retrieved evidence sufficient or misleading? | Complementary control mechanism |
| Generator selection | Which generation model should be used? | Controlled, not adapted |
| Chunking policy | How should documents be segmented? | Controlled, not adapted |

More recent research makes this distinction even more important. Anand et al. (2026) propose dynamic retriever–generator selection, including query-performance-prediction-based routing and a supervised router [@anand2026drag]. Their work is a close methodological comparator, so this thesis must articulate what a technical-document-specific study adds: explicit evidence-artifact features, a compact and transparent strategy pool, early oracle feasibility testing, and rigorous control of retrieval, generation, and cost measurements. These are **proposed design emphases**, not yet demonstrated novelty.

Technical-document research also provides relevant alternatives. Lee and Choi (2026) preserve relations among technical elements rather than relying solely on flattened chunks [@lee2026techdocrag]. That work emphasizes evidence representation and relation recovery; the present thesis instead controls a common structure-aware representation while investigating retrieval-policy choice. A future extension might combine routing with relation-preserving retrieval, but doing so in the initial study would enlarge the variable space and weaken interpretability.

### 1.2.6. Fixed strategy pool and scope restriction

The initial pool is deliberately modest:

| ID | Configuration | Main signal | Incremental online cost and limitations |
|---|---|---|---|
| S1 | BM25 | Exact lexical matches | Index lookup; sensitivity to lexical mismatch |
| S2 | Dense retrieval | Learned semantic similarity | Query embedding and vector search; domain-model dependence |
| S3 | Hybrid retrieval | RRF combination of S1 and S2 rankings | Runs both retrieval paths; fusion and candidate management |
| S4 | Hybrid + reranking | S3 candidates with cross-encoder relevance | Additional model inference, potentially higher tail latency |

This range is broad enough to create plausible quality–cost distinctions while remaining implementable and auditable. Complex iterative methods, HyDE, GraphRAG, multi-query expansion, and alternate chunking strategies are excluded from the **primary** strategy pool. Their exclusion does not imply poor performance; it reduces confounding and research workload for a Master's thesis.

The candidate pool must be frozen before confirmatory test evaluation. Should pilot evidence reveal near-identical performance, the project may reconsider data coverage or the pool, but such changes must be explained and validated on new held-out queries. The final claims must be limited to the strategy pool that was actually evaluated.

**Section 1.2 conclusion.** Existing literature supports the plausibility of adaptivity, but also establishes that related routing and fusion methods already exist. The scientific question is not whether adaptive RAG can be built; it is whether selecting among **these four retrieval pipelines** using **technical-query and evidence-structure features** produces a reproducible benefit under a constrained budget.

## 1.3. Evaluation Metrics, Limitations of Existing Approaches, and Problem Formulation

### 1.3.1. Retrieval quality metrics

Information retrieval requires explicit relevance judgments. Let \(G_q\) denote the set of relevant evidence units for query \(q\), and let \(R_q^k\) denote the top-\(k\) returned evidence units after mapping retrieved chunks into the annotation unit. Then

\[
\operatorname{Recall@k}(q)=\frac{|G_q\cap R_q^k|}{|G_q|},\qquad |G_q|>0.
\]

Recall@K quantifies how much of the known relevant evidence was retrieved. If there is exactly one judged relevant evidence unit, Recall@5 is a binary per-query outcome; with several relevant units it can take intermediate values. The evaluation must handle unanswerable queries and zero-relevance cases separately rather than divide by zero. A synthetic source anchor alone does not ensure that all other relevant passages have been found.

**Precision@K** measures the proportion of returned units that are relevant; it must define the denominator when fewer than \(k\) units are returned. **MRR** emphasizes the rank of the first relevant result. **nDCG@K** incorporates ranking position and potentially graded relevance. These metrics answer different questions: a retriever may achieve high Recall@5 while placing evidence low in the list, which can affect context packing and generation. BEIR provides a widely used framework for benchmarking retrieval models across heterogeneous tasks and emphasizes the importance of evaluation across datasets rather than relying on one domain (Thakur et al., 2021) [@thakur2021beir].

The primary pre-registered metric for this study is **macro-averaged query-level Recall@5**, with nDCG@5 and MRR as secondary retrieval metrics. The annotation schema will differentiate *relevant evidence spans*, *annotated evidence units*, and *retrieval chunks*. Results should also be stratified by query class and evidence artifact. Document-level relevance must not be silently mixed with chunk-level relevance.

### 1.3.2. Generation quality metrics

Generation evaluation concerns the answer rather than the ranking. **Faithfulness** asks whether factual claims in the answer are supported by the provided context. **Answer relevance** asks whether the answer addresses the question. **Answer correctness** compares the response against a validated reference answer or independently judged truth. RAGAS offers methods for evaluating RAG components, including reference-free assessment approaches (Es et al., 2024) [@es2024ragas]. RAGBench provides an annotated benchmark and explainable evaluation dimensions for context use and generated responses (Friel et al., 2024) [@friel2024ragbench].

Automated generation judges introduce their own uncertainty. A model evaluating faithfulness may overlook subtle numerical errors or treat plausible paraphrases as correct. Technical queries are especially sensitive to units and version qualifiers. Accordingly, automatic assessments should use fixed judge prompts and model versions and be calibrated against a manually inspected subset where feasible. Generation evaluation will use one fixed generator, one response prompt, equivalent context budgets, and reported token usage. A retrieval improvement that does not translate into better answer correctness must be reported as such.

### 1.3.3. Computational efficiency and experimental cost

The research question includes computational efficiency, which must be defined operationally. Online retrieval cost includes query feature extraction, query encoding where applicable, sparse/vector retrieval, fusion, and reranker inference. If a router performs a preliminary retrieval to obtain features, that preliminary work belongs in its latency and cost. Offline index construction and corpus embedding costs should be reported separately from online per-query cost. For full RAG measurements, generation latency and input/output tokens add a separate dimension.

At minimum, latency reporting will distinguish retrieval-only from end-to-end response latency and include the mean, median (p50), and p95. Latency experiments should fix hardware, concurrency, batching, cache policy, and warm-up schedule, and run repeated measurements. If an LLM-based router is tested, its calls and tokens must be measured. A faster mean does not guarantee acceptable tail latency, and an observed quality advantage may not be worthwhile under stringent application budgets.

The intended primary hypothesis compares Recall@5 and **mean retrieval-stage latency**, including routing overhead. Other cost measures are reported to avoid masking trade-offs. A secondary cost-aware analysis may employ a utility such as \(U(q,s)=Q(q,s)-\lambda C(q,s)\), with score and cost scales specified in advance. Results for different \(\lambda\) values must not be selected opportunistically based on the test set.

### 1.3.4. Dataset design and annotation validity

The quality of an oracle experiment depends directly on its relevance labels. A proposed source-conditioned QA-generation process can establish a known evidence anchor for each question, but that anchor may be incomplete: multiple passages can support the answer, and a version-related answer may require evidence from several places. Consequently, synthetic generation can accelerate **candidate construction**, not replace manual evaluation of evidence correctness and completeness.

The pilot is planned to contain roughly 40–60 questions; the main corpus approximately 200–300, conditional on validation quality and availability. Every example should store query text, query category, document version, source location, one or more evidence spans, and annotation provenance. A stratified review sample will be manually checked; if two reviewers are available, agreement will be assessed on independently labeled items using a measure appropriate to the annotation scheme. A separate set of authentic questions will be preferred for external validity, if accessible. Where authentic questions cannot be collected, this limitation must be explicit.

Benchmark sources can guide this process but may not directly supply the required evidence-label representation. BEIR focuses on information retrieval evaluation, while RAGBench includes varied industry-domain and RAG-assessment examples, including material related to manuals [@thakur2021beir; @friel2024ragbench]. Candidate reuse must be audited for licensing, corpus compatibility, relevance units, and potential overlap with models used for synthetic query creation or evaluation.

Train, validation, and final test partitions must be separated before selecting the router. Where document families or product versions overlap, simple random query splitting may leak content: nearly identical questions may appear in both training and test. Grouped splits and version-sensitive analysis should therefore be considered. Oracle-derived labels for training a router can be computed only on permitted training/development examples; the final held-out labels must remain unavailable until the evaluation protocol is frozen.

### 1.3.5. The oracle experiment and adaptation potential

Let the fixed strategy pool be \(\mathcal{S}=\{S_1,S_2,S_3,S_4\}\), let \(\mathcal{Q}\) be a labeled evaluation set, and define \(Q(q,s)\in[0,1]\) as the predeclared retrieval-quality score of strategy \(s\) on query \(q\). Executing all four strategies yields a query-by-strategy quality matrix. The **quality-only oracle** is

\[
Q_{\mathrm{oracle}}=\frac{1}{|\mathcal{Q}|}\sum_{q\in\mathcal{Q}}\max_{s\in\mathcal{S}}Q(q,s).
\]

For a fixed strategy \(s\), its evaluation quality is \(\overline{Q}(s)=|\mathcal{Q}|^{-1}\sum_q Q(q,s)\). The best *validation-selected* fixed strategy, \(s_{\mathrm{val}}^*\), is identified without inspecting held-out test results. Its held-out quality is \(\overline{Q}_{\mathrm{test}}(s_{\mathrm{val}}^*)\). The operational oracle gap is reported as

\[
\Delta_{\mathrm{oracle}}=Q_{\mathrm{oracle,test}}-\overline{Q}_{\mathrm{test}}(s_{\mathrm{val}}^*).
\]

For analytical clarity, the study will additionally report the **ex-post best fixed** strategy on the evaluation set, which is not an allowed deployable model-selection procedure. Since the oracle can pick the best of the pool for each query, its quality on the same labels cannot be lower than that of any fixed member of the pool. The operational gap against a validation-selected strategy can be larger than the purely ex-post fixed-versus-oracle gap; both should be labeled unambiguously.

Ties need explicit treatment. If BM25 and hybrid + reranking both achieve Recall@5 = 1 for a question, choosing the expensive option is not a necessary consequence of a quality-only oracle. For descriptive oracle labels, use a predefined rule, such as selecting the lowest-cost strategy among quality ties. The main analysis should separately report strict improvements over the fixed baseline and the frequency of ties. Mean per-query oracle quality is an upper reference **only for the chosen metric and candidate pool**; it is not an upper bound on all possible RAG configurations or on simultaneous quality and cost.

Oracle analysis should precede router development because it tests a necessary premise: whether query-specific strategy choice has sufficient potential to justify prediction overhead. A measurable oracle gap establishes potential, not predictability. Even when strategy performance differs, the differences may be unrelated to observable query features. The pilot should therefore inspect both the oracle gap and associations between strategy advantage, query class, artifact type, and costs. The final independent comparison will then test whether an implemented router captures any of this potential.

### 1.3.6. Required baselines, ablations, and statistical safeguards

At minimum, the final study will compare the router against S1–S4 individually, the validation-selected best fixed strategy, a random router, an always-all retrieval-plus-reranking configuration, and the hindsight oracle. The **always-all** configuration is an expensive combined baseline; it is not guaranteed to be an accuracy upper bound. The **oracle** is a nondeployable quality reference. A random router is a sanity check: it helps reveal whether claimed improvements arise merely from occasionally choosing more expensive strategies.

Ablations should remove or alter one component at a time: query-class features, document-artifact indicators, explicit classification, and reranking. Such tests help distinguish the contribution of the routing signal from that of the underlying retrieval strategies. Paired comparisons on the same queries and bootstrap confidence intervals can quantify uncertainty. The main hypothesis must be evaluated using a frozen protocol, and subgroup analyses should be treated as exploratory unless the categories and tests were specified in advance. With small evaluation samples, statistical power and uncertainty may dominate apparently promising point estimates.

### 1.3.7. Limitations of existing research and the scoped problem statement

The literature provides several established insights: external retrieval can support evidence-grounded generation; lexical, semantic, and fused retrievers offer different modeling approaches; adaptive RAG can alter retrieval behavior; and technical documents contain structural relations that flattened chunks may fail to preserve [@lewis2020rag; @karpukhin2020dpr; @jeong2024adaptive; @lee2026techdocrag]. Yet these findings do not establish that the specific **four-strategy selector** is beneficial for the target documentation under the intended Recall@5 and latency constraints.

A defensible research gap must be narrower than “adaptive RAG has not been studied.” In particular, query-adaptive hybrid search (Posokhov et al., 2026) and dynamic retriever–generator routing (Anand et al., 2026) already address closely related decisions [@posokhov2026hybrid; @anand2026drag]. The proposed thesis investigates a controlled and reproducible combination of: (i) technical-document-specific query/artifact features; (ii) selection among fixed sparse, dense, hybrid, and reranked pipelines; (iii) early oracle feasibility assessment; and (iv) formal quality–latency constraints. Whether this combination constitutes a meaningful contribution must be assessed against the full texts and experiments of related works, not asserted solely on the basis of different terminology.

The formal selection task is to learn a function

\[
\pi(q,x_q)\in\mathcal{S},\qquad \mathcal{S}=\{S_1,S_2,S_3,S_4\},
\]

where \(x_q\) comprises features available before executing the selected retrieval strategy. The primary constrained objective is to maximize expected retrieval quality, subject to a specified mean-latency limit relative to the validation-selected best fixed strategy. In empirical terms, the proposed confirmatory targets are a Recall@5 gain of at least **0.03 absolute** and a mean retrieval latency ratio of at most **1.20**. These thresholds are provisional. The optimization criterion must account for routing time and avoid privileged oracle information at inference.

The next chapter will specify feature extraction, annotation procedures, algorithm design, and the experimental software architecture. The experimental chapter will report whether the hypothesis survives the oracle feasibility gate, the held-out baseline comparison, and uncertainty analysis. Negative or mixed results are legitimate research outcomes.

**Chapter 1 conclusion.** The relevant literature supports the study of strategy selection but does not prejudge its value on technical documentation. A compact, controlled retrieval pool and an early oracle analysis provide a testable foundation for a method whose potential benefits and costs can be reported independently.

---

**Citation convention:** `[@key]` refers to `../references.bib`. Bibliographic details and publication status are recorded in `../research/bibliography_verification.md`.
