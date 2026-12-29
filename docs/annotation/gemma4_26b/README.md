# Stage3.2 — Gemma4 26B A4B IT, Calibration v2

Рабочий каталог: `artifacts/annotation/stage32_gemma4_26b/`.
Действительная модель: `google_gemma-4-26b-a4b-it`; LM Studio LAN из неизменного
`.env`. Human reference только frozen `calibration-alex_1.jsonl`, SHA256
`2eb760ba83dcb1f9b6a0d88f2ca0a12fa5e8ec05a5bac543f18fecb08bff11b1`.
SQLite и человеческие labels/evidence/rationale не меняются, повторная ручная
разметка не запрашивается. Исторический C — Qwen3.8-27B, не Qwen3-8B.

## Запуск и восстановление

```bash
PYTHONPATH=src .venv-annotation/bin/python -u -m adaptive_rag.annotation32.gemma26_run
```

Существующий `experiment.json` задает исходные run IDs. При восстановлении
сохранённые records пропускаются. Не удалять manifest, не менять зарегистрированный
код/конфиг/входные файлы и не запускать второй worker. После завершения повторная
команда не создаёт новый эксперимент; для нового исследования нужна новая версия.

Начальный config: `configs/annotation32/gemma4_26b_v2.json` (temperature0,
max_tokens512, concurrency1, timeout180, max_retries3). Human labels не влияют на
технический gate. 10 прежних smoke IDs, seed42, по2/query_type. Gate: Schema100%,
acceptance≥90%, network/HTTP0, меньше2 truncated pairs. При систематическом
truncation разрешён отдельный1024-token probe; выбранный config фиксируется до
всех252 fresh Calibration pairs. Smoke результаты не копируются в полный проход.
Seed не передаётся серверу без подтвержденной поддержки.

Из старого кода переиспользованы `lan.one/check`, неизменные annotation_v2,
Schema, exact evidence validator, retry feedback, signature/provenance и summary.
Старый judges runner жёстко ограничен timeout120 и другим smoke gate; новый wrapper
нужен для явно утверждённых180s/90%, ETA и отдельных артефактов. Старые modules и
результаты не правились ради новой модели. Искомые навыки adaptive-rag-dataset и
adaptive-rag-oracle отсутствовали в доступных каталогах; применялась методика repo.

Прогресс каждой пары и snapshots каждые25: `calibration/<run>/gemma4_26b/progress.json`
и `progress_history/`. Все ответы попыток и отвергнутые outputs — в `responses/`.
Успешные records и null-grade отказы — раздельные exports. ETA условная по
наблюдённой средней pair latency. Восстановление не повторяет сохранённые пары;
прерванный до durable record HTTP-запрос может потребовать нового обращения,
его прежние responses сохраняются. Exactly-once удалённого запроса не обещается.

## Offline-анализ после завершения генерации

```bash
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.gemma26_eval
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.gemma26_figures
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.gemma26_reports
PYTHONPATH=src .venv-annotation/bin/python -m adaptive_rag.annotation32.gemma26_verify
```

Итоговые отчёты находятся в `reports/`, метрики и производные шкалы в `evaluation/`,
cohort/CI/cost CSV в `comparisons/`, PNG300dpi+SVG в `figures/`, diagnostic candidates
в `diagnostics/`. `run_manifest.json` и `manifests/` фиксируют source/code/config/
input/environment hashes. None/JSONnull/пустая ячейка prediction CSV — отсутствие
оценки, не grade0. Для C93 not_evaluated отделены от единственного invalid record.

После завершения используйте отдельный replay workspace, не перезаписывайте
замороженные результаты:

```bash
PYTHONPATH=src .venv-annotation/bin/python \
  artifacts/annotation/stage32_gemma4_26b/replay_offline.py \
  --output-root /tmp/gemma26-replay-new
```

Replay читает frozen inputs через ссылки и пересчитывает метрики без LLM.
Интервалы:2000 paired query-cluster bootstrap,seed42. QWK только ordinal A/B;
бинарная C использует обычную каппу. Все macro метрики используют фиксированные
labels выбранной шкалы; Balanced Accuracy усредняет присутствующие human классы.
Severe в межшкальных таблицах относится к исходному abs(diff)≥2.

## Окружение и границы

Используется `.venv-annotation`; matplotlib3.11.2 добавлен только в это окружение,
основной uv.lock и старый annotation lock не менялись. Полные версии пакетов —
`manifests/environment.json`. Генеративные веса не устанавливались/не скачивались.
Доступные через `/models` сведения о revision/quantization/GPU offload/backend
ограничены: неизвестное обозначается unknown, user-reported RTX5070Ti16GB не
выдаётся за измеренное VRAM-use. Standard API не разделяет prompt/decode/network.

Критерии v2 — исследовательские ориентиры, не научный PASS и не замена прежних
proposed criteria. Все выводы exploratory; единичный human reference может
ошибаться, условный отбор C/consensus и25query ограничивают переносимость.
Известная потенциальная экспозиция item-1927 исключена только в sensitivity.
Audit/Production/Test/retrieval/GradedOracle/router/Stage4 в этой итерации запрещены.
После Calibration v2 и отчётов остановиться.

## Итог выполненного запуска (28 декабря 2026)

- Smoke `smoke-8b36a3f0521a`:10/10 accepted,11POST,1retry; gate passed.
- Fresh Calibration `calibration-78258c3deec0`:252attempted,248accepted,4null review,
  285POST/33retries, Schema100%, exact evidence87.0% по всем attempts,
  reasoning0, truncation0. Wall16.64мин.
- ScaleA: Accuracy53.6%, MacroF1.475, QWK.698, binary83.5%, severe9.7%.
- ScaleB: Accuracy77.8%, MacroF1.644, QWK.769; ScaleC83.5%.
- На одинаковых246 с E4B: ΔAccuracy+9.35pp,95%CI[4.84,14.01]pp;
  ΔQWK+.054,CI[-.009,.122] — улучшение QWK не установлено.
- Итог: HOLD автоматического приема Production qrels; Audit не открыт.
- 225tests passed77.41s, еще4targeted passed7.97s; Ruff lint/format passed.
- Независимая Python-проверка108метрик/18матриц, exact offline replay passed,
  2592priorfiles unchanged. Human export/SQLite/uv.lock unchanged.
- 48графиков:96PNG/SVG файлов. Проверены читаемость и русский текст ключевых графиков.

[Основной отчёт](../../../artifacts/annotation/stage32_gemma4_26b/reports/GEMMA4_26B_CALIBRATION_REPORT.md)
· [Рекомендации и12ответов](../../../artifacts/annotation/stage32_gemma4_26b/reports/RECOMMENDATIONS.md)
· [Семейство Gemma](../../../artifacts/annotation/stage32_gemma4_26b/reports/GEMMA_FAMILY_COMPARISON.md)
· [Гранулярность шкал](../../../artifacts/annotation/stage32_gemma4_26b/reports/RELEVANCE_SCALE_ANALYSIS.md)
· [Диагностика](../../../artifacts/annotation/stage32_gemma4_26b/reports/ERROR_ANALYSIS.md)
· [Статистика](../../../artifacts/annotation/stage32_gemma4_26b/reports/STATISTICAL_ANALYSIS.md)
· [Кратко для руководителя](../../../artifacts/annotation/stage32_gemma4_26b/reports/SUPERVISOR_SUMMARY.md)

Процесс генерации уже завершен; не запускать новый эксперимент автоматически.
Полное завершение анализа фиксируется в run_manifest.json и completion.json.
Поле experiment.json относится к завершению генеративной части.
