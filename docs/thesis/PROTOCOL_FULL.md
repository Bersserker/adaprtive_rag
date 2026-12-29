# Полный экспериментальный протокол RAAR-v1

29 декабря 2026 года. Документ регистрируется до первого нового scientific fit.
Краткий вариант: `PROTOCOL_SHORT.md`. Машинная регистрация, SHA256 и точные
memberships: `artifacts/stage4_4b/plans/`. Это prospective development-протокол
Stage4.4B; исторические этапы описаны как уже выполненные exploratory исследования.
Он не заменяет задним числом исходный draft `oracl/PROTOCOL.yaml` или H1.

## 1. Научная проблема

В технической документации полезный контекст может находиться точным термином,
семантическим сходством или их сочетанием. Cross-encoder способен переставить
кандидатов, но не гарантирует улучшения для каждого запроса. У адаптивной системы
два разных источника ценности: улучшить retrieval quality либо избежать дорогого
этапа там, где он не нужен. Существование hindsight Oracle не доказывает, что
причины такого различия предсказуемы по доступным online данным. Исследование
проверяет именно этот переход от наблюдаемой неоднородности к полезному решению.

## 2. Актуальность и предшествующие наблюдения

Мотивация внутри проекта эмпирическая: на Train3061 RRF=0,692418,
Fixed=0,780530, Binary Oracle=0,828782. В Stage4.4A измерены mean 47,537 мс для
RRF и 972,657 мс для rerank на одной машине. Эти числа не являются результатом
новой политики и не используются как подтверждение H2. Ранее query-only и
retrieval-aware варианты лишь частично реализовали quality headroom; расширять
их поиск без конечного бюджета нельзя. Текущий эксперимент проверяет более узкое
решение S3/S4 вместо свободного выбора четырёх стратегий.

## 3. Объект исследования

Объект — извлечение контекста из фиксированного корпуса технической документации
Kubernetes в RAG. Генератор ответов в текущем измерении отсутствует. Общий корпус
разрешён для всех действий, поскольку адаптация относится к алгоритму обработки
запроса, а не к подбору разных источников или размеру контекста.

## 4. Предмет исследования

Предмет — зависимость дополнительной пользы reranker от признаков запроса и
первичного retrieval, а также качество–стоимость решения о применении reranker.
Метод не решает полноту документации, корректность всех ответов и безопасность
deployment. Его применимость ограничена зарегистрированными моделями, разметкой,
корпусом, распределением запросов и режимом аппаратного исполнения.

## 5. Цель и задачи

Цель — построить и проверить воспроизводимый Retrieval-Aware Adaptive Reranking
с двумя действиями, конечным model budget и учётом всех выполненных вычислений.
Задачи: проверить данные/targets; сформировать доступные до rerank признаки;
сравнить равные model budgets трёх представлений; получить true OOF; применить
заранее заданный screen; только при его успехе измерить работающий online путь;
подготовить научные материалы и отдельный проект независимой проверки.

## 6. Исследовательские вопросы

RQ1: есть ли quality headroom между fixed и Oracle? RQ2: насколько query-only
модели его реализуют? RQ3: какие ограничения внешнего переноса обнаружены?
RQ4: сколько reranker calls теоретически избыточно? RQ5: добавляют ли первичные
rankings utility к query-признакам при равном бюджете? RQ6: сокращает ли реально
исполняемый RAAR mean/tail latency с приемлемым development-качеством? RQ7:
какие ограничения labels, распределения и стоимости определяют применимость?
Исторические ответы и новые наблюдения не объединяются в одну среднюю метрику.

## 7. H1 и H2

H1 сохраняет ΔnDCG@5≥0,02, положительный paired95%CI, зарегистрированный Holm
контроль и measured p95≤1,2Fixed. Отрицательные предыдущие результаты не
переинтерпретируются как подтверждение H2. H2 предполагает quality-efficiency
выигрыш при отдельно обоснованном допуске. Текущие −0,01/30%calls/20%mean —
exploratory ориентиры разработки, не confirmatory margins. Для tail выбран
development-ориентир p95RAAR≤p95Fixed; неопределённость ratio сообщается отдельно.
Ни Train-CV, ни runtime на Train не устанавливают независимый PASS гипотезы.

## 8. Архитектура RAG и граница метода

