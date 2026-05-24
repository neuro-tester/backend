from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IScenarioAgentService
from src.infrastructure.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient


class ScenarioAgentService(IScenarioAgentService):
    """Сервис генерации подробных e2e-сценариев по результатам от промт-агента и расширенных потоков, с учетом прикрепленных файлов."""

    def __init__(self, agent_client: ScenarioAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, files: list, giga_ids: list[str]):
        """Отправляет описание потоков scenario-агенту вместе с исходными файлами."""
        human_message = HumanMessage(
            content=message_text,
            additional_kwargs={'attachments': giga_ids}
        )
        result = await self.agent.send_prompt(human_message, files)
        return result

    async def generate(self, flow_text: str, files_raw: list[bytes | str], file_ids: list[str], regeneration_prompt: str | None = None) -> str:
        """Генерирует подробные сценарии."""
        if regeneration_prompt:
            flow_text = f"{flow_text}\n\n{regeneration_prompt}"
        return await self.prompt(flow_text, files_raw, file_ids)
