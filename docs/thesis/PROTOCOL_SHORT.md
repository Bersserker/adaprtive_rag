# Краткий экспериментальный протокол: Retrieval-Aware Adaptive Reranking

Версия RAAR-v1, 29 декабря 2026 года. Регистрируется до обучения Stage 4.4B.
Неизменяемые SHA256 документа, полного протокола, кода, признаков, folds и
исходных результатов сохраняются в `artifacts/stage4_4b/plans/registration.json`.
Последующие изменения требуют отдельного датированного amendment.

## Исследовательская проблема и цель

ВКР «Разработка метода адаптивного выбора стратегии извлечения контекста в
RAG-системах для технической документации» исследует, когда дополнительный
вычислительный этап поиска оправдан качеством получаемого контекста. Сильная
фиксированная схема Hybrid Rerank выполняет дорогую переоценку кандидатов для
каждого запроса, хотя наблюдаемая польза неодинакова. Цель текущего этапа —
проверить, можно ли предсказывать эту пользу по запросу и результатам первого
поиска и сокращать вызовы reranker без чрезмерной средней потери качества.

Рабочее название метода — Retrieval-Aware Adaptive Reranking (RAAR). Оно не
означает заявления о мировой новизне. Метод возвращает обычный Hybrid RRF либо
переоценивает его кандидатов; новая retrieval-стратегия в исходный пул не вводится.

## Гипотезы и статус проверки

**H1:** адаптивный выбор способен повысить качество относительно сильного Fixed.
Исходные критерии не меняются: ΔnDCG@5 ≥ 0,02, положительная нижняя граница paired
95% CI, зарегистрированный контроль multiplicity и p95 ≤ 1,2 × Fixed. Ранее
раскрытые development-результаты не подтверждают H1 независимо.

**H2:** адаптивное применение reranker потенциально уменьшает стоимость при
приемлемом качестве. Exploratory screen текущего обучения: ΔnDCG@5 ≥ −0,01 и
экономия calls ≥ 30%. При успешном screen измеряется полная online latency;
development-ориентир — снижение mean ≥ 20% и p95 не выше Fixed. Это не
confirmatory non-inferiority margin и не независимая проверка H2. Сетка ε =
0/0,005/0,01/0,02 используется только для чувствительности. Допуск независимого
эксперимента ещё требуется обосновать через ценность контекста и качество ответов.

## Данные и сравниваемые методы

Разрешена только исходная Dataset A Train3061, 505 source components. Корпус,
чанки, индексы и модели заморожены. Разметка Source Anchor бинарная и неполная:
известный исходный anchor имеет grade 1, unjudged получает численный ноль только
в прежней pilot scoring convention. Это не экспертные отрицательные judgments.
Сохраняются все 225 all-zero@5 запросов и все ties.

Пул: BM25, Dense, Hybrid RRF, Hybrid Rerank. Fixed — Hybrid Rerank; Frozen Primary
Ridge(all) показывается отдельно как исторический full-Train контроль, его
обучающие прогнозы не называются OOF. Для обучаемых RAAR сравниваются Query-only
A (technical41 + frozen BGE1024), Retrieval-only B (38 наблюдаемых Top10-признаков)
и Query+Retrieval C (1103 признака). Сравнение включает Always RRF/Fixed,
label-blind Random при сопоставимых calls, score-margin heuristic и Binary Oracle.

Validation745, FreshStack LangChain203 и другие домены не используются для
подбора. Test/Audit/Calibration/Production judgments закрыты. LLM/API/LM Studio,
новая разметка, BGE fine-tuning, новые модели retrieval и git push запрещены.
FS-TEXT-VERSION-PROVENANCE-001 и исследовательский HOLD сохраняются.

## Метод и организация вычислений

Для обучения используется G(q) = nDCG5(S4) − nDCG5(S3). Модель выдаёт ожидаемый
gain либо вероятность G>0. Online принимает только текст запроса, существующий
query embedding и первичные rankings. Ground truth и source/document identities
не являются входами модели. Embedding, BM25, Dense и RRF выполняются один раз;
RUN_RERANK использует уже полученные 50 кандидатов, SKIP возвращает RRF.

Переиспользуются точные 5 outer × 3 inner grouped folds Stage 4.3.2A. Все fit,
scalers, выбор семьи/параметра/порога выполняются только на соответствующем
foldTrain. Конечный бюджет: 396 новых model fits и 72 StandardScaler fits;
старые 24 A2-преобразования используются только при совпадении membership.
LogisticRegression C=0,1/1; Ridge α=1/10/100; HistGradientBoosting depth=3/5,
100 iterations. Расширение пространства после OOF запрещено.

Primary — C с формальной inner-only selection, а не наблюдаемый outer winner.
На inner OOF рассматриваются семь call-rate quantile operating points. Среди
вариантов с Δ≥−0,01, saving≥30% и worst inner-fold Δ≥−0,03 выбирается наибольшая
экономия, затем наибольшее качество, затем фиксированный порядок конфигураций.
Если eligible нет, используется Always RUN с Ridge α10 как технической моделью.
Замороженный числовой порог применяется к каждому будущему запросу отдельно;
online сортировка будущих запросов для точного бюджета не используется.

## Метрики, статистика и decision gate

Primary quality — macro nDCG@5. Дополнительные anchor nDCG@10, Recall@1/3/5/10,
MRR@5, Success@5; regret, realized Binary Gap, calls/pairs и beneficial/harmful
decisions. Регрессионные ошибки и AUC/AP — диагностика, не доказательство utility.
Paired source-component bootstrap: 2000, seed42. Holm family пяти сравнений:
A/B/C против Fixed, C против A/B. CIs exploratory и unadjusted; OOF-модели не
переобучаются в bootstrap. Никакой независимой non-inferiority интерпретации.

Gate для primary C: общий Δ≥−0,01 и saving≥30%, минимум 4/5 outer folds с
Δ≥−0,02, каждый fold с saving≥15%, отсутствие утечек/неполноты/технических ошибок.
Если gate не пройден, новый поиск моделей и Stage4.4C не запускаются. Все доступные
результаты и отрицательные выводы оформляются; независимый Test не требуется
для завершения development-отчёта.

При gate PASS полная Train-модель замораживается, затем проводится matched
benchmark RRF/Fixed/RAAR на прежних label-blind Train300, три повтора, 20 других
warm-up queries, resident models/indexes, CUDA FP16, CPU threads4. Таймер включает
все features/router/fallback; нет чтения готовых rankings или query cache.
Совместимость проверяется заново. История 4.4A: 300 latency / 298 joint не
переносится автоматически. Успешные timings сохраняются; отклонения журналируются.

## Ограничения и независимая оценка

Oracle — hindsight bound с ground truth. Call-saving не равен measured latency,
energy или VRAM saving. Train-CV и Train runtime sample не являются независимым
Test. Разреженные Source Anchor judgments и недостаточная внешняя семантическая
проверка ограничивают обобщение на реальные пользовательские вопросы.

Stage4.5 разрешает только проект независимого протокола. До его запуска нужно
согласовать кандидат, margin, endpoints, multiplicity, размеры и источник
независимой разметки. Открытие Test/Audit/Calibration не разрешено этим документом.
Полная методика и точные правила: `PROTOCOL_FULL.md`.
