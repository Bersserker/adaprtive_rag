# Adaptive Depth Reranking for Technical Documentation RAG

## Introduction and Chapter 1

Master's thesis working title: Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation.

Prepared on 30 December 2026 from the completed research record, with particular emphasis on Stage 4.6A/B, Adaptive Depth Reranking Oracle. This document contains the introduction and analytical first chapter, rather than a replacement for the complete experimental chapter. Existing experimental protocols and results remain unchanged.

The central distinction throughout is between measured fixed-depth performance, retrospective Oracle potential, and a proposed adaptive controller. The first two have supporting artifacts; the controller has not yet been trained or independently evaluated. All new hypothesis thresholds are proposals requiring approval.

# Introduction

## Relevance of the Research Topic

Retrieval-Augmented Generation (RAG) combines a language model with an external information collection that can be searched at inference time. The original framework connects parametric generation with non-parametric retrieval [1]. For technical documentation, this separation is valuable because an answer may depend on a particular software version, configuration setting, command, or operational prerequisite. External evidence can be updated and inspected without assuming that all relevant facts are reliably represented in model parameters.

The retrieval stage determines which evidence reaches the generator under a limited context budget. Missing a relevant passage can prevent a grounded answer; retrieving a plausible but version-incompatible passage can create a different failure. Technical documentation intensifies these risks because precise identifiers, code blocks, tables, procedures, and cross-references coexist with ordinary explanatory prose. The evaluation of context retrieval must therefore remain distinct from the evaluation of generated answers.

Lexical retrieval, dense representations, hybrid fusion, and neural reranking exploit different signals. A cross-encoder evaluates the query and each candidate jointly, but repeated evaluation of many query-document pairs can dominate the query-to-context path. Applying the same reranking depth to every query may perform unnecessary work when a shorter prefix already produces adequate observed quality. Conversely, premature stopping can omit evidence that a deeper ranking would recover.

The completed depth experiment provides a concrete motivation. On Dataset A Train3061, Fixed20 retains 99.4405% of the observed mean nDCG@5 of Fixed50 and evaluates 60% fewer reranker pairs. In a separate, fully compatible matched Train300 benchmark, mean latency decreases from 1179.660 ms to 487.308 ms, a reduction of 58.6908% [E1-E3]. These measurements establish the value of a fixed reduction in depth in the measured regime. They do not establish the performance of an adaptive controller.

The relevance of the thesis is consequently the need for evidence-based control of the retrieval quality-cost trade-off. An adaptive mechanism is justified only if it adds value beyond a strong economical fixed baseline, including the cost of obtaining its features and making its decisions.

## State of Research and Development of the Problem

Established retrieval research provides the main building blocks. BM25 is a probabilistic lexical ranking family [2]. Dense passage retrieval represents questions and passages in a learned embedding space [3]. Reciprocal Rank Fusion (RRF) combines rank positions without requiring a common score scale [4]. Surveys distinguish indexing, retrieval, augmentation, and generation choices across increasingly modular RAG systems [5].

Adaptation is also established. Adaptive-RAG selects processing strategies according to predicted question complexity [6]. Self-RAG introduces retrieval and reflection decisions within generation [7]. These mechanisms address different decisions from selecting the number of already retrieved candidates to rerank. Technical-document and query-adaptive hybrid research further overlaps with the broad motivation of this thesis: the existing project literature review identifies relation-preserving technical retrieval, query-conditioned fusion, and dynamic retriever-generator selection [11-13]. Their existence rules out a claim that adaptation in RAG is itself new.

The remaining question is narrower. Under a fixed technical-document corpus, candidate-generation process, reranker, and context contract, can an implementable policy reduce reranking work while maintaining a predeclared level of retrieval quality relative to a strong fixed depth? An Oracle can identify retrospective headroom, but it does not demonstrate that inference-time features predict the useful action or that the resulting controller is faster online.

The local literature review is targeted rather than systematic. It records primary-source verification depth, unresolved reproduction details, and incomplete numerical-table audits. Accordingly, this chapter uses mechanism-level comparisons and does not transfer published benchmark gains or claim a verified first contribution. A comprehensive novelty assessment remains necessary before a final priority claim.

## Research Aim and Objectives

