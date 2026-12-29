# Полный исследовательский Multi-LLM Calibration

Новый разрешенный запуск: **calibration-eab3d2b90e1c**. Состояние исполнения:
`artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c/status.json`.
Этот документ фиксирует запуск, а не утверждает его завершение.

Gemma (`google/gemma-4-e4b`) и Qwen2.5 (`qwen2.5-7b-instruct`) независимо и заново
обрабатывают все 252 существующие Calibration-пары/25 запросов. Прежние smoke и
Calibration judgments не копируются. Затем Qwen3.8-27B (`qwen/qwen3.8-27b`, ключ
qwen3) оценивает только пары с различными валидными оценками A/B, получая только
исходные девять обезличенных полей. Модели запускаются последовательно.

Параметры неизменны: annotation_v2, temperature=0, max_tokens=512, concurrency=1,
timeout=120, max_retries=3, native JSON Schema, exact evidence validator,
guidelines и retry feedback. Исходный `.env`, основной uv.lock и старые артефакты
не изменяются. Используется существующая `.venv-annotation` и локальный LAN API.

## Зарегистрированное исключение Qwen2.5

Обычный technical gate в `judges.py` требует final acceptance >=98%. Последний
smoke Qwen2.5:9/10 (90%). Пользователь отдельно разрешил исследовательский полный
Calibration с этим исключением. Это записано в immutable plan, значение общего
порога не менялось, smoke не объявлен прошедшим обычный gate. Невалидные оценки
сохраняются как relevance=None и не считаются голосами. Ошибки отдельной пары
после retries направляются на ручную проверку; системная ошибка и Thinking
останавливают worker. Продолжение после блокировки — только после выяснения причины.

## Проверка прогресса

Команда показывает только технический прогресс; отсутствие файла у следующей
модели означает, что ее очередь еще не началась:

```bash
cat artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c/status.json
cat artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c/gemma/progress.json
```

Worker запущен отдельным процессом; PID и команда сохранены в `worker.json`.
Не запускайте второй generative job на том же endpoint. LM Studio и сеть должны
оставаться доступны. Закрытие Streamlit не влияет на worker, human Store не
используется. Оценки моделей не передаются в Streamlit.

При подтвержденной остановке восстановить **тот же** run:

```bash
PYTHONPATH=src .venv-annotation/bin/python -u -m adaptive_rag.annotation32.consensus_calibration run \
  --root artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c \
  --approve-qwen25-research-exception
```

Сохраненные records не обрабатываются повторно; нельзя менять plan, конфиг,
prompt, Schema, guidelines, код или параметры. Ответы каждой попытки сохраняются
до проверки; прерванная до сохранения record пара может потребовать нового
запроса, прежние ответы остаются в responses. Не заявляется exactly-once для
оборванного HTTP запроса. Для уже сохраненных принятых пар повторных POST нет.

## Артефакты после завершения

- `plan.json`: membership, hashes input/method/config/code, code revision,
  generation parameters, model IDs, smoke gate и исключение, timestamps.
- `gemma/`, `qwen25/`: все 252 records, responses по попыткам, usage/latency,
  metadata model fingerprint/reasoning, summary и отдельные LLM exports.
- `arbiter_membership.json`: cohort C фиксируется до его POST, с хешами A/B.
- `qwen3/`: только независимые оценки выбранного cohort, с теми же checkpoints.
- `consensus/decisions/`: исходные judgments/evidence/rationale и история решения;
  provisional consensus экспортируется отдельно от human/adjudicated judgments.
- `report.json`: автоматически формируемые агрегированные технические результаты,
  intermodel agreement и consensus после завершения всех фаз.

`records`, `responses`, `exports` и `decisions` закрыты от независимого human
reviewer до завершения его ручной Calibration. Допустимы агрегированные
технические показатели. Consensus не является экспертным ground truth.
Semantic accuracy, human-vs-LLM Kappa и Macro F1 без human judgments не вычисляются.
Две модели Qwen могут иметь коррелированные ошибки. Точные GGUF revision и
quantization остаются неизвестными, если backend их не удостоверяет.

Прогноз по последнему smoke: около 2.7–3.1 часа при 10–50% арбитража,
около 3.2 часа при наблюденных на smoke70%; без дополнительного времени ручной
проверки/отдельной загрузки и с неопределенной будущей нагрузкой. Это прогноз,
не измеренное время полного запуска. После завершения генерация останавливается.
Audit, Production, Test, Graded Oracle, router и Stage4 не выполняются.
