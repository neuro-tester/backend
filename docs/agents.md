# LLM-агенты

Генерация тестов построена как цепочка специализированных агентов. Это сделано, чтобы не полагаться на один большой промт и иметь точки контроля качества на каждом этапе.

## Основные классы

Сервисы прикладного слоя:

- `PromptAgentService`: первичная интерпретация пользовательского промта.
- `FlowControlService`: расширение первичных идей в тестовые потоки.
- `ScenarioAgentService`: построение подробных сценариев с учетом спецификации.
- `JsonAgentService`: преобразование сценариев в исполнимый JSON.
- `ResultCheckerService`: анализ уже существующего теста и подготовка промта улучшения.
- `CorrectCheckerService`: проверка сгенерированного теста относительно плана и спецификации.
- `SpecContextProvider`: единая точка доступа к спецификации на время одного запроса.

Infrastructure-клиенты:

- `PromptAgentClient`;
- `ScenarioAgentClient`;
- `JsonAgentClient`;
- `ResultCheckerAgentClient`;
- `RetrievalModelClient`;
- `TimewebAgentModelFactory`;
- `OllamaAgentModelFactory`.

Доменные сервисы без LLM:

- `openapi_index`: разбор OpenAPI в плоский список операций;
- `checker_policy`: разделение замечаний чекера на блокирующие и мягкие;
- `test_contract_validator`: детерминированная проверка теста против спецификации.

## Виды тестирования

Все три вида генерируются одной агентной цепочкой и отличаются только
инструкциями scenario-агента (`src/application/prompts/generation.py`).
Схема результата (`JSONAgentStructured`) общая, поэтому `TestExecutor`
исполняет любой вид без изменений.

| Вид | Роут | Форма теста |
| --- | --- | --- |
| `unit` | `POST /generation-sequences/units` | Один endpoint на сценарий, без цепочек shared_data |
| `integration` | `POST /generation-sequences/integrations` | Связка 2-5 шагов в пределах одного ресурса |
| `e2e` | `POST /generation-sequences/end-to-end` | Полный пользовательский путь через несколько ресурсов |

Вид сохраняется в поле `test_type` документа MongoDB.

## Основной пайплайн генерации

Базовый use case: `BaseGenerateTestUseCase`. Наследники
(`GenerateE2ETestUseCase`, `GenerateUnitTestUseCase`,
`GenerateIntegrationTestUseCase`) задают только `test_type`.

Порядок работы:

1. Загружается содержимое файлов спецификации из S3-совместимого хранилища.
2. `SpecContextProvider` строит индекс спецификации - **один раз на запрос**,
   индекс переиспользуется всеми агентами и всеми попытками перегенерации.
3. Пользовательский промт отправляется в prompt-agent.
4. Flow-control слой расширяет первичный результат в набор потоков.
5. Формируется промт генерации сценариев с превентивными инструкциями
   quality-checker и инструкциями выбранного вида тестирования.
6. Scenario-agent строит подробное описание сценариев на основе найденного контекста спецификации.
7. JSON-agent преобразует сценарии в структуру `JSONAgentStructured`.
8. Структура нормализуется: `normalize_test_credentials`, затем `normalize_test_request_targets`.
9. Выполняется базовая структурная проверка.
10. `test_contract_validator` детерминированно сверяет тест со спецификацией.
11. Correctness-checker ищет смысловые расхождения; его замечания сливаются с
    замечаниями валидатора через `merge_checker_results`.
12. При блокирующих проблемах выполняются перегенерации в пределах `RetryPolicy` (по умолчанию до двух).
13. Итоговый тест сохраняется в MongoDB вместе с `test_type`.

## Prompt Agent

Prompt-agent получает исходный пользовательский запрос и профиль вида тестирования (`planning_brief`). Его задача - понять цель тестирования и предложить первичные сценарии нужной формы: для UNIT это набор изолированных проверок, для E2E - сквозные цепочки. Спецификация до него не доходит: контекст подмешивается позже, на этапе scenario-агента.

