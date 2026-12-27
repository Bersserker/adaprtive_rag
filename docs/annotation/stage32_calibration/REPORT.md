# Полная LLM Calibration завершена — ожидается независимая human-разметка

Run **calibration-c9f6cd63feec**, model **google/gemma-4-e4b**, prompt **annotation_v2**.
Все **252 calibration-пары обработаны заново**: accepted **249**,
requires_human_review **3**, pending **0**.
Ни один judgment не переносился из smoke. Генерация остановлена после завершения
набора. Отчёт содержит **только агрегированные технические показатели**;
индивидуальные оценки/evidence/rationale и семантические гипотезы не раскрываются.

## Неизменные условия и manifest

LAN endpoint/.env сохранены без изменений. Model=google/gemma-4-e4b,
prompt=annotation_v2, temperature=0, max_tokens=512, concurrency=1, timeout=120s,
max_retries=3. Native JSON Schema-режим зафиксирован как в Extended Smoke;
посреди набора не меняется. Не изменялись prompt, JSON Schema, exact evidence
validator, guidelines3.1-v1, retry feedback и annotation pool.

До первого POST сохранён plan.json: run ID/timestamp, calibration dataset hash,
252 membership IDs, package hash, prompt/schema/guidelines hashes/version,
generation parameters, модель, git revision и hashes рабочей версии кода.
Git revision:`449f9d52dcbad0d97e4315b4bccbc7154d61c240`; незакоммиченные исходники идентифицируются
working_tree_code_hashes. Секреты в manifest не входят. Model revision,
quantization и LM Studio version остаются unknown, если сервер их не подтвердил.
Manifest и индивидуальные records хранятся в закрытом каталоге данного run,
не отображаются в human UI. Экспорт и records не являются scientific qrels.

## Итоги технической надёжности

| Показатель | Результат |
| --- | --- |
| JSON validity, все ответы | 278/278 (100.00%) |
| JSON Schema validity, все ответы | 278/278 (100.00%) |
| Exact evidence validity, все ответы | 249/278 (89.57%) |
| First-attempt success, пары | 233/252 (92.46%) |
| Retry rate, пары | 19/252 (7.54%) |
| Final acceptance, пары | 249/252 (98.81%) |
| Rejection rate, пары | 3/252 (1.19%) |
| Completion POST attempts | 278 |
| Дополнительные POST | 26 |
| Сетевые ошибки | 0 |
| HTTP errors | 0 |
| Active wall time,s | 336.028 |
| Mean pair latency,s | 1.291 |
| Median pair latency,s | 1.028 |
| P95 pair latency,s | 3.071 |
| Input tokens, все attempts | 267924 |
| Output tokens, все attempts | 27310 |
| Disputed среди accepted | 0 |

Распределение predicted relevance **только среди accepted**:
0→56,1→64,2→66,3→63.
Для requires_human_review relevance=None; эти случаи не относятся ни к одному
классу и не подменены нулём. Aggregate error counts:
`{"invalid_evidence": 29}`.

JSON/schema/evidence fractions используют все completion attempts в знаменателе,
а не только принятые или последние ответы. Final acceptance/first-attempt success/
retry rate — доли пар. Retry rate означает пары с хотя бы одним повтором;
количество дополнительных запросов указано отдельно. Exact evidence
проверяется прежним literal substring validator, без approximate matching.

Wall time включает диагностику, запись records/SQLite/checkpoints/exports.
Pair latency включает HTTP, проверку и bounded retry/backoff, без записи файлов.
Latency и usage каждой попытки сохранены. Sessions:1.
95% Wilson CI итогового технического принятия:
[96.56%,99.59%]; это описательная биномиальная оценка, не
cluster-aware CI и не semantic accuracy. Корреляция пар одного вопроса не учтена.
Disputed=False и exact evidence не доказывают правильность relevance.

## Checkpoint/resume и экспорт

Результат каждой пары атомарно записан отдельно; accepted также сохранены в
LLM SQLite. Все retries и feedback сохранены в records. Исчерпанные случаи
получили requires_human_review, relevance=None и диагностические данные;
несистемные ошибки не останавливали обработку оставшихся пар.

Resume проверяет неизменность spec/config/code/input; принятые и исчерпанные
случаи не генерируются снова. Незавершённый in-flight POST при аварии может быть
повторён, если accepted record ещё не сохранён. Это ограничение не скрывается.
Для реального запуска не требовалось переиспользовать оценки smoke.

LLM export подготовлен **для координатора после завершения независимой
human-разметки**, не для предварительного просмотра reviewer:

```text
artifacts/annotation/stage32_calibration/runs/calibration-c9f6cd63feec/exports/llm-calibration.jsonl
artifacts/annotation/stage32_calibration/runs/calibration-c9f6cd63feec/exports/requires_human_review.jsonl
artifacts/annotation/stage32_calibration/runs/calibration-c9f6cd63feec/exports/manifest.json
```

Accepted export содержит 249 валидных llm judgments в совместимом с
будущим comparison CLI формате:reviewer_id, source=llm, dataset/item hashes,
relevance/evidence/rationale/disputed, run/model/prompt/guidelines provenance.
Requires_human_review export содержит 3 отдельных диагностических
записей с null relevance; они явно исключены из accepted comparison export,
а их число отражено в export manifest. Неполнота не маскируется.
Оба exports технически проверены, индивидуальные данные в этот отчёт не включены.
Semantic accuracy/Cohen Kappa/Macro F1 не вычислялись; human comparison не запускался.

## Предварительный прогноз Production

Для1511пар: **32.50min** по mean pair latency с наблюдавшимися retries;
**33.58min** при экстраполяции полного active wall на пару, включая
наблюдавшиеся клиентские накладные расходы. Это инженерный прогноз, а не
реальное выполнение Production, не гарантия всех валидных judgments и не
разрешение на запуск. Он не включает независимую human-проверку, adjudication
и обработку requires_human_review; длины/нагрузка/cache могут изменить время.

## Ручная разметка и параллельная работа

LLM Store находится внутри текущего calibration run, а human Store —
`artifacts/annotation/stage32/judgments/human/judgments.sqlite3`.
Human UI читает только blinded задачи и human judgments. Он не читает LLM
records/exports/SQLite, включая после сохранения отдельной пары. Разные файлы
SQLite позволяют запускать ручную и автоматическую работу одновременно.
Не меняйте ANNOTATION_WORK на LLM-каталог и не открывайте model exports
до завершения независимой человеческой версии.

Точная команда, из корня проекта в отдельном терминале:

```bash
.venv-annotation/bin/python -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

Открыть **http://127.0.0.1:8501**, выбрать calibration и постоянный reviewer_id.
Альтернатива:`make annotation-ui`. Точные инструкции с примерами/save/resume:
[CALIBRATION_REVIEWER_GUIDE_RU.md](../CALIBRATION_REVIEWER_GUIDE_RU.md).
После252/252пар и25/25вопросов нажать **«Экспорт моих оценок JSONL»** в боковой
панели; скачать `human-calibration-<reviewer_id>.jsonl` и передать координатору.
Промежуточный export не считается завершённой независимой версией.

CLI export того же human Store (подставить свой reviewer_id и новый путь):

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32 export-human --subset calibration --reviewer reviewer_01 --output artifacts/annotation/stage32/human-exports/calibration-reviewer_01.jsonl
```

UI readiness:существующий AppTest прошёл сохранение/навигацию/возобновление/
reviewer isolation на реальных blinded tasks и временном Store. Runtime UI
проверен **параллельно** полному LLM-run, loopback18502, временный workspace:
health/root200, тестовый сервер остановлен. Реальные human judgments этой
автоматической задачей не создавались и не изменялись.

## Проверки и остановка

183 теста passed27.62s, Ruff lint/format passed.
Проверены252fresh/membership, bounded retries/null rejection/продолжение,
checkpoint/crash recovery без повторной обработки accepted, восстановление
Store из records, export compatibility, separate human storage и aggregate-only
stdout. Логи:[TEST_RESULTS.txt](TEST_RESULTS.txt),[LINT_RESULTS.txt](LINT_RESULTS.txt),
[UI_CHECK.json](UI_CHECK.json). Отчёт запуска:[METRICS.json](METRICS.json).
Предыдущие smoke runs/reports и Stage3/Stage3.1 hashes проверены без изменений.
Сохранность нового manifest/code/exports подтверждена VERIFICATION.json.

Изменены только новый annotation32/calibration.py, новый test_annotation_calibration.py,
Make target llm-calibration и living progress/state/instructions; предыдущий Makefile
сохранён в baseline. Frozen prompt/schema/validator/guidelines/retry/transport
исходники не менялись. Полная команда запуска была `make llm-calibration`;
**повторно её не запускайте** — завершённый run не требует новой генерации.
Инфраструктура resume описана в [README.md](README.md), но самовольный rerun
исчерпанных случаев не разрешён.

**Остановка после полной LLM Calibration. Ожидается завершение независимой
ручной разметки. Audit/Production/Test не открывались; Graded Oracle,
semantic evaluation, router training и этап4 не выполнялись.**
