# Adaptive Retrieval Strategy Selection for Technical Documentation RAG

**Master's thesis working repository — English-language research materials**

**Working title:** *Development of a Method for Adaptive Retrieval Strategy Selection in RAG Systems for Technical Documentation*

**README updated:** 27 December 2026. **Manuscript version:** 22 December 2026.
**Status:** Approved dev_v1 cleanup/import and 200-query binary-pilot preparation
complete. **Stage 2 complete:** model preparation and all four real retrieval
pipelines passed the CUDA smoke. **Stage 3 complete:** Binary Pilot Oracle
passed execution and independent checks; exploratory Gap=0.072995,
95% CI [0.048983, 0.099089]. Research gate: **HOLD for verified pool annotation**.
See [the report](docs/oracle/STAGE3_REPORT.md) and
[the registered protocol](docs/oracle/STAGE3_PROTOCOL.md).
See [the stage 2 report](docs/retrieval/STAGE2_REPORT.md).

**Implementation update (26 December 2026):** Stage 1 source audit found four
missing train anchors and four duplicate-question families crossing train/eval.
User-approved cleanup excluded eight train records and preserved eval; see
[the dev_v1 report](docs/data/DEV_V1_REPORT.md). Original files remain unchanged.
See [the dataset card](docs/data/DATA_CARD.md) and [raw audit](docs/data/RAW_AUDIT.json).
See [the implementation research plan](docs/RESEARCH_PLAN.md),
[progress and checks](docs/PROGRESS.md), [resources](docs/RESOURCES.md), and
[repository layout](docs/REPOSITORY_MAP.md). The draft specification in
`oracl/PROTOCOL.yaml` proposes nDCG@5 and p95 latency; this differs from the
earlier Recall@5 / mean-latency hypothesis below and requires agreement before
experiments. Neither specification is frozen. Only the pinned corpus, train/eval
and license were downloaded (13,018,668 bytes). No model, test or judge-label
file was downloaded and no router was trained. Stage 2 subsequently ran a
synthetic four-pipeline smoke and a five-query real BM25 engineering check.

## Repository structure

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
│   ├── retrieval/                  # Stage 2 report, runs summary and resource plan
│   ├── oracle/                     # Stage 3 protocol, registered plan and results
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
│   ├── retrieval/                  # Real/fixture configs and pinned model allowlist
│   └── evaluation/pilot_binary.json # Separate exploratory binary-pilot specification
├── src/adaptive_rag/
│   ├── data/                       # Source, cleanup, lineage, sampling, audit/import, pooling
│   ├── retrieval/                  # Four pipelines, model adapters, caches and run CLI
│   ├── evaluation/                 # Binary metrics, grouped bootstrap and Pilot Oracle
│   └── cli/                        # python -m adaptive_rag.cli
├── scripts/report_stage3.py         # Independent offline checks and curated report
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

| File | Purpose |
|---|---|
| [thesis/introduction.md](thesis/introduction.md) | Draft introduction, objectives, hypothesis and methods. |
| [thesis/chapter_1.md](thesis/chapter_1.md) | Literature-based Chapter 1, sections 1.1–1.3. |
| [thesis/references.bib](thesis/references.bib) | Bibliographic records matching citation keys. |
| [research/literature_matrix.md](research/literature_matrix.md) | Comparison of 15 references and full-text evidence notes. |
| [research/research_gaps.md](research/research_gaps.md) | Candidate gap, research questions and novelty caveats. |
| [research/bibliography_verification.md](research/bibliography_verification.md) | Source verification and unresolved issues. |
| [research/research_plan.md](research/research_plan.md) | Earlier January–May 2027 calendar and provisional hypothesis. |
| [research/review_report.md](research/review_report.md) | Historical manuscript review and supervisor questions. |
| [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) | Current implementation plan, acceptance gates and protocol conflicts. |
| [CODEX_TASK.md](CODEX_TASK.md) | Manuscript editing instructions; separate from staged experiment work. |

Edit the working copies in `thesis/`, `research/` and `docs/`. Historical imports
in `archive/imports/` are retained for comparison and should not receive routine
edits. Original Word documents are preserved byte-for-byte in `docs/originals/`.
Paths in `CODEX_TASK.md` now match the working layout. Relocations and SHA-256
checks are recorded in [REORGANIZATION.json](docs/REORGANIZATION.json).

Data preparation and four retrieval pipelines are implemented; routing and
generation remain future work listed in [REPOSITORY_MAP.md](docs/REPOSITORY_MAP.md).
Raw data, processed tables, splits, generated artifacts, environments, weights
and secrets are excluded by `.gitignore`. Curated provenance reports in
`docs/data/` and small synthetic fixtures are trackable. Empty `notebooks/` is
not preserved by Git. dev_v1 is a binary-pilot version; no verified graded
research dataset or Oracle result is claimed.

## Stage 1 commands

Run from the repository root with Python 3.12 and uv available:

```bash
make help                 # Default target; no downloads
make setup                # Install locked pytest/ruff and this package into .venv
make stage1-smoke         # Lint, format check, current tests and synthetic data smoke
make run                  # Synthetic smoke only; no setup or network needed
make data-plan            # Offline file allowlist, fixed revision and byte budget
make verify-source        # Network: verify pinned repository metadata only
make download-artifacts   # Network: LICENSE, corpus, train/eval; reuses verified files
make audit-data           # Offline: full raw development integrity/leakage audit
make import-data          # Strict import into a fresh output directory
```

The default `make audit-data`, `make import-data` and `make stage1` still fail
on the original raw-source defects. Strict checks were preserved; the current
raw audit is `artifacts/reports/audit_graded_research.json`. The historical
snapshot remains in `docs/data/RAW_AUDIT.json`.

The approved corrected version uses an explicit separate mode:

```bash
make prepare-dev          # Create dev_v1, or verify its immutable existing contents
make audit-dev            # Alias for corrected binary audit
make import-dev           # Alias for corrected binary import/reverification
make pilot-plan           # Display future experiment specification; no model execution
# Equivalent explicit commands:
make audit-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1
make import-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1
make data-gate MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1
# Reconstruct independently without overwriting dev_v1:
make prepare-dev DEV_DIR=data/processed/dev_v1_reproduced
```

All corrected-mode checks passed. Original train/eval were 3614/745; final
train/eval are **3606/745**, with **4351 binary source-anchor qrels**. Four
missing-anchor questions and four confirmed train duplicates were excluded;
eval is unchanged. No chunks were restored or generated. The pilot has 200
train queries, seed 42, distinct page groups; Best Fixed selection uses separate
validation data. Provisional type hints are query-only, not expert categories.

Binary positives have grade 1 and source_anchor status; all other pairs remain
unjudged in storage and will numerically score 0 only for pilot metrics. This
incomplete anchor-only evaluation cannot finally confirm the thesis hypothesis.
`graded_research` retains verified grades 0–3 and binary threshold >=2. Attempting
to validate binary data as graded fails. A pilot data-ready flag does not authorize
model execution, routing training or test access.

Top-5 pooling is implemented for later actual rankings, not run now:

```bash
make pool-pilot RANKINGS=artifacts/runs/pilot/rankings.jsonl
```

It requires every pilot query × four strategies, merges/deduplicates Top-5,
adds source_chunk and leaves 0–3 relevance fields blank. Current preparation
contains 200 blank source-seed rows and a header-only full-pool template.
See [ANNOTATION_PLAN.md](docs/data/ANNOTATION_PLAN.md) and
[DEV_V1_REPORT.md](docs/data/DEV_V1_REPORT.md).

Downloads still use four reviewed files from an immutable commit, enforce a
20 MiB maximum budget, verify sizes/digests, remove interrupted temporary files,
and refuse to overwrite corrupt data. Test/judge files and models are excluded.
`.env.example` documents overrides; Make does not source `.env`. No new download,
model run, Oracle metric, confidence interval or latency measurement was performed
in the dev_v1 iteration. Stage 2 subsequently added the separate retrieval CLI described below.

## Stage 2 commands and current result

```bash
make check                  # Ruff, formatting and 66 tests currently pass
make retrieval-smoke        # Four strategies; synthetic model test doubles
make retrieval-bm25-smoke    # Real BM25: 7908 shared chunks, five pilot queries
make model-plan             # Offline pinned model allowlist and exact file sizes
# User approved approximately 7.75 GB total downloads on 27 December 2026:
make prepare-models APPROVED_MODEL_BYTES=4586557909 # Build + runtime + pinned weights
# Individual steps:
make build                  # Build wheel and source distribution in dist/
make setup-models           # Optional torch/transformers runtime, ~3.17 GB wheels
make download-models APPROVED_MODEL_BYTES=4586557909  # ~4.59 GB model files
make retrieval-neural-smoke # Four real strategies; local weights only
make stage2                # Complete stage checks; passed with installed local weights
```

Both pinned BGE models and the optional runtime are installed after the user
approved approximately 7.75 GB of downloads. `make stage2` passed: audit, 66
tests, fixture smoke and real four-strategy CUDA smoke on 7908 shared chunks and
five pilot queries (20 ranking cells, no errors). The fixture check uses explicit
test doubles; actual BGE results are saved in the separate real-run artifacts.
Each smoke is limited to five queries and saves rankings, timings, provenance
and errors. No Oracle metrics, full pilot, router training or test access occurred during
stage 2; the separately authorized stage 3 result is described below.
See [the report](docs/retrieval/STAGE2_REPORT.md) for formulas, model revisions,
actual outcomes, resource estimates and remaining acceptance checks.

## Stage 3: Binary Pilot Oracle

