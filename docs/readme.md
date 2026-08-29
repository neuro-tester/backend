# Документация Intelligent API Testing

Intelligent API Testing - backend-сервис на FastAPI для генерации и исполнения API e2e-тестов по спецификациям API и пользовательским промтам. Приложение хранит файлы спецификаций, генерирует тестовые сценарии через LLM-агентов, исполняет их против целевого API, сохраняет фактические ответы и предоставляет наблюдаемость через Prometheus, Grafana, Loki и Promtail.

## Назначение

Сервис решает задачу полуавтоматического API-тестирования:

1. Пользователь загружает файл спецификации API.
2. Пользователь пишет промт, например `Протестируй корзину` или `Протестируй /orders`.
3. Пайплайн LLM-агентов строит e2e-сценарии на основе спецификации.
4. Сгенерированный JSON нормализуется и проверяется.
5. Тест сохраняется в MongoDB.
6. Executor запускает сохраненный тест против `base_url` рабочего пространства.
7. Фактический `response` и `response_status_code` записываются обратно в объект теста.

Дополнительно приложение управляет пользователями, рабочими пространствами, файлами, заявками на доступ, логами, метриками и дашбордами.

## Архитектура

Проект разделен на слои:

```text
src/
  presentation/      FastAPI routes, schemas, middleware, создание приложения
  application/       use cases, DTO, интерфейсы, сервисы агентов
  domain/            доменные сущности и доменные сервисы
  infrastructure/    репозитории, БД, LLM-клиенты, HTTP executor, logging, notifications
```

Основной принцип: `application` зависит от интерфейсов, а конкретные адаптеры находятся в `infrastructure`.

## Основные runtime-компоненты

Compose-стек включает:

- `api`: FastAPI-приложение на `127.0.0.1:8001`;
- `redis`: cache и rate limit storage;
- `prometheus`: сбор метрик на `127.0.0.1:9090`;
- `grafana`: дашборды на `127.0.0.1:3000`;
- `loki`: хранилище логов на `127.0.0.1:3100`;
- `promtail`: сбор docker-логов;
- `node-exporter`: системные метрики сервера;
- `cadvisor`: метрики контейнеров.

Порты привязаны к localhost. Публичный доступ должен идти через nginx или другой reverse proxy.

## Root Path API

FastAPI создается с:

```python
root_path="/api"
```

Это соответствует деплою за nginx, где backend опубликован под `/api`.

Публичные адреса:

```text
https://<domain>/api/docs
https://<domain>/api/openapi.json
```

Прямой локальный доступ к контейнеру:

```text
http://127.0.0.1:8001/docs
http://127.0.0.1:8001/openapi.json
```

## Основные группы API

- `/auth`: вход, refresh token, logout, текущий пользователь.
- `/generation-sequences`: генерация и улучшение e2e-тестов.
- `/executor`: запуск сохраненных тестов.
- `/users/{user_id}/tests`: CRUD сохраненных тестов.
- `/users/{user_id}/files`: загрузка и управление файлами спецификаций.
- `/users`: управление пользователями.
- `/workspaces`: настройка `base_url` и headers целевого API.
- `/access-requests`: заявки на доступ.
- `/metrics`: Prometheus-метрики.

## Хранилища

PostgreSQL хранит:

- пользователей;
- рабочие пространства;
- метаданные файлов;
- заявки на доступ.

MongoDB хранит:

- сгенерированные тесты;
- результаты исполнения тестов.

S3-совместимое хранилище хранит содержимое загруженных файлов.

Содержимое спецификаций попадает к агентам только через S3 и векторный
индекс ретривера (`SpecContextProvider`). Отдельного файлового хранилища
на стороне LLM-провайдера нет.

## Авторизация

Авторизация работает через HTTP-only cookies:

- `access_token`;
- `refresh_token`.

`/auth/login-user` устанавливает cookies. `/auth/refresh-token` берет refresh token из cookie и, при необходимости, из тела запроса. `/auth/logout` очищает cookies.

Подробнее см. [security.md](security.md).

## Структура сгенерированного теста

Тест состоит из сценариев. Сценарий состоит из шагов. Шаг содержит:

- `method`;
- `path`;
- `request`;
- `expected_status_code`;
- `response_status_code`;
- `response`;
- `extract_to_shared_data`.

Executor заполняет `response_status_code` и `response`. Ожидаемый код хранится отдельно в `expected_status_code`.

Подробнее см. [executor.md](executor.md).

## Конфигурация

Конфигурация загружается из переменных окружения через `src/config.py`.

| Переменная | Значение по умолчанию | Назначение |
| --- | --- | --- |
| `APP_PORT` | `8001` | Порт API внутри контейнера |
| `POSTGRES_DSN` | `unset` | DSN PostgreSQL |
| `MONGODB_DSN` | `unset` | DSN MongoDB |
| `REDIS_DSN` | `redis://redis:6379` | DSN Redis |
| `SECRET_KEY` | `unset` | Ключ подписи JWT |
| `AUTH_COOKIE_SECURE` | `true` | Флаг Secure для cookies |
| `AUTH_COOKIE_SAMESITE` | `lax` | SameSite для cookies |
| `CORS_ALLOW_ORIGINS` | localhost origins | Явные CORS origins |
| `CORS_ALLOW_ORIGIN_REGEX` | localhost regex | Regex для CORS origins |
| `AGENT_LLM_PROVIDER` | `timeweb` | Провайдер LLM: `timeweb` или `ollama` |
| `AGENT_LLM_TEMPERATURE` | `0.4` | Температура генерации |
| `AGENT_LLM_TIMEOUT_SECONDS` | `900` | Таймаут LLM-вызова |
| `GENERATION_REQUEST_TIMEOUT_SECONDS` | `900` | HTTP-таймаут генерации |
| `AGENT_LLM_MAX_TOKENS` | `16000` | Максимум токенов ответа LLM |
| `TIMEWEB_API_KEY` | `unset` | Ключ Timeweb AI Gateway |
| `TIMEWEB_BASE_URL` | `https://api.timeweb.ai/v1` | Базовый URL шлюза |
| `TIMEWEB_AGENT_MODEL` | `deepseek/deepseek-v4-flash` | Модель чат-агентов |
| `TIMEWEB_EMBEDDINGS_MODEL` | `openai/text-embedding-3-large` | Модель эмбеддингов |
| `REQUEST_MAX_BODY_SIZE_BYTES` | `10485760` | Общий лимит body HTTP-запроса |
| `UPLOAD_MAX_FILE_SIZE_BYTES` | `10485760` | Лимит загружаемого файла |
| `EXECUTOR_ALLOW_PRIVATE_BASE_URLS` | `false` | Разрешить executor ходить в приватные сети |

## Деплой

Полный старт:

```bash
docker compose up -d --build
```

Пересборка только API:

```bash
docker compose up -d --build api
```

Если менялись только конфиги observability:

```bash
docker compose up -d loki promtail grafana
```

Если менялись Docker logging options, нужно пересоздать контейнеры:

```bash
docker compose up -d --no-build --force-recreate api promtail grafana
```

## Разделы документации

- [agents.md](agents.md): LLM-агенты и генерация тестов.
- [executor.md](executor.md): исполнение тестов.
- [observability.md](observability.md): метрики, логи, дашборды.
- [security.md](security.md): безопасность и защита от перегрузки.
- [development.md](development.md): разработка и проверки.
