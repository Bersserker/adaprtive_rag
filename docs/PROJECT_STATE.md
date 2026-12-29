# Состояние проекта для новой машины и новой сессии Codex

Актуальный статус на 29 декабря 2026: Stage4.3.1 завершён; HOLD сохранён,
Stage4.3.2 не начат. Подробный итог — последняя секция и docs/routing/STAGE4_3_1.md.
Ниже сохранены исторические снимки состояния предыдущих итераций.

27 декабря 2026 года. Авторитетные источники — root AGENTS.md, oracl instructions,
docs/PROGRESS.md и immutable manifests; история чата не нужна.

## Исследование

ВКР: адаптивный выбор retrieval strategy для RAG по технической документации.
Пул: BM25, BGE-M3 dense, hybrid RRF, hybrid+rerank (BGE-reranker-v2-m3).
Общий upstream corpus/chunking, RRF60, candidate depths50, saved Top10/context5.
Объект адаптации — стратегия поиска по query, не генерация/HyDE/GraphRAG/RL.
Цель — проверить headroom и затем, только с отдельным разрешением, query-only
router. Source dataset — K8s Docs RAG Bench pinned revision
`f8194207544316e1db44ce1f0e81e5cf34a8055b`, CC BY4.0, 7908 чанков.
Test split не скачивался и не открывался.

## Завершённые работы

- Этапы0–1: audit/approved dev_v1 cleanup, 4351 development queries, binary
  source-anchor positives grade1; отсутствующие пары хранятся unknown.
- Этап2: четыре retrieval pipeline, pinned BGE weights/runtime, настоящая CUDA
  smoke на RTX3060 Laptop; отчёт docs/retrieval/STAGE2_REPORT.md.
- Этап3: independent fixed selection на745 validation queries, pilot200 train
  queries из200 source groups, 2980+800 cells. hybrid_rerank выбран на binary
  validation. Pilot Oracle=.887669, baseline=.814674, Gap=.072995,
  paired95%CI [.048983,.099089], 36 strict-improvement queries,10 all-zero.
  Все результаты exploratory, не confirmatory thesis evidence.
- Этап3.1: дополнительная offline аналитика; unique wins9/8/2/28,
  all-optimal-ties-inclusive135/118/130/164; pool **2027** уникальных пар
  на200 запросов, все grades пустые. Calibration252 pairs/25 queries,
  audit264/25, production1511/150, seed31042. Предыдущий report и manifests
  сохранены в docs/annotation и artifacts/annotation/stage31.
  Streamlit/LLM local draft/QA/Graded protocol реализованы,96 tests прошли.

## Текущая итерация3.2

Пользователь принял3.1 и разрешил инфраструктуру калибровки/независимого audit и
перенос Ubuntu24.04 → Windows11/RTX5070/Python3.12/uv. Новые additive modules
`adaptive_rag.annotation32` используют прежний Store/PROMPT/SCHEMA/quality.
Старый код3.1 не переписан. Изменяемые entrypoints AGENTS/progress имеют exact
snapshot в artifacts/annotation/stage32/prior_stage31, исходный manifest не изменён.

Ручной UI русский, показывает pair/query progress, скрывает done по умолчанию,
поддерживает намеренную правку и export/resume, не читает automatic judgments.
API default local127.0.0.1:1234/v1, LM Studio/Qwen3-8B Q4_K_M только кандидат.
Реализация provider-neutral; optional remote требует явного HTTPS/config,
проверки разрешённости передачи/terms и CLI flag. Внешние LLM не вызывались.

На Ubuntu локальный /models недоступен. Настоящая Windows/model/API performance
ещё не проверена. Реальных human/LLM/adjudicated judgments и реального agreement
нет; freeze.json **не создан**, audit закрыт. Технические тесты используют
synthetic fixtures/pytest tmp, их labels не являются scientific evidence.
Документация текущей итерации: docs/annotation/stage32/{WORKFLOW.md,LM_STUDIO.md,
STAGE32_REPORT.md}. Итерация заканчивается инфраструктурой/пакетом переноса.

## Неизменяемые материалы и gate

`docs/oracle/STAGE3_PLAN.json` SHA256
`01a21978d27ef5237d62007a7a00929dcc47524536c481aac90d54fd242e1e86`;
зарегистрированные code/config/uv.lock/protocol не редактировать.
Полный run: artifacts/runs/stage3/stage3-1798322390567674881-a0862018/.
`docs/oracle/GRADED_ORACLE_PROTOCOL.md` — будущий graded scoring protocol,
не разрешение считать Oracle сейчас. hybrid_rerank сохраняется comparator,
не переименовывается в independently selected graded Best Fixed.

