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

Latest user methodological amendment authorizes Multi-LLM Judge calibration:
reuse completed Gemma, independent Qwen smoke10 then full252 only if technical
smoke passes; no other models/downloads/Production/Audit/Test/Oracle/router.
Read docs/annotation/multijudge/{README,REPORT,ORACLE_SENSITIVITY_PROTOCOL}.md.
Exact operator-supplied Qwen ID qwen3.5-9b confirmed by existing LAN /models.
.env and frozen annotation_v2/schema/guidelines/validator/feedback unchanged.
New judges.yaml config and additive judge_* / judges modules implement sequential
isolated stores, fresh calibration gate, grouped agreement/CI and blind sampling.
Real Qwen smoke run-9967b593c9ba FAILED:10 processed,0 accepted,40 POST including
30 retries,all40 empty message.content/invalid_json,0network/HTTP errors,
wall120.860s. No full Qwen Calibration started. Do not retry/tune automatically.
Gemma calibration-c9f6cd63feec reused pointer-only,0newGemmaPOST. Real intermodel
metrics/categories/coverage absent, awaiting Qwen; do not fabricate them.
Random human50 ready; added agreement-random25 and targeted25 await both judges.
Original Audit264 closed.196tests passed; prior artifacts verified unchanged.
STOP: needs separately authorized diagnosis of empty Qwen response and successful
new technical smoke before full Qwen252. No further generation in this iteration.
Individual model grades/evidence/rationale remain hidden from independent human.

Latest user authorized trying already installed Qwen3.8-27B as a new independent
candidate. Exact API ID qwen/qwen3.8-27b confirmed. Separate unchanged-runtime
config configs/annotation32/judges_qwen38.yaml (Gemma+qwen38); original judges.yaml
and.env preserved. Real smoke run-7ed93d06d278 completed10pairs,0accepted,
40POST30retries,all40empty content/invalid_json,0network/HTTP errors,
wall614.796s. Full Qwen38 Calibration not started; technical gate failed.
Only13judge tests rerun/pass9.92s; previous full196suite not rerun (no runtime
changes).290protected files and Stage3/3.1 hashes verified unchanged.
Read docs/annotation/qwen38/{README,REPORT}.md. Qwen38 config must be passed via
JUDGES_CONFIG for new candidate commands; default stays historical Qwen3.5 config.
Agreement remainsawaiting_judges, no actual intermodel metrics fabricated.
STOP after this failed smoke; no additional generation/retry/parameter changes,
Audit/Production/Test/Graded Oracle/router/stage4. Need separate decision about
server structured-output diagnosis. Individual model labels still blinded.

Latest user disabled thinking on LM Studio and explicitly authorized ONLY ONE
new Qwen38 calibration-pair smoke. Completed separate one-72942da85a1c under
artifacts/annotation/stage32_qwen38_off_one/runs:1/1accepted,1POST0retry,
JSON/schema/exact evidence valid,wall10.421s,input857/output81tokens.
Observed content_length361,reasoning_content_length0,reasoning_tokens0,finishstop.
Same immutable prompt/schema/validator/guidelines and.env. No raw reasoning
fallback. See docs/annotation/qwen38_thinking_off/REPORT.md. Individual grade/
evidence/rationale and single-item class distribution withheld from human.
STOP after this ONE pair. It does NOT satisfy the10-pair gate; no full Calibration,
Audit/Production/Test/Oracle/router/stage4 or automatic further generation.

Latest user selected qwen2.5-7b-instruct as second primary annotator candidate;
Qwen38 remains proposed arbiter. Exact installed API IDqwen2.5-7b-instruct confirmed.
Added separate configs/annotation32/judges_qwen25.yaml (Gemma+qwen25), no edits
old configs/env/runtime. One diagnostic calibration-pair smoke one-659d17033961
completed:1/1accepted,2POST1retry(first invalid_evidence),wall2.932s,
JSON/schema2/2,evidence1/2,reasoning_tokens0both,contentnonempty,finishstop.
Report docs/annotation/qwen25/REPORT.md, provisional rolesROLE_ASSIGNMENT.json.
No arbitration/full Calibration started; onepair doesnot pass10-pair gate.
STOP after this diagnostic. Individual grades/evidence/rationale withheld.
No Audit/Production/Test/Oracle/router/stage4 or automatic further generation.

