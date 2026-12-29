# Организация экспериментальной части

Эксперименты разделены на quality headroom, ограниченное learning исследование,
внешний stress pilot и измерение фиксированной стоимости. Корпуса, cohorts,
источники labels и режимы оценки сохраняются отдельно; общая средняя по ним
не вычисляется. Текущая разработка использует Dataset A Train3061 и505 source
components со weak Source Anchor labels, включая225 all-zero@5 запросов.

В Stage4.4B переиспользованы точные5 outer×3 inner folds Stage4.3.2A.
Logistic Regression C=.1/1, Ridge α=1/10/100, HistGradientBoosting depth3/5 и100
iterations дают396 model fits и72 scaler fits. Старые24 A2 transforms
проверяются по Train membership и SHA. Все transforms, hyperparameter selection
и thresholds остаются внутри соответствующего Train fold.

Признаки берутся из сохранённых Top10 BM25/Dense/RRF и разрешённых frozen query
представлений. Нового retrieval/encoder/reranker/LLM для features не требуется.
Primary C заранее определена как formal inner selector. По true outer OOF
проверяются средняя потеря≤.01, calls saving≥30% и fold stability. Gate FAIL
не разрешает следующий benchmark и не инициирует дополнительный model search.

Статистика: paired source-component bootstrap2000, seed42; Holm family5.
Интервалы условны относительно сохранённых OOF и не включают refit/tuning внутри
каждого bootstrap. Исторический Frozen Primary in-sample отделён от честного
A0 OOF. Полные equations и критерии: PROTOCOL_FULL.md; результаты: RESULTS_FULL.md.

Stage4.4C не запущен. Прежний fixed benchmark4.4A на Train300 показывается
только как историческое реальное измерение, а не latency новой RAAR. Test и
другие reserved data не открывались; independent evaluation остаётся проектом.
