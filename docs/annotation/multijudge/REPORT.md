# Этап 3.2 — Multi-LLM Judge: инфраструктура и реальный Qwen smoke

27 декабря 2026. Сравнительная Calibration пока не завершена: Qwen не прошла
технический smoke, поэтому полная Qwen Calibration не запускалась. Это реальный
отрицательный технический результат, не оценка семантического качества модели.
Gemma используется из ранее завершенного run без повторной генерации.

## Реальные результаты

| Показатель | Gemma: полная Calibration | Qwen: только smoke |
| --- | ---: | ---: |
| Точный model ID | google/gemma-4-e4b | qwen3.5-9b |
| Run | calibration-c9f6cd63feec | run-9967b593c9ba |
| Обработано пар | 252 | 10 |
| Принято | 249 | 0 |
| requires_human_review, relevance=None | 3 | 10 |
| POST attempts / retries | 278 / 26 | 40 / 30 |
| JSON validity, на ответах | 278/278 | 0/40 |
| Schema validity, на ответах | 278/278 | 0/40 |
| Exact evidence validity, на всех ответах | 249/278 | 0/40 |
| Evidence среди Schema-valid | 249/278 | не определено: нет Schema-valid |
| First attempt success | 233/252 = 92.46% | 0/10 |
| Retry rate, пары | 19/252 = 7.54% | 10/10 |
| Final acceptance | 249/252 = 98.81% | 0/10 |
| Network / HTTP errors | 0 / 0 | 0 / 0 |
| Wall time | 336.028 s | 120.860 s |
| Mean / median / p95 pair latency | 1.291 / 1.028 / 3.071 s | 12.058 / 12.003 / 12.616 s |
| Input / output tokens, все attempts | 267924 / 27310 | 38896 / 4324 |
| Relevance 0 / 1 / 2 / 3, accepted only | 56 / 64 / 66 / 63 | нет принятых оценок |
| Disputed, accepted only | 0/249 | не определено, accepted=0 |
| Технические отказы, пары | 3/252 = 1.19% | 10/10 = 100% |

Qwen API check подтвердил exact ID и доступность endpoint. Smoke: 18:33:13–18:35:14
MSK, seed42, по две calibration-пары каждого типа. У всех 40 ответов извлеченный
`message.content` пустой; сохранен `invalid_json`. Сервер сообщил ненулевой usage,
84–155 output tokens на попытку. Это не позволяет считать ответы валидными или
выдать искусственные grades. Причина пустого content не установлена: сохраненный
trace не содержит полного сырого response envelope/finish_reason. Нельзя объявить
доказанной причиной reasoning, template, quantization или исчерпание max_tokens.
Новые диагностические POST после разрешенных 10 пар не выполнялись.

Qwen сообщил 85.52 output tokens/s в отношении суммы HTTP duration и 35.78/s в
отношении всего wall time; эти величины включают особенности API/ретраев, не
являются чистой скоростью декодирования GPU. Output tokens не означают наличие
пригодного JSON. p95 по десяти парам — описательный инженерный показатель;
это не online retrieval latency и не надежная оценка хвоста распределения.

## Gate и согласованность

Smoke требовал 10/10 принятых, 100% Schema validity, 0 network/HTTP errors.
Реальный gate вернул отказ; проверка `make judge-calibration JUDGE=qwen` завершилась
кодом 2 **до GET/POST и создания полной калибровки**. Конфигурация, prompt,
Schema, validator, retry feedback и лимиты не подстраивались по ошибкам.

`make judge-calibration JUDGE=gemma` вернул `already_completed`, generation_calls=0.
`make judge-agreement` вернул `awaiting_judges` (код 2). Поэтому реальные Exact
Agreement, Weighted Kappa, MAE, Spearman, 4x4 Matrix, расхождения 1/2/3,
переходы порога >=2, coverage и query-cluster CI пока **не вычислены**.
Отсутствующую Qwen Calibration нельзя считать 252 отказами или нулевой coverage.
Accuracy, Macro F1 и human-vs-model Kappa без человеческого эталона не вычислялись.