Latest user authorized matched10-pair Qwen2.5 smoke, independent arbiter smoke,
consensus module/tests/offline metrics/forecasts only. User clarified C as
qwen/qwen3.8-27b (NOT initially proposed unavailable Qwen3-8B). Active config
configs/annotation32/judges_consensus.yaml:Gemma A,Qwen2.5 B,C internal keyqwen3
maps to exactQwen3.8-27B. Registered sample drawn from ExtendedGemma50 membership,
seed42,2/type,without predictions; selection.json beforePOST. No newGemmaPOST.
B smoke-587aec9bec45:9/10accepted,7first,15POST5retry,6invalid_evidence attempts,
6/9accepteddisputed,wall207.670s. Initial C smoke-6bdfdff737b6 interrupted after
positive reasoning/emptycontent,2completedrecords; preserved separately.
User disabled thinking again and approvedoneprobe:one-bab93768695c1/1accepted,
1POST,reasoning0. Then agreedfresh10 C smoke-1c831634c15b completed10/10first,
10POST0retry,reasoning0,wall164.491s. No probe grades reused.
Final consensus-user-rules-v2 implements explicitmajority as provisional even
withdisputed flags, preserving separate review_recommended.7/10provisional,
3/10mandatoryhuman,8/10recommendedinclflags,priority1;randomprimaryagreementaudit1,
all-three-unanimouseligible0;human review not performed. Primaryagreement2/9,
quadraticKappa0;not accuracy. Sourcejudgments/history/decisionhashesseparate.
212tests passed40.01s,Ruff79filespassed,505protectedhashes+Stage3/3.1verified.
Read docs/annotation/consensus/{REPORT,README}.md and VERIFICATION.json.
STOP: no fullCalibration/Audit/Production/Test/GradedOracle/router/stage4.
Smoke labels are not expert qrels. No automatic new generation. Store model
version/quantization/preset/hardware-state uncertainties honestly. Individual
judgments/evidence/rationale remain hidden from independent human reviewers.

Latest user authorized one fresh smoke of all three registered models on the same
10 calibration pairs. Completed `triple-fce7edcdc197` under
`artifacts/annotation/stage32_triple_smoke`: fresh Gemma10/10 accepted (9first),
Qwen2.5 9/10 (7first,1null review), Qwen3.8-27B10/10 (10first).
36POST/6retries,0network/HTTP errors,reasoning_tokens0 all three. No prior judgments
reused. Frozen parameters/prompt/schema/validator/guidelines/.env preserved.
Provisional consensus7/10,mandatoryhuman3/10,recommendedincludingdisputed8/10.
See `docs/annotation/triple_smoke/REPORT.md`:214tests passed,updated2integration
checks passed;735previousfiles andStage3/3.1 hashes unchanged. Additive
`triple_smoke` and offline `triple_report` entrypoints; no human Store writes.
STOP after this repeat. No bulkCalibration,Audit,Production,Test,Oracle,router
orStage4. Keep individual judgments blinded until independent human completion.

Latest user authorized FULL Multi-LLM Calibration and explicitly approved a
run-specific Qwen2.5 research exception to the ordinary >=98% technical gate
(smoke9/10). Gate code unchanged. New run `calibration-eab3d2b90e1c` prepared and
launched via additive `annotation32.consensus_calibration`: fresh252 Gemma,
fresh252 Qwen2.5, then blind independent Qwen3.8-27B only valid A/B grade conflicts.
Manifest fixed before POST; no old judgments reused. Frozen env/prompt/schema/
guidelines/evidence/retry/generation parameters unchanged. Invalid=null review,
no vote. Checkpoints per pair, raw response history per attempt, model usage/
latency/reasoning metadata, isolated LLM exports, provisional consensus history.
Worker is detached: read its `status.json`, `worker.json` and per-model progress
under `artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c`.
Do not start a duplicate worker; same-root resume skips saved records. Startup
interpreter-path failure before network was corrected; original diagnostic kept.
217tests passed83.37s; final3workflowchecks passed37.17s; Ruffpassed. Preflight
verified840priorfiles plusStage3/3.1; see docs/annotation/consensus_calibration/README.md.
CURRENT STATE: running, not completed. Inspect status before claiming results.
STOP automatically after Calibration. No Audit/Production/Test/Oracle/router/
Stage4. No human Store writes or disclosure of individual LLM judgments.

