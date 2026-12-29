# Три независимых судьи и предварительный consensus

Текущая авторизация: smoke Qwen2.5 на 10 парах из Extended Gemma, такой же независимый
smoke арбитра, offline consensus/метрики/прогноз, тесты. Полная Calibration,
Audit/Production/Test, Graded Oracle, router/stage4 не разрешены.
Пользователь уточнил JudgeC как Qwen3.8-27B, заменив первоначальное Qwen3-8B.
Qwen3-8B отсутствовала в `/models`; подмены без уточнения пользователя не было.

A:`google/gemma-4-e4b`, B:`qwen2.5-7b-instruct`, C:`qwen/qwen3.8-27b`.
В `judges_consensus.yaml` внутренний ключ `qwen3` обозначает роль C; точный
model_id всегда указывается отдельно, это **не запуск Qwen3-8B**.
Старые configs/results не изменяются; исходный вариант нового config сохраняется
в baseline и snapshot запуска B перед уточнением арбитра.

Все модели работают последовательно на прежнем LM Studio LAN endpoint из.env.
Новых downloads/dependencies нет. Параметры неизменны:annotation_v2, temp0,
max_tokens512, concurrency1, timeout120, max_retries3, Schema/exact evidence/retry feedback.
Арбитр получает только 9 исходных blinded полей задания и ту же инструкцию.
Ни query_type, ни judgments/evidence/rationale других моделей не попадают в payload.
Thinking отключается оператором в поддерживаемых настройках LM Studio; ранее
он был отключен у Qwen3.8-27B. Клиент не добавляет неподдерживаемые параметры,
не изменяет prompt и не читает JSON из reasoning_content. Метаданные каналов,
finish_reason и reported reasoning_tokens сохраняются без вывода текста reasoning.
ВерсияGGUF/quantization/runtime/hardware utilization неизвестны, если не подтверждены.

## Воспроизводимый набор

`prepare()` читает только membership/types из сохраненного **plan** Extended Gemma
и исходные blinded calibration tasks. Для каждого типа берется random.sample
по двум отсортированным ID, один random.Random(42). Предсказания не участвуют.
`selection.json` фиксирует membership/types/input/source hashes; последующие
запуски требуют его совпадения. Только после выбора для offline сравнения читаются
сохраненные Gemma records **на этих 10 парах**. Никаких новых Gemma POST.

## Команды

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.consensus_smoke prepare
make judge-check JUDGE=qwen25 JUDGES_CONFIG=configs/annotation32/judges_consensus.yaml
make judge-check JUDGE=qwen3 JUDGES_CONFIG=configs/annotation32/judges_consensus.yaml
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.consensus_smoke run --judge qwen25
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.consensus_smoke run --judge qwen3
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.consensus_report
```

Это интерфейс разрешенных запусков, **не разрешение повторять уже завершенный
smoke**. Для незавершенного run добавить `--resume <тот-же-каталог>`.
Accepted/terminal-rejected records не генерируются повторно, input/config/code
identity проверяется. Resume из записанных source/config snapshots требует
точного восстановления этих версий: смена арбитра меняет общий config hash.
При аварии во время незавершенной пары возможен повтор запроса без durable record;
полная история завершенных пар и response metadata сохраняется. Между моделями
используется lock. Не запускать одновременно другие старые llm/judge команды.

## Consensus по согласованным правилам (версия consensus-user-rules-v2)

Модуль `adaptive_rag.annotation32.consensus`:

- Равные валидные A/B без disputed → provisional_consensus.
- Разные валидные A/B → pending_arbiter; callback `arbitrate` получает только
  исходную пару. В smoke C оценивает все 10 пар независимо, но policy использует
  его голос только при расхождении первичных моделей.
- Два совпавших валидных недиспутированных голоса → provisional majority vote.
- Три различные оценки → requires_human_review.
- Разница A/B в 3 балла → дополнительный priority_audit, даже при majority.
- Невалидный primary judgment → requires_human_review, голос не учитывается.
  Невалидный запрошенный арбитр → requires_human_review.
- Majority двух валидных голосов остается provisional даже при disputed;
  флаги не удаляются, `review_recommended=true` хранится отдельно от обязательного
  `requires_human_review`. Непримененный C на согласованной A/B паре не меняет
  primary-consensus автоматически. Обязательная и рекомендованная проверка
  считаются раздельно, чтобы не подменить согласованные правила majority.

Никакого среднего/округления, приоритета тяжелой модели, заполнения пропусков
нулем или записи в human/adjudicated Store. Закрытые decision JSON содержат
все исходные judgments/evidence/rationale, source hashes, начальное и финальное
решение. При изменении исходных данных нужен новый version/path, существующая
decision-запись не перезаписывается. Все labels только provisional, не экспертные.

Сохраняются отдельные manifests random agreement audit (до 5 случаев в smoke,
seed42, без повторов) и priority audit. Это calibration-based выборки, исходный
Audit264 не открывается. Blinded задания человеку передаются отдельно от
model sources/decisions. Согласованные случаи нельзя освобождать от случайной
проверки: Qwen2.5 и Qwen3.8 могут иметь коррелированные ошибки.

## Метрики и прогноз

A/B agreement и Kappa считаются на сопоставленных технически валидных парах;
disputed не равно технической невалидности, дополнительно влияет на решение.
Major disagreement означает diff>=2 **либо** переход порога>=2. Binary crossing
сохраняется отдельной метрикой. Частоты имеют явные count/denominator.
Арбитр в smoke запускается 10 раз; частота его подключения по **будущей policy**
считается отдельно как частота A/B disagreement. FavorsA/B/no-majority имеют
знаменатель valid-C cases среди primary-disagreements. PendingC не называется
no-majority или technical failure. Query_type breakdown и paired query-cluster
bootstrap2000/seed42 сохраняются; при малом числе групп/undefined статистике null.
Accuracy/F1 относительно человека не вычисляются.

Прогноз времени: `N*(tA+tB+d*tC)` при d=10/20/30/40/50%, N=252/264/1511/2027.
`t` — средняя измеренная pair latency с retries/backoff. Загрузка/переключение
моделей, диск, ручная проверка не включены. Это не online retrieval latency.
Для Gemma на совпавших 10 парах известна сумма измеренных pair latency, но нет
отдельной wall-сессии только на этих 10: она обозначена unavailable.

Ручная проверка: `min(N, N*h0+N*d*q)` при допущении непересечения mandatory-primary-review
и scenario-arbiter cohorts;h0 — invalid primary либо равные primary grades с disputed; q — conditional unresolved
arbiter fraction. Если q не оценима, выводятся только границы сценария
`N*h0 … min(N, N*(h0+d))`, а не выдуманный ноль. Случайный аудит согласия требует
дополнительных human pairs. По 10 стратифицированным парам прогноз грубый,
наблюдаемые 0 ошибок не означают 0 ошибок в популяции; Wilson-интервалы описательные,
не учитывают кластеризацию и отбор. Корпусные quality conclusions не допускаются.

Дополнительный unanimous_random_audit отбирает только полное недиспутированное
согласие всех трех моделей. Если таких случаев нет, membership пустой: это
фиксируется, а не заменяется другими парами. В smoke может выполняться census
всех немногих подходящих случаев. В обеих выборках исходный Audit264 не используется.

Make aliases: `make consensus-prepare`, `make consensus-smoke CONSENSUS_JUDGE=qwen25`,
`make consensus-smoke CONSENSUS_JUDGE=qwen3`, `make consensus-report`. Завершенные
генеративные команды повторно не запускать без нового решения.
