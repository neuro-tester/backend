import logging
import re
from collections.abc import Mapping
from typing import Any

from pydantic import json

from src.application.dto.neuro import JSONAgentStructured, Scenario, Step
from src.application.interfaces.test_executor import ITestExecutor
from src.infrastructure.http_client.base_client import HTTPClient

# PARAM_PATTERN = re.compile(r"\{([^{}]+)\}")
PARAM_PATTERN = re.compile(r"\{\{([^{}]+)\}\}|\{([^{}]+)\}")

logger = logging.getLogger(__name__)

import logging
import httpx

logger = logging.getLogger(__name__)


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
        level = logging.INFO
    elif 400 <= status < 500:
        level = logging.WARNING
    else:
        level = logging.ERROR

    # Пытаемся получить тело ответа в удобном виде
    try:
        resp_body = response.json()
        body_preview = str(resp_body)[:500]  # обрезаем для читаемости
    except Exception:
        body_preview = response.text[:500]

    # Логируем основную строку
    logger.log(
        level,
        "%s %s -> %d %s | Body: %s",
        method,
        url,
        status,
        response.reason_phrase,
        body_preview,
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

def substitute_placeholders(value: Any, shared_data: dict[str, Any]) -> Any:
    """Рекурсивно подставляет значения shared-data в переданную структуру."""
    if isinstance(value, str):
        def replacer(match: re.Match[str]) -> str:
            """Подставляет значение shared-data в найденный placeholder."""
            key = match.group(1) or match.group(2)
            if key in shared_data:
                return str(shared_data[key])
            return match.group(0)  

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

    for part in path.split("."):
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
            except json.JSONDecodeError:
                return {"_parse_error": "Invalid JSON"}
        return {"_raw_body": answer.text}
    if hasattr(answer, "model_dump"):
        return answer.model_dump()
    if hasattr(answer, "dict") and callable(answer.dict):
        return answer.dict()
    if hasattr(answer, "__dict__"):
        return vars(answer)
    return {"_unsupported_type": str(type(answer))}


class TestExecutor(ITestExecutor):
    def __init__(self):
        self.http_client = None
        self.current_shared_data: dict[str, Any] = {}
        self.scenario_results: dict[str, dict[str, Any]] = {}
        self.default_headers: dict[str, str] = {} 

    async def run_e2e(self, base_url: str, e2e_scenario: JSONAgentStructured, auth_headers: dict[str, str] | None = None):
        """Выполняет полный e2e-сценарий и возвращает результат выполнения."""
        self.http_client = HTTPClient(base_url)
        self.scenario_results.clear()
        self.default_headers = auth_headers or {}

        seen_names = set()
        unique_scenarios = []
        for scenario in e2e_scenario.scenarios:
            if scenario.scenario_name not in seen_names:
                seen_names.add(scenario.scenario_name)
                unique_scenarios.append(scenario)
            else:
                logger.warning(f"Пропущен дублирующийся сценарий: {scenario.scenario_name}")

        logger.info("Запущен сценарий")
        scenarios_results = []
        for scenario in unique_scenarios:
            result = await self.run_scenario(scenario)
            scenarios_results.append(result)
        logger.info("Завершен сценарий")
        return JSONAgentStructured(scenarios=scenarios_results)

    async def run(self, base_url: str, test: dict[str, Any], auth_headers: dict[str, str] | None = None) -> dict[str, Any]:
        """Выполняет тест по application-порту executor."""
        result = await self.run_e2e(base_url, JSONAgentStructured(**test), auth_headers=auth_headers)
        return result.model_dump()

    # async def run_scenario(self, scenario: Scenario):
    #     """Выполняет один сценарий теста с учетом зависимостей shared-data."""
    #     logger.info(f"Запуск цепочки тестов: {scenario.model_dump(exclude={'steps'})}")
    #     result_steps = []

    #     merged_shared_data = {}
    #     for dep_name in scenario.depends_on:
    #         if dep_name not in self.scenario_results:
    #             logger.warning(
    #                 f"Зависимый сценарий '{dep_name}' ещё не выполнен или отсутствует. "
    #                 f"Пропускаем его shared_data."
    #             )
    #             continue
    #         dep_data = self.scenario_results[dep_name].get("shared_data", {})
    #         merged_shared_data.update(dep_data)
    #         logger.debug(f"Добавлены данные из '{dep_name}': {dep_data}")

    #     merged_shared_data.update(scenario.shared_data)

    #     self.current_shared_data = merged_shared_data
    #     logger.debug(f"Итоговый shared_data перед запуском: {self.current_shared_data}")

    #     # self.current_shared_data = dict(scenario.shared_data)

    #     for step in scenario.steps:
    #         answer = await self.run_step(step)
    #         result_steps.append(answer)

    #     self.scenario_results[scenario.scenario_name] = {
    #         "shared_data": self.current_shared_data.copy()
    #     }
    #     logger.debug(f"Сценарий '{scenario.scenario_name}' завершён, сохранён shared_data: {self.current_shared_data}")

    #     scenario.steps = result_steps
    #     return scenario

    
    async def run_scenario(self, scenario: Scenario):
        logger.info(f"Запуск цепочки тестов: {scenario.model_dump(exclude={'steps'})}")
        result_steps = []
        merged_shared_data = {}
        
        for dep_name in scenario.depends_on:
            if dep_name in self.scenario_results:
                merged_shared_data.update(self.scenario_results[dep_name].get("shared_data", {}))
        merged_shared_data.update(scenario.shared_data)
        self.current_shared_data = merged_shared_data

        for step in scenario.steps:
            executed_step = await self.run_step(step)
            result_steps.append(executed_step)
            
        self.scenario_results[scenario.scenario_name] = {"shared_data": self.current_shared_data.copy()}
        scenario.steps = result_steps
        return scenario

    async def run_step(self, step: Step):
        logger.info(f"Запуск шага: step_order={step.step_order} purpose={step.purpose}")
        try:
            method = substitute_placeholders(step.method, self.current_shared_data)
            endpoint = substitute_placeholders(step.path, self.current_shared_data)
            params = substitute_placeholders(step.request.query_params, self.current_shared_data)
            json_payload = substitute_placeholders(step.request.body, self.current_shared_data)
            
            step_headers = substitute_placeholders(step.request.headers, self.current_shared_data)
            step_headers.update(self.default_headers)

            logger.info(f"method: {method}, endpoint: {endpoint}, params: {params}, payload: {json_payload}")
            
            answer = await self.http_client.request(
                method=method, endpoint=endpoint, params=params, json_payload=json_payload, headers=step_headers
            )

            step.status_code = str(answer.status_code)
            step.response = response_to_dict(answer)
            
            logger.info(f":::ANSWER:::\n{step.response}")
            self.extract_response_data(step, answer)
            return step
            
        except Exception as e:
            logger.error(f"ERROR IN REQUEST: {e}", exc_info=True)
            step.status_code = getattr(e, "status_code", "500")
            step.response = {"error": str(e), "trace": repr(e)}
            return step

    # async def run_step(self, step: Step):
    #     logger.info(f"Запуск шага: {step.purpose} | {step.method} {step.path}")
    #     try:
    #         method = substitute_placeholders(step.method, self.current_shared_data)
    #         endpoint = substitute_placeholders(step.path, self.current_shared_data)
    #         params = substitute_placeholders(step.request.query_params, self.current_shared_data)
    #         json_payload = substitute_placeholders(step.request.body, self.current_shared_data)
    #         headers = substitute_placeholders(step.request.headers, self.current_shared_data)

    #         logger.info(f"→ {method} {endpoint} | payload: {json_payload}")

    #         answer = await self.http_client.request(
    #             method=method,
    #             endpoint=endpoint,
    #             params=params,
    #             json_payload=json_payload,
    #             headers=headers,
    #         )

    #         self.extract_response_data(step, answer)
    #         step.response = answer
    #         return step

    #     except Exception as e:
    #         logger.error(f"ERROR IN REQUEST to {endpoint}: {e}", exc_info=True)
    #         step.response = {
    #             "error": str(e),
    #             "status_code": 0,
    #             "raw": None
    #         }
    #         return step

    def extract_response_data(self, step: Step, answer: Any) -> None:
        """Извлекает значения из ответа шага в shared-data сценария."""
        if not step.extract_to_shared_data:
            return

        answer_data = response_to_dict(answer)
        for shared_key, response_path in step.extract_to_shared_data.items():
            try:
                value = get_by_path(answer_data, response_path)
                self.current_shared_data[shared_key] = value
                logger.info(
                    f"Из ответа извлечено значение: shared_data['{shared_key}'] = {value!r}"
                )
            except Exception as e:
                logger.warning(
                    f"Не удалось извлечь '{shared_key}' по пути '{response_path}': {e}"
                )
