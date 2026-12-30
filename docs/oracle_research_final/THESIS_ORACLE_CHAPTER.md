# Oracle-анализ глубины переранжирования при ограничении качества извлечения

Подготовленная научная глава ВКР. Результаты exploratory; адаптивный контроллер ещё не обучен. Таблицы/рисунки связаны с исходными локальными артефактами, при переносе в рукопись их номера и пути следует согласовать с общей структурой. Основная рукопись не изменена.

Постановка: исследовать резерв снижения стоимости cross-encoder за счёт выбора числа обрабатываемых кандидатов, сохранив исходную гипотезу выбора стратегий как отдельно проверявшуюся. Наблюдаемые Oracle outcomes не являются предсказанием обученного метода. Данные и inference contract заморожены; независимая оценка и Production остаются HOLD.

## Методология Oracle-экспериментов

Пусть D содержит N запросов, S — конечный action pool, а M(q,s) — качество ранжирования по фиксированной метрике и разметке. Матрица outcomes содержит один результат на каждую пару «запрос — действие». Отсутствующий результат является missing, а не числовым нулём. Oracle использует известную постфактум строку матрицы:

\[
O(D,S)=\frac1N\sum_{q\in D}\max_{s\in S}M(q,s),\quad
S^*(q)=\arg\max_{s\in S}M(q,s).
\]

Множество S* сохраняется полностью; детерминированный tie-break нужен для воспроизводимости конкретного действия, но не делает его единственно правильным классом. Для фиксированного comparator s_f и реализованной policy π:

\[
Q_f=\frac1N\sum_qM(q,s_f),\quad Q_\pi=\frac1N\sum_qM(q,\pi(q)),
\]
\[
Gap=O-Q_f,\quad Regret_\pi=O-Q_\pi,\quad
RecoveredGap_\pi=\frac{Q_\pi-Q_f}{O-Q_f},\quad O>Q_f.
\]

При нулевом Gap recovered fraction не определена. При отрицательном приросте она может быть отрицательной; ограничивать её искусственно диапазоном [0;1] нельзя. Comparator выбирается по предварительному правилу: независимая selection-часть раннего пилота или Train-only правило в исследовании глубин. Наблюдаемый лучший fixed на раскрытой репликации допускается как описательный ориентир с явной маркировкой posthoc.

Oracle не является ML-моделью: ему не нужно предсказывать неизвестный outcome. Он оценивает ретроспективный предел только внутри выбранного action pool, на конкретных query outcomes и имеющихся labels. Он не включает автоматически цену получения информации для решения, ошибки будущего контроллера, его overhead или сдвиг распределения. Положительный Gap обосновывает вопрос об адаптации, но не гарантирует достижимого прироста.

При неполной разметке максимум может отражать особенности измерительного инструмента. На Source Anchor поиск альтернативного правильного свидетельства не получает положительного gain, если оно не является исходным anchor. Все оценки нужно трактовать как восстановление известного опорного фрагмента, а не полную семантическую полезность контекста. Выбор лучшего действия по этим же labels делает Oracle hindsight-оценкой; bootstrap не устраняет эту привилегированную информацию.

![Сопоставимые Oracle pools](figures/02_original_oracles.png)

Рисунок 2 сравнивает Oracle исходных четырёх стратегий, бинарного выбора и пяти глубин **на одном Train3061**. Пулы не вложены: промежуточные глубины дают действия, которых не было в исходных четырёх стратегиях, а BM25/Dense отсутствуют в depth pool. Поэтому значение 0,838100 для depth Oracle не должно объявляться универсальным потолком всей системы.


## Adaptive Depth Reranking

Действия K={0,5,10,20,50} изменяют только объём pointwise reranking уже полученных кандидатов. BM25 и Dense извлекают до 50 кандидатов каждый, RRF с константой 60 формирует исходный ordered candidate list с cap50. Для k>0 cross-encoder оценивает первые min(k,Nc) query-document pairs. Prefix сортируется по raw logit descending, при ties по chunk ID ascending. Untouched suffix добавляется в прежнем RRF порядке. Возвращаются Top10 и context5. Это не общая сортировка смеси logits и RRF scores.

При k=0 результатом является RRF без cross-encoder. При k=50 обрабатывается весь разрешённый candidate list. Уменьшение k не меняет механизм candidate generation: query embedding, dense search, BM25 и RRF остаются общими расходами. В частности, отсутствие reranker calls не означает нулевую latency или отсутствие GPU-работы для embedding.

Модели заморожены: BGE-M3 revision `5617a9f61b028005a4858fdac845db406aefb181` и BGE-reranker-v2-m3 revision `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`, CUDA FP16, max length8192; параметры retrieval и tie policy не менялись. Pointwise score можно переиспользовать между префиксами только при подтверждённой совместимости режимов вычисления. Поэтому smaller-depth outcomes реконструировались после реальных prefix checks, а не выводились из предположения о неизменности batch numerics.

У Dataset A исторически хранился только Top10. Один разрешённый full50 replay на каждый из 3806 train/validation запросов восстановил полный candidate list и scores для depth analysis. У FreshStack имелся полный архив Top50, поэтому 203 outcomes реконструированы из архива. Проведено 80 реальных проверок prefixes на заранее выбранных 10 Train, 5 Validation и 5 FreshStack запросах.

Первоначальный worker остановился на historical RRF rank10 mismatch с различающимся текстом; после отдельного решения пользователя сохранена аддитивная compatibility amendment. Разрешено журналировать ID/score deviations только при равенстве всех восьми endpoint metrics; metric mismatch остаётся blocker. Исторические списки не заменены. Это не доказательство тождественности исторического Top50: его полного архива для A нет. Согласованная amendment и первоначальный failure log сохраняют chronology, а не ретроспективно переписывают допуск.

