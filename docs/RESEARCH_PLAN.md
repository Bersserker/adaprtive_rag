# Adaptive RAG: implementation and experiment plan

Updated 27 December 2026. Stage 0 and approved stage 1 dev_v1 preparation are
complete. Stage 2 passed after user-approved downloads: audit, 66 tests and
four-strategy real CUDA smoke. Stage 3 binary Pilot Oracle completed under
`oracle/STAGE3_PROTOCOL.md`: Gap=0.072995, paired 95% CI [0.048983, 0.099089].
The numerical signal passes; research gate HOLD for verified pool annotation.
Stages 4–6 have not started. See `oracle/STAGE3_REPORT.md`.
Confirmatory graded research remains unready. See `retrieval/STAGE2_REPORT.md`.
The original confirmatory choices below remain proposals. The user separately
authorized stage 3 under the registered exploratory binary protocol.
The requested implementation specification is `oracl/PROTOCOL.yaml` (`status: draft`).
Its original SHA-256 is recorded in `STAGE0_INVENTORY.json`; it is not a freeze.
The later approved binary data-mode addition and before/after hashes are in
`data/DEV_V1_REPORT.json`. Original confirmatory fields remain unchanged.

## Starting point and scope

At the initial inventory, the repository contained English thesis drafts, literature notes, the January–May
2027 research calendar, two original Word documents, an import archive, and an
untracked extracted copy of the archive. After the user-requested reorganization,
working manuscripts are in `thesis/`, research notes in `research/`, original Word
files in `docs/originals/`, and imported snapshots in `archive/imports/`.
At stage 0, `src/` and `notebooks/` were empty.
There was no project environment, package definition, lockfile, retrieval code,
corpus, queries, qrels, split manifest, model, index, run manifest, or result table.
No local test sample was found or opened. Stage 1 subsequently added a lightweight
package/lockfile, source config, data CLI/tests, synthetic fixture and a pinned
raw development download. The initial strict import stopped on source defects;
subsequent user-approved cleanup produced `data/processed/dev_v1` for binary
pilot use only, with 3606 train, 745 validation and 4351 derived positive qrels. The Word documents were inspected
locally through their XML without modifying them.

Preserve the thesis materials and the existing layout. Because this repository
is not empty, do not generate a second project or a speculative full scaffold.
The incremental implementation layout is specified in `REPOSITORY_MAP.md`.
Stage 0 added planning, a factual environment snapshot, and ignore/environment
templates only. It does not implement any stage 1 adapter or smoke fixture.

Research question: can a lightweight, query-only selector among BM25, dense,
hybrid RRF, and hybrid rerank improve retrieval quality over a validation-selected
fixed strategy at acceptable online retrieval latency? The answer may be negative.
Chunking, corpus, embeddings, applicable candidate depths, final top-k, generator,
prompt, and context budget must be shared. GraphRAG, HyDE, multi-query,
decomposition, adaptive chunking, RL, and LLM fine-tuning remain outside scope.

## Protocol conflicts requiring a decision

The new instructions are the planning basis for this task, but they do not
silently supersede the earlier scientific drafts. No manuscript or confirmatory
protocol parameter was edited. User-approved binary-pilot data rules are
separate in `configs/evaluation/pilot_binary.json`; they do not resolve the
confirmatory conflicts below or authorize experiment execution.

| Item | Existing thesis drafts / `research/research_plan.md` | `oracl/PROTOCOL.yaml` proposal | Required decision |
|---|---|---|---|
| Primary quality | Macro Recall@5; target gain 0.03 | Macro nDCG@5; adaptive gain 0.02 | Approve one confirmatory target; update drafts in a separate authorized edit |
| Latency constraint | Mean retrieval latency ratio <=1.20 | Online p95 ratio <=1.20 | Select statistic, timing repetitions, and uncertainty treatment |
| Confirmatory CI | One-sided 95% quality lower bound >=0.03 and latency upper bound <=1.20 | Paired 95% quality CI lower bound >0 plus point gain >=0.02; no latency CI rule specified | Agree interval construction, sidedness, and joint decision rule |
| Early oracle gate | Approximately 40–60 dev questions; sufficient gap not numerically frozen | Gap >=0.03 nDCG@5 and positive lower CI; minimum pilot size null | Set minimum independent groups and precision criterion after data inventory |
| Adaptive controls | Avg-IDF and always-all also proposed | Random, heuristic, learned; no extra ensemble specified | Agree heuristic definition and whether extra controls are needed; keep four actions |
| S4 candidate set | Same S1/S2 union as S3 | Rerank candidate depth 50; backend depth 50 each | Specify whether S4 reranks the top 50 fused candidates from the union |