The refined aim is to develop and experimentally evaluate adaptive control of reranking depth in RAG systems for technical documentation, reducing query-to-context latency and reranker pair evaluations while keeping retrieval quality within predefined acceptable limits relative to a strong fixed strategy.

The objectives are:

1. Analyze RAG architecture, technical-document evidence requirements, fixed retrieval strategies, and existing adaptation mechanisms.
2. Define a reproducible retrieval contract, relevance convention, action pool, quality endpoints, cost measurements, and data-separation rules.
3. Use saved Oracle outcomes to distinguish quality headroom from cost-reduction potential and identify a strong economical fixed comparator.
4. Design static and progressive depth controllers using only information available at the time of each decision, with explicit probe and router costs.
5. Establish a limited, grouped, nested development protocol with fixed baselines, label-blind random controls, and leakage safeguards.
6. Independently evaluate a frozen controller using paired quality non-inferiority and measured efficiency superiority, subject to separate authorization and an approved protocol.

Objectives 1-3 are supported by completed analyses to the extent documented in the research record. Controller development and independent evaluation remain future work. This document does not authorize or execute them.

## Object and Subject of the Research

The object of the research is the retrieval of contextual evidence from technical documentation for retrieval-augmented generation.

The subject is adaptive selection of reranking depth from a finite action pool using query characteristics and available intermediate retrieval results, and the relationship of that selection to retrieval quality, latency, and reranker workload.

The distinction limits the scope. The proposed method does not simultaneously redesign the generator, document parser, chunking process, or candidate retrievers. Such changes would introduce additional factors and require a separate experimental design.

## Research Hypothesis

The original hypothesis, H1, concerns quality-oriented strategy selection. It requires at least +0.02 absolute nDCG@5 over Best Fixed, a positive lower bound of a paired 95% confidence interval for the improvement, and online p95 no greater than 1.2 times the fixed comparator. H1 is preserved with its original criteria. The completed development experiments have not confirmed it [E4]. An older manuscript proposal based on Recall@5 and mean latency is historical and is not substituted for the registered nDCG@5/p95 criteria.

The proposed refined hypothesis, H2, is:

Adaptive selection of reranking depth from query characteristics and available intermediate retrieval results can reduce query-to-context latency and reranker pair evaluations while preserving retrieval quality within predeclared acceptable limits relative to a strong fixed-depth policy.

Let pi(h_q) select a depth from K = {0, 5, 10, 20, 50}, where h_q contains only information available when the decision is made. The intended problem is to minimize expected total latency E[L_pi] subject to E[Q_pi] >= rho E[Q_f] and an approved tail-latency safety condition. The cost of computing h_q belongs to L_pi.

For discussion, rho = 0.99 is proposed, with Fixed20 as the primary comparator and Fixed50 as a secondary historical comparator. Proposed targets against Fixed20 are at least 15% mean latency reduction and 20% pair saving. A p95 safety bound, final margins, significance level, and sample-size rationale require approval. These are not frozen confirmatory thresholds.

H2 requires a joint decision: quality non-inferiority and efficiency superiority must both hold. For a proposed 99% quality requirement, a suitable paired contrast is T_i = Q_i,adaptive - 0.99 Q_i,fixed. A positive predeclared one-sided lower confidence bound is required; failure to detect a quality difference is not evidence of non-inferiority. No independent H2 test has yet been performed.

## Research Methods

The study combines a targeted literature review, controlled information-retrieval comparisons, saved-outcome analysis, retrospective Oracle optimization, and statistical evaluation of paired query results. Historical router studies used limited model budgets and grouped validation; future controller development requires a separately approved grouped nested design.

The depth analysis fixes the action pool, candidate contract, models, tie rules, relevance convention, and cohorts before scoring. Dataset A quality is based on minimal full-depth replay and pointwise reconstruction of smaller prefixes; FreshStack uses saved complete Top50 outcomes after compatibility checks. Fixed-depth runtime is measured separately through real executions, rather than inferred from saved retrieval traces [E1].

Cost-aware Oracle tasks include quality maximization, minimum depth preserving each query's observed Fixed50 quality, maximum quality under a pair budget, and minimum pair count under a mean-quality constraint. The registered pair optimizer uses multiple-choice dynamic programming with integer costs and float64 objectives. The separate measured-input latency Oracle uses a numerical mixed-integer solver; it remains hindsight replay rather than measured adaptive runtime.

