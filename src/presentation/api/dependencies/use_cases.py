from src.application.dto.generation import RetryPolicy
from src.application.services_agents.result_checker import ResultCheckerAgentService
from src.config import config
from src.application.use_cases.generation_pipeline import GenerationPipeline
from src.application.use_cases.regenerate_test import RegenerateTestFromResultsUseCase
from src.infrastructure.neuro_clients.result_checker.result_checker import ResultCheckerAgentClient
from src.application.use_cases.auth import LoginUserUseCase, RefreshTokenUseCase, RegisterUserUseCase
from src.application.use_cases.execute_test import ExecuteTestUseCase
from src.application.use_cases.generate_test import (
    GenerateE2ETestUseCase,
    GenerateIntegrationTestUseCase,
    GenerateUnitTestUseCase,
)
from src.application.use_cases.manage_access_requests import (
    CreateAccessRequestUseCase,
    GetAccessRequestUseCase,
    GetAccessRequestsUseCase,
    UpdateAccessRequestAdminCommentUseCase,
    UpdateAccessRequestStatusUseCase,
    UpdateAccessRequestUseCase,
)
from src.application.use_cases.manage_files import (
    DeleteUserFileUseCase,
    DownloadUserFileUseCase,
    GetUserFileUseCase,
    GetUserFilesUseCase,
    UploadUserFileUseCase,
)
from src.application.use_cases.manage_tests import (
    DeleteTestUseCase,
    GetTestUseCase,
    GetUserTestsUseCase,
    RenameTestUseCase,
    UpdateTestUseCase,
)
from src.application.use_cases.manage_users import (
    DeleteUserUseCase,
    GetUserUseCase,
    GetUsersUseCase,
    UpdateUserUseCase,
)
from src.application.use_cases.manage_workspaces import GetWorkspaceUseCase, UpdateWorkspaceUseCase
from src.application.services_agents.correct_checker import CorrectCheckerAgentService
from src.application.services_agents.flow_control import FlowControlService
from src.application.services_agents.json_agent import JsonAgentService
from src.application.services_agents.prompt_agent import PromptAgentService
from src.application.services_agents.scenario_agent import ScenarioAgentService
from src.infrastructure.http_client.test_executor import TestExecutor
from src.infrastructure.notifications import TelegramNotificationService
from src.infrastructure.neuro_clients.correct_checker.correct_checker import CorrectCheckerAgent
from src.infrastructure.neuro_clients.flow_control import FlowControl
from src.infrastructure.neuro_clients.json_agent.json_agent import JsonAgentClient
from src.infrastructure.neuro_clients.prompt_agent.prompt_agent import PromptAgentClient
from src.infrastructure.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient
from src.infrastructure.repositories.access_requests_repository import AccessRequestsRepository
from src.infrastructure.repositories.auth_repository import AuthRepository
from src.infrastructure.repositories.files_repository import FilesRepository
from src.infrastructure.repositories.s3_repository import S3Repository
from src.infrastructure.repositories.tests_repository import TestsRepository
from src.infrastructure.repositories.user_files_repository import UserFilesRepository
from src.infrastructure.repositories.users_repository import UsersRepository
from src.infrastructure.repositories.workspaces_repository import WorkspacesRepository


async def get_register_user_use_case() -> RegisterUserUseCase:
    return RegisterUserUseCase(UsersRepository(), AuthRepository(), WorkspacesRepository())


async def get_login_user_use_case() -> LoginUserUseCase:
    return LoginUserUseCase(UsersRepository(), AuthRepository())


async def get_refresh_token_use_case() -> RefreshTokenUseCase:
    return RefreshTokenUseCase(UsersRepository(), AuthRepository())


async def get_users_use_case() -> GetUsersUseCase:
    return GetUsersUseCase(UsersRepository())


async def get_user_use_case() -> GetUserUseCase:
    return GetUserUseCase(UsersRepository())


async def get_update_user_use_case() -> UpdateUserUseCase:
    return UpdateUserUseCase(UsersRepository(), AuthRepository())


async def get_delete_user_use_case() -> DeleteUserUseCase:
    return DeleteUserUseCase(UsersRepository())


async def get_workspace_use_case() -> GetWorkspaceUseCase:
    return GetWorkspaceUseCase(WorkspacesRepository())


async def get_update_workspace_use_case() -> UpdateWorkspaceUseCase:
    return UpdateWorkspaceUseCase(WorkspacesRepository())


async def get_create_access_request_use_case() -> CreateAccessRequestUseCase:
    return CreateAccessRequestUseCase(AccessRequestsRepository(), TelegramNotificationService())


