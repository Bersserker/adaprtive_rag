# Следующий шаг

**GO для исследования Adaptive Depth Reranking.**

RQ1. Влияние глубины не предполагается монотонным: на Train 116/3061 запросов имеют и рост, и падение при соседних увеличениях depth. Полные cohort-wise means приведены в Fixed report.

RQ2. Минимальный fixed depth по зарегистрированному Train99% screen — 20; правило не перенастраивалось на replication.

RQ3. На Train для exact per-query preservation нужен50 у 45/3061 запросов, условно по weak labels.

RQ4. Exact mean-quality preservation saving=98.09%; per-query preservation saving=94.51%. Это разные ограничения.

RQ5. При99% retention дополнительный reserve против экономичного fixed=38.30%; заранее заданный порог10п.п. достигнут.

RQ6. Real fixed mean latency saving выбранной depth=58.69%; совместный all300 analysis ALLOWED_ALL300. Снижение pairs само по себе не доказывает линейное ускорение.

RQ7. Самый быстрый eligible batch=1. Полные измерения и несовместимости доступны отдельно; batch и depth effects разделены.

RQ8. Validation/FreshStack — только exploratory replication уже выбранных действий/comparator; отдельные quality/retention tables не смешивают qrel conventions и не образуют общий mean.

RQ9. Итоговый gate=GO. Он оценивает feasibility reserve, но не learnability. Новое исследование controller требует отдельного решения; обучение не инициировано.

Даже при GO следующий этап должен отдельно определить доступные inference features, ограниченный model budget, честные group folds и safety/utility criteria. Нельзя использовать Oracle scores как runtime features. H2 margin требует независимого обоснования и ещё закрытой независимой оценки; H1 не ослабляется. При NO-GO следует сохранить отрицательный результат и рассмотреть простую fixed-depth optimization вместо controller. При INCONCLUSIVE сначала устраняется конкретный compatibility/evidence blocker, не выполняется новый широкий model search.