**HOLD**: исходные binary qrels неполны и unverified. Unknown считался0 только
в binary pilot. Top5 pooled judgments не дают полного gold/Recall denominator.
Human evidence/semantic/version review не выполнены. Подгруппы query_type
эвристические. Старую Recall@5/mean-latency гипотезу и draft nDCG@5/p95 ещё надо
согласовать для confirmatory работы. oracl protocol draft, freeze hash null.
Не обучать router, не открывать test, не считать Graded Oracle/production сейчас.

## Восстановление

Код передать через пользовательский Git commit/push либо source overlay;
автоматического push/commit нет. Raw/processed/runs/blind packages вне Git
в отдельном stage32-artifacts.zip с hashes. Среды/модели/caches/.env не входят.
См. docs/MIGRATION.md и docs/SETUP_WINDOWS.md. Все необходимые manifests,
registered protocols, corpus revision, saved rankings и bootstrap переносятся;
не повторять завершённый retrieval для их восстановления.

Skills fallback полностью tracked в oracl и .agents/skills/README.md. Следующая
сессия должна выполнить docs/NEXT_STEPS.md, не полагаться на личные Skills/кеши.

## Latest architecture update: Ubuntu client and LAN LM Studio

The new user instruction cancels project migration to Windows. Ubuntu remains
the project host; Windows/RTX5070 serves google/gemma-4-e4b through LM Studio LAN.
Current instructions are docs/annotation/LM_STUDIO_LAN.md. Historical Windows
migration/source packages remain preserved but are not the current workflow.
Active configuration permits local or exact allowlisted private IPv4+port only;
cloud remote is disabled. Generation authorization is ten calibration smoke pairs
(two per query_type, seed42), not full calibration. .env was absent and the pasted
IP xx.x.x.2 is a mask; actual private host is pending. No real model results may
be inferred from synthetic technical tests. See docs/annotation/stage32_lan/REPORT.md.


Latest connection update: actual LAN endpoint10.0.85.2:1235 is configured in
ignored .env. Check outside sandbox network limits returned TCP timeout10.010s
before /models. No LLM smoke or judgments; blocker is now connectivity.


Current endpoint after user correction:http://10.0.85.2:1234/v1. Stale allowlist
port synchronized to1234; latest TCP check still times out10.006s before API.
No actual model ID, smoke judgments or model performance observations.


Latest VPN clarification: LLM is in VPN. Client now uses optional explicit
LLM_NETWORK_INTERFACE=outline-tun1 for sockets, without global route changes.
VPN TCP opens; GET/models closes with remote_disconnected. No generation.
173 tests passed; blocked on VPN HTTP reachability/topology information.


Current stage3.2 result:direct Ethernet192.168.1.85:1234 works; exact model
google/gemma-4-e4b confirmed. .env interface empty. Authorized10-pair smoke
run-f1ae0bdd0504 completed:9 valid,1 rejected,13 POST/3 retries. Failed exact
evidence on item-0255 (whitespace before punctuation). No independent human
quality validation; no mass calibration/audit/production/test. Stopped after
smoke; see docs/annotation/stage32_lan/REPORT.md.


## Current stage3.2: extended smoke complete; stopped

Latest approved result:extended-17c8d554a5eb with annotation_v2 and validation
feedback,50 calibration pairs (item-0255 regression+49 new),seed42,10/type.
50/50 technical acceptance,47/50 first attempt;54 POST,4 intermediate evidence
failures resolved by4 retries,0network errors. Item-0255 passed first attempt.
Wilson95%CI final92.87-100%; no semantic-quality proof or significance claim.
Initial smoke/prompt and Stage3/3.1 preserved. Existing.env/network unchanged.
180 tests passed; Streamlit health200 and AppTest passed. Detailed independent
reviewer guide:docs/annotation/CALIBRATION_REVIEWER_GUIDE_RU.md. Coordinator
report:docs/annotation/stage32_extended/REPORT.md (do not show to independent
reviewer before completion). Full Calibration/Audit/Production/Test,Graded
Oracle/router/stage4 remain unauthorized. Stop here after extended smoke.


## Current stage3.2: full LLM Calibration complete; human work pending

Completed run calibration-c9f6cd63feec:252 processed,249 accepted,3 requires_human_review,278 POST,26 retries,0 network errors.
All252 processed fresh under frozen annotation_v2,existing model/generation/
LAN/.env settings. Accepted LLM export prepared separately from human Store;
requires_human_review has null relevance and separate diagnostics. No item-level
LLM grades/quotes/rationale disclosed in current report. Aggregate-only report:
docs/annotation/stage32_calibration/REPORT.md. Human command/export guide:
docs/annotation/stage32_calibration/README.md.183 tests and UI readiness passed.
Independent human judgments are awaited; no semantic metrics computed.
Do not repeat generation or open Audit/Production/Test,Graded Oracle/router/stage4.
This task stops after LLM Calibration; further work requires the next instruction.

