# Executor и структура тестов

Executor запускает сохраненный e2e-тест против целевого API и сохраняет фактические результаты обратно в объект теста.

## Где находится код

Основные файлы:

- `src/application/use_cases/execute_test.py`: application use case запуска теста.
- `src/infrastructure/http_client/test_executor.py`: executor и логика шагов.
- `src/infrastructure/http_client/base_client.py`: HTTP-клиент на httpx.
- `src/application/dto/tests.py`: DTO сохраненных тестов.
- `src/application/dto/neuro.py`: структура JSON-теста.
- `src/presentation/api/routes/executor_routes.py`: API route запуска.

## Запуск теста

Route executor получает `test_id`, текущего пользователя и опциональные параметры запуска.

Порядок:

1. Загружается saved test из MongoDB.
2. Проверяется доступ пользователя к тесту.
3. Загружается workspace владельца теста.
4. Выбирается `base_url`: из команды или из workspace.
5. Выполняется SSRF-валидация `base_url`.
6. Собираются headers из workspace и auth token.
7. Executor запускает сценарии.
8. Результат сохраняется через `update_execution_result`.

## Структура теста

Тест содержит список сценариев:

```json
{
  "scenarios": [
    {
      "scenario_name": "Создание заказа",
      "depends_on": [],
      "shared_data": {},
      "steps": []
    }
  ]
}
```

Сценарий содержит ordered steps:

```json
{
  "step_order": 1,
  "purpose": "Создать товар",
  "method": "POST",
  "path": "/products",
  "request": {
    "headers": {},
    "query_params": {},
    "body": {
      "name": "Test product",
      "price": 100
    }
  },
  "expected_status_code": 201,
  "response_status_code": null,
  "response": null,
  "extract_to_shared_data": {
    "product_id": "id"
  }
}
```

## Expected и actual status code

`expected_status_code` - ожидаемый HTTP-код, сгенерированный агентом.

`response_status_code` - фактический HTTP-код, который заполняет executor после запроса.

Это разделение важно: expected не должен перезаписываться фактическим результатом.

## Response

`response` заполняется executor после выполнения запроса.

Для JSON-ответа сохраняется JSON-структура. Для не-JSON ответа сохраняется текстовое представление.

Если запрос падает исключением, executor пишет:

```json
{
  "error": "...",
  "trace": "..."
}
```

## Placeholders

Executor подставляет значения из `shared_data` в:

- `method`;
- `path`;
- `request.query_params`;
- `request.body`;
- `request.headers`.

Формат placeholder:

```text
{{variable_name}}
```

Пример:

```json
{
  "path": "/products/{{product_id}}"
}
```

`product_id` должен быть создан ранее через `extract_to_shared_data` или присутствовать в `shared_data`.

## Extract To Shared Data

`extract_to_shared_data` извлекает значения из ответа и сохраняет их для следующих шагов.

Пример:

```json
{
  "extract_to_shared_data": {
    "cart_id": "id",
    "access_token": "tokens.access_token"
  }
}
```

После выполнения шага можно использовать:

```text
{{cart_id}}
{{access_token}}
```

## Авторизационные токены

Executor умеет автоматически извлекать auth token из типовых путей ответа:

- `access_token`;
- `token`;
- `auth_token`;
- `data.access_token`;
- `data.token`;
- `tokens.access_token`;
- `authorization`;
- `headers.authorization`;
- `headers.x-auth-token`.

Извлеченный токен сохраняется как:

- `token`;
- `access_token`;
- `auth_token`.

Если в headers есть значение без схемы, executor приводит его к Bearer:

```text
Authorization: Bearer <token>
```

## Shared Data между сценариями

Executor поддерживает:

- `global_shared_data`;
- `current_shared_data`;
- `scenario_results`.

Если сценарий зависит от другого сценария через `depends_on`, данные выполненного сценария могут быть подмешаны в текущий.

## Нормализация тестов

Перед сохранением теста используются нормализаторы:

- `normalize_test_credentials`;
- `normalize_test_request_targets`.

`normalize_test_credentials` делает учетные данные уникальными по сценариям.

`normalize_test_request_targets` убирает дублирующий `request.path`, потому что executor использует `step.path`.

## Логирование executor

Executor пишет технические события на `DEBUG`:

- старт полного запуска;
- старт сценария;
- старт шага;
- запрос;
- ответ;
- извлечение shared data;
- извлечение auth token.

Ошибки запроса пишутся на `ERROR`.

Payload и response перед логированием проходят маскирование чувствительных полей:

- `authorization`;
- `cookie`;
- `token`;
- `access_token`;
- `refresh_token`;
- `password`;
- `secret`.

## Безопасность executor

Executor валидирует `base_url` до запуска.

По умолчанию запрещены приватные и локальные адреса, чтобы не допустить SSRF.

Для внутреннего тестирования можно включить:

```text
EXECUTOR_ALLOW_PRIVATE_BASE_URLS=true
```

Использовать это нужно осторожно.

## Типовые ошибки генерации

Плохой placeholder:

```text
/cart/Идентификатор корзины/items
```

Правильно:

```text
/cart/{{cart_id}}/items
```

Пустой body для required request body:

```json
"body": {}
```

Правильно:

```json
"body": {
  "product_id": "{{product_id}}",
  "quantity": 1
}
```

Регистрация и login с разными credentials:

```json
{ "email": "a@example.com", "password": "P1" }
{ "email": "b@example.com", "password": "P2" }
```

Правильно: внутри одного сценария регистрация и login используют одинаковые email/password.
