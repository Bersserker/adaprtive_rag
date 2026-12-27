# Этап3.2 — annotation_v2 и расширенный smoke

**Запуск extended-17c8d554a5eb завершён:50/50 пар приняты технической валидацией.
Генерация остановлена.** Предварительные инженерные ориентиры выполнены:
Schema100%, final acceptance100%≥98%, сетевых ошибок0. Это не оценка семантической
точности, не scientific qrels и не решение о переходе к следующему этапу.

Модель google/gemma-4-e4b, LM Studio через действующий .env,
http://192.168.1.85:1234/v1. Сеть и .env не менялись. Temperature0, max_tokens512,
concurrency1, timeout120s, max_retries3. Output mode=schema, fallback не требовался.
Revision/quantization/LM Studio version остаются unknown. Запуск27.12.2026,
15:07:04–15:08:05 MSK; wall time61.951s.

## Prompt и неизменные проверки

Предыдущий PROMPT версии `graded-evidence-3.1-v1` сохранён дословно:
[annotation_v1.txt](../prompts/annotation_v1.txt), SHA256
`02ddf6486603114b8ca05557302564a94f3c5bb420f882be2c3b0298a48d4847`.
Новый [annotation_v2.txt](../prompts/annotation_v2.txt), SHA256
`0129e11d51db048da21eb19811d74604ce38bdff0a008d97c0b69424bae162d8`.

annotation_v2 добавляет все запрошенные English Evidence extraction rules:
континуальная дословная подстрока target, кратчайшая достаточная цитата,
предпочтительно5–30слов, сохранение символов/пробелов/пунктуации/идентификаторов,
без коррекции, парафраза, склейки и извлечения из соседей. Шкала0–3, evidence
для0, правила disputed, JSON Schema и exact validator сохранены без изменений.
Исходные тексты документации не нормализовались. Предпочтение длины — не запрет
коротких технических идентификаторов и не новое условие принятия.

При invalid_evidence следующий запрос получает точную категорию ошибки,
инструкцию выбрать короткую verbatim quotation и номер предыдущей попытки.
Обратная связь накапливается; request hash каждого retry отличается. История
response/usage/latency/feedback/request hash сохраняется. Лимит3 дополнительных
попыток сохраняется; после исчерпания — requires_human_review с relevance=None,
без искусственной оценки. Этот путь проверен тестами, в реальном run не потребовался.

## Отбор

Seed42; regression item-0255 плюс49 calibration-пар, отсутствующих в initial10.
Ровно10 пар каждого из5 типов; для49 новых —9 exact и по10 остальных типов.
Всего21 уникальных вопросов; независимость
пар одного вопроса не предполагается. Исключались все10 исходных IDs, кроме
regression. Пары, а не группы вопросов, являются единицей нового отбора.
[PLAN.json](PLAN.json) фиксирует membership/input/code/config/prompt/schema/
guidelines hashes до POST. Audit/Production/Test не использовались.

## Метрики по трём группам

| Показатель | Regression1 | Новые49 | Все50 |
| --- | --- | --- | --- |
| JSON validity, все ответы | 1/1 (100.00%) | 53/53 (100.00%) | 54/54 (100.00%) |
| Schema validity, все ответы | 1/1 (100.00%) | 53/53 (100.00%) | 54/54 (100.00%) |
| Exact evidence, все ответы | 1/1 (100.00%) | 49/53 (92.45%) | 50/54 (92.59%) |
| First-attempt success, пары | 1/1 (100.00%) | 46/49 (93.88%) | 47/50 (94.00%) |
| Final acceptance, пары | 1/1 (100.00%) | 49/49 (100.00%) | 50/50 (100.00%) |
| Retry rate, пары | 0/1 (0.00%) | 3/49 (6.12%) | 3/50 (6.00%) |
| Rejection rate, пары | 0/1 (0.00%) | 0/49 (0.00%) | 0/50 (0.00%) |
| Дополнительных запросов | 0 | 4 | 4 |
| Mean latency,s | 0.952 | 1.222 | 1.217 |
| Median latency,s | 0.952 | 1.038 | 1.024 |
| P95 latency,s | 0.952 | 2.454 | 2.420 |
| Input tokens, все попытки | 942 | 50490 | 51432 |
| Output tokens, все попытки | 84 | 5256 | 5340 |
| Disputed, accepted | 0 | 0 | 0 |
| Сетевые ошибки | 0 | 0 | 0 |

