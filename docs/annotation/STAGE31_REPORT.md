# Этап 3.1 завершён: анализ и подготовка независимой разметки

27 декабря 2026 года, Europe/Moscow. Основание — отдельное разрешение пользователя
на этап 3.1. Исходные результаты этапа 3 приняты как exploratory. Научный gate
остаётся **HOLD**: подготовлены инструменты и задания; независимые graded judgments
ещё не получены. Graded Oracle не рассчитан. После этого этапа работа остановлена.

## Результаты анализа

Использованы только сохранённые 800 pilot cells и 1600 online timings.
Полный аналитический отчёт, pairwise matrix, типы, regret, ties и расчёт экономии:
[PILOT_EXTENDED_REPORT.md](pilot_extended/PILOT_EXTENDED_REPORT.md).
Машиночитаемые результаты — [PILOT_EXTENDED.json](pilot_extended/PILOT_EXTENDED.json),
полные 200 строк regret — [REGRET_PER_QUERY.csv](pilot_extended/REGRET_PER_QUERY.csv).

| Стратегия | Единоличные победы | Победы включая все optimal ties | Strict wins над hybrid_rerank |
| --- | ---: | ---: | ---: |
| bm25 | 9 | 135 | 24 |
| dense | 8 | 118 | 21 |
| hybrid_rrf | 2 | 130 | 23 |
| hybrid_rerank | 28 | 164 | 0 |

47 единоличных optimum и 153 ties: 39 двухсторонних, 34 трёхсторонних,
80 четырёхсторонних; в последних 10 all-zero. Strict improvement хотя бы одной
стратегии над baseline — 36 запросов. Исторический deterministic tie-choice
135/32/5/28 не является объективной частотой лучших стратегий. В новом отчёте
он не используется как такое распределение.

152 запроса имеют более дешёвую стратегию с **равной** оценкой baseline;
172 — с оценкой **не ниже** baseline. При идеальном выборе по quality и
структурному порядку стоимости можно избежать 172/200 rerank calls и 8600/10000
reranked candidate pairs, сократить query embedding calls с 200 до 65.
Это учёт компонентов при 50 rerank candidates и нулевой цене выбора,
не FLOPs/энергия и не достижимая гарантия.

Выбор самой быстрой optimal strategy по среднему двух исторических измерений
даёт offline сумму 34 895,39 ms вместо 220 296,86 ms (−84,16%). Он использует
quality/timing hindsight и оптимистично выбирает минимум шумных измерений;
**это не фактически измеренная online latency политики или роутера**.
Реальные p50/p95 фиксированных pipeline этапа 3 приведены отдельно в отчёте.
Новые online retrieval вызовы не выполнялись.

Вклад exact_technical_identifier в общий Gap — 0,033729 абсолютного nDCG@5,
или 46,21% Gap при 42/200 запросах. Это описательная разбивка по эвристическим
типам, не подтверждение научной подгрупповой гипотезы.

## Пул и задания

Проверен существующий `annotation_pool.csv`: 2027 уникальных пар / 200 запросов,
все query_id, chunk_id, query_text, chunk_text присутствуют, тексты совпадают
с замороженными canonical данными, judgments пустые. Для всех записей добавлены
непустой section_path, revision и доступные соседние excerpts до 400 символов.
Section_path сохранён upstream/import representation; полный оригинал страницы
из этих чанков восстановить нельзя. Новые заголовки не придуманы.

Пакет: `artifacts/annotation/stage31/`; исходный pool не перезаписывался.

| Выборка | Запросы | Пары | Назначение |
| --- | ---: | ---: | --- |
| calibration | 25 | 252 | Независимые первичные оценки, обсуждение/настройка правил |
| audit | 25 | 264 | Независимый human holdout после freeze правил |
| production | 150 | 1511 | Остальная разметка |

Seed=31042, по 5 запросов каждого типа в calibration и audit, без использования
scores. Выборки не пересекаются по query/source-group. Все пары выбранного
запроса включены, что позволяет позднее оценить complete human groups. Случайные
opaque query/chunk IDs, перемешанный порядок; координатор хранит mapping отдельно.
Стратегии, rank, retrieval score, source-anchor status и Pilot results отсутствуют
в reviewer файлах. Текст вопроса, target chunk и контекст сохранены дословно.
Это исследовательское blinding, а не криптографическое сокрытие личности/источника.

Disagreement review имеет пустой начальный manifest со статусом pending.
После независимых judgments команда agreement воспроизводимо выбирает все
расхождения и disputed. Изобретать реальные disagreement до появления оценок
нельзя. Контрольная выборка уже зафиксирована независимо от этих расхождений.

## Реализовано

- [Инструкция разметчика](../data/ANNOTATION_GUIDELINES.md): 0–3, evidence и rationale
  для всех оценок, неоднозначность/версии/достаточность, независимость и adjudication.
- Локальное Streamlit-приложение: вопрос/фрагмент/контекст, балл, ввод evidence,
  комментарий, disputed, сохранение, resume, счётчик, навигация, экспорт,
  несколько reviewer_id, отсутствие чтения LLM оценок.
