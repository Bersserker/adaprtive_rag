# Итог исследования для научного руководителя

30 декабря 2026 года. Основной результат: **Oracle-эксперимент глубины переранжирования успешно завершён; зарегистрированный exploratory gate — SUCCESS / GO**. Установлены измеренный эффект фиксированного уменьшения глубины и дополнительный теоретический резерв персонализации. Адаптивный контроллер глубины ещё не обучен, H2 требует независимой проверки. Production остаётся **HOLD**.

## Что исследовали и почему изменилось направление

Исходная работа изучала выбор между BM25, Dense, Hybrid RRF и Hybrid Rerank по характеристикам запроса. Oracle использует известное постфактум качество каждого действия и показывает, насколько идеальный выбор мог бы превзойти фиксированную стратегию. На раннем Pilot200 Oracle Gap составил 0,072995 nDCG@5, 95% ДИ [0,048983; 0,099089]. Однако данные имели слабую бинарную Source Anchor разметку: неизвестные альтернативные свидетельства не получают положительного gain. Численный сигнал не подтвердил семантическую полноту labels.

Затем выполнены ограниченные по бюджету эксперименты с классификацией лучшей стратегии, регрессией ожидаемого качества, устойчивыми преобразованиями признаков, OOD abstention, нелинейными benefit-risk моделями и retrieval probe. Primary Ridge на Validation745 дал Δ=+0,004274, ДИ [−0,005051; 0,015473] к сильному fixed rerank; практически значимый прирост +0,02 не установлен. Probe P2 на grouped OOF Train дал +0,003752 к Fixed, но не установил дополнительной пользы относительно query-only P0. Эти результаты научно содержательны: они показывают ограничения проверенных подходов и не являются техническими неудачами.

Первоначальная **H1** с критериями +0,02 absolute nDCG@5, положительная нижняя граница paired 95% ДИ и p95≤1,2×Fixed сохранена без изменений и не подтверждена. Переход к вычислительной эффективности — новая проверяемая постановка, а не переименование отрицательного результата в успех.

Реальные timings показали высокую стоимость полного cross-encoder. Бинарная обучаемая RUN/SKIP policy не прошла свой development gate: экономия calls 19,6678% при требовании ≥30%, три outer folds AlwaysRUN, ΔnDCG5=−0,005312. Этот **FAIL** не отменяется новым Oracle GO. Более гибкая глубина даёт промежуточные действия между полным отказом и оценкой всех 50 пар.

## Главные численные результаты

Источник таблицы: сохранённые [Train quality](../../artifacts/stage4_6/train/policy_summary.csv) и [raw timing resources](../../artifacts/stage4_6/benchmark_original/raw_timing_resources.csv). Quality и latency относятся к разным указанным cohorts; строки нельзя считать одной совместной выборкой.

| Dataset / cohort | N | Действие | Comparator | Метрика и единицы | Результат | Источник |
| --- | --- | --- | --- | --- | --- | --- |
| A / Train | 3061 | Fixed50 | Full50 | nDCG@5, 0–1 | 0,780530 | Train quality |
| A / Train | 3061 | Fixed20 | Fixed50 | nDCG@5; retention | 0,776163; 99,4405% | Train quality |
| A / Train | 3061 | Fixed20 | Fixed50 | Экономия reranker pairs, % | 60,0000 | Train quality |
| A / matched Train | 300 | Fixed50 | Full50 batch1 | Mean latency, мс | 1179,659558 | Raw timings |
| A / matched Train | 300 | Fixed20 | Fixed50 batch1 | Mean latency, мс | 487,308072 | Raw timings |
| A / matched Train | 300 | Fixed20 | Fixed50 batch1 | Mean latency reduction, % | 58,6908 | Raw timings |
| A / matched Train | 300 | Fixed20 / Fixed50 | Fixed50 batch1 | p95, мс | 631,360144 / 1440,208141 | Raw timings |
| A / Train | 3061 | Depth Quality Oracle | Fixed50 | nDCG@5, 0–1 | 0,838100 | Train quality |
| A / Train | 3061 | Oracle99% | Fixed50 | Pairs / pair saving | 2600 / 98,3012% | Train quality |

Fixed20 выбран только на Train по заранее заданному правилу minimum depth с observed retention≥99%. Его mean latency reduction имеет 95% ДИ [58,2901%; 59,0855%], speedup≈2,42077×; p95 reduction≈56,1619%. Это измерение **фиксированной** глубины на одной RTX3060 Laptop в warm resident режиме, batch1, FP16, CPU/BLAS4, три повтора на запрос. Оно не включает будущий controller overhead.

Для joint quality–latency анализа подготовлен отдельный [matched Train300 join](data/matched_train300.csv): Fixed20 nDCG5=0,769274, Fixed50=0,766714. Нельзя соединить quality3061 и timings300 и назвать их matched результатом. Все 300 timings совместимы со своим новым quality replay; исторический strict298 из другого benchmark не используется.

