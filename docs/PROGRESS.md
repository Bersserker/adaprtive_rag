# Adaptive RAG progress log

Latest status (29 December 2026): Stage4.3.1 completed exploratory. Frozen feature
shift/extrapolation/clipping/OOD diagnostics verified; HOLD preserved. Stage4.3.2
not started. See the latest entry and docs/routing/STAGE4_3_1.md.

The opening summary below and dated earlier entries are historical snapshots.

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

## Stage3.2 Multi-LLM Judge amendment; Qwen technical gate failed

User authorized independent Gemma/Qwen comparison on calibration only; reuse
completed Gemma, Qwen smoke10 and full252 conditional on a successful smoke.
Added configs/annotation32/judges.yaml, additive judge_config/judges/judge_analysis/
judge_review modules and make judge-{check,smoke,calibration,agreement,disagreements}.
Frozen annotation_v2/schema/guidelines/exact evidence/retry code and.env unchanged.
Exact Qwen model ID qwen3.5-9b confirmed through LAN /models. Revision/quantization
unknown, expected Q6_K not attested. No model/dependency download.

Real smoke run-9967b593c9ba:10 processed,0 accepted,10 null-grade review cases,
40POST30retries,40empty content/invalid_json,0network/HTTP errors,wall120.860s.
Full Qwen calibration gate rejected before anyGET/POST; no full run created.
Existing Gemma source reused with0newgeneration. Agreement statusawaiting_judges;
no Kappa/matrix/coverage/categories or semantic accuracy invented. CSV header only.
50blinded random human calibration tasks ready (10/type,seed42). Additional25
agreement-random and25targeted await both full calibrations; selection-bias and
human-review instructions documented. Oracle sensitivity protocol prepared only.

196tests passed37.94s; Ruff lint/format75files passed. Tests cover known metrics,
bootstrap query clusters/undefined cases, config/secrets, fresh252synthetic,
resume/gating/isolation, blind payload/samples, truthful pending state. Prior
artifact hashes and Stage3/3.1 verification passed; old living files snapshotted.
Report:docs/annotation/multijudge/REPORT.md, verification/method manifests alongside.
STOP after failed technical prerequisite; no additional generation/retry/tuning,
Audit/Production/Test,Graded Oracle,router or stage4. Need separately authorized
LM Studio response diagnosis/new smoke before full Qwen252. No individual model
judgments/evidence/rationale disclosed; human Store untouched.

## Qwen3.8-27B alternative: smoke completed, technical gate failed

User requested trying already installed Qwen3.8-27B. API confirmed exact model ID
qwen/qwen3.8-27b. Added separate configs/annotation32/judges_qwen38.yaml for
Gemma+qwen38; original config,env,previous results and frozen runtime unchanged.
Pre-generation docs/annotation/qwen38/METHOD_MANIFEST.json and run plan registered
input/membership/prompt/schema/guidelines/config/code hashes and git revision.
Actual smoke run-7ed93d06d278:10processed,0accepted,10null-review,
40POST30retries,40empty extracted content/invalid_json,0network/HTTP errors.
Wall614.796s;pairmean61.453/median54.454/p9588.878s;
input40416/output4218tokens. Full Calibration not started. Actualmodelconfirmed.

13judge tests passed9.92s; no runtime changes, previous196suite not repeated.
290protected files including.env/oldconfig/Gemma/Qwen3.5/results/reports verified;
Stage3/3.1 original-source verification passed. Analysis command with newconfig
returnedawaiting_judges: no fake coverage/Kappa/matrix/categories. Raw response
envelope absent in frozen trace, so JSON-in-reasoning cause shown for earlier
Qwen3.5 cannot be asserted for Qwen38 without separately authorized diagnostics.
Report/commands:docs/annotation/qwen38/REPORT.md and README.md.
STOP after failed smoke; no more POST,fullcalibration,Audit,Production,Test,
Graded Oracle,router or stage4. Human labels untouched and model items blinded.

## Qwen38 thinking off: single-pair smoke passed; stop after one pair

User disabled server thinking and explicitly requested one calibration-pair smoke.
Separate run one-72942da85a1c:1/1accepted,1POST0retry,JSON/schema/exact evidence
valid. Wall10.421s,input857/output81tokens. Response modelqwen/qwen3.8-27b,
content_length361,reasoning_content_length0,reportedreasoning_tokens0,finishstop.
Same frozen runtime/prompt/schema/validator/guidelines/env. Separate diagnostic
runner saved before request with manifest/code/input/config hashes. First item
from previous registered smoke membership; no old grades reused. No human Store
writes; itemgrade/evidence/rationale and n=1class histogram not disclosed.
Original/previous-result hashes verified. Runner py_compile and realAPI validation
passed; full tests not rerun because runtime unchanged. Report at
 docs/annotation/qwen38_thinking_off/REPORT.md. This is not a10-pair pass or
semantic validation. Registry's earlier failed smoke remains unchanged.
STOP after this onepair; no additional generation/fullcalibration/Audit/Production/
Test/Graded Oracle/router/stage4 without a subsequent user request.

## Qwen2.5-7B-Instruct selected as second annotator candidate; onepair passed

User supplied exact IDqwen2.5-7b-instruct,confirmed installed in localAPI.
Separate Gemma+Qwen25config created;Qwen38 retained as proposed arbiter.
Run one-659d17033961:1/1accepted,2POST1retry,first invalid_evidence then valid
exact quote;JSON/schema2/2,evidence1/2,wall2.932s,input1722/output170tokens.
No reasoning tokens in either response;content populated;finishstop.
Same annotation_v2/schema/guidelines/validator/feedback/env/runtime;new separate
runner compiled and executed,protected hashes andStage3/3.1 verified unchanged.
No itemlevel grade/evidence/rationale or n=1grade histogram exposed to human.
Roles are provisional,not quality validation. Reportdocs/annotation/qwen25/REPORT.md.
STOP after onepair. No10-pair gate/fullCalibration/arbitration/Audit/Production/
Test/Graded Oracle/router/stage4. No bulkgeneration authorized by this result.

## Matched smoke + provisional three-judge consensus completed

User authorized10B/10C smoke,consensus implementation/tests,offline forecasts only.
Clarified C=Qwen3.8-27B instead of initially unavailableQwen3-8B. Registered common
10fromExtendedGemma50,seed42,2/type,selectionusesonlymembership/types,notgrades.
A matching10replayedfrompreservedrecords,noGemmaPOST. Separateconfig/roleamendment.
B smoke-587aec9bec45:9accepted,7first,15POST5retry,6invalid_evidence attempts,
6disputedamong9valid,wall207.670s,input14153/output1234,reasoning0.
First C run interrupted for thinking/emptycontent,2complete records retained.
User disabledthinking again;oneprobe1/1passed;then agreednew10 C run
smoke-1c831634c15b:10acceptedfirst,10POST0retry,wall164.491s,input9559/output1117,
reasoning0throughout. Probe/failed-run outputs not reused in matched final smoke.

