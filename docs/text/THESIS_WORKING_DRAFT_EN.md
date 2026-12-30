# Adaptive Depth Reranking for Technical Documentation RAG

## Consolidated English Working Draft

Introduction; Chapters 1-3; Conclusion; References; and Appendices.

30 December 2026. This is a research manuscript based on completed exploratory evidence and a theoretical proposal for a future controller. It is not a claim that the adaptive-depth method has been implemented, independently validated, or released for Production. Original H1 criteria, historical negative results, registered protocols, and HOLD restrictions remain unchanged. The deferred-material register identifies unavailable results and their prerequisites. No program listings or executable launch commands are supplied.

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

The depth analysis fixes the action pool, candidate contract, models, tie rules, relevance convention, and cohorts before scoring. Dataset A quality is based on minimal full-depth replay and pointwise reconstruction of smaller prefixes; FreshStack uses saved complete Top-50 outcomes after compatibility checks. Fixed-depth runtime is measured separately through real executions, rather than inferred from saved retrieval traces [E1].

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

The FreshStack blocker FS-TEXT-VERSION-PROVENANCE-001 remains open. The conflicting identifier does not occur in the evaluated Top-50 candidates and is not a positive-IDCG contributor in this experiment, but this does not establish full text-version consistency or remove possible indirect index effects. Dataset provenance is consequently part of the validity assessment, not an administrative detail.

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

The depth actions are K = {0, 5, 10, 20, 50}. For depth k, only the first min(k, N_candidates) candidates of the original RRF list are scored. The prefix is sorted by descending raw logit, with ascending chunk identifier resolving ties. The unprocessed suffix is appended in its original RRF order. The pipeline returns Top-10 and uses the first five entries as context. Logits and RRF scores are not mixed into one global score order [E1].

Depth 0 is the RRF ranking and makes no reranker call; it still pays for query encoding, both searches, fusion, and context assembly. Depth50 is full reranking within the capped candidate pool. Changing depth therefore changes the extent of candidate refinement, not the method used to obtain candidates.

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

The primary endpoint is macro-averaged nDCG@5. For ranked relevance grades r_j, DCG@K = sum_j [(2^r_j - 1)/log2(j + 1)], and nDCG@K = DCG@K/IDCG@K. IDCG is based on all known relevant items for the query, rather than only the returned subset. In the Source Anchor binary mode, the known positive has grade 1 and gain1; this mode must not be confused with independently verified graded judgments.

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

The completed fixed benchmark uses 300 matched training queries, three repetitions per depth, resident models/indexes, no query-result or embedding cache, batch size 1, CUDA FP16, and four CPU/BLAS threads on an RTX 3060 Laptop. Separate warmup and randomized execution order reduce avoidable measurement bias. All 300 queries satisfy the benchmark's compatibility checks [E3]. This is a documented warm-query regime, not a universal deployment result.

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

Table 2. Dataset A / matched Train300 (N=300; 3 repetitions per depth). Comparator: Fixed50, batch size 1. Source: artifacts/stage4_6/benchmark_original/latency_summary.csv, verified against raw timings.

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

Only 45 of 3061 queries require depth 50 to achieve their observed Fixed50 quality in the specified pool and labels. This statement does not guarantee that the remaining queries need no full reranking in a real system. Unknown relevant passages, ties, and surrogate labels limit that interpretation.

The preregistered exploratory gate requires observed retention at least 99%, pair saving at least 30%, measured fixed mean latency reduction at least 20%, and at least 10 additional percentage points of Oracle pair reserve beyond the economical fixed comparator. All four criteria pass. The resulting GO justifies a separate controller study; it does not confirm H2 or authorize the next stage [E1,E2].

### 1.3.5. Statistical Protocol and Threats to Validity

Source-component dependence requires paired grouped inference rather than treating every query as unrelated. Dataset A uses 2000 source-component bootstrap replicates with seed 42; FreshStack uses query bootstrap because certified source groups are unavailable. All timing repetitions remain with their query. Registered quality and runtime families use Holm adjustments; pointwise confidence intervals are not simultaneous confidence bands.

Validation745 and FreshStack203 have already been exposed in development. Neither provides an independent final confirmation of a newly selected controller. Fixed20 was selected on Train using the predefined observed-retention rule and then retained for replication. On FreshStack, Fixed0 has nDCG@5 = 0.227914, exceeding Fixed50 = 0.147045. Thus, a comparison only against Full50 would overstate the case for adaptation on that corpus. Different labels, query formats, and corpora prevent a causal attribution of the difference to any one dataset property [E6].

Internal validity is limited by reconstruction assumptions, the lack of a complete historical Top-50 archive for Dataset A, approved journaled endpoint-compatible deviations, and FP16/batch sensitivity. Construct validity is limited by weak anchors, unknown judgments, incomplete pooling, and the distinction between retrieval and answer quality. External validity is limited by two documentation settings and one principal hardware regime. Statistical conclusion validity is limited by repeated development use, dependent queries, and hindsight selection in the Oracle.

Future mitigation requires complete candidate/score provenance, independently judged evidence, a frozen controller and protocol before holdout access, a predeclared power calculation, and real online timing that includes controller overhead. No new Test, Audit, or Calibration evaluation is performed for this document.

### 1.3.6. Formal Problem Statement and Chapter Conclusions

The proposed method selects a depth k in {0,5,10,20,50} after a common candidate-generation process. A static policy uses query and initial retrieval features. A progressive policy can additionally use already computed prefix scores, while charging their acquisition cost and avoiding repeated scoring of the same pair.

The target is lower expected query-to-context latency under a predeclared quality requirement and tail-safety bound relative to Fixed20. The controller must outperform this economical comparator, not merely the more expensive Full50. A future confirmatory decision must require both a positive one-sided quality-preservation contrast and a sufficiently favorable measured latency contrast. Margins, sample size, multiplicity, failure handling, and independent data access remain subject to approval.

The analysis supports three conclusions. First, no single retrieval mechanism or routing design can be assumed universally best for technical documentation. Second, fixed-depth optimization has a measured benefit in the completed experiment and must be treated as a strong baseline. Third, Oracle analysis identifies additional potential but does not close the gap between retrospective knowledge and an implementable controller. The next scientific task is to determine whether that potential survives the cost of probes and can be learned and independently verified. It is not executed here.


# Chapter 2. Development of a Method for Adaptive Context Retrieval Strategy Selection

## 2.1. Formal Problem Statement: Strategy Pool, Query Features, Selection Function, and Computational Budget

### 2.1.1. Retrieval as a Controlled Decision Problem

Let D be a versioned collection of documents and C = {c_1, ..., c_M} the corresponding collection of retrievable chunks, using the general retrieval distinction between collection representation and ranking [20]. A chunk is represented by its identifier, text, provenance, and available structural metadata. Let q be a user query and P(q) the unknown deployment distribution of queries. A retrieval action a produces an ordered list R(q,a) and a context-construction procedure selects the first K_context evidence candidates according to a fixed contract.

The controller's purpose is to choose an action from information that is available before that action is executed. This is a decision problem under uncertainty: the relevance of the returned evidence is not known at inference time. Quality values computed from judgments can supervise or evaluate development experiments, but they are not legal runtime features. Otherwise, a selector would be reproducing an Oracle's privileged information rather than predicting a useful action.

Denote the retrieval-quality outcome by Q(q,a;J), where J is the declared set of relevance judgments. Dependence on J is explicit because an incomplete pool and an exhaustive corpus judgment define different measurement constructs. Let L(q,a,omega) be latency under runtime conditions omega, including device state and scheduling. Let C_pair(q,a) be the number of cross-encoder query-document pairs actually evaluated. These quantities should not be collapsed into a single unqualified notion of efficiency.

The finite decision formulation serves two purposes. It makes the comparison reproducible by fixing the candidate actions, and it makes the cost of each decision observable. It also limits the conclusion: a method may be best within the registered pool while being inferior to an untested retriever or a different evidence representation. Such alternatives require their own experiments rather than an implicit extension of the present action space.

### 2.1.2. Historical Strategy Pool and the Refined Depth Pool

The original strategy-selection problem used S = {BM25, Dense, Hybrid RRF, Hybrid Rerank}. These actions differ in the retrieval work they perform. A query-only selector decides which whole pipeline to run; a retrieval-aware selector may already have incurred some common work before choosing its final output. Therefore, the observed endpoint label alone is insufficient to identify the policy's true runtime cost.

The refined problem fixes candidate generation and controls a stage within Hybrid Rerank. BM25 and Dense each retrieve up to 50 candidates. Their rankings are combined by RRF with constant 60 and a final candidate cap 50. The permitted depths are A_depth = {0, 5, 10, 20, 50}. This is a separate, explicitly defined action space. The thesis does not silently evaluate a Cartesian product of every original strategy and every depth, nor introduce new retrievers under the name of depth adaptation.

For depth k, the first min(k,N_q) entries of the original ordered RRF candidate list are scored by the pinned pointwise cross-encoder. This prefix is sorted by descending raw logit, with ascending chunk identifier resolving equal scores. The untouched suffix follows in its original RRF order. The endpoint returns Top-10 and uses the first five entries as context. At depth 0, no reranker is called, but query encoding, both searches, fusion, and context assembly are still required.

This contract is important at intermediate depths. It does not merge RRF scores and cross-encoder logits onto an assumed common scale. It also does not replace the original first-stage candidates. Consequently, reducing depth is a change in the amount of refinement, with a specific prefix-priority rule, rather than a new candidate-retrieval algorithm.

The historical and refined pools are related but are not interchangeable. The four-strategy pool includes BM25 and Dense endpoints absent from the depth-only pool. The depth pool includes partially reranked outputs absent from the original four endpoints. Their Oracle values therefore need not be ordered, and an all-zero count must always name its action pool.

### 2.1.3. Information Available at the Time of a Decision

Let x_q = phi_query(q) denote query-only features. These can include token and character counts, identifier patterns, punctuation and digit ratios, language indicators, a fixed text representation, and a frozen query embedding where permitted. Features should describe the observed query without exposing a source anchor, reference answer, or target document identifier.

Let z_q = phi_retrieval(q,R_initial) denote features available after candidate retrieval. Possible examples are overlap between sparse and dense lists, rank disagreement, concentration of scores within one backend, and descriptive statistics of the fused list. Raw sparse and dense scores have different meanings; their concatenation does not establish comparability. Any normalization must be fitted on development training data only and remain fixed during evaluation.

