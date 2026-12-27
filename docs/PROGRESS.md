# Adaptive RAG progress log

Current status: stages 1–3 complete. Binary Pilot Oracle: independent validation
selection and full 200-query pilot passed; Gap=0.072995, paired 95% CI
[0.048983, 0.099089]. Numerical signal passes; research gate HOLD for verified
pool annotation. Stages 4–6 not started. See `oracle/STAGE3_REPORT.md`; earlier
entries are historical snapshots.

## 26 December 2026 — stage 0

Status: **stage 0 complete; stages 1–6 not started**. Protocol status: **draft**.
This log records inventory and planning, not scientific results. The user
authorized stage 0 only. No continuation is implied by completing this stage.

### Inputs and initial state

- Read `oracl/AGENTS.md`, `oracl/PROMPT.md`, `oracl/PROTOCOL.yaml` and
  `oracl/RUNBOOK.md`; inspected existing repository documentation, relevant
  manuscript protocol passages, and both Word files in `docs/`.
- Initial HEAD: `16e1f988d5c4d8a06a594f53369d5027588b10a7`
  (`oracl experiment`). Initial untracked paths: `oracl/` and
  `adaptive_rag_thesis_md_bundle/`. No pre-existing tracked changes were listed.
  Existing archive/extracted material and manuscripts preserved.
- No code, data/qrels/splits, project dependency manifest, lockfile, index,
  router, experiment results or test sample found. `src/` and `notebooks/` empty.
- The four `adaptive-rag-*` skills are absent from the session catalog and
  searches of `/home/alex/.codex/skills` and the curated plugin cache. Used the
  explicit fallback methodology from `oracl`; no skill was installed.

### Measurements and limitations

Python 3.12.3 and uv 0.11.7 available. No active virtual environment; `python`
absent, `python3` available. System pip 24.0 and PyYAML 6.0.1 detected; required
ML/testing packages absent in that interpreter. GPU tooling returns an actual
failure (exit 9); device and VRAM are unconfirmed, not assumed zero. No CUDA
compiler or PyTorch detected. CPU: Ryzen 7 5800H, 16 logical CPUs. RAM about
31 GiB total / 26 GiB available; disk about 45 GiB free with `/tmp` on the same
filesystem. Exact outputs and timestamps are in `STAGE0_INVENTORY.json`.

### Decisions and changes

- Preserve existing layout because the repository is not empty. Specify future
  modules and contracts without implementing stages 1–6 or generating empty
  retrieval/router modules.
- Added `RESEARCH_PLAN.md`, `RESOURCES.md`, `REPOSITORY_MAP.md`, this progress
  log and `STAGE0_INVENTORY.json` under `docs/`.
- Added `.gitignore` for environments, credentials, data, artifacts and weights;
  `.env.example` explicitly states that no application consumes it yet.
- Added a short README pointer to stage 0 and the unresolved protocol conflict.
  Existing manuscript/hypothesis text preserved.
- Left all four `oracl` inputs unchanged. Inventory SHA-256 values are source
  fingerprints only; `freeze.frozen_config_hash` remains null.

### Commands and actual outcomes

Commands below summarize commands actually run; no model download or stage CLI
was invoked. Some initial probes were batched, so individual failures are
explicitly retained instead of interpreting the batch's final exit code as success.

| Command / check | Actual outcome |
|---|---|
| `rg --files` with instruction/skill patterns; `find .. -name AGENTS.md -print` | Four `oracl` inputs found; no additional repository AGENTS found |
| `cat oracl/AGENTS.md oracl/PROMPT.md oracl/PROTOCOL.yaml oracl/RUNBOOK.md` | Read all four inputs |
| `git status --short`, `git log -1 --format='%H %s'`, `git ls-files` | Captured baseline commit/tracked state and existing untracked directories |
| `ls -la src notebooks docs oracl` and repository file listing | Empty source/notebooks; original docs and literature artifacts; no dataset or test contents |
| `python --version` | Command missing (shell exit 127) |
| `python3 --version`, `uv --version`, `python3 -m pip --version` | 3.12.3, 0.11.7, pip 24.0 |
| Python `importlib.metadata` probes | Installed/missing packages recorded; no installations/imports of large models |
| `nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv` | Exit 9, driver communication failure; preserved in JSON |
| `nvcc --version` | Command missing (shell exit 127) |
| `free -h`, `free -b`, `df -h . /tmp`, `lscpu`, `du -sh` | Capacity recorded; no empirical model memory/runtime claim |
| Skill-path `find ... -path '*adaptive-rag*' -name SKILL.md` | No matching skills in searched paths; initial optional-path `ls` returned exit 2 for missing directories |
| Standard-library `zipfile`/XML extraction of `docs/*.docx` | Read original topic and approved chapter/calendar structure; no document modified |
| Targeted `rg` over existing plans/manuscripts | Detected Recall@5/mean-latency vs nDCG@5/p95 and control/CI differences |
| `sha256sum oracl/AGENTS.md oracl/PROMPT.md oracl/PROTOCOL.yaml oracl/RUNBOOK.md` | Input fingerprints saved and checked against final files |
| Standard-library inventory writer | Created JSON with raw command results, package state, timestamp, hashes and scope; GPU failure recorded explicitly |

### Stage 0 acceptance checks

Final verification uses the already installed PyYAML and standard library only:
parse the draft, compare all four input SHA-256 values, confirm draft/sealed-test/
null-freeze settings, check documentation cross-references, confirm no experiment
directories have been created, check ignore behavior for synthetic path names,
and run `git diff --check`. These are document/configuration checks, not retrieval
unit tests or a scientific smoke run.

Final result: **PASS** for YAML parsing, four unchanged input hashes, draft/
sealed-test/no-freeze settings, fixed four-strategy pool, all five new planning/
inventory artifacts, local Markdown links, empty `src/` and `notebooks/`, and
absence of stage 1+ data/config/environment/run artifacts. `git diff --check`
returned no whitespace errors. `git check-ignore` matched all six probe paths
for `.env`, raw/processed/split data, model artifacts and safetensors weights;
the probes were names only, not files created or opened. Final status contains
the intended README update and new planning/template files plus the two
pre-existing untracked directories. No experiment tests were run because no
implementation was added; the GPU readiness issue remains unresolved.

### Open issues and next authorized task

1. Reconcile primary quality metric/threshold, mean vs p95 latency, confidence
   rules and controls with the older manuscript; details in `RESEARCH_PLAN.md`.
2. Verify candidate source URL, license, revision, corpus/qrels and splits in
   stage 1. No source was independently verified during stage 0.
3. Agree relevance granularity, unknown-judgment convention, independent grouping,
   pilot minimum/precision, candidate flow, manual review availability, model
   revisions/download sizes and hardware budget before real experiments.