Added consensus.py,consensus_smoke.py,consensus_report.py,tests andMakealiases.
Final versionconsensus-user-rules-v2 follows requestedmajority rule;disputedflags
remain asrecommendedreview,separate frommandatoryrequires_human_review.
7provisional,3mandatoryhuman,8recommendedinclflags,priority1,primaryrandomaudit1;
unanimousall3eligible0,sofullagreementauditmanifestempty,not fabricated.
A/B exactagreement2/9=22.2%,quadraticKappa0;disagreement7/9,policyarbiter7/10,
CmatchesA2/B4/neither1of7. Not humanaccuracy;Qwenfamilyerrorsmaycorrelate.
Forecast252/264/1511/2027d10–50%,observed70%,humanconditionalranges/uncertainty
preparedonly. NeitherAuditnorProductionwereopened. Labels/history/sourcesstored
separately,nohuman/adjudicatedStorewrites,originalIDs/pool/prompt/guidelines/schema/
validator/retryfeedback/.envunchanged. Individualmodeloutputswithheld.

212tests passed40.01s;Rufflint+format79filespassed. Includes knownmetrics,
policy cases/invalid/disputed/priority/majority/no-average,blindarbitercallback,
checkpointresume,matchedselection,offline3judgeforecasts/blindreviewerexports.
505protectedfilesandStage3/3.1hashesverified. Source/configsnapshotsretained.
Reportdocs/annotation/consensus/REPORT.md,commandsREADME.md,VERIFICATION.json.
STOPaftercomparativesmoke. No fullCalibration/Audit/Production/Test,GradedOracle,
router/stage4 or automaticnewPOST. Humanreview/controlledserverpresetfreeze
recommendedbeforeanyfurthergeneration;B9/10isnot98%engineeringacceptance.

### 2026-12-27 — повторный fresh smoke трех моделей

По отдельному разрешению выполнен `triple-fce7edcdc197`: одинаковые 10 Calibration
пар заново для Gemma/Qwen2.5/Qwen3.8-27B, без переноса прежних ответов.
Принято 10/10,9/10,10/10; first-attempt 9/10,7/10,10/10. 36POST,6retries,
reasoning0,network/HTTP0. Consensus предварительный7/10; обязательная ручная
проверка3/10, рекомендованная с disputed8/10. 214tests passed и обновленные
2integrationchecks passed, Ruffpassed.735предыдущих файлов иStage3/3.1 unchanged.
Отчет: `docs/annotation/triple_smoke/REPORT.md`. Генерация остановлена;
полная Calibration/Audit/Production/Test/Oracle/router/stage4 не выполнялись.

### 2026-12-27 — запуск полного Multi-LLM Calibration

Пользователь разрешил полный Calibration и отдельно подтвердил исследовательское
исключение для Qwen2.5 с smoke acceptance90% при обычном пороге98%. Порог не менялся.
Run `calibration-eab3d2b90e1c` зафиксирован до POST: все252пары заново Gemma и
Qwen2.5, затем Qwen3.8-27B только на расхождениях валидных A/B. Невалидные оценки
остаются None и не голосуют. `.env` и frozen method сохранены; preflight840priorfiles,
Stage3/3.1 verificationpassed.217tests passed83.37s, final3workflowtests passed37.17s.
Отдельный worker запущен, TCP/models passed, начат Gemma. Это статус запуска,
не итог полного эксперимента. Автоматический report.json появится по завершении.
Документация: `docs/annotation/consensus_calibration/README.md`.
Audit/Production/Test/Oracle/router/stage4 не разрешены.

### 2026-12-27 — типовые обоснования в human UI

По запросу пользователя добавлены 20 заданных им шаблонов R0.1–R3.6 в
Streamlit annotation32. Список фильтруется по самостоятельно выбранному relevance;
текст редактируемый, Evidence остается обязательной точной цитатой. В human
judgment/export записываются код/версия шаблона, факт редактирования и версия UI.
Старые judgments не переписываются; LLM и frozen Calibration code не менялись.
2 Streamlit AppTest прошли, Ruffpassed. Документ: docs/annotation/RATIONALE_TEMPLATES.md.

### 2026-12-28 — реальная human–LLM оценка Calibration

Пользователь подтвердил завершение разметки и поручил продолжить анализ.
Зафиксирован полный независимый human export alex_1:252пар/25query; t1не включён.
Multi-LLM calibration-eab3d2b90e1c завершён 27.12 22:28MSK: A250/252,B242/252,
C158/159accepted; consensus150/252,mandatoryreview102,recommended164.
Новый offline evaluation-alex1-v1: Gemma Accuracy.444/QWK.642; B.182/.301;
C.608/.776 на отобранных158; consensus.527/.787 на150. На одинаковых150 Gemma
Accuracy.573 противconsensus.527; binary accuracyconsensus.873 противGemma.780,
paired delta+9.33pp95%CI[4.08,15.17]. Exact-accuracy/QWK улучшение не установлено.
Не путать selective coverage59.5% с результатом на всех252. Unflagged consensus88:
Accuracy.568,binary.875. Production automatic acceptance рекомендованHOLD;
proposed criteria не утверждались, formalPASS/FAIL и methodfreezeне создавались.

В переписке ранее был rawmodeloutput дляitem-1927: потенциальная экспозиция
зафиксирована; posthoc исключение этой пары не меняет вывода. Human252 использует
неизменённые пользовательские rationale templates; это provenance, не подтверждение
правильности. Подготовлены9кандидатов экспертного разбора, adjudicatedlabels0.
45релевантныхtests passed1.60s,Ruffpassed,sourcehashes+Stage3/3.1verified.
Отчет docs/annotation/calibration_evaluation/REPORT.md, frozenexport/metrics/CI/
errors/queue artifacts/annotation/stage32_calibration_evaluation/evaluation-alex1-v1.
НовыхLLM/retrievalзапросов,Audit/Production/Test/Oracle/router/stage4нет.

### 2026-12-28 — содержательная проверка девяти спорных примеров

