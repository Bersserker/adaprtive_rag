# Этап3.2: инфраструктура калибровки и перенос подготовлены

27 декабря 2026 года, Europe/Moscow. Пользователь принял3.1 и разрешил техническую
подготовку3.2 с переносом на Windows. Текущая итерация завершена инфраструктурой;
**сама калибровка и независимая оценка качества ещё не выполнены**. Реальных
human/LLM judgments нет, local LM Studio недоступен. Научный HOLD сохраняется.

## Результат и команды

1. [Рабочее место человека](WORKFLOW.md): точные Ubuntu/Windows команды,
   reviewer_id, выбор calibration252, обязательные evidence/rationale, disputed,
   сохранение/resume, skip done, намеренная правка, query/pair progress и export.
2. [LM Studio / API / LLM calibration](LM_STUDIO.md): exact /models discovery,
   weight revision, JSON Schema/fallback, UTF-8/evidence, bounded retry/timeouts,
   usage/rate/time/cost estimates, concurrency2 и checkpoint/resume.
3. [Windows setup](../../SETUP_WINDOWS.md), [миграция](../../MIGRATION.md): Git
   или source overlay, artifact export/import, hashes, PowerShell команды,
   новый runtime вместо копирования окружения.
4. [Состояние проекта](../../PROJECT_STATE.md), [следующие шаги и стартовый prompt](../../NEXT_STEPS.md)
   восстанавливают контекст без истории чата/персональных Skills.
5. [Перечень текущих изменённых/новых файлов](FILES_CHANGED.txt) включает также
   принятые, но ещё не закоммиченные файлы3.1. Они включаются в source overlay
   без изменения их исходных результатов.

Новый entrypoint `adaptive_rag.annotation32` расширяет workflow, используя прежние
Store/evidence/PROMPT/SCHEMA/agreement. Прежние модули annotation не переписаны.
Исходные ANNOTATION_GUIDELINES, GRADED_ORACLE_PROTOCOL, annotation package,
manifest/ID calibration/audit/production и результаты3/3.1 сохранены.
Переход между версиями UI не меняет task hashes; новое human хранилище находится
под stage32/judgments/human, LLM — stage32/llm_calibration/judgments/llm.
Две базы не смешиваются. Binary qrels и adjudication остаются отдельно.

## Калибровка, audit и версии

Calibration:252 pairs/25 queries. Независимый audit:264/25. Production:1511/150.
Точные hashes/relative paths/counts зафиксированы в трёх новых stage32 manifests,
без пересоздания исходных заданий. Audit/production metadata доступны для проверки
целостности; тексты audit не используются для LLM probes/подбора методики.

UI по умолчанию исключает done, считает пары и полностью завершённые запросы,
поддерживает исправление только с явной отметкой. Human UI не читает automatic
judgments, Oracle или coordinator scores. Оригинальные вопросы не переводятся.
При закрытии сохраняются только отправленные формы; SQLite commits/revisions
обеспечивают resume. reviewer_id не является аутентификацией — организация
доступа/ослепления остаётся ответственностью координатора.

Config загружается из .env/env без вывода ключа, версии prompt/schema/guidelines,
model id/revision, parameters/output mode и task hashes сохраняются отдельно
от секрета. Native schema capability выбирается на calibration preflight;
HTTP400/422 позволяет явно зафиксированный locally validated JSON fallback.
Malformed/truncated JSON, invalid evidence/UTF-8/wrong model отвергаются.
При retry учитывается usage невалидных ответов; неполный usage остаётся unknown.

Подготовлены real-data QA: QWK, Accuracy, MacroF1, confusion matrix, query_type,
grade support/precision/recall/exact agreement/F1, ошибки2/3балла, binary>=2,
paired query-cluster bootstrap95% CI (2000,seed42). Выходы содержат directional
error candidates, не выдуманные semantic причины. При отсутствии оценок
[PENDING_CALIBRATION](PENDING_CALIBRATION/REPORT.md) показывает awaiting/null.

Freeze требует full real calibration и совпадающую provenance, закрепляет
model/prompt/guidelines/parameters/criteria/code и exports до открытия audit.
Критерии пока **предложены**, не объявлены принятыми/пройденными. Audit gate
закрыт; положительный технический тест freeze на synthetic fixture не является
реальным freeze. Audit failure требует нового independent review, не настройки
по старому audit. Graded Oracle и production не запускаются.

## Фактические проверки