## Последнее состояние: Multi-LLM Judge, Qwen smoke не прошел

Авторизованная поправка к3.2: Gemma из готовой Calibration + независимая Qwen,
сначала10пар smoke, полная252 только после технического pass. Реальный model ID
`qwen3.5-9b` подтвержден через тот же LAN API. `.env` не менялся.
Smoke `run-9967b593c9ba`:0/10принято,40попыток с пустым content/invalid_json,
0сетевых/HTTP ошибок,120.860s. Полная Qwen Calibration не запускалась.
Gemma остается249/252 в прежнем неизменном run,повторныхPOST нет.

Инфраструктура нескольких судей/CI/disagreement sampling готова;196тестов прошли.
Межмодельные показатели пока отсутствуют.50случайных blind human пар подготовлены;
дополнительные25согласия+25расхождений ожидают Qwen. Не считать будущий сокращенный
набор уже завершенным. Audit264 закрыт; Oracle sensitivity только протокол.
См.docs/annotation/multijudge/REPORT.md и README.md. STOP до отдельного решения
о диагностике Qwen и новом smoke. Не запускать повторные генерации автоматически.

## Последняя проверка: Qwen3.8-27B также не прошла технический smoke

По запросу пользователя проверена установленная `qwen/qwen3.8-27b`:
`run-7ed93d06d278`,10пар,0принято,40попыток/30ретраев,40пустых content/invalid_json,
0network/HTTP ошибок,wall614.796s. Полная Qwen38 Calibration не запускалась.
Отдельный `configs/annotation32/judges_qwen38.yaml`; прежний конфиг и.env сохранены.
Runtime/prompt/schema/validator/guidelines не менялись.13тестов повторно прошли;
290защищенных файлов и Stage3/3.1 проверены по хешам. Согласие с Gemma отсутствует,
поскольку нет полной Qwen38 Calibration. См.docs/annotation/qwen38/REPORT.md.
STOP после smoke. Следующий шаг требует решения о диагностике structured output
локального сервера; новой генерации/production/audit/test/Oracle/router нет.

## Последний результат: one-pair smoke после отключения thinking — успешен

Пользователь отключил thinking и разрешил только1пару. Run one-72942da85a1c:
1/1accepted,1POST0retry,JSON/schema/exact evidence valid,wall10.421s.
content361символ,reasoning_content0,reasoning_tokens0,finishstop.
См.docs/annotation/qwen38_thinking_off/REPORT.md. Это не10-парный gate и не
полная Calibration. Остановлено после одной пары; дальнейшие запросы не разрешены
этой командой. Старые неудачные runs,env и frozen code сохранены.

## Последний кандидат: Qwen2.5-7B-Instruct, второй основной разметчик

Exact API ID`qwen2.5-7b-instruct`,judge_idqwen25,отдельный judges_qwen25.yaml.
Одна пара one-659d17033961:1/1accepted после1retry invalid_evidence,
2POST,wall2.932s,reasoning_tokens0. Qwen38 остается кандидатом в арбитры;
арбитраж не запускался. См.docs/annotation/qwen25/REPORT.md.
Это не10-парный gate/252Calibration и неsemantic validation. STOP после1пары,
дальнейшая генерация/production/audit/test/Oracle/router не выполняется.

## Последний итог: сравнительный smoke и consensus, только предварительные labels

По уточнению пользователя C=qwen/qwen3.8-27b. Общие10пары изExtendedGemma50,
seed42,2/type;Aстарые10/10,Bновые9/10,Cthinking-offновые10/10.
ПервыйCсthinkingпрерванипослеотдельногоуспешногоprobeповторенновымrun;
ничегоизстарыхlabelsнепереносилось. Consensusготов:7provisional,3mandatoryhuman,
8recommendedпоdisputed,priority1,randomprimaryaudit1;all3unanimouseligible0.
AgreementA/B22.2%(2/9),Kappa0,нетhumanaccuracy.212tests/Ruffpassed,
505защищенныххешейиStage3/3.1проверены. См.docs/annotation/consensus/REPORT.md.
Configjudges_consensus.yaml,Makeconsensus-*;ключCqwen3обозначаетQwen3.8-27B.
STOP:нетfullCalibration/Audit/Production/Test/Oracle/router/stage4.

## Последний разрешенный повтор трехмодельного smoke

`triple-fce7edcdc197` завершен: fresh10пар/модель; Gemma10accepted,
Qwen2.5 9accepted+1nullreview,Qwen3.8-27B10accepted. Все reasoningtokens0.
Предварительный consensus7/10; обязательная humanreview3/10.
Отчет и запуск: `docs/annotation/triple_smoke/REPORT.md`, `README.md` рядом.
Следующий массовый запуск не разрешен этим smoke. Сохранять независимость
ручной Calibration и не раскрывать отдельные автоматические judgments.

