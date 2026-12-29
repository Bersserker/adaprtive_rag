# Stage 4.6A/B — Oracle reranking depth

Статус: **COMPLETED**, 30 декабря 2026. Registered feasibility gate: **GO для
отдельного исследования**, не разрешение controller training или Stage4.6C.
Train-selected Fixed20: nDCG5=.776163, retention99.4405%, pair saving60%.
Measured Train300 mean487.308ms против Fixed50 1179.660ms: saving58.6908%,
p95 631.360/1440.208ms. Oracle99%:2600pairs,98.3012% saving, дополнительный
reserve38.3012п.п. против Fixed20. Это hindsight ceiling, не learnability/NI.

Реально:3806 full50 quality replays,203 FreshStack archival reconstructions,
80 direct prefix score checks,4500main+100warmup+240batchcontrol executions.
Все300 совместимы по candidate/order/RRF/prefix scores/Top10; никакого strict subset.
Batch1 выбран:larger batches медленнее и имеют60/60score deviations each
(rank deviations6/3/3 при batch4/8/16). NoOOM/noexecutionfailure.
348tests passed100.41s, Rufflint/format170files; independent160360metricvalues,
128288allocations,40069DPstates,200450candidate-text hashes,4009queryhashes;
21916previousfiles unchanged.14requested docs + diagnostic,15PNG300dpi+15SVG.
Full reports:docs/depth/ORACLE_DEPTH_RESULTS_{SHORT,FULL}.md.
Источник чисел/статус:artifacts/stage4_6/{completion,verification,decision_gate}.json.
Оба worker завершены. Не возобновлять finished scientific execution.

Текущий статус проверять в `artifacts/stage4_6/status.json`,
`worker_completion.json`, `analysis_completion.json`, `completion.json`.
Наличие исходников и протокола не означает завершённый эксперимент.

Основной scope: Train3061, раскрытые Validation745/FreshStack203; actions0/5/10/20/50.
Никакого router training, reserved Test/Audit/Calibration/Production или новых labels.
Frozen protocols: `docs/depth/ORACLE_DEPTH_PROTOCOL_{SHORT,FULL}.md`.
SHA и exact sample/schedule: `artifacts/stage4_6/plans/`.

Первый worker остановился на historical RRF rank10 mismatch у …00105 после
87Train+5Validation points. Все8endpointmetrics совпали, full50Top10 exact.
По явному решению пользователя additive `depth46_resume` разрешает journaled
ID/score deviations только при равенстве всех8endpointmetrics. Full cohorts
сохраняются; старые outputs не меняются; завершённые points не повторяются.
Прежний worker, протокол и первый error log неизменны. Методологическая поправка
и источник continuation хешированы отдельно. См. `COMPATIBILITY_DIAGNOSTIC.md`.

## Выполненные launch commands

Не запускать дубликат. Были запущены один GPU continuation и один CPU finisher; оба завершены:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src
export MPLCONFIGDIR=/tmp/adaptive-rag-depth46-mpl
.venv-router/bin/python -u -m adaptive_rag.routing.depth46_resume
.venv-router/bin/python -u -m adaptive_rag.routing.depth46_finish
```

Первая команда выполняет реальные scoring/retrieval, benchmark4500 и batchcontrol.
Вторая ждёт worker_completion, затем делает только CPU analysis/reports/verification,
Pytest, Ruff и sealing. При blocker завершается без зависимых расчётов. После
completion обе команды не выполняют новые scientific executions. Не удалять
checkpoints/completion ради повторов и не менять frozen protocols после outcomes.

## Проверки и offline analysis

```bash
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.depth46_verify
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=src \
  .venv-router/bin/python -m pytest -q tests/unit/test_depth46*.py
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Analysis и reports после completion завершаются без перезаписи; verifier работает
readonly. Полное независимое повторение analysis выполняется в отдельной копии
с input manifests и read-only points, не удалением canonical completion.

## Интерпретация

Quality A: минимальный full50 replay и pointwise reconstruction smaller prefixes.
FreshStack: полный original Top50 archive и real sample scoring compatibility.
Timings: реальные fixed-depth warm-query executions, без query result/embedding cache.
Pair Oracle: exact multiple-choice DP с actual integer costs и traceback.
Latency Oracle: measured-input MILP с сохранением status/bounds/gap; не измеренный
adaptive system. Gate feasibility не доказывает H2 или learnability.

FS-TEXT-VERSION-PROVENANCE-001 остаётся открытым. Original H1 неизменна. HOLD
на независимую оценку и Production сохраняется. STOP после4.6A/B, не Stage4.6C.
