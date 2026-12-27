# Перенос Ubuntu → Windows → Ubuntu без повторного эксперимента

Рабочий каталог на любой ОС — корень репозитория. Сначала остановите Streamlit
и annotation jobs, экспортируйте завершённые human judgments. Среды не копировать.
Не запускать этап3 заново ради отсутствующего артефакта: переносить сохранённый run.

## Что идёт через Git

Текущая версия исходников `src/`, `tests/`, `scripts/`, `configs/`, `requirements/`,
`docs/`, `oracl/`, root AGENTS/README/Makefile/.gitignore/.gitattributes/.env.example,
и `.agents/skills/README.md`. `docs/oracle/` содержит PILOT_MATRIX.csv,
ORACLE_PER_QUERY.csv, планы/отчёты/summary/curation hashes. Новые инструкции
не зависят от истории чата или персональных Skills.

Ни commit, ни push автоматически не выполнялись. Поэтому простой clone remote
не гарантирует наличие локальных этапов3.1/3.2. Варианты:

1. Самостоятельно проверить изменения, сделать commit/push и клонировать нужный
   commit на Windows; Git push остаётся действием пользователя.
2. Взять подготовленный `stage32-source.zip` и его manifest. Это overlay локальных
   разрешённых рабочих source files, включая зарегистрированную базу, docs/oracl,
   synthetic fixtures, uv.lock/pyproject и ранее не закоммиченные3.1/3.2.
   Поэтому состояние remote не используется вместо зафиксированного кода.
   Применять **только к свежему клону**, после проверки архива SHA-256 по sidecar.

```powershell
$meta=Get-Content 'D:\transfer\stage32-source.manifest.json' -Raw | ConvertFrom-Json
if ((Get-FileHash 'D:\transfer\stage32-source.zip' -Algorithm SHA256).Hash.ToLower() -ne $meta.archive_sha256) { throw 'Source archive hash mismatch' }
Expand-Archive 'D:\transfer\stage32-source.zip' -DestinationPath . -Force
```

Overlay не коммитит/не публикует код. Затем создайте Windows environment и
импортируйте отдельный data/artifact bundle. Основной `uv.lock`, stage3 method
files и результаты не изменяются. `.gitattributes` закрепляет LF, не запускайте
`git add --renormalize` для старых результатов. Передайте sidecar/hash доверенным
каналом: SHA-256 проверяет целостность, а не авторство архива.

## Что отсутствует в Git и обязательно переносится отдельно

Готовый `artifacts/migration/stage32-artifacts.zip` содержит:

- `data/raw/k8s_docs/{LICENSE,corpus.jsonl,qa_train.jsonl,qa_eval.jsonl}`;
  pinned revision `f8194207544316e1db44ce1f0e81e5cf34a8055b`, только development;
- весь `data/processed/dev_v1/`: 25 manifest-verified outputs, preparation manifest,
  documents/chunks/queries/binary qrels/lineage, split membership и pilot;
- весь исходный run `artifacts/runs/stage3/stage3-1798322390567674881-a0862018/`:
  run/registered-plan manifests, selection/pilot rankings и матрицы, timings,
  bootstrap replicates, summary, fixed selection, annotation_pool.csv/provenance;
- `artifacts/annotation/stage31/`: все blind задания/ID, calibration/audit/production,
  coordinator mapping, исходный manifest и pending disagreement file;
- `artifacts/annotation/stage32/`: subset manifests, snapshot прежних32 файлов3.1,
  будущие human/LLM/adjudicated SQLite snapshots/exports/freeze/reports при наличии.

Это полный coordinator package. Не выдавайте его независимому reviewer целиком:
он содержит Oracle/metadata; reviewer получает только blind task и guidelines.
Audit физически переносится, но его annotation остаётся закрытым до freeze.
Проверка хеша audit-файла не является просмотром для настройки методики.

Отдельно на машине пользователя настраиваются LM Studio/model или иной endpoint,
реальный `.env` и при необходимости ключ. Ключ через чат не передавать.

В archive **нет** `.venv*`, uv/pip/HuggingFace cache, downloaded weights,
`.env`, ключей, test split, temporary/WAL/log files. SQLite переносится через
consistent backup API, human/LLM пути сохраняются раздельными. Даже при snapshot
рекомендуется остановить приложения и не работать одновременно на двух машинах.
При обратном переносе расходящиеся базы не сливаются автоматически.

