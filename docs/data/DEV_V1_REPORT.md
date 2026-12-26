# dev_v1 preparation report

26 December 2026. Cleanup, import, sampling and annotation preparation only.
**Binary-pilot data passed; retrieval/Oracle execution was not performed.**

| Population / change | Count |
|---|---:|
| Original train / eval | 3,614 / 745 |
| Original total | 4,359 |
| Missing-anchor exclusions | 4 |
| Train duplicates removed, eval kept | 4 |
| Total exclusions | 8 |
| Chunks restored or generated | 0 |
| Conflicting annotations in four reviewed pairs | 0 |
| Final train / eval | 3,606 / 745 |
| Final total / binary qrels | 4,351 |
| Corpus chunks preserved | 7,908 |
| Pilot queries / distinct train source pages | 200 / 200 |
| Independent validation queries for Best Fixed | 745 |

Original files and hashes are unchanged. Exact/normalized ID and page-index
checks could not recover the four missing chunks from the pinned release.
Their upstream producer cause is unknown. All four duplicate meanings/answers
agree; eval records and their formatting/anchors are preserved. No LLM content
or expert labels were created.

Data lives in ignored `data/processed/dev_v1/`: canonical tables, ID/hash
lineage, excluded original records, decision reports, manifests and pilot files.
Review decisions are in `configs/data/dev_v1_review.json`. A complete rerun in a
separate temporary directory reproduced 16 data/specification files exactly.
Binary audit/import passed. Original strict audit/import still fail on release
defects; graded validation rejects binary mode. **48 tests**, lint and format
checks passed. See [DEV_V1_REPORT.json](DEV_V1_REPORT.json) for exact commands,
exit codes, hashes and repeated-audit output.

Sampling uses seed 42, train only and one query per source page. Provisional
query-only categories: comparison 40, conceptual 42, exact identifier 42,
procedure 40, troubleshooting 36. Scarce distinct troubleshooting page groups
prevented its full quota; remaining slots were filled deterministically.
Categories are heuristic, not expert annotation. No answer or retrieval score
was used for sampling.

Best Fixed will be selected by mean validation nDCG@5, with ties in the existing
BM25/dense/hybrid RRF/hybrid rerank order, then frozen before pilot scoring:

```text
Oracle Score = mean_q max_s nDCG@5(q,s)
Best Fixed Score = mean_q nDCG@5(q, validation_selected_strategy)
Oracle Gap = Oracle Score - Best Fixed Score
```

The separate pilot specification covers Recall@1/5/10, MRR@10, nDCG@5,
Oracle/Fixed/Gap, paired percentile bootstrap (2,000 replicates, source-page
groups, 95%, seed 42) and real retrieval latency p50/p95 including query
embedding/reranking under the same device/cache/batch/warmup regime. The CI is
conditional on frozen validation selection. No metric, CI or latency exists yet.

Source-anchor positives are unverified and incomplete. Other pairs stay
unjudged; standard pilot metrics will score them as 0, possibly penalizing
correct alternatives. Grade 1 is positive only in binary_pilot; graded research
keeps 0–3 and threshold >=2. One within-train duplicate family remains on one
page and cannot appear twice in the pilot. The shared corpus has 68 duplicate
chunk-text groups. Broader semantic/version dependence and expert evidence
verification remain unresolved. Test is untouched. Pilot results cannot finally
confirm the thesis hypothesis.

Pooling includes 200 source-seed rows with blank relevance and an empty full-pool
template. Implemented pooling unions four real Top-5 rankings, deduplicates IDs,
adds source_chunk and writes blank 0–3 fields with separate origins. No real
full pool or automatic LLM judgment was produced.

Reproduce/check prepared inputs now:

```bash
make prepare-dev
make audit-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1
make import-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1
make data-gate MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1
make pilot-plan
# Fresh reconstruction without overwriting dev_v1:
make prepare-dev DEV_DIR=data/processed/dev_v1_reproduced
```

Next task: retrieval implementation/execution (stage 2), then exploratory Oracle
(stage 3). No retrieval/Oracle execution CLI exists yet; make pilot-plan only
shows its specification. Once real rankings exist:

```bash
make pool-pilot RANKINGS=artifacts/runs/pilot/rankings.jsonl
```
