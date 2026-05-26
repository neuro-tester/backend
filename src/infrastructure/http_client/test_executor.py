import logging
import re
from collections.abc import Mapping
from typing import Any

import httpx
from json import JSONDecodeError

from src.application.dto.neuro import JSONAgentStructured, Scenario, Step
from src.application.interfaces.test_executor import ITestExecutor
from src.infrastructure.http_client.base_client import HTTPClient

# PARAM_PATTERN = re.compile(r"\{([^{}]+)\}")
PARAM_PATTERN = re.compile(r"\{\{([^{}]+)\}\}|\{([^{}]+)\}")
AUTH_TOKEN_PATHS = (
    "access_token",
    "token",
    "auth_token",
    "data.access_token",
    "data.token",
    "data.auth_token",
    "tokens.access_token",
    "result.access_token",
    "result.token",
    "headers.authorization",
    "headers.x-auth-token",
)
SENSITIVE_KEYS = {"authorization", "cookie", "token", "access_token", "refresh_token", "password", "secret"}
DESCRIPTIVE_SHARED_DATA_WORDS = (
    "id ",
    "token ",
    "идентификатор",
    "токен",
    "значение",
    "описание",
    "полученн",
    "созданн",
    "авторизац",
)

logger = logging.getLogger(__name__)


def redact_sensitive(value: Any) -> Any:
    """Маскирует секреты перед логированием."""
    if isinstance(value, Mapping):
        return {
            key: "***" if str(key).lower() in SENSITIVE_KEYS else redact_sensitive(nested)
            for key, nested in value.items()
        }
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    return value


def log_response(response: httpx.Response, request_body: str = None) -> None:
    """
    Логирует запрос и ответ в зависимости от статус-кода.
    Для 2xx – INFO, для 4xx – WARNING, для 5xx – ERROR.
    """
    status = response.status_code
    method = response.request.method
    url = str(response.url)

    # Определяем уровень логирования
    if 200 <= status < 300:
        level = logging.DEBUG
    elif 400 <= status < 500:
        level = logging.WARNING
    else:
        level = logging.ERROR

    # Пытаемся получить тело ответа в удобном виде
    try:
        resp_body = response.json()
        body_preview = str(redact_sensitive(resp_body))[:500]
    except Exception:
        body_preview = response.text[:500]

    # Логируем основную строку
    logger.log(
        level,
        "target_response method=%s url=%s status=%d reason=%s body_preview=%s",
        method,
        url,
        status,
        response.reason_phrase,
        redact_sensitive(body_preview),
    )

    # При DEBUG можно вывести полные заголовки и тело запроса
    if logger.isEnabledFor(logging.DEBUG):
        logger.debug("Request headers: %s", dict(response.request.headers))
        if request_body:
            logger.debug("Request body: %s", request_body)
        logger.debug("Response headers: %s", dict(response.headers))
        if len(response.text) > 500:
            logger.debug("Full response body: %s", response.text)


# def substitute_placeholders(value: Any, shared_data: dict[str, Any]) -> Any:
#     """Рекурсивно подставляет значения shared-data в переданную структуру."""
#     if isinstance(value, str):
#         # full_match = PARAM_PATTERN.fullmatch(value.strip())
#         # if full_match:
#         #     key = full_match.group(1)
#         #     if key in shared_data:
#         #         return shared_data[key]
#         #     return value

#         def replacer(match: re.Match[str]) -> str:
#             """Подставляет значение shared-data в найденный placeholder."""
#             key = match.group(1)
#             if key in shared_data:
#                 return str(shared_data[key])
#             return match.group(0)

#         result = PARAM_PATTERN.sub(replacer, value)
#         # return result.replace("{", "").replace("}", "")

#     if isinstance(value, Mapping):
#         return {
#             k: substitute_placeholders(v, shared_data)
#             for k, v in value.items()
#         }

#     if isinstance(value, list):
#         return [substitute_placeholders(item, shared_data) for item in value]

#     if isinstance(value, tuple):
#         return tuple(substitute_placeholders(item, shared_data) for item in value)

#     return value

def _is_placeholder_metadata(value: Any) -> bool:
    if not isinstance(value, str):
        return False

    stripped = value.strip()
    if not stripped:
        return False
    if "{{" in stripped or "}}" in stripped:
        return True

    lowered = stripped.lower()
    return any(word in lowered for word in DESCRIPTIVE_SHARED_DATA_WORDS)


def _runtime_shared_data(shared_data: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in shared_data.items()
        if not _is_placeholder_metadata(value)
    }