4. Fix generator/scope and final test plan before freeze. Explicit confirmation
   is mandatory before test access; no test queries, answers, qrels or results
   were used in stage 0.

Next task to send to Codex (a task instruction, not an implemented Python CLI):

> Read `oracl/AGENTS.md`, `oracl/PROMPT.md`, `oracl/PROTOCOL.yaml`,
> `oracl/RUNBOOK.md` and `docs/PROGRESS.md`. Execute only stage 1, using
> adaptive-rag-dataset if available. Start with source/license/qrels verification;
> do not download large files or access test data. Preserve draft parameters and
> report unresolved protocol conflicts before real-data evaluation.

If the source, license or qrels are unsuitable, present the evidence and stop
for a decision. No stage 1 work, router training, oracle evaluation, generation,
paid API use or test run is marked completed by this log.


## 26 December 2026 — CUDA availability recheck

User requested another system CUDA check. Inside the sandbox, `nvidia-smi` still
failed and `cuInit` returned 100; `/proc/driver/nvidia/version` and libcuda were
present, but GPU device nodes were hidden. Read-only diagnostics outside the
sandbox were then approved and succeeded (command exit 0):

- `nvidia-smi`: NVIDIA GeForce RTX 3060 Laptop GPU, driver 620.73.04.
- `nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used,memory.free --format=csv`:
  total 6,144 MiB, used 1,006 MiB, free 4,795 MiB at measurement.
- Python standard-library ctypes / `libcuda.so.1`: `cuInit(0)=0`,
  device count 1, CUDA driver API version 13050; device name confirmed.
- CUDA device API total memory: 6,082,134,016 bytes, recorded separately from
  the framebuffer total shown by nvidia-smi.

Conclusion: host CUDA is available; initial failure reflected sandbox visibility,
not missing host driver support. Corrected active inventory GPU status and added
`gpu_recheck`, preserving original command outputs. Updated resources and plan.
No PyTorch tensor test was possible in the inspected interpreter because torch
is absent. No package/model installation, dataset access, training or experiment
was performed. This follow-up does not advance beyond stage 0.


## 26 December 2026 — user-requested repository organization

Reorganized working manuscripts into `thesis/`, literature/research notes into
`research/`, original Word documents into `docs/originals/`, and ZIP/extracted
snapshots into `archive/imports/`. Preserved `oracl/`, `src/` and `notebooks/`.
Moved 12 paths containing 20 files, checking SHA-256 immediately after every
relocation; no source file was overwritten or deleted. The archive and extracted
snapshot remain historical inputs rather than duplicate working copies.

Updated README with the actual tree, navigation and corrected Pandoc command;
updated the repository map, current plan path references, and manuscript task
paths. Added root agent guidance and archive guidance. Two relocated working
files received path-only changes: `research/literature_matrix.md` and the citation
convention in `thesis/chapter_1.md`. Scientific text, thresholds and protocol
parameters were not changed. `docs/REORGANIZATION.json` records old/new paths and
hashes. Earlier inventory/log entries preserve the paths used at that time.

Validation: relocation hash checks, original Word/import/protocol integrity,
working Markdown links, CODEX_TASK input paths, README tree paths and whitespace.
Result: PASS — 20 files relocated; 18 byte-identical and two verified path-only
edits; all four `oracl` input hashes unchanged; 18 working Markdown links valid;
task input paths exist; `git diff --check` reports no whitespace errors.
No code tests apply to the document/file relocation. Research remains at stage 0;
no models/data were downloaded and no test data were accessed.

## 26 December 2026 — stage 1: data tooling and source audit

User authorized stage 1, Make commands and a populated `.gitignore`.
**Engineering implementation verified; scientific import blocked pending a data
decision. Stage 1 is not scientifically accepted and stages 2–6 have not started.**
Requested Adaptive RAG skills remain unavailable; followed the `oracl` fallback.

### Delivered

- `pyproject.toml`, `.python-version`, `uv.lock`, isolated `.venv`: Python 3.12,
  standard-library runtime, pinned hatchling 1.33.0, locked pytest/ruff and small
  dependencies. No torch, embedding model or reranker installation.
- `Makefile`: help, setup, check/lint/test, run/smoke, stage1-smoke, offline
  download plan, metadata verification, bounded downloads, raw audit, strict
  import, canonical validation and a deliberately unpassed scientific gate.
- `configs/data/k8s_docs.json`: immutable revision, four-file allowlist, source
  digests and maximum 20 MiB budget. Actual selected source files total
  13,018,668 bytes. No whole-repository snapshot or automatic model downloads.
- `src/adaptive_rag/data/` and `cli/`: stable IDs, digest/offset/reference/schema
  checks, explicit unknown-vs-zero semantics, group/normalized-query leakage
  detection, evidence-candidate preservation and error exits. Imports do not
  overwrite existing output. No automatic document-to-chunk qrel expansion.
- Separate `data/fixtures/synthetic/`: ten invented queries in five categories,
  ten short documents/chunks, twenty authored relevance judgments; clearly
  synthetic and unusable as scientific evidence.
- `docs/data/`: candidate card, actual source metadata/per-file manifest, raw
  audit, schema contract, proposed manual review and reproducible run record.
- Expanded `.gitignore` for environments/caches, raw/processed/split/sealed data,
  model/download directories, generated reports, weights, credentials, temporary
  downloads and editor files. Fixtures, lock/config and curated reports remain
  trackable. Updated `.env.example`, README, repository map, resources and plan.

### Actual source findings and stop decision

Verified `evgenypal/k8s-docs-rag-bench` on Hugging Face, revision
`f8194207544316e1db44ce1f0e81e5cf34a8055b`. CC BY 4.0 confirmed by API metadata
and the pinned LICENSE file. Downloaded only license, corpus, train and eval;
checked pinned Git blob/LFS digests and saved SHA-256 for each file.

Observed 7,908 chunks, 952 page IDs, 3,614 train queries and 745 eval queries.
The audit found **four missing train source anchors** and **four normalized
duplicate-question families crossing train/eval**; five duplicate families total.
It found no duplicate IDs, page mismatches for existing anchors or shared source
page groups across those two splits. Semantic paraphrase/version checks remain
pending; exact normalization is not a full leakage audit.

The release supplies source-anchor claims, not independently verified graded
retrieval qrels. Upstream answer judgments were not used. No source anchor was
assigned a relevance grade. Source chunking also differs from proposed 512/64
chunking. All original protocol values remain unchanged and draft.