User subsequently requested optional predefined human rationale templates.
annotation32/app.py now offers all20user-suppliedtemplates filtered by manually
chosen grade; editable rationale, exact evidence required, no LLM output read.
Additive rationale_templates.py version human-rationale-templates-v1. New human
judgments store ui_version/template code/version/edited flag for later provenance;
legacy judgments untouched.2isolatedStreamlitAppTests passed;Ruffpassed.
See docs/annotation/RATIONALE_TEMPLATES.md. Frozen Calibration code/consensus,
model prompt/schema/guidelines/validator/params were not changed by this UI task.

Latest user completed human annotation and authorized continuing offline analysis.
calibration-eab3d2b90e1c COMPLETED27Dec22:28MSK:Gemma250/252,Qwen2.5242/252,
conditionalC158/159valid;provisional150/252,mandatoryhuman102,recommended164.
Humanalex_1 full252/25queries frozen to
artifacts/annotation/stage32_calibration_evaluation/evaluation-alex1-v1/human/;
t1excluded. Offline evaluation module/manifest/replay: docs/annotation/
calibration_evaluation/{README,REPORT}.md. Human-template UI used unchanged
rationalesall252. Potentialprior rawmodeloutput exposureitem-1927 identified from
conversation; posthoc sensitivityexclusion doesn't alter conclusions. Independence
not externally certified; singlehuman reference isn't expert consensus.
AAccuracy.444/QWK.642 (250),B.182/.301(242),C.608/.776(selected158),
consensus.527/.787(selective150). Same150AAccuracy.573 vsconsensus.527;
consensus binary.873 vsA.780,paired delta95%CI[.0408,.1517]. No established
improvement in exactgradeAccuracy/QWK; unflagged88Accuracy.568,binary.875.
Research recommendationHOLD automaticProduction, not a formal frozencriteria
PASS/FAIL. Nineexpert-reviewcandidates with blankadjudicationfields prepared;
no labels overwritten.45relevanttests passed1.60s,Ruffpassed,sourcehashes and
Stage3/3.1verified. No newgeneration. Preserve frozenhumanv1/modelresults.
Auditlocked;noProduction/Test/GradedOracle/router/stage4. Next method/generation/
Audit requires separate user decision. Read current report before furtherwork.

Latest user authorized full Calibration v2 of installed Gemma4 26B A4B IT plus
three-scale offline analysis, plots/reports/tests, with no human reannotation.
COMPLETED: artifacts/annotation/stage32_gemma4_26b/{run_manifest,completion}.json;
read docs/annotation/gemma4_26b/README.md before furtherwork. ExactmodelID
 google_gemma-4-26b-a4b-it. Frozenannotation_v2/schema/validator/guidelines/feedback,
temp0,max_tokens512,concurrency1,timeout180,retries3;envunchanged.10smoke passed
smoke-8b36a3f0521a10accepted11POST;auto full freshcalibration-78258c3deec0:
252attempted248accepted4nullreview,285POST33retry,Schema100%,evidence87.0%attempts,
reasoning0,truncation0,wall998.586s. ScaleAAcc.5363,MacroF1.4748,QWK.6978,
binary.8347,severe.0968. ScaleBAcc.7782/F1.6440/QWK.7687;ScaleC.8347.
Same246E4B ΔAcc+.09350,95%CI[.04838,.14008];QWKdeltaCI[-.00904,.12151].
Exploratory; no overall ordinal superiority claim. Previousarbiter is actual
Qwen3.8-27B, not8B:common155;consensuscommon147;allmodels104. Missing/invalid/
not-evaluated keptdistinct,nulls preserved acrossA/B/C. Humanalex_1 exportSHA
2eb760ba83dcb1f9b6a0d88f2ca0a12fa5e8ec05a5bac543f18fecb08bff11b1 andSQLite
unchanged. No additional human252 requested. Sensitivityexcludesitem-1927;
qualitative diagnostic10cases notadjudication;humanitem-0077/1052ambiguous.
225tests77.41s+4targeted7.97s,Ruff88filespassed,independent108checks/18matrices,
exactoffline replay,2592priorfiles unchanged.11reports,48plotsPNG300dpi+SVG.
Matplotlib3.11.2installedonly.venv-annotation;mainuv.lock/oldannotationlockunchanged.
STOP after v2: HOLD automaticProduction;nofrozenmethodPASS/Audit/Test/retrieval/
GradedOracle/router/Stage4/gitpush. Newprompt/model/scale/generation/Audit requires
new userdecision. Do not retry/relaunch completed generation. Requested
adaptive-rag-dataset/oracle skills were absent; repo-methodology fallback used.

