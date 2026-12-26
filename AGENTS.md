# Repository guidance

Read `oracl/AGENTS.md`, `oracl/PROMPT.md`, `oracl/PROTOCOL.yaml`,
`oracl/RUNBOOK.md` and `docs/PROGRESS.md` before experiment work. Apply the
methodology in those files across the working repository. Execute only the
stage requested by the user; a structural cleanup does not advance stages.

Working paths:

- `thesis/`: manuscript and bibliography.
- `research/`: literature notes, earlier calendar and manuscript review.
- `docs/`: current implementation plan, resources, progress and inventory.
- `docs/originals/`: preserve original Word documents.
- `oracl/`: staged experiment instructions and draft protocol.
- `archive/imports/`: historical inputs, not working copies; preserve contents.

Use `README.md` and `docs/REPOSITORY_MAP.md` for current paths. Historical logs
may mention former root-level locations. `CODEX_TASK.md` is a manuscript editing
task, not authorization to edit the thesis during unrelated implementation work.
Reconcile its earlier Recall@5/mean-latency proposal with the draft experiment
protocol before scientific evaluation; do not silently change either hypothesis.

The user subsequently approved `data/processed/dev_v1` preparation and
`binary_pilot` source-anchor qrels for a preliminary Oracle study only. See
`configs/evaluation/pilot_binary.json`, `configs/data/dev_v1_review.json` and the
mode documentation in `oracl/PROTOCOL.yaml`. Binary positives use grade 1 and
unjudged pairs are numerically zero only during pilot scoring. They are not
verified graded labels. Keep the original raw-data audit strict. This approval
does not authorize model execution, router training, test access, or a
confirmatory thesis claim during the data-preparation iteration.

The subsequent request authorized stage 2 implementation and engineering
checks. The user approved approximately 7.75 GB of downloads on 27 December
2026; both pinned BGE models and the optional runtime are installed. Stage 2
completed with `make stage2`: audit, 66 tests and real four-strategy CUDA smoke
passed. See `docs/retrieval/STAGE2_REPORT.md`. Use
`make prepare-models APPROVED_MODEL_BYTES=4586557909` for sequential project
build/runtime setup/verified downloads. Stage 3 metrics, the full pilot, router
training and test access remain outside the completed stage 2 task.

The user now requested stage 3. Its exploratory binary-pilot protocol and exact
membership/config/code hashes are registered in `docs/oracle/STAGE3_PLAN.json`.
Follow `docs/oracle/STAGE3_PROTOCOL.md`; do not edit the registered files after
scoring starts. Stage 3 uses 745 validation queries to choose Best Fixed and
200 independent train pilot queries for Oracle/CI, with no test or router training.

Stage 3 is now complete. See `docs/oracle/STAGE3_REPORT.md`: 75 tests, 2980
selection + 800 pilot cells, independent verification passed. Binary Oracle
Gap=0.072995, 95% CI [0.048983, 0.099089]; numerical signal passes, but the
research gate is HOLD for independent graded pool/evidence review (2027 blank
pairs). Do not train a router or open test based solely on these surrogate labels.
Registered method/code/config files remain immutable; only execution metadata
in the development section of `oracl/PROTOCOL.yaml` was updated. Confirmatory
fields and draft/null-freeze settings are unchanged.