def substitute_placeholders(value: Any, shared_data: dict[str, Any]) -> Any:
    """Рекурсивно подставляет значения shared-data в переданную структуру."""
    if isinstance(value, str):
        def replacer(match: re.Match[str]) -> str:
            """Подставляет значение shared-data в найденный placeholder."""
            key = match.group(1) or match.group(2)
            if key not in shared_data:
                logger.warning("Не найдено значение для placeholder '%s'", key)
                return match.group(0)

            resolved = shared_data[key]
            if _is_placeholder_metadata(resolved):
                logger.warning("Placeholder '%s' содержит описание вместо значения: %r", key, resolved)
                return match.group(0)
            return str(resolved)

        return PARAM_PATTERN.sub(replacer, value)

    if isinstance(value, Mapping):
        return {
            k: substitute_placeholders(v, shared_data)
            for k, v in value.items()
        }

    if isinstance(value, list):
        return [substitute_placeholders(item, shared_data) for item in value]

    if isinstance(value, tuple):
        return tuple(substitute_placeholders(item, shared_data) for item in value)

    return value


def get_by_path(data: Any, path: str) -> Any:
    """
    Получает значение из вложенной структуры по пути вида:
    - "id"
    - "data.user.id"
    - "items.0.id"
    """
    current = data

    if not path:
        return current

    normalized_path = path.removeprefix("$.").strip()
    parts = re.sub(r"\[(\d+)\]", r".\1", normalized_path).split(".")

    for part in parts:
        if not part:
            continue
        if isinstance(current, Mapping):
            if part not in current:
                raise KeyError(f"Ключ '{part}' не найден")
            current = current[part]
        elif isinstance(current, list):
            if not part.isdigit():
                raise KeyError(f"Ожидался индекс списка, получено '{part}'")
            index = int(part)
            if index >= len(current):
                raise IndexError(f"Индекс '{index}' вне диапазона списка")
            current = current[index]
        else:
            raise KeyError(f"Невозможно перейти к '{part}' в объекте типа {type(current).__name__}")

    return current


def response_to_dict(answer: Any) -> dict[str, Any]:
    if answer is None:
        return {}
    if isinstance(answer, dict):
        return answer
    if hasattr(answer, "status_code"):
        content_type = answer.headers.get("content-type", "")
        if "application/json" in content_type:
            try:
                return answer.json()
            except JSONDecodeError:
                return {"_parse_error": "Invalid JSON"}
        return {"_raw_body": answer.text}
    if hasattr(answer, "model_dump"):
        return answer.model_dump()
    if hasattr(answer, "dict") and callable(answer.dict):
        return answer.dict()
    if hasattr(answer, "__dict__"):
        return vars(answer)
    return {"_unsupported_type": str(type(answer))}


def get_response_value(answer: Any, path: str) -> Any:
    normalized_path = path.removeprefix("$.").strip()
    if normalized_path.lower().startswith("headers."):
        header_name = normalized_path.split(".", 1)[1]
        if not hasattr(answer, "headers"):
            raise KeyError("Ответ не содержит headers")
        value = answer.headers.get(header_name)
        if value is None:
            raise KeyError(f"Заголовок '{header_name}' не найден")
        return value

    return get_by_path(response_to_dict(answer), normalized_path)


def as_bearer_token(token: Any) -> str:
    token_value = str(token).strip()
    if token_value.lower().startswith("bearer "):
        return token_value
    return f"Bearer {token_value}"


# def response_to_dict(answer: Any) -> dict[str, Any]:
#     """
#     Приводит ответ клиента к словарю.
#     Поддерживает dict, pydantic model и обычные объекты с __dict__.
#     """
#     if answer is None:
#         return {}

#     if isinstance(answer, dict):
#         return answer

#     if hasattr(answer, "model_dump"):
#         return answer.model_dump()

#     if hasattr(answer, "dict") and callable(answer.dict):
#         return answer.dict()

#     if hasattr(answer, "__dict__"):
#         return vars(answer)

#     raise TypeError(f"Неподдерживаемый тип ответа: {type(answer).__name__}")

