import logging
from typing import Any

from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.dto.tests import CreateTestData, SavedTest
from src.application.interfaces.repositories import ITestsRepository
from src.domain.entities.tests import TestScenario

logger = logging.getLogger(__name__)


class CreateTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_data: CreateTestData) -> SavedTest:
        """
        Создает сохраненный тест пользователя.

        Args:
            test_data: Данные пользователя, названия и тела теста.

        Returns:
            Созданный сохраненный тест.
        """
        scenarios_count = len(test_data.test.get("scenarios", [])) if isinstance(test_data.test, dict) else 0
        logger.info(
            "test_create_started user_id=%s test_name=%s scenarios=%s",
            test_data.user_id,
            test_data.test_name,
            scenarios_count,
        )
        created = await self.tests.create(test_data)
        logger.info("test_create_completed user_id=%s test_id=%s", test_data.user_id, created.test_id)
        return created


class GetUserTestsUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, user_id: int, requester_id: int, is_admin: bool = False) -> list[SavedTest]:
        """
        Возвращает все сохраненные тесты пользователя.

        Args:
            user_id: Идентификатор пользователя.
            requester_id: Идентификатор пользователя, выполняющего операцию.
            is_admin: Признак административного доступа.

        Returns:
            Список сохраненных тестов пользователя.
        """
        if not is_admin and user_id != requester_id:
            logger.warning("tests_list_denied user_id=%s requester_id=%s", user_id, requester_id)
            raise PermissionDeniedError("Нет доступа к тестовым сценариям пользователя")
        tests = await self.tests.get_by_user_id(user_id)
        logger.info("tests_list_completed user_id=%s requester_id=%s count=%s", user_id, requester_id, len(tests))
        return tests


class GetTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_id: str, requester_id: int, is_admin: bool = False) -> SavedTest | None:
        """
        Возвращает сохраненный тест по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.
            requester_id: Идентификатор пользователя, выполняющего операцию.
            is_admin: Признак административного доступа.

        Returns:
            Найденный сохраненный тест.
        """
        test = await self.tests.get(test_id)
        if not test:
            logger.info("test_get_not_found test_id=%s requester_id=%s", test_id, requester_id)
            raise NotFoundError("Test not found")
        if not is_admin and test.user_id != requester_id:
            logger.warning("test_get_denied test_id=%s owner_id=%s requester_id=%s", test_id, test.user_id, requester_id)
            raise PermissionDeniedError("Нет доступа к тестовому сценарию")
        logger.info("test_get_completed test_id=%s requester_id=%s", test_id, requester_id)
        return test


class UpdateTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, user_id: int, test_id: str, test: dict[str, Any], is_admin: bool = False) -> SavedTest:
        """
        Обновляет структуру сохраненного теста.

        Args:
            user_id: Идентификатор владельца теста.
            test_id: Строковый идентификатор теста.
            test: Новое тело e2e-теста.
            is_admin: Признак административного доступа.

        Returns:
            Обновленный сохраненный тест.
        """
        saved_test = await self.tests.get(test_id)
        if not saved_test:
            logger.info("test_update_not_found test_id=%s requester_id=%s", test_id, user_id)
            raise NotFoundError("Test not found")

        test_entity = TestScenario(
            test_id=saved_test.test_id,
            user_id=saved_test.user_id,
            test_name=saved_test.test_name,
            test=saved_test.test,
            test_type=saved_test.test_type,
        )
        if not is_admin and not test_entity.belongs_to(user_id):
            logger.warning("test_update_denied test_id=%s owner_id=%s requester_id=%s", test_id, saved_test.user_id, user_id)
            raise PermissionDeniedError("Нет доступа к тестовому сценарию")

        scenarios_count = len(test.get("scenarios", [])) if isinstance(test, dict) else 0
        logger.info("test_update_started test_id=%s requester_id=%s scenarios=%s", test_id, user_id, scenarios_count)
        updated_test = await self.tests.update(test_id, test)
        if not updated_test:
            logger.info("test_update_not_found_after_write test_id=%s requester_id=%s", test_id, user_id)
            raise NotFoundError("Test not found")
        logger.info("test_update_completed test_id=%s requester_id=%s", test_id, user_id)
        return updated_test


class RenameTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_id: str, test_name: str, requester_id: int, is_admin: bool = False) -> SavedTest:
        """
        Переименовывает сохраненный тест.

        Args:
            test_id: Строковый идентификатор теста.
            test_name: Новое название теста.
            requester_id: Идентификатор пользователя, выполняющего операцию.
            is_admin: Признак административного доступа.

        Returns:
            Сохраненный тест с обновленным названием.
        """
        saved_test = await self.tests.get(test_id)
        if not saved_test:
            logger.info("test_rename_not_found test_id=%s requester_id=%s", test_id, requester_id)
            raise NotFoundError("Test not found")
        if not is_admin and saved_test.user_id != requester_id:
            logger.warning("test_rename_denied test_id=%s owner_id=%s requester_id=%s", test_id, saved_test.user_id, requester_id)
            raise PermissionDeniedError("Нет доступа к тестовому сценарию")

        logger.info("test_rename_started test_id=%s requester_id=%s", test_id, requester_id)
        renamed_test = await self.tests.rename(test_id, test_name)
        if not renamed_test:
            logger.info("test_rename_not_found_after_write test_id=%s requester_id=%s", test_id, requester_id)
            raise NotFoundError("Test not found")
        logger.info("test_rename_completed test_id=%s requester_id=%s", test_id, requester_id)
        return renamed_test


class DeleteTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_id: str, requester_id: int, is_admin: bool = False) -> SavedTest | None:
        """
        Удаляет сохраненный тест по идентификатору.

        Args:
            test_id: Строковый идентификатор теста.
            requester_id: Идентификатор пользователя, выполняющего операцию.
            is_admin: Признак административного доступа.

        Returns:
            Удаленный сохраненный тест.
        """
        saved_test = await self.tests.get(test_id)
        if not saved_test:
            logger.info("test_delete_not_found test_id=%s requester_id=%s", test_id, requester_id)
            raise NotFoundError("Test not found")
        if not is_admin and saved_test.user_id != requester_id:
            logger.warning("test_delete_denied test_id=%s owner_id=%s requester_id=%s", test_id, saved_test.user_id, requester_id)
            raise PermissionDeniedError("Нет доступа к тестовому сценарию")

        logger.info("test_delete_started test_id=%s requester_id=%s", test_id, requester_id)
        deleted_test = await self.tests.delete(test_id)
        if not deleted_test:
            logger.info("test_delete_not_found_after_write test_id=%s requester_id=%s", test_id, requester_id)
            raise NotFoundError("Test not found")
        logger.info("test_delete_completed test_id=%s requester_id=%s", test_id, requester_id)
        return deleted_test