Latest user authorized Stage 3.3 Oracle Sensitivity only, offline on Calibration
25 queries / 252 pairs. Completed artifacts/oracle_sensitivity; read
docs/oracle/sensitivity/README.md. Replayed 100 Source Anchor matrix cells.
Human complete: 25; Gemma E4B: 23; Gemma 26B: 21; Qwen2.5 primary: 13
(16 complete, 3 zero-IDCG); Qwen3.8 conditional: 3; Consensus: 1, insufficient.
Missing never becomes zero. Pool includes 2 extra anchors outside Top-5.
Protocol registered before scoring. Baseline hybrid_rerank; full optimal sets;
paired query bootstrap, 2000 iterations, seed 42. Human A Gap=0.040046,
CI [0.007141, 0.081707]; B=0.045902; C=0.044965. Matched Human/26B N=21:
delta Gap=0.000343, CI [-0.015885, 0.017810]; sets agree 11/21, unique change 5/16.
Human-evaluated regret=0.030878; selected-minus-fixed=0.016796,
CI [-0.037733, 0.077128]; no established selection advantage.
228 tests passed (77.96 s), Ruff passed; 1336 independent numerical checks;
3224 protected files unchanged; exact offline replay; 9 PNG 300 dpi + 9 SVG.
Original Stage 3/3.1/3.2 judgments, environment and locks unchanged.
Automatic Production remains HOLD. No Audit/Production/Test/API/retrieval/router.
Not a confirmatory Graded Oracle. STOP after 3.3; Stage 4 requires authorization.

Latest user separately authorized Stage 4.1 query-only router baselines on weak
Source Anchor labels, missing Train/Validation retrieval, fixed-budget training,
offline evaluation/statistics/reports. Read docs/routing/STAGE4_1.md and the pasted
Stage4.1 task. This supersedes STOP before router training; does NOT authorize
Test/Audit judgments/Production annotation/LLM calls/fine-tuning/push.
Frozen plan artifacts/stage4_1/plans/STAGE4_1_PLAN.json. Train3061/Validation745:
511 reserved-group queries and34 duplicate-linked Train queries excluded.
No page/exact/identified-component overlap; certified paraphrase groups absent.
Reused894 Stage3 queries; missing2912 retrieval running in a single worker, query
checkpoint/cache. Inspect manifests/retrieval_status.json and retrieval_worker.log.
Do not start a duplicate worker. Benchmark20 passed1.0763s/query, ETA~52min.
Existing verified CUDA FP16/models/indexes unchanged. Runtime .venv-router links
existing Torch/Transformers/Matplotlib plus isolated sklearn/scipy/joblib.
After retrieval, run frozen-budget trainer then report/verify/tests. Current
real model training has NOT started; ten targeted tests include a separate tiny
synthetic end-to-end fixture, not scientific evidence. Stop after Stage4.1.

Stage4.1 is now COMPLETED (2026-12-29), superseding the preceding running status.
Read docs/routing/STAGE4_1.md and artifacts/stage4_1/reports/STAGE4_1_SUMMARY.md.
3806queries/15224cells complete:894reused,2912new;Train3061/Validation745.
9models/32policies trained/evaluated, no tuning. PrimaryRidge nDCG5=.835694 vs
fixedrerank=.831420, delta=.004274,95%CI[-.005051,.015473],Holmp1;RecoveredGap6.08%.
No established quality improvement. Best observedRidge epsilon.02=.838001,
reranker79.06%,estimatedsaving19.86%;posthocdescriptive,notonlineorconfirmatory.
239tests passed80.90s,Rufflint120/format105passed;76280independentmetricchecks,
3276previousfiles unchanged,CI replay/embeddinghashes/epsilonchecks passed.
Original .gitignore restored; localvenv ignoresitself. Five parent-path tokenizer
symlinks point only to pinned revision files;weights/frozenfitcode unchanged.
9reports,8PNG300dpi+8SVG,serializedmodels/registry/CSV/JSON/completionmanifest.
STOP after4.1. No automatic refit/retrieval/nextstage/Test/Audit judgments/LLM/
Productionannotation/fine-tuning/push. ProductiongradedqrelsHOLD unchanged.

