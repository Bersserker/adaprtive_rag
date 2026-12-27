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