Uncertainty is assessed through paired bootstrap resampling that respects source-component dependence for Dataset A. Repeated timings remain grouped with their queries. Holm corrections apply to registered comparison families, whereas reported pointwise intervals are not simultaneous bands. Data provenance, compatibility deviations, immutable source hashes, and independent arithmetic checks form part of the methodology.

## Scientific Novelty

The thesis does not claim to invent RAG, adaptive retrieval, Oracle analysis, cross-encoder reranking, or the multiple-choice knapsack problem. Its completed contribution is a documented empirical analysis of the quality-cost structure of a fixed technical-document retrieval pipeline, including strong fixed-depth controls, exact pair accounting, and compatible real latency measurements.

The proposed methodological contribution is a controller for choosing among a finite set of reranking depths, potentially using progressive evidence and score reuse, with explicit accounting for probe costs and comparison against economical Fixed20. This contribution is prospective: neither the controller's effectiveness nor priority over all related work has been established.

A useful distinction is between a contribution to experimental evidence and a claim of algorithmic superiority. Negative quality-routing results and the failed binary RUN/SKIP development gate are retained because they identify limits of the tested designs and motivate a more precise question. They cannot be reclassified as positive controller results because a later Oracle experiment succeeds.

## Theoretical and Practical Significance

The theoretical significance is a clearer separation of four quantities: quality headroom within an action pool, minimum work under an observed quality constraint, learnability from available features, and real online efficiency. Their separation prevents a retrospective upper bound from being mistaken for achievable policy performance.

The practical significance is the demonstrated value of a simple fixed-depth optimization in a documented hardware regime and the identification of additional potential worth testing. An economical fixed baseline may already provide most of the useful acceleration without routing complexity. Any adaptive method must therefore justify its additional implementation and runtime costs against that baseline.

The intended application is technical-document search and assistance, including software configuration and API documentation. The evidence does not yet support claims of production readiness, energy savings, universal hardware portability, or improved generated answers. Automatic Production remains on HOLD, and independent evaluation requires a separate decision.

# Chapter 1. Analysis of Existing Context Retrieval Methods in RAG Systems

## 1.1. RAG Architecture and Technical Documentation as an Information Source

### 1.1.1. Functional Architecture and Evaluation Boundaries

A RAG pipeline can be decomposed into document acquisition, parsing, chunking, indexing, query processing, candidate retrieval, optional reranking, context assembly, and answer generation. Corpus versions and identifiers connect these stages and make it possible to trace returned evidence to source material. The generator is downstream of retrieval; its output depends on both selected evidence and generation behavior.

For this thesis, the controllable boundary is retrieval through context assembly. The measured query-to-context path includes query tokenization and embedding, BM25 and dense search, rank fusion, reranker tokenization and inference, and final ranking/context selection. Model loading is outside the warm-query timer. Index construction is a separate offline cost. These boundaries must be stated when latency is compared.

The research does not treat the number of retrieved chunks as an interchangeable measure of answer quality. A relevant passage may still be misused by a generator; an answer may appear correct because the model memorized it. Context-position effects provide an additional reason to control packing and evaluate answer generation separately [8]. No answer-quality improvement is inferred from the current retrieval results.

![RAG architecture and evaluation boundary](assets/rag_architecture.png)

### 1.1.2. Technical Evidence, Structure, and Versioning

Technical documents combine descriptive paragraphs with exact names, symbols, commands, configuration fragments, specification tables, and procedural dependencies. A version qualifier can change whether a passage is applicable. A command without its prerequisites may be incomplete evidence; a table value without its units or column label may be misleading.

A retrievable chunk is the unit stored in an index. An evidence unit is the source content needed to support a claim. They need not coincide. One answer may require several chunks, and one chunk may contain several facts. Relevance labels must explicitly describe which unit they judge; a source-passage identifier alone does not establish exhaustive evidence relevance.

Although structure-aware chunking is a reasonable general design option, the completed experiments preserve the released upstream chunks to maintain the Source Anchor mapping. The corpus was not retrospectively rechunked into a newly preferred segmentation. In particular, the draft 512-token/64-overlap proposal is not the executed experimental configuration [E5]. This distinction corrects the earlier pre-experiment manuscript's future-tense preprocessing plan.

