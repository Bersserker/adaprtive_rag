# Stage 4.6A/B — полный frozen Oracle depth protocol

## 1. Цель, вопросы и авторизация

Исследование глубины reranking отвечает RQ1–RQ9 задания пользователя: влияние
глубины на quality; минимальная экономичная fixed depth; необходимость 50;
mean-quality cost reserve; дополнительная польза персонализации; соответствие
pairs и latency; batching; перенос закономерностей; обоснованность нового controller.
Это конечный exploratory эксперимент, разрешённый отдельно от отрицательного
RAAR gate4.4B. Нового обучения нет. H1 и её +.02/CI/p95 критерии неизменны;
H2 не получает confirmatory margin из этих данных. Нет independent final evaluation.

## 2. Cohorts и relevance

Train3061 /505source components — primary; Validation745 — раскрытая exploratory
replication; FreshStack LangChain203 — раскрытая external development replication.
Membership берётся исключительно из stage4_1/datasets/{train,validation}.jsonl и
stage4_2b_freshstack/data/inference_queries.jsonl. Никаких остальных split IDs.
Source Anchor qrels только из существующего dev_v1 с фильтром membership;
positive relevance1, бинарный gain1. Отсутствие пары — unknown, а не экспертный 0.
FreshStack использует прежние binary_query_qrels: positive union и explicit negative,
не новую nugget интерпретацию. Unknown numerical gain0 только при scoring, coverage
явно сохраняется. Binary IDCG строится по всем известным positives, а не retrieved
subset. Отсутствие positive IDCG — blocker, не нулевая импутация. All-zero retrieved
outcomes, ties, сложные запросы сохраняются. Метрики разных cohort не усредняются.

## 3. Frozen retrieval contract

Существующий configs/retrieval/bge_m3.json, reviewed model manifest и исходники
core/adapters хешируются до scoring. BGE-M3 revision
5617a9f61b028005a4858fdac845db406aefb181; reranker revision
953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e. Нормализованный CLS1024, exact cosine,
BM25 technical tokenizer/k1=1.5/b=.75, backend depths50, RRF constant60,
rerank candidate cap50, max lengths8192, CUDA FP16, deterministic torch seed42.
Index/cache descriptors должны соответствовать оригиналу; повторная индексация
не разрешена. Auto device в конфиге сохраняется для cache identity; worker требует
реальный CUDA FP16 и отказывается от fallback. Model loading вне query timer.

## 4. Actions и ranking

Grid ровно {0,5,10,20,50}. Получить полный ordered RRF candidates50. Для depth k
score первые min(k,Nc) query-document pairs. Prefix сортируется (-raw_logit,ID),
затем untouched suffix в оригинальном RRF порядке. ReturnTop10, contextfirst5.
Pairs=min(k,Nc), calls=1 если pairs>0, иначе 0. Это приоритет prefix, а не смешение
logit и RRF score в общей сортировке. Все IDs уникальны. K0 не вызывает reranker.
K50 воспроизводит original rerank contract, когда Nc50. Не менять candidate
universe, chunking, preprocessing, IDs, model, retrieval metric или RRF.

## 5. Inventory и минимальный replay

До новых outcomes inventory проверяет все архивные записи и размеры, множества,
score/tie reconstructability и corpus snapshot hashes. Dataset A Top10 НЕ является
полным 50 архивом. Для A нужен один реальный full50 candidate/scoring replay на
каждый из 3806 запросов; все smaller depths восстанавливаются по точным prefix IDs
и pointwise scores. Один query embedding на replay; это не timing benchmark.
FreshStack complete50 позволяет реконструкцию без новой retrieval индексации.
Corpus text hashes сохраняются per candidate, конфиг/модели/corpus ревизии в
registration/run manifests. Full score ranking должен воспроизводить archive
с tie policy. Нет придумывания scores/ranks и использования Top10 за Top50.

## 6. FreshStack provenance

