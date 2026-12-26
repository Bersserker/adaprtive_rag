# Stage 1 data contracts

Canonical tables use UTF-8 JSONL: one object per line, no blank rows. Metadata
uses JSON. Schema version 1. Runtime validation is implemented in
`src/adaptive_rag/data/validate.py`; no database or ML framework is required.

| Table | Required fields and rules |
|---|---|
| `documents.jsonl` | `doc_id`, `source_url`, `revision`, `text`, `representation`; stable nonempty IDs; imported document text is a labeled reconstruction of upstream chunks |
| `chunks.jsonl` | `chunk_id`, `doc_id`, `section_path` (list), `char_start`, `char_end`, `text`, `text_hash`; document exists, SHA-256 matches text, offsets reproduce chunk exactly |
| `queries.jsonl` | `query_id`, `query_text`, `split`, `source_group`, `query_type`, `reference_answer`; only train/validation; nullable answer/type, unreviewed type explicitly null |
| `qrels.jsonl` | `query_id`, `chunk_id`, `relevance`, `evidence_span`, `annotation_source`, `status`; known query/chunk, unique pair, integer grade 0–3, mode-dependent status and scale; see relevance modes below |
| `evidence_candidates.jsonl` | `query_id`, `chunk_id`, `annotation_source`, `status=unverified`; no relevance field; query source group must match anchor document |
| `split_manifest.json` | `schema_version`, `scope=development_only`, `synthetic` boolean, `splits` mapping; each query exactly once, manifest/table agreement; reject test membership before opening any tables |
| `corpus_manifest.json` | Source/revision/license/attribution, per-source-file URLs/sizes/SHA-256, chunking and offset convention |
| `run_manifest.json` | Stage, timestamp, Python/Git/dirty state, source revision, resolved config, seed, no-model declaration, validation state, output hashes |

Offsets are half-open Python Unicode code-point offsets `[char_start,char_end)`.
Qrel evidence offsets are local to the referenced chunk and include matching
`text`; positive graded_research labels require a nonempty evidence span. Explicit grade 0 may
have null evidence. Unjudged pairs have **no qrel row**. An empty qrels file
therefore means no verified judgments, not universal irrelevance.

`query_type` values follow the draft protocol: `exact_technical_identifier`,
`conceptual`, `procedure_or_configuration`, `troubleshooting`,
`comparison_or_multi_section`. Upstream `page_kind` is retained as metadata,
never relabeled as query type. Group IDs and reference answers are offline
annotation metadata, not permissible future query-only router inputs.

Stable IDs are upstream IDs within the immutable dataset revision; no IDs are
regenerated from enumeration order. Chunk text hashes identify exact repeats.
An amended/rechunked dataset requires a separate version and an explicit ID/
evidence mapping, not edits to downloaded source files.

Checks cover duplicate IDs/qrel pairs, missing references, invalid grades,
evidence and document offsets, source-group separation, NFKC/casefold/whitespace
query duplicates, and split membership. Exact checks do not detect all semantic
paraphrases. The raw audit checks the original files before canonical import and
records failures without excluding rows. Schema success is not confirmatory scientific
acceptance: `scientific_ready` remains false during this draft-protocol stage.

Document-level judgments are not accepted as chunk IDs. If a future source has
document qrels, preserve a separate document-level schema or independently
annotate/remap exact evidence chunks; never duplicate a document judgment across
all of its chunks.


## Explicit relevance modes and version provenance

`graded_research` is the default: integer grades 0–3, verified judgments,
positive evidence spans and binary threshold >=2. The original strict raw audit
still fails and is not overridden by cleanup approval.

`binary_pilot` requires `evaluation_mode=binary_pilot` and
`qrels_scope=pilot_oracle_only` in the split manifest. Exactly one grade-1
source_chunk qrel is required per query, status source_anchor, annotation_source
upstream_source_chunk_anchor, independently_verified false. Evidence span is
null, not fabricated. Binary threshold is >=1. Other pairs remain absent;
future pilot metrics score unjudged pairs as 0 without declaring them judged.
Validating this dataset in graded mode fails. `judged_queries=0` records the lack
of independently verified labels; source_anchor_positive_queries counts derived
positives. pilot_data_ready is distinct from confirmatory scientific_ready.

`query_lineage.jsonl` maps every original ID to its unchanged retained ID or null
exclusion, source_chunk mapping, canonical sorted-JSON upstream row hash and
final canonical-record hash. Raw byte hashes are separate. Chunk lineage records
all source/final chunk IDs and text hashes. Excluded full records, missing-anchor
investigation, duplicate decisions and an empty conflict report remain local.

`pilot/` holds train pilot queries/qrels, separate validation queries/qrels for
Best Fixed, selection manifest and pilot specification. `preparation_manifest.json`
fingerprints original files, review/specification, producer code and all outputs.
Repeated import verifies these hashes without overwriting. Fresh output folders
reproduce data and sample bytes. Runtime timestamps are provenance, not part of
the deterministic content comparison.
