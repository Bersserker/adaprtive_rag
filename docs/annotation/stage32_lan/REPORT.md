# Этап 3.2: реальный LLM smoke завершён

## Подключение и результат

**Обработаны все10 разрешённых calibration-пар:9 valid,1 rejected. Генерация
остановлена.** Штатный CLI возвращает status=incomplete/exit2, поскольку10/10
валидных judgments не получены; это не прерывание запуска и не разрешение
продолжать retries. Все предусмотренные3 повтора неуспешной пары уже выполнены.

Рабочий endpoint:`http://192.168.1.85:1234/v1`, физический Ethernet Windows.
Ubuntu192.168.1.91 и Windows192.168.1.85 находятся в одной /24 подсети.
VPN-адрес10.0.85.2 принадлежит outline-tap0. Принудительный доступ к нему через
outline-tun1 открывал TCP, но GET закрывался до HTTP status; прямой Ethernet
endpoint успешно прошёл TCP, /models и фактическую генерацию. Настройки
системных маршрутов/firewall/VPN не изменялись. В `.env` точечно обновлены только
base URL/allowed host/network interface; ключ и generation parameters сохранены.

Фактический идентификатор `/models` и ответов генерации:
**google/gemma-4-e4b**, строго соответствует конфигурации. Другая модель не
выбиралась. Revision, quantization, LM Studio version — **unknown**; /models
эти сведения не предоставил. Model fingerprint/metadata, если возвращены,
сохранены в исходных records; нельзя считать model ID хешем весов.

Run:`run-f1ae0bdd0504`; 2026-12-27 14:53:09.891606–14:53:39.775323 MSK.
Generation:temperature0, max_tokens512, concurrency1, timeout120s, retries3,
output_mode=schema. Все ответы прошли JSON Schema; fallback не потребовался.
Непроверенные reasoning-параметры не отправлялись.

## Все10 результатов

Шкала0–3; оценки ниже — предсказания LLM, не human/adjudicated labels.
Tokensin/out — сумма по всем попыткам пары. У rejected-пары оценка не принята;
сырые ответы доступны только как диагностические записи. Все10 исходных вопросов,
target chunks, evidence/rationale, latency и attempt history сохранены в
`artifacts/annotation/stage32_lan/smoke/run-f1ae0bdd0504/records/*.json`.

| Blinded ID | Query type | Relevance | Validation | Latency,s | Tokensin/out | Retries |
| --- | --- | --- | --- | --- | --- | --- |
| item-1854 | exact_technical_identifier | 2 | valid | 10.283 | 714/88 | 0 |
| item-0255 | exact_technical_identifier | не принята | failed | 10.583 | 3200/374 | 3 |
| item-0078 | conceptual | 1 | valid | 1.134 | 774/116 | 0 |
| item-1154 | conceptual | 2 | valid | 1.135 | 939/121 | 0 |
| item-0681 | procedure_or_configuration | 3 | valid | 0.840 | 838/84 | 0 |
| item-0645 | procedure_or_configuration | 2 | valid | 0.979 | 752/100 | 0 |
| item-0317 | troubleshooting | 1 | valid | 0.912 | 682/93 | 0 |
| item-1988 | troubleshooting | 0 | valid | 1.775 | 818/186 | 0 |
| item-0267 | comparison_or_multi_section | 3 | valid | 0.956 | 730/95 | 0 |
| item-1927 | comparison_or_multi_section | 0 | valid | 1.054 | 692/113 | 0 |

Выборка seed42:2 пары каждого типа, membership совпадает с ранее зафиксированным
[SELECTION.json](SELECTION.json). Использован только calibration; audit/production/
test для генерации не использовались. Query type нужен только для отбора и в
payload не передавался. Retrieval strategy/rank/score/source-anchor/Oracle/human
judgments не передавались. Оригинальные вопросы/документация не переводились.

## Реальные JSON и причина отказа

Принятый технически валидный ответ item-0681:

```json
{
  "relevance": 3,
  "evidence": "To roll back the deployment to your last working version, use the rollout undo subcommand: kubectl rollout undo deployments/kubernetes-bootcamp",
  "rationale": "The chunk provides the exact command and explanation for rolling back a deployment to its previous known state using `kubectl rollout undo`, which directly answers how to roll back a Deployment.",
  "disputed": false
}
```

Первый ответ item-0255, **не принятый** из-за неточной цитаты:

```json
{
  "relevance": 2,
  "evidence": "In practice, this means it must use the https scheme, and should serve an OpenID provider configuration at {service-account-issuer}/.well-known/openid-configuration.",
  "rationale": "The chunk provides a specific URL path for serving the OIDC discovery information when token projection is enabled for ServiceAccounts, which partially answers the question about the default URL path.",
  "disputed": false
}
```

Во всех4 попытках item-0255 модель убрала пробел перед точкой: в target
`openid-configuration .`, в evidence `openid-configuration.`. Поэтому длинная
цитата не является точной подстрокой chunk. JSON/schema корректны; exact evidence
проверка правильно отклонила ответ. Rationale на повторных попытках слегка
изменялся, цитата оставалась неточной. Выдуманный accepted grade не сохранён:
record relevance/evidence/rationale=None. Автокоррекция, нормализация пробелов,
изменение prompt/schema/guidelines и повторный run не выполнялись.

Это наблюдаемая ошибка точного копирования, а не доказанная ошибка relevance.
Без независимой human разметки нельзя оценить semantic accuracy или установить
систематическую частоту ошибок модели по одному smoke. Похожие ошибки могут
требовать отдельной калибровки, но критерий exact evidence сейчас не ослабляется.

## Производительность и ошибки

- 10 обработанных пар;9 accepted,1 rejected;13 POST attempts,3 дополнительных
  запроса.4 неуспешные completion attempts — invalid_evidence на одной паре.