По запросу пользователя прочитаны полные вопросы/targets и все сохраненные оценки
девяти diagnostic-review кандидатов. Неслепое assistant proposal по guidelines3.1-v1:
humanпредпочтительна8/9 (item-1044пограничная0/1); item-0072предпочтительно1
вместоhuman2, совпадаетA/C. Exactmatches сэтимпредложением наотобранных9:
human8,A3,B0,C5. Это НЕ representativeaccuracy/независимаяexpertvalidation и
НЕ adjudicatedqrels. Страты были заранее отобраны изошибокhuman1/model0, поэтому
обобщение на252не допускается. Сохранены отдельные предложения/evidence/rationale/
sourcehashes, исходныеhuman/LLM/export/статистическийотчетнеизменны.
См. docs/annotation/calibration_evaluation/ASSISTANT_REVIEW.md и
artifacts/annotation/stage32_calibration_review/assistant-review-v1/review.json.
НовыхAPIзапросов/Audit/Production/Test/Oracle/routerнет.

### 2026-12-28 — Calibration v2 Gemma4 26B A4B IT завершена

По отдельному полному заданию пользователя выполнены inventory, LAN/models check,
smoke и автоматический fresh252 проход, три шкалы, сравнения и querybootstrap,
PNG300dpi/SVG, диагностика и отчёты. Фактический modelIDgoogle_gemma-4-26b-a4b-it,
configtemp0,max_tokens512,concurrency1,timeout180,retries3,annotation_v2/schema/
exactvalidator/feedbackunchanged. Нет навыковadaptive-rag-dataset/oracle в каталогах;
использованаrepoметодика. Matplotlib3.11.2 установлен только.venv-annotation;
основнойuv.lock/старыйannotationlockнеизменны.

Smokesmoke-8b36a3f0521a:10accepted,11POST1retry40.31s. Gatepassedбезhumanmetrics.
Calibrationcalibration-78258c3deec0:252fresh,248accepted4nullreview,285POST33retry,
Schema100%,exactevidence87.0%attempts,first233/252,reasoning0,truncation0,
wall998.586s=16.64min. ScaleAAccuracy.5363,MacroF1.4748,QWK.6978,
binary.8347,severe.0968. ScaleBAccuracy.7782,F1.6440,QWK.7687;ScaleC.8347.
PairedcommonE4B246:ΔAccuracy+.09350,CI[.04838,.14008];ΔQWK+.05405,
CI[-.00904,.12151]. Не утверждать преимуществоQWK. Грубые расхождения не уменьшены.
Qwen3previous actualIDqwen/qwen3.8-27b (НЕ8B),conditionalcommon155;
consensuscommon147; allmodels104. Cohort/coverage/nullnot-evaluated разделены.
Одинhuman252 frozenexportSHA2eb760ba... неизменен; никаких исправленийSQLite/
labels. Sensitivityбезitem-1927.10posthocdiagnosticcasesпрочитаны;item-0077 и
item-1052кандидатынеоднозначногоhumanreference, безadjudication/reannotation.

225tests passed77.41s+4targeted7.97s,Ruffpassed88files,independent108metricchecks/
18matrices,exactoffline replay.2592previousfiles иStage3/3.1 verified unchanged.
11отчётов,48графиков×PNG/SVG=96файлов. OutcomeHOLDautomaticProduction;
заданныеqualityориентирынедостигнуты,formalPASS/Auditfreezeнет.
Артефакты artifacts/annotation/stage32_gemma4_26b, документация
 docs/annotation/gemma4_26b/README.md. STOP послеv2. НетAudit/Production/Test/
retrieval/GradedOracle/router/Stage4/gitpush. Повторнаяручная252не требуется.

### 2026-12-28 — Stage 3.3 Oracle Sensitivity, exploratory offline

По отдельному заданию проведён анализ 25 Calibration queries / 252 пар без API,
retrieval или новых judgments. Протокол сохранён до scoring. Проверено 100
исходных Source Anchor cells по rankings/qrels. Human: 25 полных вопросов;
Gemma E4B: 23; Gemma 26B: 21; Qwen2.5: 16 полных, 3 с IDCG=0, primary N=13;
Qwen3.8: 3 селективных; Consensus: 1, недостаточно для агрегата.
Missing не заменяются нулём. Pooled IDCG включает 2 anchors вне Top-5.

Human A: Oracle=0.894400, hybrid_rerank=0.854354, Gap=0.040046,
95% CI [0.007141; 0.081707]. Human B Gap=0.045902; C=0.044965.
На общих Human/Gemma26B 21 вопросах ΔGap=0.000343,
CI [−0.015885; 0.017810]; это не эквивалентность. Exact optimal sets: 11/21;
unique winner меняется в 5/16 случаях. Human-evaluated regret=0.030878,
CI [0.006383; 0.064409]. Selected−fixed=0.016796,
CI [−0.037733; 0.077128]; преимущество выбора по LLM не установлено.

Дополнены Calibration v2 scale B/C: confusion, P/R/F1, kappas и distributions.
Все 7 заданных Markdown artifacts, CSV/JSON/replicates, 9 PNG 300 dpi + 9 SVG.
228 tests passed in 77.96 s; Ruff passed; 1336 независимых числовых проверок;
3224 прежних файла неизменны; точное воспроизведение 3 JSON + 2 CSV.
Каталог artifacts/oracle_sensitivity; docs/oracle/sensitivity/README.md.
HOLD automatic Production сохранён. Нет Audit/Production/Test/API/retrieval/router.
Это не confirmatory Graded Oracle. Этап 4 требует отдельного решения.

### 2026-12-28 — Stage 4.1 разрешён, начат missing retrieval

Пользователь отдельно разрешил weak Source Anchor router baselines, missing
Train/Validation retrieval и CPU training. Production graded qrels HOLD сохранён.
Аудит: исходные Train3606/Validation745; исключены511 запросов reserved50 групп,
ещё34 Train queries из lexical duplicate components, связанные с Validation.
Итог Train3061/Validation745, source overlap0, exact overlap0, component overlap0.
Certified paraphrase-family IDs нет; page/normalized/Jaccard>=.85 — proxy.

План и критерии зарегистрированы до fit. Stage3 rankings/config/source/corpus hashes
проверены; переиспользованы894 queries (149 Train+745 Validation). CUDA FP16,
прежние BM25/dense индексы reused. Benchmark20: mean1.0763s, ETA оставшихся~52min;
gate complete rankings/native-cache equivalence пройден, full missing2912 запущен.
Текущий status: artifacts/stage4_1/manifests/retrieval_status.json.
Не запускать дубликат worker. После retrieval нужны обучение/evaluation/reports/QA.
Отдельная .venv-router, новые CPU зависимости, основной uv.lock неизменен.
10 targeted tests passed; synthetic end-to-end fixture не является результатом
реального обучения. Это статус запуска, не итог Stage4.1.
Документ docs/routing/STAGE4_1.md. Нет LLM/LMStudio/Audit judgments/Test/Production
annotation/BGE fine-tuning/git push. Human judgments неизменны.