For later deployment, version, heading, table context, and source-span metadata may support filtering and provenance checks. They do not automatically become legal prediction features: source identifiers that expose the target evidence can leak labels. A runtime feature must be available without access to the relevant answer or post-hoc judgment.

### 1.1.3. Data Representations Used in the Research

Dataset A is the pinned Kubernetes documentation benchmark used by the project. Its released corpus contains 7908 chunks from 952 represented source pages. The router/depth Train cohort contains 3061 queries in 505 source components after earlier approved exclusions; the 745-query Validation cohort has already been used for development. Both use weak binary Source Anchor labels, with a known supporting anchor rather than independently verified exhaustive relevance [E5].

FreshStack LangChain contains 203 queries and 49505 unique corpus identifiers after reproducing the official last-row-wins loader behavior. Its published native judgments are mapped using the existing binary convention. It differs from Dataset A in queries, corpus, and relevance construction. The published LangChain test has deliberately been repurposed as an exposed development pilot; it is not an independent final Test [E6].

The FreshStack blocker FS-TEXT-VERSION-PROVENANCE-001 remains open. The conflicting identifier does not occur in the evaluated Top50 candidates and is not a positive-IDCG contributor in this experiment, but this does not establish full text-version consistency or remove possible indirect index effects. Dataset provenance is consequently part of the validity assessment, not an administrative detail.

## 1.2. Context Retrieval Strategies and Adaptive Query Routing

### 1.2.1. Lexical Retrieval

BM25 scores a document from query-term evidence, balancing term frequency, document frequency, and length normalization [2]. A standard form sums IDF(t) multiplied by a saturating term-frequency factor. This representation preserves a direct connection to exact terms and is an important baseline for identifiers and commands, although technical tokenization can split symbols or names in consequential ways.

Its advantages include modest inference cost, interpretable matching signals, and independence from a query encoder. Its limitations include vocabulary mismatch and weak semantic matching for paraphrases. Whether these properties make it preferable for a particular technical query remains empirical; no query category is assigned an automatic winner in the evaluation.

### 1.2.2. Dense Retrieval

Dense retrieval maps a query and documents into a learned vector space and ranks candidates by similarity [3]. Document vectors can be computed offline, while query encoding contributes to online latency. The executed project uses a pinned BGE-M3 representation and exact cosine retrieval rather than assuming that a model name alone defines a reproducible implementation.

Dense similarity can support semantic matching, but exact identifiers, out-of-domain terminology, long queries, and version-specific distinctions can challenge the representation. A frozen encoder does not eliminate domain shift. Index dtype, normalization, corpus fingerprints, tokenizer behavior, and model revision all belong to the retrieval contract.

### 1.2.3. Hybrid Retrieval and Rank Fusion

Hybrid retrieval combines complementary ranked lists. In RRF, a document receives the sum of reciprocal rank contributions, 1/(c + rank), from the contributing lists [4]. Because this is a rank-based combination, sparse and dense raw scores do not need to be directly calibrated to a shared numerical scale.

The executed pipeline retrieves up to 50 candidates from each backend, uses c = 60, and keeps a final RRF candidate list capped at 50. Candidate counts, duplicate handling, and tie ordering matter: changing them changes the action outcomes and may alter both quality and cost. Hybrid retrieval also pays for both backend searches, including query encoding.

### 1.2.4. Cross-Encoder Reranking and the Depth Contract

A cross-encoder scores the query-document pair jointly. The reranker can revise the order of initially retrieved candidates, but each additional pair requires tokenization and inference. For a pointwise scorer, previously computed scores may be reused across prefix depths if the runtime and numerical compatibility assumptions are verified.

The depth actions are K = {0, 5, 10, 20, 50}. For depth k, only the first min(k, N_candidates) candidates of the original RRF list are scored. The prefix is sorted by descending raw logit, with ascending chunk identifier resolving ties. The unprocessed suffix is appended in its original RRF order. The pipeline returns Top10 and uses the first five entries as context. Logits and RRF scores are not mixed into one global score order [E1].

Depth0 is the RRF ranking and makes no reranker call; it still pays for query encoding, both searches, fusion, and context assembly. Depth50 is full reranking within the capped candidate pool. Changing depth therefore changes the extent of candidate refinement, not the method used to obtain candidates.

