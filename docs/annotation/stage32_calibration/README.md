# Полная LLM Calibration и независимая ручная разметка

Текущая авторизация: обработать все 252 calibration-пары новым run в едином
annotation_v2/schema-режиме, затем остановиться и дождаться независимых human
judgments. Audit/Production/Test, Graded Oracle и router запрещены. Smoke-оценки
не переносятся. Prompt/schema/exact validator/guidelines/retry feedback неизменны.

Автоматический запуск использует `.venv-annotation` и действующий `.env`:

```bash
make llm-calibration
# Эквивалент:
PYTHONPATH=src .venv-annotation/bin/python -u -m adaptive_rag.annotation32.calibration
```

Эти команды создают новый run. **Не запускайте ещё один экземпляр для проверки
прогресса**. Прогресс — агрегированный `progress.json` текущего run и stdout.
После завершения текущего задания новая генерация не разрешена автоматически.

При реальном прерывании до завершения используйте тот же run, не новый:

```bash
make llm-calibration LLM_CALIBRATION_RESUME=artifacts/annotation/stage32_calibration/runs/calibration-<id>
# Эквивалент:
PYTHONPATH=src .venv-annotation/bin/python -u -m adaptive_rag.annotation32.calibration --resume artifacts/annotation/stage32_calibration/runs/calibration-<id>
```

Resume проверяет неизменность manifest/code/config/input. Принятые и исчерпавшие
retry записи повторно не генерируются. Недостающий accepted-store восстанавливается
из durable record без POST. Не завершённый на момент аварии HTTP-запрос может быть
повторён: без ответа/сохранённого принятого record гарантировать exactly-once
на удалённом сервере нельзя. В одном run действует неблокирующий процессный lock.
На сетевой/авторизационной/модельной системной ошибке обработка останавливается;
невалидный ответ отдельной пары сохраняется как requires_human_review, остальные
пары обрабатываются. Контекстный лимит отдельной пары не превращается в нулевой grade.

Native Schema-режим зафиксирован как в Extended Smoke. Вся Schema и validator
прежние; не выполняется переключение на другой output mode посередине набора.
Конфигурация `.env` не переписывается. API-ключ не входит в manifests/exports/logs.
Model revision/quantization/версия LM Studio остаются unknown, если не подтверждены.

## Разделение хранилищ и blinding

| Содержимое | Место |
| --- | --- |
| Входные blinded calibration tasks | artifacts/annotation/stage31/reviewer/calibration.jsonl |
| Human judgments, штатный UI | artifacts/annotation/stage32/judgments/human/judgments.sqlite3 |
| LLM Calibration | artifacts/annotation/stage32_calibration/runs/calibration-<id>/ |
| Accepted model Store | тот же run/judgments/llm/judgments.sqlite3 |
| LLM export для будущего сравнения | тот же run/exports/llm-calibration.jsonl |
| Случаи с relevance=None и диагностикой | тот же run/exports/requires_human_review.jsonl |
| Исходные smoke | отдельные каталоги stage32_lan и stage32_extended |

Human UI не читает каталоги LLM. Human и LLM используют разные SQLite-файлы,
поэтому разметку можно вести параллельно в двух терминалах. Не указывайте
ANNOTATION_WORK равным каталогу LLM; оставьте стандартный human workspace.
Участники не должны открывать model exports/records или старые smoke-отчёты
до завершения независимой версии. Результаты отдельных пар, цитаты, rationale
и предположения о semantic errors в текущем публичном отчёте не показываются.
Если reviewer уже видел такие сведения ранее, факт нужно документировать.

## Запуск человека

Из корня проекта в отдельном терминале:

```bash
.venv-annotation/bin/python -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

Альтернатива: `make annotation-ui`. Открыть **http://127.0.0.1:8501**.
Выбрать calibration и свой постоянный reviewer_id. Подробные инструкции со
шкалой, искусственными примерами и save/resume:
[CALIBRATION_REVIEWER_GUIDE_RU.md](../CALIBRATION_REVIEWER_GUIDE_RU.md).

В конце проверить **252/252 пар и 25/25 вопросов**, затем нажать боковую кнопку
**«Экспорт моих оценок JSONL»**. Скачивается `human-calibration-<reviewer_id>.jsonl`.
Экспорт промежуточного прогресса допустим, но не считается завершённой версией.
Для экспорта того же human Store через CLI (подставить свой reviewer_id):

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32 export-human --subset calibration --reviewer reviewer_01 --output artifacts/annotation/stage32/human-exports/calibration-reviewer_01.jsonl
```

Выходной путь должен быть новым; существующий файл не перезаписывается.
Не смешивайте human JSONL с LLM JSONL. Передайте законченный human export
координатору, который проверит полноту/независимость. Сравнение и раскрытие LLM
оценок — только после этого; текущий запуск accuracy/kappa/F1 не вычисляет.

## Содержимое run

До любых POST создаются plan.json с полным membership/hash/code revision/параметрами
и timestamp, prompt.txt и run.json. Records/*.json содержат каждую пару и всю
историю attempts/feedback/usage/latency; это закрытые модельные результаты.
SQLite фиксирует только accepted labels. Summary.json и progress.json содержат
агрегаты. Случаи requires_human_review исключаются из accepted export, явно
учитываются в export manifest и сохраняются отдельно, не подменяются relevance=0.

Session wall time включает диагностику/хранилище; pair latency — HTTP, проверку
и retry/backoff, без записи файлов. При аварии wall до последнего checkpoint
сохранён, неизвестный хвост отмечен; его нельзя выдавать за измеренное время.
Все forecast — инженерные экстраполяции без human review, не разрешение Production.
Принятая LLM-разметка не становится human/adjudicated или окончательными qrels.
