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

Stage 3.1 is complete under the subsequent explicit user request. See
`docs/annotation/STAGE31_REPORT.md` and `docs/annotation/README.md`: offline
extended Pilot analysis, blinded 2027-pair package, disjoint 25-query calibration
and 25-query human audit subsets, local Streamlit app, local-only LLM draft
module, QA tools and separate `docs/oracle/GRADED_ORACLE_PROTOCOL.md`.
All original stage-3 registered files/artifacts remain unchanged; optional
annotation dependencies have a separate lock and environment. 96 tests and
original-artifact verification passed. No actual human/LLM judgments or graded
Oracle have been created. Do not treat pending disagreement data or synthetic
tests as independent annotation evidence. The user required stopping after 3.1:
no stage 4, test access, router training, bulk LLM annotation or new retrieval.

The user accepted stage 3.1 and authorized stage 3.2 infrastructure, calibration
workflow and Windows migration preparation. Read `docs/PROJECT_STATE.md`,
`docs/NEXT_STEPS.md`, `docs/SETUP_WINDOWS.md`, `docs/MIGRATION.md` and
`docs/annotation/stage32/WORKFLOW.md`. Use additive `adaptive_rag.annotation32`
entrypoints; original stage-3.1 code/results are retained. The exact prior 32
curated files are snapshotted under `artifacts/annotation/stage32/prior_stage31`.
Do not confuse synthetic technical judgments with real annotation evidence.
Current real human/LLM judgments are absent, local LM Studio is unavailable and
no model was downloaded. Audit is locked until full independent calibration and
an immutable method/criteria freeze. Current iteration permits infrastructure
and technical checks only, no production/Graded Oracle/stage 4/router/test.
Remote support is optional and explicit; no external LLM requests were made or
authorized for this iteration. Secrets belong only in the local ignored .env.
No automatic git push; preserve original registered uv.lock and stage-3 plan.

Latest stage3.2 instruction supersedes Windows migration and remote-cloud setup:
keep the project on Ubuntu; use the existing .venv-annotation as a LAN client of
LM Studio on Windows/RTX5070, expected model google/gemma-4-e4b. Read
`docs/annotation/LM_STUDIO_LAN.md`. Only local loopback/localhost or an explicitly
allowlisted RFC1918 IPv4+port are permitted; cloud mode is disabled. Preserve
.env and never print credentials. The pasted server IP is masked as xx.x.x.2 and
no .env exists; actual IP is required before network diagnostics/real smoke.
Authorized generation is only ten calibration pairs, two per query type, seed42,
saved under artifacts/annotation/stage32_lan/smoke separately from all judgments.
No generative model/server installation/download on the Ubuntu client. No mass
calibration/audit/production/test/retrieval/Graded Oracle/router. After the ten-pair
smoke stop. Until an actual host is supplied report blocked, not fabricated results.

The actual user-provided LAN endpoint is now 10.0.85.2:1235. A new ignored .env
was created without a key. The permitted check outside sandbox network limits
returned TCP timeout after10s, before GET/models; no POST/smoke executed.
Current blocker is TCP reachability, superseding the earlier missing-IP status.

Latest user .env correction uses10.0.85.2:1234; only stale allowlist port1235
was synchronized to1234, preserving other fields. New outside-sandbox TCP check
timed out10.006s before /models; no smoke/generation. Current endpoint port1234.

User clarified LLM is in VPN. Optional LLM_NETWORK_INTERFACE=outline-tun1 now
binds only client TCP/HTTP sockets (no global route changes/fallback); same
RFC1918 host/port allowlist and no redirects/proxy/cloud. Actual VPN TCP passes
but GET/models closes before HTTP status (remote_disconnected).173 tests passed.
No POST/smoke; need Windows VPN topology/address ownership to resolve access.

Latest Windows adapter output exposed physical Ethernet192.168.1.85/24. Direct
LAN /models passed; .env now uses192.168.1.85:1234 and empty interface, preserving
key/generation settings. Real authorized10-pair smoke completed(run-f1ae0bdd0504):
9 valid,1 rejected exact-evidence whitespace;13 POST including3 retries. All10
were attempted; do not resume/repeat generation or run calibration without new
authorization. Model google/gemma-4-e4b confirmed; metadata unknown.173 tests
passed. Stop here; see docs/annotation/stage32_lan/REPORT.md.

Latest request accepted initial smoke and authorized annotation_v2+feedback and
one extended50-pair calibration smoke. Completed extended-17c8d554a5eb:
regression item-0255 plus49 new pairs,seed42,10/type.50/50 accepted,47/50 first
attempt;54 POST,4 retries on3pairs;4 intermediate invalid_evidence,0network
errors. Initial run/prompt/output hashes and Stage3/3.1 originals preserved.
Exact evidence, scale0-3, disputed rules and .env/network unchanged.180 tests
passed. Read docs/annotation/stage32_extended/REPORT.md and reviewer-only
CALIBRATION_REVIEWER_GUIDE_RU.md. STOP after this extended smoke; no full
calibration/audit/production/test/Graded Oracle/router/stage4 or new generation
without further authorization. Technical acceptance is not semantic accuracy.

Latest authorization accepted extended smoke and permitted one full252-pair LLM
Calibration with unchanged annotation_v2/schema/exact validator/guidelines/retry
feedback and.env/LAN. Completed run calibration-c9f6cd63feec:252 processed,249 accepted,3 requires_human_review,278 POST,26 retries,0 network errors.
All252 pairs processed fresh; no smoke reuse. Separate calibration run/LLM Store
and accepted export, null-grade review cases separate.183 tests passed; UI ready
for independent manual calibration in parallel with separate human Store.
DO NOT disclose individual calibration grades/evidence/rationale or semantic
hypotheses until independent human completion. Only aggregate technical metrics
may be shown. Do not compare accuracy/kappa/F1 yet. See coordinator-safe aggregate
report docs/annotation/stage32_calibration/REPORT.md and reviewer instructions.
STOP:await independent human annotation. No further generation, Audit,Production,
Test,Graded Oracle,router or stage4 without further authorization.
