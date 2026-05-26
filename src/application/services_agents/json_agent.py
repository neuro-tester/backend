import logging

from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IJsonAgentService
from src.infrastructure.neuro_clients.json_agent.json_agent import JsonAgentClient

logger = logging.getLogger(__name__)


class JsonAgentService(IJsonAgentService):
    """Сервис преобразования текстовых сценариев в структурированный JSON-формат, пригодный для автоматического исполнения тестов."""

    def __init__(self, agent_client: JsonAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, giga_ids: list[str]):
        """Отправляет текст сценария json-агенту с прикрепленными файлами."""
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={'attachments': giga_ids}
        )
        result = await self.agent.send_prompt(human_message)
        return result

    async def generate(self, scenario_text: str, file_ids: list[str]):
        """Генерирует структурированные тестовые данные."""
        logger.info("json_agent_service_started scenario_text_length=%s attachments=%s", len(scenario_text), len(file_ids))
        result = await self.prompt(scenario_text, file_ids)
        dumped = result.model_dump() if hasattr(result, "model_dump") else result
        scenarios_count = len(dumped.get("scenarios", [])) if isinstance(dumped, dict) else 0
        logger.info("json_agent_service_completed scenarios=%s", scenarios_count)
        return dumped