For a progressive policy, let e_q,k denote cross-encoder information already obtained at depth k. Candidate features include the top-score margin, spread of observed scores, rank changes among the scored candidates, and stability of the current context across completed steps. Values from unscored candidates are unavailable. A feature that requires the score of candidate 50 cannot be used to claim a free early decision at depth 5.

The complete observable history is h_q,t = (q, initial rankings, completed scoring steps, observed scores, elapsed work, previous decisions). A practical state representation may summarize this history, but the thesis does not assume that a short feature vector is automatically sufficient or Markovian. That assumption would require justification in a future implementation study.

For a lexical query representation, a possible TF-IDF coordinate is v_j(q) = tf_j(q) [log((N_train + 1)/(df_j + 1)) + 1]. Vocabulary and document frequencies must be estimated on the current training fold only. A technical-count feature can be normalized by max(1, query length) to avoid an undefined ratio on an empty input. Such definitions are illustrative candidate features, not a change to the frozen historical feature bank. Sparse features, dense embeddings, and scalar technical features require explicit ordering and normalization so that a saved predictor receives the same representation online.

A useful design principle is an information-availability graph. Each feature has an acquisition stage, a cost, a versioned definition, and a list of forbidden dependencies. This graph makes feature leakage and unpaid probes visible before any classifier is trained. It is also a more precise description than calling a policy lightweight solely because its final predictor is small.

![Figure 2.1. Information becomes available only after its cost is paid](continuation_assets/feature_availability.png)

Figure 2.1. Feature availability and forbidden dependencies. Conceptual/proposed; no implemented controller or new experiment is implied.

### 2.1.4. Selection Functions and Quality-Cost Objectives

A static depth selector is pi_theta(x_q,z_q) in A_depth. It makes one decision after the common candidate stage and before cross-encoder scoring. A query-only whole-strategy selector is instead r_theta(x_q) in S. The notation distinguishes two different decisions with different cost boundaries.

A primary constrained formulation is:

Minimize E[L(q,pi_theta(h_q),omega)] subject to E[Q(q,pi_theta(h_q);J)] >= rho E[Q(q,f;J)].

Here f is a fixed comparator selected under a predeclared rule, and rho is an approved quality-retention requirement. A tail-latency condition and an individual-loss safety requirement may be added, but they require their own definitions and statistical tests. The present proposal uses Fixed20 as the primary future comparator because it already provides a strong economical baseline. Fixed50 remains a historical secondary comparator.

An alternative formulation maximizes expected quality subject to an expected pair budget E[C_pair] <= B. These two formulations ask related but distinct questions. An average budget permits different allocations across queries, while a per-query cap limits every individual request. Satisfying one constraint does not imply satisfying the other. Similarly, a mean-quality constraint permits individual losses compensated by gains on other queries.

A scalar utility U(q,a) = Q(q,a) - lambda C(q,a) can help express a trade-off during development. The multiplier lambda converts an agreed unit of cost into quality utility; it is not a universal constant. A scalarized optimum may violate a separate quality or tail-safety constraint. Therefore, a utility objective may guide selection, but an independent success criterion should still evaluate the explicitly agreed constraints.

There is also a fairness-of-comparison issue. A controller compared only with Full50 can appear useful by reproducing a fixed low depth. To isolate the incremental value of adaptation, it must be compared with the strong fixed depth selected before independent evaluation, as well as suitable label-blind random mixtures and simple heuristics. The original data-dependent selection of that comparator must be disclosed.

### 2.1.5. Cost Decomposition, Budgets, and Feasibility

For the proposed policy, the full query-to-context latency can be decomposed conceptually into query processing, candidate retrieval, feature acquisition, decision making, scoring, and context assembly. These are accounting terms rather than an assertion that independently measured component means sum exactly under every execution regime. Overlap, synchronization, tokenization, and scheduling can alter the observed total.

In a progressive route 5 -> 10 -> 20 -> 50, successful score reuse evaluates 5 + 5 + 10 + 30 = 50 unique pairs. The sum 5 + 10 + 20 + 50 would describe repeated prefix scoring and a different algorithm. Even with perfect score reuse, several launches and decisions may cost more than one batch. Thus, equal unique pair counts do not guarantee equal latency.

A per-query budget B_q can be expressed in pairs, time, or both. Time feasibility requires a runtime estimate or a measured deadline policy and is not certified by pair accounting alone. If no action can satisfy both the cost and quality requirement, the state is infeasible under the declared policy; the system should not silently claim success. A fallback to Fixed50 may exceed a tight budget, while a fallback to Fixed20 may still lose quality on an individual query. These trade-offs need an explicit policy rather than an informal promise of safety.

Probe acquisition is particularly important. If five candidates are obligatorily scored before the first decision, no subsequent route can have zero scoring cost. The already completed Oracle analysis does not include this mandatory-information floor in its unconstrained hindsight choices. A separate Probe-Aware Oracle is therefore a prerequisite for claiming that enough residual reserve remains for a progressive controller. That calculation is not performed in this manuscript.

### 2.1.6. Mean Preservation, Individual Safety, and the Learnability Gap

The Depth Quality Oracle maximizes the observed quality separately for each query. A per-query preservation Oracle chooses the smallest action whose observed quality is at least that of Fixed50. A mean-preserving Oracle instead solves a joint allocation problem across the cohort. The labels from the last problem can change when other queries, the budget, or the target change. They should not automatically be treated as a stable per-query classification target.

The difference matters for technical requests. A small average quality loss may hide a severe loss for a configuration or troubleshooting query. A future study could report the fraction of queries whose loss exceeds a predeclared tolerance, subgroup degradation, and the severity distribution. Such summaries can complement mean quality but do not establish semantic safety when the judgments themselves are weak.

Let O be the retrospective Oracle quality and Q_pi the quality of an implementable policy. The difference O - Q_pi combines prediction error and restrictions on what can be known or afforded at inference time. An Oracle that chooses from free future outcomes has an information advantage. The thesis therefore treats Oracle headroom as a motivation for research, not a forecast of the trained controller's result.

## 2.2. Technical Documentation Corpus and Query Dataset Annotation

### 2.2.1. Corpus Identity and Reproducible Evidence Units

A technical-document corpus should be identified by immutable source revision, licensing information, document identifiers, chunk identifiers, text hashes, and the preprocessing procedure. An answer must be traceable to the version of the evidence actually retrieved. A live website is not a reproducible substitute for a pinned document snapshot.

The existing Dataset A release contains 7908 chunks from 952 represented source pages. The project preserves the released segmentation to retain the mapping to the supplied Source Anchor identifiers. The earlier proposal to use a new structure-aware 512-token chunking configuration was not the executed experiment. Its theoretical merits do not justify rewriting the source material after evaluation.

Each chunk should conceptually carry its parent document, heading path where available, content hash, and version information. When original page offsets or parsing provenance are missing, the data card should state that absence. Reconstructing a text collection from released chunks does not recover the original publisher's exact document boundaries or a lost source revision.

The distinction between document, chunk, and evidence unit determines the judgment design. A document-level positive cannot simply be copied to every chunk of that document. Similarly, an exact source-passage anchor may identify one support fragment without enumerating all valid alternatives. These limits directly affect what Recall and nDCG can mean.

### 2.2.2. Dataset A Cohorts and Group Separation

The working Train cohort contains 3061 queries in 505 source components. It follows the approved removal of reserved-group and duplicate-linked training queries from the cleaned development data. The Validation cohort contains 745 queries and has already been used for fixed selection and multiple development analyses. It must not be renamed an independent final Test for a new controller.

Source components approximate dependence caused by related pages and identified duplicates. They are stronger than splitting individual query rows at random, but they do not prove that every semantic paraphrase, shared fact, or version relationship has been identified. For future nested development, all linked queries must remain in the same outer or inner group, and all fitted transformations must use only the corresponding training partition.

Corpus access and judgment access are separate permissions. A shared frozen document index can support allowed development retrieval without authorizing the use of reserved query labels or answers. This manuscript neither opens reserved Test/Audit/Calibration records nor proposes selecting a method from those outcomes.

The historical graded-annotation studies are reported only through their already published aggregate conclusions where relevant. They do not supply a newly approved production qrel set for the present controller. Automatic Production remains on HOLD, and this continuation creates no new human or model judgments.

### 2.2.3. Source Anchor Labels and Unknown Relevance

Under the existing binary pilot convention, each Dataset A query has one known Source Anchor positive with grade 1. Other query-chunk pairs are generally unjudged. During the pilot metric calculation, their numerical gain is zero; in storage and interpretation, they remain unknown rather than verified negative.

This convention measures recovery of a supplied anchor. It can undervalue an alternative passage that supports the same answer, and it may exaggerate the apparent benefit of an action that ranks the exact anchor highly. A controller trained on such outcomes learns a surrogate of evidence usefulness. Its performance should therefore be described as anchor-based retrieval quality until an independent relevance study supports a broader claim.

All-zero retrieved outcomes remain in the common eligible evaluation universe when the query has a known positive IDCG. They are not relabeled as unanswerable, easy, or safe to skip. The all-zero count also changes with the action pool: the historical four-strategy, binary-depth, and five-depth pools have different opportunities to retrieve the known anchor.

Missing outputs require different treatment from zero quality. A failed retrieval cell, an invalid judgment, and an unjudged pair are three distinct states. A complete-case analysis may be necessary in a particular protocol, but its membership and selection mechanism must be disclosed. Silent replacement of missing values with zero would confound scientific outcomes with execution or annotation failure.

### 2.2.4. Proposed Evidence-Based Annotation Methodology

For a future independently judged dataset, a relevance item should include query text, candidate evidence, document version, a defined grade, an exact evidence span where appropriate, and annotation provenance. A possible four-level rubric distinguishes no support, marginal contextual relevance, partial answer support, and sufficient direct support. The exact wording and positive threshold require approval before use; they are not a change to the completed binary experiment.

The pool should combine candidate evidence from the approved strategies while recording the depth and selection mechanism. Pooling increases coverage of competing outputs, but it does not prove that all relevant evidence in the corpus has been found. For questions requiring several complementary passages, the rubric should distinguish independent valid alternatives from jointly necessary evidence units.

A proposed human workflow separates independent first-pass judgments from adjudication. Annotators should not see the model's preferred depth or prior model rationale during independent labeling. Disagreement rates, grade confusion, evidence-span defects, and unresolved cases should be reported. Adjudication must preserve original judgments and record reasons rather than overwrite history without provenance.

Agreement is a property of the annotation process, not proof of truth. A single reviewer is not expert consensus; a model judge is not an independent expert merely because its outputs satisfy a schema. A method could show high inter-annotator agreement on an incomplete or biased pool. Construct validity therefore depends on the evidence task and coverage as well as on numerical agreement.