async def get_access_requests_use_case() -> GetAccessRequestsUseCase:
    return GetAccessRequestsUseCase(AccessRequestsRepository())


async def get_access_request_use_case() -> GetAccessRequestUseCase:
    return GetAccessRequestUseCase(AccessRequestsRepository())


async def get_update_access_request_use_case() -> UpdateAccessRequestUseCase:
    return UpdateAccessRequestUseCase(AccessRequestsRepository())


async def get_update_access_request_status_use_case() -> UpdateAccessRequestStatusUseCase:
    return UpdateAccessRequestStatusUseCase(AccessRequestsRepository())


async def get_update_access_request_admin_comment_use_case() -> UpdateAccessRequestAdminCommentUseCase:
    return UpdateAccessRequestAdminCommentUseCase(AccessRequestsRepository())


async def get_user_files_use_case() -> GetUserFilesUseCase:
    return GetUserFilesUseCase(UserFilesRepository(FilesRepository(), S3Repository()))


async def get_user_file_use_case() -> GetUserFileUseCase:
    return GetUserFileUseCase(UserFilesRepository(FilesRepository(), S3Repository()))


async def get_download_user_file_use_case() -> DownloadUserFileUseCase:
    return DownloadUserFileUseCase(UserFilesRepository(FilesRepository(), S3Repository()), S3Repository())


async def get_upload_user_file_use_case() -> UploadUserFileUseCase:
    return UploadUserFileUseCase(
        UserFilesRepository(FilesRepository(), S3Repository()),
        S3Repository(),
    )


async def get_delete_user_file_use_case() -> DeleteUserFileUseCase:
    return DeleteUserFileUseCase(UserFilesRepository(FilesRepository(), S3Repository()), S3Repository())


async def get_user_tests_use_case() -> GetUserTestsUseCase:
    return GetUserTestsUseCase(TestsRepository())


async def get_test_use_case() -> GetTestUseCase:
    return GetTestUseCase(TestsRepository())


async def get_rename_test_use_case() -> RenameTestUseCase:
    return RenameTestUseCase(TestsRepository())


async def get_update_test_use_case() -> UpdateTestUseCase:
    return UpdateTestUseCase(TestsRepository())


async def get_delete_test_use_case() -> DeleteTestUseCase:
    return DeleteTestUseCase(TestsRepository())


def _build_generation_pipeline() -> GenerationPipeline:
    """Собирает агентную часть генерации, общую для всех видов тестов."""
    # Один клиент prompt-агента на конвейер: раньше их создавалось два, и каждый
    # читал system_message.txt с диска и поднимал новый клиент модели.
    prompt_agent_client = PromptAgentClient()
    return GenerationPipeline(
        files=UserFilesRepository(FilesRepository(), S3Repository()),
        prompt_generator=PromptAgentService(prompt_agent_client),
        flow_generator=FlowControlService(FlowControl(prompt_agent_client)),
        scenario_generator=ScenarioAgentService(ScenarioAgentClient()),
        json_generator=JsonAgentService(JsonAgentClient()),
        fanout_enabled=config.GENERATION_FANOUT_ENABLED,
        scenario_concurrency=config.GENERATION_SCENARIO_CONCURRENCY,
    )


def _build_generation_use_case(use_case_class):
    """Собирает use case генерации конкретного вида тестирования."""
    return use_case_class(
        tests=TestsRepository(),
        pipeline=_build_generation_pipeline(),
        correctness_checker=CorrectCheckerAgentService(CorrectCheckerAgent()),
        retry_policy=RetryPolicy.from_config(config),
    )


async def get_generate_e2e_test_use_case() -> GenerateE2ETestUseCase:
    return _build_generation_use_case(GenerateE2ETestUseCase)


async def get_generate_unit_test_use_case() -> GenerateUnitTestUseCase:
    return _build_generation_use_case(GenerateUnitTestUseCase)


async def get_generate_integration_test_use_case() -> GenerateIntegrationTestUseCase:
    return _build_generation_use_case(GenerateIntegrationTestUseCase)


async def get_execute_test_use_case() -> ExecuteTestUseCase:
    return ExecuteTestUseCase(TestsRepository(), WorkspacesRepository(), TestExecutor())

async def get_regenerate_test_use_case() -> RegenerateTestFromResultsUseCase:
    return RegenerateTestFromResultsUseCase(
        retry_policy=RetryPolicy.from_config(config),
        tests=TestsRepository(),
        pipeline=_build_generation_pipeline(),
        result_checker=ResultCheckerAgentService(ResultCheckerAgentClient()),
    )

