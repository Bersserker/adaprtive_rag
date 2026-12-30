# Индекс рисунков и таблиц

Все numerical figures построены по сохранённым результатам. PNG имеют 300dpi, SVG сохраняют текст. Conceptual-схемы не являются новыми экспериментальными наблюдениями. Номера являются локальными номерами комплекта; при переносе в ВКР требуется общая перенумерация.

| № | Название и файлы | Dataset / cohort / N | Comparator / metric / units | Источник данных | Описание и место в ВКР |
| --- | --- | --- | --- | --- | --- |
| 1 | История исследования: [PNG](figures/01_history.png), [SVG](figures/01_history.svg) | История проекта; N неприменимо | Концептуальная chronology; не метрика | `Сохранённые протоколы 3–4.6; авторский синтез` | Хронология без причинного утверждения; глава 4 полного отчёта |
| 2 | Исходные Oracle: сопоставимый Train: [PNG](figures/02_original_oracles.png), [SVG](figures/02_original_oracles.svg) | A / Train / 3061 | Fixed50; nDCG5,0–1 | `artifacts/stage4_6/train/historical_pool_comparison.csv` | Разные action pools не вложены; historical quality; глава 3 полного отчёта |
| 3 | Quality improvements: grouped OOF: [PNG](figures/03_query_only.png), [SVG](figures/03_query_only.svg) | A / Train OOF / 3061 | Fixed50; ΔnDCG5,0–1 / pointwiseCI | `artifacts/stage4_3_2a/comparison.csv; artifacts/stage4_3_2a/statistics.json; artifacts/stage4_3_2b/comparison.csv; artifacts/stage4_3_2b/statistics.json; artifacts/stage4_3_3/comparison.csv; artifacts/stage4_3_3/statistics.json` | P2 содержит retrieval probe; не query-only. CIs не simultaneous; глава 4 полного отчёта |
| 4 | Полезность полного reranking: [PNG](figures/04_utility.png), [SVG](figures/04_utility.svg) | A / Train / 3061 | RRF vs Full50; число запросов | `artifacts/stage4_6/train/quality_matrix.csv` | Все запросы сохранены, включая binary all-zero; глава 5 полного отчёта |
| 5 | Глубина и качество; Train3061: [PNG](figures/05_depth_quality.png), [SVG](figures/05_depth_quality.svg) | A / Train / 3061 | Fixed50; nDCG5,0–1 | `artifacts/stage4_6/train/fixed_quality.csv` | Реконструированное качество, weak labels; глава 9 полного отчёта |
| 6 | Глубина и retention; Train3061: [PNG](figures/06_depth_retention.png), [SVG](figures/06_depth_retention.svg) | A / Train / 3061 | Fixed50; retention, доля | `artifacts/stage4_6/train/fixed_quality.csv` | Реконструированное качество, weak labels; глава 9 полного отчёта |
| 7 | Глубина и measured mean latency: [PNG](figures/07_depth_mean_latency.png), [SVG](figures/07_depth_mean_latency.svg) | A / matched Train / 300×3 | Fixed50 batch1; mean ms | `artifacts/stage4_6/benchmark_original/raw_timing_resources.csv` | Train300; 3 повтора; batch1; квантиль по 900 наблюдениям/depth; глава 10 полного отчёта |
| 8 | Глубина и measured p95 latency: [PNG](figures/08_depth_p95_latency.png), [SVG](figures/08_depth_p95_latency.svg) | A / matched Train / 300×3 | Fixed50 batch1; p95 ms | `artifacts/stage4_6/benchmark_original/raw_timing_resources.csv` | Train300; 3 повтора; batch1; квантиль по 900 наблюдениям/depth; глава 10 полного отчёта |
| 9 | Переносимость depth–quality: [PNG](figures/09_dataset_comparison.png), [SVG](figures/09_dataset_comparison.svg) | A Train3061 / Validation745; FreshStack203 | Within-cohort Fixed50; nDCG5,0–1 | `artifacts/stage4_6/{train,validation,freshstack}/fixed_quality.csv` | Раздельные панели; не причинное сравнение; глава 11 полного отчёта |
| 10 | Минимальные preserving depths: [PNG](figures/10_minimum_depth.png), [SVG](figures/10_minimum_depth.svg) | A / Train / 3061 | Per-query Qk≥Q50; запросы | `artifacts/stage4_6/train/query_diagnostics.csv` | Не классификация реальной сложности запросов; глава 9 полного отчёта |
| 11 | Budget-Constrained Oracle frontier: [PNG](figures/11_budget_frontier.png), [SVG](figures/11_budget_frontier.svg) | A Train3061 / Validation745; FreshStack203 | Full50 pairs; budget fraction / nDCG5 | `artifacts/stage4_6/{train,validation,freshstack}/pair_budget_oracle.csv` | Линии соединяют наблюдаемые точки; не новая оптимизация; глава 7 полного отчёта |
| 12 | Quality-Constrained Cost Oracle; Train3061: [PNG](figures/12_quality_cost.png), [SVG](figures/12_quality_cost.svg) | A / Train / 3061 | Fixed50; target nDCG5 / total pairs | `artifacts/stage4_6/train/quality_constraints.csv` | Hindsight minimum cost; mean constraint допускает individual harm; глава 7 полного отчёта |
| 13 | Fixed50, Fixed20 и hindsight Oracle: [PNG](figures/13_fixed_vs_oracle.png), [SVG](figures/13_fixed_vs_oracle.svg) | A / Train / 3061 | Fixed50; nDCG5 / pairs, разные panels | `artifacts/stage4_6/train/policy_summary.csv` | Не measured adaptive latency и не mixed-cohort quality–runtime; глава 9 полного отчёта |
| 14 | Потенциальная экономия при mean-quality loss; Train3061: [PNG](figures/14_margin_saving.png), [SVG](figures/14_margin_saving.svg) | A / Train / 3061 | Fixed50; относительный loss% / pair saving% | `artifacts/stage4_6/train/quality_constraints.csv` | Relative margin sensitivity; не утверждённые NI margins; глава 9 полного отчёта |
| 15 | Предлагаемая архитектура; НЕ РЕАЛИЗОВАНА: [PNG](figures/15_architecture.png), [SVG](figures/15_architecture.svg) | Будущая система; N неприменимо | Static ИЛИ Progressive; conceptual | `Авторский PROPOSED synthesis; без numerical experiment` | Альтернативные архитектуры, не последовательные контроллеры; глава 14 полного отчёта |
| 16 | Переход Oracle → контроллер; только proposal: [PNG](figures/16_oracle_to_controller.png), [SVG](figures/16_oracle_to_controller.svg) | Будущее исследование; N TBD | Fixed20 proposed; conceptual | `Авторский PROPOSED synthesis; без numerical experiment` | Концептуальная схема, не измеренная система; глава 15 полного отчёта |

