# Stage 4.3.1 — Feature Shift, Extrapolation & Calibration Diagnostics

Этап завершён как offline exploratory диагностика. Primary Ridge(all), scaler,
словарь, коэффициенты, retrieval pool и Fixed hybrid_rerank не изменены.
Новые router/candidate models не реализованы и не обучались. Stage4.3.2 не начат.
Production HOLD сохраняется. Test/Audit/Calibration judgments и другие FreshStack
домены не использовались; Validation не использовалась для подбора решений.
Указанные пользовательские skills отсутствуют; применён fallback oracl/AGENTS.md.

## Воспроизведение

Из корня репозитория в существующей .venv-router. Новых зависимостей/моделей нет,
main uv.lock/.env сохранены. BGE используется только как ранее сохранённые query
vectors плюс локальный tokenizer:0новых encoder/model/retrieval/LLM forwards.
Завершённые результаты находятся в artifacts/stage4_3_1/completion.json.
Не перезаписывать готовый пакет ради повторной проверки; отдельное воспроизведение:

```bash
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.shift431 \
  --output /tmp/stage431-reproduction
MPLCONFIGDIR=/tmp/stage431-mpl PYTHONPATH=src \
  .venv-router/bin/python -m adaptive_rag.routing.shift431_reports \
  --root /tmp/stage431-reproduction
```

Проверка исходного пакета и реальное повторение scientific tables в TemporaryDirectory:

```bash
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.shift431_verify --replay
```

Verification пишет только новый verification.json текущего этапа. После отдельного
проверочного прогона его timestamp меняется; для сохранения seal нужно заново
проверить logs и выполнить --seal. Для первичной сборки этого этапа использовались
тот же shift431 без --output, reports без --root, затем verification --replay.

```bash
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  PYTHONPATH=src .venv-router/bin/python -m pytest -q
.venv-annotation/bin/ruff check --line-length 120 src tests
.venv-annotation/bin/ruff format --check src tests
PYTHONPATH=src .venv-router/bin/python -m adaptive_rag.routing.shift431_verify --seal
```

Seal требует logs/tests.log,lint.log,format.log и успешный verification.json с15
byte-exact replay files. При ручном повторении вывод проверок направить в эти logs.
Lint120/default formatter сохранены из прошлых этапов: registered source со строкой
113columns не переписывается. Все scientific Stage4.2B artifacts защищены хешами.

## Реальные результаты

Train3061/source_component505,FreshStack203. Frozen feature order14233,technical41,
model Ridge alpha10/solverlsqr/tol1e-4/fit_interceptTrue,epsilonNone. Standalone bank
и model.bank совпали по IDF/vocabulary/scaler statistics. Train moments scaler
воспроизведены. Полные raw/clipped predictions/routes FreshStack совпали с4.2B.

Train maximum23words/142chars/45BGEtokens; FreshStack minima43/268/62. Все203
выходят за Train range по этим3счётчикам. Особо сдвинуты special,bge_tokens,chars,
words,dots,numbers,slashes,uppercase. Code-volume feature в Primary нет;
существующие regex flags не объявляются новой экспертной классификацией кода.

Главные mean absolute contributions:words5.047,special4.776,chars3.789,
bge_tokens2.164. Отдельные большие знаковые вклады компенсируются; их величины
не являются causal importance для retrieval relevance. Полная float64 beta*x
декомпозиция сохраняется, включая relative-to-Fixed contributions.
Raw Fresh range[−17.830764;49.930728],195/203extreme queries,599/812raw values
вне[0,1]. Maximal ties до clipping0,после133;all1=52,all0=42. BM25routes184,
из них132при tied maximum и52при unique maximum. Raw-argmax replay меняет35routes,
перебор24порядков меняет до133routes; никакой quality scoring этих вариантов.

Median nearest Train cosine:Train(leave-self-out).777477,Fresh.508244.
Median structural robust RMS:Train.700,Fresh42.895. Все203Freshqueries выше обоих
Trainp95,но within-Fresh tie/BM25 associations со structural RMS слабы(~.060/.068).
Поэтому OOD flags не готовы как полезная abstention policy без нового исследования.
References/bins/quantiles только Train; нет OOD classifier или calibrator обучения.

Raw49514/unique49505:8полных копий+1дополнительная текстовая версия одного ID.
Metadata одинаковы; обе версии9898chars с тем же multiset строк,перемещён блок
описания stream. Фактическое противоречие не установлено; точная version provenance
неоднозначна и зарегистрирована как отдельный blocker. Conflicting ID имеет3native
judgments/1query,но0occurrences в сохранённых Top50/Top5. Косвенное влияние порядка
текста/индекса не оценено; corpus/qrels/Stage4.2B metrics не менялись/не пересчитаны.

## Артефакты и контроль

plans/PLAN.json зарегистрирован до новых вычислений; preservation.json защищает
18043прежних файла. living state до обновлений сохранён в plans/prior_state/.
9Markdown reports,9PNG300dpi+9SVG,195extreme JSON,requiredCSV и дополнительные
таблицы/group contributions/24route-only replays,полные matrices/coefficients/
per-feature Train reference ranges,run/verification/completion manifests.
feature_contributions.csv — все41technical плюс общий top10координат по |вкладу| на query/target (union);
полный неселективный массив absolute203×4×14233 и relative203×3×14233 — NPZ.
Raw TFIDF/CLS coordinate уже является результатом прежнего frozen vectorizer/encoder;
raw query text сохранён,technical raw/transformed values и Train ranges — в JSON.

270tests passed101.33s,6старыхsklearnFutureWarnings;10targeted первоначально passed.
Independent verification:16320prediction/tie checks,полные absolute/relative arrays,
Train-only references,blocked-fit execution,AST no-fit,15byte-exact replay files,
duplicate canonicalization и18043previous SHA checks. Последующие проверки OOD
и финальный source snapshot фиксируются verification/completion manifests.
Полный pytest включает прежние synthetic training fixtures в изолированных tmp
каталогах: они не являются новыми научными router-моделями и не входят в результаты
этого этапа. Реальный frozen inference отдельно проверен при заблокированных fit.
Формальная запись проблемы exact text-version provenance — blockers.json;
её решение и любой rescore требуют отдельного согласования.
Первоначальный NumPy boolean-ptp diagnostic traceback сохранён; исправлен только
числовой интерфейс расчёта корреляций, модель/методика не менялись.

Предложение Stage4.3.2: A Robust Ridge→D OOD abstention→B small nonlinear regression→
C headroom-aware selection. Это инженерный приоритет,не measured quality ranking.
Минимальный проект: A(2alpha)+baselines,5outer×3inner/≤47multioutput fits;
расширение A–D≤8configs — отдельный freeze бюджета. Протокол сохраняет
+.02nDCG5,positive paired95%CI,p95online≤1.2×Fixed. Preprocessing fit только training
fold; folds/hash/model freeze до независимой оценки. Ни один кандидат сейчас не
реализован. Stage4.3.2 и самостоятельное открытие reserved domains не разрешены.