- Durable SQLite Store: отдельные `human/`, `llm/`, `adjudicated/`, версии,
  timestamp, dataset/item hash, guidelines version, optimistic concurrency.
  Binary qrels остаются в исходном read-only расположении. Adjudication поддержан
  через Store API; отдельного adjudicator UI нет.
- LLM-assisted модуль: только loopback OpenAI-compatible endpoint, настраиваемые
  model_name/revision/temperature, JSON Schema, retry/backoff, commits по записи,
  checkpoint/resume identity, logging, проверка evidence, prompt/schema/model
  provenance. Промпт трактует документы как данные, не инструкции.
- QA: quadratic Weighted Cohen's Kappa, Accuracy, Macro F1, confusion matrix,
  agreement по query_type и subset; учёт unmatched записей, явные null для
  отсутствующей/неопределённой оценки; динамический disagreement review.
- [Протокол Graded Oracle](../oracle/GRADED_ORACLE_PROTOCOL.md): existing rankings,
  pooled graded nDCG@5, gain 2^rel−1, threshold >=2, frozen hybrid_rerank comparator,
  paired source-group bootstrap CI, binary comparison, winner transitions,
  pooling coverage и отдельные fully human-reviewed groups. Запрет полноценного
  Recall@10/MRR@10 по неполному Top-5 pool явно зафиксирован.

Запуск, exports, QA и отдельная будущая команда LLM —
[в инструкции запуска](README.md). LLM-модель не запускалась, не скачивалась и
не заменяет human review. Никаких обращений к платным внешним API не было.

## Фактические проверки

| Проверка | Результат |
| --- | --- |
| `make stage31-prepare` / эквивалентный module CLI | 2027 blinded pairs; canonical texts, run hashes, поля и контекст проверены |
| `make stage31-analysis` / эквивалентный module CLI | Полный дополнительный binary анализ без retrieval |
| `make stage31-check` | **96 tests passed**, Ruff lint/format passed (75 прежних + 21 новый) |
| Streamlit AppTest | Сохранение evidence/grade, навигация, перезапуск, reviewer isolation и экспорт проверены на отдельной synthetic fixture |
| Реальный loopback server smoke | HTTP health 200, body `ok`; сервер остановлен после проверки |
| LLM tests | Synthetic transport: invalid evidence/schema, retry, failure, checkpoint/resume, identity mismatch, блок внешних адресов/redirects; реальных LLM calls нет |
| Независимые старые проверки | 2980 selection + 800 pilot cells, bootstrap, timings и pool повторно проверены стандартной библиотекой без изменения отчёта этапа 3 |
| Неизменность | Все 4 raw, 25 prepared outputs, зарегистрированные code/config/lock/protocol hashes, original run outputs и 9 curated outputs этапа 3 совпадают |
| Повторная подготовка в pytest tmp | Два пакета дают идентичные manifests и file hashes |

Подтверждения: [STAGE31_VERIFICATION.json](STAGE31_VERIFICATION.json),
[STREAMLIT_SMOKE.json](STREAMLIT_SMOKE.json),
[PACKAGE_MANIFEST.json](PACKAGE_MANIFEST.json).
Установка optional Streamlit/JSON Schema выполнена в отдельную `.venv-annotation`
(около 100–120 MB wheel downloads; модели не нужны). Сначала sandbox запретил
внешний uv cache/DNS и bind сокета; проектный cache и разрешённые host install/
loopback smoke завершились успешно. Основная среда и зарегистрированный uv.lock
не менялись. Первая UI-проверка выявила ошибку выбора кнопки в самом тесте
(AppTest перечисляет также sidebar buttons); тест исправлен на выбор по label.
Последующий полный запуск прошёл.

## Методологические ограничения и остановка

1. Source-anchor binary labels неполны и не независимы; исходный Gap остаётся
   preliminary. Новый анализ не исправляет смещение qrels и не доказывает
   работоспособность query-only router.
2. Top-5 pool покрывает текущие ранги, но не корпус; pooled IDCG может быть
   занижен. Recall denominator неизвестен, позиции 6–10 размечены не полностью.
3. Human judgments, adjudication и реальное agreement ещё отсутствуют. Все
   значения качества новой разметки остаются «не оценено», а не нулём/единицей.
4. Exact evidence validation проверяет цитату, а не правильность grade; LLM
   drafts могут систематически ошибаться. Заявленная model revision требует
   проверки соответствия серверных весов координатором.
5. 25 audit запросов, эвристические типы, выбранный pilot и прошлое инженерное
   exposure ограничивают обобщение. Повторяющиеся чанки/парафразы/версии требуют
   семантического review. Общие фрагменты возможны с разными query_id.
6. Ослепление зависит от разделения reviewer/coordinator материалов и организации
   доступа. reviewer_id — локальная метка, не аутентификация; доступ к каталогу
   проекта может раскрыть Oracle/другие judgments.
7. Структурный учёт стоимости и hindsight timing replay не измеряют online
   policy overhead, модельные переключения, память, генерацию или энергию.
8. Confirmatory гипотеза/порог и freeze ещё не согласованы; положительный
   exploratory результат не снимает HOLD и не разрешает этап 4/test.

**Этап 3.1 завершён.** Никакого graded scoring, массовой LLM-разметки, нового
retrieval, обучения маршрутизатора или доступа к test в этой итерации не было.
