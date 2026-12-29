# Adaptive Depth Quality Oracle

| Dataset | Oracle | Quality | Pair saving | Mean depth | ΔFixed50 | ΔTrain-selected Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| A Train3061 | binary_oracle | 0.828782 | 0.722640 | 13.868017 | 0.048253 | 0.052620 |
| A Train3061 | depth_quality_oracle | 0.838100 | 0.941686 | 2.915714 | 0.057570 | 0.061937 |
| A Train3061 | per_query_preservation_0 | 0.831668 | 0.945051 | 2.747468 | 0.051138 | 0.055505 |
| A Train3061 | cost_relative_0 | 0.780584 | 0.980889 | 0.955570 | 0.000054 | 0.004421 |
| A Train3061 | cost_relative_0.01 | 0.772746 | 0.983012 | 0.849396 | -0.007783 | -0.003416 |
| A Validation745 | binary_oracle | 0.878687 | 0.720805 | 13.959732 | 0.047267 | 0.055114 |
| A Validation745 | depth_quality_oracle | 0.888679 | 0.943490 | 2.825503 | 0.057259 | 0.065105 |
| A Validation745 | per_query_preservation_0 | 0.882732 | 0.946040 | 2.697987 | 0.051312 | 0.059159 |
| A Validation745 | cost_relative_0 | 0.831482 | 0.981074 | 0.946309 | 0.000062 | 0.007909 |
| A Validation745 | cost_relative_0.01 | 0.823556 | 0.983221 | 0.838926 | -0.007865 | -0.000018 |
| FreshStack203 | binary_oracle | 0.283076 | 0.758621 | 12.068966 | 0.136031 | 0.107253 |
| FreshStack203 | depth_quality_oracle | 0.323495 | 0.832020 | 8.399015 | 0.176450 | 0.147672 |
| FreshStack203 | per_query_preservation_0 | 0.292647 | 0.878325 | 6.083744 | 0.145602 | 0.116824 |
| FreshStack203 | cost_relative_0 | 0.227914 | 1.000000 | 0.000000 | 0.080869 | 0.052091 |
| FreshStack203 | cost_relative_0.01 | 0.227914 | 1.000000 | 0.000000 | 0.080869 | 0.052091 |

A Train3061: N=3061, allzero=236, all equal=1795, nonmonotone=116, optimal ties=2659, smaller matches50=3016, smaller beats50=466, require50=45. Four-strategy historical Oracle=0.855267.

A Validation745: N=745, allzero=27, all equal=436, nonmonotone=28, optimal ties=640, smaller matches50=732, smaller beats50=116, require50=13. Four-strategy historical Oracle=0.901743.

FreshStack203: N=203, allzero=54, all equal=55, nonmonotone=75, optimal ties=96, smaller matches50=186, smaller beats50=117, require50=17. Four-strategy historical Oracle=0.340240.

Полные optimal sets — query_diagnostics.csv; минимальная оптимальная depth используется только как secondary cost-aware tie-break. У неё нет статуса объективно единственного класса. CI и group counts сохранены в summary.json/bootstrap.npz.
