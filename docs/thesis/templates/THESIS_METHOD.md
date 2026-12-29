# Описание предлагаемого метода

Рабочее название — Retrieval-Aware Adaptive Reranking (RAAR). Метод принимает
решение о применении дорогостоящего cross-encoder после первичного retrieval.
Это двухдействийный механизм поверх существующего пула, а не новый retriever
и не заявление о мировой научной новизне.

Для запроса q вычисляются BM25 и Dense parents50 и их RRF60 fusion F(q).
Вектор x(q) содержит характеристики текста, уже полученный frozen BGE embedding
и наблюдаемые до reranking score/rank признаки. Целевая переменная обучения
G(q)=Qrerank(q)−Qrrf(q). Regression fθ(x) предсказывает ожидаемый gain;
Logistic Regression — вероятность G>0, без гарантии учёта величины выигрыша.
Решение RUN принимается при fθ(x)>τ, иначе SKIP. Равенство означает SKIP.

Threshold τ выбирается только по inner-OOF и замораживается как числовое правило.
Не предполагается сортировка всех будущих запросов по прогнозам. При RUN
используется тот же fused top50; при SKIP возвращается RRF. Query encoding,
BM25, Dense и fusion не должны вычисляться повторно. Features/router имеют
собственную стоимость, которую должен включать будущий E2E benchmark.

В исследовании A=technical41+BGE1024, B=probe38, C=A+B. Признаки B содержат
score statistics, margins, концентрацию, overlap/Jaccard и truncated rank
agreement. IDs используются только в set/rank операциях, а не как identities.
Наблюдаемый count10 не подменяет глубину50 или полный candidate union.

Процедура development минимизирует calls при ограничениях средней потери и
устойчивости по inner folds. Конечный search space и exact fits зарегистрированы
в PROTOCOL_FULL.md. Проверенный offline механизм дал отрицательный gate:
Primary C не достигла30% экономии, final selection вернулась к Always RUN.
Online ускорение и семантическая non-inferiority поэтому не заявляются.
