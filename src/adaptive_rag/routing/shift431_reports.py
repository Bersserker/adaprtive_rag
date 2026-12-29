"""Reports and figures for saved Stage4.3.1 diagnostics, never fit a model."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from adaptive_rag.data.io import file_hash, read_json
from adaptive_rag.routing.freshstack_data import STRATEGIES, save
from adaptive_rag.routing.freshstack_reports import table
from adaptive_rag.routing.shift431 import ROOT

LIMITS = """Exploratory diagnostics. Train reference only; FreshStack LangChain уже раскрыт
как development pilot, не итоговый Test. Никаких новых fit, preprocessing fit,
retrieval, LLM/API, разметки или quality-scored replay. Primary/pool/Fixed неизменны.
Contributions объясняют арифметику линейного прогноза, не причинное влияние на
retrieval relevance. Source Anchor и преимущественно GPT-4o FreshStack labels
различаются; гипотеза ВКР не подтверждена. HOLD сохранён; Stage4.3.2 не начат.
"""


def rows(root, name):
    with (root / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def reports(root=ROOT):
    x = read_json(root / "summary.json")
    stats = pd.read_csv(root / "feature_distribution_statistics.csv")
    shifts = pd.read_csv(root / "feature_shift_metrics.csv")
    preds = pd.read_csv(root / "raw_prediction_diagnostics.csv")
    tie = pd.read_csv(root / "clipping_ties.csv")
    ood = pd.read_csv(root / "ood_diagnostics.csv")
    contrib = pd.read_csv(root / "feature_contributions.csv")
    assoc = rows(root, "tables/ood_associations.csv")
    a = x["duplicate_audit"]
    top = shifts[shifts.space == "raw_technical"].sort_values(
        "robust_scaled_wasserstein", ascending=False
    )
    shift_table = table(
        ["Feature", "Outside Train range", "Outside q1–q99", "Wasserstein/robust scale", "PSI"],
        top[
            [
                "feature",
                "outside_train_range",
                "outside_train_q1_q99",
                "robust_scaled_wasserstein",
                "psi",
            ]
        ]
        .head(15)
        .values.tolist(),
    )
    comparison = []
    for name in ["chars", "words", "bge_tokens", "special", "numbers", "dots", "slashes"]:
        r = stats[(stats.space == "raw_technical") & (stats.feature == name)]
        t, f = r[r.dataset == "train"].iloc[0], r[r.dataset == "fresh"].iloc[0]
        comparison.append([name, t["median"], t["max"], f["min"], f["median"], f["max"]])
    raw_table = []
    for (ds, strategy), group in preds.groupby(["dataset", "strategy"], sort=False):
        raw_table.append(
            [
                ds,
                strategy,
                group.raw_prediction.min(),
                group.raw_prediction.max(),
                group.below_zero.mean(),
                group.above_one.mean(),
                group.range_excursion.mean(),
                group.range_excursion.max(),
            ]
        )
    tie_table = []
    for ds, group in tie.groupby("dataset", sort=False):
        tie_table.append(
            [
                ds,
                len(group),
                (group.raw_tie_size > 1).sum(),
                (group.clipped_tie_size > 1).sum(),
                group.clipping_created.sum(),
                group.all_clipped_one.sum(),
                group.all_clipped_zero.sum(),
                group.partial_saturation.sum(),
            ]
        )
    feature_rank = (
        contrib[contrib.kind == "absolute"]
        .groupby("feature")
        .contribution.agg(mean_abs=lambda s: abs(s).mean(), max_abs=lambda s: abs(s).max())
        .sort_values("mean_abs", ascending=False)
    )
    # CSV contains all41 technical features plus the global top10 coordinates (union);
    # full arrays provide unbiased means over every query/strategy/coordinate.
    full = np.load(root / "matrices/full_contributions.npz", allow_pickle=False)
    names = read_json(root / "matrices/feature_order.json")
    absolute, relative = full["absolute"], full["relative_to_fixed"]
    mean_abs = abs(absolute).mean(axis=(0, 1))
    ix = np.argsort(-mean_abs, kind="stable")[:15]
    top_contrib = table(
        [
            "Feature",
            "Mean abs contribution",
            "Max abs contribution",
            "Mean abs relative-to-Fixed contribution",
        ],
        [
            [
                names[i],
                float(mean_abs[i]),
                float(abs(absolute[:, :, i]).max()),
                float(abs(relative[:, :, i]).mean()),
            ]
            for i in ix
        ],
    )
    del feature_rank
    ood_rows = []
    for ds, group in ood.groupby("dataset", sort=False):
        ood_rows.append(
            [
                ds,
                len(group),
                group.range_violation_count.median(),
                group.q1_q99_exceedance_count.median(),
                group.structural_robust_rms.median(),
                group.embedding_nearest_cosine.median(),
                group.structural_above_train_p95.mean(),
                group.embedding_above_train_p95.mean(),
            ]
        )

    raw_md = table(
        [
            "Dataset",
            "Strategy",
            "Raw min",
            "Raw max",
            "P(raw<0)",
            "P(raw>1)",
            "Mean excursion",
            "Max excursion",
        ],
        raw_table,
    )
    tie_md = table(
        [
            "Dataset",
            "N",
            "Raw max ties",
            "Clipped max ties",
            "Created ties",
            "All1",
            "All0",
            "Partial saturation",
        ],
        tie_table,
    )
    ood_md = table(
        [
            "Dataset",
            "N",
            "Median range violations",
            "Median q1–q99 exceedances",
            "Median structural robust RMS",
            "Median nearest cosine",
            "P(structural>Trainp95)",
            "P(embedding-distance>Trainp95)",
        ],
        ood_rows,
    )
    assoc_md = table(
        ["OOD measure", "Prediction/route descriptor", "Spearman rho"],
        [[r["ood_measure"], r["target"], r["spearman"]] for r in assoc],
    )
    dup_md = table(
        [
            "Corpus ID",
            "Rows",
            "Extra",
            "Text variants",
            "Metadata variants",
            "Full record variants",
            "Identical full copies",
        ],
        [
            [
                r["corpus_id"],
                r["raw_rows"],
                r["extra_rows"],
                r["unique_texts"],
                r["unique_metadata"],
                r["unique_full_records"],
                r["identical_full_record_excess"],
            ]
            for r in a["collisions"]
        ],
    )

    def write(name, content):
        (root / "reports" / name).write_text(content.strip() + "\n", encoding="utf-8")

    write(
        "FEATURE_PIPELINE_AUDIT.md",
        f"""# Аудит frozen feature pipeline

