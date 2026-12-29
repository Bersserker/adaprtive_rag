.DEFAULT_GOAL := help

PYTHON ?= python3
UV ?= uv
SOURCE_CONFIG ?= configs/data/k8s_docs.json
RAW_DIR ?= data/raw/k8s_docs
PROCESSED_DIR ?= data/processed/k8s_docs_dev
DEV_DIR ?= data/processed/dev_v1
MODE ?= graded_research
REVIEW_CONFIG ?= configs/data/dev_v1_review.json
PILOT_CONFIG ?= configs/evaluation/pilot_binary.json
RANKINGS ?=
POOL_OUTPUT ?= artifacts/annotation/pilot_pool.csv
RETRIEVAL_PYTHON ?= .venv/bin/python
RETRIEVAL_CONFIG ?= configs/retrieval/bge_m3.json
APPROVED_MODEL_BYTES ?= 0
STAGE3_RUN ?=

export PYTHONPATH := $(CURDIR)/src
export UV_CACHE_DIR ?= $(CURDIR)/.cache/uv

.PHONY: help setup check test lint run smoke data-plan verify-source download-artifacts download-data \
        audit-data audit-raw import-data validate-data data-gate stage1 stage1-smoke prepare-dev \
        audit-dev import-dev pilot-plan pool-pilot model-plan setup-models download-models \
        retrieval-smoke retrieval-bm25-smoke retrieval-neural-smoke stage2 build prepare-models \
        stage3-plan stage3 stage3-report

help:
	@echo "setup               Install locked lightweight development dependencies (network)"
	@echo "check               Run lint, format check and tests (after setup)"
	@echo "run                 Alias for synthetic data smoke; no retrieval/models"
	@echo "smoke               Validate synthetic fixture only; no network or models"
	@echo "data-plan           Show pinned file allowlist, hashes and download bytes (offline)"
	@echo "verify-source       Verify pinned remote metadata; no dataset rows (network)"
	@echo "download-artifacts  Download verified LICENSE + corpus + train/eval only (~13 MB)"
	@echo "audit-data          Audit raw dev IDs, anchors and leakage; fails on source defects"
	@echo "import-data         Import raw data into a fresh processed directory; never overwrite"
	@echo "validate-data       Validate local development schemas and split leakage"
	@echo "data-gate           Report scientific blockers; exits nonzero while not ready"
	@echo "stage1-smoke        Offline code checks + synthetic data smoke (after setup)"
	@echo "stage1              Code checks + smoke + raw dev audit; may fail on source defects"
	@echo "prepare-dev         Prepare/verify immutable approved binary pilot dev_v1"
	@echo "audit-dev           Audit corrected binary dev_v1, including provenance hashes"
	@echo "import-dev          Recheck/reproduce corrected binary import without overwriting"
	@echo "pilot-plan          Show pilot metrics/sampling/bootstrap/latency plan; no models"
	@echo "pool-pilot          Pool future Top-5 rankings (RANKINGS=path); blank human grades"
	@echo "model-plan          Show pinned model files and exact weight/tokenizer download bytes"
	@echo "setup-models        Install heavy optional neural runtime (requires agreed budget)"
	@echo "build               Build the project wheel and source distribution in dist/"
	@echo "prepare-models      Build, install neural runtime and download pinned weights (explicit budget)"
	@echo "download-models     Download pinned weights only with APPROVED_MODEL_BYTES set"
	@echo "retrieval-smoke     Four pipelines on synthetic data with explicit model test doubles"
	@echo "retrieval-bm25-smoke Real BM25 on common dev_v1 corpus, five pilot queries"
	@echo "retrieval-neural-smoke Four real pipelines, local weights only; no automatic download"
	@echo "stage2              Audit/check/fixture/BM25/neural smoke; fails while weights absent"
	@echo "stage3-plan         Register immutable binary Pilot Oracle protocol before scoring"
	@echo "stage3              Run registered dev-only Oracle: 745 selection + 200 pilot queries"
	@echo "stage3-report       Independently verify/curate a passed run (STAGE3_RUN=path)"
	@echo "annotation-setup/app  Isolated Streamlit environment / local manual annotation"
	@echo "stage31-check       Offline extended analysis/package verification and tests"
	@echo "Test queries/qrels/judge_labels are excluded from all targets."

setup:
	$(UV) sync --frozen --group dev

lint:
	$(UV) run --frozen --no-sync ruff check src tests scripts
	$(UV) run --frozen --no-sync ruff format --check src tests scripts

test:
	$(UV) run --frozen --no-sync pytest -q

check: lint test

run: smoke

