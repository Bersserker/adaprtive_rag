# Resources and readiness

Stage 3 update, 27 December 2026: the full local Binary Pilot Oracle finished
in about 22 minutes 29 seconds, with no new model/data downloads or training.
CUDA float16/batch 1, both indexes reused. Model initialization 8905.637 ms;
index loading 341.428 ms; 2980 selection and 1600 pilot online timing records.
The 2027-pair pool remains entirely unjudged. See `oracle/STAGE3_REPORT.md` for
actual p50/p95, hashes and the HOLD for verified annotation.

Stage 2 update, 27 December 2026: the user approved the download volume.
NumPy 2.5.5, PyTorch 2.16.0+cu132 and Transformers 4.57.6 are installed. Both
pinned BGE models passed size/digest checks: 16 files, 4,586,557,909 bytes.
The optional runtime wheel estimate was 3,165,763,857 bytes, approximately
7.75 GB combined downloads; see `retrieval/RESOURCE_PLAN.json` for the original
package-level estimate. `make stage2` passed, including real simultaneous model
execution on RTX 3060 Laptop GPU in float16, batch 1, without CPU fallback.
Use `make prepare-models APPROVED_MODEL_BYTES=4586557909` for the sequential
build/install/download command. Model loading/indexing and small-run latency are
recorded separately in `retrieval/STAGE2_REPORT.md`. Earlier inventories below
are historical; they do not represent the installed environment now.

Measured on 26 December 2026; timezone Europe/Moscow. Exact command output,
exit codes and input hashes are in `STAGE0_INVENTORY.json`. Values are an
inventory snapshot, not an experimental performance measurement.

## Stage 1 update

The tables below retain the original system-interpreter inventory. Stage 1 added
an isolated `.venv` with the local package, pytest 9.2.0, ruff 0.17.8 and their
small dependencies; exact versions are in `uv.lock`. Runtime ML dependencies
remain absent. Build backend hatchling 1.33.0 is pinned. About 13 MB of licensed
corpus/train/eval/license files were downloaded with verified hashes. No models,
test/judge files or paid services were used. Dataset readiness failed on four
missing source anchors, four cross-split duplicate families and absent graded
qrels in the initial source. The user then approved a separate binary-pilot
cleanup: dev_v1 data is prepared/audited with no new downloads or model runs.
See `data/DEV_V1_REPORT.md`. Independent graded annotation remains future work.

## Available environment

| Resource | Observation | Implication |
|---|---|---|
| CPU | AMD Ryzen 7 5800H, 8 cores / 16 logical CPUs, x86_64 | CPU schema/metric work and later small smoke are plausible; no throughput measured |
| RAM | About 31 GiB total, 26 GiB available at inspection | Recheck peak use for real indexing; availability is time-dependent |
| Swap | 8 GiB; unused at inspection | Not a substitute for VRAM or a latency guarantee |
| Disk | About 45 GiB available on the workspace filesystem, 82% used | Workspace and `/tmp` share the filesystem; do not count them as separate capacity |
| Python | `/usr/bin/python3`, 3.12.3, no active virtual environment | Meets preferred version; `python` command is absent |
| uv | `/home/alex/.local/bin/uv`, 0.11.7 | Available as an executable; not installed as a package in system Python |
| pip | 24.0, system Python | Do not modify the global environment; create an isolated project environment later |
| NVIDIA tooling | `nvidia-smi` exists, exits 9: cannot communicate with NVIDIA driver | GPU model, driver version and usable VRAM are unconfirmed; no GPU assumed |
| CUDA compiler | `nvcc` absent | Toolkit not detected; this alone does not determine future PyTorch runtime compatibility |
| PyTorch | Not installed in inspected Python | `torch.cuda.is_available()` cannot be checked in this environment |

Update after host recheck: RTX 3060 Laptop GPU is confirmed; RTX 5070 is not. The table above preserves the initial sandbox observations.
Do not repair drivers or install CUDA as part of this stage. Before GPU work,
verify on the actual execution host: driver/device/VRAM, compatible PyTorch
build, successful CUDA tensor operation, peak allocated memory and CPU fallback.
If the driver failure is due to the restricted session, verify in the intended
execution environment; do not infer that the physical machine has no GPU.

## Dependency status and later installation plan

Installed in the inspected system interpreter: PyYAML 6.0.1 and pip 24.0.
Not installed there: torch, sentence-transformers, transformers, NumPy, SciPy,
scikit-learn, rank-bm25, faiss-cpu, pytest, ruff, pandas, pyarrow.
This is not a scan of every interpreter on the machine.

