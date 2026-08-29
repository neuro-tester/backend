# Разработка и эксплуатационные команды

Документ описывает локальную разработку, проверки и типовые команды обслуживания.

## Требования

Основные зависимости:

- Python 3.12;
- Docker и Docker Compose;
- PostgreSQL;
- S3-совместимое хранилище;
- ключ Timeweb AI Gateway или локальная Ollama.

MongoDB и Redis в Docker-режиме запускаются через `docker-compose.yaml`; устанавливать их на хост отдельно не нужно.

## Локальный запуск через Docker Compose

Production Compose читает секреты API из `/home/apitester/secrets/env/.env`, а секреты контейнера MongoDB — из соседнего `mongodb.env`. Для локального запуска можно использовать один игнорируемый Git файл `.env`: добавьте в него `RUNTIME_ENV_FILE=.env`, `MONGODB_ENV_FILE=.env` и MongoDB-переменные из [раздела конфигурации](readme.md#конфигурация). Если API запускается напрямую на хосте, задайте `MONGODB_HOST=127.0.0.1`; контейнер API всегда использует Docker DNS-имя `mongodb`.

На сервере `scripts/bootstrap_mongodb_env.sh` идемпотентно создаёт недостающие MongoDB credentials только для пустого data-каталога. При существующих данных он не меняет credentials и выводит конкретную причину остановки деплоя.

Полный старт:

```bash
docker compose up -d --build
```

Пересобрать только API:

```bash
docker compose up -d --build api
```

Пересоздать контейнер при изменении Docker logging options:

```bash
docker compose up -d --no-build --force-recreate api
```

## Тесты

Юнит-тесты покрывают чистые доменные функции: политику классификации замечаний
чекера, нормализаторы теста и детерминированный валидатор контракта. Сеть и БД
им не нужны.

```bash
pytest
```

## Миграции базы данных

Alembic в проекте нет: схема создаётся из ORM-метаданных
(`Base.metadata.create_all`), поэтому изменения существующих таблиц
применяются вручную SQL-файлами из каталога `migrations/`.

Актуальная миграция: `migrations/001_drop_giga_file_id.sql` — удаляет колонку
`files.giga_file_id` после перехода на Timeweb AI Gateway.

**Порядок критичен.** Колонка объявлена `NOT NULL`, а новый код её больше не
заполняет, поэтому применять миграцию нужно до старта новой версии:

```bash
psql "$POSTGRES_DSN" -f migrations/001_drop_giga_file_id.sql
```

Если простой недопустим, выполните из файла сначала только шаг 1 (снятие
`NOT NULL`), затем выкатите код, и только после этого шаг 2 (удаление колонки).

## Проверка LLM-шлюза

```bash
python -m scripts.check_timeweb
```

Скрипт подтверждает наличие модели в каталоге шлюза, делает короткий
chat-запрос и батч эмбеддингов. Он же показывает, принимает ли модель
`temperature`: если нет, поставьте `TIMEWEB_SEND_TEMPERATURE=false`.

## Проверки перед деплоем

Проверить синтаксис Python без записи `.pyc`:

```bash
python -B -c "import ast, pathlib; [ast.parse(p.read_text(encoding='utf-8')) for p in pathlib.Path('src').rglob('*.py')]; print('AST OK')"
```

Проверить compose:

```bash
docker compose config --quiet
```

Проверить API:

```bash
curl -I http://127.0.0.1:7777/docs
curl http://127.0.0.1:7777/metrics
```

Проверить MongoDB:

```bash
docker compose ps mongodb
docker compose exec mongodb sh -ec 'mongosh --quiet \
  --username "$MONGO_INITDB_ROOT_USERNAME" \
  --password "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin \
  --eval "db.adminCommand(\"ping\")"'
```

## Структура проекта

```text
src/
  application/
    common/          исключения
    dto/             DTO между слоями
    interfaces/      порты приложения
    services_agents/ application wrappers над агентами
    use_cases/       бизнес-сценарии приложения
  domain/
    entities/        доменные сущности
    services/        доменные сервисы
  infrastructure/
    database/        подключения к PostgreSQL, MongoDB, S3
    http_client/     executor и HTTP-клиент
    neuro_clients/   LLM-клиенты
    notifications/   Telegram
    repositories/    реализации репозиториев
    utils/           утилиты
  presentation/
    api/             routes, dependencies, middlewares
    lifespan/        создание приложения и lifecycle
    schemas/         API schemas
```

## Стиль изменений

Рекомендуемые правила:

- не смешивать бизнес-логи и debug-логи инфраструктуры;
- не логировать токены, пароли, cookies, содержимое файлов и полные prompt bodies;
- в use cases писать события начала/успеха/отказа доступа;
- в repositories писать технические события на `DEBUG`;
- не менять доменную структуру теста без обновления `docs/executor.md`;
- не менять agent prompts без обновления `docs/agents.md`.

## Добавление нового route

Типовой порядок:

1. Добавить DTO или schema, если нужны новые данные.
2. Добавить use case в `src/application/use_cases`.
3. Добавить dependency provider в `src/presentation/api/dependencies`.
4. Добавить route в `src/presentation/api/routes`.
5. Подключить route в base router, если это новый router.
6. Добавить cache invalidation, если route меняет данные.
7. Добавить logs на уровне use case.
8. Обновить документацию, если меняется публичное поведение.

## Добавление нового репозитория

Рекомендуемый порядок:

1. Описать интерфейс в `src/application/interfaces/repositories.py`.
2. Создать реализацию в `src/infrastructure/repositories`.
3. Добавить dependency provider.
4. Использовать интерфейс в use case.
5. Логировать операции на `DEBUG`.

## Работа с агентами

При изменении генерации:

- сначала менять system message или preventive instructions;
- затем проверять JSON-agent parsing;
- затем проверять checker;
- не делать checker слишком строгим для покрытия;
- блокировать только contract/data/auth ошибки, которые ломают исполнение.

## Работа с логами

Если добавлен новый важный лог:

1. Убедиться, что он не содержит секреты.
2. Проверить, что он имеет стабильный event name.

Пример хорошего event name:

```text
test_execution_completed test_id=... owner_id=...
```

Пример плохого лога:

```text
UPDATED
{полный объект теста с токенами и response body}
```

## Частые эксплуатационные команды

Логи API:

```bash
docker compose logs --tail=100 api
```

Статус контейнеров:

```bash
docker compose ps
```

Перезапуск API:

```bash
docker compose up -d --build api
```

## Работа за nginx

API рассчитано на публикацию под `/api`:

```nginx
location /api {
    proxy_pass http://127.0.0.1:7777;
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

Готовый пример находится в:

```text
deploy/nginx/inapt.conf
```

После правки nginx на сервере:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## Перед релизом

Минимальный checklist:

- `python -B ... ast.parse` проходит;
- `docker compose config --quiet` проходит;
- `/docs` открывается;
- `/metrics` открывается;
- генерация теста не падает по таймауту раньше 15 минут;
- executor сохраняет `response_status_code` и `response`.
