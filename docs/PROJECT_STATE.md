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
