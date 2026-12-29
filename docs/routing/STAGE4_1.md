# Stage 4.1 — исследовательские query-only router baselines

Разрешён отдельным заданием пользователя после Stage3.3. Обучение использует weak
Source Anchor, не human/LLM graded judgments. Automatic Production qrels HOLD.
Этап завершён 29 декабря 2026: completion.json и manifests/verification.json
фиксируют фактическое выполнение и пройденные проверки. История отдельных
процессов сохранена в manifests/retrieval_status.json и training_status.json.

## Разбиение и регистрация

Train3061, Validation745; исключены511 запросов закрытых Calibration/Audit source
groups и34 Train queries из duplicate-компонентов с Validation.
Нет пересечений source pages, найденных lexical components и exact normalized text.
Certified semantic paraphrase-family IDs отсутствуют, остаточная утечка не исключена.

[Протокол](../../artifacts/stage4_1/plans/STAGE4_1_PROTOCOL.md),
[зарегистрированный план](../../artifacts/stage4_1/plans/STAGE4_1_PLAN.json),
[dataset manifest](../../artifacts/stage4_1/manifests/dataset.json).
Primary expected-quality policy — Ridge(all), не выбирается по Validation задним числом.
Runtime/training implementation дополнительно замораживаются до первого fit.
Новый trainer/report code добавлен после начала retrieval, критерии зафиксированы раньше.

## Среда

Используется изолированная .venv-router. Она ссылается через project_runtimes.pth
на существующие .venv (Torch/Transformers) и .venv-annotation (Matplotlib).
Переносить такую среду как самостоятельную папку нельзя; после перемещения
репозитория пересоздать ссылки относительно нового корня.

Дополнительно установлены только CPU-зависимости:
scikit-learn1.10.0, scipy1.18.1, joblib1.6.0, threadpoolctl3.8.0, cloudpickle3.1.3, narwhals2.31.0.
numpy2.5.5/Torch2.16.0/Transformers4.57.6 и модели — прежние.
Основной uv.lock не меняется. C параметр LR в sklearn1.10 поддерживается с
FutureWarning (эквивалент alpha=1/C); зарегистрированный C1 сохранён.

## Команды

Запуск из корня проекта. Не запускайте второй retrieval worker одновременно.
Существующий worker продолжает полный расчёт после benchmark20 автоматически.

    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
      .venv-router/bin/python -u -m adaptive_rag.routing.retrieve

Это resume: уже сохранённые query records пропускаются, используется query cache.
Подходит только после завершения/остановки прежнего процесса. Прежние Stage3
rankings проверяются по hashes; если конфиг/корпус/код изменён, повторное
использование блокируется. Нельзя автоматически менять параметры на ходу.

После completed retrieval/query_embeddings:

    OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=src \
      .venv-router/bin/python -u -m adaptive_rag.routing.train

После завершения обучения и Validation:

    MPLCONFIGDIR=/tmp/stage41-matplotlib PYTHONPATH=src \
      .venv-router/bin/python -m adaptive_rag.routing.report
    PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.verify

Продолжение отчётов и всех проверок после уже завершённого обучения, с сохранением
моделей и фактических fit timings:

    PYTHONPATH=src .venv-router/bin/python -u \
      -m adaptive_rag.routing.finish --resume-after-training

При первом запуске train обнаружено несовпадение ожидаемого пути токенизатора:
файлы находятся в подкаталоге закреплённой ревизии BGE-M3. В родительский каталог
добавлены пять относительных символьных ссылок только на tokenizer/config файлы
этой ревизии. Веса и зарегистрированный код не менялись; цели и SHA256 ссылок
сохранены в manifests/tokenizer_path_compatibility.json. При переносе сохранять
относительные ссылки. Первоначальный traceback сохранён отдельно.

Корневой `.gitignore` сохранён побайтно: локальная среда исключает своё содержимое
собственным `.venv-router/.gitignore`. Первоначальная неудачная проверка migration
и её причина сохранены в TEST_INITIAL_GITIGNORE_DIAGNOSTIC.txt.

## Inference без ground truth

После создания policy registry:

    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH=src \
      .venv-router/bin/python -m adaptive_rag.routing.predict \
      --policy ridge_all --query 'What is a Kubernetes Service?'

CLI выводит только выбранную retrieval-стратегию; сам поиск не выполняет.
Для semantic router загружается существующий pinned BGE, новые weights не скачиваются.
CPU-методы могут работать без BGE encoding. При реальном поиске использовать
RoutedRetriever: выбирает стратегию по query, запускает только выбранный pipeline,
query embedding переиспользуется ровно один раз. Он тестировался на fixture;
полный online E2E latency benchmark в Stage4.1 не заявляется.

## Артефакты и границы выводов

artifacts/stage4_1: datasets/features/models/predictions/metrics/figures/reports,
root metrics.json, router_comparison.csv, per_query_predictions.csv.
Training matrix содержит query/source metadata для аудита; feature API принимает
только query text и его BGE vector. Ни IDs, ни scores, ни reference answer не признаки.
All-zero не формируют classifier targets; regression обучается реальным quality vectors.
Regret и RecoveredGap оцениваются по weak retrieval scores; tie-aware accuracy nonzero.

Результаты — [STAGE4_1_SUMMARY.md](../../artifacts/stage4_1/reports/STAGE4_1_SUMMARY.md).
Полные статистические интервалы — paired source_group bootstrap2000 seed42,
Holm-adjusted sign-flip p-values для семьи сравнений; выводы exploratory.
Quality–cost frontier использует estimated costs из Train и CPU feature timings.
Нельзя выдавать их за online latency или подтверждение non-inferiority.
Не использовать Test/Audit judgments, не запускать новую разметку и не менять
предыдущие стадии. По завершении остановиться; итоговый test требует отдельного решения.


## Итог выполненного запуска

9 моделей, 32 политики; 239 тестов прошли за 80.90 s, Ruff lint120 и default
format check (105 файлов) пройдены. Независимый пересчёт 15224 ячеек и 76280
числовых проверок; исходные 3276 файлов сохранены. 8 графиков PNG300dpi + SVG.

Primary Ridge: nDCG@5=0.835694 против hybrid_rerank=0.831420,
разность0.004274,95%CI[-0.005051;0.015473]. Преимущество не установлено;
реализовано6.08% weak Oracle Gap. Наибольшее наблюдаемое качество у Ridge ε=.02:
0.838001, reranker выбран79.06% раз, прогноз экономии19.86%. Это exploratory
кандидат для отдельно согласованного исследования, не замена primary задним
числом и не доказательство non-inferiority/online speedup. Базовый hybrid_rerank
сохранён для практического сопоставления; следующего эксперимента этот отчёт
не запускает. Automatic Production graded qrels HOLD.
