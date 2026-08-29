# Безопасность

Документ описывает текущие механизмы безопасности и эксплуатационные рекомендации.

## Авторизация

Авторизация работает через JWT в HTTP-only cookies:

- `access_token`;
- `refresh_token`.

Cookies выставляются в `/auth/login-user` и обновляются в `/auth/refresh-token`.

Настройки:

| Переменная | Значение по умолчанию | Назначение |
| --- | --- | --- |
| `AUTH_ACCESS_COOKIE_NAME` | `access_token` | Имя access cookie |
| `AUTH_REFRESH_COOKIE_NAME` | `refresh_token` | Имя refresh cookie |
| `AUTH_COOKIE_SECURE` | `true` | Передача cookie только по HTTPS |
| `AUTH_COOKIE_SAMESITE` | `lax` | SameSite policy |
| `AUTH_COOKIE_DOMAIN` | `None` | Domain cookie |
| `AUTH_ACCESS_COOKIE_MAX_AGE_SECONDS` | `3600` | TTL access cookie |
| `AUTH_REFRESH_COOKIE_MAX_AGE_SECONDS` | `2592000` | TTL refresh cookie |

Для production нужно использовать HTTPS. Если frontend и backend находятся на разных поддоменах, проверьте `AUTH_COOKIE_DOMAIN`, `AUTH_COOKIE_SAMESITE` и CORS.

## CORS

CORS настроен с `allow_credentials=True`, потому что авторизация использует cookies.

Настройки:

- `CORS_ALLOW_ORIGINS`;
- `CORS_ALLOW_ORIGIN_REGEX` (по умолчанию `None`).

Regex с localhost больше не подставляется по умолчанию: при cookie-аутентификации с `allow_credentials` это лишний разрешённый origin в проде. Локальные origin уже перечислены в `CORS_ALLOW_ORIGINS`.

### Проверка Origin (CSRF)

CSRF-токена нет, аутентификация построена на cookie с `SameSite=lax`. `OriginCheckMiddleware` дополнительно отклоняет состояние-меняющие запросы (всё кроме `GET`/`HEAD`/`OPTIONS`), пришедшие с origin вне списка разрешённых:

```text
CSRF_ENFORCE_ORIGIN=true
```

Запросы без заголовка `Origin` пропускаются: их шлют не браузеры.

**Важно при выкате:** `CORS_ALLOW_ORIGINS` теперь влияет не только на CORS-заголовки, но и на приём запросов. Если в `.env` не указан реальный origin фронтенда, состояние-меняющие запросы начнут получать 403.

## Rate Limit

Rate limit реализован через Redis middleware.

Политики:

- `/auth`: отдельный лимит для login/refresh;
- `/generation-sequences`: отдельный лимит для тяжелой генерации;
- `/executor`: отдельный лимит для запуска тестов;
- все остальные маршруты: default policy.

Переменные:

| Переменная | Назначение |
| --- | --- |
| `RATE_LIMIT_REQUESTS` | общий лимит |
| `RATE_LIMIT_WINDOW_SECONDS` | окно общего лимита |
| `RATE_LIMIT_AUTH_REQUESTS` | лимит auth-запросов |
| `RATE_LIMIT_AUTH_WINDOW_SECONDS` | окно auth-лимита |
| `RATE_LIMIT_GENERATION_REQUESTS` | лимит генераций |
| `RATE_LIMIT_GENERATION_WINDOW_SECONDS` | окно генераций |
| `RATE_LIMIT_EXECUTOR_REQUESTS` | лимит executor |
| `RATE_LIMIT_EXECUTOR_WINDOW_SECONDS` | окно executor |

Лимит считается по сессии для авторизованных запросов и по IP для остальных: иначе один пользователь обходил лимит генерации сменой адреса, а пользователи за общим NAT мешали друг другу. Токен в ключ в открытом виде не попадает.

IP клиента берется из `X-Forwarded-For` или `X-Real-IP`, если `TRUST_PROXY_HEADERS=true`. Список доверенных прокси задаётся отдельно:

```text
TRUSTED_PROXY_IPS=10.0.0.1,10.0.0.2
```

Пустое значение сохраняет прежнее поведение «верим любому». Заполненный список закрывает подмену IP при обходе reverse proxy.

### Поведение при недоступности Redis

Раньше недоступность Redis означала пропуск запроса без счётчика. Теперь это решает политика:

```text
RATE_LIMIT_FAIL_OPEN_POLICIES=default,auth
```

Политики из списка пропускаются (fail-open), остальные - `generation` и `executor` - отклоняются с 429 (fail-closed). Эти два маршрута стоят денег и ходят наружу, поэтому без счётчика их пускать нельзя.

## Лимит размера запросов

`RequestSizeLimitMiddleware` отклоняет запросы с `Content-Length` больше:

```text
REQUEST_MAX_BODY_SIZE_BYTES
```

По умолчанию: 10 MB.

Загрузка файлов дополнительно ограничена:

```text
UPLOAD_MAX_FILE_SIZE_BYTES
```

## Таймауты

Глобальный HTTP timeout:

```text
REQUEST_TIMEOUT_SECONDS=180
```

Генерация тестов:

```text
GENERATION_REQUEST_TIMEOUT_SECONDS=900
```

LLM-вызовы:

```text
AGENT_LLM_TIMEOUT_SECONDS=900
```

Маршруты executor имеют минимум 300 секунд.

## SSRF-защита executor

Executor выполняет запросы к внешнему target API. Это потенциальный SSRF-риск, поэтому защита построена в три рубежа (`src/infrastructure/http_client/ssrf_guard.py`):

