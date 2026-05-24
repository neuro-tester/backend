from src.application.common.exceptions import NotFoundError, PermissionDeniedError
from src.application.dto.tests import ExecuteTestCommand, SavedTest
from src.application.interfaces.repositories import ITestsRepository
from src.application.interfaces.test_executor import ITestExecutor
from src.domain.entities.tests import TestScenario


class ExecuteE2ETestUseCase:
    def __init__(self, tests: ITestsRepository, executor: ITestExecutor):
        self.tests = tests
        self.executor = executor

    async def execute(self, command: ExecuteTestCommand) -> SavedTest:
        """
        Запускает сохраненный e2e-тест и сохраняет результат выполнения.

        Args:
            command: Команда с идентификатором пользователя, теста и базовым URL целевого API.

        Returns:
            Обновленный сохраненный тест с результатами выполнения сценариев.
        """
        saved_test = await self.tests.get(command.test_id)
        if not saved_test:
            raise NotFoundError("Test not found")

        test_entity = TestScenario(
            test_id=saved_test.test_id,
            user_id=saved_test.user_id,
            test_name=saved_test.test_name,
            test=saved_test.test,
        )
        if not command.is_admin and not test_entity.belongs_to(command.user_id):
            raise PermissionDeniedError("Нет доступа к тестовому сценарию")

        execution_result = await self.executor.run(command.base_url, saved_test.test)
        await self.tests.update_execution_result(command.test_id, execution_result)

        updated_test = await self.tests.get(command.test_id)
        if not updated_test:
            raise NotFoundError("Test not found")
        return updated_test