Новый timing benchmark сравнивается с **новым** quality replay. Все 300 запросов прошли собственные candidate/RRF/prefix/Top10 contracts; 4500 timing cells включены, strict subset не выбирался. Старый strict298 из Stage4.4A к новому исследованию не переносится. См. [COMPATIBILITY_DIAGNOSTIC.md](../depth/COMPATIBILITY_DIAGNOSTIC.md) и [compatibility.json](../../artifacts/stage4_6/benchmark_original/compatibility.json).

![Предлагаемая архитектура](figures/15_architecture.png)

Схема показывает перспективный контроллер поверх фактически проверенного action contract. В текущем исследовании контроллер не реализован и не обучен.


## Методология Cost-Aware Oracle

Обозначим Qik качество запроса i на глубине k, cik — число действительно оценённых пар, xik∈{0,1}, Σk xik=1. При полных candidates cik=k; для коротких списков используется min(k,Nci). Qπ=N⁻¹Σik Qik xik, Cπ=Σik cik xik.

### 1. Depth Quality Oracle

\[
O_d=\frac1N\sum_i\max_{k\in K}Q_{ik}.
\]

Сначала максимизируется качество, затем среди полных optimal sets выбирается минимальная глубина. Низкая средняя глубина этого Oracle возникает из распределения labels и ties, а не из стоимости доступа к неизвестной строке outcomes.

### 2. Per-Query Preservation Oracle

\[
k_i^{pres}=\min\{k\in K:Q_{ik}\ge Q_{i,50}-\varepsilon\}.
\]

Primary ε=0, tol1e−12 используется только как численный допуск. Это индивидуальное сохранение **наблюдаемой метрики**; семантическая безопасность не следует. Ненулевые ε являются зарегистрированной sensitivity, а не новыми утверждёнными safety margins. Максимизация качества и минимизация depth при сохранении Q50 — разные задачи: preserving action может быть дешевле и уступать лучшему action при этом запросе.

### 3. Mean-Quality Preservation Oracle

\[
\min_x C_\pi\quad\text{при}\quad Q_\pi\ge Q_{50}.
\]

Ограничение задаётся на среднее. Оно допускает ухудшение отдельных запросов, компенсированное улучшениями других. Поэтому нельзя интерпретировать среднее retention100% как отсутствие individual harm. В отличие от per-query preservation, здесь не требуется Qik≥Qi50 для каждого i.

### 4. Budget-Constrained Oracle

\[
\max_x \sum_{ik}Q_{ik}x_{ik}\quad\text{при}\quad C_\pi\le B,\quad\sum_kx_{ik}=1.
\]

Фактически использован multiple-choice knapsack, exact DP по целой стоимости. При полных списках единица gcd=5 пар. D0(0)=0, D0(b≠0)=−∞, и

\[
D_i(b)=\max_{k:c_{ik}\le b}\{D_{i-1}(b-c_{ik})+Q_{ik}\}.
\]

Хранятся exact-cost states и traceback. Выбор лучшего допустимого состояния при b≤B даёт optimum для бюджетной задачи; при равенстве objective выбирается минимальная стоимость. Полный перебор по каждому действию последнего запроса и индукция по i объясняют комбинаторную оптимальность recurrence. Это не Lagrangian approximation из другого исторического анализа.

### 5. Quality-Constrained Cost Oracle

\[
\min_x C_\pi\quad\text{при}\quad
Q_\pi\ge(1-\delta)Q_{50}.
\]

DP frontier используется для поиска первого exact-cost b, где DN(b)≥N×target. Зарегистрированы relative loss0/0,5/1/2/3/5% и absolute loss0/0,005/0,01/0,02. Их исследование показывает чувствительность к требованию качества, но не назначает confirmatory margin задним числом.

### 6. Статус оптимальности и measured-input MILP

Pair-задачи отмечены `OPTIMAL_EXACT_DP_FLOAT64`, gap0; решения оптимальны в дискретном action space с оговоркой арифметики float64. Verifier допускает objective tolerance1e−10; budget остаётся целым и не ослабляется. Числовые равенства, точный rational optimum и совпадение bitwise — разные понятия. Pair budget нельзя превышать под предлогом floating tolerance.

Отдельный quality–latency Oracle на matched Train300 использует реальные per-query средние трёх timings как action costs. Для него применён SciPy/HiGHS multiple-choice MILP, integrality1, time limit60 s/task, mip_rel_gap1e−6. Это не тот же integer-pair DP. Сохранены primal/dual bounds, feasibility и solver status. Для retention99% quality=0,759181, conditional replay mean=63,677520 мс, ДИ [58,512522; 69,958616], статус `OPTIMAL_WITHIN_MIP_TOLERANCE`, numerical gap≈1,10×10⁻¹⁴. Это hindsight allocation на **300** запросах с measured inputs, а не измеренный online adaptive controller; hypothetical mixture p95 не объявляется measured.

![Budget frontier](figures/11_budget_frontier.png)


## Метрики и статистическая оценка

Для graded шкалы g(r)=2^r−1. В текущем binary Source Anchor режиме r∈{0,1}, positive threshold1. Для остальных режимов нельзя молча переносить этот threshold.

\[
DCG@K=\sum_{j=1}^K\frac{g(r_j)}{\log_2(j+1)},\quad
nDCG@K=\frac{DCG@K}{IDCG@K}.
\]

