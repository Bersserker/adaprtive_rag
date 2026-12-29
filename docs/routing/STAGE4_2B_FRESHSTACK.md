# Stage 4.2B — FreshStack LangChain external development pilot

Завершён фактический полный benchmark и zero-shot transfer без переобучения:
203 вопроса, 812 успешных retrieval-комбинаций, 19 ранее сохранённых policies.
Итоговый статус — `artifacts/stage4_2b_freshstack/completion.json`; источники,
хеши и условия выполнения — `run_manifest.json`. Повторный запуск завершённого
вычисления не нужен. Команды ниже предназначены для воспроизведения в отдельной
копии пакета либо восстановления незавершённого запуска с сохранёнными checkpoints.

## Фактический результат

Primary binary nDCG@5: BM25=0.198237, Dense=0.159410, RRF=0.227914,
заранее выбранный Fixed hybrid_rerank=0.147045. Oracle=0.340240,
Gap=0.193195,95%CI[0.163428;0.227132],116/203queries с положительным Gap.
Frozen Ridge=0.192954,Δ=+0.045909,95%CI[0.008392;0.085914],Holm p=0.038396;
Recovered Gap=23.76%,mean regret=0.147286. Observed best fixed RRF — только posthoc.
Ridge−RRF=−0.034960,conditional descriptiveCI[−0.063389;−0.006871].

Положительный Δ к прежнему Fixed не доказывает полезность выученной адаптации:
BM25 выбран184/203раза; clipping создаёт максимальные ties133/203раза.
Raw predictions[−17.831;49.931],599/812вне0–1. Точная линейная декомпозиция
локализует экстремальный масштаб в technical-блоке (max|вклад|49.031 против
max0.172 для TFIDF/embedding блоков). Ни scaler, ни clipping, ни routes не изменялись.
73beneficial/60harmful/69neutral/1no-switch;70missed opportunities.
Unknown Top5 у Fixed57.54%; labels pooled/преимущественно автоматические.
Все результаты exploratory; это не подтверждение гипотезы ВКР.

## Объём и ограничения

203 queries;49514raw corpus rows,49505uniqueIDs. Официальный loader использует
last-row-wins dictionary:2duplicateIDs/9extra rows; один ID имеет разные тексты.
Исходный parquet и версии text hashes сохранены, IDs не меняются, rechunking нет.
639nuggets,43346judgments;2217binary positive и11575explicit query negative pairs.
Unknown не считаются экспертными negatives. Все203queries positive-IDCG.

Published LangChain test split осознанно использован как exploratory development
pilot и больше не является независимым итоговым Test. Остальные FreshStack domains
не загружались/не оценивались и остаются reserved. Оригинальные DatasetA Test/
Audit/Calibration не используются для подбора решений. Production HOLD сохранён.
Нет LLM/LMStudio/Productionannotation/fit/newmodels/newretrievers/fine-tuning/push.

## Воспроизведение

Из корня репозитория, существующая `.venv-router`, прежние pinned BGE weights.
Новых моделей не скачивать, основной uv.lock не меняется. Дополнительно нужны
только pyndeval0.0.8 и pytrec-eval-terrier0.5.11 (установлены через uv --no-deps).
PyArrow уже доступен из прежнего optional runtime; versions в environment.json.

```bash
UV_CACHE_DIR=/tmp/stage42b-uv uv pip install --python .venv-router/bin/python \
  --no-deps -r requirements/freshstack.txt
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.freshstack_fetch --download
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.freshstack_data
```

Fetch разрешает только pinned LangChain parquet и малые official sources, проверяет
sizes/SHA256, лимит2GiB. Реально два parquet занимают71591678bytes. Raw datasets и
зарегистрированные планы должны быть сохранены при переносе artifacts package.
Fetcher не скачивает модели или другие домены; без `--download` сетевых запросов нет.
Существующие корректные raw files не перезаписываются.

Не запускать второй GPU worker. Для resume незавершённой копии **только после
завершения или остановки прежнего процесса**:

```bash
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  PYTHONPATH=src .venv-router/bin/python -u -m adaptive_rag.routing.freshstack_run
```

Файловый lock предотвращает дубликаты. Индекс сохраняет каждые64документа;
checkpoint включает input/config/vector hashes. Queries encoder cache separate.
Каждая успешная query×strategy комбинация сохраняется атомарно и пропускается
при resume; attempts/errors отдельно. Source generation configuration не меняется.
При повторном старте сохранить предыдущий worker_inputs.json как execution history;
first-launch snapshot уже сохранён. Не удалять принятые checkpoints ради повторения.

