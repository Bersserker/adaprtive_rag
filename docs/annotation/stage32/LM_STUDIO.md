# LM Studio и переносимый OpenAI-compatible API

## Настройка Windows 11 / RTX5070

Установите LM Studio самостоятельно с [официального сайта](https://lmstudio.ai/).
Модели эта итерация не скачивает. Предварительный кандидат Qwen3-8B GGUF Q4_K_M
требует фактической проверки на вашей машине. Пользователь выбирает конкретный
GGUF/revision и самостоятельно скачивает/загружает его в LM Studio. Зафиксируйте
версию LM Studio/backend, quantization, context length, GPU offload и reasoning
settings в заметках кандидата. Не делайте вывод о fit/performance по одному имени GPU.

В LM Studio выберите/загрузите модель, откройте Developer/Local Server, включите
OpenAI-compatible server на порту 1234 и оставьте доступ только loopback.
[Официальные endpoints](https://lmstudio.ai/docs/developer/openai-compat) включают
`GET /v1/models` и `POST /v1/chat/completions`. [JSON Schema structured output](https://lmstudio.ai/docs/developer/openai-compat/structured-output)
поддерживается API, но пригодность конкретной модели проверяется на preflight.
Не открывайте порт в LAN и не включайте auto-download из скриптов проекта.

Скопируйте `.env.example` в `.env`, не выводите ключ в терминал/чат. Настройки:

```dotenv
OPENAI_MODE=local
OPENAI_API_KEY=
OPENAI_BASE_URL=http://127.0.0.1:1234/v1
OPENAI_MODEL=
OPENAI_MODEL_REVISION=
OPENAI_TEMPERATURE=0
OPENAI_TIMEOUT=120
OPENAI_MAX_RETRIES=3
OPENAI_MAX_CONCURRENCY=2
OPENAI_MAX_TOKENS=1000
OPENAI_OUTPUT_MODE=auto
```

Если сервер требует local token, заполните OPENAI_API_KEY в локальном `.env`.
Наш loader — аналог dotenv: UTF-8/BOM, KEY=value, literal quotes, comments/blank
lines; env процесса имеет приоритет. Shell expansion/команды не выполняются;
inline comments после значения не поддерживаются. `.env` уже игнорируется Git.
Секрет не входит в repr, config hash, logs, manifests или CLI arguments.

## 1. Доступность и имя модели

Из корня свежего проекта после Windows setup:

```powershell
$env:PYTHONPATH='src'
$env:PYTHONUTF8='1'
.\.venv-annotation\Scripts\python.exe scripts/check_llm_api.py --models-only --output artifacts/annotation/stage32/models-001.json
```

На Ubuntu используйте `.venv-annotation/bin/python` вместо Scripts/python.exe
(скрипт сам добавляет src в sys.path). В выводе модели — только реальные id
из `/models`. Скопируйте точный id в OPENAI_MODEL; не угадывайте по кандидату.
`/models` не доказывает версию весов. Для локального GGUF получите хеш:

```powershell
Get-FileHash 'C:\YOUR_MODEL_DIRECTORY\actual-model.gguf' -Algorithm SHA256
```

В `.env` закрепите `OPENAI_MODEL_REVISION=sha256:<полный полученный хеш>`.
Для provider-neutral режима используйте неизменяемую revision доступной модели;
если провайдер не гарантирует pinning, явно запишите это ограничение. Не вписывайте
в manifests абсолютный путь к весам. У нас API не может удостоверить, что сервер
действительно загрузил именно этот GGUF; это проверяет оператор.

## 2. Проверка structured JSON, evidence и UTF-8

```powershell
.\.venv-annotation\Scripts\python.exe scripts/check_llm_api.py --limit 5 --output artifacts/annotation/stage32/preflight-001.json
```

Сначала 5 примеров, при необходимости новая версия preflight с `--limit 10`.
Генерация возможна только по calibration; не использовать audit для preflight.
Каждый вызов ограничен OPENAI_TIMEOUT секунд, retry максимум
OPENAI_MAX_RETRIES дополнительных попыток с backoff, 429/5xx повторяются,
401/403 не повторяются. Validation failures также имеют ограниченный retry;
полная пара может занимать несколько request timeouts, это отражается во времени.
Native JSON Schema пробуется при auto; только явный HTTP400/422 включает fallback
на plain JSON со схемой в системном prompt и обязательной локальной валидацией.
Выбранный effective mode фиксируется на весь batch. Другие ошибки не вызывают
тихой смены режима. После freeze этот режим входит в идентичность методики.

Проверяются integer rel0–3, обязательные rationale/disputed/evidence, отсутствие
extra fields, строгий UTF-8, exact evidence в target chunk, finish_reason stop
и совпадение response.model с выбранным id. JSON не вырезается из reasoning/текста.
Если Qwen думает вместо выдачи JSON, настройте reasoning/chat template в LM Studio
или зарегистрируйте новый output budget и повторите preflight. Reasoning settings
зависят от backend: [пояснение Qwen](https://qwenlm.github.io/Qwen-Agent/en/guide/get_started/configuration/).
Не удаляйте thinking произвольной регуляркой и не принимайте truncated output.

Отчёт содержит реальные примеры и validation/performance только при успехе.
Не выдавайте его независимому человеку до сохранения human judgments.
Недоступность модели/API означает status unavailable и exit2 — не фиктивный успех.

## 3. Измерения и прогноз

В preflight измеряются elapsed wall seconds пары, usage prompt/completion tokens,
`output_tokens_per_wall_second` (end-to-end, включая prompt processing/HTTP/retry).
Это не чистая скорость decoder. Стандартный compatible response не обязан
сообщать decoder TPS, поэтому decoder_tokens_per_second остаётся null.
Нельзя подменять отсутствие usage оценкой по длине строки. Прогнозы для 252 и2027
пар — экстраполяция малого sample; serial time и идеальная нижняя граница при
заданной concurrency показаны отдельно. Это не замер полной разметки и не
разрешение production. Время/токены зависят от длины текста и reasoning/warmup.

При повторной генерации учитываются usage всех полученных ответов, включая
невалидные; если запрос не сообщил usage, суммарные billed tokens неизвестны.
Для ошибок batch отчёт помечает неполноту расходов. `input_tokens/output_tokens`
самого успешного ответа и агрегаты `billed_*` различаются. Fallback capability
probe может иметь неизвестный разовый расход, который не выдаётся за нулевой.

Цены не угадываются. Можно задать OPENAI_INPUT_PRICE_PER_MILLION и
OPENAI_OUTPUT_PRICE_PER_MILLION в единицах валюты провайдера; тогда формула
(input_tokens*input_price + output_tokens*output_price)/1e6. Без обоих тарифов
стоимость null. Для полностью локального сервера денежные API-тарифы неприменимы;
это не нулевая электроэнергия/стоимость оборудования. Массовую платную разметку
не запускать до отдельного согласования расходов.

## 4. LLM calibration с resume

```powershell
$env:PYTHONPATH='src'
.\.venv-annotation\Scripts\python.exe -m adaptive_rag.annotation32 calibrate --preflight artifacts/annotation/stage32/preflight-001.json --limit 5
# После проверки результатов и расходов — весь calibration, без production:
.\.venv-annotation\Scripts\python.exe -m adaptive_rag.annotation32 calibrate --preflight artifacts/annotation/stage32/preflight-001.json --limit 252
```

Ubuntu: `PYTHONPATH=src .venv-annotation/bin/python -m ...` с теми же аргументами.
До успешного совпадающего preflight команда отказывается работать.
Параллельность 1–2, по умолчанию2; preflight выполняется последовательно.
Checkpoint фиксирует task/model/prompt/guidelines/parameters/output mode.
Повторный вызов пропускает сохранённые пары и пытается снова только неуспешные.
Смена идентичности требует отдельного versioned WORK; старую базу не удалять.

Выходы только под `artifacts/annotation/stage32/llm_calibration/`:
`run.json`, `judgments/llm/judgments.sqlite3`, `llm-draft.jsonl`, `last_call.json`,
`events.log`. Human база находится в другом каталоге и не открывается модулем.
LLM drafts не становятся adjudicated/verified qrels автоматически.

## Optional remote после отдельного решения

В приложенном пользователем плане допускается позже произвольный HTTPS compatible
server. Код не привязан к LM Studio, но local остаётся default. Для remote нужно
явно OPENAI_MODE=remote, HTTPS URL без userinfo/query/fragment, API key в .env,
REMOTE_DATA_TRANSFER_APPROVED=true и REMOTE_TERMS_REVIEWED=true после проверки
права передачи корпуса (pinned metadata: CC BY4.0, attribution сохраняется) и
условий конкретного провайдера. Команда API/calibrate дополнительно требует
`--allow-remote`. Флаги — запись решения оператора, не автоматическая юридическая
проверка условий. Без неё remote не включать. Текущая итерация **не обращалась**
к внешним LLM/API и не согласовывает платную массовую разметку.

Redirects запрещены, ключ передаётся только исходному endpoint, proxies отключены,
HTTPS использует стандартную проверку сертификатов. Ошибки не печатают body,
headers или секрет; ошибки авторизации возвращают безопасный HTTP status.
