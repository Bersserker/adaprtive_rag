# Stage 4.3.3 — Retrieval Probe Feasibility

Изолированные результаты: `artifacts/stage4_3_3/`; основной отчёт
`STAGE_4_3_3_SUMMARY.md`. Метод — **post-probe routing**, не query-only.
HOLD и FS-TEXT-VERSION-PROVENANCE-001 сохраняются.

## Воспроизведение

Из корня репозитория в существующей `.venv-router`, без загрузок и новых retrieval:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export MPLCONFIGDIR=/tmp/adaptive-rag-mpl
export PYTHONPATH=src
.venv-router/bin/python -m adaptive_rag.routing.probe433 run
.venv-router/bin/python -m adaptive_rag.routing.probe433_reports
.venv-router/bin/python -m adaptive_rag.routing.probe433_verify --replay
.venv-router/bin/python -m pytest -q tests/unit/test_probe433.py
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Completed `run` не делает refit; checkpoint каждого head проверяется по SHA.
Verification блокирует fit, независимо пересчитывает38probe coordinates для
каждого query, воспроизводит модели/inner selection/bootstrap/Holm/Oracle, затем
проверяет побайтный replay20научных таблиц/отчётов (renderer metadata графиков
не входит в побайтную проверку). Не перезаписывать текущий scientific run;
чистый повтор требует отдельной выходной копии и новой регистрации.

Первоначальный запуск: `probe433 register`, затем `probe433 run`.
Вся схема/гипотезы/бюджет зарегистрированы до feature-quality результатов/fit.
Один перенос длинной строки исходника до первого extraction/fit записан как
format-only preflight amendment; первоначальные source/registration сохранены
отдельно. Модель/метод/searchspace не менялись после получения результатов.

## Происхождение данных и matched budget

Только Train3061/505groups и прежние5outer×3inner folds. Использованы реальные
сохранённые Top10 BM25/Dense/RRF со scores/ranks; нового retrieval, encoder или
reranker inference не потребовалось. RRFTop10 ранее вычислен из parent50;
canonicalpool/модели/индексы/корпус не менялись. Overlap20 недоступен и исключён,
не заполнен нулём. Retained_count10 — глубина сохранённого вывода, не полное
число кандидатов или найденных документов. Разные tracecandidate_union не
использовались как признаки.

`plans/probe_inputs.jsonl` — strict allowlist трёх first-stage rankings;
`plans/data_audit.json` — query/source/origin/SHA/depth provenance. ID документов
нужен только для сравнения множеств/позиций; никаких ID/хешей/paths/anchor/qrel/
referenceanswer/quality/rerankscore columns в featurematrix. Источник groundtruth
используется только для Train targets и evaluation.

P0 — совместимые B1OOF4.3.2B,0refits. P1 —38probe features, P2 —A2technical41+
BGE1024+38probe=1103. Все имеют sameHistB1 budget: depth3/5,max_iter100,
threshold0/.01/.02/.05,inner-only1SE/safety selection.24A2preprocessing refs
переиспользованы только при совпадении fit/heldout membership; ни одного нового
preprocessing fit. P1/P2:84bundles/252headfits/25200boostingstages. Не добавлялись
feature selection, новые модели, дополнительные глубины или поисковые попытки.

## Артефакты

10отчётов включают протокол, schema, dataaudit, Trainfoldcoverage/shift, utility
comparison, post-probe router, secondaryOracle, costDAG, summary иnextproposal.

- `probe_features.npy`, `feature_schema.json`:3061×38float64, все finite.
- `feature_coverage.csv`, `feature_shift.csv`: observed ranges/constants и190
  Trainfold-to-heldout сравнений; внешние домены не использованы.
- `oof.npz`, `oof_membership.json`, `oof_predictions.csv`, `comparison.csv`,
  `breakdown.csv`: полный perquery иaggregate utility/regret/switches.
- `statistics.json`, `bootstrap.npz`: primaryHolm4,secondaryHolm2,actual2000group
  draws,6paired distributions и2OracleGap distributions; CI unadjusted.
- `adaptive_reranking.json`: subsetOracle/counters, не operational savings.
- `advantage_errors.csv`, `headroom.csv`, `feature_headroom_association.csv`:
  descriptive diagnostics; univariate associations не feature selection/causality.
- `fits/`, `selections/`, `final_policy.json`: модели/конфиги/SHA/fold memberships,
  все checkpoint, inner decisions, fullTrain кандидаты без независимой оценки.
- `execution_cost.json`: actual trainingwall и теоретическая доля reranker calls;
  не online latency, не измеренная экономия.
- `figures/`:6PNG300dpi+6SVG. `verification.json`, `run_manifest.json`,
  `completion.json`, `source_snapshot/`: проверка/revisions/input/outputSHA.

Для будущего исполнения (не разрешение нового retrieval):

```python
from adaptive_rag.routing.probe433_inference import ProbeRouter
router = ProbeRouter("P2")
result = router.predict(actual_probe_rankings, query_texts, frozen_query_embeddings)
```

P1 требует только уже реально выполненные probe rankings, P2 дополнительно
queryfeatures. API не делает retrieval/encoding, и не делает их стоимость нулевой.
Все P1/P2routes оплачивают Dense/BM25/RRF и единственный queryembedding; P2
переиспользует тот же embedding. Подробный DAG и будущий отдельныйE2Eprotocol
в `ROUTING_COST_DAG.md`; benchmark в текущем этапе не выполнялся.

## Вывод и остановка

P0.781960,P1.780591,P2.784281. P2−Fixed+.003752,95%CI[.001577,.006335],
Holmp.0040; P2−P0+.002322,CI[-.000210,.005153],Holmp.2553. Практический+.02
не достигнут; устойчивое дополнительное преимущество относительно query-only
не установлено. P2закрыл5.02%четырёхстратегийногоGap и оставил493/537opportunities.
HeadroomAUC/AP хуже P0: не объявлять доказанную информационную достаточность или
причинный потолок; decisionutility иbinaryheadroomrank — разные задачи.

SubsetRRF/rerankOracleGap=.048253,CI[.042853,.054310],численно значимый потенциал.
R2использует только RRFhead и MAINinnerthreshold, без extra binary tuning; ΔFixed
+.002755,secondaryHolmp.0024,ноqualitygainмал. ТеоретическийOracleSkip2212включает
1845ties/225allzero и не означает экспертное качество или реальную latency-saving.

Все выводы exploratory на weak SourceAnchor. HOLD сохраняется,onlinep95неизмерен.
Нет Validation/FreshStack/reserved/Test/Audit/Calibration/LLM/новойразметки/нового
retrieval/reranker/BGEfine-tune/gitpush. После4.3.3STOP;cost-aware/E2E/expert или
иные новые исследования требуют отдельной авторизации.

Примечание к truncated rank agreement: missingrank11 — только условный штраф
метрики для отсутствия в наблюдаемом Top10, а не утверждение, что документ стоит
на реальной позиции11. Meancommonrank0 при пустом пересечении — определение
агрегата пустого множества, не имитированная позиция документа. Полное согласие
ranking@20/50 или реальные позиции внеTop10 по этим признакам не восстановлены.
