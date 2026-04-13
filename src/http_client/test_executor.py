import logging

from src.http_client.base_client import HTTPClient
from src.schemas.neuro_schemas.json_agent_structed import JSONAgentStructured, Scenario, Step

logger = logging.getLogger(__name__)


class TestExecutor:
    def __init__(self):
        self.http_client = None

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
        for step in scenario.steps:
            answer = await self.run_step(step)
            logger.info(f"ANSWER:\n{answer.__dict__}")
            answers_array.append(answer)
        return answers_array

    async def run_step(self, step: Step):
        logger.info(f"Запуск шага: {step}")
        query_params = {a.parameter_name: a.parameter_value for a in step.request.query_params}
        try:
            answer = await self.http_client.request(
                method=step.method,
                endpoint=step.path,
                params=query_params,
                json_payload=step.request.body,
                headers=step.request.headers,
            )
            return answer
        except Exception as e:
            logger.warning(f"ERROR IN REQUEST:\n{e}")