The exact number of new queries, annotators, and annotation hours is DEFERRED. Reason: an independently approved sampling frame, rubric, reviewer resources, and quality requirements are unavailable for this new stage. No new annotation budget or bulk LLM judging is assumed.

![Figure 2.2. Versioned corpus and judgment status remain separate](continuation_assets/data_provenance.png)

Figure 2.2. Corpus identity, allowed membership, and relevance status. Conceptual/proposed; no implemented controller or new experiment is implied.

### 2.2.5. FreshStack as an Exposed Transfer Pilot

FreshStack LangChain contributes 203 development-pilot queries and 49505 unique corpus identifiers after reproducing the official last-row-wins loader behavior over 49514 raw rows. Its published native judgments are mapped using the already documented binary convention. It differs from Dataset A in corpus, query format, and relevance construction.

The published LangChain test has deliberately been exposed as an external development pilot. That decision prevents it from serving as an independent final test of a newly selected policy. Other reserved domains are not automatically available merely because their dataset collection is public.

The text-version provenance blocker FS-TEXT-VERSION-PROVENANCE-001 remains open. The conflicting identifier is absent from the evaluated candidate Top-50 and does not contribute a positive IDCG term in the completed binary depth study, but this does not prove that corpus versions are universally consistent. The thesis retains the risk rather than repairing text or labels after observing results.

Transfer evaluation should compare a frozen policy with strong within-corpus fixed controls. On this pilot, depth 0 is a stronger observed fixed comparator than depth 50. Thus, a large improvement relative to Full50 would not by itself establish the value of adaptation. Differences between datasets are descriptive unless a design isolates the factor responsible for them.

## 2.3. Adaptive Selection Algorithm: Query Classification and Decision Rule

### 2.3.1. Query Categories as Descriptive Variables

A descriptive taxonomy can distinguish exact-identifier, conceptual, procedural/configuration, troubleshooting, and comparison/multi-section queries. These categories organize feature design and subgroup reporting. They do not establish which retrieval strategy or depth is optimal for every member of a category.

A category may be predicted from the query or assigned during a separate annotation process. These are different sources of information. An inference-time category predictor has its own error and cost. A manually assigned evidence type derived from the known answer is not available before retrieval and must not be passed to the controller as if it were a runtime observation.

Categories can be multilabel: one request may contain an identifier while asking for a multi-step procedure. Forcing it into one exclusive class can discard useful distinctions. A proposed controller can therefore use continuous features or several category probabilities, while the reporting taxonomy remains interpretable. The eventual feature design should be limited and registered rather than expanded until a desired outcome appears.

Illustrative categories in Appendix B are author-written examples, not sampled reserved test records and not new relevance judgments. They demonstrate the intended analysis vocabulary without supplying unearned empirical evidence.

### 2.3.2. Direct Classification of an Oracle Action

Pointwise query-passage scoring is an established reranking design [14]; the present action policy operates over its candidate prefix rather than introducing a new relevance model. A simple candidate learns p_theta(k|h) over the five depth actions. Supervised labels might be the smallest depth among the observed quality-maximizing actions, or the smallest depth preserving the query's observed Fixed50 quality. The target definition must be fixed in advance because these labels solve different problems.

One candidate mathematical specification is p_theta(k|h) = exp(w_k^T phi(h) + b_k) / sum_j exp(w_j^T phi(h) + b_j). With a target distribution t_i,k, a regularized training objective is J(theta) = -sum_i sum_k t_i,k log p_theta(k|h_i) + lambda ||W||^2. A one-hot target selects a registered representative; a tie-aware distribution can assign weight across the admissible optimal actions. This equation specifies a possible supervised model, not an executed fit. A taxonomy label such as troubleshooting should not be confused with the target action label k.

Ordinary cross-entropy can train a depth classifier, but its objective treats label errors according to their class probabilities rather than their retrieval consequences. Predicting a different action within an optimal tie set may incur a label error without reducing quality. Predicting a costly action may preserve quality while missing the efficiency objective. Predicting an inexpensive wrong action can create a large quality loss. These cases should not be conflated.

A tie-aware target can distribute supervision over the full optimal set, while a cost-aware tie-break chooses a reproducible representative for reporting. This does not make the chosen action the single semantic truth. Macro class accuracy and confusion matrices are secondary diagnostic endpoints; final assessment must use the retrieval outcomes and measured costs of the chosen routes.

The globally mean-constrained Oracle creates an additional complication: its allocation for one query depends on the remaining cohort and budget. A classifier trained on these allocations could learn artifacts of that particular joint solution. A more defensible use is to treat the solution as a cost frontier and separately define a query-level predictive target or constrained development rule.

### 2.3.3. Expected-Quality Regression and Relative Utility

A second candidate predicts a quality vector Q_hat(h) = (Q_hat_0, Q_hat_5, Q_hat_10, Q_hat_20, Q_hat_50). A basic action rule chooses the best predicted quality. A cost-aware version selects the lowest-cost action satisfying a predicted quality requirement, or maximizes predicted utility after charging feature and scoring costs.

A linear multi-output candidate would minimize sum_i sum_k (Q_i,k - w_k^T phi(h_i) - b_k)^2 + alpha ||W||^2. The regularization constant, feature bank, and selection rule would have to belong to the approved model budget. The availability of a simple mathematical objective does not establish that its outputs will support a good routing decision. In particular, squared-error improvement averaged across all actions can coexist with poor ordering of the two actions that matter for a query.

The quality-prediction scale matters. A regressor can extrapolate outside the valid interval of nDCG. Clipping predictions to [0,1] changes ties and may alter the argmax. Historical feature-shift diagnostics show why such numerical behavior is important. Clipping should therefore be part of the frozen method, not an informal repair applied after observing transfer outcomes.

Relative predictions may be more directly aligned with the decision. For comparator f, define Delta_hat_k(h) as the predicted difference Q_k - Q_f. A controller can then consider a cheaper action only when the predicted quality difference meets a registered criterion. This does not automatically solve calibration or shift, and it does not establish individual safety from an average prediction.

Theoretical conditional-utility reasoning gives a more general rule. If L(k,s) is the loss of choosing action k when state s describes the relevant outcome structure, the Bayes action minimizes sum_s p(s|h)L(k,s). This is a decision-theoretic expression, not a newly implemented model. It makes explicit that costs and harm severity belong in the rule rather than being inferred from raw classification confidence.

### 2.3.4. Benefit-Risk Modeling and a Conservative Decision

An alternative separates the likelihood of improvement, the magnitude of improvement, and the likelihood and magnitude of harm relative to a comparator. Its expected utility can combine these components with the incremental runtime cost. A high probability of a tiny gain may be less useful than a modest probability of a large gain, while rare severe losses can dominate technical safety considerations.

The corresponding decision should be conservative about unobserved evidence. If a candidate action is outside the training support, features are invalid, or the predictor is uncertain under its approved criterion, a fallback can be used. The fallback's role is to provide a defined operational behavior, not to promise semantically correct evidence or satisfy every quality-cost constraint.

Confidence calibration is relevant because raw class probability or a cross-encoder logit margin is not automatically a reliable probability of a correct decision. Guo et al. analyze confidence calibration and post-processing approaches [17]. This observation motivates future assessment; no temperature scaling or other calibration fit is performed here. The probability-calibration task is also distinct from the protected Calibration annotation split in this project.

Selective prediction offers a related risk-coverage perspective [18]. It motivates reporting how frequently a controller defers and what happens on both the accepted and fallback subsets. A fallback can reduce apparent exposure to uncertain cases while leaving total utility unchanged or worse. Historical OOD abstention results therefore cannot be assumed to provide a safety guarantee for the proposed depth method.

### 2.3.5. Static Adaptive Depth: Proposed Decision Flow

A static policy receives the query, obtains the common candidate rankings, and computes only approved pre-reranking features. It validates feature availability and budget feasibility, applies a frozen predictor and decision rule, evaluates the selected prefix, and constructs the context under the fixed ranking contract. Every stage produces traceable identifiers and cost observations in the future prototype design.

Depth 0 can be selected before any cross-encoder probe. This is the static policy's principal potential advantage over an obligatory progressive probe. Its disadvantage is the absence of cross-encoder evidence when the initial decision is made. The trade-off is empirical, not resolved by the theoretical flow alone.

An invalid feature state should be handled by the documented fallback or an explicit failure status. A computational deadline should not silently erase the query from evaluation. If a failure triggers an alternate action, both the attempted work and final output belong to the cost trace.

![Figure 2.3. Proposed static depth policy](continuation_assets/static_policy.png)

Figure 2.3. Single decision before cross-encoder scoring. Conceptual/proposed; no implemented controller or new experiment is implied.

### 2.3.6. Progressive Adaptive Depth as a Finite Stopping Problem

A progressive policy begins at an approved initial depth, for example 5 or 10. After each completed step, it considers STOP or EXPAND to the next registered depth. Scores already observed are reused; the unscored suffix remains unavailable to the predictor. The depth 50 endpoint terminates the process because there is no further permitted expansion.

A theoretical stopping formulation compares the utility of returning the present ranking with the expected utility of acquiring the next increment. Let V_stop(h) denote the expected final utility under the current information, and let V_expand(h) denote the expected utility after paying an incremental cost and observing the next scores. Expansion is worthwhile only when the latter exceeds the former under the approved criterion. Expectations concern unknown future observations; the controller cannot insert their realized labels at runtime.

For a scalar quality-cost utility, a conceptual recursion is V(h) = max{E[Q_current|h], -lambda c_next(h) + E[V(h_next)|h]}, with expansion permitted only when the next depth exists and the registered budget remains feasible. Here c_next is the additional cost still to be paid, not a repeated charge for old scores. Previously paid work is common to the STOP/EXPAND comparison but remains part of the final total latency and budget accounting. The recursion is a theoretical description of the decision, not a computed optimal policy or an assumption that all conditional expectations are known.

This is a conceptual value-of-information argument, not an implemented reinforcement-learning method. ACT, DeeBERT, and FastBERT demonstrate broader ideas of adaptive computation and early stopping [15,16,24]. They adapt computation within neural processing, whereas the proposed thesis method fixes the cross-encoder and controls the number of candidate pairs. Their reported speedups are not predictions for this system.

A finite depth grid gives a simple termination argument: each expansion strictly increases the index of the permitted depth, and the largest index is finite. It does not imply quality is monotone. A later candidate can change the top context adversely under the observed labels; rank stability at one step does not guarantee that the next step cannot improve it.

