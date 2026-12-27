# Этап 3.1: дополнительный анализ Binary Pilot Oracle


200 train-запросов; прежние source-anchor binary qrels. Это exploratory post-hoc анализ сохранённых артефактов. hybrid_rerank — заранее выбранный validation baseline. Никакого нового retrieval, test или обучения. Допуск равенства 1e-12.


## Победы и ties


| Стратегия | Единоличные | Все optimal ties включены | Strict > baseline |
| --- | --- | --- | --- |
| bm25 | 9 | 135 | 24 |
| dense | 8 | 118 | 21 |
| hybrid_rrf | 2 | 130 | 23 |
| hybrid_rerank | 28 | 164 | 0 |


Распределение размера optimal set: {4: 80, 2: 39, 1: 47, 3: 34}. All-zero: 10. Все четыре стратегии считаются tied optima в all-zero; это не успешные ответы. Сумма ties-inclusive побед превышает 200. Deterministic tie-choice не является объективной частотой лучших стратегий.


| Набор tied optima | Запросов |
| --- | --- |
| bm25 + dense + hybrid_rrf | 6 |
| bm25 + dense + hybrid_rrf + hybrid_rerank | 80 |
| bm25 + hybrid_rerank | 15 |
| bm25 + hybrid_rrf | 7 |
| bm25 + hybrid_rrf + hybrid_rerank | 18 |
| dense + hybrid_rerank | 10 |
| dense + hybrid_rrf | 4 |
| dense + hybrid_rrf + hybrid_rerank | 10 |
| hybrid_rrf + hybrid_rerank | 3 |


| Стратегия | 2-way | 3-way | 4-way | В том числе all-zero |
| --- | --- | --- | --- | --- |
| bm25 | 22 | 24 | 80 | 10 |
| dense | 14 | 16 | 80 | 10 |
| hybrid_rrf | 14 | 34 | 80 | 10 |
| hybrid_rerank | 28 | 28 | 80 | 10 |


## Pairwise win/loss/tie
Строка сравнивается со столбцом; любая равная оценка, включая неоптимальную и нулевую, — tie.


| Стратегия | bm25 | dense | hybrid_rrf | hybrid_rerank |
| --- | --- | --- | --- | --- |
| bm25 | 0/0/200 | 57/44/99 | 27/43/130 | 24/58/118 |
| dense | 44/57/99 | 0/0/200 | 23/52/125 | 21/74/105 |
| hybrid_rrf | 43/27/130 | 52/23/125 | 0/0/200 | 23/56/121 |
| hybrid_rerank | 58/24/118 | 74/21/105 | 56/23/121 | 0/0/200 |


## Типы запросов и вклад в Gap
Типы — прежние эвристические query-only категории, не экспертная разметка. Вклад = сумма gap типа / 200; доля = сумма gap типа / сумму всех gap.


| Тип | n | all-zero | bm25 | dense | hybrid_rrf | hybrid_rerank | Mean Gap | Вклад | Доля Gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| comparison_or_multi_section | 40 | 3 | 0.709478 | 0.693796 | 0.735413 | 0.858087 | 0.042358 | 0.008472 | 11.61% |
| conceptual | 42 | 2 | 0.723129 | 0.580683 | 0.683720 | 0.873153 | 0.047054 | 0.009881 | 13.54% |
| exact_technical_identifier | 42 | 2 | 0.621079 | 0.685764 | 0.664495 | 0.707162 | 0.160616 | 0.033729 | 46.21% |
| procedure_or_configuration | 40 | 3 | 0.662707 | 0.606991 | 0.708976 | 0.808190 | 0.032835 | 0.006567 | 9.00% |
| troubleshooting | 36 | 0 | 0.781909 | 0.732919 | 0.805835 | 0.830849 | 0.079696 | 0.014345 | 19.65% |


## Regret относительно Oracle
Для каждой фиксированной стратегии: max quality − quality. Все 200 запросов, включая нулевые. Полные значения в REGRET_PER_QUERY.csv.


