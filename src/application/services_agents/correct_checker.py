import json
import logging
from typing import Any

from src.application.interfaces.agents import ICorrectCheckerAgentService
from src.domain.entities.tests import TestType
from src.infrastructure.neuro_clients.correct_checker.correct_checker import CorrectCheckerAgent

logger = logging.getLogger(__name__)


class CorrectCheckerAgentService(ICorrectCheckerAgentService):
    """Сервис проверки соответствия сгенерированных тестов исходному замыслу, на основе сравнения вывода промт- и json-агентов."""

    def __init__(self, agent_client: CorrectCheckerAgent):
        self.agent = agent_client

    async def prompt(
        self,
        planned_message_text: str,
        generated_message_text: str,
        test_type: TestType | None = None,
    ):
        """Отправляет результаты от промт- и json-агентов correct-checker агенту для сравнения и оценки соответствия."""
        result = await self.agent.send_prompt(
            planned_message_text,
            generated_message_text,
            test_type=test_type,
        )
        return result

    async def check(
        self,
        prompt_result: Any,
        generated_test: dict[str, Any],
        test_type: TestType | None = None,
    ):
        """Проверяет сгенерированные тестовые данные."""
        result = await self.prompt(str(prompt_result), str(generated_test), test_type=test_type)
        content = getattr(result, "content", result)
        if isinstance(content, dict):
            return content
        if not isinstance(content, str):
            return result

        raw_content = content.strip()
        if raw_content.startswith("```json"):
            raw_content = raw_content.split("```json", 1)[1].split("```", 1)[0].strip()
        elif raw_content.startswith("```"):
            raw_content = raw_content.split("```", 1)[1].split("```", 1)[0].strip()

        try:
            return json.loads(raw_content)
        except json.JSONDecodeError:
            logger.warning("Correct checker returned non-JSON response: %s", raw_content[:500])
            return result
