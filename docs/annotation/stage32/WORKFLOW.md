# Этап 3.2: калибровка и независимый audit

Версия инфраструктуры 3.2-v1. В этой итерации готовится рабочее место и перенос;
реальных human/LLM judgments ещё нет. Stage 3 и 3.1 сохраняются. Новые entrypoints
в `adaptive_rag.annotation32` используют прежние Store, evidence validator,
PROMPT/SCHEMA и базовые agreement functions. Старое приложение/CLI доступны,
но для этапа 3.2 используйте команды ниже: они добавляют audit gate и прогресс.

## Ручная калибровка на Ubuntu

Рабочий каталог — корень репозитория. Существующая `.venv-annotation` готова;
переустанавливать её не нужно. Точная команда:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Откройте `http://127.0.0.1:8501`. Выборка по умолчанию — `calibration`:
252 неизменные пары / 25 запросов. Audit в меню отсутствует до freeze, production
не поддерживается. Введите собственный постоянный reviewer_id, например
`reviewer_A`. Интерфейс русскоязычный; вопросы и документы не переводятся.

Читайте [исходную инструкцию](../../data/ANNOTATION_GUIDELINES.md), версия 3.1-v1.
Для каждого балла 0–3 обязательны evidence (точная цитата target chunk) и rationale.
Соседний контекст не заменяет answer evidence. Спорные случаи отмечайте отдельно.
Нажимайте «Сохранить и перейти к следующей». По умолчанию показаны только
неразмеченные записи; сохранённая пара исчезает из списка. Это предотвращает
случайную повторную разметку. Для намеренной правки снимите фильтр, выберите запись
и включите «Я намеренно исправляю свою сохранённую оценку» — история сохранится.
Кнопки назад/вперёд и список item_id позволяют переходить между видимыми парами;
несохранённая форма при переходе теряется.

В sidebar показаны обработанные пары и полностью завершённые запросы. Таблица
«Прогресс по запросам» показывает, сколько пар каждого запроса уже сохранено.
Запрос завершён только после всех его пар. Итоговый счётчик должен быть 252/252
и 25/25; пустая оценка не равна 0.

Для перерыва сохраните последнюю форму, закройте вкладку и остановите сервер
Ctrl+C. После того же запуска, с тем же reviewer_id, тем же package и WORK
прогресс восстановится из SQLite. Файл задания хешируется: не изменяйте тексты,
порядок, кодировку/переводы строк или ID. Не копируйте окружение на Windows.
Текущая база: `artifacts/annotation/stage32/judgments/human/judgments.sqlite3`.
В ней нет LLM drafts. Автоматические и чужие judgments UI не загружает.
reviewer_id — локальная метка, не система аутентификации. Выдавайте человеку
только blind задания и инструкцию; coordinator mapping/Oracle/preflight reports
и LLM exports не должны быть доступны до фиксации независимой оценки.

«Экспорт моих оценок JSONL» выгружает последние версии. Сохраните файл вне Git,
например `artifacts/annotation/stage32/exports/human-calibration-A.jsonl`.
Альтернативный экспорт после закрытия приложения:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32 export-human --reviewer reviewer_A --output artifacts/annotation/stage32/exports/human-calibration-A.jsonl
```

Путь должен быть новым; последующие версии называйте A-v2 и т.д. Не смешивайте
разных reviewer в одном export. Для Windows см. [SETUP_WINDOWS](../../SETUP_WINDOWS.md).

## Локальная LLM и независимость

[LM Studio и API](LM_STUDIO.md). Предпочтительный предварительный кандидат —
Qwen3-8B GGUF Q4_K_M на Windows/RTX5070. Он не скачан, не выбран окончательно и
его качество не подтверждено. Реализация не зависит от провайдера/модели.

LLM получает только поля blind task: вопрос, target text, section/revision,
соседний контекст и opaque IDs. Никаких retrieval strategy/rank/score,
source-anchor, Pilot Oracle или human judgments. Проверяется точный allowlist
полей; результат человека не передаётся модели. Человек сначала сохраняет свою
независимую оценку и не видит preflight examples/LLM drafts. Для калибровки можно
выполнить human и LLM независимо параллельно; обсуждение — только после фиксации.
Один человек + LLM дают human–LLM agreement, а не межэкспертное согласие. Исходная
инструкция также предусматривает двух людей; второй reviewer нужен для отдельной
оценки human–human reliability, если эта оценка потребуется исследованию.

Порядок:

1. Запустить только `/models`, выбрать точный id, закрепить GGUF SHA-256/revision.
2. Выполнить preflight на 5–10 calibration примерах. Проверить JSON/evidence/UTF-8,
   время, usage и прогноз; human этих ответов до независимой оценки не видит.
3. Запустить сначала ограниченную calibration партию (например 5), проверить
   сохранение/resume, затем полный предел **252**. `limit` считает новые записи,
   сохранённые пропускаются. Production запрещён в этом entrypoint.
4. Экспортировать 252 human judgments и собрать LLM export.
5. Сравнить независимые версии, изучить disagreement evidence, изменить методику
   при необходимости **только по calibration**, сохранять отдельные версии runs.
   После изменения model/prompt/guidelines/parameters нужен новый preflight и
   новый WORK для LLM; смешивание старой и новой идентичности при resume запрещено.
6. Зафиксировать candidate и критерии до открытия audit.

Версионируются исходные guidelines hash/version, PROMPT_VERSION/hash, SCHEMA hash,
model id и operator-pinned revision, generation parameters, эффективный output
mode, preflight hash и item/task hashes. Промпт 3.1 не изменён. Если его понадобится
улучшать, создайте отдельную версию, не переписывая результат прежней калибровки.

## Реальное сравнение и анализ ошибок

Ubuntu:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32 compare --human artifacts/annotation/stage32/exports/human-calibration-A.jsonl --llm artifacts/annotation/stage32/llm_calibration/llm-draft.jsonl --output artifacts/annotation/stage32/qa/calibration-v1
```