Всего54 POST, из них4 повтора на3 парах. JSON/schema/evidence fractions выше
имеют знаменатель **все completion attempts**, включая неуспешные; итоговое
принятие — знаменатель50пар. У всех54 ответов schema valid, поэтому условная
exact validity среди schema-valid совпадает с50/54=92.59%. Конечный evidence
валиден у всех50 принятых пар. HTTP/UTF-8/schema/truncation ошибок0.
Tokens включают повторные запросы; usage не отсутствует ни в одной попытке.
Средняя производительность по всему run5340/61.951=86.20 output tokens/s
включает HTTP/prompt processing/validation/backoff; decoder-only rate неизвестен.
P95 на50 парах — описательный маловыборочный показатель, не полный online benchmark.

### Wilson95% CI для успеха

| Группа | First-attempt success | Final acceptance |
| --- | --- | --- |
| Regression1 | [20.65%, 100.00%] | [20.65%, 100.00%] |
| Новые49 | [83.48%, 97.90%] | [92.73%, 100.00%] |
| Все50 | [83.78%, 97.94%] | [92.87%, 100.00%] |

Интервалы — биномиальные Wilson с z=1.959963984540054, без поправки на корреляцию
пар одного query. Их нельзя считать cluster-aware CI или интервалами semantic
accuracy. Прочие автоматически сохранённые CI на уровне ответов также не учитывают
зависимость retries. Даже50/50 даёт нижнюю границу92.87%: **долговременная надёжность
≥98% статистически не доказана**.98% здесь только предварительный точечный
инженерный ориентир.

Распределение predicted relevance среди50 accepted:
0→8,1→17,2→17,3→8. Для49 новых:0→8,1→17,2→17,3→7; regression→3.
Disputed0/50. Отсутствие disputed не доказывает отсутствия неоднозначных случаев.

## Regression item-0255

Initial smoke:все4 ответа отклонены — вместо `openid-configuration .` цитировалось
`openid-configuration.`. Входной chunk и все4 исходных ответа сохранены.
Новый ответ прошёл **с первой попытки**, без исправления evidence клиентом:

```json
{
  "relevance": 3,
  "evidence": "The configuration document is published at /.well-known/openid-configuration .",
  "rationale": "The chunk explicitly states that the OpenID Provider Configuration (discovery document) is published at the path `/.well-known/openid-configuration`, which directly answers the question about the default URL path for OIDC discovery information.",
  "disputed": false
}
```

Цитата содержит исходный пробел перед точкой и является точной подстрокой target.
Relevance3 — предсказание модели, не human judgment. Нельзя считать единственный
настраивавшийся regression case независимым доказательством улучшения.

## Все отклонённые промежуточные ответы

Конечных rejected pairs нет. Четыре intermediate responses не приняты до retry:

| Item/attempt | Причина | Следующая попытка |
| --- | --- | --- |
| item-0426/1 | Полная фраза о broken DaemonSet template взята из preceding_context; в target её нет. Точное присутствие в preceding подтверждено. | Attempt2 выбрал target-фразу о clock skew; accepted. |
| item-0168/1 | Фраза о замене токенов взята из preceding_context, не target. | Attempt2 выбрал точную target-строку kubeadm join; accepted. |
| item-1424/1 | Склеены введение и команда; пропущен комментарий между ними, поэтому evidence не contiguous substring. | Attempt2 повторил ту же неточную цитату, хотя запрос уже содержал feedback. |
| item-1424/2 | Повторена склейка несмежных частей target. | Attempt3 включил исходный комментарий; accepted. |

