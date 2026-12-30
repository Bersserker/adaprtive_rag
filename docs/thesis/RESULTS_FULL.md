# Расширенный итоговый отчёт исследования

## 1. Результат и границы выполненной работы

Stage 4.4B завершён с отрицательным development gate. Это научный результат
зарегистрированного ограниченного поиска, а не техническая невозможность
выполнить обучение. Получены все 396 model fits и 72 новых scaler fits; новых
retrieval, encoder, reranker или LLM-вызовов для этой стадии не было.
Stage 4.4C не запущен, поскольку зарегистрированное правило не допускает к
online benchmark кандидата, не прошедшего screen качества и экономии calls.

До первого обучения сохранены PROTOCOL_SHORT.md, PROTOCOL_FULL.md, feature schema,
точные folds и их SHA256. Primary C и алгоритм выбора модели/порога заданы заранее.
После получения OOF пространство не расширялось, пороги безопасности не ослаблялись,
наблюдаемый победитель не подменял Primary. Наличие сохранённых full-Train моделей
не означает их допуска к deployment или независимой проверке.

## 2. Данные и сравнимость

Разрешённая выборка — Dataset A Train3061, 505 source components. Сохраняются
прежний корпус из 7908 чанков, пул четырёх стратегий, pinned модели и индексы.
Метки Source Anchor указывают известный исходный evidence chunk; они неполны и
не являются экспертной оценкой всей релевантности. Unjudged хранится как unknown,
численный ноль используется только согласно прежней binary-pilot convention.
Все 225 all-zero@5 запросов и все tied outcomes сохранены.

Validation745 и FreshStack203 не использовались для нового подбора или inference.
В научном синтезе читаются только их ранее опубликованные агрегированные отчёты.
Test, Audit, Calibration judgments и новые домены не открывались. Дополнительной
разметки, LLM API, LM Studio, BGE fine-tuning и git push не было.

| policy | N | ndcg5 | mode | mean_ms |
| --- | --- | --- | --- | --- |
| BM25 | 3061 | 0.641594 | saved fixed quality | N/A for this3061cohort |
| Dense | 3061 | 0.627430 | saved fixed quality | N/A for this3061cohort |
| RRF | 3061 | 0.692418 | saved fixed quality | N/A for this3061cohort |
| Fixed | 3061 | 0.780530 | saved fixed quality | N/A for this3061cohort |
| Frozen Primary Ridge(all) | 3061 | 0.814843 | HISTORICAL IN-SAMPLE, not OOF | NOT_MEASURED |
| RAAR C | 3061 | 0.775218 | true outer OOF | NOT_MEASURED: gateFAIL |
| Binary Oracle | 3061 | 0.828782 | hindsight, not deployable | N/A |


Качество всех строк таблицы относится к Train3061, но режимы оценки различаются.
Frozen Primary Ridge(all) даёт 0,814843 на собственных обучающих строках. Это
исторический in-sample контроль, а не честное OOF качество и не основание
объявлять его превосходство над RAAR. Fold-specific контроль A0 прежнего nested
эксперимента имеет 0,776506 и является другим экземпляром модели. Статистическое
семейство текущего этапа не использует full-Train resubstitution прогнозы.

## 3. Реализация и доступность признаков

RAAR выбирает RUN_RERANK или SKIP_RERANK после первичного поиска. Цель обучения:
G(q)=Qrerank(q)−Qrrf(q). Regression модели предсказывают gain, Logistic Regression
— вероятность положительного gain. Такая вероятность не учитывает magnitude
пользы или вреда; она рассматривается как ограниченный baseline, не как expected utility.

A содержит technical41 и frozen BGE1024, B — 38 probe features, C — объединение
1103 признаков. Probe extractor принимает очищенные Top10 BM25/Dense/RRF со
scores и ranks. В нём нет qrels, качества, source IDs, anchor indicators,
reference answers и результатов reranker. Chunk IDs служат только операциям
пересечения и согласования рангов; их значения не кодируются как predictors.

Архив содержит только Top10. Поэтому overlap20, полный candidate union и
поддержка каждого parent50-кандидата не подставлялись фиктивными числами.
Retained count 10 не называется полным числом найденных документов. При
развёртывании первичный retrieval всё равно должен использовать исходные depths50.

## 4. Обучение и защита от leakage

Переиспользованы точные 5 outer × 3 inner grouped folds Stage 4.3.2A. Все fit,
scalers, выбор hyperparameters и thresholds выполнялись внутри соответствующего
Train fold. Ранее обученные A2 transforms использовались только при совпадении
fit/heldout membership; новые scaler references не включают heldout rows.

На каждой representation проверены семь конфигураций: Logistic C=0,1/1;
Ridge α=1/10/100; HistGradientBoosting depth=3/5, max_iter=100. Во внутренних
folds это 378 fits; выбранные outer модели добавляют 15, финальные full-Train — 3.
Итог 396. Scaler fits — 24 cases × 3 representations = 72. Checkpoints содержат
параметры, fit/test IDs, предупреждения, wall time и SHA256.

