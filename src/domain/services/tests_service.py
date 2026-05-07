from typing import Any

from src.application.dto.tests import CreateTestData, SavedTest
from src.infrastructure.repositories.tests_repository import TestsRepository


class TestsService:
    """Сервис управления сохраненными тестовыми сценариями."""

    def __init__(self, repository: TestsRepository):
        self.repository = repository

    async def create_test(self, test_data: CreateTestData) -> SavedTest:
        """Создает тестовый сценарий для пользователя."""
        return await self.repository.create(test_data)

    async def get_by_user(self, user_id: int) -> list[SavedTest]:
        """Возвращает тестовые сценарии пользователя."""
        return await self.repository.get_by_user(user_id)

    async def get_by_id(self, test_id: str) -> SavedTest | None:
        """Возвращает тестовый сценарий по идентификатору."""
        return await self.repository.get(test_id)

    async def update_by_id(self, test_id: str, test: dict[str, Any]) -> SavedTest | None:
        """Обновляет тестовый сценарий по идентификатору."""
        return await self.repository.update(test_id, test)

    async def delete_by_id(self, test_id: str) -> SavedTest | None:
        """Удаляет тестовый сценарий по идентификатору."""
        return await self.repository.delete(test_id)