Во всех случаях сохранялись original response и обратная связь; approximate
match, замена символов и автоматическое исправление оценки не применялись.
Сырые данные:[REJECTED_ATTEMPTS.json](REJECTED_ATTEMPTS.json).
Новые инструкции не исключили копирование соседей и склейки, а retry не всегда
исправляет ответ за одну попытку.100% final acceptance нельзя подменять100%
first-attempt exact extraction.

### Что техническая проверка пропускает

Кандидаты для независимой проверки человеком/последующего анализа, без изменения
сохранённых LLM-предсказаний:

- item-0168:после исправления evidence осталось relevance2, хотя target не объясняет
  искомую замену токенов, а rationale продолжает ссылаться на preceding context.
  Возможна семантическая переоценка при формально точной цитате.
- item-1424:вопрос о применении encryption at rest, а target и rationale говорят
  о force decryption. Relevance3 требует проверки применимости; exact quotation
  не проверяет совпадение направления операции.
- item-0426:после retry изменились evidence и grade3→2. Само изменение grade не
  доказывает правильности новой оценки. Независимому reviewer не показывать эти
  предположения до завершения его версии.

Без human judgments нельзя вычислять accuracy/kappa/F1 или объявлять это
установленными ошибками эталонной разметки. Disputed=False не гарантирует ясность.

## Сравнение initial и extended: только описательное

| Показатель | Initial10, v1 | Extended50, v2+feedback |
| --- | --- | --- |
| JSON validity | 13/13 (100.00%) | 54/54 (100.00%) |
| Schema validity | 13/13 (100.00%) | 54/54 (100.00%) |
| Exact evidence / responses | 9/13 (69.23%) | 50/54 (92.59%) |
| First attempt / pairs | 9/10 (90.00%) | 47/50 (94.00%) |
| Final accepted / pairs | 9/10 (90.00%) | 50/50 (100.00%) |
| Pairs with retries | 1/10 (10.00%) | 3/50 (6.00%) |
| Final rejected / pairs | 1/10 (10.00%) | 0/50 (0.00%) |
| Mean pair latency,s | 2.965 | 1.217 |
| Median pair latency,s | 1.094 | 1.024 |
| P95 pair latency,s | 10.448 | 2.420 |
| Input/output tokens, все attempts | 10139/1370 | 51432/5340 |

Выборки различаются; изменены одновременно prompt и retry feedback, режим загрузки/
cache отдельно не контролировался. Regression выбран по известному отказу.
**Статистически доказанное улучшение и причинный эффект prompt не заявляются.**
[COMPARISON.json](COMPARISON.json) содержит оба исходных набора технических метрик.
Первый run и его результаты не изменены.

## Уточнённый прогноз

Последовательная обработка с наблюдавшимися retry, минуты; не измеренный полный
запуск и не разрешение на него. Экстраполяция с нуля для согласованной версии v2,
а не автоматическое включение smoke в окончательные qrels.

| Пар | По всем50 | По49 новым |
| --- | --- | --- |
| 252 | 5.11 | 5.13 |
| 264 | 5.35 | 5.38 |
| 1511 | 30.64 | 30.78 |
| 2027 | 41.11 | 41.29 |

Прогноз не включает human audit/adjudication, независимую проверку и ручные
технические отказы. Длины/контекст/нагрев/cache/VPN/нагрузка могут изменить время;
CI производительности не установлен. Текущий run — около62s, не полная calibration.
[FORECAST.json](FORECAST.json) фиксирует формулы mean_pair_seconds×N.

## Ручная разметка и проверки