| Стратегия | Mean | Zero | p25 | p50 | p75 | p90 | p95 | max | (0,.1] | (.1,.25] | (.25,.5] | (.5,1] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bm25 | 0.190205 | 135 | 0.000000 | 0.000000 | 0.386853 | 0.613147 | 1.000000 | 1.000000 | 0 | 3 | 32 | 30 |
| dense | 0.229632 | 118 | 0.000000 | 0.000000 | 0.386853 | 0.630930 | 1.000000 | 1.000000 | 1 | 4 | 44 | 33 |
| hybrid_rrf | 0.170616 | 130 | 0.000000 | 0.000000 | 0.369070 | 0.500000 | 0.649383 | 1.000000 | 2 | 6 | 44 | 18 |
| hybrid_rerank | 0.072995 | 164 | 0.000000 | 0.000000 | 0.000000 | 0.369070 | 0.369959 | 1.000000 | 1 | 7 | 22 | 6 |


## Более дешёвые стратегии
Структурная стоимость: BM25 < dense < hybrid_rrf < hybrid_rerank. Это предположение о компонентах, а не строгий порядок каждой online задержки.


| Стратегия | Равно baseline | Равно ненулевому baseline | >= baseline |
| --- | --- | --- | --- |
| bm25 | 118 | 106 | 142 |
| dense | 105 | 94 | 126 |
| hybrid_rrf | 121 | 108 | 144 |


Хотя бы одна более дешёвая стратегия равна baseline на 152 запросах; не хуже — на 172.



## Теоретическая экономия компонентов


```json
{
  "structural_cheapest_optimum_counts": {
    "bm25": 135,
    "dense": 32,
    "hybrid_rerank": 28,
    "hybrid_rrf": 5
  },
  "baseline_rerank_calls": 200,
  "selected_rerank_calls": 28,
  "avoided_rerank_calls": 172,
  "baseline_reranked_pairs": 10000,
  "selected_reranked_pairs": 1400,
  "baseline_query_embedding_calls": 200,
  "selected_query_embedding_calls": 65,
  "assumption": "Structural order BM25, dense, hybrid_rrf, hybrid_rerank; 50 rerank candidates; perfect oracle, zero decision cost"
}
```


## Ретроспективный выбор самой быстрой optimal strategy
Выбор по средней из двух сохранённых online длительностей для каждого query/strategy. Качество и длительности известны заранее; это оптимистичный offline расчет.


```json
{
  "hindsight_fastest_optimum_counts": {
    "bm25": 123,
    "dense": 42,
    "hybrid_rerank": 28,
    "hybrid_rrf": 7
  },
  "baseline_saved_ms_sum": 220296.863577,
  "selected_saved_ms_sum": 34895.394293,
  "saved_ms_sum": 185401.46928400002,
  "fraction_saved": 0.8415983154440005,
  "baseline_saved_mean_ms": 1101.4843178849999,
  "selected_saved_mean_ms": 174.47697146500002,
  "not_online_policy_latency": true,
  "limitation": "Per-query minimum over two historical call means selected with quality and timing hindsight; no router/probe/model-loading cost; not a measured deployable speedup"
}
```


## Фактически измеренная online latency этапа 3
Это отдельные вызовы фиксированных pipeline, 400 на стратегию. Новая online policy не измерялась.


| Стратегия | n | p50 ms | p95 ms |
| --- | --- | --- | --- |
| bm25 | 400 | 20.188 | 36.800 |
| dense | 400 | 30.040 | 36.028 |
| hybrid_rrf | 400 | 54.878 | 92.418 |
| hybrid_rerank | 400 | 1090.467 | 1305.487 |


## Ограничения
Неизвестные пары численно равны 0 только в исходном binary pilot; метрика может менять победителей после независимой разметки. Нулевые ties не означают answerability. Пул Top-5 не исчерпывает корпус. Категории эвристические; выводы подгрупп описательные. Ретроспективный выбор использует недоступные online qrels и шумные тайминги двух повторов; расходы выбора, загрузки и генерации не включены. Расходы компонентов не являются FLOPs/энергией. Этот анализ не меняет исходный протокол, baseline или научный HOLD.
