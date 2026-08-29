from src.application.use_cases.generate_test_base import BaseGenerateTestUseCase
from src.domain.entities.tests import TestType


class GenerateE2ETestUseCase(BaseGenerateTestUseCase):
    """Генерация сквозных пользовательских сценариев."""

    test_type = TestType.E2E


class GenerateUnitTestUseCase(BaseGenerateTestUseCase):
    """Генерация изолированных проверок отдельных эндпоинтов."""

    test_type = TestType.UNIT


class GenerateIntegrationTestUseCase(BaseGenerateTestUseCase):
    """Генерация связок эндпоинтов в пределах одного ресурса."""

    test_type = TestType.INTEGRATION


__all__ = [
    "GenerateE2ETestUseCase",
    "GenerateIntegrationTestUseCase",
    "GenerateUnitTestUseCase",
]