Windows после setup использует ту же строку аргументов с
`.\.venv-annotation\Scripts\python.exe` и `$env:PYTHONPATH='src'`.
Выходы: `agreement.json`, `REPORT.md`, `error_candidates.json`.

В отчёте: quadratic weighted kappa; accuracy; macro F1 по всем 4 labels с
zero_division=0; confusion matrix (строки human, столбцы LLM); query_type;
precision/recall/F1 и support каждого relevance grade; signed over/undergrading;
разности точно 2 и 3 балла и суммарно >=2; binary agreement/confusion при rel>=2.
Пары вне subset, иной источник, дубликаты и несоответствие item/evidence отвергаются.
Непарные записи перечислены, не получают фиктивных оценок.

95% CI: 2000 paired percentile bootstrap resamples, seed42, единица query_id.
Все пары выбранного запроса переносятся вместе с кратностью; метрика считается
по перенесённым парам, а не как невзвешенное среднее запросов разных размеров.
При <2 query groups CI отсутствует. Undefined kappa в части replicates
исключается с явным valid_replicates; это ограничивает интерпретацию интервала.
Набор мал: не путайте узкий CI с доказательством независимости/верности human.

Систематические ошибки проверяйте по candidate таблице: false-positive rel>=2,
false-negative, overgrade/undergrade 3/0, различия по типам и grade support.
Затем вручную сопоставьте rationale/evidence и классифицируйте semantic причины
(недостаточность ответа, тематическое совпадение, версия, boundary/context и т.п.).
По одним числам нельзя автоматически установить такую причину. Пустая human
разметка даёт status awaiting и null quality, CLI exit2; это не нулевое согласие.

## Замораживание и независимый audit

`configs/annotation32/acceptance.proposed.json` — операционное предложение,
не утверждённый универсальный стандарт: QWK>=.70, lower CI>=.60,
binary accuracy>=.90, severe difference>=2 <=.05, 100% paired coverage/evidence.
Примите или измените критерии на calibration **до** audit; не подбирайте их
после просмотра audit. Изменение критериев требует новой явной фиксации.

Freeze доступен только при полном реальном human/LLM calibration, совпадении
provenance модели/инструкции/промпта с кандидатом и успешном preflight:

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32 freeze --human artifacts/annotation/stage32/exports/human-calibration-A.jsonl --llm artifacts/annotation/stage32/llm_calibration/llm-draft.jsonl --preflight artifacts/annotation/stage32/preflight-001.json --accept-proposed-criteria
```

В этой итерации freeze не создавался. Команда не имеет права принимать пустые
или synthetic judgments за завершённую калибровку. Фиксируются hashes кода,
guidelines, model/generation config, criteria, exports, preflight и membership.
Запись freeze не перезаписывается. Только после этого UI открывает audit.
LLM annotate/compare с `--subset audit` также проверяют freeze; новая модель,
код или preflight блокируют использование старого audit freeze.

Audit — неизменные 264 пары / 25 других запросов. Не смотреть на его ответы
для настройки промпта. Сравнение на audit получает отдельное решение:
INCOMPLETE / INDETERMINATE / FAIL_REGISTER_NEW_INDEPENDENT_AUDIT /
PASS_REQUIRES_EVIDENCE_REVIEW. Даже PASS не превращает LLM drafts в verified qrels.
Если audit требует улучшения методики — сохранить неудачу, версию/причину и
согласовать **новую независимую проверку**. Старый audit после изменения методики
становится development exposure; повторная оптимизация по нему запрещена.

Binary qrels, human, LLM и adjudication остаются раздельными. Adjudication —
прежний Store(kind='adjudicated') с lineage, не перезапись primary judgments.
Никакого Graded Oracle, production, stage4/router или test на текущем этапе.
