from src.application.interfaces.agents import IFlowControlService


class FlowControlService(IFlowControlService):
    """Сервис расширения первичных сценариев в отдельные тестовые потоки."""

    def __init__(self, flow_control):
        self.flow_control = flow_control

    async def generate_flows(self, user_request):
        """Генерирует расширенные потоки на основе первичного результата агента."""
        return await self.flow_control.expanded_flows(user_request)

    async def generate(self, prompt_result):
        """Генерирует расширенные потоки."""
        return await self.generate_flows(prompt_result)
