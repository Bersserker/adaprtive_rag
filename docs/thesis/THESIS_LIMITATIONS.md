# Ограничения исследования

Разметка Source Anchor неполна: unjudged не является экспертным negative,
а ties/all-zero не означают семантическую равноценность. Среднее качество
допускает компенсацию вреда одних запросов пользой других. Anchor recall
неполна семантически, retrieval quality не равна answer quality.

Разработка на Train3061 и предшествующие exploratory этапы создают зависимость
всего исследовательского процесса. Nested CV ограничивает новый tuning, но
не превращает проект в независимый Test. Source components консервативны,
однако не гарантируют изоляцию всех парафраз и версий документации.

Модельное пространство конечно. Отрицательный gate не доказывает невозможности
адаптации вообще. A/B/C имеют равные budgets, но selector меняет семейства и
пороги; это не causal оценка отдельного feature. Bootstrap условен по OOF,
без refit; development margins не обоснованы как confirmatory tolerances.

Runtime4.4C не проводился. Calls/pairs — proxy, не energy, VRAM или измеренная
latency. Старый4.4A относится к одной GPU и300 Train queries; thermals/OS/GC
не контролировались полностью, tail оценки ограничены размером cohort.
LangChain уже раскрыт как development и имеет provenance blocker; его нельзя
переименовать в независимую проверку. Test/Audit/Calibration остаются закрыты.

Final full-Train Always RUN не является новым эффективностным кандидатом.
Для независимой проверки необходимы допущенная policy, качество labels,
обоснованный margin, power и отдельное разрешение пользователя.
