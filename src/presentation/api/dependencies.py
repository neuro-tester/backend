from datetime import datetime, timedelta, timezone

from fastapi import Security, Depends
from fastapi.security import HTTPBearer

from src.application.use_cases.auth import LoginUserUseCase, RefreshTokenUseCase, RegisterUserUseCase
from src.application.use_cases.execute_test import ExecuteE2ETestUseCase
from src.application.use_cases.generate_test import GenerateE2ETestUseCase
from src.application.use_cases.manage_files import DeleteUserFileUseCase, GetUserFilesUseCase, UploadUserFileUseCase
from src.application.use_cases.manage_tests import DeleteTestUseCase, GetTestUseCase, GetUserTestsUseCase
from src.application.use_cases.manage_users import (
    DeleteUserUseCase,
    GetUserUseCase,
    GetUsersUseCase,
    UpdateUserUseCase,
)
from src.application.common.exceptions import PermissionDeniedError
from src.domain.agents.correct_checker import CorrectCheckerAgentService
from src.domain.agents.flow_control import FlowControlService
from src.domain.agents.json_agent import JsonAgentService
from src.domain.agents.promt_agent import PromptAgentService
from src.domain.agents.scenario_agent import ScenarioAgentService
from src.domain.services.auth_service import AuthService
from src.domain.services.tests_service import TestsService
from src.domain.services.users_service import UsersService
from src.infrastructure.http_client.test_executor import TestExecutor
from src.infrastructure.neuro_clients.correct_checker.correct_checker import CorrectCheckerAgent
from src.infrastructure.neuro_clients.flow_control import FlowControl
from src.infrastructure.neuro_clients.json_agent.json_agent import JsonAgentClient
from src.infrastructure.neuro_clients.llm_file_storage import GigaChatFileStorage
from src.infrastructure.neuro_clients.promt_agent.prompt_agent import PromptAgentClient
from src.infrastructure.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient
from src.infrastructure.repositories.auth_repository import AuthRepository
from src.infrastructure.repositories.files_repository import FilesRepository
from src.infrastructure.repositories.s3_repository import S3Repository
from src.infrastructure.repositories.tests_repository import TestsRepository
from src.infrastructure.repositories.user_files_repository import UserFilesRepository
from src.infrastructure.repositories.users_repository import UsersRepository

auth_scheme = HTTPBearer()


async def get_auth_service() -> AuthService:
    return AuthService(AuthRepository(), UsersRepository())


async def get_users_service() -> UsersService:
    return UsersService(AuthRepository(), UsersRepository(), FilesRepository(), S3Repository())


async def get_tests_service() -> TestsService:
    return TestsService(TestsRepository())


async def get_prompt_agent() -> PromptAgentService:
    return PromptAgentService(PromptAgentClient())


async def get_flow_control() -> FlowControlService:
    return FlowControlService(FlowControl(PromptAgentClient()))


async def get_scenario_agent() -> ScenarioAgentService:
    return ScenarioAgentService(ScenarioAgentClient())


async def get_json_agent() -> JsonAgentService:
    return JsonAgentService(JsonAgentClient())


async def get_correctness_checker_agent() -> CorrectCheckerAgentService:
    return CorrectCheckerAgentService(CorrectCheckerAgent())


async def get_test_executor() -> TestExecutor:
    return TestExecutor()


async def get_current_user(token=Security(auth_scheme)):
    payload = await AuthRepository().decode_token(token.credentials)

    if payload.get("jti"):
        raise PermissionDeniedError("Использован refresh-токен")

    expire = payload.get("exp")
    expire_time = datetime.fromtimestamp(int(expire), timezone.utc) if expire else None
    current_time = datetime.now(timezone.utc) + timedelta(hours=3)
    if not expire_time or expire_time < current_time:
        raise PermissionDeniedError("Токен истек")

    user_id = payload.get("sub")
    if not user_id:
        raise PermissionDeniedError("Не найден ID пользователя")

    user = await UsersRepository().get_by_id(int(user_id))
    if not user:
        raise PermissionDeniedError("Пользователь не найден")
    return user


async def get_register_user_use_case() -> RegisterUserUseCase:
    return RegisterUserUseCase(UsersRepository(), AuthRepository())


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


async def get_user_files_repository() -> UserFilesRepository:
    return UserFilesRepository(FilesRepository(), S3Repository())


async def get_user_files_use_case() -> GetUserFilesUseCase:
    return GetUserFilesUseCase(UserFilesRepository(FilesRepository(), S3Repository()))


async def get_upload_user_file_use_case() -> UploadUserFileUseCase:
    return UploadUserFileUseCase(
        UserFilesRepository(FilesRepository(), S3Repository()),
        S3Repository(),
        GigaChatFileStorage(),
    )


async def get_delete_user_file_use_case() -> DeleteUserFileUseCase:
    return DeleteUserFileUseCase(UserFilesRepository(FilesRepository(), S3Repository()), S3Repository())


async def get_user_tests_use_case() -> GetUserTestsUseCase:
    return GetUserTestsUseCase(TestsRepository())


async def get_test_use_case() -> GetTestUseCase:
    return GetTestUseCase(TestsRepository())


async def get_delete_test_use_case() -> DeleteTestUseCase:
    return DeleteTestUseCase(TestsRepository())


async def get_generate_e2e_test_use_case() -> GenerateE2ETestUseCase:
    return GenerateE2ETestUseCase(
        files=UserFilesRepository(FilesRepository(), S3Repository()),
        tests=TestsRepository(),
        prompt_generator=PromptAgentService(PromptAgentClient()),
        flow_generator=FlowControlService(FlowControl(PromptAgentClient())),
        scenario_generator=ScenarioAgentService(ScenarioAgentClient()),
        json_generator=JsonAgentService(JsonAgentClient()),
        correctness_checker=CorrectCheckerAgentService(CorrectCheckerAgent()),
    )


async def get_execute_e2e_test_use_case() -> ExecuteE2ETestUseCase:
    return ExecuteE2ETestUseCase(TestsRepository(), TestExecutor())
