# Экономичный fixed comparator

Выбран только на Train по заранее заданному правилу minimum depth с retention≥99%: depth20. Validation/FreshStack не участвовали в выборе.

| Dataset | Train-selected depth | Retention | Fixed pair saving | Additional Oracle saving | Require50 | N |
| --- | --- | --- | --- | --- | --- | --- |
| A Train3061 | 20 | 0.994405 | 0.600000 | 0.383012 | 45 | 3061 |
| A Validation745 | 20 | 0.990562 | 0.600000 | 0.383221 | 13 | 745 |
| FreshStack203 | 20 | 1.195709 | 0.600000 | 0.400000 | 17 | 203 |

Observed best fixed depths в дополнительных cohort показаны отдельно в summary.json как post hoc; основной comparator не заменяется. Дополнительный reserve измеряется относительно этого сильного fixed, а не только дорогого50.
