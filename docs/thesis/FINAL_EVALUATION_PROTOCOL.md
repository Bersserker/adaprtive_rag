# Проект независимой финальной оценки

Статус: **AWAITING_AUTHORIZATION — нет допущенного адаптивного кандидата**.
Stage4.4B gate FAIL. Это методологический план, а не разрешение открыть Test.
Сохранённый full-Train C — Ridge α10 с Always RUN, rejected для эффективности.
Точные model/scaler/schema SHA и threshold сохранены в
`artifacts/stage4_5/candidate_readiness.json`.

## Кандидат, comparator и данные

Перед запуском нужен конкретный допущенный кандидат с model/scaler/A2/schema/
code/config/threshold hashes. Fixed остаётся hybrid_rerank. Secondary baselines:
Always RRF/BM25/Dense, Random при сопоставимых calls и исторический Primary только
при отдельно разрешённом independent inference. Прежние Validation и LangChain
уже раскрыты как development и не могут стать независимым Test задним числом.
Нужна новая авторизованная выборка либо существующий sealed cohort после проверки
group/paraphrase/version isolation по разрешённым metadata.

## Labels и unknown

Предпочтительны blinded graded pool judgments, охватывающие diverse retrieval,
с исходным evidence и scale0–3. Несколько reviewers, agreement и adjudication
сообщаются только при фактическом наличии; один reviewer не expert consensus.
Unjudged — unknown, не verified negative. Eligibility, zero-IDCG, completeness,
scoring и failure rules замораживаются до раскрытия labels. Новая human/LLM
разметка данным документом не разрешается.

## Endpoints и критерии

H1: ΔnDCG5≥+.02, lower paired95%CI>0, зарегистрированная multiplicity и
measured p95≤1.2×Fixed. H2 предлагается как совместное выполнение quality
non-inferiority и practically meaningful measured efficiency. Margin ε нужно
обосновать через ценность контекста и допустимые downstream ошибки до Test.
Development сетка .005/.01/.02 сама такого обоснования не даёт.

Quality criterion: lower one-sided confidence bound Δquality>−ε. Возможный
efficiency target — минимум20% mean latency reduction и30% actual call saving,
с заранее согласованными confidence bounds. Tail proposal — upper paired CI
p95 ratio≤1.0 либо другая обоснованная граница, выбранная до Test. NI, mean
efficiency и tail оцениваются раздельно. Неотклонение разницы от нуля не есть NI.
Конкретные ε, alpha allocation и границы пока не утверждены.

## Статистика и достаточность выборки

Выбрать одного кандидата и один Fixed. Paired group inference сохраняет связи
query/action. Для H2 intersection-union успех возможен только при выполнении
обоих co-primary условий. Для H1/H2 и secondary families заранее определить
alpha allocation/Holm. Нельзя выбрать multiplicity после просмотра Test.

Размер выборки нельзя выдумать. На разрешённом pilot оценить variance paired
group differences, учесть ICC, размеры групп и label uncertainty; провести
power simulations при разных ε и plausible effects. Для независимых query units
нормальный ориентир n≈[(z_(1−α)+z_(1−β))σ_D/(Δ_true+ε)]² требует расширения
для cluster design и неопределённости σ. Это planning formula, не доказанный N.
Дополнительно оценить достаточность p95/p99 и ожидаемую missing-coverage долю.
Размер и состав независимого cohort остаются неутверждёнными.

## Runtime, ошибки и совместимость

Новые matched controls и adaptive выполняются в одной сессии, на одинаковом
hardware/cache/precision/thread policy. Полный E2E timer с CUDA sync включает
probe, features, router и fallback. Actual calls/pairs и throughput фиксируются
непосредственно; старые timings не заменяют новые controls.

Failed retrieval не подменяется нулём. Router failure вызывает logged Fixed
fallback на уже полученных candidates с учётом цены. Compatibility deviations
сохраняются; strict joint intersection раскрывает причины, IDs и размеры,
не превращаясь в скрытое исключение неудобных запросов.

## Возможные выводы и требуемое решение

Предусмотрены H1 PASS/H2 PASS; H1 FAIL/H2 PASS; quality PASS/efficiency FAIL;
quality FAIL/efficiency PASS; оба FAIL; недостаточная мощность. Каждый результат
допустим; margin и endpoints не меняются для получения удобного вывода.

Сейчас простой запрос «запустить Test текущего кандидата» необоснован: кандидат
не прошёл development gate. Сначала требуется отдельное решение о принятии
ограниченного отрицательного результата либо научно обоснованном новом этапе.
Допущенный кандидат, labels, margin, power и открытие Test затем потребуют
следующего явного согласования. Никаких новых runs этот документ не разрешает.