{LIMITS}

Train={x["train_n"]}; FreshStack={x["fresh_n"]}; dimensions={x["dimensions"]};
technical={x["technical_dimensions"]}. Источники и SHA: plans/PLAN.json,
plans/preservation.json,run_manifest.json. Source snapshots и verification.json
фиксируют реальную исполняемую версию; main uv.lock/.env не изменены.

{table(["Инвариант", "Результат"], [[k, v] for k, v in x["pipeline"].items()])}

Stage4.1 feature manifest fit_query_ids совпал с точным Train order3061;
все split=train. Model.bank и сохранённый feature_bank совпали по mean/variance/
scale/n_samples_seen,word/char vocabulary и IDF,порядку признаков. Сохранённые
коэффициенты NPZ совпали с pickle Ridge; размерность14233. Mean и population
variance Train technical features воспроизвели fitted StandardScaler moments.
Новые transform — тот же FeatureBank.transform; используется float64 sparse CSR,
cached float32 BGE CLS vectors нормированы. NaN/Inf отсутствуют, заполнения missing
нет; sparse implicit zeros — валидные нули, не отсутствующие judgments.
Для всех203FreshStack воспроизведены прежние raw/clipped predictions/routes.
Для Train дополнительно воспроизводится тот же Ridge без обучения; in-sample
прогноз не является независимой оценкой качества.

В pipeline передаётся только список question strings и cached embeddings этих
строк. IDs/source_component/answers/nuggets/qrels/quality не являются признаками.
Нет различающейся очистки/перевода FreshStack: official title+' '+text сохраняется.
Отсутствие нового fit проверяется запретом fit/partial_fit при verification и
AST-аудитом нового кода; хеши прежних артефактов проверены до и после вычислений.

41technical features:11STRUCTURAL,15PATTERNS,14WORDS,question_word. Самостоятельного
code-volume/fenced-code feature в Primary нет. YAML/JSON/CLI/version/API/path flags
и special/numbers/uppercase являются реально существующими признаками, но не
экспертной классификацией кода; новая code feature не вводилась. Embedding axes
не интерпретируются как независимые семантические признаки.
""",
    )
    write(
        "FEATURE_SHIFT_REPORT.md",
        f"""# Train vs FreshStack feature distribution shift