## Экспорт на Ubuntu

```bash
.venv-annotation/bin/python scripts/export_artifacts.py --output artifacts/migration/stage32-artifacts.zip
# Для следующего переноса выбирайте новый путь, например stage32-artifacts-v2.zip.
.venv-annotation/bin/python scripts/export_source.py --output artifacts/migration/stage32-source.zip
```

Все entries в BUNDLE_MANIFEST.json — относительные POSIX paths, каждый с SHA-256
и bytes. Sidecar `.manifest.json` содержит размер и hash zip. Если файл уже есть,
export отказывается перезаписывать его. В этой итерации размер/число файлов
записаны в `docs/annotation/stage32/TRANSFER_SUMMARY.json`.

## Импорт/проверка на Windows

Скопируйте zip+manifest в каталог переноса, не помещайте их в Git.
После клона/source overlay выполните scripts/setup_windows.ps1, затем:

```powershell
$meta=Get-Content 'D:\transfer\stage32-artifacts.manifest.json' -Raw | ConvertFrom-Json
.\.venv-annotation\Scripts\python.exe scripts/import_artifacts.py --archive 'D:\transfer\stage32-artifacts.zip' --sha256 $meta.archive_sha256 --verify-only
.\.venv-annotation\Scripts\python.exe scripts/import_artifacts.py --archive 'D:\transfer\stage32-artifacts.zip' --sha256 $meta.archive_sha256
.\scripts\verify_environment.ps1
```

Первый verify-only проверяет архив и matching clone даже до создания артефактов.
Import проверяет **весь** архив и conflicts до записи; существующий несовпадающий
файл вызывает ошибку без его перезаписи. Совпадающие файлы переиспользуются.
Проверяются registered stage3 plan/code/config hashes, source data revision и
stage31 package. Не менять IDs, не преобразовывать кодировку/line endings.
SQLite формат переносим, source payload сохраняется UTF-8. Historical Linux
hardware/timestamps в старых manifests сохраняются как provenance.

## Возврат на Ubuntu

На Windows после завершения приложения:

```powershell
.\.venv-annotation\Scripts\python.exe scripts/export_artifacts.py --output artifacts/migration/stage32-return-v1.zip
```

Перенесите zip+manifest и соответствующую версию Git/code. На Ubuntu, используя
существующую `.venv-annotation`:

```bash
.venv-annotation/bin/python scripts/import_artifacts.py --archive /path/to/stage32-return-v1.zip --sha256 HASH_FROM_SIDECAR --verify-only
.venv-annotation/bin/python scripts/import_artifacts.py --archive /path/to/stage32-return-v1.zip --sha256 HASH_FROM_SIDECAR
```

Если локальные immutable files совпадают, но локальная human база старая и
отличается от возвращаемой, importer правильно откажется. Сохраните локальный
snapshot и импортируйте в **новый matching clone**, не удаляя оригинальную базу.
Не копируйте llm SQLite в human directory. Для сбора нескольких reviewer
сравнивайте latest exports с reviewer_id/item_sha/dataset_sha и не заменяйте
одну оценку другой автоматически. Checkpoint paths относительны и остаются теми
же при переносе всего clone. Изменение generation identity блокирует resume.

## Аудит переносимости

- Новый код использует pathlib; абсолютный Linux root не зашит. Исторические
  отчёты могут содержать старые host paths, которые не являются runtime input.
- PowerShell scripts заменяют Make; PYTHONPATH/PYTHONUTF8 выставляются явно.
- Core uv.lock неизменен; annotation Windows lock разрешён отдельно, включая
  дополнительную colorama. Реальная Windows installation ещё требует запуска.
- PyTorch/CUDA не нужны для текущей3.2. Наличие Windows wheel не доказывает GPU
  совместимость; scripts/verify_environment.ps1 -CheckTorch лишь проверяет уже
  установленный runtime. Не скачивайте weights/runtime снова для разметки.
- Раздельные judgment directories, byte-preserving ZIP, SQLite backup и конфликт
  вместо overwrite проверяются автоматическими roundtrip/security tests.
- Личные Skills не требуются: `.agents/skills/README.md` указывает на tracked
  методологию. Никаких скрытых инструкций из домашнего каталога в перенос не входит.