### 2026-12-29 — Stage 4.1 завершён (exploratory)

Завершены все 3806 запросов × 4 стратегии: 894 query rankings проверены и
переиспользованы, 2912 рассчитаны заново на прежнем CUDA FP16 runtime.
Retrieval worker wall=3294.34 s; benchmark20 mean=1.0763 s/query.
Train3061 / Validation745; исключены 511 reserved-group и 34 duplicate-linked
Train queries. Все найденные page/exact/lexical components разнесены, certified
paraphrase groups отсутствуют. 225 Train all-zero исключены из classifier fit;
regression сохраняет их реальные нулевые score vectors. Optimal sets сохранены.

В фиксированном бюджете обучены 9 моделей, оценены 32 политики.
Validation weak Source Anchor Oracle=0.901743, hybrid_rerank=0.831420.
Primary Ridge(all)=0.835694, delta=0.004274, paired source-group bootstrap95%CI
[-0.005051;0.015473], Holm p=1; recovered gap=6.08%. Преимущество не установлено.
Лучший observed cost-aware Ridge epsilon0.02=0.838001, CI delta
[-0.004300;0.019746], reranker route rate79.06%; estimated cost saving19.86%.
Это posthoc exploratory candidate, не новый primary и не online latency result.
Лучший LR ablation BGE+technical=0.756421; quality regression лучше по point scores.
Практический comparator hybrid_rerank сохранён; гипотеза ВКР не подтверждена.

239 tests passed80.90s, Ruff lint(line-length120) и default format105files passed.
Независимо проверены15224cells/76280metric checks, primary CI replay, epsilon
choices, embedding hashes, 16figure files PNG300dpi/SVG;3276previousfiles unchanged.
До first fit исправлен parent tokenizer path пятью относительными symlinks на
pinned revision; веса/registered source не менялись. Исходный .gitignore побайтно
восстановлен после обнаруженного migration-test сбоя; полный pytest повторён.
Неудачные технические попытки сохранены отдельно. После обучения повторялись
только отчёты/QA через finish --resume-after-training; fit timings сохранены.

9отчётов, models/registry, quality predictions, CSV/JSON, 8PNG+8SVG:
artifacts/stage4_1/. См. docs/routing/STAGE4_1.md и reports/STAGE4_1_SUMMARY.md.
Production graded qrels HOLD. Нет Test/Audit judgments/Production annotation/
LLM/LMStudio/fine-tuning/push. Stage4.1 завершён; остановиться, автоматически
не продолжать обучение, retrieval или следующий этап.

### 2026-12-29 — Stage 4.2 Router Failure Analysis завершён

По отдельному разрешению выполнена только offline диагностика сохранённых
Primary Ridge(all) predictions и weak Source Anchor scores Validation745.
Новых fit, retrieval, model/embedding inference, LLM/LMStudio или judgments нет;
локальный pinned tokenizer использовался только для token count. Train scores
агрегированы только для контекста targets; Test/Audit/Calibration для подбора
решений не использованы. Registered pool/Primary Ridge/гиперпараметры неизменны.

До расчётов Stage4.2 зарегистрированы пороги near-ties0/.01/.02/.03/.05/.10,
определения switch/missed, length bins и small-group N20, fractional ties.
Правила и prior-file hashes: artifacts/stage4_2/plans/. Validation уже наблюдалась
раньше; это exploratory регистрация диагностических правил, не новый blind test.

Exact actions:25beneficial,16harmful,70neutral,634no-switch. Возможности133/745;
missed108, включая104no-switch. Суммы Gap52.390336, gross gain10.973933,
harmful loss7.789681, net delta3.184251, regret49.206084. Вредные переключения
поглощают70.98% выигрыша; no-switch misses дают82.00% всего regret.
Средняя delta0.004274 и исходный CI[-.005051;.015473] не изменены.
High gap>=.10:130queries/99.60%Gap; near-ties0–.03 не меняют counts,
при.10 остаются130opportunities/105missed. Это частично дискретность weak metric,
не устойчивость к semantic-label noise. All-zero26 отдельно, nonzero denominator719.

Ridge absolute predictions сжаты; relative-advantage vsFixed R2=.03187/.03765/.04958,
recall положительного преимущества7.50%/8.14%/25.81% (отдельно3alternatives).
Train mean targets ниже Validation на~.04–.05; causal decomposition/irreducibility
не установлены. Все query types/length/technical flags/source groups сохранены;
малые и перекрывающиеся страты отмечены. Полные optimal/near-optimal sets,
fractional mass и incidence отдельно, без объективизации deterministic tie-choice.

250tests passed81.64s; Rufflint120/defaultformat109files passed. Независимая
проверка15261scalarchecks,14839previousfiles unchanged,byte-exact replay19files.
5отчётов,17CSV,metrics/per_query JSON,9PNG300dpi+9SVG; final source snapshots,
verification/completion manifests. См. docs/routing/STAGE4_2.md и
artifacts/stage4_2/reports/ROUTER_FAILURE_ANALYSIS.md.
Stage4.3 предложен, но НЕ начат: отдельный grouped Train cross-fitting/utility
objective после согласования; простая разность targets при том же линейном
Ridge без clipping алгебраически не создаёт новый method. Никаких обещаний gain.
Production graded qrels HOLD сохранён. STOP после4.2; следующий этап требует
отдельного согласования. Прежние Stage3/4.1 результаты и модели не изменены.

### 2026-12-29 — Stage 4.2B — начат FreshStack LangChain

Пользователь разрешил полный внешний exploratory experiment, не только инфраструктуру.
План зарегистрирован до scoring; pinned LangChain203queries/49514raw corpus rows,
49505uniqueIDs после official dictionary last-row-wins(2IDcollisions/9extra rows).
639nuggets/43346nativejudgments;2217query-positive/11575all-nugget-negative,
203positive-IDCGqueries. Raw паркет71591678bytes, меньше2GiB, толькоLangChain.
Independent import43346checks passed;7targeted tests passed.
Запущен один GPUworker с64-document embedding checkpoints, ожидаемый index~1h.
CPUfinisher ожидает его и продолжит812cells/evaluation/reports/QA. Не дублировать.
См. artifacts/stage4_2b_freshstack/status.json и docs/routing/STAGE4_2B_FRESHSTACK.md.
Frozen Ridge/pool/прошлые результаты не меняются, HOLD сохранён. Другие домены
reserved; originalTest/Audit/Calibration не используются. Это in-progress, не итог.