The stopping thresholds, uncertainty estimator, and minimum worthwhile improvement are DEFERRED. Reason: the required paid-probe reserve and future predictor behavior have not been evaluated, and choosing thresholds from the completed Oracle outcomes would not constitute independent evidence. The flowchart specifies the information and accounting contract without inventing parameter values.

![Figure 2.4. Proposed progressive depth policy with score reuse](continuation_assets/progressive_policy.png)

Figure 2.4. Finite stopping flow; mandatory probe and actual increments. Conceptual/proposed; no implemented controller or new experiment is implied.

### 2.3.7. Development, Freezing, and Generalization

Any future candidate should be developed under grouped nested validation. The outer loop evaluates the whole selection procedure; the inner loop selects model settings and decision thresholds. Vocabulary, scaling, missing-value handling, feature selection, and confidence fitting must be derived exclusively from the corresponding training fold. Nested evaluation addresses the optimism that arises when the same assessment is used both to choose and evaluate a model [19].

The model budget must be small, explicit, and registered before fitting. Increasing the search space after viewing poor outer results turns the outer folds into another development target. The present manuscript therefore lists candidate families as ideas rather than approving a new fit budget or a new hyperparameter search.

After development, a selected procedure may be fitted on its approved training data and frozen. Independent evaluation then assesses that fixed object under a separately approved dataset and runtime protocol. Validation745 and FreshStack203 have already been exposed and cannot acquire a new independent status through renaming or resampling.

## 2.4. Conceptual Software Architecture and Experimental Testbed

### 2.4.1. Architectural Responsibilities

This section provides a design specification in place of implementation code. Existing repository components support the historical experiments, but the proposed adaptive-depth controller is not represented as an already completed deployable subsystem.

The conceptual architecture separates six responsibilities: a versioned corpus/index bundle; a query and feature interface; the common sparse/dense candidate stage; a controller with a frozen policy definition; a pointwise scoring service with per-query score reuse; and a context assembler enforcing the prefix/suffix contract. An evidence ledger records the configuration identity, requested and completed actions, costs, and provenance.

A scientific evaluator belongs outside the inference decision boundary. It can read approved judgments after outputs are saved, but it must not pass those labels back to the controller during evaluation. Similarly, a dataset registry can manage allowed membership without supplying target source identifiers as predictive features.

This separation permits architectural inspection without assuming microservices, remote APIs, or a particular framework. A local modular prototype can implement the same boundaries. The selection of a software library is an engineering choice and is not presented as scientific novelty.

![Figure 2.5. Conceptual architecture: inference and evaluation boundaries](continuation_assets/system_architecture.png)

Figure 2.5. Abstract components, with a one-way scientific evaluation boundary. Conceptual/proposed; no implemented controller or new experiment is implied.

### 2.4.2. Data Contracts and Traceability

A query record should identify the text version and allowed cohort. A candidate record should contain ordered unique identifiers, the original backend/rank information required for permitted features, and a reference to the immutable text. A scoring record should identify which unique pairs were evaluated, under which model/precision/batch configuration, and whether their scores are compatible with the reconstruction assumptions.

A decision record should state which information was available, the requested action, the observed valid feature state, the fallback reason if any, and the work already paid before the decision. It should not contain a hidden Oracle target at inference time. A final ranking record preserves the exact output order and context identifiers independently of later evaluation.

The cost ledger should distinguish unique pair count, scoring calls, tokenization work, wall-clock intervals, and execution failures. Summing requested depths is not an adequate estimate when scores are reused, candidates are shorter than the requested prefix, or a timeout interrupts an action. Counts should reflect actual completed work and preserve attempted work separately.

Content hashes and method hashes serve different purposes. A text hash establishes byte identity of evidence; a model/configuration hash identifies computational settings. Neither alone proves semantic relevance or independent evaluation. Provenance is a necessary reproducibility condition rather than a substitute for validity.

### 2.4.3. Testbed Conditions and Compatibility

The completed fixed-depth measurements used an RTX 3060 Laptop 6 GiB, an AMD Ryzen 7 5800H, CUDA FP16, request batch size 1, pair batch size 1, and four CPU/BLAS threads with resident models and indexes. Query-result and query-embedding caches were not used during the timed path. The new controller, when authorized, would require a separately defined online measurement on the intended deployment regime.

A comparison should preserve the frozen corpus, model revisions, candidate cap, max input length, rank contract, warmup/cache regime, and timing boundary. CUDA synchronization and per-query timing methodology need to be recorded. CPU process time, GPU snapshots, peak allocated memory, and end-to-end wall time describe different resources and should not be relabeled as each other.

Numerical compatibility requires direct evidence. Different batches and precision modes can produce score or order differences, especially near ties. The historical depth study retained batch size 1 because larger batches were not eligible under its strict compatibility criterion and were slower in that control. This local result does not imply that batch size 1 is universally optimal on other hardware or query lengths.

The full historical Top-50 archive for Dataset A was not available; the completed study used an approved replay and a separately recorded compatibility amendment. A future prototype should archive complete candidate lists and raw pointwise scores before using reconstruction. The new design cannot retroactively recover missing historical information.

### 2.4.4. Conceptual Checks in Place of Program Tests

Before implementation, the flow design can be checked against invariants: a query cannot use a future score as a current feature; each expansion increases depth; a repeated pair does not disappear from the cost ledger; a failed action does not become zero quality; and a judgment remains inaccessible to the inference decision boundary. These are reasoning checks, not a claim that new software tests have passed.

The proposed engineering checklist includes contract tests for ranking/ties, property checks for unique score reuse, budget feasibility, feature availability, group isolation, and provenance. When implementation is authorized, synthetic fixtures can validate these mechanics. Such fixtures would be technical evidence only and must never be treated as research judgments or semantic validation.

DEFERRED: implementation listings, a runnable controller interface, and a controller-specific launch manual. Reason: the user requested theoretical writing and flowcharts instead of code, and the new depth controller has not been implemented or authorized for execution. Appendix C and Appendix E record these omissions explicitly.

### 2.4.5. Chapter Summary

The proposed method is now specified as a constrained decision problem with a finite action pool, explicit feature availability, actual pair accounting, and a reproducible ranking contract. Query classification, utility prediction, fallback, and progressive stopping are distinguished as alternative design choices. The corpus and judgment conventions define the limits of the quality endpoint. The architecture identifies the boundaries a later prototype must respect without claiming that the prototype or its benefits already exist.

# Chapter 3. Experimental Study

## 3.1. Experimental Methodology, Baselines, Metrics, and Statistical Protocol

### 3.1.1. Evidence Status and Research Questions

COMPLETED EVIDENCE: the repository contains exploratory strategy-routing studies, the negative binary RUN/SKIP development result, and the completed Adaptive Depth Reranking Oracle experiment. PROPOSED METHOD: the static and progressive depth controllers described in Chapter 2 have not been trained or independently benchmarked. This chapter reports the former and specifies a method for evaluating the latter.

The main future research questions are whether the paid-probe reserve remains practically useful; whether available features predict a beneficial stopping depth; whether adaptation improves the quality-cost trade-off beyond Fixed20; and whether its overhead and tail latency remain acceptable. These questions are related but require separate evidence. A successful retrospective allocation does not answer them all.

The research design should distinguish two estimands. A development estimand assesses the performance of a complete model-selection procedure through outer out-of-fold predictions. An independent evaluation estimand assesses a single frozen policy on a separately approved population. Results from the first should not be presented as if the second had already been measured.

### 3.1.2. Proposed Experimental Sequence and Stop Conditions

The first proposed stage is a Probe-Aware Oracle with an obligatory depth 5 or depth 10 floor. Its purpose is to evaluate how much cost reserve remains after obtaining the cross-encoder information that a progressive policy would need. A positive result is not assumed. If the residual reserve is too small under a predeclared practical threshold, the simplest fixed policy may remain preferable.

The second stage would define feature groups and availability costs, then compare a small number of preregistered controller families. The third would conduct grouped nested development, retaining both a static and a progressive interpretation only if the fixed budget supports that comparison. The fourth would freeze an eligible policy and execute a real online benchmark. Independent quality and efficiency evaluation would follow only under a separately approved plan and dataset access decision.

Each transition needs a declared gate, including handling of incomplete data, invalid features, timeouts, missing judgments, and failure to meet a criterion. A failed gate must not trigger automatic threshold relaxation or another model search. The earlier failed RAAR development gate remains a scientific negative result rather than a template for selecting a new success definition after outcomes.

No numerical fit budget, new depth grid, new feature extraction, or probe scoring is approved by this chapter. These are research proposals. The stage labels in the existing plan provide traceability; they do not imply that a later stage has started.

![Figure 3.1. Proposed research gates; no automatic continuation](continuation_assets/evaluation_protocol.png)

Figure 3.1. Registration, feasibility, development, freeze, and independent decision. Conceptual/proposed; no implemented controller or new experiment is implied.

### 3.1.3. Baselines and Fair Cost Matching

The fixed grid 0/5/10/20/50 establishes the quality-cost curve. Fixed20 is the proposed primary comparator for a new controller because it passed the original exploratory observed-retention screen and already achieved substantial measured acceleration. Fixed50 is necessary for historical continuity and for defining the completed Oracle's quality targets, but it is not the only strong control.

A label-blind random-depth control should assign actions without access to relevance outcomes. If the purpose is to compare equally costly allocations, its expected or actual pair budget must be matched to the controller's budget, with rounding and short candidate lists documented. Seeds and mixture rules should be fixed in advance. Reporting the best random seed would invalidate its intended role.

Simple heuristics can test whether learned complexity is necessary. A possible rule could use an agreed retrieval-disagreement threshold to choose between two depths. Another could use a predeclared query-length rule. Neither threshold is specified here as if validated. If a heuristic requires dense retrieval or a scored prefix, that acquisition cost must be included exactly as for the learned policy.

The Oracle is an additional retrospective reference, not a deployable competitor on equal information. A label-informed policy should never be mixed with label-blind baselines in a table whose heading implies that all methods are online systems. Table captions and visual encodings must distinguish observed fixed executions, reconstructed quality, hindsight optimization, and proposed controllers.

### 3.1.4. Primary and Secondary Endpoints

Gain-based evaluation is grounded in the ranking literature [21], while the concrete judgment convention remains project-specific. The proposed primary quality endpoint is query-macro mean nDCG@5 under a frozen judgment convention. Secondary retrieval endpoints include Recall@1/3/5/10, MRR@5, Success@5, individual-loss distributions, and subgroup outcomes. They should be selected before evaluation, rather than promoted to primary after an unfavorable nDCG result.

