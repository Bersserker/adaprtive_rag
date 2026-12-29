# Завершённый анализ Calibration alex_1

Основной результат: [REPORT.md](REPORT.md). Audit не открыт, новые LLM запросы
не выполнялись. Human–LLM agreement не является human–human reliability.

Сохранённые данные:

- Frozen human v1: `artifacts/annotation/stage32_calibration_evaluation/evaluation-alex1-v1/human/calibration-alex_1.jsonl`.
- Метрики/CI/confusion/supports: `evaluation.json` в том же каталоге.
- Дельты consensus на совпадающем cohort: `evaluation.json`, раздел arbiter_effect.
- Sensitivity и unflagged88: `supplement.json`.
- Все кандидаты расхождений с текстами и evidence: `error_review.csv`.
- Девять диагностических примеров: `diagnostic_review_sample.json`.
- Очередь для эксперта с пустыми adjudication-полями: `expert_review_queue.csv`.
- Input/source/code hashes: `manifest.json`; контроль исходников: `verification.json`.

Для точного повторения метрик по **зафиксированному** human export, независимо
от дальнейших исправлений human SQLite:

```bash
PYTHONPATH=src .venv-annotation/bin/python \
  artifacts/annotation/stage32_calibration_evaluation/evaluation-alex1-v1/replay.py \
  --output /tmp/calibration-alex1-v1-replay-new
```

Выходной каталог должен быть новым. Replay проверяет хеши export и analysis code,
создаёт временную SQLite вне исходного human Store и сравнивает все метрики с v1.
Сохранённые human/model/artifacts не перезаписываются. Supplement воспроизводим
по `supplement_runner.py` из каталога v1; его hardcoded v1 output нельзя запускать
повторно поверх замороженных результатов без отдельного рабочего каталога.

Дальше — экспертный разбор очереди. Новое решение и его обоснование хранить
отдельно как adjudicated, не заменять frozen independent human v1. Пустые поля
не являются новыми judgments. Просмотр модельных оценок после фиксации v1 допустим
для разбора, но последующая исправленная версия уже не является исходной
независимой разметкой. Автоматическое изменение qrels не выполнялось.

Следующий generative run, изменение prompt/model/rubric, method freeze, Audit,
Production и Graded Oracle требуют отдельного решения пользователя.
