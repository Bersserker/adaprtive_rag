# Графики для ВКР

| figure | meaning | data_source | recommended_chapter |
| --- | --- | --- | --- |
| architecture_fixed | Концептуальная архитектура | docs/thesis/PROTOCOL_FULL.md | Экспериментальная часть |
| architecture_raar | Концептуальная архитектура | docs/thesis/PROTOCOL_FULL.md | Экспериментальная часть |
| fixed_quality | Сохранённое качество на полном Train | stage4_4b/oof.npz | Экспериментальная часть |
| historical_query_only | Прежние limited-budget исследования; не новый model search | thesis/tables/historical_query_only.csv | Экспериментальная часть |
| oracle_gap | Теоретические quality bounds | stage4_4b/oof.npz | Экспериментальная часть |
| reranker_utility | Наблюдаемая utility reranker | stage4_4b/targets.csv | Экспериментальная часть |
| learned_frontier | OOF frontier; бюджеты могут отличаться из-за ties | stage4_4b/operating_points.csv | Экспериментальная часть |
| pairs_frontier | OOF frontier; бюджеты могут отличаться из-за ties | stage4_4b/operating_points.csv | Экспериментальная часть |
| delta_saving | OOF frontier; бюджеты могут отличаться из-за ties | stage4_4b/operating_points.csv | Экспериментальная часть |
| feature_ablation | Query-only / Retrieval-only / Combined | stage4_4b/comparison.csv | Экспериментальная часть |
| decision_breakdown | Фактические OOF решения | stage4_4b/comparison.csv | Экспериментальная часть |
| benefit_precision_recall | Диагностика, не quality utility | stage4_4b/precision_recall.csv | Экспериментальная часть |
| gain_prediction | Fold-specific score diagnostics | stage4_4b/predictions.csv | Экспериментальная часть |
| fold_stability | Development gate stability | stage4_4b/fold_comparison.csv | Экспериментальная часть |
| historical_latency_percentiles | Measured fixed timings4.4A only | stage4_4a/latency_summary.csv | Экспериментальная часть |
| historical_latency_distribution | Historical measured fixed latency | stage4_4a/latency_bootstrap.npz | Экспериментальная часть |

ВсеPNG300dpi+SVGвartifacts/thesis/figures/. НетграфиковнеизмеренногоRAARoverhead/online/energy. Historicallatencyотдельно4.4A300queries;остальныеquality3061Train. КонцептуальныеDAGнеизмерения.