The proposed primary efficiency endpoint is mean measured query-to-context latency including all feature, probe, routing, retrieval, scoring, and assembly work. p95 is a safety endpoint requiring its own approved bound. Pair counts, reranker calls, p50/p99, route frequencies, and score reuse are secondary resource and diagnostic endpoints. Throughput needs a separately defined load regime; it cannot be inferred as the inverse of single-query mean latency under all server conditions.

Energy, GPU utilization, RAM, and VRAM can be measured in a future testbed if appropriate instruments are available. They are not inferred by multiplying pair savings by a fixed resource constant. No end-to-end generated-answer quality is claimed without a separate common-generator evaluation and a suitable evidence-based assessment.

### 3.1.5. Proposed Joint Non-Inferiority and Superiority Tests

Let T_i = Q_i,adaptive - rho Q_i,fixed. For the proposed rho = 0.99, quality non-inferiority requires rejection of H0_Q: E[T] <= 0 in favor of H1_Q: E[T] > 0 using a predeclared one-sided procedure. An insignificant two-sided test of zero quality difference would not meet this requirement.

For a proposed minimum latency reduction gamma, define U_i = mean_repeat(L_i,adaptive) - (1 - gamma) mean_repeat(L_i,fixed). The efficiency requirement is H1_L: E[U] < 0 against H0_L: E[U] >= 0. A predeclared upper confidence bound must lie below zero. This contrast tests the practically meaningful reduction, not merely any positive speedup.

A joint success decision requires both conditions. This is an intersection-union structure: if both co-primary component nulls are tested at an approved level, the rule for their required conjunction has a different multiplicity logic from declaring success whenever any endpoint is significant. Searching among several policies, margins, comparators, or operating points still creates selection multiplicity and must be controlled separately.

Paired source-component bootstrap is a proposed approach for the new independent contrasts, not an automatically certified finite-sample guarantee. The number of groups, dependence structure, confidence level, one-sided construction, and failure treatment need to be registered. Existing hindsight bootstrap intervals remain conditional summaries of saved allocations and cannot serve as uncertainty intervals for a controller that has not been trained.

The proposed discussion targets are retention at least 99%, mean latency reduction at least 15%, and pair saving at least 20% against Fixed20. Against Fixed50, the corresponding proposals are 99%,20%, and 30%. The final margins and p95 safety bound require approval; they are not final confirmatory thresholds.

### 3.1.6. Dependence, Power, and Multiple Comparisons

Queries can share source documents, phrasing, or facts. Resampling or splitting individual rows as if they were unrelated can underestimate uncertainty and allow leakage. Source components provide an existing approximation for Dataset A, while additional paraphrase and version relationships may need review in any new independent sample.

The completed depth experiment used 2000 paired bootstrap iterations with seed 42 and registered quality and runtime families. The new evaluation would require its own approved configuration. Holm's stepwise correction provides a way to control familywise error across a declared comparison family [23], but it does not retroactively protect an unrestricted sequence of development searches.

Sample size should follow the paired variance of the primary contrasts, the number and size of independent groups, an approved effect/margin, and a target power. Three latency repetitions reduce measurement noise but do not triple the number of independent queries. No numerical required sample size is supplied here because the new policy's variance and the independent sampling frame are not available.

DEFERRED: a numerical power calculation and finalized independent evaluation sample. Reason: policy-specific paired variance, a frozen primary rule, agreed margins, and an approved independent population are missing. Supplying an arbitrary query count would create precision that the evidence does not support.

## 3.2. Adaptation Potential: Oracle Experiment and Fixed-Strategy Evaluation

### 3.2.1. Historical Strategy Quality and the Move to Depth Control

The early four-strategy Pilot Oracle found a binary Source Anchor Gap of 0.072995 on 200 pilot queries, with a 95% interval [0.048983,0.099089], after Best Fixed had been selected on a separate development cohort. That signal justified further exploratory analysis, but the incomplete surrogate labels did not constitute verified graded evidence.

Subsequent query-only development did not establish the original practical quality target. Primary Ridge on exposed Validation745 gave an improvement of 0.004274 over fixed rerank, with a 95% interval [−0.005051,0.015473]. Grouped robust, nonlinear, and probe studies did not reach the original +0.02 absolute nDCG@5 requirement. Their exact budgets and controls remain those of their own frozen protocols; this manuscript does not refit or retune them.

The separately registered binary RUN/SKIP controller obtained 19.6678% call saving against a 30% requirement and failed its development gate. Its primary quality difference was −0.005312, with a 95% interval [−0.009290,−0.001454]. This negative result motivates a more flexible depth question, but a later Oracle GO does not convert it into a successful adaptive system.

These historical outcomes concern different cohorts and action spaces. They should not be combined into one numerical average or used to estimate a causal effect of changing the research objective. Their common contribution is methodological: they show why strong fixed controls, explicit information costs, and limited development budgets are necessary.

### 3.2.2. Completed Fixed-Depth Quality Results

The principal depth cohort is Dataset A Train3061. The five fixed actions use the same common candidate process and the same binary Source Anchor convention. Quality for the smaller prefixes is reconstructed from saved pointwise outcomes after the registered compatibility checks. It is not a new quality run performed during writing.

| Dataset/cohort | N | Depth | Comparator | nDCG@5, 0-1 | Retention, % | Pair saving, % |
| --- | --- | --- | --- | --- | --- | --- |
| A / Train | 3061 | 0 | Fixed50 | 0.692418 | 88.7113 | 100 |
| A / Train | 3061 | 5 | Fixed50 | 0.734183 | 94.0621 | 90 |
| A / Train | 3061 | 10 | Fixed50 | 0.764003 | 97.8827 | 80 |
| A / Train | 3061 | 20 | Fixed50 | 0.776163 | 99.4405 | 60 |
| A / Train | 3061 | 50 | Fixed50 | 0.780530 | 100.0000 | 0 |

Source: artifacts/stage4_6/train/fixed_quality.csv. The retention and saving denominators are Fixed50 on the same 3061 queries. Mean quality is query-weighted; the confidence intervals below use source-component resampling.

Fixed20 was selected under the predefined Train rule: choose the smallest depth with observed retention at least 99%. Its difference against Fixed50 is −0.004367, with a 95% interval [−0.007770,−0.001147] and Holm-adjusted p=0.0083 in the original family. It improves 75 queries, harms 45, and leaves 2941 neutral by the observed primary metric. The small mean difference does not imply a small loss on every query.

The preserved retention interval is [0.9899996223,0.9985330700]. Its lower bound is slightly below 0.99; rounding it to 99.00% does not establish non-inferiority. Moreover, the fixed depth was selected using the same Train outcomes. The appropriate conclusion is that it passes the registered descriptive feasibility screen, while an independent NI claim remains unestablished.

The increase in mean quality shows diminishing returns, but 116 queries have nonmonotone adjacent-depth outcomes. The source pool and pointwise prefix rule do not guarantee that each additional candidate improves the final Top-5. At depth 5, Recall@5 is unchanged from depth 0 because only the order of the existing first five items changes, while nDCG and MRR may change. These properties help interpret the ranking contract.

### 3.2.3. Completed Oracle Outcomes and Their Meaning

For the same Train3061, the completed hindsight allocations produce the following results.

| Dataset/cohort | N | Oracle task | Comparator | nDCG@5, 0-1 | Mean depth | Total pairs |
| --- | --- | --- | --- | --- | --- | --- |
| A / Train | 3061 | Binary0/50 quality | Fixed50 | 0.828782 | 13.868017 | 42450 |
| A / Train | 3061 | Five-depth quality | Fixed50 | 0.838100 | 2.915714 | 8925 |
| A / Train | 3061 | Per-query preservation | Fixed50 | 0.831668 | 2.747468 | 8410 |
| A / Train | 3061 | Mean-quality preservation | Fixed50 | 0.780584 | 0.955570 | 2925 |
| A / Train | 3061 | Mean retention 99% | Fixed50 | 0.772746 | 0.849396 | 2600 |

Source: artifacts/stage4_6/train/policy_summary.csv and quality_constraints.csv. These are retrospective allocations and pair-count proxies, not executed online adaptive policies. The full Fixed50 budget is 153050 pairs.

The Depth Quality Oracle Gap is 0.057570, with a 95% interval [0.051765,0.063807]. Its minimum-depth tie-broken allocation uses 8925 pairs. Per-query preservation solves a different task: it needs 8410 pairs and preserves each query's observed Fixed50 quality without necessarily attaining its maximum possible depth quality.

The minimum preserving depths are 0 for 2212 queries,5 for 554,10 for 161,20 for 89, and 50 for 45. Thus, only 45 queries require depth 50 to achieve their observed Fixed50 metric under this pool and label convention. This is a label-conditional observation, not a guarantee of safe early stopping for the remaining real-world requests.

Mean preservation and individual preservation must remain separate. The zero-loss mean-quality allocation harms 359 queries while compensating with gains elsewhere. The 99% mean-quality allocation harms 420. Its high pair saving therefore cannot be presented as per-query safety, semantic equivalence, or a certified controller result.

### 3.2.4. Optimization Formulation and Numerical Evidence

The completed pair analysis is a multiple-choice knapsack problem: exactly one permitted depth is selected for each query, and actual pair costs are integer-valued. The dynamic program stores the best total quality at each exact cost and backpointers for allocation recovery. It considers every permissible action for the next query, so its recurrence exhausts the discrete alternatives within the fixed outcome matrix.

Budget-constrained optimization selects the best state within a pair budget; quality-constrained optimization selects the cheapest state meeting the required total quality. A full optimality statement is conditional on the registered discrete actions and saved float64 outcomes. The recorded status is OPTIMAL_EXACT_DP_FLOAT64, with zero reported combinatorial gap and stated numerical verification tolerances. It is not a theorem about unknown semantic relevance.

At the registered Train budget grid,10% of the Full50 budget is already sufficient for the maximum observed depth quality, using 8925 actual pairs. This should not be visualized as evidence that an unreported dense frontier or a new paid-probe optimization was executed. The existing terminal states support the registered optimization tasks, while any new information constraint defines a new task.

The separate latency Oracle uses per-query mean measured times as inputs to a numerical multiple-choice MILP. It is not the same integer-pair dynamic program, and its conditional hindsight latency is not an online adaptive measurement. Its solver statuses and bounds belong in a full experimental appendix, not in an unqualified speedup claim.

### 3.2.5. Replication, Comparators, and Feasibility Decision

On exposed Validation745, Fixed50 nDCG@5 is 0.831420 and Fixed20 is 0.823573, giving observed retention 99.0562%. The Depth Quality Oracle is 0.888679, and the 99% mean-quality Oracle pair saving is 98.3221%. The selected depth was not retuned on this replication, but the cohort is already development data rather than an independent holdout.

