# Ubuntu → LM Studio в доверенной LAN: этап3.2, только smoke10

Текущая архитектура: Ubuntu24.04/Python3.12/.venv-annotation — клиент;
Windows11/RTX5070/LM Studio — сервер генеративной модели. Перенос проекта на
Windows отменён новым заданием. Модель google/gemma-4-e4b уже размещена оператором
на сервере; никакой LM Studio/Ollama/vLLM или generative weights на клиенте не нужны.
BGE-M3, reranker, rankings и результаты retrieval не изменяются.

## Настройка

В задании IP замаскирован как xx.x.x.2. Это не IPv4, и клиент сознательно его
отвергает. Нужен **фактический** частный IPv4 сервера. Не сканируйте сеть и не
подставляйте случайный адрес. Проверьте существование `.env`; не перезаписывайте
его. Если файла нет, можно создать собственную копию:

```bash
cp -n .env.example .env
${EDITOR:-nano} .env
```

В редакторе задайте реальный IP одновременно в OPENAI_BASE_URL и
LLM_ALLOWED_HOST. Основные настройки:

```dotenv
LLM_PROVIDER=lmstudio
LLM_CONNECTION_MODE=lan
OPENAI_BASE_URL=http://xx.x.x.2:1234/v1
OPENAI_MODEL=google/gemma-4-e4b
OPENAI_API_KEY=
OPENAI_TEMPERATURE=0
OPENAI_MAX_TOKENS=512
OPENAI_TIMEOUT=120
OPENAI_MAX_RETRIES=3
OPENAI_MAX_CONCURRENCY=1
LLM_ALLOWED_HOST=xx.x.x.2
LLM_ALLOWED_PORT=1234
OPENAI_OUTPUT_MODE=auto
OPENAI_MODEL_REVISION=unknown
LLM_QUANTIZATION=unknown
LLM_STUDIO_VERSION=unknown
```

`.env` уже игнорируется Git. Ключ вводите только в локальный редактор, не в чат,
CLI arguments или shell history. Пустой ключ означает отсутствие Authorization;
если сервер защищён, отправляется Bearer token. Env процесса имеет приоритет над
.env; проверьте, что старые переменные OPENAI_* не перекрывают нужный файл.
Секрет исключён из repr/public config/checkpoint/manifest/error output; server
error body не печатается. Ошибочный echo ключа сервером отвергается.

Metadata coordinator может заполнить вручную revision/quantization/LM Studio
version. Неизвестные значения остаются unknown. Сам `/models` не удостоверяет
хеш весов. Не редактируйте provenance уже выполненного run: сохраняйте отдельное
уточнение или новую версию. Изменение identity при resume блокируется.

## Разрешённые адреса

- Default без явной конфигурации — local: localhost/loopback HTTP. localhost
  направляется на127.0.0.1 без DNS/hosts resolution во внешний адрес.
- lan: только literal RFC1918 IPv4 (10/8,172.16/12,192.168/16), точно равный
  LLM_ALLOWED_HOST, и явно заданный порт, точно равный LLM_ALLOWED_PORT.
- Endpoint — только настроенный /v1 с route models или chat/completions;
  URL из вопроса/документа не используется для HTTP.
- Public/CGNAT/link-local/multicast адреса, DNS-имена в LAN, userinfo/query/fragment,
  произвольные paths, cloud remote и любой redirect запрещены. Proxy env не
  используется. Старые remote/approval flags не включают внешние endpoints.

HTTP разрешён только этой явно выбранной доверенной LAN/loopback. Клиент ничего
не меняет в Windows firewall. На сервере оператор должен включить прослушивание
LAN интерфейса и загрузить нужную модель; проверки listening/firewall делаются
оператором по правилам своей сети.

## Диагностика

Из корня репозитория:

```bash
make llm-check
# Прямой эквивалент:
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.lan check
# Существующий diagnostic script также адаптирован:
.venv-annotation/bin/python scripts/check_llm_api.py --models-only --output artifacts/annotation/stage32_lan/check-manual.json
```

Порядок: TCP-порт → GET /v1/models → точное совпадение configured model.
Доступные id выводятся при mismatch, другая модель автоматически не выбирается.
POST/UTF-8/structured-output проверяются **внутри** разрешённого smoke10, чтобы
не отправлять дополнительные calibration задания отдельным preflight.
`llm-check` не генерирует оценки. Отчёты: stage32_lan/checks/check-*/connection.json.

