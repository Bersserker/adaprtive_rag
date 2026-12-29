# Краткий итоговый отчёт

29 декабря 2026 года. Исследование адаптивного извлечения контекста в технической
документации. Текущий результат: **Stage4.4B завершён с отрицательным development
gate; Stage4.4C не запущен**. Это завершение зарегистрированного ограниченного
поиска, а не техническая невозможность запустить модели.

## Что проверено

Реализован offline механизм RAAR: по query и/или первичным BM25/Dense/RRF
rankings прогнозируется дополнительная польза reranker, затем выбирается RUN/SKIP.
Сравниваются A(query1065), B(retrieval38), C(combined1103), семь конфигураций на
каждом представлении. Точные прежние grouped5×3folds,396model fits и72scalers.
Обучение заняло 65.08 секунды CPU wall; это не retrieval latency.
Новых retrieval/encoder/reranker/LLM calls для обучения не было.

## Основные результаты

| policy | ndcg5 | delta_fixed | delta_ci95 | calls | call_saving | call_saving_ci95 |
| --- | --- | --- | --- | --- | --- | --- |
| A | 0.780530 | 0.000000 | [0.000000; 0.000000] | 3061 | 0.000000 | [0.000000; 0.000000] |
| B | 0.780530 | 0.000000 | [0.000000; 0.000000] | 3061 | 0.000000 | [0.000000; 0.000000] |
| C | 0.775218 | -0.005312 | [-0.009290; -0.001454] | 2459 | 0.196668 | [0.166273; 0.226700] |
| heuristic | 0.780530 | 0.000000 | [0.000000; 0.000000] | 3061 | 0.000000 | [0.000000; 0.000000] |
| random_matched_C | 0.763276 | -0.017254 | [-0.023035; -0.011977] | 2459 | 0.196668 | [0.182999; 0.211297] |
| always_rrf | 0.692418 | -0.088111 | [-0.099739; -0.076166] | 0 | 1.000000 | [1.000000; 1.000000] |
| fixed_rerank | 0.780530 | 0.000000 | [0.000000; 0.000000] | 3061 | 0.000000 | [0.000000; 0.000000] |
| binary_oracle | 0.828782 | 0.048253 | [0.042853; 0.054310] | 849 | 0.722640 | [0.705881; 0.739081] |


Primary C сохраняет наблюдаемое среднее качество в exploratory диапазоне −.01,
но экономия 19.67% ниже требуемых30%. 95%CI saving:
[0.16627308083174872, 0.22669961162366042]. В трёх outer folds inner selection не нашла eligible
вариант и вернулась к Always RUN. В последнем fold loss≈.02142, saving≈46.45%.
На полном Train final-inner procedure также выбрала Always RUN. Полученная
сохранённая модель не допущена как новый эффективный online кандидат.

Численно unadjusted qualityCI C−Fixed отрицателен; Holm family5 p=
0.064994. Не заявляется
familywise подтверждение превосходства или независимой деградации. Разница к
Random при тех же2459calls описательная; seed не подбирался. Oracle может
выбирать, зная ground truth, тогда как модель должна угадывать полезность.

![OOF frontier](../../artifacts/thesis/figures/learned_frontier.png)

![Feature ablation](../../artifacts/thesis/figures/feature_ablation.png)

![Outer-fold stability](../../artifacts/thesis/figures/fold_stability.png)

![Reranker utility](../../artifacts/thesis/figures/reranker_utility.png)

## Эффективность и гипотезы

В Stage4.4A Fixed занимал972.66msmean, RRF47.54msmean на Train300. Эти старые
измерения не являются измерением RAAR или paired controls новой сессии. Для
новой политики mean/p50/p95/throughput/overhead/resource saving=N/A: gate запретил
Stage4.4C. OOF602пропущенныхcalls/30100pairs — cost proxy, не реальные новые
вызовы и не measured GPU saving. Обе нейросетевые модели при будущем runtime
оставались бы resident; снижение VRAM не следует из skipping.

H1 не подтверждена; критерии+.02/positiveCI/Holm/p95≤1.2Fixed не ослаблены.
H2 независимо не проверена и development screen не пройден. Большой Oracle
резерв не преобразован в требуемую устойчивую практическую политику в данном
пространстве. Это не доказательство невозможности любых адаптивных методов.

Exploratory Train3061, Source Anchor: неполные слабые бинарные judgments, не экспертный gold. Все225 all-zero@5 сохранены. OOF bootstrap условен относительно fitted моделей, shared folds и выбора порогов; внутри bootstrap нет refit. Результаты не подтверждают независимо H1/H2 и не доказывают non-inferiority. Stage4.4C не запущен из-за gateFAIL; adaptive latency, overhead, throughput и resource savings — N/A. Старые fixed timings4.4A измерены на другом по размеру cohort300 и показаны отдельно. HOLD и FS-TEXT-VERSION-PROVENANCE-001 сохраняются.

Команды/verification: `docs/routing/STAGE4_4B.md`; подробный анализ:
`RESULTS_FULL.md`; proposal независимой проверки: `FINAL_EVALUATION_PROTOCOL.md`.
Нет new Test/Audit/Calibration/Validation/FreshStack evaluation или нового tuning.