Stage4.2 now COMPLETED (2026-12-29), only offline diagnostics of saved Stage4.1
Validation745 Ridge(all) outputs. Read docs/routing/STAGE4_2.md and artifacts/
stage4_2/reports/{ROUTER_FAILURE_ANALYSIS,STAGE_4_3_PROPOSAL}.md. Plan/thresholds
registered before new diagnostics. No fit/retrieval/LLM/embedding inference or new
judgments. Same pool/Primary Ridge/parameters, original results immutable.
25beneficial/16harmful/70neutral/634no-switch;133opportunities,108missed incl104
no-switch. Harmful losses cancel70.98% gross gain. Relative advantage R2 .032–.050;
near-tie conclusion stable0–.10 on weak discrete labels, not semantic robustness.
250tests passed81.64s,Rufflint120/format109passed;15261scalarchecks,14839priorfiles
unchanged,exact19-file replay.5reports/17CSV/9PNG300dpi+9SVG and verification/
completion/source snapshots. Stage4.3 proposal only, not authorized or started.
STOP after4.2. No Test/Audit/Calibration tuning, Productionannotation/LLM/LMStudio/
router retraining/newhyperparameters/push. ProductiongradedqrelsHOLD unchanged.

Stage4.2B FreshStack LangChain is explicitly authorized by the latest user task.
Read docs/routing/STAGE4_2B_FRESHSTACK.md and the attachment aa6ee240... before work.
Current phase: GPU corpus indexing, NOT completed. A single worker is running;
inspect artifacts/stage4_2b_freshstack/status.json and logs/worker.log. Do not start
another worker. Separate CPU finisher waits for worker_completion, then evaluates,
reports,verifies/tests, and stops pending real2-query rank replay/final manifest.
Pinned plan plans/EXPERIMENT_PLAN.json before data/scoring; source tree/protocol
registered. Data imported:203queries,49514raw corpus rows,49505unique originalIDs,
639nuggets,43346judgments(3617positive/39729negative),2217query positives,
11575explicit query negatives,0partialunknown,all203positiveIDCG. Two duplicateIDs,
9extra rawrows; official DataLoader last-row-wins reproduced, conflicting text ID
explicit in collision manifest. Raw data preserved; no rechunking/label changes.
Existing .venv-router/CUDAFP16/pinnedBGE and reranker, original pool parameters;
auxiliary archiveTop50 from same candidate/rerank50, legacyTop10/context5 unchanged.
FreshStack published LangChain test explicitly repurposed as development pilot;
other domains reserved. No oldTest/Audit/Calibration tuning, no router fit, no
newmodels/LLM/LMStudio/Productionannotation/fine-tuning/push. HOLD unchanged.
Do not stop at infrastructure: finish real812cells,zero-shotRidge,statistics,
11reports/figures/tests/verification; then stop after4.2B,notStage4.3.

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

