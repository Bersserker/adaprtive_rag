# Уточнение исследовательской гипотезы

Статус: **PROPOSED / REQUIRES APPROVAL**. Это проект дальнейшей проверки, не amendment исторического протокола и не разрешение экспериментов.

## Исходная H1 и её статус

H1: query-dependent выбор из BM25, Dense, Hybrid RRF, Hybrid Rerank обеспечивает ≥+0,02 absolute nDCG@5 к Best Fixed, положительную нижнюю границу paired95% CI и online p95≤1,2×Fixed. Источник: [PROTOCOL.yaml](../../oracl/PROTOCOL.yaml). Ранее предложенные Recall@5/mean-latency критерии не сливаются с этой формулировкой. Исторический draft и confirmatory freeze не переписаны.

Primary Ridge Validation745 Δ+0,004274,CI[−0,005051;0,015473]; grouped OOF robust/nonlinear/probe подходы не достигли+0,02. RAAR RUN/SKIP development gate FAIL. **H1 не подтверждена** выполненными exploratory исследованиями. Это не доказательство отсутствия любой адаптивной зависимости; конечный поиск ограничен представлениями, бюджетом и weak labels.

## Обоснование отдельной постановки

Fixed20 уже сокращает 60% пар и 58,6908% measured mean latency к Full50; Oracle99% показывает ещё 38,3012 п.п. pair reserve в знаменателе Full50. Следовательно, разумно исследовать качество–стоимость, сохраняя статус H1. Вопрос H2 не выбран вместо H1 для объявления её успешной: к нему нужен отдельный endpoint, comparator и независимый эксперимент.

## Проблема и цель

Фиксированное полное переранжирование тратит одинаковый объём работы на запросы с различной наблюдаемой потребностью в depth. Цель — разработать и экспериментально оценить управление глубиной, снижающее latency и число оцениваемых пар при допустимом и заранее обоснованном снижении retrieval quality.

## Четыре формулировки H2

**Научная:** адаптивный выбор depth на основании query и промежуточных результатов извлечения позволяет уменьшить время извлечения и вычислительный объём при сохранении качества в установленных допустимых пределах относительно сильной fixed стратегии.

**Для презентации:** «Переранжировать необходимое число кандидатов для каждого запроса, сохраняя качество и сокращая задержку».

**Математическая:** πθ(hq)∈{0,5,10,20,50}, min E[Lπ], при E[Qπ]≥ρE[Qf] и tail-safety constraint. hq включает только реально доступные признаки; цена их получения входит в Lπ. Для progressive стоимости всех исполненных increments и решений суммируются, старые scores переиспользуются.

**Операциональная:** замороженная policy на независимо согласованной группе queries одновременно проходит quality NI и measured latency superiority против Fixed20, а также заранее установленный pairs и p95 safety gate. Fixed50 — secondary historical comparator. Успех только против Full50 недостаточен: fixed20 без обучения уже получает существенное ускорение.

## Проект критериев

| Dataset/cohort/N | Метрика | Единицы | Comparator Fixed50 | Comparator Fixed20 | Статус/Источник |
| --- | --- | --- | --- | --- | --- |
| Будущий independent; N TBD | Relative quality retention | % | ≥99 | ≥99 | PROPOSED / REQUIRES APPROVAL; этот проект |
| Будущий matched online; N TBD | Mean latency reduction | % | ≥20 | ≥15 | PROPOSED / REQUIRES APPROVAL; этот проект |
| Будущий independent; N TBD | Reranker pair saving | % | ≥30 | ≥20 | PROPOSED / REQUIRES APPROVAL; этот проект |
| Будущий matched online; N TBD | p95 latency | ms / ratio | Safety bound TBD | Safety bound TBD | PROPOSED / REQUIRES APPROVAL; этот проект |


Primary quality endpoint — macro mean nDCG@5; primary efficiency — measured mean полного query-to-context path, включая probe/features/router. Secondary — Recall1/3/5/10, MRR5, success, individual severe losses, pairs/calls, p50/p95/p99, throughput в отдельном режиме, RAM/VRAM/CPU/GPU, энергия только если корректно измерена. Критерий 1% не становится confirmatory от совпадения с Oracle screen: его rationale требует обсуждения технических ошибок, чувствительности метрики и независимых judgments.

## Нулевая и альтернативная гипотезы

Для query i и comparator f задать t_i=Q_iπ−ρQ_if. H0Q:E[t]≤0, H1Q:E[t]>0. При proposedρ=0,99 NI принимается только если заранее определённая односторонняя lower confidence bound E[t] строго>0. Тест разности Qπ−Qf на отсутствие significance не является NI. Ratio из двух средних и среднее индивидуальных ratios — разные endpoints.

Для latency задать u_i=mean_repeat(L_iπ)−(1−γ)mean_repeat(L_if). H0L:E[u]≥0, H1L:E[u]<0. Требуется односторонняя upper bound<0; proposedγ=0,15 против Fixed20. Для p95 нужен самостоятельный заранее согласованный safety bound и paired group resampling всей latency distribution. Нельзя тестировать mean и объявлять подтверждённым хвост.

Paired source-group bootstrap является предлагаемой процедурой с сохранением repeats внутри query. Уровеньα, односторонний CI, минимум групп, работа с failure/censoring и power нужно зафиксировать до evaluation. При сильной асимметрии/малом числе групп следует оценить coverage и рассмотреть cluster-robust либо иные заранее согласованные процедуры. Никаких новых confirmatory p здесь не рассчитано.

Совместный успех — пересечение quality и efficiency условий. Intersection–union позволяет проверять необходимые co-primary компоненты на одномα для их конъюнкции; поиск среди нескольких controllers/operating points/comparators требует отдельного multiplicity control. Предлагается одна primary policy и Fixed20; остальные сравнения secondary с Holm или иерархией, определённой заранее.

## Независимость, мощность и воспроизводимость

Sample size рассчитывать по paired variance t/u и source-component dependence, target power, margins иα. Не считать 3repeats тремя независимыми queries. Использовать development только для планирования variance; не выбирать N/margins по результатам будущего holdout. Зафиксировать модель, features, prompt-free inference, runtime, missing/unknown policy, exact cohorts и qrels provenance до доступа.

Нужен новый отдельно разрешённый independent evaluation; текущие Validation/FreshStack раскрыты. Human reference должен иметь evidence provenance и проверку достаточности pooling. Test/Audit/Calibration не открывать. До отдельного решения пользователя **HOLD**, H2 непроверена, контроллер глубины не обучен.
