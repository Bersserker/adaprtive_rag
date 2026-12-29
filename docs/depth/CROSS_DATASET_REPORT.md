# Exploratory replication без усреднения cohorts

| Dataset | Train-selected depth | Retention | Fixed pair saving | Additional Oracle saving | Require50 | N |
| --- | --- | --- | --- | --- | --- | --- |
| A Train3061 | 20 | 0.994405 | 0.600000 | 0.383012 | 45 | 3061 |
| A Validation745 | 20 | 0.990562 | 0.600000 | 0.383221 | 13 | 745 |
| FreshStack203 | 20 | 1.195709 | 0.600000 | 0.400000 | 17 | 203 |

| Dataset | Observed best fixed depth (post hoc) | Oracle Δ vs Train-selected fixed, equal pair budget | Conditional 95%CI |
| --- | --- | --- | --- |
| A Train3061 | 50 | 0.061937 | [0.0557155529093607, 0.06862170291785843] |
| A Validation745 | 50 | 0.065105 | [0.0491770920807354, 0.08194787779963748] |
| FreshStack203 | 0 | 0.147672 | [0.12029499923364655, 0.17572136881156458] |

A Train3061: N=3061, allzero=236, all equal=1795, nonmonotone=116, optimal ties=2659, smaller matches50=3016, smaller beats50=466, require50=45. Four-strategy historical Oracle=0.855267.

A Validation745: N=745, allzero=27, all equal=436, nonmonotone=28, optimal ties=640, smaller matches50=732, smaller beats50=116, require50=13. Four-strategy historical Oracle=0.901743.

FreshStack203: N=203, allzero=54, all equal=55, nonmonotone=75, optimal ties=96, smaller matches50=186, smaller beats50=117, require50=17. Four-strategy historical Oracle=0.340240.

Различаются корпуса, распределения запросов, qrel provenance и полнота judgment pools. Различия не являются причинным эффектом домена. FreshStack query bootstrap не устраняет возможную зависимость StackOverflow вопросов. Conflicting duplicate ID отсутствует в используемых candidates; indirect index/version uncertainty не устранена.
