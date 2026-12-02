# Intelligent API Testing

Бэкенд-сервис для генерации, хранения, исполнения и анализа API-тестов на основе спецификаций API и пользовательских промтов.

Поддерживаемые виды генерации: `unit`, `integration`, `e2e`. LLM-провайдер по
умолчанию — [Timeweb AI Gateway](https://api.timeweb.ai/v1) с моделью
`deepseek/deepseek-v4-flash`; для локальной разработки доступна Ollama.

## Генерация с Ollama

Укажите в файле окружения API (`RUNTIME_ENV_FILE`) `AGENT_LLM_PROVIDER=ollama`,
`OLLAMA_BASE_URL=http://ollama:11434` и нужный тег `OLLAMA_AGENT_MODEL`.
В этом режиме API подбирает операции OpenAPI локально, без запроса эмбеддингов
в Timeweb. Если отдельного сервера модели нет, запустите профиль Compose:

```sh
docker compose --profile ollama up -d ollama
docker compose exec ollama ollama pull qwen2.5:7b
docker compose --profile ollama up -d --build api
```

По умолчанию окно контекста составляет 16384 токена
(`OLLAMA_NUM_CTX`). Профиль не публикует HTTP-порт Ollama наружу.
Для длинных запросов настройте таймаут обратного прокси.

Для выкладки на VPS вручную запустите `Deploy backend` с параметром
`generation_mode=ollama`. CI проверит ресурсы, запустит Ollama и скачает
`qwen2.5:1.5b` до переключения API. Настройка сохраняется в отдельном файле
окружения `.generation.env`. Режим `existing` сохраняет выбранного
провайдера, а `timeweb` снова использует основной файл окружения API.

Подробная документация находится в [`docs/`](docs/readme.md):

- [`docs/readme.md`](docs/readme.md) - обзор приложения, архитектура, конфигурация, деплой и API.
- [`docs/agents.md`](docs/agents.md) - пайплайн LLM-агентов и контроль качества генерации.
- [`docs/security.md`](docs/security.md) - авторизация, rate limit, SSRF-защита, лимиты запросов и hardening.
- [`docs/executor.md`](docs/executor.md) - структура тестов, executor, placeholders, токены авторизации и response-поля.
- [`docs/development.md`](docs/development.md) - локальная разработка, проверки и эксплуатационные команды.
