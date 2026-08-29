import logging

from src.application.interfaces.agents import IFlowControlService
from src.domain.entities.tests import TestType

logger = logging.getLogger(__name__)


class FlowControlService(IFlowControlService):
    """Сервис расширения первичных сценариев в отдельные тестовые потоки."""

    def __init__(self, flow_control):
        self.flow_control = flow_control

    async def generate_flows(self, user_request, test_type: TestType | None = None):
        """Генерирует расширенные потоки на основе первичного результата агента."""
        return await self.flow_control.expanded_flows(user_request, test_type=test_type)

    async def generate(self, prompt_result, test_type: TestType | None = None):
        """Генерирует расширенные потоки."""
        logger.info(
            "flow_control_service_started prompt_type=%s test_type=%s",
            type(prompt_result).__name__,
            test_type,
        )
        flows = await self.generate_flows(prompt_result, test_type=test_type)
        logger.info("flow_control_service_completed flows=%s", len(flows))
        return flows