Реализация этих расчетов готова, включая по типам и классам релевантности,
недиспутированные/технические отказы, 2000 paired bootstrap по query_id, seed42.
Undefined Kappa/Spearman и пустые strata возвращают null с явными знаменателями;
неопределенные bootstrap replicates учитываются отдельно.

## Пул расхождений и человек

`artifacts/annotation/stage32_multijudge/analysis/eede13313bb3/` — текущий результат.
`disagreement_pool.csv` содержит только заголовок; категории и количества не
подставлялись. После двух полных калибровок классификация: EXACT, MINOR,
MAJOR (diff>=2 либо переход порога), REQUIRES_REVIEW (missing/invalid/disputed).
Для N судей используются все оценки; никакого арифметического consensus.

Уже подготовлены 50 blinded случайных calibration-пар, по 10 на тип.
Полный предлагаемый набор до 100: эти 50 + до 25 дополнительных случайных случаев
согласия + до 25 целевых спорных случаев. Последние два слоя ожидают Qwen
Calibration; считать требование случайного аудита согласия выполненным пока нельзя.
Все задания сохраняют исходные IDs. Human Store и существующий UI не получают
LLM-оценки. Человеку передавать только reviewer JSONL и нейтральные названия слоев.

Случайный базовый слой анализировать с весами численности типов; согласие —
условная оценка внутри слоя; целевые расхождения — диагностическая выборка.
Объединять три слоя как невзвешенный репрезентативный human эталон нельзя.
Если разметчик уже видел оценки/цитаты соответствующих items, это ограничение
независимости нужно задокументировать и привлечь другого независимого reviewer.
Audit 264 пары не открывался и остается неизменным.

## Прогноз всего пула и методические рекомендации

Для 2027 пар: Gemma ≈45.05 min по измеренному полному calibration wall time.
Линейное масштабирование неуспешного Qwen smoke дало бы ≈408.31 min (6 h 48 min)
и описывает лишь обработку с отказами. **Прогноз времени получения пригодной
Qwen-разметки отсутствует.** Складывать эти оценки как время готового consensus
нельзя. Production 1511/весь пул 2027 не запускались.

Следующий технический шаг — проверить локальный LM Studio chat template и
обработку structured output для установленной Qwen, получив диагностический
response envelope в отдельно разрешенном ограниченном запуске. Зафиксировать
новую версию экспериментального режима, если потребуются изменения. Текущий
неудачный smoke сохранить; не повторять его автоматически и не переносить
его judgments в Calibration. До успешного нового smoke полная Qwen Calibration
остается заблокированной. Точность моделей и устойчивость Oracle пока неизвестны.

Подготовлен отдельный [протокол Oracle sensitivity](ORACLE_SENSITIVITY_PROTOCOL.md):
пять источников qrels, идентичные queries/rankings, фиксированный hybrid_rerank,
complete-case/query coverage, строгий consensus без усреднения, ограничения
Top-5 pooling и human selection bias. Oracle не вычислялся.

## Проверки и сохранность

196 автоматических тестов прошли за 37.94 s; Ruff lint и format-check прошли
(75 файлов). Новые тесты покрывают arbitrary judges/секреты/запрет cloud,
hand-calculated metrics, undefined cases и grouped bootstrap, smoke gate,
252 fresh synthetic labels без smoke reuse, resume без повторной обработки,
изоляцию human/LLM, blind payload/samples и отсутствие фиктивного сравнения.
Синтетические judgments живут только в pytest tmp и не являются научными данными.
Существующие тесты Streamlit save/resume/export/reviewer isolation также прошли.

Хеш-проверки прежних артефактов и исходных Stage3/3.1 сведены в
[VERIFICATION.json](VERIFICATION.json). [METHOD_MANIFEST.json](METHOD_MANIFEST.json)
содержит параметры/хеши/источники, а отдельный smoke plan был сохранен до POST.
Рабочие исходники нового контура также скопированы в source_snapshot; незакоммиченные
изменения идентифицируются хешами, не только git revision. `.env` не переписывался;
новых библиотек и моделей не установлено. Старые reports/results не редактировались.

На этом работа остановлена. Audit/Production/Test, Graded Oracle, обучение
маршрутизатора и этап4 не выполнялись. Это промежуточный технический итог,
а не завершенная сравнительная Calibration или допуск к следующему этапу.
