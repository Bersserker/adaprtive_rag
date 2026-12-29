# Контроль batching

20 disjoint development queries, Fixed50, три повтора, batches1/4/8/16. Выбор без relevance labels. Eligibility требует полных60 cells, identical candidate/ranking IDs и allclose scores 1e-5.

| Batch | Successful | OOM | Not run after OOM/failure | Mean ms | Eligible | Deviations |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 60 | 0 | 0 | 1122.491489 | True | 0 |
| 4 | 60 | 0 | 0 | 1315.419864 | False | 60 |
| 8 | 60 | 0 | 0 | 1433.167008 | False | 60 |
| 16 | 60 | 0 | 0 | 1458.743746 | False | 60 |

Выбран batch1. minimum control mean latency among strict rank/score-compatible complete batches; labels unavailable.

Если выбран1, исходные4500 служат обоим regimes; повторов для новой красивой оценки нет. Для выбранного>1 отдельные4500 сохраняются в benchmark_optimized. Несовместимый быстрый batch не заменяет Fixed50 comparator. Все scores/ranks и failures сохранены, включая неизвестную причину numerical batch dependence.
