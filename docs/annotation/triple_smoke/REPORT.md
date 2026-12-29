# Новый независимый smoke всех трех моделей

Завершен 2026-12-27T20:28:56.203113+03:00. Run: **triple-fce7edcdc197**. Все три модели заново обработали одинаковые 10 Calibration-пар; старые judgments не использовались.

Seed=42, по две пары каждого query_type, прежний зарегистрированный membership. До POST сохранены общий manifest и отдельные model plans с hashes dataset/input/membership/prompt/schema/guidelines/config/code, revision и timestamps. Фактические model IDs проверены через `/v1/models`. Модель C — согласованная Qwen3.8-27B, не Qwen3-8B.

annotation_v2, temperature=0, max_tokens=512, concurrency=1, timeout=120, max_retries=3; неизменные Schema, exact evidence validator, guidelines и retry feedback. Только девять исходных обезличенных полей. Модели запускаются последовательно через неизменный `.env`; внешние API не использовались.

| Метрика | Gemma | Qwen2.5 | Qwen3.8 |
| --- | ---: | ---: | ---: |
| model_id | google/gemma-4-e4b | qwen2.5-7b-instruct | qwen/qwen3.8-27b |
| Число пар | 10 | 10 | 10 |
| First-attempt success | 9/10 (90.0%) | 7/10 (70.0%) | 10/10 (100.0%) |
| Final acceptance | 10/10 (100.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| JSON validity | 11/11 (100.0%) | 15/15 (100.0%) | 10/10 (100.0%) |
| Schema validity | 11/11 (100.0%) | 15/15 (100.0%) | 10/10 (100.0%) |
| Exact evidence validity | 10/11 (90.9%) | 9/15 (60.0%) | 10/10 (100.0%) |
| Retry rate, пары | 1/10 (10.0%) | 3/10 (30.0%) | 0/10 (0.0%) |
| POST / retry | 11 / 1 | 15 / 5 | 10 / 0 |
| Requires human review | 0 | 1 | 0 |
| Mean latency, s | 16.168 | 21.020 | 13.079 |
| Median latency, s | 13.446 | 17.721 | 11.860 |
| p95 latency, s | 28.693 | 39.027 | 19.735 |
| Input tokens | 10578 | 14153 | 9559 |
| Output tokens | 1074 | 1234 | 1117 |
| Reasoning tokens | 0 | 0 | 0 |
| Disputed / accepted | 0/10 | 6/9 | 0/10 |
| Фактическая wall-сессия, s | 161.859 | 210.356 | 130.940 |
| Output tokens / processing second | 6.64 | 5.87 | 8.54 |

JSON/Schema/evidence знаменатели включают все попытки. First-attempt/final acceptance и retry rate относятся к 10 запланированным парам. Disputed — только принятые judgments. Usage учитывает retries. Output tokens / processing second — наблюдаемый сквозной throughput с ожиданием и retry, не чистая скорость декодирования. Wall включает клиентскую проверку подключения и возможную загрузку модели; загрузка отдельно сервером не измерена. Это не online retrieval latency.

Всего POST: 36; принятых judgments: 29/30; null-grade requires_human_review: 1. Network errors: 0; HTTP errors: 0. Reasoning tokens=0 у всех моделей; reasoning_content не обнаружен.

## Межмодельное согласие

Это симметричные показатели согласованности моделей, без человеческого эталона. Они не являются semantic accuracy, экспертной Kappa или Macro F1.

| Пара | Валидных общих пар | Exact agreement | Quadratic weighted Kappa |
| --- | ---: | ---: | ---: |
| gemma__qwen25 | 9 | 22.2% | 0.000 |
| gemma__qwen3 | 10 | 30.0% | 0.286 |
| qwen25__qwen3 | 9 | 55.6% | 0.000 |

Query-cluster bootstrap 95% CI (2000, seed42), confusion matrices, grade-difference rates, binary boundary crossing и agreement by query_type сохранены в aggregate JSON.

Предварительный consensus: 7/10; обязательная ручная проверка: 3/10; рекомендованная, включая disputed: 8/10. Priority audit: 1. Арбитр нужен по policy в 7/10; технический smoke C независимо выполнен на всех десяти.

Исходные оценки, evidence, rationale и история решений сохранены отдельно в analysis/decisions. Невалидный judgment не считается голосом; усреднение не используется. Прикладной consensus остается provisional. Случайные списки проверки полного согласия и primary agreement подготовлены с seed42; это будущая проверка человеком, не выполненный Audit subset.

## Сценарный прогноз

Прогноз использует свежую mean pair processing latency с retries: N*(tA+tB+d*tC). Не включает ручную работу, отдельные загрузки/смены модели и будущие изменения нагрузки. Сценарии d=10–50%, не доверительные интервалы. Десять повторных стратифицированных пар не дают надежной оценки доли расхождений в Production.

| Пар | При d=10%, мин | При d=50%, мин |
| --- | ---: | ---: |
| 252 | 161.7 | 183.7 |
| 264 | 169.4 | 192.4 |
| 1511 | 969.5 | 1101.2 |
| 2027 | 1300.5 | 1477.3 |

Условные прогнозы ручной проверки и промежуточные сценарии сохранены в JSON; нулевые наблюдаемые доли не доказывают отсутствие ошибок. Это только прогноз, ни Calibration252, ни Audit264, ни Production1511 не запускались.

## Проверки и ограничения

214 автоматических тестов прошли за 41.31s. После добавления проверки offline report интеграционные тесты повторены: 2 passed in 2.33s. Ruff lint/format новых трех файлов прошли. Проверены свежая генерация всех трех моделей, идентичность blinded payload, отсутствие повторных POST при resume и остановка Thinking без retry.

Проверены хеши 735 ранее существовавших файлов, включая `.env`, основной uv.lock, прошлые отчеты и judgments; Stage3/3.1 verification passed. Никаких записей в human Store, раскрытия отдельных оценок в UI, доступа к Test, Graded Oracle, обучения маршрутизатора или этапа4.

Ограничения: n=10; повторный инженерный subset не является независимой validation; semantic quality неизвестно до ручной проверки; ошибки Qwen могут коррелировать; точные GGUF revision/quantization и серверная GPU-нагрузка не удостоверены. Техническая валидность не основание объявлять модель лучшим судьей. После этого smoke генерация остановлена.

[Инструкция и команды](README.md). Агрегаты: `artifacts/annotation/stage32_triple_smoke/triple-fce7edcdc197/analysis/report.json`.
