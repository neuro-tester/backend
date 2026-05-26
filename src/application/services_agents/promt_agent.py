import logging

from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IPromptAgentService
from src.infrastructure.neuro_clients.promt_agent.prompt_agent import PromptAgentClient

logger = logging.getLogger(__name__)


class PromptAgentService(IPromptAgentService):
    """Сервис первичной генерации сценариев по запросу пользователя."""

    def __init__(self, agent_client: PromptAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, giga_ids: list[str]):
        """Отправляет пользовательский запрос промт-агенту с прикрепленными файлами."""
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={'attachments': giga_ids}
        )
        result = await self.agent.send_prompt(human_message)
        return result

    async def generate(self, prompt: str, file_ids: list[str]):
        """Формирует первичные идеи сценариев."""
        logger.info("prompt_agent_service_started prompt_length=%s attachments=%s", len(prompt), len(file_ids))
        result = await self.prompt(prompt, file_ids)
        scenarios = getattr(result, "scenarios", [])
        logger.info("prompt_agent_service_completed scenarios=%s", len(scenarios or []))
        return result
