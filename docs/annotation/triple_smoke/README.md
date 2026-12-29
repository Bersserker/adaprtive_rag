# Повторный smoke трех моделей

Новый разрешенный запуск: `triple-fce7edcdc197`. Только те же 10 Calibration-пар,
seed=42, по две каждого типа. Каждая модель размечает все пары заново.
Старые judgments не копируются. Audit, Production, Test и полная Calibration
не входят в разрешенный запуск. Исходные зарегистрированные файлы сохранены.

Используются `.venv-annotation`, неизменный `.env`, LAN LM Studio и
`configs/annotation32/judges_consensus.yaml`. Модели последовательно:
`google/gemma-4-e4b`, `qwen2.5-7b-instruct`, `qwen/qwen3.8-27b`.
Внутренний ключ арбитра `qwen3` обозначает именно согласованную Qwen3.8-27B.

Команда одного прохода (параметр `--judge`: gemma, qwen25, qwen3):

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.triple_smoke \
  --root artifacts/annotation/stage32_triple_smoke/triple-fce7edcdc197 --judge gemma
```

**Не повторять команду завершенного прохода:** без `--resume` она создаст новый
run и новые запросы. Для восстановления добавить `--resume` с каталогом
конкретного model run; сохраненные пары не обрабатываются повторно.
Запуски последовательные; один lock на общий каталог защищает от параллельной
генерации. Не смешивать с ручным Store и не импортировать туда LLM judgments.

Все модели получают только исходные девять обезличенных полей. Параметры:
annotation_v2, native JSON Schema, temperature=0, max_tokens=512, concurrency=1,
timeout=120, max_retries=3, неизменные exact evidence validator и retry feedback.
Положительные reasoning tokens или reasoning_content прерывают проход;
ответ сохраняется отдельно для диагностики и не становится голосом.
Неподдерживаемые параметры Thinking клиент не отправляет.

Offline-отчет после завершения всех трех проходов:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.triple_report \
  --root artifacts/annotation/stage32_triple_smoke/triple-fce7edcdc197
```

`analysis/report.json` содержит агрегаты; `records/`, `thinking_stop.json` и
`analysis/decisions/` могут раскрывать отдельные оценки и предназначены только
для координатора до завершения независимой ручной разметки.
Не использовать consensus как экспертные qrels. Случайная проверка полного
согласия подготовлена отдельно и еще не является выполненным human audit.
