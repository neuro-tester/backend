from fastapi import Depends

from src.application.use_cases.manage_files import GetUserFilesUseCase
from src.application.services_agents.json_agent import JsonAgentService
from src.application.services_agents.promt_agent import PromptAgentService
from src.application.services_agents.scenario_agent import ScenarioAgentService
from src.infrastructure.repositories.user_files_repository import UserFilesRepository
from src.presentation.api.dependencies import (
    get_current_user,
    get_json_agent,
    get_prompt_agent,
    get_scenario_agent,
    get_user_files_repository,
    get_user_files_use_case,
)
from src.presentation.api.middlewares.routing_middleware import Router
from src.presentation.schemas.api_schemas.neuro_schemas import PromptSchema

router = Router(
    prefix="/strict-generations",
    tags=["Прямые обращения к агентам"],
)


@router.post("/prompt-agent")
async def prompt_agent_route(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        prompt_agent: PromptAgentService = Depends(get_prompt_agent),
        user_files_use_case: GetUserFilesUseCase = Depends(get_user_files_use_case),
):
    user_files = await user_files_use_case.execute(current_user.id)
    giga_ids = [file.giga_file_id for file in user_files.files]
    return await prompt_agent.prompt(prompt.text, giga_ids)


@router.post("/scenario-agent")
async def scenario_agent_route(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent),
        user_files_use_case: GetUserFilesUseCase = Depends(get_user_files_use_case),
        user_files_repository: UserFilesRepository = Depends(get_user_files_repository),
):
    user_files = await user_files_use_case.execute(current_user.id)
    giga_ids = [file.giga_file_id for file in user_files.files]
    files_raws = await user_files_repository.get_raws_by_user_id(current_user.id)
    return await scenario_agent.prompt(prompt.text, files_raws, giga_ids)


@router.post("/json-agent")
async def json_agent_route(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        json_agent: JsonAgentService = Depends(get_json_agent),
        user_files_use_case: GetUserFilesUseCase = Depends(get_user_files_use_case),
):
    user_files = await user_files_use_case.execute(current_user.id)
    giga_ids = [file.giga_file_id for file in user_files.files]
    return await json_agent.prompt(prompt.text, giga_ids)