## Активный полный Calibration (последняя авторизация)

Запущен `calibration-eab3d2b90e1c`: Gemma252 fresh → Qwen2.5252fresh →
Qwen3.8-27B conditional blind arbiter. Пользователь явно разрешил отдельное
research exception для Qwen2.5; общий technical gate98% неизменен.
Читать `artifacts/annotation/stage32_consensus_calibration/calibration-eab3d2b90e1c/status.json`
и model progress перед любыми заявлениями о завершении. Не дублировать worker.
Команды восстановления и scope: `docs/annotation/consensus_calibration/README.md`.
После Calibration остановиться. Human independence, Audit lock и все прежние
запреты Production/Test/Oracle/router/Stage4 сохраняются.

## Завершённая Calibration и реальное сравнение (2026-12-28)

calibration-eab3d2b90e1c completed27.12 22:28MSK. Реальная humanalex_1 полностью
завершена252/25query и зафиксирована как evaluation-alex1-v1/human export.
См. docs/annotation/calibration_evaluation/REPORT.md: standalone AAccuracy44.4%,
B18.2%,consensus52.7% наselective150/252; наодинаковых150A57.3%,consensus52.7%.
QWKconsensus.787 не равна78.7%точныхоценок и не доказывает превосходство.
Binaryграница≥2улучшается наcommoncohort; текущая gradedавтоматизацияHOLD.
9кандидатов экспертного разбора готовы, исходныеhuman/LLMlabels не исправлялись.
Потенциальная предшествующаяэкспозицияitem-1927 отмечена, sensitivity сделан.
No formalcriteriafreeze/Audit/Production/Test/Oracle/router/stage4. Не перезапускать
Calibration автоматически; следующий шаг—экспертная проверка границ0/1и1/2,
после решения пользователя новая версияметода/новыйCalibrationпри необходимости.

## Последний завершённый этап: Gemma26B Calibration v2 (2026-12-28)

Полностью выполнено пользовательское задание из attachment a9784351… .
См. docs/annotation/gemma4_26b/README.md и artifacts/annotation/stage32_gemma4_26b/
run_manifest.json/completion.json. Smokesmoke-8b36a3f0521a passed10/10;
freshcalibration-78258c3deec0 248valid/252,4null,285POST,16.64min.
ScaleA Accuracy53.6%,MacroF1.475,QWK.698,binary83.5%,severe9.7%;
ScaleB77.8%/.644/.769;ScaleC83.5%. Наsame246E4B ΔAccuracy+9.35pp
CI[4.84,14.01]pp;QWKCI включает0. Нельзя объявлять26Bлучшейпоordinalquality
или переноситьconditionalC/consensusсравнения на весьпул.
225tests+4targeted passed, independentverification/replay passed,
2592priorfiles unchanged. 11reports,96figurefiles.
HOLD для автоматическогоприёмаProduction; критериинеподстраивались,
Auditclosed. Humanv1/SQLiteunchanged; no reannotation requested/needed.
Следующийметод/prompt/scale/generation/Audit требует отдельного решения пользователя.
Генерация остановлена, новыхзапусковавтоматическине делать.

## 2026-12-28 — завершён Stage 3.3 Oracle Sensitivity (exploratory)

См. docs/oracle/sensitivity/README.md и artifacts/oracle_sensitivity/.
Human 25/252: Gap nDCG@5=0.040046, 95% CI [0.007141; 0.081707].
Положительный headroom сохраняется на трёх Human шкалах. Matched Human/Gemma26B:
21 вопрос, exact optimal sets 11/21, Human-evaluated regret=0.030878.
Преимущество LLM-selected над fixed не установлено. Automatic Production HOLD.
228 тестов прошли; независимый пересчёт и точный offline replay пройдены.
Calibration labels/export/SQLite/.env/Stage3 неизменны. Audit/Production/Test
не использованы, новых inference/retrieval/router нет. Это не confirmatory
Graded Oracle. Этап 4 требует нового решения.

### 2026-12-29 — Stage 4.1 завершён (exploratory)

Завершены все 3806 запросов × 4 стратегии: 894 query rankings проверены и
переиспользованы, 2912 рассчитаны заново на прежнем CUDA FP16 runtime.
Retrieval worker wall=3294.34 s; benchmark20 mean=1.0763 s/query.
Train3061 / Validation745; исключены 511 reserved-group и 34 duplicate-linked
Train queries. Все найденные page/exact/lexical components разнесены, certified
paraphrase groups отсутствуют. 225 Train all-zero исключены из classifier fit;
regression сохраняет их реальные нулевые score vectors. Optimal sets сохранены.