Запрос → BGE query encoding → Dense и BM25 → RRF → признаки → модель полезности
→ решение RUN/SKIP → Top10 и context5. Текст запроса является единственным
пользовательским входом. Encoder вызывается один раз; его вектор используется
и в Dense, и в query-признаках. Ветвь RUN получает прежний fused top50 без
повторного backend поиска. DAG задаёт зависимости, а не обещание параллельного
исполнения. При возврате RRF оплачивается весь probe, feature extraction и router.

## 9. Фиксированный retrieval pool

S1=BM25, S2=Dense, S3=hybrid_rrf, S4=hybrid_rerank. BM25 k1=1,5, b=0,75,
technical_unicode_v1 с casefold; Dense — exact normalized float32 inner product
NumPy по исходному embedding index. BGE-M3 revision
5617a9f61b028005a4858fdac845db406aefb181, CLS1024/normalize, max_length8192.
Reranker BGE-reranker-v2-m3 revision953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e,
raw logits/max8192. Оба CUDA FP16, pair batch1; родители50, RRFconstant60,
rerank50, saved10/context5. При равных scores сортировка по chunk_id. Никаких
новых стратегий, весов, параметров поиска или исправления tie policy.

## 10. Корпус и provenance

Используются прежние upstream chunks Dataset A dev_v1, без нового chunking.
SHA корпуса, индексов, моделей и retrieval config наследуются из verified
manifests. Не копируются многогигабайтные weights/indexes. Строки корпуса и
дубликаты текста с разными IDs сохраняются; одинаковый текст не делает их
Source Anchor labels взаимозаменяемыми. FreshStack provenance blocker не
исправляется этим экспериментом и не влияет на разрешение открыть новые domains.

## 11. Запросы

Текущий universe — точные Train3061 после прежнего исключения reserved groups и
duplicate-linked Train строк. Используются исходные query types и source_component,
а не новая ручная категоризация. Нет генерации вопросов, парафраз или ответов.
Пять query types служат breakdown, но не дополнительным основанием менять состав.
Оригинальные source_group хранятся для provenance, а компонент — для CV/bootstrap.

## 12. Разметка и её качество

Source Anchor связывает запрос с известным исходным evidence chunk. Это weak
binary view, не exhaustive semantic judgment. Grade1 — известный позитив;
unjudged хранится как неизвестный и получает численный ноль лишь в прежней pilot
метрике. Подмена unjudged на экспертный negative запрещена. Все eligible Train
имеют известный позитивный IDCG; all-zero@5 означает отсутствие известного anchor
в четырёх Top5, а не доказанную неответимость. Все225 таких запросов включаются.

## 13. Разделение данных

Точные outer/inner folds берутся из Stage4.3.2A: пять outer, по три inner и три
final-inner. Связанные source groups образуют505компонент; новые folds не
генерируются. Validation745/FreshStack203 уже раскрыты ранее, поэтому не являются
independent test и не участвуют ни в подборе, ни в новом inference. Test/Audit/
Calibration judgments и reserved domains не открываются. Для общего файла qrels
применяется strict Train-ID allowlist; остальные строки не оцениваются.

## 14. Предотвращение leakage

Feature extractor принимает только очищенные Top10 BM25/Dense/RRF, текст и
соответствующий frozen query vector. Qrels, reference answers, source IDs,
anchor indicators, gain, oracle routes, reranker scores и future outcomes не
передаются. Chunk IDs используются только для множеств/рангов, не как predictors.
Все fitted transformations имеют явные fit_indices; heldout и groups пересекаться
не могут. FullTrain model сохраняется отдельно и не выдаёт обучающие прогнозы за
OOF. Проверки включают инъекцию запрещённых полей и отсутствие влияния на features.

## 15. Метрики качества

Для списка r и gain(g)=2^g−1:

DCG@k=Σ(i=1..k) gain(g(r_i))/log₂(i+1), nDCG@k=DCG@k/IDCG@k.

IDCG строится по всем известным grades запроса; при IDCG=0 возникает явная ошибка,
а не молчаливое исключение. Primary — macro среднего nDCG@5 по общему universe.
Дополнительно nDCG@10 при сохранённом Top10, Recall@k=|Topk∩known positives|/|known
positives| для1/3/5/10, MRR@5=1/первый positive rank≤5 либо0, Success@5 — индикатор
хотя бы одного известного positive. Это anchor recall, не полная semantic recall.
Проверяется точное совпадение нового nDCG5 с сохранённой Stage4.4A matrix.