### 1.2.5. Adaptive Routing: Actions, Features, and Failure Modes

A query-only router selects an action from query features before observing retrieval results. A classifier predicts a preferred class; a quality regressor predicts expected utility for each action. These formulations differ when several actions tie, the loss from a wrong choice varies, or one action is much more expensive. Tie-aware retrieval utility is therefore more informative than unqualified label accuracy.

Retrieval-aware routing adds information from a probe, such as overlap among initial lists or score concentration. The probe is not free: a policy that eventually selects BM25 may already have paid for dense search to obtain its features. A progressive reranking policy obtains more informative cross-encoder features only after paying for an initial prefix.

The earlier project experiments illustrate why these distinctions matter. Primary Ridge on exposed Validation745 improves mean nDCG@5 by only 0.004274 over the fixed reranker, with a 95% interval spanning zero. Robust transformations, OOD abstention, nonlinear benefit-risk models, and retrieval probes do not establish the originally required +0.02 practical quality improvement. A separately registered binary RUN/SKIP controller saves 19.6678% of calls, below its 30% requirement, and fails its development gate [E4]. These are findings about tested policies, not proof that all adaptation is impossible.

Two future depth architectures follow from this record. A static controller selects 0/5/10/20/50 from query and initial retrieval features. A progressive controller starts with a small prefix and decides whether to stop or expand, reusing earlier scores. The latter may improve information available for decisions but adds an unavoidable probe floor, multiple sequential launches, and possible batching or tail-latency penalties. Both are proposed directions; neither has yet been trained or benchmarked as an adaptive system.

![Static and progressive controller options](assets/controller_options.png)

### 1.2.6. Comparison with Existing Adaptive RAG Approaches

The compared methods intervene at different points. Adaptive-RAG selects among processing strategies using predicted complexity [6]. Self-RAG integrates retrieval/reflection into generation [7]. Query-adaptive hybrid work varies fusion behavior, while relation-preserving technical RAG addresses structural evidence dependencies [11,12]. Dynamic retriever-generator selection changes a broader configuration space [13].

The proposed depth controller instead fixes candidate generation and controls how many candidates an existing cross-encoder evaluates. That restriction improves interpretability of the cost comparison, but it also limits the reachable actions: it cannot recover evidence missing from the original candidate pool. An Oracle over this restricted pool is not an upper bound for every possible retrieval system.

The project review records incomplete numerical audits for some close publications. Consequently, this chapter does not compare unsupported speedup figures or claim that the proposed method is the first adaptive-depth mechanism. The defensible research contribution is a specific controlled formulation, its supporting experimental evidence, and a future independently testable policy.

## 1.3. Evaluation Metrics and Protocols, Limitations, and Problem Formulation

### 1.3.1. Retrieval Quality Endpoints

The primary endpoint is macro-averaged nDCG@5. For ranked relevance grades r_j, DCG@K = sum_j [(2^r_j - 1)/log2(j + 1)], and nDCG@K = DCG@K/IDCG@K. IDCG is based on all known relevant items for the query, rather than only the returned subset. In the Source Anchor binary mode, the known positive has grade1 and gain1; this mode must not be confused with independently verified graded judgments.

Recall@K is the fraction of known relevant items recovered in TopK. MRR@K averages the reciprocal rank of the first known positive, with zero when none appears within K. Success@K records whether any known positive is retrieved. Under a single-anchor convention, Recall@5 and Success@5 coincide, but this equality does not generally hold with multiple positives.

An unjudged item remains unknown. Its numerical gain is zero only under the explicitly declared pilot scoring convention, not because an expert verified irrelevance. Similarly, an all-zero retrieved outcome does not establish that the question lacks an answer or that skipping reranking is semantically safe. An undefined IDCG must be handled under a predeclared eligibility rule, not silently imputed.

Retrieval benchmarks such as BEIR motivate heterogeneous evaluation and strong baselines [9]. Automated RAG assessment frameworks can support separate analysis of generation and grounding [10], but neither benchmark conventions nor automated judges automatically supply complete expert evidence labels for the present corpus.

### 1.3.2. Oracle Quality and Cost Metrics