Latest user authorized Stage4.3.2A Robust Ridge Train-only development. COMPLETED
under artifacts/stage4_3_2a; read docs/routing/STAGE4_3_2A.md. Registration preceded
all fits: Train3061/505 source_component,5outer×3inner nested GroupKFold seed42,
A0 fold-fitted original alpha10, A1 log/winsor/robust, A2 length-normalized/robust,
alpha{1,10}; D1 inner-selected robust base,p95/p99 raw structural distance,
fallback fixed hybrid_rerank.90 multioutput Ridge fits,24text banks,54technical
transforms. Frozen Primary/previous pool/data/outputs unchanged. Two final-save
engineering exceptions (empty evaluation matrix,CLI pickle names) documented;
registered core unchanged, all87existing fits reused+3registeredfinalfits only.
OOF nDCG5:Fixed.780530,A0.776506,A1.777180,A2.778346,D1.777971.
A2−A0+.001840 CI[-.001024,.004777],A2−Fixed−.002184;no established utility gain.
Clipping-created ties22A0→2A1/A2;OOD154flagged/33changed(6better,10worse,17neutral).
Raw-argmax secondary ablations do not fix utility. No independent transfer result.
All finalalpha10;D1fullTrain A2,p95. Models saved,not deployed/external-evaluated.
282fulltests+14finaltargeted pass,Rufflint120/defaultformat pass;90modelprediction
replays/281612scalarvalues,24foldIDFbanks,6innerselections,7pairedCI,18399priorfiles
unchanged. HOLD remains,FS-TEXT-VERSION-PROVENANCE-001open,online latencyunmeasured.
No Validation/FreshStack/Test/Audit/Calibration evaluation/newretrieval/LLM/annotation/
nonlinear researchfit/fine-tuning/gitpush. STOP; next stage requires separate approval.

Latest user authorized Stage4.3.2B Nonlinear Advantage/Benefit-Risk Train-only.
COMPLETED artifacts/stage4_3_2b; read docs/routing/STAGE4_3_2B.md. Registered before
fit, exact4.3.2Afolds3061/505groups reused, controlsOOF identical/0refits. Both new
families useA2technical41+BGE1024(noTFIDF), so model-family-only attribution invalid.
B1existing-proposal HistGradientBoosting independent3advantageheads,depth3/5,
100stages,maxbins63;C1multinomial/binaryLogistic alpha1/10 with foldTrainconditional
gain/loss, noOracleclasslabels. Threshold0/.01/.02/.05 inneronly,1SE/safetyselection.
84bundles/252actualheadfits,12600boostingstages,24oldfoldtransforms/0newpreprocessfit.
Worker105.634s,warnings0;fullTrain B1depth3/.05,C1alpha10/.05,notdeployed/evaluated.
B1OOF.781960,ΔFixed+.001430CI[-.000840,.003521],recoveredGap1.913%;60switches
(22benefit/10harm/28neutral),515of537missed. ΔA0+.005454 unadjustedCIpositive but
Holmp.114589: nofamilywise superiority. C1.780403,ΔFixed−.000126,6switches
(1benefit/2harm/3neutral),536missed. Brier.551208vsfoldprior.560517 doesn'timply
usefuladaptation. Near-tie.005/.01/.02doesn'tchangecounts;at.05headroom532,
B1/C1missed510/531;qualitymeansunchanged. No practical+.02gain;HOLD remains.
295fulltests98.48s(6oldwarnings),13finaltargeted8.52s,Rufflint120/defaultformatpass.
Independent252heads/202026predvalues/probabilities/12innerselections/6pairedtests/
180reliabilitybins/24refs verified;22byte-exact report/table replays,18847priorfiles
unchanged.8reports,7PNG300dpi+7SVG,source/fit/fold/model/outputsha manifests.
No Validation/FreshStack/reserved/Test/Audit/Calibration evaluation/newretrieval/
probes/LLM/expertannotation/BGEfine-tune/gitpush. Duplicate-IDblockeropen,
onlinep95unmeasured. STOP after4.3.2B; no automatic further query-only search.
Next proposals probe/cost-aware/expertvalidation/negative-result require approval.

