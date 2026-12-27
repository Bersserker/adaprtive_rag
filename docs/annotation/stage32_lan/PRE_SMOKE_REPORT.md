# Этап 3.2: Ubuntu → LM Studio по LAN/VPN

## Актуальный статус после уточнения VPN

LLM находится в VPN-сети (уточнено пользователем). Физический LAN-IP Windows не
требуется; актуальный endpoint остаётся10.0.85.2:1234. Для клиента реализована
опциональная `LLM_NETWORK_INTERFACE=outline-tun1`, уже добавленная в `.env`.
Привязка только сокетов, без изменения системных маршрутов/firewall/VPN.
Другие строки `.env`/ключ не изменялись. Пустой interface сохраняет прежний режим.

Последняя проверка `make llm-check` через VPN: TCP passed0.000262s, затем
GET/models **remote_disconnected**, HTTP status отсутствует, models elapsed7.921s
с ограниченными retry/backoff. Перед этим разовый GET через тот же интерфейс
также завершился RemoteDisconnected0.192s. Всего5 попыток GET (1 разовая +
4 в штатной диагностике); доставка их до самого LM Studio не подтверждена.
Это не latency генерации и не подтверждённая работоспособность API.

Статус:`blocked_vpn_http_disconnected`. POST0, smoke0, LLM retries0. Модельный ID
и качество/производительность/прогнозы неизвестны. Вопрос о VPN на Windows и о
принадлежности10.0.85.2 хосту/шлюзу передан пользователю. Массовых запусков нет.

Технические изменения: optional interface field в config/.env.example,
allowlist-checked SO_BINDTODEVICE connector и HTTP handler в api.py, тот же
connector для TCP diagnostics, явная классификация remote_disconnected.
Привязка не имеет fallback на системный маршрут, не меняет endpoint/стратегию.
Unknown interface/permission errors не подавляются.

**173 теста прошли (6.11s)**; lint/format passed. Новые проверки: interface config,
недопустимые имена/local-mode, bind перед connect, запрет fallback, закрытие сокета
при ошибке, одинаковый VPN connector для HTTP/TCP, RemoteDisconnected diagnostic.
Логи:[VPN_TEST_RESULTS.txt](VPN_TEST_RESULTS.txt),
[VPN_LINT_RESULTS.txt](VPN_LINT_RESULTS.txt).
Последний check:[CONNECTION_CHECK.json](CONNECTION_CHECK.json);
разовый GET:[VPN_MODELS_PROBE.json](VPN_MODELS_PROBE.json).
Предыдущие разделы ниже сохраняют историю диагностики до уточнения VPN.


## Фактический результат текущей итерации

Инфраструктура подготовлена и проверена. Пользователь исправил фактический
endpoint `http://10.0.85.2:1234/v1`. Существующий игнорируемый `.env` сохранён; точечно синхронизирован только порт
allowlist `10.0.85.2:1234`, temperature=0, max_tokens=512, concurrency=1,
timeout=120 s, max_retries=3; ключ пустой. Остальные строки существующего `.env` и ключ сохранены.

Проверка после исправления `.env` 2026-12-27: первоначально endpoint был на
1234, allowlist на1235; конфигурация отклонена до сети, затем allowlist
синхронизирован с endpoint. Ранее: первая попытка в ограниченной песочнице дала
`connection_unavailable` и не является свидетельством недоступности сервера.
Повторная проверка вне сетевых ограничений песочницы дала **TCP
`connection_timeout` за 10.006 s**. Статус: `blocked_tcp_timeout`.
Доступность сервера из этой среды не подтверждена; причина timeout не установлена.
Сеть не сканировалась, другие адреса/порты не проверялись, firewall не менялся.

Отчёт повторной проверки:
`artifacts/annotation/stage32_lan/checks/check-c23b9d4a7488/connection.json`.
Последняя проверка нового порта1234, как и предыдущая порта1235, не дошла до
`/v1/models`: GET 0, POST 0, LLM retries 0.
Smoke не запускался, поскольку проверка соединения не пройдена.
Идентификатор ожидаемой модели — `google/gemma-4-e4b`; фактический ID,
revision, quantization и LM Studio version — `unknown`.

