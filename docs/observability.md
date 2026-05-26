# Наблюдаемость

В проекте используется связка Prometheus, Grafana, Loki и Promtail.

## Компоненты

- `Prometheus` собирает метрики API, контейнеров и сервера.
- `Grafana` отображает дашборды и позволяет искать логи.
- `Loki` хранит логи.
- `Promtail` читает docker json logs и отправляет их в Loki.
- `node-exporter` отдает системные метрики хоста.
- `cadvisor` отдает метрики контейнеров.

## Метрики API

Метрики доступны на:

```text
/metrics
```

Для локального контейнера:

```text
http://127.0.0.1:8001/metrics
```

Prometheus собирает метрики из `api:8001`.

Основные custom metrics:

- `http_requests_total`: количество HTTP-запросов по method, handler и status group.
- `http_request_duration_seconds`: длительность HTTP-запросов по method и handler.

`/metrics` исключен из request logs, чтобы scrape-запросы не засоряли логи.

## Дашборды Grafana

Provisioning находится в:

```text
observability/grafana/provisioning
```

Дашборды:

- `iat-api.json`: обзор API;
- `system-overview.json`: системная нагрузка;
- `containers-overview.json`: контейнеры;
- `logs-overview.json`: логи из Loki.

Datasource'ы:

- `Prometheus`;
- `Loki`.

## Loki

Конфиг:

```text
observability/loki.yml
```

Включена поддержка Log Volume:

```yaml
limits_config:
  volume_enabled: true
```

Loki хранит данные в volume:

```text
loki-data:/loki
```

## Promtail

Конфиг:

```text
observability/promtail.yml
```

Promtail использует два способа сбора:

1. Docker service discovery через `/var/run/docker.sock`.
2. Fallback static path:

```text
/var/lib/docker/containers/*/*-json.log
```

Fallback нужен для серверов, где Docker discovery не проставляет ожидаемые labels или Grafana не видит `service_name`.

## Labels логов

Основные labels:

- `service_name`: логическое имя сервиса;
- `container_name`: имя контейнера;
- `compose_service`: имя сервиса Docker Compose;
- `service`: label из Docker discovery;
- `container`: имя контейнера из Docker discovery;
- `stream`: stdout или stderr;
- `job`: источник сбора.

Для `iat-api` ожидаемые labels:

```text
service_name="api"
container_name="iat-api"
```

Эти labels появляются благодаря Docker logging options:

```yaml
logging:
  driver: json-file
  options:
    labels: "com.docker.compose.service,com.docker.compose.project"
    env: "SERVICE_NAME,CONTAINER_NAME"
```

Важно: logging options применяются только при создании контейнера. Если они изменились, нужен `--force-recreate`.

## Полезные LogQL-запросы

Логи API:

```logql
{container_name="iat-api"}
```

Альтернативно:

```logql
{service_name="api"}
```

Request logs API:

```logql
{container_name="iat-api"} |= "http_request"
```

Ошибки API:

```logql
{container_name="iat-api"} |= "[ERROR]"
```

Rate limit:

```logql
{container_name="iat-api"} |= "rate_limit_exceeded"
```

Timeouts:

```logql
{container_name="iat-api"} |= "request_timeout"
```

Конкретный request id:

```logql
{container_name="iat-api"} |= "request_id=<id>"
```

Логи генерации:

```logql
{container_name="iat-api"} |= "e2e_generation"
```

Логи executor:

```logql
{container_name="iat-api"} |= "test_execution"
```

Логи infra-уровня:

```logql
{container_name="iat-api"} |= "[DEBUG]"
```

Fallback, если labels API не появились:

```logql
{service_name="docker-static"} |= "iat-api"
```

## Перезапуск observability

Если менялись Loki/Promtail/Grafana конфиги:

```bash
docker compose up -d loki promtail grafana
```

Если менялись Docker logging options:

```bash
docker compose up -d --no-build --force-recreate api promtail grafana
```

Если менялся API-код:

```bash
docker compose up -d --build api
```

## Диагностика пустых логов

Проверить Loki:

```bash
curl http://127.0.0.1:3100/ready
```

Проверить labels:

```bash
curl http://127.0.0.1:3100/loki/api/v1/labels
```

Проверить Promtail:

```bash
docker compose logs --tail=100 promtail
```

Проверить, что API пишет stdout:

```bash
docker compose logs --tail=50 api
```

Сгенерировать свежий лог:

```bash
curl -I http://127.0.0.1:8001/docs
```

После этого в Grafana Explore поставьте диапазон времени `Last 15 minutes` и выполните:

```logql
{container_name="iat-api"}
```

## Уровни логирования

Переменные:

- `LOG_LEVEL`: общий уровень приложения, по умолчанию `INFO`;
- `INFRA_LOG_LEVEL`: уровень `src.infrastructure`, по умолчанию `DEBUG`;
- `NOTIFICATION_LOG_LEVEL`: уровень уведомлений, по умолчанию `INFO`.

События прикладного слоя и use case'ов пишутся на `INFO`.

Infrastructure-уровень пишет технические события на `DEBUG`, кроме notification-сервиса, где используется `INFO`.

## Формат логов

Формат:

```text
[YYYY-MM-DD HH:MM:SS] [LEVEL] [logger.name]: message key=value key=value
```

Request log:

```text
http_request request_id=<uuid> ip=<ip> method=<method> path=<path> status=<status> duration_ms=<ms>
```

Секреты не должны попадать в логи. Executor маскирует чувствительные поля: `authorization`, `cookie`, `token`, `access_token`, `refresh_token`, `password`, `secret`.
