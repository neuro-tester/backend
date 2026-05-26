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
- `CORS_ALLOW_ORIGIN_REGEX`.

Для production рекомендуется задавать явные origins вместо широкого regex.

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

IP клиента берется из `X-Forwarded-For` или `X-Real-IP`, если `TRUST_PROXY_HEADERS=true`.

Важно: доверять proxy headers можно только если API недоступно напрямую из интернета, а запросы идут через ваш reverse proxy.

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

Executor выполняет запросы к внешнему target API. Это потенциальный SSRF-риск, поэтому `ExecuteE2ETestUseCase` валидирует `base_url`.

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

Секреты в логи выводиться не должны. Executor маскирует чувствительные ключи.

## Практический чеклист production

- `SECRET_KEY` задан и не равен `unset`.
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
