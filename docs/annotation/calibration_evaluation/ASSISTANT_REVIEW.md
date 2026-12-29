# Содержательная проверка девяти Calibration-примеров

По текстам этих9 примеров я предпочитаю человеческую оценку в8 случаях; один из них пограничный. В item-0072 ближе оценки Gemma/Qwen3.8=1, а не human2. Это моя неслепая диагностическая оценка по guidelines3.1-v1, не независимая экспертная валидация и не новое adjudicated ground truth.

| Item | Human | Gemma | Qwen2.5 | Qwen3.8 | Мой предпочтительный балл | Уверенность |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| item-1558 | 1 | 2 | 0 | 1 | 1 | high |
| item-0317 | 1 | 1 | 0 | 0 | 1 | high |
| item-0049 | 1 | 2 | 0 | 1 | 1 | high |
| item-1320 | 3 | 2 | 0 | 3 | 3 | high |
| item-0572 | 3 | 2 | 0 | 3 | 3 | high |
| item-1054 | 1 | 2 | 0 | 0 | 1 | high |
| item-1044 | 1 | 2 | 0 | 0 | 1 | medium |
| item-0072 | 2 | 1 | 0 | 1 | 1 | high |
| item-1406 | 1 | 1 | 0 | 0 | 1 | high |

Эти9 выбраны из расхождений, особенно из случаев human1/model0. Поэтому совпадения8/9human,3/9Gemma,0/9Qwen2.5,5/9Qwen3.8 — только описание этой очереди. Нельзя выдавать их за accuracy на252, рейтинг моделей или подтверждение качества человека. Во всей252-парной выборке семантическая правильность не была независимо установлена.

## item-1558

**Вопрос:** How does the Kubernetes apiserver pass the original username and group to the extension apiserver?

**Предпочтительно:** 1. Описаны аутентификация и proxy flow, но не способ передачи исходных username/group. Это тематическая связь без существенной части запрошенного механизма:1. Human и C ближе; A2 завышена, B0 занижена.

**Evidence из target:** «Kubernetes apiserver: proxy the request to the extension apiserver»

## item-0317

**Вопрос:** Which debug endpoint lists all priority levels and their current state for API Priority and Fairness?

**Предпочтительно:** 1. Фрагмент посвящён priority levels того же механизма, но не называет debug endpoint. По критерию same topic/component без ответа это1. Утверждение B об отсутствии priority levels не соответствует полному target. Human и A ближе; B/C0 занижены.

**Evidence из target:** «The workload-high priority level is for other requests from built-in controllers.»

## item-0049

**Вопрос:** Can you keep using Docker to build container images after dockershim removal?

**Предпочтительно:** 1. Есть тема удаления dockershim/Docker runtime и FAQ, но нет ответа о сборке образов Docker. Нельзя подменять build вопрос вопросом runtime:2 не обоснована. Human/C1 ближе; B0 игнорирует тематическую связь.

**Evidence из target:** «Dockershim was removed from Kubernetes with the release of v1.24.»

## item-1320

**Вопрос:** What additional mechanism does the CRD storage migration example require when serving both v1 and v2?

**Предпочтительно:** 3. Прямо назван conversion webhook и объяснена конверсия между v1/v2. Вопрос просит назвать дополнительный механизм; для3 не нужна полная инструкция установки webhook. Human/C3 ближе. A выбрала Storage Version Migration вместо запрошенного дополнительного механизма; B0 отрицает прямо имеющийся ответ.

**Evidence из target:** «it can be added for serving only with a conversion webhook»

## item-0572

**Вопрос:** How can one container inspect another container's filesystem when process namespace sharing is enabled?

**Предпочтительно:** 3. Назван конкретный способ доступа к файловой системе другого контейнера. Условие process namespace sharing уже задано вопросом; нет требования полного shell walkthrough. Human/C3 ближе; A2 не объясняет конкретного отсутствующего существенного шага, B0 не соответствует target.

**Evidence из target:** «Container filesystems are visible to other containers in the pod through the /proc/$pid/root link.»

## item-1054

**Вопрос:** Which debug endpoint lists all priority levels and their current state for API Priority and Fairness?

**Предпочтительно:** 1. Дан связанный debug endpoint для отдельных requests, а не ответ о списке всех priority levels и их state. Это1: тематическая связь, но другая запрошенная информация. A2 завышает полезность для этого конкретного вопроса; B/C0 не учитывают связь с APF debug endpoints. Human ближе.

**Evidence из target:** «kubectl get --raw /debug/api_priority_and_fairness/dump_requests»

## item-1044

**Вопрос:** How does the WordPress/MySQL tutorial create the MySQL password Secret?

**Предпочтительно:** 1. Тот же MySQL password и явная отсылка к Secret, но используется hardcoded env value и не объясняется создание Secret в WordPress/MySQL tutorial. Предпочтительно1 по тематической связи;2 не обоснована. Граница0/1 пограничная из-за другого tutorial/способа, поэтому нужна экспертная фиксация применения правила, а не уверенное автоматическое исправление.

**Evidence из target:** «env : # Use secret in real usage - name : MYSQL_ROOT_PASSWORD value : password»

## item-0072

**Вопрос:** How does the Kubernetes apiserver pass the original username and group to the extension apiserver?

**Предпочтительно:** 1. Описан общий этап authentication/authorization до отправки, но не способ передачи original username/group. Это1, а не существенная пригодная часть ответа2. A/C и consensus ближе, human2 завышена; B0 занижена.

**Evidence из target:** «The Kubernetes apiserver now is prepared to send the request to the extension apiserver.»

## item-1406

**Вопрос:** What is the difference between socks5 and socks5h in kubeconfig proxy-url?

**Предпочтительно:** 1. SOCKS5 proxy и доступ к cluster API обсуждаются, однако socks5h и сравнение способов kubeconfig proxy-url отсутствуют. Это1 по правилу same topic/component. Human/A ближе; B/C0 занижены.

**Evidence из target:** «The SOCKS5 proxy lets you connect to your cluster's API server based on the following configuration:»

## Что это объясняет в предыдущем отчете

Главная проблема — граница0/1. Модельное «не отвечает на конкретный вопрос» не означает0, если target явно о той же теме/компоненте. Вторая проблема — граница1/2: наличие сопутствующего шага или связанной команды не обязательно является существенной пригодной частью ответа. Для3 не нужно требовать лишний tutorial, если конкретный механизм или путь уже дан.

На item-0317/1054/1044/1406 две модели Qwen совпадают в0, хотя по моей трактовке шкалы предпочтительно1. Это конкретные примеры риска коррелированного применения рубрики; они не доказывают частоту или причинный механизм корреляции во всей совокупности. Majority не учитывает, что два голоса могут использовать одинаково неверную границу.

Для item-0072 предлагается отдельная экспертная перепроверка human2→1; для item-1044 — явная фиксация границы0/1. Ни исходные human/LLM labels, ни frozen export, ни статистический отчет не изменены. Никаких новых LLM API запросов, Audit/Production/Test/Oracle/router не выполнялось.

Сохраненное машиночитаемое предложение: artifacts/annotation/stage32_calibration_review/assistant-review-v1/review.json. Оно намеренно не записано в human/adjudicated Store. Окончательное adjudication требует отдельного явно зафиксированного решения и не должно подменять исходную независимую версию.