## Почему Oracle признан успешным

Зарегистрированный до outcomes gate требовал observed retention≥99%, pair saving≥30%, measured fixed mean latency reduction≥20% и additional Oracle reserve≥10 процентных пунктов против economical fixed в знаменателе Full50. Получены соответственно **99,4405%; 60%; 58,6908%; 38,3012 п.п.** Все критерии выполнены; сохранённый decision_gate.json указывает GO.

Full50 обрабатывает 153050 пар, Fixed20 — 61220, Oracle99% — 2600. Разность 98,3012%−60%=38,3012 **процентного пункта** измеряется в долях Full50 budget. Относительно оставшихся расходов Fixed20 те же 58620 сэкономленных пар составляют 95,7530%. Ни одно из этих значений не является измеренной экономией энергии, GPU time или adaptive latency.

Oracle выбирает действия по labels задним числом; его reserve не гарантирует learnability. Ограничение на среднее качество допускает 420 ухудшенных запросов, компенсированных улучшениями остальных. Per-query preservation — другая задача: 8410 пар, nDCG5=0,831668, ноль ухудшений **наблюдаемой метрики**. Только 45/3061 запросов требуют depth50 для достижения Q50 по данной разметке; это не гарантия достаточности меньшей глубины в реальной системе.

Observed retention99,4405% — feasibility screen, а не доказанная NI99%. Сохранённый 95% ДИ retention [98,999962%; 99,853307%] включает значения чуть ниже 99%. Округление нижней границы не должно превращаться в положительный статистический вывод.

## Новая гипотеза и предлагаемый метод

**H2:** адаптивный выбор глубины переранжирования по характеристикам запроса и промежуточным результатам извлечения позволяет сократить время извлечения и число оцениваемых пар при сохранении качества в заранее согласованных допустимых пределах относительно сильной фиксированной глубины.

Математически: πθ(hq)∈{0,5,10,20,50}, минимизировать E[Lπ] при E[Qπ]≥ρE[Qf] и согласованной tail-safety. Предлагаемый primary comparator — **Fixed20**, quality endpoint — mean nDCG@5, efficiency endpoint — полная measured query-to-context latency. Fixed50 является secondary comparator: превосходство только над ним может объясняться фиксированным уменьшением depth.

Для proposed retention99% используется paired t_i=Q_iπ−0,99Q_if; независимая NI требует положительной односторонней lower confidence bound E[t]. Для latency reductionγ: u_i=L_iπ−(1−γ)L_if, нужна отрицательная upper bound. Успех требует обоих условий. Предложения ≥15% mean latency reduction и ≥20% pair saving к Fixed20, p95 safety bound, α, sample size и окончательный quality margin имеют статус **PROPOSED / REQUIRES APPROVAL**.

Предлагаемый авторский метод — Adaptive Depth Reranking for Technical Documentation RAG. Static controller выбирает depth до cross-encoder по query/retrieval features. Progressive controller сначала оценивает небольшой prefix, затем решает STOP или расширение 5→10→20→50, переиспользуя scores. Он получает более информативные признаки, но оплачивает probe, последовательные решения и возможную потерю эффективности batching. Обе архитектуры пока являются предложениями.

## Дальнейший план и ограничения

Сначала отдельный Probe-Aware Oracle с обязательными 5/10 парами: такой расчёт **не выполнен** в текущем задании. Затем feature engineering с availability/cost accounting, ограниченный grouped nested controller development, реальный online benchmark и отдельно согласованная independent evaluation. Переходы требуют регистрации бюджетов, критериев и явной авторизации; Stage4.6C автоматически не запускается.

Validation745 поддерживает observed retention Fixed20≈99,0562%, но уже раскрыта. На FreshStack203 направление иное: Fixed0=0,227914 сильнее Fixed50=0,147045; mean-quality Oracle к Full50 достигается без reranker фиксированным RRF. Это ограничивает универсальность comparator и не устанавливает причинное влияние датасета. FreshStack provenance blocker сохраняется.

Основные ограничения: weak anchors и unknown judgments, неполное pooling, разные action pools/all-zero counts, source-component dependence, repeated development use, отсутствие исторического Top50 A, journaled compatibility deviations, FP16 и один warm аппаратный режим, отсутствие adaptive runtime и answer-quality evaluation. Автоматический Production **HOLD**; Test/Audit/Calibration judgments не открывались. Итоговый Oracle успех обосновывает дальнейшую разработку, а эффективность H2 ещё предстоит независимо проверить.

Полный текст, глава ВКР, гипотеза, метод, план, traceability и проверки перечислены в [индексе комплекта](README.md).
