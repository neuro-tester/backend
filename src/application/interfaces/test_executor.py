from abc import ABC, abstractmethod
from typing import Any


class ITestExecutor(ABC):
    @abstractmethod
    async def run(self, base_url: str, test: dict[str, Any]) -> dict[str, Any]:
        """Выполняет структурированный e2e-тест по базовому URL."""