On FreshStack203, Fixed0/5/10/20/50 give 0.227914/0.221524/0.195926/0.175823/0.147045, and the depth Oracle is 0.323495. Fixed0 is a stronger observed comparator than Fixed50. A mean-quality cost Oracle targeting 99% of Full50 needs no reranker pairs there because fixed RRF already exceeds the target. That outcome does not establish a need for adaptation on this corpus.

The registered depth feasibility gate requires observed Train retention at least 99%, fixed pair saving at least 30%, measured fixed mean latency reduction at least 20%, and at least 10 additional percentage points of Oracle pair reserve beyond the economical fixed comparator. The observed values are 99.4405%,60%,58.6908%, and 38.3012 percentage points. The existing decision is GO for a separately scoped controller study.

This GO means that useful fixed optimization and additional theoretical reserve have been demonstrated within the exploratory design. It does not confirm H2, resolve the independent judgment HOLD, train a controller, or authorize a next stage. The distinction is retained in the conclusion.

## 3.3. Adaptive Method Evaluation, Ablation Experiments, and Error Analysis

### 3.3.1. Main Adaptive-Controller Results: Deferred

DEFERRED D01: a final quality/latency table for the proposed static or progressive depth controller is omitted. Reason: no such controller has been trained, frozen, and measured under an approved evaluation protocol. Historical whole-strategy routers and binary RUN/SKIP policies answer related but different questions and cannot supply missing results for the new method.

Completion would require a registered model budget, approved Train-only development, saved outer out-of-fold routes, a frozen final policy, and a compatible online benchmark. The table should eventually report quality and cost for identical queries, source-group uncertainty, individual losses, route frequencies, and controller overhead. No numerical placeholder, predicted gain, or synthetic success is inserted here.

### 3.3.2. Proposed Ablation Matrix

Ablations should examine whether each information source or decision mechanism contributes beyond a simpler counterpart. The following comparisons are ideas for an approved limited study, not executed experiments.

| Proposed comparison | Question answered | Required control | Current status and omission reason |
| --- | --- | --- | --- |
| Query-only vs query + initial retrieval | Does paid retrieval information improve decisions? | Same action pool, folds, budget accounting | DEFERRED D02: no new matched depth-controller predictions |
| Initial retrieval vs added scored-prefix features | Does cross-encoder evidence justify the probe cost? | Mandatory probe charged to both eligible variants | DEFERRED D02: paid-probe reserve and predictors unavailable |
| Static vs progressive | Does sequential information improve the total trade-off? | Same endpoints and honest cumulative costs | DEFERRED D02: neither new architecture has been measured |
| Decision rule with and without uncertainty fallback | Does fallback improve total utility and coverage? | Predeclared rule, unchanged main predictor | DEFERRED D02: no frozen uncertainty criterion |
| Cost-aware vs quality-only rule | Is adaptation useful under the approved budget? | Same predictions and a fixed development selection rule | DEFERRED D02: no new selected policy |
| Learned rule vs simple heuristic and random depth | Is learning better than inexpensive allocation? | Label-blind controls with matched cost | DEFERRED D02: no registered new control budget |

These comparisons cannot be isolated merely by deleting a feature from a model trained with that feature. Removing information can change fitting, the selected thresholds, and the distribution of actions. A rigorous ablation must specify whether it retrains an otherwise matched procedure or tests a frozen rule under a controlled intervention. The estimand should be chosen before outcomes.

A comparison that removes probe features but leaves their compute cost in one variant and not the other may answer an operational question, but not a pure representational one. Reporting both information value and total runtime effect would clarify the distinction. The study budget must prevent an unrestricted search across every combination of features and operating points.

### 3.3.3. Proposed Error Taxonomy

Errors should be classified by their effect on retrieval and work. Under-reranking occurs when a cheaper chosen action loses observed quality relative to the comparator. Over-reranking spends additional work without sufficient measured benefit. Harmful expansion worsens the observed context after more candidates are scored. A neutral routing difference changes an action without changing the primary metric.

A second axis concerns the cause or measurement limitation: insufficient initial candidates; poor utility prediction; invalid or shifted features; an ambiguous tie; incomplete labels; corpus-version mismatch; and execution failure. A query can belong to more than one category. A large numerical contribution from a feature is not sufficient to establish it as the semantic cause of an error.

The diagnostic procedure should first inspect the saved route, ranking, cost trace, and judgment provenance. Only then should it consider a qualitative explanation. Author-written interpretations should remain separate from expert adjudication; no label should be overwritten because it makes a router error look implausible.

DEFERRED D03: actual error counts, representative new-controller failures, and class-wise confusion matrices are omitted. Reason: the necessary new controller outputs do not exist. Illustrative query examples in Appendix B are not empirical failures and are not substituted for them.

### 3.3.4. Subgroups, Robustness, and Sensitivity Ideas

Potential subgroups include descriptive query category, query length, identifier density, source component, initial rank disagreement, known-positive count, and candidate coverage. Their definitions and minimum meaningful sizes should be registered. An observed subgroup difference after many exploratory slices cannot establish a stable population effect without uncertainty and multiplicity considerations.

Sensitivity analyses could examine approved quality margins, fallback rules, allowed depth grids, and near-tie tolerances. Changing the grid changes the action pool and thus the Oracle, so a new sensitivity is a new labeled analysis rather than a correction to the original experiment. Similarly, changing binary to graded relevance changes the construct being measured and requires appropriate qrels.

Robustness under query paraphrase, version changes, and hardware conditions requires new authorized observations. It cannot be inferred from the existing feature-shift diagnostics alone. Those diagnostics identify limits of one frozen model and motivate precautions; they do not certify every future controller's behavior.

DEFERRED D04: empirical robustness and new subgroup effects are omitted. Reason: the future sampling, intervention definitions, and authorized data are unavailable. The manuscript supplies the analysis questions without inventing evidence or accessing reserved domains.

## 3.4. Computational Efficiency and the Quality-Cost Trade-Off

### 3.4.1. Completed Fixed-Depth Runtime Evidence

The completed benchmark uses 300 matched Train queries, three repetitions per depth, resident models and indexes, no query-result/embedding cache, CUDA FP16, and batch size 1. The hardware is an RTX 3060 Laptop 6 GiB and Ryzen 7 5800H with four CPU/BLAS threads. All 300 queries satisfy the benchmark's own candidate, RRF, prefix-score, and output compatibility contract.

| Dataset/cohort | N queries / repeats | Depth | Comparator | Mean, ms | p95, ms |
| --- | --- | --- | --- | --- | --- |
| A / matched Train | 300 / 3 | 0 | Fixed50 batch size 1 | 48.304396 | 241.354819 |
| A / matched Train | 300 / 3 | 5 | Fixed50 batch size 1 | 150.592381 | 325.326413 |
| A / matched Train | 300 / 3 | 10 | Fixed50 batch size 1 | 261.621607 | 414.853550 |
| A / matched Train | 300 / 3 | 20 | Fixed50 batch size 1 | 487.308072 | 631.360144 |
| A / matched Train | 300 / 3 | 50 | Fixed50 batch size 1 | 1179.659558 | 1440.208141 |

Source: artifacts/stage4_6/benchmark_original/latency_summary.csv and raw_timing_resources.csv. These are real fixed-depth executions, not adaptive-policy replay. Each depth has 900 timing observations; repetitions remain linked to the 300 queries in statistical analysis.

Fixed20 reduces mean latency by 58.6908%, with a 95% interval [58.2901%,59.0855%], and has a mean speedup of approximately 2.42077 times. Its p95 reduction is 56.1619%. These are locally measured fixed-depth benefits. The runtime of computing and applying a future controller is absent from this benchmark.

Full Train3061 quality is not silently combined with these timings as one cohort. On the matched 300, Fixed20 quality is 0.769274 and Fixed50 is 0.766714. This describes the same compatible query set used for timing, while the larger Train quality means retain their separate interpretation.

### 3.4.2. Pair Savings, Percentage Points, and Overhead

Fixed50 evaluates 153050 pairs over Train3061. Fixed20 evaluates 61220, saving 60% relative to Full50. The 99% mean-quality Oracle evaluates 2600 and saves 98.3012% relative to Full50. The difference is 38.3012 percentage points when the denominator remains the full 153050-pair budget.

Relative to Fixed20's remaining 61220 pairs, the reduction from 61220 to 2600 is 95.7530%. This uses a different denominator. Neither number is the measured speedup of an adaptive policy. A controller would pay for prediction and possibly for obligatory intermediate scores, and would make mistakes that the Oracle does not make.

An overhead budget can be reasoned about before execution: the latency saved by choosing a cheaper action must exceed the feature, routing, and any extra sequential-launch costs if total latency is to improve. This is a necessary accounting relationship, not an estimated result. Its exact threshold varies with query length, batch behavior, and the hardware regime.

The missing Probe-Aware Oracle is central here. A free-information cost frontier can suggest a very low mean depth while a real policy must always score an initial prefix. Until the mandatory information cost is included, the theoretical allocation is an optimistic reference rather than a deployable plan.

### 3.4.3. Proposed Online Benchmark Design

An approved future benchmark should execute the frozen controller and fixed comparators on the same allowed queries under a randomized schedule. Warmup queries should be separate from the scored cohort. Repetitions should retain consistent failure handling and account for model/index residency. A cold-start study or throughput study, if desired, should have its own clearly defined regime.

The timer must cover query processing, common retrieval, feature acquisition, controller decisions, all scoring increments, and context assembly. A progressive policy should log both unique pairs and calls because many small increments can be slower than one larger batch. A query encoder used for features and retrieval should be reused where valid, with the single actual computation still charged.

The main comparison should report paired mean differences and ratios, p50/p95/p99, severe tail cases, failures, and per-query route distributions. It should also verify that the online action contract matches the outcome matrix used during development. A fast but incompatible execution cannot be substituted for a comparator merely because it improves a chart.

DEFERRED D05: actual adaptive latency, overhead, throughput, and online tail-safety results are omitted. Reason: the new controller is not implemented and no controller-specific online execution is authorized or available. Existing fixed timings and hindsight latency allocations do not fill that gap.

### 3.4.4. Resources, Energy, and Generated Answers

Reducing pair count does not necessarily reduce peak VRAM because model weights remain resident. GPU utilization snapshots do not measure energy, and CPU process time does not describe total system utilization. Energy requires an appropriate integration method over a defined measurement interval; throughput depends on request load and scheduling.

