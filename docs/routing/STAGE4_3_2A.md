# Stage 4.3.2A — Train-only Robust Ridge

Результаты: `artifacts/stage4_3_2a/STAGE_4_3_2A_SUMMARY.md`.
Действуют HOLD и открытый `FS-TEXT-VERSION-PROVENANCE-001`.
Новые Validation/FreshStack/Test/Audit/Calibration evaluation не запускались.

## Зафиксированная методика

До первого fit зарегистрированы протокол, точные преобразования, 5 outer ×3 inner
source-component folds, alpha{1,10}, utility/1SE selection, D1p95/p99 с fallback
hybrid_rerank, бюджет90 multioutput fits, bootstrap2000 и Holm families7/6.
Регистрация: `plans/registration.json`, membership: `plans/folds.json`.
A0 — честный fold-specific контроль; frozen Primary не изменён.
Полные per-query OOF результаты — `oof_predictions.csv`, точные arrays — `oof.npz`.
`comparison.csv`, `clipping.csv`, `breakdown.csv`, `statistics.json`, `ood.json`,
`crossfit.json`, `final_policy.json` содержат машиночитаемые результаты.
В `fits/` сохранены все90 Ridge моделей, 24 text banks, technical transforms,
OOD references, held-out predictions, fit membership, alpha/model hashes.
Модели полного Train не имеют независимой оценки и не разрешены к deployment.

## Воспроизведение и восстановление

Из корня репозитория, существующая `.venv-router`, без загрузок и новых retrieval:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTHONPATH=src
.venv-router/bin/python -m adaptive_rag.routing.robust432_execute
.venv-router/bin/python -m adaptive_rag.routing.robust432_reports
.venv-router/bin/python -m adaptive_rag.routing.robust432_verify
.venv-router/bin/python -m pytest -q tests/unit/test_robust432.py
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Первая команда на завершённом запуске не выполняет refit. Verification воспроизводит
сохранённые прогнозы и inner selection с программно заблокированным fit. Прежние
protected hashes проверяются. Report regeneration детерминирован для таблиц/метрик;
SVG/PNG содержат metadata renderer и не обязаны побайтно совпадать.

Чистый scientific rerun требует отдельной выходной копии и новой регистрации,
а не перезаписи текущего результата; данная итерация не запускала второй набор fit.
На исходном запуске использованы команды `robust432 register`, затем `robust432 run`.
Регистрация повторно не допускается. Существующий run может продолжаться по checkpoint;
`robust432_execute` обрабатывает единственную документированную техническую ошибку
пустой evaluation matrix при финальном fit через additive `robust432_finish`.
Сохранённые модели повторно не обучаются. Метод/OOF/параметры не меняются.

## Технические исправления

После87 из90 fit зарегистрированный код дошёл до полной Train fit и передал пустой
held-out массив StandardScaler.transform, что sklearn запрещает. Последние3fit
выполнены additive finish модулем без ненужного transform пустого evaluation.
Первоначальный traceback сохранён в `run.log`; `implementation_erratum.json`
фиксирует исправление до оставшихся fit. Второй traceback в `finish.log` выявил
CLI pickle `__main__` class path; preprocessing artifacts перенесены на стабильные
имена Python-модуля без изменения значений/fit. `finish_resume.log` — успешное
завершение. Все прогнозы затем точно воспроизведены и проверены. Это инженерные
исправления сохранения, не дополнительные научные попытки/смена гипотезы.
Исходный зарегистрированный core остаётся неизменным по SHA.

## Загрузка финального кандидата

```python
from adaptive_rag.routing.robust432_inference import RobustRouter
router = RobustRouter("A2")  # также A0, A1, D1
result = router.predict(query_texts, frozen_bge_embeddings)
```

На входе только тексты и соответствующие frozen1024 embeddings. Не передавать
qrels, качество, ID/путь источника. Локальный pinned tokenizer считает bge_tokens;
нет encoder forward или API. `raw_predictions`, `strategies`, `abstain` доступны
для последующего отдельно разрешённого эксперимента. Эта инструкция не разрешает
внешний evaluation, online retrieval или следующий этап.