На inner OOF рассматриваются семь quantile operating points. Eligible варианты
должны одновременно удовлетворять Δ≥−0,01, saving≥30% и worst inner-fold
Δ≥−0,03. Выбирается наибольшая экономия, затем наибольшее качество и фиксированный
порядок конфигураций. Если eligible нет, применяется Always RUN. Внешние outcomes
не используются для повторного подбора. Числовой threshold применяется к каждому
запросу отдельно; сортировка будущих запросов для точного бюджета не предполагается.

| outer | representation | spec | budget | threshold | delta | saving |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | A | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 0 | B | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 0 | C | M3:5 | 0.500000 | 0.071758 | -0.008727 | 0.500216 |
| 1 | A | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 1 | B | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 1 | C | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 2 | A | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 2 | B | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 2 | C | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 3 | A | M2:10.0 | 1 | run | 0.000000 | 0.000000 |д
| 3 | B | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 3 | C | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 4 | A | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 4 | B | M2:10.0 | 1 | run | 0.000000 | 0.000000 |
| 4 | C | M3:3 | 0.500000 | 0.065474 | -0.007466 | 0.500200 |


## 5. True OOF качество и решения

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


Primary C делает 2459 calls и 602 skips. Из выполненных calls 748 имеютд
наблюдаемый benefit, 291 — harm, 1420 — neutral outcome. Среди пропусков
76 полезных, 101 вредный и 425 нейтральных. Потенциальная экономия составляет
30100 query-document pairs в offline cost proxy; это не реально выполненные
или измеренно сэкономленные GPU операции новой системы.

Суммарный gross gain относительно Fixed равен 28,108451, gross loss — 44,369071.
Это суммы по запросам, а не средние значения. Итоговое среднее Δ=−0,005312.
Recovered Binary Gap отрицателен (−0,110091): политика хуже Fixed, а не
«реализует 11% headroom». Пропущен 101 положительный gain. Нейтральная метка
не доказывает семантическую равноценность разных контекстов.

## 6. Статистическая неопределённость

Paired source-component bootstrap использует 2000 повторов, seed42, сохраняя
все связанные query/action соответствия. Для C−Fixed 95% CI составляет
[−0,009290; −0,001454]. Для call saving CI равен [0,166273; 0,226700].
Пять заранее зарегистрированных сравнений: A/B/C против Fixed, C против A/B.
Holm-adjusted p для C−Fixed равен 0,064994; unadjusted CI отрицателен.
Семейство сравнений не подтверждает качество выше Fixed; не заявляется также
независимое familywise доказательство деградации.

Интервалы условны относительно сохранённых OOF прогнозов. Модели, shared folds
и выбор threshold не переобучаются внутри bootstrap. Средняя потеря находится
в exploratory диапазоне −0,01, но этот допуск не обоснован как confirmatory
non-inferiority margin. Даже численный CI выше −0,01 не превращает Train-CV
на weak labels в независимое доказательство non-inferiority.

## 7. Устойчивость и development gate

В трёх outer folds C вернулась к Always RUN: внутренние данные не позволили
найти eligible экономную политику. В fold0 saving≈45,82%, Δ≈−0,005632;
в fold4 saving≈46,45%, Δ≈−0,021421. Сводная экономия 19,67% ниже требуемых30%,
а в трёх folds нарушено требование минимум15% saving. Gate — FAIL.

A, B и score-margin heuristic возвращают Fixed во всех outer folds. Это
ограниченный отрицательный результат заданного пространства и safety selector,
а не доказательство отсутствия любой информации в текстовых или retrieval
признаках. В final-inner CV на полном Train все варианты также выбрали Always RUN.
Сохранённый full-Train C — Ridge α10 с endpoint threshold RUN. Он не допущен
как новый эффективный online кандидат.

## 8. Диагностика прогноза и ablation

A/B/C имеют одинаковые конфигурации и inner fit budget. Их сравнение изолирует
представления лишь в пределах общей процедуры selection; это не causal оценка
важности отдельного feature. Для выбранных regression folds публикуются MAE,
RMSE и ошибки при G≥0,5/G≤−0,5. AUC/AP и precision-recall curves показываются
по folds, поскольку семьи и score scales могут различаться.

Logistic Regression не была выбрана ни в одном outer fold. Поэтому внешняя
probability calibration отсутствует и не выдумывается: reliability/Brier для
неполученных outer probability predictions — NOT_APPLICABLE. Внутренние Logistic
модели сохранены; новых outer fits ради заполнения графика не выполнялось.

## 9. Frontier и Random Skipping

Operating points каждого outer model используют thresholds, полученные только
из inner scores. Фактические call fractions могут отличаться от запросных
budgets из-за ties и распределения heldout. Frontier показывает OOF quality
против calls/pairs и Δ против saving, а не online latency.

