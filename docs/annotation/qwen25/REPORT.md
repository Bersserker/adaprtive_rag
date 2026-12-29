# Qwen2.5-7B-Instruct: кандидат на второго основного разметчика

27 декабря2026, MSK. Пользователь выбрал `qwen2.5-7b-instruct`; точный ID
подтвержден локальным `/v1/models` и обоими response.model. Отдельный judge_id
`qwen25`,конфиг `configs/annotation32/judges_qwen25.yaml` (Gemma+Qwen25).
Модель уже установлена,ничего не скачивалось. Quantization/model revision unknown:
предложенный ранее Q6_K не считается подтвержденным фактом.

Выполнена одна диагностическая calibration-пара,run `one-659d17033961`.
Пара выбрана до запроса как первая в membership прежнего Qwen38 smoke;
чужие judgments/результаты человека не передавались и не копировались.
Параметры прежние:annotation_v2,Schema/exact validator/guidelines/retry feedback,
temperature0,max_tokens512,concurrency1,timeout120,max_retries3.

**Результат:1/1accepted,2POST,1retry,wall2.932s.**
JSON/Schema valid2/2;exact evidence valid1/2. Первая попытка отклонена
`invalid_evidence`,вторая прошла неизменный exact-evidence validator после
обычного зафиксированного retry feedback. Искусственных grades не подставляли.
Обе попытки:непустой content,пустой reasoning_content,reasoning_tokens0,finishstop.
Usage:1722input/170output tokens,с учетом retry.
UTF-8 прошел прежнюю строгую проверку. Текст оценки/evidence/rationale и n=1
распределение классов не раскрываются до независимого human judgment.

Разделение ролей пока предварительное:Gemma и Qwen25 — основные независимые
разметчики,Qwen38 с thinking off — кандидат в арбитры. `ROLE_ASSIGNMENT.json`
фиксирует текущую готовность; запуск арбитража не выполнялся. Арбитр сначала
получает только blinded исходное задание,без оценок других моделей/человека;
сопоставление выполняется после сохранения его собственного judgment.
Тяжелая модель не объявляется эталоном автоматически; ошибки моделей одной
семьи могут коррелировать. Случайная независимая human-проверка остается нужна.

Ни у Qwen25,ни у Qwen38 после изменения режима нет завершенной252-парной
Calibration. Один успешный item не подтверждает стабильность или semantic
accuracy. Этот диагностический run не заменяет10-парный gate и не записывается
в registry как его прохождение. Межмодельное согласие,Accuracy/Kappa/F1,
Graded Oracle и production-прогноз по одному item не рассчитывались.

Проверено37хешей защищенных файлов и Stage3/3.1 originals.
`.env`,старые configs/reports/results и runtime-код сохранены. Отдельный runner
проверен py_compile и реальным API/валидатором; повторный full unit suite
не запускался. Артефакты и provenance сохранены в `artifacts/annotation/stage32_qwen25_one/runs/one-659d17033961`.
**STOP после одной пары**:нет массовойCalibration,арбитража,Audit/Production/Test,
Graded Oracle,router/stage4. Следующая техническая проверка перед полноценной
Calibration — отдельный10-парный smoke этого кандидата.

Для диагностики без генерации:

```bash
make judge-check JUDGE=qwen25 JUDGES_CONFIG=configs/annotation32/judges_qwen25.yaml
```

[Проверки](VERIFICATION.json) · [Роли](ROLE_ASSIGNMENT.json)