В фиксированном бюджете обучены 9 моделей, оценены 32 политики.
Validation weak Source Anchor Oracle=0.901743, hybrid_rerank=0.831420.
Primary Ridge(all)=0.835694, delta=0.004274, paired source-group bootstrap95%CI
[-0.005051;0.015473], Holm p=1; recovered gap=6.08%. Преимущество не установлено.
Лучший observed cost-aware Ridge epsilon0.02=0.838001, CI delta
[-0.004300;0.019746], reranker route rate79.06%; estimated cost saving19.86%.
Это posthoc exploratory candidate, не новый primary и не online latency result.
Лучший LR ablation BGE+technical=0.756421; quality regression лучше по point scores.
Практический comparator hybrid_rerank сохранён; гипотеза ВКР не подтверждена.

239 tests passed80.90s, Ruff lint(line-length120) и default format105files passed.
Независимо проверены15224cells/76280metric checks, primary CI replay, epsilon
choices, embedding hashes, 16figure files PNG300dpi/SVG;3276previousfiles unchanged.
До first fit исправлен parent tokenizer path пятью относительными symlinks на
pinned revision; веса/registered source не менялись. Исходный .gitignore побайтно
восстановлен после обнаруженного migration-test сбоя; полный pytest повторён.
Неудачные технические попытки сохранены отдельно. После обучения повторялись
только отчёты/QA через finish --resume-after-training; fit timings сохранены.

9отчётов, models/registry, quality predictions, CSV/JSON, 8PNG+8SVG:
artifacts/stage4_1/. См. docs/routing/STAGE4_1.md и reports/STAGE4_1_SUMMARY.md.
Production graded qrels HOLD. Нет Test/Audit judgments/Production annotation/
LLM/LMStudio/fine-tuning/push. Stage4.1 завершён; остановиться, автоматически
не продолжать обучение, retrieval или следующий этап.

### 2026-12-29 — Stage 4.2 Router Failure Analysis завершён

По отдельному разрешению выполнена только offline диагностика сохранённых
Primary Ridge(all) predictions и weak Source Anchor scores Validation745.
Новых fit, retrieval, model/embedding inference, LLM/LMStudio или judgments нет;
локальный pinned tokenizer использовался только для token count. Train scores
агрегированы только для контекста targets; Test/Audit/Calibration для подбора
решений не использованы. Registered pool/Primary Ridge/гиперпараметры неизменны.

До расчётов Stage4.2 зарегистрированы пороги near-ties0/.01/.02/.03/.05/.10,
определения switch/missed, length bins и small-group N20, fractional ties.
Правила и prior-file hashes: artifacts/stage4_2/plans/. Validation уже наблюдалась
раньше; это exploratory регистрация диагностических правил, не новый blind test.

Exact actions:25beneficial,16harmful,70neutral,634no-switch. Возможности133/745;
missed108, включая104no-switch. Суммы Gap52.390336, gross gain10.973933,
harmful loss7.789681, net delta3.184251, regret49.206084. Вредные переключения
поглощают70.98% выигрыша; no-switch misses дают82.00% всего regret.
Средняя delta0.004274 и исходный CI[-.005051;.015473] не изменены.
High gap>=.10:130queries/99.60%Gap; near-ties0–.03 не меняют counts,
при.10 остаются130opportunities/105missed. Это частично дискретность weak metric,
не устойчивость к semantic-label noise. All-zero26 отдельно, nonzero denominator719.

Ridge absolute predictions сжаты; relative-advantage vsFixed R2=.03187/.03765/.04958,
recall положительного преимущества7.50%/8.14%/25.81% (отдельно3alternatives).
Train mean targets ниже Validation на~.04–.05; causal decomposition/irreducibility
не установлены. Все query types/length/technical flags/source groups сохранены;
малые и перекрывающиеся страты отмечены. Полные optimal/near-optimal sets,
fractional mass и incidence отдельно, без объективизации deterministic tie-choice.

250tests passed81.64s; Rufflint120/defaultformat109files passed. Независимая
проверка15261scalarchecks,14839previousfiles unchanged,byte-exact replay19files.
5отчётов,17CSV,metrics/per_query JSON,9PNG300dpi+9SVG; final source snapshots,
verification/completion manifests. См. docs/routing/STAGE4_2.md и
artifacts/stage4_2/reports/ROUTER_FAILURE_ANALYSIS.md.
Stage4.3 предложен, но НЕ начат: отдельный grouped Train cross-fitting/utility
objective после согласования; простая разность targets при том же линейном
Ridge без clipping алгебраически не создаёт новый method. Никаких обещаний gain.
Production graded qrels HOLD сохранён. STOP после4.2; следующий этап требует
отдельного согласования. Прежние Stage3/4.1 результаты и модели не изменены.