| Диагностика | Что проверить |
| --- | --- |
| not_configured_or_invalid | Реальный IPv4 вместо маски, local .env, matching allowlist/port |
| connection_refused | LM Studio запущен, слушает LAN1234, не толькоlocalhost |
| connection_timeout / network_unreachable | Маршрут/сеть и правила firewall; клиент их не меняет |
| unauthorized401 / forbidden403 | Настройку авторизации и локальный ключ, без вывода ключа |
| not_found404 | Base URL/v1, правильный compatible server |
| rate_limited429 | Ограничения сервера; ограниченный retry/backoff |
| server_error500 / service_unavailable503 | Состояние backend/GPU/server, retry ограничен |
| model_not_loaded / model_not_found / model_id_mismatch | Загрузить указанный model либо уточнить exact id, не auto-switch |
| invalid_json / invalid_schema / invalid_utf8 | Совместимость ответа, JSON Schema/fallback, формат content |
| context_length_exceeded | Серверный context budget; не обрезать target молча |
| truncated_or_refused_output | Проверить backend reasoning и output budget; текущие512 не увеличиваются автоматически |

HTTP body ошибки используется только для безопасной классификации, затем
отбрасывается. Ожидание ограничено120s на request и максимум3 дополнительными
попытками; TCP probe ограничен10s. Полная пара может включать несколько timeout
и backoff.401/403 и системные неверные настройки не маскируются нулевой оценкой.

## Единственный разрешённый LLM smoke

```bash
# Только посмотреть/зафиксировать выборку, без API:
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.lan plan
# После успешного llm-check:
make llm-smoke
# Эквивалент:
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.lan smoke
```

Выборка: seed42, по2 пары exact_technical_identifier/conceptual/
procedure_or_configuration/troubleshooting/comparison_or_multi_section из
**calibration**. Сортированные opaque item IDs и Python Random42.sample,
порядок типов закреплён в коде. Source calibration hash и membership фиксируются
до POST. Query_type нужен координатору для отбора, модели не отправляется.
Никаких audit/production/test, retrieval origin/rank/score/anchor, Oracle или
human judgments в payload. Сохраняются исходные вопрос/target, section context
и opaque IDs, оригинальные тексты не переводятся.

