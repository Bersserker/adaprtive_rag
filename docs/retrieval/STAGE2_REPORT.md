# Stage 2: retrieval implementation and engineering checks

Updated 27 December 2026. **Stage 2 complete:** the user approved downloads,
both pinned models are installed and `make stage2` passed, including a real
four-strategy CUDA smoke. This report contains no Oracle or retrieval-quality result.

## Implemented pipelines

`src/adaptive_rag/retrieval/` implements BM25, dense retrieval, Hybrid RRF and
Hybrid + Rerank. All use the same immutable dev_v1 chunks and deterministic
`chunk_id` tie breaking. BM25 uses k1=1.5, b=0.75 and a technical Unicode
tokenizer. Dense retrieval uses normalized 1024-dimensional CLS embeddings and
exact NumPy cosine search. Each backend supplies 50 candidates. RRF sums
`1/(60 + rank)` with one-based ranks over their union. The reranker scores the
first 50 fused candidates using raw classification logits. Each strategy saves
10 ranked chunks and identifies the first 5 as context. No generator was run.

The neural adapters use PyTorch and Transformers, local files only, no remote
code. Maximum input length is 8192; truncation counts are recorded. Batch size
is 1, CUDA uses float16 and CPU uses float32. Automatic CPU fallback records
the actual device; explicit unavailable CUDA fails. Both real adapters and simultaneous model execution passed on the RTX 3060
Laptop GPU. This verifies the configured five-query smoke, not arbitrary future
sequence lengths or batch sizes.

Index caches cover corpus text/IDs, configuration, model revisions, software,
device/dtype, hardware and implementation hashes. Payload hashes are checked
before reuse; corruption fails instead of silently rebuilding. Query embeddings
are computed inside each measured pipeline. CUDA synchronization, warmup,
repetitions, index/model loading time and online retrieval time are separated.

Every run saves `run_manifest.json`, `rankings.jsonl`, `timings.jsonl` and
`errors.jsonl`, including input/output hashes, configuration, seed, dependencies,
hardware and Git state. An error produces a failed manifest and nonzero exit;
it is never replaced with a zero score or an omitted query.

## Actual checks

| Check | Outcome |
|---|---|
| `make audit-dev` | Passed; corrected binary-pilot data remain valid |
| `make check` | Ruff/format passed; **66 tests passed** |
| `make retrieval-smoke` | Passed: 10 authored fixture chunks, 5 queries, 20 query × strategy cells, 40 timings; explicit encoder/reranker test doubles |
| `make retrieval-bm25-smoke` | Passed: **7908 real chunks**, 5 pilot train queries, 5 cells, 10 CPU timings |
| Initial `make retrieval-neural-smoke` | Failed explicitly before approval because local weights were absent; retained as historical evidence |
| `make prepare-models APPROVED_MODEL_BYTES=4586557909` | Passed: package build, 42 locked optional packages installed, 16 verified model files downloaded |
| Final `make stage2` | Passed: audit, 66 tests, fixture smoke, real BM25 and real four-strategy CUDA smoke |
| Raw/dev_v1 hash verification | All four raw files and all 25 prepared outputs unchanged |

Tests cover hand-calculated BM25/cosine/RRF, ties, candidate limits, cache
invalidation/corruption, download authorization guards, split/profile separation,
full smoke-cell coverage, error propagation and the five-query execution limit.
Fixture vectors and scores are authored test doubles, not BGE model results.

The final real smoke used 7908 shared chunks and five pilot train queries,
producing all 20 query × strategy cells and 40 measured repetitions. Both
BM25 and dense indexes were reused with verified hashes. Both models executed
on CUDA in float16, batch size 1. No input or query-passage pair was truncated.
Dense indexing was built once during a separate three-strategy preflight
(139.67 seconds including sparse indexing); final cache loading took 393.50 ms.
Final initialization of both models took 8666.40 ms, excluded from online timing.

| Strategy | p50 ms | p95 ms | Timed repetitions |
|---|---:|---:|---:|
| BM25 | 12.39 | 120.71 | 10 |
| Dense | 29.26 | 77.29 | 10 |
| Hybrid RRF | 52.67 | 161.66 | 10 |
| Hybrid + Rerank | 922.51 | 1070.44 | 10 |

