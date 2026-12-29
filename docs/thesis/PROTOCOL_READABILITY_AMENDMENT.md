# Редакционное пояснение к RAAR-v1

29 декабря 2026 года, после получения Stage4.4B. Изменений метода, признаков,
fit budget, критериев, thresholds или cohorts нет. Исходные PROTOCOL_SHORT.md
и PROTOCOL_FULL.md, зарегистрированные до обучения, не переписываются.
Их SHA256 остаются в stage4_4b/plans/registration.json.

Для удобства чтения заключительных разделов полного протокола:

- Сравнивались ровно семь конфигураций на каждой из трёх representations;
  378 inner,15 outer и3 final model fits, итого396. Новых scaler fits72.
- Inner selection минимизирует call fraction при Δ≥−.01, saving≥30% и
  worst inner-fold Δ≥−.03. Если eligible нет, используется Always RUN.
- Primary — C с этой формальной процедурой. Observed outer winner не заменяет её.
- Gate online benchmark требует общий Δ≥−.01, saving≥30%, минимум4из5 outer
  folds с Δ≥−.02 и каждый fold с saving≥15%. После FAIL нового поиска нет.
- Holm family5: A/B/C против Fixed, C против A/B. Paired component bootstrap
  2000, seed42; интервалы условны по saved OOF, без refit внутри bootstrap.
- Stage4.4C допускается только при gate PASS и технической проверке frozen path.
  Calls/pairs — proxy; measured latency требует нового runtime и matched controls.
- Stage4.5 разрешает только проект независимой проверки. Ни ε, ни независимый
  cohort, alpha allocation и sample size не утверждены текущими development данными.

Фактические результаты и их ограничения изложены нормальным связным текстом
в RESULTS_SHORT.md и RESULTS_FULL.md. Этот документ — редакционное пояснение,
не ретроспективная смена preregistration и не новая экспериментальная авторизация.