{LIMITS}

{table(["Feature", "Train median", "Train max", "Fresh min", "Fresh median", "Fresh max"], comparison)}

{shift_table}

Полные mean/populationSD/median/min/max/q1/q5/q25/q75/q95/q99 и NaN/Inf/missing
counts представлены в feature_distribution_statistics.csv отдельно для raw и
frozen-scaled41technical features. feature_shift_metrics.csv содержит range и
quantile exceedance rates, Wasserstein,robust-scaled Wasserstein и PSI.
Reference и bins вычислены только по Train. PSI: уникальные Train decile edges,
outer infinity bins,0.5count smoothing; для constant Train feature bins c±0.5.
У бинарных/repeated-value features quantile intervals и bins могут быть узкими;
PSI зависит от binning и не имеет здесь формального significance threshold.
Robust scale=1.4826MAD; fallback IQR/1.349,populationSD,1. Для constant variables
scaled distance отражает условно выбранную единицу, поэтому range violations
сообщаются отдельно. Сортировка descriptive, не feature selection для модели.

TF-IDF/embedding: агрегированы nnz,L2 norms,zero rows и доли OOV word/char analyzer
terms. OOV fraction counts terms/ngrams, не долю semantic unknown queries.
Implicit sparse zeros не трактуются как missing. Полные transformed Train ranges
для арифметического аудита каждого coordinate находятся в
matrices/train_feature_reference.npz; это не множество независимых axis-level tests.
Все FreshStack вопросы длиннее Train maximum по chars/words/bge_tokens.
Это наблюдаемое изменение входного формата; причинный вклад в retrieval errors
отдельно не идентифицирован. Code-volume отсутствует в исходном pipeline.
""",
    )
    write(
        "RIDGE_EXTRAPOLATION_REPORT.md",
        f"""# Raw Ridge extrapolation и диапазон качества

{LIMITS}

{raw_md}

Для203FreshStack range=[{x["raw_fresh_min"]};{x["raw_fresh_max"]}]. Extreme query
заранее определён как хотя бы один prediction вне[0,1]:{x["extreme_queries"]}/203.
Mean excursion включает нули допустимых predictions; max(-Q,Q-1,0) сохранён per-pair.
Intercepts={full["intercept"].tolist()}. Коэффициенты/preprocessing не изменялись.
Raw predictions реконструируются как intercept+sum_j beta_sj*x_j; проверены
все Train/Fresh rows. Это bounded-quality regression, не вероятности классов;
здесь не обучается score calibrator и не вычисляется фиктивный calibration PASS.

Матрицы transformed X сохранены sparse; full_contributions.npz содержит beta*x,
coefficients/intercepts и relative-to-Fixed contributions. Каждый extreme query
имеет JSON в extremes/ с raw/transformed technical values и Train ranges;
full coordinate values/order/reference bounds указаны как row/path в matrices/.
Для TFIDF и embeddings 'raw coordinate' уже является результатом замороженного
vectorizer/encoder; отдельной новой raw-semantic координаты нет. Текст вопроса
сохранён полностью. Никаких изменений clipping или дополнительной оценки qrels.
""",
    )
    write(
        "FEATURE_CONTRIBUTION_REPORT.md",
        f"""# Точная аддитивная декомпозиция

{LIMITS}

{top_contrib}

Для каждой стратегии Q_raw=b_s+Σβ_sj*x_j. Для s≠Fixed:
ΔQ_raw=(b_s-b_F)+Σ(β_sj-β_Fj)*x_j. Обе формулы проверены по всем203FreshStack
rows; отдельные group contributions даны в tables/group_contributions.csv.
feature_contributions.csv включает все41technical coordinates и общий top10
координат по |вкладу| для каждого query/target (union с удалением повторов); это presentation subset.
Полный неселективный массив absolute203×4×14233 и relative203×3×14233 сохранён
float64 в matrices/full_contributions.npz. Таблица выше рассчитана по полному
массиву, а не только по выбранным top features.

Отдельные вклады (например,max|special|≈62.064) могут быть больше raw prediction
и суммы technical блока из-за взаимной компенсации знаков коррелирующих счётчиков.
Большие коэффициенты не равны большим вкладам: учитываются фактические frozen-scaled
values. Знак/величина contributions объясняют численную экстраполяцию модели;
коррелирующие счётчики нельзя интерпретировать как независимые causal effects.
Устранение feature/group в текущем этапе не выполнялось и качество таких ablations
не измерялось. Относительные contribution differences важны для маршрута: общий
большой positive offset может насыщать все4качества и уничтожать их различия.
""",
    )
    write(
        "CLIPPING_TIE_BREAKING_REPORT.md",
        f"""# Clipping и deterministic argmax