The strict importer stops and leaves **no canonical scientific dataset**. It did
not drop the four queries, guess replacement chunks, alter official membership,
or manufacture qrels. This follows the stop conditions in `oracl/AGENTS.md` for
unsuitable annotation and scientific-protocol changes. Proposed next decision:
approve a versioned correction/exclusion ledger, grouped dev partition review,
chunking choice and independent graded annotation per `data/ANNOTATION_PLAN.md`.
Do not continue to retrieval/oracle/router work before those decisions.

No test dataset file or judge-label file was downloaded/opened. Public source
discovery surfaced a test-shaped card example; it was not used for implementation,
fixture design or scientific decisions. Metadata lists sealed filenames, not test
rows. No query-by-strategy scores, training, generation or paid APIs were used.

### Commands, results and reproducibility

| Actual command/check | Result |
|---|---|
| Hugging Face API revision/tree metadata and pinned LICENSE | Success outside sandbox; source/version/license verified without test data |
| Initial in-sandbox urllib / `uv lock` network attempts | DNS unavailable in sandbox; retried authorized small network operations outside it |
| `uv lock`; `make setup` | Lock created; lightweight dev environment installed successfully |
| `uv lock --offline`; `uv sync --frozen --offline --group dev` | Offline lock/sync successful after pinning the observed build backend |
| `make data-plan` / `make verify-source` | Four-file 13,018,668-byte plan and pinned metadata verified |
| `make download-artifacts` | Downloaded exactly four verified development/license files; no test/model/judge files |
| `make check`, final `make stage1-smoke`/checks within `make stage1` | Ruff lint/format and **36 tests passed** |
| `make run` / `make smoke` | Synthetic schema/leakage smoke passed; `scientific_ready=false` |
| `make audit-data` | Nonzero as required: source anchor and cross-split duplicate defects; report saved |
| `make import-data` | Nonzero, audit retained, no canonical directory published and no exclusions |
| `make stage1` | Make exit 2: engineering checks pass, raw audit deliberately fails on source defects |
| `git check-ignore` probes | Raw/processed/split/sealed data, environments, artifacts, weights and secrets ignored; fixtures/config/lock/reports trackable |
| Original instruction SHA-256 / `git diff --check` | All four `oracl` input hashes unchanged; whitespace check passed |

Final command exit codes, dependencies, code/config hashes and audit fingerprint
are in `data/STAGE1_RUN.json`. Full local command logs live in ignored
`artifacts/reports/`; reproducible curated source snapshots are in `docs/data/`.
Earlier stage 0 resource/install statements remain historical observations.

## 26 December 2026 — approved dev_v1 cleanup and binary-pilot preparation

**Completed the requested data-only iteration.** The user explicitly approved
missing-anchor investigation/exclusion, confirmed duplicate removal from train
with eval retained, source_chunk binary positives for Pilot Oracle, a 200-query
seed-42 train pilot and later pooling preparation. No models or Oracle experiment
were run. The available-skill situation is unchanged; used the `oracl` fallback.

### Source investigation and changes

- Raw files/revision and all four original byte hashes are unchanged. Examined
  exact and normalized anchor IDs, same-page chunk indexes and the complete
  pinned released corpus. Tutorial expose page has index 0 only; affected webhook
  page has 0–11, not 16. No ID aliases or same-index recoveries were found.
  The original producer cause is unknown. Excluded the four questions; restored
  or generated **zero** chunks. Did not fetch live/newer pages or use LLMs.
- Inspected all four duplicate questions together with both reference answers
  and supporting chunks. Meanings agree, including short/expanded answers and
  equivalent active-context/current-context phrasing. Kept all four eval records
  and excluded the corresponding train copies. No conflicts were found in these
  four pairs. Review is assistant inspection, not expert grading/agreement.
- Reviewed decisions and record/evidence hashes are pinned in
  `configs/data/dev_v1_review.json`. A stale fingerprint, new unreviewed duplicate
  family, possible recoverable ID mismatch or conflicting decision fails cleanup.
- Preserved one within-train duplicate family on one source page. The pilot
  samples at most one query from a page, so it cannot select both. No additional
  undocumented filtering or split reassignment was performed.

### Counts and outputs

| Item | Before | After |
|---|---:|---:|
| Train | 3,614 | 3,606 |
| Eval / validation | 745 | 745 |
| Total development queries | 4,359 | 4,351 |
| Released corpus chunks | 7,908 | 7,908 |

Exclusions: 8 total = 4 missing anchors + 4 train duplicates. Conflict count 0;
recovered chunk count 0. Prepared **4,351** binary source-anchor qrels, with no
expert verification claim. All other pairs remain unjudged in storage; pilot
metrics will numerically score them as 0. Grade 1 is positive in binary_pilot
only; graded_research retains 0–3, verified evidence and threshold >=2.

`data/processed/dev_v1/` contains canonical documents/chunks/queries/qrels,
evidence candidates, query/chunk lineage, eight excluded original records,
investigation/duplicate/conflict reports, source/split/preparation/run manifests,
pilot files and blank annotation preparation. Retained IDs are unchanged;
canonical row hashes and exact raw file hashes are documented separately.
Existing output is verified without rewriting; fresh paths reconstruct it.

Selected 200 cleaned train queries, seed 42, from 200 distinct source pages.
Independent Best Fixed selection uses 745 validation queries from disjoint
source-page groups. Provisional query-only categories: comparison 40, conceptual
42, exact identifier 42, procedure 40, troubleshooting 36. Distinct-page scarcity
limited the last quota; remaining slots were filled deterministically. These
are heuristic hints, not expert labels, and selection used no strategy scores
or reference answers.

### Protocol and pooling

- `configs/evaluation/pilot_binary.json` records metrics, validation selection,
  paired 95% source-page percentile bootstrap with 2,000 replicates/seed 42,
  online p50/p95 timing requirements, and Top-5 pooling. No scores/CI/timings
  are claimed. Best Fixed is chosen on validation and held fixed for pilot CI.
- Appended an explicit user-approved `development_modes` section to
  `oracl/PROTOCOL.yaml`. Verified every original confirmatory field is unchanged;
  status remains draft and freeze hash null. Before/after hashes and the exact
  change scope are recorded in `docs/data/DEV_V1_REPORT.json`. The original
  stage 0 input fingerprint remains historical, not a current freeze.
- Implemented pooling of real future Top-5 lists from all four strategies plus
  source_chunk, deduplicated by chunk ID, with blank 0–3 fields and separate
  origins. Prepared 200 blank source-seed rows and a header-only pool template.
  No actual full pool, fabricated ranks or automatic LLM annotation was created.
- Updated dataset card, annotation plan, schemas, README/tree/commands,
  repository map, research plan/resources and root agent guidance.

### Actual checks

