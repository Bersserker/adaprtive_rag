# Аудит источников итогового синтеза

## Границы и доступ

Выполнено только чтение сохранённых development outcomes, отчётов и протоколов; новые документы и рисунки созданы в этой папке. Обучение, retrieval, LLM/LM Studio, скачивания, новые judgments, Test/Audit/Calibration evaluation, Production и git push не выполнялись. Исторический sensitivity результат Calibration25 приведён по завершённому отчёту; raw judgments, human Store и новый scoring не использовались. Existing aggregate metadata не являются новой оценкой Calibration.

Четыре запрошенных `adaptive-rag-*` SKILL.md не найдены в локальных каталогах навыков. Применён явно предусмотренный fallback из `oracl/AGENTS.md` и `PROTOCOL.yaml`. Документы сохранены в репозитории в запрошенном формате Markdown; существующая рукопись не редактировалась.

## Источники и приоритет доказательств

1. Frozen protocols и registration задают действия, cohorts, статистику и gate.
2. Сохранённые quality_matrix.csv, allocations.npz и raw_timing_resources.csv подтверждают исходные числа.
3. Summary/CSV/NPZ bootstrap задают исходные ДИ, counts и статусы оптимизации.
4. Verification/completion/source/output seals подтверждают завершение, но не заменяют numerical checks.
5. Краткие отчёты и исторические logs интерпретируются с учётом времени их создания и последующих amendments.

Изучены repository guidance, RESEARCH_PLAN, DATA_CARD и PROGRESS; Stage3 protocol/report/summary; исторический Stage3.3 report; Stage4.1 metrics/router comparisons; Stage4.2 failure diagnostics; Stage4.2B FreshStack metrics/manifests; Stage4.3.1–4.3.3 отчёты, таблицы и statistics; Stage4.4A quality, latency и components; Stage4.4B gate/registration; Stage4.6 protocols, amendment, compatibility, hardware, tables, allocations, raw timings и completion/verification seals. Библиографический контекст взят из существующей библиографии; внешние источники повторно не проверялись, новые цитаты не добавлялись.

Точный перечень численных источников с SHA находится в `data/source_artifacts_sha256.json`. Карта отдельных claims находится в `SCIENTIFIC_CLAIMS_TRACEABILITY.csv`. Это карта использованных доказательств, а не обещание проверки каждого поля всех исторических файлов.

## Различия и уточнения

Существенных несовпадений заданных округлённых чисел с сохранёнными первичными таблицами Stage4.6 не выявлено. Независимая сверка allocations сначала выявила отличие лексикографической сортировки FreshStack IDs от сохранённого порядка NPZ. Проверяющий код исправлен на явное сопоставление query_ids; после выравнивания все allocated qualities и costs совпали. Исторические результаты не исправлялись.

All-zero Train225/262/236 относятся соответственно к четырёхстратегийному, binary и depth pools. Это разные определения, а не противоречивые подсчёты. Old strict298 latency относится к Stage4.4A, all300 own-compatible — к Stage4.6B. Historical Top50 Dataset A отсутствует: replay не объявляется полным тождеством историческим candidates.

Начало COMPATIBILITY_DIAGNOSTIC описывает первую остановку; поздняя amendment — отдельно разрешённое продолжение. CUDA build13.2 и UMD13.5 — разные поля. Train3061 quality и Train300 latency не являются одной cohort; новый matched join сохранён отдельно.

Mean-cost Oracle99% допускает 420 harmful queries и не является per-query safety. Lower bound retention Fixed20=0,9899996223 не доказывает NI99%, несмотря на округление до 99,00%. На FreshStack Fixed0 сильнее Full50: zero-pair mean-quality Oracle относительно Full50 не доказывает необходимость адаптации.

## Сохранность и область хеширования

До записи создан preflight manifest **27019 существующих regular files**: рабочие docs/source/configs/thesis/research/oracl/scripts/locks и Stage4 artifacts. Исключены новая папка, symlinks и pycache; raw reserved judgments и .env не читались. Проверка неизменности охватывает этот явно указанный scope, а не всю файловую систему. Исходный git status содержал modified `docs/thesis/RESULTS_FULL.md`; этот файл не откатывался и не редактировался.

Stage4.6 completion seal проверен по всем записанным source/report/output SHA. Исходные 348 tests и 21916 protected files — исторические показатели завершённого опыта, а не новый запуск тестов. Для текущего документа выполнены собственные arithmetic/cohort/CI/link/figure/hash checks; их фактические результаты записаны в REPORT_VERIFICATION.json. Исходные протоколы и научные результаты не перезаписывались.