Используются прежние PROMPT/SCHEMA/evidence validator, включая цитату о фактической
теме для relevance0. Соседи — только для интерпретации target. По
[официальной документации LM Studio](https://lmstudio.ai/docs/developer/openai-compat/structured-output)
response_format с json_schema предназначен для structured output. При явном
отказе схемы HTTP400/422 можно зафиксировать locally validated JSON mode; context
ошибки/незагруженная модель не маскируются таким fallback. Режим сохраняется при
resume. Требуются integer0–3, exact evidence, непустой rationale и bool disputed.
Невалидный ответ сохраняется только как failed diagnostic, без принятого grade.

Generation: temperature0/max_tokens512/concurrency1. Неподтверждённые reasoning
parameters не отправляются. Если backend поддерживает отключение extended
reasoning, оператор проверяет это на сервере и фиксирует setting; клиент не
вырезает thinking из произвольного текста и не выдумывает capability модели.

Каждый run создаётся отдельно: `artifacts/annotation/stage32_lan/smoke/run-*/`.
В нём plan.json, inputs.json, connection.json, run.json, records/item-*.json,
summary.json и REPORT.md. Records содержат actual JSON content/validation,
grade/evidence/rationale при успехе, trace попыток/usage/latency, scope smoke_only.
Они **не записываются** ни в human DB, ни в итоговые scientific LLM qrels.

## Разрыв соединения и resume

```bash
make llm-smoke LLM_SMOKE_RESUME=artifacts/annotation/stage32_lan/smoke/run-ACTUAL_ID
# Или:
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.lan smoke --resume artifacts/annotation/stage32_lan/smoke/run-ACTUAL_ID
```

Идентичность code/config/model/prompt/guidelines/inputs проверяется до новых
запросов. Valid записи пропускаются, failed можно повторить с сохранением
истории. Atomic JSON с fsync/replace предотвращает принятие незавершённой записи.
После восстановления сети повторите тот же run, не создавайте новый без причины.
Смена endpoint/model/parameters требует отдельного run и явного решения, а не
молчаливого обновления старых результатов. После10 пар остановиться и анализировать.

Summary различает successful pairs, response-level JSON rate и evidence rate
с явными знаменателями, ошибки/retries, mean/median/p95 wall latency. p95 при10
парах — описательный инженерный percentile. End-to-end output tokens/second
не равен decoder-only TPS, который может быть unknown. Usage не угадывается;
попытки без usage делают billed totals неизвестными. Прогноз252/264/1511/2027
линейный по малому successful sample и может быть оптимистичен при ошибках.
Это **не разрешение** выполнить эти массивы. Technical validity не равна
семантической правильности relevance; без человека accuracy неизвестна.

## Ручное рабочее место и agreement

```bash
make annotation-ui
# Эквивалент:
PYTHONPATH=src .venv-annotation/bin/python -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Человек не должен видеть smoke predictions до сохранения независимого judgment.
UI использует только human Store, не читает smoke/LLM/Oracle. Calibration252,
reviewer_id, skip done, сохранение/resume/export и query/pair progress сохранены.
[Ручной workflow](stage32/WORKFLOW.md) применим; его исторические Windows/remote
инструкции заменены текущим документом. Audit остаётся закрытым.

Alias для **существующих независимых совместимых exports**, когда они появятся:

```bash
make annotation-agreement HUMAN_EXPORT=path/to/human.jsonl LLM_EXPORT=path/to/llm.jsonl AGREEMENT_OUTPUT=artifacts/annotation/stage32_lan/agreement-v1
# Эквивалент:
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32 compare --human path/to/human.jsonl --llm path/to/llm.jsonl --output artifacts/annotation/stage32_lan/agreement-v1
```

Smoke records не являются scientific qrels и не подставляются автоматически в
этот экспорт. Отсутствие оценок не заполняется фиктивными метриками.

`make llm-calibration` и старый CLI `annotation32 calibrate` сейчас возвращают
exit2 с объяснением: массовая calibration **не разрешена этой итерацией**.
После анализа smoke потребуется отдельное дальнейшее решение. Ни Graded Oracle,
ни router, ни stage4/test здесь не запускаются.


## Фактическая настройка и проверка

Пользователь уточнил сервер: **10.0.85.2:1235**. Локальный `.env` уже создан
с base URL `http://10.0.85.2:1235/v1`, allowlist host `10.0.85.2`, port `1235`,
ключ пустой. Шаблон выше сохраняет исходные маскированные значения задания;
для текущего сервера нужен порт1235. Проверка вне сетевых ограничений песочницы
дала TCP timeout за10.010s, до GET/models. Проверить на сервере запуск LM Studio,
прослушивание LAN и порт1235, разрешения входящих соединений Windows; проверить
сетевую доступность из Ubuntu. После исправления повторить `make llm-check`,
и только после успешной проверки — `make llm-smoke`.


Последнее исправление пользователя: endpoint теперь **10.0.85.2:1234**.
В `.env` точечно согласован `LLM_ALLOWED_PORT=1234`, остальные настройки
сохранены. Повторная проверка вне сетевых ограничений песочницы дала TCP timeout
10.006s; до API не дошла. Для текущей настройки проверять прослушивание LAN и
разрешения входящих соединений именно на порту1234. Предыдущий1235 — история.


## Сервер в VPN: актуальное уточнение

Пользователь подтвердил, что LLM находится в VPN-сети. Физический LAN-адрес
Windows не требуется, если VPN обеспечивает доступ к10.0.85.2:1234.
Текущий системный маршрут обходит VPN из-за правила10/8; без изменения маршрутов
для Linux добавлена опциональная привязка только клиентских сокетов:

```dotenv
LLM_NETWORK_INTERFACE=outline-tun1
```

Она уже добавлена в локальный `.env`; остальные значения сохранены. Пустое
значение использует обычную маршрутизацию. Выбранный интерфейс применяется и к
TCP probe, и ко всем HTTP-запросам; автоматически на другой интерфейс клиент
не переключается. Bind errors завершают запрос, системные маршруты/права/firewall
не изменяются. Требуется Linux SO_BINDTODEVICE и разрешение привязать сокет;
при PermissionError не отключайте проверку endpoint и не запускайте весь проект
от root. Interface name входит в provenance и resume identity. Endpoint allowlist,
no redirects/proxy/cloud и secret handling сохраняются.

С таким интерфейсом **TCP открывается, но GET /v1/models завершается
remote_disconnected без HTTP-ответа**, включая3 ограниченных повтора.
TCP с быстрым proxy/tun acknowledgement не доказывает доступность LM Studio.
Нужна проверка VPN-топологии и доступа между узлами: какой VPN на Windows и
кому принадлежит10.0.85.2 (Windows-хосту или VPN-серверу). Разрешение приватного
доступа/peer-to-peer не предполагается по одному совпадению10.x адресов.
После восстановления доступа остаются те же команды:

```bash
make llm-check
# Только после успешного exact model match:
make llm-smoke
```

`remote_disconnected` означает закрытие до HTTP status; это не401/404 и не ошибка
JSON модели. Пока нет успешного /models, POST и smoke не выполняются.


## Актуальный рабочий endpoint и завершённый smoke

Windows Ethernet192.168.1.85/24 доступен напрямую с Ubuntu192.168.1.91.
Рабочий `.env`:OPENAI_BASE_URL=http://192.168.1.85:1234/v1,
LLM_ALLOWED_HOST=192.168.1.85, LLM_ALLOWED_PORT=1234, LLM_NETWORK_INTERFACE=
(пусто, обычный LAN route). Ключ и generation settings сохранены. VPN-transport
остаётся опциональным, для этого endpoint не используется. GET/models и POST
подтвердили google/gemma-4-e4b.

Smoke run-f1ae0bdd0504 уже выполнен на всех10 парах:9valid,1rejected;13 POST
с3 retries. Exact evidence fail вызван пробелом перед точкой. CLI incomplete/
exit2 означает одну rejected пару, а не незавершённую обработку всех10.
Не запускать повторный smoke/resume или массовую calibration без нового решения.
Следующий разрешённый шаг этой итерации — анализ отчёта; генерация остановлена.
[Полный отчёт](stage32_lan/REPORT.md).