| Command/check | Result |
|---|---|
| `make check` | **48 tests passed**, Ruff lint and formatting passed |
| `make prepare-dev` | New immutable binary dev_v1 created; repeated call verifies without overwrite |
| `make audit-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1` | Exit 0; schema, offsets, references, hashes and source-group/query separation pass |
| `make import-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1` | Exit 0; prepared import reverified against source/review/specification hashes |
| `make validate-data MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1` | Exit 0 |
| `make data-gate MODE=binary_pilot PROCESSED_DIR=data/processed/dev_v1` | Exit 0 for pilot data; confirmatory scientific_ready remains false |
| Original `audit-data` / `import-data` in graded_research mode | Expected Make exit 2 on original source defects; checks were not disabled |
| Validate dev_v1 as graded_research | Expected nonzero mode-mismatch rejection |
| `make run`, `make pilot-plan` | Synthetic smoke passes; pilot plan displays without executing models |
| Full real-size reconstruction under temporary `/tmp` directory | 16 data/specification files match byte-for-byte; temporary generated copy removed |
| Annotation CSV and source-file checks | 200 blank relevance cells; all raw hashes unchanged; no test/judge files present |
| Protocol extension check | Original confirmatory YAML mapping identical; approved addition only |

Command exit codes, curated audit, hashes and reproduction evidence are in
`docs/data/DEV_V1_REPORT.json`; the readable report is `DEV_V1_REPORT.md` in that
directory. Full local logs are under ignored `artifacts/reports/dev_v1/`.

Remaining limits: unverified/non-exhaustive source anchors, unknown-as-zero pilot
convention, heuristic categories, one within-train duplicate family, 68 repeated
chunk-text groups, and incomplete semantic/version dependence audit. Test remains
sealed. Binary pilot findings cannot finally confirm the thesis hypothesis.
Next task is retrieval implementation/execution (stage 2), then exploratory
Oracle (stage 3). No heavy model, router training, generation or test was run.

## 27 December 2026 — stage 2 implementation and engineering checks

Status: **stage 2 partially complete; real neural smoke pending download-volume
approval**. The user requested stage 2. The unavailable Adaptive RAG skills were
handled using the documented `oracl` methodology fallback. Stage 3 was not run.

Implemented S1 BM25, S2 normalized dense cosine, S3 RRF and S4 reranking of the
first 50 fused candidates; shared immutable chunks, backend depth 50, RRF 60,
10 saved ranks, 5 context chunks, seed 42. Added deterministic ties, hash-checked
content-addressed indexes, local-only neural adapters, CUDA/CPU configuration,
truncation diagnostics, complete ranking/timing/error manifests, bounded smoke
CLI and Make commands. PyTorch/Transformers are optional, not core requirements.
NumPy 2.5.5 was installed; no heavy runtime or weights were downloaded.

`make audit-dev` passed. `make check` passed Ruff, formatting and **66 tests**.
`make retrieval-smoke` passed all four strategies using authored model test
doubles on a separate fixture: 20 query/strategy cells, 40 timings.
`make retrieval-bm25-smoke` passed on 7908 actual chunks and five selected pilot
train queries: 5 cells, 10 CPU timings, p50 14.04 ms / p95 41.12 ms. These are
small engineering measurements, not scientific quality or latency evidence.
`make retrieval-neural-smoke` failed explicitly (Make exit 2) before model
loading because pinned BGE-M3 local weights are absent. The failed manifest and
error were saved; no missing results were replaced with zeros. Exact run paths,
manifest digests and outcome summaries are in `retrieval/STAGE2_REPORT.json`.

Metadata-only inspection pinned BGE-M3 revision
`5617a9f61b028005a4858fdac845db406aefb181` (MIT) and BGE reranker v2 M3 revision
`953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e` (Apache-2.0), including selected file
sizes/digests. Weight/tokenizer downloads total 4,586,557,909 bytes. The locked
optional runtime estimate is 3,165,763,857 additional compatible wheel bytes;
combined downloads about 7.75 GB, with installed/cache overhead additional.
`retrieval/RESOURCE_PLAN.json` records the package list and lockfile hash.
`oracl/AGENTS.md` requires agreement of large-download volume, so these downloads
remain pending. Host CUDA recheck confirmed RTX 3060 Laptop GPU, 6144 MiB total /
4458 MiB free at measurement; sandbox device visibility is restricted. Real
PyTorch inference, model fit and adapter compatibility are unverified.

Rechecked all four raw file hashes and all **25** preparation-manifest output
hashes: unchanged. No test contents, answers or anchor labels were fed to
retrieval. No full 200-query run, quality metrics, Oracle Gap/CI, router training,
generation or automatic annotation occurred. The scientific protocol remains
draft and the binary-pilot exception does not create graded evidence.

Updated README, repository map, resource/research plans and stage report with
implemented commands and remaining acceptance checks. Next action after volume
approval: `make setup-models`, `make download-models
APPROVED_MODEL_BYTES=4586557909`, `make retrieval-neural-smoke`, then `make stage2`.
Do not advance to stage 3 simply because the engineering checks pass.

## 27 December 2026 — approved model preparation (in progress)

The user explicitly approved the approximately 7.75 GB model/runtime download
volume and requested a combined build/download command. Added `make build`
(wheel + source distribution) and `make prepare-models
APPROVED_MODEL_BYTES=4586557909` (budget guard, build, locked runtime install,
pinned verified downloads; sequential even with make -j). No weights are trained
or uploaded to an external service. The model approval is recorded in the
reviewed manifest; the per-command byte guard remains mandatory.

The combined command built both distributions successfully. The source archive
was checked: no raw/processed data, generated artifacts or secrets included.
Installed 42 optional packages, including torch 2.16.0+cu132 and Transformers
4.57.6. An actual CUDA tensor operation passed on RTX 3060 Laptop GPU with
CUDA build 13.2; driver-only availability is no longer the sole evidence.
The download of pinned weights is in progress. No stage 3 or test use.

The first post-approval test run found one obsolete assertion that required
approval status to remain pending. Replaced that historical-state assertion
with a check that a refused zero-budget call does not mutate the manifest;
network and directory-creation guards remain checked. `make check` then passed
all 66 tests and Ruff/format checks. `make prepare-models` without the explicit
budget fails before build/install/network, as intended.

## 27 December 2026 — stage 2 complete after approved downloads

The combined preparation command finished with exit 0. Downloaded and verified
16 pinned model/tokenizer files totaling **4,586,557,909 bytes**, with no partial
files remaining. Checksums are in `artifacts/models/download_manifest.json`.
The real CUDA BGE-M3 preflight passed BM25/Dense/RRF on five queries (15 cells)
and built the shared index once, taking 139.67 seconds for sparse+dense indexing;
no embedding inputs were truncated.

