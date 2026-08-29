import logging

from langchain_core.messages import HumanMessage

from src.application.interfaces.agents import IScenarioAgentService
from src.application.interfaces.spec_context import ISpecContext
from src.infrastructure.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient

logger = logging.getLogger(__name__)


class ScenarioAgentService(IScenarioAgentService):
    """Сервис генерации подробных сценариев по расширенным потокам и контексту спецификации."""

    def __init__(self, agent_client: ScenarioAgentClient):
        self.agent = agent_client

    async def prompt(self, message_text: str, spec_context: ISpecContext, type_instructions: str = ""):
        """Отправляет описание потоков scenario-агенту вместе с контекстом спецификации."""
        return await self.agent.send_prompt(
            HumanMessage(content=message_text),
            spec_context,
            type_instructions=type_instructions,
        )

    async def generate(
            self,
            flow_text: str,
            spec_context: ISpecContext,
            regeneration_prompt: str | None = None,
            type_instructions: str = "",
    ):
        """Генерирует подробные сценарии."""
        logger.info(
            "scenario_agent_service_started flow_text_length=%s has_regeneration_prompt=%s",
            len(flow_text),
            regeneration_prompt is not None,
        )
        if regeneration_prompt:
            flow_text = f"{flow_text}\n\n{regeneration_prompt}"
        result = await self.prompt(flow_text, spec_context, type_instructions=type_instructions)
        result_length = len(result.content) if hasattr(result, "content") else len(str(result))
        logger.info("scenario_agent_service_completed response_length=%s", result_length)
        return result
