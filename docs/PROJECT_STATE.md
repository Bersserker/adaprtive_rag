# Состояние проекта для новой машины и новой сессии Codex

27 декабря 2026 года. Авторитетные источники — root AGENTS.md, oracl instructions,
docs/PROGRESS.md и immutable manifests; история чата не нужна.

## Исследование

ВКР: адаптивный выбор retrieval strategy для RAG по технической документации.
Пул: BM25, BGE-M3 dense, hybrid RRF, hybrid+rerank (BGE-reranker-v2-m3).
Общий upstream corpus/chunking, RRF60, candidate depths50, saved Top10/context5.
Объект адаптации — стратегия поиска по query, не генерация/HyDE/GraphRAG/RL.
Цель — проверить headroom и затем, только с отдельным разрешением, query-only
router. Source dataset — K8s Docs RAG Bench pinned revision
`f8194207544316e1db44ce1f0e81e5cf34a8055b`, CC BY4.0, 7908 чанков.
Test split не скачивался и не открывался.

## Завершённые работы

- Этапы0–1: audit/approved dev_v1 cleanup, 4351 development queries, binary
  source-anchor positives grade1; отсутствующие пары хранятся unknown.
- Этап2: четыре retrieval pipeline, pinned BGE weights/runtime, настоящая CUDA
  smoke на RTX3060 Laptop; отчёт docs/retrieval/STAGE2_REPORT.md.
- Этап3: independent fixed selection на745 validation queries, pilot200 train
  queries из200 source groups, 2980+800 cells. hybrid_rerank выбран на binary
  validation. Pilot Oracle=.887669, baseline=.814674, Gap=.072995,
  paired95%CI [.048983,.099089], 36 strict-improvement queries,10 all-zero.
  Все результаты exploratory, не confirmatory thesis evidence.
- Этап3.1: дополнительная offline аналитика; unique wins9/8/2/28,
  all-optimal-ties-inclusive135/118/130/164; pool **2027** уникальных пар
  на200 запросов, все grades пустые. Calibration252 pairs/25 queries,
  audit264/25, production1511/150, seed31042. Предыдущий report и manifests
  сохранены в docs/annotation и artifacts/annotation/stage31.
  Streamlit/LLM local draft/QA/Graded protocol реализованы,96 tests прошли.

## Текущая итерация3.2

Пользователь принял3.1 и разрешил инфраструктуру калибровки/независимого audit и
перенос Ubuntu24.04 → Windows11/RTX5070/Python3.12/uv. Новые additive modules
`adaptive_rag.annotation32` используют прежний Store/PROMPT/SCHEMA/quality.
Старый код3.1 не переписан. Изменяемые entrypoints AGENTS/progress имеют exact
snapshot в artifacts/annotation/stage32/prior_stage31, исходный manifest не изменён.

Ручной UI русский, показывает pair/query progress, скрывает done по умолчанию,
поддерживает намеренную правку и export/resume, не читает automatic judgments.
API default local127.0.0.1:1234/v1, LM Studio/Qwen3-8B Q4_K_M только кандидат.
Реализация provider-neutral; optional remote требует явного HTTPS/config,
проверки разрешённости передачи/terms и CLI flag. Внешние LLM не вызывались.

На Ubuntu локальный /models недоступен. Настоящая Windows/model/API performance
ещё не проверена. Реальных human/LLM/adjudicated judgments и реального agreement
нет; freeze.json **не создан**, audit закрыт. Технические тесты используют
synthetic fixtures/pytest tmp, их labels не являются scientific evidence.
Документация текущей итерации: docs/annotation/stage32/{WORKFLOW.md,LM_STUDIO.md,
STAGE32_REPORT.md}. Итерация заканчивается инфраструктурой/пакетом переноса.

## Неизменяемые материалы и gate

`docs/oracle/STAGE3_PLAN.json` SHA256
`01a21978d27ef5237d62007a7a00929dcc47524536c481aac90d54fd242e1e86`;
зарегистрированные code/config/uv.lock/protocol не редактировать.
Полный run: artifacts/runs/stage3/stage3-1798322390567674881-a0862018/.
`docs/oracle/GRADED_ORACLE_PROTOCOL.md` — будущий graded scoring protocol,
не разрешение считать Oracle сейчас. hybrid_rerank сохраняется comparator,
не переименовывается в independently selected graded Best Fixed.

**HOLD**: исходные binary qrels неполны и unverified. Unknown считался0 только
в binary pilot. Top5 pooled judgments не дают полного gold/Recall denominator.
Human evidence/semantic/version review не выполнены. Подгруппы query_type
эвристические. Старую Recall@5/mean-latency гипотезу и draft nDCG@5/p95 ещё надо
согласовать для confirmatory работы. oracl protocol draft, freeze hash null.
Не обучать router, не открывать test, не считать Graded Oracle/production сейчас.