### 2026-12-29 — Stage 4.2B FreshStack LangChain завершён

Полный exploratory external development pilot завершён:203queries,49514raw
corpus rows/49505uniqueIDs,639nuggets,43346nativejudgments,2217binary positive pairs.
Official last-row-wins для2collidedIDs/9extra rows; original parquets/IDs/qrels
сохранены. Только LangChain,71591678downloaded parquet bytes; другие domains reserved.
Published LangChain test осознанно раскрыт как development pilot, не итоговый Test.

Получены812/812real CUDA retrieval cells с прежним pool4/pinned models, архив50
из тех же candidate/rerank50,Top10/context5 unchanged. nDCG5:BM25.198237,
Dense.159410,RRF.227914,заранее выбранныйFixedrerank.147045. Oracle.340240,
Gap.193195,95%CI[.163428;.227132],116/203positiveGap. FrozenRidge.192954,
Δ+.045909,95%CI[.008392;.085914],Holmp.038396,family4,bootstrap2000seed42.
Recovered23.76%,regret.147286;73beneficial/60harmful/69neutral/1no-switch,70missed.
Observed best fixedRRF posthoc;Ridge−RRF−.034960,conditional descriptive
CI[−.063389;−.006871]. DatasetA сохранённыеGap.070323/Δ.004274/recovered6.08%
не пересчитывались; неодинаковые labels/corpora не допускают причинного сравнения.

Ключевое ограничение переноса:BM25выбран184/203;rawQhat[−17.831;49.931],
599/812вне0–1,clipping-created maximal ties133/203. Точная линейная декомпозиция
локализует экстремальный масштаб вtechnicalблоке со frozenStandardScaler:
max|вклад|49.031 противmax.172дляTFIDF/embedding. Никаких изменений clipping,
scaler,weights,features,order,argmax/routes или fit. Положительный Δ к прежнему
Fixed не доказывает выученную адаптивность/подтверждение гипотезы ВКР. RRF/rerank
имеют одинаковыйTop50set;unknownTop5rerank57.54%,не экспертный semantic gold.

260tests passed89.01s (6oldsklearnFutureWarnings),после уточнений10targeted
FreshStack tests passed10.31s;Rufflint120/defaultformat passed. Independent
58733scalarchecks/43346nativejudgments/203queryembeddingprovenance/5official
Gitblobs;14910priorfiles unchanged. Real2queryGPUreplay:8cells/50IDs+rawscores
совпали;0newembeddingforwards,100additionalrerankerforwardpairs.
11reports,9PNG300dpi+9SVG,per-query CSV/qrels/rankings/bootstrap draws/source
snapshots/verification/completion manifests вartifacts/stage4_2b_freshstack/.
Команды и ограничения:docs/routing/STAGE4_2B_FRESHSTACK.md.

HOLD сохранён; нет oldTest/Audit/Calibration tuning,Productionannotation/LLM/
LMStudio/newmodels/routerfit/fine-tuning/newretrievers/gitpush. Stage4.3 — только
proposal:Train-onlycross-fitting/устойчивостьtechnicalfeatures/utility+safety,
не запуск. Stage4.4online latency отдельно;cached offline traces не online savings.
STOP после4.2B; дальнейший эксперимент требует отдельного согласования.

### 2026-12-29 — Stage4.3.1 завершён: frozen feature shift/extrapolation diagnostics

Выполнена отдельная CPU-only диагностика Train3061 и раскрытого FreshStack203,
без новых fit/encoder/retrieval/LLM calls. Model Ridge alpha10/lsqr,tol1e-4,
epsilonNone,feature order14233,technical41,bank/scaler/vocab/IDF и коэффициенты
Stage4.1 воспроизведены. Pipeline mismatch/NaN/Inf/imputation не обнаружены.
Train maximum23words/142chars/45BGEtokens;Fresh minima43/268/62:все203вышеTrainmax.
Основной shift:special,tokens,chars,words,dots,numbers; references/bins толькоTrain.
Mean|individual contribution|:words5.047,special4.776,chars3.789,tokens2.164.
Полные absolute203×4×14233 и relative-to-Fixed203×3×14233 arrays float64
восстанавливают raw predictions точно. Большие signed contributions компенсируются;
это арифметика модели,не causal semantic importance.

Подтверждены raw range[-17.830764;49.930728],195extremequeries/599out-of-range
values. Max ties до clipping0,после133,all1=52/all0=42. BM25routes184:132при
tied maximum,52unique. Raw-argmax route-only replay меняет35,24orderreplays —
до133routes; никакой оценки/выбора по retrieval quality и изменения старых routes.
Median nearest Train cosine.777477(Train,self-excluded)/.508244(Fresh); structural
RMS.700/42.895. Все203выше обоихTrainp95,но within-Fresh tie/BM25association
со structural RMS слаба(.060/.068); OOD flag не обосновывает полезный fallback.

