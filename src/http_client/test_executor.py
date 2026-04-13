import logging
import re
from collections.abc import Mapping
from typing import Any

from src.http_client.base_client import HTTPClient
from src.schemas.neuro_schemas.json_agent_structed import JSONAgentStructured, Scenario, Step

PARAM_PATTERN = re.compile(r"\{([^{}]+)\}")

logger = logging.getLogger(__name__)


def substitute_placeholders(value: Any, shared_data: dict[str, Any]) -> Any:
    if isinstance(value, str):
        full_match = PARAM_PATTERN.fullmatch(value.strip())
        if full_match:
            key = full_match.group(1)
            if key in shared_data:
                return shared_data[key]
            return value

        def replacer(match: re.Match[str]) -> str:
            key = match.group(1)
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


def response_to_dict(answer: Any) -> dict[str, Any]:
    """
    Приводит ответ клиента к словарю.
    Поддерживает dict, pydantic model и обычные объекты с __dict__.
    """
    if answer is None:
        return {}

    if isinstance(answer, dict):
        return answer

    if hasattr(answer, "model_dump"):
        return answer.model_dump()

    if hasattr(answer, "dict") and callable(answer.dict):
        return answer.dict()

    if hasattr(answer, "__dict__"):
        return vars(answer)

    raise TypeError(f"Неподдерживаемый тип ответа: {type(answer).__name__}")


class TestExecutor:
    def __init__(self):
        self.http_client = None
        self.current_shared_data: dict[str, Any] = {}

    async def run_e2e(self, base_url: str, e2e_scenario: JSONAgentStructured):
        self.http_client = HTTPClient(base_url)

        logger.info("Запущен сценарий")
        scenarios_results = []
        for scenario in e2e_scenario.scenarios:
            result = await self.run_scenario(scenario)
            scenarios_results.append(result)
        return scenarios_results

    async def run_scenario(self, scenario: Scenario):
        logger.info(f"Запуск цепочки тестов: {scenario.model_dump(exclude={'steps'})}")
        answers_array = []

        self.current_shared_data = dict(scenario.shared_data)

        for step in scenario.steps:
            answer = await self.run_step(step)
            logger.info(f"ANSWER:\n{answer.__dict__ if hasattr(answer, '__dict__') else answer}")
            answers_array.append(answer)

        return answers_array

    async def run_step(self, step: Step):
        logger.info(f"Запуск шага: {step}")
        try:
            method = substitute_placeholders(step.method, self.current_shared_data)
            endpoint = substitute_placeholders(step.path, self.current_shared_data)
            params = substitute_placeholders(step.request.query_params, self.current_shared_data)
            json_payload = substitute_placeholders(step.request.body, self.current_shared_data)
            headers = substitute_placeholders(step.request.headers, self.current_shared_data)

            logger.info(f"method: {method}, endpoint: {endpoint}, params: {params}, json_payload: {json_payload}")

            answer = await self.http_client.request(
                method=method,
                endpoint=endpoint,
                params=params,
                json_payload=json_payload,
                headers=headers,
            )

            self.extract_response_data(step, answer)

            return answer

        except Exception as e:
            logger.warning(f"ERROR IN REQUEST:\n{e}")
            raise

    def extract_response_data(self, step: Step, answer: Any) -> None:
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