Let Q_i,k be query i's nDCG@5 under depth k. A Depth Quality Oracle achieves O_depth = (1/N) sum_i max_k Q_i,k. For a fixed comparator f, Oracle Gap = O_depth - Q_f. A policy's regret is O_depth - Q_policy, and recovered gap is (Q_policy - Q_f)/(O_depth - Q_f) when the denominator is positive.

An Oracle uses the observed outcomes and labels retrospectively. It does not predict them from available features and does not include the inference cost needed to discover the correct action. Its result is a pool-conditional reference, not a guarantee of achievable performance.

Per-query preservation chooses the smallest k with Q_i,k >= Q_i,50. Mean-quality preservation minimizes total pairs while requiring only the average quality to match Fixed50. A relative quality-constrained Oracle instead requires Q_policy >= (1 - delta)Q_50. The mean constraint may compensate losses on some queries with gains on others; it is not a per-query safety guarantee.

The registered pair optimizer solves a multiple-choice knapsack problem by dynamic programming: D_i(b) = max_k [D_(i-1)(b - c_i,k) + Q_i,k], with one action per query and integer actual pair costs. Stored traceback and bounds support optimality within the specified discrete pool, subject to float64 arithmetic tolerances. This algorithmic certificate is distinct from statistical certainty about labels or generalization.

### 1.3.3. Efficiency Metrics and Timing Protocol

Reranker pair saving is 1 - C_policy/C_fixed. Call saving uses the number of queries invoking the reranker instead of pairs. Fixed20 saves 60% of pairs against Fixed50 but still invokes the reranker on every query. Pair count is a computational proxy and cannot be equated automatically with GPU time, energy, or VRAM.

Runtime endpoints include mean latency and p50/p95/p99, with speedup = mean(L_fixed)/mean(L_policy) and relative reduction = 1 - mean(L_policy)/mean(L_fixed). The boundary includes features, probes, routing, retrieval, scoring, and context selection for a real adaptive policy. Offline cached replay cannot establish online latency savings.

The completed fixed benchmark uses 300 matched training queries, three repetitions per depth, resident models/indexes, no query-result or embedding cache, batch1, CUDA FP16, and four CPU/BLAS threads on an RTX3060 Laptop. Separate warmup and randomized execution order reduce avoidable measurement bias. All 300 queries satisfy the benchmark's compatibility checks [E3]. This is a documented warm-query regime, not a universal deployment result.

### 1.3.4. Empirical Motivation from the Completed Depth Study

The following values motivate the problem formulation; the full experimental chapter must provide the detailed matrices, intervals, deviations, and solver evidence. Quality Train3061 and measured latency Train300 are intentionally reported separately.

Table 1. Dataset A / Train3061 (N=3061). Comparator: Fixed50. Quality in units 0-1; retention and pair savings in percent. Source: artifacts/stage4_6/train/fixed_quality.csv.

| Depth | nDCG@5 | Retention vs50 | Pair saving vs50 |
| --- | --- | --- | --- |
| 0 | 0.692418 | 88.7113% | 100% |
| 5 | 0.734183 | 94.0621% | 90% |
| 10 | 0.764003 | 97.8827% | 80% |
| 20 | 0.776163 | 99.4405% | 60% |
| 50 | 0.780530 | 100.0000% | 0% |

![Fixed depth and retrieval quality](assets/depth_quality.png)

Quality exhibits diminishing average returns on Dataset A, but it is not monotone for every query. Fixed20 loses quality against Fixed50 on 45 queries and improves it on 75. Its observed retention passes the feasibility screen; the preserved retention interval has a lower bound of 0.9899996223, slightly below 0.99. Rounding that bound does not establish non-inferiority.

Table 2. Dataset A / matched Train300 (N=300; 3 repetitions per depth). Comparator: Fixed50, batch1. Source: artifacts/stage4_6/benchmark_original/latency_summary.csv, verified against raw timings.

| Depth | Mean (ms) | p50 (ms) | p95 (ms) | p99 (ms) |
| --- | --- | --- | --- | --- |
| 0 | 48.304 | 37.195 | 241.355 | 252.759 |
| 5 | 150.592 | 138.220 | 325.326 | 359.710 |
| 10 | 261.622 | 247.488 | 414.854 | 465.917 |
| 20 | 487.308 | 471.906 | 631.360 | 723.255 |
| 50 | 1179.660 | 1155.966 | 1440.208 | 1568.939 |