| Проверка | Результат |
| --- | --- |
| Полная регрессия `.venv-annotation/bin/python -m pytest -q` | **123 passed**, включая96 прежних и27 новых |
| Ruff lint/format | passed; прежние source files3.1 не форматировались заново |
| Streamlit AppTest | Русский UI, calibration selection, progress pair/query, save/skip, navigation, restart, reviewer isolation; synthetic writes только в pytest tmp |
| Реальный временный сервер3.2 | loopback health200/body ok, сервер остановлен, judgments не созданы |
| Config/API technical tests | Env precedence, secret exclusion, explicit remote/license/HTTPS guards,429 retry/401 fail, native schema fallback, UTF-8/evidence validation, concurrency<=2, token forecasts, resume identity |
| Freeze/audit tests | Неполная калибровка блокируется; synthetic complete freeze открывает audit, изменение метода/конфига повторно блокирует |
| Real artifact roundtrip | Raw/dev_v1/run/package экспортированы и импортированы в tmp matching clone; все content hashes совпали; conflict/tampering/traversal отвергнуты |
| Original integrity | Все4 raw,25 prepared outputs,16 run outputs, registered stage3 code/config/plan/uv.lock,9 curated stage3 outputs и stage31 results сохранены |
| Prior3.1 snapshots | Все32 curated файла до изменений сохранены и проверены; изменяемые AGENTS/progress имеют прежние exact bytes в snapshot |
| Windows dependency resolve | 42 packages resolved для win_amd64/Python3.12; добавочный colorama0.4.6 вынесен в новый Windows lock |
| Настоящий Windows/PowerShell/GPU runtime | **Не запускался:** на текущей машине Ubuntu, pwsh отсутствует. Scripts подготовлены, требуется target check |
| Local `/models` | unavailable и в sandbox, и при отдельной host loopback проверке; никаких generation samples |
| Real human/LLM agreement | Не оценено:0 real judgments; quality/CI null, не фиктивные значения |

Подтверждения: [READINESS.json](READINESS.json), [TEST_RESULTS.txt](TEST_RESULTS.txt),
[LINT_RESULTS.txt](LINT_RESULTS.txt), [UBUNTU_ENVIRONMENT.json](UBUNTU_ENVIRONMENT.json),
[STREAMLIT_SMOKE.json](STREAMLIT_SMOKE.json),
[LOCAL_API_HOST_CHECK.json](LOCAL_API_HOST_CHECK.json).
Первый полный regression выявил недостающие файлы в simulation clone fixture и
missing import в новом unit test; исправлены, последующий123-test run прошёл.

Новые зависимости в существующую Ubuntu .venv-annotation не устанавливались;
основной uv.lock и прежний annotation.lock неизменны. Windows lock только разрешён,
не установлен. Makefile требует POSIX; native Windows использует PowerShell/Python.
.gitattributes закрепляетLF. SQLite переносится consistent backup, файлы в ZIP
хранятся byte-for-byte; import проверяет весь архив до записи и не перезаписывает
несовпадающий existing artifact. Windows CUDA/PyTorch не предполагаются рабочими
только по наличию wheel; они не нужны текущей annotation задаче.

## Переносимый результат

[TRANSFER_SUMMARY.json](TRANSFER_SUMMARY.json) содержит фактический размер,
SHA-256 и количество файлов artifact archive. Сам archive лежит в ignored
`artifacts/migration/stage32-artifacts.zip`; это полный coordinator package,
не пакет для независимого reviewer. Отдельно `stage32-source.zip` содержит
локальные code/doc изменения для fresh clone, если remote ещё не обновлён;
его SHA-256/размер — в соседнем stage32-source.manifest.json.
Никакого git commit/push автоматически не выполнялось.

Не включены окружения/caches/weights/ключи/.env/test. На целевой машине пользователь
сам устанавливает runtime и модель/endpoint, задаёт .env и проверяет preflight.
Actual model name/revision, structured behavior, tokens/sec, pair walltime,
прогноз252/2027 и стоимость остаются **не измерены**, пока сервер недоступен.
Стандартный compatible response не сообщает гарантированный decoder TPS;
измеряемый output-tokens/wall-second явно отличается от decoder-only rate.

## Остановка и ограничения

Инфраструктура готова, scientific stage3.2 остаётся незавершённым до настоящих
независимых judgments и audit. Один человек + LLM не дают human–human reliability.
Exact evidence проверяет цитирование, а не семантическую правильность. /models
не аттестует GGUF hash, это отдельная проверка оператора. Малые calibration/audit,
heuristic query types, pooling/source-anchor bias и exposure не устраняются CI.

Текущая итерация остановлена после подготовки переноса. Модель не скачивалась,
внешние LLM не вызывались, mass production/Graded Oracle/stage4/router/test не
выполнялись. Исходный exploratory Oracle Gap не переинтерпретирован как graded
или confirmatory результат; исследовательский HOLD остаётся.