## 16. Oracle methodology

Четырёхстратегийный Oracle O4=mean max_s Q_s и Binary O2=mean max(Q3,Q4)
разделены. Fixed=meanQ4. Gap2=O2−Fixed; regret=O2−Qpolicy;
recovered=(Qpolicy−Fixed)/Gap2 при Gap2>0, без clipping отрицательных значений.
Oracle знает ground truth, недоступен online и не является доказанным потолком
query-only или retrieval-aware learning. Все tied оптимумы сохраняют смысл
множеств; фиксированный argmax — только техническая tie policy.

## 17. Cost-aware Oracle

G=Q4−Q3. Из Q3 выбрать до floor(bN) положительных G по убыванию, ties по query ID.
Это точное hindsight решение для одинаковой стоимости вызова, не при разных
длинах/latency. Budgets0/.1/.25/.5/.75/.9/1, ε0/.005/.01/.02 уже зарегистрированы
4.4A и не подбираются повторно. При b=1 Oracle избегает вредных calls, в отличие
от Always S4. Calls×50 дают pairs лишь при полном каноническом candidate set.
Random expectation при доле f: (1−f)meanQ3+fmeanQ4; exact-count f=k/N учитывает
rounding. Random decisions не используют query outcomes; seed42 фиксирован.

## 18. RAAR: целевая переменная и решение

Регрессионная цель — G. Классификационная — 1[G>1e−12]; знак и benefit/neutral/harm
сохраняются отдельно. M1 предсказывает P(benefit), а не expected gain: отсутствие
учёта magnitude и harm является осознанным baseline ограничением. Regression
scores не clipping и не probabilities. RUN если score>τ, иначе SKIP; равенство
порогу означает SKIP. Endpoint rules explicitly Always RUN/Always SKIP. Никакой
ground truth или сортировки будущей пачки для online exact budget.

## 19. Признаки и доступность

A=41technical+1024cachedBGE. B=38прежних probe433features, C=A+B=1103. Для каждого
из BM25/Dense/RRF: max/mean/std score, margins1–2/1–10, softmax masses top1/top5,
entropy и retained_count10. Within-query z=(s−min)/(max−min), при нулевом span z=0,
p=softmax(z), entropy=−Σp logp/log10. Agreement: overlap5/10, Jaccard10,
truncated footrule с absent penalty11, common-position agreement и common mean
ranks; дополнительно RRF overlap с BM25/Dense на5/10. Формулы и порядок берутся
побайтно из зарегистрированного probe433.py. Значение11 не наблюдённый rank.
Count10 — сохранённая глубина, не полный размер candidate union. Parent50features
и overlap20 отсутствуют и не выдумываются. Новый retrieval для features не нужен.
Время вычисления O(10) после уже оплаченного probe; BGE не кодируется повторно.
Missing/nonfinite features вызывают ошибку, а online — logged RUN fallback.

## 20. Модельное пространство и точный бюджет

В каждой representation: M1 LogisticRegression C=.1/1, lbfgs,max_iter1000,tol1e−4;
M2 Ridge α1/10/100, lsqr,tol1e−4; M3 HistGradientBoosting depth3/5,max_iter100,
learning_rate.05,minleaf20,maxleaves31,maxbins63,L2=1,early_stoppingFalse. Seed42,
CPUthreads4. Установленный sklearn поддерживает C как deprecated alias; warnings
сохраняются, API/regularization не заменяются после результатов. Для prediction
M1 используется probability class1, M2/M3 — raw gain.

18inner splits×3representations×7configs=378fits;5outer×3selected=15fits;
fullTrain×3=3fits. Итого396. Scalers24cases×3=72fits. Matched A2technical
transforms24переиспользуются по SHA/membership; их winsor/robust references
были обучены только на соответствующем Train. Каждый новый StandardScaler
обучается foldTrain, общий для семейства внутри representation. Ни Optuna,
ни новые depths/trees/embeddings, ни дополнительных calibration fits.

## 21. Grouped nested cross-validation

