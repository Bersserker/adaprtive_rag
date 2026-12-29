# Qwen 3.8 27B — реальный технический smoke

Проверен уже установленный `qwen/qwen3.8-27b`, точный ID подтвержден `/v1/models`.
Дата:27 декабря2026, MSK. Отдельный judge_id=qwen38; quantization/model revision
unknown. Новых моделей/зависимостей не установлено. `.env` не переписывался.
Старый конфиг и результаты Gemma/Qwen3.5 сохранены, новая конфигурация:
`configs/annotation32/judges_qwen38.yaml`.

Run `run-7ed93d06d278`. Начало `2026-12-27T19:00:20.491101+03:00`, конец `2026-12-27T19:10:35.287212+03:00`.
До POST сохранены plan/membership/config/prompt/schema/guidelines/code hashes;
дополнительный METHOD_MANIFEST содержит git revision. Prompt annotation_v2,
guidelines,JSON Schema,exact-evidence validator,retry feedback неизменны.
Параметры:temperature0,max_tokens512,concurrency1,timeout120,max_retries3.
Seed42,10calibration-пар,две на каждый тип. Запрещенные поля/человеческие оценки
и результаты других моделей в payload отсутствуют.

| Показатель | Результат |
| --- | ---: |
| Обработано / план | 10 /10 |
| Принято | 0 |
| Requires human review, relevance=None | 10 |
| POST attempts / retries | 40 / 30 |
| JSON validity | 0/40 |
| Schema validity | 0/40 |
| First attempt success | 0/10 |
| Final acceptance | 0/10 |
| Network / HTTP errors | 0 / 0 |
| Wall time | 614.796s |
| Mean / median / p95 pair latency | 61.453 / 54.454 / 88.878s |
| Input / output tokens, все attempts | 40416 / 4218 |
| Пустой извлеченный content, attempts | 40 |

Диагностика attempts:`{"invalid_json": 40}`.
Нет принятых grades: relevance distribution и disputed rate среди accepted
не определены. Exact evidence среди schema-valid ответов не определено, если
знаменатель0; не трактовать это как доказанное несоответствие цитат. Технический
gate не пройден. Полная Qwen38 Calibration не запускалась; null-case smoke
не переносится в calibration/human judgments. Smoke не является252-парной
Calibration. Незавершенную Qwen38 нельзя считать252отказами.

Извлеченный content остается пустым, как в прежнем Qwen3.5 smoke. Показанный
пользователем сырой лог для Qwen3.5 содержал JSON в reasoning_content, но для
Qwen38 сырой response envelope не сохранен замороженным клиентом: нельзя
утверждать тот же механизм, finish_reason или место JSON без дополнительного
разрешенного диагностического запроса. Семантическое качество Qwen38 неизвестно.
Новые POST после этих10пар не выполнялись; runtime/prompt не подстраивались.

Gemma Calibration остается249/252 в прежнем run. Межмодельные Kappa,Agreement,
Spearman,MAE,Confusion Matrix,coverage и bootstrapCI пока отсутствуют — нет
полной Qwen38 Calibration. Human accuracy/F1 не рассчитывались. Пул категорий
согласия/расхождений не заполняется фиктивными результатами. Random human50
может быть подготовлен независимо, но слои agreement/targeted ожидают обеих
калибровок. Исходный Audit264 остается закрытым.

Линейная экстраполяция неуспешной обработки на2027пар:
2076.99min. Это прогноз затрат
неуспешного режима, а не времени получения пригодных qrels и не online latency.
Прогноз пригодной Qwen38-разметки отсутствует. Production не запускался.

Повторно прошли13тестов контура судей за9.92s. Runtime-код не менялся; предыдущий
полный suite196tests не запускался повторно. Проверены хеши290защищенных файлов,
включая.env,предыдущие reports/config/results; исходные Stage3/3.1 также проверены.
Новые конфиги успешно разобраны/валидированы и frozen common signature совпала.
См.[VERIFICATION.json](VERIFICATION.json),[TECHNICAL_RESULTS.json](TECHNICAL_RESULTS.json)
и[команды](README.md).

STOP после неуспешного технического smoke. Нет Audit/Production/Test,
Graded Oracle,router/stage4. Смена модели пока не устранила техническую проблему
режима structured output; требуется отдельное решение о диагностике сервера.