DEFERRED D06: adaptive energy, VRAM savings, and deployment-throughput claims are omitted. Reason: no valid measurements for the proposed controller exist. Existing resource traces may document the fixed benchmark regime, but they do not support proportional resource-saving claims for an unbuilt method.

DEFERRED D07: generated-answer accuracy, groundedness, and end-to-end answer latency are omitted. Reason: a common frozen generator, evaluation prompt/context policy, and independent answer assessment are not part of the completed depth experiment. Retrieval improvements or preserved nDCG cannot be relabeled as answer-quality improvements.

### 3.4.5. Chapter Summary

The completed record demonstrates an economical fixed-depth option and a further retrospective pair reserve under the specified labels. It does not demonstrate a trained adaptive-depth method. The proposed evaluation sequence separates information value, learning, real execution, and independent inference, while preserving all historical negative and uncertain findings.

# Conclusion

## Main Research Results

The theoretical analysis defines adaptive retrieval as a decision under information and computational constraints. It distinguishes whole-strategy selection from control of reranking depth, describes admissible query/retrieval/prefix features, and explains why feature acquisition and score reuse must appear in the cost model. Static selection and progressive stopping are specified through equations and flowcharts rather than implementation code.

The completed experimental record establishes that fixed reranking depth 20 preserves 99.4405% of observed mean Train3061 nDCG@5 relative to depth 50 while reducing reranker pairs by 60%. In the separate compatible matched Train300 runtime benchmark, mean query-to-context latency falls from 1179.660 ms to 487.308 ms, a 58.6908% reduction. These are measured fixed-depth and reconstructed-quality results under the documented regime.

The cost-aware Oracle establishes a further retrospective reserve:2600 pairs satisfy the 99% mean-quality target compared with 153050 Full50 pairs. The additional reserve beyond Fixed20 is 38.3012 percentage points of the Full50 pair budget. Because the Oracle knows the outcomes and labels in hindsight, this is a reason to investigate a controller rather than evidence of achieved adaptive savings.

## Research Hypothesis Assessment

The original H1, requiring a practically meaningful quality improvement of at least 0.02 absolute nDCG@5 with a positive paired interval and acceptable online p95, remains unconfirmed by the completed development studies. The failed binary RUN/SKIP gate retains its negative status. Neither finding is rewritten by the later successful Oracle feasibility analysis.

The proposed H2 states that available query and intermediate retrieval information can support lower latency and pair count while preserving quality within approved limits against a strong fixed comparator. It has not been independently tested. A future result must jointly establish quality non-inferiority and measured efficiency superiority, including all acquisition and routing costs.

The completed depth feasibility experiment is SUCCESS/GO within its registered exploratory criteria. This is an assessment of fixed usefulness and theoretical reserve, not confirmation of H2, learnability, semantic safety, or production readiness. Production remains on HOLD.

## Achievement of the Aim and Objectives

The analysis and formalization objectives are substantially addressed: retrieval methods and evidence limits have been reviewed; the finite decision problem, relevance convention, feature boundary, and cost model are specified; and the completed Oracle/fixed results have been synthesized. A proposed architecture and a methodological path for independent evaluation are also supplied.

The full development aim is only partially achieved. The adaptive-depth controller has not been trained, implemented, or independently measured. Its algorithmic efficacy, optimal model family, online behavior, and answer-quality impact remain open. Accordingly, the thesis currently supports a theoretical proposal and a completed feasibility study rather than a fully validated adaptive solution.

## Scientific and Practical Contributions

The scientific contribution supported at this stage is the separation of observed quality headroom, minimum observed workload under a quality constraint, inference-time information requirements, and real measured runtime. This separation is useful because these quantities are often conflated when motivating adaptive systems.

The practical contribution is a documented fixed-depth optimization and a reproducible experimental basis for deciding whether further controller complexity is worthwhile. The thesis does not claim the first adaptive RAG method, a new general knapsack algorithm, or a universal speedup. Any later novelty claim requires a focused comparison with the relevant adaptive-retrieval and conditional-computation literature.

## Future Research

The immediate next question is whether significant reserve remains after paying an obligatory depth 5 or depth 10 probe. If it does, a limited feature and controller study can compare static and progressive decisions against Fixed20, simple heuristics, and cost-matched label-blind controls. The model budget and selection rule must be registered before any fitting.

A frozen eligible policy would then require a matched online benchmark and independently approved evaluation data with sufficient relevance provenance. Hardware transfer, energy, throughput, and answer-quality questions form separate extensions. Each depends on appropriate measurements and explicit authorization; none is automatically executed by this manuscript.

# References

The numbering continues the earlier Introduction and Chapter 1. Records [1-13] are inherited from the project's bibliography and existing verification log. Records [14-25] extend the methodological reading framework. A checked bibliographic identity or abstract is not a full experimental replication. The separately supplied SOURCES_AND_READING_PLAN_EN.md records verification depth and proposed use.

[1] Lewis, P., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS, 2020. https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html

[2] Robertson, S., and Zaragoza, H. The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4), 333-389, 2009. https://doi.org/10.1561/1500000019

[3] Karpukhin, V., et al. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP, 6769-6781, 2020. https://aclanthology.org/2020.emnlp-main.550/

[4] Cormack, G. V., Clarke, C. L. A., and Buettcher, S. Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR, 758-759, 2009. https://doi.org/10.1145/1571941.1572114

[5] Gao, Y., et al. Retrieval-Augmented Generation for Large Language Models: A Survey. arXiv:2312.10997v5, 2024 revision. https://arxiv.org/abs/2312.10997v5

[6] Jeong, S., et al. Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity. NAACL-HLT, 7036-7050, 2024. https://aclanthology.org/2024.naacl-long.389/

[7] Asai, A., et al. Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. ICLR, 2024. https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html

[8] Liu, N. F., et al. Lost in the Middle: How Language Models Use Long Contexts. TACL, 12, 157-173, 2024. https://aclanthology.org/2024.tacl-1.9/

[9] Thakur, N., et al. BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models. NeurIPS Datasets and Benchmarks Track, 2021. https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html

[10] Es, S., et al. RAGAs: Automated Evaluation of Retrieval Augmented Generation. EACL System Demonstrations, 150-158, 2024. https://aclanthology.org/2024.eacl-demo.16/

[11] Posokhov, P., et al. Query-Adaptive Hybrid Search. Machine Learning and Knowledge Extraction, 8(4), Article 91, 2026. https://doi.org/10.3390/make8040091

[12] Lee, S., and Choi, M. TechDocRAG: Relation-Preserving Retrieval-Augmented Generation (RAG) for Technical Documents. AI, 7(5), Article 161, 2026. https://doi.org/10.3390/ai7050161

[13] Anand, N., et al. One Size Does Not Fit All! Dynamic Retriever and Generator Selection for RAG. arXiv:2609.17709v1, 2026. Research preprint. https://arxiv.org/abs/2609.17709v1

[14] Nogueira, R., and Cho, K. Passage Re-ranking with BERT. arXiv:1901.04085, initially 2019; revised version 5, 2020. https://arxiv.org/abs/1901.04085v5

[15] Xin, J., Tang, R., Lee, J., Yu, Y., and Lin, J. DeeBERT: Dynamic Early Exiting for Accelerating BERT Inference. ACL, 2246-2251, 2020. https://aclanthology.org/2020.acl-main.204/

[16] Liu, W., Zhou, P., Wang, Z., Zhao, Z., Deng, H., and Ju, Q. FastBERT: a Self-distilling BERT with Adaptive Inference Time. ACL, 6035-6044, 2020. https://aclanthology.org/2020.acl-main.537/

[17] Guo, C., Pleiss, G., Sun, Y., and Weinberger, K. Q. On Calibration of Modern Neural Networks. ICML, PMLR 70, 1321-1330, 2017. https://proceedings.mlr.press/v70/guo17a.html

[18] Geifman, Y., and El-Yaniv, R. SelectiveNet: A Deep Neural Network with an Integrated Reject Option. ICML, PMLR 97, 2151-2159, 2019. https://proceedings.mlr.press/v97/geifman19a.html

[19] Varma, S., and Simon, R. Bias in Error Estimation When Using Cross-Validation for Model Selection. BMC Bioinformatics, 7, Article 91, 2006. https://doi.org/10.1186/1471-2105-7-91

[20] Manning, C. D., Raghavan, P., and Schutze, H. Introduction to Information Retrieval. Cambridge University Press, 2008. https://nlp.stanford.edu/IR-book/information-retrieval-book.html

[21] Jarvelin, K., and Kekalainen, J. Cumulated Gain-based Evaluation of IR Techniques. ACM Transactions on Information Systems, 20(4), 422-446, 2002. https://doi.org/10.1145/582415.582418

[22] Efron, B. Bootstrap Methods: Another Look at the Jackknife. The Annals of Statistics, 7(1), 1-26, 1979. https://doi.org/10.1214/aos/1176344552

[23] Holm, S. A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65-70, 1979. https://www.jstor.org/stable/4615733

[24] Graves, A. Adaptive Computation Time for Recurrent Neural Networks. arXiv:1603.08983, initially 2016; revised version 6, 2017. https://arxiv.org/abs/1603.08983v6

[25] Bates, S., Angelopoulos, A., Lei, L., Malik, J., and Jordan, M. I. Distribution-Free, Risk-Controlling Prediction Sets. arXiv:2101.02703v3, 2021. https://arxiv.org/abs/2101.02703v3

## Potential Sources and Further Reading

The sources above are a usable reading list rather than an assertion that every full paper has been audited in this writing session. In addition to the already cited mechanisms, [20] is appropriate for general retrieval foundations, [21] for gain-based ranking evaluation, and [22] for resampling foundations. They should support precise definitions rather than replace the project-specific statistical design.

Risk-controlling prediction sets [25] are a possible future direction for explicitly defined losses and uncertainty-aware decisions. Their assumptions and separate fitting/assessment requirements would need to be established for this task; no distribution-free safety guarantee is asserted for the present controller. No additional calibration set is accessed or created by mentioning this literature.

For [11-13], the earlier project verification log records incomplete numerical reproduction audits. No reported benchmark gain from those papers is used as a thesis result. For [23], the canonical record is identified, but a fresh complete primary-text audit remains pending after restricted access. These qualifications should remain visible until final submission.

# Appendices

## Appendix A. Architectural and Algorithmic Flowcharts

The flowcharts attached to Chapters 2 and 3 specify information availability, provenance, action selection, score reuse, and evaluation stages. They replace program listings for the current theoretical writing task. A diagram indicates intended control flow and does not demonstrate that a component has been implemented or executed.

