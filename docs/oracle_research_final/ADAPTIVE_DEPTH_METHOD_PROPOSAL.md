# Adaptive Depth Reranking for Technical Documentation RAG

**PROPOSED / REQUIRES APPROVAL.** Предлагаемая архитектура; реализация, fit, probe-aware calculations и online benchmark не выполнены в данном задании.

## Контракт и предмет адаптации

Общий retrieval выполняет BM25 Top50 и Dense Top50 с одним query embedding; RRF60 формирует ordered cap50. Модели/корпус/чанки/IDs остаются замороженными в пределах отдельного будущего протокола. Контроллер выбирает объём cross-encoder scoring, а не новую стратегию candidate generation. K={0,5,10,20,50}; score prefix сортируется по−raw_logit, затем chunk ID, suffix остаётся в RRF порядке; returnTop10/context5. При коротком списке cost=min(k,Nc).

Нельзя смешивать RRF score и logit в одной сортировке. Любое изменение контракта, моделей, max length, numerical tolerance или candidate depth является новой методологией, а не автоматической оптимизацией уже зарегистрированных результатов.

![Архитектура](figures/15_architecture.png)

## Static controller

Вход: query features и реально доступные до rerank признаки BM25/Dense/RRF. Одно решение выбирает 0/5/10/20/50. Возможны лёгкая utility/cost regression или ordinal decision model; конкретное семейство и fit budget ещё не выбраны. Сильные стороны — один router call, возможность depth0 и простое выполнение одного prefix. Риски — недостаточная информация, shift технических features и высокий harm от недооценки нужной глубины.

Query features могут описывать длину и технические конструкции. Retrieval features — пересечение/согласованность rankings, score distribution и concentration. Chunk IDs допускаются как ключи множеств для overlap, но не как обучаемые идентификаторы источника. Нельзя включать anchor ID, reference answer, qrels, будущую quality или outcome полного rerank. Query embedding переиспользуется; его стоимость не оплачивается второй раз, но и не исключается из общего latency.

## Progressive controller

Начальный probe, например 5, оплачивается до решения. После score5 контроллер STOP либо расширяет до 10; далее возможны 20 и 50. Scores уже оценённых пар кешируются в пределах запроса. Инкременты 5→10→20→50 имеют 5+5+10+30=50 уникальных пар, а не 5+10+20+50=85. Это счёт пар; повторная tokenization старого prefix или kernel overhead могут всё равно возникать при неосторожной реализации.

Доступные признаки — score margins, дисперсия/энтропия как числовые summaries с отдельно определённым преобразованием logits, rank agreement и stability между исполненными steps. Logit не является calibrated probability relevance. Stability может отражать одинаково неверную выдачу, поэтому stop confidence требует эмпирической проверки. Признаки неисполненного next step недоступны бесплатно.

Сильная сторона — более информативные intermediate signals. Слабые — обязательный probe floor, несколько decision points, последовательные GPU launches, loss of batch efficiency, cumulative tokenization и tail latency. Если будущая архитектура допускает depth0, решение о нём должно быть принято **до** обязательного rerank probe; нельзя вычитать уже выполненные 5 пар из учёта.

## Предлагаемая cost accounting

Lπ = Lquery + Lcandidate + Σexecuted(Ltokenize_increment + Lscore_increment + Ldecision) + Lrank/context. Lquery и Lcandidate общие, но реально оплачены. Число calls зависит от числа расширений; pairs равно количеству уникально оценённых пар при корректном reuse. Для server batching важна interaction между requests; его throughput нельзя вывести из sequential single-query latency.

В будущем логировать по запросу action history, доступные на каждом шаге features, уникальные пары, numerical scores, решения/uncertainty, компонентные timings и errors. Резидентная память weights не исчезает при уменьшении depth; energy claims требуют интегрального measurement, а не multiplication pair ratio.

## Обучение и baselines: проект

Сравнить fixed0/5/10/20/50, Fixed20 как primary, Fixed50 как historical, заранее заданные эвристики, label-blind random depth с сопоставимым actual/expected budget, Static и Progressive. Набор random seeds фиксировать заранее, не выбирать лучший. Oracle остаётся hindsight reference и не участвует в inference.

Targets допускают cost-sensitive optimal sets или utility vectors; minimum-depth tie label не является уникальным semantic truth. Mean-quality optimization может компенсировать индивидуальные losses; для технических запросов нужен согласованный safety механизм. All-zero не обозначать «лёгкими»; missing outcomes не заполнять 0. Source Anchor targets остаются surrogate до независимой проверки.

Train-only grouped nested CV, те же source components при подтверждении пригодности, foldTrain-only scaler/vocabulary/OOD references. Ограниченный model budget регистрируется до fit. Выбор гиперпараметров и thresholds только inner; outer OOF для оценки. Fixed20 не менять по внешним results. Проверить feature identity между offline и online, а также отсутствие скрытого prefix rescore.

## Порядок проверок

Сначала отдельный Probe-Aware Oracle: mandatory5/10 и доступные post-probe actions, без oracle magic features. Затем feature feasibility и overhead budget; после отдельного решения — controller fit. Только прошедший development gate frozen кандидат допускается к отдельно разрешённому online matched benchmark. Последний должен включать controller и probe, real repetitions и tail-safety; quality–latency replay Oracle не заменяет измерение.

## Научный статус

Сегодня подтверждены action reconstruction и эффективность fixed20 на одном аппаратном режиме, установлен pair Oracle reserve. Это обосновывает разработку, но не доказывает новизну, learnability, portable runtime, semantic safety или H2. Ни один предлагаемый controller здесь не объявляется разработанным методом. **HOLD сохранён; следующие этапы не запускаются автоматически.**