### 2026-12-29 — Stage 4.2B FreshStack LangChain завершён

Полный exploratory external development pilot завершён:203queries,49514raw
corpus rows/49505uniqueIDs,639nuggets,43346nativejudgments,2217binary positive pairs.
Official last-row-wins для2collidedIDs/9extra rows; original parquets/IDs/qrels
сохранены. Только LangChain,71591678downloaded parquet bytes; другие domains reserved.
Published LangChain test осознанно раскрыт как development pilot, не итоговый Test.

Получены812/812real CUDA retrieval cells с прежним pool4/pinned models, архив50
из тех же candidate/rerank50,Top10/context5 unchanged. nDCG5:BM25.198237,
Dense.159410,RRF.227914,заранее выбранныйFixedrerank.147045. Oracle.340240,
Gap.193195,95%CI[.163428;.227132],116/203positiveGap. FrozenRidge.192954,
Δ+.045909,95%CI[.008392;.085914],Holmp.038396,family4,bootstrap2000seed42.
Recovered23.76%,regret.147286;73beneficial/60harmful/69neutral/1no-switch,70missed.
Observed best fixedRRF posthoc;Ridge−RRF−.034960,conditional descriptive
CI[−.063389;−.006871]. DatasetA сохранённыеGap.070323/Δ.004274/recovered6.08%
не пересчитывались; неодинаковые labels/corpora не допускают причинного сравнения.

Ключевое ограничение переноса:BM25выбран184/203;rawQhat[−17.831;49.931],
599/812вне0–1,clipping-created maximal ties133/203. Точная линейная декомпозиция
локализует экстремальный масштаб вtechnicalблоке со frozenStandardScaler:
max|вклад|49.031 противmax.172дляTFIDF/embedding. Никаких изменений clipping,
scaler,weights,features,order,argmax/routes или fit. Положительный Δ к прежнему
Fixed не доказывает выученную адаптивность/подтверждение гипотезы ВКР. RRF/rerank
имеют одинаковыйTop50set;unknownTop5rerank57.54%,не экспертный semantic gold.

260tests passed89.01s (6oldsklearnFutureWarnings),после уточнений10targeted
FreshStack tests passed10.31s;Rufflint120/defaultformat passed. Independent
58733scalarchecks/43346nativejudgments/203queryembeddingprovenance/5official
Gitblobs;14910priorfiles unchanged. Real2queryGPUreplay:8cells/50IDs+rawscores
совпали;0newembeddingforwards,100additionalrerankerforwardpairs.
11reports,9PNG300dpi+9SVG,per-query CSV/qrels/rankings/bootstrap draws/source
snapshots/verification/completion manifests вartifacts/stage4_2b_freshstack/.
Команды и ограничения:docs/routing/STAGE4_2B_FRESHSTACK.md.

HOLD сохранён; нет oldTest/Audit/Calibration tuning,Productionannotation/LLM/
LMStudio/newmodels/routerfit/fine-tuning/newretrievers/gitpush. Stage4.3 — только
proposal:Train-onlycross-fitting/устойчивостьtechnicalfeatures/utility+safety,
не запуск. Stage4.4online latency отдельно;cached offline traces не online savings.
STOP после4.2B; дальнейший эксперимент требует отдельного согласования.

### 2026-12-29 — Stage4.3.1 завершён: frozen feature shift/extrapolation diagnostics

Выполнена отдельная CPU-only диагностика Train3061 и раскрытого FreshStack203,
без новых fit/encoder/retrieval/LLM calls. Model Ridge alpha10/lsqr,tol1e-4,
epsilonNone,feature order14233,technical41,bank/scaler/vocab/IDF и коэффициенты
Stage4.1 воспроизведены. Pipeline mismatch/NaN/Inf/imputation не обнаружены.
Train maximum23words/142chars/45BGEtokens;Fresh minima43/268/62:все203вышеTrainmax.
Основной shift:special,tokens,chars,words,dots,numbers; references/bins толькоTrain.
Mean|individual contribution|:words5.047,special4.776,chars3.789,tokens2.164.
Полные absolute203×4×14233 и relative-to-Fixed203×3×14233 arrays float64
восстанавливают raw predictions точно. Большие signed contributions компенсируются;
это арифметика модели,не causal semantic importance.

Подтверждены raw range[-17.830764;49.930728],195extremequeries/599out-of-range
values. Max ties до clipping0,после133,all1=52/all0=42. BM25routes184:132при
tied maximum,52unique. Raw-argmax route-only replay меняет35,24orderreplays —
до133routes; никакой оценки/выбора по retrieval quality и изменения старых routes.
Median nearest Train cosine.777477(Train,self-excluded)/.508244(Fresh); structural
RMS.700/42.895. Все203выше обоихTrainp95,но within-Fresh tie/BM25association
со structural RMS слаба(.060/.068); OOD flag не обосновывает полезный fallback.

Duplicate audit49514raw/49505unique:8identicalfullcopies+1text-order variant,
metadata identical;9898chars/same line multiset,перемещён stream-description block.
Содержательное противоречие не установлено. Exact text-version provenance blocker
зарегистрирован отдельно;3nativejudgments/1query,0Top50occurrences затронутогоID.
Корпус/qrels/Stage4.2B не исправлены/не пересчитаны; косвенный ranking effect не
оценивался. Разрешение версии или rescore требует отдельного решения.

270tests passed101.33s,6oldsklearnFutureWarnings;10targeted final tests passed7.73s.
Independent16320prediction/tiechecks,full decompositions,Train-only references,
blocked-fit verification,ASTno-fit,15byte-exact replay files,18043previous SHA
unchanged. Rufflint120/defaultformat122files passed.9reports+9PNG300dpi/9SVG,
CSV/NPZ/195extremeJSON,source snapshots,run/verification/completion manifests в
artifacts/stage4_3_1/. Reproduction:docs/routing/STAGE4_3_1.md.

Stage4.3.2 только проект:A Robust Ridge→D OOD abstention→B nonlinear→C headroom.
Минимально предложен A2configs+baselines,Train-only5outer×3inner groupCV/≤47fits;
расширение≤8configs отдельно freeze. Прежние+.02/positiveCI/p95≤1.2×Fixed
не ослаблены. Никаких кандидатов не реализовано/не обучено. HOLD сохранён.
STOP после4.3.1; Stage4.3.2 требует отдельной авторизации. Нет Test/Audit/Calibration
judgments,другихFreshdomains,Productionannotation/LLM/API/LMStudio/retrieval/push.

### 2026-12-29 — Stage4.3.2A: Robust Ridge Train-only nested CV завершён

