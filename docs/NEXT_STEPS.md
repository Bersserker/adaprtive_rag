# Продолжение только этапа3.2

1. Восстановить код и отдельный artifact bundle по MIGRATION.md; проверить hashes.
2. Создать Windows `.venv-annotation`, не переносить Linux env. Запустить
   scripts/verify_environment.ps1 и pytest; записать реальные Windows/GPU версии.
3. Запустить ручной UI на calibration252, reviewer_id постоянный. Сохранить
   independent judgments, не показывать человеку LLM/Oracle. Экспортировать252.
4. Пользователь самостоятельно загружает выбранный GGUF в LM Studio либо задаёт
   иной compatible endpoint. Ключ только в .env. Local по умолчанию; remote/плата
   не согласуются автоматически текущей инфраструктурой.
5. Проверить /models, закрепить точныйid и actualmodelhash/revision, затем
   structured preflight5–10 примеров calibration. Записать валидность, walltime,
   токены и прогноз (при неизвестных тарифах costnull). Не выдумывать результат,
   если API недоступен. Никаких audit probes.
6. LLM calibration сначала5, затем252 с checkpoint/resume; human data не передавать.
7. Сравнить независимые human/LLM, grouped query bootstrap95% CI и ошибки;
   semantic причины оценивать по evidence. Нет human — нет quality metrics.
8. При необходимости менять только calibration candidate, сохраняя версии.
   Затем принять критерии, закрепить model/prompt/guidelines/generation/outputmode
   в отдельном freeze. Freeze требует full real calibration и preflight.
9. Только после этого открыть264 audit pairs. Не подбирать по audit модель,
   prompt или пороги. Провал требует записи неудачи и новой независимой проверки.
10. Сохранить все source/LLM/human/adjudicated версии раздельно, подготовить отчёт
    пользователю. Не запускать production, Graded Oracle, stage4/router или test
    без отдельного разрешения. Подготовка к переносу не снимает научный HOLD.

## Стартовый промпт новой сессии Codex

```text
Работаем в репозитории Adaptive RAG, продолжаем только этап3.2.
Прочитай AGENTS.md, oracl/AGENTS.md, PROMPT.md, PROTOCOL.yaml, RUNBOOK.md,
docs/PROJECT_STATE.md, docs/PROGRESS.md и docs/annotation/stage32/WORKFLOW.md.
Проверь импортированный artifact bundle и stage3/stage31 hashes. Не меняй
исходные результаты, registered files, task IDs или основной uv.lock.
Проверь готовность Windows annotation environment и доступность настроенного
compatible API. Ключи только в локальном .env, не выводить и не запрашивать в чате.
Сначала /models и preflight5–10 calibration примеров, затем независимые real
human/LLM calibration252 и сравнение, если для этого есть данные и разрешение
на фактический API/расходы. Audit264 закрыт до freeze; production, Graded Oracle,
stage4/router и test не разрешены. При отсутствии human/API не выдумывай метрики.
Сохраняй новый отчёт отдельно от3/3.1. История предыдущего чата не требуется.
```

## Latest decision boundary — after completed Stage 4.4A (2026-12-29)

The earlier annotation/migration prompts above are historical, not current
permission to run them. Stage 4.4A is complete; see docs/routing/STAGE4_4A.md.
No automatic next experiment. Stage4.4B adaptive-reranking development requires
separate user authorization and a small frozen Train-only CV/model/threshold
budget. Before independent H2 evaluation, justify and freeze a quality-loss margin,
actual latency/call-reduction targets and an independent evidence/split protocol.
Do not relaunch completed fixed benchmark, fit routers, open Validation/FreshStack/
Test/Audit/Calibration, call LLM/LMStudio, annotate Production, or git push on the
basis of the Oracle reserve. H1, HOLD and FreshStack provenance blocker remain.

## Latest boundary — after Stage4.4B / materials5.1–5.2 (2026-12-29)

RAAR development gate failed. The earlier conditional Stage4.4C permission does
not allow launching its benchmark now; no automatic new model/threshold search.
FullTrain policy is AlwaysRUN, not an eligible efficiency candidate. See
RESULTS_SHORT/FULL and FINAL_EVALUATION_PROTOCOL under docs/thesis.
Independent Test cannot be a routine approval of this rejected policy. A next
scientific decision must first accept the bounded negative result or authorize
an independently justified new method/data/protocol. Margin/evidence/power and
any later Test opening require separate approval. No new retrieval, LLM, reserved
evaluation, Production annotation or push is authorized by the completed work.

### Текущая авторизованная работа: Stage4.6A/B

Дождаться существующего depth46_resume и depth46_finish, проверить реальные
completion/verification/logs и отчёты docs/depth. Не запускать duplicate/repeat
готовых cells. При endpoint metric mismatch нужен отдельный user decision;
согласованная поправка касается только ID/score differences при равных8metrics.
По завершении остановиться сGO/NO-GO/INCONCLUSIVE. Controller training/4.6C и
independent Test не разрешены, H1 неизменна, H2 не подтверждена заранее.

### После завершения Stage4.6A/B (30.12.2026)

ЗарегистрированныйfeasibilityGO означает достаточныйтеоретическийreserve
наTrain, но неlearnability/NI/H2confirmation. Прочитать
`docs/depth/STAGE4_6_NEXT_STEP_PROPOSAL.md`. Новый ограниченный controller study
потребует отдельного решения пользователя, сFixed20 иvalidoptimizedFixed50
comparators; не запускать4.6Cавтоматически. НаFreshStackFixed0ужеэкономичнее и
качественнее50, поэтому не считатьего0pairOracleсвидетельствомнеобходимостиадаптации.
Worker/finisherзавершены,повторыcompletedизмеренийне нужны. IndependentTest/
Audit/Calibration/Production/HOLD иFSprovenanceblockerсохраняются.