## Восстановление

Код передать через пользовательский Git commit/push либо source overlay;
автоматического push/commit нет. Raw/processed/runs/blind packages вне Git
в отдельном stage32-artifacts.zip с hashes. Среды/модели/caches/.env не входят.
См. docs/MIGRATION.md и docs/SETUP_WINDOWS.md. Все необходимые manifests,
registered protocols, corpus revision, saved rankings и bootstrap переносятся;
не повторять завершённый retrieval для их восстановления.

Skills fallback полностью tracked в oracl и .agents/skills/README.md. Следующая
сессия должна выполнить docs/NEXT_STEPS.md, не полагаться на личные Skills/кеши.

## Latest architecture update: Ubuntu client and LAN LM Studio

The new user instruction cancels project migration to Windows. Ubuntu remains
the project host; Windows/RTX5070 serves google/gemma-4-e4b through LM Studio LAN.
Current instructions are docs/annotation/LM_STUDIO_LAN.md. Historical Windows
migration/source packages remain preserved but are not the current workflow.
Active configuration permits local or exact allowlisted private IPv4+port only;
cloud remote is disabled. Generation authorization is ten calibration smoke pairs
(two per query_type, seed42), not full calibration. .env was absent and the pasted
IP xx.x.x.2 is a mask; actual private host is pending. No real model results may
be inferred from synthetic technical tests. See docs/annotation/stage32_lan/REPORT.md.


Latest connection update: actual LAN endpoint10.0.85.2:1235 is configured in
ignored .env. Check outside sandbox network limits returned TCP timeout10.010s
before /models. No LLM smoke or judgments; blocker is now connectivity.


Current endpoint after user correction:http://10.0.85.2:1234/v1. Stale allowlist
port synchronized to1234; latest TCP check still times out10.006s before API.
No actual model ID, smoke judgments or model performance observations.


Latest VPN clarification: LLM is in VPN. Client now uses optional explicit
LLM_NETWORK_INTERFACE=outline-tun1 for sockets, without global route changes.
VPN TCP opens; GET/models closes with remote_disconnected. No generation.
173 tests passed; blocked on VPN HTTP reachability/topology information.


Current stage3.2 result:direct Ethernet192.168.1.85:1234 works; exact model
google/gemma-4-e4b confirmed. .env interface empty. Authorized10-pair smoke
run-f1ae0bdd0504 completed:9 valid,1 rejected,13 POST/3 retries. Failed exact
evidence on item-0255 (whitespace before punctuation). No independent human
quality validation; no mass calibration/audit/production/test. Stopped after
smoke; see docs/annotation/stage32_lan/REPORT.md.


## Current stage3.2: extended smoke complete; stopped

Latest approved result:extended-17c8d554a5eb with annotation_v2 and validation
feedback,50 calibration pairs (item-0255 regression+49 new),seed42,10/type.
50/50 technical acceptance,47/50 first attempt;54 POST,4 intermediate evidence
failures resolved by4 retries,0network errors. Item-0255 passed first attempt.
Wilson95%CI final92.87-100%; no semantic-quality proof or significance claim.
Initial smoke/prompt and Stage3/3.1 preserved. Existing.env/network unchanged.
180 tests passed; Streamlit health200 and AppTest passed. Detailed independent
reviewer guide:docs/annotation/CALIBRATION_REVIEWER_GUIDE_RU.md. Coordinator
report:docs/annotation/stage32_extended/REPORT.md (do not show to independent
reviewer before completion). Full Calibration/Audit/Production/Test,Graded
Oracle/router/stage4 remain unauthorized. Stop here after extended smoke.


## Current stage3.2: full LLM Calibration complete; human work pending

Completed run calibration-c9f6cd63feec:252 processed,249 accepted,3 requires_human_review,278 POST,26 retries,0 network errors.
All252 processed fresh under frozen annotation_v2,existing model/generation/
LAN/.env settings. Accepted LLM export prepared separately from human Store;
requires_human_review has null relevance and separate diagnostics. No item-level
LLM grades/quotes/rationale disclosed in current report. Aggregate-only report:
docs/annotation/stage32_calibration/REPORT.md. Human command/export guide:
docs/annotation/stage32_calibration/README.md.183 tests and UI readiness passed.
Independent human judgments are awaited; no semantic metrics computed.
Do not repeat generation or open Audit/Production/Test,Graded Oracle/router/stage4.
This task stops after LLM Calibration; further work requires the next instruction.
