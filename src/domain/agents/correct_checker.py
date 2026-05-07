from typing import Any

from src.application.interfaces.agents import ICorrectCheckerAgentService
from src.infrastructure.neuro_clients.correct_checker.correct_checker import CorrectCheckerAgent


class CorrectCheckerAgentService(ICorrectCheckerAgentService):
    """Сервис проверки соответствия сгенерированного теста исходному плану."""

    def __init__(self, agent_client: CorrectCheckerAgent):
        self.agent = agent_client

    async def prompt(self, planned_message_text: str, generated_message_text: str):
        """Проверяет сгенерированный результат относительно исходного плана."""
        result = await self.agent.send_prompt(planned_message_text, generated_message_text)
        return result

    async def check(self, prompt_result: Any, generated_test: dict[str, Any]):
        """Проверяет сгенерированные тестовые данные."""
        return await self.prompt(str(prompt_result), str(generated_test))
