# Протокол будущего Graded Oracle по сохранённым rankings

Версия 3.1-v1, 27 декабря 2026 года. Это подготовленный протокол, **graded scoring
ещё не выполнен**. Этап 3.1 заканчивается подготовкой; фактическое заполнение,
принятие qrels и пересчёт требуют готовой разметки и отдельного задания. Test и
обучение маршрутизатора не разрешены. STAGE3_PLAN.json и исходный Pilot Oracle
не изменяются. Новая регистрация graded run должна быть отдельным файлом.

## Входы и фиксация

Использовать существующие pilot_rankings.jsonl (200 train-запросов × 4 pipeline,
сохранены Top-10) и исходные pilot binary qrels только как отдельный comparator.
Пул graded judgments — ровно 2027 уникальных пар из union Top-5 всех четырёх
стратегий плюс source chunk. Retrieval не повторять; если понадобится расширение
пула, сначала использовать уже сохранённые позиции 6–10, зарегистрировать новое
членство/версию разметки, и только затем рассматривать согласованный retrieval.

До graded scoring зарегистрировать membership, corpus/rankings/qrels SHA-256,
версию схемы/инструкции/промпта, ревизию локальной модели, версии human exports,
adjudication lineage, критерии включения и код метрик. Неполные, повторные,
неизвестные ID и evidence вне chunk_text вызывают ошибку, а не замену нулём.
Группы — прежний source_group; bootstrap conditional на неизменный baseline.

Хранить независимо:

- binary qrels: `data/processed/dev_v1/pilot/qrels.jsonl`, read-only;
- LLM drafts: `artifacts/annotation/stage31/judgments/llm/`;
- независимые human judgments: `.../judgments/human/`;
- adjudicated judgments: `.../judgments/adjudicated/`;
- экспортированные принятые graded qrels: новая версия `artifacts/annotation/graded_v1/`.

Нельзя автоматически повысить LLM drafts до verified qrels. Каждое принятое
решение содержит исходные query_id/chunk_id из coordinator mapping, relevance,
evidence/offsets, rationale, reviewer, статус проверки и ссылки на версии.
Если adjudication нет, заранее явно определить допустимый human consensus.
Спорные неразрешённые пары не считаются verified. Неразмеченная пара — unknown,
явный human 0 — оценённая нерелевантная пара.

## Метрика и общая вселенная

Основная метрика — **pooled graded nDCG@5**, gain = 2^rel − 1;
DCG = sum gain(rel_i)/log2(i+1), i=1..5. IDCG@5 — пять наибольших gain среди
всех принятых оценок данного запроса в фиксированном пуле, включая source chunk.
Двоичный порог для отдельного анализа — relevance >=2. Grade 1 больше не positive
в бинарных дополнительных показателях. Graded nDCG включает gain для grade 1.

Основной verified анализ допускает только запросы, у которых проверены человеком
**все** пары пула (не только результаты одного pipeline) и разрешены disputes.
Source-group считается полностью human-reviewed только при проверке всех его
запросов и всех пар; в текущем pilot по одному запросу на группу. Публиковать
число полных групп, запросов и пар, исключённые ID и причины. Для общего
сопоставления брать одинаковую вселенную четырёх стратегий, без strategy-specific
исключений. Отдельно показывать полноту audit, calibration, production. Calibration
не является независимым human holdout; основная независимая human-проверка — audit.

Primary zero-IDCG rule: исключить запросы с IDCG@5=0 из общей primary вселенной
для **всех** стратегий и отдельно сообщить их количество/типы/ID. Отсутствие
положительных в пуле не доказывает unanswerability. Дополнительно допустима
явно помеченная sensitivity с нулевым nDCG для zero-IDCG. Неполные запросы
не включать в primary; для LLM-only или mixed-source полного пула возможен
отдельный exploratory анализ с честным статусом источника оценок.

## Baseline, Oracle и CI

Сохранить **hybrid_rerank** как заранее выбранный baseline этапа 3. Он выбран
по binary validation и не называется Best Fixed по graded метрике. Graded
validation в этом пуле отсутствует; переименование/выбор лучшего graded baseline
возможны только после независимой graded validation-проверки и отдельной
регистрации, без использования pilot для выбора.

Для общего D: O_q=max_s M(q,s), B_q=M(q,hybrid_rerank),
Oracle=mean O_q; baseline=mean B_q; Gap=mean(O_q−B_q).
Хранить полный optimal set, tolerance=1e-12, unique wins и all-optimal-ties-inclusive
counts. Deterministic tie-choice нужен лишь для технической воспроизводимости.
Regret каждой стратегии = O_q−M(q,s).

Парный source-group bootstrap: 2000 повторов, NumPy default_rng(seed=42),
пересэмплировать G групп из G с возвращением, переносить все запросы группы
с кратностью, считать macro по запросам, не среднее групповых средних при разных
размерах групп. Один и тот же resample для O/B и binary/graded comparator.
Двусторонний percentile 95% CI (2.5/97.5%, linear quantiles) для Oracle/baseline/Gap
и парной разницы graded−binary Gap на общей допустимой вселенной. Не выбирать
baseline заново внутри bootstrap. Сохранить replicates. При <2 независимых группах
CI не оценивать. Малый audit даёт широкую неопределённость; учесть это в выводах.

## Сопоставление и полнота

Пересчитать binary результаты на **той же** graded-допустимой вселенной,
с прежним anchor-positive соглашением только в comparator. Рядом показать
исходный полный binary pilot (200 запросов), чтобы не смешать эффект subset и
эффект разметки. Сообщить изменение Oracle/Gap, матрицу unique winner transitions,
пересечение/Жаккар sets оптимальных стратегий, изменения strict wins/ties/all-zero,
regret и query-type вкладов. Перевыбор baseline на pilot запрещён.

Проверить: долю оценённых Top-5 каждой стратегии/типа; долю полностью проверенных
запросов/групп; новые positive >=2 вне исходного anchor; anchor с grade<2;
положительные по источнику human/LLM/adjudicated; unjudged@5; число zero-IDCG.
Пул обеспечивает покрытие текущего Top-5, но не всего множества релевантных
фрагментов корпуса: pooled IDCG может быть занижен. Разобрать источники pooling
bias, дубликаты/overlap чанков и sensitivity leave-one-strategy-contribution-out
по provenance отдельно, без заявления полноценного gold standard. Если есть
неполнота Top-5, primary nDCG не считать до её устранения.

**Не считать полноценные graded Recall@10 и MRR@10 по текущему Top-5 пулу.**
Top-10 rankings сохранены, но не все их пары размечены; даже расширение до Top-10
не делает знаменатель Recall исчерпывающим по корпусу. После расширения разрешён
отдельно помеченный pooled Recall и MRR с полнотой оценки всех Top-10, явной
границей пула и ограничениями; без этого — только nDCG@5 и coverage diagnostics.

## Вывод и gate

Отчёт должен отдельно содержать verified human complete-group результат,
независимый audit и exploratory LLM/mixed результат; agreement и adjudication
coverage, доверительные интервалы, исключения и ограничения. Отсутствие human
judgments означает «не оценено», а не нулевое качество/согласие.
Даже положительный Graded Gap сам по себе не разрешает этап 4 или test. Научный
HOLD снимается отдельным решением после review evidence, независимости, полноты
и согласования confirmatory протокола/гипотезы.
