# Этап 3.3: Oracle Sensitivity Analysis

Итоговый exploratory offline анализ на Calibration25/252:
[основной отчёт](../../../artifacts/oracle_sensitivity/ORACLE_SENSITIVITY_REPORT.md),
[протокол](../../../artifacts/oracle_sensitivity/ORACLE_SENSITIVITY_PROTOCOL.md),
[покрытие](../../../artifacts/oracle_sensitivity/QRELS_COVERAGE_REPORT.md),
[шкалы](../../../artifacts/oracle_sensitivity/SCALE_COMPARISON.md),
[стабильность](../../../artifacts/oracle_sensitivity/STRATEGY_STABILITY.md),
[Human-evaluated regret](../../../artifacts/oracle_sensitivity/HUMAN_EVALUATED_REGRET.md),
[рекомендации](../../../artifacts/oracle_sensitivity/RECOMMENDATIONS.md).

Human Four-level: Oracle0.894400, hybrid_rerank0.854354, Gap0.040046,
paired query bootstrap95%CI[0.007141;0.081707]. Это pool-conditional headroom,
не демонстрация качества query-only router. Human/Gemma26B21: Gap близок, но
exact optimal-set agreement11/21, Human-evaluated regret0.030878. Δselected−fixed
0.016796, CI[−0.037733;0.077128]; преимущество выбора по LLM не установлено.

Исходные judgments, SQLite, exports, .env, uv.lock и Stage3 неизменны.
Audit/Production/Test не использованы. Нет LLM/API/retrieval, новых моделей
или обучения. HOLD автоматического принятия Production qrels сохранён.

Повторить анализ (только offline) в новом каталоге:

    PYTHONPATH=src .venv-annotation/bin/python \
      artifacts/oracle_sensitivity/replay.py \
      --output-root /tmp/oracle-sensitivity-replay-new

Новый путь не должен существовать. Replay не копирует и не изменяет judgments.
Три JSON и два CSV сравниваются с original по содержимому. Код:
src/adaptive_rag/evaluation/sensitivity{,_report,_verify}.py.
Все membership/exclusions, complete-case/zero-IDCG диагностика, 2000 bootstrap
replicates, rankings и qrels hashes сохранены в artifacts/oracle_sensitivity.
Фигуры: девять PNG300dpi и девять SVG, русские подписи.
Результаты технических проверок: TEST_RESULTS.txt, verification.json,
independent_verification.json, completion.json в том же каталоге.

Этап4 требует отдельного решения пользователя и самостоятельного протокола;
положительный Oracle Gap автоматически не разрешает обучение или Test.
