# Repository layout and artifact contracts

Updated 27 December 2026. dev_v1 data preparation is complete. Stage 2 now
implements the four retrieval strategies, caches, model guards and run manifests.
The user approved downloads; both pinned BGE models are local. `make stage2`
passed audit, 66 tests and fixture/real four-strategy CUDA smoke. Stage 2 is
complete. Stage 3 binary Oracle completed: 2980 selection + 800 pilot cells,
75 tests and independent arithmetic checks passed. Gap=0.072995 with positive
95% CI; HOLD for verified annotation. Stages 4–6 have not started. The confirmatory protocol
remains draft. See `retrieval/STAGE2_REPORT.md` and `PROGRESS.md`.

## Present layout

```text
adaprive_rag_research/
├── README.md
├── AGENTS.md                       # Entry point for repository agents
├── CODEX_TASK.md                   # Manuscript editing task
├── Makefile                        # Setup, smoke, downloads, audit and import
├── pyproject.toml                  # NumPy runtime; optional torch/transformers
├── uv.lock                         # Locked core/dev and optional neural dependencies
├── .python-version
├── .gitignore
├── .env.example
├── thesis/                         # Working manuscript and bibliography
│   ├── introduction.md
│   ├── chapter_1.md
│   └── references.bib
├── research/                       # Literature review and research notes
│   ├── research_plan.md            # Earlier calendar and provisional hypothesis
│   ├── literature_matrix.md
│   ├── research_gaps.md
│   ├── bibliography_verification.md
│   └── review_report.md
├── docs/                           # Current engineering and experiment planning
│   ├── RESEARCH_PLAN.md            # Stage gates and protocol conflicts
│   ├── PROGRESS.md                 # Work log and actual checks
│   ├── RESOURCES.md                # Hardware, dependencies, resource needs
│   ├── REPOSITORY_MAP.md           # Layout and future artifact contracts
│   ├── STAGE0_INVENTORY.json        # Environment snapshot and CUDA recheck
│   ├── REORGANIZATION.json         # File relocation map and content hashes
│   ├── data/                       # Dataset card, schemas, review plan and audit
│   │   ├── DATA_CARD.md
│   │   ├── SCHEMAS.md
│   │   ├── ANNOTATION_PLAN.md
│   │   ├── SOURCE_VERIFICATION.json
│   │   ├── SOURCE_MANIFEST.json
│   │   ├── RAW_AUDIT.json
│   │   ├── STAGE1_RUN.json          # Historical initial source audit
│   │   ├── DEV_V1_REPORT.md
│   │   └── DEV_V1_REPORT.json
│   ├── retrieval/                  # Stage 2 report and resource estimates
│   ├── oracle/                     # Stage 3 protocol, plan, curated results
│   └── originals/                  # Original topic justification and plan (.docx)
├── oracl/                          # Stage instructions and proposed protocol
│   ├── AGENTS.md
│   ├── PROMPT.md
│   ├── PROTOCOL.yaml
│   └── RUNBOOK.md
├── archive/                        # Historical inputs; not working copies
│   ├── README.md
│   └── imports/
│       ├── adaptive_rag_thesis_md_bundle.zip
│       └── adaptive_rag_thesis_md_bundle/
│           └── adaptive_rag_thesis/ # Preserved extracted snapshot
├── configs/
│   ├── data/k8s_docs.json           # Pinned source, hashes and budget
│   ├── data/dev_v1_review.json      # Reviewed duplicate decisions and fingerprints
│   ├── retrieval/                  # Shared settings, fixture config, pinned models
│   └── evaluation/pilot_binary.json # Separate exploratory binary-pilot specification
├── src/adaptive_rag/
│   ├── data/                       # Source, cleanup, lineage, sampling, audit/import, pooling
│   ├── retrieval/                  # Four pipelines, caches, adapters and run CLI
│   ├── evaluation/                 # Metrics, group bootstrap and independent Oracle
│   └── cli/                        # python -m adaptive_rag.cli
├── scripts/report_stage3.py         # Independent offline arithmetic and curation
├── tests/
│   ├── unit/                       # Schemas, leakage, evidence and download guards
│   └── integration/                # Import/CLI checks with authored examples
├── data/
│   ├── fixtures/synthetic/         # Tracked; engineering checks only
│   ├── raw/k8s_docs/                # Ignored; immutable corpus/train/eval/license
│   └── processed/dev_v1/           # Ignored; prepared binary pilot and provenance
│       ├── documents.jsonl, chunks.jsonl, queries.jsonl, qrels.jsonl
│       ├── query_lineage.jsonl, chunk_lineage.jsonl, excluded_queries.jsonl
│       ├── cleaning_summary.json, preparation_manifest.json
│       ├── pilot/                  # 200 train queries/qrels; independent validation
│       └── annotation/             # Blank source seeds and pooling template
├── artifacts/                      # Ignored; local audit and smoke reports
└── notebooks/                      # Reserved; currently empty
```

Working manuscripts and research notes remain in `thesis/` and `research/`;
originals/import snapshots remain preserved in `docs/originals/` and `archive/`.
Root `AGENTS.md` points to the methodology in `oracl/`. `CODEX_TASK.md` is only
the manuscript editing task. Current implementation planning is in `docs/`;
the older research calendar/hypothesis is in `research/research_plan.md`.