These are small engineering measurements from five queries × two repetitions
following warmup, not scientific performance evidence or a reliable p95 estimate.
The preflight ran while weights were still downloading; its timings must not
be combined with final measurements. No Recall, MRR, nDCG, Best Fixed, Oracle Gap
or bootstrap CI was calculated. The smoke selects up to one query per available
query-only type before filling five slots; the 200-query pilot was not executed.
Query answers and source anchors are excluded from the retrieval interface.
Test contents were not used; no router, generator or LLM annotation was run.

See [STAGE2_REPORT.json](STAGE2_REPORT.json) for exact run paths, hashes and
machine-readable outcomes. Full local run artifacts are ignored by Git.

## Reviewed models and remaining resources

| Model | Pinned revision | License | Selected file bytes |
|---|---|---|---:|
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181) | `5617a9f61b028005a4858fdac845db406aefb181` | MIT | 2,293,315,801 |
| [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e) | `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e` | Apache-2.0 | 2,293,242,108 |

Metadata and configuration inspection preceded the approved download. The reviewed
file allowlist, sizes and LFS SHA-256 or Git blob digests are in
`configs/retrieval/models.json`. Selected model/tokenizer downloads total
**4,586,557,909 bytes (4.59 GB)**. Optional runtime wheels from the locked
compatible Linux/Python environment add an estimated **3,165,763,857 bytes
(3.17 GB)**. The combined download estimate is **7,752,321,766 bytes (7.75 GB)**;
HTTP overhead, installed/unpacked files and cache space are additional. Reserve
about 20 GB of free storage pending actual installation measurements.
[RESOURCE_PLAN.json](RESOURCE_PLAN.json) records the package-level estimate.

The host CUDA recheck confirmed an RTX 3060 Laptop GPU with 6144 MiB VRAM,
4281 MiB free before inference. A real PyTorch CUDA tensor operation passed;
the final neural run used CUDA 13.2 rather than CPU fallback. NumPy 2.5.5,
PyTorch 2.16.0+cu132 and Transformers 4.57.6 are installed. GPU access required
execution outside the sandbox, which hides device nodes; the same terminal
commands work in a normal host session. Free disk remained sufficient.
All 16 selected files passed size/digest checks; no `.part` files remain.
`artifacts/models/download_manifest.json` records per-file SHA-256 values.
No model training was performed. The source distribution was checked to exclude
raw/processed data, generated artifacts and secrets. Build outputs and models
are ignored by Git.

## Reproducible preparation and verification commands

The user approved this volume on 27 December 2026. A combined command now
builds the project distributions, installs the locked optional runtime and
downloads the pinned model files in sequence:

```bash
make prepare-models APPROVED_MODEL_BYTES=4586557909
```

`make build` builds the wheel and source distribution in ignored `dist/`.
It does not train models. The download checks every selected file and reuses
only verified existing weights. A changed model revision requires a separately
reviewed allowlist/configuration; the command does not resolve a moving latest.
The explicit byte argument is checked before any build/install/download step.
Individual steps remain available:

```bash
make model-plan
make setup-models
make download-models APPROVED_MODEL_BYTES=4586557909
make retrieval-neural-smoke
make stage2
```

`download-models` and `prepare-models` default to a zero budget and reject the
request before download (before build/install for `prepare-models`). The explicit
byte argument is still required despite the recorded user approval. Existing
model files are verified and reused; corrupt files fail instead of being silently
overwritten. `stage2` does not install optional packages or download weights.

The initial failed neural attempt remains recorded. The final successful run is
`artifacts/runs/stage2_neural/stage2-1798321544109486631-12c1d063/`.
The only observed model-loading warning was a nonfatal `torch_dtype` deprecation
from Transformers. Stage 3, the full pilot matrix/pooling, quality metrics,
router training and test access remain outside this task. Binary anchors are
still incomplete pilot labels and do not provide confirmatory graded evidence.
