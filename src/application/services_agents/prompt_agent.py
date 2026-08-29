import logging

from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IPromptAgentService
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.prompt_agent.prompt_agent import PromptAgentClient

logger = logging.getLogger(__name__)


class PromptAgentService(IPromptAgentService):
    """Сервис первичной генерации сценариев по запросу пользователя."""

    def __init__(self, agent_client: PromptAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, test_type: TestType | None = None):
        """Отправляет пользовательский запрос промт-агенту."""
        return await self.agent.send_prompt(HumanMessage(content=message_text), test_type=test_type)

    async def generate(self, prompt: str, test_type: TestType | None = None):
        """Формирует первичные идеи сценариев."""
        logger.info("prompt_agent_service_started prompt_length=%s test_type=%s", len(prompt), test_type)
        result = await self.prompt(prompt, test_type=test_type)
        scenarios = getattr(result, "scenarios", [])
        logger.info("prompt_agent_service_completed scenarios=%s", len(scenarios or []))
        return result
