# Stage 4.6A/B — краткий протокол Oracle глубины

Статус: регистрация до новых scoring/quality outcomes. Дата: 29 декабря 2026.

Проверяем инженерный и теоретический резерв управления глубиной cross-encoder
reranking, а не обучаем controller. H1 (+0.02 nDCG@5, положительная нижняя CI,
p95 ≤1.2 Fixed) неизменна. H2 о сохранении качества при снижении затрат остаётся
отдельной гипотезой; текущая работа exploratory и её не подтверждает.

Основной cohort — Dataset A Train3061 / 505 source components. Раскрытые
Validation745 и FreshStack LangChain203 — дополнительные репликации без настройки.
Original Test, Audit, Calibration, Production graded qrels и другие домены закрыты.
Нет новых judgments, LLM/LM Studio, fine-tuning, router fit, downloads или push.

Действия ровно 0/5/10/20/50. Неизменные BGE-M3, BGE-reranker-v2-m3, corpus/chunks,
BM25 и Dense Top50, RRF60. Rerank только первых k исходных RRF candidates;
сортировка по raw logit descending, затем chunk ID ascending. Остальной список
дополняется в RRF порядке. Возвращаются Top10 и context5. Depth0 — RRF,
depth50 — первоначальный полный reranker. Подробный контракт и SHA — в полном
протоколе и registration.json.

Dataset A хранит только Top10: нужен один минимальный full50 replay на запрос,
затем smaller-depth quality reconstruct из pointwise scores. FreshStack хранит
полные Top50 и scores: используем их после реального compatibility smoke.
Compatibility sample label-blind: seed42 permutation sorted IDs, Train10,
Validation5, FreshStack5; на каждом реально score prefixes5/10/20/50. Разделяем
replayed/reconstructed quality и measured fixed runtime. Дубликат FreshStack
с конфликтом текстовой версии не исправляем. Если он входит в candidates,
затронутый cohort блокируется без молчаливого изменения membership.

Primary — mean binary nDCG@5, дополнительно nDCG10, Recall1/3/5/10, MRR5,
Success5, unknown coverage. Source Anchor — weak binary positives, unjudged имеют
числовой gain0 только при оценке. FreshStack — прежние derived published binary
qrels, explicit0 и unknown различаются. Все all-zero@5 и ties сохраняются.

Основные Oracle: max quality с полным оптимальным множеством и secondary
minimum-depth tie-break; минимальная per-query depth без потери Q50; exact
multiple-choice pair-budget maximum; minimum pairs under mean quality constraint.
Pair budgets: 0/10/20/30/40/50/60/75/90/100%; relative losses:
0/.5/1/2/3/5%; absolute losses: 0/.005/.01/.02. Это sensitivities, не NI margins.
Точный DP использует целые units5pairs и сохраняет traceback. Ни Oracle labels,
ни per-query hindsight решения не объявляются готовой адаптивной системой.

Comparator: среди fixed0/5/10/20/50 выбирается минимальная depth с observed
Train retention≥99%; это заранее заданное exploratory правило. Для replication
используется та же выбранная depth. Random controls seeds42–46 и соседние fixed
mixtures сопоставляются по ожидаемому/фактическому pair budget без выбора seeds.

Runtime: прежний label-blind Train300, 3повтора×5depths =4500 новых warm-query
запусков с random seed42; отдельные20×5 warmup. RTX3060Laptop6GiB, CPU/BLAS4,
CUDAFP16, pair batch1, original max8192, resident models/indexes, без query result
или embedding cache. Полный query-to-context latency измеряется напрямую.
Batch control:20 прежних disjoint warmup queries×4batches(1/4/8/16)×3=240;
выбирается fastest complete strict-compatible batch без labels. OOM сохраняется,
этот batch останавливается; другие продолжаются. Для нового eligible batch —
отдельный benchmark300×5×3, иначе batch1 benchmark служит обеим ссылкам.

CI: paired source-component bootstrap2000seed42 для A; query bootstrap для
FreshStack при отсутствии сертифицированных групп. Repeats остаются вместе.
Primary quality Holm family:4 non50 fixed−50 и DepthOracle−50, отдельно по cohort.
Runtime family:4 fixeddepth−50 для каждого batch. CIs exploratory pointwise.

Gate, зафиксированный до расчётов: fixed-depth полезен, если Train retention≥99%,
pair saving≥30% и measured mean latency saving≥20% при сопоставимости. Adaptive
reserve достаточен, если mean-quality constrained Oracle при99% retention
дополнительно экономит≥10 процентных пунктов baseline50 pairs против Train-selected
экономичного Fixed. 10п.п. — инженерный экран против сложности нового controller,
а не выбранный по frontier результат и не оценка learnability. При невозможности
проверить compatibility/latency — INCONCLUSIVE. GO означает только основание
обсудить отдельное исследование; Stage4.6C не запускается.