Latest user authorized Stage4.3.3 Retrieval Probe Feasibility. COMPLETED under
artifacts/stage4_3_3; read docs/routing/STAGE4_3_3.md. ActualsavedTrain3061Top10
BM25/Dense/RRF reused;no retrieval/encoder/reranker calls. Probe38features strictly
scores/rank agreement, noqrels/anchors/quality/finalrerank/IDpredictors. Overlap20
unavailable/omitted,retained_count10notfullcandidatecount. Canonicalparent50/RRF60
unchanged;rank11absencepenaltyisnotobservedrank. P0previousB1OOFreused,0refits;
P1probe38/P2query1065+probe38,same2depth×4threshold B1 budget,252newheads,
25200stages,24oldpreprocessrefs/0newpreprocessfit,Train-onlysamegroupednestedfolds.
P0.781960,P1.780591,P2.784281. P2−Fixed+.003752CI[.001577,.006335],Holmp.0040;
P2−P0+.002322CI[-.000210,.005153],Holmp.2553. No practical+.02gain or established
additionalutility overquery-only. P2captures5.02%Gap,44benefit18harm89neutral,
493/537missed. SecondaryRRF/rerankOracleGap.048253CI[.042853,.054310],367strictRRF
wins,1845ties,849losses;theoreticalskip2212incl225allzero,notexpert/onlineequivalence.
RestrictedR2usesP2RRFhead/mainthreshold(noextrafit),ΔFixed+.002755,secondaryHolm
p.0024,93skips;notoptimalbinarymodel nor latency-saving. FullprobeDense/BM25/RRF
paid evenBM25route,embeddingreused once. E2Ebenchmarkprotocolonly,notexecuted.
305tests99.04s(6oldwarnings),8targeted6.33s,Rufflint120/defaultformatpass;
independent116318featurevalues/252models/202026predvalues/12innerselections/
6pairedcomparisons/20byteexactreports-tables verified,19585priorfilesunchanged.
10reports/6PNG300dpi+6SVG/fold/model/source/outputSHA manifests. One format-only
sourceamendmentbeforefirstextraction/fit documented, no scientificchange.
HOLDandFreshStackprovenanceblockeropen;noValidation/FreshStack/reserved/Test/
Audit/Calibration/LLM/newannotation/poolchange/gitpush. STOPafter4.3.3;nextstage
cost-aware/E2E/expertstudyneedsseparateauthorization, no automatic search expansion.

### 2026-12-29 — Stage4.4A завершён

См. docs/routing/STAGE4_4A.md и artifacts/stage4_4a/{completion,verification}.json.
Train300×4×3=3600actualCUDA,0retrievalfailures; initialstop1234 и явно одобренное
продолжение2366 без повторов.9rank/scoredeviations в2queries сохранены: all300
дляlatency, strict298subset дляjointquality–latency.160warmups/80diagnostics.
Meanms19.500/26.668/47.537/972.657; p95ms22.230/24.472/239.689/1205.135.
FullTrain3061BinaryOracle.828782,Gap.048253CI[.042853,.054310]; epsilon0needs
388calls,87.32%theoreticalsaving,неonline/noninferiority. H2feasibilityonly,
H1unchanged.316tests/Ruffpassed;34byteexactreplays,20279priorfilesunchanged.
13reports/9PNG+9SVG. Не менять frozenpool/source/config/старыеrankings/qrels.
STOPпосле4.4A:4.4Bтолькопредложение,новыхrouterfit/retrieval/externalcohorts/
Test/Audit/Calibration/LLM/Productionannotation/push не разрешено. HOLD и
FS-TEXT-VERSION-PROVENANCE-001 сохраняются. Не перезапускать completedbenchmark.

### 2026-12-29 — Stage4.4B NEGATIVE_RESULT;4.4C gate blocked; thesis materials complete

Read docs/routing/STAGE4_4B.md and docs/thesis/RESULTS_SHORT.md. User authorized
RAAR Train-only, conditionalonline4.4C,independentprotocolpreparation andRussian
thesis materials. Beforefit frozen short/fullprotocols/features/folds/gate;
396fits/72scalers completed65.08s,no newretrieval/encoder/reranker/LLM.
C=.775218vsFixed.780530,δ−.005312CI[−.009290,−.001454],2459calls,
saving19.67%CI[16.63%,22.67%];gateFAIL(<30%,3foldsAlwaysRUN). A/B/heuristicFixed;
finalinnerfullTrainalsoAlwaysRUN. Do not start4.4C or expandsearch to rescuegate.
Newadaptive latency/throughput/overhead/resource saving NOT_MEASURED.
330tests/14targeted/Ruffpass;396models/9183OOFactions/64281operatingactions
verified,34byteexactreplay,20402priorfilesunchanged.13docs/thesis documents,
16PNG300dpi+16SVG,source/fit/model/bootstrap/manifests. FrozenPrimaryTrain.814843
is explicitlyin-sample,notA0nestedOOF.776506. Originalregisteredprotocolsunchanged.
4.5preparationcomplete,butcandidateREJECTED_BY_DEVELOPMENT_GATE,independentTest
AWAITING_AUTHORIZATION/noeligiblecandidate. HOLD/FSprovenanceblockerunchanged.
STOP:no automaticfit/retrieval/Validation/FreshStack/Test/Audit/Calibration/LLM/
annotation/Production/push. Nextscientificexperimentneedsseparatedecision.