**`make stage2` exited 0**: corrected binary audit, Ruff/format, all 66 tests,
fixture smoke, real BM25 and real four-strategy neural smoke passed. The final
real run is `artifacts/runs/stage2_neural/stage2-1798321544109486631-12c1d063/`.
It has 7908 shared chunks, five pilot train queries, all 20 ranking cells, 40
measured repetitions, no errors and no truncated inputs/pairs. CUDA 13.2 on RTX
3060 Laptop GPU, float16, batch 1; both hash-verified indexes reused. Both-model
initialization took 8666.40 ms; cache load took 393.50 ms, outside online timing.

| Strategy | Engineering p50 ms | Engineering p95 ms |
|---|---:|---:|
| BM25 | 12.39 | 120.71 |
| Dense | 29.26 | 77.29 |
| Hybrid RRF | 52.67 | 161.66 |
| Hybrid + Rerank | 922.51 | 1070.44 |

Only five queries × two repetitions after warmup: these figures are smoke
measurements, not reliable scientific tail latency estimates or hypothesis
evidence. The separate preflight overlapped the download and is not mixed into
these results. Transformers emitted a nonfatal `torch_dtype` deprecation warning;
there was no inference failure. The earlier failed missing-weight attempt is
retained in the report as history rather than overwritten.

Rechecked all four raw and all 25 prepared output hashes: unchanged. Updated
README, resources/repository/research plans, repository guidance and the stage 2
report/JSON. Stage 2 is complete. Stage 3 and the full 200-query pilot, Oracle
metrics/CI, router training, generation, automatic annotation and test access
were not performed. The next scientific step requires a separate stage 3 request;
confirmatory graded-data/protocol limitations remain documented.

The combined preparation command was rerun successfully after documentation
updates: both project distributions rebuilt and existing model files were
verified/reused. A prior retry inside the sandbox hit its DNS restriction while
resolving build dependencies; the normal host/network execution passed. The
successful log is `artifacts/reports/model_preparation_reuse.log`. Reported
artifact/download-manifest digests were updated after this repeat. Documentation
links, implementation/run fingerprints and source-archive exclusions passed;
`git diff --check` reported no whitespace errors.


## 27 December 2026 — stage 3 registered and started

The user requested stage 3 and a detailed protocol. Read repository/oracl
instructions and stage 2 report; confirmed successful four-strategy real CUDA
smoke. Adaptive RAG skills remain unavailable; followed the explicit methodology
fallback. No additional downloads or training are needed.

Implemented separate `adaptive_rag.evaluation` CLI, retrieval metrics, complete
matrix checks, paired source-group bootstrap, independent Best Fixed selection,
durable ranking/timing journals, binary-only gate and blank pooling output.
Preserved the stage 2 five-query limit. Added hand-calculated metric/RRF-context,
zero-IDCG, completeness, grouped bootstrap, selection-before-pilot and error-path
tests. `make check`: Ruff and formatting passed; **75 tests passed**. An initial
ruff invocation used the default unwritable external cache; direct venv tools and
Make's project-local cache completed successfully. `make audit-dev` passed.

Registered `docs/oracle/STAGE3_PROTOCOL.md` and `STAGE3_PLAN.json` before the
full score matrix. The plan includes code/config/model/lock/document SHA-256,
input hashes and exact query membership; it is immutable. No adjustment of
retrieval parameters from stage 2. Five pilot queries have earlier engineering
exposure; this is explicitly exploratory rather than a blind confirmatory test.

Selection uses all reserved validation queries: 745 queries, 131 source-page
groups. Pilot: fixed 200 train queries, 200 groups, seed 42. Groups and IDs do
not overlap. Best Fixed is frozen by validation macro nDCG@5 before any pilot
call. Selection has one online repetition; pilot has two, one warmup per
strategy/phase, deterministic seed42 per-query strategy permutations. Paired
bootstrap: 2000 percentile replicates, 95%, source groups, conditional on the
validation choice. Source-anchor relevance1 / other-pairs-unjudged-as-zero
convention is unchanged; independently verified graded judgments remain absent.

Started `make stage3` on host CUDA (sandbox hides device nodes), RTX 3060 Laptop
GPU 6144 MiB total, 4467 MiB free before run. Expected 2980 selection cells and
800 pilot cells; local execution estimated 20–35 minutes. No early stopping on
favorable intermediate scores. Any inference/ID/matrix error fails the run;
no zero substitutions or silent query exclusions. No router/generator/test use.


## 27 December 2026 — stage 3 complete, exploratory signal / annotation HOLD

`make stage3` exited 0 with no errors. Run:
`artifacts/runs/stage3/stage3-1798322390567674881-a0862018/`.
Started 00:59:50.569811, finished 01:22:19.529795 Europe/Moscow (about 22m29s).
Selection: all 745 reserved validation queries / 131 groups, **2980 cells**.
Hybrid + Rerank selected by macro nDCG@5 (0.831420 validation), frozen at
01:14:04.769958 before pilot. Pilot: unchanged 200 train queries / 200 groups,
**800 cells**, two real online repetitions per cell, 1600 timings. Zero source
page/ID overlap, missing cells, inference errors or truncations. Both cached
indexes reused; CUDA float16/batch 1 on RTX 3060 Laptop GPU.

| Pilot strategy | Recall@1 | Recall@5 | Recall@10 | MRR@10 | nDCG@5 |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.580 | 0.805 | 0.860 | 0.668867 | 0.697464 |
| Dense | 0.500 | 0.790 | 0.840 | 0.620137 | 0.658037 |
| Hybrid RRF | 0.565 | 0.840 | 0.895 | 0.683117 | 0.717053 |
| Hybrid + Rerank | 0.690 | 0.920 | 0.945 | 0.782556 | 0.814674 |

Oracle=0.887669; independently selected Fixed=0.814674; Gap=0.072995.
2000 paired source-group percentile bootstrap replicates, seed42:
Gap 95% CI **[0.048983, 0.099089]** (conditional on frozen validation choice).
Numerical exploratory criterion Gap>=0.03 and lower CI>0 passed. Strict improvement
on 36/200 queries; all strategies have nDCG@5=0 on 10/200; 153 tied optima.
Query-only heuristic subgroups are reported, without confirmatory subgroup tests.

Pilot p50/p95 ms: BM25 20.188/36.800; Dense 30.040/36.028; RRF 54.878/92.418;
Rerank 1090.467/1305.487; 400 real timed calls per strategy, no offline replay.
Loading and indexing excluded; loading/model/device details in manifest. These
are retrieval timings, not a learned router or generation measurement.

Top-5 union + source anchor: **2027** unique query/chunk pairs across 200 queries.
All 0–3 relevance/evidence/reviewer fields blank; no expert/LLM judgments added.
Research gate is **HOLD for verified pool**, not permission to train a router.
Binary incomplete source anchors cannot confirm the thesis hypothesis. Resolve
independent graded evidence, semantic/version review and confirmatory protocol
before requesting further research. No stage 4, test or generator run occurred.