До fit зарегистрированы протокол, exact transformations, memberships3061/505groups,
5outer×3inner,alpha1/10,utility1SEselection,D1p95/p99→Fixed,90multioutputfitbudget,
bootstrap2000/Holm7primary+6rawsecondary. Все scaler/TFIDF/winsor/robust/OOD
references только соответствующий foldTrain. A0 новый fold-specific контроль;
старый frozen Primary unchanged. Actual90fits,24textbanks,54technicaltransforms;
прогнозы fullTrain не использованы как OOF. Оба финальных технических исключения
сохранены: пустой heldout transform и CLI pickle class path. Additive finish
не меняет метод/OOF;87checkpointfits повторно не обучались,добавлены3finalfits.

Fixed nDCG5=.780530;A0=.776506;A1=.777180;A2=.778346;D1=.777971.
Oracle=.855267,Gap=.074737. A2−A0=.001840,CI[-.001024,.004777];A2−Fixed=−.002184.
Все robust-primary CI кA0/Fixed включают0;+.02не достигнут;отрицательный результат
по utility,не доказательство абсолютного отсутствия эффекта. A0createdties22,
A1/A2по2;out-of-range values.923%→.327%/.261%. A2harmful109vs124A0,ноbeneficial
97vs112,missed440vs425. D1abstention154(5.031%),33changed:6better10worse17neutral;
fallback vsownbase Δ−.0000228. Raw ablation не улучшает utility.
Final innerselection:alpha10обеихсемейств,D1A2,p95;внешнейоценкинет.

282tests passed94.25s(6oldsklearnFutureWarnings),14finaltargeted7.70s;
Rufflint120/defaultformat pass. Independent90models/281612scalarpredictions,
9183outerpredictions,24Train-onlyIDFbanks,6innerselections,7pairedCI reproduced;
fit blocked duringverification;18399priorSHA unchanged.9reports,6PNG300dpi+6SVG,
OOF CSV/NPZ,models/configs/fold/hash/statistics/source snapshots/verification/
completion вartifacts/stage4_3_2a. Инструкции:docs/routing/STAGE4_3_2A.md.
HOLD сохранён,duplicateIDprovenanceblockeropen,onlinep95неизмерен. NoValidation/
FreshStackevaluation/Test/Audit/Calibration/newretrieval/API/LLM/annotation/fine-tune/
nonlinearresearchfit/gitpush. Следующий этаптолькопроект;STOPпосле4.3.2A.

### 2026-12-29 — Stage4.3.2B завершён: nonlinear advantage / benefit-risk

До fit зарегистрированы два семейства,1065features A2technical41+BGE1024 безTFIDF,
B1HistGradientBoosting depth3/5,max_iter100,maxbins63;C1logistic alpha1/10,
foldTrain classconditional gain/loss,missingclasses handled. Threshold0/.01/.02/.05;
точные4.3.2Afolds3061/505groups,5outer×3inner,1SE/safety innerselection,
pairedbootstrap2000/Holmfamily6. Сохранены84bundles/252headcheckpoints,12600boosting
stages,24matchedoldpreprocessors,0newpreprocessfits/0controlrefits. Worker105.634s,
warnings0. FullTrain innerselectedB1depth3/.05,C1alpha10/.05;внешнейоценкинет.

Fixed.780530,B1.781960(Δ+.001430,CI[-.000840,.003521]),C1.780403(Δ−.000126).
B1−A0+.005454,unadjustedCI[.000754,.010190],ноHolmp.114589. Нетpractical+.02
иfamilywise superiority. B160switches:22benefit10harm28neutral;loss53.62%grossgain,
515/537missed,recoveredGap1.913%. C1только6switches:1benefit2harm3neutral,
536missed,3055noswitch. Brier.551208vsprior.560517неозначаетполезнуюадаптацию.
HeadroomAUC.558/.570,AP.231/.236vsbaseprevalence.175. Allzero225 retained;
12B1/2C1neutral switches. CountsнеизменныприnearTie.005/.01/.02;при.05
headroom532,missed510/531;qualitymeansнеизменны. Типы/длины/ties/ошибкиmagnitude
вCSVиотчётах,безposthocretuning;representation отличаетсяотRidgecontrols,
неприписыватьрезультаттольконелинейности/недоказыватьабсолютныйquery-onlyпотолок.

295tests passed98.48s(6oldsklearnFutureWarnings),13finaltargeted8.52s,Ruffpasses.
Independent252heads/202026scalarpredictions/C1probabilities,12innerselections,
6bootstrap/signflip/Holm,180reliabilitybins/24foldpreprocessrefs,22byte-exact
reports/tables replay;18847previousfilesunchanged.8reports,7PNG300dpi+7SVG,
NPZ/CSV/models/configs/folds/source/model/outputSHA/verification/completion в
artifacts/stage4_3_2b. Инструкции:docs/routing/STAGE4_3_2B.md.
HOLDиFS-TEXT-VERSION-PROVENANCE-001сохранены,onlinep95неизмерен. NoValidation/
FreshStack/reserved/Test/Audit/Calibrationevaluation/newretrieval/probe/LLM/expert
annotation/BGEfine-tune/poolchange/gitpush. STOPпосле4.3.2B;query-onlysearchне
продолжатьавтоматически. Следующиеprobe/cost-aware/expertvalidation/negative-result
направления — толькоproposal,каждоетребуетотдельногосогласования.

### 2026-12-29 — Stage4.3.3 Retrieval Probe Feasibility завершён

Registered beforefeaturequality/fit: Train3061/505groups,exactoldnestedfolds,
probe38fromactualarchivedBM25/Dense/RRFTop10, noqrel/anchor/ID/metrics/rerankfeatures.
Overlap20неимеется/неимитируется,retained10неполноечислокандидатов;poolparent50/
RRF60сохранён. Одинformat-onlysourceamendmentдоfirstextraction/fit ссохранением
исходнойрегистрации/кода;метод/searchspaceнетронут. P0B1OOFиз4.3.2B,0refits;
P1probe38/P2query1065+probe38,depth3/5×threshold0/.01/.02/.05,1SE/safetyinneronly.
252newheadfits/25200stages,24matchedpreprocessrefs/0newpreprocessfit. Worker94.086s.
No newretrieval/encoder/reranker/LLM. FullTrainP1/P2depth3,.05,notdeployed/evaluated.