Earlier 40–60 pilot / 200–300 total query counts are planning estimates, not
approved minimum sizes, observed counts, or a power calculation. Do not select
a sample size or a stopping rule based on repeatedly inspecting a favorable gap.

## Draft settings to retain pending agreement

- Seed 42; only S1=bm25, S2=dense, S3=hybrid_rrf, S4=hybrid_rerank.
- Heading-aware chunks: 512 tokens, overlap 64 (proposed). Pin tokenizer and
  version; specify treatment of code blocks, headings, tables, and token overflow.
- Proposed embedding `BAAI/bge-m3`, reranker `BAAI/bge-reranker-v2-m3`;
  engineering revisions pinned in `configs/retrieval/models.json`; both adapters
  passed the real CUDA smoke with approved local weights. Confirmatory YAML
  revisions remain unresolved until the scientific freeze.
- Candidate depth 50 per backend; RRF constant 60; rerank depth 50; final k=5;
  additional k=[1,3,10]. Freeze deduplication and deterministic score ties by
  `chunk_id`; oracle strategy order BM25, dense, hybrid RRF, hybrid rerank.
- Relevance grades 0–3; exponential gain `2^rel-1`; binary threshold >=2.
  Unjudged is unknown, not an explicitly judged zero.
- Exclude zero-IDCG queries from the primary common query universe and report
  counts separately. Separately identify genuinely unanswerable and insufficiently
  judged queries; these conditions cannot be inferred from zero IDCG alone.
- Paired bootstrap: 2,000 replicates, 95% confidence, independent query groups;
  fix seed, interval construction, and group weighting before evaluation.
- Primary router: train-only TF-IDF and query technical features with logistic
  regression; tune on validation utility. Expected-quality regression optional
  on development data. Cost-aware policy disabled.
- Generation model/revision, context token budget, common evaluation subset,
  prompt, and annotation method unresolved; temperature 0 is proposed.

## Sequence and acceptance gates

| Stage | Work and deliverables | Verification and transition condition |
|---|---|---|
| 0 — inventory (this task) | Environment and dependency snapshot; preserved repository; plan; resource list; conflict register | Inputs unchanged; YAML parses; new artifacts consistent; no scientific run or test access |
| 1 — data | Verify candidate identity, authoritative URL, license, revision, corpus, qrels and official splits; decide fallback if needed; implement small import/schema/leakage checks and a separate synthetic fixture; data card and file-hash manifest | Usable licensed source, stable IDs, mapped evidence, split isolation, checked categories and annotation provenance; unresolved license/qrels => stop for decision |
| 2 — retrieval | Shared interface, S1–S4, common chunks and budgets, hashed caches, CPU fallback, config and run manifests; unit tests then separate smoke | Hand-calculated metric/ID/RRF/tie checks; four-strategy smoke succeeds and records errors honestly; model download only after size/revision/resource approval |
| 3 — early oracle, dev only | Complete query × four-strategy rankings/metrics matrix, annotation-coverage report, best fixed selection on separate dev-selection/validation partition, grouped paired CI, type analysis | Representative agreed dev pilot; gap >=0.03 absolute nDCG@5 and lower CI >0 under the proposed gate; weak/inconclusive signal => stop and report, no router training |
| 4 — routing | Train labels/targets from train matrix only; seeded random, heuristic, logistic router; validation selection and feature ablations | Query-only inference; no source IDs, qrels, answers, or all-strategy scores as runtime inputs; leakage tests; selected settings and test plan prepared for freeze |
| 5 — freeze then test | Present final settings, data/model revisions, checks, protocol hash and test plan; obtain explicit user confirmation; one final test evaluation | No test query, answer, qrel, or result access before confirmation; report all baselines, paired CI, online p50/p95 and costs on the same query universe |
| 6 — report | Actual result tables, oracle matrix, route distribution, errors with evidence, limitations, reproducible README and thesis results | Every numerical claim traces to an artifact; distinguish generation from retrieval; negative/inconclusive outcomes accepted |