IDCG строится по всем известным positives, а не только найденным в TopK. IDCG=0 — проблема оценимости и отдельное правило cohort, а не произвольное присвоение нуля. All-zero retrieved outcomes при положительном IDCG допустимы и сохраняются.

\[
Recall@K=\frac{|TopK\cap R^+|}{|R^+|},\quad
MRR@K=\frac1N\sum_i\begin{cases}1/r_i^*,&r_i^*\le K\\0,&\text{иначе.}\end{cases}
\]

Recall на Source Anchor означает recovery единственного известного anchor, не всех релевантных фрагментов корпуса. MRR5 не следует подменять историческим MRR10. Success5 — наличие хотя бы одного известного positive в Top5. На single-anchor данных Recall5=Success5, но для FreshStack с несколькими positives это не тождество.

\[
Retention=Q_\pi/Q_f,\quad\Delta Q=Q_\pi-Q_f,
\]
\[
Saving_{calls}=1-\frac{\sum_i I(c_{i\pi}>0)}{\sum_i I(c_{if}>0)},\quad
Saving_{pairs}=1-\frac{\sum_i c_{i\pi}}{\sum_i c_{if}}.
\]

Fixed20 сокращает pairs на 60%, но calls не сокращает: один reranker invocation остаётся на каждом запросе. Число пар — вычислительный proxy; длины текстов, padding, tokenization, kernel selection и batching влияют на реальную стоимость. Оно не равно GPU time, энергии, occupancy или VRAM. Уменьшение глубины при резидентных моделях может почти не менять peak memory.

\[
\overline L=\frac1m\sum_jL_j,\quad Speedup=\overline L_f/\overline L_\pi,\quad
Reduction_L=1-\overline L_\pi/\overline L_f.
\]

p50/p95/p99 — соответствующие эмпирические квантили latency в сохранённом режиме. В новом fixed benchmark на каждую depth приходится 900 наблюдений: 300 queries×3 repeats. Именно по этим наблюдениям определены опубликованные квантили. Для bootstrap repeats остаются вместе с запросом и source component; нельзя объявлять 900 независимыми queries. Mean ratio сравнивает средние, а не среднее индивидуальных speedup ratios.

Основной анализ глубин использует paired source-component bootstrap2000, seed42 для Dataset A, query bootstrap для FreshStack при отсутствии сертифицированных source groups. ДИ percentile95% pointwise; они не являются simultaneous bands. Primary quality family5/cohort состоит из четырёх non50−50 и DepthOracle−50; two-sided grouped sign-flip9999 и Holm. Runtime family4 отдельно. Все p относятся к исходным зарегистрированным семействам; текущий синтез не объединяет их в новый confirmatory family и не выбирает лучшие seeds.

Oracle-bootstrap условен по тем же judgments и выбранным hindsight allocations. Он оценивает variation сводки, но не включает ошибку будущего обучения и не доказывает независимую NI. В частности, значение retention чуть выше 99% и неположительный ДИ потери к Fixed50 не заменяют односторонний заранее зарегистрированный тест NI.


## Результаты экспериментов с различной глубиной

### 1. Данные и фиксированные действия

Dataset A содержит 7908 выпущенных chunks из 952 представленных source pages, без перечанкирования. Рабочий Train3061/505 source components получен после исключения 511 reserved-group запросов и 34 duplicate-linked запросов из cleaned Train3606. Validation745 уже раскрыта в development. FreshStack LangChain имеет 203 запроса, 49514 raw corpus rows и 49505 unique IDs, 639 nuggets, 43346 native judgments, 2217 binary positive query-document pairs. Official last-row-wins воспроизведён для двух collided IDs/девяти дополнительных строк; provenance неоднозначности не устранены. Манифесты фиксируют разные query/corpus revisions; эти данные не следует заменять актуальными интернет-версиями.


Таблица: train, N=3061; comparator Fixed50 и Train-selected depth20 этого же cohort; quality metrics в единицах0–1. Δ20 — описательная разность, без нового ДИ.

| Dataset/cohort | N | Depth | Comparator | nDCG5 | Δ20,0–1 | 95% ДИ nDCG5 | Δ50 / 95% ДИ | Retention,% к50 | Saving pairs,% к50 | Recall5 | MRR5 | Harmful vs50 | Holm p vs50 | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| train | 3061 | 0.0 | Fixed50 / depth20 | 0.692418 | -0.083744 | [0.670825; 0.712643] | -0.088111 / [-0.099739; -0.076166] | 88.7113 | 100.0000 | 0.818033 | 0.650212 | 849 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| train | 3061 | 5.0 | Fixed50 / depth20 | 0.734183 | -0.041980 | [0.711410; 0.754892] | -0.046347 / [-0.056073; -0.036340] | 94.0621 | 90.0000 | 0.818033 | 0.705494 | 295 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| train | 3061 | 10.0 | Fixed50 / depth20 | 0.764003 | -0.012159 | [0.742508; 0.782743] | -0.016527 / [-0.022732; -0.010629] | 97.8827 | 80.0000 | 0.861156 | 0.731041 | 134 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| train | 3061 | 20.0 | Fixed50 / depth20 | 0.776163 | +0.000000 | [0.755504; 0.794291] | -0.004367 / [-0.007770; -0.001147] | 99.4405 | 60.0000 | 0.881738 | 0.740461 | 45 | 0.0083 | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| train | 3061 | 50.0 | Fixed50 / depth20 | 0.780530 | +0.004367 | [0.760515; 0.798686] | +0.000000 / [0.000000; 0.000000] | 100.0000 | 0.0000 | 0.889252 | 0.743820 | 0 | — | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |

