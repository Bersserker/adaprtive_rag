# Результаты для текста ВКР

{{TABLE}}

Primary C имеет nDCG@5=0,775218 против Fixed0,780530: Δ=−0,005312,
paired95%CI[−0,009290;−0,001454]. Экономия OOF calls19,67%,
CI[16,63%;22,67%], меньше требуемых30%. В трёх folds выбрано Always RUN;
на полном Train final-inner procedure также вернулась к Always RUN.

602 OOF skips и30100 pairs — cost proxy, не измеренная экономия GPU новой
системы. Random при тех же2459 calls имеет0,763276 описательно. Binary Oracle
0,828782 — недостижимая online граница с доступом к ground truth.

Новые adaptive mean/p50/p95/throughput/overhead/resource savings не измерены:
gate запретил Stage4.4C. H1 не подтверждена; H2 независимо не проверена.
Численное попадание quality в exploratory допуск не доказывает non-inferiority.
Показатели разных cohorts и in-sample/OOF не смешиваются. См. RESULTS_FULL.md.