Small synthetic smoke is an engineering check only. It cannot satisfy the oracle
scientific gate or justify training a router. Stage 1 added `make smoke` and
`python -m adaptive_rag.cli smoke`. Stage 2 added
`python -m adaptive_rag.retrieval` and separate fixture/real configurations.

## Data and leakage controls for stages 1–5

1. Stage 1 verified the candidate URL, license, dataset commit and raw dev files,
   but found missing anchors, cross-split duplicates and absent graded qrels
   (`data/DATA_CARD.md`). No automatic correction was applied. If unsuitable,
   propose a fixed revision of Kubernetes documentation and an independent
   annotation plan for agreement; do not silently substitute another benchmark.
2. Maintain documents, chunks, queries and qrels with the fields in
   `oracl/AGENTS.md`. Record source URL, revision, per-file SHA-256, chunk offsets,
   evidence spans, annotation source/status, and nullable reference answers.
3. Keep document-level qrels at document level, or independently map and verify
   evidence chunks. Never mark all chunks of a relevant document as relevant.
4. Audit paraphrases, duplicates and versions; keep each family in one split.
   Preserve official splits only if the leakage audit passes. The later test
   audit must be handled through a separate sealed process or approved access;
   development tooling must not load test contents to audit them during tuning.
5. Categories: exact technical identifier, conceptual, procedure/configuration,
   troubleshooting, comparison/multi-section. Link each to artifacts such as
   API identifiers, CLI flags, YAML, logs, descriptions, tables, multiple sections.
6. Preselect a manual-review sample and independent adjudication procedure.
   Record actual reviewed counts and agreement if measured. Pool candidate
   evidence across strategies, disclose coverage and missing judgments. Decide
   how unjudged results enter metric computation before scoring; a numerical
   evaluation convention must not relabel unknown evidence as judged zero.
7. Prefer a sealed test location outside development paths with an explicit split
   allowlist. Indexing the shared document corpus is allowed; loading test queries,
   answers, qrels or results is not. `.gitignore` is not an access-control mechanism.

## Oracle, routing and statistical checks

For `M(q,s)=nDCG@5`, select `s*` by mean validation quality and a frozen tie rule.
On an independent development evaluation set D:

```text
Oracle(D)   = mean_q max_s M(q,s)
Fixed(D)    = mean_q M(q,s*)
Gap(D)      = Oracle(D) - Fixed(D)
Adaptive(D) = mean_q M(q,router(q))
Regret(D)   = Oracle(D) - Adaptive(D)
RecoveredGap = (Adaptive(D) - Fixed(D)) / Gap(D), only when Gap(D) > 0
```

Retain all optimal strategies for tied oracle labels and a fixed tie-breaking
order for training. If pilot fixed selection and scoring use the same examples,
label the result descriptive, not independent. For a pilot without an official
validation split, preregister a grouped dev-selection/dev-evaluation partition
or grouped folds. The oracle is a retrospective bound for this pool, metric and
qrels; it is neither deployable nor evidence that a query-only router can attain it.

Require exactly four successful strategy results per scored query; log errors
and fail a run on missing cells rather than filling zero or dropping queries.
The eligible query universe must be shared across strategies. Save rankings and
per-query scores before aggregation. Bootstrap paired differences by independent
groups; preserve the macro query estimand and document unequal-group weighting.
Report subgroup sample sizes and exploratory comparisons separately. Do not tune
the primary metric, pool, sample exclusions, gate or thresholds after test access.