- JSON valid13/13=100%; schema valid13/13=100%; exact evidence9/13=69.23%
  на уровне ответов,9/10=90% на уровне итоговых пар. Это техническая валидность,
  не корректность relevance. HTTP/UTF-8/schema/truncation ошибок не зарегистрировано.
- Общий wall time29.884s. Средняя pair latency2.965s, median1.094s,
  p9510.448s по10 парам, включая retries/backoff. Первая пара10.283s; отдельно
  JIT/model load не измерялись, причина её задержки не установлена.
- Среди9 accepted: mean input771.00, mean output110.67 tokens на ответ;
  mean end-to-end output tokens/sec92.55 (среднее индивидуальных скоростей).
- По всем13 ответам:input10139/output1370 tokens, mean779.92/105.38.
  Взвешенная скорость по всему run1370/29.884=45.84 output tokens/s. Она включает
  prompt processing, сеть, validation и backoff; decoder-only rate неизвестен.

Сырые данные:[SMOKE_SUMMARY.json](SMOKE_SUMMARY.json),
[SMOKE_EXTENDED_METRICS.json](SMOKE_EXTENDED_METRICS.json).
Нельзя сравнивать среднее индивидуальных скоростей со взвешенным wall throughput
без учёта различия знаменателей. P95 на10 парах — только описательный показатель.

## Предварительный прогноз времени

Последовательная обработка, минуты. Первый сценарий использует среднее9 accepted
пар2.119s и оптимистичен. Второй использует2.965s по всем10 парам с наблюдавшимися
retries; он оценивает затраты на обработку, **не получение100% valid judgments**.

| Число пар | Только accepted, оптимистично,min | Все attempted с ошибками,min |
| --- | --- | --- |
| 252 | 8.90 | 12.45 |
| 264 | 9.32 | 13.05 |
| 1511 | 53.36 | 74.67 |
| 2027 | 71.58 | 100.17 |

Прогнозы не являются измеренной online latency полного набора или разрешением
его обрабатывать. n=10, длины/тематика/нагрев/cache/model loading/retries могут
изменить результат; доверительный интервал производительности не установлен.
Часть пар может требовать human review. Никакой массовой разметки не запускалось.

## Воспроизводимость, тесты и сохранность

173 автоматических теста прошли6.11s; Ruff lint/format passed:
[VPN_TEST_RESULTS.txt](VPN_TEST_RESULTS.txt),[VPN_LINT_RESULTS.txt](VPN_LINT_RESULTS.txt).
Покрыты интерфейсный transport, host/port allowlist, no redirects/proxy/cloud,
optional auth/secret handling, UTF-8/JSON/schema/evidence, bounded retry,
checkpoint/resume без повторной генерации валидных пар, отбор2×5 и separation
smoke/human/scientific storage. Последняя итерация после тестов меняла только
настройки подключения, документы и результаты smoke, не код.

Хеши registered Stage3 plan/code/config,4raw/25prepared/16run outputs,
2027annotation pairs и prior Stage3.1 проверены; исходные результаты неизменны.
Основной uv.lock, BGE/reranker/retrieval не менялись. Модели/серверы не скачивались
и не устанавливались на Ubuntu. Human/adjudicated/qrels хранилища не использовались.

[SMOKE_PLAN.json](SMOKE_PLAN.json) содержит seed/membership, config/input/prompt/
schema/guidelines/code hashes. [SMOKE_RUN.json](SMOKE_RUN.json) — timestamps,
model metadata и generation status. Секреты не включены, `.env` игнорируется Git.
Предыдущая диагностика сохранена в [PRE_SMOKE_REPORT.md](PRE_SMOKE_REPORT.md).

## Изменённые файлы и команды

Текущая инженерная работа:
`.env.example`, Makefile, AGENTS.md, docs/PROGRESS.md, docs/PROJECT_STATE.md;
`annotation32/{config,api,lan,__main__,migration}.py`, scripts/check_llm_api.py;
tests/unit/{test_annotation32,test_annotation_lan}.py;
[LM_STUDIO_LAN.md](../LM_STUDIO_LAN.md) и текущий каталог отчёта. Local `.env`
содержит только локальные настройки и не включается в отчёты/пакеты/Git.
Прежние PROMPT/SCHEMA/evidence validator в annotation/ повторно использованы.
Migration verifier допускает изменение живого Makefile только при наличии
точного prior Stage3.1 snapshot. Идентификаторы заданий не менялись.

Сейчас можно проверять соединение и запускать независимую ручную разметку:

```bash
make llm-check
make annotation-ui
# Python equivalents:
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.lan check
PYTHONPATH=src .venv-annotation/bin/python -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Команда выполненного smoke:`make llm-smoke` (Python:`python -m
adaptive_rag.annotation32.lan smoke` в .venv-annotation с PYTHONPATH=src).
**Не повторять smoke или resume после этой остановки без нового решения.**
Массовый `make llm-calibration` по-прежнему заблокирован. Команда agreement
предназначена только для реальных независимых exports, которых пока нет:

```bash
make annotation-agreement HUMAN_EXPORT=path/to/human.jsonl LLM_EXPORT=path/to/llm.jsonl AGREEMENT_OUTPUT=artifacts/annotation/stage32_lan/agreement-v1
```

Рекомендация:для анализа smoke сохранить temperature0/max_tokens512/concurrency1.
Token budget не исчерпывался; оснований увеличивать его нет. Перед дальнейшей
калибровкой отдельно решить вопрос exact evidence и независимого human review;
сейчас prompt/model/guidelines не оптимизировались и audit не открывался.
Ни Graded Oracle, ни router/stage4/test не выполнялись. Работа остановлена после
разрешённого smoke10, как требовалось.