Результатов JSON от модели нет. Relevance, evidence, latency генерации,
median/p95, input/output tokens и tokens/sec отсутствуют. TCP timeout не является
latency обработки пары. Прогнозы для 252/264/1511/2027 пар не рассчитаны.
Техническая валидность и точность релевантности также не оценивались.
Ответы тестовых имитаторов не выдаются за результаты модели.

## Зафиксированная выборка

Только существующий calibration: seed 42, по две пары каждого типа. Сначала
сортируются opaque item IDs внутри типа, затем используется Python Random(42)
с последовательными sample(2) в фиксированном порядке пяти типов. Тексты и ID
существующих заданий не меняются. Query type используется координатором для
отбора и не передаётся модели.

| Blinded item ID | Query type | Реальная оценка |
| --- | --- | --- |
| item-1854 | exact_technical_identifier | не запускалась |
| item-0255 | exact_technical_identifier | не запускалась |
| item-0078 | conceptual | не запускалась |
| item-1154 | conceptual | не запускалась |
| item-0681 | procedure_or_configuration | не запускалась |
| item-0645 | procedure_or_configuration | не запускалась |
| item-0317 | troubleshooting | не запускалась |
| item-1988 | troubleshooting | не запускалась |
| item-0267 | comparison_or_multi_section | не запускалась |
| item-1927 | comparison_or_multi_section | не запускалась |

Hash источника и полный membership: [SELECTION.json](SELECTION.json).
Никакие audit/production/test пары для генерации не выбирались.

## Реализовано

- Расширен существующий клиент: безопасный local по умолчанию и LAN с точным
  allowlist частного IPv4/порта, только заданный `/v1`. Нет cloud fallback,
  redirects, proxy inheritance, DNS-адресов LAN или URL из датасета.
- `.env`/env, optional Bearer, исключение ключа из публичной конфигурации и
  ответов об ошибках; `.env` игнорируется Git, создан с новым адресом без ключа; прежние файлы не перезаписывались.
- Последовательная диагностика TCP → `/models` → exact model match. POST,
  UTF-8/JSON Schema/exact evidence проверяются внутри разрешённых десяти пар,
  без дополнительного отдельного набора генераций.
- Используются прежние PROMPT/SCHEMA/evidence validator. Структурированный
  JSON предпочтителен; при отказе схемы предусмотрен локально валидируемый JSON.
- Отдельное атомарное хранение smoke, checkpoint/resume с проверкой identity,
  сохранением истории retries и пропуском валидных результатов. Невалидная оценка
  не принимается как judgment и не записывается в human/scientific storage.
- Provenance: hash prompt/schema/guidelines/config/input/code, model ID и доступные
  metadata, timestamp/run ID. Недоступные model metadata остаются unknown.
- Статистика запросов/ошибок/retries, latency, токенов и условные прогнозы времени
  готовы для реальных наблюдений. Малый n=10 и оптимистичность прогнозов при
  ошибках явно отмечены; end-to-end output tokens/sec не называется decoder rate.
- Добавлены Make/Python команды; массовая calibration сейчас завершается с
  объяснением запрета. Существующее ручное приложение и agreement CLI используются
  повторно. Новая миграция на Windows не выполнялась.

## Проверки

164 автоматических теста прошли (6.01 s); Ruff lint и format-check прошли.
Включены LAN allowlist/rejections, отсутствие redirect/proxy/secret leaks,
optional auth, диагностика HTTP/TCP, JSON/UTF-8/evidence failures, schema fallback,
выборка 2×5, serial smoke, resume без повторной генерации валидных пар,
разделение хранилищ и отсутствие фиктивных прогнозов.
Ранее существовавшие проверки приложения, agreement, artifact roundtrip и
сохранности исходных материалов также прошли в общем запуске.

```bash
.venv-annotation/bin/python -m ruff check src tests scripts
.venv-annotation/bin/python -m ruff format --check src tests scripts
.venv-annotation/bin/python -m pytest -q
```

Логи: [TEST_RESULTS.txt](TEST_RESULTS.txt), [LINT_RESULTS.txt](LINT_RESULTS.txt).
Проверки команд с exit codes: [COMMAND_CHECKS.json](COMMAND_CHECKS.json).
Для UI и agreement в этом списке выполнен dry run; работа приложения покрыта
существующими тестами. Реальных human judgments для сравнения нет.
Сохранность зарегистрированных Stage 3 и Stage 3.1 проверена отдельно по хешам
(см. READINESS.json). Основной uv.lock и модельные/retrieval файлы не менялись.

