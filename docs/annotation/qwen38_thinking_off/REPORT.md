# Qwen3.8-27B: smoke на одной паре после отключения thinking

27 декабря2026, MSK. Пользователь сообщил об отключении thinking в LM Studio
и явно разрешил только одну calibration-пару. Run:`one-72942da85a1c`.
Exact response model ID:`qwen/qwen3.8-27b`.

Результат: **1/1 принята**, первая попытка, **1POST,0retry**.
JSON validity1/1,Schema validity1/1,exact evidence validity1/1.
Использованы прежние annotation_v2/guidelines/JSON Schema/exact evidence validator
и retry feedback. UTF-8 проверен прежним строгим валидатором.

Ответ пришел в `message.content` (длина361символ).
`reasoning_content` пустой; сервер сообщил reasoning_tokens=0.
`finish_reason=stop`. Таким образом, наблюдаемая выдача этой
пары согласуется с отключенным thinking и устранила прежний симптом пустого content.
Время всего запуска:10.421s.
Usage:857input/81output tokens.

Пара выбрана до запроса как первая в membership прежнего Qwen38 smoke,
без использования ее старой или чужой оценки. Предыдущие judgments не копировались.
До GET/POST сохранены plan/input/config/prompt/schema/guidelines/code hashes,
git revision,копия отдельного runner и отметка operator-reported thinking=off.
Не выполнялся перенос текста из reasoning_content или изменение prompt/Schema.
Оценка relevance,цитата,rationale и распределение классов для n=1 не раскрываются:
иначе такой агрегат раскрыл бы индивидуальную оценку независимому человеку.
Закрытый record и технические trace сохранены в `artifacts/annotation/stage32_qwen38_off_one/runs/one-72942da85a1c`.

Это успешная проверка одной пары, **не10-парный gate и не полная Calibration**.
Она не доказывает semantic accuracy или стабильность на252парах. Никаких
межмодельных Kappa/Accuracy/F1/Oracle или прогнозов производительности по n=1
не рассчитывалось. Результат не зарегистрирован как пройденный10-парный smoke
в multi-judge registry; прежние отрицательные запуски не перезаписаны.

Проверены хеши28защищенных файлов,включая.env,
прошлый Qwen38 run/reports/configs. Stage3/3.1 оригиналы также проверены.
Runtime проекта не менялся; отдельный runner проверен py_compile и реальным
API/валидатором. Повторный полный unit suite не запускался.
Новых human/Calibration judgments не создано. Audit/Production/Test,
Graded Oracle,router/stage4 не использовались. **STOP после одной пары**.
