from abc import ABC, abstractmethod
from typing import Any


class ITestExecutor(ABC):
    @abstractmethod
    async def run(self, base_url: str, test: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
        """Выполняет структурированный e2e-тест по базовому URL."""
