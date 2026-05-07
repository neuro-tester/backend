from abc import ABC, abstractmethod
from typing import Any


class IPromptAgentService(ABC):
    @abstractmethod
    async def generate(self, prompt: str, file_ids: list[str]) -> Any:
        """Формирует первичные идеи сценариев по пользовательскому запросу."""


class IFlowControlService(ABC):
    @abstractmethod
    async def generate(self, prompt_result: Any) -> list[str]:
        """Расширяет первичные идеи сценариев в детальные потоки."""


class IScenarioAgentService(ABC):
    @abstractmethod
    async def generate(self, flow_text: str, files_raw: list[bytes | str], file_ids: list[str]) -> Any:
        """Генерирует текстовые e2e-сценарии на основе потоков и исходных файлов."""


class IJsonAgentService(ABC):
    @abstractmethod
    async def generate(self, scenario_text: str, file_ids: list[str]) -> dict[str, Any]:
        """Преобразует текст сценариев в структурированные исполняемые тестовые данные."""


class ICorrectCheckerAgentService(ABC):
    @abstractmethod
    async def check(self, prompt_result: Any, generated_test: dict[str, Any]) -> Any:
        """Проверяет сгенерированные тестовые данные на соответствие исходному замыслу."""
