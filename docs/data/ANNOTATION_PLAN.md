# Development annotation and split review

Updated 26 December 2026. User-approved cleanup and binary-pilot preparation
are complete. Expanded graded annotation remains future work; no experts or
agreement scores are claimed.

## Completed decisions

- Raw source revision and four file hashes preserved. Four unrecoverable missing
  anchors were excluded from a separate dev_v1; full original records and reasons
  are retained. No chunks were generated or borrowed from another version.
- Four cross-split duplicate questions/answers/supporting anchors were inspected;
  meanings agree. Eval kept; train copies removed. No conflicts found in these
  four pairs. Review fingerprints prevent silently applying stale decisions.
- The within-train duplicate family remains on one page. Pilot sampling selects
  at most one query from a source page. Broader semantic/version review remains.
- Test remains sealed. A later trusted audit can inspect it only under the
  approved freeze/test workflow, not during development selection.
- Upstream chunks preserved for the source-anchor pilot; original-page offsets
  cannot be reconstructed from concatenated chunks.

## Binary-pilot exception

Each retained query has one source_chunk positive, grade 1, without expert or
verified status. Other pairs are absent/unjudged in storage; pilot metrics will
numerically count unjudged results as 0. This may penalize correct alternatives
and does not create graded qrels. The fixed 200-query/seed-42 train pilot and
745-query disjoint validation set are ready for a later retrieval experiment.

Provisional query-text-only type counts are comparison 40, conceptual 42, exact
identifier 42, procedure/configuration 40, troubleshooting 36. Do not treat these
hints as expert categories or reselect after seeing strategy scores.

## Graded-research rubric proposal

| Grade | Proposed interpretation |
|---|---|
| 0 | Explicitly assessed, irrelevant |
| 1 | Related background, insufficient evidence |
| 2 | Substantial support, possibly needing another section |
| 3 | Direct and sufficient evidence |

Grades 0–3 and binary threshold >=2 belong to graded_research, separately from
binary_pilot. Positive graded judgments require matching evidence spans.
Unknown pairs remain absent. Multi-section support may require multiple chunks.
Store reviewer pseudonym, evidence text/offsets, rubric version, timestamp,
status and adjudication notes outside future router inference inputs.

Category review should check API/CLI identifiers, definitions, procedures/YAML,
logs/failure symptoms, and comparisons/multiple sections. Upstream page kind is
not a query type. Review ambiguous cases rather than inferring labels from IDs.

An annotator should check query/answer/anchor correctness and alternative
support, then an independent reviewer should recheck an agreed sample. Record
actual reviewed counts, time and disagreements; claim agreement only if
measured independently. With one reviewer, state that limitation explicitly.
The eight cleanup cases/families do not constitute a representative expert study.

## Implemented pooling preparation

The local version contains 200 source-seed rows with every relevance field blank
and an empty full-pool CSV template. No real full pool has been fabricated.
After retrieval is separately authorized, provide one ordered ranking per pilot
query and each of BM25, dense, hybrid RRF, hybrid rerank (800 cells in total).
Each ranking must contain at least five distinct known chunk IDs in `items`.

The implemented command takes Top-5 from each, unions/deduplicates chunk_id,
adds source_chunk and writes blank annotation fields. Maximum is 21 candidates
per query. Strategy origins are hidden from the annotation CSV and preserved in
a separate provenance JSON. Missing strategies, duplicate cells and foreign
query/chunk IDs fail. Rows are ordered stably, not by strategy identity.

```bash
make pool-pilot RANKINGS=artifacts/runs/pilot/rankings.jsonl
```

Judge the pool on the 0–3 rubric with evidence and adjudication. Report judged
fraction at k, pooled depth, unjudged counts and category coverage. No automatic
LLM annotation was performed. Binary pilot findings cannot replace expanded
annotation or finally confirm the thesis hypothesis. Router training remains
outside this iteration and requires the later Oracle/annotation gates.


## Actual stage 3 pool — 27 December 2026

Retrieval was separately authorized and completed. The actual blank pool is
`artifacts/runs/stage3/stage3-1798322390567674881-a0862018/annotation_pool.csv`:
**2027 unique query/chunk pairs, 200 pilot queries**, Top-5 of all four strategies
plus the source anchor, deduplicated per query. All relevance/evidence/reviewer
fields remain empty; origins are kept in the separate provenance JSON. No
strategy name or anchor-origin hint is exposed in the annotation CSV.

The numerical binary Oracle gap passes the exploratory threshold, but the
research gate is HOLD. Next work is independent 0–3 relevance and evidence
annotation using the rubric above, adjudication and a documented coverage check;
not automatic LLM labeling or router training. IDs of the largest source-anchor
score gaps and all-strategy nDCG@5-zero cases are in
[REVIEW_CASES.json](../oracle/REVIEW_CASES.json). They are diagnostic selections,
not expert error annotations. See [the report](../oracle/STAGE3_REPORT.md).
