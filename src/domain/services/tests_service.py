from typing import Any

from src.application.dto.tests import CreateTestData, SavedTest
from src.infrastructure.repositories.tests_repository import TestsRepository


class TestsService:
    """Сервис управления сохраненными тестовыми сценариями."""

    def __init__(self, repository: TestsRepository):
        self.repository = repository

    async def create_test(self, test_data: CreateTestData) -> SavedTest:
        """
        Создает тестовый сценарий для пользователя.

        Args:
            test_data: Данные пользователя, названия и тела теста.

        Returns:
            Созданный сохраненный тестовый сценарий.
        """
        return await self.repository.create(test_data)

    async def get_by_user(self, user_id: int) -> list[SavedTest]:
        """
        Возвращает тестовые сценарии пользователя.

        Args:
            user_id: Идентификатор пользователя.

        Returns:
            Список сохраненных тестовых сценариев пользователя.
        """
        return await self.repository.get_by_user(user_id)

    async def get_by_id(self, test_id: str) -> SavedTest | None:
        """
        Возвращает тестовый сценарий по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.

        Returns:
            Найденный тестовый сценарий или None, если он отсутствует.
        """
        return await self.repository.get(test_id)

    async def update_by_id(self, test_id: str, test: dict[str, Any]) -> SavedTest | None:
        """
        Обновляет тело тестового сценария по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.
            test: Новая структура e2e-теста.

        Returns:
            Обновленный тестовый сценарий или None, если он не найден.
        """
        return await self.repository.update(test_id, test)

    async def rename_by_id(self, test_id: str, test_name: str) -> SavedTest | None:
        """
        Переименовывает тестовый сценарий по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.
            test_name: Новое название теста.

        Returns:
            Тестовый сценарий с обновленным названием или None, если он не найден.
        """
        return await self.repository.rename(test_id, test_name)

    async def delete_by_id(self, test_id: str) -> SavedTest | None:
        """
        Удаляет тестовый сценарий по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.

        Returns:
            Удаленный тестовый сценарий или None, если он не найден.
        """
        return await self.repository.delete(test_id)
