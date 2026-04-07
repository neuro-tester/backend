from fastapi import Security, Depends
from fastapi.security import HTTPBearer

from src.neuro_clients.json_agent.json_agent import JsonAgentClient
from src.services.json_agent_service import JsonAgentService
from src.neuro_clients.scenario_agent.scenario_agent import ScenarioAgentClient
from src.repositories.auth_repository import AuthRepository
from src.repositories.users_repository import UsersRepository
from src.services.auth_service import AuthService
from src.services.scenario_agent_service import ScenarioAgentService
from src.neuro_clients.promt_agent.prompt_agent import PromptAgentClient
from src.services.promt_agent_service import PromptAgentService
from src.services.users_service import UsersService

auth_scheme = HTTPBearer()


async def get_auth_service() -> AuthService:
    return AuthService(AuthRepository(), UsersRepository())

async def get_users_service() -> UsersService:
    return UsersService(AuthRepository(), UsersRepository())

async def get_prompt_agent_dependency() -> PromptAgentService:
    return PromptAgentService(PromptAgentClient())

async def get_scenario_agent_dependency() -> ScenarioAgentService:
    return ScenarioAgentService(ScenarioAgentClient())

async def get_json_agent_dependency() -> JsonAgentService:
    return JsonAgentService(JsonAgentClient())

async def get_current_user(token = Security(auth_scheme), auth_service = Depends(get_auth_service)):
    return await auth_service.get_current_user(token.credentials)