## Дальнейший запуск

В корне проекта на Ubuntu. Локальный `.env` уже настроен на `10.0.85.2:1234`.
Проверить, что LM Studio запущен, слушает LAN на порту **1234**, сервер доступен
из Ubuntu и входящие соединения разрешены настройками Windows. Клиент firewall
не изменяет. Ключ, если он нужен, вводить только локально. После устранения timeout:

```bash
make llm-check
make llm-smoke
# Если запуск был прерван, указать напечатанный каталог существующего run:
make llm-smoke LLM_SMOKE_RESUME=artifacts/annotation/stage32_lan/smoke/run-<id>
# Независимая ручная разметка:
make annotation-ui
```

Python эквиваленты и команды agreement приведены в инструкции. Smoke сохраняется
в `artifacts/annotation/stage32_lan/smoke/run-<id>/`: plan.json, inputs.json,
connection.json, run.json, records/*.json, summary.json, REPORT.md. Не удалять
checkpoint ради повтора. Не запускать новый smoke вместо resume без причины:
он повторно вызовет генерацию для тех же десяти пар.

Рекомендуемые параметры остаются temperature=0, max_tokens=512, concurrency=1,
timeout=120 s, max_retries=3. Непроверенные reasoning-параметры не отправляются;
возможность отключения расширенных рассуждений проверяет оператор backend.
Без реального smoke оснований менять параметры нет.

## Изменённые файлы

- `.env.example`, `Makefile`, `AGENTS.md`, `docs/PROGRESS.md`, `docs/PROJECT_STATE.md`.
- `src/adaptive_rag/annotation32/{config,api,__main__,migration}.py`;
  новый `src/adaptive_rag/annotation32/lan.py`.
- `scripts/check_llm_api.py`, `tests/unit/test_annotation32.py`;
  новый `tests/unit/test_annotation_lan.py`.
- Новые `docs/annotation/LM_STUDIO_LAN.md` и `docs/annotation/stage32_lan/*`.

Изменение migration verifier только разрешает эволюцию живого Makefile при
сохранении его точных прежних байтов в существующем prior_stage31 snapshot.
Исходные файлы `annotation/`, зарегистрированные планы и научные результаты
не изменены. Дополнительные snapshot/configuration/selection артефакты этой
итерации находятся в игнорируемом `artifacts/annotation/stage32_lan/`.

## Ограничения и остановка

TCP timeout — проверка LM Studio API и десять реальных оценок пока недоступны. Без
human judgments нельзя оценить semantic relevance accuracy/согласованность.
Exact evidence проверяет наличие цитаты, но не её достаточность. `/models`
не удостоверяет хеш весов; unknown metadata требуют сведений оператора.
P95 на десяти парах — только описательный инженерный показатель.

Массовая calibration, audit, production, test, retrieval, Graded Oracle,
router training и stage 4 не выполнялись. Работа остановлена на TCP timeout. После восстановления доступности разрешён
только smoke 10 пар; массовые запуски не разрешены.


## Диагностика после лога LM Studio

Лог пользователя подтверждает запуск сервера и правильные endpoint `/v1/models`
и `/v1/chat/completions`. Менять API path оснований нет. Это лог запуска,
а не подтверждение доступности сервера с Ubuntu.

На Ubuntu Wi-Fi имеет192.168.1.91/24, Outline-интерфейс10.0.85.5/32. Маршрут
к10.0.85.2 идёт через192.168.1.254 dev wlp4s0 src192.168.1.91. Правило28957
`to 10.0.0.0/8 lookup main` исключает адрес из Outline-таблицы7113. При выборе
исходного10.0.85.5 маршрут остаётся через Wi-Fi. Дополнительный TCP probe5s
также завершился timeout до HTTP. Это не устанавливает окончательную причину.

Запрошен IPv4 физического Wi-Fi/Ethernet Windows, чтобы отличить LAN-адрес
от возможного адреса виртуального адаптера:

```powershell
Get-NetIPAddress -AddressFamily IPv4 | Select-Object InterfaceAlias,IPAddress,PrefixLength
```

Маршруты/VPN/firewall не менялись; генераций нет.
Доказательства: [NETWORK_DIAGNOSIS.json](NETWORK_DIAGNOSIS.json).
