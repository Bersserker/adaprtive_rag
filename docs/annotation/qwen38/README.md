# Qwen 3.8 27B — отдельный кандидат этапа 3.2

Пользователь предложил использовать уже установленную Qwen 3.8 27B после
технически неудачного smoke Qwen3.5-9B. Точный ID из локального `/v1/models`:
`qwen/qwen3.8-27b`. Операторское название не подставляется вместо API ID.
Фактические quantization/model revision/VRAM usage неизвестны; не переносить
на эту модель ожидаемую Q6_K от прежней Qwen3.5-9B.

Отдельный конфиг `configs/annotation32/judges_qwen38.yaml` включает Gemma и qwen38.
Исходный `judges.yaml` сохранен; прежний неудачный Qwen3.5 smoke не переименован
и не заменен. Настройки подключения/секреты остаются в прежнем `.env`.
Дополнительных установок/скачиваний/вызовов внешних LLM нет.

Из корня проекта, используя существующую `.venv-annotation`:

```bash
make judge-check JUDGE=qwen38 JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml
make judge-smoke JUDGE=qwen38 JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml
```

Smoke — отдельный зарегистрированный run на 10 calibration-парах, seed42,
две пары каждого типа; query_type в model payload не передается. Annotation_v2,
guidelines, JSON Schema, exact evidence validator и retry feedback неизменны.
Параметры: temperature0,max_tokens512,concurrency1,timeout120,max_retries3.
При техническом отказе всей проверки полную Calibration не запускать.
Для smoke gate требуются10/10 accepted,Schema100%,network/HTTP errors0.

Только после успешного технического gate в рамках согласованного calibration
workflow применяется команда полного свежего запуска:

```bash
make judge-calibration JUDGE=qwen38 JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml
```

Результаты smoke не переносятся в252 Calibration judgments. Не запускать повторный
smoke/новый полный run после завершения текущего разрешенного эксперимента.
Прогресс смотреть в `progress.json`, а не запускать еще один процесс.
Для восстановления именно незавершенного run:

```bash
make judge-smoke JUDGE=qwen38 JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml JUDGE_RESUME=artifacts/annotation/stage32_multijudge/judges/qwen38/smoke/run-<id>
```

Completed records, включая исчерпавшие retries, пропускаются; accepted Store
восстанавливается из records. Ответ несохраненного на момент аварии HTTP запроса
может потребовать повторного запроса. Отдельные модели хранятся отдельно.

После двух полных Calibration:

```bash
make judge-agreement JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml
make judge-disagreements JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml
make judge-review-sample JUDGES_CONFIG=configs/annotation32/judges_qwen38.yaml
```

Указывать именно этот config: default остается прежним исследованием Gemma/Qwen3.5.
При отсутствии полного Qwen38 run — awaiting_judges, отсутствующие метрики null,
CSV pool только header. Не считать smoke полноценной Calibration.
Методики сравнения, query-cluster bootstrap, blinding и стратифицированной
human-проверки описаны в ../multijudge/README.md. Оценки отдельных пар/цитаты/
rationale человеку до независимого judgment не раскрываются.
Audit264/Production/Test,Graded Oracle,router/stage4 закрыты.