FS-TEXT-VERSION-PROVENANCE-001 сохраняется: ID с двумя текстовыми версиями не
исправляется, последняя версия не объявляется доказанно истинной. Inventory заново
проверяет все candidates и reranked lists. Если конфликтующий ID встречается,
никакой затронутой оценки; entire cohort блокируется до решения о membership.
Если не встречается, reconstruction использует original snapshot/IDs; ограничение
неоднозначности provenance сохраняется и не превращает qrels в expert gold.
Косвенное историческое влияние индекса этим экспериментом не снимается.

## 7. Compatibility, failures и допустимые deviations

Выбор до scoring: sortedIDs default_rng42 permutation, Train10/Validation5/FS5.
Каждый sample имеет actual batch1 prefix scoring5/10/20/50 и сравнение с full50
scores (atol=rtol1e-5), final IDs/order exact. Свой smoke, не прежний strict298.
Каждый A replay сравнивает historical endpoint Top10 ID sequence. Score-only
numeric differences логируются; при неизменных IDs это не меняет quality.
ID перестановка допустима только при точном равенстве sequence text hashes;
она сохраняется как ID-level deviation, а numerical qrel metric equality проверяет
analysis. Любое несовпадение endpoint quality или nonidentical text — blocker,
исторические rankings не заменяются. После просмотра результатов нельзя расширять
эти допуски без отдельного amendment/согласования.

Pointwise smoke failure блокирует reconstruction; нет автоматической смены scoring.
Failed runtime cell сохраняется без 0/исключения/повтора, блокирует scientific main
runtime analysis. Checkpoints успешных cells пропускаются при resume; exclusive
lock, новая warmup session журналируется. Main runtime candidate/rank сравнивается
с новым quality replay. Все 300 сохраняются; при хоть одном несовпадении joint
quality–latency cohort блокируется целиком, subset не выбирается автоматически.
Mean fixed latency all300 может быть описана отдельно. Изменение cohort требует
согласования. Исторический strict298 не наследуется. Новые outcomes никогда не
перезаписывают прежние quality/ranking/timing matrices.

## 8. Quality matrix

Q[q,k] и дополнительные метрики: nDCG5/10, Recall1/3/5/10, MRR5, Success5.
DCG=sum(positive/log2(rank+1)); IDCG discount sum до min(k,totalpositive).
Primary nDCG5. Delta(k)=mean(Qk−Q50); Retention=mean(Qk)/mean(Q50), undefined
при denominator0. PairSaving=1−sum(pairs_k)/sum(pairs50). Mean pairs, utility
beneficial/harmful/neutral threshold1e-12; substantial loss=.05absolute exploratory.
Сохраняются distribution и counts nonmonotone adjacent changes, all equal,
smaller-depth better50. Depth5 переставляет только Top5, поэтому nDCG5 может
меняться, хотя Recall5/Success5 сохраняются; это важная structural sanity check.

## 9. Quality Oracle и exact preservation

Odepth(q)=max Qk(q). Полное max set сохраняется с tol1e-12 только для ties,
secondary action минимальная depth. All-zero не считается безопасным запросом.
Binary Oracle использует ровно {0,50}; FourStrategy использует прежние S1–S4
quality на том же cohort; сравнивается только при endpoint compatibility.
Per-query preservation=min{k:Qk≥Q50−tol}; tol=1e-12 для observedexact;
exploratory absolute tolerances0/.005/.01/.02/.05. Реальное observeddegradation
считается отдельно (>1e-12), включая sensitivity-selected routes. Equal nDCG
не доказывает одинаковую семантику контекста. Mean cost Oracle может компенсировать
per-query losses чужими gains; counts и grossgain/loss раскрываются.

## 10. Exact pair optimizer и доказательство

Для обычных полных списков costs0/5/10/20/50 — integers units5. При коротких списках
использовать actual costs и unit=gcd всех costs (не предполагать неизменно 50).
Multiple-choice knapsack DP: D_i[b]=max_j(D_{i−1}[b−c_ij]+Q_ij), D_0[0]=0,
недостижимые состояния−inf. Каждое решение выбирает ровноодно действие/query.
Хранить backpointer каждого i,b; перед mincost выбором использовать exact-cost
states; для ≤budget выбрать argmax среди допустимых states и минимальный cost
при equal numerical objective. Floating error tolerance1e-10 в verifier не является
изменением relevance или ослаблением budget. Recurrence исчерпывает все выборы
индукцией, поэтому это exact combinatorial optimization, не Lagrangian heuristic.
Полные bounds совпадают с достигнутым objective (с floating arithmetic caveat).
До real run optimizer проверяется brute-force на малых syntheticfixtures.