Figure 2.1 traces query-only, retrieval-stage, and prefix-stage features while excluding future outcomes. Figure 2.2 separates corpus provenance from relevance judgment status. Figures 2.3 and 2.4 specify static and progressive routes. Figure 2.5 separates inference modules from the scientific evaluator. Figure 3.1 describes the proposed sequence of gates. The two supplementary charts below state the budget-feasibility and future launch-review logic.

![Figure A.1. Budget feasibility is checked before a successful action is claimed](continuation_assets/budget_fallback.png)

Figure A.1. Fallback does not certify incompatible requirements. Conceptual/proposed; no implemented controller or new experiment is implied.

![Figure A.2. Future launch-review checklist, expressed without commands](continuation_assets/launch_review.png)

Figure A.2. Conceptual review procedure; no executable launch instructions. Conceptual/proposed; no implemented controller or new experiment is implied.

The budget chart does not promise that fallback can satisfy inconsistent requirements. If the set of feasible actions is empty, the design records an explicit infeasible/failure state or an approved alternative; it does not invent a successful action. The review chart is a conceptual future procedure, not an instruction to start an experiment now.

## Appendix B. Illustrative Query Examples

These queries are authored for explanatory purposes. They are not sampled Test/Audit/Calibration records, actual benchmark measurements, or independently annotated research examples. Their categories are provisional descriptions; no optimal depth, relevance grade, or expected retrieval winner is assigned.

| Illustrative query | Descriptive category | Possible evidence requirement | Decision-design issue |
| --- | --- | --- | --- |
| Which setting controls the retry limit for this client version? | Exact identifier / configuration | Versioned parameter description | Preserve identifier and version cues |
| How does a Kubernetes Service differ from a Deployment? | Conceptual / comparison | Complementary explanatory passages | A single fragment may be incomplete |
| How can a service be exposed outside the cluster? | Procedure / configuration | Ordered steps and prerequisites | Context completeness matters |
| Why can a workload remain pending even when a node is running? | Troubleshooting | Several possible conditions and diagnostic guidance | Ambiguous intent does not imply a known depth |
| Which API changed its response format between the two releases? | Version comparison | Version-aligned change documentation | Semantically similar old text may be unsuitable |
| What does readiness mean for this component? | Conceptual | Definition plus operational context | Query length alone may be uninformative |
| How can streaming output be stopped safely in this library? | Procedure / API usage | API behavior and cleanup conditions | A plausible snippet may omit a necessary condition |
| Which configuration is required before enabling this feature? | Prerequisite / multi-section | Dependencies across sections | Rank stability is not proof of sufficient evidence |

A future empirical query appendix would require an approved sampling rule and provenance. Replacing the illustrative examples with reserved records, their source anchors, or model judgments is outside this writing task.

## Appendix C. Program Code Fragments: Intentionally Omitted

DEFERRED D08. Program code is intentionally omitted because the user requested theoretical development and flowcharts instead of implementation. The proposed adaptive-depth controller has no completed, independently validated code artifact to present as a thesis contribution. Reusing unrelated historical retrieval code as if it implemented the new method would be misleading.

The corresponding future appendix should identify the exact frozen controller revision, the feature/decision contract, score-reuse logic, failure behavior, and relevant tests after a separately authorized implementation. Until then, the flowcharts and formal decision rules provide the algorithmic specification without executable listings.

## Appendix D. Additional Existing Experimental Evidence

The following compact summaries are drawn from existing artifacts. They are not new evaluations, new annotations, or independent confirmations.

| Dataset/cohort | N | Comparator | Additional metric and units | Saved result | Source |
| --- | --- | --- | --- | --- | --- |
| A / Train | 3061 | Fixed50 | Minimum-preserving depth histogram, queries | 0:2212;5:554;10:161;20:89;50:45 | train/query_diagnostics.csv |
| A / Train | 3061 | Fixed50 | Depth Oracle Gap, nDCG@5 | 0.057570;95%CI[0.051765,0.063807] | train/policy_summary.csv |
| A / Train | 3061 | Mean target 100% Fixed50 | Harmful queries under joint cost allocation | 359 | train/quality_constraints.csv |
| A / Train | 3061 | Mean target 99% Fixed50 | Harmful queries under joint cost allocation | 420 | train/quality_constraints.csv |
| A / Validation | 745 | Fixed50 | Fixed20 observed retention, % | 99.0562 | validation/fixed_quality.csv |
| FreshStack / development | 203 | Fixed50 | Fixed0 vs Fixed50 nDCG@5 | 0.227914 vs 0.147045 | freshstack/fixed_quality.csv |

All abbreviated artifact paths in this table are relative to artifacts/stage4_6/. Pair and Oracle summaries remain conditional on the corresponding judgment convention. No joint average is computed across datasets.

DEFERRED D11: additional paid-probe Oracle outcomes are omitted because no such newly constrained optimization has been authorized or executed. DEFERRED D12: independent final evaluation is omitted because no new frozen controller, approved independent sample, and final statistical protocol are available. These omissions are prerequisites for future work, not missing values to be imputed.

## Appendix E. Prototype Launch Instructions: Conceptual Checklist Only

DEFERRED D09. A runnable launch manual for the new adaptive-depth controller is omitted. Reason: the current request explicitly excludes programming work, and no validated new controller executable or checkpoint exists. Inventing a command would misrepresent a proposed architecture as a working prototype.

The future launch procedure should first verify authorization and the frozen model/data/configuration identity. It should then check corpus/index compatibility, device and precision, feature availability, and permitted cohort membership. A label-blind engineering smoke should verify the ranking and score-reuse contracts before any separately approved scientific execution. Outputs should preserve provenance, attempted/completed work, failures, and exact final rankings. The process should stop on a blocker instead of opening a reserved dataset or silently falling back to an incompatible regime.

Historical retrieval and fixed-depth commands remain documented in the existing repository runbooks. They are not reproduced here as a launch procedure for an adaptive controller and should not be rerun automatically during manuscript preparation.

## Appendix F. Register of Deferred Material

| ID | Omitted result or deliverable | Reason for omission | Prerequisite for completion |
| --- | --- | --- | --- |
| D01 | New adaptive-controller quality/cost results | No trained and frozen depth controller | Authorized development and saved matched outcomes |
| D02 | New ablation results | No approved matched fits or predictions | Registered limited ablation design |
| D03 | New-controller error examples and confusion matrices | No relevant controller outputs | Saved outputs and independent diagnostic review |
| D04 | Empirical robustness and subgroup effects | No authorized interventions or new sample | Predeclared sensitivity and subgroup protocol |
| D05 | Adaptive online latency, overhead, and p95 safety | No implemented and measured controller | Approved compatible online benchmark |
| D06 | Adaptive energy, memory-saving, and throughput claims | No valid controller-specific resource observations | Appropriate instruments and workload design |
| D07 | Generated-answer quality and end-to-end effects | No common-generator answer evaluation | Separate frozen generation and judgment protocol |
| D08 | Program code fragments | User deferred programming; no new validated implementation | Separate authorization and frozen source revision |
| D09 | Executable controller launch instructions | No validated controller entrypoint/checkpoint | Implemented and checked prototype |
| D10 | New annotation sample size and effort | Independent sampling, rubric, and reviewer resources not agreed | Approved annotation plan and resources |
| D11 | Paid-probe Oracle values | New information-constrained calculation not executed | Separate registered Probe-Aware Oracle task |
| D12 | Independent final confirmation of H2 | No approved holdout or frozen policy/statistical plan | Explicit independent-evaluation authorization |

The register prevents theoretical proposals from being mistaken for completed measurements. No deferred item is filled with synthetic research outcomes, arbitrary p-values, or inferred deployment savings.

## Appendix G. Evidence Provenance and Writing Boundaries

The main scientific artifact roots are artifacts/stage4_6/ for depth outcomes and runtime, artifacts/stage4_1/ for historical router comparisons, artifacts/stage4_4b/ for the negative binary gate, and docs/oracle_research_final/ for the earlier synthesis and hypothesis proposal. Dataset provenance is recorded in docs/data/DATA_CARD.md and the FreshStack manifest/report. The original methods and completed outputs remain unchanged.

The additional literature sources were checked through primary bibliographic or author/publisher records where available. Abstract-level checking supports only broad mechanism descriptions. Restricted access and inherited verification limits are stated rather than disguised as full-text review. Newly written query examples are explanatory material and not additions to the research dataset.

All new prose, diagrams, tables, captions, and document metadata are in English. This writing task performs no model execution, new retrieval, controller training, judgment production, reserved-data evaluation, next-stage experiment, or git push. Existing Production HOLD and separate authorization requirements remain in force.

## Experimental Artifact Citation Keys


[E1] docs/depth/ORACLE_DEPTH_PROTOCOL_FULL.md; artifacts/stage4_6/plans/registration.json; artifacts/stage4_6/plans/compatibility_amendment.json. Frozen action contract, registered feasibility gate, and approved continuation rules.

[E2] artifacts/stage4_6/train/fixed_quality.csv; policy_summary.csv; quality_constraints.csv; query_diagnostics.csv; artifacts/stage4_6/decision_gate.json. Saved reconstructed quality, hindsight allocations, pair budgets, and gate outcomes.

[E3] artifacts/stage4_6/benchmark_original/raw_timing_resources.csv; comparisons.csv; compatibility.json; artifacts/stage4_6/hardware_manifest.json. Measured fixed-depth timings and compatibility. Dataset A Train300, three repeats, batch size 1.

[E4] artifacts/stage4_1/metrics.json; docs/routing/STAGE4_3_2A.md; STAGE4_3_2B.md; STAGE4_3_3.md; artifacts/stage4_4b/development_gate.json. Historical development policies and the negative binary gate.

[E5] docs/data/DATA_CARD.md; artifacts/stage4_1/datasets/; artifacts/stage4_6/train/summary.json. Dataset A provenance, cohort membership, weak-label convention, and resampling groups.

[E6] artifacts/stage4_2b_freshstack/dataset_manifest.json; docs/routing/STAGE4_2B_FRESHSTACK.md; artifacts/stage4_6/freshstack/fixed_quality.csv. Exposed FreshStack pilot, binary judgment convention, and unresolved provenance risk.

[E7] docs/oracle_research_final/ORACLE_RESEARCH_FINAL_REPORT.md; REVISED_RESEARCH_HYPOTHESIS.md; ADAPTIVE_DEPTH_METHOD_PROPOSAL.md; REPORT_VERIFICATION.json. Prior synthesis and proposed future method. No new scientific experiment is performed during preparation of this English package.
