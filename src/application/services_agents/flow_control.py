import logging

from src.application.interfaces.agents import IFlowControlService

logger = logging.getLogger(__name__)


class FlowControlService(IFlowControlService):
    """Сервис расширения первичных сценариев в отдельные тестовые потоки."""

    def __init__(self, flow_control):
        self.flow_control = flow_control

    async def generate_flows(self, user_request):
        """Генерирует расширенные потоки на основе первичного результата агента."""
        return await self.flow_control.expanded_flows(user_request)

    async def generate(self, prompt_result):
        """Генерирует расширенные потоки."""
        logger.info("flow_control_service_started prompt_type=%s", type(prompt_result).__name__)
        flows = await self.generate_flows(prompt_result)
        logger.info("flow_control_service_completed flows=%s", len(flows))
        return flows
