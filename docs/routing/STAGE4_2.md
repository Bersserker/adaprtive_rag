# Stage 4.2 — Router Failure Analysis and Oracle Gap Diagnostics

Отдельный offline этап после Stage4.1. Используются сохранённые результаты
Primary Ridge(all) на тех же745 Validation queries. Новые модели не обучаются,
retrieval/LLM/LM Studio не вызываются. Source Anchor остаётся weak supervision.
Test/Audit/Calibration не используются для подбора решений. Production HOLD.

## Артефакты

Каталог `artifacts/stage4_2/`:

- `plans/STAGE4_2_PROTOCOL.md`, `plans/STAGE4_2_PLAN.json`: правила и пороги до расчётов;
- `plans/preservation.json`: SHA256 предыдущих результатов, моделей и registered code;
- `plans/prior_state/`: точные предыдущие версии living AGENTS/progress/state;
- `metrics.json`, `per_query.json`, `tables/*.csv`: все диагностические результаты;
- `reports/ROUTER_FAILURE_ANALYSIS.md`: действия и декомпозиция потерь;
- `reports/ORACLE_GAP_DIAGNOSTICS.md`: распределения, ties, переходы и чувствительность;
- `reports/QUERY_GROUP_ANALYSIS.md`: все query types, length bins и flags;
- `reports/REGRESSION_ERROR_ANALYSIS.md`: absolute и relative predictions;
- `reports/STAGE_4_3_PROPOSAL.md`: предложение, без запуска Stage4.3;
- `figures/`:9 PNG300dpi +9 SVG;
- `manifests/verification.json`: независимые проверки и точный offline replay;
- `tests.log`, `lint.log`, `format.log`, `completion.json`: технический итог.

## Команды воспроизведения

Из корня проекта в существующей `.venv-router`; зависимостей не добавлялось.
Не выполнять `train`, `retrieve` или старый `finish`: они этому этапу не нужны.

Первичная регистрация (идемпотентно; существующий план не перезаписывается):

```bash
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.diagnostics --prepare
```

Повторение расчётов в отдельном временном каталоге, без изменения готовых результатов:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
  .venv-router/bin/python -m adaptive_rag.routing.diagnostics \
  --output /tmp/stage42-reproduction
MPLCONFIGDIR=/tmp/stage42-mpl PYTHONPATH=src \
  .venv-router/bin/python -m adaptive_rag.routing.diagnostic_reports \
  --root /tmp/stage42-reproduction
```

Команда проверки исходных Stage4.2 результатов и автоматического byte-exact replay
в отдельном TemporaryDirectory:

```bash
PYTHONPATH=src .venv-router/bin/python \
  -m adaptive_rag.routing.diagnostic_verify --replay
```

Первоначальный расчёт выполнен тем же `diagnostics` без `--output`, отчёты —
`diagnostic_reports` без `--root`. По умолчанию писать разрешено только в Stage4.2;
пользовательский output разрешён исключительно внутри `/tmp`.
Локальный BGE tokenizer пересчитывает длину токенов, загружает только существующие
файлы закреплённой ревизии с `local_files_only=True`. BGE encoder/LLM не загружаются.
Новые Qhat не вычисляются: используются clipped predictions Stage4.1.

## Тесты

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
  .venv-router/bin/python -m pytest -q
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
```

Lint120 — ранее документированная граница для неизменяемого Stage4.1 кода;
format использует существующую настройку100. Синтетические fixtures тестируют
арифметику и инварианты; scientific router не переобучается и scientific metrics
не подменяются этими fixtures. Ни одного нового сетевого/model запроса не требуется.

## Интерпретация

Сумма Gap=52.390336, gross gain=10.973933, harmful loss=7.789681,
итоговая сумма Δ=3.184251 и regret=49.206084; средняя Δ=0.004274.
25beneficial/16harmful/70neutral/634no-switch;133 opportunities,108 missed,
в том числе104 no-switch misses. Полная декомпозиция в отчётах.

Near-ties τ=[0,.01,.02,.03,.05,.10] меняют только диагностику, а не router.
Полные optimal sets сохраняются; fractional transition mass — описание множеств,
не объективное распределение победителей. Nonzero denominator719 отдельно
от26 all-zero. Высокий regret групп и корреляции не доказывают причинность.
Нет нового подтверждения превосходства, semantic expert gold или online speedup.
По завершении остановиться. Stage4.3 требует отдельного согласования.


## Фактические проверки завершения

250 тестов прошли за81.64s;6 предупреждений — прежний deprecated LR C в
синтетических Stage4.1 fixtures. Ruff lint120 и default format109 файлов пройдены.
15261 независимых scalar checks,14839 защищённых прежних файлов неизменны;
19JSON/CSV воспроизведены побайтно. Plan/config, данные Stage4.1 и модели сохранены.
Протокол/код/tests/среда и outputs фиксируются в verification/completion manifests;
точные предыдущие living docs сохранены в plans/prior_state/. Снимок финального
добавленного source code — source_snapshot/. Диагностика завершена;Stage4.3 не начат.