### 2026-12-29 — Stage4.6A/B currently running under new explicit authorization

User authorized fixed reranking depths0/5/10/20/50, offline quality/Oracle and real
fixed-depth/batching benchmark on Train3061 plus exposed Validation745/Fresh203;
no router fit. Read docs/routing/STAGE4_6.md and docs/depth/ frozen protocols.
Single GPU continuation depth46_resume and CPU finisher depth46_finish are running.
Inspect artifacts/stage4_6/status.json, sessions.jsonl and logs/continuation.log;
do not start duplicate. Original worker stopped after87Train+5Validation points:
…00105 RRF rank10 different ID/text, eight metrics equal, rerank50 Top10 exact.
User explicitly approved separate compatibility_amendment.json: retain wholecohort,
log historicalID/score deviations only while all8endpointmetrics match; anymetric
mismatch still stops. No completed points repeated, original protocols/source/logs
preserved. New timings checked against new ownquality replay; no automaticstrictsubset.
Current status RUNNING, not complete. 4500main + separatebatchcontrol follow replay;
finisher waits, then analysis/reports/verification/tests/sealing, no4.6C execution.
FS-TEXT-VERSION-PROVENANCE-001 and Test/Audit/Calibration/Production/HOLD remain.

### 2026-12-30 — Stage4.6A/B COMPLETED, supersedes preceding running status

Read docs/routing/STAGE4_6.md and docs/depth/ORACLE_DEPTH_RESULTS_SHORT.md.
Frozen depths0/5/10/20/50; Train3061/Val745 full50replay3806, FreshStack203
fullarchive reconstruction after20-query/80prefix real scoring checks. Approved
endpoint-metric amendment preserved original protocol/source/logs; no cohort
exclusion/repeated points. All300 new quality-runtime contracts exact/scorecompatible.
4500main+100warmup+240batchcontrol successful,0OOM/0executionfailures.
Batch1 retained:4/8/16 slower and60/60score deviations; rank deviations6/3/3.
No duplicate optimized4500 when selectedbatch1.282200successfully scoredpairs,
8646fullpipelineexecutions plus80directprefixscorecalls, no newrouterfit/LLM.

Train Fixed0/5/10/20/50 nDCG5=.692418/.734183/.764003/.776163/.780530.
Registered comparator20 retention99.4405%,60%pair saving; mean487.308ms vs
1179.660ms Fixed50,58.6908%saving; p95631.360/1440.208ms. Own all300matched,
not inheritedstrict298. DepthOracle.838100,Gap.057570CI[.051765,.063807];
exact perquery preserving8410pairs/94.5051%saving,45/3061require50 (weak labels).
Meanquality preserving2925pairs/98.0889%saving (359queries harmed, compensated);
99%target2600pairs/98.3012%saving (420harmed),extra38.3012pp vsFixed20.
GateGOforseparateresearch, notlearnability/H2/NI. Val20retention99.0562%;FS0
quality.227914>FS50.147045, so cheapRRF descriptivebaseline already beats50.
Do not claim universalneedforadaptivecontroller fromFS50costoracle0pairs.

348tests100.41s,Ruff170filespass; independent160360metrics/128288allocations/
40069DPstates,200450textIDhashes/4009queryhashes,21916priorfiles unchanged.
14requestedMarkdown docs+diagnostic,15PNG300dpi+15SVG; rawrankings/scores/timings/
resources/DPtrace/allocations/bootstrap/MILPbounds/manifests sealed understage4_6.
No Test/Audit/Calibration/Production/newlabels/LLM/models/fine-tuning/push.
HOLD/H1/FS-TEXT-VERSION-PROVENANCE-001 unchanged. STOP: no4.6C/controllertraining/
independentfinalevaluation without newauthorization. Completedcommandsdo notrerun.
