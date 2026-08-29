from dataclasses import dataclass
from typing import Any

from src.domain.entities.tests import TestType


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