Профиль вида (длина сценария, целевое количество, матрица покрытия) задан в `src/domain/services/test_type_profiles.py` и разворачивается в текст в `src/application/prompts/profiles.py`. Он доходит до всех четырёх агентов, а не только до scenario-агента.

Системная инструкция:

```text
src/infrastructure/neuro_clients/prompt_agent/system_message.txt
```

Клиент требует вернуть строгий JSON без markdown-разметки.

## Flow Control

Flow-control расширяет первичные идеи в более полные потоки.

На этом этапе важно добавить:

- позитивные сценарии;
- негативные сценарии;
- подготовку данных;
- регистрацию и вход, если API требует авторизацию;
- пограничные случаи;
- зависимости между запросами.

## Scenario Agent

Scenario-agent получает расширенный flow text и raw-файлы спецификации. Для поиска релевантных endpoint'ов используется `RetrievalModelClient`.

Retrieval-модель строит Chroma-индекс по OpenAPI operations. В документ операции попадают:

- path;
- method;
- operation id;
- summary;
- description;
- parameters;
- развернутый request body;
- развернутые responses.

Дополнительно выполняются запросы к retrieval по темам:

- регистрация, login, auth, token;
- negative, invalid, unauthorized, not found;
- requestBody, schema, required, properties.

Это снижает частоту типовых ошибок:

- выдуманные endpoint'ы;
- неправильные поля body;
- пропущенная регистрация перед login;
- отсутствие извлечения токена;
- русские описания вместо реальных идентификаторов.

## JSON Agent

JSON-agent преобразует текст сценариев в исполнимый JSON.

Важные механизмы:

- удаление markdown fence;
- извлечение первого полного JSON object/array;
- обнаружение обрезанного JSON;
- повторная компактная генерация при обрезанном ответе;
- repair-промт при ошибках parsing/Pydantic validation.

JSON-agent не должен менять смысл сценариев. Его задача - привести результат к строгой структуре.

## Проверка результата

Проверок две, и обе отдают issues в одном формате.

**Детерминированная** (`domain/services/test_contract_validator.py`) идет первой:
она бесплатна, воспроизводима и не зависит от формулировок. Проверяет по
разобранному OpenAPI существование `method`+`path`, обязательные поля
`requestBody`, порядок создания placeholder-переменных и русские описания
вместо значений. Если спецификация недоступна, валидатор молчит, чтобы не
блокировать генерацию ложными замечаниями.

**LLM-чекер** добавляет смысловые расхождения с исходным замыслом.

Результаты сливаются `merge_checker_results`, после чего
`domain/services/checker_policy.py` делит их на блокирующие и мягкие.
Приоритет источников: явное поле `severity` в issue, затем тип issue из
`SOFT_ISSUE_TYPES`, и только потом подстрочные маркеры как последний рубеж.

Блокирующие проблемы:

- endpoint/path/method отсутствует в спецификации;
- отсутствует обязательное поле request body;
- placeholder используется до извлечения;
- токен авторизации не извлекается или не передается;
- request не соответствует schema;
- русское описание используется как runtime-значение.

Мягкие проблемы:

- недостаточное покрытие;
- пропущенный дополнительный негативный кейс;
- лишний, но валидный запрос;
- некритичная логическая неполнота.

Мягкие проблемы не должны ломать пайплайн. Блокирующие проблемы запускают перегенерацию.

## Перегенерация

Политика повторов приходит в `BaseGenerateTestUseCase` из конфига:

```text
GENERATION_RETRY_ENABLED=true
GENERATION_MAX_RETRY_ATTEMPTS=2
GENERATION_RETRY_ON_COVERAGE_GAP=false
GENERATION_RETRY_ON_EMPTY=true
```

`GENERATION_RETRY_ENABLED=false` или `GENERATION_MAX_RETRY_ATTEMPTS=0` оставляют ровно одну попытку.

Промт перегенерации содержит summary и список конкретных issues. Агенту явно указывается:

- не удалять валидное покрытие;
- исправлять конкретные contract/data/auth ошибки;
- использовать только endpoint'ы и поля из спецификации;
- заполнять обязательные поля body для `POST`, `PUT`, `PATCH`;
- создавать и использовать placeholders последовательно;
- использовать одинаковые email/password для registration и login внутри сценария;
- не использовать русские описания как реальные значения.

## Нормализация учетных данных

`normalize_test_credentials` заменяет статические email/password/username на уникальные значения в рамках сценариев.

Это защищает от ситуации, когда агент генерирует один и тот же `test@example.com` во всех сценариях, и повторная регистрация начинает ломать тест.

При этом внутри одного сценария одинаковые исходные значения заменяются одинаково, чтобы registration и login совпадали.

## Нормализация путей запросов

`normalize_test_request_targets` убирает дублирование `request.path` и приводит canonical path к `step.path`.

Executor использует `step.path`. `request.path` считается устаревшим дублирующим полем.

## Конфигурация агентов

| Переменная | Значение по умолчанию | Назначение |
| --- | --- | --- |
| `AGENT_LLM_PROVIDER` | `timeweb` | Провайдер LLM: `timeweb` или `ollama` |
| `AGENT_LLM_TEMPERATURE` | `0.4` | Температура генерации |
| `AGENT_LLM_TIMEOUT_SECONDS` | `900` | Таймаут LLM-вызова |
| `AGENT_LLM_MAX_TOKENS` | `16000` | Максимальный размер ответа |
| `TIMEWEB_API_KEY` | `unset` | Ключ AI Gateway |
| `TIMEWEB_BASE_URL` | `https://api.timeweb.ai/v1` | Базовый URL шлюза |
| `TIMEWEB_AGENT_MODEL` | `deepseek/deepseek-v4-flash` | Модель чат-агентов |
| `TIMEWEB_EMBEDDINGS_MODEL` | `openai/text-embedding-3-large` | Модель эмбеддингов ретривера |
| `TIMEWEB_SEND_TEMPERATURE` | `true` | Отправлять ли `temperature` (reasoning-модели его отвергают) |
| `TIMEWEB_EMBEDDINGS_CHUNK_SIZE` | `64` | Размер батча при векторизации операций |
| `RETRIEVER_K` | `8` | Сколько эндпоинтов ретривер отдает на запрос |
| `OLLAMA_BASE_URL` | `http://ollama:11434` | URL Ollama |
| `OLLAMA_AGENT_MODEL` | `qwen2.5:7b` | Модель Ollama |

Ключ AI Gateway создается отдельно от ключей аккаунта, во вкладке
«AI Gateway» → «API-ключи» раздела «ИИ-сервисы». Точные имена моделей видны
там же во вкладке «Подключение», а проверить их из кода можно скриптом
`python -m scripts.check_timeweb`.

## Логирование

Сервисы прикладного слоя для агентов пишут события жизненного цикла на уровне `INFO`.

Infrastructure-клиенты пишут технические события на уровне `DEBUG`: длины промтов и ответов, выбранную модель, количество retrieval-документов, попытки parsing/repair.

В логи не выводятся полные prompt bodies, содержимое файлов, access tokens и пароли.

## Диагностика

Если генерируется мало тестов:

- проверьте логи prompt-agent и flow-control;
- убедитесь, что файлы спецификации загружены;
- проверьте количество retrieval-документов;
- проверьте `AGENT_LLM_MAX_TOKENS`;
- посмотрите checker issues и причины перегенерации.

Если агент придумывает поля или пути:

- проверьте retrieval context scenario-agent;
- убедитесь, что OpenAPI schema содержит requestBody;
- проверьте blocking issues от checker;
- убедитесь, что endpoint действительно есть в спецификации.

Если часто ломается JSON:

- проверьте `json_agent_raw_response_received length`;
- проверьте, не упирается ли ответ в max tokens;
- посмотрите compact retry и repair logs;
- уменьшите scope запроса или увеличьте `AGENT_LLM_MAX_TOKENS`.