{LIMITS}

{tie_md}

STRATEGIES={list(STRATEGIES)}; np.clip(raw,0,1), затем np.argmax, первый tied index.
Исходный выбор FreshStack={x["fresh_choices"]}. Clipping-created tie133/203
подтверждён exact equality, raw range и184BM25 routes воспроизведены.
Все4clipped1:{x["all_one"]}; все4clipped0:{x["all_zero"]}. Категория 'unique maximum'
численная, не откалиброванная уверенность. Raw exact ties и clipping-created ties
разделены; all1/all0/partial saturation — пересекающиеся flags, не сумма категорий.
clipping_ties.csv сохраняет размеры/полные max sets до/после и raw/clipped choices.

Raw-argmax replay меняет{x["raw_argmax_route_changes"]}routes. Исчерпывающий replay
24перестановок tie order меняет от0до{x["max_order_changed_routes"]}routes.
Все варианты в tables/tie_order_replays.csv: только sensitivity routes, без nDCG,
utility/Validation/FreshStack quality scoring и без выбора 'лучшего' порядка.
Таким образом, BM25 dominance частично механически определяется первым index
при насыщенных maxima; точный счёт BM25 среди tied/unique приведён в summary.
Это не объективное распределение наиболее подходящих retrieval strategies.
""",
    )
    write(
        "OOD_DIAGNOSTICS_REPORT.md",
        f"""# OOD относительно исходного Train

{LIMITS}

{ood_md}

Статистики только Train; structural distance в пространстве исходных11STRUCTURAL
features: RMS((x−median_Train)/robustscale_Train). Range/quantile count использует
все41technical features; NN cosine использует1024мерные fixed BGE CLS embeddings
целиком, не семантические интерпретации отдельных axes. Train self-neighbor исключён.
Reference Train nearest-neighbor distance in-sample (с остальными Train), что
оптимистичнее независимого reference; это descriptive OOD, не вероятность ошибки.
Порог p95 вычислен только по Train и используется лишь как diagnostic annotation,
не safety/fallback threshold и не обученный OOD classifier.

{assoc_md}

Within-FreshStack structural RMS связан с |raw prediction| (rho≈.567), но с
maximal ties и BM25 route связь слабая (rho≈.060/.068). Embedding distance связан
с magnitude отрицательно (rho≈−.412), а не как монотонный риск. Поскольку все203
выше Trainp95, такой diagnostic flag различает домены, но не случаи внутри этого
pilot. Это ограничивает обоснование OOD-aware abstention: fallback может поглотить
все external queries; полезность guardrail ещё не измерялась.

Корреляции exploratory/перекрывающиеся, без causal inference и без подтверждающих
p-values. Изменения входного формата, темы и размера вопросов смешаны; embedding
novelty не доказывает нерелевантность или невозможность будущей адаптации.
Параметры distances/bins/cutoffs не выбирались по retrieval quality. В текущем
этапе никакая OOD-aware policy не создавалась.
""",
    )
    write(
        "FRESHSTACK_DUPLICATE_ID_AUDIT.md",
        f"""# Повторный аудит исходных corpus IDs

{LIMITS}

Raw rows={a["raw_rows"]},uniqueIDs={a["unique_ids"]},extra rows={a["extra_rows"]}.

{dup_md}

Итого8лишних строк — точные полные копии; ещё1 — дополнительная конфликтующая
текстовая версия первого ID. Metadata-only differences отсутствуют.
У обеих версий длина9898символов и одинаковый multiset строк; whitespace
normalization их не уравнивает. Unified diff показывает перенос блока описания
параметра stream внутри перечня аргументов, без добавления/удаления строк. Это
позиционное различие текста, а не установленное противоречие фактов. Все row
indices/text/full-record/metadata SHA сохранены в duplicate_audit.json.
Официальный dictionary last-row-wins воспроизведён ранее корректно; canonical
text hash сверяется с data/chunks.jsonl. Никаких новых ID/chunking/qrel corrections.

