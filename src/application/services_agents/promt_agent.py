import logging

from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IPromptAgentService
from src.infrastructure.neuro_clients.promt_agent.prompt_agent import PromptAgentClient

logger = logging.getLogger(__name__)


class PromptAgentService(IPromptAgentService):
    """Сервис первичной генерации сценариев по запросу пользователя."""

    def __init__(self, agent_client: PromptAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str):
        """Отправляет пользовательский запрос промт-агенту."""
        return await self.agent.send_prompt(HumanMessage(content=message_text))

    async def generate(self, prompt: str):
        """Формирует первичные идеи сценариев."""
        logger.info("prompt_agent_service_started prompt_length=%s", len(prompt))
        result = await self.prompt(prompt)
        scenarios = getattr(result, "scenarios", [])
        logger.info("prompt_agent_service_completed scenarios=%s", len(scenarios or []))
        return result
