from typing import Any

from src.application.common.exceptions import NotFoundError
from src.application.dto.tests import CreateTestData, SavedTest
from src.application.interfaces.repositories import ITestsRepository


class CreateTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_data: CreateTestData) -> SavedTest:
        return await self.tests.create(test_data)


class GetUserTestsUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, user_id: int) -> list[SavedTest]:
        return await self.tests.get_by_user_id(user_id)


class GetTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_id: str) -> SavedTest | None:
        test = await self.tests.get(test_id)
        if not test:
            raise NotFoundError("Test not found")
        return test


class UpdateTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_id: str, test: dict[str, Any]) -> SavedTest:
        updated_test = await self.tests.update(test_id, test)
        if not updated_test:
            raise NotFoundError("Test not found")
        return updated_test


class DeleteTestUseCase:
    def __init__(self, tests: ITestsRepository):
        self.tests = tests

    async def execute(self, test_id: str) -> SavedTest | None:
        deleted_test = await self.tests.delete(test_id)
        if not deleted_test:
            raise NotFoundError("Test not found")
        return deleted_test
