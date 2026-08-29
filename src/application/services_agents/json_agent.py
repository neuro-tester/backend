import logging

from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IJsonAgentService
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.json_agent.json_agent import JsonAgentClient

logger = logging.getLogger(__name__)


class JsonAgentService(IJsonAgentService):
    """Сервис преобразования текстовых сценариев в структурированный JSON-формат, пригодный для автоматического исполнения тестов."""

    def __init__(self, agent_client: JsonAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, test_type: TestType | None = None):
        """Отправляет текст сценария json-агенту."""
        return await self.agent.send_prompt(HumanMessage(content=message_text), test_type=test_type)

    async def generate(self, scenario_text: str, test_type: TestType | None = None):
        """Генерирует структурированные тестовые данные."""
        logger.info(
            "json_agent_service_started scenario_text_length=%s test_type=%s",
            len(scenario_text),
            test_type,
        )
        result = await self.prompt(scenario_text, test_type=test_type)
        dumped = result.model_dump() if hasattr(result, "model_dump") else result
        scenarios_count = len(dumped.get("scenarios", [])) if isinstance(dumped, dict) else 0
        logger.info("json_agent_service_completed scenarios=%s", scenarios_count)
        return dumped
