from fastapi import Security, Depends
from fastapi.security import HTTPBearer

from src.neuro_clients.correctness_checker_agent.correctness_checker_agent import CorrectCheckerAgent
from src.services.correctness_checker_agent_service import CorrectCheckerAgentService
from src.neuro_clients.flow_control import FlowControl
from src.services.flow_control_service import FlowControlService
from src.http_client.test_executor import TestExecutor
from src.neuro_clients.json_agent.json_agent import JsonAgentClient
from src.neuro_clients.promt_agent.prompt_agent import PromptAgentClient
from src.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient
from src.repositories.auth_repository import AuthRepository
from src.repositories.files_repository import FilesRepository
from src.repositories.s3_repository import S3Repository
from src.repositories.tests_repository import TestsRepository
from src.repositories.users_repository import UsersRepository
from src.services.auth_service import AuthService
from src.services.json_agent_service import JsonAgentService
from src.services.promt_agent_service import PromptAgentService
from src.services.scenario_agent_service import ScenarioAgentService
from src.services.tests_service import TestsService
from src.services.users_service import UsersService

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
    return FlowControlService(FlowControl(PromptAgentClient()))

async def get_scenario_agent() -> ScenarioAgentService:
    return ScenarioAgentService(ScenarioAgentClient())

async def get_json_agent() -> JsonAgentService:
    return JsonAgentService(JsonAgentClient())

async def get_correctness_checker_agent() -> CorrectCheckerAgentService:
    return CorrectCheckerAgentService(CorrectCheckerAgent())

async def get_test_executor() -> TestExecutor:
    return TestExecutor()

async def get_current_user(token = Security(auth_scheme), auth_service = Depends(get_auth_service)):
    return await auth_service.get_current_user(token.credentials)
