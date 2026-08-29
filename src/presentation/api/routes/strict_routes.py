from fastapi import Depends

from src.application.services_agents.json_agent import JsonAgentService
from src.application.services_agents.prompt_agent import PromptAgentService
from src.application.services_agents.scenario_agent import ScenarioAgentService
from src.application.services_agents.spec_context import SpecContextProvider
from src.infrastructure.repositories.user_files_repository import UserFilesRepository
from src.presentation.api.dependencies import (
    get_current_user,
    get_json_agent,
    get_prompt_agent,
    get_scenario_agent,
    get_user_files_repository,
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
):
    return await prompt_agent.prompt(prompt.text)


@router.post("/scenario-agent")
async def scenario_agent_route(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent),
        user_files_repository: UserFilesRepository = Depends(get_user_files_repository),
):
    files_raws = await user_files_repository.get_raws_by_user_id(current_user.id)
    spec_context = SpecContextProvider()
    await spec_context.build(files_raws)
    return await scenario_agent.prompt(prompt.text, spec_context)


@router.post("/json-agent")
async def json_agent_route(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        json_agent: JsonAgentService = Depends(get_json_agent),
):
    return await json_agent.prompt(prompt.text)