Таблица: validation, N=745; comparator Fixed50 и Train-selected depth20 этого же cohort; quality metrics в единицах0–1. Δ20 — описательная разность, без нового ДИ.

| Dataset/cohort | N | Depth | Comparator | nDCG5 | Δ20,0–1 | 95% ДИ nDCG5 | Δ50 / 95% ДИ | Retention,% к50 | Saving pairs,% к50 | Recall5 | MRR5 | Harmful vs50 | Holm p vs50 | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| validation | 745 | 0.0 | Fixed50 / depth20 | 0.741082 | -0.082491 | [0.699545; 0.776724] | -0.090338 / [-0.120764; -0.060025] | 89.1345 | 100.0000 | 0.872483 | 0.696913 | 208 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/validation/fixed_quality.csv) |
| validation | 745 | 5.0 | Fixed50 / depth20 | 0.786402 | -0.037171 | [0.747314; 0.820188] | -0.045018 / [-0.065956; -0.024903] | 94.5854 | 90.0000 | 0.872483 | 0.756734 | 64 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/validation/fixed_quality.csv) |
| validation | 745 | 10.0 | Fixed50 / depth20 | 0.817732 | -0.005841 | [0.785078; 0.848064] | -0.013688 / [-0.025875; -0.001747] | 98.3536 | 80.0000 | 0.915436 | 0.784385 | 26 | 0.077 | [fixed_quality.csv](../../artifacts/stage4_6/validation/fixed_quality.csv) |
| validation | 745 | 20.0 | Fixed50 / depth20 | 0.823573 | +0.000000 | [0.789623; 0.854757] | -0.007847 / [-0.016603; -0.000018] | 99.0562 | 60.0000 | 0.926174 | 0.788591 | 13 | 0.0816 | [fixed_quality.csv](../../artifacts/stage4_6/validation/fixed_quality.csv) |
| validation | 745 | 50.0 | Fixed50 / depth20 | 0.831420 | +0.007847 | [0.797376; 0.861129] | +0.000000 / [0.000000; 0.000000] | 100.0000 | 0.0000 | 0.939597 | 0.794631 | 0 | — | [fixed_quality.csv](../../artifacts/stage4_6/validation/fixed_quality.csv) |

Таблица: freshstack, N=203; comparator Fixed50 и Train-selected depth20 этого же cohort; quality metrics в единицах0–1. Δ20 — описательная разность, без нового ДИ.

| Dataset/cohort | N | Depth | Comparator | nDCG5 | Δ20,0–1 | 95% ДИ nDCG5 | Δ50 / 95% ДИ | Retention,% к50 | Saving pairs,% к50 | Recall5 | MRR5 | Harmful vs50 | Holm p vs50 | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| freshstack | 203 | 0.0 | Fixed50 / depth20 | 0.227914 | +0.052091 | [0.190839; 0.266384] | +0.080869 / [0.044878; 0.118398] | 154.9958 | 100.0000 | 0.127307 | 0.373317 | 49 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/freshstack/fixed_quality.csv) |
| freshstack | 203 | 5.0 | Fixed50 / depth20 | 0.221524 | +0.045701 | [0.186677; 0.257724] | +0.074479 / [0.043676; 0.107306] | 150.6506 | 90.0000 | 0.127307 | 0.359852 | 43 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/freshstack/fixed_quality.csv) |
| freshstack | 203 | 10.0 | Fixed50 / depth20 | 0.195926 | +0.020103 | [0.162499; 0.230372] | +0.048881 / [0.025254; 0.073491] | 133.2421 | 80.0000 | 0.107284 | 0.330460 | 35 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/freshstack/fixed_quality.csv) |
| freshstack | 203 | 20.0 | Fixed50 / depth20 | 0.175823 | +0.000000 | [0.144335; 0.207671] | +0.028778 / [0.011690; 0.045271] | 119.5709 | 60.0000 | 0.094827 | 0.310591 | 23 | 0.0005 | [fixed_quality.csv](../../artifacts/stage4_6/freshstack/fixed_quality.csv) |
| freshstack | 203 | 50.0 | Fixed50 / depth20 | 0.147045 | -0.028778 | [0.119345; 0.173615] | +0.000000 / [0.000000; 0.000000] | 100.0000 | 0.0000 | 0.077082 | 0.267159 | 0 | — | [fixed_quality.csv](../../artifacts/stage4_6/freshstack/fixed_quality.csv) |

У Train mean nDCG5 возрастает с depth, но marginal gain убывает: переходы 0→5, 5→10, 10→20 и 20→50 дают примерно +0,041764, +0,029821, +0,012159 и +0,004367. Последний требует 30 дополнительных pairs/query. Это описательная разность фиксированных mean outcomes, не новый тест разностей между всеми соседними depth. Отдельные paired ДИ и Holm p в таблице относятся к сравнению с Fixed50.

Fixed20 — минимальная depth, удовлетворяющая наблюдаемому Train retention≥99% по предзаданному правилу; Fixed10 даёт 97,8827%. При Fixed20 75 запросов лучше Fixed50, 45 хуже, 2941 нейтральны. Все 45 потерь превышают 0,05 абсолютного nDCG5; малое среднее снижение не означает, что каждая потеря мала. Δ20−50=−0,004367, ДИ [−0,007770; −0,001147], Holm p=0,0083. Статистически различимое снижение может одновременно проходить **описательный** экран относительного качества, но не становится доказанной NI.

