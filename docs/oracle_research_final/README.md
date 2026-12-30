# Итоговый научный комплект Oracle-исследований

30 декабря 2026 года. **SUCCESS / GO** относится только к завершённому exploratory depth-feasibility Oracle. Измерена эффективность фиксированного уменьшения глубины; дополнительный резерв адаптации установлен ретроспективно. Контроллер глубины не обучен, H2 требует независимой проверки. **Production HOLD; следующие стадии не запускались.**

## Документы

- [Полный итоговый отчёт — ORACLE_RESEARCH_FINAL_REPORT.md](ORACLE_RESEARCH_FINAL_REPORT.md): 17 глав, история H1, методология и формулы, все cohorts, статистика, ресурсы, gate и threats to validity.
- [Краткий отчёт руководителю — ORACLE_RESEARCH_EXECUTIVE_SUMMARY.md](ORACLE_RESEARCH_EXECUTIVE_SUMMARY.md).
- [Строгое обоснование SUCCESS/GO — ORACLE_SUCCESS_JUSTIFICATION.md](ORACLE_SUCCESS_JUSTIFICATION.md).
- [H1 и проект H2 — REVISED_RESEARCH_HYPOTHESIS.md](REVISED_RESEARCH_HYPOTHESIS.md).
- [Проект авторского метода — ADAPTIVE_DEPTH_METHOD_PROPOSAL.md](ADAPTIVE_DEPTH_METHOD_PROPOSAL.md).
- [Оставшийся план — UPDATED_RESEARCH_PLAN.md](UPDATED_RESEARCH_PLAN.md).
- [Подготовленная глава ВКР — THESIS_ORACLE_CHAPTER.md](THESIS_ORACLE_CHAPTER.md): самостоятельный научный текст с формулами, таблицами, рисунками и ограничениями; текущая рукопись не изменена.
- [Прослеживаемость claims — SCIENTIFIC_CLAIMS_TRACEABILITY.csv](SCIENTIFIC_CLAIMS_TRACEABILITY.csv).
- [Индекс рисунков и таблиц — FIGURES_INDEX.md](FIGURES_INDEX.md).
- [Аудит источников — SOURCE_AUDIT.md](SOURCE_AUDIT.md).
- [Проверка и SHA новых файлов — REPORT_VERIFICATION.json](REPORT_VERIFICATION.json).

## Данные, рисунки и повторная проверка

В [figures/](figures/) находятся 16 PNG300dpi и 16 SVG; таблицы/точки графиков — в [data/](data/). Три концептуальные схемы обозначены как conceptual, а не numerical experiment. Таблица [matched_train300.csv](data/matched_train300.csv) соединяет только те же 300 query IDs с quality и реальными timings. Она не смешивает quality Train3061 и timings Train300.

[build_evidence.py](build_evidence.py) читает сохранённые outcomes и создаёт только артефакты этой новой папки; не импортирует retriever/training execution modules. Он не запускает GPU, не обращается к API, не открывает reserved judgments и не оптимизирует новый Probe-Aware Oracle. CI сверяются с сохранёнными bootstrap arrays, quality/cost — с сохранёнными allocations, timings — с raw rows. Исторический Stage4.6 completion seal проверяется отдельно.

[verify_report.py](verify_report.py) проверяет исходный preflight snapshot, источники, ссылки, image dimensions/DPI и численные результаты, затем обновляет только локальный REPORT_VERIFICATION.json. Verification JSON не содержит собственного SHA: самоссылочный хеш невозможен; все остальные новые файлы перечислены с SHA256.

```bash
MPLCONFIGDIR=/tmp/oracle-final-mpl .venv-router/bin/python docs/oracle_research_final/build_evidence.py
.venv-router/bin/python docs/oracle_research_final/verify_report.py
```

Первая команда перерисовывает только новый комплект по неизменным сохранённым development данным; для обычного контроля достаточно второй. Она не вызывает старые scientific entrypoints. Исходные tests348 и verification Stage4.6 — исторические факты; новая проверка отчёта имеет собственные счётчики.

В preflight было локальное изменение `docs/thesis/RESULTS_FULL.md`; оно сохранено. Исходные protocols, labels, weights, locks и результаты не редактировались. Запрошенные четыре adaptive-rag навыка отсутствовали; применён предусмотренный репозиторием fallback. Критерии новой H2 и план C/D/E имеют статус **PROPOSED / REQUIRES APPROVAL**.
