# Stage 4.4A — Quality–Efficiency Benchmark and Cost-aware Oracle

Результаты изолированы в `artifacts/stage4_4a/`. Основной отчёт:
`STAGE_4_4A_SUMMARY.md`; исходная preregistration:
`STAGE_4_4A_PROTOCOL.md` и `plans/registration.json`. H1 не изменена; H2 — только
exploratory feasibility, без доказательства non-inferiority и без нового router fit.

## Разрешённые данные и фактическое исполнение

Только Dataset A Train3061 и существующая Source Anchor nDCG@5 matrix.
Выборка 300 запросов без возвращения: sorted query IDs, NumPy default_rng42
permutation. Следующие 20 запросов — отдельный warm-up; исходные source_group,
source_component и query_type сохранены. Manifest до первого выполнения:
`benchmark_query_manifest.json`, включая порядок всех 3600 наблюдений.

3600/3600 реальных CUDA retrieval executions: 300 × четыре стратегии × три повтора.
Ни одного query-result/query-embedding cache в измеряемом пути. Исходный
`RetrievalSuite`, pinned BGE-M3/BGE-reranker-v2-m3, CUDA FP16, single-query и
reranker pair batch size 1, родители/rerank50, RRF60, Top10/context5.
Загрузка моделей и существующих индексов вынесена из warm-query timing.

Первый worker остановился после 1234 наблюдений из-за strict score mismatch.
Пользователь явно разрешил продолжение с журналом расхождений и карантином:
`plans/compatibility_amendment.json`. Первоначальные код/регистрация/логи/замеры
сохранены; дополнительный модуль продолжил оставшиеся 2366 без повторов.
Повторная загрузка потребовала второго прогрева: всего 160 warm-up executions.
После основных выполнений — отдельная инструментированная диагностика 20 × 4 = 80.
Итого 3840 реальных pipeline executions, включая прогрев и диагностику.

Девять отклонений в двух запросах: шесть RRF score-only и три Dense order.
Диагноз — распространение float32 near-tie для идентичных текстов/векторов через
строгое ранжирование в RRF; точная низкоуровневая причина старого 1 ULP не доказана.
Все 300 остаются в latency benchmark. Совместные quality–latency точки и offline
replay используют отдельный строгий поднабор 298, с явными IDs карантина.
Никакие старые rankings/quality не исправлялись и не пересчитывались.
См. `COMPATIBILITY_DIAGNOSTIC.md` и `compatibility_report.json`.

## Воспроизведение анализа и проверок

Из корня репозитория в существующей `.venv-router`, без установок/загрузок:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export MPLCONFIGDIR=/tmp/adaptive-rag-mpl
export PYTHONPATH=src
.venv-router/bin/python -m adaptive_rag.routing.efficiency44_analysis
.venv-router/bin/python -m adaptive_rag.routing.efficiency44_reports
.venv-router/bin/python -m adaptive_rag.routing.efficiency44_verify --replay
.venv-router/bin/python -m pytest -q
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Анализ читает только Train records и Train member технической матрицы; не делает
retrieval, encoder/reranker inference, fit, LLM или сетевых запросов. Replay
исполняется во временном каталоге с блокировкой retrieval и сверяет таблицы/отчёты
побайтно; PNG/SVG renderer metadata не входят в побайтную проверку.

Фактические первоначальные команды, уже выполненные (не повторять как новый опыт):

```bash
.venv-router/bin/python -m adaptive_rag.routing.efficiency44 register
.venv-router/bin/python -m adaptive_rag.routing.efficiency44 run
# После явного решения пользователя и фиксации technical amendment:
.venv-router/bin/python -m adaptive_rag.routing.efficiency44_resume
```

Completed workers завершаются без новых retrieval. Регистрацию нельзя заменить.
Чистый scientific rerun требует отдельного разрешения/выходного каталога и новой
регистрации; не удалять completion/checkpoints для принудительного перезапуска.
Один перенос строки форматирования до первого запуска сохранён в
`plans/preflight_amendment.json` с исходной регистрацией/кодом. Это не смена метода.

## Артефакты и интерпретация

- 13 обязательных отчётов перечислены в `report_manifest.json`; 9 PNG 300 dpi + 9 SVG.
- `observations.jsonl`, `latency_measurements.csv`, `latency_summary.csv`:
  реальные 3600 замеров, calls/pairs, RSS/GPU high-water, ranks/scores/ошибки.
- `latency_bootstrap.npz`, `latency_comparisons.json`: 2000 paired draws по
  source_component с сохранением запросов/стратегий/повторов; mean/p95 differences
  и ratios, exploratory unadjusted CIs. Повторы не независимые query observations.
- `stage_timings.csv`, `component_summary.csv`: отдельные CPU spans и CUDA forward
  events. Вложенные spans не складывать; p95 полного запроса измерен напрямую.
- `reranker_utility.csv`, `utility_categories.csv`, `utility_by_type.csv`,
  `near_tie_sensitivity.csv`: все 3061 запроса, включая 225 all-zero@5.
- `call_budget_oracle.csv`, `quality_constraints.csv`, `quality_bootstrap.npz`:
  точный unit-call Oracle, бюджеты 0/.1/.25/.5/.75/.9/1, epsilon 0/.005/.01/.02.
- `random_skipping.csv`, `random_orders.npy`: label-blind random membership,
  analytical expectation с rounding и 2000 random-policy outcomes; это не data CI.
- `fixed_compatible_frontier.csv`, `quality_cost_frontier.csv`,
  `estimated_bootstrap.npz`: только matched 298, estimated replay с неизвестным
  router/probe overhead (optimistic zero), не измеренная online policy latency.
- `four_action_lagrangian.csv`: дополнительная supported approximate frontier,
  не точное решение всех constrained optimization задач; post-probe общие затраты
  нельзя заменить ценой standalone BM25/Dense.
- hardware/session/system logs, source snapshots, verification/checks/completion:
  provenance, реальные проверки и SHA старых/новых файлов.

Резерв теоретической экономии велик, но learnability и семантическая безопасность
не доказаны. Не считать уменьшение calls экономией резидентной VRAM или измеренной
экономией ещё не реализованного router. Cold-cache, throughput, energy не измерялись.
HOLD и FS-TEXT-VERSION-PROVENANCE-001 сохраняются. Нет Validation/FreshStack/Test/
Audit/Calibration evaluation, новой разметки, LLM/LM Studio, pool changes или push.
Stage 4.4B — только предложение; после 4.4A остановиться.