BLOCKER однозначной текстовой provenance/позиционной воспроизводимости: published judgment для collided ID не указывает,
к какой из2текстовых версий он относится. Native judgments для conflicting ID:
{a["conflicting_id_native_judgments"]},queries={a["conflicting_id_judged_query_count"]}.
Его occurrences в сохранённых Top50={a["conflicting_id_top50_occurrences"]},
Top5={a["conflicting_id_top5_occurrences"]}. Это не исключает косвенное влияние
индекса/конкуренции кандидатов и не является чувствительностным rescore.
Blocker относится к однозначной semantic интерпретации затронутых judgments;
семантическое противоречие не установлено; он не означает ошибку official loader и не мешает диагностике
frozen feature pipeline. Stage4.2B не исправляется и не пересчитывается.
Разрешение версии/пересмотр метрик требует отдельного решения исследователя.
""",
    )
    tied_bm25 = int(
        ((tie.dataset == "fresh") & tie.order_determined & (tie.selected == "bm25")).sum()
    )
    o = ood[ood.dataset == "fresh"]
    write(
        "STAGE_4_3_1_SUMMARY.md",
        f"""# Stage4.3.1 — завершённая offline диагностика

{LIMITS}

Frozen model/bank/scaler/vocab/order14233/features воспроизведены; Train3061 и
Fresh203. Нет pipeline mismatch, missing-value substitution или нового fit.
Наиболее выраженный numeric shift:

{shift_table}

Экстремальные raw predictions:{x["raw_fresh_min"]:.6f}–{x["raw_fresh_max"]:.6f};
{x["extreme_queries"]}/203query имеют хотя бы один prediction вне[0,1].
Главные contributors показаны ниже; сумма beta*x+intercept точна.

{top_contrib}

Created maximal ties133/203,all1={x["all_one"]},all0={x["all_zero"]},BM25routes184.
BM25 выбран при tied maximum в{tied_bm25}случаях, при unique maximum в{184 - tied_bm25}.
Raw-argmax меняет{x["raw_argmax_route_changes"]}routes; order replay меняет до133.
Replay не оценивался по качеству. Это поддерживает численный механизм
technical extrapolation→saturation→deterministic first-index choice, но не даёт
каузальной оценки влияния каждого признака на relevance/quality.

OOD: median structural RMS={o.structural_robust_rms.median():.6f},
median nearest Train cosine={o.embedding_nearest_cosine.median():.6f};
{int(o.structural_above_train_p95.sum())}/203 structural и
{int(o.embedding_above_train_p95.sum())}/203 embedding-distance выше Trainp95.
Никакого OOD classifier/threshold optimization или calibrator обучения.

Дубликаты:49514raw/49505unique,8identical full copies+1conflicting text variant;
text-version provenance blocker зарегистрирован отдельно; содержательное противоречие
не установлено. Старые qrels/rankings/metrics
не изменялись. Полная детализация и ограничения —8тематических reports,CSV/NPZ,
extreme query JSON,PNG/SVG. Проверки и хеши — verification.json/completion.json.

Приоритет Stage4.3.2: A Robust Ridge → D OOD abstention → B small nonlinear quality
regression → C headroom-aware selection. Это ранжирование инженерной обоснованности,
не сравнение их измеренного качества: ни один кандидат не реализован/обучен.
Минимальный протокол в STAGE_4_3_2_PROPOSAL.md сохраняет Train-only grouped nested
cross-fitting и прежние критерии +.02/positive paired CI/p95≤1.2×Fixed.
HOLD; Stage4.3.2 не начат. Остановка после4.3.1.
""",
    )
    write("STAGE_4_3_2_PROPOSAL.md", PROPOSAL + "\n\n" + LIMITS)
    save(
        root / "reports_manifest.json",
        {p.name: file_hash(p) for p in (root / "reports").glob("*.md")},
    )


PROPOSAL = """# Проект Stage4.3.2 — Robust Utility-aware Router (не реализован)

Приоритет обоснования: A→D→B→C. A адресует подтверждённую экстраполяцию существующих
technical counters. D ограничивает риск вне Train support, но fallback сам может
быть слаб на другом домене. B ограничивает линейную экстраполяцию по конструкции,
но не гарантирует transfer. C ближе к utility decision, но сложнее при weak labels.
Здесь нет empirical ranking этих ещё не обученных моделей.

## Общий контракт будущего эксперимента

