from fastapi import Depends

from src.api.middlewares.routing_middleware import Router

from src.api.dependencies import get_prompt_agent, get_scenario_agent, get_json_agent, get_users_service, \
    get_current_user
from src.services.scenario_agent_service import ScenarioAgentService
from src.services.promt_agent_service import PromptAgentService
from src.services.json_agent_service import JsonAgentService
from src.schemas.api_schemas.neuro_schemas import PromptSchema
from src.services.users_service import UsersService

router = Router(
    prefix="/strict-generations",
    tags=["Прямые обращения к агентам"],
)


@router.post("/prompt-agent")
async def prompt_agent_route(
        prompt: PromptSchema,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent),
        users_service: UsersService = Depends(get_users_service),
        current_user = Depends(get_current_user)
):
    user_files = await users_service.get_files(current_user.id)
    giga_ids = [a.giga_file_id for a in user_files.get("files")]
    return await prompt_agent.prompt(prompt.text, giga_ids)


@router.post("/scenario-agent")
async def scenario_agent_route(
        prompt: PromptSchema,
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent),
        users_service: UsersService = Depends(get_users_service),
        current_user = Depends(get_current_user)
):
    user_files = await users_service.get_files(current_user.id)
    giga_ids = [a.giga_file_id for a in user_files.get("files")]
    files_raws = await users_service.get_files_raws(current_user.id)
    return await scenario_agent.prompt(prompt.text, files_raws, giga_ids)


@router.post("/json-agent")
async def json_agent_route(
        prompt: PromptSchema,
        json_agent: JsonAgentService = Depends(get_json_agent),
        users_service: UsersService = Depends(get_users_service),
        current_user = Depends(get_current_user)
):
    user_files = await users_service.get_files(current_user.id)
    giga_ids = [a.giga_file_id for a in user_files.get("files")]
    return await json_agent.prompt(prompt.text, giga_ids)