В каждом outerTrain получают inner-OOF predictions всех семи конфигураций A/B/C.
По ним выбирается одна конфигурация и τ; затем она fit на всём outerTrain и
предсказывает только outerTest. У каждого запроса ровно один OOFscore/action.
Для fullTrain final selection используется отдельный прежний final_inner CV;
последующий fit не участвует в OOF. Checkpoints сохраняются на каждый model fit,
metadata содержит fit/heldout IDs, warnings, время, SHA. Resume не переобучает
завершённые модели и не меняет бюджет. Неполные predictions — ошибка, не zero.

## 22. Выбор threshold и development gate

На inner-OOF scores: b0/1 дают endpoints; иначе τ=quantile(score,1−b,method=higher)
при b=.1/.25/.5/.75/.9. Фактическая доля calls из-за ties может отличаться от b.
Eligible: meanΔ≥−.01, saving≥.30, worst inner-fold Δ≥−.03. Выбрать max saving,
затем max quality, затем порядок SPECS M1:0.1/M1:1.0/M2:1.0/M2:10.0/M2:100.0/M3:3/M3:5
(точные строковые IDs в коде), затем меньший b. При отсутствии eligible — Always
RUN с M2α10 как технической моделью. Primary representation C задана заранее;
outer winner не переименовывается в Primary. A/B — matched ablations.

Gate Stage4.4C: Primary C meanΔ≥−.01, saving≥.30; минимум4из5outer folds Δ≥−.02;
каждый outerfold saving≥.15; проверки integrity/leakage проходят. Gate не требует
доказательства non-inferiority по CI, поскольку это development screen. Если FAIL,
новый поиск и online эксперимент не запускаются. Сетка ε лишь чувствительность.
Полные A/B/C-модели сохраняются как кандидаты даже при отрицательном gate, но
не называются прошедшими freeze для независимого deployment.

## 23. Baselines и matched operating points

Always S1/S2 — исторические quality controls; S3/S4 — непосредственные бинарные
контроли. Frozen Primary Ridge(all) сохраняется, fullTrain predictions отмечаются
in-sample; дополнительно доступен честный A0 OOF4.3.2A. Heuristic: отрицательный
normalized Dense margin1–2/span1–10, большая ambiguity → RUN; τ выбирается теми
же inner rules, без fitting модели. A/B/C выбирают семейство внутри innerCV.
Для каждого выбранного outer model сохраняются семь operating thresholds,
полученных только по inner scores. Random seed42 задаёт label-blind permutation;
при сравнении с фактическими calls сохраняется matched count, а не выбирается seed.
Binary Oracle — отдельный недостижимый ориентир, не обученная policy.

## 24. Статистическое оценивание

Paired source-component bootstrap2000seed42: resample505groups с возвращением,
сохранять все query/action соответствия; query-weighted macro mean, а не среднее
групповых средних. Сохраняются draws и distributions качества и call saving.
95% percentileCIs exploratory/unadjusted. Для family пяти сравнений A/B/C−Fixed,
C−A,C−B применяется Holm к group sign-flip p-values10000seed42. Это symmetric-null
exploratory тест; зависимости OOF от общих fit/tuning не устраняются. Bootstrap
не refit модели и не моделирует повторный выбор threshold. Анализ не является
independent superiority или non-inferiority. Другие operating points descriptive.

## 25. Non-inferiority methodology

Для будущего независимого H2 необходимо до раскрытия labels выбрать ε на основе
допустимости downstream ошибок/экспертного решения, а не лучшей Train frontier.
Предлагаемая форма: lower one-sided confidence bound Δquality>−ε одновременно
с заранее согласованной верхней границей mean latency ratio и call reduction.
Неотклонение нулевой разницы не устанавливает сохранение качества. Нужно задать
alpha allocation, co-primary logic, multiplicity и p95 safety. В этом протоколе
εconfirmatory не утверждён; power/sample-size расчёт и независимый cohort отдельно
готовятся в FINAL_EVALUATION_PROTOCOL.md без открытия Test/Audit/Calibration.

## 26. Online latency methodology при gate PASS

Заморозить C model/scaler/A2/schema/τ, проверить runnable path и candidate reuse.
Заново измерить S3/S4/RAAR на прежних label-blind Train300, по3повтора, seeded
interleaved order42;20distinct warm-up queries×3policies до таймера. Resident
models/indexes, batch1, FP16, CPUthreads4, прежний RTX3060еслидоступен. Полный
query-to-ranked-IDs timer perf_counter_ns с CUDA sync на границах. Запрещены
per-query result/embedding caches между requests. Features/router и fallback
входят в E2E. Отдельный20query×3diagnosticpass инструментирует overhead; не суммировать
componentp95. Mean/p50/p90/p95/p99/std/min/max и paired source-component CI2000.

