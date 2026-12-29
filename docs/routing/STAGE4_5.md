# Stage 4.5 — подготовка независимой оценки

Разрешённая подготовка завершена. Исполнение independent Test не разрешено.
Документ: `docs/thesis/FINAL_EVALUATION_PROTOCOL.md`. Readiness:
`artifacts/stage4_5/candidate_readiness.json` содержит фактические model/scaler/
schema hashes и threshold, но статус **REJECTED_BY_DEVELOPMENT_GATE**.

Full-Train C — Ridgeα10/Always RUN. Он не допущен как новый эффективный метод.
Ни opening Test/Audit/Calibration, ни дополнительная разметка, ни новый model
search не следуют из подготовки. Independent margin, sample size, evidence,
alpha allocation, co-primary efficiency и p95 safety ещё требуют обоснования
и отдельного согласования до раскрытия labels.

Сначала нужно принять ограниченный отрицательный результат либо отдельно
разрешить научно обоснованный новый этап. Нельзя запрашивать запуск Test как
рутинную формальность для кандидата, уже не прошедшего development gate.