Только исходный разрешённый Dataset A Train3061/505source_component groups.
Существующие Train per-strategy source-anchor nDCG5 — targets, не expert gold.
Q_s(q),d_s=Q_s−Q_F,G=max_s d_s,регret=max_sQ_s−Q_selected. Fixed=hybrid_rerank;
original Primary Ridge(all)/pool4/weights сохраняются отдельными comparators.
Ответы/qrels/IDs/source paths/retrieval scores/full rankings доступны только при
формировании Train targets и evaluation, не как input features. Query-only TFIDF,
существующие41technical и frozen BGE embeddings. Новые feature groups не добавлять.

Grouped nested cross-fitting:5outer source_component folds,shuffle seed42;
3inner grouped folds в каждом outer train. Заранее сохранить membership+hashes,
не разделять duplicate-linked components. Certified paraphrase groups отсутствуют,
residual grouping uncertainty сообщать. Все vectorizer/scaler/reference statistics,
quantile clipping/OOD refs fit ТОЛЬКО на соответствующем training fold. Cached
pretrained embeddings допустимы, train-fitted vocab/IDF/scaler из полного Train
в CV использовать нельзя. Неизменённый frozen Primary на Train — in-sample,
поэтому для честного OOF сравнения нужен отдельный fold-fitted reference replica
той же зарегистрированной Ridge specification, не перезапись Primary.

Не более8candidate configurations: по2 на A–D. Верхняя граница8×3×5=120inner
configuration fits плюс20outer candidate fits и5fold reference replicas; число
scalar target estimators у многоголовых моделей учитывать отдельно (до4/head).
Единый deterministic seed42, CPU4threads, без больших моделей/новых данных.
Данный бюджет — проект, требует согласования до первого fit, не текущий запуск.
Минимальная рекомендуемая итерация: только A(2alpha)+Fixed/majority/reference.
Это30inner+5outerA+5outerreference=40multioutput fits; ещё6inner fits на полном
Train для финального выбора alpha и1финальный fit,итого≤47. B/C/D — проектные
расширения,которые требуют отдельного freeze бюджета; не добавлять их после
просмотра результата минимального запуска как незарегистрированные попытки.
Не проводить дополнительные ручные попытки после просмотра OOF/FreshStack.

## Candidate A — Robust Ridge

Гипотеза: техническая стабилизация существующих счётчиков уменьшит numeric
extrapolation и clipping ties. y=Q_s; min Σ||Y−XB||²+α||B||²,intercept отдельно.
Ridge solver=lsqr,tol=1e-4,fit_intercept=True. На неотрицательные count features
chars/words/numbers/special/uppercase/hyphens/
dots/slashes/bge_tokens заранее log1p; mean_word_length/numeric_fraction/flags
без log. Fold Train quantile clipping[.01,.99],robust median/IQR scaling,
constant scale fallback1; TFIDF/CLS прежних семейств. α∈{1,10},2configs.
Прежнее output clipping0..1 и strategy order — frozen policy contract;
changing it requires separate registered candidate. Targets — исходные weak Q.
Преимущества: простой audit и низкая стоимость. Риски: потеря полезного размера,
Train tails/некорректный перенос transformed support,линейность/weak targets.
CPU cost ориентировочно минуты–десятки минут на весь CV; не измерено.

## Candidate B — Small Nonlinear Quality Regression

Гипотеза: tree piecewise-constant predictions уменьшают необоснованную линейную
экстраполяцию.4quality heads HistGradientBoostingRegressor на technical41+CLS1024,
loss squared_error,learning_rate.05,max_iter100,l2_regularization1,
max_leaf_nodes∈{15,31},early_stopping=False,min_samples_leaf20,max_bins255;2configs.
Не densify TFIDF и не менять pretrained encoder.
Targets Q_s,decision argmax clipped predictions. Fit/reference внутри fold.
Риск domain extrapolation остаётся: unseen range попадает в граничный leaf,
small weak Train/переобучение/shared-family correlated targets. CPU бюджет
ориентировочно десятки минут–несколько часов для всех head fits; сначала
отдельно зарегистрированный timing pilot Train-only, без расширения8configs.

## Candidate C — Headroom-aware Router