Совместимость проверять заново: old4.4AдваqueryIDне скрывать и298не считать
автоматически совместимыми. Новые несовпадения вне известного механизма требуют
остановки затронутой части/решения; всеуспешныеtimingsсохраняются. Jointquality
использует явный strict-compatible intersection. Benchmark Trainfullmodel
качества in-sample, не OOF/независимый Test. Routerошибка→loggedRUNна техжекандидатах.

## 27. Ресурсы и ограниченная нагрузка

Считать фактические encoder/reranker calls,pairs,fallbacks. RSS/GPUallocated/reserved
high-water наблюдаются вне E2Etimer; обе модели остаются resident, поэтому skip не
обещает VRAMsaving. GPU/CPUutilization регистрируются как наблюдения состояния.
Energy NOT_MEASURED при отсутствии надёжного интегратора; calls не энергия.
Cold-start/indexbuild не подменять временем загрузки warm-index. Нагрузка при
gatePASS: concurrency1,60запросов из начала зарегистрированной300cohort,10warm-up,
S3/S4/RAAR, фактическое finishedrequests/wallclock, p50/p95/errors. concurrency2/4
NOT_RUN: общий deterministic suite/GPU с batch1 требует сериализованного доступа;
отдельное изменение concurrencyархитектуры/ресурснойбезопасности вне этого этапа.
Это ограничение, а не zero throughput или reciprocal mean latency.

## 28. Воспроизводимость

Исходники, data/config/model references и previous hashes сохраняются; новые
outputs аддитивны stage4_4b/c/4_5. Registration до fit, потом checkpoints,
run_manifest/verification/completion/status/logs. Проверки независимым расчётом
targets/feature arrays/routes/selected thresholds/bootstrap и no-fit replay.
Synthetic fixtures только инженерные. Полный pytest, targetedtests,Ruff lint и
format обязательны. До завершения previous artifacts побайтно сверяются; locks
предотвращают дубликаты workers. git push, modeldownloads и серверныеLLM не нужны.

## 29. Threats to validity

Внутренняя: labels неполны, tied/all-zero outcomes завышают apparent safe skip;
ошибки leakage, tie propagation и неверный reuse способны создавать ложные gain.
Статистическая: зависимость nestedOOF, exploratory multiplicity и малая разница
практически значимого эффекта. Внешняя: короткие синтетически сформированные
документационные запросы отличаются от пользовательских, одинGPU/корпус,
FreshStack shift/provenance blocker. Конструктная: anchor nDCG не answer quality;
calls не latency/energy. Benchmark не контролирует все thermals/OS/GC, p99 на300
queries нестабилен. Ни один источник неопределённости не скрывается исключением строк.

## 30. Успех, остановка и научные утверждения

Техническая полнота отличается от research PASS. H1критерии неизменны; H2screen
не independent acceptance. GateFAIL завершает ограниченный поиск отрицательным
результатом и блокирует4.4C. Техническиеошибки устраняются только без изменения
научного пространства; изменения метода требуют согласования/amendment. Все
разрешённые документы оформляются и приFAIL. Нельзя называть Oracle экономию
достигнутой или объявлять confirmatory успех по in-sample/TrainOOF/runtime.

## 31. План независимой оценки

Stage4.5только readiness/protocol. При gatePASS freezeсодержит конкретныеSHAиτ,
приFAIL кандидат не допущен и это явно указывается. До Test нужны отдельное
решение пользователя, независимые evidence/qrels, eligibility/unknown policy,
cohort size/power, primary comparator/endpoints, margin и efficiency/p95границы,
pairedgroupmethod/multiplicity/failurepolicy. Возможны H1only,H2only,qualityPASS/
efficiencyFAIL,qualityFAIL/efficiencyPASS,обаFAILилинедостаточнаямощность. Итоговый
scientific synthesis разделяет DatasetAdevelopment, исторический gradedcalibration
analysis и FreshStackdevelopment; не открывает их rawjudgments или новые inputs.