P0.781960,P1.780591,P2.784281. P2−Fixed+.003752,CI[.001577,.006335],Holmp.0040;
P2−P0+.002322,CI[-.000210,.005153],Holmp.2553. Дополнительнаяutilityкquery-only
неустановлена,+.02недостигнут;exploratorypositivevsFixedнеconfirmatoryclaim.
P2:44benefit18harm89neutral,493/537missed,recoveredGap5.02%,loss38.07%gain.
HeadroomAUC/AP хужеP0,необъявлятьinformationceiling. Secondary2strategyOracleGap
.048253CI[.042853,.054310],367RRFwins1845ties849losses;theoreticalskip2212
incl225allzeroнеэкспертнаяэквивалентность/экономия. R2ΔFixed+.002755,secondary
Holmp.0024,93rerankskips,безотдельногобинарногоподбора/fit. DAGоплачиваетBM25/
Dense/RRFдажеприисходеBM25,queryembeddingодноспереиспользованием;onlinep95неизмерен.

305tests99.04s(6oldFutureWarnings),8targeted6.33s,Ruffpasses. Independent116318
probevalues,252models/202026predictions,12innerselections/6pairedtests,20byteexact
reports/tables replay;19585previousSHAunchanged.10reports,6PNG300dpi+6SVG,
probe/OOFNPY-NPZ/CSV/folds/models/source/config/outputSHA/verification/completion
вartifacts/stage4_3_3. Инструкции:docs/routing/STAGE4_3_3.md.
HOLD/FS-TEXT-VERSION-PROVENANCE-001сохранены. НетValidation/FreshStack/reserved/
Test/Audit/Calibration/LLM/новойразметки/новогоretrieval/BGEfine-tune/gitpush.
STOPпосле4.3.3;cost-aware/E2E/expertstudyтолькоproposal,отдельноесогласование.

### 2026-12-29 — Stage 4.4A завершён: quality–efficiency feasibility

До real retrieval зарегистрированы H2 отдельно от неизменной H1, Train300 seed42,
20 disjoint warm-up, exact3600 schedule, hardware/config/index/source hashes,
3repeats/single-query/pairbatch1, paired source-component bootstrap2000 и бюджеты.
Только Train3061 и существующая Source Anchor matrix; нет fit/LLM/external splits.
RTX3060Laptop6GiB, Ryzen7 5800H, CUDA13.2/PyTorch2.16/FP16, CPUthreads4.

3600/3600 основных выполнений,0retrieval failures. Initial worker остановился на
1234 из-за strict RRF score mismatch. Пользователь явно разрешил продолжение с
журналом/карантином; additive continuation выполнил2366, без повторов сохранённых.
Две сессии =>160warm-up; отдельный diagnostic80; итого3840pipeline executions.
9deviations/2queries:6RRFscore-only,3Denseorder. Идентичные corpustexts/vectors,
float32near-ties и RRF propagation; точный низкоуровневый источник старого1ULP
не доказан. Все300 сохранены для latency; matched quality–latency/replay только
строгий298subset. Исходные registration/source/worker/logs/observations сохранены.
Никакие старые rankings/quality не исправлялись; pool/precision/params неизменны.

Mean/p50/p95ms: BM25 19.500/14.203/22.230; Dense26.668/21.655/24.472;
RRF47.537/35.771/239.689; Rerank972.657/956.531/1205.135. RRF mean20.46x быстрее
Fixed; paired mean ratio .048874 CI[.045611,.052316]; p95ratio.198890
CI[.038800,.209297], tail-sensitive. Separate rerank inclusive987.255ms,
GPUforward914.972ms,tokenization60.120ms. No adaptive online/energy/throughput claim.

FullTrain rerank849better/1845ties/367worse; all225allzero retained.
BinaryOracle.828782 vsFixed.780530,Gap.048253 CI[.042853,.054310]. Exactunitcall
Oracle budgets0/.1/.25/.5/.75/.9/1 =>calls0/306/765/849/849/849/849,
quality.692418/.767257/.825660/.828782/.828782/.828782/.828782.
Epsilon0/.005/.01/.02 =>mincalls388/357/327/266; theoreticalsaving87.32/88.34/
89.32/91.31%, not measured policy savings/non-inferiority. Random-at388expected
quality.703587. Fixed Pareto on matched298: Dense dominated byBM25; other3not.
Lagrangian fullpool frontier explicitly approximate/estimated; post-probe common
work must still be paid. Recommend separately scoped adaptive reranking, not fit.

316tests passed99.73s(6existing sklearnFutureWarnings);11targeted pass1.03s;
Rufflint/defaultformat150files pass. Independent59721qualityscalarchecks,
44800latencychecks pluspairedCI reconstruction;34byte-exact reports/table replay;
20279priorfiles andStage3registered hashes unchanged.13reports,9PNG300dpi+9SVG,
CSV/JSON/NPY-NPZ,hardware/sample/session/source/checks/verification/completion.
One initial replay caught a report-text update during verification; numerical
checks passed; reports regenerated and final34file replay passed. No reretrieval.
See docs/routing/STAGE4_4A.md and artifacts/stage4_4a/STAGE_4_4A_SUMMARY.md.
H1 unchanged, H2 not confirmed; HOLD/FS-TEXT-VERSION-PROVENANCE-001 preserved.
STOP after4.4A. No4.4B/newrouter/Validation/FreshStack/Test/Audit/Calibration/LLM/
annotation/poolchange/fine-tuning/push without separate authorization.

### 2026-12-29 — Stage4.4B завершён с отрицательным gate; научные материалы готовы

Новое явное задание разрешило Train-only RAAR и условный переход4.4C, подготовку
4.5 и материалы5.1/5.2. Stage4.4A проверен по113outputSHA; не перезапускался.
До scientific fit зарегистрированы docs/thesis/PROTOCOL_SHORT.md/PROTOCOL_FULL.md,
конечная schema A1065/B38/C1103, точные прежние5outer×3inner folds3061/505groups,
бюджет396model fits/72scalers,PrimaryC formal inner selector и gate. Доступных
архивныхTop10 достаточно:0newretrieval/encoder/reranker/LLM calls. SourceAnchor
weak labels,225allzero retained.24oldA2transforms reused толькоmatchedfitIDs.

