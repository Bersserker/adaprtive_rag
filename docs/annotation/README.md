# Этап 3.1: запуск и работа с разметкой

Это локальное приложение Streamlit, инструменты QA и модуль LLM drafts. Обычный
запуск не обращается к LLM, не выполняет retrieval, не обучает router и не
открывает test. Исходный Pilot Oracle остаётся неизменным. Полный результат —
[STAGE31_REPORT.md](STAGE31_REPORT.md), дополнительная аналитика —
[pilot_extended/PILOT_EXTENDED_REPORT.md](pilot_extended/PILOT_EXTENDED_REPORT.md).

## Установка и запуск

Из корня репозитория (Python 3.12, uv):

```bash
make annotation-setup     # отдельная .venv-annotation, около 100–120 MB wheels
make annotation-app       # http://127.0.0.1:8501, только loopback
```

Точная установленная среда закреплена в `requirements/annotation.lock.txt`;
основные зависимости — `requirements/annotation.txt`. Исходные pyproject.toml и
зарегистрированный `uv.lock` не менялись. Не используйте основной `uv sync`
для optional annotation среды. В среде разметки нет моделей retrieval и torch.
Для воспроизведения тестов достаточно её лёгких пакетов.

Набор уже подготовлен в `artifacts/annotation/stage31/`. Если переносите проект
на другую машину, сначала восстановите **исходные** dev_v1 и сохранённый run по
их hashes. Не запускайте заново stage3 ради разметки. Новая подготовка/анализ
записывают только в свежий путь:

```bash
make stage31-prepare STAGE31_PACKAGE=artifacts/annotation/stage31_copy
make stage31-analysis STAGE31_ANALYSIS=artifacts/reports/stage31_copy
make stage31-check  # Ruff, все тесты, read-only проверка исходных артефактов
```

## Независимый reviewer

Выдавайте человеку только `reviewer/` и
[ANNOTATION_GUIDELINES.md](../data/ANNOTATION_GUIDELINES.md).
Не передавайте `coordinator/`, отчёты Oracle, provenance, source qrels, LLM db
или чужие judgments. Псевдонимы не обеспечивают защиту от намеренной деанонимизации:
это ослепление для организации исследования, не privacy-анонимизация текстов.
Локальные reviewer_id не являются системой аутентификации. При нескольких людях
лучше отдельные копии рабочего каталога/процессы и последующий сбор exports.

Калибровка (252 пары, 25 запросов; 5 каждого типа), отдельно для reviewer A/B:

```bash
ANNOTATION_ITEMS=artifacts/annotation/stage31/reviewer/calibration.jsonl \
ANNOTATION_JUDGMENTS=artifacts/annotation/stage31/judgments \
make annotation-app
```

Независимый аудит: замените `calibration.jsonl` на `audit.jsonl` (264 пары,
25 других запросов). Production — `production.jsonl` (1511 пар, 150 запросов).
Для полного пакета используется `items.jsonl` (2027 пар, 200 запросов).
Seed=31042, стратификация по прежним эвристическим query_type, выбор только по
ID/типу без Pilot scores. Подвыборки не пересекаются по query/source-group;
один и тот же чанк может встретиться с разными вопросами. Точное членство и hashes
в manifest и `coordinator/mapping.jsonl`. Порядок записей перемешан; исходные ID
доступны только координатору. Заголовки/section_path — из замороженного корпуса,
соседние excerpts до 400 символов; документация реконструирована из upstream
чанков, это не полный оригинал страницы.

Введите reviewer_id. Балл 0–3, точная evidence-цитата и обоснование обязательны;
disputed сохраняется отдельно. Нажмите «Сохранить» перед навигацией. Приложение
считает записи и восстанавливает первую неоценённую после перезапуска, позволяет
вернуться к любому номеру и исправить собственную оценку. SQLite сохраняет
историю и предотвращает перезапись устаревшей сессией. Несохранённые поля при
переходе теряются. Хэш файла задания разделяет прогресс разных подвыборок:
продолжайте с тем же файлом; для общей сводки объединяйте exports по item_id,
проверяя отсутствие дубликатов, а не переименовывайте файл после начала работы.

«Экспорт JSONL» возвращает последнюю версию каждой вашей оценки. Альтернатива CLI:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation export \
  --items artifacts/annotation/stage31/reviewer/audit.jsonl \
  --judgments artifacts/annotation/stage31/judgments \
  --kind human --reviewer reviewer_A \
  --output artifacts/annotation/exports/audit-A.jsonl
