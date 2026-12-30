# Обоснование успешности Oracle-эксперимента

30 декабря 2026. **SUCCESS / GO — зарегистрированный exploratory feasibility gate; не подтверждение H2.**

Проверяемый объект — резерв управления depth0/5/10/20/50 после общего BM25/Dense/RRF candidate generation, а не качество уже обученного depth controller. Правило заранее зафиксировано в [полном протоколе, §16](../depth/ORACLE_DEPTH_PROTOCOL_FULL.md), exact registration — [registration.json](../../artifacts/stage4_6/plans/registration.json). Исходный протокол не менялся; отдельно согласованная compatibility amendment сохранена вместе с первым failure log.

| Критерий | Dataset/cohort/N | Comparator | Единицы | Зарегистрированное требование | Фактический результат | Статус | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Observed retention | A/Train/3061 | Fixed50 | % | ≥99 | 99,4405 | PASS screen | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| Fixed pair saving | A/Train/3061 | Fixed50 | % пар | ≥30 | 60 | PASS | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| Observed fixed latency reduction | A/matched Train/300 | Fixed50 strict-compatible batch1 | % mean ms | ≥20 | 58,6908 | PASS | [comparisons.csv](../../artifacts/stage4_6/benchmark_original/comparisons.csv) |
| Additional Oracle reserve99% | A/Train/3061 | Fixed20, denominator Fixed50 | п.п. пар к Full50 | ≥10 | 38,3012 | PASS hindsight | [decision_gate.json](../../artifacts/stage4_6/decision_gate.json) |
| Own runtime compatibility | A/matched Train/300 | New quality replay | queries | Все 300 | 300/300 | PASS | [compatibility.json](../../artifacts/stage4_6/benchmark_original/compatibility.json) |


Конъюнкция этих условий даёт GO, как в сохранённом [decision_gate.json](../../artifacts/stage4_6/decision_gate.json). Новый отчёт проверяет то же правило; новые критерии H2 не подставляются вместо него.

Fixed20 выбран только на Train по minimum-depth observed retention≥99%; Valid/FreshStack не участвовали в выборе. На Train3061 quality0,776163 против 0,780530, Δ−0,004367,95% ДИ[−0,007770;−0,001147]. Это допустимое наблюдаемое снижение по feasibility screen, а не «полное сохранение качества». Retention CI[0,9899996223;0,9985330700] не доказывает NI99%.

Runtime measured на другом, matched Train300: mean487,308072 против 1179,659558 мс, снижение 58,6908%,95% ДИ[58,2901%;59,0855%]; p95631,360144 против 1440,208141 мс. Это фактический результат fixed-depth optimization. Quality этого же 300 cohort опубликовано отдельно в [matched_train300.csv](data/matched_train300.csv).

Full50 budget153050pairs; Fixed20 budget61220; mean-quality Oracle99%2600. Поэтому saving98,3012% к Full50 и дополнительный reserve38,3012 п.п. к Fixed20 в знаменателе Full50. Эквивалентное сокращение remaining Fixed20 pairs95,7530% имеет другой знаменатель и не является процентом ускорения.

Сохранённые pair DP frontier/tracebacks имеют статус OPTIMAL_EXACT_DP_FLOAT64; bounds и numerical checks подтверждают discrete optimum в данном action pool. Реальный availability этих labels online не предполагается. Mean constraint допускает 420 harmed queries, поэтому Oracle99% не является per-query safety policy.

**Разделение выводов.** Инженерная реализуемость fixed depth подтверждена; теоретический дополнительный reserve установлен; дальнейшая разработка научно обоснована. Learnability, online adaptive overhead, независимая NI и эффективность обученного controller не проверены. Отрицательный RAAR gate4.4B остаётся FAIL. H1 не подтверждена; H2 требует независимого эксперимента.

Ограничения: weak anchors, unknown gain0 только при scoring, неполное pooling, lack historical Top50 A, journaled compatibility deviations, FP16/batch sensitivity, одна GPU/warm regime, раскрытые development replicas и FreshStack provenance blocker. Все 300 новых timing queries совместимы со своим replay; старые strict298 сюда не относятся.

**Итог: SUCCESS / GO только для обсуждения отдельного исследования. Automatic Production HOLD, Test/Audit/Calibration закрыты, Stage4.6C не разрешена этим статусом и не выполнялась.**
