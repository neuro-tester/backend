from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class TestScenario:
    """Сохраненный тестовый сценарий пользователя."""

    test_id: str
    user_id: int | None
    test_name: str
    test: dict[str, Any]

    def belongs_to(self, user_id: int) -> bool:
        """Проверяет принадлежность тестового сценария пользователю."""
        return self.user_id is None or self.user_id == user_id

    @staticmethod
    def build_name(prompt: str, limit: int = 25) -> str:
        """Формирует короткое имя теста по пользовательскому запросу."""
        return prompt[: limit - 1] + "..." if len(prompt) > limit else prompt
