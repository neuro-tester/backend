from abc import ABC, abstractmethod
from typing import Any

from src.application.dto.checker import TestAnalysis

class IPromptAgentService(ABC):
    @abstractmethod
    async def generate(self, prompt: str, file_ids: list[str]) -> Any:
        """Генерирует первичные идеи сценариев на основе пользовательского запроса и прикрепленных файлов."""


class IFlowControlService(ABC):
    @abstractmethod
    async def generate(self, prompt_result: Any) -> list[str]:
        """Расширяет запрос от промт-агента в больший набор тестовых потоков."""


class IScenarioAgentService(ABC):
    @abstractmethod
    async def generate(self, flow_text: str, files_raw: list[bytes | str], file_ids: list[str], regeneration_prompt: str | None = None) -> Any:
        """Генерирует текстовые e2e-сценарии на основе результата от промт-агента и расширенных потоков, с учетом прикрепленных файлов."""


class IJsonAgentService(ABC):
    @abstractmethod
    async def generate(self, scenario_text: str, file_ids: list[str]) -> dict[str, Any]:
        """Преобразует текст сценариев в структурированные json-данные."""


class ICorrectCheckerAgentService(ABC):
    @abstractmethod
    async def check(self, prompt_result: Any, generated_test: dict[str, Any]) -> Any:
        """Проверяет сгенерированные тестовые данные между выводом результатов промт- и json-агентов на соответствие исходному замыслу."""

class IResultCheckerAgentService(ABC):
    @abstractmethod
    async def analyze(
        self,
        extended_spec: str,
        scenarios_json: dict,
        execution_results: dict,
        file_ids: list[str] | None = None,
    ) -> TestAnalysis:
         """Анализиует результат общего тестирования"""
