# Candidate dataset card: K8s Docs RAG Bench

Updated 26 December 2026. **Status: dev_v1 prepared and validated for binary
Pilot Oracle only; graded research remains unready.** Original release files
are unchanged. No retrieval evaluation was performed.

## Source, revision and permissions

- Repository: [evgenypal/k8s-docs-rag-bench](https://huggingface.co/datasets/evgenypal/k8s-docs-rag-bench).
- Immutable revision: `f8194207544316e1db44ce1f0e81e5cf34a8055b`.
- License: CC BY 4.0, confirmed through repository metadata and the
  [pinned LICENSE file](https://huggingface.co/datasets/evgenypal/k8s-docs-rag-bench/blob/f8194207544316e1db44ce1f0e81e5cf34a8055b/LICENSE).
- Attribution: The Kubernetes Authors for source documentation; benchmark
  authors Evgenii Palnikov and Elizaveta Gavrilova for derived benchmark material.
- Metadata and exact file digests: [SOURCE_VERIFICATION.json](SOURCE_VERIFICATION.json),
  [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json).

The upstream card describes an English Kubernetes documentation snapshot dated
2026-02-04, precomputed semantic chunks targeting roughly 256 tokens, and
manually checked source-anchored questions. These are upstream descriptions,
not an independent annotation-quality assessment. The upstream website Git
revision, original page bytes, original-page offsets and chunker/model revisions
are not established by this import. The dataset commit pins the released bytes.

## Files actually downloaded

Only `LICENSE`, `corpus.jsonl`, `qa_train.jsonl`, and `qa_eval.jsonl` were fetched:
**13,018,668 bytes total**. File length and pinned Git blob/LFS digest were
checked, then SHA-256 recorded for every file. No large model or full repository
snapshot was fetched. Raw data stays in ignored `data/raw/k8s_docs/`.

`qa_test.jsonl` and `judge_labels.jsonl` were not downloaded, opened or evaluated.
Their names/sizes appear only in repository metadata. The public dataset card
surfaced a test-shaped example during source discovery; no test file or preview
endpoint was requested, and that example was not used for implementation,
selection, fixture construction or evaluation.

## Observed development inventory

| Entity | Actual count |
|---|---:|
| Released corpus chunks / unique chunk IDs | 7,908 |
| Corpus page IDs | 952 |
| Train queries / source pages | 3,614 / 578 |
| Eval queries / source pages | 745 / 131 |
| Total development queries | 4,359 |
| Verified graded relevance judgments available for this project | 0 |

The card reports 956 crawled pages; 952 unique page IDs are present in the
released corpus. Crawled pages and represented pages are not assumed identical.
Eval would be renamed `validation` without changing membership, subject to the
leakage decision below. Counts for test are deliberately not reproduced here.

## Relevance and source defects

`source_chunk` is an upstream supporting-anchor claim. It is not a graded qrel,
an exhaustive list of supporting chunks, or an independently verified evidence
span. Reference answers and substring matches do not establish relevance grades.
The separate upstream judge file concerns generated answers and is not used as
retrieval ground truth.

The full reproducible audit is [RAW_AUDIT.json](RAW_AUDIT.json):

- Four train queries refer to missing chunk IDs. IDs and missing targets are
  recorded in the audit; no replacement was inferred and no query was dropped.
- Four normalized duplicate-question families cross train and eval, despite
  disjoint source-page groups. There are five duplicate families overall.
- No duplicate query/chunk IDs, source-page mismatches for existing anchors, or
  shared source-page groups across train/eval were found by these exact checks.
- Reference answers occur as exact substrings in 816 train anchors and 716 eval
  anchors. This diagnostic is not an expert review and was not converted to qrels.
- Semantic paraphrases, versions and hidden test overlap have not been audited.

## Approved dev_v1 and relevance modes

The user approved a separate cleaned version at `data/processed/dev_v1/`.
Original raw audit/import remains strict and still fails on the original release.
The binary-mode prepared audit/import passes. The original source has not changed.

| Population / change | Count |
|---|---:|
| Original train / eval | 3,614 / 745 |
| Final train / eval | 3,606 / 745 |
| Excluded missing-anchor questions | 4 |
| Removed train duplicates, eval kept | 4 |
| Total exclusions | 8 |
| Restored/generated chunks | 0 |
| Preserved corpus chunks | 7,908 |
| Derived binary qrels | 4,351 |
| Independently verified graded qrels | 0 |

Exact/normalized ID and same-page chunk-index lookup found no recoverable IDs
in the complete pinned corpus. The affected tutorial page has index 0 only; the
webhook page has indices 0–11, not 16. The upstream producer cause is unknown;
a release inconsistency is established, not a proven scraper/chunker bug. No
newer live page, alternative version or LLM-generated text was substituted.

All four duplicate questions were inspected together with both answers and
anchors. Their factual content agrees (including expanded answer wording and
active-context/current-context phrasing). Eval records were retained; four
train records were excluded. No conflicts were found in these four pairs.
Decisions, rationales and source/evidence fingerprints are in
`configs/data/dev_v1_review.json`. This is assistant inspection, not expert
annotation or an inter-annotator agreement measurement.

Retained query IDs and all chunk IDs/text are unchanged. `query_lineage.jsonl`
contains all original/final IDs, original sorted-JSON record hashes, canonical
record hashes and exclusion reasons. `chunk_lineage.jsonl` preserves chunk
IDs/text hashes; exact raw byte hashes are in source/preparation manifests.
`excluded_queries.jsonl` retains the eight full excluded records. Investigation,
duplicate review, empty conflict report and statistics are saved alongside data.
Documents are explicitly labeled reconstructions of the released chunks;
offsets refer to reconstructed text, not original web page bytes.

`binary_pilot` has exactly one source_chunk positive (`relevance=1`) per query,
`status=source_anchor`, `independently_verified=false`, null evidence span and
no expert claim. Other pairs remain absent/unjudged. During future pilot metric
calculation only, unjudged results contribute numerical 0. This can underrate
alternative correct evidence; it measures supplied-anchor recovery. It is not
graded or exhaustive relevance. Binary positive threshold is >=1 in this mode;
`graded_research` retains 0–3, verified evidence and threshold >=2. Mode mixing
is rejected. See [SCHEMAS.md](SCHEMAS.md).

Upstream chunks are preserved for this source-anchor pilot. The confirmatory
512/64 chunking proposal remains unresolved; no rechunking was performed.
The dataset release date is not a tokenizer/model revision.

## Sampling, repeated audit and limitations

The pilot is 200 cleaned train queries, seed 42, one query per source page.
Independent Best Fixed selection uses 745 validation queries from disjoint page
groups. Provisional query-only categories are comparison 40, conceptual 42,
exact identifier 42, procedure 40 and troubleshooting 36. Distinct-page
constraints limited the last quota; residual slots were filled deterministically.
These are heuristic hints, not expert category labels. Sampling used no answer
text or strategy score. IDs and selection metadata are stored under `pilot/`.

Repeated binary audit/import passed with no normalized-question or source-page
intersections across train/eval. A fresh complete preparation reproduced 16
data/specification files exactly. One duplicate family remains within train on
one page; the pilot cannot select both. The shared corpus has 68 duplicate
chunk-text groups. Broader semantic/version dependence is not ruled out;
page separation alone does not establish full statistical independence.

48 tests, lint and format checks passed. Test remains sealed. No model,
training, Oracle metric, confidence interval or latency measurement was run.
The 200 source-seed annotation rows have blank grades; actual Top-5 pooling
awaits real four-strategy rankings. See [DEV_V1_REPORT.md](DEV_V1_REPORT.md) and
[DEV_V1_REPORT.json](DEV_V1_REPORT.json) for commands, results and fingerprints.

Before confirmatory evaluation, independently review graded evidence and
paraphrase/version groups, resolve metric/chunking conflicts and obtain the
required freeze/test approval. This binary pilot cannot finally confirm the
thesis hypothesis. The next task is retrieval implementation/execution.


## Stage 3 execution update — 27 December 2026

The preparation-only status above is historical. The user separately authorized
stages 2 and 3. Raw and all 25 prepared output hashes remain unchanged. The full
Binary Pilot Oracle completed with 745 independent validation-selection queries
and 200 pilot train queries; all 3780 query/strategy cells succeeded. Best Fixed
was Hybrid + Rerank, frozen before pilot. Pilot Oracle nDCG@5=0.887669,
Fixed=0.814674, Gap=0.072995, paired 95% CI [0.048983, 0.099089], 2000 source-group
bootstrap replicates. These are binary incomplete unverified-anchor results.

Top-5 union + source anchor produced **2027** blank annotation pairs. No expert
judgment or LLM annotation was added. Research gate: **HOLD for verified pool**;
router training and test remain outside scope. 75 tests and independent offline
rank-based verification passed. Full protocol, matrix, latency and limits:
[STAGE3_PROTOCOL.md](../oracle/STAGE3_PROTOCOL.md) and
[STAGE3_REPORT.md](../oracle/STAGE3_REPORT.md). The immutable preparation version
was not rewritten with execution metadata; current execution has its own plan.