1. `ExecuteTestUseCase` валидирует `base_url` перед запуском теста.
2. `ensure_relative_endpoint` запрещает абсолютный URL в `step.path`. Путь шага сочиняет LLM, а httpx игнорирует `base_url`, если получает абсолютный URL, - без этой проверки одна строка в сгенерированном тесте обходила первый рубеж и уводила заголовки воркспейса на чужой хост.
3. `EXECUTOR_REVALIDATE_EACH_REQUEST=true` перепроверяет адрес перед каждым запросом шага, сужая окно DNS-rebinding с длительности прогона до одного соединения.

Редиректы целевого API выключены (`EXECUTOR_FOLLOW_REDIRECTS=false`): иначе целевой сервер уводил бы запрос вместе с заголовками воркспейса на внутренний адрес в обход проверки `base_url`. Полную защиту от DNS-rebinding даёт только egress-прокси на уровне инфраструктуры.

По умолчанию запрещены:

- `localhost`;
- `host.docker.internal`;
- loopback addresses;
- private addresses;
- link-local addresses;
- multicast;
- reserved;
- unspecified.

Если нужно тестировать приватные API, можно включить:

```text
EXECUTOR_ALLOW_PRIVATE_BASE_URLS=true
```

Это снижает безопасность и должно использоваться только в доверенной внутренней среде.

Жёсткое ограничение по хостам задаётся отдельно:

```text
EXECUTOR_ALLOWED_HOSTS=api.example.com,staging.example.com
```

Пустое значение означает «ограничения по списку нет».

## Заголовки безопасности

`SecurityHeadersMiddleware` добавляет:

- `X-Content-Type-Options: nosniff`;
- `X-Frame-Options: DENY`;
- `Referrer-Policy: no-referrer`;
- `Permissions-Policy: geolocation=(), microphone=(), camera=()`;
- `Strict-Transport-Security`, если запрос идет по HTTPS или `X-Forwarded-Proto=https`.

## Защита от DoS/DDoS

На уровне приложения есть:

- rate limit через Redis;
- лимит body;
- upload limit;
- request timeout;
- отдельные лимиты для тяжелых генераций;
- ограничение прямой доступности портов контейнеров через `127.0.0.1`.

Для production этого недостаточно против настоящего DDoS. Нужны инфраструктурные меры:

- nginx `limit_req`;
- nginx `client_max_body_size`;
- firewall, открывающий наружу только `80/443`;
- запрет прямого доступа к `8001`, `9090`, `3000`, `3100`;
- WAF/CDN при публичной нагрузке;
- мониторинг 429/504/5xx в Grafana.

## Nginx

Пример важных настроек:

```nginx
client_max_body_size 10m;

limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;

location /api {
    limit_req zone=api_limit burst=30 nodelay;
    proxy_pass http://127.0.0.1:8001;
    proxy_http_version 1.1;

    proxy_connect_timeout 30s;
    proxy_send_timeout 930s;
    proxy_read_timeout 930s;
    send_timeout 930s;

    proxy_buffering off;
    proxy_request_buffering off;

    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

`proxy_read_timeout` и `proxy_send_timeout` должны быть больше `GENERATION_REQUEST_TIMEOUT_SECONDS`. Сейчас генерация рассчитана на 900 секунд, поэтому в nginx используется 930 секунд.

Если видите HTML-ответ `504 Gateway Time-out` от nginx, это почти всегда означает, что nginx оборвал ожидание ответа раньше FastAPI. После изменения конфига выполните:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## Логирование безопасности

Логируются:

- превышение rate limit;
- превышение body size;
- request timeout;
- ошибки авторизации;
- ошибки доступа к ресурсам;
- SSRF-blocked base URLs;
- execution failures;
- generation failures.

Секреты в логи выводиться не должны. Executor маскирует чувствительные ключи, включая DEBUG-ветку с полными заголовками запроса и ответа.

`INFRA_LOG_LEVEL` по умолчанию `INFO`, а не `DEBUG`: под DEBUG в лог уходят заголовки и тела запросов к целевому API пользователя. Включайте DEBUG точечно и осознанно.

`/metrics` раскрывает список хендлеров и профиль трафика. Если endpoint не закрыт на уровне reverse proxy, задайте:

```text
METRICS_TOKEN=<секрет>
```

Тогда метрики отдаются только по заголовку `X-Metrics-Token`.

## Практический чеклист production

- `SECRET_KEY` задан и не равен `unset`. Приложение падает на старте, если это не так (`Config.validate_required_secrets`).
- `TIMEWEB_API_KEY` задан, если `AGENT_LLM_PROVIDER=timeweb`.
- `CORS_ALLOW_ORIGINS` содержит реальный origin фронтенда: от него зависит и CORS, и проверка Origin.
- `TRUSTED_PROXY_IPS` заполнен адресами reverse proxy.
- `INFRA_LOG_LEVEL=INFO`.
- `METRICS_TOKEN` задан либо `/metrics` закрыт на reverse proxy.
- `EXECUTOR_FOLLOW_REDIRECTS=false`.
- `AUTH_COOKIE_SECURE=true`.
- API доступно только через reverse proxy.
- `TRUST_PROXY_HEADERS=true` только при закрытом прямом доступе к API.
- `EXECUTOR_ALLOW_PRIVATE_BASE_URLS=false`, если нет осознанной причины.
- Redis, Prometheus, Grafana, Loki не опубликованы напрямую наружу.
- Nginx имеет `client_max_body_size` и `limit_req`.
- Настроен HTTPS.
- Grafana admin password изменен.
- Логи проверяются через Loki.
- 429/504/5xx видны на дашбордах.
