from dataclasses import dataclass
from typing import Any

from src.domain.entities.tests import TestType


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Правила повторов генерации.

    Собирается в DI-слое из конфига и передается в use case, а не читается из
    глобального `config` внутри цикла: так политику можно подменить в тестах,
    не трогая переменные окружения.
    """

    enabled: bool = True
    max_attempts: int = 2
    retry_on_coverage_gap: bool = False
    retry_on_empty: bool = True

    @property
    def effective_attempts(self) -> int:
        """Сколько перегенераций реально будет выполнено."""
        return self.max_attempts if self.enabled else 0

    @classmethod
    def from_config(cls, config: Any) -> "RetryPolicy":
        return cls(
            enabled=config.GENERATION_RETRY_ENABLED,
            max_attempts=config.GENERATION_MAX_RETRY_ATTEMPTS,
            retry_on_coverage_gap=config.GENERATION_RETRY_ON_COVERAGE_GAP,
            retry_on_empty=config.GENERATION_RETRY_ON_EMPTY,
        )


DEFAULT_RETRY_POLICY = RetryPolicy()


@dataclass(frozen=True, slots=True)
class GenerateTestCommand:
    user_id: int
    prompt: str
    test_type: TestType = TestType.E2E


# Историческое имя команды: роуты и use case долго знали только про e2e.
GenerateE2ETestCommand = GenerateTestCommand


@dataclass(frozen=True, slots=True)
class GeneratedTest:
    test_id: str
    test_name: str
    test: dict[str, Any]
    test_type: TestType = TestType.E2E