![Measured fixed-depth latency](assets/depth_latency.png)

The matched Train300 quality values are 0.769274 for Fixed20 and 0.766714 for Fixed50. They differ from the full Train3061 means and must not be substituted for them. The 58.6908% mean latency reduction has a paired 95% interval of [58.2901%, 59.0855%]; it is a measured fixed-depth effect, not adaptive performance.

The Depth Quality Oracle reaches nDCG@5 = 0.838100 with a minimum-depth tie-broken mean of 2.915714. The per-query preservation Oracle uses 8410 pairs and reaches 0.831668. A mean-quality Oracle with 99% retention uses 2600 of the full 153050 pairs, a saving of 98.3012%. Relative to Fixed20's 60% saving, this leaves 38.3012 additional percentage points when both savings use Full50 as denominator. The 99% mean-quality Oracle nevertheless harms 420 queries by the same observed metric [E2].

Only 45 of 3061 queries require depth50 to achieve their observed Fixed50 quality in the specified pool and labels. This statement does not guarantee that the remaining queries need no full reranking in a real system. Unknown relevant passages, ties, and surrogate labels limit that interpretation.

The preregistered exploratory gate requires observed retention at least 99%, pair saving at least 30%, measured fixed mean latency reduction at least 20%, and at least 10 additional percentage points of Oracle pair reserve beyond the economical fixed comparator. All four criteria pass. The resulting GO justifies a separate controller study; it does not confirm H2 or authorize the next stage [E1,E2].

### 1.3.5. Statistical Protocol and Threats to Validity

Source-component dependence requires paired grouped inference rather than treating every query as unrelated. Dataset A uses 2000 source-component bootstrap replicates with seed42; FreshStack uses query bootstrap because certified source groups are unavailable. All timing repetitions remain with their query. Registered quality and runtime families use Holm adjustments; pointwise confidence intervals are not simultaneous confidence bands.

Validation745 and FreshStack203 have already been exposed in development. Neither provides an independent final confirmation of a newly selected controller. Fixed20 was selected on Train using the predefined observed-retention rule and then retained for replication. On FreshStack, Fixed0 has nDCG@5 = 0.227914, exceeding Fixed50 = 0.147045. Thus, a comparison only against Full50 would overstate the case for adaptation on that corpus. Different labels, query formats, and corpora prevent a causal attribution of the difference to any one dataset property [E6].

Internal validity is limited by reconstruction assumptions, the lack of a complete historical Top50 archive for Dataset A, approved journaled endpoint-compatible deviations, and FP16/batch sensitivity. Construct validity is limited by weak anchors, unknown judgments, incomplete pooling, and the distinction between retrieval and answer quality. External validity is limited by two documentation settings and one principal hardware regime. Statistical conclusion validity is limited by repeated development use, dependent queries, and hindsight selection in the Oracle.

Future mitigation requires complete candidate/score provenance, independently judged evidence, a frozen controller and protocol before holdout access, a predeclared power calculation, and real online timing that includes controller overhead. No new Test, Audit, or Calibration evaluation is performed for this document.

### 1.3.6. Formal Problem Statement and Chapter Conclusions

The proposed method selects a depth k in {0,5,10,20,50} after a common candidate-generation process. A static policy uses query and initial retrieval features. A progressive policy can additionally use already computed prefix scores, while charging their acquisition cost and avoiding repeated scoring of the same pair.

The target is lower expected query-to-context latency under a predeclared quality requirement and tail-safety bound relative to Fixed20. The controller must outperform this economical comparator, not merely the more expensive Full50. A future confirmatory decision must require both a positive one-sided quality-preservation contrast and a sufficiently favorable measured latency contrast. Margins, sample size, multiplicity, failure handling, and independent data access remain subject to approval.

The analysis supports three conclusions. First, no single retrieval mechanism or routing design can be assumed universally best for technical documentation. Second, fixed-depth optimization has a measured benefit in the completed experiment and must be treated as a strong baseline. Third, Oracle analysis identifies additional potential but does not close the gap between retrospective knowledge and an implementable controller. The next scientific task is to determine whether that potential survives the cost of probes and can be learned and independently verified. It is not executed here.