Budgets floor(b×sumcost50), b0/.1/.2/.3/.4/.5/.6/.75/.9/1. Threshold cost tasks:
минимальный достижимый b с D_N[b]≥N×target; relativetarget=(1−eps)meanQ50,
eps0/.005/.01/.02/.03/.05; absolutetarget=meanQ50−eps, eps0/.005/.01/.02.
Сохранить allocations, feasibility, actualpairs, depthhistogram, quality, regret.
Никогда не выдавать превышение budget за feasible. Unconstrained endpoint может
стоить меньше Fixed50 и иметь выше quality. Frontier оптимальная неубывающая.

## 11. Сильные baselines и Train-only comparator

Пять fixed depths плюс BinaryOracle. Label-blind seeds42–46, без выбора quality:
для budget между соседними depths L,H задавать mixing fraction (B/N−L)/(H−L),
выбирать floor(fraction×N) запросов по seed permutation для H, остальных L.
Expected count по rounded fraction и realized count сохраняются отдельно;
analytical expected quality=(1−fraction_realized)meanQL+fraction_realizedmeanQH.
При actual short candidates budget проверяется, нарушение не скрывается.
Для Oracleactualbudget дополнительно такие же смеси. Uniform five-depth random
reference с cost и 5seeds — отдельный descriptivecontrol.

Основной экономичный fixed comparator выбирается ТОЛЬКО Train: минимальная depth,
meanquality≥.99×meanFixed50. Если только 50 подходит — comparator50. Replication
не меняет его. Posthoc observed bestfixed для других cohort маркируется отдельно.
99% — exploratory retention screen, не externallyjustifiedNI margin.

## 12. Measured fixed-depth benchmark

Те же 300 label-blind query IDs из Stage4.4A и отдельные 20warmupIDs. Main4500=
300×5×3, default_rng42 shuffledCartesian entries зафиксированы samples.json.
Перед каждой session20×5warmup. Originalpair batch1, request batch1, CPU/BLAS4,
CUDA FP16, same configuration, resident models/indexes. Original query/result cache
не используется; каждый timed execute включает query tokenization/embedding,
Dense/BM25/RRF, prefixreranktokenization/inference/finalrank/contextIDs.
CUDA sync до/после perf_counter_ns; serialization/resourcesampling вне interval.
Ресурсы: perquery peakallocated/reservedVRAM, processRSShighwater, processCPUtime.
Это не система одновременных запросов; load/clocks/power наблюдаются, не фиксируются.
Energy, throughput и pureGPUtime NOT_MEASURED: нет надёжного отдельного прибора/
инструментирования mainpath. Pairtokens NOT_MEASURED в main: дополнительная
токенизация меняла бы исполнение. Отсутствующие показатели не оцениваются по pairs.
Среднее/p50/p90/p95/p99/std/min/max считаются напрямую по 3N observations;
query means — дополнительнаясводка. Repeats не независимые query samples.

## 13. Batch optimization control

Точный grid1/4/8/16. Controldisjoint20warmupqueries×4×3=240actualFixed50 executions,
shuffledCartesianseed42. Основной originalwarmup также прогревает модели. Labels
не доступны worker. Complete60cells/batch, candidate/rankingIDexact и score allclose
1e-5 с batch1 — eligibility. Минимальный controlmean latency среди eligible; ties меньший
batch. OOM сохраняется, остаток batch пропускается со statusnotrun_dueOOM, CUDAcache
очищается; ошибка не маскируется successful execution. Unexpectedfailure — stop.
Если selectedbatch>1 — separate4500fixeddepthmain и 20×5warmup; если selected1,
исходные 4500 служат обоим regimes, безповторов ради лучшейцифры. Быстрыйно
несовместимый batch не strongestvalidbaseline. Результаты всех batches сохраняются,
включая ranking/scoredeviations. Глубина и batching эффекты не смешиваются.

