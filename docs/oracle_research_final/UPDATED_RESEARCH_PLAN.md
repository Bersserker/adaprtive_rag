# Обновлённый план оставшихся исследований

30 декабря 2026 года. **PROPOSED / REQUIRES APPROVAL**. Oracle depth feasibility завершён SUCCESS/GO; дальнейшее выполнение не разрешено этим документом. H1 сохранена, H2 не проверена; автоматический Production остаётся HOLD.

## Завершённое основание

Последовательность выполненных работ: quality Oracle → ограниченные query-only baselines → диагностика ошибок и feature shift → robust/OOD/nonlinear/probe grouped OOF → measured quality–efficiency feasibility → отрицательный gate бинарной RAAR policy → depth Oracle и fixed-depth benchmark. Существующие outputs неизменяемы. Отрицательный RAAR gate не переоценивается с новыми thresholds. Fixed20 выбран только на Train по observed retention99% screen; это ещё не доказанная независимая NI.

Оставшийся план разрабатывает H2 об эффективности управления глубиной. Он не продолжает автоматически поиск более удачной query-only модели и не возвращает раскрытым Validation/FreshStack статус независимых выборок.

## Stage 4.6C.1 — Probe-Aware Oracle

Предпосылка: отдельная авторизация и регистрация action pool, costs, qrels mode, comparator и достаточного reserve до расчётов. Задача — оценить residual reserve при mandatory initial depth5 либо 10 с оплатой получения промежуточных признаков. Если пять пар уже обработаны, нельзя считать итоговое решение depth0 отсутствием выполненной работы.

Нужны exact pair accounting, доступность информации по шагам, solver status/bounds и явно определённый cohort. Сравнение проводится с сильным Fixed20, дополнительно с Full50 и probe-floor fixed. Результат — отчёт по reserve, sensitivity и overhead budget. Gate — заранее согласованный практически достаточный запас после оплаты probe. При недостаточном запасе следует остановиться и сохранить отрицательный результат, не менять margin ради продолжения.

**Никаких новых Probe-Aware Oracle расчётов в текущем комплекте нет.** Сохранённый zero-probe Oracle нельзя использовать как результат этого этапа.

## Stage 4.6C.2 — Feature Engineering

Зависит от полезного probe-aware reserve. До извлечения и fit зафиксировать query/retrieval/cross-encoder features, availability DAG, feature costs и leakage guards. Предлагаемые группы — технические характеристики запроса, overlap/score summaries исходного поиска, score distributions и margins реально исполненного prefix, rank agreement и ranking stability.

Проверить численную устойчивость FP16, отсутствие qrels/answer/source-label inputs, идентичность offline и online features. Chunk IDs допустимы только как ключи сопоставления, а не скрытые target indicators. Query embedding переиспользуется между features и retrieval. Прототип overhead measurements и любые дополнительные scorings требуют отдельной авторизации. Gate — корректность provenance и приемлемый overhead; нельзя подбирать признаки по будущему holdout.

## Stage 4.6C.3 — Controller Development

Зависит от C.1/C.2 и нового frozen model budget. Baselines: Fixed20 как primary, Fixed50 как historical secondary, полный fixed grid, заранее определённые эвристики и label-blind random depth с сопоставимым actual/expected budget. Кандидаты: Static Adaptive Depth и Progressive Adaptive Depth с reuse ранее вычисленных scores.

Предлагается Train-only grouped nested cross-validation. Пригодность прежних source components и folds проверяется до регистрации; число семейств, fits, seeds, thresholds и правило inner selection согласуются отдельно. Здесь численный fit budget не утверждён. Inner selection должна учитывать quality loss, actual pair cost и safety, а также заранее определённый fallback.

Сохранять outer OOF, source groups, scaler/vocab fit IDs, model hashes и решения по шагам. FullTrain in-sample predictions не выдавать за OOF. Validation/FreshStack не используются для выбора победителя с последующим заявлением независимого gain. Development gate и stop rule регистрируются до fit. При FAIL переход к online или independent evaluation не разрешается автоматически.

## Stage 4.6D — Online Benchmark

Зависит от замороженного кандидата, пройденного development gate и отдельной авторизации. Дизайн: matched queries × policies × repeats, random schedule, disjoint warmup, одинаковые hardware/precision/cache conditions. Основной путь включает candidate generation, query embedding, probe, features, router, rerank increments и context assembly.

Измерять mean/p50/p95/p99, pairs/calls, overhead и ошибки. Throughput проверять в отдельном режиме нагрузки; RAM/VRAM, CPU/GPU utilisation и energy — только технически валидным способом. Отсутствие данных обозначать NOT_MEASURED. Нельзя считать 3 repeats независимыми query samples или выдавать hindsight latency replay за фактическое исполнение policy.

Предлагаемый primary gate обсуждения: ≥15% mean latency reduction к Fixed20, retention≥99%, pair saving≥20%; p95 safety bound нужно согласовать. Эти предложения не вносятся в старые протоколы. Успех требует одновременно quality и efficiency условий; failures/OOM учитываются по заранее определённому правилу. Сравнение к Full50 остаётся secondary.

## Stage 4.6E — Independent Evaluation

Зависит от C/D gate, согласованных qrels/cohort, sample-size rationale, endpoints, margins, multiplicity и model/runtime freeze. Нужны независимые query/evidence sources с group/version control и достаточным pooling. Validation745 и FreshStack203 уже development и не подходят для нового заявления независимости.

До открытия любых Test/Audit/Calibration требуется явное отдельное решение пользователя; этот план их не открывает. Если вывод распространяется на качество ответов, нужен отдельно согласованный answer-quality design с общим generator/context budget. Новая разметка, API, retrieval и модели не включены автоматически.

## Решение и остановка

На каждой границе предъявляются конкретный protocol, scope/budget, input/source hashes, criterion и stop condition. Исследование продолжается только по прямой авторизации. Прежние H1 thresholds +0,02/positive CI/p95≤1,2 не ослаблены; proposed H2 criteria согласуются до outcomes. Git push отсутствует. При текущем SUCCESS/GO подготовка следующего исследования обоснована, но **никакая следующая стадия не запущена**.