smoke:
	$(PYTHON) -m adaptive_rag.cli smoke --report artifacts/smoke/data_validation.json

data-plan:
	$(PYTHON) -m adaptive_rag.cli data-plan --config "$(SOURCE_CONFIG)"

verify-source:
	$(PYTHON) -m adaptive_rag.cli verify-source --config "$(SOURCE_CONFIG)"

download-artifacts: download-data

download-data:
	$(PYTHON) -m adaptive_rag.cli download --config "$(SOURCE_CONFIG)" --raw "$(RAW_DIR)"

import-data:
	$(PYTHON) -m adaptive_rag.cli import-data --config "$(SOURCE_CONFIG)" --raw "$(RAW_DIR)" --output "$(PROCESSED_DIR)" --mode "$(MODE)" --review "$(REVIEW_CONFIG)" --pilot-config "$(PILOT_CONFIG)"

audit-data:
	$(PYTHON) -m adaptive_rag.cli audit-data --config "$(SOURCE_CONFIG)" --raw "$(RAW_DIR)" --data "$(PROCESSED_DIR)" --mode "$(MODE)" --review "$(REVIEW_CONFIG)" --pilot-config "$(PILOT_CONFIG)" --report "artifacts/reports/audit_$(MODE).json"

audit-raw:
	$(MAKE) audit-data MODE=graded_research

validate-data:
	$(PYTHON) -m adaptive_rag.cli validate-data --data "$(PROCESSED_DIR)" --mode "$(MODE)" --report artifacts/reports/dev_validation.json

data-gate:
	$(PYTHON) -m adaptive_rag.cli data-gate --data "$(PROCESSED_DIR)" --mode "$(MODE)"

prepare-dev:
	$(PYTHON) -m adaptive_rag.cli prepare-dev --config "$(SOURCE_CONFIG)" --raw "$(RAW_DIR)" --output "$(DEV_DIR)" --review "$(REVIEW_CONFIG)" --pilot-config "$(PILOT_CONFIG)"

audit-dev:
	$(MAKE) audit-data MODE=binary_pilot PROCESSED_DIR="$(DEV_DIR)"

import-dev:
	$(MAKE) import-data MODE=binary_pilot PROCESSED_DIR="$(DEV_DIR)"

pilot-plan:
	$(PYTHON) -m adaptive_rag.cli pilot-plan --config "$(PILOT_CONFIG)"

pool-pilot:
	@test -n "$(RANKINGS)" || (echo "Set RANKINGS to the future complete pilot ranking JSONL" >&2; exit 1)
	$(PYTHON) -m adaptive_rag.cli pool-pilot --data "$(DEV_DIR)" --rankings "$(RANKINGS)" --output "$(POOL_OUTPUT)"

stage1-smoke: check smoke

stage1: stage1-smoke audit-data

model-plan:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.retrieval model-plan

setup-models:
	$(UV) sync --frozen --extra models --group dev

build:
	$(UV) build

# Keep steps sequential even under make -j, and reject a missing budget before setup.
prepare-models:
	@$(PYTHON) -c 'import json,sys; plan=json.load(open("configs/retrieval/models.json")); sys.exit(0 if int("$(APPROVED_MODEL_BYTES)") >= plan["total_bytes"] else "Set APPROVED_MODEL_BYTES to the reviewed model-plan total")'
	$(MAKE) build
	$(MAKE) setup-models
	$(MAKE) download-models APPROVED_MODEL_BYTES="$(APPROVED_MODEL_BYTES)"

download-models:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.retrieval download-models --approved-bytes "$(APPROVED_MODEL_BYTES)"

retrieval-smoke:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.retrieval run --config configs/retrieval/synthetic_smoke.json --data data/fixtures/synthetic --output artifacts/smoke/retrieval_runs

retrieval-bm25-smoke:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.retrieval run --config "$(RETRIEVAL_CONFIG)" --data "$(DEV_DIR)" --output artifacts/runs/stage2_bm25 --strategies bm25

retrieval-neural-smoke:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.retrieval run --config "$(RETRIEVAL_CONFIG)" --data "$(DEV_DIR)" --output artifacts/runs/stage2_neural

stage2: audit-dev check retrieval-smoke retrieval-bm25-smoke retrieval-neural-smoke

stage3-plan:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.evaluation register

stage3:
	$(RETRIEVAL_PYTHON) -m adaptive_rag.evaluation run

stage3-report:
	@test -n "$(STAGE3_RUN)" || (echo "Set STAGE3_RUN to a completed stage3 run directory" >&2; exit 1)
	$(PYTHON) scripts/report_stage3.py --run "$(STAGE3_RUN)"

