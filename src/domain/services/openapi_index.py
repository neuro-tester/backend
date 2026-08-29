"""Разбор OpenAPI-спецификации в плоский список операций.

Чистый модуль без LLM и без I/O: используется и ретривером (для построения
векторного индекса), и детерминированным валидатором контракта.
"""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
PATH_PARAM_PATTERN = re.compile(r"\{([^{}]+)\}")


def resolve_ref(document: dict[str, Any], value: Any, _depth: int = 0) -> Any:
    """Разворачивает локальные OpenAPI $ref, чтобы агент видел поля схемы."""
    if _depth > 20:
        return value

    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/"):
            current: Any = document
            for part in ref.lstrip("#/").split("/"):
                if not isinstance(current, dict):
                    return value
                current = current.get(part)
                if current is None:
                    return value
            return resolve_ref(document, current, _depth + 1)
        return {key: resolve_ref(document, nested, _depth + 1) for key, nested in value.items()}

    if isinstance(value, list):
        return [resolve_ref(document, item, _depth + 1) for item in value]

    return value


@dataclass(frozen=True, slots=True)
class Operation:
    """Одна операция OpenAPI, развернутая до конкретных схем."""

    path: str
    method: str
    operation_id: str = ""
    summary: str = ""
    description: str = ""
    parameters: list[Any] = field(default_factory=list)
    request_body: dict[str, Any] = field(default_factory=dict)
    responses: dict[str, Any] = field(default_factory=dict)

    @property
    def key(self) -> tuple[str, str]:
        return self.method, self.path

    def as_document(self) -> dict[str, Any]:
        """Представление операции для векторного индекса."""
        return {
            "path": self.path,
            "method": self.method,
            "operation_id": self.operation_id,
            "summary": self.summary,
            "description": self.description,
            "parameters": self.parameters,
            "requestBody": self.request_body,
            "responses": self.responses,
        }

    def required_body_fields(self) -> set[str]:
        """Обязательные поля JSON request body по схеме операции."""
        content = self.request_body.get("content")
        if not isinstance(content, dict):
            return set()

        for media_type, media in content.items():
            if "json" not in str(media_type).lower() or not isinstance(media, dict):
                continue
            schema = media.get("schema")
            if not isinstance(schema, dict):
                continue
            required = schema.get("required")
            if isinstance(required, list):
                return {str(item) for item in required}
        return set()

    def has_request_body(self) -> bool:
        content = self.request_body.get("content")
        return isinstance(content, dict) and bool(content)

    def path_parameter_names(self) -> set[str]:
        return {match.strip() for match in PATH_PARAM_PATTERN.findall(self.path)}


def _path_template_pattern(path: str) -> re.Pattern[str]:
    """Компилирует /users/{id} в регулярку, матчащую /users/42 и /users/{{user_id}}."""
    parts = PATH_PARAM_PATTERN.split(path)
    # split по паттерну с одной группой чередует литералы и имена параметров.
    body = "".join(re.escape(part) if index % 2 == 0 else r"[^/]+" for index, part in enumerate(parts))
    return re.compile(f"^{body}$")


class OpenApiIndex:
    """Плоский индекс операций по (METHOD, path)."""

    def __init__(self, operations: list[Operation]):
        self.operations = operations
        self._by_key = {operation.key: operation for operation in operations}
        # Шаблоны путей с параметрами: /users/{id} должен матчиться на /users/42.
        self._templates = [
            (operation, _path_template_pattern(operation.path))
            for operation in operations
            if "{" in operation.path
        ]

    def __len__(self) -> int:
        return len(self.operations)

    def find(self, method: str, path: str) -> Operation | None:
        """Возвращает операцию по методу и пути, учитывая path-параметры."""
        if not isinstance(method, str) or not isinstance(path, str):
            return None

        normalized_method = method.strip().upper()
        normalized_path = path.strip().split("?", 1)[0].rstrip("/") or "/"

        for candidate in (path.strip(), normalized_path):
            operation = self._by_key.get((normalized_method, candidate))
            if operation:
                return operation

        for operation, pattern in self._templates:
            if operation.method != normalized_method:
                continue
            if pattern.match(path.strip()) or pattern.match(normalized_path):
                return operation
        return None

    def known_targets(self) -> list[str]:
        return [f"{operation.method} {operation.path}" for operation in self.operations]


def parse_operations(document: dict[str, Any]) -> list[Operation]:
    """Извлекает операции из одного разобранного OpenAPI-документа."""
    operations: list[Operation] = []
    paths = document.get("paths")
    if not isinstance(paths, dict):
        return operations

    for path, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method, details in methods.items():
            if str(method).lower() not in HTTP_METHODS or not isinstance(details, dict):
                continue
            operations.append(
                Operation(
                    path=str(path),
                    method=str(method).upper(),
                    operation_id=details.get("operationId", "") or "",
                    summary=details.get("summary", "") or "",
                    description=details.get("description", "") or "",
                    parameters=resolve_ref(document, details.get("parameters", [])),
                    request_body=resolve_ref(document, details.get("requestBody", {})) or {},
                    responses=resolve_ref(document, details.get("responses", {})) or {},
                )
            )
    return operations


def build_index(files: list[bytes | str]) -> OpenApiIndex:
    """Собирает индекс операций из сырого содержимого файлов спецификации.

    Нечитаемые файлы пропускаются: одна битая спека не должна ронять генерацию.
    """
    operations: list[Operation] = []
    for raw in files:
        try:
            document = json.loads(raw)
        except (TypeError, ValueError) as error:
            logger.warning("openapi_parse_failed error=%s", error)
            continue
        if isinstance(document, dict):
            operations.extend(parse_operations(document))

    logger.debug("openapi_index_built files=%s operations=%s", len(files), len(operations))
    return OpenApiIndex(operations)


__all__ = ["HTTP_METHODS", "OpenApiIndex", "Operation", "build_index", "parse_operations", "resolve_ref"]