```

Добавьте `PYTHONPATH=src` перед python, если пакет не установлен editable и команда
запускается напрямую (Make уже выставляет PYTHONPATH). Это относится ко всем
прямым python-командам ниже. Путь экспорта должен быть новым.

## LLM-assisted drafts — подготовлено, не запущено

Нужен уже установленный локальный сервер, понимающий `/v1/chat/completions` и
`response_format=json_schema`. Пример конфига:
`configs/annotation/local_llm.example.json`. Скопируйте его в локальный ignored
путь, укажите endpoint вида `http://127.0.0.1:8000/v1`, model_name и неизменяемую
ревизию/хэш весов; настройте temperature, attempts, timeout_seconds, max_tokens.
Модуль не запускает сервер и не скачивает модель. Сервер обязан соответствовать
заявленным весам: заявленная revision хранится, но по HTTP не верифицируется.
Несовместимость JSON Schema вызывает явную ошибку, а не тихое ослабление режима.
API с именем localhost, внешние адреса, HTTPS и redirects запрещены; proxy env
не используется. Платные внешние API не поддерживаются.

Будущая команда **только после решения запустить drafts**, не часть выполненной
разметки этапа 3.1:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation llm \
  --items artifacts/annotation/stage31/reviewer/calibration.jsonl \
  --judgments artifacts/annotation/stage31/judgments \
  --config artifacts/annotation/local_llm.json --limit 5
```

`--limit` — максимум новых попыток записей за вызов, по умолчанию 5. Повторный
вызов пропускает сохранённые записи; неуспешные пытается снова. Проверяются JSON
schema, integer grade 0–3, nonempty rationale и точное evidence-вхождение в chunk.
Некорректный/truncated ответ повторяется до attempts с ограниченным backoff;
при исчерпании ошибок CLI возвращает nonzero. Успешные записи коммитятся по одной.
Checkpoint `llm/run.json` фиксирует хэш задания, config, prompt и schema; изменение
идентичности при resume запрещено. Лог содержит item_id/status/error type без
текстов вопросов/ответов. Экспорт: `--kind llm --reviewer llm-draft` с тем же файлом
items. Наличие exact evidence проверяет цитирование, а не семантическую верность.

## QA и disagreement review

После независимого экспорта двух reviewer, координатор выполняет:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation agreement \
  --left artifacts/annotation/exports/audit-A.jsonl \
  --right artifacts/annotation/exports/audit-B.jsonl \
  --mapping artifacts/annotation/stage31/coordinator/mapping.jsonl \
  --output artifacts/annotation/qa/audit-v1.json
```

Выходы: quadratic Weighted Cohen's Kappa, Accuracy, Macro F1, Confusion Matrix
(строки left, столбцы right; фиксированные labels 0,1,2,3), разбивка по query_type
и subset. Macro F1 включает все 4 класса, отсутствующему классу присваивает 0.
Kappa при нулевом ожидаемом расхождении — null; пустая общая выборка — null,
не искусственный 0/1. Публикуются left-only/right-only; непарные не оцениваются.
Нельзя объединять двух reviewer в один вход или дублировать item_id.

`audit-v1.disagreements.jsonl` — воспроизводимая целевая выборка всех расхождений
или disputed, отсортированная по item_id, со ссылками на исходные revision.
На этапе подготовки judgments отсутствуют, поэтому исходный disagreement manifest
пуст со статусом pending, а не выдуманной разметкой. До появления независимых
оценок посчитать реальное agreement или назначить disagreement невозможно.
Результат calibration служит настройке правил; независимый audit оценивается
после freeze правил/промпта. Не подбирайте модель по audit agreement. LLM-human
сравнение тем же CLI допустимо с отдельной маркировкой и не равно human-human.

Adjudication хранить в отдельном Store(kind="adjudicated") с evidence/rationale,
именем adjudicator и `source_judgments` (reviewer_id, revision, item_sha256 обеих
исходных оценок). Это программный интерфейс, отдельный adjudication UI в этой
версии не предусмотрен. Не перезаписывать первичные human/llm db. Проверенная
разметка ещё не создана; нет автоматического экспорта drafts в scientific qrels.

Подготовленный следующий протокол —
[GRADED_ORACLE_PROTOCOL.md](../oracle/GRADED_ORACLE_PROTOCOL.md).
Он сохраняет hybrid_rerank baseline, различает pooled/verified анализ и ограничивает
Recall@10/MRR@10. Фактический graded пересчёт в этапе 3.1 не запускается.

Интерфейсные тесты используют официальный
[Streamlit AppTest](https://docs.streamlit.io/develop/api-reference/app-testing),
включая сохранение, навигацию, перезапуск и смену reviewer. LLM transport проверяется
на синтетических ответах без сервера и без научных judgments.