# Stage 3.1 has an isolated lock/environment: the registered stage-3 lock stays immutable.
ANNOTATION_PYTHON ?= .venv-annotation/bin/python
STAGE31_RUN ?= artifacts/runs/stage3/stage3-1798322390567674881-a0862018
STAGE31_PACKAGE ?= artifacts/annotation/stage31
STAGE31_ANALYSIS ?= docs/annotation/pilot_extended

.PHONY: annotation-setup annotation-app stage31-prepare stage31-analysis stage31-check
annotation-setup:
	$(UV) venv --allow-existing .venv-annotation
	$(UV) pip sync --python "$(ANNOTATION_PYTHON)" requirements/annotation.lock.txt

annotation-app:
	$(ANNOTATION_PYTHON) -m streamlit run src/adaptive_rag/annotation/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false

stage31-prepare:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation prepare --run "$(STAGE31_RUN)" --data "$(DEV_DIR)" --output "$(STAGE31_PACKAGE)"

stage31-analysis:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation analyze --run "$(STAGE31_RUN)" --output "$(STAGE31_ANALYSIS)"

stage31-check:
	$(ANNOTATION_PYTHON) -m ruff check src tests scripts
	$(ANNOTATION_PYTHON) -m ruff format --check src tests scripts
	$(ANNOTATION_PYTHON) -m pytest -q
	$(ANNOTATION_PYTHON) scripts/check_stage31.py --run "$(STAGE31_RUN)" --package "$(STAGE31_PACKAGE)" --analysis "$(STAGE31_ANALYSIS)" --output docs/annotation/STAGE31_VERIFICATION.json

# Current authorization: LAN diagnostics and ten calibration smoke pairs only.
LLM_SMOKE_RESUME ?=
HUMAN_EXPORT ?=
LLM_EXPORT ?=
AGREEMENT_OUTPUT ?= artifacts/annotation/stage32_lan/agreement

.PHONY: llm-check llm-smoke llm-calibration annotation-ui annotation-agreement
llm-check:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.lan check

llm-smoke:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.lan smoke $(if $(LLM_SMOKE_RESUME),--resume "$(LLM_SMOKE_RESUME)",)

LLM_CALIBRATION_RESUME ?=

llm-calibration:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.calibration $(if $(LLM_CALIBRATION_RESUME),--resume "$(LLM_CALIBRATION_RESUME)",)

annotation-ui:
	$(ANNOTATION_PYTHON) -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false

annotation-agreement:
	@test -n "$(HUMAN_EXPORT)" -a -n "$(LLM_EXPORT)" || (echo "Set HUMAN_EXPORT and LLM_EXPORT to independent real exports" >&2; exit 2)
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32 compare --human "$(HUMAN_EXPORT)" --llm "$(LLM_EXPORT)" --output "$(AGREEMENT_OUTPUT)"

# Sequential Multi-LLM Judge calibration (no model downloads or auto-switching).
JUDGE ?= gemma
JUDGE_RESUME ?=
JUDGES_CONFIG ?= configs/annotation32/judges.yaml

.PHONY: judge-check judge-smoke judge-calibration judge-agreement judge-disagreements judge-review-sample
judge-check:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.judges check --judge "$(JUDGE)" --config "$(JUDGES_CONFIG)"

judge-smoke:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.judges smoke --judge "$(JUDGE)" --config "$(JUDGES_CONFIG)" $(if $(JUDGE_RESUME),--resume "$(JUDGE_RESUME)",)

judge-calibration:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.judges calibration --judge "$(JUDGE)" --config "$(JUDGES_CONFIG)" $(if $(JUDGE_RESUME),--resume "$(JUDGE_RESUME)",)

judge-agreement:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.judges agreement --config "$(JUDGES_CONFIG)"

judge-disagreements:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.judges disagreements --config "$(JUDGES_CONFIG)"

judge-review-sample:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.judges review-sample --config "$(JUDGES_CONFIG)"

# Matched Extended-Gemma ten-pair smoke and offline provisional consensus only.
CONSENSUS_JUDGE ?= qwen25
CONSENSUS_RESUME ?=
.PHONY: consensus-prepare consensus-smoke consensus-report
consensus-prepare:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.consensus_smoke prepare

consensus-smoke:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.consensus_smoke run --judge "$(CONSENSUS_JUDGE)" $(if $(CONSENSUS_RESUME),--resume "$(CONSENSUS_RESUME)",)

consensus-report:
	$(ANNOTATION_PYTHON) -m adaptive_rag.annotation32.consensus_report
