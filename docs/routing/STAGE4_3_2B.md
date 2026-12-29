# Stage 4.3.2B — nonlinear advantage / benefit-risk

Результаты изолированы в `artifacts/stage4_3_2b/`. Основной отчёт:
`STAGE_4_3_2B_SUMMARY.md`; неизменяемая preregistration:
`STAGE_4_3_2B_PROTOCOL.md`, `plans/registration.json`.
Вся оценка — exploratory Train-only; weak Source Anchor не экспертный gold.

## Воспроизведение

Из корня репозитория в существующей `.venv-router`, без установок/загрузок:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export MPLCONFIGDIR=/tmp/adaptive-rag-mpl
export PYTHONPATH=src
.venv-router/bin/python -m adaptive_rag.routing.benefit432b run
.venv-router/bin/python -m adaptive_rag.routing.benefit432b_reports
.venv-router/bin/python -m adaptive_rag.routing.benefit432b_verify --replay
.venv-router/bin/python -m pytest -q tests/unit/test_benefit432b.py
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Первая команда на completed run ничего не обучает повторно. Checkpoint каждого
head проверяется по SHA; при восстановлении completed heads загружаются.
Новые научные попытки/смена конфигурации после результатов не разрешены.
Чистый scientific rerun требует отдельной выходной копии и новой регистрации;
текущие артефакты не перезаписывать. Report regeneration воспроизводит CSV/JSON
численно и побайтно; PNG/SVG имеют renderer metadata. Verification блокирует fit
и воспроизводит сохранённые inference, вероятности, выбор inner конфигураций,
paired bootstrap/sign-flip/Holm, Brier/reliability и старые protected hashes.

Фактический первоначальный запуск: `benefit432b register`, затем `benefit432b run`.
Registration была создана до первого scientific fit. Повторный register запрещён.
Синтетический checkpoint test не входит в научный результат/бюджет Train-обучения.

## Данные и конфигурация

3061Train,505source_component, те же5outer×3inner folds 4.3.2A, сохранены целиком
в `plans/folds.json`. Query universe, quality matrix и метрики контролей совпадают;
A0/A2/D1/fixed/majority/random42/train_best_fixed взяты из прежних OOF без refit.
Входы B1/C1 — A2 technical41+cached frozen BGE1024,1065dimensions, без TFIDF.
Точные24fold-preprocessing ссылки/Train membership/SHA зарегистрированы в
`plans/preprocessing_reuse.json`. Full-Train transform не попадает внутрь CV.
Representation отличается от Ridge(all), поэтому effects нельзя приписывать
исключительно нелинейности. На inference нет качества, qrels, source IDs/paths.

B1 — HistGradientBoostingRegressor (уже имевшийся equivalent из proposal),
3advantage heads, depth3/5,max_iter100,learning_rate.05,minleaf20,maxbins63,
L2=1,maxleaves31,early_stoppingFalse,seed42. C1 — 3multinomial/binary logistic
heads alpha1/10; foldTrain conditional gain/loss; utility=Pbenefit×gain−Pharm×loss.
Outcome order benefit/neutral/harm, tolerance1e-12; missing classes/means handled.
Thresholds0/.01/.02/.05, inner-only selection, точно описанная1SE/safety procedure.
84bundles/252heads, все checkpoint сохранены; контролей не переобучали.
Финальный fullTrain inner-selection: B1 depth3/threshold.05, C1 alpha10/threshold.05.
Эти модели сохранены, но не deployed и не оценены независимо.

## Артефакты

- `oof.npz`: actual quality, raw advantage/utility, C1probabilities/foldTrainpriors,
  selected routes и прежние controls; `oof_membership.json` фиксирует порядок.
- `oof_predictions.csv`, `comparison.csv`, `breakdown.csv`: per-query/aggregate
  utility, regret, gain/loss, switch counts, missed opportunities/type/fold/length.
- `statistics.json`, `bootstrap.npz`: paired CI, unadjusted/adjusted p-values,
  реальные2000group draws и6distributions. Holm primaryfamily6; CI не adjusted.
- `calibration.json`, `calibration_breakdown.csv`, `reliability.csv`, `ece.csv`:
  probability diagnostics на OOF Train, не закрытый Calibration annotation subset.
- `advantage_errors.csv`, `headroom_diagnostics.csv`, `near_tie_sensitivity.csv`,
  `fold_conditional_magnitudes.csv`: magnitude/capture/near-tie diagnostics.
- `fits/`:252sklearnhead states, SHA/config/timing/warnings,24fold manifests,
  84advantage arrays и42C1probability arrays. `final_transform.joblib` — точная
  копия прежнего fullTrain A2transform для переносимой загрузки конечных моделей.
- `costs.json`: actual training/checkpoint wall time, не online latency и не
  full router inference benchmark; `figures/`:7PNG300dpi+7SVG.
- `source_snapshot`, `run_manifest.json`, `verification.json`, `completion.json`:
  версии/код/данные/folds/models/output hashes и проверки.

Пример загрузки (не разрешение внешнего evaluation):

```python
from adaptive_rag.routing.benefit432b_inference import AdvantageRouter
router = AdvantageRouter("B1")  # или C1
result = router.predict(query_texts, frozen_bge_query_embeddings)
```

Только query strings + соответствующие frozen1024vectors; локальный pinned tokenizer,
без encoder/API. Результат: strategies, advantage и C1outcome_probabilities.
Для переноса нужны final_policy,final_transform и fits/full_train/0 с model states,
fold statistics и прежняя локальная pinned tokenizer distribution.

## Ограничения и остановка

B1 ΔvsFixed+.001430,95%CI[-.000840,.003521], +.02 не достигнут. ΔvsA0+.005454
имеет положительный unadjustedCI,ноHolm p=.114589: нет familywise подтверждения.
C1 ΔvsFixed−.000126, лишь6switches/3061; снижение риска почти отказ от адаптации.
BrierC1.551208 vsprior.560517 не гарантирует полезность expectedutility decision.
Полные результаты/сложность/near-ties/число упущенных opportunities в отчётах.

Интервалы conditional exploratory: sharedTrain/tuning не refit в bootstrap.
Слабая pooled разметка, residual paraphrase uncertainty и изменённая representation
не позволяют объявлять semantic superiority или доказанный query-only потолок.
HOLD сохраняется; FS-TEXT-VERSION-PROVENANCE-001 не разрешён. Нет нового
Validation/FreshStack/reserved/Test/Audit/Calibration evaluation, retrieval probe,
LLM/expert annotation, BGE fine-tune, pool changes или git push. Новые направления
в NEXT_STAGE_PROPOSAL.md требуют отдельного согласования. После4.3.2B остановиться.