Random matched C использует тот же бюджет 2459 calls, seed42: nDCG@5=0,763276.
Аналитическое ожидание равно (1−f)Qrrf+fQrerank при f=2459/3061. Один random
исход не является confidence interval. C выше этой случайной реализации
описательно, но не проходит собственный development gate.

Binary Oracle=0,828782, Fixed=0,780530, RRF=0,692418. Oracle знает ground truth;
при 388 calls он сохраняет среднее Fixed. Это допускает компенсацию вреда одних
запросов пользой других и не означает per-query safety или learnability.

## 10. Вычислительная эффективность и незапущенный Stage 4.4C

Обучение заняло около65,08 секунды CPU wall. Это стоимость исследования, не
retrieval latency. Новых GPU retrieval runs не было. Из-за gate FAIL для RAAR
mean/p50/p95/p99, throughput, router overhead и resource savings обозначены
NOT_MEASURED. Генератор ответов не запускался.

Исторический Stage4.4A измерил на Train300 mean BM25=19,500, Dense=26,668,
RRF=47,537, Rerank=972,657 мс; p95 RRF=239,689, Rerank=1205,135 мс.
Это отдельный cohort и fixed-only benchmark. Эти числа не присоединяются к
новому OOF качеству как измерение работающей RAAR. История 4.4A сохранена:
все300 для latency, strict298 для joint quality–latency после согласованного
карантина двух queries. Совместимость нового runtime не утверждается без его запуска.

## 11. Исторический научный синтез

Stage3 binary Pilot200 дал Gap=0,072995, CI[0,048983;0,099089]. Это другой cohort,
не Train3061. Старый Stage3.3 на human25 graded pool дал Gap=0,040046,
CI[0,007141;0,081707]; это не текущая обучающая выборка и не full-corpus gold.
В текущей работе raw human/LLM judgments повторно не открывались.

Stage4.1 на exposed Validation745: Fixed=0,831420, Ridge=0,835694,
Δ=0,004274, CI[−0,005051;0,015473], Holm p=1. Преимущество не установлено.
Лучший наблюдаемый classification baseline на этой старой выборке имел0,75642;
результат не используется для настройки RAAR.

Stage4.2B на раскрытом LangChain203: Fixed=0,147045, Ridge=0,192954,
RRF=0,227914. Ridge выше прежнего Fixed, но ниже observed best fixed. Raw
Qhat[−17,83;49,93], 133 clipping-created ties и 184 BM25 routes ограничивают
интерпретацию переноса как выученной адаптивности. Technical contributions
объясняют арифметику экстраполяции, не causal влияние на релевантность.

На Train3061 nested OOF: A0=0,776506, A2=0,778346, D1=0,777971;
B1=0,781960, ΔFixed=0,001430, CI[−0,000840;0,003521]; P2=0,784281,
Δ=0,003752, CI[0,001577;0,006335], Holm p≈0,004. Последний результат
не достигает+.02 и не устанавливает дополнительного преимущества к P0.
Разные datasets, cohorts и label conventions не усредняются.

## 12. Ответы RQ1–RQ7

RQ1: численный headroom существует, но условен по пулу и разметке.
RQ2: исследованные query-only методы реализуют лишь малую его часть либо
не подтверждают gain; универсальный потолок не доказан.
RQ3: внешний перенос выявил extrapolation, saturation, tie-order и provenance risks.
RQ4: unit-call Oracle показывает87,32% potential saving при равном mean Fixed.
RQ5: новые retrieval-aware признаки не обеспечили требуемые30% устойчивой экономии;
частичная экономия C получена ценой потери качества.
RQ6: фактическое ускорение RAAR не измерено из-за gate FAIL.
RQ7: weak labels, ties, group dependence, конечный model budget и один корпус
ограничивают перенос на реальные пользовательские вопросы.

## 13. Вывод и независимая оценка

H1 не подтверждена; H2 независимо не проверена и текущий screen не пройден.
Значительный hindsight резерв не преобразован в требуемую устойчивую политику
в зарегистрированном пространстве. Это не опровергает все адаптивные методы.

Независимый протокол подготовлен как readiness document, но кандидат имеет
статус REJECTED_BY_DEVELOPMENT_GATE. Full-Train Always RUN не является новым
эффективностным методом. Нельзя автоматически открыть Test или расширить поиск.
Следующее решение — принять ограниченный отрицательный вывод либо отдельно
обосновать новый эксперимент. Оформление текущей ВКР не блокируется этим выбором.

Exploratory Train3061, Source Anchor: неполные слабые бинарные judgments, не экспертный gold. Все225 all-zero@5 сохранены. OOF bootstrap условен относительно fitted моделей, shared folds и выбора порогов; внутри bootstrap нет refit. Результаты не подтверждают независимо H1/H2 и не доказывают non-inferiority. Stage4.4C не запущен из-за gateFAIL; adaptive latency, overhead, throughput и resource savings — N/A. Старые fixed timings4.4A измерены на другом по размеру cohort300 и показаны отдельно. HOLD и FS-TEXT-VERSION-PROVENANCE-001 сохраняются.