Depth5 переставляет только первые пять кандидатов, поэтому Recall5 и Success5 совпадают с depth0; nDCG5 и MRR5 могут меняться. Это structural sanity check ranking contract. На Train для depth0 Recall5=0,818033, MRR5=0,650212; для depth5 Recall5=0,818033, MRR5=0,705494. Full50 Recall5=0,889252, MRR5=0,743820. Метрики оценивают разные свойства выдачи и не должны заменять друг друга.

![Quality](figures/05_depth_quality.png)

![Retention](figures/06_depth_retention.png)

### 2. Oracle и необходимая глубина

| Dataset/cohort | N | Oracle | Comparator | nDCG5,0–1 / 95% ДИ | Mean depth,pairs/query | Total pairs | Saving,% Fixed50 | Harmful queries | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A/Train | 3061 | Binary | Fixed50 | 0.828782 / [0.810306; 0.845361] | 13.868017 | 42450 | 72.2640 | 0 | [policy_summary.csv](../../artifacts/stage4_6/train/policy_summary.csv) |
| A/Train | 3061 | Depth Quality | Fixed50 | 0.838100 / [0.819908; 0.854118] | 2.915714 | 8925 | 94.1686 | 0 | [policy_summary.csv](../../artifacts/stage4_6/train/policy_summary.csv) |
| A/Train | 3061 | Per-query exact | Fixed50 | 0.831668 / [0.813469; 0.848112] | 2.747468 | 8410 | 94.5051 | 0 | [policy_summary.csv](../../artifacts/stage4_6/train/policy_summary.csv) |
| A/Train | 3061 | Mean-quality exact | Fixed50 | 0.780584 / [0.758545; 0.799819] | 0.955570 | 2925 | 98.0889 | 359 | [policy_summary.csv](../../artifacts/stage4_6/train/policy_summary.csv) |
| A/Train | 3061 | Quality constrained99% | Fixed50 | 0.772746 / [0.750302; 0.792076] | 0.849396 | 2600 | 98.3012 | 420 | [policy_summary.csv](../../artifacts/stage4_6/train/policy_summary.csv) |


Depth Quality Oracle=0,838100, Gap к Fixed50=0,057570, 95% ДИ [0,051765; 0,063807]. При минимальной depth среди optimal sets требуется 8925 pairs, mean depth2,915714. Binary Oracle требует 42450 pairs, потому что единственное положительное action стоит сразу 50. Per-query preservation требует 8410 pairs и даёт 0,831668: оно сохраняет Q50 на каждом запросе и иногда выбирает более качественный дешёвый action, но не обязано достигать maxQ.

Распределение minimum preserving depth: 0 — 2212, 5 — 554, 10 — 161, 20 — 89, 50 — 45. Следовательно, только 45/3061 требуют depth50 для достижения наблюдаемого Q50 в текущем action pool и labels. Это не утверждение, что остальные запросы гарантированно не требуют полного reranking в реальной системе. Например, all-zero по depth pool236 не различает неизвестные семантически полезные контексты.

На Train 116 запросов имеют немонотонное качество по соседним depths; 1795 имеют одинаковое качество на всех depths, 2659 имеют optimal ties. Числа all-zero различаются по pool: исходные четыре стратегии 225, binary262, depth236; промежуточные depths «спасают» 26 binary all-zero. Это согласованные свойства разных множеств действий, а не ошибка сводок. Нельзя использовать единственное число all-zero без определения pool.

![Минимальная глубина](figures/10_minimum_depth.png)

### 3. Ограничения среднего качества и цена индивидуальных потерь

Mean-preserving Oracle обрабатывает 2925 pairs, quality0,780584≥0,780530, saving98,0889%. При этом **359 запросов ухудшаются**; потери компенсируются gains других запросов. При relative retention99% используются 2600 pairs, quality0,772746, achieved retention99,0028%; 420 запросов ухудшаются. Это существенное отличие от per-query preservation с нулём ухудшений по той же метрике.

| Dataset/cohort | N | Allowed relative loss,% | Comparator | Achieved nDCG5,0–1 | Pairs,total | Saving,% | Harmful queries | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A/Train | 3061 | 0 | Fixed50 | 0.780584 | 2925 | 98.0889 | 359 | [quality_constraints.csv](../../artifacts/stage4_6/train/quality_constraints.csv) |
| A/Train | 3061 | 0.5 | Fixed50 | 0.776725 | 2765 | 98.1934 | 389 | [quality_constraints.csv](../../artifacts/stage4_6/train/quality_constraints.csv) |
| A/Train | 3061 | 1.0 | Fixed50 | 0.772746 | 2600 | 98.3012 | 420 | [quality_constraints.csv](../../artifacts/stage4_6/train/quality_constraints.csv) |
| A/Train | 3061 | 2.0 | Fixed50 | 0.765030 | 2280 | 98.5103 | 484 | [quality_constraints.csv](../../artifacts/stage4_6/train/quality_constraints.csv) |
| A/Train | 3061 | 3.0 | Fixed50 | 0.757193 | 1955 | 98.7226 | 546 | [quality_constraints.csv](../../artifacts/stage4_6/train/quality_constraints.csv) |
| A/Train | 3061 | 5.0 | Fixed50 | 0.741659 | 1435 | 99.0624 | 625 | [quality_constraints.csv](../../artifacts/stage4_6/train/quality_constraints.csv) |


