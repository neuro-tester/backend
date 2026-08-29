# Intelligent API Testing

Бэкенд-сервис для генерации, хранения, исполнения и анализа API-тестов на основе спецификаций API и пользовательских промтов.

Поддерживаемые виды генерации: `unit`, `integration`, `e2e`. LLM-провайдер по
умолчанию — [Timeweb AI Gateway](https://api.timeweb.ai/v1) с моделью
`deepseek/deepseek-v4-flash`; для локальной разработки доступна Ollama.

Подробная документация находится в [`docs/`](docs/readme.md):

- [`docs/readme.md`](docs/readme.md) - обзор приложения, архитектура, конфигурация, деплой и API.
- [`docs/agents.md`](docs/agents.md) - пайплайн LLM-агентов и контроль качества генерации.
- [`docs/observability.md`](docs/observability.md) - Prometheus, Grafana, Loki, Promtail, дашборды и запросы логов.
- [`docs/security.md`](docs/security.md) - авторизация, rate limit, SSRF-защита, лимиты запросов и hardening.
- [`docs/executor.md`](docs/executor.md) - структура тестов, executor, placeholders, токены авторизации и response-поля.
- [`docs/development.md`](docs/development.md) - локальная разработка, проверки и эксплуатационные команды.