Stage 1 implemented a standard-library runtime package, a pinned source config,
bounded downloads, raw-source audit, strict importer, canonical validation and
CLI. `Makefile` provides runnable targets; `pyproject.toml` and `uv.lock` describe
the tested lightweight environment. The ten-query synthetic fixture is tracked
separately. Actual raw corpus/train/eval and run reports are local ignored files.
The initial raw import did not publish `data/processed/k8s_docs_dev/`.
The later approved `data/processed/dev_v1/` contains corrected canonical data,
binary qrels, original/final lineage, excluded records, pilot sampling and blank
annotation preparation; it remains ignored by Git. No model/index/retrieval/router modules were implemented.

Curated metadata/audit snapshots in `docs/data/` are trackable; raw/private data
and generated artifacts are not. `docs/REORGANIZATION.json` and earlier stage 0
inventory/logs preserve old locations as historical provenance. `notebooks/` is
still empty and is not preserved by Git.

## Future implementation, only when authorized

- Graded-data continuation: independent query taxonomy/evidence review, broader
  paraphrase/version grouping and genuine graded qrels. Binary cleanup, source
  manifests, lineage, pilot split and pooling preparation are already implemented.
- Stage 2: retrieval configs, `src/adaptive_rag/retrieval/`, shared chunking/model
  settings, indexes, meaningful retrieval/metric tests, four-strategy smoke.
- Stage 3: `evaluation/`, complete development quality matrix and grouped CI.
- Stage 4: router configs and `routing/`, query-only models and inference checks.
- Stage 5: approved freeze/test record and optional frozen `generation/` interface.
- Local `data/processed/`, `data/splits/`, `artifacts/indexes/`, `artifacts/runs/`,
  `artifacts/models/` are created only when needed and remain ignored.

Use JSONL/JSON/CSV initially. FAISS, pandas, pyarrow and orchestration libraries
remain optional; no vector database or API/UI is needed. The implemented
stage 1 table contract is documented in `data/SCHEMAS.md`.

## Planned artifact schemas

| Artifact | Minimum fields / checks |
|---|---|
| Source manifest | URL, license, revision, retrieval timestamp, file path, byte size, SHA-256; no private text or credentials in Git |
| Documents | `doc_id`, `source_url`, `revision`, `text`; stable IDs scoped to revision |
| Chunks | `chunk_id`, `doc_id`, `section_path`, `char_start`, `char_end`, `text`, `text_hash`; offset/tokenizer convention documented |
| Queries | `query_id`, `query_text`, `split`, `source_group`, `query_type`, nullable `reference_answer`; paraphrase/version families grouped |
| Qrels | `query_id`, `chunk_id` (or explicitly separate document ID schema), `relevance`, `evidence_span`, `annotation_source`, `status`; grades 0–3, unknown distinct from 0 |
| Split manifest | Schema/version, grouping rule, seed, source hashes and dev membership; sealed test membership/content handled separately |
| Rankings JSONL | `run_id`, `query_id`, `strategy_id`, ordered items (`chunk_id`, rank, score); deterministic ties, no repeated chunk IDs |
| Quality matrix CSV/JSONL | `run_id`, `query_id`, `strategy_id`, eligibility/status, nDCG@5, Recall@k, MRR@k, ranking reference, error reference; exactly four valid cells per eligible query |
| Timing records | Run/query/strategy or policy, repetition, device/cache/batch, measured milliseconds, online vs replay designation; no offline estimate labeled online |
| Run manifest | Resolved config and hash, source/data hashes, model revisions, seed, Git commit and dirty status, dependency snapshot, hardware, start/end timestamps, output paths/hashes, failures |
| Freeze record | User-confirmed protocol, config/data/model hashes, test plan, timestamp and confirmation provenance; stage 0 input hashes do not constitute freeze |

Index/cache keys must cover source and chunk hashes, tokenizer/chunking,
embedding revision, normalization/dtype, backend parameters and code version.
Record batch/device settings as applicable. Never reuse an incompatible cache
just because its path exists. Large artifacts stay local; share selected reports
only after checking provenance and licensing. A run must exit nonzero on errors.

## Stage 3.1 addition (27 December 2026)

- `src/adaptive_rag/annotation/`: offline Pilot analysis, blinded preparation,
  revisioned separate judgment stores, Streamlit app, loopback-only LLM drafts,
  agreement/disagreement tools and explicit CLI. No retrieval/training invocation.
- `requirements/annotation{,.lock}.txt`, `.venv-annotation/` (ignored): independent
  optional runtime; registered stage-3 `uv.lock` remains unchanged.
- `configs/annotation/local_llm.example.json`: local server configuration template;
  no real LLM annotation run performed.
- `docs/annotation/`: stage 3.1 report, commands, extended Pilot tables/JSON/CSV,
  package manifest, verification and loopback server smoke.
- `docs/data/ANNOTATION_GUIDELINES.md`: evidence-based 0–3 human rubric.
- `docs/oracle/GRADED_ORACLE_PROTOCOL.md`: separate future scoring protocol;
  no graded metrics computed and hybrid_rerank comparator remains frozen.
- `artifacts/annotation/stage31/` (ignored): `reviewer/` blinded records and
  calibration/audit/production assignments; `coordinator/` private ID mapping
  and pending disagreement manifest. Future `judgments/{human,llm,adjudicated}/`
  are physically separate; binary qrels remain at the immutable original path.
- `scripts/check_stage31.py`: read-only original-stage-3 and package verification.

Stage 3.1 preparation complete; actual independent judgments are pending.
Research HOLD, sealed test and router-training prohibition remain in force.