## 14. Quality–latency Oracle

Только all300matchedcompatible IDs иих qualityrows для каждого batch отдельно.
Actioncost=perquerymean трёх timings, не линейнаяаппроксимация depth.
MultiplechoiceMILP SciPy/HiGHS, integrality1, rowonehotconstraints, continuous
latencyconstraint, time limit60s/task, mip_rel_gap1e-6. Budgets interpolate between
meanFixed0 and meanFixed50 at fractions0/.1/.2/.3/.4/.5/.6/.75/.9/1; дополнительно
quality constraints99/100%Q50. Сохранять primal, dualbound, gap,status, feasibility;
нет feasibleincumbent — NOT_SOLVED, а не нулевойрезультат. Не называть time limited
solve exact. Conditionalbootstrap выбранных hindsight allocations не reoptimizes;
CIs conditionalcost/quality summaries. No mixturep95 as measuredonlinep95.

## 15. Статистика и multiplicity

Paired2000bootstrapseed42 resample sortedsource components свозвращением;
сохранять все query/actions/repeats группы. Queryweightedmeans. FreshStack203:
query bootstrap, т.к. независимые source components не сертифицированы; явное
ограничение зависимости. Draws и numericdistributions сохраняются. CI95%percentile
для deltaquality, retentionratio, oraclegap, pairssaving, latencydifference/ratio.
OracleCI условны по judgments и hindsight selection; thresholdfeasibility не NIproof.
Fixedmeans и Oraclepreservation также CI. No crossdataset pooling.

Primaryqualityfamily5/cohort: k0/5/10/20−50, Odepth−50. Grouped Rademacher
sign-flip9999seed42 для two-sidedexploratoryp; Holm5. Runtimefamily4/batch для
meanpaired latencyfixedk−50. Budgetgrid описательныйединый frontier, не 10 независимых
confirmatorytests. CIpointwiseunadjusted явноотделены от Holm. Отсутствие significance
не equivalentquality. 99%retention screen — pointestimatefeasibilityonly.

## 16. Decision gate до outcomes

Fixedoptimization useful: Train-selectedeconomicalcomparator observedretention≥.99,
pairsaving≥.30 и actualcompatiblemean latencysaving≥.20. StrongestvalidbatchFixed50
является runtimecomparator. Если batch selection1, originalFixed50 тотжесамый.
Adaptivereserve sufficient: meanqualityconstrained cost Oracle99%retention экономит
дополнительно≥.10 absolute доли full50 pairs против выбранного economicalfixed.
Порог 10 п.п. — минимальнаяинженернаякомпенсация усложнения controller после неудачи RAAR,
задан до frontier, не promiselearnability. Report alsoqualityreserve atmatchedcost.
GO дляисследования только если fixed criteria и additionalreserve выполнены;
NO-GO если compatibledatacomplete и reservebelowcriteria;
INCONCLUSIVE при missingcompatibility/label/provenance/runtimeevidence. Отдельно
вывести fixedusefulness и adaptive reserve, replicationstability/limits. OracleGO не
подтверждает H2 ине разрешает Stage4.6C. No new model training.

## 17. Deliverables, reproducibility и stop

14 названных taskreports в docs/depth; rawpoints/candidate/textscoreprovenance,
perqueryqualitymatrix/oracleallocations/fulloptimalsets, DPfrontier/tracebacks,
bootstrapdraws, CSV/JSON, rawtiming/resource rows, compatibility/failure logs,
PNG300dpi/SVG с numericinputs, run/verification/completion manifests.
Тесты optimizerbruteforce, counters,prefix,ties,depth0/50,noreservedaccess,
qrelsunknown, joins,artifactpreservation,reproducibility. Runpytest,Rufflint120,
defaultformatter и independentchecks. Completedcommandsreadonly/earlyreturn;
новый scientificrun требуетновойрегистрации, не удаления checkpoints.
STOP после 4.6A/B с GO/NO-GO/INCONCLUSIVE. Test/Audit/Calibration/Production/HOLD
не открываются, oldartifacts/locks/.env/labels не меняются, gitpush отсутствует.