Зарегистрированный coarse pair budget grid0/10/20/…/100% уже при 10% бюджета Train достигает максимального depth quality с 8925 pairs; нельзя на основании соединяющей линии утверждать, что дополнительно рассчитана плотная frontier между 0 и 10%. Сохранённые terminal DP states обеспечивают оптимизацию выбранных задач; рисунок показывает только исходные опубликованные grid points. Random controls seeds42–46 и соседние fixed mixtures не выбирались по quality. Их результаты находятся в `random_mixtures.csv`, а сохранённые allocations позволяют сравнивать одинаковый pair budget без приписывания hindsight random-политике.

![Cost oracle](figures/12_quality_cost.png)

![Fixed и Oracle](figures/13_fixed_vs_oracle.png)

![Чувствительность к margin](figures/14_margin_saving.png)

### 4. Проценты и разные знаменатели

153050=3061×50 — full pair budget. Fixed20 использует 61220 pairs, экономит 91830, или 60% от 153050. Oracle99% использует 2600, экономит 150450, или 98,3012% от 153050. Разность 98,3012%−60%=**38,3012 процентного пункта**, не «38,3012% ускорения».

Относительно оставшихся расходов Fixed20 дополнительное сокращение равно (61220−2600)/61220=**95,7530% его пар**. Эти две формы описывают один переход, но имеют разные знаменатели. Ни 98,3012%, ни 95,7530% не являются измеренной экономией GPU времени, энергии или end-to-end latency будущего контроллера.


## Вычислительная эффективность

### 1. Режим измерения

Fixed-depth benchmark проведён на NVIDIA GeForce RTX3060 Laptop6144MiB и AMD Ryzen7 5800H. Linux/Python3.12.3, PyTorch2.16.0, CUDA build13.2, Transformers4.57.6; аппаратный snapshot отдельно показывает CUDA UMD13.5 — это разные уровни версии, которые нельзя смешивать. Precision FP16, request batch1, pair batch1, CPU/BLAS threads4. Модели и индексы резидентны; query result и query embedding cache не используются. Это warm-query режим с повторным реальным исполнением, а не cached trace latency.

Train300 label-blind membership сохранён до измерений; отдельные 20 queries служат прогреву. Основной randomized schedule включает 300×5×3=4500 executions;100 warmups и 240 batch-control executions учтены отдельно. CUDA synchronization до/после query timer, model loading, serialization и resource sampling вне интервала. Две quality replay sessions и утрата полного первого hardware snapshot описаны в provenance note; все timing cells относятся к continuation session с сохранённым полным capture. Частоты и power наблюдались, но не были заблокированы; desktop workload и thermal dynamics ограничивают переносимость.

| Dataset/cohort | N queries / executions | Depth | Comparator | Mean,ms | p50,ms | p95,ms | p99,ms | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A/Train matched | 300 / 900 | 0 | Fixed50 batch1 | 48.304396 | 37.195177 | 241.354819 | 252.758593 | [raw_timing_resources.csv](../../artifacts/stage4_6/benchmark_original/raw_timing_resources.csv) |
| A/Train matched | 300 / 900 | 5 | Fixed50 batch1 | 150.592381 | 138.220055 | 325.326413 | 359.710330 | [raw_timing_resources.csv](../../artifacts/stage4_6/benchmark_original/raw_timing_resources.csv) |
| A/Train matched | 300 / 900 | 10 | Fixed50 batch1 | 261.621607 | 247.487757 | 414.853550 | 465.917255 | [raw_timing_resources.csv](../../artifacts/stage4_6/benchmark_original/raw_timing_resources.csv) |
| A/Train matched | 300 / 900 | 20 | Fixed50 batch1 | 487.308072 | 471.905906 | 631.360144 | 723.254920 | [raw_timing_resources.csv](../../artifacts/stage4_6/benchmark_original/raw_timing_resources.csv) |
| A/Train matched | 300 / 900 | 50 | Fixed50 batch1 | 1179.659558 | 1155.965538 | 1440.208141 | 1568.938966 | [raw_timing_resources.csv](../../artifacts/stage4_6/benchmark_original/raw_timing_resources.csv) |


Для Fixed20/Fixed50 mean reduction58,6908%, 95% ДИ [58,2901%;59,0855%], mean speedup≈2,42077×; p95 reduction56,1619%. Ratio20/50 p95=0,438381, ДИ [0,427871;0,450912]. Mean ratio=0,413092, ДИ [0,409145;0,417099], runtime Holm p=0,0004. Это подтверждает полезность фиксированного уменьшения глубины в данном режиме; параметры и overhead adaptive controller в этих измерениях отсутствуют.

![Mean latency](figures/07_depth_mean_latency.png)

![p95 latency](figures/08_depth_p95_latency.png)

### 2. Совместимый matched cohort

| Dataset/cohort | N | Depth | Comparator | nDCG5,0–1 | Mean latency,ms | p95,ms | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A/matched Train300 | 300 | 0 | Fixed50 | 0.673786 | 48.304396 | 241.354819 | [matched join](data/matched_train300.csv) |
| A/matched Train300 | 300 | 5 | Fixed50 | 0.726177 | 150.592381 | 325.326413 | [matched join](data/matched_train300.csv) |
| A/matched Train300 | 300 | 10 | Fixed50 | 0.765034 | 261.621607 | 414.853550 | [matched join](data/matched_train300.csv) |
| A/matched Train300 | 300 | 20 | Fixed50 | 0.769274 | 487.308072 | 631.360144 | [matched join](data/matched_train300.csv) |
| A/matched Train300 | 300 | 50 | Fixed50 | 0.766714 | 1179.659558 | 1440.208141 | [matched join](data/matched_train300.csv) |


