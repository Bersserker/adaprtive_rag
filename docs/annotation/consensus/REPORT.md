# Multi-LLM Judge: сравнительный smoke и provisional consensus

27 декабря 2026, MSK. Итерация завершена в разрешенном smoke/offline scope.
JudgeC уточнен пользователем как **Qwen3.8-27B** вместо первоначального Qwen3-8B.
Точный ID подтвержден сервером:`qwen/qwen3.8-27b`; внутренний ключ C=`qwen3`.
Новые модели/провайдеры не подставлялись и не скачивались.

## Сопоставимость и исходные артефакты

Общие 10 пар выбраны из membership Extended Smoke Gemma50 с seed42, по 2 на каждый
query_type. Отбор использовал только plan/membership/type и исходные blinded
задания, не grades/quality Gemma. Выбор зафиксирован до новых POST в
`artifacts/annotation/stage32_consensus/selection.json`. Gemma взята только на совпадающих 10 парах, не из полного
Calibration и без повторной генерации. Результаты прежних этапов сохранены.

B run:`smoke-587aec9bec45`;C thinking-off run:`smoke-1c831634c15b`.
Оба заново обработали 10 пар; one-pair judgments не копировались.
Все модели получали одинаковые исходные 9 поля, annotation_v2/JSON Schema/rubric0–3,
exact evidence validator и retry feedback. Temp0, max_tokens512, concurrency1,
timeout120, max_retries3. Ни grade/evidence/rationale другой модели, ни human labels,
ни query_type/strategy/rank/score/source-anchor/Oracle в payload не передавались.
Human Store не использовался. `.env` не переписывался.

## Техническое сравнение на одинаковых 10 парах