## Таблицы

| № | Таблица / место | Dataset / cohort / N | Comparator / metric / units | Источник |
| --- | --- | --- | --- | --- |
| 1 | Historical quality, глава4 | A / Train OOF / 3061 | Fixed50; nDCG5/Δ,0–1 /CI/Holm | artifacts/stage4_3_2{a,b}/comparison.csv; stage4_3_3/comparison.csv; statistics.json |
| 2 | Historical classification/regression, глава4 | A / Validation / 745 | Fixed rerank; nDCG5,0–1 / ΔCI/Holm | artifacts/stage4_1/metrics.json |
| 3 | Fixed depths, глава9 | A / Train / 3061 | Fixed50; nDCG/Recall/MRR,0–1; retention/saving% | artifacts/stage4_6/train/fixed_quality.csv |
| 4 | Fixed depths, глава9 | A / Validation / 745 | Fixed50; те же метрики | artifacts/stage4_6/validation/fixed_quality.csv |
| 5 | Fixed depths, глава9 | FreshStack / development / 203 | Fixed50 historical, Fixed0 strong; те же метрики | artifacts/stage4_6/freshstack/fixed_quality.csv |
| 6 | Oracle summary, глава9 | A / Train / 3061 | Fixed50; quality0–1/pairs/depth/saving%/harm | artifacts/stage4_6/train/policy_summary.csv |
| 7 | Quality margins, глава9 | A / Train / 3061 | Fixed50; relative loss% / nDCG5 / pairs / harm | artifacts/stage4_6/train/quality_constraints.csv |
| 8 | Fixed latency, глава10 | A / matched Train / 300×3 | Fixed50 batch1; mean/p50/p95/p99 ms | artifacts/stage4_6/benchmark_original/raw_timing_resources.csv |
| 9 | Matched quality–latency, глава10 | A / matched Train / 300 | Fixed50; nDCG5,0–1 / mean,p95 ms | data/matched_train300.csv |
| 10 | Registered gate, глава12 / SUCCESS | A / Train3061 quality; Train300 timing | Fixed50/Fixed20; retention%, pairs%, latency%, reserve pp | artifacts/stage4_6/decision_gate.json / protocols |
| 11 | Proposed H2 criteria, глава13 / HYPOTHESIS | Будущая independent / N TBD | Fixed20 primary, Full50 secondary; proposed%, safetyTBD | Проект, требует согласования |
| 12 | Главные результаты, executive summary | A / Train3061 и matched300 отдельно | Fixed50; nDCG5,0–1/pairs%/latency ms | policy_summary.csv / raw_timing_resources.csv |

Канонические ссылки на источники находятся в scientific claims CSV и SHA manifest. Рисунок11 показывает только исходные registered grid points; соединяющие линии не обозначают новый расчёт плотной frontier. Рисунки7/8 — measured fixed runtime,2–6/9–14 — reconstructed quality / hindsight / proxy,1/15/16 — conceptual. Материалы не утверждают measured adaptive savings.