The fixed [protocol](docs/oracle/STAGE3_PROTOCOL.md) and
[registered plan](docs/oracle/STAGE3_PLAN.json) specify 745 validation queries for
independent Best Fixed selection and 200 train pilot queries for Oracle/Gap.
Source-page groups do not overlap. The original source-anchor labels remain
binary/unverified, with unjudged pairs counted as 0 only for pilot metrics.
The confirmatory protocol remains draft; no router or test access is authorized.

```bash
make stage3-plan             # Register/check immutable protocol/code/data membership
make stage3                  # Real local inference, selection first, then pilot
make stage3-report STAGE3_RUN=artifacts/runs/stage3/<run_id>  # Offline checks/report
```

The run saves complete rankings/metrics, online timings, the frozen validation
choice, 2000 paired group-bootstrap replicates and a blank Top-5 annotation pool.
Errors fail the run rather than substituting zero scores. The [detailed report](docs/oracle/STAGE3_REPORT.md) records 2980 selection and
800 pilot cells, zero errors and 75 passing tests. Best Fixed is Hybrid + Rerank
(selected on validation). Pilot Oracle=0.887669; Fixed=0.814674; Gap=0.072995,
paired 95% CI [0.048983, 0.099089], 2000 replicates. The numerical signal passes;
binary unverified anchors require a **HOLD before router training**.

The blank annotation pool has 2027 query/chunk pairs. All five retrieval metrics,
query-type analysis, real p50/p95 and remaining limits are in the report.
[The pilot matrix](docs/oracle/PILOT_MATRIX.csv) contains all 800 cells; full local
artifacts are under `artifacts/runs/stage3/stage3-1798322390567674881-a0862018/`.

## Scope

Four initial retrieval strategies: **BM25**, **Dense**, **Hybrid**, **Hybrid + Reranking**. A common structure-aware chunking baseline is fixed. The early **oracle experiment** is a research prerequisite, not a result that has already been obtained.

The proposed primary target is an absolute **Recall@5 gain of 0.03** relative to the validation-selected best fixed strategy with no more than a **20%** increase in mean retrieval-stage latency including routing overhead. These are **provisional** thresholds.

## Citations

Run the following command from the repository root. The manuscript and bibliography
are adjacent in `thesis/`; the import archive is preserved in `archive/imports/`.

The thesis uses Pandoc-style Markdown citations such as `[@jeong2024adaptive]` and the matching `references.bib`. A bibliography can be rendered with Pandoc after a suitable CSL citation style is chosen. Markdown files remain readable without Pandoc.

Example, if Pandoc and a compatible PDF/Word engine are already available:

```bash
pandoc thesis/chapter_1.md --citeproc --bibliography=thesis/references.bib -o /tmp/chapter_1.html
```

HTML output is an optional local check, not an accepted thesis formatting standard.

## Scientific integrity

- Targeted primary-source checks and close-paper full-text inspection are logged, with unresolved metadata, table-audit, and reproduction issues. This is **not a completed systematic review**.
- Chapter content does not claim results from unperformed thesis experiments.
- The 2026 studies on adaptive hybrid retrieval, retriever–generator routing, and technical-document structure must be addressed before any novelty claim.
- Check references against institution-specific requirements before submission.

## Immediate next work

Review [the review report](research/review_report.md) and the revised manuscripts
with the supervisor. Read [PROGRESS.md](docs/PROGRESS.md) before resuming work.
dev_v1 preparation and stages 2–3 are complete. The exploratory binary Oracle
signal is positive, but the research gate is HOLD until the pooled evidence has
independent graded review and the confirmatory protocol is reconciled. The 2027
pooled pairs have blank grades; do not train a router or open test from this
result alone. See [the stage 3 report](docs/oracle/STAGE3_REPORT.md). Final research
still requires verified evidence, semantic/version audit and explicit freeze/test
approval.

## Stage 3.1: independent graded annotation preparation

Stage 3.1 is complete: extended offline Pilot analysis, a blinded 2027-pair
annotation package, disjoint calibration/audit subsets, local Streamlit app,
local-only LLM draft module, agreement tools and a separate Graded Oracle
protocol. **96 tests pass**; original stage-3 registered files and artifacts
are unchanged. Human grades and Graded Oracle results do not yet exist; research
HOLD remains. No stage 4, test or bulk LLM annotation was run.

```bash
make annotation-setup  # separate optional environment; stage-3 uv.lock unchanged
make annotation-app    # local manual annotation, http://127.0.0.1:8501
make stage31-check     # offline tests and original-artifact verification
```

See [the stage 3.1 report](docs/annotation/STAGE31_REPORT.md),
[launch and annotation workflow](docs/annotation/README.md),
[annotator guidelines](docs/data/ANNOTATION_GUIDELINES.md),
[extended Pilot analysis](docs/annotation/pilot_extended/PILOT_EXTENDED_REPORT.md),
and [the future Graded Oracle protocol](docs/oracle/GRADED_ORACLE_PROTOCOL.md).