Duplicate audit49514raw/49505unique:8identicalfullcopies+1text-order variant,
metadata identical;9898chars/same line multiset,перемещён stream-description block.
Содержательное противоречие не установлено. Exact text-version provenance blocker
зарегистрирован отдельно;3nativejudgments/1query,0Top50occurrences затронутогоID.
Корпус/qrels/Stage4.2B не исправлены/не пересчитаны; косвенный ranking effect не
оценивался. Разрешение версии или rescore требует отдельного решения.

270tests passed101.33s,6oldsklearnFutureWarnings;10targeted final tests passed7.73s.
Independent16320prediction/tiechecks,full decompositions,Train-only references,
blocked-fit verification,ASTno-fit,15byte-exact replay files,18043previous SHA
unchanged. Rufflint120/defaultformat122files passed.9reports+9PNG300dpi/9SVG,
CSV/NPZ/195extremeJSON,source snapshots,run/verification/completion manifests в
artifacts/stage4_3_1/. Reproduction:docs/routing/STAGE4_3_1.md.

Stage4.3.2 только проект:A Robust Ridge→D OOD abstention→B nonlinear→C headroom.
Минимально предложен A2configs+baselines,Train-only5outer×3inner groupCV/≤47fits;
расширение≤8configs отдельно freeze. Прежние+.02/positiveCI/p95≤1.2×Fixed
не ослаблены. Никаких кандидатов не реализовано/не обучено. HOLD сохранён.
STOP после4.3.1; Stage4.3.2 требует отдельной авторизации. Нет Test/Audit/Calibration
judgments,другихFreshdomains,Productionannotation/LLM/API/LMStudio/retrieval/push.

## Latest: Stage 4.3.2A completed (Train-only)

See `docs/routing/STAGE4_3_2A.md` and `artifacts/stage4_3_2a/`.
90 nested/grouped Ridge fits on3061Train/505groups; original Primary unchanged.
Robust features reduce clipping-created ties22→2, but utility gain unestablished:
A2 nDCG5.778346 vsFixed.780530 andA0.776506;A2−A0CI[-.001024,.004777].
D1 fallback has no observed net benefit over its own base. Negative utility
result documented; no extra scientific attempts or external evaluation.
282fulltests+14targeted pass, independent281612scalarreplays,18399priorhashes
unchanged. HOLD,duplicate-IDprovenanceblockeropen,latencycriterionunmeasured.
Stage4.3.2A complete; no next-stage execution authorized by this completion.

## Latest: Stage 4.3.2B completed (Train-only)

See `docs/routing/STAGE4_3_2B.md` and `artifacts/stage4_3_2b/`.
Same3061queries/505groups/folds, oldcontrolsOOF reused without refits. B1 nonlinear
advantage and C1probabilistic benefit-risk use1065features(omittingTFIDF).
252heads fit with frozen compact search, no expansion or external evaluation.
B1nDCG5.781960,ΔFixed+.001430CI[-.000840,.003521],60switches/515missed.
C1.780403,ΔFixed−.000126,6switches/536missed. No practical+.02gain. Unadjusted
B1vsA0CIpositive butHolmp.114589; nofamilywise superiority. Brierimprovement
alone doesn't establish utility. Negative limited-search result documented.
295fulltests+13targeted pass,independent252headreplay/22byteexactreports/18847old
hashes unchanged. HOLD,duplicate-IDprovenanceblockeropen,onlinep95unmeasured.
Stage4.3.2B complete; no further query-only search/probe/newstage authorized.

## Latest: Stage4.3.3 completed — archived post-probe feasibility

See docs/routing/STAGE4_3_3.md, artifacts/stage4_3_3/. Train3061samefolds;
38actualTop10probe features, no newretrieval/reranker/encoder/LLM. P0reused;
P1/P2matchedB1budget252newheads. P2.784281vsFixed.780530 (delta+.003752,
CI[.001577,.006335],Holmp.0040),butvsP0+.002322CI[-.000210,.005153],Holmp.2553.
No practical+.02 or establishedextrautilityoverquery-only;HOLD remains.
RRF/rerankOracleGap.048253,meaningfulnumericpotential,butrestrictedR2gainonly
.002755. Theoreticalrerankskips notonline latency;Denseprobechargedforallroutes.
305fulltests+8targeted,Ruffpass;independent116318features/252models/20byteexact
replays,19585priorSHAunchanged.10reports/costDAG/futureE2Eprotocolonly.
Duplicate-IDprovenanceblockeropen,onlinep95unmeasured;noindependentcohortsopened.
STOPafter4.3.3;nextcost-aware/E2E/expertstudyrequiresseparateapproval.

