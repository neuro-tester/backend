from abc import ABC, abstractmethod
from typing import Any

from src.application.dto.checker import TestAnalysis
from src.application.interfaces.spec_context import ISpecContext


class IPromptAgentService(ABC):
    @abstractmethod
    async def generate(self, prompt: str) -> Any:
        """Генерирует первичные идеи сценариев на основе пользовательского запроса."""


class IFlowControlService(ABC):
    @abstractmethod
    async def generate(self, prompt_result: Any) -> list[str]:
        """Расширяет запрос от промт-агента в больший набор тестовых потоков."""


class IScenarioAgentService(ABC):
    @abstractmethod
    async def generate(
        self,
        flow_text: str,
        spec_context: ISpecContext,
        regeneration_prompt: str | None = None,
        type_instructions: str = "",
    ) -> Any:
        """Генерирует текстовые сценарии по расширенным потокам и контексту спецификации."""


class IJsonAgentService(ABC):
    @abstractmethod
    async def generate(self, scenario_text: str) -> dict[str, Any]:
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
        spec_text: str = "",
    ) -> TestAnalysis:
        """Анализирует результат общего тестирования."""