Гипотеза: разделение 'стоит ли переключаться' и выбора альтернативы снижает
harmful switches. Gate h=1[G>0] по Train,LogisticRegression(C1,solverlbfgs,max_iter1000,class_weightNone,seed42);
три nonlinear advantage heads y=d_s,small boosting specification CandidateB
с15leaves,100iterations. Выбирать s≠F только если gate decision и predicted
positive advantage согласованы; иначе F. Два predeclared gate cutoffs .5/.75
являются проектными Train-CV кандидатами, не порогами, подобранными на FreshStack.
Окончательный выбор только inner folds по utility,не gate accuracy. Query features
тех же семейств, preprocessing fold-only; никаких actual quality input features.
Риски: two-stage errors,редкие opportunities,weak binary target и calibration.
Дополнительные heads увеличивают стоимость: условно десятки минут–часы,не измерено.
Прямая Ridge-регрессия d при одинаковых X,preprocessing,α эквивалентна разности
независимых Ridge Q predictions ДО clipping (линейность smoother); смена записи
target не является новым методом. Здесь отличие — gate/nonlinear decision,
которое всё равно требует фактической проверки,не обещает gain.

## Candidate D — OOD-aware Abstention

Гипотеза: frozen/fold-reference router с abstention уменьшает риск extrapolation.
Policy: если structural robust distance превышает Train-reference quantile,
выбрать заранее фиксированный F,иначе базовый query-only router. Только2configs:
Train p95/p99; statistics вычислять внутри training fold,никакой оптимизации
по FreshStack/Validation quality. Это диагностически обоснованный,но ещё не
обученный/реализованный проект. NN similarity — дополнительная диагностика,
не скрытый третий threshold/search dimension. Нельзя posthoc заменить fallback
на observed FreshStack RRF. Преимущество — явный guardrail; риск — почти все
external queries отправятся в слабый Fixed и исчезнет полезный switching.
Distance overhead CPU мал относительно feature extraction; actual online E2E
стоимость ещё не измерена, embeddings cost не исключать.

## Выбор, контроль риска и независимая оценка

Inner primary selection: средняя retrieval utility Δ=Q_selected−Q_F и regret,
не accuracy hard oracle label. Использовать заранее выбранное правило1SE:
среди configurations в1SE от лучшей utility выбрать меньшие harmful-loss sum,
затем меньшую сложность,затем фиксированный config ID. Harmful rate/gross gain/
gross loss/neutral/missed/optimal sets публиковать,не оптимизировать скрытый
набор safety hyperparameters. Сравнить4constant policies,F,fold-majority и
fold-reference Ridge; majority обучается лишь на training fold и deterministic
tie-choice не объявляется объективным распределением лучших стратегий.

Outer grouped OOF оценивает весь inner-selection algorithm. Это development
оценка,а не окончательный Test. Paired source-component bootstrap2000seed42,
95%CI; заранее определить Holm family4(candidate selection algorithms vs F).
Не объявлять probabilistic calibration или non-inferiority без протокола.
После Train-only выбора fit финального кандидата на всём разрешённом Train,
заморозить code/config/feature/model/data hashes,политику ties/fallback и критерии
ДО независимой оценки. Ни DatasetA745Validation,ни LangChain203 не использовать
для выбора/остановки/дополнительных попыток: оба уже раскрыты exploratory.
Другие FreshStack domains reserved; их открытие и финальный Test требуют отдельной
авторизации с заранее фиксированным назначением,cohort и multiplicity.

