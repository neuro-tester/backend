import ipaddress
import logging
import socket
from urllib.parse import urlparse

from src.application.common.exceptions import ApplicationError, NotFoundError, PermissionDeniedError
from src.config import config
from src.application.dto.tests import ExecuteTestCommand, SavedTest
from src.application.interfaces.repositories import ITestsRepository, IWorkspacesRepository
from src.application.interfaces.test_executor import ITestExecutor
from src.domain.entities.tests import TestScenario

logger = logging.getLogger(__name__)


class ExecuteE2ETestUseCase:
    def __init__(self, tests: ITestsRepository, workspaces: IWorkspacesRepository, executor: ITestExecutor):
        self.tests = tests
        self.workspaces = workspaces
        self.executor = executor

    @staticmethod
    def _validate_base_url(base_url: str) -> None:
        """Защищает executor от SSRF в приватные/локальные адреса."""
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            logger.warning("executor_base_url_rejected reason=invalid_url")
            raise ApplicationError("Base URL must be an absolute http(s) URL")

        if config.EXECUTOR_ALLOW_PRIVATE_BASE_URLS:
            return

        hostname = parsed.hostname.lower()
        if hostname in {"localhost", "host.docker.internal"}:
            logger.warning("executor_base_url_rejected reason=blocked_hostname host=%s", hostname)
            raise ApplicationError("Private executor base URL is not allowed")

        default_port = 443 if parsed.scheme == "https" else 80
        try:
            addresses = {info[4][0] for info in socket.getaddrinfo(hostname, parsed.port or default_port)}
        except socket.gaierror:
            logger.warning("executor_base_url_rejected reason=resolve_failed host=%s", hostname)
            raise ApplicationError("Base URL host cannot be resolved")

        for address in addresses:
            ip_address = ipaddress.ip_address(address)
            if (
                ip_address.is_private
                or ip_address.is_loopback
                or ip_address.is_link_local
                or ip_address.is_multicast
                or ip_address.is_reserved
                or ip_address.is_unspecified
            ):
                logger.warning("executor_base_url_rejected reason=private_address host=%s address=%s", hostname, address)
                raise ApplicationError("Private executor base URL is not allowed")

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
        self._validate_base_url(base_url)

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
