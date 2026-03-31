from fastapi import APIRouter, Depends

from src.api.dependencies import get_prompt_agent_dependency, get_scenario_agent_dependency
from src.services.promt_agent_service import PromptAgentService
from src.services.scenario_agent_service import ScenarioAgentService

router = APIRouter(
    prefix="/strict-generations",
    tags=["Прямые обращения к агентам"],
)


@router.post("/prompt-agent")
async def prompt_agent_route(
        message_text: str,
        prompt_agent: PromptAgentService = Depends(get_prompt_agent_dependency)
):
    return await prompt_agent.prompt(message_text)


@router.post("/scenario-agent")
async def scenario_agent_route(
        message_text: str,
        scenario_agent: ScenarioAgentService = Depends(get_scenario_agent_dependency)
):
    return await scenario_agent.prompt(message_text)


@router.post("/json-agent")
async def json_agent_route():
    return {"Hello": "world"}