| Метрика | Judge A | Judge B | Judge C |
| --- | ---: | ---: | ---: |
| model_id | google/gemma-4-e4b | qwen2.5-7b-instruct | qwen/qwen3.8-27b |
| Число пар | 10 | 10 | 10 |
| First-attempt success | 9/10 (90.0%) | 7/10 (70.0%) | 10/10 (100.0%) |
| Final acceptance | 10/10 (100.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| JSON validity | 11/11 (100.0%) | 15/15 (100.0%) | 10/10 (100.0%) |
| Schema validity | 11/11 (100.0%) | 15/15 (100.0%) | 10/10 (100.0%) |
| Exact evidence validity | 10/11 (90.9%) | 9/15 (60.0%) | 10/10 (100.0%) |
| Retry rate, пары | 1/10 (10.0%) | 3/10 (30.0%) | 0/10 (0.0%) |
| POST / retry requests | 11 / 1 | 15 / 5 | 10 / 0 |
| Mean latency, s | 1.228 | 20.751 | 16.434 |
| Median latency, s | 1.005 | 18.617 | 14.346 |
| p95 latency, s | 2.165 | 39.011 | 25.105 |
| Input tokens | 10578 | 14153 | 9559 |
| Output tokens | 1051 | 1234 | 1117 |
| Reasoning tokens | н/д | 0 | 0 |
| Disputed / accepted | 0/10 (0.0%) | 6/9 (66.7%) | 0/10 (0.0%) |
| Сумма измеренных pair latency, s | 12.280 | 207.509 | 164.341 |
| Фактическая wall-сессия, s | н/д | 207.670 | 164.491 |

JSON/Schema/evidence denominators — все attempts, включая retry. Final acceptance
и first-attempt success — planned10 пар. Disputed знаменатель — accepted pairs,
отказ не записывается как disputed=false. Network/HTTP errors0 у B и C.
Gemma reasoning usage не сохранен в прежнем trace:н/д, а не выдуманный 0.
Gemma wall только для этих 10 пар отсутствует:известна сумма их измеренных latency.
Нельзя выдавать ее за отдельную wall-сессию. p95 на n10 описательный, не online
retrieval latency. НагрузкаGPU/VRAM-residency/server version/GGUF revision и
quantization не удостоверены; сравнение не является строгим аппаратным benchmark.

У B6intermediate exact-evidence failures, 3 пары потребовали retry;1 пара осталась
null-grade requires_human_review. Принято 9/10 — это ниже ранее используемого
инженерного ориентира 98%. У C reasoning_tokens0 во всех 10 ответах нового run,
content непустой, все 10 приняты с первого раза. Это **не доказывает semantic accuracy**
и не дает права назвать C лучшим судьей по качеству.

## Отдельная история режима арбитра

Первый новый C run`smoke-6bdfdff737b6` прерван после обнаружения thinking:
2 полностью сохраненных records;
получено 8 ответов с metadata, включая возможную незавершенную пару.
Положительные reasoning tokens и пустой content наблюдались прямо в metadata.
Эти данные не смешивались с thinking-off run и не маскируются как 10 отказов.
После повторного отключения thinking пользователем диагностическая одна пара
`one-bab93768695c` прошла 1POST, JSON/evidence valid, reasoning_tokens0,
wall11.151s.
Затем был запущен новый согласованный 10-парный run C, все пары обработаны заново.
В сравнительную таблицу/прогноз не включены незавершенная сессия и отдельный probe;
это дополнительный реальный инженерный overhead, часть которого неизвестна при
отмененном HTTP запросе. Клиент не отправлял неподдерживаемые thinking-параметры.

## Межмодельное согласие и consensus

Exact Agreement: **22.2% (2/9)**; Quadratic Weighted Kappa: **0.000**.
Paired query-cluster bootstrap2000, seed42, 9query groups:
95%CI Exact Agreement=[0.0, 0.45454545454545453]; Kappa=[0.0, 0.0], valid replicates=2000/2000.
- Разногласия A/B: 7/9 (77.8%).
- Major disagreement: 3/9 (33.3%).
- Нужен арбитр по policy: 7/10 (70.0%).
- C совпал с A среди valid-C при разногласиях: 2/7 (28.6%).
- C совпал с B среди valid-C при разногласиях: 4/7 (57.1%).
- Все три оценки различны среди вызовов C: 1/7 (14.3%).
- Обязательная ручная проверка: 3/10 (30.0%).
- Рекомендованная проверка, включая disputed: 8/10 (80.0%).
- Переход через relevance>=2: 33.3% (3/9).

В smoke C фактически оценивал все 10 пар для прямого сравнения. Семь подключений
из 10 — **условная будущая частота policy**, не фактические 7POST smoke.
Из 6majority решений C совпал с A в 2 случаях, с B в 4;это лишь совпадение оценок,
не подтверждение правильности одной из моделей. Отсутствие большинства 1/7
среди valid-C arbitration cases, то есть 1/10 всего smoke. Невалидная B исключена
из парных agreement/Kappa, coverage9/10 явно сохранена.

По точным согласованным правилам сформировано **7/10provisional labels**:
1 из первичного недиспутированного согласия и 6majority. Обязательная ручная
проверка 3/10:невалидный primary, равные primary с disputed, три различные оценки.
Disputed при majority сохраняется и отдельно рекомендует проверку, но не
отменяет предварительное majority правило автоматически. С учетом таких
рекомендаций —8/10 для человека;priority audit1/10, в том числе после majority.
Решения и все source judgments/evidence/rationale/history/source hashes
сохранены отдельно, никакого усреднения/округления/искусственных нулей.

| query_type | Valid matched pairs | Exact Agreement | Weighted Kappa |
| --- | ---: | ---: | ---: |
| comparison_or_multi_section | 2 | 0.0% | 0.000 |
| conceptual | 2 | 0.0% | 0.000 |
| exact_technical_identifier | 2 | 50.0% | 0.000 |
| procedure_or_configuration | 2 | 50.0% | 0.000 |
| troubleshooting | 1 | 0.0% | 0.000 |

Confidence intervals exploratory:tiny strata и малая численность query groups
делают bootstrap нестабильным/вырожденным;undefined replicates отдельно отмечены.
Kappa0 не означает 0semantic accuracy. Human Accuracy/F1 не рассчитывались.
Qwen2.5 и Qwen3.8 принадлежат одной семье, их ошибки могут коррелировать;
majority двухQwen не является независимым экспертным подтверждением.

## Отдельная человеческая проверка согласованных случаев

Random primary-agreement audit(seed42):1eligible case, отобран 1 (census).
Для полного недиспутированного согласия всех трех моделей eligible0:создан
пустой manifest, а не фиктивный audit. Механизм случайного отбора подготовлен
для следующей калибровки, если появятся такие случаи. Primary agreement и
unanimous agreement учитываются раздельно. Priority audit1 случай.
Итого union recommended+random primary audit+priority=9 различных пар из 10;
человек их еще не размечал. Blinded reviewer tasks и private membership manifests
сохранены;разметчику не раскрывать model outputs/decision files.
Исходный закрытый **Audit264** не открывался и не использовался.

## Прогноз затрат — минуты, не разрешение запуска

`tA=1.228s, tB=20.751s,
tC=16.434s`; `T=N*(tA+tB+d*tC)`.
Последовательная обработка, с текущими retry/backoff, без загрузки/переключения
моделей, дисковых расходов и human time. N264 здесь только заданное число для
прогноза, не доступ к Audit.

| Размер набора | d=10% | d=20% | d=30% | d=40% | d=50% |
| --- | ---: | ---: | ---: | ---: | ---: |
| 252 | 99.2 | 106.1 | 113.0 | 119.9 | 126.8 |
| 264 | 103.9 | 111.2 | 118.4 | 125.6 | 132.9 |
| 1511 | 594.9 | 636.3 | 677.7 | 719.0 | 760.4 |
| 2027 | 798.0 | 853.6 | 909.1 | 964.6 | 1020.1 |

Наблюдаемая policy arbiter frequency70% выше запрошенных 10–50%сценариев.
По наблюдаемым 70% прогноз для 252 пар≈140.6min;
для 2027≈1131.2min.
Это стоимость обработки, включая отказы/flags, а не гарантированное получение
полностью пригодных qrels. Реальную экономию человеческого времени не измеряли.
Сбалансированные 10 пар могут не отражать типовой состав больших наборов.

Ожидаемое число обязательных human cases по `N*h0+N*d*q` (округление вверх при
планировании), h0=.2, q=1/7;допущение непересечения primary-review и scenario
arbiter cohorts. Дополнительная проверка disputed/random agreement — сверх этого.

| Размер набора | d=10% | d=20% | d=30% | d=40% | d=50% |
| --- | ---: | ---: | ---: | ---: | ---: |
| 252 | 54.0 | 57.6 | 61.2 | 64.8 | 68.4 |
| 264 | 56.6 | 60.3 | 64.1 | 67.9 | 71.7 |
| 1511 | 323.8 | 345.4 | 367.0 | 388.5 | 410.1 |
| 2027 | 434.4 | 463.3 | 492.3 | 521.2 | 550.2 |

У h0 Wilson95%CI=[0.05668215145437519, 0.5098375284633583];
у q=[0.02567962434474355, 0.5131278292743189].
Это грубые условные инженерные экстраполяции, не независимая оценка популяции.
По фактическим 3/10 обязательным —около 76 из 252 или 608 из 2027;при контроле всех
flags наблюдаемый ориентир 80% намного выше. Нельзя обещать сокращение ручной
разметки только на основании provisional consensus.

## Реализация, проверки и следующий шаг

Модули:`annotation32.consensus`(чистая policy/callback/история),
`consensus_smoke`(общий набор, раздельные run/checkpoints/resume),
`consensus_report`(offline metrics/bootstrap/forecast/audits).
Никакой bulk orchestration или автоматического запуска C на 252 парах нет.
Версияpolicy и ее code hash входят в analysis identity;результаты предыдущих
черновых policy остаются отдельно, не перезаписываются. Majority с disputed
предварительно сохраняется по согласованному правилу 4, review recommendation
идет отдельно от обязательного requires_human_review.

[Команды/правила](README.md), [проверки](VERIFICATION.json),
[машинный отчет](../../../artifacts/annotation/stage32_consensus/analysis/4200fcafc3d5/complete_report.json).
Прямой локальный путь машинного отчета:`artifacts/annotation/stage32_consensus/analysis/4200fcafc3d5/complete_report.json`.
Индивидуальные decisions/sources —только координатору до независимой разметки.

Рекомендация:сначала независимая human-проверка smoke/flags и источников
расхождений;зафиксировать server preset, thinking off, model revision/quantization
и воспроизводимый режим. B9/10 не дает основания сейчас запускать массовую
Calibration, тем болееProduction. Точность моделей и consensus неизвестна.
Если решено менять prompt/модель/лимиты, это новый зарегистрированный режим,
его нельзя подбирать на закрытомAudit. Для будущего Calibration необходимо
отдельное разрешение;не переносить smoke labels в окончательные judgments.

**STOP после comparative smoke/consensus.** Audit/Production/Test,
Graded Oracle, router/stage4 и массоваяCalibration не выполнялись.
