import logging

from src.application.common.exceptions import ApplicationError, NotFoundError, PermissionDeniedError
from src.application.dto.tests import ExecuteTestCommand, SavedTest
from src.application.interfaces.repositories import ITestsRepository, IWorkspacesRepository
from src.application.interfaces.test_executor import ITestExecutor
from src.domain.entities.tests import TestScenario
from src.infrastructure.http_client.ssrf_guard import UnsafeTargetError, validate_target_url

logger = logging.getLogger(__name__)


class ExecuteTestUseCase:
    """Запуск сохраненного теста любого вида против целевого API пользователя."""

    def __init__(self, tests: ITestsRepository, workspaces: IWorkspacesRepository, executor: ITestExecutor):
        self.tests = tests
        self.workspaces = workspaces
        self.executor = executor

    @staticmethod
    async def _validate_base_url(base_url: str) -> None:
        """Защищает executor от SSRF в приватные/локальные адреса."""
        try:
            await validate_target_url(base_url)
        except UnsafeTargetError as error:
            raise ApplicationError(str(error)) from error

    async def execute(self, command: ExecuteTestCommand) -> SavedTest:
        """
        Запускает сохраненный e2e-тест и сохраняет результат выполнения.

        Args:
            command: Команда с идентификатором пользователя, теста и базовым URL целевого API.

        Returns:
            Обновленный сохраненный тест с результатами выполнения сценариев.
        """
        logger.info("test_execution_started user_id=%s test_id=%s", command.user_id, command.test_id)
        saved_test = await self.tests.get(command.test_id)
        if not saved_test:
            logger.info("test_execution_not_found test_id=%s user_id=%s", command.test_id, command.user_id)
            raise NotFoundError("Test not found")

        test_entity = TestScenario(
            test_id=saved_test.test_id,
            user_id=saved_test.user_id,
            test_name=saved_test.test_name,
            test=saved_test.test,
            test_type=saved_test.test_type,
        )
        if not command.is_admin and not test_entity.belongs_to(command.user_id):
            logger.warning(
                "test_execution_denied test_id=%s owner_id=%s requester_id=%s",
                command.test_id,
                saved_test.user_id,
                command.user_id,
            )
            raise PermissionDeniedError("Нет доступа к тестовому сценарию")

        workspace = await self.workspaces.get_by_user_id(saved_test.user_id)
        if not workspace:
            logger.info("test_execution_workspace_not_found test_id=%s owner_id=%s", command.test_id, saved_test.user_id)
            raise NotFoundError("Workspace not found")

        base_url = command.base_url or workspace.base_url
        if not base_url:
            logger.warning("test_execution_base_url_missing test_id=%s owner_id=%s", command.test_id, saved_test.user_id)
            raise ApplicationError("Base URL is not configured")
        await self._validate_base_url(base_url)

        headers = dict(workspace.headers or {})
        if command.auth_token:
            headers["Authorization"] = f"Bearer {command.auth_token}"

        logger.info(
            "test_execution_executor_started test_id=%s owner_id=%s has_auth_token=%s headers_count=%s",
            command.test_id,
            saved_test.user_id,
            command.auth_token is not None,
            len(headers),
        )
        execution_result = await self.executor.run(base_url, saved_test.test, headers)
        updated_test = await self.tests.update_execution_result(command.test_id, execution_result)
        if not updated_test:
            logger.info("test_execution_update_failed test_id=%s", command.test_id)
            raise NotFoundError("Test not found")
        logger.info("test_execution_completed test_id=%s owner_id=%s", command.test_id, saved_test.user_id)
        return updated_test
