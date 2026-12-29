# Stage 4.6 — остановка compatibility check

Исходный протокол зарегистрирован до scoring и не изменён. Worker завершился с
ошибкой согласно §7; повторных выполнений завершённых строк нет.

Query: `kubernetes-train-manualv2-00105`. На rank10 RRF прежний ID
`concepts_architecture_leases-4` сменился на
`reference_config-api_kube-proxy-config.v1alpha1-4`. Text SHA различаются;
обе пары unknown по Source Anchor qrels. Все восемь зарегистрированных quality
metrics RRF совпадают; nDCG5/10=.6309297535714575. Rerank50 Top10 полностью
совпадает по IDs и raw scores, nDCG5/10=1. Нельзя из этого вывести семантическую
эквивалентность RRF контекста или известную причинность float32 drift.

Сохранены 87 Train points и 5 Validation points. Это checkpoint coverage,
не завершённая quality matrix. Compatibility sample Train10/Validation5 прошёл
прямое prefix scoring5/10/20/50; FreshStack smoke ещё не выполнялся.
Main4500 benchmark, batch control и оптимизированный benchmark не запускались.

Предлагаемая поправка: журналировать historical ID-level deviations, продолжать
только при совпадении всех восьми endpoint quality metrics, без смены cohort,
precision, models, candidate grid и без исправления исторических артефактов.
Metric mismatch по-прежнему останавливает расчёт. Новые runtime rows сравниваются
с новым quality replay; joint analysis разрешён только при совместимости всех300,
иначе блокируется целиком без автоматического strict subset.

Это предложение требует решения пользователя согласно исходному §7. JSON:
`artifacts/stage4_6/plans/compatibility_amendment_proposed.json`.

## Согласованное продолжение

Пользователь выбрал «Продолжить с журналом при совпадении endpoint-метрик» и
затем подтвердил «продолжи». Авторизация и SHA additive continuation сохранены
в `plans/compatibility_amendment.json`. Исходные протоколы, worker и первый
failure log неизменны. Первоначальный blocker перенесён с сохранением содержимого
в `compatibility/resolved_stops/`; все последующие comparisons сохраняются в
`compatibility/{cohort}/`. Это не признание совпадения текстов или семантики.
Любое изменение одной из восьми endpoint-метрик по-прежнему останавливает worker.

## Уточнение FreshStack provenance без новой оценки quality

Повторная проверка исходных qrels: конфликтующий ID
`openai-python/src/openai/resources/chat/completions.py_0_9898` встречается только
у query78213463 и имеет три native judgments с grade0; прежний binary union также
равен0 (`all_nuggets_negative`). Он отсутствует во всех исходных RRF/reranker
Top50. Поэтому этот ID не участвует ни в prefix scoring, ни в positive IDCG/Recall
denominator текущего binary depth experiment. Corpus/text version uncertainty и
косвенное историческое влияние индекса этим не снимаются; FS-TEXT-VERSION-
PROVENANCE-001 остаётся открытым, текст/qrels не меняются.

## Hardware metadata двух сессий

Обе model/index initialization записи в sessions.jsonl подтверждают RTX3060 Laptop
и CUDAFP16. Полный hardware_manifest.json относится к continuation перед всеми
fixed-depth timings. Исходный worker заменяет этот файл при startup; полный
первый hardware snapshot не был отдельно скопирован, сохранились его SHA и
initialization/runtime metadata. В первой сессии ни одного fixed-depth timing
cell не выполнялось. Отсутствующие первые температуры/частоты не восстанавливаются.
Подробность сохранена в hardware_provenance_note.json; это ограничение технического
журнала, а не повод присоединять старые timings или считать их новыми измерениями.