## Latest: Stage 4.4A completed — measured fixed latency and call-budget Oracle

See `docs/routing/STAGE4_4A.md`, `artifacts/stage4_4a/` and its completion/verification.
Train300×4×3=3600 real CUDA observations,0failed executions; no query-result cache.
Initial compatibility stop after1234; explicitly approved continuation2366, no
repeats.160warm-ups in2sessions plus80component diagnostics. Nine deviations in2
queries retained; all300 latency, strict298subset for joint quality–latency/replay.
Meanms BM2519.500,Dense26.668,RRF47.537,Rerank972.657; p95ms22.230/24.472/
239.689/1205.135. Reranker dominates optionalcost; no measured adaptive system.
Train3061BinaryOracle.828782/Fixed.780530; zero mean-loss hindsight388calls
(saving87.32%) versus randomexpected.703587 atsamecalls. Potential only, H2 not
confirmed, no margin chosen. H1 unchanged; no newrouterfit or external evaluation.
316tests/Ruffpassed,34byteexactreplays,20279previousfiles unchanged.
13reports,9PNG+9SVG; full commands and amended-protocol provenance documented.
STOPafter4.4A. Adaptive reranking4.4B onlyproposal; HOLD/provenanceblocker remain.

## Latest: Stage4.4B negative gate; conditional4.4C not started; thesis materials completed

Read docs/routing/STAGE4_4B.md and docs/thesis/RESULTS_SHORT.md. Registered before
fit: Train3061/505components, same5×3nested folds, Aquery1065/Bprobe38/Ccombined1103,
396fits/72scalers, formal inner-only Cselection and fixed gate. Actual budget
completed65.08sCPU; no new retrieval/encoder/reranker/LLM. C=.775218 vsFixed.780530,
Δ−.005312CI[−.009290,−.001454],calls2459,saving19.67%CI[16.63%,22.67%].
GateFAIL (<30%saving;3outerfoldsAlwaysRUN); no budget/threshold rescue. FullTrain
final-inner alsoAlwaysRUN. Saved candidates not eligible deployment freeze.
Stage4.4C BLOCKED; new adaptive latency/resources/throughput NOT_MEASURED.
Stage4.5 protocol preparation complete, independent execution not authorized and
no eligible adaptive candidate. H1 unchanged,H2 not independently confirmed.
330tests/14targeted/Ruffpassed;396checkpoint inference+9183OOFactions verified,
34byteexactreplays,20402priorfilesunchanged.13docs/thesis documents and16PNG+16SVG.
Full reproduction and manifests under artifacts/stage4_4b; no reserved data opened.
STOP: accept bounded negative result or separately authorize a scientifically
justified new experiment; no automatic search expansion/Test/LLM/push. HOLD remains.

### Stage4.6A/B — в процессе по отдельному заданию

Depth0/5/10/20/50: full50 replay DatasetA3806 и archival reconstruction Fresh203
после real compatibility sample, затем4500fixed-depth benchmark и batchcontrol.
Согласованная поправка допускает historicalID differences только при совпадении
восьми endpoint-метрик, без смены cohort/повторов/исправления старых outputs.
Single continuation и CPU finisher работают; см.docs/routing/STAGE4_6.md и
artifacts/stage4_6/status.json/logs/continuation.log. Не запускать второй worker.
Это не завершённый Oracle study. No router fit, no4.6C, noTest/Audit/Calibration/
Production/LLM/newlabels/newmodels/push. HOLD и FreshStack blocker сохранены.

### Stage4.6A/B — COMPLETED (30.12.2026), supersedes running entry

Fixed20 selected onlyTrain:99.4405% observed retention,60%pairsaving,
58.6908%actualmeanlatencysaving on ownmatched300. DepthOracle.838100;
99%qualitycostOracle2600pairs/98.3012% saving; extra38.3012ppvsFixed20.
GateGOforseparateresearch, notNI/H2/learnability or trainingauthorization.
Val20retention99.0562%;FreshStackRRFalreadybeatsFixed50, no causaltransferclaim.
4500main+100warmup+240control succeeded;batch1retained;all300compatible.
348tests/Ruffpassed,21916priorfilesunchanged,15PNG+15SVG,14requestedreports.
See docs/routing/STAGE4_6.md,docs/depth/ORACLE_DEPTH_RESULTS_SHORT.md and
artifacts/stage4_6/completion.json. Bothworkersfinished; noresume/repeat.
STOPafter4.6A/B, no4.6C/newcontroller/Test/Audit/Calibration/Production/LLM/push.