**Инструкция для reviewer без LLM-оценок:**
[CALIBRATION_REVIEWER_GUIDE_RU.md](../CALIBRATION_REVIEWER_GUIDE_RU.md).
Включены точная команда/URL, reviewer_id,252пары/25вопросов, шкала с четырьмя
искусственными примерами, exact evidence/rationale/disputed, save/resume/правки,
прогресс и экспорт JSONL. Действующая scientific guidelines3.1-v1 не менялась.

```bash
.venv-annotation/bin/python -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

Открыть **http://127.0.0.1:8501**; выбрать calibration и собственный reviewer_id.
Альтернатива:`make annotation-ui`. Human UI не читает LLM judgments даже после
сохранения пары. Не передавайте reviewer данный отчёт до независимой разметки.
Если reviewer уже видел LLM-ответы, это надо документировать как ограничение
ослепления, не представлять затронутые оценки как независимые вслепую.

180 автоматических тестов прошли7.16s; lint/format passed. AppTest проверяет
настоящие calibration tasks во временном human store:252пары/25query, save,
пропуск сохранённых, навигацию, reviewer isolation и resume. Runtime Streamlit
проверен на отдельном loopback18501 с временным workspace:health200/root200;
тестовый сервер остановлен. Реальные human judgments не создавались.
[TEST_RESULTS.txt](TEST_RESULTS.txt),[LINT_RESULTS.txt](LINT_RESULTS.txt),
[UI_RUNTIME_CHECK.json](UI_RUNTIME_CHECK.json).

Команда выполненного extended run:

```bash
PYTHONPATH=src .venv-annotation/bin/python -u -m adaptive_rag.annotation32.extended
```

Повторять run/resume сейчас нельзя:после50пар генерация остановлена по заданию.
Для воспроизведения метрик достаточно сохранённых records и функции
`adaptive_rag.annotation32.extended.metrics`, без POST. Не запускать полную
calibration/audit/production. Human export и LLM smoke не смешиваются.

## Сохранность и следующие решения

Hash verification Stage3/Stage3.1, original annotation package и initial smoke
прошла. Старые исходники, соответствующие hashes initial run, сохранены под
`artifacts/annotation/stage32_extended/baseline/source/`; результаты самого run
не перезаписывались. Full provenance и integrity evidence — [VERIFICATION.json](VERIFICATION.json).
Основной uv.lock, retrieval/BGE/reranker/registered protocol не менялись.
Новых моделей и пакетов не скачивалось.

Изменены только unregistered annotation32/llm.py и lan.py для опциональных prompt/
feedback (старый default сохраняется); добавлены prompt_v2.py/extended.py,
тесты test_annotation_extended.py, новые prompt snapshots/инструкция/отчёт и
актуализированы AGENTS.md, docs/PROGRESS.md, docs/PROJECT_STATE.md.

Для следующего согласования:сначала независимые человеческие252calibration
judgments, затем сравнение и анализ source-context/direction-of-operation ошибок.
Не ослаблять exact validator; не считать технически принятые LLM-оценки эталоном.
Сохранять текущие параметры до human анализа, budget512 не исчерпывался.
Никакая оптимизация на audit не проводилась, audit остаётся закрытым. Перед ним
нужны завершённая калибровка и freeze model/prompt/guidelines/parameters/criteria.
При изменении метода после audit требуется новая независимая проверка.

**Остановка после extended smoke. Полная Calibration, Audit, Production, Test,
Graded Oracle, обучение маршрутизатора и этап4 не выполнялись.**

## Все50 итоговых предсказаний

Технически accepted; это не human/adjudicated/scientific qrels. Evidence/rationale,
исходные вопросы/target и попытки сохранены отдельно в records данного run.

| ID | Query type | Predicted relevance | Validation | Attempts | Latency,s |
| --- | --- | --- | --- | --- | --- |
| item-0255 | exact_technical_identifier | 3 | valid | 1 | 0.952 |
| item-2005 | exact_technical_identifier | 2 | valid | 1 | 0.963 |
| item-0438 | exact_technical_identifier | 0 | valid | 1 | 1.131 |
| item-0094 | exact_technical_identifier | 0 | valid | 1 | 1.049 |
| item-1000 | exact_technical_identifier | 0 | valid | 1 | 0.845 |
| item-0935 | exact_technical_identifier | 0 | valid | 1 | 0.801 |
| item-0914 | exact_technical_identifier | 2 | valid | 1 | 1.385 |
| item-0444 | exact_technical_identifier | 2 | valid | 1 | 0.893 |
| item-0248 | exact_technical_identifier | 2 | valid | 1 | 0.992 |
| item-0239 | exact_technical_identifier | 1 | valid | 1 | 1.480 |
| item-1303 | conceptual | 1 | valid | 1 | 0.819 |
| item-0986 | conceptual | 3 | valid | 1 | 0.935 |
| item-0058 | conceptual | 2 | valid | 1 | 0.971 |
| item-0049 | conceptual | 2 | valid | 1 | 1.061 |
| item-0131 | conceptual | 2 | valid | 1 | 0.913 |
| item-0357 | conceptual | 1 | valid | 1 | 0.916 |
| item-0372 | conceptual | 2 | valid | 1 | 0.844 |
| item-1140 | conceptual | 2 | valid | 1 | 1.100 |
| item-1309 | conceptual | 1 | valid | 1 | 0.940 |
| item-1960 | conceptual | 1 | valid | 1 | 1.057 |
| item-1390 | procedure_or_configuration | 2 | valid | 1 | 1.124 |
| item-0572 | procedure_or_configuration | 2 | valid | 1 | 1.088 |
| item-1905 | procedure_or_configuration | 1 | valid | 1 | 0.884 |
| item-1583 | procedure_or_configuration | 1 | valid | 1 | 0.859 |
| item-1237 | procedure_or_configuration | 1 | valid | 1 | 1.050 |
| item-1052 | procedure_or_configuration | 0 | valid | 1 | 1.252 |
| item-0744 | procedure_or_configuration | 3 | valid | 1 | 1.038 |
| item-1090 | procedure_or_configuration | 2 | valid | 1 | 0.994 |
| item-1424 | procedure_or_configuration | 3 | valid | 3 | 5.980 |
| item-0801 | procedure_or_configuration | 1 | valid | 1 | 0.927 |
| item-0017 | troubleshooting | 0 | valid | 1 | 1.078 |
| item-0426 | troubleshooting | 2 | valid | 2 | 3.014 |
| item-1806 | troubleshooting | 1 | valid | 1 | 1.058 |
| item-0921 | troubleshooting | 1 | valid | 1 | 0.985 |
| item-0822 | troubleshooting | 2 | valid | 1 | 1.060 |
| item-0687 | troubleshooting | 0 | valid | 1 | 0.895 |
| item-0354 | troubleshooting | 3 | valid | 1 | 2.047 |
| item-0555 | troubleshooting | 2 | valid | 1 | 1.278 |
| item-1522 | troubleshooting | 1 | valid | 1 | 0.887 |
| item-0275 | troubleshooting | 1 | valid | 1 | 0.961 |
| item-0168 | comparison_or_multi_section | 2 | valid | 2 | 2.725 |
| item-1210 | comparison_or_multi_section | 1 | valid | 1 | 1.075 |
| item-0280 | comparison_or_multi_section | 2 | valid | 1 | 1.390 |
| item-1078 | comparison_or_multi_section | 1 | valid | 1 | 1.154 |
| item-1882 | comparison_or_multi_section | 3 | valid | 1 | 0.842 |
| item-1875 | comparison_or_multi_section | 1 | valid | 1 | 1.008 |
| item-0559 | comparison_or_multi_section | 3 | valid | 1 | 0.815 |
| item-0077 | comparison_or_multi_section | 0 | valid | 1 | 1.009 |
| item-1495 | comparison_or_multi_section | 3 | valid | 1 | 1.239 |
| item-1641 | comparison_or_multi_section | 1 | valid | 1 | 1.080 |