class TestExecutor(ITestExecutor):
    def __init__(self):
        self.http_client = None
        self.current_shared_data: dict[str, Any] = {}
        self.global_shared_data: dict[str, Any] = {}
        self.scenario_results: dict[str, dict[str, Any]] = {}
        self.default_headers: dict[str, str] = {} 

    async def run_e2e(self, base_url: str, e2e_scenario: JSONAgentStructured, headers: dict[str, str] | None = None):
        """Выполняет полный e2e-сценарий и возвращает результат выполнения."""
        self.http_client = HTTPClient(base_url, headers=headers)
        self.global_shared_data.clear()
        self.scenario_results.clear()
        self.default_headers = headers or {}

        logger.debug("executor_run_started base_url=%s scenarios=%s", base_url, len(e2e_scenario.scenarios))
        scenarios_results = []
        for scenario in e2e_scenario.scenarios:
            result = await self.run_scenario(scenario)
            scenarios_results.append(result)
        logger.debug("executor_run_completed scenarios=%s", len(scenarios_results))
        return JSONAgentStructured(scenarios=scenarios_results)

    async def run(self, base_url: str, test: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
        """Выполняет тест по application-порту executor."""
        result = await self.run_e2e(base_url, JSONAgentStructured(**test), headers=headers)
        return result.model_dump()

    async def run_scenario(self, scenario: Scenario):
        logger.debug("executor_scenario_started scenario=%s steps=%s", scenario.scenario_name, len(scenario.steps))
        result_steps = []
        merged_shared_data = dict(self.global_shared_data)
        
        for dep_name in scenario.depends_on:
            if dep_name in self.scenario_results:
                merged_shared_data.update(self.scenario_results[dep_name].get("shared_data", {}))
        merged_shared_data.update(_runtime_shared_data(scenario.shared_data))
        self.current_shared_data = merged_shared_data

        for step in scenario.steps:
            executed_step = await self.run_step(step)
            result_steps.append(executed_step)
            
        self.global_shared_data.update(self.current_shared_data)
        self.scenario_results[scenario.scenario_name] = {"shared_data": self.current_shared_data.copy()}
        scenario.steps = result_steps
        return scenario

    async def run_step(self, step: Step):
        logger.debug("executor_step_started step_order=%s method=%s path=%s", step.step_order, step.method, step.path)
        try:
            method = substitute_placeholders(step.method, self.current_shared_data)
            endpoint = substitute_placeholders(step.path, self.current_shared_data)
            params = substitute_placeholders(step.request.query_params, self.current_shared_data)
            json_payload = substitute_placeholders(step.request.body, self.current_shared_data)
            
            step_headers = dict(self.default_headers)
            step_headers.update(substitute_placeholders(step.request.headers, self.current_shared_data))
            step_headers = self.prepare_authorization_headers(step_headers)

            logger.debug(
                "executor_request method=%s endpoint=%s params=%s payload=%s",
                method,
                endpoint,
                redact_sensitive(params),
                redact_sensitive(json_payload),
            )
            
            answer = await self.http_client.request(
                method=method, endpoint=endpoint, params=params, json_payload=json_payload, headers=step_headers
            )

            step.response_status_code = answer.status_code
            step.response = response_to_dict(answer)
            
            logger.debug(
                "executor_response method=%s endpoint=%s status=%s body=%s",
                method,
                endpoint,
                step.response_status_code,
                redact_sensitive(step.response),
            )
            self.extract_response_data(step, answer)
            self.extract_auth_tokens(answer)
            return step
            
        except Exception as e:
            logger.error("executor_request_error step_order=%s path=%s error=%s", step.step_order, step.path, e, exc_info=True)
            step.response_status_code = getattr(e, "status_code", 500)
            step.response = {"error": str(e), "trace": repr(e)}
            return step

    def prepare_authorization_headers(self, headers: dict[str, Any]) -> dict[str, Any]:
        authorization_key = next((key for key in headers if key.lower() == "authorization"), None)
        if authorization_key is None:
            token = self.current_shared_data.get("access_token") or self.current_shared_data.get("token")
            if token:
                headers["Authorization"] = as_bearer_token(token)
            return headers

        value = headers[authorization_key]
        if not isinstance(value, str):
            return headers

        stripped = value.strip()
        if stripped and not stripped.lower().startswith(("bearer ", "basic ", "api-key ", "apikey ")):
            headers[authorization_key] = f"Bearer {stripped}"
        return headers

    def extract_auth_tokens(self, answer: Any) -> None:
        for path in AUTH_TOKEN_PATHS:
            try:
                token = get_response_value(answer, path)
            except Exception:
                continue

            if not isinstance(token, str) or not token.strip():
                continue

            token = token.strip()
            self.current_shared_data.setdefault("token", token)
            self.current_shared_data.setdefault("access_token", token)
            self.current_shared_data.setdefault("auth_token", token)
            logger.debug("executor_auth_token_extracted path=%s", path)
            return

    def extract_response_data(self, step: Step, answer: Any) -> None:
        """Извлекает значения из ответа шага в shared-data сценария."""
        if not step.extract_to_shared_data:
            return

        for shared_key, response_path in step.extract_to_shared_data.items():
            try:
                value = get_response_value(answer, response_path)
                self.current_shared_data[shared_key] = value
                logger.debug("executor_shared_data_extracted key=%s path=%s", shared_key, response_path)
            except Exception as e:
                logger.warning(
                    f"Не удалось извлечь '{shared_key}' по пути '{response_path}': {e}"
                )