Quality Train3061 и timings Train300 публикуются раздельно. Для совместных утверждений используются только эти 300 IDs и соответствующие quality rows, как в таблице. В этом matched cohort Fixed20 имеет nDCG5=0,769274, а Fixed50=0,766714; это описательное свойство данных 300, которое не заменяет Train3061 result. Для них measured-input Oracle строится по среднему трёх timings/action; его условная оптимизация не превращает выбранную смесь в выполненную online policy. Нельзя брать nDCG0,776163 на 3061 и 1179,660/487,308 мс на 300 и называть их одной matched оценкой.

### 3. Batching и ресурсы

На disjoint20 warmup queries, Fixed50, три повтора/control batch средняя latency batch1/4/8/16 равна 1122,491/1315,420/1433,167/1458,744 мс. Для 4/8/16 имеются 60/60 score deviations на batch; rank deviations6/3/3 соответственно. OOM0, execution failures0. Только batch1 strict-compatible и одновременно fastest. Поэтому он сохранён; нового второго 4500 benchmark на той же batch не было. Более крупный batch на другом устройстве может иметь иную эффективность: этот результат локален для конкретных длин и padding.

Observed peak GPU allocated bytes для depth0=2272925184, depth20=2309231616 и depth50=2309231616; reserved2413821952, process RSS high-water5197606912. Это perquery maximum/resident-memory indicators, не независимые memory means и не доказательство экономии VRAM. CPU process ms измерены, но не являются общей CPU utilization. GPU utilization/power snapshots не являются интегральной энергией; pure GPU time, throughput и энергия в новом benchmark не измерены. Компонентные timings4.4A можно использовать только как отдельную диагностическую иллюстрацию стоимости reranker, не суммировать с 4.6B.


## Анализ переносимости

На Validation745 depth50=0,831420, depth20=0,823573, retention99,0562%; depth Oracle0,888679. Oracle99% экономит 98,3221% pairs. Fixed20 был выбран на Train и не перенастраивался по Validation; однако Validation уже многократно раскрыта, поэтому это development replication, а не независимый итоговый Test. У 13 запросов minimum preserving depth50; 28 немонотонны, 27 all-zero по depth pool.

На FreshStack203 Fixed0/5/10/20/50=0,227914/0,221524/0,195926/0,175823/0,147045; depth Oracle0,323495. Fixed0 является более сильным наблюдаемым comparator, чем Full50, и не использует reranker pairs. Mean-quality Oracle относительно 99% Full50 выбирает 0 pairs — то же решение уже достигается фиксированным RRF. Это не демонстрирует необходимость адаптивной оптимизации на этом корпусе.

![Разные datasets](figures/09_dataset_comparison.png)

Различия совместимы с несколькими объяснениями: single-anchor labels против published binary aggregation, неполные judgments, иной формат и длина запросов, corpus/domain shift, распределение известных positives в candidates, взаимодействие конкретной модели с этими текстами. Эти объяснения не были экспериментально изолированы. Нельзя назвать различия установленным причинным эффектом датасета или доказанным ухудшением reranker по истинной семантической релевантности.

FS-TEXT-VERSION-PROVENANCE-001 сохраняется. Конфликтующий ID имеет native grade0 у одного запроса и отсутствует в исходных RRF/reranker Top50; он не меняет positive IDCG текущей binary depth evaluation. Но неоднозначность text version и косвенное историческое влияние индекса этим не сняты. Published official LangChain test осознанно раскрыт как external development pilot; другие домены и исходный Test не использовались. Никакой общей средней по Dataset A и FreshStack здесь нет.


## Успешность Oracle-эксперимента

Полный исходный gate зарегистрирован до outcomes в [ORACLE_DEPTH_PROTOCOL_FULL.md, §16](../depth/ORACLE_DEPTH_PROTOCOL_FULL.md). Он требует одновременно полезного economical fixed и достаточного дополнительного reserve. Проверка не вводит новых порогов.

| Критерий | Dataset/cohort/N | Comparator | Единицы | Зарегистрированное требование | Фактический результат | Статус | Источник |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Observed retention | A/Train/3061 | Fixed50 | % | ≥99 | 99,4405 | PASS screen | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| Fixed pair saving | A/Train/3061 | Fixed50 | % пар | ≥30 | 60 | PASS | [fixed_quality.csv](../../artifacts/stage4_6/train/fixed_quality.csv) |
| Observed fixed latency reduction | A/matched Train/300 | Fixed50 strict-compatible batch1 | % mean ms | ≥20 | 58,6908 | PASS | [comparisons.csv](../../artifacts/stage4_6/benchmark_original/comparisons.csv) |
| Additional Oracle reserve99% | A/Train/3061 | Fixed20, denominator Fixed50 | п.п. пар к Full50 | ≥10 | 38,3012 | PASS hindsight | [decision_gate.json](../../artifacts/stage4_6/decision_gate.json) |
| Own runtime compatibility | A/matched Train/300 | New quality replay | queries | Все 300 | 300/300 | PASS | [compatibility.json](../../artifacts/stage4_6/benchmark_original/compatibility.json) |


1. **Инженерная реализуемость:** полный depth contract, real prefix checks,4500 timings и all300 own compatibility выполнены; Fixed20 ускорен фактически.
2. **Теоретический резерв:** exact pair DP выявил дополнительную экономию 38,3012 п.п. против Fixed20 при 99% observed mean quality; порог 10 п.п. выполнен.
3. **Основание для следующего исследования:** GO означает, что постановка разработки контроллера заслуживает отдельной проверки. Это не разрешение запуска следующей стадии.
4. **Эффективность обученного метода:** отсутствует. Контроллер глубины не обучен, его runtime не измерен, независимая H2 не подтверждена.