LogisticC.1/1,Ridgealpha1/10/100,Histdepth3/5×100iterations; seveninnerquantile
operatingpoints,innerδ>=-.01/saving>=.30/worstfoldδ>=-.03,иначеAlwaysRUN.
Actual396fits/72scalers завершены65.080sCPUwall.108Cdeprecationwarnings сохранены;
convergencewarnings0. Не расширяли пространство/пороги послеOOF.
A/B/heuristic—allFixed;C nDCG5=.775218,Fixed=.780530,δ=-.005312,
paired95%CI[-.009290,-.001454],Holmfamily5p=.064994. C2459calls/602skips,
saving19.6678%CI[16.6273%,22.6700%],ниже30%;триouterfoldsAlwaysRUN,нетmin15%
savingнакаждомfold. GateFAIL. FinalinnerнаfullTrainтакжеAlwaysRUN/M2alpha10.
Новыеonlinepipeline/benchmark4.4Cнеинициированы;adaptive latency/overhead/
throughput/resource saving NOT_MEASURED. Calls/pairsOOFтолькопрокси,неGPUэкономия.
FrozenPrimaryhistoricfullTrain.814843explicitin-sample;A0OOF.776506отдельныйконтроль.

330fulltests passed99.31s(6existingwarnings),14targeted1.21s;Rufflint/defaultformat
156filespassed. Independent396models/330588heldoutpredictions/105888scalerreferences/
116318probevalues/18innerselections/9183OOFactions/64281operatingactions/
32000bootstrapvaluesverified;20402previousfilesunchanged. No-fit/no-retrieval
replay34reports/tablesbyteexact. АналитическаяFPправкаnp.whereубрала1ULPложные
AlwaysRUNgrossgains;sourcefit/threshold/modelparameters/OOFroutesнеизменны.

Подготовлены13русскихdocs/thesisдокументов,включаядо-fitпротоколы,short/fullresults,
шестьтекстовдляВКР,FIGURES_INDEX,finalevaluationproposalиeditorialamendment.
Исходныепротоколыпослеfitнепереписаны.16PNG300dpi+16SVGсCSV/JSONданными;
историческиеfixedtimings4.4A300отдельноотновогоTrain3061quality. Синтезразделяет
Pilot200,Calibration25historicalreports,Validation745historicalreports,Fresh203
historicalreportsиTrain3061;rawreservedjudgmentsнеоткрывались.

Stage4.4B NEGATIVE_RESULT;4.4C BLOCKED_BY_GATE;4.5preparationCOMPLETED,independent
executionAWAITING_AUTHORIZATION,кандидатREJECTED_BY_DEVELOPMENT_GATE.
См.docs/routing/STAGE4_4B.md,STAGE4_4C.md,STAGE4_5.md;artifacts/stage4_4b/,
stage4_4c/,stage4_5/,thesis/. H1unchanged,H2неподтверждена,HOLD/provenanceblocker
сохранены. STOP:нетновогобюджета/fit/retrieval/LLM/разметки/Validation/FreshStack/
Test/Audit/Calibration/Production/pushбезновогоявногорешения.

### 2026-12-29 — Stage4.6A/B зарегистрирован и выполняется

Новое задание разрешило depth0/5/10/20/50 на Train3061, раскрытых Validation745
и FreshStack203, без нового router fit. Frozen protocols находятся в docs/depth/;
registration и samples — artifacts/stage4_6/plans/. Inventory: Dataset A имеет
только Top10 => разрешён минимальный full50 replay3806; FreshStack203 имеет полные
Top50, conflicting duplicateID не встречается, прежний provenance blocker открыт.

Первый worker остановился после87Train+5Validation points на …00105: RRF rank10
имеет другой ID/text; все8endpointmetrics совпали, rerank50 Top10IDs/scores exact.
По отдельному явному решению пользователя зарегистрирована additive поправка:
логировать ID/score deviations при совпадении всех8metrics, без исключений/повторов;
metric mismatch по-прежнему STOP. depth46_resume выполняется, исходный worker/
protocol/source SHA сохранены. Проверять status.json и logs/continuation.log;
не запускать duplicate. Main4500 timing и batchcontrol идут после quality replay.

Первый полный suite344passed100.68s; после additive checker16targeted passed.97s.
21916previousfiles unchanged; registered inputs19 verified,60actual prefix sample
checks passed. Это не завершённый научный результат/не GO. Новые labels/LLM/Test/
Audit/Calibration/Production/newmodels/fine-tuning/push отсутствуют, HOLD сохранён.

### 2026-12-30 — Stage4.6A/B завершён: depth feasibility GO, не обученный controller

См.docs/depth/ORACLE_DEPTH_RESULTS_SHORT.md и docs/routing/STAGE4_6.md.
3806full50qualityreplays/203archivalFSreconstructions,80actualprefixchecks.
4500main+100warmup+240batchcontrol,0executionfailure/0OOM; all300owncontracts
совместимы поcandidateorder/RRF/prefixscores/Top10, безcohortизменений.
Approvedamendment сохранён отдельно, историческиеoutputs/source/protocolimmutable.
Batch1retained:4/8/16meancontrol1315/1433/1459ms vs1122ms и60scoredeviations
каждый; rankdeviations6/3/3. No extra4500same-batch repetitions.

Train nDCG5 depths0/5/10/20/50=.692418/.734183/.764003/.776163/.780530.
Train-selected Fixed20retention99.4405%,60%pair saving. OwnTrain300mean487.308
vs1179.660msFixed50,58.6908%savingCI[58.2901%,59.0855%];p95631.360/1440.208.
DepthOracle.838100,Gap.057570CI[.051765,.063807]; exactperquery8410pairs,
94.5051%saving,45queriesrequire50. Meanquality0loss2925pairs/98.0889%saving;
99%target2600pairs/98.3012%saving,38.3012ppadditionalvsFixed20. Meanconstraints
harm359/420queries respectively while compensatinggains: notperquerysafety.
Val20retention99.0562%,13require50. FS0=.227914>FS50=.147045;99%costOracle0pairs
is alreadyachievedbyfixedRRF, not proofadaptiveoptimizationneededthere.
GOmainregistered feasibilityonly; noNI/learnability/H2confirmation or4.6Cexecution.

348fulltests passed100.41s(6existingwarnings);18targeted2.72s;Rufflint170formatpass.
Independent160360metricvalues/128288allocations/40069DPstates/4500timingcells;
200450candidate-text/4009queryhashes,21916previousfilesunchanged.14requested
reports/protocols+diagnostic;15PNG300dpi+15SVG,DPproof/trace,bootstraparrays,
rawmeasuredresources/MILPbounds/executionaccounting/completionseal.8646fullpipeline
executions+80directprefixcalls,282200successfullyscoredpairs. Firstsessionfull
hardwarecapturecontentnotarchivedbeforestartupoverwrite;SHA/runtimepreserved,
no timingcellranthere;continuationfullcapturecoversallmeasuredtimings (documented).
HOLD/H1/provenanceblocker unchanged; nofit/newlabels/LLM/Test/Audit/Calibration/
Production/newmodels/fine-tuning/gitpush. STOPafter4.6A/B;nextstage separatelyauthorized.