Under the YAML proposal, confirmatory adaptive success requires point gain >=0.02
absolute nDCG@5, positive lower paired 95% CI, and online p95 <=1.2 × best fixed.
This is a proposal pending reconciliation with the older hypothesis, not a result.

Measure online retrieval from feature extraction through routing, query embedding,
candidate retrieval, fusion/rerank, and final ranking. Use the same device, batch,
warmup, synchronization, cache regime, query set and preregistered repetitions.
Report p50/p95; indexing and model loading separately. Offline score replay
estimates quality only. Record all probes if any are later authorized. Freeze
the hardware and the latency uncertainty procedure before final evaluation.

Generation is a separate outcome with a shared frozen LLM, prompt and context
budget on a preregistered common subset. Report correctness, groundedness,
tokens/calls/latency and actual judgment source. An LLM judge is not an expert
annotation. If generation is unavailable, state the reduced scope and seek
agreement rather than inventing results.

## Resources, risks and decisions

See `RESOURCES.md` for measured capacity, missing packages and budget formulas.
Host CUDA availability was confirmed by a follow-up check outside the sandbox:
RTX 3060 Laptop GPU, 6 GiB framebuffer; see `RESOURCES.md`. The sandbox hides
GPU device nodes. The approved stage 2 smoke subsequently verified PyTorch CUDA execution and
model fit for the configured batch/inputs; CPU fallback remains available. The corpus has 7908 chunks; annotation effort and actual model memory remain unverified.
During stage 0 no packages or data were downloaded. Stage 1 installed only
lightweight development dependencies and downloaded 13,018,668 bytes of license,
corpus and train/eval files; no models, test files, paid calls or experiments.

Before a real-data pilot, obtain decisions on the conflicting hypothesis/latency
definitions, source and license, relevance granularity and incomplete-judgment
convention, group/split design, minimum pilot/precision, candidate flow and
heuristic controls. Before large downloads, agree file sizes, cache disk budget,
device and model revisions. Before final test, freeze all settings and obtain
explicit confirmation. The current user request authorizes stage 2; stages 3–6 remain outside scope.

Calendar: January 2027 — agree protocol and validated dev pilot; February —
corpus/annotation and confirmed baseline headroom; March — router only after the
gate; April — freeze, confirmed test and analysis; May — thesis/reporting. The
calendar does not override scientific gates or authorize later stages.


## Approved binary-pilot data preparation

The user approved explicit missing-anchor exclusions, keeping eval for confirmed
cross-split duplicates, source_chunk positives with grade 1, unknown-as-zero
pilot metric convention, and 200 train queries with seed 42. Preparation is done:
8 exclusions, 0 recovered chunks, all released chunks preserved; corrected
binary audit/import passed and original strict checks remain active. Independent
validation data is reserved for Best Fixed. The selection, relevance-mode
boundaries, pooling preparation and remaining limitations are in
`data/DEV_V1_REPORT.md`. Stage 3 subsequently computed the exploratory binary Oracle and online latency;
see `oracle/STAGE3_REPORT.md`. These do not constitute graded confirmatory evidence.

## Stage 3.1 completed — 27 December 2026

User accepted stage 3 as exploratory and authorized independent graded annotation
preparation. Extended analysis uses saved Pilot artifacts; original plan/methods,
rankings, source qrels and curated reports remain unchanged. Prepared a blinded
2027-pair package, 25 calibration + 25 disjoint audit + 150 production queries,
manual Streamlit app, separate local LLM draft module and QA tooling. No real
LLM/human judgments or graded scoring yet. See `annotation/STAGE31_REPORT.md`.
The future `oracle/GRADED_ORACLE_PROTOCOL.md` fixes hybrid_rerank as stage-3
comparator, pooled nDCG@5 and complete-human-group reporting; it does not authorize
router training or test. Stop after stage 3.1 as requested. Remaining research
requires independent evidence review and a separate user decision.