Выполненный CPU finisher завершён. Для незавершённого воспроизведения:

```bash
PYTHONPATH=src .venv-router/bin/python -u -m adaptive_rag.routing.freshstack_finish --wait
```

Finisher не запускает retrieval и не обучает router. После полного812-cell matrix:

```bash
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.freshstack_evaluate
MPLCONFIGDIR=/tmp/freshstack-mpl PYTHONPATH=src \
  .venv-router/bin/python -m adaptive_rag.routing.freshstack_reports
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.freshstack_verify
```

Реальный replay двух вопросов после завершения основного GPU процесса прошёл:

```bash
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.freshstack_verify --rank-replay
```

Replay использует первые2queries исходного порядка без отбора по quality,
те же corpus/index/model revisions, сравнивает50IDs/rawscores каждой стратегии.
Это8verificationcells/100дополнительных reranker forward pairs, не новые scientific
observations. Дополнительный embedding model forward не нужен (cache read only).

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
  .venv-router/bin/python -m pytest -q
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.freshstack_finalize
```

Последняя команда требует успешные logs/tests.log,lint.log,format.log,
verification.json и manifests/rank_replay.json; всё это создаёт finisher/replay.
При ручном повторении проверок перенаправить их вывод в соответствующие log files.
Original immutable code содержит строку113columns, поэтому documented lint120
и default formatter100 применяются как на4.1/4.2, без изменения registered source.

## Артефакты и научная интерпретация

`artifacts/stage4_2b_freshstack/`: raw/,data/,plans/,official/,manifests/,embeddings/,
indexes/,rankings/,routes/,reports/,figures/,logs/. Две формы qrels JSONL;
per_query_strategy_scores.csv,per_query_routes.csv,metrics.json,bootstrap CSV/NPZ,
dataset_manifest.json/run_manifest.json/verification.json/completion.json.

11 обязательных отчётов в reports/. Основной STAGE_4_2B_SUMMARY.md;
CROSS_DATASET_COMPARISON.md использует старые сохранённые значения DatasetA.
Результаты двух датасетов не объединяются в общий macro average.
Официальные α-nDCG10/Coverage20/Recall50 отдельно от primary query-binary nDCG5.
Архив50 — extension сохранения прежнего candidate/rerank50, Top10prefix/context5
и поисковые параметры не меняются. Точные query inputs по official title+' '+text.

Frozen Ridge weights/bank/vocabulary/scaler/feature ordering/CLS embedding и
argmax/clipping0..1 сохранены. Доступные19policies зарегистрированы заранее.
Raw Qrels не доступны worker: только corpus и inference-only question file.
Native metrics сверяются с pinned official code, исходные библиотеки/лицензия сохранены.
Partial unknown и fully unjudged не превращаются в явные0; numerical convention
не является новым экспертным суждением. Статистика exploratory, Holmfамилия4,
CI pointwise и query-bootstrap с ограничениями зависимости StackOverflow questions.

Latency traces синхронизированы CUDA, но кеши/предрасчёт и последовательная работа
означают offline execution, а не online E2E speedup; полная latency проверка отложена
на отдельно согласуемый Stage4.4. После4.2B остановиться;Stage4.3 только предложение.

## Итог технических проверок

260 tests passed (89.01s),6 sklearn FutureWarnings в прежнем синтетическом Stage4.1
тесте; frozen параметры из-за предупреждений не менялись. После уточнения отчётов
и проверки candidate-set invariant дополнительно10 FreshStack tests passed (10.31s).
Ruff lint120/default formatting checks прошли. Независимая проверка58733scalar
checks,43346native judgments,203query embedding provenance records,5official Git
blobs;14910previousfiles неизменны. Все8GPU-replay cells совпали по50IDs/rawscores.
RRF/rerank Top50candidate sets совпадают для каждого запроса, официальные native
metrics сверены с pinned code, bootstrap draws воспроизведены.
11отчётов,9PNG300dpi+9SVG,per-query CSV/qrels/rankings и source snapshots сохранены.
Индексация4326.14s;retrieval1912.38s — offline execution, не online latency benchmark.
Main uv.lock/.env/прежние планы и результаты сохранены; git push не выполнялся.
Stage4.3 — только предложение; никаких последующих вычислений не запущено.