`make stage3-report STAGE3_RUN=artifacts/runs/stage3/stage3-1798322390567674881-a0862018`
passed independent standard-library checks of both matrices, anchor positions,
all five metrics, validation choice, Oracle/Gap, paired bootstrap arithmetic/
percentiles, timing completeness/percentiles and exact blank pooling union.
All four raw and all 25 prepared output hashes unchanged. Curated artifacts:
`docs/oracle/{STAGE3_PROTOCOL.md,STAGE3_PLAN.json,STAGE3_REPORT.md,STAGE3_SUMMARY.json,
STAGE3_RUN.json,PILOT_MATRIX.csv,ORACLE_PER_QUERY.csv,REVIEW_CASES.json,
INDEPENDENT_VERIFICATION.json,CURATION_MANIFEST.json}`. The independent report
script is `scripts/report_stage3.py`; `make stage3-report` supports offline
verification without model execution. No protected held-out test contents read.

Updated README, data card, annotation plan, research/resource/repository maps and
repository guidance. Only development execution metadata in `oracl/PROTOCOL.yaml`
was updated; the confirmatory mapping and draft/null-freeze fields are unchanged,
verified in `docs/oracle/PROTOCOL_UPDATE.json`. The registered stage3 protocol,
code/config/input hashes remain unchanged. The immutable preparation-mode config
is retained as historical provenance rather than rewritten after execution.

## 27 December 2026 — stage 3.1 complete, independent annotation prepared

The user accepted stage 3 as preliminary exploratory results and authorized
additional offline analysis, graded annotation preparation, local manual UI,
local-only LLM draft module, QA tooling and a separate graded scoring protocol.
Explicit stop after 3.1; stage 4/router/test remain unauthorized. Read repository
and oracl methodology; unavailable Adaptive RAG skills handled by its fallback.
No thesis, registered stage-3 method/config/code/plan, original run or qrels edits.

Extended Pilot analysis: unique wins BM25/Dense/RRF/Rerank = 9/8/2/28;
all-optimal-ties-inclusive = 135/118/130/164; strict wins over hybrid_rerank =
24/21/23/0. Optimal sets: 47 unique, 39 two-way, 34 three-way, 80 four-way;
10 all-zero. Full pairwise matrix, type means/all-zero/contribution, regret
quantiles/bins/per-query CSV and cheaper-quality comparisons saved separately
under `docs/annotation/pilot_extended/`. A cheaper strategy equals baseline on
152 queries, reaches/exceeds it on 172. Ideal structural selection avoids
172/200 rerank calls. Hindsight fastest-optimum timing replay saves 84.16% of
historical summed cell means; this is explicitly theoretical/offline and not
measured online policy latency. Original online pipeline p50/p95 reported apart.

Verified existing pool: 2027 unique pairs / 200 train queries, blank judgments,
canonical query/chunk texts and section context. New blinded pseudonyms/order,
section paths/revision and adjacent 400-character excerpts in
`artifacts/annotation/stage31/reviewer/`. Coordinator mapping kept separate.
Deterministic seed31042: calibration 25 queries/252 pairs, audit 25/264,
production 150/1511; calibration/audit disjoint by query/source-group, 5 queries
per heuristic type each. Disagreement sample is pending actual independent
judgments; later CLI deterministically selects all disagreement/disputed items.
No fabricated grades, reviewer agreement or semantic review claimed.

Implemented `adaptive_rag.annotation`: Streamlit manual app, exact evidence +
rationale validation for every 0–3 grade, disputed, SQLite revisions/transactions,
resume/counter/navigation/exports/multiple reviewers; human UI does not load
LLM/Oracle judgments. Separate human/llm/adjudicated stores; original binary
qrels unchanged. Local draft module supports loopback-only OpenAI-compatible
JSON Schema, model/revision/temperature, retries/backoff, checkpoint/resume,
logging and prompt/model provenance. External API/proxies/redirects blocked;
no real LLM requests. QA computes quadratic Weighted Cohen Kappa, Accuracy,
4-class Macro F1, confusion matrix, type/subset agreement and disagreements.

Added `docs/data/ANNOTATION_GUIDELINES.md`,
`docs/oracle/GRADED_ORACLE_PROTOCOL.md`, `docs/annotation/README.md` and report.
Future graded protocol uses existing rankings, pooled graded nDCG@5 gain2^rel−1,
threshold>=2, paired group-bootstrap95% CI, binary/graded winner comparisons,
pooling limitations and separate complete human-group analysis. hybrid_rerank
remains the stage-3 comparator, not a newly selected graded Best Fixed.
No full graded Recall@10/MRR@10 from incomplete Top-5 judgments.

Actual checks:

- Module CLI prepare/analyze exited0; 2027 pairs and extended analytics created.
- Isolated Streamlit1.52.2/JSONSchema4.25.1 environment installed (roughly100–120MB
  wheels), dependency freeze in `requirements/annotation.lock.txt`. Original
  pyproject/uv.lock and primary runtime unchanged. Initial sandbox cache/DNS
  restrictions resolved with project cache and permitted host installation.
- New tests:21 passed (synthetic Store/QA/LLM/API guards, actual-package double
  reproduction, headless Streamlit save/restart/navigation/reviewer isolation).
  First UI test selected sidebar button accidentally; corrected selection by
  button label and reran successfully.
- `make stage31-check` exited0: **96 tests passed**, Ruff lint/format passed.
- `scripts/check_stage31.py` reused original standard-library verification
  read-only:2980 selection+800 pilot cells,2000 bootstrap replicates, all original
  run hashes,4 raw and25 prepared outputs, registered code/config/lock/protocol,
  original STAGE3_PLAN hash and9 curated outputs unchanged. Extended result
  reproduces; independent winner counting and blinded/subset checks pass.
- Real temporary Streamlit server:loopback health200/body ok, then stopped;
  sandbox socket prohibition required permitted host execution. No judgment
  created by the server check. Evidence in STREAMLIT_SMOKE.json.

Updated README, repository map, research plan and root guidance. Confirmatory
oracl protocol untouched; null freeze and exploratory HOLD remain. No retrieval,
router training, generator, test, real LLM annotation or graded scoring occurred.
Human evidence/QA remains pending; stop after stage3.1 as requested.

## 27 December 2026 — stage3.2 infrastructure and Windows migration prepared

User accepted3.1 and authorized calibration/audit infrastructure plus the attached
migration plan. Read all repository/oracl methodology and the attachment. Actual
calibration/scientific QA is pending independent human labels and a configured
model. This iteration stops after infrastructure/transfer; no production, Graded
Oracle, router/stage4 or test split access.