Следовательно, Oracle-эксперимент **успешно завершён в зарегистрированных exploratory пределах**. Это не успех отрицательной RAAR policy, не подтверждение H1 и не снятие Production HOLD. Сильный economical fixed является обязательным comparator будущей работы: выигрыш только к дорогому Full50 может полностью объясняться фиксированным уменьшением depth.


## Ограничения и угрозы валидности

### 1. Internal validity

Неполный historical Top50 Dataset A не позволяет проверить тождество всего старого candidate universe. Endpoint-compatible replay и 80 prefix checks уменьшают риск, но не восстанавливают отсутствующую историю. Для будущих экспериментов нужно заранее архивировать полные IDs, text hashes, raw scores, tie policy и model/runtime versions. Согласованная amendment должна оставаться отдельным документом со временем решения.

FP16 и batch-dependent kernels дают score/rank deviations; наблюдаемая compatibility относится к выбранному batch1. Следует регистрировать precision и tolerances до анализа, сохранять failure rows и не выбирать удобный subset после проверки. Warm-cache, resident models и hardware load ограничивают интерпретацию latency; нужны отдельные cold-start и deployment benchmarks, а не пересчёт старых timings под новыми assumptions.

Source-component dependence учтена bootstrap, но semantic paraphrases и shared facts могут пересекать компоненты. Будущая проверка требует более полных family/version groups. Сохранённые manifests, deterministic policies, exact budget checks и независимые numerical verifiers уменьшают риск программной ошибки, но не устраняют ошибку измерительного конструкта labels.

### 2. External validity

Исследовано мало корпусов; Kubernetes и LangChain отличаются сразу по многим признакам. Раскрытые Validation745 и official FreshStack test pilot не являются независимой финальной проверкой. Повторный development-анализ повышает риск исследовательского переобучения. Снижение риска — новый отдельно согласованный holdout и замороженный метод до доступа, без автоматического использования закрытых доменов.

FS-TEXT-VERSION-PROVENANCE-001 остаётся открытым. Last-row-wins воспроизводит official loader, но не устанавливает единственную истинную версию текста. Для confirmatory benchmark нужны version-aligned corpus/qrels либо явно согласованная provenance policy. Отсутствие конфликтующего ID в Top50 не снимает все возможные исторические эффекты индекса.

Одна RTX3060 Laptop, max length8192, pair batch1, ограниченные CPU threads и desktop workload не характеризуют серверную throughput, много-GPU режимы или другую precision. Для переноса нужны новые отдельно разрешённые matched measurements; pair saving не следует масштабировать линейно в GPU milliseconds.

### 3. Construct validity

Weak Source Anchor labels, неизвестная релевантность unjudged chunks и неполное pooling могут поощрять поиск единственного anchor вместо лучшего evidence. Unknown gain0 — числовое соглашение, не проверенная нерелевантность. Для уменьшения угрозы нужны независимые градуированные judgments и audit pooling полноты по отдельно утверждённому плану; текущая работа их не создаёт.

All-zero outcomes не означают, что вопрос не имеет ответа или что depth0 безопасна. Ties и малый action pool дают много наблюдаемых равенств; full optimal sets информативнее искусственного единственного класса. Среднее качество допускает значительные individual losses, что особенно существенно для команд/конфигураций. Нужны заранее определённые safety strata и разбор ошибок, без posthoc изменения targets.

Retrieval nDCG не равен качеству сгенерированных ответов. Pair count не равен ресурсам в целом; process CPU ms не равен utilisation; peak VRAM не равен энергии. Нужны отдельные end-to-end answer и resource measurements, если эти construct входят в будущие claims.

### 4. Statistical conclusion validity

Development confidence intervals условны по текущим judgments и replay outcomes. Много исторических экспериментов и раскрытых cohorts ограничивают возможность posthoc confirmatory интерпретации. Holm применён внутри первоначальных families; он не превращает всю исследовательскую историю в один защищённый confirmatory поиск. Следует заранее определить endpoints, margins и budget новой стадии и не подменять negative primary лучшим secondary.

Observed retention99,4405% не доказывает NI99%: сохранённый 95% ДИ [98,999962%;99,853307%] включает значения ниже 99%. Разница очень мала численно, но округлять нижнюю границу вверх и объявлять статистическое подтверждение нельзя. Имеет значение и селекция Fixed20 по тем же Train outcomes. Для H2 нужен новый заранее согласованный paired NI design.

Oracle CI не охватывает learnability gap. Независимый обученный controller может расходовать больше пар, иметь меньшую точность и дополнительную latency; progressive probe может поглотить reserve. До реализации нельзя заявлять «адаптивный метод экономит 98% ресурсов» или гарантированное достижение Oracle. Научно обоснован следующий вопрос исследования, а не заранее известен его ответ.


## Выводы главы

Фиксированное уменьшение depth50→20 имеет фактически измеренный эффект latency; наблюдаемое сохранение качества проверено отдельно на Train3061 и matched300. Exact cost-aware Oracle устанавливает дополнительный pair reserve против сильного Fixed20. Это научно обосновывает проверку адаптивного управления, но не доказывает ни learnability, ни независимую non-inferiority, ни answer quality. Дальнейшая H2 требует новой регистрации и отдельно разрешённой оценки; отрицательные предыдущие результаты сохраняют свой статус.

Библиографический контекст: lewis2020rag, robertson2009bm25, cormack2009rrf, karpukhin2020dpr из[библиографии проекта](../../thesis/references.bib). Новые библиографические сведения не добавлялись.
