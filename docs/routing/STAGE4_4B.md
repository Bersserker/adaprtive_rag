# Stage 4.4B — Retrieval-Aware Adaptive Reranking

Статус: **NEGATIVE_RESULT**, завершён зарегистрированный Train-only поиск.
Primary C не прошла development gate. Нового model search после OOF нет.

## Результат и scope

Train3061 / 505 source components, те же5 outer ×3 inner folds Stage4.3.2A.
396 model fits,72 scaler fits,24 прежних matched A2 transforms. Никаких новых
retrieval, query encoding, reranker или LLM-вызовов. Source Anchor не expert gold;
все225 all-zero@5 сохранены. Validation/FreshStack/Test/Audit/Calibration
не использовались для нового обучения или оценки.

Primary C: nDCG5=.775218, ΔFixed=−.005312,95%CI[−.009290;−.001454];
2459calls,19.67% saving,95%CI[16.63%;22.67%]. Порог screen требовал30% saving
и минимум15% на каждом outer fold; три folds выбрали Always RUN.
Full-Train final-inner selection также выбрала Always RUN дляA/B/C/heuristic.
Сохранённые модели не объявляются прошедшими deployment freeze.

Интервалы exploratory/unadjusted, условны по savedOOF. Holm family5 для
A/B/C−Fixed,C−A,C−B; adjustedp C−Fixed≈.064994. Независимая non-inferiority
не установлена. Historical Frozen Primary full-Train=.814843 — in-sample,
не честное OOF качество и не замена прежнего fold-specific A0=.776506.

## Регистрация и артефакты

До fit: `docs/thesis/PROTOCOL_SHORT.md`, `PROTOCOL_FULL.md`,
`artifacts/stage4_4b/plans/registration.json`, exact folds, schema, sanitized probe
inputs и SHA. Исходные протоколы после fit не переписаны. Отдельное редакционное
пояснение: `docs/thesis/PROTOCOL_READABILITY_AMENDMENT.md`, без изменения метода.

`models/` содержит каждый checkpoint, fit/heldout IDs, warnings и SHA.
108 предупреждений о deprecated C API сохранены; convergence warnings нет.
`oof.npz`, `targets.csv`, `predictions.csv`, `operating_points.csv`,
`comparison.json/csv`, `fold_comparison.csv`, `extended_quality.csv/npz`,
`statistics.json`, `bootstrap.npz`, `development_gate.json` — научные результаты.
Logistic Regression не выбрана в outer folds; probability_calibration.csv пуст
как NOT_APPLICABLE, а не как фиктивная нулевая ошибка вероятностной модели.

Полный набор документов: `docs/thesis/`. Figures PNG300dpi/SVG и исходные CSV/JSON:
`artifacts/thesis/`. `FIGURES_INDEX.md` отделяет концептуальные схемы, OOF quality
и исторические measured fixed timings4.4A. Новые adaptive timings отсутствуют.

## Воспроизведение

Из корня, существующая `.venv-router`, без установок/загрузок:

```bash
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export MPLCONFIGDIR=/tmp/adaptive-rag-mpl
export PYTHONPATH=src
.venv-router/bin/python -m adaptive_rag.routing.raar_analysis
.venv-router/bin/python -m adaptive_rag.routing.raar_reports
.venv-router/bin/python -m adaptive_rag.routing.raar_verify
.venv-router/bin/python artifacts/stage4_4b/replay_no_fit.py
.venv-router/bin/python -m pytest -q
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Фактически до обучения выполнялись `python -m adaptive_rag.routing.raar register`,
затем `python -m adaptive_rag.routing.raar run`. Регистрацию нельзя заменить.
Completed run не refit; checkpoint resume сверяет SHA. Не удалять completion или
checkpoints для нового поиска. Scientific rerun требует отдельного решения,
нового output root и регистрации, а не перезаписи текущих данных.

Verifier независимо воспроизводит396models/330588heldout predictions,
105888scaler references,116318probe values,18inner selections,group isolation,
OOF coverage и gate. No-fit replay блокирует fit/retrieval/encoder/reranker и
сверяет научные таблицы/отчёты побайтно во временном каталоге.

Stage4.4C **BLOCKED_BY_GATE**, не запущен. Stage4.5 — подготовка протокола,
а не разрешение Test. H1 неизменна, H2 не подтверждена, HOLD и provenance blocker
сохранены. Не расширять model budget, не открывать reserved data и не git push.

После `completion.json` команды analysis/reports сохраняют опубликованные
результаты без перезаписи; фактическое воспроизведение выполняет `replay_no_fit.py`
во временной папке. Verifier на completed stage проверяет readonly и не меняет
исходный timestamp/verification hash. Отдельные тесты защищают эти контракты.