Preserved original3/3.1 outputs and original annotation source. Snapshotted all32
prior3.1 curated files under artifacts/annotation/stage32/prior_stage31 before
changing living AGENTS/progress entrypoints. Original registered stage3 code,
configs, protocols and uv.lock remain unchanged. New additive annotation32
modules reuse existing Store, evidence checks, prompt/schema and agreement.

Prepared Russian calibration UI with task selector, only-unjudged default,
explicit revision editing, pair/query progress, navigation/save/resume/export;
human-only storage, no LLM output display. New task manifests refer to unchanged
calibration252/audit264/production1511 with original hashes/IDs. Audit locked
until complete real calibration and immutable candidate/criteria freeze;
production unavailable. Criteria operational proposal, not accepted evidence.

Added environment/.env compatible API configuration with local default
127.0.0.1:1234/v1, provider-neutral /models discovery and model/revision pinning,
strict JSON/evidence/UTF-8 checks, explicit schema fallback, retries/timeouts,
concurrency<=2, checkpoint/resume, usage across invalid-response retries,
end-to-end token rate/pair timing and252/2027 forecasts with unknown tariffs null.
Optional remote requires explicit HTTPS/auth/transfer-terms flags and CLI flag;
no external LLM requests performed. API keys excluded from logs/manifests/args.

QA adds grade/type diagnostics, directional errors2/3, binary>=2 agreement and
2000 paired query-cluster bootstrap CI. No real human judgments: report explicitly
awaiting_human_judgments, metrics/CI null. Local /models unavailable both sandbox
and host checks; no LLM-generated examples or speed/cost claims made.

Migration: allowlisted ZIP exporter/importer with relative paths, per-file hashes,
registered-experiment checks, conflict-before-write, traversal rejection and
SQLite backup snapshots. Prepared source overlay for uncommitted changes because
remote was not pushed. Artifacts exclude weights/env/caches/secrets/test. Added
Windows setup/verify PowerShell, portable runtime check, .gitattributesLF and
Windows annotation lock (42 pinned packages; colorama extra). Existing Ubuntu
annotation env reused; no model/runtime downloads. Windows dependency resolution
passed; actual Windows/PowerShell/RTX5070 execution still pending. Main uv.lock
contains Windows torch wheel/Linux-only CUDA markers but GPU compatibility is
not assumed or tested for the target. Stage3.2 requires no PyTorch.

Actual checks:123 tests passed (96 previous+27new), Ruff lint/format passed;
Streamlit AppTest save/skip/restart/reviewer progress; native loopback server
health200 then stopped; mocked API retry/schema/evidence/config/resume/concurrency;
synthetic complete freeze/unlock/invalidation; real full-size artifact roundtrip
and integrity/security tests. First expanded regression found simulation clone
fixture omissions and a new test import error, corrected before final pass.
All4 raw,25 prepared,16 run outputs, original registered hashes and9curated
stage3 results unchanged. All32 prior3.1 snapshots verified. No actual judgments
created in project. Logs/proofs under docs/annotation/stage32/.

Created docs/{SETUP_WINDOWS,MIGRATION,PROJECT_STATE,NEXT_STEPS}.md and detailed
annotation/stage32 workflow/API/report. Project skill packages absent; tracked
fallback instructions are self-contained in oracl, AGENTS and .agents/skills/README.
Artifact/source packages under ignored artifacts/migration; exact sizes/hashes
in sidecars and TRANSFER_SUMMARY.json. No automatic commit/push. Stop here as
requested; resume only stage3.2 after transfer, real human labels and API readiness.


## Stage 3.2 LAN client — infrastructure ready, actual address pending

Latest user instruction keeps Ubuntu as the client and Windows/RTX5070/LM Studio
as the LAN server, expected model google/gemma-4-e4b; no project migration needed.
Extended existing annotation32 API/config with explicit RFC1918 IPv4+port
allowlisting and local default, no redirects/proxies/cloud, optional Bearer and
safe diagnostics. Added ten-pair calibration-only smoke (2 per query type,
seed42), separate atomic checkpoints/provenance/performance reports, CLI/Make
aliases and docs/annotation/LM_STUDIO_LAN.md. Existing rubric/schema/evidence
validator/manual UI/agreement code reused. Mass calibration CLI is blocked.

164 tests passed in6.01s; Ruff lint/format passed. Command and integrity evidence
is saved under docs/annotation/stage32_lan/. Stage3 and3.1 originals preserved;
main uv.lock/models/retrieval untouched. No generative model downloads/install.

Actual server address is masked xx.x.x.2; .env and relevant endpoint settings
absent. Requested actual private IPv4. Check/smoke fail safely before network;
zero real TCP/GET/POST, no real model judgments/performance/forecasts. Status is
blocked_missing_actual_ipv4, not server unavailable. Audit/production/test,
retrieval/Graded Oracle/router/stage4 not run. Resume only authorized smoke10
when actual endpoint is provided. See docs/annotation/stage32_lan/REPORT.md.


## Stage3.2 actual endpoint check — TCP timeout

User supplied10.0.85.2:1235. Created previously absent ignored .env with exact
LAN allowlist and empty key, mode0600. Initial sandbox-limited check returned
connection_unavailable; repeated outside sandbox network limits: TCP timeout
10.010s. No GET/models or POST, no generation/retries/smoke. Actual model ID and
all model-quality/performance/forecasts remain unknown. Server/firewall/network
configuration requires operator attention; client did not change firewall or
probe other addresses/ports. Report:docs/annotation/stage32_lan/REPORT.md and
CONNECTION_CHECK.json. Existing164 passing tests remain applicable; code unchanged.


### Stage3.2 corrected env, port1234 still times out

User requested continuation after .env edit. Configuration initially rejected
endpoint1234 versus allowlist1235 before network. Synchronized only
LLM_ALLOWED_PORT to1234, preserving other .env settings/key. Repeated check
outside sandbox:10.0.85.2:1234 TCP timeout10.006s; zero GET/POST/generation.
Latest proof:docs/annotation/stage32_lan/CONNECTION_CHECK.json. No code change,
scientific outputs or protected artifacts changed. Awaiting network availability.


### Stage3.2 route diagnosis after server log

LM Studio log confirms expected API endpoints. Read-only inspection: Ubuntu
Wi-Fi192.168.1.91/24, Outline10.0.85.5/32; route to10.0.85.2 uses Wi-Fi gateway
192.168.1.254. Rule28957 sends10/8 to main instead of Outline7113. Additional
5s TCP probe timed out before HTTP. No routes/firewall/VPN changes or generation.
Requested Windows physical-adapter IPv4; actual cause remains unconfirmed.
Evidence:docs/annotation/stage32_lan/NETWORK_DIAGNOSIS.json.