Исходные критерии не ослабляются: ΔnDCG5≥+.02,положительная нижняя paired95%CI,
p95online≤1.2×Fixed на том же hardware/cache/warmup,включая признаки/router/
selected retriever/query embedding/reranker. Offline diagnostics не online cost.
Stage4.4 latency protocol согласовать отдельно. Независимость semantic gold,
pooling uncertainty и FreshStack collided-ID version blocker учитывать отдельно.
HOLD остаётся; новые annotations/LLM/Production запрещены без нового решения.
Ни один кандидат этого документа не реализован/обучен в Stage4.3.1.
"""


def figures(root=ROOT):
    plt.rcParams.update({"svg.hashsalt": "stage431", "font.size": 10})
    stats = pd.read_csv(root / "feature_shift_metrics.csv")
    tech = np.load(root / "matrices/technical.npz", allow_pickle=False)
    preds = pd.read_csv(root / "raw_prediction_diagnostics.csv")
    tie = pd.read_csv(root / "clipping_ties.csv")
    ood = pd.read_csv(root / "ood_diagnostics.csv")
    full = np.load(root / "matrices/full_contributions.npz", allow_pickle=False)
    names = read_json(root / "matrices/feature_order.json")
    manifest = []

    def emit(fig, name):
        fig.tight_layout()
        for ext in ["png", "svg"]:
            p = root / "figures" / (name + "." + ext)
            fig.savefig(p, dpi=300, metadata={"Date": None} if ext == "svg" else None)
            manifest.append({"path": str(p.relative_to(root)), "sha256": file_hash(p)})
        plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, name in zip(axes, ["words", "bge_tokens", "special"], strict=True):
        j = list(tech["names"]).index(name)
        for ds, color in [("train", "#3366aa"), ("fresh", "#dd7733")]:
            ax.hist(tech[ds][:, j], bins=35, alpha=0.5, density=True, label=ds, color=color)
        ax.set_title(name)
        ax.set_xlabel("Raw frozen feature")
        ax.set_yscale("symlog", linthresh=0.001)
        ax.legend()
    emit(fig, "feature_distributions")
    top = stats[stats.space == "raw_technical"].nlargest(12, "robust_scaled_wasserstein").iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top.feature, top.robust_scaled_wasserstein)
    ax.set_xlabel("Wasserstein / Train robust scale (descriptive)")
    emit(fig, "feature_shift_ranking")
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.5))
    for ax, s in zip(axes, STRATEGIES, strict=True):
        for ds in ["train", "fresh"]:
            ax.hist(
                preds[(preds.dataset == ds) & (preds.strategy == s)].raw_prediction,
                bins=40,
                alpha=0.5,
                density=True,
                label=ds,
            )
        ax.axvline(0, color="black", ls=":")
        ax.axvline(1, color="black", ls=":")
        ax.set_title(s)
        ax.legend()
    emit(fig, "raw_prediction_distributions")
    fig, ax = plt.subplots(figsize=(7, 4))
    bottom = np.zeros(2)
    for kind in ["below", "inside", "above"]:
        v = [
            float((g.raw_prediction < 0).mean())
            if kind == "below"
            else float((g.raw_prediction > 1).mean())
            if kind == "above"
            else float(((g.raw_prediction >= 0) & (g.raw_prediction <= 1)).mean())
            for _, g in preds.groupby("dataset", sort=False)
        ]
        ax.bar(["train", "fresh"], v, bottom=bottom, label=kind)
        bottom += v
    ax.set_ylabel("Fraction of four-strategy predictions")
    ax.legend()
    emit(fig, "clipping_saturation")
    mean = abs(full["absolute"]).mean((0, 1))
    ix = np.argsort(mean)[-12:]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh([names[i] for i in ix], mean[ix])
    ax.set_xlabel("Mean |beta*x|; not causal importance")
    emit(fig, "feature_contributions")
    for key in ["structural_robust_rms", "embedding_nearest_cosine"]:
        fig, ax = plt.subplots(figsize=(7, 4))
        for ds, g in ood.groupby("dataset", sort=False):
            ax.hist(g[key], bins=35, alpha=0.5, density=True, label=ds)
        ax.set_xlabel(key)
        ax.legend()
        emit(fig, "ood_" + key)
    fig, ax = plt.subplots(figsize=(8, 4))
    pos = np.arange(4)
    for i, ds in enumerate(["train", "fresh"]):
        g = tie[tie.dataset == ds]
        ax.bar(
            pos + (i - 0.5) * 0.35,
            [float((g.selected == s).mean()) for s in STRATEGIES],
            width=0.35,
            label=ds,
        )
    ax.set_xticks(pos, STRATEGIES)
    ax.set_ylabel("Route fraction")
    ax.legend()
    emit(fig, "strategy_frequencies")
    fig, ax = plt.subplots(figsize=(7, 4))
    f = tie[tie.dataset == "fresh"]
    for i, key in enumerate(["raw_tie_size", "clipped_tie_size"]):
        ax.bar(
            np.arange(1, 5) + (i - 0.5) * 0.35,
            [(f[key] == j).sum() for j in range(1, 5)],
            width=0.35,
            label=key,
        )
    ax.set_xticks(range(1, 5))
    ax.set_xlabel("Maximal set size")
    ax.set_ylabel("FreshStack queries")
    ax.legend()
    emit(fig, "maximal_tie_sets")
    save(root / "figures_manifest.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.root != ROOT and not args.root.resolve().is_relative_to(Path("/tmp")):
        parser.error("Alternative output must be under /tmp")
    reports(args.root)
    figures(args.root)
    print("9 reports and9 PNG300dpi/SVG pairs complete")