# References

[1] Lewis, P., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS, 2020. https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html

[2] Robertson, S., and Zaragoza, H. The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4), 333-389, 2009. DOI: 10.1561/1500000019.

[3] Karpukhin, V., et al. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP, 6769-6781, 2020. DOI: 10.18653/v1/2020.emnlp-main.550.

[4] Cormack, G. V., Clarke, C. L. A., and Buettcher, S. Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR, 758-759, 2009. DOI: 10.1145/1571941.1572114.

[5] Gao, Y., et al. Retrieval-Augmented Generation for Large Language Models: A Survey. arXiv:2312.10997v5, 2024. The project cites the pinned March 2024 revision.

[6] Jeong, S., et al. Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity. NAACL-HLT, 7036-7050, 2024. DOI: 10.18653/v1/2024.naacl-long.389.

[7] Asai, A., et al. Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. ICLR, 2024. https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html

[8] Liu, N. F., et al. Lost in the Middle: How Language Models Use Long Contexts. Transactions of the Association for Computational Linguistics, 12, 157-173, 2024. DOI: 10.1162/tacl_a_00638.

[9] Thakur, N., et al. BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models. NeurIPS Datasets and Benchmarks Track, 2021.

[10] Es, S., et al. RAGAs: Automated Evaluation of Retrieval Augmented Generation. EACL System Demonstrations, 150-158, 2024. DOI: 10.18653/v1/2024.eacl-demo.16.

[11] Posokhov, P., et al. Query-Adaptive Hybrid Search. Machine Learning and Knowledge Extraction, 8(4), Article 91, 2026. DOI: 10.3390/make8040091.

[12] Lee, S., and Choi, M. TechDocRAG: Relation-Preserving Retrieval-Augmented Generation (RAG) for Technical Documents. AI, 7(5), Article 161, 2026. DOI: 10.3390/ai7050161.

[13] Anand, N., et al. One Size Does Not Fit All! Dynamic Retriever and Generator Selection for RAG. arXiv:2609.17709v1, 2026. Research preprint, not a verified peer-reviewed venue.

Bibliographic records are reused from thesis/references.bib and the project's existing verification log. Verification depth and unresolved numerical reproduction issues are documented in research/bibliography_verification.md; this document does not constitute a new systematic literature search or an independent replication.

# Experimental Sources and Evidence Status

[E1] docs/depth/ORACLE_DEPTH_PROTOCOL_FULL.md; artifacts/stage4_6/plans/registration.json; artifacts/stage4_6/plans/compatibility_amendment.json. Frozen action contract, registered feasibility gate, and approved continuation rules.

[E2] artifacts/stage4_6/train/fixed_quality.csv; policy_summary.csv; quality_constraints.csv; query_diagnostics.csv; artifacts/stage4_6/decision_gate.json. Saved reconstructed quality, hindsight allocations, pair budgets, and gate outcomes.

[E3] artifacts/stage4_6/benchmark_original/raw_timing_resources.csv; comparisons.csv; compatibility.json; artifacts/stage4_6/hardware_manifest.json. Measured fixed-depth timings and compatibility. Dataset A Train300, three repeats, batch1.

[E4] artifacts/stage4_1/metrics.json; docs/routing/STAGE4_3_2A.md; STAGE4_3_2B.md; STAGE4_3_3.md; artifacts/stage4_4b/development_gate.json. Historical development policies and the negative binary gate.

[E5] docs/data/DATA_CARD.md; artifacts/stage4_1/datasets/; artifacts/stage4_6/train/summary.json. Dataset A provenance, cohort membership, weak-label convention, and resampling groups.

[E6] artifacts/stage4_2b_freshstack/dataset_manifest.json; docs/routing/STAGE4_2B_FRESHSTACK.md; artifacts/stage4_6/freshstack/fixed_quality.csv. Exposed FreshStack pilot, binary judgment convention, and unresolved provenance risk.

[E7] docs/oracle_research_final/ORACLE_RESEARCH_FINAL_REPORT.md; REVISED_RESEARCH_HYPOTHESIS.md; ADAPTIVE_DEPTH_METHOD_PROPOSAL.md; REPORT_VERIFICATION.json. Prior synthesis and proposed future method. No new scientific experiment is performed during preparation of this English package.