### Stage3.2 VPN clarification and explicit interface transport

User confirmed LLM in VPN. Read-only route output plus bound socket test showed
forced outline-tun1 can open TCP, but GET/models closes without HTTP response.
Added optional LLM_NETWORK_INTERFACE to existing config and .env.example; .env
appended only this field. Existing client TCP and HTTP use allowlisted explicit
SO_BINDTODEVICE connector; no route/firewall/VPN changes or interface fallback.
Make llm-check:TCP passed; GET failed remote_disconnected after3 retries. One
prior diagnostic GET also closed (5 GET attempts total, no confirmed delivery
to LM Studio). Zero POST/generation/smoke. Requested Windows VPN/address role.
173 tests passed6.11s; final Ruff lint/format passed. First lint found unused
import removed before final pass. Stage3/3.1 source hashes verified unchanged.
Evidence:docs/annotation/stage32_lan/{REPORT,VPN_TEST_RESULTS,VPN_LINT_RESULTS}.


### Stage3.2 real smoke completed via physical Ethernet

Windows adapter output:Ethernet192.168.1.85/24; Outline10.0.85.2/32. Direct
LAN models check succeeded and confirmed google/gemma-4-e4b. Persisted only
endpoint/allowlisted host/empty interface in.env, preserving key/generation.
Real run-f1ae0bdd0504 completed all10 fixed calibration pairs, seed42,2/type:
9 valid,1 rejected(item-0255);13 POST,3 retries,4 invalid-evidence responses.
Failure:removed source space before punctuation, so quotation not exact. No
accepted grade for failed pair, no prompt/schema/criteria normalization/rerun.
JSON13/13; evidence9/13responses,9/10pairs. Wall29.884s; mean/median/p95pair
2.965/1.094/10.448s. Technical validity not relevance accuracy. Full results,
real JSON examples and conditional forecasts in docs/annotation/stage32_lan.
173 tests passed; source integrity verified. No human/scientific writes, audit/
production/test/retrieval/Graded Oracle/router/stage4. STOP after authorized smoke;
no retries/resume/new generation without new instruction.


## Stage3.2 annotation_v2 and extended smoke completed

User accepted run-f1ae0bdd0504 and authorized extraction/retry refinement plus
one50-pair smoke. Added annotation_v2 retaining previous rubric/disputed/schema/
exact validator, all requested extraction rules, bounded retries with accumulating
validation feedback and unique request hashes. Exhausted invalid response now
requires_human_review with no grade; this path tested, not needed in real run.
Old prompt bytes/hash and initial run/source provenance preserved under new
baseline; no Stage3/3.1 changes and no.env/network edits.

Actual extended-17c8d554a5eb,27Dec2026 15:07:04-15:08:05MSK:50 unique calibration
pairs,seed42,10/type; item-0255 regression plus49 unused initial-smoke pairs.
All50 accepted; regression first attempt accepted with exact source space.
New49 first46/49,final49/49; all first47/50,final50/50.54 POST,4 retries on3pairs;
JSON/Schema54/54,evidence50/54responses; no network/HTTP errors,0disputed.
Four intermediate invalid_evidence:0426/1 and0168/1 copied preceding context;
1424/1-2 omitted inline comment, joining noncontiguous fragments. No automatic
normalization or prompt changes after run. Candidate semantic issues persist
(neighbor-driven rationale/direction-of-operation); not human accuracy findings.

All50 latency mean/median/p95=1.217/1.024/2.420s; run wall61.951s; tokens51432/5340.
Final Wilson95%CI[92.87%,100%], not proof long-run acceptance>=98% and not
semantic accuracy. Samples differ from initial, no significance/causality claim.
Forecast252/264/1511/2027=5.11/5.35/30.64/41.11min excluding human work, no
bulk-run authorization. Full metrics/groups/failures/provenance under
 docs/annotation/stage32_extended/REPORT.md and JSONs.

180 tests passed7.16s; final Ruff lint/format passed. Streamlit AppTest existing
save/resume/reviewer/navigation passed; isolated native loopback health/root200,
server stopped, no real human judgments. Detailed reviewer-only Russian guide
created with synthetic examples, evidence/rationale/save/export instructions.
Scientific guidelines unchanged; LLM judgments never loaded by human UI.
STOP after extended smoke. No full Calibration/Audit/Production/Test,retrieval,
Graded Oracle,router or stage4. Await independent human work and further decision.


## Stage3.2 full LLM Calibration completed; awaiting independent human version

User accepted extended smoke and explicitly authorized full252-pair calibration
fresh, frozen annotation_v2/JSON schema/exact validator/guidelines/retry feedback,
model google/gemma-4-e4b,temp0,max_tokens512,concurrency1,timeout120,retries3.
Network/.env unchanged. Added separate annotation32/calibration.py and Make alias;
original generation/validation code untouched. Before POST saved full membership,
dataset/prompt/schema/guideline/config/model/code/timestamp manifest.

Actual run calibration-c9f6cd63feec:252 processed,249 accepted,3 requires_human_review,278 POST,26 retries,0 network errors.
JSON valid:278/278;
exact evidence:249/278;
first attempt:233/252;
final acceptance:0.988095;
wall1.291s mean pair,active wall336.028s,
median/p951.028/3.071s;
tokens267924/27310,
disputed0 (accepted only).
All item-level model judgments/evidence/rationale/semantic candidates withheld.
Accepted LLM export validated for later human comparison; null cases explicit
and preserved separately, not artificial zero. No smoke judgments reused or
human Store writes. Existing raw/binary qrels remain distinct.

183 tests passed27.62s,Ruff lint/format passed. Tests include252fresh/export,
resume after interruption/no duplicate accepted generations/Store repair,
bounded null-review failure and continued processing,systemic stop,separate
human storage and aggregate-only stdout. Native UI checked concurrently with
real LLM job:loopback18502 health/root200,temporary server stopped. Existing
AppTest save/resume/navigation/reviewer isolation also passed. Manual command
and human export instructions:docs/annotation/stage32_calibration/README.md.

Preservation verified:original Stage3/3.1,prompt/schema/validator/guidelines/retry
sources,initial and extended smoke outputs/reports. Prior living docs/Makefile
snapshotted. Report contains aggregates only at
 docs/annotation/stage32_calibration/REPORT.md. Accuracy/kappa/Macro F1 not run.
STOP after completed LLM Calibration; await independent human completion.
No Audit/Production/Test,Graded Oracle,router or stage4. Production forecast only,
not execution/authorization. Previously exposed model outputs limit blinding
for any reviewer who saw them; preserve independent reviewer workflow.