| Stage | Needed software | Resource decision before use |
|---|---|---|
| 1 | Isolated Python 3.12 environment; PyYAML, pytest, ruff; standard-library JSONL/CSV and hashes | Establish pyproject and lock from actual installs; no heavy ML packages needed for source/schema checks |
| 2 | NumPy, torch/sentence-transformers and required tokenizer stack; rank-bm25 or equivalent | Pin compatible package/model revisions; determine CPU/CUDA build, weight sizes, peak RAM/VRAM and batches |
| 3 | Metric implementation, grouped bootstrap; NumPy; plotting only as needed | Validate hand-calculated metrics and matrix completeness before scoring |
| 4 | scikit-learn, sparse TF-IDF, lightweight classifier | Fit vocabulary/scaler/model only on train; training prohibited until oracle gate passes |
| 5–6 | Optional frozen local generator and plotting/report tooling | Agree model/license/context budget and generation subset; avoid paid APIs unless explicitly approved |

No package versions beyond measured installed versions are claimed compatible.
FAISS, pandas, pyarrow and orchestration libraries are optional, not baseline
requirements. There is no dependency installation or lockfile yet.

## Data, models and human resources still needed

| Resource | Current status | Acceptance evidence |
|---|---|---|
| K8s Docs RAG Bench | Candidate name only; no verified URL/license/revision, corpus, qrels or splits | Stage 1 authoritative source and license, version, inventory and schema/qrels audit; no large download |
| Fallback technical corpus | Proposed fixed Kubernetes documentation revision | Agreed scope, revision, license and per-file hashes; independent query/evidence annotation plan |
| Query and relevance annotations | None in repository | Stable IDs, verified evidence, grade rubric 0–3, query categories and provenance; judged-zero vs unknown distinguished |
| Pilot | No pilot data or approved minimum | Agreed representative development-only sample and independent groups; older 40–60 estimate is not a precision guarantee |
| Human review | Availability and effort unknown | Qualified annotator plus independent reviewer/adjudicator where feasible; track actual reviewed count/time and limitations |
| Embedding and reranker | BGE-M3 and BGE-reranker-v2-m3 proposed, not downloaded | Confirm licenses, immutable revisions, file sizes, runtime support, measured memory and batch size |
| Generator | Model and budget unspecified | Agreed frozen model/revision, prompt, context budget, common evaluation subset, correctness/groundedness judgment method |
| Sealed test storage | No test split exists locally | Split/access policy and final confirmation procedure; prevent accidental development reads |
| Adaptive RAG skills | Four requested skills absent from session catalog and searched local skill paths | Use `oracl` fallback; do not install unknown skill packages merely to satisfy the names |

Manual annotation planning: measure minutes per query and per pooled evidence
candidate on a small approved dev sample, then budget `queries × review time`
plus independent review/adjudication. Do not claim expert agreement before it
is measured. Authentic engineer questions are desirable; their absence must be
reported. Source existence and licensing checks belong to stage 1 and were not
represented as completed here.

## Budget estimates to prepare before downloads

No reliable total GB, runtime, or download budget can be specified without model
file manifests, corpus size and tokenization. Use explicit calculations rather
than treating free disk as permission to download:

```text
raw embedding bytes = number_of_chunks × embedding_dimension × bytes_per_value
weight lower bound  = parameter_count × bytes_per_parameter
run matrix cells    = eligible_dev_queries × 4
ranking rows        <= queries × 4 × saved_ranking_depth
```

For illustration only, 100,000 vectors × 1,024 dimensions × 4-byte values
occupy 409,600,000 bytes (~391 MiB), excluding text, metadata, sparse indexes,
copies and backend overhead. Neither chunk count nor dimension is an observed
project value. Weight storage excludes activations, tokenizer data, CUDA context,
reranker pair batches and runtime workspaces.

Before a download request, enumerate exact files/revisions and total bytes,
cache locations and duplicate copies, corpus/index/embedding/ranking budgets,
peak RAM/VRAM, temporary conversion space and a disk reserve. Start models
sequentially and small batches on verified hardware; measure rather than assume
concurrent fit. Keep raw/processed data, indexes, weights, package caches and
generated results outside Git. Store reproducible metadata without secrets.

Stage 0 incurred no model/dataset download, package install, paid API call,
indexing, training, metric computation or generation.

## CUDA recheck — 26 December 2026, approximately 23:11 MSK

Read-only diagnostics outside the sandbox succeeded. Host GPU is NVIDIA GeForce
RTX 3060 Laptop GPU; driver 620.73.04. `nvidia-smi` reports 6,144 MiB total,
1,006 MiB used and 4,795 MiB free at the second measurement (dynamic values).
CUDA driver API initialization (`cuInit`) returned 0; device enumeration returned
one GPU. Driver API version is 13050 (CUDA 13.5 compatibility), which does not
establish an installed CUDA Toolkit or a working PyTorch build. CUDA device API
reports 6,082,134,016 bytes of total device memory; retain this separately from
the nvidia-smi framebuffer total rather than treating them as identical measures.

The initial failure was specific to the sandbox, where NVIDIA device nodes were
not visible. Host CUDA is available. PyTorch remains absent from the inspected
interpreter, so a tensor operation and model memory check remain future work.
No drivers, dependencies or models were installed. GPU runs need a context with
access to the host GPU; planning should use measured free VRAM and small batches.
